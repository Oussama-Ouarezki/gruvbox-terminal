"""The lake in ASCII art (lake.py shows it), in Gruvbox colours, at any hour and in any weather.
Everything has its own signs: firs /|\\, water ~ -, stars . + *, a hut drawn by hand. They are drawn into a picture, so they can glide
instead of jumping from place to place. A weather is a row of numbers, so two of them can flow into each other.
Nothing has a fixed lap: rain, snow, birds, waves and gusts never come back in the same way.  frame(t, numbers, hour) gives one picture."""
import math, random, subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

GW, GH = 7, 13                                       # one sign, in points of the screen
W, H = 660, 375                                      # the picture
COLS, SKY, SEA = 95, 18, 11                          # signs beside each other, rows above the water and in it
SP = SKY * GH                                        # here the water begins
PAD = 16
F = np.float32
KEYS = ("cover", "grey", "dark", "rain", "snow", "fog", "bolt", "wind", "bow", "north", "fall", "fly", "birds")
WEATHER = {
    "clear":     (0.22, 0.00, 0.00, 0, 0, 0.00, 0, 0.2, 0, 0, 0, 0, 1),
    "clouds":    (0.62, 0.12, 0.02, 0, 0, 0.00, 0, 0.4, 0, 0, 0, 0, 1),
    "wind":      (0.48, 0.05, 0.02, 0, 0, 0.00, 0, 1.0, 0, 0, 0, 0, 0),
    "rain":      (0.86, 0.45, 0.18, 0.6, 0, 0.00, 0, 0.5, 0, 0, 0, 0, 0),
    "storm":     (1.00, 0.55, 0.36, 1.0, 0, 0.00, 1, 1.0, 0, 0, 0, 0, 0),
    "rainbow":   (0.42, 0.05, 0.00, 0.10, 0, 0.00, 0, 0.3, 1, 0, 0, 0, 1),
    "snow":      (0.70, 0.35, 0.02, 0, 1, 0.00, 0, 0.3, 0, 0, 0, 0, 0),
    "fog":       (0.40, 0.30, 0.05, 0, 0, 1.00, 0, 0.1, 0, 0, 0, 0, 0),
    "aurora":    (0.05, 0.00, 0.00, 0, 0, 0.00, 0, 0.1, 0, 1, 0, 0, 0),
    "stars":     (0.02, 0.00, 0.00, 0, 0, 0.00, 0, 0.1, 0, 0, 1, 0, 0),
    "fireflies": (0.15, 0.00, 0.00, 0, 0, 0.00, 0, 0.1, 0, 0, 0, 1, 0)}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], F)


# four tones of the sky from top to horizon, the light, and how bright the land is, at some hours
NIGHT = "1d2021 222b2f 2b3c44 40545c a8b0a0", 0.34
DAY = "458588 5f9aa0 8fb8a8 d8cba8 fbf1c7", 1.0
SKIES = [(0, NIGHT), (5.3, NIGHT), (6.8, ("3c3645 7d5570 d3869b fabd2f fabd2f", 0.6)), (9, DAY), (14.5, DAY), (16.3, ("4a3b45 9a4f45 d65d0e fabd2f fe8019", 0.72)),
         (17.6, ("32302f 6a4058 b05a45 e08a40 fe8019", 0.5)), (19.2, NIGHT), (24, NIGHT)]
SKIES = [(h, np.stack([rgb(c) for c in tones.split()]), light) for h, (tones, light) in SKIES]
CREAM, INK, YELLOW, NIGHT_INK = rgb("fbf1c7"), rgb("12100e"), rgb("fabd2f"), rgb("0f0e0d")

SIGNS = " .'`,:;-_~=+*^\"!|/\\()<>[]{}ovxXO0Q#%&8@$ATVMWilt"
SHAPES = len(SIGNS)                                  # the ones pictures are made of; the others are for text (scenes.py)
SIGNS += "".join(chr(c) for c in range(33, 127) if chr(c) not in SIGNS)
N = {c: i for i, c in enumerate(SIGNS)}
HUT = ["      ______||_ ",
       "     /_/_/_/_/_\\",
       "    /_/_/_/_/_/_\\",
       "     | []  _ [] |",
       "     |____|_|___|"]
HUT_TONES = ["      rrrrrrgg  ", "     rrrrrrrrrrr", "    rrrrrrrrrrrrr", "     w yy  d yy w", "     wwwwwdddwwww"]


def rounded(pen, box, r):
    """A box with round corners. Newer versions of Pillow stop with an error when the corners are larger than the box."""
    r = max(0, min(r, (box[2] - box[0]) / 2 - 1.01, (box[3] - box[1]) / 2 - 1.01))
    pen.rounded_rectangle(box, r, fill=255)


def cloth(h, w, power, seed, stretch=1.0):
    """Soft noise that fits together at its edges, about 0 to 1."""
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(h)[:, None] * h * stretch, np.fft.rfftfreq(w)[None] * w * h / w
    f = np.sqrt(fx ** 2 + fy ** 2)
    f[0, 0] = 1
    a = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) / f ** power, s=(h, w))
    return np.clip(0.5 + (a - a.mean()) / a.std() * 0.2, 0, 1).astype(F)


def font():
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", "FiraCode Nerd Font Mono:style=Bold"], capture_output=True, text=True, timeout=5).stdout
        ImageFont.truetype(out, 10)
        return out
    except (OSError, subprocess.SubprocessError):
        return "DejaVuSansMono-Bold.ttf"


def bytes_(a):
    return np.clip(a, 0, 255).astype(np.uint8)


def soft(small, rows, off=0):
    """One colour (or strength) for each sign, flowing into each other. off = moved to the left by so many points."""
    return Image.fromarray(bytes_(small)).resize((small.shape[1] * GW, rows * GH), Image.BILINEAR).crop((off, 0, off + W, rows * GH))


def flat(small, rows, off=0):
    """The same with hard edges: the colour of a sign."""
    return Image.fromarray(bytes_(small)).resize((small.shape[1] * GW, rows * GH), Image.NEAREST).crop((off, 0, off + W, rows * GH))


def plain(tone):
    return tuple(int(v) for v in np.clip(tone, 0, 255))


def glide(a, move):
    """A part of a wide strip, W points from `move`, which may lie between two points. Always equally sharp: with a plain mix of two points
    a slow thing is sharp, soft, sharp ... and looks as if it stops at each point."""
    o, f = int(move), move % 1
    k = [round(256 * v) for v in ((1 - f) ** 2 / 2, f * f / 2)]
    k = np.array([k[0], 256 - k[0] - k[1], k[1]], np.uint16)
    return (a[:, o:o + W] * k[0] + a[:, o + 1:o + W + 1] * k[1] + a[:, o + 2:o + W + 2] * k[2]) >> 8


class Lake:
    MORE = 26                                            # signs of cloud kept ready beside the picture

    def __init__(self):
        r = np.random.default_rng(11)
        # every sign as a small picture, and its shape in 3 x 5 fields
        s, name, big = 8, font(), []
        size = next(n for n in range(200, 4, -1) if ImageFont.truetype(name, n).getlength("M") <= GW * s)
        f = ImageFont.truetype(name, size)
        a, d = f.getmetrics()
        for c in SIGNS:
            im = Image.new("L", (GW * s, GH * s))
            ImageDraw.Draw(im).text((0, (GH * s - a - d) / 2), c, 255, font=f)
            big.append(np.asarray(im, F) / 255)
        big = np.stack(big)
        self.ink = np.minimum(1, big.reshape(len(SIGNS), GH, s, GW, s).mean((2, 4)) * 1.15)
        self.ink8 = bytes_(self.ink * 255)
        self.form = big[:, 2:102, 1:55].reshape(len(SIGNS), 5, 20, 3, 18).mean((2, 4)).reshape(len(SIGNS), -1)
        self.form /= self.form[:SHAPES].max()
        self.noise = r.random((SKY + SEA, COLS + 300)).astype(F)
        cells = lambda a, n: a[:n * (a.shape[0] // n)].reshape(n, a.shape[0] // n, -1).mean(1)
        self.clouds = [cells(cloth(SKY * 8, 420, p, seed, st), SKY) for p, seed, st in ((1.9, 3, 0.36), (1.7, 4, 0.26))]
        self.mist = cells(cloth(SKY * 8, 420, 1.9, 5, 0.2), SKY)
        self.rays = cloth(1, 1024, 0.9, 6)[0]
        self.star = r.random((6, 90))
        self.drop, self.flake, self.leaf, self.ring, self.fly = (r.random((6, n)) for n in (190, 210, 26, 34, 24))
        self.canvas = np.zeros((H + 2 * PAD, W + 2 * PAD, 3), np.uint8)
        self.steps = np.arange(GH)[:, None] * (W + 2 * PAD) + np.arange(GW)
        self.way = (np.where(np.arange(SEA) % 2, 1.0, -0.72) * (5.4 + 2.3 * np.arange(SEA)))
        self.begin = 40.0 * np.arange(SEA)
        self.sea_ink, self.sea_tone = np.zeros((SEA, GH, W), np.uint8), np.zeros((SEA, GH, W, 3), np.uint8)
        self.puff = np.array([N[c] for c in "  ..'`-~~=~+o"])
        self.crest = np.array([N[k] for k in "  .--~~~==~"])
        self.land()
        self.sky_key = self.key = self.last = self.back = self.white = None
        self.strips, self.now, self.strip_key = [None, None], [None, None], [None, None]
        self.drift, self.sway, self.flow, self.count = 300.0, 0.0, 0.0, 0

    # ------------------------------------------------------------ signs
    def spread(self, grid):
        """A grid of signs as points."""
        n, m = grid.shape
        return self.ink[grid].transpose(0, 2, 1, 3).reshape(n * GH, m * GW)

    def mask(self, grid, much=1.0, off=0.0):
        """The ink of a grid of signs, as a picture. much: one strength, or one for each sign. off may be part of a point, so it glides."""
        n, m = grid.shape
        ink = self.ink8[grid]
        if not isinstance(much, float):
            ink = (ink * np.clip(much, 0, 1)[..., None, None].astype(F)).astype(np.uint8)
        elif much < 1:
            ink = (ink * np.float32(much)).astype(np.uint8)
        ink, o, part = ink.transpose(0, 2, 1, 3).reshape(n * GH, m * GW), int(off), int(off % 1 * 256)
        if part:
            ink = np.pad(ink, ((0, 0), (0, 1))).astype(np.uint16)
            ink = ((ink[:, o:o + W] * (256 - part) + ink[:, o + 1:o + W + 1] * part) >> 8).astype(np.uint8)
        return Image.fromarray(np.ascontiguousarray(ink[:, :W] if part else ink[:, o:o + W]))

    @staticmethod
    def tiles(cells):
        """One value for each sign, as points."""
        return np.repeat(np.repeat(cells, GH, 0), GW, 1)[:, :W]

    def match(self, fine, among):
        """The sign that looks most like what is in each cell. fine = 5 x 3 fields for each cell."""
        n, m = fine.shape[0] // 5, fine.shape[1] // 3
        v = fine.reshape(n, 5, m, 3).transpose(0, 2, 1, 3).reshape(n * m, 15)
        k = np.array([N[c] for c in among])
        s = self.form[k]
        return k[((v ** 2).sum(1)[:, None] - 2 * v @ s.T + (s ** 2).sum(1)[None]).argmin(1)].reshape(n, m)

    def put(self, x, y, sign, a, tone):
        """Signs anywhere, not only in the grid. x and y are their middles."""
        x, y, sign, a = (np.ravel(v) for v in np.broadcast_arrays(x, y, sign, a))
        x, y = np.rint(x - GW / 2).astype(np.intp) + PAD, np.rint(y - GH / 2).astype(np.intp) + PAD
        ok = (x >= 0) & (y >= 0) & (x < W + 2 * PAD - GW) & (y < H + 2 * PAD - GH) & (a > 0.01)
        if not ok.any():
            return
        at = (y[ok] * (W + 2 * PAD) + x[ok])[:, None, None] + self.steps
        flat = self.canvas.reshape(-1, 3)
        old = flat[at].astype(F)
        tone = np.asarray(tone, F)
        flat[at] = np.clip(old + ((tone if tone.ndim == 1 else tone[ok][:, None, None]) - old) * (self.ink[sign[ok]] * a[ok].astype(F)[:, None, None])[..., None], 0, 255)

    # ------------------------------------------------------------ what stands still
    def land(self):
        r = np.random.default_rng(5)
        fx = (np.arange(COLS * 3) + 0.5) / 3 * GW / W          # three fields for each sign
        ridge, jag = cloth(1, 1024, 1.15, 21)[0], cloth(1, 1024, 0.75, 24)[0] - 0.5
        ridge, jag = np.interp(fx * 330, np.arange(1024), ridge), np.interp(fx * 330, np.arange(1024), jag)
        peak = lambda c, wide, tall: tall * np.maximum(0, 1 - np.abs(fx - c) / wide) ** 1.1
        far = np.maximum.reduce([peak(0.19, 0.24, 176), peak(0.385, 0.17, 146), peak(0.535, 0.12, 66), peak(0.90, 0.17, 128), peak(0.75, 0.12, 60)]) + 60 * (ridge - 0.42) + 16 * jag + 10
        mid = 24 + 13 * np.sin(fx * 5.4 + 2.2) + 26 * (np.roll(ridge, 90) - 0.5)
        bank = np.maximum(np.maximum(0, 26 - fx * 95), 27 - (1 - fx) * 84)
        yy = SP - (np.arange(SKY * 5) + 0.5) * GH / 5
        grid, white = np.zeros((SKY, COLS), int), np.zeros((SKY, COLS), int)
        tone, cold = np.zeros((SKY, COLS, 3), F), np.zeros((SKY, COLS, 3), F)
        solid, haze = np.zeros((SP, W), F), np.zeros((SKY, COLS), F)
        self.fir = np.zeros((SKY, COLS), bool)
        px, py = np.arange(W) / W, SP - np.arange(SP)[:, None] - 0.5
        coarse, slow = r.random((SKY, COLS)), cloth(SKY * 8, 420, 1.2, 9)[4::8, :COLS]
        middle = SP - (np.arange(SKY)[:, None] + 0.5) * GH

        def range_(edge, inner, colours, h, ground=False):
            """A line of mountains or hills: its outline, and signs inside."""
            nonlocal solid
            e = edge.reshape(COLS, 3).mean(1)
            line = np.clip(1.25 - np.abs(yy[:, None] - (edge - 2.5)[None]) / 2.6, 0, 1)
            out = self.match(line, "/\\_-'`,.^~\"" if not ground else "_-.,~\"'^")
            on = line.reshape(SKY, 5, COLS, 3).max((1, 3)) > 0.5
            inside = (middle < e[None] - 3) & ~on
            for g, c, k in ((grid, tone, 0), (white, cold, 1)):
                fill, col, rim = inner(e, k)
                g[inside], g[on] = fill[inside], out[on]
                c[inside], c[on] = col[inside], np.broadcast_to(rim, col.shape)[on]
            haze[inside | on] = h
            solid = np.maximum(solid, np.clip(np.interp(px, fx, edge)[None] - py + 0.5, 0, 1))

        pick = lambda text: np.array([N[c] for c in text])

        def rock(e, snowy):
            side = np.gradient(np.convolve(np.pad(e, 3, "edge"), np.ones(7) / 7, "valid"))[None] * 0.10 + (slow - 0.5) * 1.6       # > 0: the light side
            depth = e[None] - middle
            v = np.clip(0.42 - side + (coarse - 0.5) * 0.5, 0, 0.999)
            g = pick("   ..,:;/%")[(v * 10).astype(int)] * 1
            g = np.where((side < -0.12) & (coarse > 0.45), N["\\"], g)
            g = np.where((side > 0.18) & (coarse > 0.80), N["/"], g)
            cap = (middle + 22 * (slow - 0.5) + 12 * (coarse - 0.5)) > (52 if snowy else 128)
            g = np.where(cap, pick("*'\". *:'*\"")[(coarse * 9.99).astype(int)], g)
            c = rgb("8f7a94") + (rgb("d3a6b4") - rgb("8f7a94")) * np.clip(0.5 + side, 0, 1)[..., None]
            c = np.where(cap[..., None], CREAM * np.clip(0.80 + side * 0.4, 0.62, 1)[..., None], c)
            return g, c.astype(F), np.where((middle > (60 if snowy else 122))[..., None], CREAM, rgb("e0b8c0"))

        def wood(e, snowy):
            g = pick("^\"'^,^;\"^:")[(coarse * 9.99).astype(int)]
            c = rgb("79884a") + (rgb("a9b665") - rgb("79884a")) * slow[..., None]
            if snowy:
                c = np.where((coarse > 0.4)[..., None], rgb("ebdbb2"), c)
            return g, c.astype(F), rgb("ebdbb2") if snowy else rgb("b8bb26")

        def grass(e, snowy):
            g = pick("\"',;.\"'`\"v")[(coarse * 9.99).astype(int)]
            c = rgb("98971a") + (rgb("d79921") - rgb("98971a")) * slow[..., None]
            return (np.where(coarse > 0.5, N["."], N["*"]) if snowy else g), (np.full_like(c, 1) * CREAM * 0.9 if snowy else c).astype(F), CREAM if snowy else rgb("b8a03a")

        range_(far, rock, None, 0.22)
        range_(mid, wood, None, 0.12)
        range_(bank, grass, None, 0.0, True)
        paint = Image.new("L", (W, SP))
        pen = ImageDraw.Draw(paint)
        firs = [(0.285, 4), (0.215, 8), (0.118, 11), (0.052, 12), (0.875, 7), (0.985, 12),                       # the back row
                (0.253, 6), (0.172, 11), (0.083, 15), (0.010, 16), (0.848, 5), (0.912, 11), (0.955, 16)]
        for n, (c, tall) in enumerate(firs):
            near = n > 5
            j, foot = int(c * COLS), SKY - 1 - int(np.interp(c, fx, bank) / GH / 1.5)
            pen.polygon([((j + 0.5) * GW, (foot - tall + 1) * GH), ((j - tall * 0.27) * GW, (foot + 1) * GH), ((j + 1 + tall * 0.27) * GW, (foot + 1) * GH)], fill=255)
            half, tier = 0, 0
            for k in range(tall + 1):
                row = foot - tall + 1 + k
                if not 0 <= row < SKY:
                    continue
                if k == tall:
                    continue
                tier = k % 3
                half = 0 if k == 0 else max(1, int(round(k * 0.21 + tier * 0.8)))
                for x in (j - half - 1, j + half + 1):              # air around it
                    if near and 0 <= x < COLS and self.fir[row, x]:
                        grid[row, x] = white[row, x] = N[" "]
                for q in range(-half, half + 1):
                    x = j + q
                    if not 0 <= x < COLS:
                        continue
                    if k == 0:
                        g = "^"
                    elif abs(q) == half:
                        g = "/" if q < 0 else "\\"
                    elif q == 0:
                        g = "|" if r.random() < 0.6 else "'"
                    else:
                        g = r.choice(list("//' /^" if q < 0 else "\\\\' \\^"))
                    lit = 0.5 + 0.5 * (q / (half + 1)) * (1 if c < 0.5 else -1)
                    leaf = rgb("3f5a45") + (rgb("8ec07c") - rgb("3f5a45")) * np.clip((lit * 0.9 + 0.35 * (r.random() - 0.5)) * (1 if near else 0.45) + 0.12 * (abs(q) == half), 0, 1)
                    grid[row, x], tone[row, x] = N[g], leaf
                    snow = tier == 0 or abs(q) == half or r.random() < 0.35
                    white[row, x] = N[g if abs(q) == half or k == 0 else r.choice(list("*'\"*")) if snow else g]
                    cold[row, x] = CREAM * (0.78 + 0.22 * lit) if snow else leaf
                    haze[row, x] = 0 if near else 0.16
                    self.fir[row, x] = True
        # the hut and its jetty
        x0 = int(0.62 * COLS)
        self.lit, self.roof = np.zeros((SKY, COLS), bool), (x0 + 13.5, SKY - 5.3)
        names = {"r": (rgb("fb4934"), CREAM), "w": (rgb("d08b55"), rgb("d08b55")), "d": (rgb("a86a3c"), rgb("a86a3c")), "y": (rgb("7c6f64"), rgb("7c6f64")), "g": (rgb("a89984"), rgb("a89984")), " ": (INK, INK)}
        for i, (row, tones) in enumerate(zip(HUT, HUT_TONES)):
            at = SKY - len(HUT) + i
            first, end = len(row) - len(row.lstrip()), len(row)
            for q in range(first, end):
                k = tones.ljust(20)[q]
                grid[at, x0 + q] = white[at, x0 + q] = N[row[q]]
                tone[at, x0 + q], cold[at, x0 + q] = names[k]
                haze[at, x0 + q] = 0
                self.lit[at, x0 + q] = k == "y"
            pen.rectangle([(x0 + first + (0.5 if i < 3 else 0)) * GW, at * GH + (GH - 3 if i == 0 else 0), (x0 + end - (0.5 if i < 3 else 0)) * GW, (at + 1) * GH], fill=255)
        for q in range(-9, 5):
            grid[SKY - 1, x0 + q] = white[SKY - 1, x0 + q] = N["="] if q % 4 else N["T"]
            tone[SKY - 1, x0 + q], cold[SKY - 1, x0 + q], haze[SKY - 1, x0 + q] = rgb("bd8f58"), rgb("ebdbb2"), 0
        solid = np.maximum(solid, np.asarray(paint, F) / 255)
        self.signs, self.tone, self.cold, self.haze = (self.spread(grid)[:, :W], self.spread(white)[:, :W]), tone, cold, haze[..., None]
        self.solid = Image.fromarray(bytes_(solid * 255))
        whole = np.asarray(Image.fromarray((solid * 255).astype(np.uint8)).resize((W // GW * GW, SP)), F)
        self.block = np.pad(whole.reshape(SKY, GH, -1, GW).mean((1, 3)) / 255, ((0, 0), (0, 1)), "edge")[:, :COLS, None]
        cy, cx = np.mgrid[0:SKY, 0:COLS]
        self.lamp = np.exp(-np.hypot((cx - x0 - 10) * GW, (cy - SKY + 1.6) * GH) / 38).astype(F)[..., None]
        lamp = self.tiles(np.maximum(0, self.lamp - 0.07))[SP - 7 * GH:, 50 * GW:90 * GW] * rgb("d08030") * 0.42
        lit = self.tiles(self.lit.astype(F))[SP - 7 * GH:, 50 * GW:90 * GW, None]
        self.lamp_px = lamp + lit * (0.35 + 0.65 * self.signs[0][SP - 7 * GH:, 50 * GW:90 * GW, None]) * rgb("ffcf50")
        d = np.hypot((cx + 0.5) * GW - W * 0.45, (cy + 0.5) * GH - SP - 10)
        band = (d - 188) / 40
        tones = np.stack([rgb(c) for c in ("b16286", "83a598", "8ec07c", "b8bb26", "fabd2f", "fe8019", "fb4934")])
        k = np.clip(band, 0, 1) * 6
        i = np.minimum(k.astype(int), 5)
        self.bow = (tones[i] + (tones[i + 1] - tones[i]) * (k - i)[..., None]).astype(F)
        self.bow_a = ((band > -0.02) & (band < 1.02)).astype(F)[..., None]
        turn = np.arctan2(SP + 10 - (cy + 0.5) * GH, (cx + 0.5) * GW - W * 0.45)
        self.bow_ink = np.where(turn > 2.1, N["/"], np.where(turn < 1.05, N["\\"], N["="]))
        self.pole = np.where(self.noise[:SKY, :COLS] > 0.72, N["!"], np.where(self.noise[:SKY, :COLS] < 0.2, N[":"], N["|"]))

    def light(self, hour):
        """Sky, sun and moon of an hour. The sun is slow, so this is kept for a while."""
        key = round(hour * 150)
        if key == self.sky_key or (self.sky_key is not None and self.count % self.every):
            return
        self.sky_key = key
        i = next(i for i in range(1, len(SKIES)) if hour <= SKIES[i][0])
        (h0, a, la), (h1, b, lb) = SKIES[i - 1], SKIES[i]
        f = (hour - h0) / (h1 - h0)
        self.tones, self.bright = (a + (b - a) * f).astype(F), la + (lb - la) * f
        self.dark = float(np.clip((0.66 - self.bright) / 0.3, 0, 1))
        cy, cx = (np.arange(SKY, dtype=F)[:, None] + 0.5) * GH, (np.arange(COLS, dtype=F) + 0.5) * GW
        u = (hour - 6) / 12.2
        sun_up = math.sin(math.pi * float(np.clip(u, -0.12, 1.12))) if -0.15 < u < 1.15 else -1
        self.sx, sy = W * (0.27 + 0.34 * u), SP - 22 - 158 * sun_up
        self.rise = rise = float(np.clip((abs(hour - 12) - 5.9) / 1.2, 0, 1))
        self.mx, my = W * 0.57, 48 + 90 * (1 - rise)
        d = np.hypot(cx - self.sx, cy - sy)
        shine = float(np.clip((sun_up + 0.22) * 5, 0, 1))
        self.glow = (0.75 * np.exp(-np.maximum(d - 26, 0) / 52) + 0.25 * np.exp(-np.maximum(d - 26, 0) / 170))[..., None] * shine
        self.halo = (0.40 * np.exp(-np.maximum(np.hypot(cx - self.mx, cy - my) - 18, 0) / 30) * rise)[..., None]
        py, px = np.arange(SP, dtype=F)[:, None] + 0.5, np.arange(W, dtype=F) + 0.5
        d1, d2 = np.hypot(px - self.mx, py - my), np.hypot(px - self.mx + 15, py - my + 5)
        self.sun_px = bytes_(np.clip(30 - np.hypot(px - self.sx, py - sy), 0, 1) * 255 * (self.rise < 0.99))
        self.moon_px = bytes_(np.clip(27 - d1, 0, 1) * np.clip(d2 - 23, 0, 1) * 255 * rise)
        self.disc_ink = self.spread(np.array([N[c] for c in "@@&8"])[(self.noise[:SKY, :COLS] * 3.99).astype(int)])[:, :W]
        # signs of the light around the sun: denser towards it
        g = np.clip(self.glow[..., 0] * 1.05 + (self.noise[:SKY, :COLS] - 0.5) * 0.30, 0, 0.999)
        self.ray_ink = np.array([N[c] for c in "    ..':-=+*"])[(g * 11.99).astype(int)]
        self.under = self.mx if rise > 0.5 else self.sx
        self.path = 0.9 * rise if rise > 0.5 else float(np.clip((sun_up + 0.1) * 6, 0, 1))

    # ------------------------------------------------------------ one picture
    def frame(self, t, p, hour):
        self.light(hour)
        step = 0 if self.last is None else min(0.5, max(0, t - self.last))
        self.last, self.count = t, self.count + 1
        cover, grey, dark, rain, snow, fog, bolt, wind, bow, north, fall, fly, birds = (float(v) for v in p)
        breath = math.sin(t * 0.137) + math.sin(t * 0.0831 + 2) + math.sin(t * 0.0517 + 4)       # gusts, never twice the same
        wind = max(0.03, wind * (1 + 0.16 * breath))
        rain = rain * (1 + 0.10 * (math.sin(t * 0.191 + 1) + math.sin(t * 0.113)))
        self.drift += step * (3 + 13 * wind)               # added up, so a rising wind doesn't make anything jump
        self.sway += step * (6 + 26 * wind)
        self.flow += step * (0.7 + 0.9 * wind)
        dull = lambda c: (lambda m: (c + (m * np.array([1.03, 1, 0.95], F) - c) * grey) * (1 - dark))(c.mean(-1, keepdims=True))
        tones = dull(self.tones)
        clear = max(0.0, 1 - cover * 0.95 - fog * 0.3)
        flash = self.flash(t) * bolt if bolt > 0.02 else 0.0
        key = (self.sky_key, cover, grey, dark, snow, fog, bow)
        new = key != self.key and (self.key is None or self.count % self.every == 3)      # while the weather turns: every fourth picture
        if new:
            self.key = key
            self.scenery(dull, tones, clear, snow, fog, bow)
        top = self.canvas[PAD:PAD + SP, PAD:PAD + W]
        top[:] = self.heaven(t, tones, cover, grey, clear, flash, north, bow, new)
        ink = 0.35 + 0.65 * self.bright
        if self.dark > 0.05:
            self.stars(t, self.dark * max(clear, 0.15))
        if fall > 0.02:
            self.meteors(t, fall * self.dark)
        if birds > 0.05 and self.dark < 0.7:
            self.flock(t, birds * (1 - self.dark), tones)
        if flash > 0.01:
            self.lightning(t, flash)
        im = Image.fromarray(np.ascontiguousarray(top))
        im.paste(self.ground if flash < 0.01 else self.ground.point(lambda v: min(255, int(v * (1 + flash * 1.3)))), (0, 0), self.solid)
        top[:] = im
        glow = max(self.dark, dark * 1.8, fog * 0.4, 0.3 * (self.bright < 0.8))
        if glow > 0.05:
            glow = min(1, glow) * (0.93 + 0.05 * math.sin(t * 7.1) * math.sin(t * 2.3) + 0.02 * math.sin(t * 13.7))
            near = top[SP - 7 * GH:, 50 * GW:90 * GW]
            near[:] = np.minimum(255, near + self.lamp_px * np.float32(glow))
        self.smoke(t, wind, ink)
        self.canvas[PAD + SP:PAD + H, PAD:PAD + W] = np.asarray(self.water(t, wind, rain, fog, clear, tones, flash, min(1, max(glow, 0))))[:H - SP]
        self.life(t, flash)
        if fog > 0.02:
            self.fog(t, fog, tones)
        if rain > 0.02:
            self.rain(t, rain, wind, tones)
        if snow > 0.02:
            self.snowing(t, snow, wind, ink)
        if wind > 0.62 and rain < 0.5:
            self.leaves(t, min(1, (wind - 0.62) / 0.3) * (1 - rain), ink)
        if fly > 0.02:
            self.flies(t, fly)
        return self.canvas[PAD:PAD + H, PAD:PAD + W]

    def scenery(self, dull, tones, clear, snow, fog, bow):
        """The sky without clouds and the land in its light: only made when the weather or the hour turns."""
        shine, sun = 0.25 + 0.75 * clear, min(1, clear * 1.6) * (1 - bow)
        k = np.linspace(0, 2.999, SKY)
        i = k.astype(int)
        air = (tones[i] + (tones[i + 1] - tones[i]) * (k - i)[:, None].astype(F))[:, None].repeat(COLS, 1)
        air += (self.tones[4] - air) * self.glow * shine
        air += (CREAM - air) * self.halo * shine
        self.air = air
        px = soft(air * 0.42, SKY)
        px.paste(flat(air * 1.1, SKY), (0, 0), self.mask(self.ray_ink, 0.55 * shine))
        for disc, tone, much in ((self.sun_px, CREAM * 0.35 + YELLOW * 0.65, sun), (self.moon_px, CREAM, min(1, clear * 1.5))):
            if much > 0.01:
                px.paste(plain(tone * 0.62), (0, 0), Image.fromarray(bytes_(disc * np.float32(much))))
                px.paste(plain(tone * 0.55 + CREAM * 0.5), (0, 0), Image.fromarray(bytes_(disc * self.disc_ink * np.float32(much))))
        self.sky_px = px
        s = min(1.0, snow * 1.2)
        land = self.tone + (self.cold - self.tone) * s
        warm = 1 + (self.tones[4] / 235 - 1) * 0.40
        self.level = 0.30 + 0.72 * self.bright
        land = dull(land * self.level * warm)
        land = land + (tones[3] * 0.9 - land) * self.haze * (1 + fog)
        self.land_cells = land
        if s != self.white:
            self.white, self.cover = s, Image.fromarray(bytes_((self.signs[0] * (1 - s) + self.signs[1] * s) * 255))
        self.ground = soft(land * 0.26 + 3, SKY)
        self.ground.paste(flat(land * 1.22 + 6, SKY), (0, 0), self.cover)

    def heaven(self, t, tones, cover, grey, clear, flash, north, bow, new):
        """Clouds, northern lights and rainbow, on the sky. The clouds are drawn as strips now and then, and those glide in every picture."""
        if self.back is None or new or (north > 0.02 and self.count % 3 == 0):        # the northern lights are slow
            px, cells = self.sky_px, self.air.copy()
            if north > 0.02:
                px = self.aurora(px.copy(), cells, t, north * max(self.dark, 0.15))
            self.back = np.asarray(px), cells
        key = (self.sky_key, cover, grey, float(tones[0, 0]), clear)
        out, cells = self.back[0], self.back[1].copy()
        for n, v in enumerate((0.5, 1.0)):
            move = self.drift * v + n * 700
            s = self.strips[n]
            old = key != self.strip_key[n] and (self.strip_key[n] is None or self.count % self.every == 1 + n * self.every // 2)     # never both at once
            if old:
                self.strip_key[n] = key
            if old or s is None or not 0 <= move - s[0] < (self.MORE - 1) * GW:
                s, self.now[n] = self.strip(n, move, tones, cover, grey, clear), None
                self.strips[n] = s
            if self.now[n] is None or abs(move - self.now[n][0]) > 0.2:        # nobody sees less than a fifth of a point
                self.now[n] = move, glide(s[1], move - s[0]), glide(s[2], move - s[0])
            colour, through = self.now[n][1:]
            if flash > 0.01:
                colour = (colour + ((255 - through) * (CREAM / 255) - colour) * np.float32(flash * 0.6)).astype(np.uint16)
            out = ((out * through + 255) >> 8) + colour              # stays below 65536
            i, f = divmod((move - s[0]) / GW, 1)               # the same for the mirror in the water
            i, f = int(i), np.float32(f)
            tone, a = (q[:, i:i + COLS] * (1 - f) + q[:, i + 1:i + COLS + 1] * f for q in s[3:])
            if flash > 0.01:
                tone = tone + (CREAM - tone) * flash * 0.6
            cells += (tone - cells) * (a * 0.8)
        out = np.minimum(out, 255).astype(np.uint8)
        if bow > 0.02:
            k = bow * min(1, self.bright * 1.1)
            tone, px = flat(self.bow, SKY), Image.fromarray(out)
            px.paste(tone, (0, 0), flat(self.bow_a[..., 0] * k * 50, SKY))
            px.paste(tone, (0, 0), self.mask(self.bow_ink, self.bow_a[..., 0] * k))
            cells += (self.bow - cells) * self.bow_a * k * 0.8
            out = np.asarray(px)
        self.heaven_cells = cells
        return out

    def strip(self, n, move, tones, cover, grey, clear):
        """One layer of clouds, wider than the picture: where it begins, its colour, how much of the sky it lets through, and both for each sign."""
        cl, amount = ((self.clouds[1], 0.60), (self.clouds[0], 0.85))[n]
        lit = tones[3] * 0.42 + tones[2] * 0.22 + CREAM * 0.36 * self.bright + self.tones[4] * 0.12 * clear + 4
        shade = tones[0] * 0.50 + tones[1] * 0.45 + 8
        first = int(move // GW)
        at = np.arange(first, first + COLS + self.MORE + 1) % cl.shape[1]
        grain = self.noise[:SKY][:, at % 300]
        d = np.clip((cl[:, at] - (0.84 - cover * 0.46)) * 3.0, 0, 1) * np.linspace(1, 0.4, SKY, dtype=F)[:, None]
        g = self.puff[(np.clip(d * 1.05 + (grain - 0.5) * 0.34 * (d > 0.02), 0, 0.999) * 12.99).astype(int)]
        tone = lit + (shade - lit) * (d[..., None] * (0.55 + 0.35 * grey))
        a = np.clip(d * 2.2, 0, 1) * amount
        size = (len(at) * GW, SP)
        haze = np.asarray(Image.fromarray(bytes_(a * 180)).resize(size, Image.BILINEAR), F)[..., None] / 255
        ink = self.spread(g)[..., None] * np.float32(amount)
        body = np.asarray(Image.fromarray(bytes_(tone)).resize(size, Image.NEAREST), F)
        under = np.clip(tone.mean((0, 1)) * 0.42, 0, 255).astype(F)
        return first * GW, np.rint(under * haze * (1 - ink) + body * ink).astype(np.uint16), np.rint((1 - haze) * (1 - ink) * 255).astype(np.uint16), tone, a[..., None]

    def aurora(self, px, cells, t, much):
        x, y = np.arange(COLS, dtype=F)[None], np.arange(SKY, dtype=F)[:, None]
        light = np.zeros_like(cells)
        for k, (base, low, high) in enumerate(((10.5, "8ec07c", "458588"), (7.0, "689d6a", "b16286"))):
            foot = base + 2.0 * np.sin(x * 0.055 + t * 0.16 + k * 2) + 1.2 * np.sin(x * 0.13 - t * 0.21 + k)
            h = foot - y
            ray = np.interp((x[0] * 7 + 90 * np.sin(x[0] * 0.04 + t * 0.12) + t * (9 - 15 * k)) % 1024, np.arange(1024), self.rays)
            ray = np.clip((ray - 0.26) * 2.0, 0.06, 1)[None]
            a = np.where(h > 0, np.exp(-np.maximum(h, 0) / (2.6 + 4 * ray)), np.exp(np.minimum(h, 0) / 0.5)) * ray * (0.85 + 0.15 * math.sin(t * 0.53 + k * 2)) * (1 - 0.2 * k) * much
            light += (a[..., None] * (rgb(low) + (rgb(high) - rgb(low)) * np.clip(h / 9, 0, 1)[..., None])).astype(F)
        cells += light * 0.8
        px = ImageChops.add(px, soft(light * 0.45, SKY))
        px.paste(flat(light * 1.15 + 20, SKY), (0, 0), self.mask(self.pole, light.max(-1) / 130))
        return px

    def water(self, t, wind, rain, fog, clear, tones, flash, glow):
        world = self.heaven_cells + (self.land_cells * (1 + flash) - self.heaven_cells) * self.block
        world = world + self.lamp * rgb("d08030") * (0.5 * glow)
        r, k = np.arange(SEA, dtype=F)[:, None], np.arange(COLS + 3, dtype=F)[None]
        move = self.way * self.flow + self.begin             # waves: each row glides on its own, the front ones faster
        first, off = np.floor(move / GW), move % GW
        late = (off / GW).astype(F)[:, None]
        x = k - late                                       # where each sign is now. With its place in the row instead, light and mirror jump back every second
        deep = r / SEA
        rough = 0.5 + 0.9 * wind + 0.4 * rain
        f = self.flow
        shift = (np.sin(r * 1.9 - f * 1.7) + 0.6 * np.sin(r * 0.8 + x * 0.11 + f * 1.1)) * (0.2 + 2.0 * deep) * rough
        rows = np.clip(SKY - 1 - r * 1.62, 0, SKY - 1).astype(np.intp)
        place = np.clip(x + shift, 0, COLS - 1.001)
        cols = place.astype(np.intp)
        c = world[rows, cols] + (world[rows, cols + 1] - world[rows, cols]) * (place - cols)[..., None]
        c = c + (tones[1] * 0.55 + rgb("2f4f55") * (0.25 + 0.45 * self.bright) - c) * (0.22 + 0.33 * deep)[..., None]
        if fog > 0.02:
            c += (tones[3] * 0.8 - c) * (np.exp(-r / 5) * 0.6 * fog)[..., None]
        q = (k + first[:, None]).astype(F)
        wave = np.sin(q * 0.43 + r * 2.1 + f * 0.21) + np.sin(q * 0.187 - r * 1.3 - f * 0.33) + 0.8 * np.sin(q * 0.97 + r * 4.7 + f * 0.12) + (rough - 0.7) * 0.5
        wide = np.abs(((x + 0.5) * GW - self.under) / (22 + r * (9 if self.rise < 0.5 else 6)))
        gleam = np.exp(-wide ** 2) * (self.path * clear)
        level = np.clip((wave + 1.5 + gleam * 1.6) / 4.4, 0, 0.999)
        g = self.crest[(level * 10.99).astype(int)]
        spark = np.clip(gleam * 1.5 * np.clip(wave * 0.5 + 0.75, 0, 1), 0, 1)[..., None]
        tone = c * (0.75 + 0.5 * level[..., None]) + 10
        tone += (self.tones[4] * 0.45 + CREAM * 0.55 - tone) * spark
        low = c * 0.34
        low = low + (CREAM * 0.8 - low) * (spark * 0.28)
        px = soft(low[:, :-1] + (low[:, 1:] - low[:, :-1]) * late[..., None], SEA)
        ink, tone = self.ink8[g].transpose(0, 2, 1, 3).reshape(SEA, GH, -1).astype(np.uint16), np.repeat(bytes_(tone), GW, 1)
        cov, colour = self.sea_ink, self.sea_tone
        for i in range(SEA):                               # every row at its own place, to a part of a point
            cov[i] = glide(ink[i], off[i])
            colour[i] = tone[i, round(off[i] + 0.5):][:W]
        px = self.under_water(px)
        px.paste(Image.fromarray(colour.reshape(SEA * GH, W, 3)), (0, 0), self.lifted(Image.fromarray(cov.reshape(SEA * GH, W))))
        return px

    def under_water(self, px):
        """What is seen in the water, below the signs of the waves: boat.py."""
        return px

    def lifted(self, ink):
        """The signs of the waves, where high waves lift them: boat.py."""
        return ink

    # ------------------------------------------------------------ small things
    every = 4

    def wake(self):
        """It was out of sight for a while: the old light is no use."""
        self.key = None

    def life(self, t, flash):
        """What lives there: scenes.py."""

    @staticmethod
    def again(v, lap):
        """Another place every time: 0 to 1, never in a circle."""
        return (v + lap * 0.6180339887 + 0.137 * np.sin(lap * 12.9898 + v * 78.233)) % 1

    def stars(self, t, much):
        x, y, a, v, ph, kind = self.star
        a = (0.35 + 0.65 * a) * (0.62 + 0.38 * np.sin(t * (0.5 + 1.7 * v) + ph * 6.28) * np.sin(t * (0.23 + v * 0.3) + ph * 9))
        self.put(x * W, y ** 1.3 * SP * 0.86, np.where(kind > 0.93, N["*"], np.where(kind > 0.78, N["+"], N["."])), a * much, CREAM)

    def meteors(self, t, much):
        for lane in range(3):
            slot, f = divmod(t / 2.9 + lane * 0.37, 1)
            r = random.Random(int(slot) * 7 + lane)
            wait = r.uniform(0, 0.6)
            q = (f - wait) / 0.36
            if r.random() < 0.72 and 0 < q < 1:
                x, y = r.uniform(80, W * 0.95) - q * 210, r.uniform(4, 70) + q * 95
                n = np.arange(9)
                self.put(x + n * 7.5, y - n * 3.4, np.array([N[c] for c in "*+=--~-.."]), (1 - n / 9.5) * math.sin(math.pi * q) ** 0.6 * much, CREAM)

    def flock(self, t, much, tones):
        """A few birds, then a while nothing, then others from the other side."""
        lap, f = divmod(t / 34 + 0.25, 1)
        r = random.Random(int(lap) * 31 + 5)
        way, high, n = r.choice((-1, 1)), r.uniform(30, 95), r.randint(3, 7)
        i = np.arange(n)
        x = (f * 1.35 - 0.12) * (W + 120) - i * 21 - 7 * (i % 2)
        x = x if way > 0 else W - x
        y = high + np.where(i % 2, i * 6, -i * 4) + 6 * np.sin(t * 0.7 + i * 0.8) + 14 * math.sin(f * 5)
        flap = np.sin(t * (6.2 + (i % 3) * 0.5) + i * 1.9)
        left = np.where(flap > 0.3, N["\\"], np.where(flap > -0.35, N["-"], N["/"]))
        right = np.where(flap > 0.3, N["/"], np.where(flap > -0.35, N["-"], N["\\"]))
        self.put(x - 3, y, left, 0.95 * much, tones[0] * 0.10)
        self.put(x + 3, y, right, 0.95 * much, tones[0] * 0.10)

    def smoke(self, t, wind, ink):
        n = 11
        age = (np.arange(n) / n + t * 0.075) % 1
        lap = np.floor(np.arange(n) / n + t * 0.075) * n + np.arange(n)
        side = np.sin(lap * 2.4)
        x = (self.roof[0] + 0.3) * GW + age * (14 + 95 * wind) + (side * 7 + 5 * np.sin(age * 7 + lap)) * age
        y = self.roof[1] * GH - age * (78 - 30 * min(1, wind))
        sign = np.array([N[c] for c in ".oo()O()~~'"])[np.clip(age * 10 + side, 0, 10).astype(int)]
        self.put(x, y, sign, 0.75 * np.sin(np.minimum(1, age * 6) * 1.57) * (1 - age) ** 1.2, rgb("bdae93") * (0.45 + 0.55 * ink))

    def rain(self, t, much, wind, tones):
        n = min(190, int(25 + 160 * much))
        x0, y0, v, far, _, _ = self.drop[:, :n]
        slant = 0.10 + 0.42 * wind
        lap, f = np.divmod(y0 + t * (330 + 260 * far) / (H + 60), 1)
        y = f * (H + 60) - 30
        x = self.again(x0, lap) * (W + 200) - y * slant
        a = (0.30 + 0.55 * far) * min(1, much * 2.2)
        self.put(x, y, N["/"] if slant > 0.22 else N["|"], a, tones[3] * 0.45 + CREAM * 0.45 + 12)
        m = min(34, int(8 + 24 * much))                    # rings on the water
        x0, y0, ph, v, _, _ = self.ring[:, :m]
        lap, f = np.divmod(ph + t * (0.8 + 0.5 * v), 1)
        x, y = self.again(x0, lap) * W, SP + 10 + self.again(y0, lap) * (H - SP - 16)
        a, tone = (1 - f) * 0.85 * min(1, much * 2), tones[3] * 0.4 + CREAM * 0.55
        self.put(x, y, np.where(f < 0.18, N["."], N["o"]), a * (f < 0.42), tone)
        size = 3 + f * 9
        self.put(x - size, y, N["("], a * (f >= 0.42), tone)
        self.put(x + size, y, N[")"], a * (f >= 0.42), tone)

    def snowing(self, t, much, wind, ink):
        x0, y0, v, far, ph, kind = self.flake[:, :int(30 + 180 * min(1, much))]
        lap, f = np.divmod(y0 + t * (20 + 36 * far) / (H + 30), 1)
        x = (self.again(x0, lap) * W + self.sway * (0.4 + far) + np.sin(t * (0.6 + v) + ph * 6.28) * 11) % (W + 20) - 10
        sign = np.where(far > 0.7, N["*"], np.where(kind > 0.75, N["+"], np.where(kind > 0.4, N["."], N["'"])))
        self.put(x, f * (H + 30) - 15, sign, (0.40 + 0.6 * far) * min(1, much * 1.5), CREAM * (0.55 + 0.45 * ink))

    def leaves(self, t, much, ink):
        x0, y0, v, kind, ph, z = self.leaf
        lap, f = np.divmod(x0 + self.sway * (3.0 + 2.4 * v) / (W + 80), 1)
        y = 40 + self.again(y0, lap) * 260 + np.sin(t * (1.1 + v) + ph * 6.28) * 24 + np.sin(t * 2.7 + ph * 9) * 7
        turn = np.sin(t * (3 + 3 * v) + ph * 6.28)
        sign = np.where(turn > 0.5, N["`"], np.where(turn > 0, N["~"], np.where(turn > -0.5, N[","], N["v"])))
        for k, tone in enumerate(("fe8019", "fabd2f", "fb4934")):
            self.put(f * (W + 80) - 40, y, sign, 0.95 * much * ((kind * 3).astype(int) == k), rgb(tone) * (0.4 + 0.6 * ink))

    def flies(self, t, much):
        x0, y0, v, r, ph, q = self.fly
        x = x0 * W + 40 * np.sin(t * (0.21 + 0.2 * v) + ph * 6.28) + 16 * np.sin(t * (0.8 + 0.3 * q) + q * 6)
        y = 165 + y0 * 120 + 20 * np.sin(t * (0.33 + 0.2 * r) + q * 6.28)
        a = np.clip(np.sin(t * (0.9 + v) + ph * 6.28) * 1.3, 0, 1) * much
        for dx, dy, k in ((-5, 0, 0.22), (5, 0, 0.22), (0, -7, 0.18), (0, 7, 0.18)):
            self.put(x + dx, y + dy, N["."], a * k * 2, rgb("d8a020"))
        self.put(x, y, np.where(a > 0.7, N["*"], N["+"]), a, rgb("fff3a0"))

    def fog(self, t, much, tones):
        move = self.drift * 1.6 + t * 6
        first, fine = int(move // GW), move % GW
        off = int(fine)
        at = np.arange(first, first + COLS + 1) % 420
        rows = np.arange(SKY, dtype=F)[:, None]
        m = np.clip((self.mist[:, at] - 0.22) * 2.1, 0, 1) * np.exp(-((rows - SKY + 3) / 5.2) ** 2) * much
        g = np.array([N[c] for c in " .-~~==~-"])[(np.clip(m + (self.noise[:SKY][:, at % 300] - 0.5) * 0.3, 0, 0.999) * 8.99).astype(int)]
        tone = tones[3] * 0.75 + CREAM * 0.22 * self.bright + 10
        top = self.canvas[PAD:PAD + SP, PAD:PAD + W]
        px = Image.fromarray(np.ascontiguousarray(top))
        px.paste(plain(tone * 0.42), (0, 0), soft(m * 225, SKY, off))
        px.paste(plain(tone), (0, 0), self.mask(g, m * 1.4, fine))
        top[:] = px

    @staticmethod
    def flash(t):
        """How bright the lightning is now: one bright stroke, a second one, then it fades."""
        slot, f = divmod(t / 3.7, 1)
        r = random.Random(int(slot))
        if r.random() < 0.35:
            return 0.0
        f = f * 3.7 - r.uniform(0, 2.4)
        return 0.0 if f < 0 or f > 1.3 else max(math.exp(-f * 8), 0.75 * math.exp(-(f - 0.17) * 6) if f > 0.17 else 0)

    def lightning(self, t, much):
        r = random.Random(int(t / 3.7) + 77)
        xs, ys, sign, power = [], [], [], []
        todo = [(r.uniform(W * 0.28, W * 0.62), 16.0, 1.0)]
        while todo:
            x, y, k = todo.pop()
            while y < (SP - 28) * (1 if k == 1 else 0.7):
                way = r.choice((-1, -1, 0, 1, 1))
                xs.append(x + way * 2); ys.append(y); sign.append(N["/|\\"[1 + way]] if way else N["|"]); power.append(k)
                if k == 1 and r.random() < 0.2:
                    todo.append((x + way * 7, y + 10, 0.55))
                x, y = x + way * 5.6, y + 10
        a = np.array(power) * min(1, much * 1.5)
        for dx, k in ((-3, 0.25), (3, 0.25), (0, 1.0)):
            self.put(np.array(xs) + dx, np.array(ys), np.array(sign), a * k, CREAM)
