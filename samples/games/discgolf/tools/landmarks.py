"""What stands on the course by the sea besides the holes' own furniture, for tools/make_scene.py: dry
stone walls, a bridge hung on ropes, a lighthouse and a ruined chapel, each where `spots` has it.

`add`, `mesh`, `block`, `beside` and `spun` are make_scene.py's, `course` is 'course' or 'cliffs', `spots` what
tools/course found: (kind, number): points on the ground."""
import math, random

import masonry
import timber
from masonry import SIZE, Arch, box, loft, ragged, rock, rope, sheet, surround, turned, wall
from timber import Part


def put(add, mesh, course, spots, block, beside, spun):
    panels = []
    for (what, n), points in sorted(spots.items()):
        if what == 'wall':
            if not panels:
                for k in range(4):
                    body, loose, solid = wall_panel(k)
                    panels.append((mesh('Dry wall %d' % k, body, 'Dry stone'), mesh('Dry wall top %d' % k, loose, 'Rock'), solid))
            dry_wall(add, block, spun, panels, points, random.Random(n))
        elif what == 'ropebridge':
            rope_bridge(add, mesh, block, beside, spun, n, *points)
        elif what in ('lighthouse', 'chapel'):
            parts, solid = {'lighthouse': lighthouse, 'chapel': chapel}[what]()
            yaw = math.radians(n)
            e = add(what.capitalize(), -1, None, points[0], yaw)
            for name, part in parts.items():
                add(name, e, mesh('%s: %s' % (what.capitalize(), name), part.done(), name))
            for at, half, turn, up in solid:
                block(beside(points[0], yaw, *at), half, spun(yaw + turn, up))


# ---------------------------------------------------------------------------
# Dry stone walls, in panels along x as timber.rail is

def wall_panel(k):
    """2.5 m of one, 0.95 high, and its solid boxes as (x0, x1, y0, y1, half z). The third has fallen in, the last a little."""
    dice, body, loose = random.Random(70 + k), Part(), Part()
    fallen = {2: lambda x: 0.46 * max(0, 1 - ((x - 0.15) / 0.75) ** 2), 3: lambda x: 0.2 * max(0, 1 - ((x + 0.6) / 0.6) ** 2)}.get(k, lambda x: 0)
    # (its ends go into its neighbors)
    xs = [-1.42, -1.25] + [-1.25 + 0.25 * i for i in range(1, 10)] + [1.25, 1.42]
    tops = [0.77 - fallen(x) + (dice.uniform(-.045, .045) if abs(x) < 1.2 else 0) for x in xs]
    size, off = SIZE['Dry stone'], 0.5 * (k % 2)
    rows = {}
    for e in (-1, 1):
        rows[e], uvs = [], []
        for y in (-0.42, 0.10, 0.42, 1.0):
            row = []
            for x, top in zip(xs, tops):
                h = top if y == 1.0 else min(y, top - 0.1)
                z = 0.275 - 0.095 * max(h, 0) / 0.8 + (dice.uniform(-.022, .022) if abs(x) < 1.2 else 0) - (0.045 if abs(x) > 1.3 else 0)
                row.append((x, h, e * z))
            rows[e].append(row)
            uvs.append([(e * x / size, -q[1] / size + off) for x, q in zip(xs, row)])
        sheet(body, rows[e], uvs, lambda q: (0, 0, e))
    a, b = rows[-1][-1], rows[1][-1]
    sheet(body, [a, b], [[(q[0] / size, q[2] / size) for q in r] for r in (a, b)], lambda q: (0, 1, 0))
    for i, e in ((0, -1), (-1, 1)):
        ring = [r[i] for r in rows[-1]] + [r[i] for r in reversed(rows[1])]
        body.face(ring, (e, 0, 0), [(q[2] / size, -q[1] / size) for q in ring])
    # On edge along its top; what fell lies at its foot
    x = -1.25
    while x < 1.2:
        w = min(dice.uniform(0.17, 0.33), 1.27 - x)
        if fallen(x + w / 2) < 0.1:
            tall = dice.uniform(0.085, 0.135)
            rock(loose, (x + w / 2, 0.75 - fallen(x + w / 2) + tall, dice.uniform(-.02, .02)), (w / 2 + .012, tall, dice.uniform(0.17, 0.215)), dice,
                 dice.uniform(-.08, .08), dice.uniform(-.16, .16))
        x += w
    for _ in range((0, 0, 6, 2)[k]):
        r = dice.uniform(0.09, 0.17)
        rock(loose, (dice.uniform(-0.6, 0.8) if k == 2 else dice.uniform(-1.1, 0), r * 0.5, dice.choice((-1, 1)) * dice.uniform(0.36, 0.72)),
             (r * 1.3, r, r), dice, dice.uniform(0, 6))
    solid = [(-1.25, 1.25, -0.4, 0.42 if k != 2 else 0.33, 0.255)]
    for x0, x1 in {2: ((-1.25, -0.55), (0.82, 1.25)), 3: ((-1.25, -1.0), (-0.2, 1.25))}.get(k, ((-1.25, 1.25),)):
        solid.append((x0, x1, 0.42, 0.95, 0.195))
    if k == 3:
        solid.append((-1.0, -0.2, 0.42, 0.68, 0.195))
    return body.done(), loose.done(), solid


def dry_wall(add, block, spun, panels, points, dice):
    was = None
    for a, b in zip(points, points[1:]):
        k = dice.choice([i for i in (0, 0, 1, 1, 2, 3, 3) if i != was])
        was, way = k, dice.choice((-1, 1))
        d = [(q - p) * way for p, q in zip(a, b)]
        yaw, up = math.atan2(-d[2], d[0]), math.atan2(d[1], math.hypot(d[0], d[2]))
        at, turn = [(p + q) / 2 for p, q in zip(a, b)], spun(yaw, up)
        body, loose, solid = panels[k]
        add('Dry wall', -1, body, at, rotation=turn)
        add('Dry wall top', -1, loose, at, rotation=turn)
        c, s, cu, su = math.cos(yaw), math.sin(yaw), math.cos(up), math.sin(up)
        for x0, x1, y0, y1, z in solid:
            x, y = (x0 + x1) / 2, (y0 + y1) / 2
            along = x * cu - y * su
            block((at[0] + along * c, at[1] + x * su + y * cu, at[2] - along * s), ((x1 - x0) / 2, (y1 - y0) / 2, z), turn)


# ---------------------------------------------------------------------------
# The bridge of planks on ropes

class Ropebridge(timber.Footbridge):
    """From the ground at a to the ground at b, along z about the middle between them."""
    WIDE = 0.80

    def __init__(self, a, b):
        super().__init__(a, b, 0)
        self.arch = -0.030 * self.long      # it hangs

    def line(self, x, up, slack=0.0, n=20):
        """A rope beside it, `up` over its deck."""
        out = []
        for k in range(n + 1):
            y, z = self.deck(k / n)
            out.append((x, y + up - slack * 4 * k / n * (1 - k / n), z))
        return out

    def parts(self):
        wood, ropes, dice = Part(), Part(), random.Random(int(self.long * 10))
        n = round(self.long / 0.30)
        for k in range(n):
            (y0, z0), (y1, z1) = self.deck((k + 0.07) / n), self.deck((k + 0.93) / n)
            up, tip, turn, w = timber.unit((0, z1 - z0, y0 - y1)), dice.uniform(-.012, .012), dice.uniform(-.012, .012), self.WIDE + dice.uniform(-.05, .05)
            y, z = (y0 + y1) / 2 - 0.02 + dice.uniform(-.006, .006), (z0 + z1) / 2
            timber.board(wood, (-w, y - tip, z - turn), (w, y + tip, z + turn), math.hypot(y1 - y0, z1 - z0) - dice.uniform(0, .02), 0.038, up, dice)
        for e in (-1, 1):     # a sill on the ground, and the posts
            y, z = self.deck((e + 1) / 2)
            timber.board(wood, (-1.15, y - 0.09, z + e * 0.10), (1.15, y - 0.09, z + e * 0.10), 0.24, 0.20, (0, 1, 0), dice, 0.012)
            for x in (-0.98, 0.98):
                timber.log(wood, (x, y - 1.1, z + e * 0.10), (x * 1.03, y + 1.38, z + e * 0.20), 0.115, 0.10, dice)
                timber.log(wood, (x * 1.25, y - 0.9, z + e * 1.75), (x * 1.3, y + 0.22, z + e * 1.95), 0.06, 0.055, dice, 7)
                rope(ropes, [(x * 1.03, y + 1.17, z + e * 0.18), (x * 1.15, y + 0.62, z + e * 1.05), (x * 1.28, y + 0.10, z + e * 1.92)], 0.021)
                for up, turns in ((1.17, 2), (0.55, 1)):   # wound about the post
                    for j in range(turns):
                        ring = [(x * 1.02 + 0.125 * math.cos(i / 6 * math.tau), y + up - j * 0.04, z + e * 0.17 + 0.125 * math.sin(i / 6 * math.tau)) for i in range(7)]
                        rope(ropes, ring, 0.024, 3)
            timber.log(wood, (-1.0, y + 0.02 - 0.12, z), (1.0, y + 0.02 - 0.12, z), 0.06, 0.06, dice, 7)
        for x in (-1, 1):
            hand, knee, toe = self.line(x * 0.99, 1.17, 0.17), self.line(x * 0.97, 0.55, 0.05), self.line(x * 0.88, 0.17, 0.0)
            for line in (knee, toe):     # made fast to the posts
                for k, e in ((0, -1), (-1, 1)):
                    line[k] = (x * 0.92, line[k][1], line[k][2] + e * 0.14)
            rope(ropes, hand, 0.024)
            rope(ropes, knee, 0.015, 3)
            rope(ropes, toe, 0.015, 3)
            rope(ropes, self.line(x * 0.72, -0.062), 0.026)
            for k in range(1, 20):    # from the handrail to the planks
                foot = (x * 0.78, toe[k][1] - 0.20, toe[k][2] + dice.uniform(-.02, .02))
                rope(ropes, [hand[k], knee[k], toe[k], foot], 0.010, 3)
        return {'Timber': wood.done(), 'Rope': ropes.done()}


def rope_bridge(add, mesh, block, beside, spun, n, a, b):
    way = Ropebridge(a, b)
    e = add('Rope bridge', -1, None, way.mid, way.yaw, components={'bridge': {'long': round(way.long / 2, 3), 'wide': way.WIDE}})
    for name, part in way.parts().items():
        add(name, e, mesh('Rope bridge %d: %s' % (n, name), part, name))
    for (y0, z0), (y1, z1) in way.spans(12):
        up, half = math.atan2(y1 - y0, z1 - z0), math.dist((y0, z0), (y1, z1)) / 2 + 0.01
        turn = spun(way.yaw, up, 'z')
        block(beside(way.mid, way.yaw, 0, (y0 + y1) / 2 - 0.10, (z0 + z1) / 2), (way.WIDE, 0.10, half), turn)
        for x in (-0.93, 0.93):   # as high as the rope at one's knees
            block(beside(way.mid, way.yaw, x, (y0 + y1) / 2 + 0.17, (z0 + z1) / 2), (0.05, 0.37, half), turn)
    for z in (-1, 1):
        for x in (-0.98, 0.98):
            y = way.deck((z + 1) / 2)[0]
            block(beside(way.mid, way.yaw, x, y + 0.29, z * (way.long / 2 + 0.15)), (0.10, 1.09, 0.10), spun(way.yaw))


# ---------------------------------------------------------------------------
# The lighthouse. Its door looks down -z, the keeper's store leans on it at +x.

def tower(y):
    """How thick it is, up to the gallery."""
    return 1.74 + 0.86 * max(0.0, (12.6 - y) / 12) ** 1.4


def lighthouse():
    dice = random.Random(31)
    p = {n: Part() for n in ('Whitewash', 'Faded red', 'Rock', 'Granite wall', 'Slate', 'Iron', 'Window', 'Lamp', 'Timber', 'Lantern glass')}
    white, red, cut, iron, dark = p['Whitewash'], p['Faded red'], p['Rock'], p['Iron'], p['Window']
    turned(p['Granite wall'], [(3.12, -1.5), (3.08, 0.48)], 32, 2.5, 8)
    turned(cut, [(3.16, 0.46), (3.16, 0.58), (3.12, 0.62), (2.3, 0.62)], 32, 1.5, 12)
    turned(white, [(tower(y), y) for y in (0.55, 2, 4, 6.2)])
    turned(red, [(tower(y) + 0.004, y) for y in (6.2, 7.7, 9.2)])
    turned(white, [(tower(y), y) for y in (9.2, 11, 12.6)] + [(1.86, 12.82), (2.12, 13.02), (2.3, 13.12), (2.3, 13.2)])
    # The gallery and the lantern
    turned(iron, [(2.2, 13.2), (2.52, 13.2), (2.52, 13.34), (1.2, 13.34)])
    for y, r in ((13.72, 0.014), (14.08, 0.014), (14.42, 0.026)):
        turned(iron, [(2.44 - r, y - r), (2.44 + r, y - r), (2.44 + r, y + r), (2.44 - r, y + r), (2.44 - r, y - r)], 24)
    for k in range(16):
        a = k / 16 * math.tau
        x, z = 2.44 * math.cos(a), 2.44 * math.sin(a)
        box(iron, (x - .022, 13.33, z - .022), (x + .022, 14.41, z + .022), 1, dice, caps=(False, False))
    turned(white, [(1.36, 13.33), (1.36, 14.12)], 24, 3, 3)
    turned(iron, [(1.42, 14.10), (1.42, 14.20), (0, 14.20)], 20)
    panes = [[(1.24 * math.cos((k + .5) / 10 * math.tau), y, 1.24 * math.sin((k + .5) / 10 * math.tau)) for k in range(10)] for y in (14.2, 15.9)]
    loft(p['Lantern glass'], panes, 1, dice, (False, False))
    for (x, y, z), (_, top, _) in zip(*panes):
        turn = lambda u, v, w, c=x / 1.24, s=z / 1.24: ((1.24 + u) * c - w * s, v, (1.24 + u) * s + w * c)
        box(iron, (-.035, y, -.03), (.03, top, .03), 1, dice, turn, (False, False))
    turned(iron, [(1.20, 15.02), (1.275, 15.02), (1.275, 15.07), (1.20, 15.07)], 10)
    turned(p['Lamp'], [(0.12, 14.2), (0.12, 14.5), (0.36, 14.6), (0.46, 14.8), (0.42, 14.82), (0.55, 15.02), (0.55, 15.12), (0.42, 15.32), (0.46, 15.34), (0.34, 15.56), (0, 15.62)], 14)
    turned(red, [(0, 15.88), (1.50, 15.88), (1.50, 15.98), (1.36, 16.06), (1.16, 16.38), (0.86, 16.66), (0.48, 16.86), (0.2, 16.92), (0.2, 17.12), (0.24, 17.16), (0.17, 17.3), (0, 17.36)], 24)
    box(iron, (-.018, 17.3, -.018), (.018, 18.1, .018), 1, dice)

    def opening(turn, y, wide, tall, r, name=cut):
        """A window or the door's surround, on a wall that is r from the middle at its foot, looking `turn` round from -z."""
        c, s = math.cos(turn), math.sin(turn)
        at = lambda x, h, z: (x * c - (z + r) * s, h + y, -x * s - (z + r) * c)
        w = wide / 2
        for x0, x1, y0, y1, out in ((-w - .16, -w, 0, tall, .10), (w, w + .16, 0, tall, .10), (-w - .20, w + .20, tall, tall + .2, .13), (-w - .22, w + .22, -.13, 0, .17)):
            if y1 > 0 or name is cut:
                box(name, (x0, y0, -.35), (x1, y1, out), SIZE['Rock'], dice, at)
        return at
    for turn, y in ((0, 5.0), (0, 10.4), (2.2, 3.4), (-1.9, 7.4), (2.6, 9.9)):
        at = opening(turn, y, 0.5, 0.95, tower(y))
        box(dark, (-.26, 0, -.3), (.26, .95, .012), 1, dice, at)
        box(white, (-.02, 0, 0), (.02, .95, .035), 3, dice, at)
        box(white, (-.25, .46, 0), (.25, .50, .033), 3, dice, at)
    at = opening(0, 0.62, 1.02, 2.1, tower(0.62))
    for k in range(6):
        x = -0.425 + k * 0.17
        timber.board(p['Timber'], at(x, 0, .02), at(x, 2.1, .02), 0.166, 0.05, (0, 0, -1), dice)
    for y in (0.4, 1.65):
        box(iron, (-.45, y, .04), (.36, y + .06, .056), 1, dice, at)
    box(iron, (.34, 1.0, .04), (.40, 1.12, .10), 1, dice, at)
    loft(cut, [[at(-.75, 2.3, z), at(.75, 2.3, z), at(0, 2.68, z)] for z in (-.4, .2)], SIZE['Rock'], dice)
    for y, z in ((0.42, 3.55), (0.21, 3.95)):
        box(cut, (-0.85, -1.5, -z), (0.85, y, -2.7), SIZE['Rock'], dice)
    # The store: its roof falls away from the tower
    roof = lambda x: 3.45 - (x - 1.6) * 0.40
    off = [(1.7, -1.55), (5.0, -1.55), (5.0, 1.55), (1.7, 1.55)]
    loft(white, [[(x, 0.35, z) for x, z in off], [(x, roof(x), z) for x, z in off]], 3, dice, (False, False))
    box(p['Granite wall'], (1.7, -1.5, -1.61), (5.06, 0.4, 1.61), 2.5, dice)
    for k in range(7):
        x0, x1 = 1.5 + k * 0.54, 1.5 + (k + 1) * 0.54 + 0.05
        ends = [(x0, roof(x0) + .02), (x1, roof(x1) + .02), (x1, roof(x1) + .085), (x0, roof(x0) + .05)]
        loft(p['Slate'], [[(x, y, z) for x, y in ends] for z in (-1.76, 1.76)], SIZE['Slate'], dice)
    box(white, (3.9, 2.2, 0.85), (4.4, 3.5, 1.35), 3, dice, caps=(False, False))
    box(cut, (3.84, 3.5, 0.79), (4.46, 3.6, 1.41), 1.5, dice)
    for y, x, turn, r, wide in ((1.15, 3.5, 0, 1.55, .6), (1.2, 0, -math.pi / 2, 5.0, .7)):
        c = opening(turn, y, wide, 0.8, r)
        at = lambda *q: tuple(a + b for a, b in zip(c(*q), (x, 0, 0)))
        if x:      # (the one beside the door is not before the middle)
            shift(cut, 4 * 24, x)
        box(dark, (-wide / 2 - .01, 0, -.3), (wide / 2 + .01, .8, .012), 1, dice, at)
        box(white, (-.02, 0, 0), (.02, .8, .035), 3, dice, at)
    solid = []

    def round_(y0, y1, r, ways=4):
        for k in range(ways):   # as many sides twice
            solid.append(((0, (y0 + y1) / 2, 0), (r * 0.985, (y1 - y0) / 2, r * 0.985 * math.tan(math.pi / 2 / ways)), k * math.pi / ways, 0))
    round_(-1.5, 0.62, 3.12)
    for y0, y1 in ((0.62, 3.1), (3.1, 5.6), (5.6, 8.1), (8.1, 10.6), (10.6, 13.0)):
        round_(y0, y1, tower((y0 + y1) / 2))
    round_(13.0, 13.34, 2.5)
    round_(13.34, 15.88, 1.33)
    round_(15.88, 16.3, 1.4)
    round_(16.3, 17.2, 0.8, 2)
    tilt = -math.atan(0.40)
    solid += [((3.38, 0.4, 0), (1.68, 1.9, 1.58), 0, 0), ((3.4, roof(3.4) - .28, 0), (2.0, 0.33, 1.7), 0, tilt), ((4.15, 2.9, 1.1), (0.28, 0.7, 0.28), 0, 0),
              ((0, -0.54, -3.2), (0.85, 0.96, 0.35), 0, 0), ((0, -0.645, -3.4), (0.85, 0.855, 0.55), 0, 0)]
    return p, solid


def shift(part, count, x):
    part.pos[-count:] = [(q[0] + x, *q[1:]) for q in part.pos[-count:]]


# ---------------------------------------------------------------------------
# The chapel. One comes to its gable from +z and goes through its nave to where its far end was.

FOOT = -1.0


def chapel():
    dice = random.Random(47)
    face, cut, solid = Part(), Part(), []
    lay = lambda z: lambda s, y, e: (s, y, z + e)       # along x
    down = lambda x: lambda s, y, e: (x + e, y, s)      # along z

    def raise_(line, arches, along_x, at, thick=0.8, smooth=0.0):
        place = (lay if along_x else down)(at)
        for s0, s1, lo, hi in wall(face, cut, place, thick, FOOT, line, arches):
            half = [(s1 - s0) / 2, (hi - lo) / 2, thick / 2]
            solid.append((place((s0 + s1) / 2, (lo + hi) / 2, 0), half if along_x else half[::-1], 0, 0))
        for a in arches:
            surround(cut, place, thick, a, line, dice, 0.32 if a.half < 1 else 0.42)
        # Loose stones that are still up there
        for (a, y), (b, z) in zip(line, line[1:]):
            if 0.3 < b - a < 1.2 and abs(z - y) < 0.15 and dice.random() < 0.55:
                r = dice.uniform(0.09, 0.16)
                rock(cut, place((a + b) / 2 + dice.uniform(-.1, .1), (y + z) / 2 + r * 0.6, dice.uniform(-.15, .15)), (r * 1.5, r, r * 1.5), dice, dice.uniform(0, 6))

    # The gable: whole at -x, its other shoulder broken
    door, light = Arch(0, 2.03, FOOT, 3.45, 3.0), Arch(0, 0.36, 7.15, 8.05, 0.62)
    slope = lambda x: 10.3 - abs(x) * 1.2
    line = [(-4.8, slope(4.8)), (0, slope(0)), (0.75, slope(0.75))] + ragged([(0.75, 8.7), (1.5, 8.1), (1.9, 7.2), (3.0, 6.0), (3.5, 5.2), (4.8, 4.3)], dice)
    raise_(line, [door, light], True, 8.4)
    for k in range(8):       # slabs up its edge, and a cross
        x0, x1 = -4.86 + k * 0.6, -4.86 + (k + 1) * 0.6 + 0.02
        ring = [(x, slope(x) + d) for x, d in ((x0, -.03), (x1, -.03), (x1, .13), (x0, .17))]
        loft(cut, [[(x, y, z) for x, y in ring] for z in (7.94, 8.86)], SIZE['Rock'], dice)
    for lo, hi in (((-.17, 10.2, 8.25), (.17, 10.5, 8.55)), ((-.07, 10.5, 8.33), (.07, 11.35, 8.47)), ((-.29, 10.9, 8.335), (.29, 11.04, 8.465))):
        box(cut, lo, hi, SIZE['Rock'], dice)
    solid.append(((0, 10.7, 8.4), (0.12, 0.6, 0.08), 0, 0))
    for e in (-1, 1):        # its corners
        for k in range(10):
            a, b = (0.62, 0.34) if k % 2 else (0.34, 0.62)
            x0, x1 = sorted((e * 4.835, e * (4.835 - a)))
            box(cut, (x0, k * 0.42 - 0.2, 8.835 - b), (x1, k * 0.42 + 0.208, 8.835), SIZE['Rock'], dice)
    # The sides
    left = ragged([(-8, 3.3), (-7, 3.0), (-6.2, 1.7), (-4.5, 1.1), (-2.2, 1.4), (-1.2, 2.4), (0.2, 2.9), (2, 2.6), (3.2, 3.7), (4.4, 4.1), (8, 4.1)], dice)
    right = ragged([(-8, 4.3), (-6.2, 4.1), (-4.5, 4.0), (-3.4, 2.4), (-1.8, 1.5), (1.2, 1.0), (2.4, 1.6), (3.6, 2.9), (4.4, 3.2), (6, 3.6), (8, 4.0)], dice)
    raise_(left, [Arch(z, 0.48, 1.3, 2.5, 0.85) for z in (-0.1, 5.3)], False, -4.4)
    raise_(right, [Arch(z, 0.48, 1.3, 2.5, 0.85) for z in (-5.3, 0, 5.3)], False, 4.4)
    # Of the far end its corners are left, at +x with a side of its great window
    raise_(ragged([(-4.8, 3.3), (-4.0, 2.7), (-3.5, 1.4), (-2.9, 0.7)], dice), [], True, -8.4)
    great = Arch(0, 2.85, FOOT, 3.6, 3.6)
    raise_([(2.45, 5.75), (2.75, 6.1), (2.75, 6.75), (3.2, 6.9), (3.2, 7.35), (3.7, 7.2), (3.7, 6.5), (4.25, 6.3), (4.25, 5.5), (4.8, 5.3)], [great], True, -8.4)
    for x, z, tall in ((-1, 7.3, 3.0), (-1, 2.9, 2.6), (-1, -7.4, 2.3), (1, 7.3, 2.9), (1, 3.2, 1.5), (1, -7.4, 3.1)):   # what props them
        deep, w = 0.62, 0.36
        a, b = x * 4.75, x * (4.8 + deep)
        ring = lambda y, y1, d=0.0: [(a, y, z - w), (b - x * d, y1, z - w), (b - x * d, y1, z + w), (a, y, z + w)]
        loft(face, [ring(FOOT, FOOT), ring(tall - .5, tall - .5, .08)], SIZE['Granite wall'], dice, (False, False))
        loft(cut, [ring(tall - .5, tall - .5, .04), ring(tall, tall - .42, .04)], SIZE['Rock'], dice, (False, True))
        solid.append(((x * (4.8 + deep / 2 - .02), (FOOT + tall - .22) / 2, z), (deep / 2, (tall - .22 - FOOT) / 2, w), 0, 0))
    # What fell, none of it in the middle of the nave nor on the way in and out
    for n, (x0, x1), (z0, z1), (lo, hi) in ((9, (-3.8, -2.6), (-7.4, -1.5), (.16, .36)), (7, (-6.4, -5.1), (-6, -2.4), (.15, .38)), (8, (2.6, 3.8), (-3, 3), (.15, .34)),
                                             (7, (5.1, 6.5), (-3, 2.4), (.16, .36)), (5, (2.5, 4.6), (-10.6, -9.1), (.18, .42)), (5, (-4.4, -2.4), (-10.6, -9.1), (.16, .4)),
                                             (4, (2.9, 5.2), (9.3, 10.8), (.16, .34))):
        for _ in range(n):
            x, z, r, turn = dice.uniform(x0, x1), dice.uniform(z0, z1), dice.uniform(lo, hi), dice.uniform(0, math.pi)
            half = (r * dice.uniform(1.0, 1.35), r * dice.uniform(.6, .9), r)
            rock(cut, (x, half[1] * 0.55, z), half, dice, turn, dice.uniform(-.2, .2), dice.choice((4, 5, 6)))
            if r > 0.2:
                solid.append(((x, half[1] * 0.45, z), (half[0] * .92, half[1], half[2] * .92), turn, 0))
    return {'Granite wall': face, 'Rock': cut}, solid
