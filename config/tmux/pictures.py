#!/usr/bin/env python3
"""Ctrl+b A: which pictures of the welcome card take turns, and how long each one stays. Remembered in pictures.json; lake.py reads it.
    pictures.py menu <client> [line]      the menu; it stays open while you choose
    pictures.py flip <place> | longer | shorter | next | time <45s, 2m, 1h, never>"""
import json, os, re, subprocess, sys, time

sys.dont_write_bytecode = True                         # this folder is a git repository
import lake

NAMES = {"lake": "Lake", "mountain": "Snowy mountain", "room": "Developer's room", "boat": "Fishing boat", "sea": "Blue sea"}
STEPS = (30, 60, 120, 180, 300, 600, 900, 1800, 3600, 0)                          # seconds; 0 = it never changes
ME = "python3 ~/.config/tmux/pictures.py"


def words(s):
    if not s:
        return "until you change it"
    n, unit = (s // 3600, "hour") if s % 3600 == 0 else (s // 60, "minute") if s % 60 == 0 else (s, "second") if s < 60 else (round(s / 60, 1), "minute")
    return f"{n} {unit}{'' if n == 1 else 's'}"


def seconds(text):
    """45s, 2m, 2 min, 1h, 1h30m, never; only a number = minutes. None = not a time."""
    text = text.lower().strip()
    if text in ("never", "off", "no", "0"):
        return 0
    parts = re.findall(r"(\d+(?:[.,]\d+)?)\s*([a-z]*)", text)
    if not parts or re.sub(r"(\d+(?:[.,]\d+)?)\s*([a-z]*)", "", text).strip():
        return None
    s = 0
    for n, unit in parts:
        k = 60 if not unit else {"s": 1, "m": 60, "h": 3600}.get(unit[0])
        if not k:
            return None
        s += float(n.replace(",", ".")) * k
    return int(min(86400, max(10, s)))


def save(picks, turn, at, start):
    with open(lake.PICS + ".new", "w") as f:
        json.dump({"picks": picks, "seconds": turn, "at": at, "start": round(start)}, f)
        f.write("\n")
    os.replace(f.name, lake.PICS)
    weather, hour, scene = lake.wanted()
    if scene:                                          # a place you typed (lake room) would hide what you choose here
        with open(lake.WANT) as f:
            want = json.load(f)
        want["scene"] = None
        with open(lake.WANT + ".new", "w") as f:
            json.dump(want, f)
        os.replace(f.name, lake.WANT)


def change(what, more):
    picks, turn, _, start = lake.chosen()
    now = time.time()
    here = lake.wanted()[2] or lake.scene_at(now)
    after = lambda who: next(p for i in range(1, len(lake.SCENES) + 1) if (p := lake.SCENES[(lake.SCENES.index(who) + i) % len(lake.SCENES)]) in picks)
    begun = now - (now - start) % turn if turn else now  # when the one you see now came
    if what == "flip":
        if more[0] in picks and len(picks) == 1:
            return "One picture has to stay"
        picks = [p for p in lake.SCENES if (p in picks) != (p == more[0])]
        save(picks, turn, here if here in picks else after(here), begun if here in picks else now)
    elif what == "next":
        if picks == [here]:
            return "Only one picture is chosen"
        save(picks, turn, after(here), now)
    else:
        if what == "time":
            new = seconds(" ".join(more))
            if new is None:
                return "That isn't a time. For example: 45s, 2m, 1h, never"
        else:
            long = [s or 1e9 for s in STEPS]
            old = turn or 1e9
            new = next((s for s in long if s > old), 1e9) if what == "longer" else next((s for s in reversed(long) if s < old), long[0])
            new = 0 if new == 1e9 else new
        save(picks, new, here if here in picks else after(here), now)


def theme():
    """The look of the terminal: bin/terminal-look."""
    try:
        with open(os.path.expanduser("~/.config/tmux/look.txt")) as f:
            return f.read().strip()
    except OSError:
        return "gruvbox"


def menu(client, line="0"):
    picks, turn, _, _ = lake.chosen()
    items, go = [], lambda what, n: f"run-shell \"{ME} {what} ; {ME} menu '{client}' {n}\""
    for n, p in enumerate(lake.SCENES):
        items += [f"{'✓' if p in picks else ' '} {NAMES.get(p, p)}", str(n + 1), go(f"flip {p}", n)]
    n = len(lake.SCENES) + 1
    items += ["", f"-#[fg=#fabd2f]Each stays {words(turn)}" if len(picks) > 1 else "-#[fg=#fabd2f]Always this one", "", ""]
    items += ["Longer", "+", go("longer", n + 1), "Shorter", "-", go("shorter", n + 2),
              "Type a time ...", "t", f"command-prompt -p \"How long does each one stay? For example 45s or 2m or 1h or never:\" {{ run-shell \"{ME} time '%%' ; {ME} menu '{client}' {n + 3}\" }}",
              "", "Next picture now", "n", go("next", n + 5), "", "-#[fg=#fabd2f]Look", "", ""]
    look = theme()
    for k, (name, words_) in enumerate((("violet", "Violet, simple lines"), ("red", "Red, simple lines"), ("blue", "Blue, simple lines"), ("gruvbox", "Gruvbox"))):
        items += [f"{'✓' if look == name else ' '} {words_}", "vrbg"[k], f"run-shell -b '~/.local/bin/terminal-look {name}'"]
    items += ["", "Back", "BSpace", "source-file ~/.config/tmux/menus/main.conf"]
    subprocess.run(["tmux", "display-menu", "-c", client, "-x", "C", "-y", "C", "-C", line, "-T", "#[align=centre,fg=#fabd2f,bold] pictures ", *items])


if __name__ == "__main__":
    args = sys.argv[1:] or ["menu", ""]
    if args[0] == "menu":
        menu(args[1] if len(args) > 1 and args[1] else subprocess.run(["tmux", "display-message", "-p", "#{client_name}"], capture_output=True, text=True).stdout.strip(), *args[2:3])
    elif args[0] in ("flip", "next", "longer", "shorter", "time"):
        said = change(args[0], args[1:])
        if said:
            subprocess.run(["tmux", "display-message", "-d", "3000", said])
    else:
        sys.exit(__doc__)
