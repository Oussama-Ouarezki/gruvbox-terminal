"""The blue sea under a clear sky, made of the same signs as the lake (lakeview.py; sprites as in boat.py): a sun with a fire inside and tongues around it,
and after it a full moon. The water mirrors both. Mostly it is calm, sometimes the wind makes it wavy. Gulls by day, shooting stars by night, and now and
then a sailing boat. It has its own time: day, sunset, night, sunrise in 136 seconds. The hour changes nothing, and of the weather only the wind.
frame(t, numbers, hour) gives one picture."""
import math

import numpy as np
from PIL import Image, ImageChops

from boat import Boat, bled, ease
from lakeview import COLS, CREAM, F, GH, GW, H, N, PAD, SEA, SKY, SP, W, Lake, bytes_, flat, glide, rgb, soft
from scenes import art, chance

LAP = 136.0
FULL = SEA * GH                                      # the water, in points
tones = lambda text: np.stack([rgb(c) for c in text.split()])
# four tones of the sky from top to horizon, the light, and the water itself
DAY = tones("2468b8 3a86d0 5ca8e2 8cc8f0 fbf1c7 1a5ca4")
DUSK = tones("3a3260 7d4a6e c9614a f0a04a fe8019 35406e")
NIGHT = tones("0f1a30 17294a 224168 38608c c4d6e4 12305a")
HEAT = tones("9d2408 cc3a0c f0600e fe8a19 fabd2f ffe48a fff8d8")                # from the dark fire to the bright one
RAYS = 27, 15                                        # the signs of the sun, with its tongues
ROUND = 43.0                                         # its radius
MOON = art(r"""
   _.-"-._
 .' o   . '.
/ .(__)  o  \
| '     ,_. |
\  o . (__) /
 '. (_)  ' .'
   `'-.-'`
""")
SHIP = 16 * GW, 9 * GH                               # its picture; it stands in the water at the lower edge


class Sea(Boat):
    def __init__(self):
        Lake.__init__(self)
        self.visits, self.rough, self.roll, self.path_key, self.shade_key = 0, 0.2, 0.0, None, None
        self.burning = None
        # the sun: for each second point how far from the middle, and in which direction
        m, n = RAYS
        self.fy, self.fx = np.mgrid[0:n * GH:2, 0:m * GW:2].astype(F) + 0.5
        self.fx, self.fy = self.fx - m * GW / 2, self.fy - n * GH / 2
        self.fr, self.fa = np.hypot(self.fx, self.fy), np.arctan2(self.fy, self.fx)
        self.coal = np.random.default_rng(8).random((n, m)).astype(F)
        self.moon_px = self.moon()
        self.ship = self.sailing()

    def poses(self):
        """Nothing is left to draw: the people and creatures of boat.py don't live here."""
        return ()

    # ------------------------------------------------------------ the story
    def wake(self):
        """It comes back into view: one time by day, the next time by night."""
        self.visits += 1

    def plan(self, t):
        """Only numbers. day, dusk, night: how much of each sky. sun, moon: how high (points above the horizon). wave: 0 calm, 1 wavy."""
        lap, s = divmod(t, LAP)
        up = lambda a, b, soft: ease((s - a) / soft) * ease((b - s) / soft)
        sun_up = 1 - ease((s - 52) / 15) if s < 100 else ease((s - 121) / 15)
        moon_up = up(63, 126, 13)
        sun = -52 + 160 * sun_up + 5 * math.sin(t * 0.05)
        moon = -48 + 162 * moon_up + 4 * math.sin(t * 0.06 + 1)
        day = ease((sun - 6) / 84)
        below = lambda high: high - 52 * ease((24 - high) / 74)           # the light around them goes down too
        dusk = ease((sun + 56) / 62) * (1 - day)
        n, f = divmod(t / 41 + 0.3, 1)                                    # every 41 seconds the wind may come
        gust = lambda i: 0.0 if chance(i, "wind") > 0.62 else 0.55 + 0.45 * chance(i, "strong")
        wave = gust(n) * ease(f / 0.30) * ease((1 - f) / 0.34)
        m, g = divmod(t / 97 + 0.62, 1)                                   # a sail on the horizon
        return dict(day=day, dusk=dusk, sun=below(sun), moon=below(moon), sun_x=332 + 26 * math.sin(t * 0.021), moon_x=338 + 30 * math.sin(t * 0.017 + 2), wave=wave,
                    boat=-60 + g * (W + 120), much=ease(g * 25) * ease((1 - g) * 25) if chance(m, "sail") < 0.6 else 0.0)

    # ------------------------------------------------------------ the sun and the moon
    def moon(self):
        """The full moon: a round body with darker seas, and signs drawn by hand on it."""
        n, m = len(MOON), len(MOON[0])
        h, w = n * GH, m * GW
        y, x = np.mgrid[0:h * 3, 0:w * 3].astype(F) / 3
        x, y = (x - w / 2) / 44.5, (y - h / 2) / 44.5
        a = np.clip((1 - np.hypot(x, y)) * 60, 0, 1)
        light = 0.76 - 0.19 * np.clip((x + y) * 0.75, -0.6, 1.2)
        for cx, cy, r in ((-0.36, -0.30, 0.30), (0.42, 0.22, 0.27), (-0.22, 0.52, 0.20), (0.34, -0.42, 0.15), (-0.62, 0.22, 0.13), (0.05, 0.02, 0.10)):
            d = np.hypot((x - cx), (y - cy) * 1.15)
            light -= 0.16 * np.clip((r - d) * 14, 0, 1)
            light += 0.10 * np.clip(1 - np.abs(d - r) * 16, 0, 1) * ((x - cx) + (y - cy) > 0)          # the edge that catches the light
        px = np.dstack([light[..., None] * rgb("ece2c0") * a[..., None], a * 255]).reshape(h, 3, w, 3, 4).mean((1, 3))
        ink = self.spread(np.array([[N[c] for c in r] for r in MOON]))[..., None]
        px[..., :3] = px[..., :3] * (1 - ink) + rgb("fffbe6") * ink
        px[..., 3:] = np.maximum(px[..., 3:], ink * 255)
        return bled(px.astype(F))

    def sailing(self):
        """The sailing boat: two sails full of wind, a hull with three small windows, a flag."""
        w, h = SHIP
        q, mid, light = np.linspace(0, 1, 24), w / 2 - 3, dict(light=(w / 2, -300), rim=0.35)
        px = self.layer(w, h, [[(mid - 1.4, 8), (mid + 1.4, 8), (mid + 1.4, h - 20), (mid - 1.4, h - 20)]], "5a3a20", "a5673f", "d08b55", " ", edge="|", **light)
        big = [(mid - 3, 14), *zip(mid - 4 - 39 * q ** 1.25 - 3 * np.sin(q * math.pi), 14 + (h - 42) * q), (mid - 3, h - 25)]
        small = [(mid + 3, 20), *zip(mid + 4 + 33 * q ** 1.1 + 6 * np.sin(q * math.pi), 20 + (h - 48) * q), (mid + 3, h - 25)]
        px = self.over(px, self.layer(w, h, [big], "a89c80", "e6dcc0", "fffbe6", "   '     - ", seed=2, **light))
        px = self.over(px, self.layer(w, h, [small], "8a7c68", "c4b498", "fbf1c7", "    .     ", seed=3, **light))
        px = self.over(px, self.layer(w, h, [[(mid + 1, 2), (mid + 17, 6), (mid + 1, 11)]], "b03020", "fb4934", "ffb0a0", " ", edge="->", **light))
        x = np.linspace(-1, 1, 30)
        rail, keel = h - 22 - 6 * np.abs(x) ** 2.5, h - 2 - 16 * np.abs(x) ** 5
        px = self.over(px, self.layer(w, h, [[*zip(w / 2 + x * 52, rail), *zip((w / 2 + x * 48)[::-1], keel[::-1])]], "4a2a18", "9a5a34", "e0a066", "  -  = ", seed=5, **light))
        px = self.ready(px)[0]
        for k in (-22, 0, 22):
            y0, x0 = h - 17, int(w / 2 + k - GW / 2)
            ink = self.ink[N["o"]][..., None]
            part = px[y0:y0 + GH, x0:x0 + GW, :3]
            part[:] = part * (1 - ink) + rgb("fabd2f") * ink
        return px

    def fire(self, t):
        """The sun now: its outline in signs, flames that climb inside, and tongues that dance around it."""
        x, y, r, a = self.fx, self.fy, self.fr, self.fa
        m, n = RAYS
        k_ = 13
        u = a / (2 * math.pi) * k_ + 0.34 * np.sin(r * 0.075 - t * 2.5 + 2 * np.sin(a + 0.5)) + t * 0.06
        k = np.floor(u)
        i = np.arange(k_)
        tall = (np.where(i % 2, 34, 22) + 6 * np.sin(t * 1.9 + i * 2.4) + 4 * np.sin(t * 3.1 + i * 1.1)).astype(F)[k.astype(int) % k_]
        peak = (1 - np.abs(2 * (u - k) - 1)) ** 1.25
        edge = ROUND + 1 + tall * peak
        inside = edge - r
        solid = np.clip(inside * 0.55 + 0.5, 0, 1)
        heat = np.where(r < ROUND, 0.9, 3.3 - 2.6 * (r - ROUND) / tall)                            # tongues: bright at their foot
        body = r < ROUND
        v = heat[body]
        bx, by = x[body], y[body]
        v[:] = 0.8
        for c, low, high, wide, fast in ((1.1, 8, 58, 27, 1.9), (1.2, 18, 56, 23, 2.5), (1.2, 28, 50, 19, 3.1), (1.2, 38, 40, 15, 3.8)):
            q = bx / wide + 0.30 * np.sin(by * 0.085 + t * fast + c * 20) + c * 3.7 + 50
            j = np.floor(q)
            grow = 0.62 + 0.24 * np.sin(j * 2.4 + t * fast * 0.9) + 0.16 * np.sin(j * 4.1 + t * fast * 1.6)
            v += c * np.clip((by - low + high * grow * (1 - np.abs(2 * (q - j) - 1)) ** 1.2) / 5 + 0.5, 0, 1)
        heat[body] = v
        heat = np.clip(heat, 0, 5.99)
        j = heat.astype(int)
        colour = HEAT[j] + (HEAT[j + 1] - HEAT[j]) * (heat - j)[..., None]
        # signs: the outline of the tongues, the ring, and the fire
        size = (m * 3, n * 5)
        line = np.maximum(np.clip(1.5 - np.abs(inside) / 2.4, 0, 1) * (r > ROUND + 5), np.clip(1.5 - np.abs(r - ROUND) / 2.4, 0, 1))
        line = np.asarray(Image.fromarray(bytes_(line * 255)).resize(size, Image.BOX), F) / 255
        on = line.reshape(n, 5, m, 3).mean((1, 3)) > 0.17
        cell = lambda q: np.asarray(Image.fromarray(q.astype(F)).resize((m, n), Image.BOX))
        hot, far = cell(heat), cell(r)
        coal = np.array([N[c] for c in "#%&%*+=:"])[np.clip(hot * 1.1 + (self.coal - 0.5) * 1.6, 0, 7).astype(int)]
        g = np.where(on, self.match(line * 1.4, "/\\_-'`,.()|^"), np.where(far < ROUND - 4, coal, np.where((cell(solid) > 0.75) & (self.coal > 0.4), N["'"], N[" "])))
        bright = np.clip(hot + np.where(on, 1.6, 1.25), 0, 5.99)
        j = bright.astype(int)
        tone = np.minimum(255, HEAT[j] + (HEAT[j + 1] - HEAT[j]) * (bright - j)[..., None])
        ink = self.spread(g)
        big = lambda q, s: np.asarray(Image.fromarray(bytes_(q)).resize((m * GW, n * GH), s), F)
        solid = big(solid * 255, Image.BILINEAR) / 255
        under = big(colour * 0.66, Image.BILINEAR)
        full = np.maximum(solid, ink)[..., None]
        px = under * (1 - ink[..., None]) + np.repeat(np.repeat(tone, GH, 0), GW, 1) * ink[..., None]
        return np.dstack([px, full * 255]).astype(np.uint8)

    # ------------------------------------------------------------ one picture
    def frame(self, t, numbers=None, hour=None):
        t = t + (self.visits % 2) * 74.0
        step = 0 if self.last is None else min(0.5, max(0, t - self.last))
        self.last, self.count = t, self.count + 1
        p = self.plan(t)
        wind = 0.0 if numbers is None else min(1.0, max(0.0, (float(numbers[7]) - 0.42) / 0.55)) * 0.9
        self.rough = rough = max(p["wave"], wind)
        self.flow += step * (0.62 + 1.0 * rough)
        self.roll += step * (0.9 + 0.7 * rough)
        night = max(0.0, 1 - p["day"] - p["dusk"])
        self.level = 0.42 + 0.60 * p["day"] + 0.30 * p["dusk"]
        sun, moon = (p["sun_x"], SP - p["sun"]), (p["moon_x"], SP - p["moon"])
        if self.path_key is None or self.count % 4 == 1:                  # the sky changes slowly
            self.path_key = True
            self.heaven_(t, p, night, sun, moon)
        top = self.canvas[PAD:PAD + SP, PAD:PAD + W]
        top[:] = self.sky_px
        if night > 0.05:
            self.stars(t, night)
            lap, f = divmod(t / 23, 1)                                    # sometimes shooting stars; they come and go softly
            self.meteors(t, 0.9 * night * (chance(lap, "meteors") < 0.4) * ease(f * 12) * ease((1 - f) * 12))
        if p["moon"] > -50:
            self.show(self.pose(self.moon_px * np.append(np.full(3, 0.62 + 0.38 * night), 1).astype(F), self.moon_px.shape[1] / 2, self.moon_px.shape[0] / 2, *moon), 1.0)
        if p["sun"] > -96:
            if self.burning is None or self.count % 2 == 0:               # like a drawn film, 15 times a second; its place changes in every picture
                self.burning = self.fire(t)
            self.show(self.pose(self.burning, RAYS[0] * GW / 2, RAYS[1] * GH / 2, *sun), 1.0)
        if p["day"] > 0.3:
            self.flock(t, min(1, p["day"] * 1.5 - 0.4), np.full((1, 3), 2400.0, F))
        self.canvas[PAD + SP:PAD + H, PAD:PAD + W] = np.asarray(self.sea(t, p, night))[:H - SP]
        self.canvas[PAD + H:] = 0
        if p["much"] > 0.02:
            self.sail(t, p, night)
        return self.canvas[PAD:PAD + H, PAD:PAD + W]

    def heaven_(self, t, p, night, sun, moon):
        """The clear sky, and the light around the sun and the moon in signs."""
        self.tone5 = DAY * F(p["day"]) + DUSK * F(p["dusk"]) + NIGHT * F(night)
        k = np.linspace(0, 1, SKY) ** 1.15 * 2.999
        i = k.astype(int)
        air = (self.tone5[i] + (self.tone5[i + 1] - self.tone5[i]) * (k - i)[:, None].astype(F))[:, None].repeat(COLS, 1)
        cy, cx = (np.arange(SKY, dtype=F)[:, None] + 0.5) * GH, (np.arange(COLS, dtype=F) + 0.5) * GW
        d = np.hypot(cx - sun[0], cy - sun[1])
        self.shine = ease((p["sun"] + 62) / 60)
        glow = (0.62 * np.exp(-np.maximum(d - 50, 0) / 42) + (0.10 + 0.22 * p["dusk"]) * np.exp(-np.maximum(d - 50, 0) / 150)) * self.shine
        air += ((self.tone5[4] * 0.4 + rgb("fabd2f") * 0.6) - air) * (glow * 0.62)[..., None]
        d = np.hypot(cx - moon[0], cy - moon[1])
        self.pale = ease((p["moon"] + 48) / 60) * (0.2 + 0.8 * night)
        halo = (0.66 * np.exp(-np.maximum(d - 44, 0) / 30) + 0.22 * np.exp(-np.maximum(d - 44, 0) / 110)) * self.pale
        air += (rgb("b4d0ea") - air) * (halo * 0.62)[..., None]
        self.air = air
        light = np.clip(np.maximum(glow, halo) * 1.05 + (self.noise[:SKY, :COLS] - 0.5) * 0.30, 0, 0.999)
        ink = np.array([N[c] for c in "    ..':-=+*"])[(light * 11.99).astype(int)]
        px = soft(air * F(0.50 + 0.08 * p["day"]), SKY)
        px.paste(flat(np.minimum(255, air * 1.12 + 12), SKY), (0, 0), self.mask(ink, 0.70))
        self.sky_px = np.asarray(px)

    # ------------------------------------------------------------ the water
    def sea(self, t, p, night):
        """Rows of signs that glide, each on its own, in the colours of the sky; between them the mirror."""
        rough = self.rough
        r, k = np.arange(SEA, dtype=F)[:, None], np.arange(COLS + 3, dtype=F)[None]
        move = self.way * self.flow + self.begin
        first, off = np.floor(move / GW), move % GW
        late = (off / GW).astype(F)[:, None]
        x = k - late
        deep = r / SEA
        rows = np.clip(SKY - 1 - r * 1.3, 0, SKY - 1).astype(np.intp)
        cols = np.clip(x, 0, COLS - 1).astype(np.intp)
        c = self.air[rows, cols]
        c = c + (self.tone5[5] * 1.15 - c) * (0.25 + 0.40 * deep)[..., None]
        q, f = (k + first[:, None]).astype(F), self.flow
        wave = np.sin(q * 0.43 + r * 2.1 + f * 0.21) + np.sin(q * 0.187 - r * 1.3 - f * 0.33) + 0.8 * np.sin(q * 0.97 + r * 4.7 + f * 0.12) + (rough - 0.35) * 0.9
        px_ = (x + 0.5) * GW
        lit = lambda at, much, wide: np.exp(-(np.abs(px_ - at) / (wide + r * (4 + 5 * rough))) ** 2) * much
        gold, silver = lit(p["sun_x"], self.shine * (0.75 + 0.25 * p["dusk"]), 38), lit(p["moon_x"], self.pale, 30)
        level = np.clip((wave + 1.5 + (gold + silver) * 1.7) / 4.4, 0, 0.999)
        g = self.crest[(level * 10.99).astype(int)]
        foam = np.clip((wave - 1.75 + 0.9 * rough) * 1.6, 0, 1) * ease((rough - 0.25) / 0.5) * (r > 0)          # white on the high waves
        g = np.where(foam > 0.45, np.where(q % 3 < 1, N["^"], N["~"]), g)
        spark = lambda v: np.clip(v * 1.5 * np.clip(wave * 0.5 + 0.8, 0, 1), 0, 1)[..., None]
        tone = c * (0.80 + 0.5 * level[..., None]) + 14
        tone += (rgb("ffcf5a") * F(1 - 0.25 * p["dusk"]) + rgb("fe8019") * F(0.25 * p["dusk"]) - tone) * spark(gold)
        tone += (rgb("eef4f0") - tone) * spark(silver)
        tone += (CREAM * F(self.level) - tone) * foam[..., None] * F(0.85)
        ink, tone = self.ink8[g].transpose(0, 2, 1, 3).reshape(SEA, GH, -1).astype(np.uint16), np.repeat(bytes_(tone), GW, 1)
        cov, colour = self.sea_ink, self.sea_tone
        for i in range(SEA):
            cov[i] = glide(ink[i], off[i])
            colour[i] = tone[i, round(off[i] + 0.5):][:W]
        px = self.mirror(t)
        px.paste(Image.fromarray(colour.reshape(FULL, W, 3)), (0, 0), self.lifted(Image.fromarray(cov.reshape(FULL, W))))
        return px

    def swell(self, x, y):
        """How far the waves lift the signs, in points."""
        return self.rough ** 1.3 * (6.5 * np.sin(x * 0.021 + y * 0.045 - self.roll * 1.5) + 3.5 * np.sin(x * 0.043 - y * 0.07 - self.roll * 1.1 + 2))

    def mirror(self, t):
        """Everything above, once more, upside down. Calm water shows it clearly, waves pull it apart."""
        more = 32                                                         # beyond its edges, for the waves
        top = Image.fromarray(np.pad(self.canvas[PAD:PAD + SP, PAD:PAD + W], ((0, 0), (more, more), (0, 0)), "edge"))
        edge = np.append(np.arange(0, FULL, 4), FULL).astype(float)
        dx = (0.6 + edge * 0.040) * (0.45 + 2.1 * self.rough) * (np.sin(edge * 0.36 - self.roll * 1.9) + 0.7 * np.sin(edge * 0.155 + self.roll * 1.05))
        src = SP - 1 - edge * 1.30
        mesh = [((0, int(a), W, int(b)), (more + p, u, more + q, v, more + W + q, v, more + W + p, u)) for a, b, p, q, u, v in zip(edge, edge[1:], dx, dx[1:], src, src[1:])]
        m = top.transform((W, FULL), Image.MESH, mesh, Image.BILINEAR)
        if self.count % 4 == 1 or self.shade_key is None:
            self.shade_key = True
            deep = np.linspace(0.94, 0.62, FULL)[:, None] * (1 - 0.30 * self.rough)
            own = self.tone5[5] * F(0.42) * np.linspace(0.05, 0.42, FULL)[:, None]
            wide = lambda v: Image.fromarray(bytes_(np.broadcast_to(v[:, None], (FULL, W, 3))).copy())
            self.shade = wide(np.repeat(deep * 255, 3, 1)), wide(own)
        return ImageChops.add(ImageChops.multiply(m, self.shade[0]), self.shade[1])

    def lifted(self, ink):
        """Calm water has fewer lines."""
        k = 0.62 + 0.34 * self.rough
        ink = ink.point(lambda v: int(v * k))
        return Boat.lifted(self, ink) if self.rough > 0.02 else ink

    def sail(self, t, p, night):
        """The sailing boat, and its picture in the water. By night it has a light on top."""
        x, y = p["boat"], SP + 22.0
        lift = float(self.swell(np.array(x), np.array(20.0)))
        turn = 0.025 * math.sin(t * 0.8) + 0.06 * self.rough * math.sin(self.roll * 1.5 - x * 0.021)
        light = np.array([1, 1, 1], F) * F(p["day"]) + np.array([0.86, 0.66, 0.62], F) * F(p["dusk"]) + np.array([0.40, 0.48, 0.66], F) * F(night)
        px = self.ship * np.append(light, 1).astype(F)
        h, w = px.shape[:2]
        q = self.pose(px[::-1], w / 2, 3, x + 1.2 * math.sin(t * 1.7), y + 2 - lift, -turn)
        if q is not None:
            self.show(q, float(p["much"]) * (0.34 - 0.14 * self.rough))
        self.show(self.pose(px, w / 2, h - 3, x, y - lift, turn), float(p["much"]))
        if night > 0.1:
            for k, (dx, dy, a) in enumerate(((0, 0, 1.0), (-6, 1, 0.35), (6, 1, 0.35))):
                self.put(x + dx + turn * h, y - lift - h - 1 + dy, N["*"] if k == 0 else N["."], a * night * p["much"], rgb("ffd86a"))
