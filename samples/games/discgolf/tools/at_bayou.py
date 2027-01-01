"""Lantern Bayou: what stands on it besides the holes' own furniture, its materials and its light, for tools/make_scene.py.

Boardwalks (`span walk` and `span pier` in tools/bayou_holes.txt, and one from every basket to the next tee), their
lanterns, the stilt house, the tee on stilts, the pier's end, two boats, trunks that lean over a hole, and lilies. A
solid box named Planks is a deck that the game lets one stand on (src/at_bayou.lane); entities named Lantern light and
the material Lantern glass are what it lights."""
import math, random

import timber
from masonry import box, loft
from timber import Part, board, log

NAME = 'Lantern Bayou'
LOW = 0.0                  # (nothing here is too low to play on)
MASONRY = False      # True: tools/masonry.py's materials are there too (walls, lighthouse, chapel, rope bridge)
MATERIALS = [('Lantern glass', [1.0, 0.62, 0.26], 0.4, 0.0), ('Lantern iron', [0.030, 0.028, 0.026], 0.6, 0.0),
             ('Lily pad', [0.055, 0.130, 0.030], 0.35, 0.0), ('Lily pad, old', [0.150, 0.130, 0.030], 0.45, 0.0),
             ('Lily petals', [0.86, 0.60, 0.66], 0.5, 0.0), ('Boat paint', [0.045, 0.110, 0.105], 0.55, 0.0)]
# materials with pictures: name: .lmat (the bark is one of tools/course's own)
FILES = {'Swamp bark': 'assets/materials/Bald cypress bark.lmat'}

DECK = 1.15          # meters over the water: the top of all boardwalks (the islands are 1.05 at most)
WIDE = {'walk': 1.05, 'pier': 1.6}     # half as wide as they are
PANEL = 2.4
HIGH_TEE, PIER_HOLE = (6, 4.6), 12     # the hole whose tee is on stilts, and how high; the one that ends on a pier
NO_WALK = (12, 18)   # from these baskets the holes' file has the way on
WARM = [1.0, 0.60, 0.26]


def raised(spots):
    """What stands on boards instead of the ground, before anything is put there."""
    x, _, z = spots['hole', HIGH_TEE[0]][0]
    spots['hole', HIGH_TEE[0]][0] = (x, HIGH_TEE[1], z)
    x, _, z = spots['hole', PIER_HOLE][-1]
    spots['hole', PIER_HOLE][-1] = (x, DECK, z)


def paint(where):
    """Writes the pictures and .lmat files of FILES into `where`, if they are not there or this file changed."""


def light(env):
    """Changes to the scene's environment, over the afternoon that make_scene.py has set: a low warm sun, thin mist."""
    turn, up = math.radians(282.0), math.radians(14.0)
    env.update({
        'sun_toward': [math.sin(turn) * math.cos(up), math.sin(up), -math.cos(turn) * math.cos(up)],
        'sun_color': [1.0, 0.89, 0.74],
        'ev100': 12.0,
        'air_mie': 1.6, 'air_distance': 1.2,
        'fog_density': 0.0008, 'fog_height': 6.0, 'fog_falloff': 0.05, 'fog_distance': 110.0,
        'mist': True, 'mist_amount': 0.10, 'mist_level': 3.0, 'mist_softness': 0.9, 'mist_patches': 0.9, 'mist_patch_size': 260.0,
        'bloom': 0.08,
    })


# ---------------------------------------------------------------------------
# Decks

def panel(half, long, seed, deep=2.9):
    """A length of boardwalk along z about its middle, its top at 0: planks across, beams, and a pair of piles."""
    p, dice = Part(), random.Random(seed)
    n = round(long / 0.20)
    for k in range(n):
        z = -long / 2 + (k + 0.5) * long / n
        w = half + dice.uniform(-.02, .05)
        y = -0.022 + dice.uniform(-.003, .002)
        board(p, (-w, y, z + dice.uniform(-.004, .004)), (w, y, z), long / n - 0.012, 0.044, (0, 1, 0), dice)
    for x in (-half * 0.72, half * 0.72):
        board(p, (x, -0.135, -long / 2), (x, -0.135, long / 2), 0.17, 0.09, (1, 0, 0), dice)
    for x in (-half * 0.92, half * 0.92):
        log(p, (x * 1.04, -deep, 0), (x, -0.05 + dice.uniform(0, .02), 0), 0.085, 0.075, dice, 8)
    board(p, (-half * 1.05, -0.30, 0.0), (half * 1.05, -0.30, 0.0), 0.15, 0.12, (0, 0, 1), dice, 0.01)
    return p


def platform(x, z, deep, seed, rail=()):
    """A level deck of 2x by 2z on stilts, its top at 0; `rail`: the sides that have one."""
    p, dice = Part(), random.Random(seed)
    n = round(2 * z / 0.20)
    for k in range(n):
        at, y = -z + (k + 0.5) * 2 * z / n, -0.022 + dice.uniform(-.003, .002)
        board(p, (-x - dice.uniform(0, .04), y, at), (x + dice.uniform(0, .04), y, at), 2 * z / n - 0.012, 0.044, (0, 1, 0), dice)
    many = max(round(2 * x / 2.2), 1)
    xs = [-x + 0.15 + (2 * x - 0.3) * i / many for i in range(many + 1)]
    rows = max(round(2 * z / 2.6), 1)
    zs = [-z + 0.2 + (2 * z - 0.4) * i / rows for i in range(rows + 1)]
    for a in xs:
        board(p, (a, -0.14, -z), (a, -0.14, z), 0.19, 0.10, (1, 0, 0), dice)
    for b in zs:
        board(p, (-x, -0.31, b), (x, -0.31, b), 0.17, 0.14, (0, 0, 1), dice, 0.01)
        for a in xs[::1 if many < 3 else 2]:
            log(p, (a * 1.02, -deep, b * 1.02), (a, -0.24, b), 0.115, 0.10, dice, 9)
    if deep > 4:    # braces
        for b in (zs[0], zs[-1]):
            for a, c in zip(xs[::2], xs[2::2]):
                board(p, (a, -deep + 3.1, b), (c, -0.5, b), 0.13, 0.05, (0, 0, 1), dice)
                board(p, (c, -deep + 3.1, b + .06), (a, -0.5, b + .06), 0.13, 0.05, (0, 0, 1), dice)
    for side in rail:
        a, b = {'left': ((-x, -z), (-x, z)), 'right': ((x, -z), (x, z)), 'back': ((-x, z), (x, z)), 'front': ((-x, -z), (x, -z))}[side]
        k = max(round(math.dist(a, b) / 1.8), 1)
        for i in range(k + 1):
            q = [u + (v - u) * i / k for u, v in zip(a, b)]
            board(p, (q[0], -0.3, q[1]), (q[0], 0.95, q[1]), 0.085, 0.085, (0, 0, 1), dice, 0.01)
        for y in (0.5, 0.95):
            board(p, (a[0], y, a[1]), (b[0], y, b[1]), 0.10, 0.045, (0, 1, 0) if y > .9 else (b[1] - a[1], 0, a[0] - b[0]), dice)
    return p


# ---------------------------------------------------------------------------
# Lanterns

def lantern_post():
    """It hangs out over x: from (0.55, 2.06)."""
    p, dice = Part(), random.Random(3)
    log(p, (0, -2.6, 0), (0.02, 2.42, 0), 0.062, 0.050, dice, 8)
    board(p, (-0.10, 2.30, 0), (0.66, 2.36, 0), 0.07, 0.055, (0, 1, 0), dice, 0.008)
    board(p, (0.02, 1.98, 0), (0.36, 2.30, 0), 0.05, 0.045, (0, 0, 1), dice)
    return p


def lantern(lathe):
    """Hung from 0: its iron and its glass."""
    p, dice = Part(), random.Random(4)
    top, low = -0.16, -0.43
    box(p, (-.006, top, -.006), (.006, 0.01, .006), 1, dice)
    loft(p, [[(x * r, y, z * r) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, y in ((.115, top - .02), (.105, top), (.035, top + .07))], 1, dice)
    box(p, (-.10, low - .03, -.10), (.10, low, .10), 1, dice)
    for x in (-.088, .088):
        for z in (-.088, .088):
            box(p, (x - .010, low, z - .010), (x + .010, top - .015, z + .010), 1, dice)
    glass = Part()
    box(glass, (-.078, low + .002, -.078), (.078, top - .02, .078), 1, dice)
    return p, glass


# ---------------------------------------------------------------------------
# The stilt house. Its porch is before it, toward -z; its floor is at 0.

HOUSE = (3.6, 2.7)       # half its size
PORCH = 2.7


def stilt_house():
    wood, iron, glass, dice = Part(), Part(), Part(), random.Random(21)
    x, z = HOUSE
    deck = platform(x + 0.35, z + PORCH / 2 + 0.2, 4.2, 22)
    wood.pos += [(a, b, c - PORCH / 2) for a, b, c in deck.pos]
    wood.nrm, wood.idx, wood.uv = deck.nrm[:], deck.idx[:], deck.uv[:]
    eave, ridge = 2.55, 4.7
    slope = lambda q: ridge - abs(q) * (ridge - eave) / x

    def side(at, along_x, holes):
        """A wall of boards that stand, `holes`: (from, to, low, high)."""
        half = x if along_x else z
        s = -half
        while s < half - 0.02:
            w = min(dice.uniform(0.17, 0.25), half - s)
            mid = s + w / 2
            top = slope(mid) - 0.05 if along_x else eave
            parts = [(0.0, top)]
            for a, b, lo, hi in holes:
                if a < mid < b:
                    parts = [(0.0, lo), (hi, top)]
            for lo, hi in parts:
                if hi - lo > 0.05:
                    e = dice.uniform(-.006, .006)
                    q = (lambda y: (mid, y, at + e)) if along_x else (lambda y: (at + e, y, mid))
                    board(wood, q(lo), q(hi), w - 0.008, 0.04, (0, 0, 1) if along_x else (1, 0, 0), dice)
            s += w
        for a, b, lo, hi in holes:      # a frame, and light inside
            out = 0.05 * (1 if at > 0 else -1)
            q = (lambda s, y, o=out: (s, y, at + o)) if along_x else (lambda s, y, o=out: (at + o, y, s))
            up = (0, 0, 1) if along_x else (1, 0, 0)
            for s0, s1, y0, y1 in ((a - .05, a - .05, lo - .08, hi + .08), (b + .05, b + .05, lo - .08, hi + .08), (a - .1, b + .1, hi + .05, hi + .05), (a - .1, b + .1, lo - .05, lo - .05)):
                board(wood, q(s0, y0), q(s1, y1), 0.11, 0.05, up, dice)
            if lo > 0.3:
                board(wood, q((a + b) / 2, lo), q((a + b) / 2, hi), 0.04, 0.04, up, dice)
                n = tuple(c * (1 if at > 0 else -1) for c in up)
                glass.face([q(a, lo, 0), q(b, lo, 0), q(b, hi, 0), q(a, hi, 0)], n, [(0, 0), (1, 0), (1, 1), (0, 1)])
            else:
                for k in range(5):
                    s = a + (b - a) * (k + .5) / 5
                    board(wood, q(s, lo + .03, 0), q(s, hi, 0), (b - a) / 5 - .01, 0.04, up, dice)
    side(-z, True, [(-2.5, -1.3, 0.95, 1.95), (-0.45, 0.45, 0.0, 2.05), (1.3, 2.5, 0.95, 1.95)])
    side(z, True, [(-0.7, 0.7, 0.95, 1.95)])
    side(-x, False, [(-0.7, 0.7, 0.95, 1.95)])
    side(x, False, [(-0.7, 0.7, 0.95, 1.95)])
    # The roof, of long shingles, on down over the porch
    front, back = -z - PORCH - 0.1, z + 0.45
    for e in (-1, 1):
        for row in range(10):
            a, b = row / 10, (row + 1.25) / 10
            at = front
            while at < back - 0.05:
                w = min(dice.uniform(0.22, 0.42), back - at)
                hi, lo = [(e * (x + 0.55) * k, ridge + 0.10 - (ridge - eave) * (x + 0.55) / x * k + (1 - row * 0.0) * 0.012 * (row % 2), at + w / 2) for k in (a, b)]
                board(wood, hi, (lo[0], lo[1] + dice.uniform(-.012, .012), lo[2]), w - 0.01, 0.028, (e * 0.5, 1, 0), dice, 0.004)
                at += w
    board(wood, (0, ridge + 0.13, front), (0, ridge + 0.13, back), 0.26, 0.05, (0, 1, 0), dice)
    for a in (-x + 0.1, -1.2, 1.2, x - 0.1):      # posts of the porch
        log(wood, (a, -0.2, -z - PORCH + 0.15), (a, slope(a) - 0.02, -z - PORCH + 0.15), 0.075, 0.065, dice, 8)
    board(wood, (-x - .3, eave - 0.03, -z - PORCH + 0.15), (x + .3, eave - 0.03, -z - PORCH + 0.15), 0.16, 0.10, (0, 0, 1), dice)
    box(iron, (1.9, 3.2, 0.9), (2.1, 5.3, 1.1), 1, dice)       # the stove's pipe
    box(iron, (1.82, 5.3, 0.82), (2.18, 5.36, 1.18), 1, dice)
    return wood, iron, glass


# ---------------------------------------------------------------------------
# Boats and trunks

def rowboat():
    """3.6 m, its bow at -z, its keel at 0."""
    p, inner, dice = Part(), Part(), random.Random(8)
    rows = []
    for k in range(11):
        t = k / 10
        w = 0.66 * math.sin(math.pi * min(0.10 + t * 0.72, 1.0) ) ** 0.75 if t > 0 else 0.03
        low, high = 0.16 * (1 - t) ** 2.2, 0.50 + 0.22 * (1 - t) ** 2
        z = -1.8 + 3.6 * t
        rows.append([(e * w * a, low + (high - low) * b, z) for e, a, b in ((-1, 1, 1), (-1, .86, .5), (-1, .55, .10), (0, 0, 0), (1, .55, .10), (1, .86, .5), (1, 1, 1))])
    for part, way in ((p, 1), (inner, -1)):
        for a, b in zip(rows, rows[1:]):
            for i in range(6):
                q = [a[i], a[i + 1], b[i + 1], b[i]]
                n = timber.unit(timber.cross(timber.sub(q[2], q[0]), timber.sub(q[3], q[1])))
                mid = tuple(sum(c[j] for c in q) / 4 for j in range(3))
                if timber.dot(n, (mid[0], mid[1] - 0.6, 0)) * way < 0:
                    n = tuple(-c for c in n)
                v = [(i + .1) / 8, (i + .9) / 8]
                part.face(q, n, [(a[0][2] / 2, v[0]), (a[0][2] / 2, v[1]), (b[0][2] / 2, v[1]), (b[0][2] / 2, v[0])])
    end = rows[-1]
    p.face(end, (0, 0, 1), [(c[0], c[1]) for c in end])
    inner.face([(x, y, z - .01) for x, y, z in end], (0, 0, -1), [(c[0], c[1]) for c in end])
    for side in (0, 6):
        for a, b in zip(rows, rows[1:]):
            board(inner, a[side], b[side], 0.07, 0.035, (0, 1, 0), dice)
    for z, w in ((-0.75, .40), (0.25, .50), (1.30, .46)):
        board(inner, (-w, 0.36, z), (w, 0.36, z), 0.24, 0.035, (0, 1, 0), dice)
    for e in (-1, 1):        # its oars, shipped
        log(inner, (e * 0.28, 0.42, -0.9), (e * 0.34, 0.46, 1.1), 0.022, 0.020, dice, 6)
        board(inner, (e * 0.34, 0.46, 1.1), (e * 0.36, 0.47, 1.6), 0.13, 0.02, (0, 1, 0), dice)
    return p, inner


def ferry():
    """A flat boat of boards, 2.6 by 5.6 m, its deck at 0."""
    p = Part()
    dice = random.Random(12)
    for k in range(28):
        z = -2.7 + k * 0.2
        board(p, (-1.3, -0.022, z), (1.3, -0.022, z), 0.19, 0.044, (0, 1, 0), dice)
    for e in (-1, 1):
        board(p, (e * 1.32, -0.16, -2.85), (e * 1.32, -0.16, 2.85), 0.46, 0.07, (1, 0, 0), dice, 0.01)
        board(p, (-1.30, -0.16, e * 2.84), (1.30, -0.16, e * 2.84), 0.40, 0.07, (0, 0, 1), dice, 0.01)
        log(p, (e * 1.22, -0.1, -2.6), (e * 1.22, 0.85, -2.6), 0.05, 0.045, dice, 7)
    return p


def trunk(a, b, r0, r1, seed, bend=0.35):
    """A tree's trunk from a to b, a little crooked, with stumps of its limbs."""
    p, dice = Part(), random.Random(seed)
    n, line = 9, []
    for k in range(n + 1):
        t = k / n
        s = math.sin(math.pi * t) * bend
        q = [u + (v - u) * t for u, v in zip(a, b)]
        line.append((q[0] + dice.uniform(-.05, .05), q[1] + s + dice.uniform(-.04, .04), q[2] + dice.uniform(-.09, .09)))
    long, sides, rings = 0.0, 12, []
    for k, q in enumerate(line):
        d = timber.unit(timber.sub(line[min(k + 1, n)], line[max(k - 1, 0)]))
        s = timber.unit(timber.cross(d, (0, 0, 1)))
        u = timber.cross(s, d)
        t = k / n
        r = r0 + (r1 - r0) * t + (0.55 * r0 * max(0, 1 - t * 7))
        ring = []
        for i in range(sides + 1):
            w = i / sides * math.tau
            f = 1 + 0.10 * math.sin(w * 4 + 1.3) * (1 - t * 0.6)
            out = tuple(s[j] * math.cos(w) + u[j] * math.sin(w) for j in range(3))
            ring.append((tuple(q[j] + out[j] * r * f for j in range(3)), out, (i / sides * 2, long)))
        rings.append(ring)
        long += math.dist(q, line[min(k + 1, n)])
    for x, y in zip(rings, rings[1:]):
        for i in range(sides):
            k = len(p.pos)
            for v, o, uv in (x[i], x[i + 1], y[i + 1], y[i]):
                p.pos.append(v)
                p.nrm.append(o)
                p.uv.append(uv)
            out = timber.dot(timber.cross(timber.sub(p.pos[k + 1], p.pos[k]), timber.sub(p.pos[k + 2], p.pos[k])), x[i][1]) > 0
            p.idx += [k, k + 1, k + 2, k, k + 2, k + 3] if out else [k, k + 2, k + 1, k, k + 3, k + 2]
    p.face([v for v, _, _ in rings[-1][:-1]], timber.unit(timber.sub(b, a)), [(v[0], v[1]) for v, _, _ in rings[-1][:-1]])
    for k in (4, 6, 7, 8):
        q, w = line[k], dice.uniform(-0.6, 0.6)
        r = r0 + (r1 - r0) * k / n
        log(p, q, (q[0] + dice.uniform(-.3, .5), q[1] + 0.7 + r, q[2] + w * 1.4), r * 0.42, r * 0.2, dice, 7)
    return p


# ---------------------------------------------------------------------------
# Lilies

def pads(seed):
    """Those of a circle of about 2.2 m on the water at 0: fresh leaves, old ones and flowers."""
    dice, green, old, bloom = random.Random(seed), Part(), Part(), Part()
    taken = []
    for _ in range(400):
        a, far, r = dice.uniform(0, math.tau), 2.2 * math.sqrt(dice.random()), dice.uniform(0.10, 0.24)
        x, z = far * math.cos(a), far * math.sin(a)
        if len(taken) >= 34 or any(math.hypot(x - u, z - v) < (r + s) * 0.86 for u, v, s in taken):
            continue
        taken.append((x, z, r))
        turn, y = dice.uniform(0, math.tau), dice.uniform(0.012, 0.024)
        rim = [(x + r * math.cos(turn + w), y, z + r * math.sin(turn + w)) for w in (0.16 + i / 13 * (math.tau - 0.32) for i in range(14))]
        part = old if dice.random() < 0.16 else green
        k = len(part.pos)
        part.pos += [(x + 0.05 * r * math.cos(turn), y, z + 0.05 * r * math.sin(turn))] + rim
        part.nrm += [(0, 1, 0)] + [timber.unit((0.10 * (q[0] - x) / r, 1, 0.10 * (q[2] - z) / r)) for q in rim]
        part.uv += [(0.5, 0.5)] * 15
        for i in range(13):
            part.idx += [k, k + i + 2, k + i + 1]
    for x, z, r in dice.sample(taken, 4):
        for row, (n, tilt, long) in enumerate(((8, 0.45, .085), (6, 0.95, .07))):
            for i in range(n):
                w = (i + row / 2) / n * math.tau
                out, side = (math.cos(w), math.sin(w)), (-math.sin(w), math.cos(w))
                at = lambda f, s, h: (x + out[0] * f + side[0] * s, 0.035 + h, z + out[1] * f + side[1] * s)
                l, h = long * math.cos(tilt), long * math.sin(tilt)
                q = [at(.01, 0, 0), at(l * .55, .022, h * .5), at(l, 0, h), at(l * .55, -.022, h * .5)]
                n_ = timber.unit((-out[0] * math.sin(tilt), math.cos(tilt), -out[1] * math.sin(tilt)))
                for m in (n_, tuple(-c for c in n_)):
                    bloom.face(q, m, [(0, 0)] * 4)
    return green, old, bloom


# ---------------------------------------------------------------------------

def put(add, mesh, spots, block, beside, spun, shapes):
    """`spots`: (kind, number): points on the ground, from the `thing` and `span` lines of the holes' file.
    `shapes`: make_scene.py's box, lathe, tube and ring. `block` makes a solid box."""
    dice = random.Random(40)
    kinds = {name: [mesh('Boardwalk: %s %d' % (name, k), panel(half, PANEL, 50 + k + 10 * (name == 'pier')).done(), 'Timber') for k in range(3)]
             for name, half in WIDE.items()}
    post = mesh('Lantern post', lantern_post().done(), 'Timber')
    frame, glass = [mesh('Lantern: ' + n, p.done(), n) for n, p in zip(('Lantern iron', 'Lantern glass'), lantern(None))]

    def solid_deck(at, half, turn):
        """`at`: the middle of its top."""
        x, y, z, w = turn       # (down its own y by half its thickness)
        up = (2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x))
        add('Planks', -1, None, [c - u * 0.10 for c, u in zip(at, up)], rotation=turn,
            components={'block': {'x': round(half[0], 4), 'y': 0.10, 'z': round(half[1], 4)}})

    def hang(at, yaw):
        """A lantern on its hook."""
        e = add('Lantern', -1, frame, at, yaw)
        add('Lantern glass', e, glass, casts_shadows=False)
        add('Lantern light', e, None, (0, -0.30, 0), light={
            'kind': 'point', 'color': WARM, 'intensity': 4000.0, 'unit': 'candela', 'range': 8.5, 'shadows': False, 'flicker': 0.06})

    def lamp(at, yaw):
        """A post with its lantern out over its x; `at` is what it stands on."""
        add('Lantern post', -1, post, at, yaw)
        block((at[0], at[1] + 1.2, at[2]), (0.055, 1.2, 0.055), spun(yaw))
        hang(beside(at, yaw, 0.55, 2.33, 0), yaw)

    def walk(a, b, kind='walk', lamps=True, bump=0.0):
        """Boards from a to b, points over the water with the height of their tops."""
        half, flat = WIDE[kind], math.hypot(b[0] - a[0], b[2] - a[2])
        yaw, up = math.atan2(b[0] - a[0], b[2] - a[2]), math.atan2(b[1] - a[1], flat)
        long, turn = math.dist(a, b), spun(yaw, up, 'z')
        n = max(math.ceil(long / PANEL - 0.05), 1)
        point = lambda t, d=0.0: tuple(p + (q - p) * t + (d if i == 1 else 0) for i, (p, q) in enumerate(zip(a, b)))
        for k in range(n):
            t = 0.5 if n == 1 else (PANEL / 2 + k * (long - PANEL) / (n - 1)) / long
            add('Boardwalk', -1, kinds[kind][(k + int(long)) % 3], point(t, bump + 0.002 * (k % 2)), rotation=turn)
        parts = math.ceil(long / 36)       # (a solid box is 40 m long at most)
        for k in range(parts):
            solid_deck(point((k + 0.5) / parts), (half, long / parts / 2), turn)
        if not lamps:
            return
        m = max(round(long / 13), 1)
        for k in range(m):
            side = 1 if (k + int(long)) % 2 else -1
            at = beside(point((k + 0.5) / m if m > 1 else 0.6), yaw, side * (half + 0.10), 0, 0)
            lamp(at, yaw + (math.pi if side > 0 else 0))

    def path(points, kind='walk'):
        """One after another, each a little on past the corner."""
        for k, (a, b) in enumerate(zip(points, points[1:])):
            l = math.hypot(b[0] - a[0], b[1] - a[1])
            on = [WIDE[kind] * 0.75 / l if 0 < e < len(points) - 1 else 0 for e in (k, k + 1)]
            far = lambda t: (a[0] + (b[0] - a[0]) * t, DECK, a[1] + (b[1] - a[1]) * t)
            walk(far(-on[0]), far(1 + on[1]), kind, bump=-0.004 * (k % 2))

    def deck(name, at, yaw, x, z, deep, seed, rail=()):
        add(name, -1, mesh(name, platform(x, z, deep, seed, rail).done(), 'Timber'), at, yaw)
        solid_deck(at, (x, z), spun(yaw))
        for side in rail:
            e = -1 if side in ('left', 'front') else 1
            if side in ('left', 'right'):
                block(beside(at, yaw, e * x, 0.49, 0), (0.05, 0.49, z), spun(yaw))
            else:
                block(beside(at, yaw, 0, 0.49, e * z), (x, 0.49, 0.05), spun(yaw))

    ways = {n: line for (what, n), line in spots.items() if what == 'hole'}
    look = lambda line, k: math.atan2(-(line[k + 1][0] - line[k][0]), -(line[k + 1][2] - line[k][2]))

    # From each basket to behind the next tee
    for n in range(1, 18):
        if n in NO_WALK:
            continue
        a, tee = ways[n][-1], ways[n + 1][0]
        back = beside(tee, look(ways[n + 1], 0), 0, 0, 4.4 if n + 1 != HIGH_TEE[0] else 4.3)
        d = (back[0] - a[0], back[2] - a[2])
        l = math.hypot(*d)
        on = lambda m: (a[0] + d[0] / l * m, a[2] + d[1] / l * m)
        if n + 1 == HIGH_TEE[0]:       # up to the tee on its stilts
            p, q = on(4.0), on(l * 0.40)
            walk((p[0], DECK, p[1]), (q[0], DECK, q[1]))
            walk((q[0], DECK, q[1]), (back[0], HIGH_TEE[1], back[2]), lamps=False)
        elif l > 9:
            path([on(3.6), on(l)])
    tee = ways[HIGH_TEE[0]][0]
    yaw = look(ways[HIGH_TEE[0]], 0)
    deck('High tee', tee, yaw, 5.0, 4.6, HIGH_TEE[1] + 2.2, 61, ('left', 'right'))
    for x in (-4.8, 4.8):
        lamp(beside(tee, yaw, x, 0, 4.4), yaw + (math.pi if x > 0 else 0))

    # A lantern by each tee, and one behind each basket
    for n, line in ways.items():
        yaw = look(line, 0)
        if n != HIGH_TEE[0]:
            lamp(beside(line[0], yaw, -3.3, 0, 1.9), yaw)
        yaw = look(line, len(line) - 2)
        if n != PIER_HOLE:
            lamp(beside(line[-1], yaw, 1.7, 0, -3.4), yaw + math.pi)

    lilies = [[mesh('%s %d' % (name, k), part.done(), name) for name, part in zip(('Lily pad', 'Lily pad, old', 'Lily petals'), pads(80 + k))] for k in range(3)]
    for (what, n), line in sorted(spots.items()):
        at, yaw = line[0], math.radians(n)
        if what == 'walk':
            path([(line[0][0], line[0][2])] + [(q[0], q[2]) for q in line[1::2]])
        elif what == 'pier':
            a, b = line[0], line[-1]
            path([(a[0], a[2]), (b[0], b[2])], 'pier')
            turn = math.atan2(b[0] - a[0], b[2] - a[2])
            deck("The pier's end", (b[0], DECK + 0.004, b[2]), turn, 3.6, 3.4, 3.2, 62)
            for x, z in ((-3.45, 3.25), (3.45, 3.25)):
                lamp(beside((b[0], DECK, b[2]), turn, x, 0, z), turn + (math.pi if x > 0 else 0))
        elif what == 'stilthouse':
            floor = (at[0], 2.0, at[2])
            e = add('Stilt house', -1, None, floor, yaw)
            for name, part in zip(('Timber', 'Lantern iron', 'Lantern glass'), stilt_house()):
                add(name, e, mesh('Stilt house: ' + name, part.done(), name))
            x, z = HOUSE
            solid_deck(beside(floor, yaw, 0, 0, -PORCH / 2), (x + 0.35, z + PORCH / 2 + 0.2), spun(yaw))
            for px, pz, hx, hz in ((0, -z, x, .05), (0, z, x, .05), (-x, 0, .05, z), (x, 0, .05, z)):
                block(beside(floor, yaw, px, 1.27, pz), (hx, 1.27, hz), spun(yaw))
            tall, wide = 4.75 - 2.55, x + 0.55
            tilt = math.atan2(4.7 - 2.55, x)
            for s in (-1, 1):
                block(beside(floor, yaw, s * wide / 2, 4.72 - tall * wide / x / 2, -PORCH / 2 + 0.15),
                      (wide / math.cos(tilt) / 2, 0.07, z + PORCH / 2 + 0.28), spun(yaw, -s * tilt))
            for s in (-1, 1):
                hang(beside(floor, yaw, s * 1.9, 2.42, -z - PORCH + 0.35), yaw)
            # and a way from the porch to the bank
            p, q = beside(floor, yaw, 0, 0, -z - PORCH - 0.1), beside(floor, yaw, 0, 0, -z - PORCH - 4.0)
            r = beside(floor, yaw, 0, 0, -z - PORCH - 22.0)
            walk((p[0], 2.0, p[2]), (q[0], DECK, q[2]), lamps=False)
            walk((q[0], DECK, q[2]), (r[0], DECK, r[2]))
        elif what == 'rowboat':
            e = add('Rowboat', -1, None, (at[0], -0.17, at[2]), yaw)
            for name, part in zip(('Boat paint', 'Timber'), rowboat()):
                add(name, e, mesh('Rowboat: ' + name, part.done(), name))
            block((at[0], 0.10, at[2]), (0.58, 0.22, 1.7), spun(yaw))
            p = Part()
            log(p, (0, -2.4, 0), (0, 0.95, 0), 0.08, 0.07, random.Random(5), 8)
            stake = beside((at[0], 0, at[2]), yaw, 0.55, 0, -2.15)
            add('Mooring post', -1, mesh('Mooring post', p.done(), 'Timber'), stake)
            hang((stake[0], 1.52, stake[2]), yaw)
            q = Part()
            log(q, (0, 0.9, 0), (0, 1.55, 0), 0.03, 0.025, random.Random(6), 6)
            add('Mooring post', -1, mesh('Mooring post, its hook', q.done(), 'Timber'), stake)
        elif what == 'ferry':
            add('Ferry', -1, mesh('Ferry', ferry().done(), 'Timber'), (at[0], 0.34, at[2]), yaw)
            solid_deck((at[0], 0.34, at[2]), (1.3, 2.8), spun(yaw))
            lamp(beside((at[0], 0.34, at[2]), yaw, -1.2, 0, 2.5), yaw)
        elif what == 'needle':
            # Two trunks that lean on each other across hole 16
            turn = look(ways[16], 0)
            for s, r0, r1, seed, z in ((-1, 0.40, 0.17, 71, -0.22), (1, 0.34, 0.15, 72, 0.22)):
                a, b = (s * 3.1, -0.5, z), (-s * 2.3, 7.2, z)
                add('Leaning trunk', -1, mesh('Leaning trunk %d' % seed, trunk(a, b, r0, r1, seed, 0.2).done(), 'Swamp bark'), at, turn)
                lean(block, beside, spun, at, turn, a, b, r0, r1, 0.2)
        elif what == 'leaner':
            # From one point on the ground, and over the other
            a, b = line[0], line[-1]
            flat = math.hypot(b[0] - a[0], b[2] - a[2])
            turn = math.atan2(-(b[2] - a[2]), b[0] - a[0])
            p, q = (0, -0.4, 0), (flat, 5.6, 0)
            add('Leaning trunk', -1, mesh('Leaner %d' % n, trunk(p, q, 0.44, 0.17, 90 + n, 0.55).done(), 'Swamp bark'), a, turn)
            lean(block, beside, spun, a, turn, p, q, 0.44, 0.17, 0.55)
        elif what == 'lilies':
            many = int(n * n * 0.085)
            for _ in range(many):
                w, far = dice.uniform(0, math.tau), n * math.sqrt(dice.random())
                e = (at[0] + far * math.cos(w), 0.0, at[2] + far * math.sin(w))
                turn, those = dice.uniform(0, math.tau), dice.choice(lilies)
                for m in those:
                    add('Lilies', -1, m, e, turn, casts_shadows=False)


def lean(block, beside, spun, at, turn, a, b, r0, r1, bend):
    """Solid boxes along a trunk that trunk() made from a to b, across x."""
    n = 4
    spot = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + math.sin(math.pi * t) * bend, a[2])
    for k in range(n):
        p, q = spot(k / n), spot((k + 1) / n)
        r = (r0 + (r1 - r0) * (k + .5) / n) * 0.92
        up = math.atan2(q[1] - p[1], q[0] - p[0])
        block(beside(at, turn, *[(u + v) / 2 for u, v in zip(p, q)]), (math.dist(p, q) / 2, r, r), spun(turn, up))
