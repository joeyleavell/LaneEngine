"""Writes the course's models (assets/models/course.glb), its boards and signs (assets/timber) and scene (scenes/course.lscene), from
tools/holes.txt, and tools/spots.txt and scenes/light.lscene, which tools/course made. Running it again overwrites
changes made to them in the editor. With `cliffs` it is the course by the sea, whose files are named so.

    python samples/games/discgolf/tools/make_scene.py [cliffs]
"""
import json, math, os, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(GAME)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'assetc'))
from make_test_glbs import Glb
import random
import timber

CLIFFS = sys.argv[1:2] == ['cliffs']
SEA = {'number': 1, 'low': 14.0}   # as tools/course/sites.lane has it: lower over the sea is out of bounds
FROM = 'cliffs_' if CLIFFS else ''
KEY, SIGNS = ('cliffs', 'Cliff signs') if CLIFFS else ('course', 'Signs')
MATERIALS = [('Steel', [0.50, 0.51, 0.52], 0.38, 1.0), ('Yellow band', [0.85, 0.52, 0.03], 0.45, 0.0),
             ('Turf mat', [0.022, 0.030, 0.024], 0.95, 0.0),
             ('White', [0.8, 0.8, 0.78], 0.6, 0.0), ('Red', [0.70, 0.05, 0.04], 0.45, 0.0),
             ('Putter plastic', [0.90, 0.88, 0.80], 0.40, 0.0), ('Mid plastic', [0.02, 0.32, 0.72], 0.32, 0.0),
             ('Fairway plastic', [0.88, 0.22, 0.02], 0.28, 0.0), ('Approach plastic', [0.10, 0.42, 0.16], 0.40, 0.0),
             ('Stable plastic', [0.90, 0.62, 0.03], 0.28, 0.0), ('Heavy plastic', [0.24, 0.05, 0.42], 0.25, 0.0), ('Driver plastic', [0.75, 0.02, 0.22], 0.25, 0.0)]
SHIRTS = [(.66, .05, .03), (.03, .17, .66), (.85, .43, .02), (.04, .33, .09), (.28, .08, .53), (.82, .20, .02), (.06, .46, .50), (.72, .72, .69)]
MATERIALS += [('Shirt %d' % (i + 1), list(c), 0.85, 0.0) for i, c in enumerate(SHIRTS)]
MATERIALS += [('Skin', [0.52, 0.31, 0.21], 0.6, 0.0), ('Trousers', [0.06, 0.07, 0.09], 0.9, 0.0)]
MATERIALS += [('Mando orange', [0.90, 0.24, 0.02], 0.5, 0.0)]
# With pictures, which tools/timber.py paints
FILES = {'Timber': 'assets/timber/Timber.lmat', 'Signs': 'assets/timber/%s.lmat' % SIGNS}
MATERIALS += [(n, [1.0, 1.0, 1.0], 1.0, 0.0) for n in FILES]
M = {m[0]: i for i, m in enumerate(MATERIALS)}


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    l = math.sqrt(sum(x * x for x in a)) or 1.0
    return tuple(x / l for x in a)


def join(*parts):
    pos, nrm, idx = [], [], []
    for p, n, i in parts:
        b = len(pos)
        pos, nrm, idx = pos + list(p), nrm + list(n), idx + [k + b for k in i]
    return pos, nrm, idx


def box(x0, y0, z0, x1, y1, z1):
    p = [(x, y, z) for y in (y0, y1) for z in (z0, z1) for x in (x0, x1)]
    pos, nrm, idx = [], [], []
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = [p[a] for a in q]
        b = len(pos)
        pos += f
        nrm += [unit(cross(sub(f[1], f[0]), sub(f[2], f[0])))] * 4
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return pos, nrm, idx


def lathe(line, n=48, sharp=35):
    """A line of (radius, height), from its outside's bottom round to its top's middle, spun about y.
    Corners over `sharp` degrees stay corners."""
    pos, nrm, idx = [], [], []
    ways = []
    for (r0, y0), (r1, y1) in zip(line, line[1:]):
        l = math.hypot(r1 - r0, y1 - y0) or 1.0
        ways.append(((y1 - y0) / l, -(r1 - r0) / l))   # outward: right of the way it goes
    for k, ((r0, y0), (r1, y1)) in enumerate(zip(line, line[1:])):
        def soft(j):
            if 0 <= j < len(ways):
                d = max(-1, min(1, ways[k][0] * ways[j][0] + ways[k][1] * ways[j][1]))
                if math.degrees(math.acos(d)) < sharp:
                    a = (ways[k][0] + ways[j][0], ways[k][1] + ways[j][1])
                    l = math.hypot(*a)
                    return a[0] / l, a[1] / l
            return ways[k]
        a, b = soft(k - 1), soft(k + 1)
        base = len(pos)
        for i in range(n + 1):
            c, s = math.cos(i / n * math.tau), math.sin(i / n * math.tau)
            pos += [(r0 * c, y0, r0 * s), (r1 * c, y1, r1 * s)]
            nrm += [(a[0] * c, a[1], a[0] * s), (b[0] * c, b[1], b[0] * s)]
        for i in range(n):
            q = base + i * 2
            idx += [q, q + 1, q + 3, q, q + 3, q + 2]
    return pos, nrm, idx


def tube(points, r, n=6, closed=False):
    pos, nrm, idx = [], [], []
    m = len(points)
    for k, p in enumerate(points):
        a = points[(k - 1) % m] if closed or k else p
        b = points[(k + 1) % m] if closed or k < m - 1 else p
        d = unit(sub(b, a))
        u = unit(cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)))
        v = cross(d, u)
        for i in range(n):
            c, s = math.cos(i / n * math.tau), math.sin(i / n * math.tau)
            q = tuple(u[j] * c + v[j] * s for j in range(3))
            pos.append(tuple(p[j] + q[j] * r for j in range(3)))
            nrm.append(q)
    for k in range(m if closed else m - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            c, d = (k + 1) % m * n + i, (k + 1) % m * n + (i + 1) % n
            idx += [a, b, d, a, d, c]
    return pos, nrm, idx


def ring(r, y, thick, n=36):
    return tube([(r * math.cos(i / n * math.tau), y, r * math.sin(i / n * math.tau)) for i in range(n)], thick, 6, True)


# The basket, as src/basket.lane has it
pole = join(lathe([(0.026, 0.0), (0.026, 1.58), (0.0, 1.60)], 14), lathe([(0.05, 0.0), (0.05, 0.05), (0.0, 0.05)], 14))
spokes = [tube([(0.02 * math.cos(a), 0.60, 0.02 * math.sin(a)), (0.32 * math.cos(a), 0.60, 0.32 * math.sin(a)),
                (0.33 * math.cos(a), 0.82, 0.33 * math.sin(a))], 0.0032, 5) for a in (i / 32 * math.tau for i in range(32))]
tray = join(ring(0.33, 0.82, 0.007), ring(0.326, 0.71, 0.004), ring(0.32, 0.60, 0.006), ring(0.21, 0.60, 0.0035), ring(0.11, 0.60, 0.0035), *spokes)
band = lathe([(0.283, 1.37), (0.29, 1.37), (0.29, 1.50), (0.283, 1.50), (0.0, 1.515)], 48)
under = lathe([(0.0, 1.49), (0.283, 1.49), (0.283, 1.37)], 48)


def hung(r, low, n=9, slack=1.09):
    """A strand at rest as (radius, height): the same weights on a line as src/chains.lane."""
    a, b = (r, 1.385), (0.046, low)
    long = math.dist(a, b) * slack / n
    at = [[a[j] + (b[j] - a[j]) * k / n for j in (0, 1)] for k in range(n + 1)]
    was = [p[:] for p in at]
    for _ in range(1800):
        for p, q in zip(at[1:-1], was[1:-1]):
            old = p[:]
            p[0] += (p[0] - q[0]) * (1 - 6 / 960)
            p[1] += (p[1] - q[1]) * (1 - 6 / 960) - 9.81 / 960 ** 2
            q[:] = old
        for _ in range(4):
            for k in range(n):
                p, q = at[k], at[k + 1]
                l = math.dist(p, q)
                if l > long:
                    u, v = float(k > 0), float(k + 1 < n)
                    for j in (0, 1):
                        by = (q[j] - p[j]) * (l - long) / (l * (u + v))
                        p[j] += by * u
                        q[j] -= by * v
        for p in at[1:-1]:
            p[0] = max(p[0], 0.032)
    return at


def links(p, q, side):
    """Two links from p to q, one seen from the front and one from the side."""
    d, l = unit(sub(q, p)), math.dist(p, q)
    parts = []
    for k in (0, 1):
        mid = tuple(p[j] + (q[j] - p[j]) * (0.25 + 0.5 * k) for j in range(3))
        w = side if k else cross(d, side)
        ring = [tuple(mid[j] + d[j] * l * 0.31 * math.cos(t) + w[j] * 0.0085 * l / 0.066 * math.sin(t) for j in range(3))
                for t in (i / 8 * math.tau for i in range(8))]
        parts.append(tube(ring, 0.0021 * l / 0.066, 4, True))
    return parts


def strand(a, r, low):
    line = [(x * math.cos(a), y, x * math.sin(a)) for x, y in hung(r, low)]
    return [part for p, q in zip(line, line[1:]) for part in links(p, q, (-math.sin(a), 0, math.cos(a)))]


# At rest, and one piece of it a meter long, which the game draws the hole's own with
chain = join(*[p for i in range(12) for p in strand(i / 12 * math.tau, 0.262, 0.87)], *[p for i in range(8) for p in strand((i + .5) / 8 * math.tau, 0.15, 0.91)])
link = join(*links((0, 0, 0), (0, 1, 0), (1, 0, 0)))
gather = tube([(0.046 * math.cos(i / 16 * math.tau), 0.87, 0.046 * math.sin(i / 16 * math.tau)) for i in range(16)], 0.004, 6, True)
tray = join(tray, gather)


def disc(rim, tall, dome):
    """A disc's own shape: a wide thin rim for speed, a blunt deep one for touch."""
    r, inner = 0.1055, 0.1055 - rim
    top = tall
    line = [(inner, 0.001), (inner + 0.002, 0.0), (r - rim * 0.45, 0.0), (r - 0.0012, tall * 0.36), (r, tall * 0.45), (r - 0.0014, tall * 0.55),
            (r - rim * 0.55, tall * 0.86), (inner, top)]
    line += [(inner * (1 - u), top + dome * math.sin(u * math.pi / 2)) for u in (0.25, 0.5, 0.75, 1.0)]
    low = [(0.0, top + dome - 0.0022), (inner * 0.5, top + dome * 0.7 - 0.0022), (inner - 0.003, top - 0.0025), (inner, top - 0.006), (inner, 0.001)]
    a = lathe(line, 56)
    b = lathe(low, 56)
    p, n, i = join(a, b)
    return [(x, y - tall * 0.5, z) for x, y, z in p], n, i


meshes, entities = [], []


def mesh(name, part, material):
    meshes.append((name, part, M[material]))
    return len(meshes) - 1


def add(name, parent, m=None, at=(0, 0, 0), yaw=0.0, **more):
    e = {'name': name, 'parent': parent, 'visible': True, 'position': [round(c, 4) for c in at],
         'rotation': [0, round(math.sin(yaw / 2), 6), 0, round(math.cos(yaw / 2), 6)], 'scale': 1.0}
    if m is not None:
        e.update(mesh=m, material=meshes[m][2])
    entities.append({**e, **more})
    return len(entities) - 1


POLE, TRAY, CHAINS = mesh('Pole', pole, 'Steel'), mesh('Tray', tray, 'Steel'), mesh('Chains', chain, 'Steel')
BAND, UNDER = mesh('Band', band, 'Yellow band'), mesh('Band inside', under, 'Steel')
MAT = mesh('Tee mat', box(-0.62, 0.02, -1.50, 0.62, 0.042, 1.50), 'Turf mat')
TEE = mesh('Tee', timber.tee(), 'Timber')
FRAME, BENCH = mesh('Tee sign', timber.sign(), 'Timber'), mesh('Bench', timber.bench(), 'Timber')
PLATE = mesh('Plate', timber.plate(), 'Timber')
MANDO_FRAME = mesh('Mando frame', timber.mando_frame(), 'Timber')
POSTS = [mesh('Fence post %d' % k, timber.fence_post(k), 'Timber') for k in range(3)]
RAILS = [mesh('Rail %d' % k, timber.rail(k), 'Timber') for k in range(4)]
POST = mesh('Marker post', timber.mark_post(), 'Timber')
SIGN = mesh('Sign', join(box(-0.62, 1.75, -0.03, 0.62, 2.35, 0.03)), 'Mando orange')


def arrow(side):
    """An arrow through the sign, seen on both of its faces."""
    line = [(-0.45, 1.98), (0.08, 1.98), (0.08, 1.85), (0.47, 2.05), (0.08, 2.25), (0.08, 2.12), (-0.45, 2.12)]
    if side < 0:
        line = [(-x, y) for x, y in reversed(line)]
    tris = [(0, 1, 5), (0, 5, 6), (2, 3, 4)] if side > 0 else [(6, 0, 1), (6, 1, 5), (2, 3, 4)]
    pos, nrm, idx = [], [], []
    for z, way in ((-0.036, -1), (0.036, 1)):
        n = len(pos)
        pos += [(x, y, z) for x, y in line]
        nrm += [(0, 0, way)] * len(line)
        for a, b, c in tris:
            up = (line[b][0] - line[a][0]) * (line[c][1] - line[a][1]) - (line[b][1] - line[a][1]) * (line[c][0] - line[a][0])
            idx += [n + a, n + b, n + c] if (up > 0) == (way > 0) else [n + a, n + c, n + b]
    return pos, nrm, idx


ARROWS = {1: mesh('Arrow right', arrow(1), 'White'), -1: mesh('Arrow left', arrow(-1), 'White')}
STAKE = mesh('Stake', box(-0.035, -0.3, -0.035, 0.035, 1.05, 0.035), 'White')
STAKE_CAP = mesh('Stake cap', box(-0.042, 0.80, -0.042, 0.042, 1.07, 0.042), 'Red')
MARK_BOARD = mesh('Mark board', timber.mark_board(), 'Timber')
MARKS = {k: mesh('Number %d' % k, timber.picture(timber.plate_cell(19 + k), 0.5, 0.5, 1.72, -0.055, True).done(), 'Signs') for k in range(1, 6)}
CAP = mesh('Marker cap', box(-0.046, 1.40, -0.046, 0.046, 1.46, 0.046), 'Red')
add('Chain links', -1, mesh('Links', link, 'Steel'), (0, -50, 0))

spots, stones, brambles = {}, [], []
for line in open(os.path.join(HERE, FROM + 'spots.txt')):
    what, n, *at = line.split()
    at = tuple(map(float, at))
    if what == 'stone':
        stones.append((float(n), at))
    elif what == 'bramble':
        brambles.append((float(n), at))
    else:
        spots.setdefault((what, int(n)), []).append(at)
# number: (par, wind, name, corners of another way)
plan = {} if CLIFFS else {0: (3, 1.0, 'Practice range', [])}
bounds_of = {0: 0.0}
wide_of = {0: 34.0}
mando_side = {}
for line in open(os.path.join(HERE, FROM + 'holes.txt'), encoding='utf-8'):
    head, _, tail = line.partition(':')
    w = head.split()
    if w[:1] == ['hole']:
        plan[int(w[1])] = (int(w[2]), float(w[3]), ' '.join(w[5:]), [])
        wide_of[int(w[1])] = float(w[4])
        bounds_of[int(w[1])] = float(w[4]) + 17.0
    elif w[:1] == ['mando']:
        mando_side[int(w[1])] = 1 if w[3] == 'right' else -1
    elif w[:1] == ['bounds']:
        bounds_of[int(w[1])] = float(w[2])
    elif w[:1] == ['side']:
        plan[int(w[1])][3].extend(tuple(map(float, p.split(','))) for p in tail.split()[1:-1])


def spun(yaw, up=0.0, axis='x'):
    """A turn about y after one that lifts the entity's x (or its z)."""
    a, b, c, d = math.sin(yaw / 2), math.cos(yaw / 2), math.sin(up / 2), math.cos(up / 2)
    q = (a * c, a * d, b * c, b * d) if axis == 'x' else (-b * c, a * d, a * c, b * d)
    return [round(v, 6) for v in q]


def block(at, half, rotation):
    add('Block', -1, None, at, rotation=rotation, components={'block': dict(zip('xyz', [round(v, 4) for v in half]))})


def beside(at, yaw, x, y, z):
    """A place in the world, from one beside a tee that looks down -z."""
    c, s = math.cos(yaw), math.sin(yaw)
    return at[0] + x * c + z * s, at[1] + y, at[2] - x * s + z * c


signs = {}
if CLIFFS:
    add('Sea Cliffs', -1, components={'course': SEA})


def furnish(hole, tee, yaw, name, par, ways):
    """The sign ahead of a tee on its left, where one sees it when one steps up, and the bench behind."""
    long = round(sum(math.dist(p, q) for p, q in zip(ways[0], ways[0][1:])))
    signs[hole] = (name, par, long, wide_of[hole], ways)
    at, turn = beside(tee, yaw, -2.5, 0, -3.0), yaw + 0.72
    s = add('Sign %d' % hole, -1, FRAME, at, turn)
    face = timber.picture(timber.sign_cell(hole), 0.96, 0.72, 1.28, 0.027).done()
    add('Face', s, mesh('Sign face %d' % hole, face, 'Signs'))
    block((at[0], at[1] + 1.35, at[2]), (0.65, 0.68, 0.06), spun(turn))
    at, turn = beside(tee, yaw, 2.7, 0, 2.0), yaw + 0.45
    add('Bench', -1, BENCH, at, turn)
    block((at[0], at[1] + 0.42, at[2]), (0.80, 0.06, 0.20), spun(turn))
    back = beside(at, turn, 0, 0.72, 0.24)
    block(back, (0.80, 0.17, 0.04), spun(turn))


def basket(at, hole, yaw=0.0):
    b = add('Basket %d' % hole, -1, None, at, components={'basket': {'hole': hole}})
    for n, m in (('Pole', POLE), ('Tray', TRAY), ('Band', BAND), ('Band inside', UNDER)):
        add(n, b, m)
    add('Chains', b, CHAINS)
    if hole:
        p = add('Plate', b, PLATE, (0, 0, 0), yaw)
        both = [timber.picture(timber.plate_cell(hole - 1), 0.19, 0.19, 1.77, z, z < 0) for z in (0.020, -0.020)]
        first, second = both
        first.idx += [i + len(first.pos) for i in second.idx]
        first.pos, first.nrm, first.uv = first.pos + second.pos, first.nrm + second.nrm, first.uv + second.uv
        add('Number', p, mesh('Hole number %d' % hole, first.done(), 'Signs'))


for hole, (par, wind, name, side) in plan.items():
    tee, *corners, end = spots['hole', hole]
    to = corners[0] if corners else end
    yaw = math.atan2(-(to[0] - tee[0]), -(to[2] - tee[2]))
    t = add(name, -1, None, (tee[0], tee[1] + 0.04, tee[2]), yaw, components={'tee': {'hole': hole, 'par': par, 'wind': wind, 'bounds': bounds_of[hole]}})
    add('Deck', t, TEE, (0, -0.04, 0))
    add('Mat', t, MAT, (0, -0.04, 0))
    ways = [[(p[0], p[2]) for p in spots['hole', hole]]]
    if side:
        ways.append([ways[0][0], *side, ways[0][-1]])
    furnish(hole, tee, yaw, name, par, ways)
    for k, at in enumerate(corners):
        add('Corner', -1, None, at, components={'corner': {'hole': hole, 'side': 0}})
    for x, z in side:
        add('Side corner', -1, None, (x, tee[1], z), components={'corner': {'hole': hole, 'side': 1}})
    if hole in mando_side:
        # Going past it is going as the hole does about there: from 12 m before to 12 m after
        at, line = spots['mando', hole][0], []
        for a, b in zip(spots['hole', hole], spots['hole', hole][1:]):
            n = max(int(math.dist(a, b)), 1)
            line += [[p + (q - p) * i / n for p, q in zip(a, b)] for i in range(n)]
        k = min(range(len(line)), key=lambda i: math.hypot(line[i][0] - at[0], line[i][2] - at[2]))
        a, b = line[max(k - 12, 0)], line[min(k + 12, len(line) - 1)]
        turn = math.atan2(-(b[0] - a[0]), -(b[2] - a[2]))
        m = add('Mando %d' % hole, -1, None, at, turn, components={'mando': {'hole': hole, 'side': mando_side[hole]}})
        add('Frame', m, MANDO_FRAME, (0, 0, 0.9))
        add('Board', m, SIGN, (0, 0, 0.9))
        add('Arrow', m, ARROWS[mando_side[hole]], (0, 0, 0.9))
    # the range's basket is a long putt away, the hole's at its end
    share = 0.12 if hole == 0 else 1.0
    last = corners[-1] if corners else tee
    basket([a + (b - a) * share for a, b in zip(tee, end)], hole, math.atan2(last[0] - end[0], last[2] - end[2]))
for r, at in stones:
    add('Stone', -1, None, at, components={'stone': {'radius': r}})
for r, at in brambles:
    add('Bramble', -1, None, at, components={'bramble': {'radius': r}})
dice = random.Random(6)
for (what, n), line in sorted(spots.items()):
    if what == 'bridge':
        a, b = line
        # (over a pond its piles go deeper than over the stream)
        way = timber.Footbridge(a, b, 2.4 if math.dist(a, b) > 14 else 1.5)
        add('Footbridge', -1, mesh('Footbridge %d' % n, way.part(), 'Timber'), way.mid, way.yaw,
            components={'bridge': {'long': round(way.long / 2, 3), 'wide': way.WIDE}})
        for (y0, z0), (y1, z1) in way.spans(10):
            up, half = math.atan2(y1 - y0, z1 - z0), math.dist((y0, z0), (y1, z1)) / 2 + 0.01
            turn = spun(way.yaw, up, 'z')
            block(beside(way.mid, way.yaw, 0, (y0 + y1) / 2 - 0.10, (z0 + z1) / 2), (0.80, 0.10, half), turn)
            for x in (-0.80, 0.80):
                block(beside(way.mid, way.yaw, x, (y0 + y1) / 2 + 0.52, (z0 + z1) / 2), (0.05, 0.52, half), turn)
    if what == 'fence':
        for x, y, z in line:
            add('Fence post', -1, dice.choice(POSTS), (x, y, z), dice.uniform(0, math.tau))
            block((x, y + 0.35, z), (0.06, 0.45, 0.06), spun(0))
        for a, b in zip(line, line[1:]):
            d = timber.sub(b, a)
            turn = spun(math.atan2(-d[2], d[0]), math.atan2(d[1], math.hypot(d[0], d[2])))
            for high in (0.34, 0.66):
                add('Rail', -1, dice.choice(RAILS), [(p + q) / 2 + (high if i == 1 else 0) for i, (p, q) in enumerate(zip(a, b))],
                    rotation=turn, components={'block': {'x': 1.25, 'y': 0.05, 'z': 0.05}})
# The game puts them about the hole that is played (src/bounds.lane)
for _ in range(120):
    add('Cap', add('Stake', -1, STAKE, (0, -50, 0)), STAKE_CAP)
# A red ring for every 25 m
for k in range(1, 6):
    for at in spots.get(('marker', k), []):
        p = add('%d m' % (25 * k), -1, POST, at)
        add('Board', p, MARK_BOARD)
        add('Number', p, MARKS[k])
        for j in range(k):
            add('Cap', p, CAP, (0, -0.12 * j, 0))

for name, numbers, shape, material in (
        ('Pebble', (2, 3, 0, 1), (0.010, 0.021, 0.002), 'Putter plastic'), ('Badger', (4, 2, 0, 3), (0.012, 0.020, 0.0015), 'Approach plastic'),
        ('Heron', (5, 5, -1, 1), (0.013, 0.019, 0.003), 'Mid plastic'), ('Willow', (7, 5, -3, 1), (0.016, 0.017, 0.003), 'Fairway plastic'),
        ('Rowan', (7, 5, 0, 2), (0.016, 0.017, 0.0025), 'Stable plastic'), ('Comet', (12, 5, -1, 3), (0.022, 0.0155, 0.003), 'Driver plastic'),
        ('Boar', (12, 3, 0, 4), (0.022, 0.0160, 0.002), 'Heavy plastic')):
    m = mesh(name, disc(*shape), material)
    for _ in range(8):
        add(name, -1, m, (0, -50, 0), components={'disc': dict(zip(('speed', 'glide', 'turn', 'fade'), numbers))})



def limb(a, b, ra, rb, n=14):
    """A round limb from a to b, its ends round."""
    d = unit(sub(b, a))
    line = [(a, 0.0), *[(tuple(a[j] - d[j] * ra * math.cos(t) for j in range(3)), ra * math.sin(t)) for t in (.5, 1.0, math.pi / 2)]]
    line[0] = (tuple(a[j] - d[j] * ra for j in range(3)), 0.0)
    line += [(tuple(b[j] + d[j] * rb * math.cos(t) for j in range(3)), rb * math.sin(t)) for t in (math.pi / 2, 1.0, .5)]
    line += [(tuple(b[j] + d[j] * rb for j in range(3)), 0.0)]
    u = unit(cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)))
    v = cross(d, u)
    pos, nrm, idx = [], [], []
    for k, (p, r) in enumerate(line):
        end = a if k < 4 else b
        for i in range(n):
            c, s = math.cos(i / n * math.tau), math.sin(i / n * math.tau)
            q = tuple(u[j] * c + v[j] * s for j in range(3))
            at = tuple(p[j] + q[j] * r for j in range(3))
            pos.append(at)
            nrm.append(unit(sub(at, end)))
    for k in range(len(line) - 1):
        for i in range(n):
            e, f, g_, h = k * n + i, k * n + (i + 1) % n, (k + 1) * n + i, (k + 1) * n + (i + 1) % n
            idx += [e, f, h, e, h, g_]
    return pos, nrm, idx


def flat(part, about, k):
    """The part squeezed front to back."""
    return [(x, y, about + (z - about) * k) for x, y, z in part[0]], [unit((a, b, c / k)) for a, b, c in part[1]], part[2]


# A player, looking down -z: the game turns them and the arm (src/view.lane)
legs = join(limb((-.10, .88, 0), (-.13, .10, .02), .085, .05), limb((.10, .88, 0), (.13, .10, .02), .085, .05),
            limb((-.13, .05, .03), (-.13, .04, -.13), .05, .045), limb((.13, .05, .03), (.13, .04, -.13), .05, .045))
shirt = join(flat(limb((0, 1.00, 0), (0, 1.32, 0), .165, .185, 24), 0, .72), limb((-.19, 1.38, 0), (-.27, 1.14, .01), .065, .052))
head = join(limb((0, 1.44, 0), (0, 1.55, 0), .055, .055), flat(limb((0, 1.62, -.01), (0, 1.70, -.01), .092, .098, 24), 0, 1.1),
            limb((-.27, 1.14, .01), (-.24, .92, -.07), .042, .034))
arm = join(limb((.05, 0, -.10), (.02, -.02, -.42), .055, .042), limb((.02, -.02, -.42), (0, -.03, -.68), .042, .034))
LEGS, HEAD, ARM = mesh('Legs', legs, 'Trousers'), mesh('Head', head, 'Skin'), mesh('Arm', arm, 'Skin')
for i in range(8):
    p = add('Golfer %d' % (i + 1), -1, None, (0, -50, 0), components={'golfer': {'player': i + 1}})
    add('Shirt', p, mesh('Shirt %d' % (i + 1), shirt, 'Shirt %d' % (i + 1)))
    add('Legs', p, LEGS)
    add('Head', p, HEAD)
    add('Arm', p, ARM, (0, 1.30, 0))

g = Glb()
gm, nodes, bounds = [], [], []
for name, (pos, nrm, idx, *uv), material in meshes:
    uv = uv[0] if uv else [(p[0] * 2 + p[1], p[2] * 2 + p[1]) for p in pos]
    gm.append({'name': name, 'primitives': [{'attributes': {
        'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats([unit(n) for n in nrm], 'VEC3'), 'TEXCOORD_0': g.floats(uv, 'VEC2')},
        'indices': g.indices(idx, 5125), 'material': material}]})
    nodes.append({'name': name, 'mesh': len(gm) - 1})
    lo, hi = [min(p[i] for p in pos) for i in range(3)], [max(p[i] for p in pos) for i in range(3)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    bounds.append([round(c, 4) for c in mid] + [round(max(math.dist(p, mid) for p in pos), 4)])
os.makedirs(os.path.join(GAME, 'assets', 'models'), exist_ok=True)
g.write(os.path.join(GAME, 'assets', 'models', KEY + '.glb'), {
    'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': gm,
    'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1.0], 'roughnessFactor': r, 'metallicFactor': m}}
                  for n, c, r, m in MATERIALS]})
where = os.path.join(GAME, 'assets', 'timber')
os.makedirs(where, exist_ok=True)
land = os.path.join(GAME, 'Cliffs.lterrain' if CLIFFS else 'Course.lterrain')
painted, asked = os.path.join(where, FROM + 'signs.txt'), repr((signs, timber.pond_lines(land), open(timber.__file__).read()))
if not os.path.exists(painted) or open(painted).read() != str(zlib.crc32(asked.encode())):
    # (10 seconds: only when a hole or the painter changed)
    timber.paint_wood(where)
    timber.paint_signs(where, SIGNS, signs, timber.pond_lines(land))
    open(painted, 'w', newline='\n').write(str(zlib.crc32(asked.encode())))
env = json.load(open(os.path.join(GAME, 'scenes', FROM + 'light.lscene'), encoding='utf-8'))['environment']
# The light and the air, over what the land's own scene has: a late afternoon. (Degrees: from 0
# north over 90 east; up over the horizon.)
SUN_FROM, SUN_UP = 285.0, 23.0
turn, up = math.radians(SUN_FROM), math.radians(SUN_UP)
env.update({
    'sun_toward': [math.sin(turn) * math.cos(up), math.sin(up), -math.cos(turn) * math.cos(up)],
    'sun_color': [1.0, 0.94, 0.84],   # (the air in front of it makes it warmer still)
    'ev100': 12.6,                    # less is brighter
    'air_mie': 1.8, 'air_distance': 1.4,
    # A thin haze that the sun shines through between the trees, thinner up the hills. Its beams
    # reach fog_distance; past that it is as at that distance
    'fog_density': 0.0024, 'fog_height': 40.0, 'fog_falloff': 0.02, 'fog_distance': 110.0,
    'fog_anisotropy': 0.6,
    # And mist in the hollows, on the ponds and along the stream
    'mist': True, 'mist_amount': 0.55, 'mist_level': 7.0, 'mist_softness': 0.85,
    'mist_patches': 0.75, 'mist_patch_size': 420.0,
    # What the sunlit ground and leaves give to the shade beside them (High and Ultra)
    'diffuse_gi': 'screen',
    'shadow_distance': 160.0,
    'bloom': 0.07,
})
if CLIFFS:
    # Clear sea air, the sun lower over the water, and nothing that stands in the hollows
    turn, up = math.radians(256.0), math.radians(25.0)
    env.update({
        'sun_toward': [math.sin(turn) * math.cos(up), math.sin(up), -math.cos(turn) * math.cos(up)],
        'ev100': 13.1, 'air_mie': 1.3, 'air_distance': 1.0,
        'fog_density': 0.0005, 'fog_height': 0.0, 'mist': False,
        'shadow_distance': 200.0,
    })
text = json.dumps({'version': 1, 'environment': env}, indent=2)[:-2]
for key, table in (
        ('assets', [{'kind': 'file', 'path': 'assets/models/%s.glb' % KEY, 'bounds': [0, 0, 0, 3]}]
                   + [{'kind': 'material', 'path': p, 'bounds': [0, 0, 0, 0]} for p in FILES.values()]),
        ('materials', [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': m,
                        **({'asset': 1 + list(FILES).index(n)} if n in FILES else {'model': 0, 'model_material': i})}
                       for i, (n, c, r, m) in enumerate(MATERIALS)]),
        ('meshes', [{'asset': 0, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(bounds)]), ('entities', entities)):
    text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in table) + '\n  ]'
with open(os.path.join(GAME, 'scenes', KEY + '.lscene'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(text + '\n}\n')
print(len(entities), 'entities,', len(meshes), 'meshes,', sum(len(m[1][2]) // 3 for m in meshes), 'triangles')
