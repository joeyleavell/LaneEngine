"""The players' bodies and clothes: assets/golfers/<name>.glb, a figure each, on the skeleton of
tools/assetc/make_character.py (a T-pose facing +z, meters). No clips: tools/golfer_moves.py has those.

    python samples/games/discgolf/tools/golfer_bodies.py [names, or none for all]

What has folds and joins (head, hair, shirt, shorts) is a field of round shapes, meshed with surface
nets; limbs, hands, shoes, hats and the bag are tubes and turned lines. LOOKS is who they are: importing
this file only reads that, it makes nothing.
"""
import math, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(GAME))), 'tools', 'assetc'))
import make_character as mc
from make_character import add, sub, mul, dot, unit, length

# ---------------------------------------------------------------- who they are

FAIR, LIGHT, TAN, OLIVE, BROWN, DARK = (.68, .42, .31), (.60, .35, .24), (.47, .25, .15), (.38, .21, .12), (.21, .10, .055), (.095, .046, .028)
BLACK, UMBER, CHESTNUT, GINGER, BLOND, GREY, WHITE = ((.012, .010, .009), (.045, .024, .013), (.10, .040, .016), (.36, .11, .025),
                                                     (.48, .31, .11), (.27, .26, .25), (.60, .59, .56))
CREAM, NAVY, KHAKI, STONE, INK, SAND = (.72, .69, .60), (.020, .035, .085), (.30, .23, .13), (.33, .32, .29), (.022, .024, .028), (.45, .36, .23)


def look(name, scale, skin, hair, style, shirt, trim, lower, legs, hat=None, hat_kind='', **more):
    """wide, deep: the trunk's build; belly, bust: what it has more; beard: '', 'full', 'short', 'goatee';
    mark: 'stripe', 'yoke', 'cuffs'; legs: 'shorts', 'trousers', 'skirt'; bag: 'back', 'side'."""
    d = dict(name=name, scale=scale, skin=skin, hair=hair, style=style, shirt=shirt, trim=trim, lower=lower, legs=legs, hat=hat or trim,
             hat_kind=hat_kind, wide=1.0, deep=1.0, belly=0.0, bust=0.0, beard='', mark='cuffs', bag='back', socks=(.74, .74, .72),
             shoes=(.55, .55, .54), soles=(.70, .70, .67), pack=INK, sleeve=.33, eyes=(.05, .026, .014), jaw=1.0, limbs=1.0, discs=((.90, .30, .03), (.03, .42, .80)))
    d.update(more)
    names = [('Skin', skin, .55), ('Lips', tuple(a * b for a, b in zip(skin, d.get('lips', (.72, .50, .50)))), .5), ('Eye white', (.78, .77, .74), .25),
             ('Iris', d['eyes'], .15), ('Hair', hair, .75), ('Shirt', shirt, .85), ('Trim', trim, .8), ('Lower', lower, .9), ('Socks', d['socks'], .9),
             ('Shoes', d['shoes'], .6), ('Soles', d['soles'], .7), ('Hat', d['hat'], .85), ('Bag', d['pack'], .8), ('Disc one', d['discs'][0], .35), ('Disc two', d['discs'][1], .35)]
    d['materials'] = [n for n in names if (n[0] != 'Hat' or hat_kind) and (n[0] != 'Socks' or legs != 'trousers')]
    return d


LOOKS = [
    look('Golfer 1', 1.00, LIGHT, UMBER, 'short', (.66, .05, .03), CREAM, STONE, 'shorts', (.66, .05, .03), 'cap', beard='short', mark='stripe', shoes=(.10, .10, .11)),
    look('Golfer 2', 0.95, BROWN, BLACK, 'ponytail', (.03, .17, .66), (.70, .72, .74), CREAM, 'skirt', (.70, .72, .74), 'visor', wide=.90, deep=.92, bust=1.0, jaw=.90, limbs=.90,
         sleeve=.28, mark='cuffs', lips=(.95, .42, .45), pack=(.05, .10, .28)),
    look('Golfer 3', 1.05, DARK, BLACK, 'buzz', (.85, .43, .02), INK, INK, 'shorts', wide=1.06, deep=1.02, beard='goatee', mark='yoke', shoes=(.62, .60, .55), socks=INK, limbs=1.08),
    look('Golfer 4', 0.94, FAIR, GINGER, 'bun', (.04, .33, .09), CREAM, NAVY, 'shorts', CREAM, 'bucket', wide=.90, deep=.92, bust=1.0, jaw=.90, limbs=.90, sleeve=.28, mark='stripe',
         eyes=(.018, .055, .03), lips=(.92, .45, .42), shoes=(.62, .16, .12), pack=(.30, .20, .10)),
    look('Golfer 5', 1.02, TAN, BLACK, 'long', (.28, .08, .53), (.85, .62, .10), KHAKI, 'trousers', wide=.96, beard='full', mark='cuffs', shoes=(.20, .12, .07), bag='side', pack=(.25, .16, .08)),
    look('Golfer 6', 0.97, LIGHT, WHITE, 'rim', (.82, .20, .02), CREAM, (.10, .13, .17), 'trousers', CREAM, 'cap', wide=1.08, deep=1.14, belly=1.0, mark='stripe', eyes=(.025, .06, .10)),
    look('Golfer 7', 0.96, OLIVE, BLACK, 'curly', (.06, .46, .50), (.92, .30, .36), INK, 'shorts', wide=.92, deep=.96, bust=1.1, jaw=.92, limbs=.96, mark='yoke', lips=(.92, .42, .42),
         shoes=(.80, .24, .30), pack=(.42, .10, .14)),
    look('Golfer 8', 1.03, FAIR, BLOND, 'short', (.72, .72, .69), NAVY, NAVY, 'shorts', NAVY, 'cap', wide=1.0, mark='stripe', eyes=(.025, .065, .12), shoes=(.68, .68, .66)),
    look('Moss', 1.00, LIGHT, GREY, 'short', (.13, .17, .055), (.24, .17, .09), (.13, .085, .045), 'trousers', (.22, .19, .10), 'bucket', wide=1.09, deep=1.12, belly=.7, beard='full',
         mark='yoke', shoes=(.11, .065, .035), soles=(.20, .16, .11), bag='side', pack=(.20, .13, .06), sleeve=.62, limbs=1.06, eyes=(.05, .09, .05)),
    look('Juniper', 0.98, TAN, (.55, .06, .20), 'ponytail', (.95, .10, .32), (.95, .78, .05), (.02, .48, .52), 'shorts', (.95, .78, .05), 'visor', wide=.93, deep=.94, bust=.9, jaw=.92,
         limbs=1.0, sleeve=.24, mark='stripe', lips=(.95, .40, .42), socks=(.95, .78, .05), shoes=(.95, .30, .03), pack=(.02, .30, .34)),
    look('Reed', 1.07, FAIR, CHESTNUT, 'long', (.62, .58, .44), (.10, .32, .34), (.17, .24, .27), 'trousers', (.10, .32, .34), 'headband', wide=.93, deep=.90, limbs=.92, mark='cuffs', sleeve=.38,
         loose=1.0, beard='goatee', shoes=(.33, .25, .16), soles=(.45, .38, .28), pack=(.10, .22, .22)),
    look('Flint', 0.92, LIGHT, GREY, 'short', (.17, .18, .19), (.42, .42, .42), (.055, .058, .065), 'trousers', (.075, .078, .085), 'cap', wide=1.16, deep=1.18, belly=.8, beard='full', mark='cuffs',
         limbs=1.14, jaw=1.06, shoes=(.05, .05, .055), soles=(.16, .16, .16), bag='side', pack=(.07, .07, .08), low=.010, eyes=(.045, .06, .07)),
]

# ---------------------------------------------------------------- fields


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def table(rows, y):
    """Rows of (y, values...), y going up: the values at y, smoothly."""
    if y <= rows[0][0]:
        return rows[0][1:]
    for a, b in zip(rows, rows[1:]):
        if y <= b[0]:
            t = smooth(a[0], b[0], y) * .5 + .5 * (y - a[0]) / (b[0] - a[0])
            return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))
    return rows[-1][1:]


def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * .25


def smax(a, b, k): return -smin(-a, -b, k)


def ball(c, r):
    """An ellipsoid."""
    cx, cy, cz = c
    a, b, d = r
    low = min(r)

    def f(x, y, z):
        u, v, w = (x - cx) / a, (y - cy) / b, (z - cz) / d
        l = math.sqrt(u * u + v * v + w * w)
        return (l - 1.0) * low if l < 1.0 else (l - 1.0) * low + (l - 1.0) * .15 * low
    return f


def rod(a, b, ra, rb):
    ax, ay, az = a
    ux, uy, uz = b[0] - ax, b[1] - ay, b[2] - az
    ll = ux * ux + uy * uy + uz * uz

    def f(x, y, z):
        px, py, pz = x - ax, y - ay, z - az
        t = min(max((px * ux + py * uy + pz * uz) / ll, 0.0), 1.0)
        px, py, pz = px - ux * t, py - uy * t, pz - uz * t
        return math.sqrt(px * px + py * py + pz * pz) - (ra + (rb - ra) * t)
    return f


def both(shape):
    """On the left and on the right."""
    return lambda x, y, z: shape(abs(x), y, z)


def union(k, *shapes):
    def f(x, y, z):
        d = shapes[0](x, y, z)
        for s in shapes[1:]:
            e = s(x, y, z)
            d = min(d, e) if abs(d - e) >= k else smin(d, e, k)
        return d
    return f


def slope(f, p):
    h = .0015
    x, y, z = p
    g = (f(x + h, y, z) - f(x - h, y, z), f(x, y + h, z) - f(x, y - h, z), f(x, y, z + h) - f(x, y, z - h))
    l = math.sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2]) or 1e-9
    return (g[0] / l, g[1] / l, g[2] / l), l / (2 * h)


def onto(f, p, off=0.0, times=4, fixed=()):
    """p on the field's surface, or `off` from it; along the axes `fixed` it does not move."""
    for _ in range(times):
        n, l = slope(f, p)
        if fixed:
            n = tuple(0.0 if m in fixed else c for m, c in enumerate(n))
            side = length(n)
            if side < .15:
                break
            n, l = mul(n, 1 / side), l * side
        d = max(min((f(*p) - off) / l, .03), -.03)
        p = (p[0] - n[0] * d, p[1] - n[1] * d, p[2] - n[2] * d)
    return p


def snap(v, cell):
    """Between two planes of the grid: a cut there comes out straight."""
    return (math.floor(v / cell) + .5) * cell


def net(body, lo, hi, cell, cuts=(), lines=()):
    """Surface nets: positions, normals and quads. The grid lies on whole multiples of the cell. `cuts` are
    (axis, sign, value): what lies past it is cut off (axis 0 on both sides), and `lines` are (axis, value, where)
    where an edge between two colors runs. Both at values from `snap`, and both come out straight."""
    def f(x, y, z):
        d = body(x, y, z)
        for e, s, v in cuts:
            d = max(d, ((abs(x), y, z)[e] - v) * s)
        return d
    held = [(e, v, None) for e, _, v in cuts] + list(lines)
    a = [math.floor(c / cell) - 1 for c in lo]
    n = [math.ceil(c / cell) + 2 - s for c, s in zip(hi, a)]
    nx, ny, nz = n
    grid = {}
    for i in range(nx):
        for k in range(nz):
            x, z, j = (a[0] + i) * cell, (a[2] + k) * cell, 0
            while j < ny:
                d = f(x, (a[1] + j) * cell, z)
                grid[i, j, k] = d
                skip = max(int(abs(d) * .55 / cell) - 1, 0)
                for q in range(1, min(skip, ny - j - 1) + 1):
                    grid[i, j + q, k] = d
                j += skip + 1
    edges = [((i, j, k), e) for e in range(3) for i in (0, 1) for j in (0, 1) for k in (0, 1) if (i, j, k)[e] == 0]
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    vertex, pos, nrm = {}, [], []
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                inside = sum(grid[i + p, j + q, k + r] < 0 for p, q, r in corner)
                if inside in (0, 8):
                    continue
                t, count = [0.0, 0.0, 0.0], 0
                for c, e in edges:
                    o = [c[0], c[1], c[2]]
                    o[e] = 1
                    d0, d1 = grid[i + c[0], j + c[1], k + c[2]], grid[i + o[0], j + o[1], k + o[2]]
                    if (d0 < 0) != (d1 < 0):
                        for m in range(3):
                            t[m] += c[m] + (d0 / (d0 - d1) if m == e else 0.0)
                        count += 1
                p = tuple((a[m] + (i, j, k)[m] + t[m] / count) * cell for m in range(3))
                n, fixed = None, {}
                for e, v, where in held:
                    s = -1.0 if e == 0 and p[0] < 0 else 1.0
                    if abs((a[e] + (i, j, k)[e] + .5) * cell - v * s) < cell * .4 and (where is None or where(p)):
                        fixed[e] = v * s
                        if where is None:
                            n = tuple((s if q[1] > 0 else -s) if m == e else 0.0 for q in cuts if q[0] == e and q[2] == v for m in range(3))[:3]
                skin = (min(d_ for d_ in (body(*((a[m] + (i, j, k)[m] + c[m]) * cell for m in range(3))) for c in corner)) < 0 <
                        max(d_ for d_ in (body(*((a[m] + (i, j, k)[m] + c[m]) * cell for m in range(3))) for c in corner))) if fixed else True
                if fixed:
                    p = tuple(fixed.get(m, p[m]) for m in range(3))
                if skin:
                    p = onto(body, p, 0.0, 4 if fixed else 3, fixed)
                    n = slope(body, p)[0]
                vertex[i, j, k] = len(pos)
                pos.append(p)
                nrm.append(n)
    quads = []
    for (i, j, k), d in grid.items():
        for e in range(3):
            o = [i, j, k]
            o[e] += 1
            far = grid.get(tuple(o))
            if far is None or (d < 0) == (far < 0):
                continue
            u, v = (e + 1) % 3, (e + 2) % 3
            q = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = [i, j, k]
                c[u] += du
                c[v] += dv
                q.append(vertex.get(tuple(c)))
            if None not in q:
                quads.append(q if d < 0 else q[::-1])
    return pos, nrm, quads


# ---------------------------------------------------------------- tubes, turned lines, plates


def solid(pos, faces, sharp=48):
    """Normals for a closed body of polygons, its corners over `sharp` degrees kept; turned outside out if need be."""
    way, vol = [], 0.0
    for f in faces:
        n = (0.0, 0.0, 0.0)
        for i in range(1, len(f) - 1):
            a, b, c = pos[f[0]], pos[f[i]], pos[f[i + 1]]
            u = mc_cross(sub(b, a), sub(c, a))
            n = add(n, u)
            vol += dot(a, u)
        way.append(n)
    if vol < 0:
        faces, way = [f[::-1] for f in faces], [mul(n, -1.0) for n in way]
    of = {}
    for i, f in enumerate(faces):
        for v in f:
            of.setdefault(v, []).append(i)
    ways, least, known = [unit(n) for n in way], math.cos(math.radians(sharp)), {}
    out, nrm, quads = [], [], []
    for i, f in enumerate(faces):
        q = []
        for v in f:
            n = (0.0, 0.0, 0.0)
            for j in of[v]:
                if dot(ways[i], ways[j]) > least:
                    n = add(n, way[j])
            n = unit(n)
            key = (v, round(n[0], 2), round(n[1], 2), round(n[2], 2))
            if key not in known:
                known[key] = len(out)
                out.append(pos[v])
                nrm.append(n)
            q.append(known[key])
        quads.append(q)
    return out, nrm, quads


def mc_cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def rings(rows, sharp=48, closed=False):
    """A skin over rows of as many points each, the first and the last closed with a lid."""
    n, pos, faces = len(rows[0]), [p for r in rows for p in r], []
    m = len(rows)
    for i in range(m if closed else m - 1):
        for k in range(n):
            a, b = i * n, (i + 1) % m * n
            faces.append([a + k, a + (k + 1) % n, b + (k + 1) % n, b + k])
    if not closed:
        for r, flip in ((0, True), (m - 1, False)):
            mid = len(pos)
            pos.append(tuple(sum(p[j] for p in rows[r]) / n for j in range(3)))
            for k in range(n):
                q = [mid, r * n + k, r * n + (k + 1) % n]
                faces.append(q[::-1] if flip else q)
    return solid(pos, faces, sharp)


def tube(line, n=10, side=(0, 0, 1), round_ends=(True, True), sharp=48):
    """Along points of (place, radius across `side`'s other axis, radius along `side`)."""
    rows = []
    m = len(line)
    for i, (p, ru, rv) in enumerate(line):
        d = unit(sub(line[min(i + 1, m - 1)][0], line[max(i - 1, 0)][0]))
        u = unit(mc_cross(d, side))
        v = mc_cross(u, d)

        def ring(at, k): return [tuple(at[j] + (u[j] * math.cos(t) * ru + v[j] * math.sin(t) * rv) * k for j in range(3)) for t in (q / n * math.tau for q in range(n))]
        r = min(ru, rv)
        if i == 0 and round_ends[0]:
            rows += [ring(sub(p, mul(d, r * .92)), .38), ring(sub(p, mul(d, r * .62)), .78)]
        rows.append(ring(p, 1.0))
        if i == m - 1 and round_ends[1]:
            rows += [ring(add(p, mul(d, r * .62)), .78), ring(add(p, mul(d, r * .92)), .38)]
    return rings(rows, sharp)


def turned(line, at, wide, deep, n=20, sharp=40, tilt=0.0):
    """A closed line of (radius, height) spun about y through `at`, an ellipse from above; tilt lowers its front."""
    rows = [[(at[0] + r * wide * math.sin(t), at[1] + y - r * deep * math.cos(t) * tilt, at[2] + r * deep * math.cos(t)) for t in (k / n * math.tau for k in range(n))]
            for r, y in line]
    return rings(rows, sharp)


def loop(line, at, wide, deep, n=20, sharp=40, tilt=0.0):
    """The same for a line that closes on itself: a band."""
    rows = [[(at[0] + r * wide * math.sin(t), at[1] + y - r * deep * math.cos(t) * tilt, at[2] + r * deep * math.cos(t)) for t in (k / n * math.tau for k in range(n))]
            for r, y in line]
    return rings(rows, sharp, True)


def slab(mid, half, soft=.35, n=12):
    """A box with round edges, stood on y."""
    def ring(y, k): return [(mid[0] + half[0] * k * pw(math.cos(t), soft), y, mid[2] + half[2] * k * pw(math.sin(t), soft)) for t in (q / n * math.tau for q in range(n))]
    def pw(c, e): return math.copysign(abs(c) ** e, c)
    y0, y1, r = mid[1] - half[1], mid[1] + half[1], min(half) * .5
    return rings([ring(y0, .72), ring(y0 + r * .35, .93), ring(y0 + r, 1.0), ring(y1 - r, 1.0), ring(y1 - r * .35, .93), ring(y1, .72)], 50)


# ---------------------------------------------------------------- weights

J = {n: i for i, n in enumerate(mc.NAMES)}


def spine(y):
    """How the trunk's joints share a height."""
    w, left = [], 1.0
    for n, at in (('Head', 1.565), ('Neck', 1.485), ('Spine2', 1.30), ('Spine1', 1.19), ('Spine', 1.07)):
        k = left * smooth(at - .045, at + .045, y)
        w.append((n, k))
        left -= k
    return w + [('Hips', left)]


def on_trunk(p):
    """A shirt's: the trunk, and an arm from the shoulder on."""
    x, y, z = p
    side, u = ('Left', x) if x > 0 else ('Right', -x)
    # (from the armpit out: under it is trunk, over it sleeve)
    arm = smooth(.095, .240, u + (y - 1.42) * .45) * smooth(1.30, 1.385, y)
    fore = smooth(.43, .50, u)
    collar = smooth(.03, .10, u) * smooth(1.34, 1.42, y) * .6 * (1 - arm)
    rest = 1 - arm - collar
    w = [(n, k * rest) for n, k in spine(min(y, 1.45))]
    # (the hem goes with the thighs as what is under it does)
    hem, left = smooth(.965, .855, y + max(-z, 0.0) * .35) * rest, smooth(-.05, .05, x)
    w = [(n, k - hem if n == 'Hips' else k) for n, k in w]
    return w + [('LeftUpLeg', hem * left), ('RightUpLeg', hem * (1 - left)), (side + 'Shoulder', collar), (side + 'Arm', arm * (1 - fore)), (side + 'ForeArm', arm * fore)]


def on_leg(p):
    x, y, z = p
    left = smooth(-.022, .022, x)
    thigh = smooth(.965, .855, y + max(-z, 0.0) * .35)
    shin = smooth(.565, .455, y)
    foot = smooth(.13, .07, y)
    out = [('Hips', 1 - thigh)]
    for side, k in (('Left', left), ('Right', 1 - left)):
        out += [(side + 'UpLeg', thigh * k * (1 - shin)), (side + 'Leg', thigh * k * shin * (1 - foot)), (side + 'Foot', thigh * k * shin * foot)]
    return out


def on_skirt(p):
    x, y, z = p
    k = smooth(.97, .80, y) * .85
    left = smooth(-.13, .13, x)
    return [('Hips', 1 - k), ('LeftUpLeg', k * left), ('RightUpLeg', k * (1 - left))]


def on_arm(p):
    side, u = ('Left', p[0]) if p[0] > 0 else ('Right', -p[0])
    fore, hand = smooth(.415, .505, u), smooth(.685, .735, u)
    return [(side + 'Arm', 1 - fore), (side + 'ForeArm', fore * (1 - hand)), (side + 'Hand', fore * hand)]


def on_shoe(p):
    side = 'Left' if p[0] > 0 else 'Right'
    toe = smooth(.095, .145, p[2])
    return [(side + 'Foot', 1 - toe), (side + 'ToeBase', toe)]


def on(name): return lambda p: [(name, 1.0)]


# ---------------------------------------------------------------- a figure


class Figure:
    def __init__(self, look):
        self.look, self.parts = look, {}

    def put(self, material, shape, weigh):
        """A shape of (positions, normals, polygons); `material` a name, or what says it for a polygon's middle."""
        pos, nrm, faces = shape
        w, at = {}, {}
        for f in faces:
            m = material if isinstance(material, str) else material(tuple(sum(pos[i][j] for i in f) / len(f) for j in range(3)))
            part = self.parts.setdefault(m, dict(pos=[], nrm=[], w=[], idx=[]))
            ids = []
            for i in f:
                if (m, i) not in at:
                    if i not in w:
                        w[i] = weigh(pos[i])
                    at[m, i] = len(part['pos'])
                    part['pos'].append(pos[i])
                    part['nrm'].append(nrm[i])
                    part['w'].append(w[i])
                ids.append(at[m, i])
            for k in range(1, len(ids) - 1):
                part['idx'] += [ids[0], ids[k], ids[k + 1]]

    def mirrored(self, material, shape, weigh):
        self.put(material, shape, weigh)
        pos, nrm, faces = shape
        self.put(material, ([(-x, y, z) for x, y, z in pos], [(-x, y, z) for x, y, z in nrm], [f[::-1] for f in faces]), weigh)


def head(g):
    d, j = g.look, g.look['jaw']
    woman = d['bust'] > 0
    brow_r, chin, nose = (.0075, 1.583, .103) if woman else (.0105, 1.578, .107)
    skull = ball((0, 1.700, -.010), (.078, .090, .097))
    face = union(.028, skull, ball((0, 1.638, .020), (.064 * j, .080, .076)),
                 both(rod((.016 * j, chin, .070 if not woman else .067), (.052 * j, 1.612, .008), .021 * j, .020 * j)),
                 both(ball((.040, 1.650, .064), (.021, .017, .021))))
    face = union(.014, face, both(rod((.008, 1.6935, .0865), (.046, 1.692, .070), brow_r, brow_r - .001)))
    face = union(.010, face, rod((0, 1.684, .089), (0, 1.652 if not woman else 1.655, nose), .0075, .0120 * (.35 + .65 * j)), both(ball((.0105 * j, 1.648, .095), (.0085 * j, .0075, .0090))),
                 both(ball((.082, 1.664, -.004), (.0085, .027, .017))))
    sockets = both(ball((.0315, 1.6745, .104), (.0180, .0118, .022)))
    f = lambda x, y, z: smax(face(x, y, z), -sockets(x, y, z), .010)
    g.put('Skin', net(f, (-.095, 1.548, -.112), (.095, 1.795, .125), .0137), on('Head'))
    g.put('Skin', tube([((0, 1.42, -.012), .060, .056), ((0, 1.49, -.008), .058 * (.2 + .8 * j), .056), ((0, 1.56, .0), .056 * (.2 + .8 * j), .056), ((0, 1.60, .004), .050, .054)], 14, round_ends=(False, False)), lambda p: spine(p[1]))

    def surf(x, y):
        z = .14
        while f(x, y, z) > 0 and z > 0:
            z -= .001
        return z
    big = 1.24 if woman else 1.14
    for s in (1, -1):
        x, y = .0315 * s, 1.6745
        z = surf(x, y) - .0062
        g.put('Eye white', globe((x, y, z), (.0135 * big, .0088 * big, .0098)), on('Head'))
        g.put('Iris', globe((x - .0008 * s, y, z + .0050), (.0060 * big, .0066 * big, .0060)), on('Head'))
        # the lid's edge, and the brow
        lid = [((x + a * s, y + .0088 * big - .28 * abs(a) ** 1.0 * .55 + .0006, surf(x + a * s, y + .0085) + .0014), .0017 if not woman else .0024, .0022) for a in (-.0150, -.006, .004, .0165)]
        g.put('Iris', tube(lid, 5, (0, 0, 1), (False, False)), on('Head'))
        r = .0030 if woman else .0044
        brow = [((s * a, 1.6985 + b, surf(s * a, 1.6985 + b) + .0008), r * k, .0032) for a, b, k in ((.012, -.0015, 1.0), (.024, .0025, 1.05), (.036, .0025, .9), (.047, -.003, .6))]
        g.put('Hair', tube(brow, 6, (0, 0, 1), (False, False)), on('Head'))
    for y, r, bow in ((1.6152, .0036 * (1.25 if woman else 1), .0012), (1.6083, .0046 * (1.2 if woman else 1), -.0016)):
        w = .0215 * (.93 if woman else 1.0)
        lip = [((a * w, y + bow * (1 - abs(a)) * 1.5 + .0012 * abs(a), surf(a * w, y) - .0004), r * (1 - .55 * abs(a)), .0040) for a in (-1, -.5, 0, .5, 1)]
        g.put('Lips', tube(lip, 6, (0, 0, 1), (False, False)), on('Head'))
    hair(g, f)
    hat(g)


def globe(at, r, n=8, m=5):
    return rings([[tuple(at[j] + (math.cos(t) * math.sin(a), math.sin(t) * math.sin(a), math.cos(a))[j] * r[j] for j in range(3)) for t in (q / n * math.tau for q in range(n))]
                  for a in (math.pi * (k + .35) / (m - .3) for k in range(m))], 80)


EDGE = [(-.11, 1.600), (-.03, 1.606), (.004, 1.640), (.026, 1.690), (.060, 1.728), (.095, 1.742)]   # the hairline: height by depth


def hair(g, face):
    d, s = g.look, g.look['style']
    under = d['hat_kind'] in ('cap', 'bucket')
    more = {'short': .010, 'buzz': .0045, 'ponytail': .009, 'bun': .010, 'long': .012, 'curly': .034, 'rim': .008}[s]
    if under:
        more = min(more, .006)
    crown = ball((0, 1.700, -.010), (.078 + more * .9, .090 + more, .097 + more))
    parts = [crown]
    if s == 'curly':
        parts = [ball((0, 1.715, -.020), (.112, .100, .112))]
    line = lambda x, y, z: (table(EDGE, z)[0] - (.004 if s == 'buzz' else 0.0) - y) * .8

    def cut(x, y, z):
        c = parts[0](x, y, z)
        if s == 'curly':
            c += .0050 * (math.sin(x * 105) * math.sin(y * 105 + 1) * math.sin(z * 105 + 2))
        if s == 'rim':
            c = smax(c, y - 1.712, .008)
        return smax(c, line(x, y, z), .010)
    tails = []
    if s in ('ponytail', 'bun'):
        tails = [ball((0, 1.722, -.118), (.020, .020, .020))]
        if s == 'bun':
            tails = [ball((0, 1.655 if under else 1.735, -.122), (.036, .034, .033))]
        else:
            tails += [rod((0, 1.725, -.130), (0, 1.650, -.165), .024, .030), rod((0, 1.650, -.165), (0, 1.540, -.158), .030, .012)]
    if s == 'long':
        tails = [both(rod((.058, 1.665, -.040), (.066, 1.500, -.045), .030, .020)), both(rod((.028, 1.660, -.075), (.034, 1.475, -.085), .036, .018))]
    f = union(.018, cut, *tails) if tails else cut
    cell = .0200 if s == 'curly' else .0180
    g.put('Hair', net(f, (-.125, 1.44 if s in ('long', 'ponytail') else 1.585, -.20), (.125, 1.83, .125), cell, [(1, 1, snap(1.75, cell))] if under else ()), on('Head'))
    if d['beard']:
        full = d['beard'] == 'full'
        off = {'full': .011, 'short': .0045, 'goatee': .008}[d['beard']]

        def beard(x, y, z):
            u = abs(x)
            top = 1.603 if u < .021 else 1.603 + (u - .021) * 1.5
            c = max(face(x, y, z) - off - (.006 * smooth(1.60, 1.565, y) if full else 0.0), (y - top) * .8)
            if d['beard'] == 'goatee':
                c = max(c, u - .023)
            return max(c, .012 - z, y - 1.668)
        g.put('Hair', net(beard, (-.095, 1.53, .0), (.095, 1.672, .14), .0150), on('Head'))
        lip = [((a * .026, 1.6235 - .006 * abs(a) ** 2, 0), .0045 * (1 - .4 * abs(a)), .0055) for a in (-1, -.5, 0, .5, 1)]

        def z_of(x, y):
            z = .14
            while face(x, y, z) > 0:
                z -= .001
            return z
        g.put('Hair', tube([((p[0], p[1], z_of(p[0], p[1]) + .001), r, q) for p, r, q in lip], 6), on('Head'))


def brim(y0, wide, deep, z0, long, droop, turn=62):
    """A cap's peak: a curved plate, thin."""
    top, low, n, m = [], [], 12, 3
    for i in range(m + 1):
        for k in range(n + 1):
            u = 2 * k / n - 1
            a = math.radians(turn) * u
            out = long * max(1 - abs(u) ** 2.6, 0.0) ** .55 * i / m
            x, z = wide * math.sin(a) * (1 + .04 * i / m), z0 + deep * math.cos(a) + out
            y = y0 - .020 * u * u * (i / m) ** .6 - droop * (i / m) * (1 - .3 * u * u)
            top.append((x, y + .0024, z))
            low.append((x, y - .0024, z))
    r, h = n + 1, len(top)
    faces = []
    for i in range(m):
        for k in range(n):
            a = i * r + k
            faces += [[a, a + 1, a + r + 1, a + r], [h + a, h + a + r, h + a + r + 1, h + a + 1]]
    rim = [k for k in range(r)] + [i * r + n for i in range(1, m + 1)] + [m * r + k for k in range(n - 1, -1, -1)] + [i * r for i in range(m - 1, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        faces.append([b, a, h + a, h + b])
    return solid(top + low, faces, 60)


def hat(g):
    d, kind = g.look, g.look['hat_kind']
    if not kind:
        return
    y0 = 1.712 - d.get('low', 0.0) + (.010 if kind == 'bucket' else .005)
    w, z = .078 + .014, .097 + .014
    at = (0, y0, -.010)
    if kind == 'cap':
        dome = [(math.cos(a) ** .82, .096 * math.sin(a)) for a in (math.radians(t) for t in (0, 16, 34, 52, 70, 86))]
        g.put('Hat', turned([(.97, -.004), *dome], at, w, z, 18, 50), on('Head'))
        g.put('Hat', brim(y0 + .002, w * .99, z * .985, -.010, .072, .016), on('Head'))
        g.put('Trim', loop([(1.004, 0.0), (1.012, .001), (1.008, .012), (1.0, .012)], at, w, z, 18), on('Head'))
        g.put('Trim', globe((0, y0 + .0965, -.010), (.007, .004, .007), 6, 3), on('Head'))
    elif kind == 'bucket':
        line = [(.96, -.002), (1.50, -.034), (1.51, -.029), (1.25, -.010), (1.03, .006), (.985, .040), (.90, .078), (.80, .090), (.45, .097), (.05, .099)]
        g.put('Hat', turned(line, at, w, z, 20, 42), on('Head'))
        g.put('Trim', loop([(1.028, .006), (1.040, .008), (1.022, .024), (1.005, .024)], at, w, z, 20), on('Head'))
    elif kind == 'visor':
        up = d['bust'] > 0
        w, z = w - .001, z - .001
        g.put('Hat', loop([(.955, -.003), (1.0, -.003), (1.005, .012), (.985, .030), (.945, .030)], at, w, z, 20), on('Head'))
        g.put('Hat', brim(y0, w * .99, z * .985, -.010, .072, .014), on('Head'))
    else:
        g.put('Hat', loop([(.95, .0), (1.0, .0), (1.004, .012), (.985, .026), (.94, .026)], (0, 1.708, -.010), w - .001, z - .001, 24), on('Head'))


def shirt_field(d, cell):
    """The shirt as a field, and where its sleeves end."""
    w, k, belly, loose = d['wide'], d['deep'], d['belly'], d.get('loose', 0.0)
    waist = .148 - (.012 if d['bust'] else 0.0) + .012 * loose
    #       height, half width, half depth, how far ahead
    rows = [(.88, max(.190 * w, .196 + .082 * (d['limbs'] - 1)) + .008 * loose, .142 * k + .010 * belly, .002 + .010 * belly), (.96, max(.180 * w, .180) + .006 * loose, .136 * k + .020 * belly, .004 + .020 * belly),
            (1.06, (waist + .010) * w + .012 * belly, .118 * k + .034 * belly + .006 * loose, .004 + .030 * belly), (1.15, waist * w + .012 * belly, .113 * k + .028 * belly, .004 + .022 * belly),
            (1.25, .158 * w, .116 * k + .010 * belly, .004 + .008 * belly), (1.34, .172 * w, .118 * k, .000), (1.41, .160 * w, .104 * k, -.006), (1.455, .112 * w, .080, -.010),
            (1.485, .082, .070, -.010), (1.53, .062, .058, -.008)]

    def trunk(x, y, z):
        a, b, ahead = table(rows, y)
        u, v = abs(x) / a, abs(z - ahead) / b
        return ((u ** 2.3 + v ** 2.3) ** (1 / 2.3) - 1) * min(a, b) * .9
    r = .058 * d['limbs'] + .010 + .008 * loose
    end = snap(d['sleeve'], cell)
    if d['sleeve'] > .45:
        sleeve = union(.03, rod((.14, 1.418, 0), (.44, 1.44, 0), min(r - .006, .061), r - .008), rod((.44, 1.44, 0), (.72, 1.44, 0), r - .008, .043))
    else:
        sleeve = rod((.14, 1.418, 0), (.44, 1.44, 0), min(r - .006, .061), r + .004 + .008 * loose)
    shapes = [trunk, both(sleeve)]
    if d['bust']:
        shapes.append(both(ball((.062, 1.290, .078), (.068, .066, .058 * d['bust']))))
    body = union(.05, *shapes)
    hem, neck = snap(.905 - .03 * loose, cell), snap(1.485, cell)
    return body, [(1, -1, hem), (1, 1, neck), (0, 1, end)], end


def clothes(g):
    d = g.look
    cell = .034 if d['sleeve'] > .45 else .033
    f, cuts, end = shirt_field(d, cell)
    mark, band, yoke = d['mark'], snap(1.225, cell), snap(1.355, cell)
    lines = {'yoke': [(1, yoke, lambda p: True)], 'stripe': [(1, band, lambda p: abs(p[0]) < .2), (1, band + 2 * cell, lambda p: abs(p[0]) < .2)],
             'cuffs': [(0, end - cell, lambda p: True)]}[mark]

    def of(p):
        x, y, z = p
        if mark == 'yoke' and y > yoke:
            return 'Trim'
        if mark == 'stripe' and abs(x) < .19 and band < y < band + 2 * cell:
            return 'Trim'
        if mark == 'cuffs' and end - cell < abs(x):
            return 'Trim'
        return 'Shirt'
    g.put(of, net(f, (-end - .01, .86, -.18), (end + .01, 1.52, .22), cell, cuts, lines), on_trunk)
    # a collar about the neck, lower in front
    r = [(1.0, -.012), (1.10, -.014), (1.20, .000), (1.13, .012), (1.02, .016)]
    g.put('Trim' if mark != 'stripe' else 'Shirt', loop(r, (0, 1.487, -.009), .060, .058, 18, 60, .16), lambda p: spine(min(p[1], 1.47)))
    lower(g)
    bag(g, f)


def lower(g):
    d, k = g.look, g.look['limbs']
    cell = .034
    w, deep, belly = d['wide'], d['deep'], d['belly']
    hips = [(.80, .150 * w, .112 * deep, -.006), (.90, .166 * w, .122 * deep, -.008), (.98, .158 * w, .116 * deep + .012 * belly, -.002 + .010 * belly), (1.06, .140 * w, .104 * deep + .02 * belly, .012 * belly)]

    def pelvis(x, y, z):
        a, b, ahead = table(hips, y)
        return max((math.hypot(x / a, (z - ahead) / b) - 1) * min(a, b) * .9, .855 - y)
    if d['legs'] == 'skirt':
        skirt = [(.60, .218, .190, .004), (.80, .180, .146, 0.0), (.88, .154, .112, -.002), (1.05, .130, .096, .0)]
        end = snap(.60, cell)

        def f(x, y, z):
            a, b, ahead = table(skirt, y)
            t = math.atan2(x, z)
            e = 1 + .028 * math.cos(t * 14) * smooth(.86, .62, y)
            return (math.hypot(x / a, (z - ahead) / b) - e) * min(a, b) * .85
        g.put('Lower', net(f, (-.24, .58, -.22), (.24, 1.02, .22), cell, [(1, -1, end), (1, 1, snap(.965, cell))]), on_skirt)
        top = .80
    else:
        long = d['legs'] == 'trousers'
        loose = d.get('loose', 0.0)
        a = .082 * k + .008
        if long:
            rows = [(.07, .061 + .010 * loose, .100, -.004), (.30, .064 * k + .007 * loose, .101, -.004), (.52, .069 * k + .006 * loose, .102, .008), (.70, .078 * k + .004, .098, .004), (.87, a, .092, -.002)]

            def leg(x, y, z):
                b, c, ahead = table(rows, y)
                return max(math.hypot(x - c, z - ahead) - b, y - .93)
        else:
            leg = rod((.090, .87, 0), (.112, .54, .008), a, .092 * k + .004)
        end = snap(.085 if long else .575, cell)
        body = lambda x, y, z: smin(pelvis(x, y, z), leg(abs(x), y, z), .045)
        # (two legs, not one: the gap between them stays open)
        gap = lambda x, y, z: smooth(.86, .80, y) * .030 - abs(x)
        f = lambda x, y, z: smax(body(x, y, z), gap(x, y, z), .012) if y < .86 else body(x, y, z)
        g.put('Lower', net(f, (-.24, end - .02, -.18), (.24, 1.02, .20), cell, [(1, -1, end), (1, 1, snap(.965, cell))]), on_leg)
        top = .64
    if d['legs'] != 'trousers':
        # bare legs, their calves behind
        rows = [(top, .072 if top > .7 else .064, .002), (.62, .066, .006), (.56, .058, .010), (.51, .053, .012), (.46, .050, .004), (.40, .054, -.008), (.34, .056, -.012), (.26, .049, -.012), (.18, .038, -.012), (.12, .034, -.012)]
        g.mirrored('Skin', tube([((.100 + (.004 if y > .55 else 0.0), y, z), r * k, r * k * 1.04) for y, r, z in rows], 12, round_ends=(False, False)), on_leg)
        up = .245 if d['legs'] == 'shorts' and d['socks'] != (.74, .74, .72) else .165
        socks = [(up + .004, .0415 if up < .2 else .0545, -.012), (up - .014, .0425 if up < .2 else .0540, -.012), (.12, .0395, -.012), (.07, .040, -.010)]
        g.mirrored('Socks', tube([((.100, y, z), r * k, r * k * 1.05) for y, r, z in socks], 12, round_ends=(False, False)), on_leg)
    shoes(g)


def shoes(g):
    # depth, half width, top, how far out its middle is
    rows = [(-.070, .012, .060, 0), (-.063, .025, .080, 0), (-.045, .033, .094, 0), (-.020, .036, .100, 0), (.012, .037, .098, .001), (.040, .038, .090, .002), (.070, .041, .077, .004),
            (.100, .0435, .064, .005), (.130, .042, .054, .004), (.155, .037, .047, .001), (.175, .027, .038, -.003), (.186, .012, .029, -.006)]
    n = 12

    def ring(z, w, top, out):
        pts = []
        for q in range(n):
            t = q / n * math.tau
            c, s = math.cos(t), math.sin(t)
            y = (.020 + (top - .020) * s ** .75) if s > 0 else .020 + .004 * s
            pts.append((.100 + out + w * math.copysign(abs(c) ** .75, c) * (1 - .22 * max(s, 0.0)), y, z))
        return pts
    g.mirrored('Shoes', rings([ring(*r) for r in rows], 60), on_shoe)
    # a sole wider than the shoe, up a little at the toe
    line = [(z, w + .0045, o) for z, w, _, o in rows]
    line[0], line[-1] = (-.076, .015, 0), (.193, .014, -.006)
    round_ = [(.100 + o + w, z) for z, w, o in line] + [(.100 + o - w, z) for z, w, o in line[::-1]]
    lift = lambda z: .010 * smooth(.13, .20, z)
    low, high = [(x, lift(z), z) for x, z in round_], [(x, .026 + lift(z) * .9, z) for x, z in round_]
    g.mirrored('Soles', rings([low, high], 40), on_shoe)
    # laces: a tongue of the trim's color
    g.mirrored('Trim', tube([((.101, .1000, .010), .017, .006), ((.102, .0935, .040), .018, .006), ((.104, .0790, .074), .017, .005)], 8, (0, 1, .4)), on_shoe)


def ribbon(f, line, wide=.017, thick=.007, n=20):
    """A strap over the shirt: `line` in rough, laid onto the field."""
    pts = []
    for i in range(n + 1):
        u = i / n * (len(line) - 1)
        k = min(int(u), len(line) - 2)
        t = u - k
        a, b, c, e = line[max(k - 1, 0)], line[k], line[k + 1], line[min(k + 2, len(line) - 1)]
        pts.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - e[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + e[j]) * t ** 3) for j in range(3)))
    pts = [onto(f, p, .003, 6) for p in pts]
    rows = []
    for i, p in enumerate(pts):
        along = unit(sub(pts[min(i + 1, n)], pts[max(i - 1, 0)]))
        up = slope(f, p)[0]
        side = unit(mc_cross(along, up))
        a, b = (onto(f, add(p, mul(side, s * wide)), .002, 3) for s in (-1, 1))
        rows.append([a, b, add(b, mul(up, thick)), add(p, mul(up, thick * 1.25)), add(a, mul(up, thick))])
    return rings(rows, 40)


def bag(g, f):
    d = g.look

    def disc(at, r):
        line = [(.0, -.009), (.97, -.009), (1.0, .002), (.80, .009), (.0, .0100)]
        rows = [[(at[0] + h, at[1] + q * r * math.cos(t), at[2] + q * r * math.sin(t)) for t in (k / 12 * math.tau for k in range(12))] for q, h in [(max(a, .02), b) for a, b in line]]
        return rings(rows, 40)
    if d['bag'] == 'back':
        back = onto(f, (0, 1.24, -.13), 0.0)[2]
        at = (0, 1.215, back - .078)
        g.put('Bag', slab(at, (.128, .165, .078), .42), on('Spine2'))
        g.put('Bag', slab((0, 1.155, back - .165), (.098, .085, .026), .42), on('Spine2'))
        g.put('Trim', slab((0, 1.238, back - .166), (.100, .010, .0275), .42), on('Spine2'))
        for i in range(5):
            g.put(('Disc one', 'Disc two', 'Trim')[i % 3], disc((-.076 + i * .038, 1.348 + .006 * (i * 5 % 3), back - .078), .084), on('Spine2'))
        for s in (1, -1):
            line = [(.070 * s, 1.385, back - .01), (.078 * s, 1.470, -.040), (.086 * s, 1.462, .050), (.094 * s, 1.390, .105), (.104 * s, 1.290, .125), (.130 * s, 1.190, .090), (.158 * s, 1.140, .010), (.120 * s, 1.115, back + .02)]
            g.put('Bag', ribbon(f, line), on_trunk)
    else:
        # at the left hip, a little behind, on a strap from the right shoulder
        at = (.155 * d['wide'] + .035, .935, -.125)
        g.put('Bag', slab(at, (.085, .105, .105), .42), on('Hips'))
        g.put('Trim', slab((at[0] + .072, .925, at[2]), (.020, .070, .072), .42), on('Hips'))
        for i in range(4):
            g.put(('Disc one', 'Disc two', 'Trim')[i % 3], disc((at[0] - .045 + i * .030, 1.008 + .005 * (i % 2), at[2]), .082), on('Hips'))
        w = d['wide']
        front = [(at[0] - .03, 1.02, -.045), (.150 * w, 1.075, .06), (.085, 1.165, .13), (.0, 1.275, .13), (-.060, 1.385, .10), (-.086, 1.470, .02), (-.080, 1.455, -.06),
                 (-.030, 1.340, -.12), (.060, 1.190, -.12), (.125 * w, 1.065, -.10)]
        g.put('Bag', ribbon(f, front, .019, .006, 30), on_trunk)


def arms(g):
    d, k = g.look, g.look['limbs']
    from_ = d['sleeve'] - .05
    rows = [(.24, .048, .048), (.32, .047, .047), (.40, .043, .043), (.46, .040, .041), (.52, .042, .044), (.58, .039, .041), (.64, .032, .035), (.69, .0255, .0305), (.712, .0245, .0305), (.728, .0190, .0290)]
    rows = [(x, a * (k if x < .66 else 1), b * (k if x < .66 else 1)) for x, a, b in rows if x > from_]
    if d['sleeve'] > .45:
        g.mirrored('Trim', loop_x(snap(d['sleeve'], .034) - .004, .0465, .022), on_arm)
    for side in (1, -1):
        g.put('Skin', tube([((x * side, 1.44, 0), a, b) for x, a, b in rows], 12, round_ends=(False, False)), on_arm)
        hand = on(('Left' if side > 0 else 'Right') + 'Hand')
        h = .5 + .5 * k
        palm = [((.705 * side, 1.44, 0), .0235, .0290), ((.735 * side, 1.4395, .002), .0205 * h, .0350 * h), ((.765 * side, 1.4385, .001), .0175 * h, .0400 * h), ((.787 * side, 1.4365, 0), .0140 * h, .0395 * h)]
        g.put('Skin', tube(palm, 12), on_arm)
        for i, z in enumerate((.0295, .0100, -.0095, -.0285)):          # from the index finger on
            far = (.94, 1.0, .95, .80)[i]
            r = (.0092, .0094, .0090, .0080)[i] * h
            if side > 0:
                line = [(.784, 1.4370, z), (.784 + .038 * far, 1.4310, z * 1.05), (.784 + .062 * far, 1.4160, z * 1.03), (.784 + .070 * far, 1.3970, z)]
            else:
                # under the disc's edge, their tips up inside it
                line = [(.780, 1.4330, z), (.804, 1.4155, z * .92), (.832, 1.4130, z * .86), (.838, 1.4270, z * .84)]
            g.put('Skin', tube([((x * side, y, z_), r * q, r * q) for (x, y, z_), q in zip(line, (1.0, 1.0, .95, .85))], 6, round_ends=(False, True)), hand)
        if side > 0:
            thumb = [((.725, 1.4350, .024), .0125), ((.758, 1.4270, .046), .0110), ((.790, 1.4180, .052), .0092)]
        else:
            thumb = [((.728, 1.4440, .024), .0125), ((.762, 1.4540, .032), .0110), ((.800, 1.4625, .024), .0100), ((.826, 1.4615, .016), .0086)]
        g.put('Skin', tube([((x * side, y, z), r * h, r * h) for (x, y, z), r in thumb], 7, round_ends=(False, True)), hand)


def loop_x(x, r, wide):
    """A cuff about a wrist."""
    rows = [[(x + h, 1.44 + r * q * math.cos(t), r * q * math.sin(t)) for t in (k / 14 * math.tau for k in range(14))] for q, h in ((.8, 0), (1.0, 0), (1.0, wide), (.8, wide))]
    return rings(rows, 40, True)


def figure(look):
    g = Figure(look)
    head(g)
    arms(g)
    clothes(g)
    order = [m[0] for m in look['materials']]
    assert set(order) == set(g.parts), (look['name'], set(order) ^ set(g.parts))
    return [dict(material=m, **g.parts[m]) for m in order]


# ---------------------------------------------------------------- the file


def four(w):
    """The four that count most, summing to 1."""
    sum_ = {}
    for n, k in w:
        if k > .004:
            sum_[J[n]] = sum_.get(J[n], 0.0) + k
    best = sorted(sum_.items(), key=lambda kv: -kv[1])[:4]
    total = sum(k for _, k in best)
    return [(j, k / total) for j, k in best]


def write_one(job):
    look, folder = job
    parts = figure(look)
    g = mc.Glb()
    prims, total, tris = [], 0, 0
    for i, p in enumerate(parts):
        b = [mc.bytes_of(four(w)) for w in p['w']]
        total, tris = total + len(b), tris + len(p['idx']) // 3
        prims.append({'attributes': {
            'POSITION': g.floats(p['pos'], 'VEC3', True), 'NORMAL': g.floats(p['nrm'], 'VEC3'), 'TEXCOORD_0': g.floats([(q[0] * 2, q[1] * 2) for q in p['pos']], 'VEC2'),
            'JOINTS_0': mc.u8x4(g, [x[0] for x in b], False), 'WEIGHTS_0': mc.u8x4(g, [x[1] for x in b], True)}, 'indices': g.indices(p['idx'], 5123), 'material': i})
    nodes = []
    for j, n in enumerate(mc.NAMES):
        kids = [k for k in range(len(mc.NAMES)) if mc.PARENT[k] == j]
        nodes.append({'name': n, 'translation': list(mc.REST[j][0]), 'rotation': list(mc.REST[j][1]), **({'children': kids} if kids else {})})
    nodes.append({'name': look['name'], 'mesh': 0, 'skin': 0})
    ibm = g.accessor(g.view(b''.join(struct.pack('<16f', *mc.columns(m)) for m in mc.bind_matrices())), 5126, len(mc.NAMES), 'MAT4')
    path = os.path.join(folder, look['name'] + '.glb')
    g.write(path, {'scene': 0, 'scenes': [{'nodes': [0, len(mc.NAMES)]}], 'nodes': nodes, 'meshes': [{'name': look['name'], 'primitives': prims}],
                   'skins': [{'joints': list(range(len(mc.NAMES))), 'inverseBindMatrices': ibm, 'skeleton': 0}],
                   'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1.0], 'roughnessFactor': r, 'metallicFactor': 0.0}} for n, c, r in look['materials']]})
    return look['name'], total, tris, os.path.getsize(path)


def write(folder, names=None):
    from multiprocessing import Pool
    os.makedirs(folder, exist_ok=True)
    jobs = [(l, folder) for l in LOOKS if not names or l['name'] in names]
    with Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
        for name, total, tris, size in pool.imap(write_one, jobs):
            print('%-10s %5d vertices, %5d triangles, %3d KB' % (name, total, tris, size // 1024))


if __name__ == '__main__':
    write(os.path.join(GAME, 'assets', 'golfers'), sys.argv[1:])
