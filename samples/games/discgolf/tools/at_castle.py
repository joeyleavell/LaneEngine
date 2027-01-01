"""Castle Hill: what stands on it besides the holes' own furniture, its materials and its light, for tools/make_scene.py:
the fort with its gatehouse, courts and keep, the broken aqueduct, a round tower, a temple and a bell wall. The
fort's numbers are those of tools/course/site_castle.lane, which levels the ground in it. All of it is solid, by
boxes: what they are is also written to tools/castle_walls.txt, for the map (`course picture castle`)."""
import math, os, random, zlib

import landmarks
import masonry
import timber
from masonry import SIZE, Arch, loft, rock, surround, turned, wall
from timber import Part

NAME = 'Castle Hill'
LOW = 0.0            # the scene's Course.low, as in tools/course/site_castle.lane
MASONRY = True       # tools/masonry.py's materials are there too, here with pictures of pale limestone:
MATERIALS = [('Ember plastic', [1.0, 0.42, 0.10], 0.9, 0.0),     # (glows after dusk, as all that ends so: src/sky_night.lane)
             ('Banner red', [0.36, 0.022, 0.022], 0.85, 0.0), ('Banner gold', [0.55, 0.33, 0.05], 0.8, 0.0),
             ('Bronze', [0.30, 0.20, 0.09], 0.42, 0.85)]
FILES = {'Granite wall': 'assets/timber/Castle wall.lmat', 'Dry stone': 'assets/timber/Field stone.lmat',
         'Rock': 'assets/timber/Castle stone.lmat'}
PAINTED = 'castle_stone.txt'

# The fort: along the middle of its walls
X0, Z0, X1, Z1, INNER = 48.0, -233.0, 172.0, -113.0, 112.0
LOWER, UPPER, BASTION = 58.0, 61.5, 63.0
KEEP, KEEP_TOP = (164.0, -121.0), 76.0
FOOT = 44.0          # under the lowest ground at its walls
THICK = 2.2


# ---------------------------------------------------------------------------
# The pictures: masonry.py's own, in the colors of limestone in the sun, and flagstones for the courts

def paint(where):
    """Writes the pictures and .lmat files of FILES into `where`, if they are not there or this file changed."""
    told = os.path.join(where, PAINTED)
    text = open(__file__, encoding='utf-8').read()
    now = str(zlib.crc32(text[text.index('def paint(where)'):text.index('# What is ' + 'built')].encode()))
    names = [os.path.basename(p)[:-5] for p in FILES.values()] + ['Flagstones']
    if os.path.exists(told) and open(told).read() == now and all(os.path.exists(os.path.join(where, n + '.lmat')) for n in names):
        return
    from PIL import Image, ImageChops
    for name, of, dark, light in (('Castle wall', 'Granite wall', (186, 166, 130), (250, 236, 206)),
                                  ('Field stone', 'Dry stone', (146, 130, 100), (242, 228, 196)),
                                  ('Castle stone', 'Rock', (200, 184, 152), (252, 242, 218))):
        color = Image.open(os.path.join(where, of + '_color.png')).convert('RGB')
        warm = timber.colored(color.convert('L').point([max(0, min(255, int(i * 1.12 - 18))) for i in range(256)]), dark, light)
        # (what grows on it keeps a little of its own color; joints stay dark)
        Image.blend(warm, ImageChops.multiply(color, Image.new('RGB', color.size, (255, 238, 204))), 0.12).save(
            os.path.join(where, name + '_color.png'), optimize=True)
        lmat = open(os.path.join(where, of + '.lmat'), encoding='utf-8').read()
        with open(os.path.join(where, name + '.lmat'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(lmat.replace(of + '_color.png', name + '_color.png'))
    mask, out, tint = masonry.stones(880, 7, (0.9, 1.9), 7, 0.5)
    grain = masonry.cloudy(32, 890, 0.62)
    color = ImageChops.multiply(timber.colored(grain, (164, 148, 118), (226, 212, 180)), tint.convert('L').convert('RGB').point([min(255, int(128 + (i - 128) * 0.7 + 90)) for i in range(256)] * 3))
    between = timber.colored(masonry.cloudy(64, 895), (92, 84, 56), (134, 126, 84))     # earth and dry grass
    color = Image.composite(color, between, mask)
    tall = Image.blend(ImageChops.multiply(masonry.curve(masonry.wrapped(5, mask), 60, 245), Image.blend(grain, out, 0.4).point([190 + i // 4 for i in range(256)])), masonry.wrapped(2, mask), 0.3)
    timber.save(where, 'Flagstones', color, timber.normals(masonry.wrapped(1.0, tall), 1.1), 0.85)
    open(told, 'w', newline='\n').write(now)


# ---------------------------------------------------------------------------
# What is built

class Building:
    """Parts by material, about `at`, turned by `yaw`; and its solid boxes, in the world."""

    def __init__(self, name, at, yaw=0.0):
        self.name, self.at, self.yaw, self.parts, self.solid = name, at, yaw, {}, []
        self.dice = random.Random(zlib.crc32(name.encode()))

    def part(self, name):
        return self.parts.setdefault(name, Part())

    def world(self, x, y, z):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        return self.at[0] + x * c + z * s, self.at[1] + y, self.at[2] - x * s + z * c

    def block(self, at, half, turn=0.0, up=0.0):
        """A solid box of its own; `at` is beside the building's middle. (One is 40 m long at most: src/discgolf.lane's
        Block. A longer one becomes two.)"""
        if half[0] > 20:
            c, s, h = math.cos(turn) * half[0] / 2, math.sin(turn) * half[0] / 2, (half[0] / 2,) + tuple(half[1:])
            for k in (-1, 1):
                self.block((at[0] + k * c, at[1], at[2] - k * s), h, turn, up)
            return
        self.solid.append((self.world(*at), half, self.yaw + turn, up))

    def box(self, lo, hi, name='Rock', place=lambda *q: q, solid=False, caps=(True, True)):
        masonry.box(self.part(name), lo, hi, SIZE.get(name, 1.5), self.dice, place, caps)
        if solid:
            self.block([(a + b) / 2 for a, b in zip(lo, hi)], [(b - a) / 2 for a, b in zip(lo, hi)])

    def rubble(self, n, x, z, y, r, solid=0.34):
        """Fallen stones; the large ones are solid."""
        for _ in range(n):
            a, b, big, turn = self.dice.uniform(*x), self.dice.uniform(*z), self.dice.uniform(*r), self.dice.uniform(0, math.pi)
            half = (big * self.dice.uniform(1, 1.4), big * self.dice.uniform(.6, .9), big)
            rock(self.part('Rock'), (a, y + half[1] * 0.5, b), half, self.dice, turn, self.dice.uniform(-.2, .2), self.dice.choice((4, 5, 6)))
            if big > solid:
                self.block((a, y + half[1] * 0.4, b), (half[0] * .92, half[1], half[2] * .92), turn)

    def run(self, a, b, tops, foot, thick=THICK, arches=(), cut=0.4):
        """A wall from a to b (x, z), its top in steps: (from, to, height), meters along it. Each step is one
        solid box; over an arch there are some more (`over`)."""
        long = math.dist(a, b)
        dx, dz = (b[0] - a[0]) / long, (b[1] - a[1]) / long
        place = lambda s, y, e: (a[0] + dx * s - dz * e, y, a[1] + dz * s + dx * e)
        turn = math.atan2(-dz, dx)
        line = [p for s0, s1, y in tops for p in ((s0, y), (s1, y))]
        wall(self.part('Granite wall'), self.part('Rock'), place, thick, foot, line, arches)
        for o in arches:
            surround(self.part('Rock'), place, thick, o, line, self.dice, cut)

        def solid(s0, s1, y0, y1):
            if s1 - s0 > 0.02 and y1 - y0 > 0.05:
                self.block(place((s0 + s1) / 2, (y0 + y1) / 2, 0), ((s1 - s0) / 2, (y1 - y0) / 2, thick / 2), turn)
        for s0, s1, y in tops:
            at = s0
            for o in sorted((o for o in arches if s0 < o.mid < s1), key=lambda o: o.mid):
                solid(at, o.mid - o.half, foot, y)
                if o.sill > foot:
                    solid(o.mid - o.half, o.mid + o.half, foot, o.sill)
                self.over(o, place, y, thick, turn, solid)
                at = o.mid + o.half
            solid(at, s1, foot, y)
        return place

    def over(self, o, place, y, thick, turn, solid):
        """What is over an opening: boxes along its curve, and level ones on them up to the wall's top."""
        crown = o.top(o.mid)
        if o.half < 1:
            solid(o.mid - o.half, o.mid + o.half, o.spring + (crown - o.spring) * .6, y)
            return
        deep = o.r * 0.24
        at = lambda t: (o.half - o.r + o.r * math.cos(t), o.spring + o.r * math.sin(t))
        for k in range(3):
            (x0, y0), (x1, y1) = at(o.end * k / 3), at(o.end * (k + 1) / 3)
            long = math.hypot(x1 - x0, y1 - y0)
            nx, ny = (y1 - y0) / long, (x0 - x1) / long          # away from the opening
            for e in (-1, 1):
                m = place(o.mid + e * ((x0 + x1) / 2 + nx * deep / 2), (y0 + y1) / 2 + ny * deep / 2, 0)
                self.block(m, (long / 2 + .03, deep / 2, thick / 2), turn, math.atan2(y1 - y0, e * (x1 - x0)))
                if k < 2:
                    solid(*sorted((o.mid + e * x0, o.mid + e * x1)), y1, y)
            if k == 2:
                solid(o.mid - x0, o.mid + x0, crown, y)

    def crown(self, place, s0, s1, y, out, wide=1.35, gap=1.25, high=1.15, lost=0.12):
        """Merlons on a wall, along its outer edge `out`."""
        n = max(int((s1 - s0 + gap) / (wide + gap)), 1)
        step = (s1 - s0 + gap) / n
        for k in range(n):
            s = s0 + k * step
            if self.dice.random() < lost:
                continue
            tall = high * (1 if self.dice.random() < .8 else self.dice.uniform(.4, .8))
            e0, e1 = sorted((out, out - math.copysign(0.62, out)))
            corners = [(s, e0), (s + step - gap, e0), (s + step - gap, e1), (s, e1)]
            loft(self.part('Granite wall'), [[place(u, h, e) for u, e in corners] for h in (y - 0.02, y + tall)], SIZE['Granite wall'], self.dice, (False, False))
            wider = [(s - .06, e0 - .06), (s + step - gap + .06, e0 - .06), (s + step - gap + .06, e1 + .06), (s - .06, e1 + .06)]
            loft(self.part('Rock'), [[place(u, h, e) for u, e in wider] for h in (y + tall - 0.03, y + tall + 0.10)], SIZE['Rock'], self.dice)
            p, q = place(s, 0, 0), place(s + 1, 0, 0)
            m = place(s + (step - gap) / 2, y + tall / 2 + .04, (e0 + e1) / 2)
            self.block(m, ((step - gap) / 2, tall / 2 + .05, 0.33), math.atan2(-(q[2] - p[2]), q[0] - p[0]))

    def ledge(self, place, s0, s1, y, out, deep=0.14, tall=0.28):
        """A band of cut stone along a wall's face."""
        s = s0
        while s < s1 - 0.05:
            to = min(s + self.dice.uniform(1.2, 2.2), s1)
            e0, e1 = sorted((out - math.copysign(.1, out), out + math.copysign(deep, out)))
            loft(self.part('Rock'), [[place(u, h, e) for u, e in ((s + .008, e0), (to - .008, e0), (to - .008, e1), (s + .008, e1))] for h in (y, y + tall)], SIZE['Rock'], self.dice)
            s = to

    def slit(self, place, s, y, out, wide=0.22, tall=1.5):
        """An arrow slit: dark, with a stone about it. It is not an opening."""
        e = math.copysign(abs(out) + .012, out)
        q = lambda w, h0, h1, d: [[place(u, h, k) for u, k in ((s - w, out), (s + w, out), (s + w, e + math.copysign(d, out)), (s - w, e + math.copysign(d, out)))] for h in (h0, h1)]
        loft(self.part('Rock'), q(wide / 2 + .22, y - .25, y + tall + .25, .03), SIZE['Rock'], self.dice)
        loft(self.part('Window'), q(wide / 2, y, y + tall, .045), 1, self.dice)
        loft(self.part('Window'), q(wide * 1.5, y + tall * .55, y + tall * .55 + .2, .045), 1, self.dice)

    def drum(self, x, z, r, foot, top, lean=0.35, crown=0, lost=0.15, broken=0):
        """A round tower, thicker at its foot."""
        p = Part()
        turned(p, [(r + lean, foot), (r + lean, foot + 6 if top - foot > 12 else foot + 1), (r, top - 5 if top - foot > 12 else foot + 3), (r, top)], 28, SIZE['Granite wall'], round(r * math.tau / 2.5))
        self.shifted('Granite wall', p, x, z)
        p = Part()
        turned(p, [(r - .05, top - .55), (r + .22, top - .35), (r + .22, top), (0, top)], 28, SIZE['Rock'], round(r * math.tau / 1.5))
        self.shifted('Rock', p, x, z)
        for k in range(4):
            wide = r + lean * 0.45
            self.block((x, (foot + top) / 2, z), (wide * .985, (top - foot) / 2, wide * .985 * math.tan(math.pi / 8)), k * math.pi / 4)
        for k in range(crown):
            a = (k + .5) / crown * math.tau
            if self.dice.random() < lost:
                continue
            c, s, rr = math.cos(a), math.sin(a), r - .12
            place = lambda u, h, e, c=c, s=s, rr=rr: (x + (rr + e) * c - u * s, h, z + (rr + e) * s + u * c)
            w = math.tau * r / crown * .28
            ring = [(-w, -.31), (w, -.31), (w, .31), (-w, .31)]
            tall = self.dice.uniform(.9, 1.15)
            loft(self.part('Granite wall'), [[place(u, h, e) for u, e in ring] for h in (top - .02, top + tall)], SIZE['Granite wall'], self.dice)
            self.block((x + rr * c, top + tall / 2, z + rr * s), (.31, tall / 2, w), -a)

    def shifted(self, name, p, x, z, y=0.0):
        to = self.part(name)
        n = len(to.pos)
        to.pos += [(q[0] + x, q[1] + y, q[2] + z) for q in p.pos]
        to.nrm += p.nrm
        to.uv += p.uv
        to.idx += [i + n for i in p.idx]


def steps(s0, s1, y0, y1, dice, wide=(1.6, 3.6), rough=0.5):
    """A broken top from one height to another."""
    out, s = [], s0
    while s < s1 - .01:
        to = s + dice.uniform(*wide)
        to = s1 if to > s1 - 0.9 else to
        out.append((s, to, y0 + (y1 - y0) * ((s + to) / 2 - s0) / (s1 - s0) + dice.uniform(-rough, rough)))
        s = to
    return out


# ---------------------------------------------------------------------------
# The fort. Everything in it is in the world's own x, y and z.

def fort():
    all_ = []

    def begin(name):
        all_.append(Building(name, (0, 0, 0)))
        return all_[-1]
    h = THICK / 2
    # North, from the gate's west, where it has fallen, to the northeast tower
    b = begin('North wall')
    d = b.dice
    p = b.run((X0, Z0), (72.6, Z0), [(0, 5.0, 66.2)] + steps(5, 7.6, 65, 63, d, rough=.2) + [(7.6, 12.0, 60.6), (12.0, 15.4, 60.1), (15.4, 17.6, 61.0), (17.6, 20.0, 63.6), (20.0, 24.6, 66.0)], FOOT)
    b.rubble(9, (55, 66), (-231, -227), LOWER, (.2, .55))
    b.rubble(8, (54, 66), (-239, -235), 57.0, (.3, .7))
    p = b.run((87.4, Z0), (X1, Z0), [(0, 25.7, 66.0)] + [(25.7, 40, 68.0)] + steps(40, 58, 67.6, 65.2, d) + [(58, 84.6, 68.0)], FOOT)
    b.crown(p, .8, 24.6, 66.0, -h)
    b.crown(p, 27, 39.5, 68.0, -h, lost=.25)
    b.crown(p, 59, 78, 68.0, -h, lost=.3)
    for s in (6, 13, 20, 33, 65, 73):
        b.slit(p, s, 62.3, -h)
    b.ledge(p, .2, 25, 65.2, -h)
    b.ledge(p, 58, 78, 67.2, -h)
    # West: whole to the bastion, over which one looks at the sea
    b = begin('West wall')
    d = b.dice
    p = b.run((X0, Z0), (X0, Z1), [(0, 44, 66.0)] + steps(44, 62, 64.6, 62.6, d, rough=.6) + [(62, 84, 66.0)] + steps(84, 102.4, 66, 64.6, d, rough=.3) + [(102.4, 121.1, 63.8)], FOOT)
    b.crown(p, 6.5, 43.5, 66.0, h)
    b.crown(p, 62.5, 83.5, 66.0, h, lost=.2)
    for s in (12, 22, 32, 68, 77):
        b.slit(p, s, 62.0, h)
    b.ledge(p, 6, 44, 65.2, h)
    b.ledge(p, 62, 84, 65.2, h)
    # South: the bastion's parapet, the wall over the olives, the tower in its middle
    b = begin('South wall')
    d = b.dice
    p = b.run((X0 - h, Z1), (155.0, Z1), [(0, 18.2, 63.8), (18.2, 24, 66.2)] + steps(24, 40, 65.4, 63.2, d) + [(40, 74, 66.0)] + steps(74, 92, 67.5, 65.6, d) + [(92, 108.1, 68.0)], FOOT)
    b.crown(p, 40.5, 59, 66.0, h)
    b.crown(p, 92.5, 106.5, 68.0, h, lost=.2)
    for s in (22, 46, 54, 97, 103):
        b.slit(p, s, 62.0, h)
    b.ledge(p, 40, 59, 65.2, h)
    b.ledge(p, 92, 107, 67.2, h)
    b.drum(INNER, Z1 + .6, 4.6, FOOT, 69.5, .3, 9)
    # East: a breach, as wide as a barn
    b = begin('East wall')
    d = b.dice
    p = b.run((X1, Z0), (X1, -130.5), [(0, 14, 68.0)] + steps(14, 24.5, 67, 64.4, d, (1.6, 2.6), .3) + [(24.5, 29, 62.9), (29, 35, 62.3), (35, 40.5, 62.8)] + steps(40.5, 48, 64.6, 67.0, d, (1.6, 2.6), .3) + [(48, 102.5, 68.0)], FOOT)
    b.crown(p, 48.8, 101, 68.0, -h, lost=.25)
    for s in (9, 55, 66, 77, 90):
        b.slit(p, s, 63.8, -h)
    b.ledge(p, 48.5, 102, 67.2, -h)
    b.rubble(8, (164, 170), (-208, -193), UPPER, (.2, .5))
    b.rubble(10, (174, 180), (-209, -192), 57.0, (.3, .8))
    b.drum(X1, Z0, 5.6, FOOT, 71.0, .4, 10, .45)
    b.drum(X0, Z0, 5.6, FOOT, 70.0, .4, 11, .1)
    # Between the courts, with a gate one goes through or over
    b = begin('Inner wall')
    d = b.dice
    b.run((INNER, Z0), (INNER, Z1), [(0, 30, 66.0)] + steps(30, 48, 65.4, 64.2, d, rough=.4) + [(48, 71.6, 65.2), (71.6, 82.4, 68.9), (82.4, 98, 65.2)] + steps(98, 120, 64.4, 65.8, d, rough=.4),
          LOWER - 1.2, THICK, [Arch(77.0, 2.75, LOWER - 1.2, 64.2, 2.5)], .45)
    b.rubble(5, (106, 109.5), (-198, -186), LOWER, (.2, .5))
    # The bastion's sides, and the stair up to it
    b = begin('Bastion')
    b.run((64.8, -130.9), (64.8, Z1 - h), [(0, 16.8, 63.35)], 57.0, 1.6)
    b.run((X0 + h, -130.9), (65.6, -130.9), [(0, 12.4, 63.35)], 57.0, 1.6)
    for k in range(5):
        y = LOWER + (k + 1) * 0.92
        b.box((61.6 + .001 * k, 57.0, -132.6 - (4 - k) * 0.72), (65.6, y, -131.7), 'Rock')
        b.block((63.6, (57 + y) / 2, -131.7 - ((4 - k) * 0.72 + .9) / 2), (2.0, (y - 57) / 2, ((4 - k) * 0.72 + .9) / 2))
    # What is left of the hall in the upper court, and the well in the lower
    b = begin('Hall')
    d = b.dice
    b.run((120, -207), (152, -207), steps(0, 11, 64.6, 63.4, d) + [(11, 19, 65.6)] + steps(19, 32, 65, 63, d), 60.4, 1.1, [Arch(15, 1.9, 60.4, 63.2, 1.5)], .34)
    b.run((120, -231.8), (120, -207.5), steps(0, 24.3, 66, 64.0, d, (3, 5)), 60.4, 1.1)
    b.run((152, -224), (152, -207.5), steps(0, 16.5, 62.4, 64.0, d, (3, 5), .3), 60.4, 1.1)
    for x in (129, 143):
        p = Part()
        turned(p, [(.52, 0), (.52, .3), (.42, .36), (.39, 3.3 if x < 135 else 1.5), (0, 3.3 if x < 135 else 1.5)], 16, 1.5, 2)
        b.shifted('Rock', p, x, -219, 61.3)
        for k in (0, 1):
            b.block((x, 61.4 + (1.65 if x < 135 else .75), -219), (.40, 1.7 if x < 135 else .8, .22), k * math.pi / 2)
    well = Part()
    turned(well, [(1.25, -.4), (1.25, .85), (1.32, .87), (1.32, 1.02), (.85, 1.02), (.85, .1), (0, .1)], 20, 1.5, 5)
    b.shifted('Rock', well, 94, -204, LOWER)
    for k in (0, 1):
        b.block((94, LOWER + .3, -204), (1.27, .72, .62), k * math.pi / 2)
    all_ += [gatehouse(), keep()]
    return all_


def gatehouse():
    """Two towers and a passage 5.6 m wide and 6.8 high."""
    b, h = Building('Gatehouse', (0, 0, 0)), 4.0
    p = b.run((72.6, -234.5), (87.4, -234.5), [(0, 14.8, 69.2)], FOOT, 2 * h, [Arch(7.4, 2.8, FOOT, 61.9, 2.9)], .55)
    for x in (74.4, 85.6):
        b.drum(x, -238.3, 2.5, FOOT, 71.4, .3, 6, 0)
        b.slit(lambda s, y, e, x=x: (x + s, y, -238.3 + e), 0, 65.5, -2.52)
    b.crown(p, 5, 9.8, 69.2, -h, lost=0)
    b.crown(p, .3, 14.5, 69.2, h, lost=.2)
    b.ledge(p, 5, 9.8, 68.3, -h, .2, .35)
    b.ledge(p, .2, 14.6, 68.3, h, .16, .3)
    b.box((79.0, 66.2, -238.75), (81.0, 67.9, -238.4))     # a coat of arms
    b.box((79.3, 66.5, -238.85), (80.7, 67.6, -238.7), 'Granite wall')
    return b


def keep():
    """17 m of wall about a mound: one throws from its top, over the side toward the sea, which is low."""
    b, (x, z), r, h = Building('Keep', (0, 0, 0)), KEEP, 8.7, 0.8
    d = b.dice
    n = b.run((x - 9.5, z - r), (x + 9.5, z - r), [(0, 4.4, 83.2), (4.4, 7.4, 82.0), (7.4, 13, 83.2), (13, 16, 81.2), (16, 19, 79.6)], FOOT, 1.6)
    e = b.run((x + r, z - 7.9), (x + r, z + 9.5), [(0, 3.6, 79.0), (3.6, 8.5, 77.7), (8.5, 14.2, 77.2), (14.2, 17.4, 78.6)], FOOT, 1.6)
    w = b.run((x - r, z - 7.9), (x - r, z + 9.5), [(0, 4.5, 81.4), (4.5, 8, 79.4), (8, 14.0, 77.2), (14.0, 17.4, 77.6)], FOOT, 1.6)
    s = b.run((x - 7.9, z + r), (x + 7.9, z + r), [(0, 13.3, 76.55), (13.3, 15.8, 78.0)], FOOT, 1.6)
    b.crown(n, .3, 4.2, 83.2, -h, lost=0)
    b.crown(n, 7.7, 12.8, 83.2, -h, lost=0)
    for place, out, long in ((n, -h, 19), (e, -h, 17.4), (w, h, 17.4), (s, h, 15.8)):
        b.ledge(place, 0, long, 75.4, out, .16, .3)
        b.ledge(place, 0, long, 69.4, out, .12, .24)
        for k, at in enumerate((long * .3, long * .7)):
            b.slit(place, at, 71.5 if k else 65.8, out, .3, 1.7)
    for a, c in ((-1, -1), (1, -1), (-1, 1), (1, 1)):      # its corners stand out
        for k in range(18):
            y, (u, v) = 58 + k, ((1.3, .7) if k % 2 else (.7, 1.3))
            x0, x1 = sorted((x + a * 9.56, x + a * (9.56 - u)))
            z0, z1 = sorted((z + c * 9.56, z + c * (9.56 - v)))
            if y + .98 < (76 if c > 0 else 79):
                b.box((x0, y + .01, z0), (x1, y + .98, z1))
    return b


def roundtower(at, yaw):
    """No roof and no floor: 12 m across, its front low and its back high. The door is on the west, 7 m wide where
    the wall beside it has come down."""
    b, n = Building('Round tower', at, 0.0), 16
    r0, r1, d = 6.2, 7.5, b.dice
    mid = math.atan2(-88, 38)            # toward the tee
    p = b.part('Granite wall')
    for k in range(n):
        a0, a1 = mid + (k - .5) / n * math.tau, mid + (k + .5) / n * math.tau
        off = min(k, n - k)
        tall = (3.1, 3.4, 4.3, 5.2, 6.0, 6.8, 7.6, 8.3, 8.6)[off] + d.uniform(-.2, .2)
        if k in (n - 4, n - 5):
            continue
        if k == n - 6:
            tall = 1.0
        ring = [(r * math.cos(a), r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
        loft(p, [[(x, y, z) for x, z in ring] for y in (-2.5, tall)], SIZE['Granite wall'], d, (False, False))
        wide = [(r * math.cos(a), r * math.sin(a)) for r, a in ((r0 - .04, a0), (r1 + .06, a0), (r1 + .06, a1), (r0 - .04, a1))]
        loft(b.part('Rock'), [[(x, y, z) for x, z in wide] for y in (tall - .02, tall + .16)], SIZE['Rock'], d)
        a, r = (a0 + a1) / 2, (r0 + r1) / 2 * math.cos(math.pi / n)
        b.block((r * math.cos(a), (tall + .16 - 2.5) / 2, r * math.sin(a)), ((r1 - r0) / 2, (tall + .16 + 2.5) / 2, r1 * math.sin(math.pi / n) * .97), -a)
    a = mid + (n - 5) / n * math.tau
    b.rubble(6, (9.5 * math.cos(a) - 2, 9.5 * math.cos(a) + 2), (9.5 * math.sin(a) - 1.5, 9.5 * math.sin(a) + 1.5), -.1, (.2, .42))
    return b


def rampart(points, n):
    """The outer wall beside the third hole: what is left of it stands 2 to 5 m over the terrace."""
    b = Building('Long wall %d' % n, points[0], 0.0)
    line = [tuple(p[i] - points[0][i] for i in (0, 1, 2)) for k, p in enumerate(points) if k == 0 or math.dist(p, points[k - 1]) > .1]
    tall = [(4.6, 4.6, 3.4), (4.8, 4.8, 4.8), (3.0, 2.2, 3.6), (4.8, 4.8, 3.2), (4.4, 3.4, 4.6)]
    for k, (p, q) in enumerate(zip(line, line[1:])):
        long = math.dist((p[0], p[2]), (q[0], q[2]))
        third = long / 3
        tops = [(j * third, (j + 1) * third, p[1] + (q[1] - p[1]) * (j + .5) / 3 + t) for j, t in enumerate(tall[k % 5])]
        place = b.run((p[0], p[2]), (q[0], q[2]), tops, min(p[1], q[1]) - 3.0, 1.5)
        b.crown(place, .5, third * (2 if tall[k % 5][0] == tall[k % 5][1] else 1) - .5, tops[0][2], -.75, lost=.2) if k % 5 in (1, 3) else None
    b.rubble(6, (-4.5, -2), (-60, -10), line[1][1] + .1, (.2, .4), 1)
    return b


# The aqueduct: a line over the river from the hill in the east, 12 m from pier to pier
FROM, WAY = (247.0, 5.6), (0.99228, 0.12404)
CHANNEL, BAY, PIER, SPRING, RISE = 26.6, 12.0, 3.0, 17.6, 4.6


def aqueduct():
    out, foot = [], -5.0
    on = lambda s: (FROM[0] + WAY[0] * s, FROM[1] + WAY[1] * s)
    half = PIER / 2
    for name, s0, s1, tops in (
            ('West arches', 12 - half, 36 + half + 3.0, [(0, 27, CHANNEL), (27, 28.4, 24.4), (28.4, 30, 21.6)]),
            ('East arches', 72 - half - 2.6, 156 + 30, [(0, 1.3, 21.8), (1.3, 2.6, 24.8), (2.6, 114.5 + 2.6 + 1.5 - 32.6, CHANNEL), (114.5 + 2.6 + 1.5 - 32.6, 118.1, CHANNEL)])):
        b = Building(name, (0, 0, 0))
        # (piers stand at 12, 24 and so on; the last arches are over ground that comes up to meet it)
        piers = range(12, 37, 12) if s0 < 40 else range(72, 157, 12)
        arches = [Arch(k + BAY / 2 - s0, (BAY - PIER) / 2, foot, SPRING, RISE) for k in piers if k + BAY <= max(piers)]
        # Stubs over the gap spring from their pier: nothing hangs in the air there
        stub = 3.0 if s0 < 40 else 2.6
        long = s1 - s0
        body = (0, long - stub) if s0 < 40 else (stub, long)
        a, c = on(s0 + body[0]), on(s0 + body[1])
        arches = [Arch(o.mid - body[0], o.half, o.sill, o.spring, 4.4999) for o in arches]
        place = b.run(a, c, [(0, body[1] - body[0], CHANNEL)], foot, 2.6, arches, .5)
        b.ledge(place, 0, body[1] - body[0], 23.6, 1.3, .16, .3)
        b.ledge(place, 0, body[1] - body[0], 23.6, -1.3, .16, .3)
        end, way = (body[1] - body[0], 1) if s0 < 40 else (0, -1)
        for k, (w, lo) in enumerate(((1.0, 19.6), (1.0, 21.2), (.9, 22.6))):   # the broken arch's beginning
            u = end + way * k
            s_, t_ = sorted((u, u + way * w))
            top = (26.0, 25.0, 24.2)[k]
            ring = [(s_, -1.3), (t_, -1.3), (t_, 1.3), (s_, 1.3)]
            loft(b.part('Granite wall'), [[place(s, y, e) for s, e in ring] for y in (lo, top)], SIZE['Granite wall'], b.dice)
            m = place((s_ + t_) / 2, (lo + top) / 2, 0)
            b.block(m, (w / 2, (top - lo) / 2, 1.3), math.atan2(-WAY[1], WAY[0]))
        for k in piers:     # where the arches spring from
            for e in (-1, 1):
                b.ledge(place, k - half - s0 - body[0] - .1, k + half - s0 - body[0] + .1, SPRING - .35, 1.3 * e, .2, .35)
        out.append(b)
    b = Building('Broken piers', (0, 0, 0))
    for s, top in ((-14, 21.5), (0, 24.2), (48, 13.5), (60, 9.0)):
        a, c = on(s - half), on(s + half)
        t = b.dice.uniform(.8, 1.6)
        b.run(a, c, [(0, 1.7, top), (1.7, 3.0, top - t)], foot, 2.6)
    out.append(b)
    return out


def temple(at, yaw):
    """Columns 3.4 m apart about a basket, some still under their beam."""
    b, d = Building('Temple', at, yaw), random.Random(12)
    p = b.part('Rock')
    r, far = 0.55, 4.4
    spots = [(i, j) for i in range(4) for j in range(6) if i in (0, 3) or j in (0, 5)]
    tall = {(0, 0): 6.4, (1, 0): 6.4, (2, 0): 2.3, (3, 0): 6.4, (0, 5): 6.4, (1, 5): 6.4, (2, 5): 6.4, (3, 5): 6.4, (3, 4): 6.4, (0, 2): 1.2, (0, 3): 6.4, (3, 2): 3.4, (3, 1): 6.4,
            (0, 1): 6.4, (0, 4): 2.0, (3, 3): 0.8}
    at_ = lambda i, j: ((i - 1.5) * far, (j - 2.5) * far)
    for i, j in spots:
        x, z = at_(i, j)
        h = tall[i, j]
        c = Part()
        whole = h > 6
        line = [(r + .22, -1.0), (r + .22, .18), (r + .10, .30), (r + .02, .36), (r, .42), (r * .86, h - (.55 if whole else 0))]
        line += [(r * .9, h - .5), (r + .16, h - .28), (r + .16, h - .22), (0, h - .22)] if whole else [(0, h + d.uniform(-.05, .05))]
        turned(c, line, 20, SIZE['Rock'], 3)
        b.shifted('Rock', c, x, z)
        if whole:
            b.box((x - .78, h - .24, z - .78), (x + .78, h, z + .78))
        for k in (0, 1):
            b.block((x, h / 2 - .5, z), (r * .96, h / 2 + .5, r * .5), k * math.pi / 2)
    for (i, j), (k, l) in (((0, 0), (1, 0)), ((0, 5), (3, 5)), ((3, 4), (3, 5)), ((0, 0), (0, 1))):
        (x0, z0), (x1, z1) = at_(i, j), at_(k, l)
        lo, hi = (min(x0, x1) - .6, 6.4, min(z0, z1) - .6), (max(x0, x1) + .6, 7.15, max(z0, z1) + .6)
        b.box(lo, hi, 'Rock', solid=True)
        b.box((lo[0] - .14, 7.13, lo[2] - .14), (hi[0] + .14, 7.38, hi[2] + .14))
    for x, z, turn in ((-9.6, 3.0, .5), (9.4, -4.5, 1.9)):        # drums that rolled away
        c, s = math.cos(turn), math.sin(turn)
        ring = lambda e: [(x + e * c - r * math.cos(k / 14 * math.tau) * s, .34 + r * math.sin(k / 14 * math.tau), z + e * s + r * math.cos(k / 14 * math.tau) * c) for k in range(14)]
        loft(p, [ring(-.8), ring(.8)], SIZE['Rock'], d)
        b.block((x, .3, z), (.78, r * .85, r * .85), -turn)
    return b


def bell(at, yaw):
    """The wall behind the last basket, with its door walled up and the bell above."""
    b = Building('Bell wall', at, yaw)
    lo = b.run((-5.2, 0), (5.2, 0), [(0, 1.6, 6.6), (1.6, 8.8, 9.4), (8.8, 10.4, 5.9)], -2.5, 1.3, [Arch(5.2, 1.2, 6.0, 7.5, 1.1)], .3)
    b.ledge(lo, 1.6, 8.8, 5.2, .65, .16, .26)
    b.ledge(lo, 1.6, 8.8, 5.2, -.65, .16, .26)
    slope = [(-3.75, 9.35), (3.75, 9.35), (0, 11.2)]
    loft(b.part('Rock'), [[(x, y, z) for x, y in slope] for z in (-.75, .75)], SIZE['Rock'], b.dice)
    b.block((0, 9.7, 0), (2.9, .38, .7))
    b.block((0, 10.4, 0), (1.3, .38, .7))
    for x0, x1, y0, y1 in ((-1.35, -1.05, -1, 3.0), (1.05, 1.35, -1, 3.0), (-1.45, 1.45, 3.0, 3.35)):
        b.box((x0, y0, .6), (x1, y1, .80))
    for k in range(7):
        x = -.9 + k * .3
        timber.board(b.part('Timber'), (x, -.2, .69), (x, 3.0, .69), .29, .08, (0, 0, 1), b.dice)
    c = Part()
    turned(c, [(.46, 0), (.44, .08), (.33, .28), (.27, .62), (.17, .78), (0, .82)], 24, 1, 2)
    b.shifted('Bronze', c, 0, 0, 6.75)
    c = Part()
    turned(c, [(0, .8), (.2, .7), (.38, .06), (.46, 0)], 24, 1, 2)
    b.shifted('Bronze', c, 0, 0, 6.74)
    timber.board(b.part('Timber'), (-1.25, 7.66, 0), (1.25, 7.66, 0), .2, .2, (0, 0, 1), b.dice)
    b.block((0, 7.2, 0), (.38, .45, .38))
    return b


# ---------------------------------------------------------------------------
# Banners and torches

def cloth(wide, tall, across, down, hold='top'):
    """A sheet with enough squares to fold, seen from both its sides; hung by its top, or from its left."""
    pos, nrm, uv, idx = [], [], [], []
    for back in (0, 1):
        n = len(pos)
        for j in range(down + 1):
            for i in range(across + 1):
                x = wide * i / across - (wide / 2 if hold == 'top' else 0)
                pos.append((x, -tall * j / down, 0.0))
                nrm.append((0, 0, -1 if back else 1))
                uv.append((i / across, j / down))
        for j in range(down):
            for i in range(across):
                a, b, c, d = [n + q for q in (j * (across + 1) + i, j * (across + 1) + i + 1, (j + 1) * (across + 1) + i, (j + 1) * (across + 1) + i + 1)]
                idx += (a, d, c, a, b, d) if back else (a, c, d, a, d, b)
    return pos, nrm, idx, uv


def hang(add, mesh, timber_part):
    banner = mesh('Banner', cloth(1.5, 4.0, 8, 18), 'Banner red')
    small = mesh('Small banner', cloth(1.1, 2.8, 7, 14), 'Banner gold')
    rod = Part()
    timber.log(rod, (-.9, 0, 0), (.9, 0, 0), .035, .035, random.Random(4), 8)
    rod = mesh('Banner rod', rod.done(), 'Timber')
    for m, (x, y, z), yaw in ((banner, (74.4, 69.0, -241.15), 180), (banner, (85.6, 69.0, -241.15), 180), (small, (77.4, 67.9, -230.35), 0), (small, (82.6, 67.9, -230.35), 0),
                              (small, (110.75, 68.2, -159.6), -90), (small, (110.75, 68.2, -152.4), -90), (banner, (154.2, 75.0, -121), -90), (banner, (161, 74.9, -111.15), 0),
                              (banner, (167, 74.9, -111.15), 0)):
        add('Banner rod', -1, rod, (x, y + .04, z), math.radians(yaw))
        add('Banner', -1, m, (x, y, z), math.radians(yaw), cloth={'held_at': 'top', 'wall': True, 'weight': 350.0, 'wind': 0.8})
    # The flag on the keep
    x, y, z = 157.6, 83.2, -129.6
    pole = Part()
    timber.log(pole, (0, -1.5, 0), (0, 7.4, 0), .085, .05, random.Random(5), 10)
    add('Flagpole', -1, mesh('Flagpole', pole.done(), 'Timber'), (x, y, z))
    add('Flag', -1, mesh('Flag', cloth(3.0, 1.9, 18, 12, 'left'), 'Banner red'), (x + .07, y + 7.2, z), 0.0, cloth={'held_at': 'left'})


TORCHES = [(76.0, 60.6, -238.9, 180), (84.0, 60.6, -238.9, 180), (76.4, 61.2, -230.3, 0), (83.6, 61.2, -230.3, 0), (110.7, 64.6, -160.6, -90), (110.7, 64.6, -151.4, -90),
           (113.3, 64.6, -160.6, 90), (113.3, 64.6, -151.4, 90), (170.7, 64.4, -186.5, -90), (170.7, 64.4, -210.5, -90), (155.9, 79.0, -128.0, 90), (49.3, 62.0, -190, 90)]


def torches(add, mesh, spots):
    """Iron baskets on the walls. src/at_castle.lane lights them after dusk, by the name `Torch`."""
    iron, ember, dice = Part(), Part(), random.Random(7)
    masonry.box(iron, (-.03, -.55, -.02), (.03, .1, .02), 1, dice)
    timber.log(iron, (0, -.45, 0), (0, -.1, .34), .02, .02, dice, 6)
    c = Part()
    turned(c, [(.05, -.12), (.10, -.08), (.17, .10), (.15, .10), (.09, -.04), (0, -.04)], 10, 1, 1)
    n = len(iron.pos)
    iron.pos += [(x, y, z + .36) for x, y, z in c.pos]
    iron.nrm += c.nrm
    iron.uv += c.uv
    iron.idx += [i + n for i in c.idx]
    for _ in range(5):
        rock(ember, (dice.uniform(-.06, .06), .05, .36 + dice.uniform(-.06, .06)), (.06, .05, .05), dice, dice.uniform(0, 6))
    m = mesh('Torch', iron.done(), 'Iron'), mesh('Torch embers', ember.done(), 'Ember plastic')
    at = [((x, y, z), math.radians(yaw)) for x, y, z, yaw in TORCHES]
    for (kind, yaw), points in spots.items():
        if kind == 'bell':
            b = Building('', points[0], math.radians(yaw))
            at += [(b.world(x, 2.6, .67), b.yaw) for x in (-2.2, 2.2)]
        if kind == 'chapel':
            b = Building('', points[0], math.radians(yaw))
            at += [(b.world(x, 2.7, 8.82), b.yaw) for x in (-2.9, 2.9)]
    for where, yaw in at:
        e = add('Torch', -1, m[0], where, yaw)
        add('Embers', e, m[1], casts_shadows=False)


# ---------------------------------------------------------------------------

def light(env):
    """Changes to the scene's environment, over the afternoon that make_scene.py has set."""
    # An hour before sunset, over the sea: gold on the stone, clear air, long shadows
    turn, up = math.radians(252.0), math.radians(16.5)
    env.update({
        'sun_toward': [math.sin(turn) * math.cos(up), math.sin(up), -math.cos(turn) * math.cos(up)],
        'sun_color': [1.0, 0.90, 0.74],
        'ev100': 12.35, 'air_mie': 1.5, 'air_distance': 1.1,
        'fog_density': 0.00035, 'fog_height': 0.0, 'mist': False,
        'shadow_distance': 220.0, 'bloom': 0.08,
    })


def put(add, mesh, spots, block, beside, spun, shapes):
    """`spots`: (kind, number): points on the ground, from the `thing` and `span` lines of the holes' file.
    `shapes`: make_scene.py's box, lathe, tube and ring. `block` makes a solid box."""
    built = fort() + aqueduct()
    for (what, n), points in sorted(spots.items()):
        kind = {'roundtower': roundtower, 'temple': temple, 'bell': bell}.get(what)
        if kind:
            built.append(kind(points[0], math.radians(n)))
        if what == 'rampart':
            built.append(rampart(points, n))
    lines, count = [], 0
    for b in built:
        # (each about its own middle, or far parts of it would shake and nothing of it could be left out)
        all_ = [q for p in b.parts.values() for q in p.pos]
        mid = [round((min(q[i] for q in all_) + max(q[i] for q in all_)) / 2, 2) for i in range(3)]
        e = add(b.name, -1, None, b.world(*mid), b.yaw)
        for name, p in b.parts.items():
            p.pos = [tuple(q[i] - mid[i] for i in range(3)) for q in p.pos]
            add(name, e, mesh('%s: %s' % (b.name, name), p.done(), name))
        for at, half, yaw, up in b.solid:
            block(at, half, spun(yaw, up))
            lines.append((at, half, yaw))
        print('%5d solid boxes: %s' % (len(b.solid), b.name))
        count += len(b.solid)
    for (what, n), points in spots.items():
        if what == 'chapel':
            c = Building('', points[0], math.radians(n))
            lines += [(c.world(*at), half, c.yaw + turn) for at, half, turn, up in landmarks.chapel()[1]]
        if what == 'wall':
            lines += [([(p + q) / 2 for p, q in zip(a, b)], (math.dist(a, b) / 2, 1, .3), math.atan2(-(b[2] - a[2]), b[0] - a[0])) for a, b in zip(points, points[1:]) if a != b]
    print('%5d in all' % count)
    hang(add, mesh, None)
    torches(add, mesh, spots)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'castle_walls.txt'), 'w', newline='\n') as f:
        for at, half, yaw in lines:
            f.write('%.2f %.2f %.2f %.2f %.4f %.1f\n' % (at[0], at[2], half[0], half[2], yaw, min(2 * half[1], 12.0)))
