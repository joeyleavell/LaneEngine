"""Redstone: what stands on it besides the holes' own furniture, its materials and its light, for tools/make_scene.py.

`thing arch x,z yaw` (its opening looks along z), `thing hoodoo x,z N` and `thing balanced x,z N` (N: which one it is),
`thing windpump x,z yaw`, and `span updraft x,z x,z`: air that rises along a line, for canyon_air in src/at_canyon.lane."""
import math, random

import masonry
import timber
from masonry import flat_uv, turned
from timber import Part, cross, dot, plus, sub, unit

NAME = 'Redstone'
LOW = 0.0            # the scene's Course.low, as in tools/course/site_canyon.lane
MASONRY = True       # (for the rope bridge)
MATERIALS = [('Far sand', [0.33, 0.155, 0.075], 1.0, 0.0), ('Vulture', [0.022, 0.017, 0.015], 0.9, 0.0),
             ('Tin', [0.42, 0.40, 0.37], 0.55, 0.8), ('Rust', [0.20, 0.075, 0.035], 0.85, 0.2)]
FILES = {'Red rock': 'assets/materials/Red sandstone cliff.lmat'}   # the cliffs' own, which tools/course bakes
RIM = 62.4           # the land's height at its edge, as in site_canyon.lane
ROCK = 9.0           # meters that its picture covers, as on the land


def paint(where):
    """Nothing is painted for it."""


def light(env):
    """The end of a hot day: the sun low in the west-southwest, on the walls that look there; dust in the air."""
    turn, up = math.radians(252.0), math.radians(22.0)
    env.update({
        'sun_toward': [math.sin(turn) * math.cos(up), math.sin(up), -math.cos(turn) * math.cos(up)],
        'sun_color': [1.0, 0.92, 0.80],
        'ev100': 13.0, 'air_mie': 2.1, 'air_distance': 1.25,
        'fog_density': 0.0006, 'fog_height': 0.0, 'fog_falloff': 0.012, 'fog_distance': 110.0, 'fog_anisotropy': 0.7,
        'mist': False,
        'wind_trails': 0.7,
        'shadow_distance': 220.0,
        'bloom': 0.08,
    })
    for c in env.get('clouds', []):
        c['coverage'] = 0.16 if c['kind'] == 'cumulus' else 0.42


# ---------------------------------------------------------------------------
# Rock

def grain(*k):
    h = 2166136261
    for v in k:
        h = ((h ^ (v & 0xFFFF)) * 16777619) & 0xFFFFFFFF
        h ^= h >> 13
    return (h & 0xFFFF) / 65535.0


def lumps(p, size, seed=0):
    """Smooth noise in space, -1 to 1."""
    q = [c / size for c in p]
    i = [math.floor(c) for c in q]
    t = [(c - f) ** 2 * (3 - 2 * (c - f)) for c, f in zip(q, i)]
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[0] if a else 1 - t[0]) * (t[1] if b else 1 - t[1]) * (t[2] if c else 1 - t[2])
                out += w * grain(i[0] + a, i[1] + b, i[2] + c, seed)
    return out * 2 - 1


def beds(y, seed=0):
    """How far a layer of the rock stands out at that height, about -1 to 1: hard ones in ledges, soft ones cut back."""
    a = math.sin(y * 1.9 + seed) + 0.6 * math.sin(y * 4.3 + seed * 2.7) + 0.35 * math.sin(y * 9.1 + seed)
    return max(-1.0, min(1.0, a * 0.9))


def skin(p, rows, top=True):
    """A closed skin over rings of as many points each, smooth, with the picture laid on so that its layers lie level."""
    n, m = len(rows[0]), len(rows)
    mid = [tuple(sum(q[i] for q in r) / n for i in range(3)) for r in rows]
    nrm = []
    for j, r in enumerate(rows):
        line = []
        for i, q in enumerate(r):
            a = sub(r[(i + 1) % n], r[i - 1])
            b = sub(rows[min(j + 1, m - 1)][i], rows[max(j - 1, 0)][i])
            v = unit(cross(a, b))
            line.append(v if dot(v, sub(q, mid[j])) > 0 else tuple(-c for c in v))
        nrm.append(line)
    for j in range(m - 1):
        for i in range(n):
            k = (i + 1) % n
            quad = [(j, i), (j, k), (j + 1, k), (j + 1, i)]
            at, ways = [rows[a][b] for a, b in quad], [nrm[a][b] for a, b in quad]
            way = unit(tuple(sum(c) for c in zip(*ways)))
            b0 = len(p.pos)
            p.pos += at
            p.nrm += ways
            p.uv += [flat_uv(q, way, ROCK) for q in at]
            out = dot(cross(sub(at[1], at[0]), sub(at[2], at[0])), way) > 0
            p.idx += [b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3] if out else [b0, b0 + 2, b0 + 1, b0, b0 + 3, b0 + 2]
    if top:
        p.face(list(rows[-1]), (0, 1, 0), [flat_uv(q, (0, 1, 0), ROCK) for q in rows[-1]])


WIDE, TALL = 15.5, 16.5   # of the arch's middle line: half its width, and its height


def arch_at(t):
    """Its middle line, t from 0 to 1, foot to foot, and how thick it is there."""
    if t < 0.12 or t > 0.88:   # the feet go down into the ground
        e = -1 if t < 0.5 else 1
        d = (0.12 - min(t, 1 - t)) / 0.12
        return (e * (WIDE + 0.8 * d), 4.0 - 8.5 * d, 0.0), 4.0 + 1.6 * d
    a = math.pi * (1 - (t - 0.12) / 0.76)
    high = math.sin(a)
    return (WIDE * math.cos(a), 4.0 + (TALL - 4.0) * high, 1.4 * math.sin(a * 2)), 4.0 - 1.5 * high


def arch():
    """A natural arch: 11 m to each side is open, 13 m up. Its boxes: middle, half, and the lift of their x."""
    p, rows, n, m = Part(), [], 22, 54
    for j in range(m + 1):
        t = j / m
        (c, r), (a, _), (b, _) = arch_at(t), arch_at(max(t - .01, 0)), arch_at(min(t + .01, 1))
        d = unit(sub(b, a))
        u = unit(cross((0, 0, 1), d))
        ring = []
        for i in range(n):
            w = i / n * math.tau
            way = plus(tuple(x * math.cos(w) for x in u), (0, 0, 1), math.sin(w) * 1.12)
            q = plus(c, way, r)
            much = 1 + 0.25 * lumps(q, 5.5, 3) + 0.09 * lumps(q, 1.7, 5) + 0.07 * beds(q[1], 1.0) * (1 - abs(d[0]) * 0.6)
            ring.append(plus(c, way, r * much))
        rows.append(ring)
    skin(p, rows, False)
    solid = []
    for k in range(16):
        t0, t1 = 0.02 + 0.96 * k / 16, 0.02 + 0.96 * (k + 1) / 16
        (a, r0), (b, r1) = arch_at(t0), arch_at(t1)
        r = (r0 + r1) / 2 * 0.86
        solid.append((tuple((x + y) / 2 for x, y in zip(a, b)), (math.dist(a, b) / 2 + 0.35, r, r), math.atan2(b[1] - a[1], b[0] - a[0])))
    return p.done(), solid


def pillar(line, seed, n=16, rough=0.14, step=0.32):
    """A tower of rock: (radius, height) from its foot up, worn in layers."""
    p, rows = Part(), []
    lean = [grain(seed, 1) * 0.12 - 0.06, grain(seed, 2) * 0.12 - 0.06]
    low, high = line[0][1], line[-1][1]
    count = max(int((high - low) / step), 6)
    for j in range(count + 1):
        y = low + (high - low) * j / count
        for (r0, y0), (r1, y1) in zip(line, line[1:]):
            if y0 <= y <= y1 + 1e-6:
                t = (y - y0) / max(y1 - y0, 1e-6)
                r = r0 + (r1 - r0) * t * t * (3 - 2 * t)
                break
        ring = []
        for i in range(n):
            a = i / n * math.tau
            q = (math.cos(a) * r, y, math.sin(a) * r)
            k = r * (1 + rough * lumps(plus(q, (seed * 7.0, 0, 0)), max(r * 1.3, 0.8), seed) + 0.09 * beds(y, seed))
            ring.append((math.cos(a) * k + lean[0] * max(y, 0), y, math.sin(a) * k + lean[1] * max(y, 0)))
        rows.append(ring)
    skin(p, rows)
    return p.done(), lean


HOODOOS = [   # feet, neck and cap
    [(2.3, -1.2), (1.9, 1.0), (1.25, 3.4), (0.95, 5.4), (1.75, 6.0), (1.7, 7.0), (0.7, 7.6)],
    [(1.8, -1.2), (1.5, 1.6), (0.85, 3.8), (1.35, 4.3), (1.25, 5.0), (0.5, 5.4)],
    [(3.0, -1.2), (2.4, 2.0), (1.8, 5.0), (1.3, 8.2), (2.2, 8.9), (2.0, 10.2), (0.8, 11.0)],
    [(1.5, -1.2), (1.3, 0.8), (0.7, 2.4), (1.1, 2.8), (1.0, 3.5), (0.4, 3.8)],
]


def solids(line, lean, share=0.80):
    """Boxes for one: between its corners, two and two turned against each other where it is wide."""
    out = []
    for (r0, y0), (r1, y1) in zip(line, line[1:]):
        if y1 <= 0.3:
            continue
        y0 = max(y0, -0.6)
        r, y = (r0 + r1) / 2 * share, (y0 + y1) / 2
        turns = (0.0, math.pi / 4) if r > 1.2 else (0.4,)
        for turn in turns:
            out.append(((lean[0] * max(y, 0), y, lean[1] * max(y, 0)), (r, (y1 - y0) / 2, r), turn))
    return out


BALANCED = [(2.6, -1.0), (2.0, 0.8), (1.0, 2.3), (0.55, 2.9), (1.9, 3.7), (2.7, 4.9), (2.6, 6.2), (1.2, 7.3)]


# ---------------------------------------------------------------------------
# The wind pump: a tower of poles, a wheel that src/at_canyon.lane turns, and a tank

def pump_tower():
    p, dice = Part(), random.Random(21)
    top, foot, high = 0.38, 1.45, 9.2
    corner = lambda x, z, y: (x * (foot + (top - foot) * y / high), y, z * (foot + (top - foot) * y / high))
    legs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for x, z in legs:
        timber.log(p, corner(x, z, -0.5), corner(x, z, high), 0.085, 0.06, dice, 8)
    for k in range(4):
        y0, y1 = 0.6 + k * 2.1, 0.6 + (k + 1) * 2.1
        for (x0, z0), (x1, z1) in zip(legs, legs[1:] + legs[:1]):
            timber.board(p, corner(x0, z0, y1), corner(x1, z1, y1), 0.10, 0.035, (0, 1, 0), dice)
            a, b = ((x0, z0), (x1, z1)) if k % 2 else ((x1, z1), (x0, z0))
            timber.board(p, corner(*a, y0), corner(*b, y1), 0.08, 0.03, (0, 0, 1) if x0 != x1 else (1, 0, 0), dice)
    for x in (-0.32, 0.0, 0.32):   # to stand on under the wheel
        timber.board(p, (x, high - 0.75, -0.75), (x, high - 0.75, 0.75), 0.28, 0.04, (0, 1, 0), dice)
    timber.log(p, (0, 0, 0), (0, high, 0), 0.03, 0.03, dice, 6)
    return p.done()


def blade(p, a, r0, r1, wide, pitch):
    """A tin blade of the wheel, seen from both sides."""
    c, s = math.cos(a), math.sin(a)
    out, on = (c, s, 0), (-s, c, 0)
    for side in (1, -1):
        quad = []
        for r, w in ((r0, wide * 0.55), (r1, wide)):
            ends = [plus(plus(tuple(x * r for x in out), on, e * w / 2 * math.cos(pitch)), (0, 0, 1), e * w / 2 * math.sin(pitch) + side * 0.003) for e in (-1, 1)]
            quad += ends if r == r0 else ends[::-1]
        n = unit(cross(sub(quad[1], quad[0]), sub(quad[2], quad[0])))
        n = n if n[2] * side > 0 else tuple(-x for x in n)
        p.face(quad, n, [(0, 0), (1, 0), (1, 1), (0, 1)])


def pump_wheel(tube, ring):
    tin, rust = Part(), Part()
    for k in range(18):
        blade(tin, k / 18 * math.tau, 0.55, 1.65, 0.46, 0.55)
    for r in (0.6, 1.45):
        pos, nrm, idx = ring(r, 0.0, 0.016)
        b = len(rust.pos)
        rust.pos += [(x, z, y) for x, y, z in pos]
        rust.nrm += [(x, z, y) for x, y, z in nrm]
        rust.uv += [(0, 0)] * len(pos)
        rust.idx += [b + i for t in zip(idx[::3], idx[2::3], idx[1::3]) for i in t]
    for k in range(6):
        a = k / 6 * math.tau
        pos, nrm, idx = tube([(0, 0, -0.05), (1.45 * math.cos(a), 1.45 * math.sin(a), 0)], 0.014)
        b = len(rust.pos)
        rust.pos, rust.nrm, rust.uv, rust.idx = rust.pos + pos, rust.nrm + nrm, rust.uv + [(0, 0)] * len(pos), rust.idx + [b + i for i in idx]
    return tin.done(), rust.done()


def pump_tail():
    p = Part()
    for side in (1, -1):
        p.face([(side * 0.004, -0.06, 0.4), (side * 0.004, -0.50, 1.9), (side * 0.004, -0.42, 2.7), (side * 0.004, 0.42, 2.7), (side * 0.004, 0.50, 1.9), (side * 0.004, 0.06, 0.4)],
               (side, 0, 0), [(0, 0)] * 6)
    return p.done()


def tank():
    p, dice, n = Part(), random.Random(5), 30
    for k in range(n):
        a = (k + .5) / n * math.tau
        c, s = math.cos(a), math.sin(a)
        timber.board(p, (1.75 * c, -0.3, 1.75 * s), (1.75 * c, 1.55 + dice.uniform(-.02, .02), 1.75 * s), math.tau * 1.77 / n, 0.05, (c, 0, s), dice)
    return p.done()


# ---------------------------------------------------------------------------
# What lies beyond the land, and what is over it

def far_desert():
    """Sand from the land's edge to the horizon, and the mesas that stand on it."""
    sand, rock_, dice = Part(), Part(), random.Random(14)
    n, reach = 128, [511.6, 560, 640, 780, 1000, 1350, 1850, 2600, 3850]
    rows = []
    for j, r in enumerate(reach):
        round_ = min(1.0, (r - 511.6) / 1200)
        row = []
        for i in range(n):
            a = (i + .5) / n * math.tau
            c, s = math.cos(a), math.sin(a)
            far = r * (round_ + (1 - round_) / max(abs(c), abs(s)))
            x, z = c * far, s * far
            y = RIM - 0.12 + (0 if j == 0 else min(1, (r - 511.6) / 500) * (3.0 * lumps((x, 0, z), 260, 9) + 5 * lumps((x, 0, z), 900, 4)))
            row.append((x, y, z))
        rows.append(row)
    # (its inner corners are the land's own)
    for i in range(n):
        x, y, z = rows[0][i]
        k = 511.6 / max(abs(x), abs(z))
        rows[0][i] = (x * k, y, z * k)
    b = len(sand.pos)
    for j, row in enumerate(rows):
        for i, q in enumerate(row):
            e, f = sub(row[(i + 1) % n], row[i - 1]), sub(rows[min(j + 1, len(rows) - 1)][i], rows[max(j - 1, 0)][i])
            v = unit(cross(e, f))
            sand.pos.append(q)
            sand.nrm.append(v if v[1] > 0 else tuple(-c for c in v))
            sand.uv.append((q[0] / 40, q[2] / 40))
    for j in range(len(rows) - 1):
        for i in range(n):
            q = [b + j * n + i, b + j * n + (i + 1) % n, b + (j + 1) * n + (i + 1) % n, b + (j + 1) * n + i]
            up = cross(sub(sand.pos[q[1]], sand.pos[q[0]]), sub(sand.pos[q[2]], sand.pos[q[0]]))[1] > 0
            sand.idx += [q[0], q[1], q[2], q[0], q[2], q[3]] if up else [q[0], q[2], q[1], q[0], q[3], q[2]]
    # Mesas, buttes and a few spires: degrees from north over east, meters off, half the width, height
    for way, far, wide, high in ((20, 2300, 260, 150), (31, 1500, 60, 120), (48, 2900, 420, 190), (75, 1900, 150, 130), (98, 2600, 300, 170), (118, 1400, 45, 100),
                                 (139, 2400, 380, 140), (163, 1700, 110, 150), (180, 2900, 340, 210), (204, 1900, 190, 120), (222, 2700, 90, 220), (229, 2850, 60, 190),
                                 (247, 2300, 330, 150), (268, 1500, 85, 140), (277, 2700, 420, 200), (301, 1900, 160, 160), (318, 2900, 260, 230), (338, 1600, 70, 110), (351, 2600, 210, 180)):
        a = math.radians(way)
        at, seed = (math.sin(a) * far, RIM - 8, -math.cos(a) * far), way
        line = [(1.0 + 1.5 * high / wide, 0.0), (1.0 + 0.85 * high / wide, 0.22), (1.0 + 0.36 * high / wide, 0.45), (1.0 + .05, 0.56), (1.0, 0.74), (0.97, 0.76), (0.94, 0.98), (0.80, 1.0)]
        rings = []
        for k, y in line:
            ring = []
            for i in range(40):
                w = i / 40 * math.tau
                d = (math.cos(w), 0, math.sin(w))
                q = tuple(c * 2.2 for c in d)
                shape = 1 + 0.42 * lumps(q, 1.0, seed) + 0.16 * lumps(q, 0.35, seed + 1)
                ring.append((at[0] + d[0] * wide * k * shape, at[1] + y * high, at[2] + d[2] * wide * k * shape * 0.8))
            rings.append(ring)
        first = len(rock_.uv)
        skin(rock_, rings)
        rock_.uv[first:] = [(u * ROCK / 90, v * ROCK / 90) for u, v in rock_.uv[first:]]
    return sand.done(), rock_.done()


def vulture():
    """One that soars, its head at -z: 2.6 m from tip to tip, larger than life so that one sees it."""
    p = Part()

    def flat(points):
        for side in (1, -1):
            q = [plus(a, (0, 1, 0), side * 0.006) for a in points]
            n = unit(cross(sub(q[1], q[0]), sub(q[2], q[0])))
            p.face(q, n if n[1] * side > 0 else tuple(-c for c in n), [(0, 0)] * len(q))
    for e in (-1, 1):
        flat([(e * 0.07, 0.02, -0.20), (e * 0.70, 0.17, -0.30), (e * 0.70, 0.17, 0.10), (e * 0.07, 0.02, 0.22)])
        flat([(e * 0.70, 0.17, -0.30), (e * 1.10, 0.25, -0.22), (e * 1.06, 0.25, 0.08), (e * 0.70, 0.17, 0.10)])
        for k in range(5):   # its fingers
            z = -0.20 + k * 0.065
            flat([(e * 1.07, 0.25, z), (e * (1.36 - k * 0.035), 0.32, z - 0.05 + k * 0.045), (e * (1.35 - k * 0.035), 0.32, z + k * 0.045), (e * 1.06, 0.25, z + 0.055)])
    flat([(-0.06, 0.0, 0.20), (0.06, 0.0, 0.20), (0.17, 0.0, 0.62), (-0.17, 0.0, 0.62)])
    q = turned
    body = Part()
    q(body, [(0.0, -0.46), (0.035, -0.42), (0.04, -0.32), (0.11, -0.16), (0.12, 0.05), (0.07, 0.24), (0.0, 0.32)], 10, 3.0, 1)
    b = len(p.pos)
    p.pos += [(x, z * 0.85, y) for x, y, z in body.pos]
    p.nrm += [unit((x, z / 0.85, y)) for x, y, z in body.nrm]
    p.uv += body.uv
    p.idx += [b + i for t in zip(body.idx[::3], body.idx[2::3], body.idx[1::3]) for i in t]
    return p.done()


def put(add, mesh, spots, block, beside, spun, shapes):
    """`spots`: (kind, number): points on the ground, from the `thing` and `span` lines of the holes' file.
    `shapes`: make_scene.py's box, lathe, tube and ring. `block` makes a solid box."""
    made = {}

    def once(name, build):
        if name not in made:
            made[name] = build()
        return made[name]
    for (what, n), points in sorted(spots.items()):
        if what == 'updraft':
            for a, b in zip(points, points[1:]):
                add('Rising air', -1, None, [(p + q) / 2 if i != 1 else min(p, q) for i, (p, q) in enumerate(zip(a, b))],
                    math.atan2(-(b[2] - a[2]), b[0] - a[0]), scale=round(math.hypot(b[0] - a[0], b[2] - a[2]) / 2, 2))
            continue
        for at in points:
            yaw = math.radians(n)
            if what == 'arch':
                part, solid = arch()
                add('Arch', -1, mesh('Arch', part, 'Red rock'), at, yaw)
                for mid, half, up in solid:
                    block(beside(at, yaw, *mid), half, spun(yaw, up))
            elif what in ('hoodoo', 'balanced'):
                line = BALANCED if what == 'balanced' else HOODOOS[n % len(HOODOOS)]
                m, lean = once((what, n), lambda: (lambda r: (mesh('%s %d' % (what.capitalize(), n), r[0], 'Red rock'), r[1]))(pillar(line, n + 3, 18, 0.16)))
                turn = grain(round(at[0]), round(at[2])) * math.tau
                add(what.capitalize(), -1, m, at, turn)
                for mid, half, by in solids(line, lean):
                    block(beside(at, turn, *mid), half, spun(turn + by))
            elif what == 'windpump':
                add('Wind pump', -1, mesh('Wind pump', pump_tower(), 'Timber'), at, yaw)
                head = add('Head', -1, None, (at[0], at[1] + 9.45, at[2]), math.radians(124.0))   # (its wheel into the wind)
                tin, rust = pump_wheel(shapes['tube'], shapes['ring'])
                wheel = add('Wind wheel', head, mesh('Wind wheel', tin, 'Tin'), (0, 0, -0.5))
                add('Rims', wheel, mesh('Wind wheel rims', rust, 'Rust'))
                add('Tail', head, mesh('Wind pump tail', pump_tail(), 'Rust'))
                add('Axle', head, mesh('Wind pump axle', shapes['tube']([(0, 0, -0.55), (0, 0, 0.5)], 0.05, 8), 'Rust'))
                for k in range(3):
                    r = 1.2 - 0.36 * k
                    block(beside(at, yaw, 0, 1.4 + 3.0 * k, 0), (r, 1.5, r), spun(yaw))
                side = beside(at, yaw, 4.2, 0, 0.8)
                add('Tank', -1, mesh('Tank', tank(), 'Timber'), side, yaw)
                add('Water', -1, mesh('Tank water', shapes['lathe']([(1.74, 1.30), (0.0, 1.301)], 32), 'Window'), side)
                for by in (0, math.pi / 4):
                    block((side[0], side[1] + 0.6, side[2]), (1.45, 0.95, 1.45), spun(yaw + by))
    sand, rock_ = far_desert()
    add('Desert', -1, mesh('Desert', sand, 'Far sand'), casts_shadows=False)
    add('Mesas', -1, mesh('Mesas', rock_, 'Red rock'), casts_shadows=False)
    m = mesh('Vulture', vulture(), 'Vulture')
    for _ in range(3):
        add('Vulture', -1, m, (0, -50, 0), casts_shadows=False)
