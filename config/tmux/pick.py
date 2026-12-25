#!/usr/bin/env python3
"""Ctrl+Shift+T: your sessions at the left, what is in the chosen one at the right (live), the keys below.
    pick.py <client> <pane> [merge]        runs in a popup, opened by act.sh sessions
Merging moves the tabs of one session into another one. Nothing in them stops. u takes the last merge apart again."""
import functools, os, pathlib, re, select, shutil, signal, subprocess, sys, termios, time, tty, unicodedata

BG, FG, DIM, GREY = (40, 40, 40), (235, 219, 178), (146, 131, 116), (80, 73, 69)
ORANGE, YELLOW, GREEN, RED, BLUE, PURPLE = (254, 128, 25), (250, 189, 47), (184, 187, 38), (251, 73, 52), (131, 165, 152), (211, 134, 155)
KEEP = None  # the name of a session that is never emptied or renamed
SHELLS = {"fish", "bash", "sh", "zsh"}
FIELDS = ("session_id", "session_created", "session_name", "window_id", "window_index", "window_active", "@notes", "window_width", "window_height",
          "window_zoomed_flag", "pane_id", "pane_active", "pane_left", "pane_top", "pane_width", "pane_height", "cursor_x", "cursor_y", "cursor_flag",
          "pane_current_command", "pane_current_path", "E:@tabname")


def tmux(*args, check=False):
    r = subprocess.run(["tmux", *args], capture_output=True, text=True, errors="replace")
    if check and r.returncode:
        raise RuntimeError(r.stderr.strip() or "tmux didn't do it")
    return r.stdout.rstrip("\n") if r.returncode == 0 else ""


def chain(commands):
    """Several commands in one go, so nothing can come in between."""
    args = []
    for c in commands:
        args += ([";"] if args else []) + list(c)
    if args:
        tmux(*args, check=True)


class Session:
    def __init__(self, sid, made, name):
        self.id, self.made, self.name, self.tabs = sid, int(made or 0), name, []

    real = property(lambda self: [t for t in self.tabs if not t.notes])

    def busy(self):
        return list(dict.fromkeys(p["pane_current_command"] for t in self.real for p in t.panes if p["pane_current_command"] not in SHELLS))


class Tab:
    def __init__(self, f):
        self.id, self.n, self.active, self.notes = f["window_id"], f["window_index"], f["window_active"] == "1", f["@notes"] == "1"
        self.name = "notes" if self.notes else f["E:@tabname"] or "?"
        self.w, self.h, self.zoom, self.panes = int(f["window_width"]), int(f["window_height"]), f["window_zoomed_flag"] == "1", []


def look():
    """All sessions, the oldest first, with their tabs and splits."""
    out, tabs = {}, {}
    for line in tmux("list-panes", "-a", "-F", "\t".join("#{%s}" % f for f in FIELDS)).splitlines():
        part = line.split("\t", len(FIELDS) - 1)
        if len(part) < len(FIELDS):
            continue
        f = dict(zip(FIELDS, part))
        s = out.setdefault(f["session_id"], Session(f["session_id"], f["session_created"], f["session_name"]))
        t = tabs.get((s.id, f["window_id"]))
        if not t:
            t = tabs[s.id, f["window_id"]] = Tab(f)
            s.tabs.append(t)
        t.panes.append(f)
    return sorted(out.values(), key=lambda s: (s.made, int(s.id[1:])))


# --- what a terminal shows, as cells: (style, character) ---
@functools.lru_cache(4096)
def style(old, codes):
    """A style is (attributes, text colour, background, underline colour)."""
    attr, colour = set(old[0]), list(old[1:])
    p = codes.split(";")
    while p:
        c = p.pop(0)
        n = int(re.match(r"\d*", c).group() or 0)
        if n in (38, 48, 58):
            if ":" not in c:
                k = 4 if p and p[0] == "2" else 2
                c, p = ";".join([c] + p[:k]), p[k:]
            colour[(n - 38) // 10] = c
        elif n in (39, 49, 59):
            colour[(n - 39) // 10] = ""
        elif 30 <= n < 38 or 90 <= n < 98:
            colour[0] = c
        elif 40 <= n < 48 or 100 <= n < 108:
            colour[1] = c
        elif n == 0:
            attr, colour = set(), ["", "", ""]
        else:
            attr.add(c)
    return (tuple(sorted(attr)), *colour)


NONE = ((), "", "", "")
TOKEN = re.compile(r"\x1b\[([\d;:]*)m|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[\d;:?]*[A-Za-z]|\x1b.|[\x00-\x1f]|(.)", re.S)


@functools.lru_cache(8192)
def wide(ch):
    return 0 if unicodedata.combining(ch) or ch in "\u200d\ufe0e\ufe0f" else 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def parse(text, width, height):
    rows, now = [], NONE
    for line in text.split("\n")[:height]:
        row = []
        for m in TOKEN.finditer(line):
            if m.group(1) is not None:
                now = style(now, m.group(1))
            elif m.group(2):
                w = wide(m.group(2))
                if w:
                    row.append((now, m.group(2)))
                    if w == 2:
                        row.append((now, ""))
                elif row:
                    row[-1] = (row[-1][0], row[-1][1] + m.group(2))
        rows.append((row + [(NONE, " ")] * (width - len(row)))[:width])
    return rows + [[(NONE, " ")] * width for _ in range(height - len(rows))]


def view(tab, width, height):
    """The tab as it looks now: `height` lines with the end of what is in it."""
    line = (((), "38;2;80;73;69", "", ""))
    grid = [[(NONE, " ")] * tab.w for _ in range(tab.h)]
    last = 0
    for p in tab.panes:
        on = p["pane_active"] == "1"
        if tab.zoom and not on:
            continue
        x, y, w, h = (int(p[k]) for k in ("pane_left", "pane_top", "pane_width", "pane_height"))
        rows = parse(tmux("capture-pane", "-ep", "-t", p["pane_id"]), w, h)
        cx, cy = int(p["cursor_x"] or 0), int(p["cursor_y"] or 0)
        if on and p["cursor_flag"] == "1" and cy < h and cx < w:
            st, ch = rows[cy][cx]
            rows[cy][cx] = ((tuple({*st[0]} ^ {"7"}), *st[1:]), ch)
        for i, row in enumerate(rows):
            if y + i < tab.h:
                grid[y + i][x:x + w] = row
                if x + w < tab.w:
                    grid[y + i][x + w] = (line, "┃")
                if any(ch.strip() or st[2] or "7" in st[0] for st, ch in row):
                    last = max(last, y + i)
        if y + h < tab.h:
            grid[y + h][x:x + w] = [(line, "━")] * w
    top = max(0, last + 1 - height)
    out = []
    for row in grid[top:top + height]:
        row, s, now = row[:width], [], NONE
        if row and wide(row[-1][1][:1] or " ") == 2:
            row[-1] = (row[-1][0], " ")  # half of a wide character doesn't fit
        for st, ch in row:
            if st != now:
                s.append("\033[0" + "".join(";" + c for c in (*st[0], *st[1:]) if c) + "m")
                now = st
            s.append(ch)
        out.append("".join(s) + "\033[0m")
    return out + [""] * (height - len(out))


mix = lambda a, b, t: tuple(int(x + (y - x) * t) for x, y in zip(a, b))
rgb = lambda c, back=False: "%d;2;%d;%d;%d" % (48 if back else 38, *c)
paint = lambda text, c=FG, bold=False, back=None: f"\033[0{';1' if bold else ''};{rgb(c)}{';' + rgb(back, True) if back else ''}m{text}\033[0m"
cut = lambda text, n: text if len(text) <= n else text[: max(0, n - 1)] + "…"
many = lambda n, what: f"{n} {what}{'' if n == 1 else 's'}"
listed = lambda names: names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


class Picker:
    def __init__(self, client, pane, merge):
        self.client, self.pane = client, pane
        self.ask = None                 # merge | move | end | name | find: what the keys do now
        self.src = self.dst = self.one = None
        self.text = self.find = self.note = ""
        self.bad, self.quit, self.shown, self.spans, self.fresh = False, False, {}, {}, {}
        self.tab = {}                   # the tab you chose in each session
        self.off = 0
        self.read()
        last = tmux("display-message", "-p", "-c", client, "#{client_last_session}")
        other = [s for s in self.all if s.id != self.here]
        most = [s for s in other if s.name != KEEP] or other
        self.at = next((s.id for s in (most if merge else other) if s.name == last), most[0].id if most else self.here)
        self.resize()
        if merge:
            self.start("merge")

    # --- the sessions ---
    def read(self):
        self.all = look()
        self.windows = {}               # session: the processes of the windows that show it, without this one
        self.here = None
        self.size = ("", "")
        for line in tmux("list-clients", "-F", "#{client_name}\t#{session_id}\t#{client_pid}\t#{client_width}\t#{client_height}").splitlines():
            name, sid, pid, w, h = line.split("\t")
            if name == self.client:
                self.here, self.size = sid, (w, h)
            else:
                self.windows.setdefault(sid, []).append(int(pid))
        if not self.all:
            self.quit = True

    def get(self, sid):
        return next((s for s in self.all if s.id == sid), None)

    def listed(self):
        if self.ask in ("merge", "move"):
            return [s for s in self.all if s.id != self.src]
        words = self.find.lower().split()
        hay = lambda s: " ".join([s.name] + [t.name for t in s.tabs] + [p["pane_current_command"] + " " + p["pane_current_path"] for t in s.tabs for p in t.panes]).lower()
        return [s for s in self.all if all(w in hay(s) for w in words)]

    def chosen(self):
        """(session, tab) under the bar."""
        rows = self.listed()
        s = next((s for s in rows if s.id == self.at), rows[0] if rows else None)
        if not s:
            return None, None
        self.at = s.id
        return s, next((t for t in s.tabs if t.id == self.tab.get(s.id)), next((t for t in s.tabs if t.active), s.tabs[0]))

    def say(self, text, bad=False):
        self.note, self.bad = text, bad

    # --- what the keys do ---
    def go(self):
        s, t = self.chosen()
        if not s:
            return
        tmux("select-window", "-t", f"{s.id}:{t.id}")
        if s.id != self.here and not self.front(s):
            tmux("switch-client", "-c", self.client, "-t", s.id)
        self.quit = True

    def front(self, s):
        """It has its own window: bring that one to you, so that two windows don't show the same."""
        if not shutil.which("xdotool") or not os.environ.get("DISPLAY"):
            return False
        X = lambda *a: subprocess.run(["xdotool", *a], capture_output=True, text=True, timeout=3)
        try:
            for pid in self.windows.get(s.id, []):
                for _ in range(6):      # tmux, its shell, the terminal window
                    for w in X("search", "--pid", str(pid)).stdout.split():
                        if X("getwindowname", w).stdout.rstrip("\n").endswith(" - " + s.name):
                            return X("windowactivate", w).returncode == 0
                    pid = int(pathlib.Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
                    if pid <= 1:
                        break
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        return False

    def start(self, ask):
        """m or t: which session gets the tabs?"""
        s, t = self.chosen()
        if len(self.all) < 2:
            return self.say("There is only one session. n makes another one.")
        self.say("")
        one = t if ask == "move" else None
        if one and one.notes:
            return self.say("This tab stays where it is.")
        if not s.real:
            return self.say(f"There are no tabs in {s.name} to move.")
        if s.name == KEEP and (not one or len(s.real) < 2):
            if one:
                return self.say(f"{KEEP} is the window of your notes, so its last tab stays there.")
            s = self.get(self.here) if self.here != s.id else next(x for x in self.all if x.id != s.id)
            self.at = next(x.id for x in self.all if x.name == KEEP)
            self.say(f"{KEEP} is the window of your notes, so it stays: {s.name} goes into it.")
        else:
            self.at = self.here if self.here and self.here != s.id else next(x.id for x in self.all if x.id != s.id)
        self.ask, self.src, self.one = ask, s.id, one and one.id

    def merge(self):
        self.read()
        src, (dst, _) = self.get(self.src), self.chosen()
        tabs = [t for t in src.real if self.one in (None, t.id)] if src else []
        self.ask = None
        if not (tabs and dst):
            return self.say("Those tabs are gone.", True)
        whole = len(tabs) == len(src.real)
        if whole:
            if not self.notes(src):
                return self.say(f"The notes are still open in {src.name}. Close them there first (Ctrl+n), nothing was moved.", True)
            src = self.get(src.id)
        front = next((t.id for t in src.tabs if t.active), "")
        there = whole and src.id == self.here and dst.id in self.windows and self.front(dst)
        if whole:
            if src.id == self.here and not there:
                tmux("switch-client", "-c", self.client, "-t", dst.id)
            self.floating(src, dst)
        tmux("set", "-s", "@merged", "\t".join([src.id, dst.id, ",".join(t.id for t in tabs), front, src.name]))
        chain([["move-window", "-d", "-s", f"{src.id}:{t.id}", "-t", f"{dst.id}:"] for t in tabs])
        self.done(dst.id, tabs)
        self.say(f"Done: {many(len(tabs), 'tab')} from {src.name} {'is' if len(tabs) == 1 else 'are'} now in {dst.name}. Enter goes there, u undoes it.")

    def notes(self, s):
        """The notes save what you were writing and close, as soon as another tab is in front."""
        if not any(t.notes for t in s.tabs):
            return True
        self.say("The notes save and close ...")
        self.draw()
        tmux("select-window", "-t", f"{s.id}:{s.real[0].id}", ";", "run-shell", "-b", f"sh ~/.config/tmux/act.sh notesleft '{s.id}:'")
        end = time.time() + 5
        while time.time() < end:
            time.sleep(0.05)
            self.read()
            s = self.get(s.id)
            if not s or not any(t.notes for t in s.tabs):
                return bool(s)
        return False

    def floating(self, src, dst):
        """The floating terminal (Ctrl+\\) of the session that goes away moves too. Otherwise float.sh would end it."""
        sock, pid, _ = os.environ["TMUX"].rsplit(",", 2)
        env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "TMUX_PANE")}
        F = lambda *a: subprocess.run(["tmux", "-S", os.path.join(os.path.dirname(sock), "float"), *a], capture_output=True, text=True, env=env)
        a, b = (f"=f-{pid}-{s.id[1:]}" for s in (src, dst))
        if F("has-session", "-t", a).returncode:
            return
        if F("has-session", "-t", b).returncode:
            F("rename-session", "-t", a, b[1:])
        else:
            for w in F("list-windows", "-t", a, "-F", "#{window_id}").stdout.split():
                F("move-window", "-d", "-s", w, "-t", b + ":")

    def undo(self):
        part = tmux("show", "-sqv", "@merged").split("\t", 4)
        if len(part) < 5:
            return self.say("There is no merge to undo.")
        sid, into, ids, front, name = part
        dst, ids = self.get(into), ids.split(",")
        tabs = [t for t in dst.tabs if t.id in ids] if dst else []
        if not tabs:
            tmux("set", "-su", "@merged")
            return self.say("Those tabs are gone, so there is nothing to take apart.")
        if len(tabs) == len(dst.real):
            return self.say(f"Nothing else is left in {dst.name}, so there is nothing to take apart. r gives it another name.")
        temp = None
        if not self.get(sid):
            names, new, n = {s.name for s in self.all}, name, 2
            while new in names:
                new, n = f"{name}-{n}", n + 1
            sid, temp = tmux("new-session", "-d", "-P", "-F", "#{session_id} #{window_id}", "-x", str(dst.tabs[0].w), "-y", str(dst.tabs[0].h + 1), "-s", new, "exec cat", check=True).split()
        moves = [["move-window", "-d", "-s", f"{dst.id}:{t.id}", "-t", f"{sid}:"] for t in tabs]
        chain(moves + ([["kill-window", "-t", temp]] if temp else []) + ([["select-window", "-t", f"{sid}:{front}"]] if front in [t.id for t in tabs] else []))
        tmux("set", "-su", "@merged")
        self.done(sid, tabs)
        self.say(f"{self.get(sid).name} is its own session again.")

    def done(self, sid, tabs):
        self.read()
        self.at, self.tab[sid] = sid, tabs[0].id
        self.fresh = {t.id: time.time() for t in tabs}

    def end(self):
        s, self.ask = self.get(self.src), None
        if s and s.real and not self.notes(s):
            return self.say(f"The notes are still open in {s.name}. Close them there first (Ctrl+n), it isn't ended.", True)
        if s:
            tmux("kill-session", "-t", s.id)
            self.read()
            self.say(f"{s.name} is closed.")

    def rename(self):
        s, name, self.ask = self.get(self.src), re.sub(r"[.:\s]+", "-", self.text.strip()).strip("-"), None
        if not (s and name) or name == s.name:
            return
        if any(x.name == name for x in self.all):
            return self.say(f"There is already a session called {name}.", True)
        tmux("rename-session", "-t", s.id, "--", name)
        self.read()
        self.say(f"It's called {name} now.")

    def new(self):
        n = 1
        while any(s.name == f"term{n}" for s in self.all):
            n += 1
        size = ["-x", self.size[0], "-y", self.size[1]] if self.size[0] else []
        path = tmux("display-message", "-p", "-t", self.pane, "#{pane_current_path}") or os.path.expanduser("~")
        sid = tmux("new-session", "-d", "-P", "-F", "#{session_id}", "-s", f"term{n}", *size, "-c", path, check=True)
        tmux("switch-client", "-c", self.client, "-t", sid)
        self.quit = True

    def key(self, k):
        self.click(k)
        esc, enter = k in ("\x1b", "\x03", "\x14", "\x1b[116;6u", "\x1b[27;6;116~"), k in ("\r", "\n")
        if self.ask in ("name", "find"):
            old = self.text if self.ask == "name" else self.find
            new = old[:-1] if k == "\x7f" else "" if k == "\x15" else re.sub(r"\S*\s*$", "", old) if k in ("\b", "\x17") else old + k if len(k) == 1 and k.isprintable() else old
            if self.ask == "name":
                self.text = new
                if esc:
                    self.ask = None
                elif enter:
                    self.rename()
                return
            self.find = new
            if esc:
                self.ask, self.find = None, ""
                return
            words = new.lower().split()
            for x in self.listed() if words and new != old else []:  # the tab where it is
                hit = next((t for t in x.tabs if any(words[-1] in (t.name + " " + p["pane_current_command"]).lower() for p in t.panes)), None)
                if hit:
                    self.tab[x.id] = hit.id
            if enter:
                return self.go()
            if k not in ("\x1b[A", "\x1b[B", "\x1b[C", "\x1b[D"):
                return
        elif self.ask == "end":
            self.ask = "end" if k.startswith("\x1b[<") else self.ask
            if k in ("y", "Y"):
                self.end()
            elif not k.startswith("\x1b[<"):
                self.ask = None
            return
        elif self.ask:
            if esc or k == "q":
                self.ask, self.at = None, self.src
                return self.say("")
            if enter:
                return self.merge()
        elif esc or k == "q":
            self.quit = True
        elif enter:
            return self.go()
        elif k in "mt+" and k:
            return self.start("move" if k == "t" else "merge")
        elif k == "u":
            return self.undo()
        elif k == "n":
            return self.new()
        elif k == "/":
            self.ask = "find"
            return self.say("")
        elif k in ("r", "x"):
            s, _ = self.chosen()
            if k == "r" and s.name == KEEP:
                return self.say(f"{KEEP} keeps its name.")
            self.ask, self.src, self.text = "name" if k == "r" else "end", s.id, s.name
            return self.say("")
        step = {"\x1b[A": -1, "k": -1, "\x1b[Z": -1, "\x1b[B": 1, "j": 1, "\t": 1}.get(k)
        rows = [s.id for s in self.listed()]
        if step and rows:
            self.at = rows[(rows.index(self.at) + step) % len(rows)] if self.at in rows else rows[0]
        side = {"\x1b[D": -1, "h": -1, "\x1b[C": 1, "l": 1}.get(k)
        s, t = self.chosen()
        if side and s and self.ask not in ("merge", "move"):
            self.tab[s.id] = s.tabs[(s.tabs.index(t) + side) % len(s.tabs)].id
        if step or side:
            self.say("")

    def click(self, k):
        m = re.match(r"\x1b\[<(\d+);(\d+);(\d+)M", k)
        if not m or self.ask in ("name", "end"):
            return
        b, x, y = map(int, m.groups())
        if b in (64, 65):
            rows = [s.id for s in self.listed()]
            if self.at in rows:
                self.at = rows[min(len(rows) - 1, max(0, rows.index(self.at) + (1 if b == 65 else -1)))]
        elif b == 0 and (x <= self.side or self.low) and y - 1 in self.spans:
            sid, tid = self.spans[y - 1]
            same = self.at == sid and (tid is None or tid == self.tab.get(sid))
            self.at = sid
            if tid:
                self.tab[sid] = tid
            if same and not self.ask:   # a second click goes there
                self.go()

    # --- drawing ---
    def resize(self, *_):
        self.cols, self.rows = shutil.get_terminal_size()
        self.low = self.cols < 90       # a narrow window: what is in it comes below the list
        self.side = self.cols - 1 if self.low else min(44, self.cols // 3)
        self.shown = {}

    def left(self):
        """The list: (session, tab, text)."""
        out, now, w = [], time.time(), self.side - 1
        s, t = self.chosen()
        moving = self.ask in ("merge", "move")
        rows = self.all if moving else self.listed()
        full = sum(len(x.tabs) + 2 for x in rows) <= self.room
        for x in rows:
            on, from_ = s and x.id == s.id, moving and x.id == self.src
            colour = PURPLE if from_ else GREEN if on and moving else ORANGE if on else FG
            where = "you're here" if x.id == self.here else "in its own window" if x.id in self.windows else "in the background"
            if from_:
                where = "one tab goes" if self.one else "goes away"
            elif on and moving:
                where = "gets them"
            dot = "●" if x.id == self.here else "◐" if x.id in self.windows else "○"
            name = cut(x.name, w - len(where) - 6)
            gap = " " * (w - len(name) - len(where) - 5)
            back = GREY if on else None
            out.append((x.id, None, paint("▌" if on else " ", colour, back=back) + paint(f"{dot} ", GREEN if x.id == self.here else YELLOW if x.id in self.windows else DIM, back=back)
                        + paint(name, colour, True, back) + paint(gap + where + " ", mix(DIM, FG, .3) if on else DIM, back=back)))
            if full or on or from_:
                goes = [y for y in self.get(self.src).real if self.one in (None, y.id)] if moving and self.get(self.src) else []
                for y in x.tabs + (goes if on and moving else []):
                    new = on and moving and y in goes
                    c = GREEN if new else PURPLE if from_ and y in goes else ORANGE if on and not moving and y is t else DIM if not y.active else mix(DIM, FG, .6)
                    if y.id in self.fresh:
                        c = mix(GREEN, c, min(1, (now - self.fresh[y.id]) / 2.5))
                    mark = "+ " if new else "▸ " if on and not moving and y is t else "  "
                    extra = f"  {len(y.panes)} splits" if len(y.panes) > 1 else ""
                    out.append((x.id, y.id, paint("   " + mark + cut(f"{'' if new else y.n + '  '}{y.name}", w - 6 - len(extra)), c, on and not moving and y is t) + paint(extra, DIM)))
            if full:
                out.append((None, None, ""))
        return out

    def guide(self):
        """The keys, on as many lines as they need."""
        s, t = self.chosen()
        if self.ask == "name":
            return [paint(" New name: ", YELLOW, True) + paint(self.text) + paint("█", ORANGE), self.flow([("Enter", "save"), ("Esc", "cancel")])[0]]
        if self.ask == "end" and self.get(self.src):
            x = self.get(self.src)
            busy, own = x.busy(), " This window closes too." if x.id == self.here else " Its window closes too." if x.id in self.windows else ""
            text = f" End {x.name}?" + (f" {listed(busy)} {'is' if len(busy) == 1 else 'are'} running in it." if busy else "") + own
            return [paint(cut(text, self.cols - 1), RED, True), self.flow([("y", "end it"), ("any other key", "keep it")])[0]]
        head = []
        if self.ask in ("merge", "move") and self.get(self.src) and s:
            x = self.get(self.src)
            what = "This tab goes" if self.one else f"{many(len(x.real), 'tab')} of {x.name} {'goes' if len(x.real) == 1 else 'go'}"
            text = f" {what} into {s.name}. Everything keeps running."
            if not self.one or len(x.real) == 1:
                text += (" This window closes, you go on in the other one." if s.id in self.windows else "") if x.id == self.here else " Its own window closes." if x.id in self.windows else ""
            if self.note:
                head.append(paint(cut(" " + self.note, self.cols - 1), YELLOW))
            return head + [paint(cut(text, self.cols - 1), GREEN, True)] + self.flow([("↑ ↓", "into which one"), ("Enter", "merge" if not self.one else "move it"), ("Esc", "cancel")])
        if self.ask == "find":
            return [paint(" Find: ", YELLOW, True) + paint(self.find) + paint("█", ORANGE) + ("" if s else paint("   nothing found", DIM))] + self.flow([("↑ ↓", "choose"), ("Enter", "go there"), ("Esc", "all sessions")])
        if self.note:
            head.append(paint(cut(" " + self.note, self.cols - 1), RED if self.bad else GREEN))
        keys = [("Enter", "go to its window" if s and s.id in self.windows and s.id != self.here else "go there"), ("↑ ↓", "session"), ("← →", "tab"), ("m", "merge"), ("t", "move one tab"), ("n", "new"),
                ("r", "rename"), ("x", "end"), ("/", "find")] + ([("u", "undo merge")] if self.can_undo else []) + [("Esc", "close")]
        return head + self.flow(keys)

    def flow(self, keys):
        lines, used = [""], 0
        for a, b in keys:
            n = len(a) + len(b) + 4
            if used + n > self.cols - 1 and used:
                lines.append("")
                used = 0
            lines[-1] += " " + paint(a, YELLOW, True) + paint(f" {b}  ", DIM)
            used += n
        return lines

    def draw(self):
        self.can_undo = bool(tmux("show", "-sqv", "@merged"))
        guide = self.guide()
        height = self.rows - len(guide) - 1
        self.room = height
        s, t = self.chosen()
        rows = self.left()
        if self.low:
            self.room = min(len(rows), max(3, height // 2 - 1))
        here = next((i for i, r in enumerate(rows) if s and r[0] == s.id and (r[1] == t.id or r[1] is None and self.ask)), 0)
        self.off = max(0, min(max(self.off, here + 2 - self.room), max(0, here - 1), len(rows) - self.room))
        rows = rows[self.off:self.off + self.room]
        self.spans = {i: r[:2] for i, r in enumerate(rows) if r[0]}
        wide_, tall = (self.cols - 2, height - self.room - 1) if self.low else (self.cols - self.side - 3, height)
        right = []
        if s and tall > 1:
            path = next((p["pane_current_path"] for p in t.panes if p["pane_active"] == "1"), "")
            home = os.path.expanduser("~")
            path = "~" + path[len(home):] if (path + "/").startswith(home + "/") else path
            name = f"{s.name}  ›  {t.n} {t.name}"
            right = [paint(cut(name, wide_), YELLOW, True) + paint(cut("   " + path, max(0, wide_ - len(name))), DIM)] + view(t, wide_, tall - 1)
        elif not s:
            right = [paint("Nothing found.", DIM)]
        lines = []
        if self.low:
            lines = [r[2] for r in rows] + [""] * (self.room - len(rows)) + [paint("─" * self.cols, GREY)] + [" " + r for r in right]
        else:
            for y in range(height):
                lines.append((rows[y][2] if y < len(rows) else "") + f"\033[{self.side + 1}G" + paint("│ ", GREY) + (right[y] if y < len(right) else ""))
        lines = (lines + [""] * height)[:height] + [paint("─" * self.cols, GREY)] + guide
        out = []
        for y, line in enumerate(lines[:self.rows]):
            if self.shown.get(y) != line:
                self.shown[y] = line
                out.append(f"\033[{y + 1};1H\033[0m\033[2K{line}")
        if out:
            sys.stdout.write("\033[?2026h" + "".join(out) + "\033[?2026l")
            sys.stdout.flush()

    def run(self):
        while not self.quit:
            self.draw()
            self.fresh = {k: v for k, v in self.fresh.items() if time.time() - v < 2.6}
            if not select.select([0], [], [], 0.08 if self.fresh else 0.4)[0]:
                self.read()
                continue
            data = os.read(0, 4096).decode("utf-8", "ignore")
            if data == "\x1b" and select.select([0], [], [], 0.025)[0]:
                data += os.read(0, 4096).decode("utf-8", "ignore")
            if not data:
                return
            for k in re.findall(r"\x1b\[<[\d;]+[Mm]|\x1b\[[\d;]*[A-Za-z~]|\x1b|[^\x1b]", data):
                if self.quit:
                    break
                try:
                    self.key(k)
                except RuntimeError as e:
                    self.ask = None
                    self.read()
                    self.say(str(e), True)


def main():
    client, pane, merge = sys.argv[1], sys.argv[2], "merge" in sys.argv[3:]
    old = termios.tcgetattr(0)
    try:
        tty.setraw(0, termios.TCSANOW)
        sys.stdout.write("\033[?1049h\033[?25l\033[?7l\033[?1000h\033[?1006h\033[2J")
        app = Picker(client, pane, merge)
        signal.signal(signal.SIGWINCH, lambda *_: (sys.stdout.write("\033[2J"), app.resize()))
        app.run()
    finally:
        sys.stdout.write("\033[?1006l\033[?1000l\033[?7h\033[?25h\033[?1049l")
        sys.stdout.flush()
        termios.tcsetattr(0, termios.TCSADRAIN, old)


if __name__ == "__main__":
    main()
