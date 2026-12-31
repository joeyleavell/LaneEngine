"""What is built of stone on the course by the sea, for tools/landmarks.py: cut and rough stones, walls
with their openings and broken tops, round towers, and the pictures they are drawn with
(assets/timber). Parts are timber.Part; a picture shows as many meters as SIZE says."""
import math, os, random, zlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import timber
from timber import Part, cross, dot, plus, sub, unit

SIZE = {'Granite wall': 2.5, 'Dry stone': 2.5, 'Rock': 1.5, 'Slate': 1.5, 'Whitewash': 3.0, 'Faded red': 3.0}
# What make_scene.py has to know: those with a file of their own, and the plain ones
MADE = ['Granite wall', 'Dry stone', 'Rock', 'Slate', 'Whitewash', 'Faded red', 'Rope', 'Lantern glass']
PLAIN = [('Iron', [0.045, 0.050, 0.055], 0.5, 0.0), ('Window', [0.020, 0.026, 0.030], 0.12, 0.0), ('Lamp', [0.80, 0.66, 0.36], 0.18, 0.6)]


# ---------------------------------------------------------------------------
# Shapes

def middle(points):
    return tuple(sum(p[i] for p in points) / len(points) for i in range(3))


def flat_uv(q, n, size, off=(0, 0)):
    """The picture laid on from the side that the face looks to most."""
    x, y, z = map(abs, n)
    a, b = (q[0], q[2]) if y > max(x, z) else (q[2], -q[1]) if x > z else (q[0], -q[1])
    return a / size + off[0], b / size + off[1]


def loft(p, rings, size, dice, caps=(True, True)):
    """A solid between rings of as many points each: a cut stone, a slab, a roof. Its faces are flat."""
    off = dice.random(), dice.random()

    def face(points, way):
        n = unit(cross(sub(points[2], points[0]), sub(points[-1], points[1])))
        if dot(n, way) < 0:
            n = tuple(-c for c in n)
        p.face(points, n, [flat_uv(q, n, size, off) for q in points])
    for low, high in zip(rings, rings[1:]):
        c = middle(low + high)
        for k in range(len(low)):
            j = (k + 1) % len(low)
            points = [low[k], low[j], high[j], high[k]]
            face(points, sub(middle(points), c))
    a, b = middle(rings[0]), middle(rings[-1])
    if caps[0]:
        face(rings[0], sub(a, b))
    if caps[1]:
        face(rings[-1], sub(b, a))


def box(p, lo, hi, size, dice, place=lambda *q: q, caps=(True, True)):
    loft(p, [[place(x, y, z) for x, z in ((lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2]))] for y in (lo[1], hi[1])], size, dice, caps)


def rock(p, at, half, dice, yaw=0.0, lean=0.0, sides=4):
    """A rough one, its underside left out."""
    c, s, cl, sl = math.cos(yaw), math.sin(yaw), math.cos(lean), math.sin(lean)
    start = math.pi / sides + dice.uniform(-.15, .15)
    ways = [start + (k + dice.uniform(-.13, .13)) / sides * math.tau for k in range(sides)]
    rings = []
    for y, wide in ((-1, 1.0), (dice.uniform(.25, .55), 1.0), (1, 0.66)):
        ring = []
        for w in ways:
            r = wide * dice.uniform(0.88, 1.08) / (max(abs(math.cos(w)), abs(math.sin(w))) if sides == 4 else 1)
            x, h, z = r * math.cos(w) * half[0], (y + (dice.uniform(-.14, .14) if y > -1 else 0)) * half[1], r * math.sin(w) * half[2]
            x, h = x * cl - h * sl, x * sl + h * cl
            ring.append((at[0] + x * c + z * s, at[1] + h, at[2] - x * s + z * c))
        rings.append(ring)
    loft(p, rings, SIZE['Rock'], dice, (False, True))


def sheet(p, rows, uvs, way):
    """A bent sheet through rows of points, smooth; way(point) says about where its outside is."""
    b, wide = len(p.pos), len(rows[0])
    for j, row in enumerate(rows):
        for i, q in enumerate(row):
            n = cross(sub(row[min(i + 1, wide - 1)], row[max(i - 1, 0)]), sub(rows[min(j + 1, len(rows) - 1)][i], rows[max(j - 1, 0)][i]))
            p.pos.append(q)
            p.nrm.append(unit(n if dot(n, way(q)) > 0 else tuple(-c for c in n)))
            p.uv.append(uvs[j][i])
    for j in range(len(rows) - 1):
        for i in range(wide - 1):
            a = b + j * wide + i
            for t in ((a, a + 1, a + wide + 1), (a, a + wide + 1, a + wide)):
                n = cross(sub(p.pos[t[1]], p.pos[t[0]]), sub(p.pos[t[2]], p.pos[t[0]]))
                p.idx += t if dot(n, p.nrm[t[0]]) > 0 else (t[0], t[2], t[1])


def turned(p, line, n=32, size=3.0, around=5):
    """A line of (radius, height), from its outside's bottom to its top, spun about y; every corner of it stays one
    but the slight ones."""
    ways = [unit((y1 - y0, r0 - r1, 0))[:2] for (r0, y0), (r1, y1) in zip(line, line[1:])]
    long = 0.0
    for k, (a, b) in enumerate(zip(line, line[1:])):
        def soft(j):
            if 0 <= j < len(ways) and ways[j][0] * ways[k][0] + ways[j][1] * ways[k][1] > 0.85:
                return unit((ways[j][0] + ways[k][0], ways[j][1] + ways[k][1], 0))
            return ways[k]
        ends = [(a, soft(k - 1), long), (b, soft(k + 1), long + math.dist(a, b))]
        long = ends[1][2]
        base = len(p.pos)
        for i in range(n + 1):
            c, s = math.cos(i / n * math.tau), math.sin(i / n * math.tau)
            for (r, y), w, v in ends:
                p.pos.append((r * c, y, r * s))
                p.nrm.append((w[0] * c, w[1], w[0] * s))
                p.uv.append((i / n * around, -v / size))
        for i in range(n):
            q = base + i * 2
            if a[0] > 0:
                p.idx += [q, q + 1, q + 2]
            if b[0] > 0:
                p.idx += [q + 1, q + 3, q + 2]


def rope(p, points, r, n=5):
    """Along the points; its picture is a quarter of a meter of it."""
    rows, uvs, long = [], [], 0.0
    for k, q in enumerate(points):
        d = unit(sub(points[min(k + 1, len(points) - 1)], points[max(k - 1, 0)]))
        u = unit(cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)))
        v = cross(d, u)
        long += math.dist(q, points[k - 1]) if k else 0
        ways = [plus(tuple(c * math.cos(i / n * math.tau) for c in u), v, math.sin(i / n * math.tau)) for i in range(n + 1)]
        b = len(p.pos)
        p.pos += [plus(q, w, r) for w in ways]
        p.nrm += ways
        p.uv += [(long / 0.25, i / n) for i in range(n + 1)]
        if k:
            for i in range(n):
                a, c = b - n - 1 + i, b + i
                p.idx += [a, a + 1, c + 1, a, c + 1, c]


# ---------------------------------------------------------------------------
# Walls. s goes along one; place(s, y, across) puts it where it stands.

class Arch:
    """An opening with a pointed top, about s = mid."""

    def __init__(self, mid, half, sill, spring, rise):
        self.mid, self.half, self.sill, self.spring = mid, half, sill, spring
        self.r = (half * half + rise * rise) / (2 * half)
        self.end = math.asin(rise / self.r)

    def top(self, s):
        d = abs(s - self.mid) + self.r - self.half
        return self.spring + math.sqrt(max(self.r ** 2 - d * d, 0))

    def cuts(self):
        n = 5 if self.half < 1 else 8
        out = [self.half - self.r + self.r * math.cos(self.end * k / n) for k in range(n + 1)]
        return [self.mid + e * k for e in out for k in (-1, 1)]


def height(profile, s):
    """How high a wall is at s, none where it isn't."""
    for (a, y), (b, z) in zip(profile, profile[1:]):
        if a < b and a <= s <= b:
            return y + (z - y) * (s - a) / (b - a)
    return -9.0


def ragged(line, dice, rough=0.12):
    """The top of a wall whose stones fell from it: in steps, along a line of (s, height)."""
    out, s, end = [], line[0][0], line[-1][0]
    while s < end - 0.01:
        to = s + dice.uniform(0.42, 0.85)
        to = end if to > end - 0.3 else to
        y = height(line, (s + to) / 2) + dice.uniform(-rough, rough)
        out += [(s, y + dice.uniform(-.04, .04)), (to, y + dice.uniform(-.04, .04))]
        s = to
    return out


def wall(face, tops, place, thick, base, profile, arches=(), dice=None):
    """Draws one on `face`, its upper sides and reveals on `tops`. Returns its solid boxes, (s0, s1, low, high)."""
    size, h = SIZE['Granite wall'], thick / 2
    cuts = sorted({round(s, 4) for s in [s for s, _ in profile] + [c for a in arches for c in a.cuts()]})
    cuts = [s for s in cuts if profile[0][0] <= s <= profile[-1][0]]
    turned_to = lambda *way: unit(sub(place(*way), place(0, 0, 0)))
    parts = []       # for each stretch, its solid parts: low and high at its one end, and at the other
    for s0, s1 in zip(cuts, cuts[1:]):
        m = (s0 + s1) / 2
        slope = height(profile, m + 1e-4) - height(profile, m - 1e-4)
        ends = [height(profile, m) + slope / 2e-4 * (s - m) for s in (s0, s1)]
        solid = [(base, ends[0], base, ends[1])]
        for a in arches:
            if abs(m - a.mid) < a.half:
                was, solid, t0, t1 = solid, [], a.top(s0), a.top(s1)
                for l0, h0, l1, h1 in was:
                    if a.sill > base:
                        solid.append((l0, min(h0, a.sill), l1, min(h1, a.sill)))
                    if h0 + h1 > t0 + t1 + 0.1:
                        solid.append((t0, max(h0, t0), t1, max(h1, t1)))
        parts.append(solid)

    def bare(mine, others):
        """What of a side the next stretch does not cover."""
        left = [mine]
        for lo, hi in others:
            left = [r for a, b in left for r in ((a, min(b, lo)), (max(a, hi), b)) if r[1] - r[0] > 0.005]
        return left
    side = lambda solid, right: [q[2:] if right else q[:2] for q in solid]
    for k, solid in enumerate(parts):
        s0, s1 = cuts[k], cuts[k + 1]
        before = side(parts[k - 1], True) if k else []
        after = side(parts[k + 1], False) if k + 1 < len(parts) else []
        for l0, h0, l1, h1 in solid:
            # (with the corners of its neighbors on its edges, or the light shines through between them)
            one = sorted({l0, h0} | {y for q in before for y in q if l0 < y < h0})
            two = sorted({l1, h1} | {y for q in after for y in q if l1 < y < h1})
            ring = [(s0, y) for y in one] + [(s1, y) for y in reversed(two)]
            for e in (-1, 1):
                n, b = turned_to(0, 0, e), len(face.pos)
                line = ([((s0 + s1) / 2, (l0 + h0 + l1 + h1) / 4)] if len(ring) > 4 else []) + ring
                face.pos += [place(s, y, e * h) for s, y in line]
                face.nrm += [n] * len(line)
                face.uv += [(e * s / size, -y / size) for s, y in line]
                fan = [(0, i, i % len(ring) + 1) for i in range(1, len(ring) + 1)] if len(ring) > 4 else [(0, i, i + 1) for i in range(1, len(ring) - 1)]
                for t in fan:
                    x, y, z = [face.pos[b + i] for i in t]
                    face.idx += [b + i for i in (t if dot(cross(sub(y, x), sub(z, x)), n) > 0 else (t[0], t[2], t[1]))]
            for y0, y1, up in ((l0, l1, -1), (h0, h1, 1)):
                if up > 0 or y0 > base or y1 > base:
                    n = turned_to((y0 - y1) * up, (s1 - s0) * up, 0)
                    quad = [place(s0, y0, -h), place(s1, y1, -h), place(s1, y1, h), place(s0, y0, h)]
                    tops.face(quad, n, [flat_uv(q, n, SIZE['Rock']) for q in quad])
            for s, mine, others, e in ((s0, (l0, h0), before, -1), (s1, (l1, h1), after, 1)):
                for lo, hi in bare(mine, others):
                    n = turned_to(e, 0, 0)
                    face.face([place(s, lo, -h), place(s, hi, -h), place(s, hi, h), place(s, lo, h)], n,
                              [(x / size, -y / size) for x, y in ((-h, lo), (-h, hi), (h, hi), (h, lo))])
    # The boxes: a stretch goes on with the one before it where it is about as high, or either is a sliver
    done, open_ = [], []
    for k, solid in enumerate(parts):
        s0, s1, now = cuts[k], cuts[k + 1], []
        for l0, h0, l1, h1 in solid:
            n = max(1, min(math.ceil(max(abs(h1 - h0), abs(l1 - l0)) / 0.4), int((s1 - s0) / 0.15)))
            for i in range(n):
                a, b, t = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n, (i + .5) / n
                now.append([a, b, l0 + (l1 - l0) * t, h0 + (h1 - h0) * t])
        for q in now:
            near = lambda o: 1.0 if min(o[1] - o[0], q[1] - q[0]) < 0.09 else 0.13
            last = next((o for o in open_ if abs(o[1] - q[0]) < 1e-6 and abs(o[2] - q[2]) < near(o) and abs(o[3] - q[3]) < near(o)), None)
            if last:
                w, v = last[1] - last[0], q[1] - q[0]
                last[2:] = [(c * w + d * v) / (w + v) for c, d in zip(last[2:], q[2:])]
                last[1] = q[1]
            elif q[3] - q[2] > 0.05:
                done.append(q)
                open_.append(q)
    return done


def surround(p, place, thick, arch, profile, dice, wide=0.32):
    """The cut stones about an opening, as far up as the wall stands."""
    h = thick / 2 + 0.035
    stone = lambda ring: loft(p, [[place(s, y, e) for s, y in ring] for e in (-h, h)], SIZE['Rock'], dice)
    n = max(3, round(arch.r * arch.end / 0.42))
    for e in (-1, 1):
        inside = arch.mid + e * (arch.half - 0.025)
        y, k = max(arch.sill, -0.3), 0
        rows = max(round((arch.spring - y) / 0.42), 1)
        step = (arch.spring - y) / rows
        for k in range(rows):
            w = wide * (1.35 if k % 2 else 0.85)
            if height(profile, inside + e * (w * 0.6)) > y + step * 0.8:
                stone([(inside, y + .006), (inside + e * w, y + .006), (inside + e * w, y + step - .006), (inside, y + step - .006)])
            y += step
        c, r = arch.mid - e * (arch.r - arch.half), arch.r - 0.025
        for k in range(n):
            a, b = [arch.end * (k + d) / n for d in (.015, .985)]
            on = lambda r, t: (c + e * r * math.cos(t), arch.spring + r * math.sin(t))
            m = on(r + wide * 0.5, (a + b) / 2)
            if height(profile, m[0]) > m[1] + 0.05:
                far = r + wide * (1.12 if k % 2 else 0.95)
                ring = [on(r, a), on(far, a), on(far, b), on(r, b)]
                if k == n - 1:   # the two at the point meet
                    ring[2:] = [(arch.mid, ring[2][1] + 0.1), (arch.mid, ring[3][1])]
                stone(ring)


# ---------------------------------------------------------------------------
# The pictures

S = 1024


def noise(cells, seed):
    """Gray, tiles; `cells` a power of two."""
    small = Image.frombytes('L', (cells, cells), random.Random(seed).randbytes(cells * cells))
    if cells == S:
        return small
    k, wide = S // cells, Image.new('L', (cells + 8, cells + 8))
    for x in (4 - cells, 4, 4 + cells):
        for y in (4 - cells, 4, 4 + cells):
            wide.paste(small, (x, y))
    return wide.resize((wide.width * k,) * 2, Image.BICUBIC).crop((4 * k, 4 * k, 4 * k + S, 4 * k + S))


def cloudy(cells, seed, rough=0.5):
    """Noise of ever finer grain, about middle gray."""
    out, k = noise(cells, seed), 0.5
    while cells < S // 2:
        cells *= 2
        k *= rough / 0.75
        seed += 1
        out = Image.blend(out, noise(cells, seed), k)
    return out


def curve(image, low, high, to=255):
    """From black at `low` to `to` at `high`."""
    return image.point([int(max(0.0, min(1.0, (i - low) / (high - low))) * to) for i in range(256)])


def wrapped(blur, image):
    """Blurred over its edges too."""
    big = Image.new(image.mode, (S + 64, S + 64))
    for x in (-S, 0, S):
        for y in (-S, 0, S):
            big.paste(image, (x + 32, y + 32))
    return big.filter(ImageFilter.GaussianBlur(blur)).crop((32, 32, S + 32, S + 32))


def stones(seed, rows, wide, gap, crooked):
    """Stones in rows, some rows wavy: where they are, how far each stands out, and its color."""
    dice, big = random.Random(seed), 2 * S
    mask, out, tint = Image.new('L', (big, big)), Image.new('L', (big, big), 128), Image.new('RGB', (big, big), (128, 128, 128))
    pens = [ImageDraw.Draw(i) for i in (mask, out, tint)]
    tall = [dice.uniform(0.72, 1.3) for _ in range(rows)]
    edges = [sum(tall[:k]) / sum(tall) * big for k in range(rows)]
    waves = [[(dice.choice((2, 3, 5, 7)), dice.uniform(0, math.tau), dice.uniform(.3, 1) * crooked * big / rows * 0.13) for _ in range(3)] for _ in range(rows)]

    def edge(k, x):
        return edges[k % rows] + k // rows * big + sum(a * math.sin(x / big * math.tau * f + o) for f, o, a in waves[k % rows])
    for k in range(rows):
        row, x, cuts = edge(k + 1, 0) - edge(k, 0), 0.0, []
        while x < big - row * 0.6:
            cuts.append(x)
            x += row * dice.uniform(*wide)
        start = dice.uniform(0, big)
        slants = [dice.uniform(-.10, .10) * crooked * row for _ in cuts]
        for j, a in enumerate(cuts):
            b, last = (cuts[j + 1], slants[j + 1]) if j + 1 < len(cuts) else (big, slants[0])
            a, b = a + start, b + start
            g = gap * dice.uniform(0.8, 1.5)
            ends = [(a + g + slants[j], edge(k, a) + g), (b - g + last, edge(k, b) + g), (b - g - last, edge(k + 1, b) - g), (a + g - slants[j], edge(k + 1, a) - g)]
            line = []
            for q, r in zip(ends, ends[1:] + ends[:1]):   # a corner taken off, and a dent between them
                n = 3 if abs(r[0] - q[0]) > abs(r[1] - q[1]) else 2
                for t in range(n):
                    c = (t + (0.12 if t == 0 else 0)) / n
                    d = dice.uniform(-.035, .035) * crooked * row
                    line.append((q[0] + (r[0] - q[0]) * c + d, q[1] + (r[1] - q[1]) * c + d))
                line.append((q[0] + (r[0] - q[0]) * (1 - .12 / n), q[1] + (r[1] - q[1]) * (1 - .12 / n)))
            t, warm = dice.randrange(92, 168), dice.uniform(-7, 9)
            fills = 255, dice.randrange(90, 200), (int(t + warm), t, int(t - warm))
            for x in (-big, 0):
                for y in (-big, 0, big):
                    for pen, fill in zip(pens, fills):
                        pen.polygon([(u + x, v + y) for u, v in line], fill=fill)
    return [i.resize((S, S), Image.LANCZOS) for i in (mask, out, tint)]


def granite(seed, dark=(84, 82, 79), light=(172, 167, 158)):
    """Its color, speckled, and its height."""
    rough = cloudy(16, seed, 0.62)
    speck = noise(512, seed + 20)
    color = timber.colored(Image.blend(rough, noise(256, seed + 21), 0.35), dark, light)
    for low, high, c in ((206, 236, (46, 45, 46)), (40, 14, (206, 200, 188))):
        color.paste(c, (0, 0), curve(speck, low, high, 150))
    return color, rough


def lichen(color, seed, much=0.0):
    """Gray green in broad patches, and ocher in small ones."""
    for cells, low, c, k in ((16, 164 - much, (158, 160, 138), 190), (32, 185 - much, (158, 126, 64), 170), (64, 186 - much, (204, 202, 186), 200)):
        where = Image.blend(noise(cells, seed + cells), cloudy(64, seed + cells + 3, 0.7), 0.42)
        color.paste(c, (0, 0), curve(where, low, low + 12, k))


def paint_wall(where, name, seed, rows, wide, gap, crooked, joint, deep):
    mask, out, tint = stones(seed, rows, wide, gap, crooked)
    color, rough = granite(seed + 40)
    lichen(color, seed + 60)
    color = ImageChops.multiply(color, tint.point([min(255, int(128 + (i - 128) * 0.9 + 74)) for i in range(256)] * 3))
    between = timber.colored(cloudy(64, seed + 90), *joint)
    color = Image.composite(color, between, mask)
    round_ = wrapped(9, mask)
    # Darker towards the joints, that have less of the sky
    shade = curve(round_, 0, 235).point([int((1 - deep) * 255 + deep * i) for i in range(256)])
    color = ImageChops.multiply(color, Image.merge('RGB', [shade] * 3))
    tall = Image.blend(curve(round_, 40, 250), wrapped(3, mask), 0.35)
    tall = ImageChops.multiply(tall, Image.blend(rough, out, 0.35).point([170 + i // 3 for i in range(256)]))
    timber.save(where, name, color, timber.normals(wrapped(1.2, tall), 1.5), 0.9)


def paint_rock(where):
    color, rough = granite(300)
    lichen(color, 360, 4)
    dice, cut = random.Random(8), Image.new('L', (S, S))
    d = ImageDraw.Draw(cut)
    for _ in range(9):   # cracks
        x, y, a = dice.randrange(S), dice.randrange(S), dice.uniform(0, math.pi)
        line = [(x, y)]
        for _ in range(dice.randrange(5, 14)):
            a += dice.uniform(-.5, .5)
            line.append((line[-1][0] + 26 * math.cos(a), line[-1][1] + 26 * math.sin(a)))
        for u in (-S, 0, S):
            for v in (-S, 0, S):
                d.line([(p + u, q + v) for p, q in line], fill=255, width=3)
    color.paste((52, 49, 46), (0, 0), cut.point([i * 170 // 255 for i in range(256)]))
    timber.save(where, 'Rock', color, timber.normals(wrapped(1.3, ImageChops.subtract(rough, wrapped(2, cut).point([i // 2 for i in range(256)]))), 1.7), 0.9)


def paint_white(where):
    """Lime over rubble: uneven, and what the rain drew down it."""
    lumps = cloudy(16, 400, 0.45)
    color = timber.colored(cloudy(8, 420, 0.6), (206, 201, 188), (238, 235, 226))
    down = lambda seed, k: timber.streaks(S, S, k, seed).transpose(Image.ROTATE_90)
    runs = ImageChops.multiply(curve(down(430, 256), 140, 220), curve(down(431, 128), 60, 170))
    color.paste((150, 144, 128), (0, 0), wrapped(1.2, runs).point([i * 120 // 255 for i in range(256)]))
    worn = Image.blend(noise(32, 440), cloudy(64, 441, 0.7), 0.45)   # where it came off
    color.paste((134, 130, 122), (0, 0), curve(worn, 190, 200, 170))
    tall = ImageChops.subtract(lumps, curve(worn, 188, 200, 40))
    timber.save(where, 'Whitewash', color, timber.normals(wrapped(2.0, tall), 1.3), 0.85)


def paint_rope(where):
    """Three strands laid round each other: a quarter of a meter along x, round it along y."""
    w, h = 256, 64
    tall = Image.new('L', (w, h))
    tall.putdata([int(255 * abs(math.sin(math.pi * (9 * x / w + 3 * y / h)))) for y in range(h) for x in range(w)])
    dust = Image.frombytes('L', (w, h), random.Random(9).randbytes(w * h))
    timber.save(where, 'Rope', timber.colored(Image.blend(tall, dust, 0.25), (72, 54, 34), (170, 142, 100)), timber.normals(tall, 0.9), 0.95)


def tinted(where, name, of, factor):
    """A material with another's pictures."""
    text = open(os.path.join(where, of + '.lmat'), encoding='utf-8').read()
    with open(os.path.join(where, name + '.lmat'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.replace('"factor": [1, 1, 1, 1]', '"factor": %s' % factor))


def paint(where):
    """Only when a file is missing or this one changed (some 10 seconds)."""
    told, now = os.path.join(where, 'stone.txt'), str(zlib.crc32(open(__file__, encoding='utf-8').read().encode()))
    pictures = [n + e for n in ('Granite wall', 'Dry stone', 'Rock', 'Whitewash', 'Rope') for e in ('_color.png', '_n.png')]
    if all(os.path.exists(os.path.join(where, n)) for n in ['stone.txt', *pictures, *(m + '.lmat' for m in MADE)]) and open(told).read() == now:
        return
    paint_wall(where, 'Granite wall', 500, 9, (1.0, 2.5), 6, 0.55, ((112, 106, 94), (162, 154, 138)), 0.42)
    paint_wall(where, 'Dry stone', 600, 13, (1.0, 2.6), 8, 1.0, ((20, 19, 17), (44, 42, 36)), 0.62)
    paint_rock(where)
    paint_white(where)
    paint_rope(where)
    tinted(where, 'Slate', 'Rock', [0.24, 0.26, 0.30, 1])
    tinted(where, 'Faded red', 'Whitewash', [0.62, 0.115, 0.08, 1])
    with open(os.path.join(where, 'Lantern glass.lmat'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('''{
  "version": 1,
  "base_color": { "factor": [0.62, 0.74, 0.74, 0.28] },
  "metal_rough": { "roughness": 0.05, "metalness": 0 },
  "alpha": { "mode": "blend" }
}
''')
    open(told, 'w', newline='\n').write(now)
