#!/usr/bin/env python3
"""The cheatsheet: topics on the left, their shortcuts on the right.   cheat.py [vim|tmux|any word]
Type anything and it searches all sheets at once, also with other words for the same thing (SAME below).
→ goes to the lines, Enter puts a star on one: it comes in Favorites, the first topic (favorites.txt, also on your other computers).
Sheets: cheatsheet.txt (shortcuts), vim.txt (vim mode), tmux-commands.txt."""
import os, pathlib, re, select, shutil, signal, sys, termios, textwrap, time, tty

HERE = pathlib.Path(__file__).resolve().parent
SHEETS = [("Shortcuts", "cheatsheet.txt"), ("Vim mode", "vim.txt"), ("tmux commands", "tmux-commands.txt")]
SAME = [set(g.split()) for g in (  # a word finds the others in its line too
    "close quit exit end kill stop leave", "open start launch new create", "copy yank select clipboard", "paste put", "find search look fuzzy",
    "move go jump switch focus next previous", "folder directory cd mkdir project projects", "clear clean empty header", "picture pictures animation animations video lake rotate", "split pane beside below", "merge join combine bring", "session sessions window windows", "tab window", "note notes todo task reminder",
    "history past closed again earlier reopen restore back", "delete remove trash", "resize bigger smaller size zoom", "help cheatsheet shortcut shortcuts keys",
    "theme colour color look glass blur transparent", "undo restore back", "rename name label labels", "sync synchronize github", "scroll output up")]
BOX = [(254, 128, 25), (250, 189, 47), (184, 187, 38), (142, 192, 124), (131, 165, 152), (211, 134, 155)]
BG, FG, DIM, KEYC, PROSE = (40, 40, 40), (189, 174, 147), (124, 111, 100), (235, 219, 178), (168, 153, 132)
ORANGE, YELLOW, GREY = (254, 128, 25), (250, 189, 47), (102, 92, 84)


def load(file):
    out = []
    for line in (HERE / file).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            out.append((line[3:], []))
        elif line.startswith("> ") and out:
            out[-1][1].append((None, line[2:]))
        elif " | " in line and not line.startswith("# ") and out:
            out[-1][1].append(tuple(p.strip() for p in line.rsplit(" | ", 1)))
    return out


STARS = HERE / "favorites.txt"  # one a line: topic | keys


def starred():
    """The favorites that still exist, in the order you chose them: [(topic, row)]"""
    try:
        lines = [x.split(" | ", 1) for x in STARS.read_text(encoding="utf-8").splitlines() if " | " in x]
    except OSError:
        return []
    out = []
    for title, key in lines:
        found = [(t, r) for t in TOPICS for r in t[2] if r[0] == key]      # a topic can get another name
        best = next((f for f in found if f[0][1] == title), found[0] if found else None)
        if best and best not in out:
            out.append(best)
    return out


def star(topic, row):
    """On or off. Lines that this computer doesn't know stay in the file."""
    on = (topic, row) in starred()
    lines = STARS.read_text(encoding="utf-8").splitlines() if STARS.exists() else []
    if on:
        gone = f"{topic[1]} | {row[0]}"
        lines = [x for x in lines if x != gone] if gone in lines else [x for x in lines if x.split(" | ", 1)[-1] != row[0]]
    else:
        lines.append(f"{topic[1]} | {row[0]}")
    part = STARS.with_suffix(".part")
    part.write_text("".join(x + "\n" for x in lines), encoding="utf-8")
    part.replace(STARS)
    return not on


TOPICS = [(sheet, title, rows, BOX[i % len(BOX)]) for sheet, file in SHEETS for i, (title, rows) in enumerate(load(file))]


def squeeze(text):  # "ctrl n", "ctrl+n" and "^b" / "ctrl+b" are the same key
    return re.sub(r"\^b", "ctrl+b", text.lower()).replace("ctrl+", "ctrl ").replace("alt+", "alt ").replace("shift+", "shift ").replace("super+", "super ")


def score(word, key, text, title):
    """How well one word fits a line: 0 = not at all."""
    words = re.findall(r"\w+", text)
    if word in words or word in key.split():
        return 10
    if any(w.startswith(word) for w in words):
        return 8
    if len(word) > 2:
        for group in SAME:
            if word in group or len(word) > 3 and any(g.startswith(word) for g in group):
                if group & set(words):
                    return 6
    if word in key or len(word) > 2 and word in text:
        return 4
    if len(word) > 2 and word in title:
        return 3
    return 0


def search(query):
    """[(topic, row)], the best first. Every word has to fit."""
    words = squeeze(query).split()
    if len(words) == 2 and words[0] in ("ctrl", "alt", "shift", "super"):  # a key: only that key
        words = [" ".join(words)]
    found = []
    for n, topic in enumerate(TOPICS):
        for m, row in enumerate(topic[2]):
            if row[0] is None:
                continue
            key, text, title = squeeze(row[0]), row[1].lower(), topic[1].lower()
            points = [(10 if (w + " ") in key + " " else 0) if " " in w else score(w, key, text, title) for w in words]
            if points and all(points):
                late = [s for s, _ in SHEETS].index(topic[0]) * 2  # the shortcuts before the commands to type
                found.append((late - sum(points) / len(points), n, m))
    seen, out = set(), []
    for _, n, m in sorted(found):
        row = TOPICS[n][2][m]
        if (row[0], row[1]) not in seen:
            seen.add((row[0], row[1]))
            out.append((TOPICS[n], row))
    return out


mix = lambda a, b, t: tuple(int(x + (y - x) * t) for x, y in zip(a, b))
rgb = lambda c: "38;2;%d;%d;%d" % c


def paint(cells, fade=1.0, glint=-9):
    """Cells to text. fade 0..1 brings it in, glint is the x of a bright spot."""
    out, last = [], None
    for x, (ch, c, bold) in enumerate(cells):
        if fade < 1:
            c = mix(BG, c, fade)
        d = abs(x - glint)
        if d < 6:
            c = mix(c, (255, 255, 240), (1 - d / 6) * 0.8)
        style = ("0;1;48;2;80;73;69;" if bold == 2 else "0;1;" if bold else "0;") + rgb(c)
        if style != last:
            out.append(f"\033[{style}m")
            last = style
        out.append(ch)
    return "".join(out) + "\033[0m"


def cells(*parts):
    return [(ch, colour, bold) for text, colour, bold in parts for ch in text]


def cut(text, n):
    return text if len(text) <= n else text[: max(0, n - 1)] + "…"


def body(rows, width, query="", tags=False, stars=(), spots=None):
    """The right side: lines of cells. rows = [(topic, (key, text))]. spots gets the number of the row in each line."""
    spots = [] if spots is None else spots
    keyw = min(max([len(k) for _, (k, _) in rows if k] + [10]) + 3, max(16, int(width * 0.5)))
    words, out = [w for w in query.lower().split() if w], []
    for number, (topic, (key, text)) in enumerate(rows):
        spots += [None] * (len(out) - len(spots))
        if key is None:
            for t in textwrap.wrap(text, width - 2):
                out.append(cells((t, PROSE, 0)))
            out.append([])
            continue
        tag = f"{topic[1]}" if tags else ""
        room = width - keyw - (min(len(tag), 26) + 3 if tag else 0)
        spots.append(number)
        if stars and (topic, (key, text)) in stars:
            room -= 2
            text = cut(text, room) + " ★"
            room += 2
        line = cells((cut(key, keyw - 1).ljust(keyw), topic[3] if tags else KEYC, 1), (cut(text, room).ljust(room), FG, 0))
        low = "".join(ch.lower() for ch, *_ in line)
        for w in words:
            for m in re.finditer(re.escape(w), low):
                for p in range(*m.span()):
                    line[p] = (line[p][0], YELLOW, 2)
        line = [(ch, YELLOW, 1) if ch == "★" else (ch, c, b) for ch, c, b in line]
        out.append(line + (cells(("   " + cut(tag, 26), DIM, 0)) if tag else []))
    while out and not out[-1]:
        out.pop()
    return out


def plain(topics, query, cols):
    color = sys.stdout.isatty()
    show = lambda line: print((paint(line) if color else "".join(c[0] for c in line)).rstrip())
    if query:
        for line in body(search(query), cols, query, True):
            show(line)
        return
    for t in topics:
        show(cells((f"\n{t[1]}", t[3], 1)))
        for line in body([(t, r) for r in t[2]], cols):
            show(line)


class App:
    def __init__(self, topic=0, query=""):
        self.topic, self.query, self.quit = topic, query, False
        self.at, self.inside = 0, False  # the chosen line at the right, and whether the arrows are there
        self.said = ""
        self.off = self.left_off = 0
        self.shown, self.spans = {}, {}
        self.touched = time.time()
        self.resize()

    def resize(self, *_):
        self.cols, self.rows = shutil.get_terminal_size()
        self.shown = {}
        self.side = 0 if self.cols < 70 else min(34, max(len(t[1]) for t in TOPICS) + 6)
        self.marks = starred()
        self.all = [("Shortcuts", "★ Favorites", [r for _, r in self.marks], YELLOW)] + TOPICS
        self.view = max(1, self.rows - 5)
        self.fill()

    def fill(self):
        width = self.cols - self.side - 5
        self.found = search(self.query) if self.query.strip() else []
        self.spots = []
        if self.query.strip():
            self.items = self.found
            self.lines = body(self.found, width, self.query, width > 60, self.marks, self.spots)
        else:
            t = self.all[self.topic]
            self.items = self.marks if self.topic == 0 else [(t, r) for r in t[2]]
            head = [cells((t[1], t[3], 1), (f"   {t[0]}" if self.topic else "", DIM, 0)), []]
            self.lines = head + body(self.items, width, "", self.topic == 0 and width > 60, () if self.topic == 0 else self.marks, self.spots)
            self.spots = [None, None] + self.spots
            if not self.items:
                self.lines += [cells((x, PROSE, 0)) for x in textwrap.wrap("Nothing here yet. In any topic: → goes to the shortcuts, ↑ ↓ choose one, Enter puts a ★ on it. It works in a search too.", width - 2)]
        self.spots += [None] * (len(self.lines) - len(self.spots))
        self.off, self.at = 0, 0
        self.born = time.time()

    def move(self, by):
        """The bright line, among those with a shortcut."""
        n = sum(1 for _, r in self.items if r[0] is not None)
        self.at = min(max(0, self.at + by), max(0, n - 1))
        y = self.line()
        if y is not None:
            self.off = max(0, min(max(self.off, y - self.view + 2), y - 1 if self.at else 0))

    def line(self):
        """Where the chosen shortcut is. None = the arrows are at the left."""
        lines = [y for y, n in enumerate(self.spots) if n is not None]
        return lines[self.at] if (self.inside or self.query.strip()) and self.at < len(lines) else None

    def toggle(self):
        y = self.line()
        if y is None:
            return
        topic, row = self.items[self.spots[y]]
        try:
            on = star(topic, row)
        except OSError:
            self.said = "favorites.txt can't be written."
            return
        at, off = self.at, self.off
        self.resize()
        self.at, self.off, self.born = at, off, 0
        self.move(0)
        self.said = f"★ {row[0]} is in your favorites" if on else f"{row[0]} is no favorite any more"

    def scroll(self, by):
        self.off = min(max(0, self.off + by), max(0, len(self.lines) - self.view))

    def go(self, by):
        self.topic, self.query, self.inside = (self.topic + by) % len(self.all), "", False
        self.fill()

    # --- drawing ---
    def put(self, y, s):
        if self.shown.get(y) != s:
            self.shown[y] = s
            self.buf.append(f"\033[{y + 1};1H{s}\033[K")

    def topics(self):
        """The left side: headings and topics, scrolled so that the chosen one is visible."""
        out, last, here = [], None, 0
        for i, (sheet, title, _, colour) in enumerate(self.all):
            if sheet != last:
                if last:
                    out.append((None, []))
                out.append((None, cells((sheet, DIM, 0))))
                last = sheet
            on = i == self.topic and not self.query
            here = len(out) if i == self.topic else here
            out.append((i, cells(("▌ " if on else "  ", colour, 1), (cut(title, self.side - 3), colour if on else FG, on))))
        self.left_off = min(max(self.left_off, here - self.view + 2, 0), max(0, here - 1), max(0, len(out) - self.view))
        return out[self.left_off:]

    def draw(self):
        now, self.buf = time.time(), []
        w = self.cols - 4
        c = ORANGE if self.query or now - self.touched < 12 else GREY
        g = (now * 40) % (w + 60) - 6 if now - self.touched < 12 and not self.query else -9
        hint = [] if self.query else cells(("type what you want to do: close, copy, split ...", DIM, 0))
        count = f"{len(self.found)} found " if self.query else ""
        line = cells(("│ ", c, 0), (self.query[-(w - 20):], YELLOW, 1), ("█", c, 0)) + ([(" ", DIM, 0)] + hint if hint else [])
        line = line[: w - len(count)]
        line += cells((" " * (w - len(line) - len(count)), DIM, 0), (count, DIM, 0), ("│", c, 0))
        self.put(0, " " + paint(cells(("╭" + "─" * (w - 1) + "╮", c, 0)), 1, g))
        self.put(1, " " + paint(line, 1, g if g > 60 else -9))
        self.put(2, " " + paint(cells(("╰" + "─" * (w - 1) + "╯", c, 0)), 1, g))
        left, age = self.topics() if self.side else [], now - self.born
        self.spans, here = {}, self.line()
        for y in range(self.view):
            s, x = " ", 1
            if self.side:
                i, part = left[y] if y < len(left) else (None, [])
                if i is not None:
                    self.spans[y + 4] = i
                part = part + cells((" " * (self.side - len(part)), DIM, 0), ("│ ", GREY, 0))
                s += paint(part)
            if y + self.off < len(self.lines):
                line = self.lines[y + self.off]
                if y + self.off == here:
                    line = [(ch, c, 2) for ch, c, _ in line]
                t = 1 if self.query else min(1, max(0, (age - y * 0.012) / 0.16))
                if t > 0:
                    s += paint(line, t, t * (len(line) + 12) - 6 if t < 1 else -9)
            elif y == 0 and not self.lines:
                s += f"\033[{rgb(DIM)}mNothing for \"{self.query}\". Try another word, or Esc.\033[0m"
            self.put(y + 3, s)
        k = lambda a, b: f"\033[1;{rgb(YELLOW)}m{a}\033[0;{rgb(DIM)}m {b}   "
        mine = here is not None and self.items[self.spots[here]] in self.marks
        s = (k("Esc", "clear") if self.query else k("Esc", "back to the topics")) + k("↑ ↓", "choose") + k("Enter", "remove the ★" if mine else "★ favorite") if here is not None else \
            k("Esc", "clear") if self.query else k("Esc", "close") + k("↑ ↓", "topics") + k("→", "choose a favorite" if self.cols > 90 else "lines")
        if self.said:
            s += f"\033[1;{rgb(BOX[2])}m{self.said}   "
        more = len(self.lines) - self.view
        if more > 0:
            s += k("PgUp PgDn", "scroll") + f"{more - self.off} more below" * (more > self.off)
        elif not self.query and self.cols > 110 and here is None and not self.said:
            s += "   ^b x  means: press Ctrl+b, let go, then press x"
        self.put(self.rows - 1, " " + s + "\033[0m")
        if self.buf:
            sys.stdout.write("\033[?2026h" + "".join(self.buf) + "\033[?2026l")
            sys.stdout.flush()

    # --- keys ---
    def key(self, k):
        self.said = ""
        page, m = self.view - 2, re.match(r"\x1b\[<(\d+);(\d+);(\d+)M", k)
        if m:
            b, x, y = map(int, m.groups())
            left = self.side and x <= self.side
            if b in (64, 65):
                self.go(-1 if b == 64 else 1) if left and not self.query else self.scroll(-3 if b == 64 else 3)
            elif b == 0 and left and y in self.spans:
                self.topic, self.query, self.inside = self.spans[y], "", False
                self.fill()
            elif b == 0 and 3 < y <= 3 + self.view and y - 4 + self.off < len(self.spots) and self.spots[y - 4 + self.off] is not None:
                n = sum(1 for s in self.spots[: y - 4 + self.off] if s is not None)
                again, self.inside, self.at = self.line() == y - 4 + self.off, True, n
                if again:                # a second click
                    self.toggle()
        elif k == "\x1b":
            if self.query or self.inside:
                self.query, self.inside = "", False
                self.fill()
            else:
                self.quit = True
        elif k == "\x03":
            self.quit = True
        elif k in ("\x7f", "\b", "\x15", "\x17", "\x1b[127;5u"):
            self.query = self.query[:-1] if k == "\x7f" else "" if k == "\x15" else re.sub(r"\S*\s*$", "", self.query)
            self.fill()
        elif k == "\x1b[C" or k == "\r" and self.line() is None:
            self.inside = any(n is not None for n in self.spots)
            self.move(0)
        elif k == "\x1b[D" and not self.query:
            self.inside = False
        elif k == "\r":
            self.toggle()
        elif k in ("\x1b[B", "\t", "\x0e", "\n", "\x1b[9;5u"):
            self.move(1) if self.query or self.inside else self.go(1)
        elif k in ("\x1b[A", "\x1b[Z", "\x10", "\x0b", "\x1b[9;6u"):
            self.move(-1) if self.query or self.inside else self.go(-1)
        elif k in ("\x1b[6~", "\x04"):
            self.scroll(page)
        elif k in ("\x1b[5~",):
            self.scroll(-page)
        elif k in ("\x1b[H", "\x1b[F"):
            self.scroll(-9999 if k == "\x1b[H" else 9999)
        elif len(k) == 1 and k.isprintable() and (self.query or k not in " /"):  # `/` was the search key: it still does no harm
            self.query += k
            self.inside = False
            self.fill()

    def run(self):
        while not self.quit:
            self.draw()
            now = time.time()
            wait = 0.02 if now - self.born < 0.8 and not self.query else 0.05 if now - self.touched < 12 and not self.query else 3600
            if not select.select([0], [], [], wait)[0]:
                continue
            data = os.read(0, 4096).decode("utf-8", "ignore")
            if data == "\x1b" and select.select([0], [], [], 0.025)[0]:
                data += os.read(0, 4096).decode("utf-8", "ignore")
            if not data:
                return
            self.touched = time.time()
            for k in re.findall(r"\x1b\[<[\d;]+[Mm]|\x1b\[[\d;]*[A-Za-z~]|\x1b|[^\x1b]", data):
                self.key(k)


def main():
    want = " ".join(sys.argv[1:]).strip()
    names = [s.lower() for s, _ in SHEETS]
    sheet = next((i for i, n in enumerate(names) if want and n.startswith(want.lower())), None)
    if want and sheet is None:
        query, topics = want, TOPICS
    else:
        query, topics = "", [t for t in TOPICS if t[0] == SHEETS[sheet or 0][0]]
    if not (sys.stdout.isatty() and sys.stdin.isatty()):
        return plain(topics, query, shutil.get_terminal_size().columns)
    old = termios.tcgetattr(0)
    try:
        tty.setraw(0, termios.TCSANOW)
        sys.stdout.write("\033[?1049h\033[?25l\033[?7l\033[?1000h\033[?1006h\033[2J")
        app = App(0 if not want and starred() else TOPICS.index(topics[0]) + 1, query)
        signal.signal(signal.SIGWINCH, lambda *_: (sys.stdout.write("\033[2J"), app.resize(), app.draw()))
        app.run()
    finally:
        sys.stdout.write("\033[?1006l\033[?1000l\033[?7h\033[?25h\033[?1049l")
        sys.stdout.flush()
        termios.tcsetattr(0, termios.TCSADRAIN, old)


if __name__ == "__main__":
    main()
