"""The liveries, each a function that paints a Skin (skin.py). Places come from the model's own parts, so
that they still fit when its shape changes. The squadrons, their marks and the round mark of a mountain
are made up; keep it so: no real air force's or team's.
"""
import numpy as np
from skin import FONT, noise

HEAVY = r'C:\Windows\Fonts\impact.ttf'
PLANES = ('wing', 'tailplane')
HULL = ('body', 'nose', 'spine', 'patch', 'duct', 'root', 'fence', 'nozzle')


# ---------------------------------------------------------------------------
# What many of them have

def upper(s, wave=0.0, seed=1, at=0.0):
    """What is seen from above; its edge on the hull waves."""
    edge = at + (wave * noise(s.p / 0.9, seed) if wave else 0.0)
    flat = s.on('wing', 'tailplane', 'root', 'fence')
    return np.where(flat, s.f[:, 1] > 0, s.y > 0.12 + edge) & ~s.on('pylon') | s.on('fin', 'fintip')


def dazzle(s, color='1B1D1E', to=-3.4):
    """The dull dark patch before the windscreen."""
    s.paint(s.on('patch'), color, 0.75)
    if to < -3.3:
        s.paint(s.on('body') & (s.z < -3.28) & (s.z > to) & (s.f[:, 1] > 0.55), color, 0.75)


def mark(s, ring, field, peak, r=0.42, high_seen=True):
    """The round mark: a mountain in a ring. Left wing above, right wing under, and beside the intakes."""
    low, high = s.box('wing')
    x, z = high[0] * 0.70, low[2] + (high[2] - low[2]) * 0.66
    duct = s.box('duct')
    side = (duct[0][2] + 1.45, (duct[0][1] + duct[1][1]) / 2 + 0.02)
    for where, at, size in (('top', (-x, 0, z), r), ('under', (x, 0, z), r), ('left', (0, side[1], side[0]), r * 0.5), ('right', (0, side[1], side[0]), r * 0.5)):
        u, v, faces = s.flat(where, *at)
        faces &= s.on('wing') if where in ('top', 'under') else s.on('duct')
        d = np.hypot(u, v)
        s.paint(faces & (d < size), ring)
        s.paint(faces & (d < size * 0.86), field)
        hill = np.maximum(-np.abs(u + size * 0.16) * 1.35 + size * 0.48, -np.abs(u - size * 0.30) * 1.35 + size * 0.16)
        s.paint(faces & (d < size * 0.86) & (v < hill) & (v > -size * 0.34), peak)


def number(s, text, color, high=0.30, z=-2.75, y=0.05, font=FONT):
    for side in ('left', 'right'):
        s.paint(s.words(text, high, side, 0, y, z, font=font) & s.on('body', 'nose'), color)


def tail_spot(s, span=0.5, chord=0.58):
    """A place on the outer face of a tail: (y, z)."""
    u, v = s.chord('fin')
    m = s.on('fin')
    k = np.flatnonzero(m)[np.argmin((np.abs(u[m] - chord) + np.abs(v[m] - span)))]
    return s.y[k], s.z[k]


def on_tail(s, text, color, high=0.3, span=0.5, chord=0.55, font=FONT):
    y, z = tail_spot(s, span, chord)
    for side in ('left', 'right'):
        s.paint(s.words(text, high, side, 0, y, z, font=font) & s.on('fin'), color)


def tail_shape(s, span=0.55, chord=0.58):
    """Right and up from there on both outer faces, as seen from the left (its nose to the left)."""
    y, z = tail_spot(s, span, chord)
    outer = s.on('fin') & (s.f[:, 0] * s.x > 0)
    return s.z - z, s.y - y, outer


def small_words(s, squadron, color):
    """What stands small on every jet."""
    for side in ('left', 'right'):
        s.paint(s.words(squadron, 0.085, side, 0, 0.62, 3.3) & s.on('body', 'spine'), color)
        s.paint(s.words('RESCUE', 0.060, side, 0, 0.36, -1.45) & s.on('body'), color)


# ---------------------------------------------------------------------------

def granite(s):
    s.paint(slice(None), 'A3AAB0')
    top = upper(s, 0.10, 3, 0.22)
    u, v = s.chord('wing')
    s.paint(top & s.on('body', 'spine', 'root', 'nose', 'patch', 'fence'), '757F88')
    s.paint(top & s.on('wing') & (v + 0.35 * u + 0.05 * noise(s.p / 0.7, 4) < 0.72), '757F88')
    u, v = s.chord('fin')
    s.paint(s.on('fin') & (v < 0.18), '757F88')
    s.paint(s.on('fintip', 'rail'), '5E6871')
    s.paint(s.on('nose'), '8B949B')
    s.paint(s.on('nozzle'), '6A737B')
    dazzle(s, '5A636B')
    ink = '59626A'
    mark(s, ink, '8B949B', ink)
    number(s, '907', ink)
    on_tail(s, '907', ink, 0.24, 0.22, 0.55)
    # the quarry's block: a cube seen on its edge
    u, v, m = tail_shape(s, 0.62)
    m = m & (np.abs(u) < 0.36) & (np.abs(v) < 0.40 - np.abs(u) * 0.55)
    s.paint(m, ink)
    s.paint(m & (v > np.abs(u) * 0.55 + 0.02), 'A3AAB0')
    s.paint(m & (u > 0.025) & (v < u * 0.55 - 0.02), '7F8991')
    small_words(s, '9 SQN QUARRYMEN', ink)


def camouflage(s, colors, under, across, seed, wave=0.12, cut=(-0.28, 0.32)):
    n = s.blotches(across, seed, squash=(1, 0.7, 0.8))
    s.paint(slice(None), colors[0])
    s.paint(n > cut[1], colors[1])
    s.paint(n < cut[0], colors[2])
    s.paint(~upper(s, wave, seed + 40), under)


def spruce(s):
    camouflage(s, ('52613A', '2C3826', '6E5638'), '98A09C', 1.55, 12)
    s.paint(s.on('nose') & (s.z < s.front + 1.0), '23272A')
    dazzle(s, '22271F')
    s.paint(s.on('rail', 'pylon'), '98A09C')
    mark(s, '1E241B', '7C875F', '1E241B')
    number(s, '14', 'D9C46A', 0.36)
    on_tail(s, '14-06', 'D9C46A', 0.17, 0.14, 0.55)
    # a yellow band with fir trees
    u, v = s.chord('fin')
    s.paint(s.on('fin') & (v > 0.86), 'D9C46A')
    a, b, m = tail_shape(s, 0.55)
    for x in (-0.36, 0.0, 0.36):
        h = 0.62 if x == 0 else 0.44
        t = (b + 0.30) / h
        w = 0.17 * (1 - t) * (0.72 + 0.28 * (1 - (t * 3 % 1)) * 1.6)
        s.paint(m & (t > 0) & (t < 1) & (np.abs(a - x) < w), 'D9C46A')
        s.paint(m & (b < -0.30) & (b > -0.40) & (np.abs(a - x) < 0.025), 'D9C46A')
    small_words(s, '14 SQN WOODCUTTERS', '161B14')


def dune(s):
    camouflage(s, ('CBB083', '8F6B46', 'DCCAA2'), 'AEBBC0', 1.9, 31, cut=(-0.75, 0.22))
    s.paint(s.on('nose') & (s.z < s.front + 1.0), '3A342C')
    dazzle(s, '3A342C')
    s.paint(s.on('rail', 'pylon', 'nozzle'), 'B49A72')
    mark(s, '4A3520', 'DCCAA2', '9C3B22')
    number(s, '223', '3A2C1E', 0.32)
    # a fox's head on the tails
    u, v = s.chord('fin')
    s.paint(s.on('fin') & (v > 0.84), '9C3B22')
    a, b, m = tail_shape(s, 0.50)
    a = np.abs(a)
    head = m & (b > -0.36 + a * 1.15) & (b < 0.12 + a * 0.05) & (a < 0.36)
    ear = m & (b >= 0.08) & (b < 0.42 - np.abs(a - 0.24) * 2.6)
    s.paint(head | ear, '9C3B22')
    s.paint(head & (b < -0.10 + (a - 0.16) * 1.3) & (a > 0.05), 'EFE3C8')
    s.paint(m & (np.hypot(a - 0.13, (b + 0.0) * 1.8) < 0.035), '1B1512')
    s.paint(m & (np.hypot(a, b + 0.33) < 0.045), '1B1512')
    on_tail(s, '22-23', '3A2C1E', 0.15, 0.10, 0.55)
    small_words(s, '22 SQN SALT FOXES', '3A2C1E')


def splinter(s):
    r = np.random.default_rng(8)
    n = 210
    seeds = np.stack([r.uniform(-s.half, s.half, n), r.uniform(-0.4, s.top, n), r.uniform(s.front, s.back, n)], -1)
    grow = r.uniform(0, 0.35, n)
    best, first = np.full(len(s.p), 1e9, np.float32), np.zeros(len(s.p), np.int32)
    slant = s.p @ np.array([[1, 0, 0.45], [0, 0.55, 0], [-0.25, 0, 0.62]], np.float32)     # (long shards, aslant)
    seeds = seeds @ np.array([[1, 0, 0.45], [0, 0.55, 0], [-0.25, 0, 0.62]])
    for k in range(n):
        d = ((slant - seeds[k]) ** 2).sum(1) - grow[k]
        m = d < best
        best[m], first[m] = d[m], k
    colors = ['E6EAEC', '93A3AF', '44545F', 'E6EAEC', 'C3CDD3']
    for k in range(5):
        s.paint(first % 5 == k, colors[k])
    s.paint(~upper(s, 0, 0, 0.05), 'C9D3D9')
    s.paint(s.on('nose') & (s.z < s.front + 1.0), '2A3238')
    dazzle(s, '2A3238')
    s.paint(s.on('rail', 'pylon', 'nozzle'), '93A3AF')
    mark(s, '1D2B36', 'E6EAEC', '1D2B36')
    number(s, '31', 'D1372C', 0.38)
    s.paint(s.on('fintip'), 'D1372C')
    # a hare, sitting: ears, head and back
    a, b, m = tail_shape(s, 0.55)
    s.paint(m & (np.hypot(a, b + 0.02) < 0.47), '1D2B36')
    ears = np.minimum(np.hypot((a + 0.10) * 3.6 + (b - 0.24) * 0.9, b - 0.24), np.hypot((a - 0.02) * 3.6 + (b - 0.24) * 0.9, b - 0.24)) < 0.17
    hare = ears | (np.hypot(a + 0.12, (b - 0.05) * 1.15) < 0.115) | (np.hypot((a - 0.07) * 0.85, b + 0.18) < 0.185) | (np.hypot(a - 0.25, b + 0.24) < 0.055)
    s.paint(m & hare, 'F4F7F8')
    small_words(s, '3 SQN SNOW HARES', '1D2B36')


def harbor(s):
    gold, navy = 'EDAE22', '1D2F4A'
    s.paint(slice(None), 'B7BFC5')
    s.paint(upper(s, 0, 0, 0.12), navy)
    s.paint(s.on('body', 'nose') & (np.abs(s.y - 0.245) < 0.028), gold)
    s.paint(s.on('nose') & (s.z < s.front + 1.0), '15181B')
    dazzle(s, '10161F')
    s.paint(s.on('spine') & (s.a < 0.075) & (s.f[:, 1] > 0), gold)
    s.paint(s.on('fin', 'fintip'), gold)
    u, v = s.chord('fin')
    s.paint(s.on('fin') & (v < 0.12), navy)
    s.paint(s.on('fin') & (np.abs(v - 0.90) < 0.035), navy)
    u, v = s.chord('wing')
    s.paint(s.on('wing') & (np.abs(v - 0.90) < 0.030), gold)
    s.paint(s.on('rail'), gold)
    u, v = s.chord('tailplane')
    s.paint(s.on('tailplane') & (v > 0.80), gold)
    # a lantern and its light
    a, b, m = tail_shape(s, 0.52)
    around = np.degrees(np.arctan2(b, a))
    s.paint(m & (np.hypot(a, b) < 0.50) & (np.hypot(a, b) > 0.30) & (np.abs((around + 11.25) % 22.5 - 11.25) < 3.2), navy)
    s.paint(m & (np.abs(a) < 0.15 - 0.10 * np.maximum(b - 0.1, 0)) & (np.abs(b) < 0.17), navy)
    s.paint(m & (np.abs(a) < 0.10) & (np.abs(b) < 0.12), 'FFF1C2')
    s.paint(m & (np.abs(a) < 0.018) & (np.abs(b) < 0.12), navy)
    s.paint(m & (b > 0.17) & (np.abs(a) < 0.19 - (b - 0.17) * 1.5) & (b < 0.27), navy)
    s.paint(m & (np.abs(np.hypot(a, b - 0.29) - 0.05) < 0.014), navy)
    mark(s, 'F2F2EE', '2A5DA8', 'F2F2EE')
    number(s, '610', 'F2F2EE', 0.22, y=0.40, z=-1.75)
    small_words(s, '61 SQN LAMPLIGHTERS', gold)


def kites(s):
    white, blue, yellow, red = 'F5F5F1', '1457B8', 'FFC40C', 'E2231A'
    s.paint(slice(None), white)
    rise = s.y - 0.10 - 0.030 * (s.z + 2.0) - 0.035 * np.maximum(s.z + 2.0, 0) ** 1.5 * 0.35
    hull = s.on('body', 'duct', 'nose')
    s.paint(hull & (rise < 0.075), yellow)
    s.paint(hull & (rise < 0.0), blue)
    s.paint(s.on('nose') & (s.z < s.front + 1.1), yellow)
    dazzle(s, '15181C')
    # wings: feathers aslant from the root to the tip
    m = s.on('wing', 'tailplane', 'root')
    low, high = s.box('wing')
    t = s.z - (low[2] + (high[2] - low[2]) * 0.40) - s.a * 0.28
    s.paint(m & (t > 0.0), blue)
    s.paint(m & (t > 0.0) & (t < 0.34), yellow)
    s.paint(m & (t > 0.34) & (t < 0.42), white)
    s.paint(s.on('wing') & (s.f[:, 1] < 0) & (t <= 0.0), blue)
    s.paint(s.on('rail', 'pylon'), white)
    s.paint(s.on('tailplane'), blue)
    u, v = s.chord('tailplane')
    s.paint(s.on('tailplane') & (v > 0.62), yellow)
    s.paint(s.on('fin', 'fintip', 'fence'), blue)
    # a kite with its tail
    a, b, m = tail_shape(s, 0.60, 0.6)
    inside = np.where(b > 0, np.abs(a) / 0.27 + b / 0.30, np.abs(a) / 0.27 - b / 0.52)
    s.paint(m & (inside < 1.0), white)
    s.paint(m & (inside < 0.86) & (a * (b) > 0), red)
    s.paint(m & (inside < 0.86) & (a * (b) <= 0), yellow)
    line = np.abs(a - 0.06 * np.sin((b + 0.52) * 16)) < 0.016
    s.paint(m & line & (b < -0.50) & (b > -0.98), white)
    for low in (-0.64, -0.80):
        s.paint(m & (np.abs(b - low) < 0.05 * np.abs(a - 0.06 * np.sin((b + 0.52) * 16)) / 0.09) & (np.abs(a - 0.06 * np.sin((b + 0.52) * 16)) < 0.09), yellow)
    s.paint(s.on('spine') & (s.f[:, 1] > 0) & (s.a < 0.11), red)
    number(s, '4', blue, 0.34, z=-2.1, y=0.36, font=HEAVY)
    for side in ('left', 'right'):
        s.paint(s.words('THE PAPER KITES', 0.20, side, 0, 0.62, 2.9, lean=0.25) & s.on('body', 'spine'), blue)


def midnight(s):
    dark, blue, red, gray = '14171C', '222B3D', 'A01C2C', '4A5361'
    s.paint(slice(None), dark)
    n = s.blotches(2.6, 77, rough=0.12)
    s.paint(upper(s, 0, 0, 0.0) & (n > 0.05), blue)
    u, v = s.chord('fin')
    s.paint(s.on('fin') & (np.abs(v - 0.88) < 0.022), red)
    s.paint(s.on('fin') & (np.abs(v - 0.80) < 0.008), red)
    u, v = s.chord('wing')
    s.paint(s.on('wing') & (u > 0.965), red)
    u, v = s.chord('tailplane')
    s.paint(s.on('tailplane') & (u > 0.955), red)
    s.paint(s.on('rail'), red)
    s.paint(s.on('nose') & (np.abs(s.z - s.front - 1.12) < 0.018), red)
    dazzle(s, '0C0E11')
    mark(s, gray, dark, gray, 0.40)
    number(s, '31', gray, 0.30)
    # a heron before the moon
    a, b, m = tail_shape(s, 0.48)
    s.paint(m & (np.hypot(a - 0.05, b - 0.05) < 0.40), 'C9CDD2')
    s.paint(m & (np.hypot(a - 0.19, b - 0.14) < 0.33), dark)
    neck = np.abs(a + 0.10 - 0.07 * np.sin((b + 0.02) * 9.5)) < 0.024
    heron = (neck & (b > -0.12) & (b < 0.24)) | (np.hypot((a - 0.03) * 0.62 + b * 0.3 + 0.05, b + 0.20) < 0.095) | (np.hypot(a + 0.055, b - 0.25) < 0.042)
    heron |= (b < 0.262) & (b > 0.238 + (a + 0.26) * -0.02) & (a < -0.06) & (a > -0.27) & (np.abs(b - 0.25) < (a + 0.27) * 0.09)
    heron |= (np.abs(a + 0.0) < 0.011) & (b < -0.25) & (b > -0.52)
    s.paint(m & heron, red)
    small_words(s, '31 SQN NIGHT HERONS', gray)


def primer(s):
    green, light, oxide, gray, black = 'A3A33F', 'BDB568', '8C3F2C', '9AA1A6', '191A1B'
    s.paint(slice(None), green)
    # panels as they came from the shops
    hull = s.on('body', 'spine', 'duct')
    k = np.searchsorted(np.array([-3.9, -2.95, -1.95, -1.1, 0.62, 1.7, 2.55, 3.6, 4.45, 5.4, 6.3, 7.2, 8.0, 8.9]), s.z)
    j = np.searchsorted(np.array([-0.28, 0.12, 0.47]), s.y)
    side = (s.x > 0).astype(int)
    pick = np.random.default_rng(3).random(512)[(k * 37 + j * 11 + side * 5 + s.kind * 101) % 512]
    s.paint(hull & (pick > 0.52), light)
    s.paint(hull & (pick > 0.80), oxide)
    s.paint(hull & (pick < 0.13), gray)
    for name, hinge in (('wing', 0.74), ('tailplane', 0.60), ('fin', 0.70)):
        u, v = s.chord(name)
        m = s.on(name)
        s.paint(m & (u > hinge), light)
        s.paint(m & (u < 0.10), oxide)
        inner = {'wing': (0.30, 0.62), 'tailplane': (0.5, 0.5), 'fin': (0.22, 0.62)}[name]
        s.paint(m & (u > 0.45) & (u < hinge) & (v > inner[0]) & (v < inner[1]), oxide if name == 'wing' else gray)
    s.paint(s.on('nose'), gray)
    s.paint(s.on('nose') & (s.z < s.front + 0.75), 'E8591C')
    s.paint(s.on('fintip', 'rail'), 'E8591C')
    s.paint(s.on('pylon', 'nozzle'), gray)
    dazzle(s, black)
    on_tail(s, '02', black, 0.62, 0.52, 0.55, font=HEAVY)
    number(s, 'PROTOTYPE', black, 0.16, z=-2.35, y=0.10)
    # quartered discs, for the cameras on the ground
    low, high = s.box('wing')
    for side, at in (('left', (0, 0.18, -3.45)), ('right', (0, 0.18, -3.45)), ('top', (high[0] * 0.80, 0, high[2] - 0.75)), ('top', (-high[0] * 0.80, 0, high[2] - 0.75)),
                     ('left', (0, 0.72, 4.1)), ('right', (0, 0.72, 4.1))):
        u, v, m = s.flat(side, *at)
        m &= s.on('wing') if side == 'top' else s.on('body', 'spine')
        d = np.hypot(u, v)
        r = 0.22 if side == 'top' else 0.12
        s.paint(m & (d < r), 'F0C419')
        s.paint(m & (d < r) & (u * v > 0), black)
    small_words(s, 'NOT PAINTED', black)
    s.lined = 0.72


def silver(s):
    red, white, black = 'C4161C', 'F2F1EC', '17191B'
    s.own_metal = True
    s.paint(slice(None), 'CDD0D3', 0.30, 1.0)
    k = np.searchsorted(np.array([-3.9, -2.95, -1.95, -1.1, 0.62, 1.7, 2.55, 3.6, 4.45, 5.4, 6.3, 7.2, 8.0, 8.9]), s.z)
    j = np.searchsorted(np.array([-0.28, 0.12, 0.47]), s.y)
    pick = np.random.default_rng(9).random(512)[(k * 37 + j * 11 + s.kind * 101 + (s.x > 0) * 7) % 512].astype(np.float32)
    s.rough = 0.24 + 0.16 * pick
    s.color *= (0.90 + 0.12 * pick)[:, None]
    hot = s.on('body', 'nozzle') & (s.z > s.box('body')[1][2] - 1.1)
    s.paint(hot, '9C8F86', 0.36, 1.0)
    s.paint(s.on('nose') & (s.z < s.front + 1.3), red, 0.28, 0.0)
    s.paint(s.on('nose', 'body') & (np.abs(s.z - s.front - 1.42) < 0.12), white, 0.28, 0.0)
    s.paint(s.on('patch'), '23281F', 0.8, 0.0)
    u, v = s.chord('fin')
    m = s.on('fin') & (v > 0.52) & (v < 0.88)
    s.paint(m, white, 0.28, 0.0)
    low, high = s.box('fin')
    cell = (high[1] - low[1]) * 0.09
    s.paint(m & ((np.floor((v - 0.52) / 0.09) + np.floor(s.z / cell)) % 2 == 0), red)
    s.paint(s.on('fintip'), red, 0.28, 0.0)
    u, v = s.chord('wing')
    s.paint(s.on('wing') & (v > 0.86), red, 0.28, 0.0)
    s.paint(s.on('wing') & (np.abs(v - 0.84) < 0.02), white, 0.28, 0.0)
    s.paint(s.on('rail'), red, 0.28, 0.0)
    before = s.metal.copy()
    marked = s.color.copy()
    mark(s, white, '1F4E9A', white, 0.44)
    number(s, 'TK-505', black, 0.24, z=-2.2, y=0.12)
    on_tail(s, '505', black, 0.30, 0.30, 0.55)
    small_words(s, '5 SQN TINKERS', black)
    new = (marked != s.color).any(1)
    s.metal[new], s.rough[new] = 0.0, 0.35
    s.lined = 0.62


def shoal(s):
    cell = 0.17
    q = s.p.copy()
    main = np.abs(s.f).argmax(1)
    for k in range(3):
        m = main != k
        q[m, k] = (np.floor(q[m, k] / cell) + 0.5) * cell
    n = noise(q / 1.25, 51) + 0.55 * noise(q / 0.5, 52)
    s.paint(slice(None), '5E93AB')
    s.paint(n > 0.18, '2F617E')
    s.paint(n > 0.72, '18394F')
    s.paint(n < -0.45, '9CC3CE')
    s.paint(~upper(s, 0, 0, 0.02), 'A9C4CE')
    s.paint(s.on('nose') & (s.z < s.front + 1.0), '22313B')
    dazzle(s, '1B2A34')
    s.paint(s.on('rail', 'pylon', 'nozzle'), '5E93AB')
    mark(s, '0F2636', 'CFE3E8', '0F2636')
    number(s, '404', 'E9F3F5', 0.30)
    # three herrings on a pale band
    u, v = s.chord('fin')
    s.paint(s.on('fin') & (v > 0.28) & (v < 0.80), '18394F')
    a, b, m = tail_shape(s, 0.54)
    for x, y in ((-0.02, 0.27), (-0.22, 0.0), (0.02, -0.27)):
        t = (a - x) / 0.34
        fish = (np.abs(b - y) < 0.085 * np.sqrt(np.clip(1 - t * t, 0, 1))) | ((t > 0.75) & (t < 1.3) & (np.abs(b - y) < (t - 0.75) * 0.17))
        s.paint(m & fish, 'E9F3F5')
        s.paint(m & (np.hypot(a - x + 0.23, b - y - 0.012) < 0.016), '18394F')
    small_words(s, '40 SQN HERRINGS', '0F2636')


def brindle(s):
    orange, cream, black = 'EE7F1A', 'F4E2C0', '17130F'
    s.paint(slice(None), orange)
    top = upper(s, 0.10, 61, -0.12)
    s.paint(~top, cream)
    flat = s.on('wing', 'tailplane', 'root')
    bend = 0.55 * noise(s.p / 1.1, 62) + 0.22 * noise(s.p / 0.42, 63)
    along = np.where(flat, s.z * 0.95 + s.a * 0.42, s.z * 1.25 - s.y * 0.75)
    wave = np.sin((along + bend) * 6.6 + 0.9 * np.sign(s.x) * flat)
    # wide at the back, running out to a point
    out = np.where(flat, 0.28 + 0.45 * np.abs(noise(s.p / 0.8, 64)), np.where(s.on('fin', 'fintip'), 0.15, 0.95 - 1.1 * np.clip(s.y, -0.4, 0.8)))
    s.paint(top & (wave > out), black)
    s.paint(s.on('nose') & (s.z < s.front + 0.55), black)
    dazzle(s, black)
    s.paint(s.on('rail', 'fintip'), black)
    s.paint(s.on('pylon', 'nozzle'), '3A3531')
    # an eye before the intake
    for side in ('left', 'right'):
        u, v, m = s.flat(side, 0, 0.19, -3.18)
        u = u if side == 'left' else -u
        v = v - u * 0.22
        m &= s.on('body')
        lid = np.abs(v) < 0.105 * np.sqrt(np.clip(1 - (u / 0.25) ** 2, 0, 1))
        s.paint(m & (np.abs(v) < 0.14 * np.sqrt(np.clip(1 - (u / 0.30) ** 2, 0, 1))), black)
        s.paint(m & lid, 'F7DE3A')
        s.paint(m & lid & (np.abs(u) < 0.030), black)
    on_tail(s, '17', cream, 0.50, 0.45, 0.6, font=HEAVY)
    mark(s, black, cream, black, 0.42)
    small_words(s, '17 SQN ALLEY CATS', black)


def trainer(s):
    white, orange, black, blue = 'F3F3EF', 'FF4E12', '17191B', '27408B'
    s.paint(slice(None), white)
    s.paint(s.on('nose'), orange)
    s.paint(s.on('body') & (s.z < -3.45), orange)
    dazzle(s, black)
    s.paint(s.on('fin', 'fintip'), orange)
    u, v = s.chord('fin')
    s.paint(s.on('fin') & (v > 0.30) & (v < 0.62), white)
    u, v = s.chord('wing')
    s.paint(s.on('wing') & (v > 0.60), orange)
    s.paint(s.on('rail'), black)
    u, v = s.chord('tailplane')
    s.paint(s.on('tailplane') & (v > 0.45), orange)
    s.paint(s.on('body', 'duct') & (np.abs(s.y - 0.235) < 0.05) & (s.z > -3.45), blue)
    s.paint(s.on('spine') & (s.a < 0.09) & (s.f[:, 1] > 0), orange)
    on_tail(s, 'T-48', black, 0.34, 0.46, 0.55)
    number(s, '48', black, 0.26, z=-2.75, y=0.02)
    low, high = s.box('wing')
    s.paint(s.words('48', 0.95, 'top', high[0] * 0.40, 0, high[2] - 1.35) & s.on('wing'), black)
    mark(s, white, '1F4E9A', white, 0.44)
    small_words(s, 'FLYING SCHOOL', blue)
