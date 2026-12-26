#!/usr/bin/env python3
"""Welcome card: a lake, a snowy mountain, a room or a boat beside the facts of this computer. The sky follows the time of day, and the weather changes every few minutes.
In kitty it is a moving picture: this program only makes room for it, and lake.py paints. Elsewhere it is a still one, made here of
small blocks and ASCII signs. `set -Ux NO_ANIM 1` = always the still one.
  greet.py [place] [weather] [hour]     look at one, for example: room storm 22. All of them: see SCENES and WEATHER in lake.py.
  auto = back to normal
  greet.py --fit                the terminal has another size now: print the card again if it needs another form"""
import fcntl, importlib.util, json, math, os, random, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
sys.dont_write_bytecode = True                       # this folder is a git repository
import lake

H = 15                                               # height in lines. A character shows 2 x 3 points in two colours, or one ASCII sign
PH, SHORE = 3 * H, 28                                # points from top to bottom, and where the water begins
GAP = 3
ROW = [0x305, 0x30D, 0x30E, 0x310, 0x312, 0x33D, 0x33E, 0x33F, 0x346, 0x34A, 0x34B, 0x34C, 0x350, 0x351, 0x352]       # how kitty counts lines
SAME = {"wind": "clouds", "rainbow": "clear", "aurora": "clear", "stars": "clear", "fireflies": "clear"}               # not in the still one
WEATHER = {  # how much cloud, how grey, how dark
    "clear": (0.18, 0.00, 0.00), "clouds": (0.52, 0.18, 0.05), "rain": (0.72, 0.50, 0.24),
    "storm": (0.88, 0.62, 0.42), "snow": (0.66, 0.45, 0.02), "fog": (0.40, 0.42, 0.08)}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    if t <= 0:
        return a
    if t >= 1:
        return b
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


# the sky from top to horizon, then the light of the sun, at some hours; in between it blends
NIGHT = ("1d2021", "222729", "2a3438", "3a4a50"), "a89984"
DAY = ("3f6f7a", "5d8d92", "8fae9c", "d5c4a1"), "fbf1c7"
SKIES = [(0, NIGHT), (5.5, NIGHT), (7, (("3c3836", "6d4f5e", "c47a72", "f2b65a"), "fabd2f")), (9.5, DAY), (14.5, DAY),
         (16.5, (("33302f", "7c4a3a", "d65d0e", "fabd2f"), "fe8019")), (18, (("282828", "4a3440", "8f4a4a", "d08040"), "d65d0e")), (19.5, NIGHT), (24, NIGHT)]
SKIES = [(h, [rgb(c) for c in sky] + [rgb(light)]) for h, (sky, light) in SKIES]
CREAM, YELLOW, BLACK, BONE = rgb("fbf1c7"), rgb("fabd2f"), rgb("1a1c1d"), rgb("d5c4a1")
_seed = random.Random(7)
DICE = [_seed.random() for _ in range(1024)]


def dice(n):
    return DICE[int(n) & 1023]


def smooth(x):
    i = math.floor(x)
    f = x - i
    f *= f * (3 - 2 * f)
    return DICE[i & 1023] * (1 - f) + DICE[(i + 1) & 1023] * f


def cloudy(x, y):
    """A soft field between 0 and 1."""
    total, size = 0.0, 0.58
    for step in range(3):
        j = math.floor(y)
        f = y - j
        f *= f * (3 - 2 * f)
        total += size * (smooth(x + j * 157.0) * (1 - f) + smooth(x + (j + 1) * 157.0) * f)
        x, y, size = x * 2.1 + 31.7, y * 2.1 + 11.3, size * 0.48
    return total


class Lake:
    def __init__(self, w, weather, hour):
        self.w, self.pw, self.weather = w, 2 * w, weather
        self.cover, grey, dark = WEATHER[weather]
        i = next(i for i in range(1, len(SKIES)) if hour <= SKIES[i][0])
        (h0, a), (h1, b) = SKIES[i - 1], SKIES[i]
        tones = [mix(p, q, (hour - h0) / (h1 - h0)) for p, q in zip(a, b)]
        self.day = max(0.0, min(1.0, 1 - abs(hour - 12.4) / 6.4 + 0.25)) if 5.5 < hour < 19.5 else 0.0      # 0 = night
        self.night = hour < 6 or hour > 18.4
        def dull(c):
            m = (c[0] + c[1] + c[2]) / 3
            return mix(mix(c, (m * 1.02, m, m * 0.96), grey), BLACK, dark)
        self.sky = [dull(c) for c in tones[:4]]
        self.light = mix(tones[4], dull(tones[4]), 0.6)
        if self.night:
            self.sx, self.sy, self.r = self.pw * 0.70, 7.0, 3.4
        else:
            u = (hour - 6) / 12.4
            self.sx, self.sy, self.r = self.pw * (0.30 + 0.34 * u), SHORE - 3.0 - 21 * math.sin(math.pi * max(0, min(1, u))), 4.6
        self.bright = {"clear": 1, "clouds": 0.75, "fog": 0.35, "snow": 0.3, "rain": 0.12, "storm": 0}[weather]
        self.ground()
        self.sky_at = self.above = self.upper = None

    def ground(self):
        """Mountains, hills, firs and the hut. They stand still, so they are made once."""
        pw, snow, land = self.pw, self.weather == "snow", {}
        air, low = self.sky[3], 0.35 + 0.65 * max(self.day, 0.12)
        far = [2 + 17 * max(0, 1 - abs(x / pw - 0.17) / 0.20) + 13 * max(0, 1 - abs(x / pw - 0.40) / 0.15) + 14 * max(0, 1 - abs(x / pw - 0.90) / 0.17) + 3.4 * smooth(x / 5) + 1.6 * smooth(x / 1.9 + 70) for x in range(pw + 1)]
        mid = [3.0 + 3.2 * math.sin(x / pw * 5.4 + 2.2) + 2.4 * smooth(x / 7 + 300) + 1.5 * dice(x + 500) * (x % 2) for x in range(pw)]
        bank = [max(0.0, 3.4 - x * 0.12, 3.6 - (pw - 1 - x) * 0.105) + 0.8 * smooth(x / 3 + 90) * (x < pw * 0.26 or x > pw * 0.70) for x in range(pw)]
        far = [min(f, 20) for f in far]
        for x in range(pw):
            for y in range(SHORE):
                up = SHORE - y
                if bank[x] >= up:
                    c = mix(rgb("2b2a26"), rgb("4a4a30"), 0.6 * dice(x * 3 + y) * low)
                    c = mix(c, CREAM, 0.62 * low) if snow and bank[x] - up < 1.6 else c
                elif mid[x] >= up:
                    c = mix(mix(BLACK, rgb("4f6247"), low * (0.62 + 0.38 * dice(x * 7 + y * 13))), air, 0.20)
                    c = mix(c, CREAM, 0.38 * low) if snow and dice(x * 5 + y * 3) > 0.4 else c
                elif far[x] >= up:
                    lit = (far[x + 1] - far[x]) * (1 if self.sx > x else -1) < 0.15       # the slope that looks at the sun
                    c = mix(mix(BLACK, rgb("8f6f86") if lit else rgb("54495a"), low), air, 0.24)
                    if up > (6 if snow else 11.5) + 3 * dice(x // 2 + 9) and up > far[x] - 8:
                        c = mix(c, CREAM, (0.72 if lit else 0.34) * low)
                    elif dice(x * 11 + y * 29) > 0.8:
                        c = mix(c, BLACK, 0.18)
                else:
                    continue
                land[x, y] = c
        firs = [(0.015, 17), (0.05, 23), (0.085, 15), (0.12, 19), (0.155, 12), (0.19, 14), (0.225, 8), (0.265, 6), (0.80, 7), (0.835, 11), (0.90, 14), (0.935, 20), (0.97, 25), (0.995, 16)]
        for n, (u, tall) in enumerate(firs):
            x0 = round(u * pw)
            foot = SHORE - max(0, int(bank[max(0, min(pw - 1, x0))]) - 1)
            for d in range(tall):                      # from the tip down: every few points a wider branch
                half = 0.3 + d * 0.21 + (d % 4) * 0.52
                for x in range(math.ceil(x0 - half), math.floor(x0 + half) + 1):
                    y = foot - tall + d
                    if 0 <= x < pw and 0 <= y < SHORE:
                        c = mix(BLACK, rgb("3d4a36") if (n + x) % 2 else rgb("2c382d"), low * (1 if (x < x0) == (self.sx < x) else 0.55))
                        land[x, y] = mix(c, CREAM, 0.72 * low) if snow and d % 4 == 3 and dice(x + d * 17) > 0.3 else c
        x0 = round(0.735 * pw)                         # the hut, with a light in its window when it gets dark
        self.hut = x0
        ground = SHORE - 1
        for dx in range(8):
            for dy in range(4):
                land[x0 + dx, ground - dy] = mix(BLACK, rgb("7c4f35") if dy % 2 else rgb("633f2c"), low)
        for dy, (a, b) in enumerate([(-1, 9), (0, 8), (1, 7), (2, 6)]):
            for dx in range(a, b):
                land[x0 + dx, ground - 4 - dy] = mix(BLACK, CREAM, 0.8 * low) if snow else mix(BLACK, rgb("9d3b2a"), low)
        warm = YELLOW if self.day < 0.55 or self.weather in ("storm", "rain", "fog") else rgb("4a4a45")
        for dx, dy in ((4, 1), (5, 1), (4, 2), (5, 2)):
            land[x0 + dx, ground - dy] = warm
        for dx in range(-9, 0):                        # its jetty
            land[x0 + dx, SHORE - 1] = mix(BLACK, rgb("a07850"), low)
        self.land = land

    def high(self, t):
        """Everything above the water as points: sky, sun or moon, stars, clouds, then the land in front."""
        rows, sky, cover = [], self.sky, self.cover
        cx = t * 0.012
        dark_cloud, light_cloud = mix(sky[0], BLACK, 0.25), mix(mix(sky[3], sky[2], 0.45), CREAM, 0.30 * self.day + 0.05)
        if self.weather in ("rain", "storm"):
            light_cloud = mix(sky[1], BONE, 0.10)
        for y in range(SHORE):
            row, p = [], y / (SHORE - 1) * 3
            i = min(2, int(p))
            base = mix(sky[i], sky[i + 1], p - i)
            for x in range(self.pw):
                c = self.land.get((x, y))
                if c is None:
                    c = base
                    d = math.hypot((x - self.sx) * 0.72, y - self.sy)
                    if d < self.r:
                        if not self.night:
                            c = mix(c, mix(CREAM, YELLOW, max(0, y - self.sy) / self.r * 0.7), self.bright)
                        elif math.hypot((x - self.sx + 2.3) * 0.72, y - self.sy + 0.6) >= self.r * 0.86:
                            c = mix(c, CREAM, self.bright)      # a crescent
                    else:
                        c = mix(c, self.light, self.bright * (0.30 if self.night else 0.62) * math.exp(-(d - self.r) / (3.5 if self.night else 8)))
                    k = (cloudy(x * 0.045 + cx, y * 0.13 + 3) - (0.78 - cover * 0.52)) * 5
                    if k > 0:
                        c = mix(c, mix(dark_cloud, light_cloud, 0.35 + 0.65 * min(1, max(0, 1.25 - k * 0.55))), min(0.92, k))
                if self.weather == "fog":
                    c = mix(c, mix(sky[3], BONE, 0.35), 0.80 * math.exp(-((y - SHORE + 5 + 3 * smooth(x / 17 + t * 0.03)) / 7) ** 2))
                row.append(c)
            rows.append(row)
        return rows

    def water(self, t):
        """The world upside down, darker and broken by the waves, with the path of the light on it."""
        rows, rough = [], {"storm": 2.4, "rain": 1.5, "fog": 0.5, "snow": 0.7}.get(self.weather, 1.0)
        deep_tone = mix(mix(BLACK, rgb("3f6068"), 0.35 + 0.5 * self.day), self.sky[1], 0.35)
        for y in range(PH - SHORE):
            deep, src, row = y / (PH - SHORE), self.above[max(0, SHORE - 1 - int(y * 1.55))], []
            a, b = y * 1.7 + t * 0.9, y * 0.9 - t * 0.6
            for x in range(self.pw):
                xx = int(x + (math.sin(a + x * 0.13) + 0.6 * math.sin(b + x * 0.31)) * (0.3 + deep * 2.6) * rough)
                c = mix(src[max(0, min(self.pw - 1, xx))], deep_tone, 0.30 + 0.32 * deep)
                wave = math.sin(y * 1.9 + x * 0.21 + t * 1.1) + math.sin(y * 3.3 - x * 0.16 - t * 0.7)
                path = self.bright * math.exp(-((x - self.sx) / (3.2 + y * 0.75)) ** 2)
                if path > 0.12 and wave > 0.55 - path * 0.9:
                    c = mix(c, mix(self.light, CREAM, 0.35 if wave < 1.3 else 0.85), 0.85 * path)
                elif wave > 1.55:
                    c = mix(c, self.sky[3], 0.28)
                elif y == 0:
                    c = mix(c, BLACK, 0.25)
                if self.weather == "fog":
                    c = mix(c, mix(self.sky[3], BONE, 0.35), 0.55 * math.exp(-y / 5))
                row.append(c)
            rows.append(row)
        return rows

    def pack(self, pts):
        """Points to characters: of each 2 x 3 points, the lighter ones and the darker ones get one colour each."""
        out = []
        for y in range(0, len(pts), 3):
            r0, r1, r2, line = pts[y], pts[y + 1], pts[y + 2], []
            for x in range(0, self.pw, 2):
                six = (r0[x], r0[x + 1], r1[x], r1[x + 1], r2[x], r2[x + 1])
                lum = [c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11 for c in six]
                cut, bits, hi, lo, n = (max(lum) + min(lum)) / 2, 0, [0, 0, 0], [0, 0, 0], 0
                if max(lum) - min(lum) < 5:
                    cut = -1
                for i, c in enumerate(six):
                    if lum[i] > cut:
                        bits |= 1 << i
                        n += 1
                        hi[0] += c[0]; hi[1] += c[1]; hi[2] += c[2]
                    else:
                        lo[0] += c[0]; lo[1] += c[1]; lo[2] += c[2]
                fg = tuple(int(v / n) for v in hi)
                bg = tuple(int(v / (6 - n)) for v in lo) if n < 6 else fg
                sign = "█" if bits == 63 else "▌" if bits == 21 else "▐" if bits == 42 else chr(0x1FB00 + bits - 1 - (bits > 21) - (bits > 42))
                line.append((fg, bg, sign))
            out.append(line)
        return out

    def signs(self, t):
        """What is drawn as ASCII, over the picture: (column, line) -> sign, colour."""
        w, kind, tick, out = self.w, self.weather, int(t), {}
        water, luck = math.ceil(SHORE / 3), random.Random(tick)
        free = lambda x, y: all((2 * x + i, 3 * y + j) not in self.land for i in (0, 1) for j in (0, 1, 2))
        if self.night and kind in ("clear", "clouds"):
            for n in range(w // 2):
                x, y = int(dice(n * 7 + 1) * w), int(dice(n * 13 + 5) ** 1.4 * (water - 2))
                if free(x, y) and abs(2 * x - self.sx) > 8 and cloudy(2 * x * 0.045 + t * 0.012, 3 * y * 0.13 + 3) < 0.72 - self.cover * 0.52:
                    out[x, y] = (".·+*"[(n + (tick // 3 if n % 5 == 0 else 0)) % 4], mix(self.sky[1], CREAM, 0.45 + 0.5 * dice(n + 40)))
        if not self.night and kind in ("clear", "clouds"):       # a few birds
            for n in range(3):
                x, y = int(w * 0.44 + n * 2 + t * 0.25) % (w + 12) - 4, 2 + (n % 2) + (tick // 40) % 3
                if 0 <= x < w and free(x, y):
                    out[x, y] = ("v" if (tick + n) % 2 else "~", mix(BLACK, self.sky[1], 0.15))
        for n in range(6):                                       # waves
            x, y = int(dice(n * 31 + tick // 4) * (w - 4)), water + 1 + int(dice(n * 17 + tick // 4 + 3) * (H - water - 1))
            for i in range(2 + n % 3):
                if y < H:
                    out[x + i, y] = ("~", mix(self.sky[3], CREAM, 0.25))
        x = self.hut // 2 + 3                                    # smoke from the hut
        for i, s in enumerate("',~" if tick % 2 else "\",'"):
            xs, ys = x + (i + tick // 2) % 2 + i // 2, water - 4 - i
            if self.day < 0.75 and kind != "storm" and 0 <= xs < w and free(xs, ys):
                out[xs, ys] = (s, mix(self.sky[2], BONE, 0.55 - i * 0.13))
        if kind in ("rain", "storm"):
            tone = mix(self.sky[2], rgb("a9c4c0"), 0.62)
            for x in range(w):
                for k in range(2 if kind == "storm" else 1):
                    y = int(dice(x * 37 + k * 91) * 97 + tick * 4) % (H + 3)
                    if y < water + 1 and dice(x * 5 + k + tick // 20) > 0.25:
                        out[x, y] = ("/", tone)
            for _ in range(w // (4 if kind == "storm" else 6)):
                out[luck.randrange(w), luck.randrange(water, H)] = (luck.choice("o°.,"), mix(tone, CREAM, 0.2))
        if kind == "snow":
            for n in range(int(w * 1.5)):
                y = int(dice(n * 3) * 53 + tick * (1 if n % 3 else 2)) % (H + 1)
                x = int(dice(n * 7 + 2) * w + 1.6 * math.sin(tick * 0.6 + n)) % w
                if y < H - 1:
                    out[x, y] = ("*.·+"[n % 4], mix(BONE, CREAM, dice(n)))
        if kind == "storm" and dice(tick * 7 + 3) > 0.80:        # lightning
            x = int(w * (0.30 + 0.35 * dice(tick)))
            for y in range(1, water):
                step = luck.choice((-1, 0, 1))
                if free(max(0, min(w - 1, x)), y):
                    out[max(0, min(w - 1, x)), y] = ({-1: "/", 0: "|", 1: "\\"}[step], CREAM)
                x += step
        return out

    def frame(self, t):
        """The card as lines of characters with their colours."""
        if self.sky_at is None or t - self.sky_at >= 6:          # the clouds are slow
            self.above, self.sky_at = self.high(t), t
        # the first water points share a line of characters with the shore
        pts = self.above + self.water(t)
        edge = SHORE // 3
        if self.sky_at == t:
            self.upper = self.pack(pts[:edge * 3])
        rows, over = self.upper + self.pack(pts[edge * 3:]), self.signs(t)
        lines = []
        for y, row in enumerate(rows):
            line = []
            for x, (fg, bg, sign) in enumerate(row):
                s = over.get((x, y))
                if s:
                    n = bin(ord(sign) - 0x1FB00 + 1).count("1") if ord(sign) >= 0x1FB00 else 6 if sign == "█" else 3
                    sign, fg, bg = s[0], tuple(int(v) for v in s[1]), tuple((fg[i] * n + bg[i] * (6 - n)) // 6 for i in (0, 1, 2))
                line.append("\033[38;2;%d;%d;%d;48;2;%d;%d;%dm%s" % (*fg, *bg, sign))
            lines.append(line)
        return lines


def bare(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)


def facts():
    """fastfetch's lines, with our own uptime and clock, and where their values begin."""
    out = subprocess.run(["fastfetch", "--pipe", "false", "--logo", "none"], capture_output=True, text=True).stdout
    lines, at, told = re.sub(r"\033\[\??[0-9;]*[A-LN-Za-ln-z]", "", out).rstrip().split("\n"), {}, lake.clock()
    for i, line in enumerate(lines):
        for key in told:
            m = re.match(key + r" *  ", bare(line))
            if m:
                lines[i], at[key] = f"\033[1;33m{m[0]}\033[0m{told[key]}", m.end()
    return lines, at, told


def simple():
    """Is one of the simple looks on (bin/terminal-look violet | red | blue)? Then the card is a sign that floats (mark.py), or stands still where no picture is possible. `lake` shows a moving place."""
    try:
        with open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "look.txt")) as f:
            return f.read().strip() != "gruvbox"
    except OSError:
        return False


def quiet(args):
    return simple() and not (args or any(v is not None for v in lake.wanted()))


SIGN = r"""
     /# | #\
   /#'  |  '#\
 /#'    |    '#\
 #<     |     >#
  \#.   |   .#/
    \#. | .#/
      \#|#/
       >#<
      /#|#\
    /#' | '#\
  /#'   |   '#\
 #<     |     >#
  \#.   |   .#/
    \#. | .#/
      \#|#/
""".strip("\n").split("\n")


def sign(h=15, w=20):
    """The mark in plain ASCII signs. Its colour goes from the first accent to the second."""
    a, b, out = (250, 189, 47), (254, 128, 25), []
    rows = [""] * max(0, (h - len(SIGN)) // 2) + SIGN[:h]
    for r, row in enumerate(rows + [""] * (h - len(rows))):
        tone = "\033[1;38;2;%d;%d;%dm" % tuple(int(v) for v in mix(a, b, r / max(1, h - 1)))
        out.append(tone + (" " * max(0, (w - 17) // 2) + row)[:w].ljust(w) + "\033[0m")
    return out


def framed(lines):
    """The facts between two thin brackets, and a row of dots instead of the blocks of colour."""
    body = [x for x in lines[1:] if bare(x).strip()]
    wide = max(len(bare(x)) for x in body) + 4
    thin = "\033[38;2;80;73;69m"
    name = "\033[1m\033[38;2;254;128;25m" + bare(lines[0])
    return [" " + name, f"{thin}╭{'─' * wide}╮\033[0m", *("  " + x for x in body), f"{thin}╰{'─' * wide}╯\033[0m", "  " + " ".join(f"\033[3{n}m●" for n in range(1, 7)) + "\033[0m"]


def ask(args):
    """`lake room storm 22`: every card goes there, for ten minutes. `lake auto` = back to normal."""
    weather = next((a for a in args if a in lake.WEATHER), None)
    hour = next((int(a) % 24 for a in args if a.isdigit()), None)
    scene = next((a for a in args if a in lake.SCENES), None)
    os.makedirs(lake.CARDS, exist_ok=True)
    with open(lake.WANT + ".new", "w") as f:
        json.dump({"weather": weather, "hour": hour, "scene": scene, "until": time.time() + 600 if weather or scene or hour is not None else 0}, f)
    os.replace(lake.WANT + ".new", lake.WANT)
    return weather, hour, scene


def moving(where):
    """Can this terminal show the moving picture? It needs kitty, tmux and numpy, on this computer."""
    return bool(where) and where[1] == "xterm-kitty" and where[2] in ("on", "all") and "NO_ANIM" not in os.environ and "SSH_CONNECTION" not in os.environ \
        and os.path.basename(where[0]) != "float" and importlib.util.find_spec("numpy") is not None


def form(cols, rows, need, lines, whole, still=False):
    """The biggest picture that fits, never squeezed or cut: beside the text or above it. Its width, its height, and is it above.
    whole = the moving one, which may be smaller; the still one always has all its lines."""
    if still:                                              # the sign has one size
        return (20, 15, False) if cols >= need + 20 + GAP and rows >= 18 else (0, 0, False)
    size = lambda width, height: (w := min(60, width, 4 * height if whole else 60), round(w / 4) if whole else H)
    beside, above = size(cols - need - GAP, rows - 3), size(cols, rows - lines - 3)
    if not whole:
        beside, above = (0, 0) if rows < H + 3 else beside, (0, 0) if rows < H + lines + 3 else above
    w, h = max(beside, above)                              # as big in both: beside
    return (w, h, above > beside) if w >= 28 else (0, 0, False)


def short(line, cols):
    """A line of text that ends at the edge of the terminal, not on the next line."""
    if len(bare(line)) <= cols:
        return line
    out, left = "", cols - 1
    for part in re.split(r"(\033\[[0-9;:]*m)", line):
        if part.startswith("\033"):
            out += part
        else:
            out, left = out + part[:left], left - len(part[:left])
    return out + "\u2026"


def floats(socket, pane):
    """Is the card in this terminal the sign? Then there is no moving place that could change."""
    try:
        with open(card_file(socket, pane)) as f:
            return bool(json.load(f).get("still"))
    except (OSError, ValueError):
        return False


def card_file(socket, pane):
    return f"{lake.CARDS}/{re.sub(r'[^A-Za-z0-9]', '_', socket)}.{pane[1:]}"


def around(where, pane, cols, rows, picture):
    """The terminal has another size. If the card needs another form: what is above it and below it, so that all can be written again.
    Ends the program with 1 when the card still fits, and with 2 when it is not there any more."""
    def ask(*what):
        return subprocess.run(["tmux", *what], capture_output=True, text=True, errors="replace").stdout
    try:
        with open(card_file(where[0], pane)) as f:
            old = json.load(f)
        beside = 0 if old["form"][2] or not old["w"] else old["w"] + GAP
        if bool(old.get("still")) == quiet([]) and form(cols, rows, old["need"], old["lines"], picture, old.get("still")) == tuple(old["form"]) and (cols == old["cols"] or min(cols, old["cols"]) >= beside + old["need"] - 5):
            sys.exit(1)
        history, y = map(int, ask("display-message", "-p", "-t", pane, "#{history_size} #{cursor_y}").split())
        if history + y < 1 or history > 5000:              # too much to write again
            sys.exit(1)
        text = ask("capture-pane", "-epJ", "-S", "-", "-E", str(y - 1), "-t", pane).split("\n")[:-1]     # all above the prompt, long lines in one piece
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        sys.exit(2)
    n = old["size"]
    if old["picture"]:
        first = chr(0x10EEEE) + chr(ROW[0]) + chr(ROW[0])
        there = [i for i, x in enumerate(text) if first in x and all(chr(0x10EEEE) in v for v in text[i:i + old["h"]])]
    else:
        there = [i for i, x in enumerate(text) if old["title"] and bare(x).rstrip() == old["title"]]
    if not there or there[-1] + n > len(text):
        sys.exit(2)
    i = there[-1]
    colours = "".join(re.findall(r"\033\[[0-9;:]*m", "\n".join(text[:i + n])))          # tmux writes a colour only where it changes
    return "\033[H\033[2J\033[3J" + "".join(x + "\n" for x in text[:i]) + "\033[0m", colours + "".join(x + "\n" for x in text[i + n:]) + "\033[0m"


def main():
    pane, args = os.environ.get("TMUX_PANE"), [a.lower() for a in sys.argv[1:]]
    fit, clear = "--fit" in args, "--clear" in args or "--clear-all" in args            # --clear: an empty screen with only the card. -all: forget what was above it
    forget = "\033[3J" if "--clear-all" in args else ""
    args = [a for a in args if not a.startswith("--")]
    weather, hour, _ = ask(args) if args else lake.wanted()
    where = None
    if pane and os.environ.get("TMUX"):
        out = subprocess.run(["tmux", "display-message", "-p", "-t", pane, "#{socket_path}\t#{client_termname}\t#{allow-passthrough}\t#{client_cell_width}\t#{client_cell_height}\t#{pane_pid}"], capture_output=True, text=True).stdout
        where = out.rstrip("\n").split("\t") if out.count("\t") == 5 else None
    picture = moving(where)
    if args and picture and not floats(where[0], pane) and chr(0x10EEEE) in subprocess.run(["tmux", "capture-pane", "-p", "-t", pane], capture_output=True, text=True).stdout:
        return keeper()                                    # the lake in front of you changes, no need for a second one
    cols, rows = os.get_terminal_size() if sys.stdout.isatty() else (0, 0)
    before = after = ""
    if fit:
        before, after = around(where, pane, cols, rows, picture)
    elif clear:
        before = "\033[H\033[2J" + forget
    lines, at, told = facts()
    still = quiet(args)
    if still:
        lines, at = framed(lines), {k: c + 2 for k, c in at.items()}
    need = max(len(bare(x)) for x in lines) + 5            # room for a longer uptime
    count = len(lines)
    w, h, stacked = shape = form(cols, rows, need, count, picture, still)
    start = w + GAP if w and not stacked else 0
    at = {k: c for k, c in at.items() if start + c + len(told[k]) <= cols}               # a line that is cut has no running clock
    if cols:
        lines = [short(x, cols - start) for x in lines]
    if not w:
        picture = False
    else:
        if stacked:
            text, lines = lines, [""] * h
        else:
            lines = [""] * max(0, (h - len(lines)) // 2) + lines
            lines += [""] * (h - len(lines))
        if picture:                                        # places for kitty: which picture, and which line of it
            tone = lake.image_id(w, h)
            left = [f"\033[38;2;{tone >> 16};{tone >> 8 & 255};{tone & 255}m" + chr(0x10EEEE) + chr(ROW[y]) + chr(ROW[0]) + chr(0x10EEEE) * (w - 1) for y in range(h)]
        elif still:
            left = [" " + x for x in sign(h, w - 1)]
        else:
            now = int(time.time())
            hour = lake.hour_now() if hour is None else hour
            left = ["".join(row) for row in Lake(w, SAME.get(weather or lake.weather_at(now, hour), weather or lake.weather_at(now, hour)), hour).frame(now)]
        left += [""] * (len(lines) - len(left)) if stacked else [" " * w] * (len(lines) - len(left))          # more text than picture
        lines = [a + "\033[0m" + (" " * GAP + b + "\033[0m" if b else "") for a, b in zip(left, lines)]
        if stacked:
            lines += [""] + text
    sys.stdout.write(before + "\n".join(lines) + "\033[0m\n" + after)
    sys.stdout.flush()
    if not where:
        return
    card = {"pane": pane, "socket": where[0], "tty": os.ttyname(1), "shell": int(where[5]), "w": w, "h": h, "form": shape, "need": need, "lines": count, "cols": cols, "size": len(lines), "title": bare(lines[-count]) if not w else "" if picture else bare(lines[0]).rstrip(), "width": min(cols, start + need - 5), "picture": picture, "still": still, "tones": [(250, 189, 47), (254, 128, 25)],
            "cell": [int(where[3] or 10), int(where[4] or 22)], "columns": {k: start + c for k, c in at.items()}, "told": told}
    os.makedirs(lake.CARDS, exist_ok=True)
    name = card_file(where[0], pane)
    with open(lake.RUN + f"/new.{pane[1:]}", "w") as f:
        json.dump(card, f)
    os.replace(f.name, name)
    keeper()


def keeper():
    """The one program that paints for all terminals: start it if it doesn't run."""
    with open(lake.LOCK, "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        fcntl.flock(f, fcntl.LOCK_UN)
    subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.realpath(__file__)), "lake.py")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=open(lake.RUN + "/log", "w"), start_new_session=True, cwd="/")


if __name__ == "__main__":
    main()
