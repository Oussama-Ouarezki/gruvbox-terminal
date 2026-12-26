"""The fourth place for the welcome card: a small boat with a lantern on a big lake between mountains (lake.py takes turns with the others).
We see the people from behind: they look at the lake, at the mist and at whatever is out there. Somebody fishes, alone or with a friend. The water is
calm or wavy. Sometimes they fall asleep and a bird sits down on the hat, sometimes something huge swims by underneath and the lantern grows dim, and
sometimes something stands up in the mist and looks. Every trip is another one.  frame(t, numbers, hour) gives one picture."""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from lakeview import COLS, CREAM, F, GH, GW, H, INK, N, PAD, SEA, SKY, SP, W, Lake, bytes_, cloth, flat, rgb, soft
from scenes import SMOOTH, TURN, art, chance

TRIP, GLIDE = 150, 11                                # seconds on the lake, and for coming and going
BX, BY = 322, SP + 50                                # the boat: its middle, and the water around it
BW, BH = 40 * GW, 13 * GH                            # the picture of the boat, in points, and its middle:
MX, MY = 140.0, 148.0                                # there it floats and turns
HOOK = (52.0, 37.0)                                  # here the lantern hangs
LAMP = (52.0, 52.0)                                  # its light
NECK = ((166.0, 80.0), (108.0, 84.0))                # here the heads turn: the one with the straw hat, and the friend
HAT = (0.0, -38.0)                                   # from there to the top of the hat, where the bird sits
RODS = (((190, 99), (232, 30), 72), ((86, 103), (74, 26), -84))                                    # hand, end of the rod, how far the float is from it
GIANTS = "deer", "neck", "round"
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
def turned(rows, tones):
    wide = max(len(r) for r in rows + tones)
    rows, tones = ([r.ljust(wide)[::-1] for r in v] for v in (rows, tones))
    return ["".join(a if b in BEHIND else a.translate(TURN) for a, b in zip(*v)) for v in zip(rows, tones)], tones


class Boat(Lake):
    every = 8

    def __init__(self):
        super().__init__()
        self.left_at, self.visit, self.sea, self.roll, self.lit_key, self.beast_key, self.giant_key = None, 0, 0.3, 0.0, None, None, None
        y, x = np.mgrid[0:BH, 0:BW].astype(F)
        self.near = (np.exp(-np.hypot(x - LAMP[0], y - LAMP[1]) / 74) * 1.5)[..., None] * (rgb("ffc070") / 255)
        self.birds = {(k, left): self.sprite(*(turned(*v) if left else v), 0.62, big=0.66) for k, v in BIRD.items() for left in (False, True)}
        self.sleepy = [self.sprite(["z"], ["w"], 0, bare=True, big=k) for k in (1.0, 1.3, 1.6)]
        self.beasts, self.crews, self.heads, self.giants = {}, {}, None, {}
        self.lantern = self.make_lantern()
        shine = lambda size, parts: bytes_(sum((np.exp(-np.hypot(*np.mgrid[-size:size, -size:size]) / r) - math.exp(-size * 0.94 / r)).clip(0) * k for r, k in parts)[..., None] * np.ones(3) * 255).astype(np.uint16)
        self.shine_px = (shine(120, ((26, 0.95), (80, 0.42))) * (rgb("e09038") / 255)).astype(np.uint16)
        self.wisp_px = (shine(26, ((3.2, 1.0), (9, 0.55))) * (rgb("9fe0b0") / 255)).astype(np.uint16)
        self.eye_px = {k: (shine(16, ((2.2, 1.1), (5.5, 0.5))) * (rgb(c) / 255)).astype(np.uint16) for k, c in (("neck", "fabd2f"), ("deer", "cfeee0"), ("round", "ffe9a8"))}
        m = np.clip((cloth(76, 1024, 13, 71) - 0.24) * 1.9, 0, 1) * np.sin(np.linspace(0.05, math.pi - 0.02, 76))[:, None] ** 1.3          # the mist over the lake: two layers
        self.veil = [Image.fromarray(bytes_(np.hstack([v, v[:, :W + 8]]) * 255.0)) for v in (m, np.roll(m[:, ::-1], 300, 1))]

    def poses(self):
        """Everything that is drawn once, in small steps, so that no picture has to wait for it later."""
        for mate in (False, True):
            yield self.crew(mate)
        yield self.faces()
        for kind in range(3):
            yield self.creature(kind)
        for kind in GIANTS:
            yield self.giant(kind)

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

    def layer(self, w, h, shapes, low, high, ink, skin, light=(LAMP[0], LAMP[1]), edge="/\\_-'`,.()~\"|", rim=1.0, seed=4):
        """A dark body out of outlines: its signs, and on its edge the light of the lantern and of the sky. Gives colour, how solid it is, warm light, cold light."""
        big = Image.new("L", (w * 4, h * 4))
        pen = ImageDraw.Draw(big)
        for points in shapes:
            pen.polygon([(4 * x, 4 * y) for x, y in points], fill=255)
        mask = big.resize((w, h), Image.BOX)
        a = np.asarray(mask, F) / 255
        n, m = h // GH, w // GW
        line = np.asarray(ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(5))).resize((m * 3, n * 5), Image.BOX), F) / 255
        full = np.asarray(mask.resize((m, n), Image.BOX), F) / 255
        on = line.reshape(n, 5, m, 3).mean((1, 3)) > 0.12
        signs = np.array([N[c] for c in skin])
        i, j = np.mgrid[0:n, 0:m]
        some = signs[np.random.default_rng(seed).integers(0, len(signs), (n, m))]
        g = np.where(on, self.match(line * 1.4, edge), np.where(full > 0.7, some, N[" "]))
        s = self.spread(g)[..., None]
        s = np.pad(s, ((0, h - s.shape[0]), (0, w - s.shape[1]), (0, 0)))
        up = np.linspace(1, 0, h, dtype=F)[:, None, None]
        colour = (rgb(low) + (rgb(high) - rgb(low)) * up) * (1 - s * 0.85) + rgb(ink) * s * 0.85
        b = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.5)), F) / 255
        gy, gx = np.gradient(b)
        y, x = np.mgrid[0:h, 0:w].astype(F)
        dx, dy = light[0] - x, light[1] - y
        far = np.hypot(dx, dy) + 1
        warm = np.clip(-(gx * dx + gy * dy) / far * 5.4, 0, 1) * np.exp(-far / 120) * 2.6
        cold = np.clip(gy * 3.6 - np.abs(gx) * 0.6, 0, 1) + 0.25 * np.clip(np.hypot(gx, gy) * 3, 0, 1)
        return [colour.astype(F), a[..., None], (warm[..., None] * rgb("ffb860") * rim).astype(F), (cold[..., None] * rgb("9fc4c0") * rim).astype(F)]

    @staticmethod
    def over(under, top):
        a = top[1]
        return top if under is None else [under[0] * (1 - a) + top[0] * a, np.maximum(under[1], a), under[2] * (1 - a) + top[2] * a, under[3] * (1 - a) + top[3] * a]

    @staticmethod
    def ready(px):
        """Colour that goes on beyond the edge, and the light on it."""
        colour, a, warm, cold = px
        return bled(np.dstack([colour * a, a * 255])), warm * a, cold * a

    def crew(self, mate):
        """The boat with the bodies in it, from behind. The heads turn and the lantern swings: they are pictures of their own."""
        if mate in self.crews:
            return self.crews[mate]
        w, h = BW, BH
        u = np.linspace(-1, 1, 81)
        x = MX + u * 126
        rail = 118 - 21 * np.abs(u) ** 2.6                           # the edge of the boat: higher at both ends
        keel = 163 - 46 * np.abs(u) ** 5
        px = self.layer(w, h, [[*zip(x, rail + 1), *zip(x[::-1], (rail - 5 + 3 * np.abs(u))[::-1])]], "1a0f0a", "2b1a10", "5a3a22", "  -  _ ", rim=0.5)        # the other side, inside
        pole = [(33.0, 128), (31.5, 60), (32, 42), (35, 33), (41, 29), (48, 30), (HOOK[0], HOOK[1])]
        pole = [(x_, y_) for x_, y_ in pole]
        px = self.over(px, self.layer(w, h, [[*[(a - 1.7, b) for a, b in pole[:3]], *[(a - 1.0, b - 1.6) for a, b in pole[3:]], *[(a + 1.0, b + 1.4) for a, b in pole[:2:-1]], *[(a + 1.7, b) for a, b in pole[2::-1]]]], "3a2415", "5a3a20", "a5673f", " ", edge="|/_", rim=0.8))
        people = [(NECK[0][0], 74, 122, 24, 31, "0e1a1d", "203438", "4f7f80", 0)]
        if mate:
            people.append((NECK[1][0], 80, 122, 21, 27, "1c1014", "37202a", "94586a", 1))
        else:                                                           # a basket and a net beside the lonely one
            px = self.over(px, self.layer(w, h, [[(86, 122), (82, 103), (87, 99), (111, 99), (116, 103), (112, 122)]], "2a1a0e", "5c4020", "a88a50", "##=#", rim=0.7, seed=9))
            px = self.over(px, self.layer(w, h, [[(84, 104), (86, 97), (99, 94), (112, 97), (114, 104)]], "3a2a16", "6d4e28", "c0a060", "==-", rim=0.8, seed=9))
        for cx, top, foot, slim, wide, low, high, ink, who in people:       # a cloak: shoulders, and folds down to the seat
            q = np.linspace(0, 1, 24)
            side = slim * (1 - np.exp(-q * 7)) * 0.92 + (wide - slim * 0.92) * q ** 1.6 + 5 * (1 - q)
            y = top + (foot - top) * q ** 1.25
            px = self.over(px, self.layer(w, h, [[*zip(cx - side, y), *zip((cx + side)[::-1], y[::-1])]], low, high, ink, "  | : ' | ", seed=5 + who))
            shade = np.zeros((h, w, 1), F)                             # the folds
            yy, xx = np.mgrid[0:h, 0:w].astype(F)
            v = np.clip((yy - top) / (foot - top), 0, 1)
            spread = np.clip(slim + (wide - slim) * v, 1, None)
            shade[..., 0] = 0.24 * np.cos((xx - cx) / spread * 11 + 2.0 * who) * np.clip(v * 2.2 - 0.3, 0, 1) - 0.42 * np.clip((xx - cx) / spread, 0, 1)
            inside = (np.abs(xx - cx) < side.max() + 2)[..., None] & (yy > top - 2)[..., None]
            px[0] = np.where(inside, px[0] * (1 + shade), px[0])
        px = self.over(px, self.layer(w, h, [[*zip(x, rail), *zip(x[::-1], keel[::-1])]], "23140c", "5a3620", "9a6238", "= - _ - =-", rim=0.55))
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        v = np.interp(xx, x, rail)
        for k, much in ((9, 0.45), (19, 0.40), (30, 0.35)):                # the planks
            px[0] = px[0] * (1 - much * np.exp(-((yy - v - k) / 1.1) ** 2) * (yy > v))[..., None]
        edge = np.exp(-((yy - v - 1.8) / 1.7) ** 2) * (np.abs(xx - MX) < 125)
        px[0] = px[0] + (rgb("b97a45") - px[0]) * (edge * 0.75)[..., None]
        self.crews[mate] = self.ready(px)
        return self.crews[mate]

    def faces(self):
        """The heads, from behind: a wide straw hat, and a hood. Each turns around its neck."""
        if self.heads is None:
            w, h, px, py = 14 * GW, 5 * GH, 7 * GW, 50
            lamp = lambda k: (LAMP[0] - NECK[k][0] + px, LAMP[1] - NECK[k][1] + py)
            q = np.linspace(-1, 1, 41)
            hair = [(px - 8, py - 16), (px + 8, py - 16), (px + 8.5, py - 3), (px + 5, py + 3), (px - 5, py + 3), (px - 8.5, py - 3)]
            hat = self.layer(w, h, [hair], "0c0a09", "17110f", "3c312c", " ' ,", light=lamp(0), rim=0.8)
            brim = [*zip(px + q * 33, py - 38 + 24 * np.abs(q) ** 0.92), *zip((px + q * 33)[::-1], (py - 14 + 6.5 * (1 - q ** 2))[::-1])]
            hat = self.over(hat, self.layer(w, h, [brim], "5a3f18", "8a6526", "c79a45", "/ - \\ _ ", light=lamp(0), rim=1.1, seed=8))
            yy, xx = np.mgrid[0:h, 0:w].astype(F)
            v = (yy - (py - 38)) - 24 * np.abs((xx - px) / 33) ** 0.92          # rings of straw
            ring = 0.5 + 0.5 * np.cos((yy - py + 38 + 0.10 * np.abs(xx - px)) * 1.05)
            hat[0] = hat[0] * (0.74 + 0.36 * ring * (v > 0) - 0.30 * np.clip((xx - px) / 33, -0.4, 1))[..., None]
            a = np.linspace(0, 1, 30)
            half = 13.5 * np.sin(np.pi * np.clip(a * 0.80 + 0.03, 0, 1)) ** 0.62 + 5.5 * a ** 3
            y = py - 34 + 42 * a
            tip = 3.0 * (1 - a) ** 2                                       # the point of the hood hangs to one side
            hood = self.layer(w, h, [[*zip(px - half + tip, y), *zip((px + half + tip)[::-1], y[::-1])]], "1c1014", "44262f", "a06a78", " : | ' ", light=lamp(1), seed=6)
            fold = np.exp(-((xx - px - 1.5) / 1.6) ** 2) * (yy > py - 26)
            hood[0] = hood[0] * (1 - 0.45 * fold[..., None])
            self.heads = [(self.ready(v), px, py) for v in (hat, hood)]
        return self.heads

    def make_lantern(self):
        """A small iron lantern: (points, the place where it hangs)."""
        w, h = 28, 40
        yy, xx = np.mgrid[0:h * 4, 0:w * 4].astype(F) / 4
        x, y = xx - 14, yy - 4
        glass = (np.abs(x) < 6.2 - 0.10 * np.abs(y - 15)) & (y > 8) & (y < 22)
        iron = ((np.abs(x) < 7.6) & (y > 21.5) & (y < 25)) | ((y > 3) & (y < 8.6) & (np.abs(x) < 2.0 + (y - 3) * 1.15)) | (glass & (np.abs(np.abs(x) - 5.4) < 0.7)) | ((np.abs(np.hypot(x, y - 1) - 2.4) < 0.7))
        fire = np.exp(-(x / 3.4) ** 2 - ((y - 16) / 5.0) ** 2)
        colour = np.where(iron[..., None], rgb("4a2f1a"), rgb("d8861f") + (rgb("fff6cf") - rgb("d8861f")) * fire[..., None])
        a = (iron | glass)[..., None].astype(F)
        px = np.dstack([colour * a, a * 255]).reshape(h, 4, w, 4, 4).mean((1, 3)).astype(F)
        return bled(px), 14.0, 5.0

    def giant(self, kind):
        """What stands in the mist: a dark outline, larger than a house. Gives its points, its cold edge, its eyes, and the row that is at the water when it is up."""
        if kind in self.giants:
            return self.giants[kind]
        q = np.linspace(0, 1, 50)
        if kind == "deer":
            w, h, cx = 24 * GW, 11 * GH, 84.0
            shapes = [[(cx - 30, h), (cx - 23, 112), (cx - 14, 92), (cx - 12, 74), (cx - 9, 66), (cx + 9, 66), (cx + 12, 74), (cx + 14, 92), (cx + 23, 112), (cx + 30, h)],
                      [(cx - 9, 66), (cx - 10, 78), (cx - 6.5, 96), (cx, 101), (cx + 6.5, 96), (cx + 10, 78), (cx + 9, 66)]]
            for d in (-1, 1):
                shapes.append([(cx + d * 8, 70), (cx + d * 25, 61), (cx + d * 27, 66), (cx + d * 10, 77)])                               # ears
                beam = np.stack([cx + d * (5 + 58 * q ** 0.85), 66 - 52 * q ** 1.25 - 9 * np.sin(q * math.pi)], 1)
                thick = 4.4 * (1 - q) + 1.5
                shapes.append([*zip(beam[:, 0], beam[:, 1] - thick), *zip(beam[::-1, 0], (beam[:, 1] + thick)[::-1])])
                for at, up, out in ((10, 30, 3), (19, 38, 8), (28, 32, 7), (37, 25, 9), (30, -13, 13)):
                    bx, by = beam[at]
                    shapes.append([(bx - 3.4, by + 1), (bx + d * out, by - up), (bx + 3.4, by + 1)])
            eyes, foot = [(cx - 7.0, 80), (cx + 7.0, 80)], h - 6
        elif kind == "neck":
            w, h = 28 * GW, 10 * GH
            mid = np.stack([62 + 34 * np.sin(q * 2.6 + 0.2) - 6 * q, h - 104 * q], 1)
            thick = 17 * (1 - q) ** 1.1 + 6.5
            shapes = [[*zip(mid[:, 0] - thick, mid[:, 1]), *zip((mid[:, 0] + thick)[::-1], mid[::-1, 1])]]
            hx, hy = mid[-1]
            shapes.append([(hx - 8, hy + 8), (hx - 7, hy - 5), (hx + 4, hy - 10), (hx + 18, hy - 6), (hx + 36, hy + 1), (hx + 37, hy + 6), (hx + 20, hy + 9), (hx + 4, hy + 13)])
            shapes += [[(hx - 5, hy - 5), (hx - 13, hy - 17), (hx + 3, hy - 9)], [(hx + 1, hy - 8), (hx - 3, hy - 20), (hx + 8, hy - 8)]]
            for a, b, c in ((124, 26, 30), (166, 17, 20)):                    # its back
                shapes.append([*zip(a + b * np.cos(q * math.pi), h - c * np.sin(q * math.pi)), (a - b, h)])
            eyes, foot = [(hx + 10, hy - 1)], h - 5
        else:
            w, h, cx = 24 * GW, 9 * GH, 84.0
            shapes = [[*zip(cx + 62 * np.cos(q * math.pi), h - (h - 14) * np.sin(q * math.pi) ** 0.72)]]
            for d in (-1, 1):                                                  # grass and small trees grow on it
                for k, up in ((8, 12), (20, 17), (33, 9), (45, 12)):
                    j = cx + d * k + 3
                    top = h - (h - 14) * math.sin(math.acos(min(1, abs(j - cx) / 62))) ** 0.72
                    shapes.append([(j - 4.5, top + 4), (j, top - up), (j + 4.5, top + 4)])
            eyes, foot = [(cx - 23, 58), (cx + 23, 58)], h - 5
        px = self.layer(w, h, shapes, "0a1214", "101c1f", "5c807c", "   .   '    ", light=(w / 2, -400), seed=12)
        self.giants[kind] = self.ready(px), eyes, foot
        return self.giants[kind]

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
        p = dict(s=s, mate=chance(*key, "friend") < 0.55, sleep=[0.0, 0.0], nod=[0.0, 0.0], doze=[None, None], bird=None, beast=None, giant=None)
        p["x"] = BX - (W + 60) * (1 - ease(s / GLIDE)) + (W + 60) * ease((s - TRIP + GLIDE) / GLIDE)
        p["cast"] = ease((s - GLIDE - 0.5) / 1.8) * (1 - ease((s - TRIP + GLIDE + 2.5) / 1.8))

        def dozes(who, a, b):
            p["sleep"][who] = ease((s - a) / 2.6) * (1 - ease((s - b) / 0.9))
            q = (s - a + 7) / 7                             # before that the head sinks and comes up again, twice
            if 0 < q < 1:
                p["nod"][who] = 0.55 * math.sin(math.pi * (q * 2 % 1)) ** 4
            if a + 1.5 < s < b:
                p["doze"][who] = s - a - 1.5
        if chance(*key, "sleep") < (0.8 if lap == 0 else 0.6):       # they fall asleep
            a = 34 + 22 * chance(*key, "when")
            b = a + 38 + 18 * chance(*key, "long")
            dozes(0, a, b)
            if chance(*key, "bird") < 0.9 and a + 5 < s < b + 4:
                p["bird"] = s - a - 5, s - b, chance(*key, "side") < 0.5
        if p["mate"] and chance(*key, "mate sleeps") < 0.35:
            a = 70 + 20 * chance(*key, "mate when")
            dozes(1, a, a + 40)
        if chance(*key, "giant") < 0.45:                    # something stands up in the mist, looks, and goes down again
            kind = GIANTS[int(chance(*key, "which") * 3)]
            a, long_ = 30 + 45 * chance(*key, "giant when"), 34 + 14 * chance(*key, "giant long")
            q = s - a
            if 0 < q < long_ + 11:
                p["giant"] = kind, chance(*key, "giant side") < 0.5, ease(q / 11) * (1 - ease((q - long_) / 11)), ease((q - 9) / 2.5) * (1 - ease((q - long_ + 1.5) / 2)), q
        elif chance(*key, "beast") < 0.85:
            kind = int(chance(*key, "kind") * 3)
            left, fast = chance(*key, "way") < 0.5, 32 + 8 * chance(*key, "fast")
            wide = self.creature(kind)[0][0][0].shape[1]
            q = (s - 14 - 62 * chance(*key, "beast when")) * fast - wide / 2 - 10
            if -wide / 2 - 10 < q < W + wide / 2 + 10:
                p["beast"] = kind, left, W - q if left else q, 104 + 5 * math.sin(s * 0.5)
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
        self.air_tones, self.fog_now = tones, fog
        near = math.exp(-((p["beast"][2] - p["x"]) / 150) ** 2) if p["beast"] else 0.0
        self.flash_now = flash
        self.lamp_on = min(1, max(self.dark, self.gloom * 1.7, fog * 0.45, 2.2 * (0.95 - self.bright), 0.10))
        fear = max(near, 0.55 * p["giant"][3] if p["giant"] else 0.0)              # the light doesn't like what is near
        self.power = self.lamp_on * (0.95 + 0.03 * math.sin(t * 7.3) * math.sin(t * 2.1) + 0.02 * math.sin(t * 12.7)) * (1 - fear * (0.42 + 0.10 * math.sin(t * 9.1) * math.sin(t * 3.7)))
        x, y = p["x"], BY - SP
        lift = (self.swell(x - 60, y) + self.swell(x, y) + self.swell(x + 60, y)) / 3
        slope = (self.swell(x + 90, y) - self.swell(x - 90, y)) / 180
        moving = (ease(p["s"] / 2) * (1 - ease((p["s"] - 4) / (GLIDE - 4))) + ease((p["s"] - TRIP + GLIDE) / 4))
        self.at = x, BY - lift * 0.9 - 5 * near, -slope * 0.95 + 0.030 * near * math.sin(t * 2.9) - 0.018 * moving + 0.007 * math.sin(self.roll * 0.9)
        self.t = t
        shine = round(self.power * 40) / 40
        key = p["mate"], shine, round(flash * 12) / 12, *np.rint(self.light_on * 60).astype(int).tolist()
        if key != self.lit_key:                            # the light on the boat: only when it changes
            self.lit_key = key
            moon = np.float32(0.10 + 0.34 * self.dark + 0.10 * self.bright)
            def lit(px, near_):
                body, warm, cold = px
                c = body[..., :3] * (np.maximum(self.light_on, 0.24) * (1 + flash) + near_ * np.float32(shine)) + warm * np.float32(shine) + cold * moon
                return np.dstack([np.clip(c, 0, 255), body[..., 3:]]).astype(np.uint8)
            self.lit_boat = lit(self.crew(p["mate"]), self.near)
            self.lit_heads = []
            for k, (px, mx, my) in enumerate(self.faces()):
                h, w = px[0].shape[:2]
                y0, x0 = round(NECK[k][1] - my), round(NECK[k][0] - mx)
                self.lit_heads.append((lit(px, self.near[y0:y0 + h, x0:x0 + w]), mx, my))
        posed = self.pose(self.lit_boat, MX, MY, *self.at)
        self.boat, self.head = None, []
        turn = 0.0
        if p["giant"]:                                     # they look at it
            turn = p["giant"][2] * (1 if p["giant"][1] else -1)
        for k in range(2):
            low = max(p["sleep"][k], p["nod"][k])
            breath = math.sin(t * (1.25 if low > 0.5 else 0.9) + 2 * k)
            look = (1 - low) * (0.05 * math.sin(t * 0.23 + 3 * k) + 0.03 * math.sin(t * 0.61 + k))
            side = 1 if k == 0 else -1
            self.head.append((NECK[k][0] + (1 - low) * (2.5 * math.sin(t * 0.23 + 3 * k) + 3.5 * turn) + 3 * low * side, NECK[k][1] + 7.5 * low + 0.7 * breath * (0.5 + low), look + 0.05 * turn * (1 - low) + 0.24 * low * side))
        if posed is not None:
            b, x0, y0 = posed[0].copy(), *posed[1:]
            for k in range(1 + p["mate"]):
                hx, hy, a = self.head[k]
                px, mx, my = self.lit_heads[k]
                q = self.pose(px, mx, my, *self.spot(hx, hy), self.at[2] + a)
                if q is None:
                    continue
                c, u, v = q
                l, r, o, e = max(u, x0), min(u + c.shape[1], x0 + b.shape[1]), max(v, y0), min(v + c.shape[0], y0 + b.shape[0])
                if r <= l or e <= o:
                    continue
                c, part = c[o - v:e - v, l - u:r - u], b[o - y0:e - y0, l - x0:r - x0]
                rgb_ = np.ascontiguousarray(part[..., :3])
                cover(rgb_, c)
                part[..., :3] = rgb_
                part[..., 3] = np.maximum(part[..., 3], c[..., 3])
            self.boat = b, x0, y0
        return super().water(t, max(wind, 0.95 * self.sea), rain, fog, clear, tones, flash, 0.0)

    def under_water(self, px):
        """The mirror of the boat, and whatever swims there."""
        px = np.asarray(px).copy()
        p = self.now_plan
        if p["beast"]:
            self.below(px, self.t, *p["beast"])
        if self.boat:
            b, x0, y0 = self.boat
            foot = self.at[1] + 2
            top = math.ceil(foot) - SP
            tall, wide = min(92, px.shape[0] - top), b.shape[1]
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

    def shine(self, px, x, y, much, low=H):
        """Light, added to the picture around a point."""
        if much <= 0.01:
            return
        h, w = px.shape[:2]
        x0, y0 = int(round(x - w / 2)), int(round(y - h / 2))
        l, r, a, b = max(0, x0), min(W, x0 + w), max(0, y0), min(low, y0 + h)
        if r > l and b > a:
            part = self.canvas[PAD + a:PAD + b, PAD + l:PAD + r]
            part[:] = np.minimum(255, part + (px[a - y0:b - y0, l - x0:r - x0] * np.uint16(256 * min(1.0, much)) >> 8))

    def mist_band(self, t, which, top, much):
        """The mist over the lake: a soft band that drifts."""
        tones = self.air_tones
        tone = np.clip(tones[3] * 0.46 + tones[2] * 0.42 + CREAM * 0.10 * self.bright + 16, 0, 255)
        veil = self.veil[which]
        at = int((t * (5.5 if which else -3.6)) % 1024)
        part = self.canvas[PAD + top:PAD + top + veil.size[1], PAD:PAD + W]
        im = Image.fromarray(np.ascontiguousarray(part))
        im.paste(tuple(int(v) for v in tone), (0, 0, W, veil.size[1]), veil.crop((at, 0, at + W, veil.size[1])).point(lambda v: int(v * much)))
        part[:] = im

    def stand(self, t, kind, right, up, awake, since):
        """It rises out of the lake, far away, and looks."""
        px, eyes, foot = self.giant(kind)
        body, _, cold = px
        flip = right and kind == "neck"                  # its head turns to the boat
        key = kind, flip, round(self.dark * 20), *np.rint(self.light_on * 40).astype(int).tolist()
        if key != self.giant_key:
            self.giant_key = key
            tone = np.clip(self.air_tones[2] * 0.10 + self.air_tones[3] * 0.06, 0, 60)
            c = np.dstack([np.clip(body[..., :3] * np.maximum(self.light_on * 0.7, 0.30) + tone + cold * np.float32(0.30 + 0.62 * self.dark), 0, 255), body[..., 3:]]).astype(np.uint8)
            self.giant_px = c[:, ::-1] if flip else c
        h, w = body.shape[:2]
        x = (548 if right else 96) + 3 * math.sin(t * 0.17)
        line = SP + 13                                    # the water where it stands
        sink = (1 - up) * (foot + 14) + 1.6 * math.sin(t * 0.7)
        y = line - foot + sink
        posed = self.pose(self.giant_px, w / 2, 0.0, x, y, 0.012 * math.sin(t * 0.31))
        if posed is None:
            return
        b, x0, y0 = posed
        rows = y0 + np.arange(b.shape[0])
        self.show(posed, (np.clip((line - rows) / 3, 0, 1) * 0.93)[:, None])
        k = np.arange(26)                                # the water around it
        u = x + (k - 12.5) * (w * 0.034)
        self.put(u, line + 1.2 * np.sin(k * 1.9 + t * 1.3), np.where(k % 3, N["~"], N["-"]), 0.55 * min(1, up * 4) * (0.6 + 0.4 * np.sin(k * 2.1 + t)), CREAM * np.clip(self.level * 0.9, 0.3, 1))
        blink = 1.0
        for at in (13.5, 19.2, 19.8, 27.0, 33.4):
            blink *= 1 - math.exp(-((since - at) / 0.11) ** 2)
        for ex, ey in eyes:
            ex = w - ex if flip else ex
            if y + ey < line - 3:
                self.shine(self.eye_px[kind], x - w / 2 + ex, y + ey, awake * blink * (0.80 + 0.2 * math.sin(t * 0.9)) * (0.55 + 0.45 * self.dark), line)
                k = np.arange(5)
                self.put(x - w / 2 + ex + 2 * np.sin(k * 2 + t * 2), line + 8 + k * 7 + 0.35 * (line - y - ey), N["-"], awake * blink * 0.55 * (1 - k / 6) * self.dark, rgb("d8d0a0"))

    def wisps(self, t):
        """Small lights over the water, at night. Nobody knows what they are."""
        much = self.dark * (1 - 0.6 * min(1, self.sea * 1.3))
        if much < 0.05:
            return
        for k in range(6):
            x = W * ((k * 0.618 + 0.13) % 1) + 60 * math.sin(t * (0.050 + 0.011 * k) + k * 2.1) + 14 * math.sin(t * (0.31 + 0.05 * k) + k)
            high = 15 + 11 * math.sin(t * (0.19 + 0.03 * k) + k * 1.7) + 3 * math.sin(t * 0.83 + k)
            y = SP + 13 + 5 * (k % 3)
            a = much * clip(0.45 + 0.75 * math.sin(t * (0.23 + 0.04 * k) + k * 2.9))
            self.shine(self.wisp_px, x, y - high, a * (0.50 + 0.16 * (k % 3)))
            j = np.arange(3)
            self.put(x + 1.5 * np.sin(t * 2 + j * 2), y + high * 0.5 + 6 + j * 6, N["-"], a * 0.45 * (1 - j / 4), rgb("9fe0b0"))

    def wire(self, x, y, wide, much, tone):
        """A thin line, a point of the picture for each row. x, y, wide: along the line."""
        q = np.arange(math.ceil(min(y[0], y[-1])), math.floor(max(y[0], y[-1])) + 1)
        way = np.argsort(y)
        u, r = np.interp(q, y[way], x[way]), np.interp(q, y[way], np.broadcast_to(wide, y.shape)[way])
        steep = np.sqrt(1 + np.gradient(u) ** 2) if len(q) > 2 else 1.0
        r = r * steep
        i = np.floor(u).astype(int)[:, None] + np.arange(-3, 4)
        a = np.clip(r[:, None] - np.abs(i + 0.5 - u[:, None]) + 0.5, 0, 1) * np.minimum(1, r * 2)[:, None] * much
        ok = (i >= -PAD) & (i < W + PAD) & (q[:, None] > -PAD) & (q[:, None] < H + PAD)
        rows = np.broadcast_to(q[:, None], i.shape)[ok] + PAD
        cols, a = i[ok] + PAD, a[ok].astype(F)[:, None]
        old = self.canvas[rows, cols].astype(F)
        self.canvas[rows, cols] = np.clip(old + (tone - old) * a, 0, 255)

    def life(self, t, flash):
        p = self.now_plan
        cream = CREAM * np.clip(self.level * 1.1, 0.35, 1)
        self.mist_band(t, 0, SP - 54, 0.86 + 0.10 * math.sin(t * 0.05))
        if p["giant"]:
            self.stand(t, *p["giant"])
        self.wisps(t)
        self.mist_band(t, 1, SP - 34, 0.60 + 0.14 * math.sin(t * 0.043 + 2))
        if self.fog_now > 0.02:
            super().fog(t, self.fog_now * 0.8, self.air_tones)
        self.foam(t)
        x, y, angle = self.at
        if p["beast"]:                                     # bubbles
            _, _, bx, by = p["beast"]
            i = np.arange(14)
            lap, f = np.divmod(i / 14 + t * 0.34, 1)
            u = bx + (self.again(i * 0.618 % 1, lap) - 0.5) * 240
            self.put(u + 4 * np.sin(f * 9 + i), SP + by - 30 - f * 44, np.where(f < 0.35, N["."], np.where(f < 0.8, N["o"], N["O"])), 0.6 * np.sin(np.pi * f), cream * 0.8 + rgb("8ec07c") * 0.2)
        swing = 0.10 * math.sin(t * 1.37) * (0.35 + self.sea) + 0.05 * math.sin(t * 0.83 + 1) - angle * 1.6
        hx, hy = self.spot(*HOOK)
        lx, ly = hx - 15 * math.sin(swing), hy + 15 * math.cos(swing)
        k = np.arange(26)                                  # the light of the lantern on the water
        wide = 5 + k * 0.8
        a = self.power * (0.95 - k / 31) * (0.55 + 0.45 * np.sin(k * 2.3 + self.flow * 5.5) * np.sin(k * 1.1 - self.flow * 3.1))
        self.put(lx + wide * np.sin(k * 2.4 + self.flow * (0.7 + 0.03 * k)), BY + 20 + k * 2.7, np.where(k % 3, N["~"], N["="]), a * (0 < lx < W), rgb("ffc45a"))
        rod = rgb("c08a50") * np.clip(self.light_on * 1.1 + 0.45 * self.power * np.array([1, 0.8, 0.55], F), 0.2, 1.1)
        for who, (hand, tip, out) in enumerate(RODS[:1 + p["mate"]]):          # rods, lines and floats: they go away from us
            dip = 0.0
            nib = max(0, math.sin(t * 0.37 + who * 2) - 0.93) * 40 * abs(math.sin(t * 6))          # something small nibbles
            if p["beast"]:
                dip = 5 * math.exp(-((p["beast"][2] - x - out * 2) / 90) ** 2) * (0.6 + 0.4 * math.sin(t * 5))
            low = 5 * p["sleep"][who] + 1.0 * math.sin(t * 0.8 + who)
            q = np.linspace(0, 1, 14)
            rx = hand[0] + (tip[0] - hand[0]) * q ** 1.15
            ry = hand[1] + (tip[1] + low + 0.6 * (dip + nib) - hand[1]) * q ** 0.94
            points = np.array([self.spot(a_, b_) for a_, b_ in zip(rx, ry)])
            sx, sy = points[-1]
            if p["cast"] > 0:
                deep = 27.0 + 5 * who                       # how far away the float is
                fx = sx + (out + 5 * math.sin(t * 0.21 + who)) * p["cast"]
                fy = SP + deep - 0.9 * float(self.swell(fx, deep)) + 0.7 * dip + 0.5 * nib + 0.6 * math.sin(t * 1.7 + who)
                fy = sy + 14 + (fy - sy - 14) * p["cast"]
                f = np.linspace(0, 1, 24)
                self.wire(sx + (fx - sx) * f ** 1.5, sy + (fy - 4 - sy) * f, 0.34, 0.75, cream)
                if p["cast"] > 0.9:                          # rings around it
                    f = (t * 0.30 + np.array([0, 0, 0.5, 0.5]) + who * 0.2) % 1
                    side = np.array([-1, 1, -1, 1])
                    self.put(fx + side * (5 + f * 12), fy + 1, np.where(side < 0, N["("], N[")"]), 0.45 * (1 - f) * (p["cast"] - 0.9) * 10, cream)
                self.shine(self.eye_px["neck"], fx, fy - 2, 0.85 * p["cast"] * (0.35 + 0.65 * self.lamp_on) * (0.8 + 0.2 * math.sin(t * 1.9 + who)))         # a small light on the float
                self.put(fx, fy, N["o"], 0.95, rgb("fb4934") * np.clip(self.light_on + 0.4, 0.5, 1))
            self.wire(points[:, 0], points[:, 1], np.linspace(1.35, 0.55, 14), 1.0, rod)
        if self.boat is not None:
            b, _, y0 = self.boat
            line = y0 + np.arange(b.shape[0]) - y                                                    # what is under water is seen dimly
            self.show(self.boat, np.clip(1 - (line - 1) / 5, 0.0, 1)[:, None])
        px, mx, my = self.lantern
        self.show(self.pose(px * np.append(np.ones(3) * (0.30 + 0.78 * self.power), 1).astype(F), mx, my, hx, hy, swing))
        k = np.arange(42)                                  # the water at the boat
        u = -118 + k * 5.75
        c, s = math.cos(angle), math.sin(angle)
        self.put(x + u * c, y + 3 - 5 * np.abs(u / 118) ** 4 + 0.35 * u * s + 1.4 * np.sin(k * 1.7 + self.roll * 2.6), np.where(np.sin(k * 0.9 + self.roll * 1.9) > 0.2, N["~"], N["-"]),
                 (0.42 + 0.40 * self.sea) * (0.6 + 0.4 * np.sin(k * 0.63 - self.roll * 1.3)), cream * 0.92)
        self.shine(self.shine_px, lx, ly, self.power)
        self.dreams(t, p)

    def fog(self, *_):
        """The fog is behind the boat: life() draws it."""

    def crown(self, who):
        """The top of a hat, on the screen."""
        hx, hy, a = self.head[who]
        return self.spot(hx + HAT[0] * math.cos(a) - HAT[1] * math.sin(a), hy + HAT[0] * math.sin(a) + HAT[1] * math.cos(a))

    def dreams(self, t, p):
        """What happens around the hats: z z Z, and the bird."""
        for who in range(1 + p["mate"]):
            if p["doze"][who] is None:
                continue
            sx, sy = self.crown(who)
            way = -1 if who else 1
            for k in range(3):
                f = (t * 0.17 + k / 3) % 1
                if p["doze"][who] > f / 0.17:
                    self.show(self.pose(self.sleepy[k] * np.append(np.ones(3) * np.clip(self.level * 1.2, 0.6, 1), 1).astype(F), 4, 7, sx + way * (24 + f * 24 + 5 * math.sin(f * 7 + k)), sy + 14 - f * 50, 0.25 * math.sin(f * 6 + k)),
                              math.sin(math.pi * min(1, f * 1.15)) ** 0.7 * 0.7)
        if p["bird"]:
            hx, hy = self.crown(0)
            hy += 2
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
            self.show(self.pose(self.lighted(px, 0.25 * self.power if not flying else 0.2 * self.power), px.shape[1] / 2, px.shape[0] - 2, x, y, tilt))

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
