"""The fourth place for the welcome card: a small boat with a lamp on a big lake between mountains (lake.py takes turns with the others).
Somebody fishes, alone or with a friend. The water is calm or wavy. Sometimes they fall asleep and a bird sits down on the hat, and
sometimes something huge swims by underneath. Every trip is another one.  frame(t, numbers, hour) gives one picture."""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from lakeview import COLS, CREAM, F, GH, GW, H, INK, N, PAD, SEA, SKY, SP, W, Lake, bytes_, cloth, flat, rgb, soft
from scenes import SMOOTH, TURN, art, chance

TRIP, GLIDE = 150, 11                                # seconds on the lake, and for coming and going
BX, BY = 322, SP + 42                                # the boat: its middle, and the water around it
LC, LR = 66, 14                                      # signs of the picture of the boat, and the row and column of its middle:
MX, MY = 33.0 * GW, 13.0 * GH                        # there it floats and turns
TIP = (62.6 * GW, 6.1 * GH)                          # the end of the rod
HAT = (41.2 * GW, 5.15 * GH)                         # here the bird sits, when the head has sunk down
LAMP = (33.0 * GW, 1.6 * GH)
DEEP = H - SP
clip = lambda v: min(1.0, max(0.0, v))


def ease(v):
    return SMOOTH(clip(v))


def cover(part, px, much=1.0):
    """Puts a sprite on a part of the picture. much: one strength, or one for each row."""
    im, under = Image.fromarray(np.ascontiguousarray(px), "RGBX"), Image.fromarray(np.ascontiguousarray(part))
    solid = im.getchannel(3)
    if not isinstance(much, float) or much < 1:
        solid = Image.fromarray((np.asarray(solid) * np.uint16(256 * np.clip(much, 0, 1)) >> 8).astype(np.uint8))
    under.paste(im.convert("RGB"), (0, 0), solid)
    part[:] = under


def bled(px):
    """A sprite whose colour goes on beyond its edge, so that the edge stays clean when it is moved. px: its colour times how solid it is."""
    im = [np.asarray(Image.fromarray(np.clip(px[..., k], 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), F) for k in range(4)]
    far = np.stack(im[:3], -1) / np.maximum(im[3], 1)[..., None] * 255
    a = px[..., 3:] / 255
    return np.dstack([np.where(a > 0.10, px[..., :3] / np.maximum(a, 0.10), far), px[..., 3:]]).clip(0, 255).astype(F)


PAINT = {"y": rgb("fabd2f"), "Y": rgb("d79921"), "r": rgb("fb4934"), "s": rgb("e8b48a"), "b": rgb("83a598"), "B": rgb("458588"), "g": rgb("b8bb26"), "G": rgb("98971a"),
         "w": rgb("fbf1c7"), "k": rgb("bdae93"), "d": rgb("a5673f"), "h": rgb("d08b55"), "H": rgb("a86a3c"), "l": rgb("fff0a8"), "i": rgb("a86a3c"),
         "t": rgb("e0c89a"), "e": rgb("1d1512"), "x": rgb("d89a70"), "q": rgb("1d1512"), "o": rgb("fe8019"), "p": rgb("8a6a50"), "c": rgb("8ec07c")}
THIN = "t"                                           # no body behind it
BEHIND = {"e": "s", "q": "b"}                         # an eye: dark signs on this colour
MUCH = {"s": 0.88, "x": 0.88, "w": 0.80, "y": 0.72, "r": 0.66, "l": 0.95, "b": 0.80, "B": 0.66, "o": 0.85}                  # how bright the body is behind the signs

HULL = art(r"""
\____________________________________/
 \=-==-==-==-==-==-==-==-==-==-==-==/
  `-.____________________________.-'
"""), art(r"""
hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh
 HHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH
  HHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH
""")
POLE = art(r"""
 ,^.
[ # ]
 `T'
  |
  |
  |
  |
  |
  |
  |
  |
"""), art(r"""
 YYY
YlllY
 YYY
  i
  i
  i
  i
  i
  i
  i
  i
""")
ROD = art(r"""
            _.-'
        _.-'
    _.-'
_.-'
"""), art(r"""
            tttt
        tttt
    tttt
tttt
""")
BODY = {                                             # the one with the straw hat, looking to the right
    "awake": (art(r"""
    ____
  _/____\_
   (  ' '>
   (_  - )
  /~~~~~\\_
  |::::|`--o=
  |::::|__/\
"""), art(r"""
    yyyy
  yyrrrryy
   sssesex
   ssssex
  rrrrrrBBB
  BBBBBBBBBsp
  BBBBBBpppp
""")),
    "nod": (art(r"""

    ____
  _/____\_
   (  - ->
  /~~_-_)\_
  |::::|`--o=
  |::::|__/\
"""), art(r"""

    yyyy
  yyrrrryy
   sssesex
  rrssssrBB
  BBBBBBBBBsp
  BBBBBBpppp
""")),
    "sleep": (art(r"""

     ____
   _/____\_
    ( -_-)>
  /~~\ o_)._
  |::::|`--o=
  |::::|__/\
"""), art(r"""

     yyyy
   yyrrrryy
    ssesesx
  rrrsesssBB
  BBBBBBBBBsp
  BBBBBBpppp
"""))}
FRIEND = {                                           # with a woolly hat and a beard; turned around when put into the boat
    "awake": (art(r"""
     o
    /~~\
   [====]
   (  ' '>
   (%%_%%)
  /;;%%;\\_
  |;;;;|`--o=
  |;;;;|__/\
"""), art(r"""
     w
    rrrr
   wwwwww
   sssesex
   dddedd
  GGddddGGG
  GGGGGGGGGsp
  GGGGGGpppp
""")),
    "sleep": (art(r"""

      o
     /~~\
    [====]
    ( - ->
  /;(%%o%)\_
  |;;%%;|--o=
  |;;;;|__/\
"""), art(r"""

      w
     rrrr
    wwwwww
    ssesex
  GGdddeddGG
  GGGddGGGGsp
  GGGGGGpppp
"""))}
FRIEND["nod"] = FRIEND["sleep"]
THINGS = art(r"""
   ><>
  \~~~/  ____
   \_/  |_[]_|
"""), art(r"""
   bbb
  iiiii  dddd
   kkk  dddddd
""")
THINGS = THINGS[0], [r.replace("i", "k") for r in THINGS[1]]
BIRD = {"sit": (art(r"""
   __
  (' >
 /))_)
='"``
"""), art(r"""
   bb
  bqbY
 BBooo
BBBYY
""")), "up": (art(r"""
 |\\ __
  \\(' >
=-_)__)
"""), art(r"""
 BB bb
  BBbqbY
BBbbooo
""")), "down": (art(r"""
     __
  __(' >
=-//)__)
 |/
"""), art(r"""
     bb
  bbbqbY
BBBBbooo
 BB
"""))}
FLOAT = art(r"""
 !
(_)
"""), art(r"""
 t
rrr
""")


def turned(rows, tones):
    wide = max(len(r) for r in rows + tones)
    rows, tones = ([r.ljust(wide)[::-1] for r in v] for v in (rows, tones))
    return ["".join(a if b in BEHIND else a.translate(TURN) for a, b in zip(*v)) for v in zip(rows, tones)], tones


class Boat(Lake):
    every = 8

    def __init__(self):
        super().__init__()
        self.kept, self.left_at, self.visit, self.sea, self.roll, self.lit_key, self.beast_key = {}, None, 0, 0.3, 0.0, None, None
        y, x = np.mgrid[0:LR * GH, 0:LC * GW].astype(F)
        self.near = (np.exp(-np.hypot(x - LAMP[0], y - LAMP[1]) / 95) * 1.35)[..., None] * (rgb("ffc878") / 255)
        self.birds = {(k, left): self.sprite(*(turned(*v) if left else v), 0.62) for k, v in BIRD.items() for left in (False, True)}
        self.bob = self.sprite(*FLOAT, 0.8)
        self.sleepy = [self.sprite(["z"], ["w"], 0, bare=True, big=k) for k in (1.1, 1.5, 1.9)]
        self.oh = self.sprite(["!"], ["y"], 0, bare=True, big=2.1)
        self.beasts = {}
        y, x = np.mgrid[0:230, 0:260].astype(F)
        d = np.hypot(x - 130, (y - 115) * 1.1)
        self.shine_px = bytes_((np.exp(-d / 30) * 0.95 + np.exp(-d / 85) * 0.42 - np.exp(-122 / 85) * 0.42).clip(0)[..., None] * rgb("e09038")).astype(np.uint16)

    def poses(self):
        """Everything that is drawn once, in small steps, so that no picture has to wait for it later."""
        for mate in ("", "awake", "sleep"):
            for pose in BODY:
                yield self.crew(pose, mate)
        for kind in range(3):
            yield self.creature(kind)

    def creature(self, kind):
        if kind not in self.beasts:
            self.beasts[kind] = (self.whale, self.serpent, self.kraken)[kind]()
        return self.beasts[kind]

    # ------------------------------------------------------------ what is made of signs
    def sprite(self, rows, tones, much=0.5, bare=False, big=1):
        """Signs with a soft body behind them, as points: colour times how solid it is, and how solid it is."""
        wide = max(len(r) for r in rows + tones)
        rows, tones = [r.ljust(wide) for r in rows], [r.ljust(wide) for r in tones]
        tones += [" " * wide] * (len(rows) - len(tones))
        g = np.array([[N[c] for c in r] for r in rows])
        body = np.array([[c != " " and c not in THIN and not bare for c in r] for r in tones])
        tone = np.repeat(np.repeat(np.array([[PAINT.get(c, INK) for c in r] for r in tones], F), GH, 0), GW, 1)
        under = np.array([[PAINT.get(BEHIND.get(c, c), INK) * MUCH.get(BEHIND.get(c, c), much) for c in r] for r in tones], F)
        under = np.repeat(np.repeat(under, GH, 0), GW, 1)
        n, m = g.shape
        a = Image.fromarray(bytes_(np.pad(body, 1) * 255.0)).resize(((m + 2) * GW, (n + 2) * GH), Image.NEAREST).filter(ImageFilter.GaussianBlur(3.6))
        a = np.clip((np.asarray(a, F)[GH:-GH, GW:-GW] / 255 - 0.40) * 5, 0, 1) * 0.97
        ink = self.spread(g)
        solid = np.maximum(a, ink)[..., None]
        height = np.linspace(1.12, 0.80, n * GH, dtype=F)[:, None, None]
        px = np.dstack([(under * height * (1 - ink)[..., None] + tone * 1.12 * ink[..., None]) * solid, solid * 255]).astype(F)
        if big != 1:
            px = np.asarray(Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGBX").resize((round(m * GW * big), round(n * GH * big)), Image.BICUBIC), F)
        return bled(px)

    def crew(self, pose, mate):
        """The boat with everybody in it. Kept: it is drawn once."""
        if (pose, mate) not in self.kept:
            g, c = [[" "] * LC for _ in range(LR)], [[" "] * LC for _ in range(LR)]

            def lay(part, x, y):
                rows, tones = part
                for i, tones_ in enumerate(tones):
                    for j, tone in enumerate(tones_):
                        if tone != " ":
                            c[y + i][x + j], g[y + i][x + j] = tone, rows[i][j] if j < len(rows[i]) else " "
            lay(POLE, 31, 0)
            lay(ROD, 47, 6)
            lay(BODY[pose], 36, 11 - len(BODY[pose][0]))
            if mate:
                lay(turned(*ROD), LC - 47 - 15, 6)
                part = turned(*FRIEND[mate])
                lay(part, LC - 36 - len(part[0][0]) + 1, 11 - len(part[0]))
            else:
                lay(THINGS, 17, 8)
            lay(HULL, 14, 11)
            px = self.sprite(["".join(r) for r in g], ["".join(r) for r in c], 0.50)
            lines = Image.new("L", (LC * GW * 4, LR * GH * 4))
            pen, q = ImageDraw.Draw(lines), np.linspace(0, 1, 24)
            for way in (1, -1) if mate else (1,):
                x = MX + way * (46.5 * GW - MX + (TIP[0] - 46.5 * GW) * q)
                y = 126 + (TIP[1] - 126) * q ** 0.93
                w = 1.7 - 1.0 * q
                pen.polygon([(4 * a, 4 * b) for a, b in [*zip(x, y - w), *zip(x[::-1], (y + w)[::-1])]], fill=255)
            a = np.asarray(lines.resize((LC * GW, LR * GH), Image.BOX), F)[..., None] / 255
            free = a * (1 - px[..., 3:] / 255 * (np.abs(np.arange(LC * GW) - MX) < 13 * GW)[None, :, None])
            px = np.dstack([px[..., :3] * (1 - free) + rgb("d9a45f") * free, np.maximum(px[..., 3:], free * 255)])                # colours only matter where it is solid
            px[..., :3] = np.where((px[..., 3:] < 3) | (a > 0.02) & (px[..., 3:] <= free * 255 + 1), rgb("d9a45f") * (a > 0), px[..., :3])
            self.kept[pose, mate] = [(px[3 * GH:, 13 * GW:53 * GW], self.near[3 * GH:, 13 * GW:53 * GW], 13 * GW, 3 * GH), (px[:4 * GH, 30 * GW:36 * GW], self.near[:4 * GH, 30 * GW:36 * GW], 30 * GW, 0)] + [
                (px[5 * GH:11 * GH, l * GW:(l + 13) * GW], self.near[5 * GH:11 * GH, l * GW:(l + 13) * GW], l * GW, 5 * GH) for l in ((53, 0) if mate else (53,))]
        return self.kept[pose, mate]

    def beast(self, mask, eye, spots, power, tail):
        """Something huge, looking to the right: its outline and its skin in signs. mask = where it is, in points."""
        h, w = mask.size[1], mask.size[0]
        n, m = h // GH, w // GW
        inner = mask.filter(ImageFilter.MinFilter(7))
        line = np.asarray(Image.fromarray(bytes_(np.asarray(mask, F) - np.asarray(inner, F))).resize((m * 3, n * 5), Image.BOX), F) / 255
        full = np.asarray(mask.resize((m, n), Image.BOX), F) / 255
        edge = line.reshape(n, 5, m, 3).mean((1, 3)) > 0.13
        r = np.random.default_rng(3)
        skin = np.array([N[c] for c in "      (  .  ) :  "])[r.integers(0, 17, (n, m))]
        g = np.where(edge, self.match(line * 1.4, "/\\_-'`,.()~\"|"), np.where(full > 0.6, skin, N[" "]))
        ink = self.spread(g)
        a = np.asarray(mask.filter(ImageFilter.GaussianBlur(3)), F) / 255
        up = np.linspace(0, 1, n * GH, dtype=F)[:, None, None]
        tone = np.where(np.repeat(np.repeat(edge, GH, 0), GW, 1)[..., None], rgb("a9d0b8"), rgb("5f9088"))
        rim = np.asarray(ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(3))).filter(ImageFilter.GaussianBlur(0.9)), F)[:, :, None] / 255
        solid = np.maximum(np.maximum(a * 0.86, ink * 0.8)[..., None], rim)
        px = (rgb("10262b") + (rgb("2c4f50") - rgb("10262b")) * up) * (1 - ink)[..., None] + tone * ink[..., None]
        px = px + (rgb("8fc0ac") - px) * np.minimum(1, rim * 1.2)
        glow = np.zeros((n * GH, m * GW, 3), F)                    # its own light: seen best at night
        y, x = np.mgrid[0:n * GH, 0:m * GW].astype(F)
        for sx, sy, size, colour in [(*eye, 5.5, "fabd2f")] + [(*s, 2.6, "8ec07c") for s in spots]:
            d = np.hypot(x - sx, y - sy)
            glow += (np.clip(size + 0.5 - d, 0, 1) + 0.55 * np.exp(-d / size))[..., None] * rgb(colour)
        d = np.hypot((x - eye[0] - 1.5) * 2.2, y - eye[1])
        glow *= (1 - np.clip(4.4 - d, 0, 1))[..., None]
        body, glow = bled(np.dstack([px * solid, solid * 255])), np.dstack([glow, glow[..., 0] * 0])
        return [(b, g_) for b, g_ in ((body.astype(F), glow), (body[:, ::-1].astype(F), glow[:, ::-1]))], power, tail

    def whale(self):
        w, h = 52 * GW, 9 * GH
        im = Image.new("L", (w, h))
        pen, x = ImageDraw.Draw(im), np.linspace(0, 1, 90)
        thick = 41 * np.sin(np.pi * np.clip(x, 0, 1) ** 1.5) ** 0.62 + 4 * (1 - x)
        mid = 62 - 8 * (1 - x) ** 2
        at = 42 + x * (w - 50)
        pen.polygon([*zip(at, mid - thick * 0.92), *zip(at[::-1], (mid + thick * 1.05)[::-1])], fill=255)
        pen.polygon([(60, 52), (6, 18), (22, 52), (4, 92), (60, 60)], fill=255)
        pen.polygon([(218, 92), (168, 116), (184, 88)], fill=255)
        pen.polygon([(196, 26), (160, 4), (166, 28)], fill=255)
        return self.beast(im, (w - 52, 56), [(70 + 27 * k, 60 + 7 * math.sin(k * 1.1)) for k in range(8)], 9, 0.0)

    def serpent(self):
        w, h = 74 * GW, 8 * GH
        im = Image.new("L", (w, h))
        pen, x = ImageDraw.Draw(im), np.linspace(0, 1, 160)
        at, mid = 6 + x * (w - 70), 54 + 0 * x
        thick = 2 + 17 * np.clip(x * 1.9, 0, 1) ** 0.8
        pen.polygon([*zip(at, mid - thick), *zip(at[::-1], (mid + thick)[::-1])], fill=255)
        pen.polygon([(w - 82, 34), (w - 58, 26), (w - 8, 48), (w - 4, 58), (w - 40, 66), (w - 16, 72), (w - 62, 80), (w - 84, 72)], fill=255)       # its head
        pen.polygon([(w - 60, 30), (w - 92, 10), (w - 78, 38)], fill=255)
        for k in range(11):
            j = 120 + k * 30
            pen.polygon([(j, 42), (j - 7, 22), (j + 15, 41)], fill=255)
        return self.beast(im, (w - 46, 45), [(80 + 32 * k, 56) for k in range(10)], 15, 1.0)

    def kraken(self):
        w, h = 58 * GW, 9 * GH
        im = Image.new("L", (w, h))
        pen, x = ImageDraw.Draw(im), np.linspace(0, 1, 70)
        for k in range(6):                                 # its arms stream behind it
            y0, way = 36 + 9 * k, (k - 2.5) / 2.5
            y = y0 + way * 26 * (1 - x) ** 1.2 + 8 * np.sin(x * 9 + k * 2.1) * (1 - x)
            at, thick = 8 + 11 * (k * 7 % 5) + x * (232 - 11 * (k * 7 % 5)), 1.6 + 5.4 * x
            pen.polygon([*zip(at, y - thick), *zip(at[::-1], (y + thick)[::-1])], fill=255)
        x = np.linspace(0, 1, 60)
        thick = 42 * np.sin(np.pi * (0.12 + 0.88 * x)) ** 0.7 * (1 - 0.35 * x)
        at = 218 + x * (w - 226)
        pen.polygon([*zip(at, 58 - thick), *zip(at[::-1], (58 + thick)[::-1])], fill=255)
        pen.polygon([(w - 70, 36), (w - 40, 6), (w - 26, 46)], fill=255)
        pen.polygon([(w - 70, 80), (w - 40, 110), (w - 26, 70)], fill=255)
        return self.beast(im, (252, 50), [(60 + 26 * k, 58 + 15 * math.sin(k * 2.2)) for k in range(6)], 10, 1.0)

    # ------------------------------------------------------------ the land
    def land(self):
        super().land()                                       # rainbow and northern lights
        r = np.random.default_rng(16)
        fx = (np.arange(COLS * 3) + 0.5) / 3 * GW / W
        ridge, jag = cloth(1, 1024, 1.1, 51)[0], cloth(1, 1024, 0.7, 54)[0] - 0.5
        ridge, jag = np.interp(fx * 350, np.arange(1024), ridge), np.interp(fx * 350, np.arange(1024), jag)
        peak = lambda c, wide, tall, sharp=1.15: tall * np.maximum(0, 1 - np.abs(fx - c) / wide) ** sharp
        back = np.maximum.reduce([peak(0.36, 0.22, 122), peak(0.60, 0.20, 104), peak(0.76, 0.18, 132), peak(0.02, 0.2, 120)]) + 44 * (ridge - 0.45) + 12 * jag + 8
        front = np.maximum.reduce([peak(0.17, 0.25, 196, 1.3), peak(0.90, 0.24, 188, 1.25), peak(0.04, 0.12, 96), peak(0.30, 0.10, 58)]) + 40 * (np.roll(ridge, 70) - 0.45) + 22 * jag
        shore = 11 + 25 * np.abs(2 * fx - 1) ** 2.2 + 4 * np.sin(fx * 17) + 7 * jag
        yy, middle = SP - (np.arange(SKY * 5) + 0.5) * GH / 5, SP - (np.arange(SKY)[:, None] + 0.5) * GH
        grid, white = np.zeros((SKY, COLS), int), np.zeros((SKY, COLS), int)
        tone, cold = np.zeros((SKY, COLS, 3), F), np.zeros((SKY, COLS, 3), F)
        haze, solid = np.zeros((SKY, COLS), F), np.zeros((SP, W), F)
        coarse, slow = r.random((SKY, COLS)), cloth(SKY * 8, 420, 1.2, 29)[4::8, :COLS]
        pick = lambda text: np.array([N[c] for c in text])
        for edge, far, cap in ((back, 0.50, 62), (front, 0.24, 88), (shore, 0.05, None)):
            e = edge.reshape(COLS, 3).mean(1)
            line = np.clip(1.25 - np.abs(yy[:, None] - (edge - 2.5)[None]) / 2.6, 0, 1)
            out = self.match(line, "/\\_-'`,.^~\"" if cap else "^/\\,'\"")
            on = line.reshape(SKY, 5, COLS, 3).max((1, 3)) > 0.5
            inside = (middle < e[None] - 3) & ~on
            side = np.gradient(np.convolve(np.pad(e, 3, "edge"), np.ones(7) / 7, "valid"))[None] * 0.10 + (slow - 0.5) * 1.4
            for g, c, winter in ((grid, tone, False), (white, cold, True)):
                if cap:
                    snowy = middle + 34 * (slow - 0.5) + 16 * (coarse - 0.5) + 10 * side > (cap * 0.35 if winter else cap)
                    snowy &= ~((side < -0.35) & (coarse < 0.45))
                    sign = np.where(snowy, pick(" .  '   . * ,")[(coarse * 12.99).astype(int)], np.where(side > 0.05, pick(" /  .' / ,")[(coarse * 9.99).astype(int)], pick("\\: ;\\.% \\,")[(coarse * 9.99).astype(int)]))
                    rock = rgb("5f6f74") + (rgb("b3a79a") - rgb("5f6f74")) * np.clip(0.45 + side, 0, 1)[..., None]
                    snow = rgb("8fa6b6") + (CREAM - rgb("8fa6b6")) * np.clip(0.55 + side * 0.9, 0, 1)[..., None]
                    body, rim = np.where(snowy[..., None], snow, rock), np.where((middle > (cap * 0.3 if winter else cap * 0.9))[..., None], CREAM, rgb("cbbfa9"))
                else:                                        # a dark wood on the other side of the lake
                    sign = pick("^|/^\\'^|\"^")[(coarse * 9.99).astype(int)]
                    body = rgb("4f6b4a") + (rgb("8a9a50") - rgb("4f6b4a")) * slow[..., None]
                    body = np.where((coarse > 0.45)[..., None], rgb("ebdbb2"), body) if winter else body
                    rim = np.broadcast_to(rgb("ebdbb2") if winter else rgb("98a85a"), body.shape)
                g[inside], g[on] = sign[inside], out[on]
                c[inside], c[on] = body.astype(F)[inside], np.broadcast_to(rim, body.shape)[on]
            haze[inside | on] = far
            solid = np.maximum(solid, np.clip(np.interp(np.arange(W) / W, fx, edge)[None] - (SP - np.arange(SP)[:, None] - 0.5) + 0.5, 0, 1))
        self.fir, self.lit, self.roof = np.zeros((SKY, COLS), bool), np.zeros((SKY, COLS), bool), (0, 0)
        self.signs, self.tone, self.cold, self.haze = (self.spread(grid)[:, :W], self.spread(white)[:, :W]), tone, cold, haze[..., None]
        self.solid = Image.fromarray(bytes_(solid * 255))
        whole = np.asarray(Image.fromarray(bytes_(solid * 255)).resize((W // GW * GW, SP)), F)
        self.block = np.pad(whole.reshape(SKY, GH, -1, GW).mean((1, 3)) / 255, ((0, 0), (0, 1)), "edge")[:, :COLS, None]
        self.lamp, self.lamp_px = np.zeros((SKY, COLS, 1), F), np.zeros((7 * GH, 40 * GW, 3), F)

    def scenery(self, dull, tones, clear, snow, fog, bow):
        super().scenery(dull, tones, clear, snow, fog, bow)
        warm = 1 + (self.tones[4] / 235 - 1) * 0.30
        pale = np.clip((self.tone + (self.cold - self.tone) * min(1.0, snow * 1.2)).mean(-1, keepdims=True) / 235 - 0.42, 0, 0.5)              # snow shines, wood and rock don't
        self.ground = soft(self.land_cells * (0.30 + 0.75 * pale) + 3, SKY)
        self.ground.paste(flat(self.land_cells * 1.15 + 6, SKY), (0, 0), self.cover)
        self.light_on = np.clip(dull((np.ones((1, 1, 3), F) * CREAM * self.level * warm).astype(F))[0, 0] / CREAM, 0.13, 1.4).astype(F)      # on everything in the boat

    def smoke(self, *_):
        pass

    # ------------------------------------------------------------ the story
    def wake(self):
        super().wake()
        self.left_at = None                                    # another trip when you see it again

    def plan(self, t):
        """Who is where at this moment."""
        if self.left_at is None:
            self.left_at, self.visit = t - GLIDE, self.visit + 1      # the first boat is there already
        lap, s = divmod(t - self.left_at, TRIP)
        key = self.visit, int(lap)
        p = dict(s=s, mate="awake" if chance(*key, "friend") < 0.5 else "", pose="awake", bird=None, beast=None, oh=0.0, doze=None, mate_doze=None)
        p["x"] = BX - (W + 60) * (1 - ease(s / GLIDE)) + (W + 60) * ease((s - TRIP + GLIDE) / GLIDE)
        p["cast"] = ease((s - GLIDE - 0.5) / 1.6) * (1 - ease((s - TRIP + GLIDE + 2.5) / 1.6))
        if lap == 0 or chance(*key, "sleep") < 0.75:       # they fall asleep
            a = 34 + 22 * chance(*key, "when")
            b = a + 38 + 18 * chance(*key, "long")
            if a - 6 < s < a:
                p["pose"] = "nod" if (s - a) % 2.0 > 1.15 else "awake"
            elif a <= s < b:
                p["pose"], p["doze"] = "sleep", s - a
            if chance(*key, "bird") < 0.9 and a + 5 < s < b + 4:
                p["bird"] = s - a - 5, s - b, chance(*key, "side") < 0.5
        if p["mate"] and chance(*key, "mate sleeps") < 0.35:
            a = 70 + 20 * chance(*key, "mate when")
            if a < s < a + 40:
                p["mate"], p["mate_doze"] = "sleep", s - a
        if chance(*key, "beast") < 0.8:
            kind = int(chance(*key, "kind") * 3)
            left, fast = chance(*key, "way") < 0.5, 36 + 10 * chance(*key, "fast")
            wide = self.creature(kind)[0][0][0].shape[1]
            q = (s - 14 - 62 * chance(*key, "beast when")) * fast - wide / 2 - 10
            if -wide / 2 - 10 < q < W + wide / 2 + 10:
                x = W - q if left else q
                p["beast"] = kind, left, x, 101 + 5 * math.sin(s * 0.5)
                p["oh"] = ease((q - 110) / 25) * (1 - ease((q - 260) / 30))
        return p

    # ------------------------------------------------------------ on the water
    def swell(self, x, y):
        """How high the water stands: the same waves lift the boat, the floats and the picture of the water. y = points below the horizon."""
        q = self.roll
        return (0.62 * np.sin(x * 0.0205 - q * 1.15 + y * 0.034) + 0.38 * np.sin(x * 0.0335 + q * 0.83 + y * 0.055 + 1.3)) * self.high * (0.10 + 0.0112 * y)

    def lifted(self, ink):
        """The signs of the water, lifted by the waves."""
        xs, ys = np.linspace(0, W, 16).astype(int), np.array([0, 24, 60, 100, SEA * GH])
        gx, gy = np.meshgrid(xs.astype(float), ys.astype(float))
        sy = np.clip(gy + self.swell(gx, gy) * np.minimum(1, gy / 24), 0, SEA * GH)
        sx = gx + 2.2 * np.sin(gy * 0.09 - self.roll * 1.6) * np.minimum(1, gy / 24)
        sx[:, 0], sx[:, -1] = 0, W
        q = np.stack([sx[:-1, :-1], sy[:-1, :-1], sx[1:, :-1], sy[1:, :-1], sx[1:, 1:], sy[1:, 1:], sx[:-1, 1:], sy[:-1, 1:]], -1).reshape(-1, 8).tolist()
        boxes = [(a, c, b, d) for c, d in zip(ys.tolist(), ys[1:].tolist()) for a, b in zip(xs.tolist(), xs[1:].tolist())]
        return ink.transform(ink.size, Image.MESH, list(zip(boxes, q)), Image.BILINEAR)

    @staticmethod
    def pose(px, mx, my, x, y, angle=0.0):
        """A sprite, turned, with its point (mx, my) at (x, y), also between two points. Gives its points and where they begin."""
        h, w = px.shape[:2]
        c, s = math.cos(angle), math.sin(angle)
        corner = [(x + (u - mx) * c - (v - my) * s, y + (u - mx) * s + (v - my) * c) for u in (0, w) for v in (0, h)]
        x0, y0 = max(-PAD, math.floor(min(q[0] for q in corner)) - 1), max(-PAD, math.floor(min(q[1] for q in corner)) - 1)
        x1, y1 = min(W + PAD, math.ceil(max(q[0] for q in corner)) + 1), min(H + PAD, math.ceil(max(q[1] for q in corner)) + 1)
        if x1 <= x0 or y1 <= y0:
            return None
        im = px if px.dtype == np.uint8 else np.clip(px, 0, 255).astype(np.uint8)
        im = Image.fromarray(im, "RGBX")
        dx, dy = x0 - x, y0 - y
        out = im.transform((x1 - x0, y1 - y0), Image.AFFINE, (c, s, dx * c + dy * s + mx, -s, c, -dx * s + dy * c + my), Image.BILINEAR)
        return np.asarray(out), x0, y0

    def show(self, posed, much=1.0):
        if posed is None or isinstance(much, float) and much <= 0.01:
            return
        px, x, y = posed
        part = self.canvas[PAD + y:PAD + y + px.shape[0], PAD + x:PAD + x + px.shape[1]]
        cover(part, px, much)

    def lighted(self, px, more=0.0):
        return px * np.append(np.minimum(1.5, self.light_on * (1 + self.flash_now) + more * np.array([1, 0.8, 0.5], F)), 1).astype(F)

    def spot(self, x, y):
        """A point of the picture of the boat, on the screen."""
        x0, y0, a = self.at
        return x0 + (x - MX) * math.cos(a) - (y - MY) * math.sin(a), y0 + (x - MX) * math.sin(a) + (y - MY) * math.cos(a)

    def water(self, t, wind, rain, fog, clear, tones, flash, glow):
        p = self.now_plan = self.plan(t)
        near = 0.0
        if p["beast"]:
            near = math.exp(-((p["beast"][2] - p["x"]) / 150) ** 2)
        self.flash_now = flash
        self.lamp_on = min(1, max(self.dark, self.gloom * 1.7, fog * 0.45, 2.2 * (0.95 - self.bright), 0.10))
        self.power = self.lamp_on * (0.95 + 0.03 * math.sin(t * 7.3) * math.sin(t * 2.1) + 0.02 * math.sin(t * 12.7))
        x, y = p["x"], BY - SP
        lift = (self.swell(x - 60, y) + self.swell(x, y) + self.swell(x + 60, y)) / 3
        slope = (self.swell(x + 90, y) - self.swell(x - 90, y)) / 180
        moving = (ease(p["s"] / 2) * (1 - ease((p["s"] - 4) / (GLIDE - 4))) + ease((p["s"] - TRIP + GLIDE) / 4))
        self.at = x, BY - lift * 0.9 - 5 * near, -slope * 1.05 + 0.035 * near * math.sin(t * 2.9) - 0.018 * moving + 0.007 * math.sin(self.roll * 0.9)
        steady = self.light_on, round(self.lamp_on * 24) / 24, round(flash * 12) / 12
        key = p["pose"], p["mate"], *steady[1:], *np.rint(self.light_on * 60).astype(int).tolist()
        if key != self.lit_key:                            # the light on the boat: only when it changes
            self.lit_key = key
            self.lit_parts = [(np.minimum(255, px * np.concatenate([steady[0] * (1 + steady[2]) + near_ * np.float32(steady[1]), np.ones_like(near_[..., :1])], 2)).astype(np.uint8), u, v)
                              for px, near_, u, v in self.crew(p["pose"], p["mate"])]
        self.boat = [self.pose(px, MX - u, MY - v, *self.at) for px, u, v in self.lit_parts]
        self.t = t
        return super().water(t, max(wind, 0.95 * self.sea), rain, fog, clear, tones, flash, 0.0)

    def under_water(self, px):
        """The mirror of the boat, and whatever swims there."""
        px = np.asarray(px).copy()
        p = self.now_plan
        if p["beast"]:
            self.below(px, self.t, *p["beast"])
        if self.boat[0]:
            b, x0, y0 = self.boat[0]
            foot = self.at[1] + 2
            top = math.ceil(foot) - SP
            tall, wide = min(96, px.shape[0] - top), b.shape[1]
            edge = np.arange(0, tall + 12, 12).clip(0, tall)
            ry = foot - y0 - (edge + top + SP - foot) / 0.62
            dx = (1.2 + 3.0 * self.sea) * np.sin(edge * 0.13 - self.roll * 2.1) * np.minimum(1, edge / 24)
            mesh = [((0, int(a), wide, int(c)), (d, u, e, v, wide + e, v, wide + d, u)) for a, c, d, e, u, v in zip(edge, edge[1:], dx, dx[1:], ry, ry[1:]) if c > a]
            m = np.asarray(Image.fromarray(b, "RGBX").transform((wide, tall), Image.MESH, mesh, Image.BILINEAR))
            l, r = max(0, x0), min(W, x0 + wide)
            if r > l:
                cover(px[top:top + tall, l:r], m[:, l - x0:r - x0], (0.56 * (1 - np.arange(tall) / 100) * (1 - 0.35 * self.sea))[:, None])
        return Image.fromarray(px)

    def below(self, px, t, kind, left, x, y):
        """Something huge under the boat. Its body bends, more towards the tail."""
        sides, power, tail = self.creature(kind)
        body, glow = sides[left]
        h, w = body.shape[:2]
        x0, y0 = math.floor(x - w / 2), math.floor(y - h / 2) - 14
        fx, fy = x - w / 2 - x0, y - h / 2 - 14 - y0
        xs = np.append(np.arange(0, w, 14), w)
        far = xs / w if left else 1 - xs / w               # 0 = the head, 1 = the tail
        bend = power * (0.12 + 0.88 * far ** (1.0 if tail else 1.6)) * np.sin(far * (8.5 if tail else 3.2) - t * (2.1 if tail else 1.7))
        bend = bend + 0.6 * self.swell(x0 + xs.astype(float), y)
        size = w + 2, h + 28
        mesh = [((int(a), 0, int(b), size[1]), (a - fx, -14 - fy - p, a - fx, h + 14 - fy - p, b - fx, h + 14 - fy - q, b - fx, -14 - fy - q)) for a, b, p, q in zip(xs, xs[1:], bend, bend[1:])]
        mesh.append(((int(w), 0, w + 2, size[1]), (w - fx, -14 - fy - bend[-1], w - fx, h + 14 - fy - bend[-1], w + 2 - fx, h + 14 - fy - bend[-1], w + 2 - fx, -14 - fy - bend[-1])))
        key = kind, left, round(self.dark * 20), *np.rint(self.light_on * 40).astype(int).tolist()
        if key != self.beast_key:                          # its light, too: only when it changes
            light = np.append(np.clip(self.light_on * 0.9, 0.42, 1.0), 1).astype(F)
            self.beast_key, self.beast_px = key, Image.fromarray(np.minimum(255, body * light + glow * np.float32(0.45 + 0.5 * self.dark)).astype(np.uint8), "RGBX")
        im = self.beast_px
        im = np.asarray(im.transform(size, Image.MESH, mesh, Image.BILINEAR))
        l, r, a, b = max(0, x0), min(W, x0 + size[0]), max(0, y0), min(px.shape[0], y0 + size[1])
        if r <= l or b <= a:
            return
        cut = slice(a - y0, b - y0), slice(l - x0, r - x0)
        cover(px[a:b, l:r], im[cut])

    def foam(self, t):
        """White on the waves."""
        if self.sea < 0.30:
            return
        n = 38
        i = np.arange(n)
        x0, y0, v = (i * 0.618) % 1, (i * 0.3819 + 0.11) % 1, (i * 0.7549) % 1
        lap, f = np.divmod(v + self.roll * (0.16 + 0.08 * v), 1)
        y = 10 + self.again(y0, lap) ** 1.2 * (DEEP - 16)
        x = self.again(x0, lap) * (W + 60) - 30 + (f - 0.5) * 46
        up = self.swell(x, y)
        a = np.sin(np.pi * f) * ease((self.sea - 0.30) / 0.45) * (0.35 + 0.65 * y / DEEP) * np.clip(0.55 + up / max(1, self.high), 0, 1)
        tone = CREAM * np.clip(self.level * 1.05, 0.40, 1) * 0.95
        d, c, k = np.array([-7, 0, 7, 14])[:, None], np.array([N[c] for c in "~^~-"])[:, None], np.array([0.7, 1.0, 0.8, 0.5])[:, None]
        self.put(x + d, SP + y - up + (d != 0), c, a * k * ((i % 3 > 0) | (d >= 0)), tone)

    def life(self, t, flash):
        p = self.now_plan
        self.foam(t)
        x, y, angle = self.at
        cream = CREAM * np.clip(self.level * 1.1, 0.35, 1)
        if p["beast"]:                                     # bubbles
            kind, left, bx, by = p["beast"]
            i = np.arange(14)
            lap, f = np.divmod(i / 14 + t * 0.34, 1)
            u = bx + (self.again(i * 0.618 % 1, lap) - 0.5) * 240
            self.put(u + 4 * np.sin(f * 9 + i), SP + by - 30 - f * 44, np.where(f < 0.35, N["."], np.where(f < 0.8, N["o"], N["O"])), 0.75 * np.sin(np.pi * f), cream * 0.8 + rgb("8ec07c") * 0.2)
        # the light of the lamp on the water
        lx, ly = self.spot(*LAMP)
        k = np.arange(30)
        wide = 5 + k * 0.9
        a = self.power * (0.95 - k / 36) * (0.55 + 0.45 * np.sin(k * 2.3 + self.flow * 5.5) * np.sin(k * 1.1 - self.flow * 3.1))
        self.put(lx + wide * np.sin(k * 2.4 + self.flow * (0.7 + 0.03 * k)), BY + 22 + k * 2.7, np.where(k % 3, N["~"], N["="]), a * (0 < lx < W), rgb("ffc45a"))
        ends = [(TIP, 1, "")]
        if p["mate"]:
            ends.append(((2 * MX - TIP[0] + 0.5 * GW, TIP[1]), -1, "mate"))
        for (tx, ty), way, who in ends:                    # lines and floats
            if p["cast"] <= 0:
                continue
            sx, sy = self.spot(tx, ty)
            fx = x + way * (225 + 6 * math.sin(t * 0.21 + way))
            fx = sx + (fx - sx) * p["cast"]
            up = float(self.swell(fx, 72.0))
            dip = 0.0
            if p["beast"]:
                dip = 6 * math.exp(-((p["beast"][2] - fx) / 90) ** 2) * (0.6 + 0.4 * math.sin(t * 5))
            nib = max(0, math.sin(t * 0.37 + way * 2) - 0.93) * 55 * abs(math.sin(t * 6))                    # something small nibbles
            fy = SP + 72 - up + dip + nib + 0.8 * math.sin(t * 1.7 + way)
            fy = sy + 12 + (fy - sy - 12) * p["cast"]
            q = np.arange(int(sy) + 1, max(int(sy) + 2, int(fy) - 9))
            f = (q - sy) / max(1, fy - 9 - sy)
            u = sx + (fx - sx) * (f ** 1.7) + 0.5
            ok = (u > 1) & (u < W - 2) & (q > 0) & (q < H - 1)
            q, u = q[ok], u[ok]
            i, part = u.astype(int), (u % 1).astype(F)[:, None]
            for d, m in ((0, 1 - part), (1, part)):
                old = self.canvas[PAD + q, PAD + i + d]
                self.canvas[PAD + q, PAD + i + d] = old + (cream - old) * m * 0.55
            if p["cast"] > 0.9:                              # rings around it
                f = (t * 0.33 + np.array([0, 0, 0.5, 0.5]) + (way > 0) * 0.2) % 1
                side = np.array([-1, 1, -1, 1])
                self.put(fx + side * (7 + f * 13), fy + 1, np.where(side < 0, N["("], N[")"]), 0.55 * (1 - f) * (p["cast"] - 0.9) * 10, cream)
            self.show(self.pose(self.lighted(self.bob, 0.25 * self.power), 10.5, 19, fx, fy, 0.10 * math.sin(t * 1.3 + way)))
        for posed in self.boat:
            if posed is None:
                continue
            b, _, y0 = posed
            line = y0 + np.arange(b.shape[0]) - self.at[1]                                                    # what is under water is seen dimly
            self.show(posed, np.clip(1 - (line - 1) / 5, 0.0, 1)[:, None])
        k = np.arange(40)                                  # the water at the boat
        u = -128 + k * 6.6
        c, s = math.cos(angle), math.sin(angle)
        self.put(x + u * c, y + 3 + 0.35 * u * s + 1.4 * np.sin(k * 1.7 + self.roll * 2.6), np.where(np.sin(k * 0.9 + self.roll * 1.9) > 0.2, N["~"], N["-"]),
                 (0.42 + 0.40 * self.sea) * (0.6 + 0.4 * np.sin(k * 0.63 - self.roll * 1.3)), cream * 0.92)
        self.halo_(lx, ly)
        self.dreams(t, p)

    def halo_(self, x, y):
        """The light around the lamp."""
        h, w = self.shine_px.shape[:2]
        x0, y0 = int(round(x - w / 2)), int(round(y - h / 2))
        l, r, a, b = max(0, x0), min(W, x0 + w), max(0, y0), min(H, y0 + h)
        if r > l and b > a:
            part = self.canvas[PAD + a:PAD + b, PAD + l:PAD + r]
            part[:] = np.minimum(255, part + (self.shine_px[a - y0:b - y0, l - x0:r - x0] * np.uint16(256 * self.power) >> 8))

    def dreams(self, t, p):
        """What happens around the hats: z z Z, the bird, and !"""
        hx, hy = self.spot(*HAT)
        for doze, sx, sy, way in ((p["doze"], hx + 18, hy + 16, 1), (p["mate_doze"], *self.spot(2 * MX - HAT[0] - 16, HAT[1] - 2), -1)):
            if doze is None:
                continue
            for k in range(3):
                f = (t * 0.21 + k / 3) % 1
                if doze > f / 0.21:
                    self.show(self.pose(self.sleepy[k] * np.append(np.ones(3) * np.clip(self.level * 1.3, 0.7, 1), 1).astype(F), 5, 8, sx + way * (8 + f * 26 + 5 * math.sin(f * 7 + k)), sy - f * 52, 0.25 * math.sin(f * 6 + k)),
                              math.sin(math.pi * min(1, f * 1.15)) ** 0.7 * 0.95)
        if p["oh"] > 0.01:
            for ok, bx, by in ((p["pose"] == "awake", *self.spot(HAT[0] - 2, HAT[1] - 27)), (p["mate"] == "awake", *self.spot(2 * MX - HAT[0] + 2, HAT[1] - 36))):
                if ok:
                    self.show(self.pose(self.oh, self.oh.shape[1] / 2, self.oh.shape[0] - 5, bx, by - 3 * abs(math.sin(t * 4)), 0.12 * math.sin(t * 6)), p["oh"])
        if p["bird"]:
            since, after, left = p["bird"]
            tilt = 0.0
            if after > 0:                                  # they wake up, and it flies away
                q = after / 4
                x, y = hx + (1 if left else -1) * 420 * q ** 1.5, hy - 190 * q ** 0.8 * (1 - 0.15 * q)
                look, flying = not left, True
            elif since < 4:
                q = 1 - since / 4
                x, y = hx + (1 if left else -1) * 400 * q ** 1.25, hy - 150 * math.sin(q * 1.9) ** 1.1 - 5 * math.sin(min(1, q * 9) * math.pi)
                look, flying = left, q > 0.03
            else:
                n = int(since / 2.7)
                look, flying = chance(self.visit, n, "looks") < 0.5, False
                hop = (since % 2.7) / 0.32
                x, y, tilt = hx, hy - (4 * math.sin(math.pi * hop) if hop < 1 and chance(self.visit, n, "hops") < 0.6 else 0), self.at[2]
            name = "sit" if not flying else "up" if math.sin(t * 17) > 0 else "down"
            px = self.birds[name, look]
            self.show(self.pose(self.lighted(px, 0.55 * self.power if not flying else 0.2 * self.power), px.shape[1] / 2, px.shape[0] - 3, x, y, tilt))

    def frame(self, t, p, hour):
        step = 0 if self.last is None else min(0.5, max(0, t - self.last))
        wind, rain, self.gloom = float(p[7]), float(p[3]), float(p[2])
        mood = 0.5 + 0.5 * math.sin(t * 0.071 + 5 * SALTED) * 0.75 + 0.5 * 0.45 * math.sin(t * 0.0437 + 9 * SALTED)          # calm, wavy, calm ...
        goal = max(SMOOTH(clip((mood - 0.22) / 0.62)) * 0.85, clip((wind - 0.45) * 1.8), rain * 0.45)
        self.sea = goal if self.last is None else self.sea + (goal - self.sea) * (1 - math.exp(-step / 5))
        self.high = 1.3 + 10.5 * self.sea
        self.roll += step * (0.75 + 0.75 * self.sea)
        self.flow += step * 0.8 * self.sea
        return super().frame(t, p, hour)


SALTED = chance("sea")
