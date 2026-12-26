"""The lake of the welcome card, painted (lake.py shows it): a mountain with snow, firs, a hut with a jetty and a rowing boat, and all of it once more in the
water. The light comes from where the sun or the moon stands. Sometimes ducks swim by with their young, a fish jumps, and now and then a deer comes to drink.
Sky, weather and the signs are those of lakeview.py, which the other places use too.  frame(t, numbers, hour) gives one picture."""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from boat import Boat, bled, clip, cover, ease
from lakeview import COLS, CREAM, F, GH, GW, H, N, PAD, SEA, SKY, SP, W, Lake, bytes_, cloth, rgb, soft
from scenes import chance

LOW = 22                                             # so far the bank and the jetty reach into the water
HP = SP + LOW
HX, HY = 440, SP - 5                                 # the hut: its left corner, and the ground it stands on
BOAT = 372.0, SP + 13.0                              # the rowing boat
S = 4                                                # everything is drawn four times as big first
yy, xx = np.mgrid[0:HP, 0:W].astype(F)


def drawn(shapes, w=W, h=HP):
    """Shapes, [(points, how bright)], with soft edges: 0 to 1."""
    im = Image.new("L", (w * S, h * S))
    pen = ImageDraw.Draw(im)
    for points, much in shapes:
        pen.polygon([(S * x, S * y) for x, y in points], fill=int(255 * much))
    return np.asarray(im.resize((w, h), Image.BOX), F) / 255


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def oval(x, y, a, b, n=20):
    return [(x + a * math.cos(q * 2 * math.pi / n), y + b * math.sin(q * 2 * math.pi / n)) for q in range(n)]


class Lakeside(Lake):
    pose, show, shine, mist_band = staticmethod(Boat.pose), Boat.show, Boat.shine, Boat.mist_band

    def __init__(self):
        super().__init__()
        self.flash_now = self.fog_now = 0.0
        self.veil_key = self.shade = None
        m = np.clip((cloth(76, 1024, 13, 71) - 0.24) * 1.9, 0, 1) * np.sin(np.linspace(0.05, math.pi - 0.02, 76))[:, None] ** 1.3
        self.veil = [Image.fromarray(bytes_(np.hstack([v, v[:, :W + 8]]) * 255.0)) for v in (m, np.roll(m[:, ::-1], 300, 1))]
        self.rowing, self.duck, self.young, self.fish, self.deer, self.neck = self.boat_(), self.duck_(1.0), self.duck_(0.55), self.fish_(), *self.deer_()

    # ------------------------------------------------------------ what stands still
    def lay(self, mask, tone, cold, side, haze, ink=0.5):
        """One thing in front of what is there: where it is, its colour in summer and in winter, which way it looks (-1 left, 1 right), how far away it is."""
        a = np.clip(mask, 0, 1)[..., None]
        for k, v in (("c0", tone), ("c1", cold)):
            old = getattr(self, k)
            old += (v - old) * a
        a = a[..., 0]
        for old, v in ((self.side, side), (self.far, haze), (self.much, ink)):
            old += (v - old) * a
        self.body = np.maximum(self.body, a)

    def mark(self, mask, inside, some, seed, edge="/\\_-'`,.^~\""):
        """Signs on it: its outline, and some inside. inside: a sign for each cell, or None = nothing."""
        n = SKY + LOW // GH + 1
        full = np.pad(mask, ((0, n * GH - HP), (0, COLS * GW - W)), "edge")
        im = Image.fromarray(bytes_(full * 255))
        fine = np.asarray(im.resize((COLS * 3, n * 5), Image.BOX), F) / 255
        thin = np.clip(fine - np.asarray(Image.fromarray(bytes_(fine * 255)).filter(ImageFilter.MinFilter(3)), F) / 255, 0, 1)
        on = thin.reshape(n, 5, COLS, 3).mean((1, 3)) > 0.16
        cell = fine.reshape(n, 5, COLS, 3).mean((1, 3)) > 0.62
        r = np.random.default_rng(seed).random((n, COLS))
        g = np.where(on, self.match(thin * 1.3, edge), np.where(cell & (r < some), inside, np.where(cell, 0, -1)))
        self.grid = np.where(g >= 0, g, self.grid)

    def mountain(self, cx, foot, wide, tall, sharp, line, haze, seed, colour=("5b6970", "b9a898")):
        """A mountain: gullies that run down from the top, snow above `line`, and a face to each side."""
        rough = cloth(1, 2048, 1.1, seed)[0] - 0.5
        jag = cloth(1, 2048, 0.8, seed + 1)[0] - 0.5
        x = np.arange(W, dtype=F)
        at = lambda a, k, o=0: np.interp((x * k + o) % 2048, np.arange(2048), a)
        edge = tall * np.maximum(0, 1 - np.abs(x - cx) / wide) ** sharp + (30 * at(rough, 3.0) + 13 * at(jag, 6.5, 300)) * np.clip(1.25 - np.abs(x - cx) / wide, 0, 1)
        deep = yy - (foot - edge)[None]                    # below its outline
        top = foot - edge[int(clip(cx / W) * (W - 1))]
        down = np.maximum(yy - top, 0) + 5
        warp = cloth(HP, W, 1.7, seed + 2) - 0.5
        u = (xx - cx + 34 * warp) / down                    # the same u = the same gully, from the top to the foot
        ridge = u + 0.9 * (np.interp((down * 4 + 90 * warp) % 2048, np.arange(2048), rough))             # its main edge, not straight
        gully = np.interp((u * 260 + 40 * warp + 700) % 2048, np.arange(2048), jag) + 0.6 * np.interp((u * 610 + 120 * warp + 90) % 2048, np.arange(2048), jag)
        side = np.clip(np.tanh(ridge * 5.5) * 0.62 + gully * 2.6, -1, 1)
        grain = cloth(HP, W, 0.7, seed + 3) - 0.5
        rock = rgb(colour[0]) + (rgb(colour[1]) - rgb(colour[0])) * np.clip(0.42 + 0.9 * grain + 0.3 * gully, 0, 1)[..., None]
        high = foot - yy
        snow = np.clip((high - line + 95 * gully + 46 * warp + 14 * grain) / 7, 0, 1)
        cold = np.clip((high - line * 0.25 + 70 * gully + 30 * grain + 20) / 9, 0, 1)
        white = CREAM * (0.90 + 0.25 * grain)[..., None]
        mask = np.clip(deep + 0.5, 0, 1) * (yy < SP)
        self.lay(mask, rock + (white - rock) * snow[..., None], rock + (white - rock) * cold[..., None], side, np.clip(haze + 0.30 * np.clip(1 - high / 70, 0, 1), 0, 1), 0.42)
        s = side[GH // 2::GH, GW // 2::GW][:SKY + 1]
        s = np.pad(s, ((0, SKY + LOW // GH + 1 - s.shape[0]), (0, COLS - s.shape[1])), "edge")
        self.mark(mask, np.where(s > 0.25, N["\\"], np.where(s < -0.25, N["/"], N["."])), 0.34, seed)

    def firs(self, trees, haze, seed, dark, light):
        """[(x, foot, how tall)]: boughs that hang a little, light on their top, snow in winter."""
        r = np.random.default_rng(seed)
        body, side, up = [], [], []
        for x, foot, tall in trees:
            n = max(4, int(tall / 10))
            body.append((box(x - tall * 0.014 - 0.6, foot - tall * 0.12, x + tall * 0.014 + 0.6, foot + 1), 1))
            lean = r.uniform(-0.012, 0.012) * tall
            for k in range(n, -1, -1):
                q = k / n
                y, h = foot - tall * (1 - 0.90 * q), tall * 0.90 / n
                for way in (-1, 1):
                    w = tall * (0.018 + 0.205 * q ** 0.88) * r.uniform(0.82, 1.14)
                    c = x + lean * (1 - q)
                    tip = y + h * (0.95 + 0.5 * q)
                    m = max(2, int(w / 4.5))
                    low = [(c + way * w * (1 - j / m), tip - h * (0.42 * j / m) + (h * 0.42 if j % 2 else 0)) for j in range(m + 1)]
                    body.append(([(c, y - h * 0.55), (c + way * w * 0.45, y + h * 0.22)] + low + [(c, y + h * 0.8)], 1))
                    much = r.uniform(0.55, 1.0)
                    side.append(([(c, y - h * 0.55), (c + way * w * 0.45, y + h * 0.22)] + low + [(c, y + h * 0.8)], 0.5 + 0.5 * way * much))
                    up.append(([(c, y - h * 0.55), (c + way * w * 0.45, y + h * 0.22), low[0], (c + way * w * 0.55, y + h * 0.62), (c, y + h * 0.05)], 1))
                    up.append(([(c, y + h * 0.05), (c + way * w * 0.55, y + h * 0.62), low[0]] + low[1:] + [(c, y + h * 0.8)], 0))
        mask, s, u = drawn(body), drawn(side) * 2 - 1, drawn(up)
        g = cloth(HP, W, 0.6, seed + 1)
        tone = rgb(dark) + (rgb(light) - rgb(dark)) * np.clip(0.20 + 0.62 * u + 0.6 * (g - 0.5), 0, 1)[..., None]
        self.lay(mask, tone, tone * 0.85 + (CREAM - tone * 0.85) * np.clip(u * 1.2 * (g > 0.36), 0, 1)[..., None], np.where(mask > 0.02, s, 0), haze, 0.5)
        sc = np.pad(s[GH // 2::GH, GW // 2::GW], ((0, 2), (0, 2)), "edge")[:SKY + LOW // GH + 1, :COLS]
        self.mark(mask, np.where(sc > 0.1, N["\\"], np.where(sc < -0.1, N["/"], N["|"])), 0.55, seed, "/\\^'`,|\"")

    def land(self):
        super().land()                                       # rainbow and northern lights
        r = np.random.default_rng(8)
        self.c0, self.c1 = np.zeros((HP, W, 3), F), np.zeros((HP, W, 3), F)
        self.side, self.far, self.much, self.body = (np.zeros((HP, W), F) for _ in range(4))
        self.grid = np.zeros((SKY + LOW // GH + 1, COLS), int)
        flat_ = np.zeros((HP, W), F)
        for v in ((505, SP, 175, 92, 1.0, 62, 0.62, 301), (60, SP, 200, 104, 1.0, 66, 0.60, 311), (345, SP, 150, 106, 1.15, 66, 0.50, 321),
                  (640, SP, 150, 150, 1.2, 84, 0.36, 331), (205, SP, 172, 182, 1.32, 92, 0.24, 341)):
            self.mountain(*v)
        # hills with a wood in front of them
        x = np.arange(W, dtype=F)
        n1 = cloth(1, 1024, 1.3, 88)[0]
        wave = lambda k, o: np.interp((x * k + o) % 1024, np.arange(1024), n1) - 0.5
        for foot, high, haze, tall, seed, dark, light in ((SP, 20 + 30 * wave(1.2, 0) + 16 * np.abs(x / W - 0.45) ** 1.2, 0.34, 13, 401, "4d6350", "8a9a62"), (SP, 7 + 14 * wave(1.6, 400) + 34 * np.abs(x / W - 0.52) ** 1.6, 0.16, 19, 402, "3d5542", "7f9455")):
            m = np.clip(yy - (foot - high)[None] + 0.5, 0, 1) * (yy < SP)
            tone = rgb(dark) * (0.8 + 0.5 * cloth(HP, W, 1.0, seed))[..., None]
            self.lay(m, tone, tone * 0.5 + CREAM * 0.32, flat_, haze, 0.3)
            step = tall * 0.34
            at = np.arange(-4, W + 6, step) + r.uniform(-1.5, 1.5, len(np.arange(-4, W + 6, step)))
            self.firs([(a, foot - np.interp(a, x, high) + tall * 0.55, tall * r.uniform(0.7, 1.2)) for a in at], haze, seed + 10, dark, light)
        # the bank: grass, sand and stones, not a straight line
        shore = SP - 1 + 13 * np.clip((150 - x) / 150, 0, 1) ** 0.7 + 12 * np.clip((x - 420) / 60, 0, 1) * np.clip(1.15 - np.abs(x - 545) / 260, 0, 1) + 9 * wave(2.2, 100) * ((x < 165) | (x > 415))
        over = SP - 3 - 9 * np.clip((190 - x) / 190, 0, 1) - 7 * np.clip((x - 400) / 70, 0, 1) - 4 * np.clip((x - 560) / 100, 0, 1)
        m = np.clip(yy - over[None] + 0.5, 0, 1) * np.clip(shore[None] - yy + 0.5, 0, 1)
        g = cloth(HP, W, 0.7, 55)
        wet = np.clip(1 - (shore[None] - yy) / 4.5, 0, 1)[..., None]
        grass = rgb("5e6a2c") + (rgb("b8a03a") - rgb("5e6a2c")) * np.clip(1.6 * g - 0.35, 0, 1)[..., None]
        self.lay(m, grass + (rgb("7c6650") - grass) * wet, CREAM * (0.75 + 0.3 * g)[..., None] * (1 - 0.45 * wet), flat_, 0.0, 0.5)
        self.mark(m, N['"'], 0.35, 56, "\"'_-.,~^")
        stones = [(oval(a, np.interp(a, x, shore) + r.uniform(-1.5, 0.8), b, b * 0.55), 1) for a, b in [(r.uniform(4, 158), r.uniform(2, 5.5)) for _ in range(13)] + [(r.uniform(530, 655), r.uniform(2, 6)) for _ in range(12)]]
        s = drawn(stones)
        lit = np.clip(0.75 - (np.roll(s, 3, 0) * 0.55), 0.3, 1)[..., None]
        self.lay(s, rgb("a89984") * lit * 0.95, CREAM * lit, flat_, 0.0, 0.0)
        self.firs([(174, SP - 1, 66), (142, SP + 1, 92), (546, SP + 1, 74), (588, SP, 104), (28, SP, 128)], 0.10, 501, "2c4232", "6f8a4e")
        self.firs([(112, SP + 5, 126), (66, SP + 7, 172), (6, SP + 9, 196), (622, SP + 7, 158), (658, SP + 9, 190)], 0.0, 502, "22362a", "82a05a")
        self.hut()
        self.ink_px = (self.spread(self.grid)[:HP, :W] * self.much)[..., None]
        self.solid = Image.fromarray(bytes_(self.body[:SP] * 255))
        self.front_a = self.body[SP:, :, None].copy()
        self.block = np.asarray(self.solid.resize((COLS, SKY), Image.BOX), F)[..., None] / 255
        self.fir, self.lit = np.zeros((SKY, COLS), bool), np.zeros((SKY, COLS), bool)

    def hut(self):
        """Logs, a roof of planks, a chimney of stone, warm windows, and the jetty."""
        x, y = HX, HY
        d = lambda *shapes: drawn(shapes)
        flat_ = np.zeros((HP, W), F)
        log = 0.78 + 0.22 * np.cos((yy - y) * 2 * math.pi / 4.4) + 0.25 * (cloth(HP, W, 0.6, 61) - 0.5)
        gable = [(x, y), (x, y - 27), (x + 20, y - 49), (x + 40, y - 27), (x + 40, y)]
        wall = box(x + 40, y - 26, x + 96, y)
        self.lay(d((box(x - 3, y - 1, x + 99, y + 5), 1)), rgb("7c6f64") * log[..., None], rgb("bdae93") * log[..., None], flat_, 0, 0.2)
        self.lay(d((wall, 1)), rgb("a5673f") * log[..., None], rgb("a5673f") * log[..., None], flat_ + 0.5, 0, 0.25)
        self.lay(d((gable, 1)), rgb("bd7a48") * log[..., None], rgb("bd7a48") * log[..., None], flat_ - 0.5, 0, 0.25)
        self.lay(d((box(x + 38.6, y - 27, x + 41, y), 1), (box(x - 1, y - 27, x + 1.4, y), 1), (box(x + 94, y - 26, x + 96.5, y), 1)), rgb("7a4a2c"), rgb("7a4a2c"), flat_, 0, 0)
        stone = 0.7 + 0.5 * cloth(HP, W, 0.4, 63)
        self.lay(d((box(x + 76, y - 64, x + 85, y - 38), 1)), rgb("928374") * stone[..., None], rgb("bdae93") * stone[..., None], flat_ + 0.2, 0, 0.2)
        self.lay(d((box(x + 74.5, y - 66, x + 86.5, y - 63), 1)), rgb("665c54"), CREAM, flat_, 0, 0)
        roof = [(x + 20, y - 53), (x + 88, y - 53), (x + 102, y - 23), (x + 43, y - 23)]
        plank = 0.74 + 0.26 * (np.sin((yy - y) * 2 * math.pi / 5.0) > -0.55) - 0.20 * (np.abs(((xx - x + (yy - y) * -0.45 + 5 * (((yy - y) // 5) % 2)) % 10) - 5) < 0.7)
        m = d((roof, 1))
        self.lay(m, rgb("b0392c") * plank[..., None], CREAM * (0.86 + 0.14 * plank)[..., None], flat_ + 0.35, 0, 0.35)
        self.mark(m, N["_"], 0.5, 64, "/\\_-")
        beam = d(([(x - 5, y - 22), (x + 20, y - 53), (x + 23, y - 53), (x - 1, y - 21.5)], 1), ([(x + 17, y - 53), (x + 20, y - 53), (x + 46, y - 22), (x + 41, y - 21.5)], 1), (box(x + 20, y - 54.5, x + 89, y - 52.5), 1))
        self.lay(beam, rgb("7d2a22"), CREAM, flat_, 0, 0)
        frames = [box(x + 48, y - 19, x + 61, y - 7), box(x + 73, y - 19, x + 86, y - 7), oval(x + 20, y - 35, 4.6, 4.6)]
        panes = [box(x + 49.4, y - 17.6, x + 54, y - 13.4), box(x + 55, y - 17.6, x + 59.6, y - 13.4), box(x + 49.4, y - 12.4, x + 54, y - 8.3), box(x + 55, y - 12.4, x + 59.6, y - 8.3)]
        panes += [[(a + 25, b) for a, b in p] for p in panes] + [oval(x + 20, y - 35, 3.3, 3.3)]
        self.lay(d(*[(f, 1) for f in frames]), rgb("e0c89a"), rgb("e0c89a"), flat_, 0, 0)
        door = d((box(x + 13, y - 20, x + 27, y), 1))
        self.lay(door, rgb("5a3a28") * (0.8 + 0.3 * (np.sin(xx * 1.9) > 0))[..., None], rgb("5a3a28"), flat_, 0, 0)
        glass = d(*[(p, 1) for p in panes])
        self.lay(glass, rgb("4a5a5c"), rgb("4a5a5c"), flat_, 0, 0)
        # the jetty, and its posts in the water
        deck = [(x - 62, SP + 3), (x - 2, SP - 1), (x + 24, SP + 2), (x - 52, SP + 8)]
        posts = [(box(x + a, SP + b, x + a + 2.6, SP + c), 1) for a, b, c in ((-61, 1, 17), (-52, 5, 21), (-30, 4, 18), (-8, 3, 14))]
        self.lay(d(*posts), rgb("6b4a32"), rgb("8a6a50"), flat_, 0, 0)
        board = (0.72 + 0.3 * (np.abs((xx % 5) - 2.5) > 0.6))[..., None]
        self.lay(d((deck, 1)), rgb("b98a5a") * board, CREAM * board, flat_, 0, 0)
        self.lay(d(([(x - 62, SP + 3), (x - 52, SP + 8), (x + 24, SP + 2), (x + 24, SP + 4), (x - 52, SP + 10.5), (x - 62, SP + 5.5)], 1)), rgb("70492e"), rgb("70492e"), flat_, 0, 0)
        self.roof = (x + 80) / GW - 0.3, (y - 66) / GH
        # its light: the panes, on the wall around them, on the grass
        part = slice(SP - 7 * GH, SP), slice(50 * GW, 90 * GW)
        near = sum(np.exp(-np.hypot(xx - x - a, (yy - y + b) * 1.15) / c) * k for a, b, c, k in ((54.5, 13, 13, 0.55), (79.5, 13, 13, 0.55), (20, 35, 7, 0.35), (67, 0, 34, 0.30)))
        bars = np.asarray(Image.fromarray(bytes_(glass * 255)).filter(ImageFilter.GaussianBlur(0.3)), F) / 255
        self.lamp_px = (near[..., None] * rgb("d07a2c") * 0.55 + bars[..., None] * rgb("ffc24a") * 0.92)[part].astype(F)
        self.lamp = np.zeros((SKY, COLS, 1), F)

    def scenery(self, dull, tones, clear, snow, fog, bow):
        super().scenery(dull, tones, clear, snow, fog, bow)      # the sky
        s = min(1.0, snow * 1.2)
        colour = self.c0 if s < 0.01 else self.c0 + (self.c1 - self.c0) * np.float32(s)
        low_ = float(np.clip(1 - abs(self.bright - 0.68) / 0.22, 0, 1))          # the sun is low: red light on the mountains
        x = self.sx * (1 - self.rise) + self.mx * self.rise     # the sides that look at the sun or the moon are bright
        way = np.tanh((x - xx[0]) / 110)[None] * (0.35 + 0.65 * clear)
        light = 0.62 + 0.46 * self.side * way
        light = light[..., None]
        warm = (1 + (self.tones[4] / 235 - 1) * (0.42 + 0.30 * low_)) * np.array([1 + 0.22 * low_, 1, 1 - 0.10 * low_], F)
        cool = np.array([0.80, 0.92, 1.12], F)
        level = 0.24 + 0.86 * self.bright
        px = colour * light * (cool + (warm - cool) * np.clip(light * 1.15 - 0.15, 0, 1)) * np.float32(level * 1.12)
        px = dull(px)
        px += (tones[3] * 0.50 + tones[2] * 0.30 - px) * (self.far * min(1.0, 0.86 + 0.5 * fog))[..., None]
        px = px * (1 - 0.30 * self.ink_px) + (px * 0.65 + (px.mean(-1, keepdims=True) * 0.4 + 16) * np.float32(0.5 + 0.5 * self.bright)) * self.ink_px
        px = np.clip(px, 0, 255)
        self.ground = Image.fromarray(px[:SP].astype(np.uint8))
        self.front = px[SP:]
        self.land_cells = np.asarray(self.ground.resize((COLS, SKY), Image.BOX), F)
        self.light_on = np.clip(dull((np.ones((1, 1, 3), F) * CREAM * level * warm).astype(F))[0, 0] / CREAM, 0.16, 1.4).astype(F)

    # ------------------------------------------------------------ things that move
    def made(self, w, h, parts, soft_=0.4):
        """A small painted thing: [(points, colour)], drawn one over the other."""
        im = Image.new("RGBX", (w * S, h * S))
        pen = ImageDraw.Draw(im)
        for points, tone in parts:
            pen.polygon([(S * x, S * y) for x, y in points], fill=(*(int(v) for v in np.clip(tone, 0, 255)), 255))
        a = np.asarray(im, F)
        solid = a[..., 3:] / 255
        px = np.dstack([a[..., :3] * solid, a[..., 3]])
        px = np.stack([np.asarray(Image.fromarray(px[..., k].astype(np.uint8)).resize((w, h), Image.BOX).filter(ImageFilter.GaussianBlur(soft_)), F) for k in range(4)], -1)
        return bled(px)

    def boat_(self):
        hull = [(3, 9), (10, 12), (28, 13.4), (46, 12), (55, 7.5), (50, 18), (44, 21), (14, 21), (7, 17)]
        return self.made(58, 26, [(hull, rgb("6e4630")), ([(3, 9), (10, 12), (28, 13.4), (46, 12), (55, 7.5), (54, 10), (46, 14.4), (28, 15.8), (10, 14.4), (3.6, 11)], rgb("b98a5a")),
                                  ([(8, 17.4), (48, 17), (47, 18.2), (9, 18.6)], rgb("6a3a22")), ([(18, 13.2), (22, 13.4), (13, 4), (11.6, 4.8)], rgb("cfa878")), ([(30, 13.4), (36, 13), (36, 14.6), (30, 15)], rgb("5a3420"))])

    def duck_(self, k):
        p = lambda points: [(x * k + 1, y * k + 1) for x, y in points]
        young = k < 0.8
        parts = [(oval(10, 9, 8.4, 3.9), rgb("d8c08a" if young else "a89984")), ([(1, 8), (0, 4.6), (5, 6.4)], rgb("c8b070" if young else "ebdbb2")), (oval(9, 8.6, 5.6, 2.3), rgb("bf9f5a" if young else "7c6f64")),
                 ([(14, 9), (14.6, 4), (18, 4), (17.6, 9)], rgb("e0c890" if young else "fbf1c7")), (oval(16.8, 3.7, 2.9, 2.7), rgb("e8cc80" if young else "4f8a5a")), ([(19, 3), (22.6, 4.3), (19, 5)], rgb("fe8019"))]
        return self.made(int(24 * k) + 3, int(14 * k) + 3, [(p(a), c) for a, c in parts])

    def fish_(self):
        return self.made(20, 11, [([(2, 1.6), (6, 5), (2, 9)], rgb("83a598")), (oval(11, 5.2, 7, 3), rgb("a8c0b4")), (oval(11, 6.2, 5.6, 1.6), rgb("ebdbb2")), ([(9, 2.6), (12, 0.8), (13, 2.6)], rgb("83a598"))])

    def deer_(self):
        """The body, and the neck with the head, which goes down to the water."""
        c, d, l = rgb("8a6244"), rgb("55402f"), rgb("b8987a")
        leg = lambda x, tone, k=0: ([(x, 16), (x + 4.2, 16), (x + 2.4 + k, 23), (x + 2.3 + k, 33), (x + 0.7 + k, 33), (x + 0.6 + k, 23)], tone)
        body = self.made(42, 34, [leg(9.5, d, 1), leg(27, d, -1), ([(5, 10.6), (8, 8.4), (17, 9.4), (28, 8.6), (33, 7), (36, 11), (33, 17), (28, 18.4), (14, 17), (8, 18.6), (5, 15)], c), ([(12, 16.2), (28, 17.4), (26, 18.6), (14, 17.6)], l),
                                  ([(8, 8.4), (17, 9.4), (28, 8.6), (28, 10), (17, 10.8), (8, 10)], rgb("a07a58")), ([(4, 9.6), (6.6, 9), (6.6, 13.4), (4.4, 13)], CREAM), leg(5.6, c), leg(30, c)])
        neck = self.made(34, 34, [([(6, 25), (13.6, 29), (19, 18), (15, 14)], c), ([(14, 13), (19, 12), (26.4, 16), (26, 18), (19, 19)], c), ([(24.6, 15.2), (27, 16.2), (26.4, 18), (24.6, 17.6)], d), ([(14.6, 13.4), (10, 10.4), (13.8, 10.8)], d),
                                  *[([(x, 13), (x - 1.6 + k, 8), (x - 0.4 + k, 3), (x + 0.6 + k, 3), (x + 0.2 + k, 8), (x + 1.4, 13)], l) for x, k in ((15.6, -1), (17.6, 1.6))], ([(14.4, 8.6), (11.4, 5.6), (12.2, 5), (15, 7.6)], l), ([(18.4, 8.4), (22, 5.4), (22.6, 6.2), (19, 9.4)], l), ([(20, 14.4), (21.2, 14.4), (21.2, 15.4), (20, 15.4)], rgb("1d1512"))])
        return body, neck

    def lit_(self, px):
        return px * np.append(np.minimum(1.5, self.light_on * (1 + self.flash_now)), 1).astype(F)

    def swell(self, x, t):
        return self.wave * (0.62 * math.sin(x * 0.021 - t * 1.05) + 0.38 * math.sin(x * 0.034 + t * 0.77 + 1.3))

    def water(self, t, wind, rain, fog, clear, tones, flash, glow):
        self.t, self.flash_now, self.fog_now, self.air_tones, self.glow_now = t, flash, fog, tones, glow
        self.rough = clip(0.18 + 0.75 * max(0, wind - 0.15) + 0.4 * rain)
        self.wave = 0.7 + 2.6 * self.rough
        return super().water(t, wind * 0.8, rain, fog, clear, tones, flash, 0.0)

    def under_water(self, px):
        """Everything above, once more, upside down: the water moves it from side to side, more in front."""
        t, n = self.t, SEA * GH
        top = Image.fromarray(np.ascontiguousarray(self.canvas[PAD:PAD + SP, PAD:PAD + W]))
        edge = np.append(np.arange(0, n, 5), n).astype(float)
        dx = (0.5 + edge * 0.034) * (0.35 + 1.5 * self.rough) * (np.sin(edge * 0.33 - t * 1.7) + 0.7 * np.sin(edge * 0.145 + t * 0.9))
        src = SP - 1 - edge * 1.18
        mesh = [((0, int(a), W, int(b)), (p, u, q, v, W + q, v, W + p, u)) for a, b, p, q, u, v in zip(edge, edge[1:], dx, dx[1:], src, src[1:])]
        m = top.transform((W, n), Image.MESH, mesh, Image.BILINEAR)
        if self.glow_now > 0.05:                               # the windows: long lights on the water
            k, x, light = np.arange(n, dtype=F), np.arange(HX + 10, HX + 124, dtype=F)[None], 0.0
            far = (np.exp(-k / 46) * (0.62 + 0.38 * np.sin(k * 0.55 - t * 2.1)))[:, None]
            for a in (54.5, 79.5):
                c = HX + a + (1.0 + 0.05 * k) * np.sin(k * 0.21 - t * 1.5)
                light = light + np.exp(-((x - c[:, None]) / (5 + 0.05 * k)[:, None]) ** 2) * far
            light = Image.fromarray((np.minimum(light, 1.15)[..., None] * rgb("d8842c") * np.float32(0.72 * self.glow_now)).astype(np.uint8))
            at = (HX + 10, 0, HX + 124, n)
            m.paste(ImageChops.add(m.crop(at), light), at)
        key = round(40 * self.rough), round(40 * min(1, self.fog_now))
        if key != self.veil_key:                               # how much of the mirror and of the water itself: darker in front
            deep = np.linspace(0.90, 0.52, n)[:, None, None] * (1 - 0.40 * self.rough) * (1 - 0.35 * min(1, self.fog_now)) * np.array([0.84, 0.95, 0.98])
            self.veil_key, self.shade = key, (Image.fromarray(bytes_(np.broadcast_to(deep * 255, (n, W, 3)).copy())), [int(v * (0.47 + 0.43 * self.rough)) for v in range(256)] * 3)
        return ImageChops.add(px.point(self.shade[1]), ImageChops.multiply(m, self.shade[0]))

    def lifted(self, ink):
        """Calm water has fewer lines."""
        k = 0.50 + 0.42 * self.rough
        return ink.point(lambda v: int(v * k))

    def rings(self, x, y, age, much=1.0):
        """Rings on the water, from a jump or a paddle."""
        for late in (0.0, 0.5):
            f = (age - late) / 2.6
            if 0 < f < 1:
                q = np.linspace(0, 2 * math.pi, 22, endpoint=False)
                self.put(x + (5 + 38 * f) * np.cos(q), y + (1.5 + 8 * f) * np.sin(q), np.where(np.abs(np.cos(q)) > 0.85, np.where(np.cos(q) > 0, N[")"], N["("]), N["-"]), much * 0.8 * (1 - f) ** 1.3 * min(1, f * 8), CREAM * np.clip(self.level, 0.35, 1))

    def twice(self, px, mx, my, x, y, angle=0.0, much=1.0, mirror=0.36):
        """A thing on the water, and its picture in it."""
        px = self.lit_(px)
        h = px.shape[0]
        self.show(self.pose(px[::-1], mx, h - my, x + 0.8 * math.sin(self.t * 2.2 + x), y + 1.5, -angle), mirror * much)
        self.show(self.pose(px, mx, my, x, y, angle), much)

    def ducks(self, t):
        lap, s = divmod(t + 31, 74)
        lap = int(lap)
        if chance(lap, "ducks") < 0.25 or self.rough > 0.72:
            return
        way = 1 if chance(lap, "way") < 0.5 else -1
        speed, n = 13.5, 1 + int(chance(lap, "young") * 4.99)
        y = SP + 44 + 62 * chance(lap, "row")
        k = 0.80 + (y - SP) / 210
        for i in range(n):
            x = -30 + s * speed * 1.0 - (0 if i == 0 else 20 + i * 15) * k
            x += 2.2 * math.sin(t * 0.9 + i * 2)
            u, v = (x if way > 0 else W - x), y + (3.5 * math.sin(i * 2.4) if i else 0)
            if not -30 < u < W + 30:
                continue
            px = self.duck if i == 0 else self.young
            v -= self.swell(u, t)
            d = np.arange(1, 6 if i == 0 else 4)
            for up in (-1, 1):                             # the lines behind it
                self.put(u - way * (8 + d * 7) * k, v + up * d * 1.7 + 2, np.where(d < 3, N["~"], N["-"]), 0.55 * (1 - d / 7), CREAM * np.clip(self.level, 0.35, 1))
            q = px if way > 0 else px[:, ::-1]
            self.twice(q, q.shape[1] / 2, q.shape[0] * 0.72, u, v, 0.05 * math.sin(t * 2.6 + i))

    def jump(self, t):
        lap, s = divmod(t + 9, 27)
        lap = int(lap)
        if chance(lap, "fish") < 0.4:
            return
        x, y, way = 190 + 240 * chance(lap, "x"), SP + 50 + 56 * chance(lap, "y"), 1 if chance(lap, "left") < 0.5 else -1
        s -= 6
        self.rings(x, y, s)
        self.rings(x + way * 34, y, s - 0.95, 1.2)
        f = s / 0.95
        if 0 < f < 1:
            px = self.fish if way > 0 else self.fish[:, ::-1]
            part = self.lit_(px)
            posed = self.pose(part, 10, 5.5, x + way * 34 * f, y - 26 * 4 * f * (1 - f) + 3, way * (2 * f - 1) * 1.05)
            if posed is not None:                              # nothing of it below the water
                rows = posed[2] + np.arange(posed[0].shape[0])
                self.show(posed, np.clip(y + 1 - rows, 0, 1)[:, None])
        if 0 < s < 0.6 or 0.95 < s < 1.6:
            u, q = (x, s) if s < 0.9 else (x + way * 34, s - 0.95)
            i = np.arange(7)
            self.put(u + (i - 3) * (3 + 14 * q), y - 40 * q * (1 - 1.6 * q) * (1 + 0.4 * np.sin(i * 2.3)), np.where(i % 2, N["."], N["'"]), 0.9 * (1 - q / 0.65), CREAM * np.clip(self.level, 0.4, 1))

    def drinks(self, t):
        """A deer comes out of the wood on the left, drinks, looks up, and goes back."""
        lap, s = divmod(t + 95, 190)
        lap = int(lap)
        if chance(lap, "deer") < 0.45 or not 0 < s < 62 or self.rough > 0.8:
            return
        go, back = ease(s / 13), ease((s - 48) / 13)
        x = 74 + 82 * go - 82 * back
        walk = max(0.0, 1 - abs(2 * min(1, s / 13) - 1)) if s < 13 else max(0.0, 1 - abs(2 * clip((s - 48) / 13) - 1))
        left = s > 45.5
        turn = clip((s - 44.8) / 1.4)                      # it turns round: narrow for a moment
        wide = max(0.16, abs(math.cos(math.pi * ease(turn)))) if 0 < turn < 1 else 1.0
        left = turn > 0.5
        down = ease((s - 16) / 2.4) - ease((s - 27) / 1.5) + ease((s - 33) / 2.4) - ease((s - 42) / 1.6)
        y = SP + 7 + 0.8 * math.sin(s * 5.2) * walk
        body = np.zeros((44, 80, 4), F)
        for px, mx, my, u, v, a in ((self.neck, 9.5, 26, 48.5, 18.5, 1.62 * down + 0.05 * math.sin(t * 0.8)), (self.deer, 0, 0, 18, 8, 0)):
            posed = self.pose(px, mx, my, u, v, a)
            c, x0, y0 = posed
            x0, y0 = int(x0), int(y0)
            l, o = max(0, x0), max(0, y0)
            r, e = min(80, x0 + c.shape[1]), min(44, y0 + c.shape[0])
            part, c = body[o:e, l:r], c[o - y0:e - y0, l - x0:r - x0].astype(F)
            q = c[..., 3:] / 255
            part[..., :3] += (c[..., :3] - part[..., :3]) * np.maximum(q, (part[..., 3:] < 9))
            part[..., 3:] = np.maximum(part[..., 3:], c[..., 3:])
        if left:
            body = body[:, ::-1]
        if wide < 1:
            m = max(4, round(80 * wide))
            body = np.asarray(Image.fromarray(np.clip(body, 0, 255).astype(np.uint8), "RGBX").resize((m, 44), Image.BILINEAR), F)
        much, px = ease(s / 3) * (1 - ease((s - 58) / 3)), self.lit_(body)
        self.show(self.pose(px[::-1], body.shape[1] / 2, 3.0, x + 0.8 * math.sin(t * 1.9), y + 7), 0.30 * much)
        self.show(self.pose(px, body.shape[1] / 2, 41.0, x, y), much)
        if down > 0.9:
            self.rings(x + 27, SP + 17, (t * 0.8) % 2.6, 0.5)

    def reeds(self, t, wind):
        """In front, at both sides."""
        for k in range(12):
            left = k < 7
            c = (k * 0.618 + 0.1) % 1
            x = 4 + 84 * c ** 1.4 if left else W - 4 - 74 * c ** 1.4
            tall = (34 + 40 * ((k * 0.7549) % 1)) * (1 - 0.35 * c)
            q = np.linspace(0, 1, 9)
            bend = (4 + 9 * ((k * 0.37) % 1)) * (1 if left else -1) + (2 + 9 * wind) * (math.sin(t * (0.8 + 0.05 * k) + k) + 0.5 * math.sin(t * 1.9 + 2 * k))
            u, v = x + bend * q ** 1.8, H + 2 - tall * q
            tone = (rgb("5f6b34") + (rgb("b8a03a") - rgb("5f6b34")) * ((k * 0.43) % 1)) * np.minimum(1.0, self.light_on * 0.85)
            Boat.wire(self, u, v, 1.05 * (1 - 0.75 * q), 0.95, tone)
            if k % 3 == 0:                                   # a brown head
                Boat.wire(self, np.interp(np.linspace(0.74, 0.92, 5), q, u), np.interp(np.linspace(0.74, 0.92, 5), q, v), np.full(5, 2.1), 1.0, rgb("8a5530") * np.minimum(1.0, self.light_on))

    def fog(self, t, much, tones):
        """Softer than in the other places: here the picture below it has more in it."""
        grey = tones.mean(-1, keepdims=True) * np.array([1.0, 1.02, 1.0], F)
        super().fog(t, much * 0.62, tones * 0.45 + grey * 0.50)

    def life(self, t, flash):
        part = self.canvas[PAD + SP:PAD + HP, PAD:PAD + W]
        part[:] = part + (np.minimum(255, self.front * (1 + flash * 1.3)) - part) * self.front_a
        if self.glow_now > 0.05:                               # the light on the jetty
            self.canvas[PAD + SP:PAD + SP + 12, PAD + HX - 40:PAD + HX + 100] = np.minimum(255, self.canvas[PAD + SP:PAD + SP + 12, PAD + HX - 40:PAD + HX + 100] + (rgb("d07a2c") * 0.16 * self.glow_now * self.front_a[:12, HX - 40:HX + 100]))
        morning = 0.45 + 0.4 * self.dark + 0.25 * (1 - min(1, abs(self.bright - 0.62) / 0.2))
        self.drinks(t)
        self.mist_band(t, 0, SP - 46, morning * (0.62 + 0.10 * math.sin(t * 0.05)))
        x, y = BOAT
        y -= self.swell(x, t)
        self.twice(self.rowing, 29, 17, x + 1.6 * math.sin(t * 0.31), y, 0.020 * math.sin(t * 0.9) * (1 + self.wave * 0.5))
        self.ducks(t)
        self.jump(t)
        self.reeds(t, 0.25 * self.rough + 0.75 * max(0, self.rough - 0.2))
