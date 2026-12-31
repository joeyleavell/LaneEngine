"""Moonglade: what stands on it besides the holes' own furniture, its materials and its light, for tools/make_scene.py:
mushrooms that throw a disc on, puffballs with rising spores, standing stones, crystals and lilies. The game knows a cap
and a puffball by their entities' names, and a material that begins with "Moon " glows after dusk (src/at_moon.lane)."""
import json, math, os, random

from shapes import cross, join, sub, unit

NAME = 'Moonglade'
LOW = 0.0            # the scene's Course.low, as in tools/course/site_moon.lane
MASONRY = False      # True: tools/masonry.py's materials are there too (walls, lighthouse, chapel, rope bridge)
# Nothing else on the course has the caps' pink, and nothing else the spores' amber
MATERIALS = [('Moon cap', [0.95, 0.06, 0.34], 0.38, 0.0), ('Moon cap spots', [1.0, 0.72, 0.84], 0.5, 0.0),
             ('Moon gills', [1.0, 0.22, 0.52], 0.7, 0.0), ('Mushroom stem', [0.62, 0.52, 0.55], 0.75, 0.0),
             ('Moon puff', [1.0, 0.52, 0.10], 0.6, 0.0), ('Puff skin', [0.34, 0.22, 0.12], 0.85, 0.0),
             ('Moon crystal', [0.10, 0.42, 0.95], 0.12, 0.0), ('Moon rune', [0.20, 0.90, 0.95], 0.5, 0.0),
             ('Moon lily', [0.55, 0.95, 1.0], 0.5, 0.0), ('Lily pad', [0.02, 0.13, 0.08], 0.45, 0.0)]
FILES = {'Standing stone': 'assets/materials/Gray cliff.lmat'}


def paint(where):
    """Writes the pictures and .lmat files of FILES into `where`, if they are not there or this file changed."""


def light(env):
    """Changes to the scene's environment, over the afternoon that make_scene.py has set."""
    env.update({'fog_density': 0.0007, 'mist_amount': 0.10, 'mist_level': 5.0, 'bloom': 0.09, 'air_mie': 1.4, 'air_distance': 1.0})


PINK, AMBER, BLUE, CYAN = [1.0, 0.25, 0.55], [1.0, 0.58, 0.18], [0.35, 0.62, 1.0], [0.45, 0.95, 1.0]


def lamp(color, candela, reach):
    """A light of an entity's: by day it is far too weak to be seen."""
    return {'light': {'kind': 'point', 'color': color, 'intensity': candela, 'range': reach, 'shadows': False}}


def put(add, mesh, spots, block, beside, spun, shapes):
    """`spots`: (kind, number): points on the ground, from the `thing` and `span` lines of the holes' file.
    `shapes`: make_scene.py's box, lathe, tube and ring. `block` makes a solid box."""
    lathe, made = shapes['lathe'], {}

    def once(name, build, material):
        if name not in made:
            made[name] = mesh(name, build(), material)
        return made[name]

    def cap(at, r, high, turn):
        """`at` its middle on the ground. Everything of it is `r` times as large as the models are."""
        top = [at[0], at[1] + high, at[2]]
        e = add('Bounce cap', -1, once('Mushroom cap', lambda: lathe(DOME, 56, 60), 'Moon cap'), top, turn, scale=round(r, 3))
        add('Spots', e, once('Mushroom spots', lambda: cap_spots(lathe), 'Moon cap spots'), casts_shadows=False)
        add('Gills', e, once('Mushroom gills', lambda: lathe(GILLS, 56, 60), 'Moon gills'))
        long = max(1.0, (high + 1.0) / r + 0.1)
        long = round(long * 2) / 2      # (few models for many mushrooms)
        add('Stem', e, once('Mushroom stem %.1f' % long, lambda: lathe([(0.27, -long), (0.20, -long * 0.5), (0.16, -0.25), (0.20, -0.04)], 24, 60), 'Mushroom stem'))
        # Two steps of boxes, turned about each other: eight corners below, six above
        big = r >= 2.0
        for n, wide, y0, y1 in ((4, 0.985, -0.10, 0.045), (3, 0.62, 0.0, 0.092)) if big else ((3, 1.0, -0.12, 0.06),):
            for k in range(n):
                a = math.pi / n / 2
                block((top[0], top[1] + (y0 + y1) / 2 * r, top[2]), (wide * r * math.cos(a), (y1 - y0) / 2 * r, wide * r * math.sin(a)), spun(math.pi * k / n))
        tall = high + 0.6 - 0.1 * r
        block((top[0], top[1] - 0.1 * r - tall / 2, top[2]), (0.15 * r, tall / 2, 0.15 * r), spun(0.4))
        if big:
            add('Cap light', -1, None, (top[0], top[1] - 0.35 * r, top[2]), **lamp(PINK, round(0.55 * r, 2), round(3.2 * r, 1)))
            add('Cap light', -1, None, (top[0], top[1] + 1.5, top[2]), **lamp(PINK, 0.8, 7.0))

    def stone(at, tall, yaw, k):
        """A standing stone, its broad side across the way that yaw looks. The models are 4 m high."""
        s = round(tall / 4, 3)
        e = add('Standing stone', -1, once('Standing stone %d' % k, lambda: slab(k, 1.5, 5.0, 0.85, 1.0), 'Standing stone'), at, yaw, scale=s)
        add('Runes', e, once('Runes %d' % k, lambda: runes(k), 'Moon rune'), casts_shadows=False)
        block((at[0], at[1] + tall / 2 - 0.3, at[2]), (0.66 * s, tall / 2 + 0.3, 0.38 * s), spun(yaw))

    for (what, n), points in sorted(spots.items()):
        for i, at in enumerate(points):
            dice = random.Random('%s %d %.1f %.1f' % (what, n, at[0], at[2]))
            yaw = math.radians(n)
            if what == 'cap':
                cap(at, n // 100 / 10, n % 100 / 10, dice.uniform(0, math.tau))
            elif what == 'nursery':
                for k in range(13):     # (site_moon.lane's nursery_at; the hollow's floor is level)
                    a, far = k * 2.39996, 3.4 + 8.2 * math.sqrt((k + 0.5) / 13)
                    cap((at[0] + math.cos(a) * far, at[1], at[2] + math.sin(a) * far), 1.0 + 0.45 * (k * 5 % 7) / 6, 0.55 + 0.25 * (k * 3 % 5) / 4, a)
                for k in range(3):
                    a = k * math.tau / 3
                    add('Cap light', -1, None, (at[0] + 7 * math.cos(a), at[1] + 1.4, at[2] + 7 * math.sin(a)), **lamp(PINK, 1.4, 9.0))
            elif what == 'spores':
                e = add('Spore vent', -1, once('Puffball', lambda: puffball(lathe), 'Puff skin'), at, dice.uniform(0, math.tau))
                add('Mouth', e, once('Puffball mouth', lambda: lathe([(0.0, 0.50), (0.36, 0.52), (0.42, 0.60), (0.30, 0.70), (0.0, 0.72)], 20, 60), 'Moon puff'))
                block((at[0], at[1] + 0.3, at[2]), (0.42, 0.3, 0.42), spun(0))
                add('Spore light', -1, None, (at[0], at[1] + 1.6, at[2]), **lamp(AMBER, 3.0, 12.0))
            elif what == 'menhir':
                stone(at, 3.0 + 0.5 * dice.random(), yaw, dice.randrange(4))
            elif what == 'stonering':
                # Ten about the way through, and a gate where one comes in and where one goes out
                for k in range(10):
                    a = yaw + math.radians(18 + 36 * k)
                    gate = k in (0, 4, 5, 9)
                    stone((at[0] + 9 * math.sin(a), at[1], at[2] - 9 * math.cos(a)), 4.0 if gate else 2.5 + dice.random(), -a, k % 4)
                for side in (0, math.pi):
                    a, far = yaw + side, 9 * math.cos(math.radians(18))
                    top = (at[0] + far * math.sin(a), at[1] + 4.25, at[2] - far * math.cos(a))
                    add('Lintel', -1, once('Lintel', lambda: slab(9, 6.9, 0.75, 0.95, 0.0), 'Standing stone'), (top[0], top[1] - 0.375, top[2]), -a)
                    block(top, (3.4, 0.36, 0.44), spun(-a))
                add('Rune light', -1, None, (at[0], at[1] + 1.0, at[2]), **lamp(CYAN, 2.2, 13.0))
            elif what == 'shards':
                grown = random.Random(n)
                e = add('Shards', -1, mesh('Shards %d' % n, shards(grown), 'Moon crystal'), at, yaw)
                block((at[0], at[1] + 1.2, at[2]), (0.55, 1.5, 0.55), spun(yaw))
                add('Crystal light', -1, None, (at[0], at[1] + 3.4, at[2]), **lamp(BLUE, 3.0, 12.0))
            elif what == 'lilies':
                pond = min(ponds(), key=lambda w: min(math.dist(q, (at[0], at[2])) for q in w['outline']))
                for k in range(15):
                    a, far = dice.uniform(0, math.tau), n * math.sqrt(dice.random())
                    x, z = at[0] + math.cos(a) * far, at[2] + math.sin(a) * far
                    e = add('Lily pad', -1, once('Lily pad', lambda: lathe([(0.52, 0.0), (0.55, 0.02), (0.0, 0.012)], 18, 70), 'Lily pad'), (x, pond['level'] + 0.01, z), a,
                            scale=round(dice.uniform(0.7, 1.3), 2))
                    if k % 3 != 2:
                        add('Lily', e, once('Lily', lily, 'Moon lily'), (0, 0.02, 0), casts_shadows=False)
                    if k % 4 == 0:
                        add('Lily light', -1, None, (x, pond['level'] + 0.6, z), **lamp(CYAN, 1.3, 8.0))
            elif what == 'great':
                for k in range(8):
                    a = k * math.tau / 8
                    add('Tree light', -1, None, (at[0] + 10 * math.cos(a), at[1] + (3.0 if k % 2 else 9.0), at[2] + 10 * math.sin(a)), **lamp(CYAN, 6.0, 20.0))
        if what == 'weepers':
            (x0, y0, z0), (x1, y1, z1) = points
            for k in range(4):
                u = (k + 0.5) / 4
                add('Tree light', -1, None, (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + 3.2, z0 + (z1 - z0) * u), **lamp(CYAN, 2.4, 11.0))


def ponds():
    """Those of the land that tools/course made."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return json.load(open(os.path.join(here, 'Moon.lterrain'), encoding='utf-8'))['water']['still']


# Of a mushroom one meter in radius, about the middle of its rim: (radius, height)
GILLS = [(0.14, -0.05), (0.5, -0.095), (0.90, -0.105), (0.975, -0.08)]
DOME = [(0.975, -0.08), (1.0, -0.045), (0.99, -0.01)] + [(r, round(0.11 * (1 - r ** 2.2), 4)) for r in (0.95, 0.88, 0.78, 0.66, 0.52, 0.36, 0.18, 0.0)]


def cap_spots(lathe):
    dice, parts, at = random.Random(5), [], []
    for _ in range(400):
        a, d, r = dice.uniform(0, math.tau), math.sqrt(dice.random()) * 0.86, dice.uniform(0.045, 0.11)
        x, z = d * math.cos(a), d * math.sin(a)
        if all(math.dist((x, z), q[:2]) > r + q[2] + 0.05 for q in at):
            at.append((x, z, r))
    for x, z, r in at[:26]:
        y = 0.11 * (1 - math.hypot(x, z) ** 2.2)
        pos, nrm, idx = lathe([(r, -0.03), (r * 0.9, 0.007), (r * 0.5, 0.013), (0.0, 0.015)], 12, 80)
        parts.append(([(p[0] + x, p[1] + y, p[2] + z) for p in pos], nrm, idx))
    return join(*parts)


def puffball(lathe):
    line = [(0.42, -0.25), (0.60, 0.10), (0.64, 0.32), (0.56, 0.54), (0.42, 0.66), (0.40, 0.60), (0.36, 0.52)]
    pos, nrm, idx = lathe(line, 20, 70)
    parts = [(pos, nrm, idx)]
    for k, (x, z, s) in enumerate(((0.95, 0.3, 0.42), (-0.5, 0.85, 0.5), (-0.75, -0.6, 0.36), (0.45, -0.9, 0.3))):
        parts.append(([(p[0] * s + x, p[1] * s, p[2] * s + z) for p in pos], nrm, idx))
    return join(*parts)


def slab(seed, wide, tall, deep, under):
    """A rough stone, `under` meters of it in the ground, a little narrower to its top: with pictures a square of 3 m."""
    dice = random.Random(40 + seed)
    around, up = 14, 9
    lean, rows = (dice.uniform(-.12, .12), dice.uniform(-.08, .08)), []
    for j in range(up + 1):
        v = j / up
        slim = (1 - 0.24 * v ** 1.5) * (0.80 if j == up else 1.0)
        row = []
        for i in range(around):
            a = i / around * math.tau
            c, s = math.cos(a), math.sin(a)
            r = (abs(c) ** 5 + abs(s) ** 5) ** -0.2 * dice.uniform(0.93, 1.05)
            row.append((c * r * wide / 2 * slim + lean[0] * v, v * tall - under + (dice.uniform(-.10, .10) if 0 < j else 0), s * r * deep / 2 * slim + lean[1] * v))
        rows.append(row)
    pos, nrm, idx, uv = [], [], [], []

    def face(q):
        n = unit(cross(sub(q[2], q[0]), sub(q[1], q[0])))
        b = len(pos)
        for p in q:
            pos.append(p)
            nrm.append(n)
            uv.append((p[0] / 3, p[2] / 3) if abs(n[1]) > 0.7 else (p[0] / 3, -p[1] / 3) if abs(n[2]) > abs(n[0]) else (p[2] / 3, -p[1] / 3))
        for k in range(1, len(q) - 1):
            idx.extend([b, b + k + 1, b + k])

    for a, b in zip(rows, rows[1:]):
        for i in range(around):
            j = (i + 1) % around
            face([a[i], a[j], b[j], b[i]])
    top = rows[-1]
    mid = tuple(sum(p[k] for p in top) / around + (0.06 if k == 1 else 0) for k in range(3))
    for i in range(around):
        face([top[i], top[(i + 1) % around], mid])
    return pos, nrm, idx, uv


def bar(a, b, thick, z):
    """A flat stroke from a to b (x, y), seen from both sides of the stone, at z and -z."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy)
    ox, oy = -dy / l * thick / 2, dx / l * thick / 2
    parts = []
    for e in (1, -1):
        q = [(a[0] + ox, a[1] + oy, e * z), (a[0] - ox, a[1] - oy, e * z), (b[0] - ox, b[1] - oy, e * z), (b[0] + ox, b[1] + oy, e * z)]
        # (thick enough to be out of the stone all along)
        n = (0, 0, e)
        way = cross(sub(q[1], q[0]), sub(q[2], q[0]))[2] * e > 0
        parts.append((q, [n] * 4, [0, 1, 2, 0, 2, 3] if way else [0, 2, 1, 0, 3, 2]))
    return join(*parts)


def runes(seed):
    dice, parts, y = random.Random(90 + seed), [], 2.95
    for _ in range(4):
        z = 0.50 - 0.035 * y
        parts.append(bar((0, y), (0, y - 0.42), 0.05, z))
        for _ in range(dice.choice((1, 2, 2))):
            h, e = dice.uniform(0.05, 0.35), dice.choice((-1, 1))
            parts.append(bar((0, y - h), (e * 0.17, y - h + dice.choice((-0.12, 0.0, 0.12))), 0.05, z))
        y -= 0.62
    return join(*parts)


def shards(dice):
    """Crystals out of one root, the middle one the tallest."""
    parts = []
    for k in range(7):
        tall, r = (3.4, 0.42) if k == 0 else (dice.uniform(1.0, 2.5), dice.uniform(0.16, 0.32))
        a, tilt = dice.uniform(0, math.tau), 0.08 if k == 0 else dice.uniform(0.25, 0.75)
        way = (math.sin(tilt) * math.cos(a), math.cos(tilt), math.sin(tilt) * math.sin(a))
        u = unit(cross(way, (0.3, 0.1, 0.9)))
        v = cross(way, u)
        foot = (0.35 * way[0], -0.4, 0.35 * way[2])
        ring = lambda h, s: [tuple(foot[j] + way[j] * h + (u[j] * math.cos(i / 6 * math.tau) + v[j] * math.sin(i / 6 * math.tau)) * r * s for j in range(3)) for i in range(6)]
        low, high = ring(0, 0.8), ring(tall * 0.8, 1.0)
        tip = tuple(foot[j] + way[j] * tall for j in range(3))
        pos, nrm, idx = [], [], []
        for i in range(6):
            j = (i + 1) % 6
            for q in ([low[i], low[j], high[j], high[i]], [high[i], high[j], tip]):
                n = unit(cross(sub(q[1], q[0]), sub(q[2], q[0])))
                mid = tuple(sum(p[c] for p in q) / len(q) - foot[c] for c in range(3))
                along = sum(mid[c] * way[c] for c in range(3))
                out = sum((mid[c] - way[c] * along) * n[c] for c in range(3)) > 0
                b = len(pos)
                pos += q
                nrm += [n if out else tuple(-c for c in n)] * len(q)
                for m in range(1, len(q) - 1):
                    idx += [b, b + m, b + m + 1] if out else [b, b + m + 1, b + m]
        parts.append((pos, nrm, idx))
    return join(*parts)


def lily():
    """An open flower: three rings of pointed petals, seen from both sides."""
    pos, nrm, idx = [], [], []
    for n, r, y, rise, turn in ((8, 0.24, 0.03, 0.09, 0.0), (8, 0.19, 0.05, 0.16, 0.39), (6, 0.11, 0.07, 0.19, 0.2)):
        for k in range(n):
            a = k / n * math.tau + turn
            c, s = math.cos(a), math.sin(a)
            w = r * 0.30
            q = [(0.02 * c, y, 0.02 * s), (0.6 * r * c - w * s, y + rise * 0.45, 0.6 * r * s + w * c), (r * c, y + rise, r * s), (0.6 * r * c + w * s, y + rise * 0.45, 0.6 * r * s - w * c)]
            m = unit((-rise * c, r, -rise * s))
            for e in (1, -1):
                b = len(pos)
                pos += q
                nrm += [tuple(e * x for x in m)] * 4
                way = sum(p * x for p, x in zip(cross(sub(q[1], q[0]), sub(q[2], q[0])), m)) * e > 0
                idx += [b, b + 1, b + 2, b, b + 2, b + 3] if way else [b, b + 2, b + 1, b, b + 3, b + 2]
    return pos, nrm, idx
