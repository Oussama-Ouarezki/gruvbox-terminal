"""Two places for the welcome card, made of the same signs as the lake (lakeview.py); lake.py takes turns with them.
Mountain: sheep in the snow, and now and then somebody else comes by.   Room: somebody writes code and drinks tea, and
the window shows the weather at the lake. The screen, the lamp and the window light the room.  frame(t, numbers, hour) gives one picture."""
import math, random, re, zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import tabby
from lakeview import COLS, CREAM, F, GH, GW, H, INK, N, PAD, SEA, SKY, SP, W, Lake, bytes_, cloth, flat, rgb, rounded, soft

SMOOTH = lambda q: q * q * (3 - 2 * q)
TURN = str.maketrans("/\\()<>[]{}`'", "\\/)(><][}{'`")


SALT = random.random()                               # other guests every time the program starts


def chance(*key):
    """The same number, 0 to 1, for the same key, as long as the program runs."""
    return random.Random(zlib.crc32(repr((SALT, *key)).encode())).random()


# ---------------------------------------------------------------- animals: signs, and below them the colour of each sign
def art(text):
    rows = text.strip("\n").split("\n")
    wide = max(len(r) for r in rows)
    return [r.ljust(wide) for r in rows]


WOOL, FACE, HORN = rgb("fbf1c7"), rgb("8f7f70"), rgb("d5c4a1")
PAINT = {"w": WOOL, "f": FACE, "h": HORN, "g": rgb("d5c4a1"), "b": rgb("c98a50"), "d": rgb("a5673f"), "o": rgb("fe8019"), "c": rgb("fbf1c7"),
         "k": rgb("8a6a50"), "n": rgb("b98a5a"), "e": rgb("282828"), "r": rgb("fb4934"), "y": rgb("fabd2f"), "s": rgb("bdae93")}
SHEEP = {
    "walk0": (art(r"""
    ,oOOOo.
 __(OoOoOoO)
(' )oOoOoOo)
 \_)OoOoOoO'
    |/  \|
"""), art(r"""
    wwwwwww
 ffwwwwwwwww
fefwwwwwwwww
 ffwwwwwwwww
    ff  ff
""")),
    "walk1": (art(r"""
    ,oOOOo.
 __(OoOoOoO)
(' )oOoOoOo)
 \_)OoOoOoO'
    \|  |/
"""), None),
    "stand": (art(r"""
    ,oOOOo.
 __(OoOoOoO)
(' )oOoOoOo)
 \_)OoOoOoO'
    ||  ||
"""), None),
    "graze0": (art(r"""

    ,oOOOOo.
   (OoOoOoOO)
 _(oOoOoOoO)
(')`||'`||'
"""), art(r"""

    wwwwwwww
   wwwwwwwwww
 fwwwwwwwwww
fefwffwwffw
""")),
    "graze1": (art(r"""

    ,oOOOOo.
   (OoOoOoOO)
  (oOoOoOoO)
(,)`||'`||'
"""), art(r"""

    wwwwwwww
   wwwwwwwwww
  wwwwwwwwww
fffwffwwffw
"""))}
FOX = {"walk0": (art(r"""
 ^,^
<'  \_____ ,~~~.
 `-,;;;;;;)~~~~'
    |\   /|
"""), art(r"""
 ooo
oeooooooooooooocc
 ccooooooooooooc
    dd   dd
""")), "walk1": (art(r"""
 ^,^
<'  \_____ ,~~~.
 `-,;;;;;;)~~~~'
    /|   |\
"""), None), "stand": (art(r"""
 ^,^
<'  \_____ ,~~~.
 `-,;;;;;;)~~~~'
    ||   ||
"""), None)}
HARE = {"walk0": (art(r"""
 \\
(' \__
 "-;;;)o
  /  \_
"""), art(r"""
 gg
gegggg
 gggggcc
  g  gg
""")), "walk1": (art(r"""
  __
(' \\_
 "-;;;)o
 _/ _/
"""), art(r"""
  gg
gegggg
 gggggcc
 gg gg
"""))}
HARE["stand"] = HARE["walk0"]
STAG = {"walk0": (art(r"""
\_|/ \|_/
  \\_//
 <' _)
  "\ \_______
    \;;;::;; \^
    |;:/~~\;:|
    |/     \|
    |       |
"""), art(r"""
hhhh hhhh
  hhhhh
 nennn
  cnnnnnnnnnn
    nnnnnnnnncc
    nnnnnnnnnn
    dd     dd
    d       d
""")), "walk1": (art(r"""
\_|/ \|_/
  \\_//
 <' _)
  "\ \_______
    \;;;::;; \^
    |;:/~~\;:|
    \|     |/
     |     |
"""), art(r"""
hhhh hhhh
  hhhhh
 nennn
  cnnnnnnnnnn
    nnnnnnnnncc
    nnnnnnnnnn
    dd     dd
     d     d
"""))}
STAG["stand"] = STAG["walk0"]
BEAR = {"walk0": (art(r"""
      _.-------.
 n__n'%&%%&%&%%&\
(' %%%&%&%%&%%&%%)
`o_%&%%&%&%&%%&%%|
   |%&|~~~~|%&%|
   |_/      \_|
"""), art(r"""
      kkkkkkkkkk
 kkkkkkkkkkkkkkkk
kekkkkkkkkkkkkkkkk
kkkkkkkkkkkkkkkkkk
   kkkkkkkkkkkkk
   kkk      kkk
""")), "walk1": (art(r"""
      _.-------.
 n__n'%&%%&%&%%&\
(' %%%&%&%%&%%&%%)
`o_%&%%&%&%&%%&%%|
   |%&|~~~~|%&%|
    \_|    |_/
"""), None)}
BEAR["stand"] = BEAR["walk0"]
PENGUIN = {"walk0": (art(r"""
 ,-.
<' )\
(  )|\
 "-"
"""), art(r"""
 sss
yesss
ccccss
 yyy
""")), "walk1": (art(r"""
  ,-.
 <' )\
/(  )|
  "-"
"""), art(r"""
  sss
 yesss
sccccs
  yyy
"""))}
PENGUIN["stand"] = PENGUIN["walk0"]
EYES = {id(SHEEP): "f", id(FOX): "o", id(HARE): "g", id(STAG): "n", id(BEAR): "k", id(PENGUIN): "c"}               # the colour around the eye
HERD = [  # who, colour of the coat, home, foot, how fast
    (SHEEP, None, 0.60, 280, 9), (SHEEP, None, 0.86, 306, 9), (SHEEP, None, 0.20, 348, 9)]
GUESTS = [(FOX, 44, 318), (HARE, 62, 344), (STAG, 34, 290), (BEAR, 24, 330), (FOX, 40, 284), (HARE, 58, 300), (PENGUIN, 15, 326), (STAG, 30, 346)]


class Mountain(Lake):
    """High up, always in the snow. The sky is the one of the lake."""
    every = 8

    def land(self):
        super().land()                                       # rainbow and northern lights
        r = np.random.default_rng(12)
        fx = (np.arange(COLS * 3) + 0.5) / 3 * GW / W
        ridge, jag = cloth(1, 1024, 1.1, 31)[0], cloth(1, 1024, 0.7, 34)[0] - 0.5
        ridge, jag = np.interp(fx * 360, np.arange(1024), ridge), np.interp(fx * 360, np.arange(1024), jag)
        peak = lambda c, wide, tall, sharp=1.15: tall * np.maximum(0, 1 - np.abs(fx - c) / wide) ** sharp
        back = np.maximum.reduce([peak(0.08, 0.20, 118), peak(0.40, 0.22, 150), peak(0.93, 0.24, 150), peak(0.24, 0.12, 100)]) + 46 * (ridge - 0.45) + 14 * jag
        front = np.maximum.reduce([peak(0.665, 0.30, 205, 1.35), peak(0.56, 0.13, 92), peak(0.80, 0.16, 104), peak(0.02, 0.17, 70)]) + 40 * (np.roll(ridge, 50) - 0.45) + 24 * jag
        slope = 24 + 13 * np.sin(fx * 4.1 + 0.6) + 5 * np.sin(fx * 11)
        yy, middle = SP - (np.arange(SKY * 5) + 0.5) * GH / 5, SP - (np.arange(SKY)[:, None] + 0.5) * GH
        grid, tone, haze, solid = np.zeros((SKY, COLS), int), np.zeros((SKY, COLS, 3), F), np.zeros((SKY, COLS), F), np.zeros((SP, W), F)
        coarse, slow = r.random((SKY, COLS)), cloth(SKY * 8, 420, 1.2, 19)[4::8, :COLS]
        pick = lambda text: np.array([N[c] for c in text])
        for edge, far, rocky in ((back, 0.42, 0.52), (front, 0.06, 0.62), (slope, 0.0, 0.0)):
            e = edge.reshape(COLS, 3).mean(1)
            line = np.clip(1.25 - np.abs(yy[:, None] - (edge - 2.5)[None]) / 2.6, 0, 1)
            out = self.match(line, "/\\_-'`,.^~\"")
            on = line.reshape(SKY, 5, COLS, 3).max((1, 3)) > 0.5
            inside = (middle < e[None] - 3) & ~on
            side = np.gradient(np.convolve(np.pad(e, 3, "edge"), np.ones(7) / 7, "valid"))[None] * 0.10 + (slow - 0.5) * 1.3
            bare = (slow + 0.5 * (coarse - 0.5) + 0.25 * (side < -0.1) < rocky) & (side < 0.35)            # rock looks out of the snow on the steep side
            g = np.where(bare, pick("//\\%;:/#\\|")[(coarse * 9.99).astype(int)], pick(" .  '    .* ,")[(coarse * 12.99).astype(int)])
            c = np.where(bare[..., None], rgb("7d6f80") + (rgb("b8a2a8") - rgb("7d6f80")) * np.clip(0.5 + side, 0, 1)[..., None],
                         (rgb("93a9b8") + (CREAM - rgb("93a9b8")) * np.clip(0.55 + side * 0.9, 0, 1)[..., None]))
            grid[inside], grid[on] = g[inside], out[on]
            if not rocky:                                    # the snow in front begins here
                c = np.broadcast_to(rgb("c8cfcb"), c.shape)
                grid[inside] = np.where(coarse > 0.86, N["."], N[" "])[inside]
            tone[inside], tone[on] = c.astype(F)[inside], CREAM
            haze[inside | on] = far
            solid = np.maximum(solid, np.clip(np.interp(np.arange(W) / W, fx, edge)[None] - (SP - np.arange(SP)[:, None] - 0.5) + 0.5, 0, 1))
        self.fir = np.zeros((SKY, COLS), bool)
        self.lit, self.roof = np.zeros((SKY, COLS), bool), (0, 0)
        ink = self.spread(grid)[:, :W]
        self.signs, self.tone, self.cold, self.haze = (ink, ink), tone, tone, haze[..., None]
        self.solid = Image.fromarray(bytes_(solid * 255))
        self.block = np.zeros((SKY, COLS, 1), F)
        self.lamp = np.zeros((SKY, COLS, 1), F)
        self.lamp_px = np.zeros((7 * GH, 40 * GW, 3), F)
        # the snow in front
        self.field_wave = cloth(SEA * 8, 420, 1.5, 41, 0.3)[4::8, :COLS]
        u = r.random((SEA, COLS))
        self.field_sign = pick("  .   '  ` .  ,  *  ~ .")[(u * 22.99).astype(int)]
        self.field_grass = (r.random((SEA, COLS)) > 0.975) & (np.arange(SEA)[:, None] > 0)
        self.field_sign[self.field_grass] = pick("\"vw\"")[r.integers(0, 4, self.field_grass.sum())]
        self.cast = {}
        self.firs = [(x * W, foot, *self.tree(tall, n)) for n, (x, foot, tall) in enumerate([(0.04, 296, 10), (0.965, 290, 9), (0.99, 392, 15), (0.0, 398, 15)])]

    def scenery(self, dull, tones, clear, snow, fog, bow):
        super().scenery(dull, tones, clear, 1.0, fog, bow)
        warm = 1 + (self.tones[4] / 235 - 1) * 0.30
        self.ground = soft(self.land_cells * 0.70 * (1 - 0.35 * self.haze) + 2, SKY)
        self.ground.paste(flat(self.land_cells * 1.18 + 6, SKY), (0, 0), self.cover)
        self.shine = dull((np.ones((1, 1, 3), F) * CREAM * self.level * warm).astype(F))[0, 0] / CREAM                      # the light on everything that stands here
        w = np.clip(self.field_wave * 1.25 - 0.12 + np.linspace(0.02, 0.10, SEA)[:, None], 0, 1)[..., None]
        c = rgb("8ea6b8") + (rgb("f4f1e4") - rgb("8ea6b8")) * w
        ink = np.where(self.field_grass[..., None], rgb("b8a03a"), c * 1.10)
        px = soft(c * self.shine * 0.70, SEA)
        px.paste(flat(ink * self.shine * 1.05, SEA), (0, 0), self.mask(self.field_sign, 0.85))
        self.field = px

    def tree(self, tall, seed):
        """A small fir under snow."""
        r = random.Random(seed)
        rows = []
        for k in range(tall):
            half = 0 if k == 0 else max(1, round(k * 0.22 + k % 3 * 0.8))
            rows.append(("^" if not half else "/" + "".join(r.choice("*'\"/\\ ") for _ in range(2 * half - 1)) + "\\").center(15))
        px, alpha = self.stamp(rows, [re.sub(r"\S", "x", s) if s.strip() == "^" else s[:s.index("/")] + "x" * (len(s.rstrip()) - s.index("/")) for s in rows], {"x": rgb("8fb09a")}, 0.34)
        return px * alpha, alpha

    def water(self, *_):
        return self.field

    def smoke(self, *_):
        pass

    def leaves(self, *_):
        pass

    def stamp(self, rows, tones, paint, much=0.42, under={}):
        """Signs with a soft body behind them. Gives the colour and how solid each point is."""
        g = np.array([[N[c] for c in r] for r in rows])
        full = np.array([[c != " " for c in r.ljust(len(rows[0]))] for r in tones])
        colour = np.array([[paint.get(c, INK) for c in r.ljust(len(rows[0]))] for r in tones], F)
        n, m = g.shape
        body = Image.fromarray(bytes_(np.pad(full, 1) * 255.0)).resize(((m + 2) * GW, (n + 2) * GH), Image.NEAREST).filter(ImageFilter.GaussianBlur(4.2))
        body = np.clip((np.asarray(body, F)[GH:-GH, GW:-GW] / 255 - 0.40) * 5, 0, 1)                     # round corners
        under = np.array([[paint.get(under.get(c, c), INK) for c in r.ljust(len(rows[0]))] for r in tones], F)
        colour, under, ink = *(np.repeat(np.repeat(v, GH, 0), GW, 1) for v in (colour, under)), self.spread(g)
        alpha = np.maximum(body * 0.96, ink)
        height = np.linspace(1.14, 0.78, n * GH, dtype=F)[:, None, None]                                # light from above
        return under * much * height * (1 - ink)[..., None] + colour * 1.12 * ink[..., None], alpha[..., None].astype(F)

    def animal(self, book, pose, left, coat=None):
        """One pose of an animal, ready to be put anywhere. Kept: it is drawn once."""
        key = id(book), pose, left, coat
        if key not in self.cast:
            rows, tones = book[pose]
            tones = tones or book["graze0" if pose == "graze1" else "walk0"][1]
            rows, tones = [r.ljust(len(rows[0])) for r in rows], [r.ljust(len(rows[0])) for r in tones]
            wide = max(len(r) for r in rows + tones)
            rows, tones = [r.ljust(wide) for r in rows], [r.ljust(wide) for r in tones]
            if not left:
                rows, tones = [r[::-1].translate(TURN) for r in rows], [r[::-1] for r in tones]
            paint = dict(PAINT)
            if coat:
                paint["w" if book is SHEEP else "b"] = rgb(coat)
                paint["d"] = rgb(coat) * 0.8
            px, a = self.stamp(rows, tones, paint, 0.66 if book is SHEEP else 0.56, {"e": EYES.get(id(book), "b")})
            self.cast[key] = np.pad(px * a, ((0, 0), (1, 2), (0, 0))), np.pad(a, ((0, 0), (1, 2), (0, 0)))
        return self.cast[key]

    def show(self, px, a, x, foot, light, shadow=True):
        """Puts it on the picture, x = its middle; also between two points, so it glides."""
        h, w = px.shape[:2]
        x -= w / 2
        o, f = math.floor(x), np.float32(x % 1)
        if f:
            px, a = px.copy(), a.copy()
            px[:, 1:], a[:, 1:] = px[:, 1:] * (1 - f) + px[:, :-1] * f, a[:, 1:] * (1 - f) + a[:, :-1] * f
        top = int(round(foot)) - h
        x0, x1, y0, y1 = max(0, o), min(W, o + w), max(0, top), min(H, top + h)
        if x1 <= x0 or y1 <= y0:
            return
        part = self.canvas[PAD + y0:PAD + y1, PAD + x0:PAD + x1]
        if shadow:
            yy, xx = np.mgrid[y0:y1, x0:x1]
            d = np.clip(1.2 - np.hypot((xx - o - w / 2) / (w * 0.42), (yy - foot + 3) / 6), 0, 1)[..., None] * 0.45
            old = part * (1 - d.astype(F))
        else:
            old = part.astype(F)
        px, a = (v[y0 - top:y1 - top, x0 - o:x1 - o] for v in (px, a))
        part[:] = np.clip(old * (1 - a) + px * light, 0, 255)

    def life(self, t, flash):
        light = np.clip(self.shine * (1.12 + flash), 0.16, 1.5).astype(F)
        todo = []
        for n, (book, coat, home, foot, fast) in enumerate(HERD):
            long = 15 + 7 * chance(n, "long")
            k, f = divmod(t / long + chance(n, "start"), 1)
            here, there = (home * W + 62 * (2 * chance(n, k + j, "x") - 1) for j in (0, 1))
            walk, way = abs(there - here) / fast, there < here
            s = f * long
            if s < walk:                                     # it walks: the legs go with the ground
                x, pose = here + (there - here) * s / walk, "walk%d" % (int(s * fast / 7) % 2)
            else:
                x, what = there, chance(n, k, "what")
                pose = "stand" if what < 0.3 or s - walk < 0.8 or f > 0.95 else "graze%d" % (int((s - walk) * 1.6) % 2)
            todo.append((foot, x, book, pose, way, coat, 0.0))
        k, f = divmod(t / 36 + 0.55, 1)                      # somebody comes by
        if chance(k, "guest") < 0.85:
            book, fast, foot = GUESTS[int(chance(k, "who") * len(GUESTS))]
            way, s = chance(k, "way") < 0.5, f * 36
            stop, rest = 0.25 + 0.5 * chance(k, "stop"), 2.5 + 2 * chance(k, "rest")
            whole = (W + 180) / fast
            q = min(s, stop * whole) + max(0, s - stop * whole - rest)
            still = stop * whole <= s < stop * whole + rest
            x = -90 + q * fast
            up = 0.0
            if book is HARE and not still:
                up = abs(math.sin(q * 6.5)) * 9
            pose = "stand" if still else "walk%d" % (int(q * (2.1 if book is HARE else fast / 9)) % 2)
            todo.append((foot, W - x if way else x, book, pose, way, None, up))
        todo += [(foot, x, px, a, 0, 0, 0) for x, foot, px, a in self.firs]
        for foot, x, book, pose, way, coat, up in sorted(todo, key=lambda v: v[0]):
            if isinstance(book, np.ndarray):
                self.show(book, pose, x, foot, light, False)
                continue
            self.show(*self.animal(book, pose, way, coat), x, foot - up, light)

    def frame(self, t, p, hour):
        cover, grey, dark, rain, snow, fog, bolt, wind, bow, north, fall, fly, birds = (float(v) for v in p)
        snow = min(1.2, max(snow, rain * 0.9))              # up here rain is snow, and a storm is a storm of snow
        return super().frame(t, (cover, grey, dark * 0.6, 0.0, snow, fog * 0.8, 0.0, wind, bow, north, max(fall, fly), 0.0, birds), hour)


# ---------------------------------------------------------------- the room
CODE = """def forecast(sky):
    wind = sky.wind * 0.8
    if wind > 12:
        return "storm"
    return "clear"

class Fox(Animal):
    \"\"\"Climbs everything.\"\"\"
    def jump(self, ledge):
        self.x, self.y = ledge
        return self.happy

for sheep in herd:
    if sheep.awake:
        count += 1    # zzz

async def brew(tea, minutes=4):
    kettle = await boil(1.5)
    while minutes > 0:
        await sleep(60)
        minutes -= 1
    return Mug(tea, hot=True)

SELECT name, height
  FROM mountains
 WHERE snow > 30
 ORDER BY height DESC;

const lake = new Lake(660, 375);
lake.on("rain", (drop) => {
  rings.push(drop.x);
  draw(rings, { glow: true });
});

fn main() {
    let sky = Sky::new(42);
    for row in sky.rows() {
        println!("{}", row);
    }
}

try:
    ship(build(tests=True))
except Bug as bug:
    fix(bug)          # again
    retry()

snow = [Flake(i) for i in range(210)]
moon = max(sky, key=lambda s: s.light)
print(f"{len(snow)} flakes, one moon")

git commit -m "feed the sheep"
""".rstrip("\n").split("\n")
WORDS = re.compile(r"(?P<note>#.*|//.*)|(?P<text>\"\"\".*?\"\"\"|\".*?\")|(?P<key>\b(?:def|class|return|if|for|in|while|async|await|import|from|SELECT|FROM|WHERE|ORDER|BY|DESC|const|new|fn|let|try|except|as|lambda|not|git)\b)"
                   r"|(?P<num>\b\d[\d.]*\b|\bTrue\b|\btrue\b)|(?P<call>\b\w+(?=[(!]))|(?P<sign>[-+*/=<>!:{}()\[\],.;|&]+)")
TONES = {"note": "928374", "text": "b8bb26", "key": "fb4934", "num": "d3869b", "call": "8ec07c", "sign": "fe8019"}
WIDE, TALL = 36, 11                                  # signs on the screen
WX, WY, WW, WH = 34, 30, 266, 184                    # the window
VX, VY = 232, 54                                      # the part of the lake you see in it
SX, SY = 360, 104                                    # the screen
DESK = 287
TOP, EDGE = 26, 7                                    # how deep the desk is, and its front edge
SIPS, LOOKS = 40, 5                                  # poses between keys and mouth, and between screen and window
MUG = DESK - 78 - 4                                   # where the mug stands
RX, RY = 296, 78                                     # from here to the right and down somebody sits


def tinted(line):
    out = [rgb("ebdbb2")] * len(line)
    for m in WORDS.finditer(line):
        out[m.start():m.end()] = [rgb(TONES[m.lastgroup])] * (m.end() - m.start())
    return out


class Room:
    """Somebody at a desk, seen from behind. outside = the Lake whose weather is in the window."""

    def __init__(self, outside=None):
        self.out = outside or Lake()
        self.out.every = 12                                  # a small window: nobody sees the steps
        self.r = np.random.default_rng(3)
        self.key = self.text_key = None
        self.code = [(line, tinted(line)) for line in CODE]
        self.typed, self.last, self.kept, self.count = 0.0, None, {}, 0
        self.glow = self.lit = self.near = None
        self.starts = np.cumsum([0] + [len(x) + 3 for x in CODE])          # when each line begins, in typed signs
        self.cat = tabby.Cat(self, 126 - 90, DESK + 18 - 220)
        self.room()

    # ------------------------------------------------------------ what stands still
    def cells(self, text, x, y, tone, back=None, much=0.30):
        """Writes signs into the room; x and y in points."""
        for i, line in enumerate(text):
            for j, c in enumerate(line):
                px, py = int(x + j * GW), int(y + i * GH)
                if c == " " or not (0 <= px <= W - GW and 0 <= py <= H - GH):
                    continue
                ink = self.out.ink[N[c]][..., None]
                col = tone[i][j] if isinstance(tone, list) else tone
                part = self.base[py:py + GH, px:px + GW]
                if back is not None:
                    part[:] = back
                part[:] = part * (1 - ink) + col * ink

    def fill(self, x0, y0, x1, y1, tone, signs="", ink=0.3, seed=0):
        """A surface: a dark tone with signs of the same colour in it."""
        self.base[y0:y1, x0:x1] = tone
        if signs:
            r = random.Random(seed)
            lines = ["".join(r.choice(signs) for _ in range((x1 - x0) // GW)) for _ in range(max(1, (y1 - y0) // GH))]
            self.cells(lines, x0, y0, tone + (CREAM - tone) * ink)

    def shape(self, points, tone):
        im = Image.new("L", (W * 2, H * 2))
        ImageDraw.Draw(im).polygon([(x * 2, y * 2) for x, y in points], fill=255)
        a = np.asarray(im.resize((W, H), Image.BOX), F)[..., None] / 255
        self.base[:] = self.base * (1 - a) + tone * a

    def room(self):
        self.base = np.zeros((H, W, 3), F)
        wall, wood = rgb("5d4a42"), rgb("7a5236")
        self.fill(0, 0, W, DESK, wall)
        for i in range(DESK // GH):                          # wallpaper
            self.cells(["".join(". "[(j + i * 2) % 6 != 0] if i % 2 == 0 else " " for j in range(COLS - 1))], 0, i * GH, wall * 1.28)
        # shelf with books above the screen
        r, x = random.Random(8), 372
        while x < 596:
            c, w = rgb(r.choice(["cc241d", "98971a", "d79921", "458588", "b16286", "689d6a", "d65d0e", "a89984"])), r.choice([1, 2, 2, 3])
            tall = r.choice([2, 3, 3])
            if r.random() < 0.86:
                self.fill(x, 72 - tall * GH + 4, x + w * GW - 1, 76, c * 0.62)
                self.cells([r.choice("=-:.~"), "|", "|"][:tall] if w == 1 else [r.choice(["==", "--", "::", "~~"])] + ["||"] * (tall - 1), x + (w - min(w, 2)) * 3, 72 - tall * GH + 4, c * 1.25)
            x += w * GW
        self.fill(360, 76, 612, 82, wood * 1.25)
        # frame of the window and curtains
        f = rgb("a87a4c")
        self.fill(WX - 9, WY - 9, WX + WW + 9, WY + WH + 9, f)
        self.cells(["=" * (WW // GW + 2)], WX - 7, WY - 11, f * 1.35)
        self.fill(WX - 18, WY + WH + 7, WX + WW + 18, WY + WH + 17, f * 1.15)
        self.cells(["_" * (WW // GW + 4)], WX - 14, WY + WH + 4, f * 1.5)
        self.fill(WX + WW // 2 - 3, WY, WX + WW // 2 + 3, WY + WH, f)
        self.fill(WX, WY + int(WH * 0.44), WX + WW, WY + int(WH * 0.44) + 5, f)
        for side in (0, 1):
            for i in range(17):
                wide = 5 if i < 11 else 5 - (i - 10) // 3
                x = WX - 30 if side == 0 else WX + WW + 30 - wide * GW
                row = "".join("|)|(|"[(j + i // 5) % 5] for j in range(wide))
                y = WY - 14 + i * GH
                if y + GH <= DESK - 20:
                    self.fill(x, y, x + wide * GW, y + GH, rgb("9d3b30") * 0.72)
                    self.cells([row if side == 0 else row[::-1].translate(TURN)], x, y, rgb("cc5a48"))
        self.cells(["o" + "=" * 45 + "o"], WX - 32, WY - 25, rgb("d5a35c"))
        self.desk(wood)
        # plant on the sill
        before = self.base.copy()
        self.shape([(203, 200), (211, 178), (222, 170), (234, 178), (242, 200)], rgb("8ec07c") * 0.34)
        self.cells([" \\\\|/ ", "\\\\\\|//", " \\\\|/ "], 202, 166, rgb("8ec07c"))
        self.shape([(207, 203), (239, 203), (234, 230), (212, 230)], rgb("d65d0e") * 0.62)
        self.cells(["====", "\\__/"], 209, 204, rgb("fe8019"))
        self.plant = np.abs(self.base - before).max(2)[WY:WY + WH, WX:WX + WW, None] > 1
        # screen
        self.fill(SX - 9, SY - 8, SX + WIDE * GW + 9, SY + TALL * GH + 11, rgb("45403d"))
        self.cells(["." + "-" * (WIDE + 0) + "."], SX - 7, SY - 14, rgb("a89984"))
        self.fill(SX + 108, SY + TALL * GH + 11, SX + 144, DESK - 5, rgb("45403d") * 0.9)
        self.fill(SX + 76, DESK - 6, SX + 176, DESK + 2, rgb("504945"))
        self.fill(SX, SY, SX + WIDE * GW, SY + TALL * GH, rgb("000000"))
        self.things()
        # where the light of window, lamp and screen falls
        y, x = np.mgrid[0:H, 0:W].astype(F)
        gap = lambda x0, y0, x1, y1: np.hypot(np.maximum(0, np.maximum(x0 - x, x - x1)), np.maximum(0, np.maximum(y0 - y, y - y1)))
        self.by_window = (0.16 + 0.75 * np.exp(-gap(WX, WY, WX + WW, WY + WH) / 170))[..., None].astype(F)
        self.by_lamp = (1.15 * np.exp(-gap(312, DESK - 40, 354, DESK - 4) / 78) + 0.10)[..., None].astype(F)
        self.by_lamp += (F(1.5) - self.by_lamp) * self.shade
        self.by_screen = (0.92 * np.exp(-gap(SX, SY, SX + WIDE * GW, SY + TALL * GH) / 62))[..., None].astype(F)
        self.by_screen[DESK + 14:] *= np.exp(-(y[DESK + 14:] - DESK - 14) / 40)[..., None]
        self.beam = self.base * self.by_screen / 255
        self.bolt = self.base * self.by_window * F(0.9)
        self.view_mask = self.panes()
        self.bulbs = [(12 + i * 26.5, 5 + 9 * math.sin((i % 6) / 6 * math.pi) ** 1.0, rgb(("fb4934", "fabd2f", "8ec07c", "83a598", "d3869b", "fe8019")[i % 6])) for i in range(25)]

    # ------------------------------------------------------------ the desk and what is on it
    def bit(self, tone, draw, much=1.0, light=None):
        """A small thing: draw(pen, p, k) paints it, p = points of the room, k = how large one point is. light = (left, right) or (top, bottom, 0): brighter on one side."""
        big = Image.new("L", (W * 3, (H - 200) * 3))
        draw(ImageDraw.Draw(big), lambda *q: [(x * 3, (y - 200) * 3) for x, y in q], 3)
        box = big.getbbox()
        if not box:
            return None
        x0, y0, x1, y1 = box[0] // 3, box[1] // 3, -(-box[2] // 3), -(-box[3] // 3)
        a = np.asarray(big.crop((x0 * 3, y0 * 3, x1 * 3, y1 * 3)).resize((x1 - x0, y1 - y0), Image.BOX), F)[..., None] / 255 * F(much)
        if light:
            tone = tone * (np.linspace(*light[:2], y1 - y0, dtype=F)[:, None, None] if len(light) == 3 else np.linspace(*light, x1 - x0, dtype=F)[None, :, None])
        part = self.base[y0 + 200:y1 + 200, x0:x1]
        part[:] = part * (1 - a) + tone * a
        return a

    def shadow(self, x0, x1, y, tall=4, much=0.55):
        """What stands on the desk makes it dark below."""
        yy, xx = np.mgrid[DESK:DESK + TOP, 0:W].astype(F)
        d = np.hypot(np.maximum(0, np.maximum(x0 - xx, xx - x1)) / 9, (yy - y) / tall)
        self.base[DESK:DESK + TOP] *= 1 - F(much) * np.exp(-d * d)[..., None]

    def desk(self, wood):
        r = np.random.default_rng(12)
        def grain(h, w, seed, long=46):
            """Wood: long thin lines that run a little up and down."""
            q = np.random.default_rng(seed)
            y, x = np.mgrid[0:h, 0:w].astype(F)
            wave = sum(q.uniform(0.5, 1.6) * np.sin(x / (long * q.uniform(0.6, 2.4)) + q.uniform(0, 6)) for _ in range(4))
            line = q.random(400)
            v = (y + wave) * 1.3 + 60
            n = np.floor(v).astype(int)
            return ((line[n % 400] * (1 - (v - n)) + line[(n + 1) % 400] * (v - n)) - 0.5).astype(F)[..., None]
        top = DESK + TOP
        self.base[DESK:top] = wood * 1.22 * np.linspace(0.86, 1.10, TOP, dtype=F)[:, None, None] * (1 + 0.34 * grain(TOP, W, 1, 60))
        for y in (DESK + 7, DESK + 16):                      # three boards
            self.base[y] *= 0.62
            self.base[y + 1] *= 1.10
        self.cells(["".join(r.choice(list("   -  _ ~    ")) for _ in range(COLS - 1)) for _ in range(2)], 0, DESK, wood * 1.62)
        self.base[top:top + EDGE] = wood * 1.5 * np.linspace(1.18, 0.62, EDGE, dtype=F)[:, None, None] * (1 + 0.16 * grain(EDGE, W, 2, 90))
        self.base[top] = wood * 2.1
        # below: drawers
        low = top + EDGE
        self.base[low:] = wood * 0.44 * (1 + 0.4 * grain(H - low, W, 3, 80))
        for i, (x, w) in enumerate(((14, 138), (160, 138), (552, 100))):
            y0, y1 = low + 8, H - 5
            self.base[y0 - 2:y1 + 2, x - 2:x + w + 2] *= 0.42                                    # the gap around it
            front = wood * 0.84 * np.linspace(1.10, 0.86, y1 - y0, dtype=F)[:, None, None] * (1 + 0.5 * grain(y1 - y0, w, 20 + i, 34))
            self.base[y0:y1, x:x + w] = front
            self.base[y0, x:x + w] = self.base[y0:y1, x] = wood * 1.35
            self.base[y1 - 1, x:x + w] = self.base[y0:y1, x + w - 1] = wood * 0.36
            panel = (y0 + 6, y1 - 6, x + 7, x + w - 7)
            self.base[panel[0], panel[2]:panel[3]] = self.base[panel[0]:panel[1], panel[2]] = wood * 0.40
            self.base[panel[1], panel[2]:panel[3]] = self.base[panel[0]:panel[1], panel[3]] = wood * 1.15
            self.cells([".".ljust(w // GW - 5, "-") + ".", "", "'".ljust(w // GW - 5, "-") + "'"], x + 12, y0 + 4, wood * 1.05)
            m, h = x + w / 2, (y0 + y1) / 2
            brass = rgb("d79921")
            self.bit(wood * 0.25, lambda d, p, k: d.arc([*p((m - 15, h - 8))[0], *p((m + 15, h + 11))[0]], 15, 165, fill=255, width=4 * k), 0.8)
            self.bit(brass, lambda d, p, k: d.arc([*p((m - 15, h - 10))[0], *p((m + 15, h + 9))[0]], 10, 170, fill=255, width=3 * k), 1, (1.25, 0.75))
            for q in (-14, 14):
                self.bit(brass * 1.15, lambda d, p, k: d.ellipse([*p((m + q - 3.4, h - 3.4))[0], *p((m + q + 3.4, h + 3.4))[0]], fill=255))
                self.bit(CREAM, lambda d, p, k: d.ellipse([*p((m + q - 1.8, h - 2.2))[0], *p((m + q - 0.2, h - 0.6))[0]], fill=255), 0.8)
        # under the edge it is dark
        self.base[low:low + 16] *= np.linspace(0.42, 1, 16, dtype=F)[:, None, None]

    def things(self):
        bit, sh = self.bit, self.shadow
        poly = lambda *q: lambda d, p, k: d.polygon(p(*q), fill=255)
        ell = lambda x, y, a, b: lambda d, p, k: d.ellipse([*p((x - a, y - b))[0], *p((x + a, y + b))[0]], fill=255)
        box = lambda x0, y0, x1, y1, r=0: lambda d, p, k: rounded(d, [*p((x0, y0))[0], *p((x1, y1))[0]], r * k)
        line = lambda *q, w=1.0: lambda d, p, k: d.line(p(*q), fill=255, width=max(1, round(w * k)), joint="curve")
        # books, not quite straight
        sh(22, 116, DESK + 16)
        y = DESK + 17
        for c, x0, x1, tall, name in (("458588", 18, 118, 14, "SQL"), ("b16286", 25, 112, 12, "LINUX"), ("d79921", 21, 104, 13, "PYTHON")):
            c = rgb(c)
            bit(c * 0.78, box(x0, y - tall, x1, y, 2), 1, (1.12, 0.62, 0))                         # the cover
            bit(rgb("ebdbb2") * 0.82, box(x1 - 9, y - tall + 2.5, x1 + 0.5, y - 2.5), 1, (1.05, 0.7, 0))    # the pages
            for i in range(3):
                bit(rgb("7c6f64"), line((x1 - 8, y - tall + 4.5 + i * (tall - 7) / 2.6), (x1, y - tall + 4.5 + i * (tall - 7) / 2.6), w=0.7), 0.7)
            bit(c * 1.35, line((x0 + 2, y - tall + 1), (x1 - 10, y - tall + 1), w=1), 0.8)
            for q in (x0 + 8, x0 + 11, x1 - 17, x1 - 14):
                bit(rgb("fbf1c7") * 0.8, line((q, y - tall + 1), (q, y - 1), w=1), 0.7)
            self.cells([name], x0 + 19, y - tall / 2 - GH / 2, rgb("fbf1c7") * 0.92)
            y -= tall
        # a rubber duck: tell it your problem
        dx, dy, yellow = 58, y, rgb("fabd2f")
        bit(rgb("3c2a1a"), ell(dx + 1, dy, 14, 2), 0.5)
        bit(yellow, poly((dx - 14, dy - 11), (dx - 9, dy - 9), (dx + 2, dy - 9), (dx + 12, dy - 11), (dx + 14, dy - 5), (dx + 9, dy), (dx - 8, dy), (dx - 13, dy - 4)), 1, (1.12, 0.68, 0))
        bit(yellow * 1.02, ell(dx + 6, dy - 15, 7.6, 7.2), 1, (0.88, 1.12))
        bit(yellow * 0.66, line((dx - 6, dy - 7), (dx - 2, dy - 3), (dx + 4, dy - 5), w=1.4), 0.9)
        bit(rgb("fe8019"), poly((dx + 12, dy - 17), (dx + 19, dy - 15), (dx + 12, dy - 12)))
        bit(rgb("1d2021"), ell(dx + 8.5, dy - 17, 1.5, 1.8))
        bit(CREAM, ell(dx + 8.1, dy - 17.7, 0.6, 0.6))
        # the cat lies here
        sh(150, 258, DESK + 18, 4, 0.6)
        # a jar with pens
        jx, jy = 291, DESK + 9
        sh(jx - 9, jx + 9, jy, 3)
        for x0, x1, high, c in ((-6, -11, 40, "fb4934"), (-2, -3, 46, "fabd2f"), (3, 6, 42, "83a598"), (6, 13, 36, "b8bb26")):
            bit(rgb(c), line((jx + x0, jy - 14), (jx + x1, jy - high), w=3.2), 1, (1.1, 0.7))
            bit(rgb("ebdbb2"), line((jx + x1 + (x0 - x1) * 0.10, jy - high + 3), (jx + x1, jy - high), w=2.2))
        bit(rgb("689d6a") * 0.95, box(jx - 10, jy - 25, jx + 10, jy, 3), 1, (0.72, 1.2))
        bit(rgb("8ec07c") * 1.1, box(jx - 10, jy - 25, jx + 10, jy - 22.5, 1))
        self.cells(["{}"], jx - GW, jy - 19, rgb("fbf1c7"))
        # the lamp
        lx, ly = 334, DESK + 8
        sh(lx - 16, lx + 16, ly, 3, 0.5)
        brass = rgb("d79921")
        bit(brass * 0.95, ell(lx, ly - 1, 18, 4.2), 1, (0.75, 1.15))
        bit(brass * 1.15, ell(lx, ly - 4, 11, 3.2), 1, (0.75, 1.2))
        bit(brass, box(lx - 2, ly - 48, lx + 2, ly - 4), 1, (0.8, 1.3))
        for q, a in ((10, 4), (17, 5.5), (24, 4)):
            bit(brass * 1.1, ell(lx, ly - q, a, 3), 1, (0.75, 1.3))
        bit(brass * 1.2, ell(lx, DESK - 72, 2.6, 3))
        top, low = DESK - 69, DESK - 34
        side = lambda s: [(lx + s * (13 + 15 * q ** 1.5), top + (low - top) * q) for q in (0, .2, .4, .6, .8, 1)]
        whole = side(-1) + side(1)[::-1]
        before = self.base.copy()
        self.base[top - 2:low + 4, lx - 34:lx + 34] = 0
        bit(np.full(3, 255, F), poly(*whole))
        bit(np.full(3, 255, F), ell(lx, low, 28, 3))
        self.shade = self.base[..., :1] / 255 * 0
        self.shade[top - 2:low + 4, lx - 34:lx + 34] = self.base[top - 2:low + 4, lx - 34:lx + 34, :1] / 255
        self.base[:] = before
        bit(rgb("fabd2f") * 0.60, poly(*whole), 1, (0.80, 1.10, 0))
        for q in (-0.66, -0.33, 0, 0.33, 0.66):                                                   # folds of the cloth
            bit(rgb("d65d0e"), line(*[(lx + q * (x - lx), y) for x, y in side(1)], w=1), 0.45)
        bit(rgb("fff0b8") * 0.70, ell(lx, low, 28, 3))                                            # the light inside
        bit(rgb("d65d0e") * 0.8, line(*side(-1)[:1], *side(1)[:1], w=2))
        bit(rgb("d65d0e") * 0.7, lambda d, p, k: d.arc([*p((lx - 28, low - 3))[0], *p((lx + 28, low + 3))[0]], 180, 360, fill=255, width=2 * k))
        bit(brass * 1.2, line((lx + 9, low + 2), (lx + 9, low + 14), w=0.8), 0.9)
        bit(brass * 1.3, ell(lx + 9, low + 15, 1.7, 2))
        # an open notebook with a pen
        nx, ny = 340, DESK + 21
        sh(nx - 38, nx + 36, ny + 1, 3, 0.5)
        paper = rgb("ebdbb2")
        bit(rgb("9d3b30"), poly((nx - 41, ny + 2), (nx - 33, ny - 11), (nx + 33, ny - 11), (nx + 41, ny + 2)))
        bit(paper * 0.92, poly((nx - 38, ny), (nx - 31, ny - 11), (nx - 1, ny - 10), (nx, ny + 1)), 1, (1.05, 0.86))
        bit(paper, poly((nx + 38, ny), (nx + 31, ny - 11), (nx + 1, ny - 10), (nx, ny + 1)), 1, (0.84, 1.02))
        for i in range(4):
            v = ny - 8.6 + i * 2.5
            bit(rgb("665c54"), line((nx - 29 - i * 1.6, v), (nx - 8 - 5 * (i % 2), v + 0.5), w=0.8), 0.75)
        bit(rgb("458588"), line((nx + 6, ny - 3), (nx + 12, ny - 8), (nx + 16, ny - 5), (nx + 21, ny - 9), (nx + 29, ny - 2.5), w=1), 0.9)      # the mountain at the lake
        bit(rgb("d65d0e"), ell(nx + 27, ny - 8, 1.6, 1.2))
        bit(rgb("cc241d"), line((nx - 9, ny + 1.5), (nx + 13, ny - 1.5), w=2.2))
        bit(rgb("ebdbb2"), line((nx + 11, ny - 1.2), (nx + 14, ny - 1.7), w=1.6))
        # a mat for the tea, and biscuits
        mx, my = RX + 330, DESK + 14
        bit(rgb("7c4a2c"), ell(mx, my + 1, 21, 5.6), 1, (0.9, 1.1))
        bit(rgb("b5764a"), lambda d, p, k: d.arc([*p((mx - 19, my - 4))[0], *p((mx + 19, my + 5.4))[0]], 0, 360, fill=255, width=k), 0.8)
        px, py = 583, DESK + 15
        sh(px - 16, px + 16, py + 3, 3, 0.45)
        bit(rgb("83a598") * 0.75, ell(px, py + 1, 22, 5.4), 1, (0.95, 1.1))
        bit(rgb("ebdbb2") * 0.9, ell(px, py - 0.6, 20, 4.4))
        for x, y in ((-8, -3), (7, -3), (-1, -7)):
            bit(rgb("8a5426"), ell(px + x, py + y + 1.3, 8.6, 4))
            bit(rgb("d79a4e"), ell(px + x, py + y, 8.6, 3.8), 1, (1.0, 1.12))
            for i, j in ((-4, -0.6), (0.5, 1.2), (3.6, -1), (-0.8, -1.9)):
                bit(rgb("3c2415"), ell(px + x + i, py + y + j, 1.2, 0.8))

    def panes(self):
        """How much of the view each point lets through: bars, the plant, and a shine on the glass."""
        y, x = np.mgrid[0:WH, 0:WW]
        d = (x + y * 0.7) % 260
        m = 1 + (((d > 40) & (d < 62)) | ((d > 72) & (d < 80)))[..., None] * F(0.13)
        self.solid = self.plant.copy()
        self.solid[:, WW // 2 - 3:WW // 2 + 3] = self.solid[int(WH * 0.44):int(WH * 0.44) + 5] = True
        self.solid[:, :5] = self.solid[:, -5:] = True                      # the curtains hang in front
        return (m * ~self.solid).astype(F)

    # ------------------------------------------------------------ who sits there
    def limb(self, layer, shape, tone, signs, seed=0, much=0.36, box=(0, 0, 38, 23)):
        """A part of the body: a soft shape, signs in it, and an outline of signs that follow it."""
        lay, alpha = layer
        c0, r0, c1, r1 = box
        w, h = (c1 - c0) * GW, (r1 - r0) * GH
        im = Image.new("L", (w * 2, h * 2))
        shape(ImageDraw.Draw(im), lambda *p: [((px - c0 * GW) * 2, (py - r0 * GH) * 2) for px, py in p])
        a = np.asarray(im.resize((w, h), Image.BOX), F) / 255
        fine = np.asarray(im.resize(((c1 - c0) * 3, (r1 - r0) * 5), Image.BOX), F) / 255
        p = np.pad(fine, 1, "edge")
        rim = np.clip(fine * 1.2 - np.minimum.reduce([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]), 0, 1)
        on = rim.reshape(r1 - r0, 5, c1 - c0, 3).max((1, 3)) > 0.45
        out = self.out.match(rim, "/\\_-'`,.|()")
        full = fine.reshape(r1 - r0, 5, c1 - c0, 3).mean((1, 3)) > 0.85
        noise = np.random.default_rng(seed).random((60, 60))[r0:r1, c0:c1]
        g = np.where(on, out, np.where(full, np.array([N[c] for c in signs])[(noise * (len(signs) - 0.01)).astype(int)], N[" "]))
        ink = self.out.ink[g].transpose(0, 2, 1, 3).reshape(h, w) * a
        px = tone * (much + (np.where(np.repeat(np.repeat(on, GH, 0), GW, 1), 1.25, 0.85) - much) * ink)[..., None]
        y0, x0 = r0 * GH, c0 * GW
        part, over, a = lay[y0:y0 + h, x0:x0 + w], alpha[y0:y0 + h, x0:x0 + w], a[..., None]
        part[:] = part * (1 - a) + px * a
        over[:] = over + (1 - over) * a

    def person(self, type_, nod, sip, look):
        """sip: 0 = hands on the keys, 1 = the mug at the mouth. look: 1 = towards the window. All in points from the corner (RX, RY)."""
        layer = np.zeros((23 * GH, W - RX, 3), F), np.zeros((23 * GH, W - RX, 1), F)
        hood, hair, skin, dark, seat = rgb("5f8f92"), rgb("645b57"), rgb("e0a878"), rgb("504945"), rgb("6b5d55")
        x, y = 176 - 4 * look, 92 + nod - 2 * sip           # the middle of the head
        ell = lambda cx, cy, rx, ry: lambda d, m: d.ellipse([*m((cx - rx, cy - ry))[0], *m((cx + rx, cy + ry))[0]], fill=255)
        poly = lambda *p: lambda d, m: d.polygon(m(*p), fill=255)
        def tube(wide, *p):
            def go(d, m):
                q = m(*p)
                d.line(q, fill=255, width=int(wide * 2), joint="curve")
                for cx, cy in q:
                    d.ellipse([cx - wide, cy - wide, cx + wide, cy + wide], fill=255)
            return go
        ty = type_ * 2.0
        # left arm, on the keys
        self.limb(layer, tube(25, (130, 172), (104, 206 + ty), (124, 216 - ty)), hood * 0.92, " ::.:", 1, box=(11, 11, 21, 19))
        # right arm: from the keys to the mug and up to the mouth
        g, q = SMOOTH(min(1, sip / 0.4)), SMOOTH(max(0, (sip - 0.4) / 0.6))        # first the hand goes to the mug, then both to the mouth
        way = lambda keys, mat, mouth: (keys + (mat - keys) * g) * (1 - q) + mouth * q
        ex, ey = way(250, 282, 258), way(206 - ty, 206, 180)
        hx, hy = way(230, 328, 216), way(216 + ty, MUG + 8, 112) - 16 * math.sin(math.pi * q) - 10 * math.sin(math.pi * g) * (1 - q)
        if sip > 0.02:
            self.limb(layer, tube(25 - 2 * g, (222, 172), (ex, ey), (hx + 10 * g, hy + 12 * q + 4 * g * (1 - q))), hood * 0.94, " ::.:", 2, box=(28, 6, 51, 20))
            self.limb(layer, ell(hx + 7, hy + 2, 9, 8), skin, " .", 3, 0.6, (28, 4, 51, 20))
            self.mug(layer, *((hx - 6, hy - 8) if q > 0 else (322, MUG)), q)
        else:
            self.limb(layer, tube(25, (222, 172), (ex, ey), (hx, hy)), hood * 0.92, " ::.:", 2, box=(28, 11, 38, 19))
        # neck, body with a hood, chair
        self.limb(layer, poly((x - 14, y + 26), (x + 14, y + 26), (x + 18, 150), (x - 18, 150)), skin * 0.85, " .", 4, 0.5, (20, 7, 30, 13))
        self.limb(layer, poly((156, 140), (196, 140), (226, 154), (242, 180), (246, 299), (106, 299), (110, 180), (126, 154)), hood, "  .: .:'", 5, box=(13, 9, 38, 23))
        self.limb(layer, ell(176, 151, 33, 15), hood * 1.12, " ~-~ ", 6, 0.42, (18, 9, 32, 14))
        self.limb(layer, lambda d, m: d.rounded_rectangle([*m((124, 206))[0], *m((228, 330))[0]], 36, fill=255), seat, "##:#%:", 7, 0.34, (15, 14, 35, 23))
        # head
        if look > 0.3:                                       # you see the nose and the glasses from the side
            self.limb(layer, poly((x - 20, y - 14), (x - 31, y + 3), (x - 25, y + 8), (x - 24, y + 22), (x - 6, y + 28), (x, y - 12)), skin, " .", 8, 0.6, (17, 4, 28, 13))
        self.limb(layer, ell(x + 30, y + 4, 5, 8), skin, " ", 9, 0.6, (26, 5, 32, 10))
        mid, turn = x + 2 * look, 1 - 0.1 * look             # black and messy: a round head with locks that stick out, no two the same
        def messy(locks, whole=True):
            def go(d, m):
                if whole:
                    ell(mid, y, 31 * turn, 35)(d, m)
                for angle, far, wide, bend in locks:         # where it grows, how long, how wide, which way it falls
                    at = lambda q, n: (mid + math.cos(math.radians(q)) * n * 0.95 * turn, y + math.sin(math.radians(q)) * n)
                    d.polygon(m(at(angle - wide, 27), at(angle - wide * 0.5 + bend * 0.5, (27 + far) / 2 + 4), at(angle + bend, far), at(angle + wide, 27)), fill=255)
            return go
        self.limb(layer, messy([(-150, 50, 17, -14), (-120, 57, 18, -12), (-97, 54, 15, 14), (-72, 63, 18, 13), (-48, 55, 16, -9), (-25, 52, 16, 14), (-178, 42, 14, 8),
                                (4, 42, 14, 12), (150, 44, 14, 10), (122, 48, 16, 12), (98, 45, 13, -10), (74, 50, 16, -12), (46, 45, 15, -8)]), hair, "/;\\|(/;)\\'", 10, 0.26, (16, 0, 36, 14))
        # headphones
        self.limb(layer, lambda d, m: d.arc([*m((x - 33, y - 39))[0], *m((x + 33, y + 34))[0]], 188, 352, fill=255, width=13), rgb("d5c4a1"), " ", 11, 0.55, (18, 3, 32, 9))
        self.limb(layer, messy([(-108, 50, 13, -16), (-62, 55, 14, 15)], False), hair, "/\\/;", 14, 0.26, (16, 0, 36, 8))      # over the headphones
        self.limb(layer, ell(x + 32 - 6 * look, y + 3, 8, 14), rgb("fe8019"), " o", 12, 0.6, (26, 4, 33, 10))
        if look < 0.6:
            self.limb(layer, ell(x - 32, y + 3, 8, 14), rgb("fe8019"), " o", 13, 0.6, (18, 4, 25, 10))
        if sip <= 0.02:
            self.mug(layer, 322, MUG)
        px, a = layer
        ys, xs = np.nonzero(a[:H - RY, :, 0] > 0.004)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        return RY + y0, RX + x0, bytes_(px[y0:y1, x0:x1]), bytes_(a[y0:y1, x0:x1] * 255)

    soon = 27                                            # so many steps of poses() are needed before it can be seen

    def poses(self):
        """Draws every pose once, one for each step of this loop: drawing one takes longer than a picture may."""
        def draw(poses):
            for pose in poses:
                self.kept.get(pose) or self.kept.update({pose: self.person(pose[0], pose[1], pose[2] / SIPS, pose[3] / LOOKS)})
                yield
        yield from draw((tap, nod, 0, 0) for tap in (-1, 0, 1) for nod in range(-2, 3))
        for i, name in enumerate(self.cat.names()):          # these are small: three in one step
            self.cat.get(*name)
            if i % 3 == 2:
                yield
        yield from draw([(0, 0, n, 0) for n in range(1, SIPS + 1)] + [(0, 0, 0, n) for n in range(1, LOOKS + 1)])

    def mug(self, layer, x, y, tilt=0.0):
        lay, alpha = layer
        x, y = int(x), int(y)
        im = Image.new("L", (80, 80))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 18, 56, 58], 7, fill=255)
        d.arc([48, 26, 72, 50], 270, 90, fill=255, width=7)
        a = np.asarray(im.rotate(24 * tilt, Image.BICUBIC).resize((40, 40), Image.BOX), F)[..., None] / 255
        y0, x0 = max(0, y - 10), max(0, x - 10)
        part, over = lay[y0:y0 + 40, x0:x0 + 40], alpha[y0:y0 + 40, x0:x0 + 40]
        a = a[:part.shape[0], :part.shape[1]]
        shade = np.linspace(1.15, 0.7, 40, dtype=F)[None, :part.shape[1], None]
        part[:] = part * (1 - a) + rgb("d3869b") * shade * a
        over[:] = over + (1 - over) * a

    # ------------------------------------------------------------ what is on the screen
    def wake(self):
        """It was out of sight for a while: the old light is no use."""
        self.key = self.lit = self.out.key = None

    def plan(self, t):
        """What happens now: typing 0 or 1, sip, look, and what the screen shows. A lap is 48 seconds, each one a little different."""
        lap, s = divmod(t, 48.0)
        tea, view = 13 + 7 * chance(lap, "tea"), 33 + 6 * chance(lap, "view")
        ramp = lambda a, b, soft: max(0.0, min(1.0, (s - a) / soft, (b - s) / soft))
        sip, look = ramp(tea, tea + 7.4, 2.0), SMOOTH(ramp(view, view + 5.5, 0.6))
        mode = "code"
        if 24 < s < 31:
            mode = "test"
        elif s > 41.5 and chance(lap, "chart") < 0.75:
            mode = "chart"
        busy = sip == 0 and look == 0 and mode == "code"
        return lap, s, busy, sip, look, mode

    def text(self, t, lap, s, busy, mode):
        """The signs on the screen and their colours, and the colour of its light."""
        rows, tones = [" " * WIDE] * TALL, [[INK] * WIDE for _ in range(TALL)]
        def put(i, j, words, tone):
            if 0 <= i < TALL:
                words = words[:WIDE - j]
                rows[i] = (rows[i][:j] + words + rows[i][j + len(words):])[:WIDE]
                tones[i][j:j + len(words)] = tone if isinstance(tone, list) else [tone] * len(words)
        grey, green = rgb("928374"), rgb("b8bb26")
        if mode == "code":
            n = self.typed % self.starts[-1]
            line = int(np.searchsorted(self.starts, n, "right")) - 1
            done = int(n - self.starts[line])
            top = line - (TALL - 4)
            for i in range(TALL - 1):
                k = top + i
                if k > line:
                    break
                words, colours = self.code[k % len(self.code)]
                cut = done if k == line else len(words)
                put(i, 0, "%3d" % (k % len(self.code) + 1), rgb("fabd2f") if k == line else rgb("665c54"))
                put(i, 4, words[:cut], colours[:cut][:WIDE - 4])
                if k == line and (busy or int(t * 2) % 2):
                    put(i, min(WIDE - 1, 4 + min(cut, len(words))), "|", CREAM)
            put(TALL - 1, 0, (" INSERT " if busy else " NORMAL ") + " main  sky.py".ljust(WIDE - 8), [rgb("1d2021") * 0 + rgb("fe8019" if busy else "8ec07c")] * 8 + [grey] * (WIDE - 8))
            return rows, tones, rgb("83a598") * 0.9 + rgb("ebdbb2") * 0.25
        if mode == "test":
            put(0, 0, "$ run the tests", CREAM)
            names = ["clouds", "foxes", "sheep", "snow", "rain", "tea", "moon", "lake"]
            q = (s - 24.3) / 5.0 * len(names)
            for i, name in enumerate(names):
                if q > i:
                    put(i + 1, 1, name + " " + "." * (22 - len(name)), rgb("bdae93"))
                    put(i + 1, 25, " ok" if q > i + 0.7 else "|/-\\"[int(t * 12) % 4].rjust(3), green)
            k = max(0, min(1, q / len(names)))
            put(10, 0, "[" + ("#" * int(k * 24)).ljust(24) + "]" + (" passed" if k >= 1 else " %3d%%" % (k * 100)), green if k >= 1 else rgb("fabd2f"))
            return rows, tones, rgb("fabd2f") * (1 - 0.8 * (k >= 1)) * 0.9 + green * (0.25 + 0.85 * (k >= 1))
        put(0, 1, "snow this week", rgb("fabd2f"))
        for j in range(8):
            tall = (2 + 6 * chance(lap, j, "bar")) * SMOOTH(max(0, min(1, (s - 41.5 - j * 0.12) / 1.3)))
            c = rgb(("83a598", "8ec07c", "b8bb26", "fabd2f", "fe8019", "fb4934", "d3869b", "83a598")[j])
            for i in range(int(round(tall))):
                put(TALL - 2 - i, 2 + j * 4, "###", c)
            put(TALL - 1, 3 + j * 4, "MTWTFSSM"[j], grey)
        return rows, tones, rgb("d3869b") * 0.55 + rgb("fe8019") * 0.5

    def screen(self, rows, tones):
        g = np.array([[N.get(c, 0) for c in r] for r in rows])
        ink = self.out.ink[g].transpose(0, 2, 1, 3).reshape(TALL * GH, WIDE * GW)[..., None]
        px = np.repeat(np.repeat(np.array(tones, F), GH, 0), GW, 1)
        back = rgb("282c2e")
        if rows[-1].startswith((" INSERT", " NORMAL")):      # the line at the bottom
            low = slice((TALL - 1) * GH, None)
            back = np.broadcast_to(back, px.shape).copy()
            back[low] = rgb("3c3836")
            back[low, :8 * GW] = px[low, :8 * GW]
            px[low, :8 * GW] = rgb("1d2021")
        return bytes_(back + (px * 1.08 - back) * ink)

    # ------------------------------------------------------------ one picture
    def frame(self, t, p, hour):
        o = self.out
        view = o.frame(t, p, hour)[VY:VY + WH, VX:VX + WW] * self.view_mask
        step = 0 if self.last is None else min(0.5, max(0, t - self.last))
        self.last, self.count = t, self.count + 1
        dark, bolt = float(p[2]), float(p[6])
        flash = o.flash(t) * bolt if bolt > 0.02 else 0.0
        day = max(0.0, (o.bright - 0.30) / 0.7) * (1 - 0.5 * float(p[1])) * (1 - dark)
        lamp = float(np.clip(1.15 - 1.3 * day, 0.12, 1))
        lap, s, busy, sip, look, mode = self.plan(t)
        if busy:
            self.typed += step * (9 + 7 * math.sin(t * 0.9) * math.sin(t * 2.3))
        rows, tones, glow = self.text(t, lap, s, busy, mode)
        if rows != self.text_key:
            self.text_key, self.shown = rows, self.screen(rows, tones)
        self.glow = glow if self.glow is None else self.glow + (glow - self.glow) * min(1, step * 4)
        # the light: only made anew when it changed, and not in every picture
        key, near = (round(day, 2), o.sky_key), (round(flash, 1), tuple((self.glow / 4).astype(int)))
        if self.lit is None or key != self.key and self.count % 12 == 9:
            self.key = key
            self.near = None
            sky = o.tones[3] / 200 * 0.55 + 0.5
            self.light = F(0.13 + 0.05 * day) + self.by_window * (sky * (1.05 * day + 0.10)).astype(F) + self.by_lamp * (rgb("ffc070") / 255 * F(lamp)).astype(F)
            self.still = self.base * self.light
        if near != self.near and self.count % 3 == 0 or self.lit is None:       # the screen, or lightning
            self.near = near
            ray = (self.glow * (0.62 + 0.45 * lamp)).astype(F)
            now = self.still + self.beam * ray
            self.lit = bytes_(now + self.bolt * F(flash) if flash > 0.01 else now)
            at = np.s_[220:, 90:320]                         # only where the cat is
            self.on_cat = self.light[at] * F(1.06) + self.by_screen[at] * (ray * F(0.30 / 255)) + self.by_window[at] * F(flash * 0.8)
            self.on_body = self.light[RY:, RX:] * F(0.95 / 255) + self.by_screen[RY:, RX:] * (ray * F(0.50 / 255 / 255))
        pic = o.canvas[PAD:PAD + H, PAD:PAD + W]             # its frame is used: this one is made in the same place
        pic[:] = self.lit
        window = pic[WY:WY + WH, WX:WX + WW]
        window[:] = np.where(self.solid, window, bytes_(view))
        pic[SY:SY + TALL * GH, SX:SX + WIDE * GW] = self.shown
        tap = [0, 1, 0, -1][int(t * 7) % 4] if busy else 0
        nod = round(1.6 * math.sin(t * 2 * math.pi * 0.8)) if busy else 0
        pose = tap, nod, round(sip * SIPS), 0 if sip else round(look * LOOKS)
        if self.kept.get(pose) is None:
            self.kept[pose] = self.person(tap, nod, pose[2] / SIPS, pose[3] / LOOKS)
        y, x, px, a = self.kept[pose]
        h, w = px.shape[:2]
        part, light = pic[y:y + h, x:x + w], self.on_body[y - RY:y - RY + h, x - RX:x - RX + w]
        part[:] = np.minimum(255, part * ((255 - a) * F(1 / 255)) + px * (light * F(255)))
        self.small(t, sip, lamp, flash)
        p = self.cat.plan(t, chance)
        self.cat.show(pic[220:, 90:320], self.on_cat, p)
        n = np.arange(3)                                     # z z z, as long as it sleeps
        age = (n / 3 + t * 0.13) % 1
        o.put(self.cat.x + 152 + 14 * age + 3 * np.sin(age * 6), self.cat.y + 248 - 30 * age, N["z"], 0.7 * np.sin(np.pi * age) * (1 - p["up"]), CREAM * 0.8)
        return pic

    def small(self, t, sip, lamp, flash):
        put = self.out.put
        if sip < 0.3:                                        # the tea is hot
            n = np.arange(5)
            age = (n / 5 + t * 0.22) % 1
            put(RX + 332 + 5 * np.sin(age * 7 + n), DESK - 8 - age * 50, np.array([N[c] for c in "()~(~"]), (0.6 - 2 * sip) * np.sin(np.pi * age), CREAM * 0.9)
        x, y, c = (np.array(v) for v in zip(*self.bulbs))    # a string of lights
        for i in range(6):
            k = slice(i, None, 6)
            put(x[k], y[k] + 2, N["o"], np.full(len(x[k]), (0.35 + 0.65 * lamp) * (0.72 + 0.28 * math.sin(t * 1.3 + i * 1.7))), c[i])
