"""The cat on the desk of the room (scenes.py): a ginger tabby that sleeps, breathes and lets its tail hang over the edge. Now and then it
wakes up, yawns and looks around, and rarely it pushes the pencil off the desk.  plan(t) = the story in numbers, show(...) = into the picture."""
import math

import numpy as np
from PIL import Image, ImageDraw

from lakeview import CREAM, F, GH, GW, rgb, rounded

BIG = 1.6                                            # drawn larger, so that its signs are finer than those of the room
WIDE, HIGH = 168, 92                                 # the field for the body, in points; the paws stand at FOOT
FOOT = 80
HX, HY = 40, 50                                      # the middle of the head
TAILS, LOOKS = 28, 7                                 # steps of the tail, and of the eyes from left to right
GINGER, DARK, MILK, PINK, NIGHT = rgb("f08a2c"), rgb("9c4210"), rgb("f6e3bd"), rgb("e08a80"), rgb("2a1a12")
ease = lambda q: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, q)))


def curve(points, n=14):
    """A soft line through the points."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            q = i / n
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * q + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * q * q + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * q ** 3) for k in (0, 1)))
    return out + [points[-1]]


class Cat:
    def __init__(self, room, x, y):
        """x, y = where the left end of its field and its paws are, in the part of the picture that show() gets."""
        self.room, self.x, self.y = room, x, y - FOOT
        self.kept = {}
        v, u = np.mgrid[0:int(HIGH * BIG) + 40, 0:int(WIDE * BIG) + 40].astype(F) / F(BIG)
        self.u, self.v = u, v

    # ------------------------------------------------------------ how it is drawn
    def sheet(self, w=WIDE, h=HIGH):
        self.cells = math.ceil(w * BIG / GW), math.ceil(h * BIG / GH)
        shape = self.cells[1] * GH, self.cells[0] * GW
        return np.zeros((*shape, 3), F), np.zeros((*shape, 1), F)

    def part(self, layer, shape, tone, signs, seed=0, much=0.6):
        """A part of the body, with the limbs of the room: shape(pen, p, k) draws it, p = points, k = how large one point is."""
        def go(d, m):
            p = lambda *q: m(*[(x * BIG, y * BIG) for x, y in q])
            shape(d, p, 2 * BIG)
        if tone.ndim == 3:
            tone = tone[:self.cells[1] * GH, :self.cells[0] * GW]
        self.room.limb(layer, go, tone, signs, seed, much, (0, 0, *self.cells))

    def ink(self, layer, shape, tone, much=1.0):
        """Fine things: eyes, whiskers, stripes."""
        px, a = layer
        h, w = a.shape[:2]
        im = Image.new("L", (w * 3, h * 3))
        shape(ImageDraw.Draw(im), lambda *q: [(x * BIG * 3, y * BIG * 3) for x, y in q], BIG * 3)
        m = np.asarray(im.resize((w, h), Image.BOX), F)[..., None] / 255 * F(much)
        px[:] = px * (1 - m) + tone * m
        a[:] = a + (1 - a) * m

    @staticmethod
    def done(layer):
        """Smaller again, as colour times how solid it is, and how solid it is (0 to 255)."""
        px = np.dstack(layer)
        px[..., 3] *= 255
        h, w = px.shape[:2]
        im = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGBX")
        im = im.resize((round(w / BIG), round(h / BIG)), Image.LANCZOS)
        ys, xs = np.nonzero(np.asarray(im)[..., 3] > 2)      # without the empty border: that is much faster
        x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2)
        return im.crop((x0, y0, xs.max() + 3, ys.max() + 3)), int(x0), int(y0)

    def fur(self, low, high):
        """Ginger with dark stripes that follow the back; milk-white below."""
        u, v = self.u, self.v
        s = np.sin((u - 0.0045 * (u - 84) ** 2 * 0.4 + 0.42 * v) * 0.52 + 1.1 * np.sin(v * 0.11 + u * 0.03))
        s = np.clip((s - 0.30) * 3.2, 0, 1) * np.clip((high - v) / 12, 0, 1)
        tone = GINGER * (1 - s[..., None]) + DARK * s[..., None]
        m = np.clip((v - low) / 9, 0, 1)[..., None]
        return (tone * (1 - m) + MILK * 0.92 * m).astype(F)

    def body(self):
        s = self.sheet()
        ell = lambda x, y, a, b: lambda d, p, k: d.ellipse([*p((x - a, y - b))[0], *p((x + a, y + b))[0]], fill=255)
        back = curve([(34, 80), (34, 64), (44, 50), (62, 40), (86, 34), (110, 35), (128, 46), (136, 62), (134, 76), (128, 80)])
        self.part(s, lambda d, p, k: d.polygon(p(*back), fill=255), self.fur(74, 74), " '`,.'", 21)
        thigh = curve([(96, 80), (92, 68), (97, 54), (112, 47), (126, 53), (133, 66), (132, 80)])
        self.part(s, lambda d, p, k: d.polygon(p(*thigh), fill=255), self.fur(90, 80) * F(1.08), " .,'`", 22)
        self.part(s, lambda d, p, k: rounded(d, [*p((84, 71.5))[0], *p((116, 80))[0]], 4.2 * k), MILK, " ", 23, 0.86)        # hind paw
        for x in (88.5, 92.5):
            self.ink(s, lambda d, p, k: d.line(p((x, 75), (x - 0.6, 79)), fill=255, width=round(0.9 * k)), DARK, 0.6)
        self.part(s, ell(46, 68, 15, 13), MILK, " '", 24, 0.84)                                                                                 # chest
        return self.done(s)

    def paw(self):
        """A front leg that lies on the desk; it can slide forward under the head."""
        s = self.sheet(64, 20)
        self.part(s, lambda d, p, k: rounded(d, [*p((3, 7))[0], *p((44, 17))[0]], 5 * k), self.fur(-90, 0) * F(0) + MILK, " ", 25, 0.9)
        stripes = lambda d, p, k: [d.line(p((x, 7), (x + 2, 13)), fill=255, width=round(2.6 * k)) for x in (28, 35, 42)]
        self.ink(s, lambda d, p, k: d.polygon(p((22, 7.2), (43, 7), (43, 17), (26, 17)), fill=255), GINGER * 0.8, 0.9)
        self.ink(s, stripes, DARK, 0.8)
        self.ink(s, lambda d, p, k: [d.line(p((x, 12), (x - 0.8, 16)), fill=255, width=round(0.9 * k)) for x in (7.5, 11.5)], DARK, 0.6)
        return self.done(s)

    def head(self, lid, look, ear, yawn):
        """lid: 0 closed, 1 open. look: -1 left, 1 right. ear: 0 or 1, how far one ear lies back. yawn: 0 to 1."""
        s = self.sheet(80, 84)
        x, y, L = HX, HY - 8, look * 2.0
        lines = lambda *many, w=1.0: lambda d, p, k: [d.line(p(*q), fill=255, width=max(1, round(w * k)), joint="curve") for q in many]
        poly = lambda *q: lambda d, p, k: d.polygon(p(*q), fill=255)
        ell = lambda cx, cy, a, b: lambda d, p, k: d.ellipse([*p((cx - a, cy - b))[0], *p((cx + a, cy + b))[0]], fill=255)
        for side in (-1, 1):
            e = ear * 5 if side > 0 else 0
            root, tip, out = (x + side * 6, y - 13), (x + side * (17 + e * 0.9), y - 31 + e * 1.3), (x + side * 21, y - 4)
            self.part(s, poly(root, tip, out), GINGER * 0.95, " ", 31, 0.72)
            mid = lambda q, n=0.62: tuple(q[k] * n + (root[k] + tip[k] + out[k]) / 3 * (1 - n) for k in (0, 1))
            self.ink(s, poly(mid(root), mid(tip, 0.7), mid(out)), PINK * 0.72, 0.9)
        u, v = self.u, self.v
        side = np.abs(u - x)
        tone = np.broadcast_to(GINGER, (*u.shape, 3)).copy()
        cheek = np.clip((side - 14) / 3, 0, 1) * np.clip(np.sin((v - y) * 0.95 + side * 0.35) * 3 - 0.9, 0, 1) * (v > y - 3)          # stripes on the cheeks
        tone += (DARK - tone) * cheek[..., None] * F(0.85)
        round_ = curve([(x, y - 17), (x + 12, y - 15), (x + 21, y - 5), (x + 23, y + 5), (x + 15, y + 15 + yawn * 2), (x, y + 18 + yawn * 5), (x - 15, y + 15 + yawn * 2), (x - 23, y + 5), (x - 21, y - 5), (x - 12, y - 15), (x, y - 17)])
        self.part(s, poly(*round_), tone, " ' `", 32, 0.84)
        # forehead: the M of a tabby
        self.ink(s, lines([(x - 9 + L * .5, y - 7), (x - 7 + L * .5, y - 14)], [(x - 3 + L * .5, y - 8), (x - 2.5 + L * .5, y - 16)], [(x + 3 + L * .5, y - 8), (x + 2.5 + L * .5, y - 16)], [(x + 9 + L * .5, y - 7), (x + 7 + L * .5, y - 14)], w=2.0), DARK, 0.85)
        # white mouth and the line up between the eyes
        self.ink(s, poly((x - 2 + L, y - 5), (x + 2 + L, y - 5), (x + 5 + L, y + 6), (x - 5 + L, y + 6)), MILK * 0.95, 0.85)
        for q in (-1, 1):
            self.ink(s, ell(x + q * 5 + L, y + 8.5 + yawn, 7, 5.6), MILK, 1.0)
        self.ink(s, ell(x + L, y + 13 + yawn * 3, 6, 3.6), MILK * 0.95, 1.0)
        if yawn > 0.05:
            self.ink(s, ell(x + L, y + 10.5 + yawn * 2.4, 2 + 3.4 * yawn, 0.6 + 5.4 * yawn), rgb("6b1f22"))
            self.ink(s, ell(x + L, y + 12.5 + yawn * 4, 2.8 * yawn, 2.6 * yawn), PINK)
        else:
            self.ink(s, lines([(x + L, y + 6), (x + L, y + 9), (x - 3.4 + L, y + 11), (x - 6 + L, y + 9.6)], [(x + L, y + 9), (x + 3.4 + L, y + 11), (x + 6 + L, y + 9.6)], w=0.9), NIGHT, 0.85)
        self.ink(s, poly((x - 3 + L, y + 3.2), (x + 3 + L, y + 3.2), (x + L, y + 6.8)), PINK * 0.98)
        # eyes
        for q in (-1, 1):
            cx, cy = x + q * 10 + L * 0.8, y - 0.5
            if lid < 0.12:
                self.ink(s, lines(curve([(cx - 5, cy - 0.4), (cx, cy + 2.6), (cx + 5, cy - 0.4)], 8), w=1.5), NIGHT, 0.95)
                continue
            tall = 5.2 * lid
            self.ink(s, ell(cx, cy, 6.0, tall + 1.0), NIGHT)
            self.ink(s, ell(cx, cy, 5.0, tall), rgb("b8d048") * 1.05)
            self.ink(s, ell(cx + look * 1.7, cy, 2.3, tall * 0.9), rgb("14100c"))
            self.ink(s, ell(cx + look * 1.7 - 1.3, cy - tall * 0.42, 1.0, min(1.0, tall * 0.4)), rgb("fbf1c7"))
        # whiskers
        for q in (-1, 1):
            self.ink(s, lines(*[[(x + q * 9 + L, y + 7 + i * 1.8), (x + q * 20 + L, y + 5 + i * 3.2), (x + q * 31, y + 4.5 + i * 5)] for i in range(3)], w=0.55), CREAM, 0.75)
        return self.done(s)

    def tail(self, swing):
        """From the back over the edge of the desk and down; swing -1 to 1."""
        s = self.sheet(60, 84)
        line = curve([(6, 11), (20, 14), (30, 22), (33 + swing * 1.5, 36), (31 + swing * 5, 52), (34 + swing * 9, 64), (42 + swing * 11, 70 - swing)], 10)
        def go(d, p, k):
            for i, (x, y) in enumerate(line):
                r = 5.6 - 1.0 * i / len(line)
                d.ellipse([*p((x - r, y - r))[0], *p((x + r, y + r))[0]], fill=255)
        tone = np.broadcast_to(GINGER * F(0.95), (*self.u.shape, 3)).copy()
        self.part(s, go, tone, " '", 41, 0.74)
        a = s[1].copy()
        n = len(line)
        for i in range(8, n - 9, 8):                     # rings
            (x0, y0), (x1, y1) = line[i], line[i + 2]
            dx, dy = x1 - x0, y1 - y0
            far = math.hypot(dx, dy) or 1
            nx, ny = -dy / far * 6, dx / far * 6
            self.ink(s, lambda d, p, k: d.line(p((x0 - nx, y0 - ny), (x0 + nx, y0 + ny)), fill=255, width=round(3.0 * k)), DARK, 0.8)
        for x, y in line[-9:]:
            self.ink(s, lambda d, p, k: d.ellipse([*p((x - 4.7, y - 4.7))[0], *p((x + 4.7, y + 4.7))[0]], fill=255), MILK, 0.45)
        s[0][:] *= np.where(s[1] > 0, np.minimum(1, a / np.maximum(s[1], 1e-6)), 0)          # nothing outside of the tail
        s[1][:] = np.minimum(s[1], a)
        return self.done(s)

    def pencil(self):
        s = self.sheet(40, 12)
        self.ink(s, lambda d, p, k: d.polygon(p((3, 6), (9, 3.6), (9, 8.4)), fill=255), rgb("ebdbb2"))
        self.ink(s, lambda d, p, k: d.polygon(p((3, 6), (5, 5.2), (5, 6.8)), fill=255), NIGHT)
        self.ink(s, lambda d, p, k: d.rectangle([*p((9, 3.6))[0], *p((32, 8.4))[0]], fill=255), rgb("fabd2f"))
        self.ink(s, lambda d, p, k: d.rectangle([*p((9, 6.6))[0], *p((32, 8.4))[0]], fill=255), rgb("b57614"))
        self.ink(s, lambda d, p, k: d.rectangle([*p((32, 3.6))[0], *p((37, 8.4))[0]], fill=255), PINK)
        return self.done(s)

    # ------------------------------------------------------------ every drawing once
    def names(self):
        yield from (("body",), ("paw",), ("pencil",))
        yield from (("tail", i) for i in range(TAILS + 1))
        yield from (("head", 0, 0, e, 0) for e in range(4))
        yield from (("head", 0, 0, 0, w) for w in range(1, 7))
        yield from (("head", n, 0, 0, 0) for n in range(1, 6))
        yield from (("head", n, k, 0, 0) for n in range(1, 6) for k in range(-LOOKS, LOOKS + 1) if k and (n == 5 or k % 2 == 0))

    def get(self, *name):
        if name not in self.kept:
            kind, *q = name
            if kind == "tail":
                self.kept[name] = self.tail(q[0] / TAILS * 2 - 1)
            elif kind == "head":
                self.kept[name] = self.head(q[0] / 5, q[1] / LOOKS, q[2] / 3, q[3] / 6)
            else:
                self.kept[name] = getattr(self, kind)()
        return self.kept[name]

    # ------------------------------------------------------------ the story
    def plan(self, t, chance):
        """Naps of 38 seconds. All numbers go softly and are at rest at the end of a nap."""
        nap, s = divmod(t, 38.0)
        ramp = lambda a, b, soft: ease(min((s - a) / soft, (b - s) / soft))
        p = dict(up=0.0, lid=0.0, look=0.0, yawn=0.0, push=0.0, fall=0.0, there=1.0, ear=0.0)
        for i in range(3):                               # an ear twitches in its sleep
            at = 2 + 11.5 * i + 7 * chance(nap, i, "ear")
            p["ear"] = max(p["ear"], ramp(at, at + 0.42, 0.18))
        p["wag"] = (0.62 * math.sin(t * 0.9) + 0.38 * math.sin(t * 0.37 + 1))
        p["breath"] = math.sin(t * 1.55)
        if chance(nap, "wakes") < 0.7:
            a = 9 + 4 * chance(nap, "when")
            p["up"], p["lid"] = ramp(a, a + 17, 1.5), ramp(a + 0.7, a + 16.3, 0.5)
            p["yawn"] = ramp(a + 1.6, a + 3.7, 0.7) if chance(nap, "yawn") < 0.6 else 0.0
            p["lid"] *= 1 - p["yawn"]
            for i in range(4):                           # it blinks
                b = a + 4.6 + 2.9 * i + 1.2 * chance(nap, i, "blink")
                p["lid"] *= 1 - ramp(b, b + 0.34, 0.15)
            p["look"] = (-0.9 * ramp(a + 4, a + 7.4, 0.6) + (0.9 + 0.1 * chance(nap)) * ramp(a + 7.4, a + 11, 0.6))
            if chance(nap, "pencil") < 0.3:              # the pencil has to go
                b = a + 8.2
                p["look"] = -1.0 * ramp(a + 4, a + 15, 0.6)
                p["push"] = 0.45 * ramp(b, b + 0.9, 0.35) + 0.6 * ramp(b + 1.3, b + 2.2, 0.35) + ramp(b + 2.8, b + 4.6, 0.55)
                p["fall"] = max(0.0, s - b - 3.3)
                p["there"] = 1.0 if p["fall"] < 1.2 else ease((s - 35) / 2.5)
                if p["fall"] >= 1.2:
                    p["fall"] = 0.0
        return p

    # ------------------------------------------------------------ into the picture
    def lay(self, pic, im, x, y, light, mx=0.0, my=0.0, angle=0.0, tall=1.0, much=1.0):
        """A drawing with its point (mx, my) at (x, y), also between two points."""
        im, x0, y0 = im
        mx, my, (w, h) = mx - x0, my - y0, im.size
        c, s = math.cos(angle), math.sin(angle)
        corner = [(x + (u - mx) * c - (v - my) * s * tall, y + (u - mx) * s + (v - my) * c * tall) for u in (0, w) for v in (0, h)]
        x0, y0 = max(0, math.floor(min(q[0] for q in corner)) - 1), max(0, math.floor(min(q[1] for q in corner)) - 1)
        x1, y1 = min(pic.shape[1], math.ceil(max(q[0] for q in corner)) + 1), min(pic.shape[0], math.ceil(max(q[1] for q in corner)) + 1)
        if x1 <= x0 or y1 <= y0 or much <= 0.01:
            return
        dx, dy = x0 - x, y0 - y
        px = np.asarray(im.transform((x1 - x0, y1 - y0), Image.AFFINE, (c, s, dx * c + dy * s + mx, -s / tall, c / tall, (-dx * s + dy * c) / tall + my), Image.BILINEAR)).astype(F)
        part = pic[y0:y1, x0:x1]
        new = px[..., :3] * light[y0:y1, x0:x1]
        if much < 1:
            px, new = px * F(much), new * F(much)
        new += part * (1 - px[..., 3:] * F(1 / 255))
        part[:] = np.minimum(new, 255, out=new)

    def show(self, pic, light, p):
        x, y, up = self.x, self.y, p["up"]
        breath = p["breath"] * 0.5
        if p["there"] > 0:
            f, q = p["fall"], p["push"] if p["fall"] == 0 else 1.0
            px, py = x + 6 - 11 * max(0, q - 0.35), y + FOOT + 1 + 12 * max(0, q - 0.35)
            self.lay(pic, self.get("pencil"), px - 8 * f, py + 210 * f * f, light, 20, 6, -0.22 - 3.4 * f, much=p["there"])
        self.lay(pic, self.get("tail", round((p["wag"] * 0.5 + 0.5) * TAILS)), x + 124, y + 62, light)
        self.lay(pic, self.get("body"), x, y + FOOT, light, 0, FOOT, tall=1 + 0.016 * breath)
        reach = p["push"]
        self.lay(pic, self.get("paw"), x + 24, y + 63.5, light)
        self.lay(pic, self.get("paw"), x + 14 - 16 * reach, y + 65.5 + 3.5 * reach, light, 0, 0, -0.03 * reach)
        lid, look = round(p["lid"] * 5), round(p["look"] * LOOKS)
        if 0 < lid < 5:
            look = 2 * round(look / 2)
        name = ("head", 0, 0, 0, round(p["yawn"] * 6)) if p["yawn"] > 0.08 else ("head", lid, look, 0, 0) if lid else ("head", 0, 0, round(p["ear"] * 3), 0)
        self.lay(pic, self.get(*name), x + HX + 1.5 * p["look"], y + HY + 9 - 13 * up + 0.7 * breath * (1 - up) - 1.5 * p["yawn"], light, HX, HY, 0.10 * (1 - up) + 0.05 * p["look"] - 0.06 * p["yawn"])
