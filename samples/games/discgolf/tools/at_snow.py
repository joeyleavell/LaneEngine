"""Whitefall: what stands on it besides the holes' own furniture, its materials and its light, for tools/make_scene.py.
A chairlift, log cabins with lit windows, a fisherman's hut on the ice, snow fences, slalom gates, sleds and a snowman;
snow_holes.txt says where. src/at_snow.lane moves the chairs and has the chimneys smoke."""
import math, os, random, re

import timber
from masonry import box, loft, sheet
from timber import Part, board, log

NAME = 'Whitefall'
LOW = 0.0            # the scene's Course.low, as in tools/course/site_snow.lane
MASONRY = False      # True: tools/masonry.py's materials are there too (walls, lighthouse, chapel, rope bridge)
# (`plastic` glows after dusk, src/sky_night.lane; `Lit window` always does, src/at_snow.lane)
MATERIALS = [('Snow cap', [0.80, 0.85, 0.91], 0.85, 0.0), ('Lift paint', [0.035, 0.105, 0.085], 0.45, 0.0), ('Cable', [0.028, 0.030, 0.034], 0.6, 0.0),
             ('Chair paint', [0.50, 0.045, 0.030], 0.40, 0.0), ('Chimney stone', [0.23, 0.22, 0.21], 0.9, 0.0), ('Lit window', [0.85, 0.55, 0.25], 0.4, 0.0),
             ('Gate red plastic', [0.72, 0.04, 0.03], 0.45, 0.0), ('Gate blue plastic', [0.03, 0.14, 0.62], 0.45, 0.0)]
FILES = {}           # materials with pictures: name: 'assets/timber/NAME.lmat', painted by paint()


def ice_lines(land):
    """What the signs' little maps show as ponds: here the ice (tools/course/site_snow.lane, snow_sheets and snow_stream)."""
    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'course', 'site_snow.lane'), encoding='utf-8').read()
    num = r'(-?[\d.]+)'
    rounds = [tuple(map(float, q)) for q in re.findall(r'at = f32x2\(%s, %s\), r = %s' % (num, num, num), text)]
    # (a sign leaves out what does not fit on it whole: so in short strips)
    out = []
    for x, z, r in rounds:
        for i in range(-int(r / 2), int(r / 2) + 1):
            h = i * 2.0
            wide = [math.sqrt(max(r * r - q * q, 0)) for q in (h - 1.1, h + 1.1)]
            n = max(round(2 * max(wide) / 7), 1)
            for k in range(n):
                s, t = k / n * 2 - 1, (k + 1) / n * 2 - 1
                out.append([(x + s * wide[0], z + h - 1.1), (x + t * wide[0], z + h - 1.1), (x + t * wide[1], z + h + 1.1), (x + s * wide[1], z + h + 1.1)])
    stream = [tuple(map(float, q)) for q in re.findall(r'f32x3\(%s, %s, %s\)' % (num, num, num), text.split('var snow_stream')[1].split(';')[0])]
    for (x, z, _), (u, v, _) in zip(stream, stream[1:]):
        l = math.hypot(u - x, v - z)
        a, b = -(v - z) / l * 3.1, (u - x) / l * 3.1
        out.append([(x + a, z + b), (u + a, v + b), (u - a, v - b), (x - a, z - b)])
    return out


timber.pond_lines = ice_lines     # (no water is on this land, which make_scene.py asks for)


def paint(where):
    """Writes the pictures and .lmat files of FILES into `where`, if they are not there or this file changed."""


def light(env):
    """A clear winter afternoon: a low gold sun in the southwest, and blue shadows under an open sky."""
    turn, up = math.radians(222.0), math.radians(15.0)
    env.update({
        'sun_toward': [math.sin(turn) * math.cos(up), math.sin(up), -math.cos(turn) * math.cos(up)],
        'sun_color': [1.0, 0.91, 0.76],
        'ev100': 12.9, 'air_mie': 1.2, 'air_distance': 1.5,
        'fog_density': 0.0006, 'fog_height': 20.0, 'fog_falloff': 0.02, 'fog_distance': 110.0, 'mist': False,
        'ground_color': [0.80, 0.83, 0.88],     # (snow all around)
        'wind_leaves': 0.0, 'butterflies': 0.0,
        'shadow_distance': 200.0,
    })


# ---------------------------------------------------------------------------
# Houses. x along the ridge, the door toward +z.

def drift_over(p, line, x0, x1, dice, thick=0.26, n=9):
    """Snow that lies on a roof whose edge from eave to eave is `line` of (z, y), its rims round."""
    m = len(line) - 1
    rows, uvs = [], []
    for i in range(n + 1):
        u = i / n
        x = x0 + (x1 - x0) * u
        end = min(1.0, 5.0 * min(u, 1 - u) + 0.45)
        row = []
        for j in range(m * 4 + 1):
            k, t = min(j // 4, m - 1), j / 4 - min(j // 4, m - 1)
            z, y = [a + (b - a) * t for a, b in zip(line[k], line[k + 1])]
            v = j / (m * 4)
            side = min(1.0, 6.0 * min(v, 1 - v) + 0.0)
            row.append((x, y + thick * side ** 0.5 * end * dice.uniform(0.88, 1.12), z))
        rows.append(row)
        uvs.append([(x, q[2]) for q in row])
    sheet(p, rows, uvs, lambda q: (0, 1, 0))
    for row, way in ((rows[0], -1), (rows[-1], 1)):
        for k in range(m):
            top = row[k * 4:k * 4 + 5]
            low = [(top[0][0], y, z) for z, y in (line[k + 1], line[k])]
            p.face(top + low, (way, 0, 0), [(q[2], q[1]) for q in top + low])


def cabin(long, deep, seed):
    """Of logs: its parts by material, and its solid boxes as (middle, half, tilt of its z)."""
    dice = random.Random(seed)
    wood, snow, stone, lit, dark = Part(), Part(), Part(), Part(), Part()
    hx, hz, r, high = long / 2, deep / 2, 0.125, 2.55
    rows = round((high + 0.3) / 0.235)
    for k in range(rows):
        y = -0.25 + k * 0.235
        for z in (-hz, hz):
            log(wood, (-hx - 0.32, y, z), (hx + 0.32, y, z), r + dice.uniform(-.008, .008), r + dice.uniform(-.008, .008), dice, 9)
        for x in (-hx, hx):
            log(wood, (x, y + 0.117, -hz - 0.32), (x, y + 0.117, hz + 0.32), r + dice.uniform(-.008, .008), r + dice.uniform(-.008, .008), dice, 9)
    box(stone, (-hx - 0.18, -1.4, -hz - 0.18), (hx + 0.18, -0.12, hz + 0.18), 1, dice)
    top, out, rise = high + 0.05, 0.62, hz * 0.80
    slope = rise / hz
    for x, way in ((-hx, -1), (hx, 1)):        # the gables, of upright boards
        z = -hz + 0.09
        while z < hz:
            y = top + (hz - abs(z)) * slope
            board(wood, (x + way * 0.02, top - 0.15, z), (x + way * 0.02, y, z), 0.175, 0.05, (way, 0, 0), dice)
            z += 0.18
    for e in (-1, 1):                          # the roof, and its beams under the eaves
        for k in range(7):
            u0 = k / 7 * (hz + out)
            u = u0 + (hz + out) / 14
            board(wood, (-hx - 0.75, top + rise - u * slope + 0.05, e * u), (hx + 0.75, top + rise - u * slope + 0.05, e * u), (hz + out) / 7 * math.hypot(1, slope) + 0.03, 0.05,
                  (0, 1, e * slope), dice)
        for x in (-hx - 0.7, hx + 0.7):
            board(wood, (x, top + rise + 0.02, 0), (x, top + rise - (hz + out) * slope + 0.02, e * (hz + out)), 0.16, 0.05, (1, 0, 0), dice)
    edge = hz + out + 0.05
    drift_over(snow, [(-edge, top + rise - edge * slope + 0.08), (0, top + rise + 0.10), (edge, top + rise - edge * slope + 0.08)], -hx - 0.82, hx + 0.82, dice)
    # Icicles along the eaves
    for e in (-1, 1):
        for _ in range(int(long * 1.6)):
            x, tall = dice.uniform(-hx - 0.7, hx + 0.7), dice.uniform(0.10, 0.42)
            y = top + rise - edge * slope + 0.07
            loft(snow, [[(x + c, h, e * edge + s) for c, s in ((w, 0), (0, w), (-w, 0), (0, -w))] for w, h in ((0.022, y), (0.003, y - tall))], 1, dice, (False, False))
    # The chimney
    cx, cz = hx * 0.45, -hz * 0.45
    peak = top + rise + 0.75
    box(stone, (cx - .34, top, cz - .30), (cx + .34, peak, cz + .30), 1, dice)
    box(stone, (cx - .41, peak - .14, cz - .37), (cx + .41, peak, cz + .37), 1, dice)
    loft(snow, [[(cx + a * w, h, cz + b * w * 0.9) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, h in ((.40, peak), (.38, peak + .10), (.26, peak + .15))], 1, dice, (False, True))

    def opening(place, w, y0, y1, pane):
        """A window, or the door: place(s, y, out) is on the outside of a wall."""
        def flat(p, s0, s1, a, b, o0, o1):
            loft(p, [[place(s, y, o) for s, o in ((s0, o0), (s1, o0), (s1, o1), (s0, o1))] for y in (a, b)], 1, dice)
        flat(pane, -w, w, y0, y1, 0.02, r + 0.03)
        up = lambda a, b: board(wood, place(a[0], a[1], r + .045), place(b[0], b[1], r + .045), 0.11, 0.06, tuple(q - p for p, q in zip(place(0, 0, 0), place(0, 0, 1))), dice)
        up((-w - .05, y0 - .06), (-w - .05, y1 + .06))
        up((w + .05, y0 - .06), (w + .05, y1 + .06))
        up((-w - .13, y1 + .05), (w + .13, y1 + .05))
        up((-w - .13, y0 - .05), (w + .13, y0 - .05))
        if pane is lit:
            flat(wood, -.018, .018, y0, y1, r, r + .05)
            flat(wood, -w, w, (y0 + y1) / 2 - .018, (y0 + y1) / 2 + .018, r, r + .05)
            flat(snow, -w - .14, w + .14, y0 - .005, y0 + .05, r + .035, r + .12)
    south = lambda at: lambda s, y, o: (at + s, y, hz + o)
    north = lambda at: lambda s, y, o: (at - s, y, -hz - o)
    for at in ((-hx * 0.55, hx * 0.62) if long < 9 else (-hx * 0.70, -hx * 0.36, hx * 0.36, hx * 0.72)):
        opening(south(at), 0.42, 0.95, 1.85, lit)
        opening(north(at), 0.42, 0.95, 1.85, lit)
    for way in (-1, 1):
        opening(lambda s, y, o, e=way: (e * (hx + o), y, -s * e), 0.42, 0.95, 1.85, lit)
        opening(lambda s, y, o, e=way: (e * (hx + o - .07), y, -s * e), 0.26, top + 0.35, top + 0.85, lit)
    opening(south(0.05), 0.46, -0.02, 2.0, dark)
    for k in range(5):
        board(wood, (0.05 - .37 + k * .185, 0.0, hz + r + .04), (0.05 - .37 + k * .185, 1.98, hz + r + .04), 0.18, 0.04, (0, 0, 1), dice)
    for k in range(3):       # steps
        board(wood, (-0.75, 0.0 - k * 0.12, hz + 0.32 + k * 0.26), (0.85, 0.0 - k * 0.12, hz + 0.32 + k * 0.26), 0.27, 0.07, (0, 1, 0), dice)
    # Firewood under the eaves
    for row in range(5):
        for k in range(9 - row % 2):
            x = -hx + 0.35 + row % 2 * 0.075 + k * 0.155
            if x < -hx * 0.55 - 0.75 or long >= 9:
                log(wood, (x, row * 0.135 + 0.02, -hz - 0.2), (x + dice.uniform(-.02, .02), row * 0.135 + 0.02, -hz - 0.62), 0.072, 0.066, dice, 7)
    tilt = math.atan(slope)
    half = math.hypot(edge, edge * slope) / 2
    solid = [((0, (high - 1.4) / 2, 0), (hx + 0.12, (high + 1.4) / 2, hz + 0.12), 0.0), ((0, top + rise * 0.3, 0), (hx + 0.05, rise * 0.3, hz * 0.62), 0.0),
             ((cx, (top + peak) / 2, cz), (0.38, (peak - top) / 2 + 0.05, 0.34), 0.0)]
    for e in (-1, 1):
        solid.append(((0, top + rise - edge * slope / 2 + 0.17, e * edge / 2), (hx + 0.8, 0.17, half), -e * tilt))
    return {'Timber': wood, 'Snow cap': snow, 'Chimney stone': stone, 'Lit window': lit, 'Cable': dark}, solid, (cx, peak + 0.1, cz)


def hut():
    """A fisherman's, on runners, with the hole he sits at."""
    dice = random.Random(5)
    wood, snow, lit, dark = Part(), Part(), Part(), Part()
    for e in (-1, 1):
        for x in range(9):
            q = -0.94 + x * 0.235
            for a, b, up in (((q, .18, e * 1.05), (q, 2.05 + e * .16, e * 1.05), (0, 0, e)), ((e * 1.05, .18, q), (e * 1.05, 2.05 + q * .15, q), (e, 0, 0))):
                board(wood, a, b, 0.23, 0.045, up, dice)
        board(wood, (e * 0.8, 0.09, -1.5), (e * 0.8, 0.09, 1.5), 0.10, 0.18, (0, 1, 0), dice)
    for k in range(6):
        z = -1.24 + k * 0.496
        board(wood, (-1.3, 2.10 + z * .15, z), (1.3, 2.10 + z * .15, z), 0.50, 0.05, (0, 1, -.15), dice)
    drift_over(snow, [(-1.5, 1.91), (0, 2.14), (1.5, 2.36)], -1.34, 1.34, dice, 0.20, 6)
    for x in (-1, 1):
        box(lit, (x * 1.07 - .015, 1.05, -.25), (x * 1.07 + .015, 1.5, .25), 1, dice)
        for z in (-.29, .29):
            board(wood, (x * 1.09, 0.98, z), (x * 1.09, 1.57, z), 0.08, 0.05, (x, 0, 0), dice)
        for y in (1.02, 1.53):
            board(wood, (x * 1.09, y, -.33), (x * 1.09, y, .33), 0.08, 0.05, (x, 0, 0), dice)
    log(dark, (.6, 2.0, -.6), (.6, 3.0, -.6), .06, .06, dice, 10)
    loft(dark, [[(math.cos(i / 14 * math.tau) * w, y, 2.4 + math.sin(i / 14 * math.tau) * w) for i in range(14)] for w, y in ((.19, .0), (.17, .012))], 1, dice)
    log(wood, (0.42, 0, 2.6), (0.42, 0.5, 2.6), .02, .02, dice, 6)
    log(wood, (0.55, 0.36, 2.66), (0.05, 0.62, 2.42), .012, .007, dice, 6)
    log(wood, (0.9, 0.0, 2.55), (0.9, 0.40, 2.55), .17, .17, dice, 12)      # a stool
    solid = [((0, 1.05, 0), (1.08, 1.05, 1.08), 0.0), ((0, 2.24, 0), (1.32, 0.13, 1.5), math.atan(.15)), ((.9, .2, 2.55), (.16, .2, .16), 0.0)]
    return {'Timber': wood, 'Snow cap': snow, 'Lit window': lit, 'Cable': dark}, solid, (.6, 3.0, -.6)


def sled():
    dice, wood = random.Random(6), Part()
    for x in (-.24, .24):
        line = [(x, .03, .62), (x, .03, -.45), (x, .09, -.62), (x, .24, -.74)]
        for a, b in zip(line, line[1:]):
            board(wood, a, b, .045, .05, (1, 0, 0), dice)
        for z in (-.34, .02, .40):
            log(wood, (x, .04, z), (x * .9, .25, z), .018, .018, dice, 6)
    for k in range(5):
        board(wood, (-.24 + k * .12, .27, -.55), (-.24 + k * .12, .27, .62), .10, .02, (0, 1, 0), dice)
    for z in (-.34, .02, .40, -.72):
        board(wood, (-.29, .245, z), (.29, .245, z), .05, .03, (0, 1, 0), dice)
    return {'Timber': wood}, [((0, .15, 0), (.28, .15, .66), 0.0)], None


def snowman():
    dice = random.Random(7)
    snow, dark, nose, wood = Part(), Part(), Part(), Part()
    for y, r in ((.40, .50), (1.06, .36), (1.56, .24)):
        rows = [[(r * math.cos(a) * math.cos(b), y + r * .94 * math.sin(b), r * math.sin(a) * math.cos(b)) for a in (i / 20 * math.tau for i in range(21))]
                for b in ((j / 10 - .5) * math.pi * .999 for j in range(11))]
        sheet(snow, rows, [[(i / 5, j / 5) for i in range(21)] for j in range(11)], lambda q, c=y: (q[0], q[1] - c, q[2]))
    dot = lambda x, y, z, r: box(dark, (x - r, y - r, z - r), (x + r, y + r, z + r), 1, dice)
    for x in (-.08, .08):
        dot(x, 1.62, .215, .022)
    for k in range(5):
        dot((k - 2) * .042, 1.475 + .012 * (k - 2) ** 2, .222 - .004 * (k - 2) ** 2, .013)
    for y, z in ((1.20, .335), (1.06, .358), (.92, .335)):
        dot(0, y, z, .022)
    log(nose, (0, 1.555, .22), (.01, 1.55, .47), .030, .004, dice, 8)
    log(dark, (0, 1.735, 0), (0, 1.765, 0), .27, .27, dice, 20)
    log(dark, (0, 1.76, 0), (.02, 2.05, 0), .17, .18, dice, 20)
    for e in (-1, 1):
        log(wood, (e * .30, 1.14, 0), (e * .82, 1.42, .05), .020, .012, dice, 6)
        log(wood, (e * .68, 1.345, .04), (e * .80, 1.27, .10), .010, .006, dice, 5)
    return {'Snow cap': snow, 'Cable': dark, 'Mando orange': nose, 'Timber': wood}, [((0, .85, 0), (.36, .85, .36), 0.0)], None


# ---------------------------------------------------------------------------
# The chairlift, along -z

GAUGE, SAG = 1.9, 0.012               # as in src/at_snow.lane
MAST, WHEEL = 8.5, 3.45               # how high its cable is on a pylon, and at its two ends


def pylon():
    dice = random.Random(8)
    paint, dark, snow = Part(), Part(), Part()
    log(paint, (0, -1.2, 0), (0, MAST + .30, 0), .27, .17, dice, 16)
    box(paint, (-.55, -1.2, -.55), (.55, .16, .55), 1, dice)
    box(paint, (-GAUGE - .35, MAST + .26, -.12), (GAUGE + .35, MAST + .48, .12), 1, dice)
    loft(snow, [[(a * (GAUGE + .34) * w, y, b * .13 * w) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, y in ((1, MAST + .48), (.99, MAST + .56), (.95, MAST + .60))], 1, dice, (False, True))
    for x in (-GAUGE, GAUGE):
        box(paint, (x - .05, MAST + .13, -.75), (x + .05, MAST + .27, .75), 1, dice)
        for z in (-.62, -.21, .21, .62):
            log(dark, (x - .05, MAST + .115, z), (x + .05, MAST + .115, z), .10, .10, dice, 12)
    for k in range(24):      # rungs
        y = .7 + k * .32
        log(dark, (-.18, y, .24 - y * .008), (.18, y, .24 - y * .008), .012, .012, dice, 5)
    for x in (-.18, .18):
        log(dark, (x, .4, .25), (x, 8.2, .19), .016, .016, dice, 5)
    solid = [((0, 3.4, 0), (.23, 4.6, .23), 0.0), ((0, MAST + .33, 0), (GAUGE + .35, .22, .14), 0.0)]
    return {'Lift paint': paint, 'Cable': dark, 'Snow cap': snow}, solid, None


def station():
    """An end of the line: the wheel lies on its mast under a roof."""
    dice = random.Random(9)
    paint, dark, snow, wood = Part(), Part(), Part(), Part()
    box(paint, (-.32, -1.3, -.32), (.32, 5.1, .32), 1, dice)
    ring = lambda r, y: [(r * math.cos(i / 36 * math.tau), y, r * math.sin(i / 36 * math.tau)) for i in range(36)]
    loft(dark, [ring(GAUGE + .07, WHEEL + .07), ring(GAUGE + .07, WHEEL + .12), ring(GAUGE - .15, WHEEL + .12)], 1, dice, (False, False))
    loft(dark, [ring(GAUGE - .15, WHEEL + .12), ring(GAUGE - .15, WHEEL + .02), ring(GAUGE - .03, WHEEL + .02), ring(GAUGE - .03, WHEEL + .07)], 1, dice, (False, False))
    for k in range(6):
        a = k / 6 * math.tau
        log(dark, (.2 * math.cos(a), WHEEL + .07, .2 * math.sin(a)), ((GAUGE - .1) * math.cos(a), WHEEL + .07, (GAUGE - .1) * math.sin(a)), .045, .035, dice, 6)
    for e in (-1, 1):
        for k in range(5):
            u = (k + .5) * .66
            board(wood, (e * u, 5.55 - u * .22, -3.3), (e * u, 5.55 - u * .22, 3.3), .68, .06, (e * .22, 1, 0), dice)
        for z in (-2.2, 2.2):
            log(paint, (e * .25, 4.3, z * .1), (e * 2.6, 4.9, z), .06, .05, dice, 8)
    # (its ridge is along z: the snow's is along x, so turned)
    turned = Part()
    drift_over(turned, [(-3.4, 4.84), (0, 5.62), (3.4, 4.84)], -3.4, 3.4, dice, .30)
    snow.pos, snow.nrm, snow.uv, snow.idx = [(z, y, -x) for x, y, z in turned.pos], [(z, y, -x) for x, y, z in turned.nrm], turned.uv, turned.idx
    solid = [((0, 1.9, 0), (.32, 3.2, .32), 0.0), ((0, WHEEL + .07, 0), (GAUGE * .8, .06, GAUGE * .8), 0.0), ((0, 5.35, 0), (3.3, .35, 3.3), 0.0)]
    return {'Lift paint': paint, 'Cable': dark, 'Snow cap': snow, 'Timber': wood}, solid, None


def chair():
    """Hung from the cable at its middle; one sits in it looking down -z."""
    dice, frame, wood = random.Random(10), Part(), Part()
    lines = [[(0, .05, 0), (0, -.35, .03), (0, -1.15, .22), (0, -1.30, .24)], [(-.62, -1.30, .24), (.62, -1.30, .24)]]
    for x in (-.62, .62):
        lines += [[(x, -1.30, .24), (x, -2.36, .22), (x, -2.42, -.26), (x, -2.62, -.34)], [(x, -1.98, .22), (x, -2.02, -.25), (x, -2.42, -.26)]]
    for line in lines:
        for a, b in zip(line, line[1:]):
            log(frame, a, b, .022, .022, dice, 7)
    box(frame, (-.06, -.10, -.16), (.06, .07, .16), 1, dice)
    for k in range(3):
        board(wood, (-.63, -2.375, -.19 + k * .16), (.63, -2.375, -.19 + k * .16), .145, .03, (0, 1, 0), dice)
        board(wood, (-.63, -2.18 + k * .16, .245), (.63, -2.18 + k * .16, .245), .145, .028, (0, 0, 1), dice)
    return {'Chair paint': frame, 'Timber': wood}


def cable(posts):
    """Both ways of it and around its wheels, about the lowest post."""
    dark, dice = Part(), random.Random(11)
    base, last = posts[0], posts[-1]
    l = math.hypot(last[0] - base[0], last[2] - base[2])
    line = ((last[0] - base[0]) / l, (last[2] - base[2]) / l)
    right = (-line[1], line[0])

    def side(e):
        out = []
        for a, b in zip(posts, posts[1:]):
            long = math.dist(a, b)
            for k in range(8):
                u = k / 8
                out.append((a[0] + (b[0] - a[0]) * u + right[0] * GAUGE * e, a[1] + (b[1] - a[1]) * u - SAG * long * 4 * u * (1 - u), a[2] + (b[2] - a[2]) * u + right[1] * GAUGE * e))
        return out + [(last[0] + right[0] * GAUGE * e, last[1], last[2] + right[1] * GAUGE * e)]

    def around(at, out, e):
        return [tuple(at[j] + (0 if j == 1 else GAUGE * (right[j // 2] * e * math.cos(a) + line[j // 2] * out * math.sin(a))) for j in range(3))
                for a in (k / 12 * math.pi for k in range(1, 12))]
    loop = side(1) + around(last, 1, 1) + side(-1)[::-1] + around(base, -1, -1)
    for a, b in zip(loop, loop[1:] + loop[:1]):
        log(dark, tuple(p - q for p, q in zip(a, base)), tuple(p - q for p, q in zip(b, base)), .021, .021, dice, 5)
    return dark


# ---------------------------------------------------------------------------
# On the holes

def fence(long, seed):
    """Boards with gaps between them, along x, and the snow that has drifted against it."""
    dice, wood, snow, h = random.Random(seed), Part(), Part(), long / 2
    for x in (-h + .05, 0, h - .05):
        board(wood, (x, -.6, .05), (x, 1.38 + dice.uniform(-.05, .05), .05), .09, .07, (0, 0, 1), dice)
    for y in (.22, .47, .72, .97, 1.22):
        board(wood, (-h - .04, y + dice.uniform(-.02, .02), 0), (h + .04, y + dice.uniform(-.02, .02), 0), .135, .026, (0, 0, 1), dice)
    rows, n = [], 9
    for i in range(n):
        x = -h + long * i / (n - 1)
        rows.append([(x, max(.0, .34 * math.exp(-((z + .25) / .55) ** 2)) * (1 + .25 * math.sin(x * 2.3 + seed)) - .06, z) for z in (-1.7, -1.2, -.8, -.45, -.15, .15, .5, .9, 1.3)])
    sheet(snow, rows, [[(q[0], q[2]) for q in r] for r in rows], lambda q: (0, 1, 0))
    return {'Timber': wood, 'Snow cap': snow}


def gate(color):
    dice, p = random.Random(12), Part()
    for x in (-.36, .36):
        log(p, (x, -.4, 0), (x, 1.85, 0), .017, .015, dice, 8)
    rows = [[(x, y, .018 * math.sin(x * 9)) for x in (-.36 + k * .09 for k in range(9))] for y in (.85, 1.45)]
    for e in (1, -1):
        sheet(p, [[(x, y, z + e * .004) for x, y, z in r] for r in rows], [[(q[0], q[1]) for q in r] for r in rows], lambda q: (0, 0, e))
    return {color: p}


def put(add, mesh, spots, block, beside, spun, shapes):
    """`spots`: (kind, number): points on the ground, from the `thing` and `span` lines of the holes' file.
    `shapes`: make_scene.py's box, lathe, tube and ring. `block` makes a solid box."""
    made = {}

    def model(name, parts):
        """Its meshes, made once."""
        if name not in made:
            made[name] = [(m, mesh('%s: %s' % (name, m), p.done(), m)) for m, p in parts().items() if p.idx]
        return made[name]

    def stand(name, meshes, at, yaw=0.0, rotation=None):
        more = {'rotation': rotation} if rotation else {}
        e = add(name, -1, meshes[0][1], at, yaw, **more)
        for m, k in meshes[1:]:
            add(m, e, k)
        return e

    def build(name, thing, at, yaw):
        parts, solid, smoke = thing
        stand(name, model(name, lambda: parts), at, yaw)
        for mid, half, up in solid:
            block(beside(at, yaw, *mid), half, spun(yaw, up, 'z'))
        if smoke:
            add('Chimney', -1, None, beside(at, yaw, *smoke))
    houses = 0
    for (what, n), points in sorted(spots.items()):
        yaw = math.radians(n)
        for at in points:
            if what == 'lodge':
                build('Lodge', cabin(10.0, 5.6, 21), at, yaw)
            elif what == 'cabin':
                build('Cabin', cabin(6.6, 4.6, 22), at, yaw)
            elif what in ('hut', 'sled', 'snowman'):
                build(what.capitalize(), {'hut': hut, 'sled': sled, 'snowman': snowman}[what](), at, yaw)
        if what == 'snowfence':
            for k, (a, b) in enumerate(zip(points[::2], points[1::2])):
                d = [q - p for p, q in zip(a, b)]
                long, flat = math.dist(a, b), math.hypot(d[0], d[2])
                turn = spun(math.atan2(-d[2], d[0]), math.atan2(d[1], flat))
                mid = [(p + q) / 2 for p, q in zip(a, b)]
                stand('Snow fence', model('Snow fence %.1f %d' % (long, k % 2), lambda: fence(long, k % 2)), mid, rotation=turn)
                block((mid[0], mid[1] + .62, mid[2]), (long / 2, .72, .05), turn)
        if what == 'gate':
            # Across the hole it is on, its two sides 5 m apart
            tee, end = spots['hole', 12][0], spots['hole', 12][-1]
            yaw = math.atan2(-(end[0] - tee[0]), -(end[2] - tee[2]))
            color = 'Gate %s plastic' % ('blue' if n % 2 else 'red')
            for x in (-2.5, 2.5):
                at = beside(points[0], yaw, x, 0, 0)
                stand('Gate', model(color, lambda: gate(color)), at, yaw)
                block((at[0], at[1] + .72, at[2]), (.38, 1.13, .03), spun(yaw))
    # The lift: its chairs begin anywhere, the game puts them on their way
    low, high = [spots[k][0] for k in spots if k[0] == 'liftbase'], [spots[k][0] for k in spots if k[0] == 'lifttop']
    if low and high:
        a, b = low[0], high[0]
        yaw = math.atan2(-(b[0] - a[0]), -(b[2] - a[2]))
        masts = sorted((at for k in spots if k[0] == 'pylon' for at in spots[k]), key=lambda q: math.hypot(q[0] - a[0], q[2] - a[2]))
        posts = [(a[0], a[1] + WHEEL, a[2])] + [(q[0], q[1] + MAST, q[2]) for q in masts] + [(b[0], b[1] + WHEEL, b[2])]
        build('Lift station', station(), a, yaw)
        build('Lift station', station(), b, yaw)
        for at in masts:
            build('Pylon', pylon(), at, yaw)
        for at in posts:
            add('Cable post', -1, None, at)
        stand('Lift cable', [('Cable', mesh('Lift cable', cable(posts).done(), 'Cable'))], posts[0])
        count = min(48, round(2 * sum(map(math.dist, posts, posts[1:])) / 23))
        for k in range(count):
            stand('Chair', model('Chair', chair), posts[0], yaw)
