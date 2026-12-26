"""The sign of the simple looks (bin/terminal-look violet | red | blue), made of ASCII signs only, and it floats: it goes up and down a little, leans
from side to side, light wanders over it, and small signs rise beside it. Under it lies its shadow, also in signs, which grows when the sign comes down.
lake.py paints it, greet.py makes place for it on the card.  frame(t) gives colours and how solid each point is: behind it you see your terminal."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lakeview import font

F = np.float32
LINES = [((0, -1.78), (0, 1.80)), ((-0.36, -1.80), (-0.98, -1.02)), ((-0.98, -1.02), (0.98, 0.98)), ((0.98, 0.98), (0, 1.86)),
         ((0.36, -1.80), (0.98, -1.02)), ((0.98, -1.02), (-0.98, 0.98)), ((-0.98, 0.98), (0, 1.86))]
EDGE, FILL, SOME = "/\\|_-'`,.()<>^\"", "##%&@#%#", ".'+*"
WIDE = 0.115                                         # half of a line, in units of the sign
HIGH = 5.0                                           # how far it floats up and down, in points


class Mark:
    def __init__(self, w=200, h=330, tones=((183, 148, 246), (127, 219, 212))):
        self.w, self.h = w, h
        self.cw = cw = max(5, round(w / 30))                                                    # one ASCII sign, in points
        self.ch = ch = round(cw * 13 / 7)
        self.m, self.n = m, n = w // cw + 1, h // ch + 1
        self.unit = u = min((h - 3.4 * ch - 2 * HIGH) / 3.90, w * 0.40)
        self.cx, self.cy = w / 2, HIGH + 4 + 1.92 * u
        self.make_signs()
        a, b = (np.array(c, F) for c in tones)
        r = np.random.default_rng(4)
        # how far each point is from the lines: five times three points for each sign
        self.left = self.cx - (round(self.cx / cw - 0.5) + 0.5) * cw
        x = (np.arange(m * 6, dtype=F) + 0.5) / 6 * cw + self.left
        y = (np.arange(n * 10, dtype=F)[:, None] + 0.5) / 10 * ch
        far = self.far((x - self.cx) / u, (y - self.cy) / u)
        full = np.clip(0.5 - far * u / 1.4, 0, 1)
        cells = full.reshape(n, 10, m, 6)
        much = cells.mean((1, 3))
        fine = cells.reshape(n, 5, 2, m, 3, 2).mean((2, 5))
        inside = much > 0.80
        g = np.where(much > 0.10, self.match(fine), 0)
        grid = np.array([self.at[c] for c in FILL])[r.integers(0, len(FILL), (n, m))]
        g = np.where(inside, grid, g)
        ink = np.where(inside, 1.0, 0.92)
        px = (self.ink[g] * ink[..., None, None]).transpose(0, 2, 1, 3).reshape(n * ch, m * cw).astype(F)
        yy, xx = np.mgrid[0:n * ch, 0:m * cw].astype(F)
        self.tone = a + (b - a) * np.clip(yy / (3.9 * u), 0, 1)[..., None]
        # a breath of light close to the signs, so that they don't look thin
        d = self.far((xx + self.left - self.cx) / u, (yy - self.cy) / u)
        self.glow = (0.13 * np.clip(1 - np.maximum(d, 0) / 0.16, 0, 1) ** 2 * np.clip(np.minimum(xx, xx[:, ::-1]) / (0.1 * w), 0, 1)).astype(F)
        self.sign = px
        self.lean = ((xx + 0.55 * yy) / w).astype(F)                                            # where the light is that wanders over it
        self.on = np.flatnonzero(np.maximum(px, self.glow) > 0.004)
        self.sprite = np.zeros((*px.shape, 4), np.uint8)
        self.small = r.random((4, 11))
        self.a, self.b, self.kept, self.count = a, b, None, 0

    @staticmethod
    def far(px, py):
        """How far a point is from the nearest line (in units, below 0 inside). The lines are strokes of a brush: thinner at their ends."""
        far = np.full(np.broadcast_shapes(px.shape, py.shape), 9, F)
        for (ax, ay), (bx, by) in LINES:
            dx, dy = bx - ax, by - ay
            q = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0, 1)
            far = np.minimum(far, np.hypot(px - ax - q * dx, py - ay - q * dy) - WIDE * (0.55 + 0.45 * np.sin(np.pi * np.clip(q, 0.02, 0.98)) ** 0.6))
        return far.astype(F)

    def make_signs(self):
        """Every ASCII sign as a small picture, and its shape in 5 x 3 fields."""
        s, name, signs = 8, font(), " " + "".join(dict.fromkeys(EDGE + FILL + SOME + "~=:"))
        size = next(k for k in range(260, 4, -1) if ImageFont.truetype(name, k).getlength("M") <= self.cw * s)
        f = ImageFont.truetype(name, size)
        up, down = f.getmetrics()
        big = []
        for c in signs:
            im = Image.new("L", (self.cw * s, self.ch * s))
            ImageDraw.Draw(im).text((0, (self.ch * s - up - down) / 2), c, 255, font=f)
            big.append(im)
        self.at = {c: i for i, c in enumerate(signs)}
        self.ink = np.minimum(1, np.stack([np.asarray(im.resize((self.cw, self.ch), Image.BOX), F) for im in big]) / 255 * 1.2)
        self.among = np.array([self.at[c] for c in EDGE])
        form = np.stack([np.asarray(big[i].resize((3, 5), Image.BOX), F).ravel() for i in self.among])
        self.form = form / np.linalg.norm(form, axis=1, keepdims=True)

    def match(self, fine):
        n, _, m, _ = fine.shape
        v = fine.transpose(0, 2, 1, 3).reshape(n * m, 15)
        return self.among[(v @ self.form.T).argmax(1)].reshape(n, m)

    # ------------------------------------------------------------ one picture
    def place(self, t):
        """How high it floats, how far to the side (points), and how it leans. Slow waves with odd speeds, so it never repeats."""
        return HIGH * (0.78 * math.sin(t * 0.92) + 0.22 * math.sin(t * 0.53 + 1)), 1.6 * math.sin(t * 0.41 + 2), 0.013 * math.sin(t * 0.57)

    def frame(self, t):
        w, h = self.w, self.h
        up, side, turn = self.place(t)
        if self.kept is None or self.count % 3 == 0:                                             # the light changes slowly
            self.shine(t)
        self.count += 1
        c, s = math.cos(turn), math.sin(turn)
        dx, dy = -self.cx - side, -self.cy + up                                                  # moved and turned around its middle, also between two points
        im = self.kept.transform((w, h), Image.AFFINE, (c, s, dx * c + dy * s + self.cx - self.left, -s, c, -dx * s + dy * c + self.cy), Image.BILINEAR)
        out = np.array(im.convert("RGBA"))
        out[:5, :, 3] = out[:5, :, 3] * np.linspace(0, 0.85, 5)[:, None]                          # its light ends softly at the edge
        self.under(out, t, up, side)
        self.rise(out, t)
        return out

    def shine(self, t):
        """The signs in their light, before they are moved."""
        # the light: a soft band that wanders over the signs, and a breath
        band = np.exp(-(((self.lean.ravel()[self.on] - (t * 0.16) % 3.4 + 0.5) / 0.20) ** 2))
        bright = (F(0.86 + 0.06 * math.sin(t * 0.8)) + F(0.55) * band)[:, None]
        tone = self.tone.reshape(-1, 3)[self.on]
        ink, glow = self.sign.ravel()[self.on], self.glow.ravel()[self.on] * F(1 + 0.25 * math.sin(t * 0.8))
        colour = tone * np.minimum(bright, 1) + (255 - tone) * np.maximum(bright - 1, 0) * F(1.4)
        flat = self.sprite.reshape(-1, 4)
        flat[self.on] = np.concatenate([np.minimum(255, colour), np.maximum(ink, glow)[:, None] * 255], 1).astype(np.uint8)
        self.kept = Image.fromarray(self.sprite, "RGBA").convert("RGBa")

    def put(self, out, x, y, c, much, tone):
        """One sign anywhere, also between two points."""
        i, j = math.floor(x), math.floor(y)
        p, q = F(x - i), F(y - j)
        if much < 0.01 or i < 0 or j < 0 or i + self.cw + 1 > self.w or j + self.ch + 1 > self.h:
            return
        k = np.pad(self.ink[self.at[c]], 1)
        k = (k[1:, 1:] * (1 - p) + k[1:, :-1] * p) * (1 - q) + (k[:-1, 1:] * (1 - p) + k[:-1, :-1] * p) * q
        part = out[j:j + self.ch + 1, i:i + self.cw + 1]
        old, m = part.astype(F), (k * F(much))[..., None]
        a = old[..., 3:] / 255 * (1 - m)
        part[:] = np.concatenate([(old[..., :3] * a + tone * m) / np.maximum(a + m, 1e-3), (a + m) * 255], 2).clip(0, 255).astype(np.uint8)

    def under(self, out, t, up, side):
        """Its shadow of light on the floor: wide and pale when the sign is high, small and clear when it is low."""
        low = 0.5 - up / HIGH / 2                                                                # 0 high, 1 low
        n = 7
        for i in range(-n, n + 1):
            v = 1 - abs(i) / (n + 0.6)
            much = max(0.0, v - 0.22 * (1 - low)) * (0.34 + 0.42 * low)
            self.put(out, self.cx + side * 0.5 + i * self.cw * (1.04 - 0.08 * low) - self.cw / 2, self.h - self.ch - 2, "=" if v > 0.66 else "-" if v > 0.3 else ".", much, self.b)

    def rise(self, out, t):
        """Small signs that rise beside it and fade."""
        for i, (x0, y0, v, kind) in enumerate(self.small.T):
            lap, f = divmod(y0 + t * (0.035 + 0.03 * v), 1)
            x = (x0 + lap * 0.618) % 1
            x = self.w * (0.05 + 0.9 * x) + 5 * math.sin(t * (0.5 + 0.4 * v) + i)
            y = self.h * (0.92 - 0.86 * f)
            self.put(out, x - self.cw / 2, y, SOME[int(kind * 4)], 0.62 * math.sin(math.pi * f) ** 0.8, self.a + (self.b - self.a) * F(1 - f))
