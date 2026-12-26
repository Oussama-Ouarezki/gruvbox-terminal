#!/usr/bin/env python3
"""Keeps the welcome cards (greet.py) alive: one program for all terminals.
It paints a place in ASCII art (the lake: lakeside.py, on lakeview.py; the snowy mountain and the room: scenes.py; the boat: boat.py; the sign of the simple looks: mark.py) and shows it in every card that is in sight, and it sets the uptime and the clock every minute.
The picture belongs to its place in the text (kitty's "unicode placeholders"), so it scrolls along and nothing you type is touched.
greet.py starts it, and it ends when there are no cards. It rests while no card is in sight and while a command runs in its terminal.
The weather is invented: nothing is asked on the internet."""
import base64, fcntl, json, math, os, queue, re, subprocess, sys, threading, time, traceback

FPS, CALM = 30, 6                                    # pictures a second; CALM = you are in another window, or away for 5 minutes
EVERY = 90                                           # seconds until the next weather
BLEND = 10.0                                         # seconds in which one weather becomes the next
AHEAD = 4                                            # pictures that are ready before their time
TURN = 180                                           # seconds until the next place, if you chose nothing else (Ctrl+b A: pictures.py)
FADE = 1.6                                           # seconds in which one place becomes the next
SCENES = ("lake", "mountain", "room", "boat", "sea")
RUN = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/lake-{os.getuid()}", "lake")
CARDS, WANT, LOCK = RUN + "/cards", RUN + "/want", RUN + "/lock"
PICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pictures.json")
WEATHER = ("clear", "clouds", "wind", "rain", "storm", "rainbow", "snow", "fog", "aurora", "stars", "fireflies")
# One leads to the next, and the last one to the first. "snow" is left out when it isn't winter.
DAY = ("clear", "clouds", "rain", "storm", "rainbow", "clear", "wind", "clouds", "snow", "fog")
NIGHT = ("stars", "aurora", "clear", "clouds", "rain", "storm", "clouds", "snow", "fog", "fireflies")
ROWS, GAP = 15, 3
DATE = "%A %-d %B %Y, %H:%M"


def uptime():
    m = int(float(open("/proc/uptime").read().split()[0])) // 60
    parts = [(m // 1440, "day"), (m // 60 % 24, "hour"), (m % 60, "min")]
    while parts[0][0] == 0 and len(parts) > 1:
        parts.pop(0)
    return ", ".join(f"{n} {name}{'' if n == 1 else 's'}" for n, name in parts)


def clock():
    return {"uptime": uptime(), "date": time.strftime(DATE)}


def hour_now():
    now = time.localtime()
    return now.tm_hour + now.tm_min / 60 + now.tm_sec / 3600


def weather_at(now, hour):
    winter = time.localtime(now).tm_mon in (12, 1, 2)
    story = [k for k in (NIGHT if hour < 6.2 or hour > 18.2 else DAY) if k != "snow" or winter]
    return story[int(now // EVERY) % len(story)]


def chosen(kept={}):
    """The places that take turns, the seconds for each (0 = no change), and which one began when. Without a choice: all of them, and they
    change in the middle of a weather, so that not everything changes at once."""
    try:
        stamp = os.stat(PICS).st_mtime_ns
        if kept.get("stamp") != stamp:
            with open(PICS) as f:
                c = json.load(f)
            picks = [p for p in SCENES if p in c["picks"]] or list(SCENES)
            kept.update(stamp=stamp, what=(picks, max(0, int(c["seconds"])), c["at"] if c["at"] in picks else picks[0], float(c["start"])))
        return kept["what"]
    except (OSError, ValueError, KeyError, TypeError):
        return list(SCENES), TURN, SCENES[0], EVERY / 2


def scene_at(now):
    picks, turn, at, start = chosen()
    return picks[(picks.index(at) + (int((now - start) // turn) if turn else 0)) % len(picks)]


def wanted():
    """What you asked for with `lake room storm 22`, for ten minutes: weather, hour, place."""
    try:
        with open(WANT) as f:
            w = json.load(f)
        return (w.get("weather"), w.get("hour"), w.get("scene")) if time.time() < w["until"] else (None, None, None)
    except (OSError, ValueError, KeyError):
        return None, None, None


def tmux(socket, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "TMUX_PANE")}
    try:
        r = subprocess.run(["tmux", "-S", socket, *args], capture_output=True, text=True, errors="replace", timeout=4, env=env)
        return r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def at_prompt(shell):
    """No command runs in front of the shell, so nothing else is writing there."""
    try:
        with open(f"/proc/{shell}/stat") as f:
            v = f.read().rsplit(")", 1)[1].split()
        return v[2] == v[5]
    except (OSError, IndexError):
        return False


def write(tty, text):
    """fish draws its prompt a second time when the time of its terminal says that someone else wrote there, so that time is put back."""
    try:
        fd = os.open(tty, os.O_WRONLY | os.O_NOCTTY)
        try:
            data, before = text.encode(), os.fstat(fd)
            os.write(fd, data)
            os.utime(fd, ns=(before.st_atime_ns, before.st_mtime_ns))
        finally:
            os.close(fd)
    except OSError:
        pass


def graphics(control, data=b""):
    """One message to kitty, handed through by tmux."""
    text = "\033_G" + control + (";" + base64.b64encode(data).decode() if data else "") + "\033\\"
    return "\033Ptmux;" + text.replace("\033", "\033\033") + "\033\\"


def image_id(w, h=ROWS):
    return 0x4C4100 + (h - ROWS) * 256 + w             # one picture for all cards of the same size


class Keeper:
    def __init__(self):
        self.cards, self.sent, self.view, self.files = {}, {}, None, 0
        self.stamp = self.ask = None
        self.renewed = False
        self.numbers = self.hour = None
        self.marks = {}
        self.places, self.place, self.old_place, self.turned, self.count, self.last = {}, "lake", None, 0, 0, {}

    def read_cards(self):
        """The cards, and where each of them can be seen."""
        found = {}
        for name in os.listdir(CARDS):
            try:
                with open(f"{CARDS}/{name}") as f:
                    found[name] = json.load(f)
            except (OSError, ValueError):
                continue
        clients = {}
        for socket in {c["socket"] for c in found.values()}:
            out = tmux(socket, "list-clients", "-F", "c\t#{session_id}\t#{client_name}.#{client_created}\t#{client_flags}\t#{client_activity}", ";",
                       "list-panes", "-a", "-F", "p\t#{pane_id}\t#{session_id}\t#{window_active}\t#{alternate_on}\t#{pane_width}\t#{pane_pid}")
            who, panes = {}, {}
            for line in (out or "").splitlines():
                v = line.split("\t")
                if v[0] == "c":
                    who.setdefault(v[1], []).append((v[2], "focused" in v[3].split(",") and time.time() - int(v[4] or 0) < 300))
                elif len(v) == 7:
                    panes[v[1]] = v[2:]
            clients[socket] = who, panes
        for name, c in list(found.items()):
            who, panes = clients[c["socket"]]
            pane = panes.get(c["pane"])
            if not pane or pane[4] != str(c["shell"]):     # closed
                self.forget(name)
                del found[name]
                continue
            c["windows"] = who.get(pane[0], [])
            c["seen"] = bool(c["windows"]) and pane[1] == "1" and pane[2] == "0"
            c["whole"] = int(pane[3]) >= c["width"]
            if c["seen"]:
                self.look(name, c)
        self.cards = found

    @staticmethod
    def forget(name):
        try:
            os.unlink(f"{CARDS}/{name}")
        except OSError:
            pass

    def look(self, name, c):
        """Is the card still on the screen? If so, set its uptime and its clock when a minute has passed."""
        screen = (tmux(c["socket"], "capture-pane", "-p", "-t", c["pane"]) or "").split("\n")
        c["seen"] = any(chr(0x10EEEE) in line for line in screen) if c["picture"] else True
        now = clock()
        if now == c["told"] or not c["whole"] or not at_prompt(c["shell"]):
            return
        text, told = "", dict(c["told"])
        for key, col in c["columns"].items():
            row = next((i for i in range(len(screen) - 1, -1, -1) if re.search(rf"(^|\W){key} +{re.escape(c['told'][key])}$", screen[i].rstrip())), None)
            if row is not None and now[key] != told[key]:
                text += f"\033[{row + 1};{col + 1}H\033[0m{now[key]}\033[K"
                told[key] = now[key]
        if text and at_prompt(c["shell"]):
            write(c["tty"], "\0337" + text + "\0338")
            c["told"] = told
            keep = {k: v for k, v in c.items() if k not in ("windows", "seen", "whole")}
            with open(f"{CARDS}/{name}.new", "w") as f:
                json.dump(keep, f)
            os.replace(f"{CARDS}/{name}.new", f"{CARDS}/{name}")

    def weather(self, t):
        """The numbers of the weather and the hour, on their way from the old ones to the new ones."""
        import lakeview
        kind, hour, _ = wanted()
        asked = (kind, hour)
        kind = kind or weather_at(time.time(), hour_now() if hour is None else hour)
        goal = lakeview.np.array(lakeview.WEATHER[kind], lakeview.F)
        there = hour_now() if hour is None else float(hour)
        if self.numbers is None:
            self.numbers, self.hour, self.goal, self.ask, self.start = goal, there, kind, asked, -1e9
        if kind != self.goal or asked != self.ask:
            self.old, self.old_hour, self.start = self.numbers, self.hour, t
            self.long = BLEND if asked == self.ask else BLEND * 0.6
            self.goal, self.ask = kind, asked
        q = (t - self.start) / getattr(self, "long", BLEND)
        if q >= 1:
            self.numbers, self.hour = goal, there
        else:
            q = q * q * (3 - 2 * q)
            self.numbers, self.hour = self.old + (goal - self.old) * q, self.old_hour + (there - self.old_hour) * q
        return self.numbers, self.hour

    def build(self):
        """The other places are made beside the painting, in small steps, so that no picture waits for them."""
        import boat, scenes, sea
        make = {"mountain": scenes.Mountain, "room": scenes.Room, "boat": boat.Boat, "sea": sea.Sea}
        def ready(name):
            place = make.pop(name)()
            for n, _ in enumerate(place.poses() if hasattr(place, "poses") else ()):
                if n == getattr(place, "soon", -1):              # enough to begin with, the rest follows while you see it
                    self.places[name] = place
                if wanted()[2] in make:                          # you ask for another one: that one first
                    ready(wanted()[2])
                time.sleep(0.05)
            self.places[name] = place
            time.sleep(0.05)
        while make:
            now = wanted()[2] or scene_at(time.time())          # the one you want to see first
            ready(now if now in make else next(iter(make)))

    def picture(self, t):
        """The place whose turn it is. While one becomes the next, they are painted in turns: both keep moving, in the time of one."""
        numbers, hour = self.weather(t)
        goal = wanted()[2] or scene_at(time.time())
        if goal != self.place and goal in self.places and not self.old_place:
            self.old_place, self.place, self.turned = self.place, goal, t
            self.places[goal].wake()
        if not self.old_place:
            return self.places[self.place].frame(t, numbers, hour)
        import lakeview
        np = lakeview.np
        self.count += 1
        names = (self.place, self.old_place) if len(self.last) < 2 else ((self.place, self.old_place)[self.count % 2],)
        for name in names:
            self.last[name] = self.places[name].frame(t, numbers, hour).copy()
        q = min(1, (t - self.turned) / FADE)
        much = int(256 * q * q * (3 - 2 * q))
        new, old = self.last[self.place], self.last[self.old_place]
        img = ((new.astype(np.uint16) * much + old.astype(np.uint16) * (256 - much)) >> 8).astype(np.uint8)
        if q >= 1:
            self.old_place, self.last = None, {}
        return img

    def paint(self, t, cards):
        """Draws the picture of the moment t. What comes back is still to be written: (terminal, shell, text)."""
        self.files = (self.files + 1) % 12                 # some wait for their moment, and kitty may still be reading the last ones
        signs, moving = [c for c in cards if c.get("still")], [c for c in cards if not c.get("still")]
        return (self.sign(t, signs) if signs else []) + (self.land(t, moving) if moving else [])

    def sign(self, t, cards):
        """The sign of the simple looks, that floats."""
        import mark
        ready, out = {}, []
        for c in cards:
            if not at_prompt(c["shell"]):
                continue
            w, h = c["w"], c["h"]
            key = w * c["cell"][0], h * c["cell"][1], tuple(map(tuple, c["tones"]))
            if (w, h) not in ready:
                if key not in self.marks:
                    self.marks[key] = mark.Mark(*key)
                path = f"{RUN}/{w}x{h}.{self.files}"
                with open(path, "wb") as f:
                    f.write(self.marks[key].frame(t).data)
                ready[w, h] = f"i={image_id(w, h)},f=32,s={key[0]},v={key[1]},t=f,q=2", path.encode()
            out += self.send(t, c, (w, h), *ready[w, h])
        return out

    def send(self, t, c, size, what, path):
        """The picture for one card."""
        w, h = size
        new = {(who, size) for who, _ in c["windows"]}
        if all(t - self.sent.get(k, -99) < 60 for k in new):
            return [(c["tty"], c["shell"], graphics("a=f,r=1,X=1," + what, path))]
        self.sent.update({k: t for k in new})              # this window doesn't have the picture yet
        return [(c["tty"], c["shell"], graphics("a=t," + what, path) + graphics(f"a=p,U=1,i={image_id(w, h)},c={w},r={h},q=2"))]

    def land(self, t, cards):
        import lakeview
        np = lakeview.np
        if self.view is None:
            try:
                import lakeside
                self.view = lakeside.Lakeside()
            except Exception:                              # then the plain one
                traceback.print_exc()
                self.view = lakeview.Lake()
            self.masks = {}
            self.places["lake"] = self.view
            threading.Thread(target=self.build, daemon=True).start()
        try:
            img = self.picture(t)
        except Exception:                                  # a mistake in one place must not stop the others
            if type(self.view) is lakeview.Lake and self.place == "lake" and not self.old_place:
                raise
            traceback.print_exc()
            for name in {self.place, self.old_place} - {"lake", None}:
                self.places.pop(name, None)
            if "lake" in (self.place, self.old_place):
                self.view = self.places["lake"] = lakeview.Lake()
            self.place, self.old_place, self.last = "lake", None, {}
            img = self.view.frame(t, *self.weather(t))
        ready, out = {}, []
        for c in cards:
            if not at_prompt(c["shell"]):
                continue
            w, h = c["w"], c.get("h", ROWS)
            size = w, h
            if size not in ready:
                wide = min(lakeview.W, round(w * c["cell"][0] * lakeview.H / (h * c["cell"][1])))
                if wide not in self.masks:                 # round corners
                    y, x = np.mgrid[0:lakeview.H, 0:wide]
                    d = np.hypot(np.maximum(0, np.abs(x - (wide - 1) / 2) - (wide - 1) / 2 + 12), np.maximum(0, np.abs(y - (lakeview.H - 1) / 2) - (lakeview.H - 1) / 2 + 12))
                    self.masks[wide] = np.zeros((lakeview.H, wide, 4), np.uint8)
                    self.masks[wide][..., 3] = np.clip(12.5 - d, 0, 1) * 255
                left = int((lakeview.W - wide) * 0.62)       # a narrow card keeps the sun and the hut
                path = f"{RUN}/{w}x{h}.{self.files}"
                with open(path, "wb") as f:
                    self.masks[wide][..., :3] = img[:, left:left + wide]
                    f.write(self.masks[wide].data)
                ready[size] = f"i={image_id(w, h)},f=32,s={wide},v={lakeview.H},t=f,q=2", path.encode()
            out += self.send(t, c, size, *ready[size])
        return out

    def watch(self, me):
        """Beside the painting, so that no picture has to wait for tmux."""
        checked, empty = 0, 0
        while empty < 5:
            stamp = os.stat(CARDS).st_mtime_ns
            if stamp != self.stamp or time.monotonic() - checked > 0.7:
                self.stamp, checked = stamp, time.monotonic()
                self.read_cards()
                empty = 0 if self.cards else empty + 1
                self.renewed = os.path.getmtime(__file__) != me
            time.sleep(0.05)

    def show(self):
        """Beside the painting: writes each picture at its moment. Some are ready in advance, because one takes longer than another."""
        while True:
            due, ready = self.ready.get()
            time.sleep(max(0.002, due - time.monotonic()))
            for tty, shell, text in ready:
                if at_prompt(shell):
                    write(tty, text)
                else:
                    self.sent.clear()                      # it may have been the first one for a window
            self.ready.task_done()

    def run(self):
        born = due = time.monotonic()
        cost = 0.02                                        # seconds for one picture, lately
        watch = threading.Thread(target=self.watch, args=(os.path.getmtime(__file__),), daemon=True)
        watch.start()
        self.ready = queue.Queue(AHEAD)
        threading.Thread(target=self.show, daemon=True).start()
        while watch.is_alive():
            if self.renewed:                               # a newer version of this file: go on with that one
                self.ready.join()
                os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])
            seen = [c for c in self.cards.values() if c["seen"] and c["picture"]]
            pace = 20 if not seen else FPS if any(near for c in seen for _, near in c["windows"]) else CALM
            pace = min(pace, 0.85 / cost)                  # too much to paint: a little slower, but even
            due = max(due + 1 / pace, time.monotonic())
            if seen:
                begin = time.monotonic()
                picture = self.paint(due - born, seen)
                cost += (min(0.2, time.monotonic() - begin) - cost) * 0.06
                self.ready.put((due, picture))
            else:
                time.sleep(max(0.002, due - time.monotonic()))


def main():
    os.makedirs(CARDS, exist_ok=True)
    lock = open(LOCK, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return                                             # it runs already
    os.set_inheritable(lock.fileno(), False)
    os.nice(5)
    Keeper().run()


if __name__ == "__main__":
    sys.setswitchinterval(0.0005)                         # the look at tmux must not hold up a picture
    os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
    sys.dont_write_bytecode = True                         # this folder is a git repository
    main()
