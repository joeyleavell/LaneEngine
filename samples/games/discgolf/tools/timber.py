"""What is built of wood on the course, for tools/make_scene.py: boards and logs with their grain, the
tees, signs, benches, fences and footbridges made of them, and the pictures they are drawn with
(assets/timber). Parts are (positions, normals, indices, uvs)."""
import json, math, os, random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BANDS = 8                 # boards on the picture, one over the other
LONG = 2.0                # meters of grain across it
CELL = (512, 384)         # a sign's face, five in a row
PLATE = 128               # a number's, twenty in a row
SHEET = (2560, 4 * CELL[1] + 2 * PLATE)


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def plus(a, b, k=1.0): return tuple(x + y * k for x, y in zip(a, b))
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    l = math.sqrt(dot(a, a)) or 1.0
    return tuple(x / l for x in a)


class Part:
    def __init__(self):
        self.pos, self.nrm, self.idx, self.uv = [], [], [], []

    def face(self, points, n, uvs):
        """A flat convex face, whichever way round its points are."""
        b = len(self.pos)
        self.pos += points
        self.nrm += [n] * len(points)
        self.uv += uvs
        out = dot(cross(sub(points[1], points[0]), sub(points[2], points[0])), n) > 0
        for k in range(1, len(points) - 1):
            self.idx += [b, b + k, b + k + 1] if out else [b, b + k + 1, b + k]

    def done(self):
        return self.pos, self.nrm, self.idx, self.uv


def board(p, a, b, wide, thick, up, dice, edge=0.005):
    """A board from a to b, its broad side towards `up`, with its edges taken off."""
    d = unit(sub(b, a))
    s = unit(cross(d, up))
    u = cross(s, d)
    x, y, e = wide / 2, thick / 2, min(edge, thick / 3)
    ring = [(x - e, y), (-x + e, y), (-x, y - e), (-x, -y + e), (-x + e, -y), (x - e, -y), (x, -y + e), (x, y - e)]
    band, off, long = dice.randrange(BANDS), dice.random(), math.dist(a, b) / LONG
    at = lambda end, q: plus(plus(end, s, q[0]), u, q[1])
    for k in range(8):
        q, r = ring[k], ring[(k + 1) % 8]
        n = unit(plus(tuple(c * (r[1] - q[1]) for c in s), u, -(r[0] - q[0])))
        if dot(n, plus(tuple(c * (q[0] + r[0]) for c in s), u, q[1] + r[1])) < 0:
            n = tuple(-c for c in n)
        across = (lambda c: c[0] / wide + 0.5) if abs(q[0] - r[0]) > abs(q[1] - r[1]) else (lambda c: c[1] / thick * min(thick / 0.15, 1) + 0.5)
        v0, v1 = [(band + 0.06 + 0.88 * across(c)) / BANDS for c in (q, r)]
        p.face([at(a, q), at(b, q), at(b, r), at(a, r)], n, [(off, v0), (off + long, v0), (off + long, v1), (off, v1)])
    for end, n in ((a, tuple(-c for c in d)), (b, d)):
        p.face([at(end, q) for q in ring], n, [(off + q[0] * 0.1, (band + 0.5 + q[1] * 0.5) / BANDS) for q in ring])


def log(p, a, b, ra, rb, dice, n=10):
    """A round one."""
    d = unit(sub(b, a))
    s = unit(cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
    u = cross(s, d)
    band, off, long = dice.randrange(BANDS), dice.random(), math.dist(a, b) / LONG
    ways = [plus(tuple(c * math.cos(i / n * math.tau) for c in s), u, math.sin(i / n * math.tau)) for i in range(n)]
    v = lambda i: (band + 0.06 + 0.88 * abs(2 * i / n - 1)) / BANDS
    for i in range(n):
        q, r = ways[i], ways[(i + 1) % n]
        k = len(p.pos)
        p.pos += [plus(a, q, ra), plus(b, q, rb), plus(b, r, rb), plus(a, r, ra)]
        p.nrm += [q, q, r, r]
        p.uv += [(off, v(i)), (off + long, v(i)), (off + long, v(i + 1)), (off, v(i + 1))]
        way = dot(cross(sub(p.pos[k + 1], p.pos[k]), sub(p.pos[k + 2], p.pos[k])), q) > 0
        p.idx += [k, k + 1, k + 2, k, k + 2, k + 3] if way else [k, k + 2, k + 1, k, k + 3, k + 2]
    for end, r, way in ((a, ra, tuple(-c for c in d)), (b, rb, d)):
        p.face([plus(end, q, r) for q in ways], way,
               [(off + 0.04 * math.cos(i / n * math.tau), (band + 0.5 + 0.3 * math.sin(i / n * math.tau)) / BANDS) for i in range(n)])


def picture(cell, w, h, y, z, back=False):
    """A flat face of w by h about (0, y, z) that shows a part of the signs' sheet."""
    p = Part()
    x0, y0, x1, y1 = [(c + e) / SHEET[i % 2] for i, (c, e) in enumerate(zip(cell, (1, 1, -1, -1)))]
    k = -1 if back else 1
    p.face([(-w / 2 * k, y - h / 2, z), (w / 2 * k, y - h / 2, z), (w / 2 * k, y + h / 2, z), (-w / 2 * k, y + h / 2, z)],
           (0, 0, k), [(x0, y1), (x1, y1), (x1, y0), (x0, y0)])
    return p


def sign_cell(k): return (k % 5 * CELL[0], k // 5 * CELL[1], (k % 5 + 1) * CELL[0], (k // 5 + 1) * CELL[1])
def plate_cell(k):
    x, y = k % 20 * PLATE, 4 * CELL[1] + k // 20 * PLATE
    return x, y, x + PLATE, y + PLATE


# ---------------------------------------------------------------------------
# What is built. A tee looks down -z, a sign and a bench's sitter as said.

def tee():
    p, dice = Part(), random.Random(3)
    z = -1.72
    while z < 1.72:
        high = 0.035 - 0.0225 + dice.uniform(-0.0015, 0.0015)
        board(p, (-0.92, high, z + 0.07), (0.92, high, z + 0.07), 0.140, 0.045, (0, 1, 0), dice)
        z += 0.1495
    for x in (-0.97, 0.97):
        board(p, (x, -0.13, -1.82), (x, -0.13, 1.84), 0.36, 0.09, (1, 0, 0), dice, 0.008)
    for end in (-1.80, 1.82):
        board(p, (-0.925, -0.15, end), (0.925, -0.15, end), 0.36, 0.08, (0, 0, 1), dice, 0.008)
    # Heads of the bolts and short posts at its corners
    for x in (-0.97, 0.97):
        for end in (-1.70, 1.72):
            log(p, (x * 1.09, -0.4, end), (x * 1.09, 0.16, end), 0.055, 0.052, dice)
    return p.done()


def sign():
    """Faces +z. Its picture is 0.96 by 0.72 about 1.28 over the ground."""
    p, dice = Part(), random.Random(5)
    for x in (-0.60, 0.60):
        board(p, (x, -0.55, 0), (x, 1.83, 0), 0.10, 0.10, (0, 0, 1), dice, 0.010)
    for k in range(4):
        y = 1.28 - 0.294 + k * 0.196
        board(p, (-0.56, y, 0), (0.56, y, 0), 0.192, 0.045, (0, 0, 1), dice)
    # A little roof of shingles, in rows
    for side in (-1, 1):
        for row in range(3):
            x = -0.80
            while x < 0.78:
                w = dice.uniform(0.10, 0.17)
                top = (x + w / 2, 2.03 - row * 0.070, side * (0.00 + row * 0.095))
                low = (x + w / 2, 1.905 - row * 0.070 + dice.uniform(-0.008, 0.008), side * (0.150 + row * 0.095))
                board(p, top, low, w - 0.006, 0.016, (0, 1, side * 0.8), dice, 0.003)
                x += w
        board(p, (-0.76, 1.86, side * 0.20), (0.76, 1.86, side * 0.20), 0.05, 0.05, (0, 1, 0), dice)
    for x in (-0.60, 0.60):
        board(p, (x, 1.84, -0.22), (x, 1.84, 0.22), 0.07, 0.07, (0, 1, 0), dice)
    board(p, (-0.82, 2.045, 0), (0.82, 2.045, 0), 0.09, 0.03, (0, 1, 0), dice)
    return p.done()


def bench():
    """One sits on it looking down -z."""
    p, dice = Part(), random.Random(8)
    for x in (-0.58, 0.58):
        log(p, (x, -0.5, -0.13), (x, 0.42, -0.13), 0.062, 0.058, dice)
        board(p, (x, -0.5, 0.17), (x, 0.90, 0.27), 0.08, 0.08, (1, 0, 0), dice, 0.01)
        board(p, (x, 0.385, -0.21), (x, 0.385, 0.25), 0.08, 0.07, (0, 1, 0), dice)
    for z in (-0.165, -0.025, 0.115):
        board(p, (-0.80, 0.445, z), (0.80, 0.445, z), 0.132, 0.042, (0, 1, 0), dice, 0.007)
    for y in (0.62, 0.79):
        z = 0.17 + (y + 0.5) / 1.4 * 0.10 - 0.055
        board(p, (-0.80, y, z), (0.80, y, z), 0.135, 0.032, (0, 0.07, -1), dice, 0.007)
    return p.done()


def mando_frame():
    """The posts and frame about the orange board of make_scene.py."""
    p, dice = Part(), random.Random(9)
    for x in (-0.66, 0.66):
        board(p, (x, -0.5, 0), (x, 2.45, 0), 0.10, 0.10, (0, 0, 1), dice, 0.010)
    for y in (1.71, 2.39):
        board(p, (-0.72, y, 0), (0.72, y, 0), 0.08, 0.12, (0, 1, 0), dice, 0.008)
    return p.done()


def fence_post(seed):
    p, dice = Part(), random.Random(20 + seed)
    log(p, (0, -0.95, 0), (dice.uniform(-.02, .02), 0.80, dice.uniform(-.02, .02)), 0.075, 0.066, dice, 8)
    return p.done()


def rail(seed):
    """Split, not sawn: a little crooked. Along x, about its middle."""
    p, dice = Part(), random.Random(40 + seed)
    line = [(x, dice.uniform(-.015, .015), dice.uniform(-.015, .015)) for x in (-0.45, 0.45)]
    line = [(-1.36, 0, 0), *line, (1.36, 0, 0)]
    for k, (a, b) in enumerate(zip(line, line[1:])):
        log(p, a, b, 0.040 if k == 0 else 0.054, 0.040 if k == 2 else 0.054, random.Random(60 + seed), 6)
    return p.done()


def plate():
    """A slice of a branch over a basket, for its number on both sides."""
    p, dice = Part(), random.Random(11)
    log(p, (0, 1.77, -0.018), (0, 1.77, 0.018), 0.142, 0.142, dice, 20)
    log(p, (0, 1.56, 0), (0, 1.68, 0), 0.016, 0.016, dice, 8)
    return p.done()


def mark_post():
    p, dice = Part(), random.Random(12)
    board(p, (0, -0.5, 0), (0, 1.98, 0), 0.08, 0.08, (0, 0, 1), dice, 0.008)
    return p.done()


def mark_board():
    p, dice = Part(), random.Random(13)
    for y in (1.59, 1.85):
        board(p, (-0.27, y, -0.03), (0.27, y, -0.03), 0.255, 0.044, (0, 0, 1), dice, 0.007)
    return p.done()


class Footbridge:
    """From the ground at a to the ground at b, along z about the middle between them."""
    WIDE = 0.78

    def __init__(self, a, b, deep):
        self.mid = tuple((x + y) / 2 for x, y in zip(a, b))
        self.long = math.hypot(b[0] - a[0], b[2] - a[2])
        self.yaw = math.atan2(b[0] - a[0], b[2] - a[2])
        self.rise = b[1] - a[1]
        self.arch = 0.032 * self.long + 0.10
        self.deep = deep

    def deck(self, t):
        """The top of its planks, t from 0 to 1, as (y, z)."""
        return (t - 0.5) * self.rise + 0.06 + self.arch * 4 * t * (1 - t), (t - 0.5) * self.long

    def spans(self, n):
        return [(self.deck(k / n), self.deck((k + 1) / n)) for k in range(n)]

    def part(self):
        p, dice = Part(), random.Random(int(self.long * 10))
        n = int(self.long / 0.152)
        for k in range(n):
            (y0, z0), (y1, z1) = self.deck((k + 0.02) / n), self.deck((k + 0.98) / n)
            up = unit((0, z1 - z0, y0 - y1))
            c = ((y0 + y1) / 2 - 0.022 + dice.uniform(-.002, .002), (z0 + z1) / 2)
            w = self.WIDE + dice.uniform(0, 0.03)
            board(p, (-w, *c), (w, *c), math.hypot(y1 - y0, z1 - z0) - 0.004, 0.044, up, dice)
        for (y0, z0), (y1, z1) in self.spans(12):
            for x in (-0.62, 0.62):
                board(p, (x, y0 - 0.16, z0 - 0.02), (x, y1 - 0.16, z1 + 0.02), 0.22, 0.10, (1, 0, 0), dice)
        posts = max(round(self.long / 1.6), 3)
        at = [self.deck(0.02 + 0.96 * k / posts) for k in range(posts + 1)]
        for k, (y, z) in enumerate(at):
            for x in (-0.80, 0.80):
                board(p, (x, y - 0.34, z), (x, y + 1.0, z), 0.09, 0.09, (0, 0, 1), dice, 0.010)
                if 0 < k < posts and k % 2 == 0:
                    log(p, (x * 0.80, y - self.arch - self.deep, z), (x * 0.80, y - 0.24, z), 0.10, 0.09, dice)
            if 0 < k < posts and k % 2 == 0:
                board(p, (-0.86, y - 0.33, z), (0.86, y - 0.33, z), 0.14, 0.14, (0, 1, 0), dice, 0.010)
        for (y0, z0), (y1, z1) in zip(at, at[1:]):
            for x in (-0.80, 0.80):
                board(p, (x, y0 + 1.015, z0 - 0.03), (x, y1 + 1.015, z1 + 0.03), 0.12, 0.045, (0, 1, 0), dice, 0.010)
                board(p, (x, y0 + 0.55, z0), (x, y1 + 0.55, z1), 0.09, 0.035, (1, 0, 0), dice)
        return p.done()


# ---------------------------------------------------------------------------
# The pictures

def streaks(w, h, coarse, seed, wrap=True):
    """Gray grain along x."""
    dice = random.Random(seed)
    small = Image.new('L', (max(w // coarse, 2), h))
    small.putdata([max(0, min(255, int(dice.gauss(128, 48)))) for _ in range(small.width * small.height)])
    a = small.resize((w, h), Image.BICUBIC)
    if wrap:   # its ends are its own middle's, faded over a quarter
        line = Image.new('L', (w, 1))
        line.putdata([int(255 * max(0.0, 1 - min(x, w - 1 - x) / (w / 4))) for x in range(w)])
        a = Image.composite(ImageChops.offset(a, w // 2, 0), a, line.resize((w, h)))
    return a


def grain(w, h, seed):
    a = Image.blend(streaks(w, h, 128, seed), streaks(w, h, 24, seed + 1), 0.45)
    fine = streaks(w, h, 6, seed + 2)
    broad = streaks(w, max(h // 12, 2), 256, seed + 3).resize((w, h), Image.BICUBIC)
    return Image.blend(Image.blend(a, broad, 0.35), fine, 0.22)


def colored(gray, dark, light):
    ramp = []
    for c in range(3):
        ramp += [int(dark[c] + (light[c] - dark[c]) * max(0.0, min(1.0, (i - 70) / 116))) for i in range(256)]
    return Image.merge('RGB', [gray] * 3).point(ramp)


def normals(height, strong):
    """glTF's: green is up on the picture."""
    x = ImageChops.subtract(ImageChops.offset(height, 1, 0), ImageChops.offset(height, -1, 0), 1 / strong, 128)
    y = ImageChops.subtract(ImageChops.offset(height, 0, -1), ImageChops.offset(height, 0, 1), 1 / strong, 128)
    return Image.merge('RGB', [x, y, Image.new('L', height.size, 246)])


def save(where, name, color, normal, rough):
    color.save(os.path.join(where, name + '_color.png'), optimize=True)
    normal.save(os.path.join(where, name + '_n.png'), optimize=True)
    with open(os.path.join(where, name + '.lmat'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('''{
  "version": 1,
  "base_color": { "factor": [1, 1, 1, 1], "texture": "assets/timber/%s_color.png" },
  "normal": { "texture": "assets/timber/%s_n.png", "scale": 1 },
  "metal_rough": { "roughness": %s, "metalness": 0 },
  "sampler": { "filter": "linear", "wrap_u": "repeat", "wrap_v": "repeat" }
}
''' % (name, name, rough))


def paint_wood(where):
    """Boards that have been out for some summers: each its own brown, some gone gray."""
    size = 1024
    band = size // BANDS
    color, height = Image.new('RGB', (size, size)), Image.new('L', (size, size))
    tones = [((74, 49, 30), (158, 116, 76)), ((62, 45, 31), (140, 108, 77)), ((84, 58, 36), (172, 130, 88)), ((70, 58, 46), (146, 126, 104)),
             ((66, 43, 26), (148, 104, 66)), ((78, 62, 46), (156, 130, 102)), ((80, 53, 32), (166, 122, 80)), ((60, 50, 41), (134, 117, 98))]
    for k, (dark, light) in enumerate(tones):
        g = grain(size, band, 100 + k * 10)
        color.paste(colored(g, dark, light), (0, k * band))
        height.paste(g, (0, k * band))
    dice, d, e = random.Random(4), ImageDraw.Draw(color), ImageDraw.Draw(height)
    for k in range(BANDS):   # knots and cracks
        for _ in range(dice.choice((1, 2))):
            x, y, r = dice.randrange(60, size - 60), k * band + dice.randrange(35, band - 35), dice.uniform(6, 12)
            for j in range(4):
                q = r * (1 - j * 0.22)
                c = (46 + j % 2 * 34, 30 + j % 2 * 26, 19 + j % 2 * 18)
                d.ellipse((x - q * 1.9, y - q, x + q * 1.9, y + q), fill=c)
                e.ellipse((x - q * 1.9, y - q, x + q * 1.9, y + q), fill=100 + j % 2 * 30)
        for _ in range(3):
            x, y = dice.randrange(40, size - 260), k * band + dice.randrange(12, band - 12)
            line = [(x + j * 20, y + dice.uniform(-1.5, 1.5)) for j in range(dice.randrange(4, 11))]
            d.line(line, fill=(38, 27, 19), width=2)
            e.line(line, fill=30, width=2)
    save(where, 'Timber', color.filter(ImageFilter.GaussianBlur(0.5)), normals(height.filter(ImageFilter.GaussianBlur(0.8)), 0.9), 0.82)


CREAM, GREEN, POND, ORANGE = (238, 226, 194), (122, 150, 78), (84, 134, 152), (232, 110, 32)


def fitted(d, text, box, size):
    """The font at which the text is no wider than the box."""
    while True:
        f = ImageFont.truetype('ROCKB.TTF', size)
        if d.textlength(text, font=f) <= box or size < 12:
            return f
        size -= 2


def paint_signs(where, sheet, holes, ponds):
    """holes: number: (name, par, meters, half width, [ways of points, the first from tee to basket])."""
    # Twice as large and then made small, for clean edges
    big = tuple(2 * c for c in SHEET)
    paint = Image.new('RGB', big)
    cut = Image.new('L', big, 0)     # how deep it is carved
    mask = Image.new('L', big, 0)    # where there is paint
    d, c, m = ImageDraw.Draw(paint), ImageDraw.Draw(cut), ImageDraw.Draw(mask)

    def put(kind, *where_, fill, deep=255, **more):
        getattr(d, kind)(*where_, fill=fill, **more)
        getattr(c, kind)(*where_, fill=deep, **more)
        getattr(m, kind)(*where_, fill=255, **more)

    for hole, (name, par, long, half, ways) in holes.items():
        x0, y0, x1, y1 = [2 * v for v in sign_cell(hole)]
        for r, w in ((14, 5), (26, 2)):   # a line about it all
            put('line', [(x0 + r, y0 + r), (x1 - r, y0 + r), (x1 - r, y1 - r), (x0 + r, y1 - r), (x0 + r, y0 + r)], fill=CREAM, width=w)
        left, wide = x0 + 56, 500
        if hole:
            put('text', (left, y0 + 38), str(hole), fill=CREAM, font=ImageFont.truetype('ROCKB.TTF', 330))
        else:
            put('text', (left, y0 + 90), 'Range', fill=CREAM, font=fitted(d, 'Range', wide, 220))
        put('text', (left, y0 + 440), name, fill=CREAM, font=fitted(d, name, wide, 92))
        put('line', [(left, y0 + 566), (left + wide, y0 + 566)], fill=ORANGE, width=8)
        told = 'Par %d   %d ft / %d m' % (par, round(long * 3.28084), long) if hole else 'A mark every 82 ft / 25 m'
        put('text', (left, y0 + 594), told, fill=CREAM, font=fitted(d, told, wide, 80))
        # The hole from above, its tee at the bottom
        a, b = ways[0][0], ways[0][-1]
        l = math.dist(a, b)
        u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
        turn = lambda q: (-(q[0] - a[0]) * u[1] + (q[1] - a[1]) * u[0], -((q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1]))
        flat = [turn(q) for way in ways for q in way]
        lo = [min(q[i] for q in flat) - half - 4 for i in (0, 1)]
        hi = [max(q[i] for q in flat) + half + 4 for i in (0, 1)]
        room = (x0 + 600, y0 + 44, x1 - 44, y1 - 44)
        k = min((room[2] - room[0]) / (hi[0] - lo[0]), (room[3] - room[1]) / (hi[1] - lo[1]), 6.0)
        mid = ((room[0] + room[2]) / 2 - (lo[0] + hi[0]) / 2 * k, (room[1] + room[3]) / 2 - (lo[1] + hi[1]) / 2 * k)
        on = lambda q: tuple(mid[i] + turn(q)[i] * k for i in (0, 1))
        for way in ways:
            line = [on(q) for q in way]
            put('line', line, fill=GREEN, deep=150, width=int(2 * half * k), joint='curve')
            for x, y in line:
                r = half * k
                put('ellipse', (x - r, y - r, x + r, y + r), fill=GREEN, deep=150)
        for outline in ponds:
            line = [on(q) for q in outline]
            if all(room[0] < x < room[2] and room[1] < y < room[3] for x, y in line):
                put('polygon', line, fill=POND, deep=210)
        for way in ways:   # a dashed line down it
            for p, q in zip(way, way[1:]):
                p, q = on(p), on(q)
                n = max(int(math.dist(p, q) / 22), 1)
                for j in range(n):
                    s = [tuple(p[i] + (q[i] - p[i]) * (j + e) / n for i in (0, 1)) for e in (0.25, 0.75)]
                    put('line', s, fill=CREAM, width=5)
        (x, y), (z, w) = on(a), on(b)
        put('rectangle', (x - 9, y - 15, x + 9, y + 15), fill=CREAM)
        put('ellipse', (z - 17, w - 17, z + 17, w + 17), fill=CREAM)
        put('ellipse', (z - 11, w - 11, z + 11, w + 11), fill=ORANGE)
    for k in range(40):
        text = str(k + 1) if k < 18 else str(25 * (k - 19)) if 20 <= k < 25 else ''
        x0, y0, x1, y1 = [2 * v for v in plate_cell(k)]
        if k >= 20 and text:   # the range's: feet, and under them meters
            for part, y, size in ((str(round(int(text) * 3.28084)) + ' ft', 0.36, 110), (text + ' m', 0.70, 70)):
                put('text', ((x0 + x1) / 2, y0 + (y1 - y0) * y), part, fill=CREAM, font=fitted(d, part, 176, size), anchor='mm')
        elif text:
            put('text', ((x0 + x1) / 2, (y0 + y1) / 2), text, fill=CREAM, font=fitted(d, text, 170, 160), anchor='mm')
    paint, cut, mask = [i.resize(SHEET, Image.LANCZOS) for i in (paint, cut, mask)]
    g = Image.new('L', SHEET)
    for y in range(0, SHEET[1], 96):   # boards over each other
        g.paste(grain(SHEET[0], 96, 500 + y).crop((0, 0, SHEET[0], min(96, SHEET[1] - y))), (0, y))
    wood = colored(g, (44, 28, 17), (104, 70, 43))
    # What was painted has worn a little, along the grain
    worn = g.point([255 if i > 88 else 150 for i in range(256)]).filter(ImageFilter.GaussianBlur(0.7))
    color = Image.composite(paint, wood, ImageChops.multiply(mask, worn))
    edge = ImageChops.subtract(cut.filter(ImageFilter.MaxFilter(3)), cut)   # burnt at its edge
    color = Image.composite(Image.new('RGB', SHEET, (28, 18, 11)), color, edge.point([i // 2 for i in range(256)]))
    deep = ImageChops.subtract(g.point([150 + i // 6 for i in range(256)]), cut.point([i // 3 for i in range(256)]))
    save(where, sheet, color, normals(deep.filter(ImageFilter.GaussianBlur(1.0)), 2.2), 0.7)


def pond_lines(terrain):
    return [w['outline'] for w in json.load(open(terrain, encoding='utf-8'))['water']['still']]
