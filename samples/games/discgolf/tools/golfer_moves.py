"""How the players move, by hand: every clip is a few poses with their times, and the limbs are worked out between
them, so that a foot that stands stays where it is. For tools/golfers.py.

A pose is in the throw's own space: +z is where it goes, +x to the left of that, meters and degrees, the ground at 0;
turns are to the left. It says where the hips are, how hips and chest are turned, where the feet stand and where the
hands (and the disc in the right one) are; `solve` bends knees, elbows and back to it.
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'assetc'))
import make_character as mc
from make_character import add, axis, mul, qconj, qmul, qrot, slerp, sub, unit

TAU = 2 * math.pi
NONE = (0.0, 0.0, 0.0, 1.0)
P = dict(zip(mc.NAMES, mc.PLACE))
CHEST = P['Spine2']
IN_HAND = 0.195            # from the wrist to the middle of the disc (src/golfer.lane has it too)
RUN = 1.25                 # meters of the run-up (the same)


def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def arc(a, b):
    a, b = unit(a), unit(b)
    return unit((*cross(a, b), 1.0 + mc.dot(a, b) + 1e-9))


def turn_of(yaw, pitch=0.0, roll=0.0):
    return qmul(qmul(axis(0, 1, 0, yaw), axis(1, 0, 0, pitch)), axis(0, 0, 1, roll))


def frame(way, up, side):
    """The turn that takes a hand's rest (out to its side, its back up) to one that points along `way`, its back to `up`."""
    q = arc((side, 0.0, 0.0), way)
    way = unit(way)
    have = qrot(q, (0.0, 1.0, 0.0))
    want = unit(sub(up, mul(way, mc.dot(up, way))))
    s, c = mc.dot(cross(have, want), way), mc.dot(have, want)
    a = math.atan2(s, c)
    return qmul((*mul(way, math.sin(a / 2)), math.cos(a / 2)), q)


# ---------------------------------------------------------------- a pose

STAND = dict(
    hips=(0.0, 0.965, 0.0), hy=0.0, hp=0.0, hr=0.0,    # where they are; turned, leaned ahead, down to the right
    cy=0.0, cp=2.0, cr=0.0,                            # the chest, in the world
    head=(0.0, 2.0),                                   # where one looks: to the left, down
    # the ball of the foot (to the left, ahead), its turn, how far the heel is up (degrees), and the foot off the ground
    lf=(0.105, 0.12, 8.0, 0.0, 0.0), rf=(-0.105, 0.12, -8.0, 0.0, 0.0),
    # a hand as the chest has it: the wrist, where it points, its back, the elbow's way
    lh=((0.27, -0.385, 0.05), (0.02, -1.0, 0.16), (1.0, 0.0, 0.0), (0.35, 0.0, -1.0)),
    rh=((-0.27, -0.385, 0.05), (-0.02, -1.0, 0.16), (-1.0, 0.0, 0.0), (-0.35, 0.0, -1.0)))


def disc(at, way, up=(0, 1, 0), pole=(0, -1, 0)):
    """The right hand so that the disc's middle is there, in the world; `way` from the wrist to it."""
    return ('disc', at, way, up, pole)


def hand(at, way, up=(0, 1, 0), pole=(0, -1, 0)):
    """A hand's wrist there, in the world."""
    return ('world', at, way, up, pole)


def flat(pose):
    """The pose as one row of numbers that can be mixed: hands as the chest has them."""
    p = dict(pose)
    c = turn_of(p['cy'], p['cp'], p['cr'])
    # (where the chest is: the back bends in three places on the way there)
    at = chest_at(p)
    for k in ('lh', 'rh'):
        h = p[k]
        if h[0] in ('disc', 'world'):
            kind, where, way, up, pole = h
            if kind == 'disc':
                where = sub(where, mul(unit(way), IN_HAND))
            back = qconj(c)
            h = (qrot(back, sub(where, at)), qrot(back, unit(way)), qrot(back, unit(up)), qrot(back, unit(pole)))
        p[k] = h
    row = []
    for k in KEYS:
        v = p[k]
        if k in ('lh', 'rh'):
            for part in v:
                row += list(part)
        else:
            row += list(v) if isinstance(v, tuple) else [v]
    return row


KEYS = ['hips', 'hy', 'hp', 'hr', 'cy', 'cp', 'cr', 'head', 'lf', 'rf', 'lh', 'rh']


def unflat(row):
    r, p = iter(row), {}
    for k in KEYS:
        if k in ('lh', 'rh'):
            p[k] = tuple(tuple(next(r) for _ in range(3)) for _ in range(4))
        else:
            n = {'hips': 3, 'head': 2, 'lf': 5, 'rf': 5}.get(k, 1)
            v = tuple(next(r) for _ in range(n))
            p[k] = v if n > 1 else v[0]
    return p


def back_of(p):
    h, c = turn_of(p['hy'], p['hp'], p['hr']), turn_of(p['cy'], p['cp'], p['cr'])
    third = slerp(NONE, qmul(qconj(h), c), 1 / 3)
    return h, c, third


def chest_at(p):
    h, _, third = back_of(p)
    at, q = p['hips'], h
    for a, b in (('Hips', 'Spine'), ('Spine', 'Spine1'), ('Spine1', 'Spine2')):
        at = add(at, qrot(q, sub(P[b], P[a])))
        q = qmul(q, third)
    return at


def limb(root, at, r1, r2, pole):
    """The turns, in the world, of a limb's two bones (r1 and r2 at rest) from `root` to `at`."""
    l1, l2 = mc.length(r1), mc.length(r2)
    way = sub(at, root)
    d = max(min(mc.length(way), l1 + l2 - 0.001), 0.06)
    way = unit(way)
    k = (l1 * l1 + d * d - l2 * l2) / (2 * d)
    out = sub(pole, mul(way, mc.dot(pole, way)))
    out = unit(out) if mc.length(out) > 1e-5 else (0.0, 0.0, 1.0)
    middle = add(mul(way, k), mul(out, math.sqrt(max(l1 * l1 - k * k, 0.0))))
    end = sub(mul(way, d), middle)
    # (a turn of the bone about itself that keeps the joint's hinge across the bend)
    hinge = cross(way, out)
    return bone(r1, middle, hinge, pole_at_rest(r1)), bone(r2, end, hinge, pole_at_rest(r2))


def pole_at_rest(r):
    """The hinge of a limb in the T-pose: knees bend ahead, elbows back."""
    if abs(r[0]) > abs(r[1]):
        return unit(cross(r, (0.0, 0.0, -1.0)))
    return unit(cross(r, (0.0, 0.0, 1.0)))


def bone(rest, to, hinge, hinge_rest):
    q = arc(rest, to)
    way = unit(to)
    have = qrot(q, hinge_rest)
    have = unit(sub(have, mul(way, mc.dot(have, way))))
    want = unit(sub(hinge, mul(way, mc.dot(hinge, way))))
    a = math.atan2(mc.dot(cross(have, want), way), mc.dot(have, want))
    return qmul((*mul(way, math.sin(a / 2)), math.cos(a / 2)), q)


def solve(p, shift=0.0):
    """The joints' own turns for a pose, all of it `shift` meters farther back."""
    t = {}
    h, c, third = back_of(p)
    feet = {}
    for side, k in (('Left', 'lf'), ('Right', 'rf')):
        x, z, yaw, heel, up = p[k]
        q = qmul(axis(0, 1, 0, yaw), axis(1, 0, 0, heel))
        ball = (x, P[side + 'ToeBase'][1] + up, z)
        feet[side] = (q, add(ball, qrot(q, sub(P[side + 'Foot'], P[side + 'ToeBase']))))
    # The hips no higher than both legs reach
    hips = p['hips']
    for _ in range(4):
        for side in ('Left', 'Right'):
            root = add(hips, qrot(h, sub(P[side + 'UpLeg'], P['Hips'])))
            q, ankle = feet[side]
            d = sub(root, ankle)
            longest = 0.836
            if mc.length(d) > longest:
                flat_ = math.hypot(d[0], d[2])
                want = math.sqrt(max(longest * longest - flat_ * flat_, 0.01))
                hips = (hips[0], hips[1] - (d[1] - want), hips[2])
    t['Hips'] = h
    for n in ('Spine', 'Spine1', 'Spine2'):
        t[n] = third
    at = chest_at({**p, 'hips': hips})
    # The head: as far as a neck goes
    want = qmul(qconj(c), turn_of(p['head'][0], p['head'][1]))
    if want[3] < 0:
        want = mul(want, -1)
    a = 2 * math.degrees(math.acos(min(want[3], 1.0)))
    if a > 78.0:
        want = slerp(NONE, want, 78.0 / a)
    t['Neck'] = slerp(NONE, want, 0.4)
    t['Head'] = qmul(qconj(t['Neck']), want)
    for side, k, s in (('Left', 'lh', 1.0), ('Right', 'rh', -1.0)):
        wrist, way, up, pole = p[k]
        # In the chest's own space. The shoulder goes along with a hand that reaches
        root = sub(P[side + 'Shoulder'], CHEST)
        out = sub(P[side + 'Arm'], P[side + 'Shoulder'])
        to = unit(sub(wrist, root))
        lift = slerp(NONE, arc(out, to), 0.16)
        t[side + 'Shoulder'] = lift
        root = add(root, qrot(lift, out))
        a, b = limb(root, wrist, sub(P[side + 'ForeArm'], P[side + 'Arm']), sub(P[side + 'Hand'], P[side + 'ForeArm']), pole)
        f = frame(way, up, s)
        # (the forearm takes half of the hand's turn about it)
        r = unit(sub(P[side + 'Hand'], P[side + 'ForeArm']))
        rel = qmul(qconj(b), f)
        along = mc.dot(rel[:3], r)
        twist = unit((*mul(r, along), rel[3])) if abs(along) + abs(rel[3]) > 1e-6 else NONE
        if twist[3] < 0:
            twist = mul(twist, -1)
        b = qmul(b, slerp(NONE, twist, 0.55))
        t[side + 'Arm'] = qmul(qconj(lift), a)
        t[side + 'ForeArm'] = qmul(qconj(a), b)
        t[side + 'Hand'] = qmul(qconj(b), f)
    for side, k in (('Left', 'lf'), ('Right', 'rf')):
        q, ankle = feet[side]
        root = add(hips, qrot(h, sub(P[side + 'UpLeg'], P['Hips'])))
        toe = qrot(axis(0, 1, 0, p[k][2]), (0.0, 0.0, 1.0))
        ahead = qrot(h, (0.0, 0.0, 1.0))
        a, b = limb(root, ankle, sub(P[side + 'Leg'], P[side + 'UpLeg']), sub(P[side + 'Foot'], P[side + 'Leg']), add(mul(toe, 0.75), mul(ahead, 0.25)))
        t[side + 'UpLeg'] = qmul(qconj(h), a)
        t[side + 'Leg'] = qmul(qconj(a), b)
        t[side + 'Foot'] = qmul(qconj(b), q)
        t[side + 'ToeBase'] = axis(1, 0, 0, -max(min(p[k][3], 50.0), 0.0) if p[k][4] < 0.02 else 0.0)
    moved = sub(hips, P['Hips'])
    return mc.pose(t, (moved[0], moved[1], moved[2] - shift))


def also(pose, **more):
    return {**pose, **more}


def mirrored(p):
    """The same of someone in a mirror: left is right."""
    def m(v): return (-v[0], *v[1:])
    def h(v): return ('world', *[m(x) for x in v[1:]]) if v[0] in ('disc', 'world') else tuple(m(x) for x in v)
    def f(v): return (-v[0], v[1], -v[2], v[3], v[4])
    return dict(hips=m(p['hips']), hy=-p['hy'], hp=p['hp'], hr=-p['hr'], cy=-p['cy'], cp=p['cp'], cr=-p['cr'],
                head=(-p['head'][0], p['head'][1]), lf=f(p['rf']), rf=f(p['lf']), lh=h(p['rh']), rh=h(p['lh']))


def through(keys):
    """A function of seconds through poses at their times: [(seconds, pose), ...]. It eases in and out of a pose that is held."""
    times = [k[0] for k in keys]
    rows = [flat(k[1]) for k in keys]
    n = len(keys)
    slopes = []
    for i in range(n):
        s = []
        for j in range(len(rows[0])):
            if i in (0, n - 1):
                s.append(0.0)
                continue
            a = (rows[i][j] - rows[i - 1][j]) / (times[i] - times[i - 1])
            b = (rows[i + 1][j] - rows[i][j]) / (times[i + 1] - times[i])
            s.append(0.0 if a * b <= 0 else 3 * a * b * 1.0 / (max(a, b, key=abs) + 2 * min(a, b, key=abs)))
        slopes.append(s)

    def at(t):
        i = max([k for k in range(n - 1) if times[k] <= t + 1e-9] or [0])
        l = times[i + 1] - times[i]
        u = min(max((t - times[i]) / l, 0.0), 1.0)
        a, b, c, d = 2 * u**3 - 3 * u * u + 1, u**3 - 2 * u * u + u, 3 * u * u - 2 * u**3, u**3 - u * u
        return unflat([rows[i][j] * a + slopes[i][j] * l * b + rows[i + 1][j] * c + slopes[i + 1][j] * l * d for j in range(len(rows[0]))])
    return at


def clip(name, keys):
    at = through(keys)
    long = keys[-1][0]
    return (name, long, lambda u: solve(at(u * long)))


def still(name, pose, shift=0.0):
    row = solve(unflat(flat(pose)), shift)
    return (name, 0.1, lambda u: row)


# ---------------------------------------------------------------- a backhand

# Beside the line the disc goes on, side on to it, the right foot ahead
BACK = also(STAND, hips=(-0.24, 0.925, 0.0), hy=74.0, hp=4.0, cy=72.0, cp=10.0, head=(8.0, 4.0),
            lf=(-0.14, -0.20, 98.0, 0.0, 0.0), rf=(-0.14, 0.22, 66.0, 0.0, 0.0),
            rh=disc((0.10, 1.06, 0.06), (0.30, 0.0, -1.0), (0.05, 1, 0.05), (-0.2, -0.75, 0.75)),
            lh=hand((0.13, 1.04, -0.17), (0.05, 0.15, 1.0), (0.4, 0.0, -0.2), (0.0, -1.0, -0.7)))
# How far back the arm is, on hips that stay as they are
BACK_PULLS = [
    BACK,
    also(BACK, cy=98.0, cp=11.0, head=(24.0, 5.0),
         rh=disc((0.09, 1.10, -0.32), (0.10, 0.0, -1.0), (0.05, 1, 0.0), (0.5, -0.9, 0.4)),
         lh=hand((0.10, 1.02, -0.42), (0.0, -0.2, -1.0), (0.6, 0.6, 0.0), (0.1, -1.0, -0.5))),
    also(BACK, cy=124.0, cp=12.0, head=(52.0, 6.0),
         rh=disc((0.05, 1.17, -0.62), (0.02, 0.0, -1.0), (0.05, 1, 0.0), (0.6, -0.8, 0.2)),
         lh=hand((-0.10, 0.94, -0.46), (0.0, -0.8, -0.6), (0.0, 0.5, -1.0), (0.0, -0.6, -1.0))),
    also(BACK, cy=150.0, cp=13.0, cr=-4.0, head=(84.0, 7.0),
         rh=disc((-0.02, 1.25, -0.86), (-0.02, 0.05, -1.0), (0.05, 1, 0.05), (0.7, -0.7, 0.0)),
         lh=hand((-0.34, 0.92, -0.34), (0.1, -1.0, -0.2), (-0.4, 0.0, -1.0), (-0.6, -0.4, -1.0)))]


def steps_of(start, end, first, second, last, hips):
    """The run-up as a function of its part done (0 to 1): the front foot goes a step, the other crosses behind it, and the front one is
    planted. Feet are (left, ahead, turn) at the end of each."""
    def foot(u, a, b, u0, u1, high):
        k = min(max((u - u0) / (u1 - u0), 0.0), 1.0)
        e = smooth(k)
        up = math.sin(math.pi * k)
        return tuple(p + (q - p) * e for p, q in zip(a, b)) + (14.0 * up, high * up)

    def at(u):
        rf = foot(u, start['rf'][:3], first, 0.0, 0.27, 0.07) if u < 0.56 else foot(u, first, last, 0.60, 0.98, 0.06)
        lf = foot(u, start['lf'][:3], second, 0.22, 0.64, 0.08)
        if u > 0.64:
            k = smooth((u - 0.64) / 0.36)
            lf = (*second, 26.0 * k, 0.0)
        p = dict(end)
        for k in ('hy', 'hp', 'hr', 'cy', 'cp', 'cr'):
            p[k] = start[k] + (end[k] - start[k]) * smooth(u)
        for k in ('lh', 'rh'):
            p[k] = tuple(tuple(a + (b - a) * smooth(u) for a, b in zip(v, w)) for v, w in zip(start[k], end[k]))
        x, y, z = (a + (b - a) * (u if i == 2 else smooth(u)) for i, (a, b) in enumerate(zip(start['hips'], hips)))
        return also(p, hips=(x, y + 0.018 * math.sin(u * math.tau * 1.5), z), lf=lf, rf=rf)
    return at


def set_back(pose, z):
    """The pose so far behind."""
    p = unflat(flat(pose))
    f = lambda v: (v[0], v[1] - z, *v[2:])
    return also(p, hips=(p['hips'][0], p['hips'][1], p['hips'][2] - z), lf=f(p['lf']), rf=f(p['rf']))


# Where the run ends: the front foot down, all of the weight still to come
PLANTED = also(BACK_PULLS[3], hips=(-0.25, 0.86, -0.13), hy=92.0, hp=5.0, hr=3.0, cy=164.0, cp=14.0,
               lf=(-0.27, -0.44, 108.0, 26.0, 0.0), rf=(-0.15, 0.36, 58.0, 0.0, 0.0),
               rh=disc((-0.02, 1.22, -1.02), (-0.03, 0.05, -1.0), (0.05, 1, 0.05), (0.7, -0.7, 0.0)),
               lh=hand((-0.42, 0.90, -0.50), (0.1, -1.0, -0.2), (-0.4, 0.0, -1.0), (-0.6, -0.4, -1.0)))
back_run = steps_of(set_back(BACK, RUN), unflat(flat(PLANTED)), (-0.15, -0.80, 72.0), (-0.27, -0.44, 108.0), (-0.15, 0.36, 58.0), PLANTED['hips'])
RUNS = 9


def run_clips(name, at):
    return [still('%s %d' % (name, i), at(i / (RUNS - 1)), -RUN * (1 - i / (RUNS - 1))) for i in range(RUNS)]


HIT = (0.0, 1.15, 0.62)    # where the disc leaves the hand (play.lane's launch, a hand's width on)

BACK_DRIVE = clip('Backhand drive', [
    (0.0, PLANTED),
    (0.067, also(PLANTED, hips=(-0.24, 0.875, -0.02), hy=48.0, hr=1.0, cy=112.0, cp=14.0, head=(40.0, 8.0),
                 lf=(-0.27, -0.44, 84.0, 46.0, 0.0),
                 rh=disc((0.10, 1.16, -0.22), (0.25, 0.0, -1.0), (0.0, 1, 0.0), (0.1, -0.5, 1.0)),
                 lh=hand((-0.36, 1.00, -0.24), (0.5, -0.8, 0.2), (-1.0, 0.0, 0.0), (-0.6, -0.4, -1.0)))),
    (0.1, also(PLANTED, hips=(-0.23, 0.89, 0.06), hy=18.0, hp=2.0, cy=48.0, cp=12.0, head=(8.0, 4.0),
               lf=(-0.26, -0.42, 62.0, 56.0, 0.0),
               rh=disc(HIT, (0.75, 0.0, 0.65), (0.0, 1, 0.0), (-0.6, -0.6, 0.2)),
               lh=hand((-0.10, 1.02, -0.14), (0.8, -0.3, 0.5), (0.0, 0.6, -1.0), (0.2, -0.6, -1.0)))),
    (0.167, also(PLANTED, hips=(-0.21, 0.905, 0.12), hy=-6.0, hp=1.0, cy=4.0, cp=9.0, head=(0.0, 0.0),
                 lf=(-0.22, -0.36, 36.0, 62.0, 0.0), rf=(-0.15, 0.36, 40.0, 0.0, 0.0),
                 rh=disc((-0.62, 1.32, 0.66), (-0.45, 0.1, 0.9), (0.2, 1, 0.0), (-0.5, -0.8, -0.3)),
                 lh=hand((0.02, 1.02, -0.02), (0.8, -0.4, 0.4), (0.0, 0.6, -1.0), (0.6, -0.6, -1.0)))),
    (0.333, also(PLANTED, hips=(-0.17, 0.925, 0.20), hy=-42.0, hp=2.0, cy=-52.0, cp=6.0, head=(0.0, -4.0),
                 lf=(-0.02, -0.05, 2.0, 40.0, 0.09), rf=(-0.15, 0.36, 4.0, 0.0, 0.0),
                 rh=disc((-1.02, 1.50, 0.10), (-1.0, 0.15, -0.1), (0.1, 0.8, 0.5), (-0.4, -1.0, 0.0)),
                 lh=hand((0.16, 1.02, 0.34), (0.3, -0.4, 0.9), (0.9, 0.3, 0.0), (0.8, -0.6, -0.5)))),
    (0.567, also(PLANTED, hips=(-0.09, 0.93, 0.30), hy=-46.0, hp=3.0, cy=-74.0, cp=8.0, head=(-2.0, -6.0),
                 lf=(0.13, 0.62, -24.0, 0.0, 0.0), rf=(-0.14, 0.36, -14.0, 10.0, 0.0),
                 rh=disc((-0.86, 1.42, -0.24), (-0.8, 0.1, -0.7), (0.2, 0.6, 0.8), (-0.4, -1.0, -0.2)),
                 lh=hand((0.22, 0.98, 0.52), (0.2, -0.7, 0.7), (0.9, 0.2, 0.0), (0.9, -0.4, -0.4)))),
    (1.0, also(STAND, hips=(-0.02, 0.945, 0.34), hy=-12.0, cy=-16.0, head=(0.0, -7.0),
               lf=(0.13, 0.62, -10.0, 0.0, 0.0), rf=(-0.13, 0.36, -14.0, 0.0, 0.0),
               rh=((-0.32, -0.36, 0.06), (-0.1, -1.0, 0.2), (-1.0, 0.0, 0.0), (-0.6, 0.0, -1.0)))),
    (1.33, also(STAND, hips=(-0.03, 0.945, 0.18), hy=-4.0, cy=-6.0, head=(0.0, -7.0),
                lf=(0.12, 0.30, 0.0, 12.0, 0.07), rf=(-0.13, 0.36, -10.0, 6.0, 0.0))),
    (1.55, also(STAND, hips=(0.03, 0.955, 0.06), head=(0.0, -6.0), rf=(-0.12, 0.26, -8.0, 14.0, 0.06))),
    (1.8, also(STAND, head=(0.0, -6.0)))])

BACK_THROW = clip('Backhand throw', [
    (0.0, BACK_PULLS[2]),
    (0.067, also(BACK, hips=(-0.24, 0.915, 0.03), hy=58.0, cy=92.0, cp=11.0, head=(24.0, 5.0),
                 lf=(-0.14, -0.20, 90.0, 10.0, 0.0),
                 rh=disc((0.10, 1.12, -0.16), (0.30, 0.0, -1.0), (0.0, 1, 0.0), (0.0, -0.6, 1.0)),
                 lh=hand((-0.20, 0.98, -0.22), (0.4, -0.9, 0.1), (-0.6, 0.0, -1.0), (-0.3, -0.5, -1.0)))),
    (0.1, also(BACK, hips=(-0.24, 0.915, 0.06), hy=40.0, cy=58.0, cp=9.0, head=(8.0, 3.0),
               lf=(-0.14, -0.20, 78.0, 22.0, 0.0),
               rh=disc(HIT, (0.75, 0.0, 0.65), (0.0, 1, 0.0), (-0.5, -0.7, 0.2)),
               lh=hand((-0.10, 0.96, -0.20), (0.4, -0.9, 0.2), (0.0, 0.3, -1.0), (0.0, -0.4, -1.0)))),
    (0.2, also(BACK, hips=(-0.23, 0.92, 0.09), hy=22.0, cy=24.0, cp=6.0, head=(2.0, 0.0),
               lf=(-0.14, -0.20, 62.0, 34.0, 0.0),
               rh=disc((-0.40, 1.34, 0.82), (-0.25, 0.1, 1.0), (0.2, 1, 0.0), (-0.5, -0.8, -0.2)),
               lh=hand((0.02, 0.95, -0.12), (0.2, -1.0, 0.1), (0.6, 0.2, -1.0), (0.4, -0.4, -1.0)))),
    (0.4, also(BACK, hips=(-0.21, 0.925, 0.10), hy=10.0, cy=-8.0, cp=4.0, head=(0.0, -3.0),
               lf=(-0.14, -0.20, 48.0, 40.0, 0.0), rf=(-0.14, 0.22, 44.0, 0.0, 0.0),
               rh=disc((-0.88, 1.42, 0.44), (-0.9, 0.1, 0.5), (0.2, 1, 0.2), (-0.4, -1.0, -0.1)))),
    (0.8, also(BACK, hips=(-0.17, 0.94, 0.06), hy=14.0, cy=0.0, cp=3.0, head=(0.0, -6.0),
               lf=(-0.10, -0.16, 40.0, 26.0, 0.0), rf=(-0.14, 0.22, 24.0, 0.0, 0.0),
               rh=((-0.36, -0.30, 0.12), (-0.3, -0.9, 0.4), (-1.0, 0.0, 0.0), (-0.6, 0.0, -1.0)),
               lh=STAND['lh'])),
    (1.1, also(STAND, hips=(-0.09, 0.95, 0.06), hy=6.0, head=(0.0, -6.0), lf=(0.05, 0.0, 16.0, 10.0, 0.06), rf=(-0.14, 0.22, 2.0, 0.0, 0.0))),
    (1.3, also(STAND, hips=(0.03, 0.955, 0.02), head=(0.0, -6.0), rf=(-0.12, 0.17, -6.0, 10.0, 0.05))),
    (1.5, also(STAND, head=(0.0, -6.0)))])

# ---------------------------------------------------------------- a forehand

# The left foot ahead, more open, the disc beside the hip with the palm up
FORE = also(STAND, hips=(0.24, 0.925, 0.0), hy=-52.0, hp=4.0, cy=-46.0, cp=8.0, head=(-4.0, 4.0),
            rf=(0.16, -0.20, -84.0, 0.0, 0.0), lf=(0.17, 0.24, -34.0, 0.0, 0.0),
            rh=disc((-0.10, 1.04, 0.20), (-0.45, 0.0, 0.9), (0.1, 1, 0.0), (0.1, -0.8, -0.8)),
            lh=hand((0.10, 1.02, 0.36), (-0.9, 0.0, 0.0), (0.2, 0.2, 1.0), (0.9, -0.8, 0.0)))
FORE_PULLS = [
    FORE,
    also(FORE, cy=-66.0, cp=8.0, head=(-10.0, 4.0),
         rh=disc((-0.26, 1.10, -0.14), (-0.75, 0.0, -0.5), (0.1, 1, 0.1), (0.3, -0.9, 0.0)),
         lh=hand((0.16, 1.04, 0.38), (-0.6, -0.1, 0.8), (0.3, 0.6, 0.3), (0.9, -0.8, 0.0))),
    also(FORE, cy=-88.0, cp=8.0, cr=4.0, head=(-22.0, 4.0),
         rh=disc((-0.20, 1.18, -0.50), (-0.45, 0.0, -1.0), (0.1, 1, 0.12), (0.2, -1.0, 0.1)),
         lh=hand((0.26, 1.10, 0.48), (-0.2, 0.0, 1.0), (0.4, 0.8, 0.0), (0.9, -0.8, 0.0))),
    also(FORE, cy=-112.0, cp=7.0, cr=8.0, head=(-38.0, 4.0),
         rh=disc((-0.06, 1.26, -0.78), (-0.22, 0.0, -1.0), (0.1, 1, 0.15), (-0.2, -1.0, 0.0)),
         lh=hand((0.34, 1.20, 0.50), (0.0, 0.1, 1.0), (0.4, 0.8, 0.0), (0.9, -0.8, 0.0)))]
FORE_PLANTED = also(FORE_PULLS[3], hips=(0.25, 0.865, -0.13), hy=-78.0, hp=3.0, hr=-3.0, cy=-120.0, cp=7.0, cr=9.0,
                    rf=(0.27, -0.44, -98.0, 24.0, 0.0), lf=(0.16, 0.38, -30.0, 0.0, 0.0),
                    rh=disc((-0.04, 1.24, -0.90), (-0.20, 0.0, -1.0), (0.1, 1, 0.15), (-0.2, -1.0, 0.0)),
                    lh=hand((0.36, 1.18, 0.36), (0.0, 0.1, 1.0), (0.4, 0.8, 0.0), (0.9, -0.8, 0.0)))


def fore_run():
    start, end = mirrored(set_back(FORE, RUN)), mirrored(unflat(flat(FORE_PLANTED)))
    at = steps_of(start, end, (-0.16, -0.80, 50.0), (-0.27, -0.44, 98.0), (-0.16, 0.38, 30.0), end['hips'])
    return lambda u: mirrored(at(u))


FORE_DRIVE = clip('Forehand drive', [
    (0.0, FORE_PLANTED),
    (0.067, also(FORE_PLANTED, hips=(0.24, 0.88, 0.0), hy=-34.0, cy=-66.0, cp=8.0, cr=12.0, head=(-12.0, 3.0),
                 rf=(0.27, -0.44, -74.0, 44.0, 0.0),
                 rh=disc((-0.30, 1.06, -0.14), (-0.55, 0.0, -0.9), (0.1, 1, 0.1), (0.4, -0.5, 1.0)),
                 lh=hand((0.44, 1.08, 0.30), (0.3, -0.6, 0.6), (0.8, 0.4, 0.0), (0.9, -0.8, -0.4)))),
    (0.1, also(FORE_PLANTED, hips=(0.23, 0.89, 0.07), hy=2.0, cy=-18.0, cp=10.0, cr=12.0, head=(-4.0, 3.0),
               rf=(0.26, -0.42, -52.0, 54.0, 0.0),
               rh=disc(HIT, (-0.55, 0.0, 0.85), (0.05, 1, 0.0), (-0.4, -0.8, -0.2)),
               lh=hand((0.50, 1.04, 0.10), (0.3, -0.8, 0.3), (0.9, 0.2, 0.0), (0.9, -0.6, -0.8)))),
    (0.2, also(FORE_PLANTED, hips=(0.20, 0.905, 0.14), hy=26.0, cy=26.0, cp=12.0, cr=6.0, head=(0.0, 0.0),
               rf=(0.22, -0.30, -22.0, 60.0, 0.02), lf=(0.16, 0.38, -18.0, 0.0, 0.0),
               rh=disc((0.34, 1.12, 0.84), (0.6, 0.05, 0.9), (0.4, 0.8, -0.4), (-0.5, -0.9, 0.0)),
               lh=hand((0.54, 1.02, -0.10), (0.2, -0.9, 0.0), (0.9, 0.0, 0.0), (0.8, -0.4, -1.0)))),
    (0.4, also(FORE_PLANTED, hips=(0.13, 0.925, 0.24), hy=34.0, hr=0.0, cy=48.0, cp=11.0, cr=0.0, head=(0.0, -4.0),
               rf=(-0.02, 0.24, 0.0, 30.0, 0.09), lf=(0.16, 0.38, 2.0, 0.0, 0.0),
               rh=disc((0.62, 1.22, 0.60), (0.95, 0.2, 0.2), (0.3, 0.6, -0.8), (-0.4, -1.0, 0.4)),
               lh=hand((0.46, 1.00, -0.10), (0.1, -1.0, 0.0), (0.9, 0.0, 0.0), (0.7, -0.2, -1.0)))),
    (0.6, also(FORE_PLANTED, hips=(0.05, 0.935, 0.32), hy=26.0, hr=0.0, cy=34.0, cp=8.0, cr=0.0, head=(0.0, -6.0),
               rf=(-0.13, 0.62, 10.0, 0.0, 0.0), lf=(0.15, 0.38, 14.0, 8.0, 0.0),
               rh=disc((0.44, 1.14, 0.72), (0.8, -0.2, 0.4), (0.3, 0.6, -0.8), (-0.5, -1.0, 0.2)), lh=STAND['lh'])),
    (1.0, also(STAND, hips=(0.02, 0.945, 0.34), hy=10.0, cy=8.0, head=(0.0, -7.0),
               rf=(-0.13, 0.62, 8.0, 0.0, 0.0), lf=(0.14, 0.38, 14.0, 0.0, 0.0))),
    (1.33, also(STAND, hips=(0.03, 0.945, 0.18), hy=4.0, head=(0.0, -7.0),
                rf=(-0.12, 0.30, 0.0, 12.0, 0.07), lf=(0.13, 0.38, 10.0, 6.0, 0.0))),
    (1.55, also(STAND, hips=(-0.03, 0.955, 0.06), head=(0.0, -6.0), lf=(0.12, 0.26, 8.0, 14.0, 0.06))),
    (1.8, also(STAND, head=(0.0, -6.0)))])

FORE_THROW = clip('Forehand throw', [
    (0.0, FORE_PULLS[2]),
    (0.067, also(FORE, hips=(0.24, 0.915, 0.03), hy=-38.0, cy=-52.0, cp=8.0, cr=8.0, head=(-8.0, 3.0),
                 rf=(0.16, -0.20, -74.0, 14.0, 0.0),
                 rh=disc((-0.28, 1.05, 0.04), (-0.60, 0.0, -0.8), (0.1, 1, 0.1), (0.4, -0.5, 1.0)),
                 lh=hand((0.36, 1.04, 0.36), (0.1, -0.5, 0.8), (0.8, 0.4, 0.0), (0.9, -0.8, -0.2)))),
    (0.1, also(FORE, hips=(0.24, 0.915, 0.06), hy=-22.0, cy=-24.0, cp=9.0, cr=8.0, head=(-4.0, 3.0),
               rf=(0.16, -0.20, -62.0, 24.0, 0.0),
               rh=disc(HIT, (-0.55, 0.0, 0.85), (0.05, 1, 0.0), (-0.4, -0.8, -0.2)),
               lh=hand((0.42, 1.00, 0.24), (0.2, -0.8, 0.4), (0.9, 0.2, 0.0), (0.9, -0.6, -0.6)))),
    (0.2, also(FORE, hips=(0.23, 0.92, 0.09), hy=-6.0, cy=6.0, cp=9.0, cr=4.0, head=(0.0, 0.0),
               rf=(0.16, -0.20, -48.0, 32.0, 0.0),
               rh=disc((0.22, 1.14, 0.88), (0.35, 0.1, 0.95), (0.4, 0.8, -0.3), (-0.5, -0.9, 0.0)),
               lh=hand((0.48, 0.96, 0.10), (0.1, -1.0, 0.2), (0.9, 0.0, 0.0), (0.9, -0.4, -0.8)))),
    (0.45, also(FORE, hips=(0.21, 0.93, 0.09), hy=2.0, cy=16.0, cp=6.0, cr=0.0, head=(0.0, -4.0),
                rf=(0.14, -0.18, -36.0, 32.0, 0.0), lf=(0.17, 0.24, -20.0, 0.0, 0.0),
                rh=disc((0.36, 1.12, 0.74), (0.7, 0.0, 0.7), (0.4, 0.7, -0.5), (-0.5, -1.0, 0.1)), lh=STAND['lh'])),
    (0.8, also(STAND, hips=(0.13, 0.945, 0.06), hy=0.0, cy=2.0, head=(0.0, -6.0),
               rf=(0.05, -0.10, -20.0, 20.0, 0.02), lf=(0.17, 0.24, -6.0, 0.0, 0.0))),
    (1.05, also(STAND, hips=(0.08, 0.95, 0.06), head=(0.0, -6.0), rf=(-0.08, 0.04, -8.0, 10.0, 0.06), lf=(0.17, 0.24, 2.0, 0.0, 0.0))),
    (1.28, also(STAND, hips=(-0.03, 0.955, 0.02), head=(0.0, -6.0), lf=(0.13, 0.18, 6.0, 10.0, 0.05))),
    (1.5, also(STAND, head=(0.0, -6.0)))])

# ---------------------------------------------------------------- a putt

PUTT = also(STAND, hips=(0.0, 0.93, 0.02), hy=16.0, hp=6.0, cy=10.0, cp=13.0, head=(0.0, 3.0),
            rf=(-0.10, 0.26, 6.0, 0.0, 0.0), lf=(0.15, -0.10, 34.0, 16.0, 0.0),
            rh=disc((0.00, 1.08, 0.46), (0.45, 0.0, 0.75), (0.0, 1, -0.1), (-0.9, -0.7, 0.0)),
            lh=hand((0.17, 1.02, 0.40), (-0.4, 0.2, 0.7), (0.8, -0.2, 0.0), (0.9, -0.7, 0.0)))
PUTT_PULLS = [
    PUTT,
    also(PUTT, hips=(0.01, 0.905, -0.02), cp=16.0, cy=14.0,
         rh=disc((0.05, 1.00, 0.34), (0.62, -0.1, 0.55), (0.1, 1, -0.1), (-0.9, -0.5, 0.1)),
         lh=hand((0.25, 1.00, 0.34), (-0.1, 0.1, 0.8), (0.9, 0.0, 0.0), (0.9, -0.7, -0.3))),
    also(PUTT, hips=(0.02, 0.875, -0.05), cp=20.0, cy=19.0,
         rh=disc((0.10, 0.90, 0.28), (0.75, -0.2, 0.40), (0.15, 1, -0.1), (-0.9, -0.3, 0.2)),
         lh=hand((0.36, 1.00, 0.24), (0.1, -0.2, 0.9), (0.9, 0.2, 0.0), (0.9, -0.6, -0.5))),
    also(PUTT, hips=(0.03, 0.84, -0.09), hp=9.0, cp=26.0, cy=26.0,
         lf=(0.15, -0.10, 38.0, 4.0, 0.0),
         rh=disc((0.15, 0.79, 0.20), (0.85, -0.3, 0.25), (0.25, 1, -0.1), (-0.9, -0.2, 0.3)),
         lh=hand((0.45, 0.98, 0.12), (0.2, -0.4, 0.8), (0.9, 0.3, 0.0), (0.9, -0.5, -0.8)))]
PUTT_THROW = clip('Putt', [
    (0.0, PUTT_PULLS[2]),
    (0.067, also(PUTT, hips=(-0.02, 0.91, 0.05), hy=10.0, cp=13.0, cy=8.0,
                 lf=(0.15, -0.10, 34.0, 28.0, 0.0),
                 rh=disc((0.02, 1.02, 0.44), (0.5, 0.0, 0.8), (0.0, 1, -0.15), (-0.9, -0.6, 0.0)),
                 lh=hand((0.34, 1.02, 0.12), (0.2, -0.5, 0.6), (0.9, 0.3, 0.0), (0.9, -0.5, -0.6)))),
    (0.1, also(PUTT, hips=(-0.04, 0.925, 0.10), hy=6.0, cp=12.0, cy=0.0,
               lf=(0.15, -0.10, 30.0, 42.0, 0.0),
               rh=disc((0.0, 1.17, 0.66), (0.15, 0.1, 1.0), (0.0, 1, -0.2), (-0.8, -0.8, 0.0)),
               lh=hand((0.38, 1.00, 0.02), (0.3, -0.6, 0.2), (0.9, 0.3, 0.0), (0.9, -0.5, -0.8)))),
    (0.2, also(PUTT, hips=(-0.07, 0.945, 0.17), hy=2.0, hp=9.0, cp=12.0, cy=-10.0, cr=-3.0, head=(0.0, 0.0),
               lf=(0.15, -0.14, 22.0, 62.0, 0.07),
               rh=hand((-0.10, 1.44, 0.78), (-0.1, 0.25, 1.0), (-0.9, 0.5, 0.0), (-0.8, -0.8, 0.0)),
               lh=hand((0.46, 1.04, -0.10), (0.5, -0.5, -0.3), (0.6, 0.6, 0.0), (0.7, -0.4, -1.0)))),
    (0.55, also(PUTT, hips=(-0.08, 0.95, 0.19), hy=2.0, hp=10.0, cp=11.0, cy=-10.0, cr=-3.0, head=(0.0, 0.0),
                lf=(0.14, -0.18, 20.0, 66.0, 0.13),
                rh=hand((-0.10, 1.47, 0.80), (-0.1, 0.1, 1.0), (-0.9, 0.5, 0.0), (-0.8, -0.8, 0.0)),
                lh=hand((0.46, 1.06, -0.12), (0.5, -0.5, -0.3), (0.6, 0.6, 0.0), (0.7, -0.4, -1.0)))),
    (0.95, also(STAND, hips=(-0.03, 0.94, 0.12), hy=4.0, cp=6.0, head=(0.0, 0.0),
                rf=(-0.10, 0.26, 2.0, 0.0, 0.0), lf=(0.13, 0.02, 14.0, 12.0, 0.03),
                rh=((-0.24, -0.20, 0.30), (0.0, -0.5, 0.9), (-1.0, 0.0, 0.0), (-0.6, -0.4, -0.6)))),
    (1.2, also(STAND, hips=(0.03, 0.955, 0.04), rf=(-0.105, 0.19, -4.0, 10.0, 0.05))),
    (1.4, STAND)])

# ---------------------------------------------------------------- standing about

LEFT = also(STAND, hips=(0.045, 0.955, 0.0), hr=-3.0, cr=1.5, cy=3.0)
RIGHT = also(STAND, hips=(-0.045, 0.955, 0.0), hr=3.0, cr=-1.5, cy=-3.0)
IDLE = clip('Idle', [
    (0.0, LEFT), (1.1, also(LEFT, cp=3.5, head=(14.0, 1.0), hips=(0.047, 0.951, 0.0))),
    (2.4, also(STAND, cp=1.5, head=(4.0, 3.0))),
    (3.4, also(RIGHT, head=(-6.0, 3.0))), (4.4, also(RIGHT, cp=3.5, head=(-16.0, 0.0), hips=(-0.047, 0.951, 0.0))),
    (5.6, also(STAND, cp=1.5, head=(-2.0, 4.0))), (6.4, LEFT)])
HIP = ((0.235, -0.295, 0.075), (-0.75, -0.45, 0.50), (0.4, -0.2, 0.9), (1.0, 0.1, -0.75))
WAIT_HIP = clip('Hand on hip', [
    (0.0, also(RIGHT, lh=HIP, hips=(-0.06, 0.95, 0.0), hr=5.0, cr=-2.0, lf=(0.16, 0.20, 24.0, 0.0, 0.0))),
    (1.5, also(RIGHT, lh=HIP, hips=(-0.06, 0.946, 0.0), hr=5.0, cr=-2.0, cp=4.0, head=(18.0, 2.0), lf=(0.16, 0.20, 24.0, 0.0, 0.0))),
    (3.2, also(RIGHT, lh=HIP, hips=(-0.055, 0.95, 0.0), hr=4.0, cr=-2.0, head=(6.0, 5.0), lf=(0.16, 0.20, 24.0, 12.0, 0.0))),
    (3.6, also(RIGHT, lh=HIP, hips=(-0.055, 0.95, 0.0), hr=4.0, cr=-2.0, head=(0.0, 4.0), lf=(0.16, 0.20, 24.0, 0.0, 0.0))),
    (4.8, also(RIGHT, lh=HIP, hips=(-0.06, 0.95, 0.0), hr=5.0, cr=-2.0, lf=(0.16, 0.20, 24.0, 0.0, 0.0)))])


def turning(k, high=0.0):
    """The disc before the belly in both hands, turned `k` degrees."""
    a = math.radians(k)
    way = (math.cos(a) * 0.8 + 0.2, -0.05, math.sin(a) * 0.8 + 0.45)
    return dict(rh=((-0.13, -0.27 + high, 0.27), way, (0.0, 0.95, -0.35), (-0.9, -0.6, -0.2)),
                lh=((0.17, -0.28 + high, 0.31), (-0.8, 0.0, 0.5), (0.2, -0.5, 0.8), (0.9, -0.7, -0.2)))


WAIT_FLIP = clip('Turning the disc', [
    (0.0, also(LEFT, head=(0.0, 14.0), **turning(0))), (0.7, also(LEFT, head=(0.0, 18.0), **turning(34, 0.02))),
    (1.3, also(LEFT, head=(4.0, 18.0), **turning(-14))), (2.1, also(LEFT, head=(10.0, 4.0), **turning(20))),
    (3.2, also(LEFT, head=(4.0, 2.0), **turning(16))), (3.9, also(LEFT, head=(0.0, 16.0), **turning(-8, 0.02))), (4.6, also(LEFT, head=(0.0, 14.0), **turning(0)))])
FOLDED = dict(rh=((0.10, -0.07, 0.205), (0.95, 0.15, 0.10), (0.1, 0.1, 1.0), (-0.8, -0.9, 0.2)),
              lh=((-0.09, -0.115, 0.215), (-0.95, 0.15, 0.10), (-0.1, -0.1, 1.0), (0.8, -0.9, 0.2)))
WAIT_FOLD = clip('Arms folded', [
    (0.0, also(LEFT, cp=-1.0, **FOLDED)), (1.6, also(LEFT, cp=1.0, head=(-12.0, 1.0), **FOLDED)),
    (3.0, also(RIGHT, cp=-1.0, head=(-4.0, 3.0), **FOLDED)), (4.4, also(RIGHT, cp=1.0, head=(12.0, 1.0), **FOLDED)), (5.8, also(LEFT, cp=-1.0, **FOLDED))])
BROW = ((0.105, 0.285, 0.185), (-0.93, 0.10, -0.05), (0.0, 0.75, 0.65), (0.9, -0.6, 0.5))
WAIT_SHADE = clip('Shading the eyes', [
    (0.0, also(LEFT, lh=BROW, cp=-2.0, head=(0.0, -4.0))), (1.8, also(LEFT, lh=BROW, cp=-1.0, hips=(0.03, 0.955, 0.01), head=(0.0, -5.0))),
    (3.6, also(LEFT, lh=BROW, cp=-2.0, head=(0.0, -4.0)))])

# ---------------------------------------------------------------- going


def stride(u, leg, knee, arm, elbow, lean, bob, foot): return mc.stride(u, leg, knee, arm, elbow, lean, bob, foot)


def in_place(u):
    """Small steps on the spot, for turning."""
    t = {}
    out = STAND
    for k, x, ph in (('lf', 0.105, 0.0), ('rf', -0.105, 0.5)):
        up = max(math.sin(TAU * (u + ph)), 0.0)
        out = also(out, **{k: (x, 0.12, 8.0 if x > 0 else -8.0, 16.0 * up, 0.055 * up)})
    s = math.sin(TAU * u)
    return solve(also(out, hips=(-0.03 * s, 0.95, 0.0), hr=2.0 * s))


GOING = [('Step', 0.7, in_place),
         ('Walk', 1.0, lambda u: stride(u, 24, (6, 52), 20, 14, 4, 0.012, 14)),
         ('Run', 0.7, lambda u: stride(u, 36, (20, 74), 34, 66, 10, 0.028, 20))]

LUNGE = also(STAND, lf=(0.11, 0.42, 4.0, 0.0, 0.0), rf=(-0.11, 0.02, -6.0, 40.0, 0.0))
PICK = clip('Pick up', [
    (0.0, STAND),
    (0.27, also(STAND, hips=(0.02, 0.88, 0.14), cp=18.0, hp=8.0, head=(-4.0, 40.0), lf=(0.11, 0.36, 4.0, 6.0, 0.04), rf=(-0.11, 0.10, -6.0, 14.0, 0.0))),
    (0.6, also(LUNGE, hips=(0.0, 0.50, 0.24), hp=30.0, cp=58.0, cy=8.0, head=(-6.0, 52.0),
               rh=hand((-0.13, 0.17, 0.46), (0.1, -0.55, 0.85), (0.0, 0.9, 0.5), (-0.9, 0.2, -0.4)),
               lh=hand((0.17, 0.60, 0.50), (-0.2, -0.3, 0.9), (0.4, 0.9, 0.0), (0.9, 0.2, -0.4)))),
    (0.73, also(LUNGE, hips=(0.0, 0.51, 0.24), hp=30.0, cp=57.0, cy=8.0, head=(-6.0, 50.0),
                rh=hand((-0.13, 0.18, 0.46), (0.1, -0.45, 0.9), (0.0, 0.9, 0.4), (-0.9, 0.2, -0.4)),
                lh=hand((0.17, 0.60, 0.50), (-0.2, -0.3, 0.9), (0.4, 0.9, 0.0), (0.9, 0.2, -0.4)))),
    (1.2, also(STAND, hips=(0.02, 0.90, 0.13), cp=14.0, hp=6.0, head=(0.0, 22.0), lf=(0.11, 0.34, 4.0, 6.0, 0.04), rf=(-0.11, 0.10, -6.0, 6.0, 0.0),
               rh=((-0.18, -0.26, 0.28), (0.3, -0.3, 0.9), (-0.3, 0.9, 0.2), (-0.8, -0.4, -0.6)))),
    (1.5, STAND)])
TAKE = clip('Take from the basket', [
    (0.0, STAND),
    (0.4, also(STAND, hips=(0.0, 0.93, 0.06), cp=14.0, hp=6.0, head=(0.0, 34.0),
               rh=hand((-0.10, 1.12, 0.36), (0.0, -0.1, 1.0), (0.0, 1.0, 0.1), (-0.9, -0.5, -0.2)))),
    (0.7, also(STAND, hips=(0.0, 0.90, 0.10), cp=26.0, hp=12.0, cy=8.0, head=(0.0, 40.0), rf=(-0.105, 0.12, -8.0, 12.0, 0.0),
               rh=hand((-0.06, 0.88, 0.58), (0.05, -0.35, 1.0), (0.0, 1.0, 0.35), (-0.9, -0.1, -0.2)))),
    (0.85, also(STAND, hips=(0.0, 0.90, 0.10), cp=25.0, hp=12.0, cy=8.0, head=(0.0, 38.0), rf=(-0.105, 0.12, -8.0, 12.0, 0.0),
                rh=hand((-0.06, 0.90, 0.58), (0.05, -0.2, 1.0), (0.0, 1.0, 0.2), (-0.9, -0.1, -0.2)))),
    (1.2, also(STAND, hips=(0.0, 0.94, 0.04), cp=8.0, head=(0.0, 20.0), rh=((-0.17, -0.22, 0.30), (0.2, -0.1, 1.0), (-0.2, 1.0, 0.1), (-0.8, -0.5, -0.5)))),
    (1.6, STAND)])

# ---------------------------------------------------------------- what it does to them

FIST = (0.0, 1.0, 0.25)


def low(k, **more):
    """In the knees by k."""
    return also(STAND, **{'hips': (0.0, 0.965 - 0.22 * k, -0.05 * k), 'hp': 14.0 * k, 'cp': 2.0 + 20.0 * k, **more})


UP = dict(rh=((-0.24, 0.60, 0.06), (0.05, 1.0, 0.0), (-1.0, 0.0, 0.2), (-0.9, 0.0, -0.3)),
          lh=((0.24, 0.60, 0.06), (-0.05, 1.0, 0.0), (1.0, 0.0, 0.2), (0.9, 0.0, -0.3)))
BENT = dict(rh=((-0.27, -0.10, 0.24), (0.1, 0.7, 0.7), (-1.0, 0.0, 0.0), (-0.6, -0.9, -0.5)),
            lh=((0.27, -0.10, 0.24), (-0.1, 0.7, 0.7), (1.0, 0.0, 0.0), (0.6, -0.9, -0.5)))


def leap(high, **more):
    return also(STAND, **{'hips': (0.0, 0.965 + high, 0.0), 'cp': -6.0, 'head': (0.0, -16.0),
                          'lf': (0.12, 0.06, 8.0, 34.0, high), 'rf': (-0.12, 0.02, -8.0, 40.0, high + 0.04), **UP, **more})


JOY = clip('Joy', [
    (0.0, STAND), (0.2, low(0.7, **BENT)), (0.42, leap(0.30)), (0.62, low(0.45, head=(0.0, -8.0), **UP)), (0.72, low(0.6, head=(0.0, -4.0), **UP)),
    (0.95, leap(0.26, cy=14.0)), (1.15, low(0.5, head=(0.0, -6.0), **UP)),
    (1.35, also(STAND, cp=-4.0, head=(16.0, -10.0), **UP)),
    (1.6, low(0.35, cy=10.0, rh=((-0.20, -0.16, 0.26), FIST, (-1.0, 0.0, 0.0), (-0.7, -0.9, -0.6)), lh=UP['lh'])),
    (1.8, also(STAND, cp=-2.0, rh=((-0.22, 0.02, 0.34), FIST, (-1.0, 0.0, 0.0), (-0.7, -0.9, -0.2)), lh=UP['lh'])),
    (2.0, low(0.3, cy=8.0, rh=((-0.20, -0.17, 0.24), FIST, (-1.0, 0.0, 0.0), (-0.7, -0.9, -0.6)))),
    (2.6, STAND)])
PUMP = clip('Fist pump', [
    (0.0, STAND), (0.25, also(STAND, cp=-3.0, cy=-10.0, head=(0.0, -4.0), rh=((-0.20, 0.10, 0.34), FIST, (-1.0, 0.0, 0.0), (-0.7, -0.9, 0.0)))),
    (0.45, low(0.45, cy=12.0, lf=(0.11, 0.12, 8.0, 0.0, 0.0), rh=((-0.20, -0.20, 0.22), FIST, (-1.0, 0.0, 0.0), (-0.6, -0.9, -0.7)),
               lh=((0.26, -0.22, 0.20), (-0.2, -0.2, 0.9), (1.0, 0.2, 0.0), (0.7, -0.5, -0.8)))),
    (0.62, low(0.25, cy=10.0, rh=((-0.20, -0.14, 0.26), FIST, (-1.0, 0.0, 0.0), (-0.6, -0.9, -0.7)))),
    (0.8, low(0.4, cy=12.0, rh=((-0.20, -0.21, 0.21), FIST, (-1.0, 0.0, 0.0), (-0.6, -0.9, -0.7)))),
    (1.1, low(0.12, cy=6.0, head=(8.0, -4.0), rh=((-0.21, -0.18, 0.24), FIST, (-1.0, 0.0, 0.0), (-0.6, -0.9, -0.7)))),
    (1.6, STAND)])
NOD = clip('Nod', [
    (0.0, STAND), (0.25, also(STAND, head=(0.0, 18.0), rh=((-0.24, -0.22, 0.24), (0.1, 0.4, 0.9), (-1.0, 0.0, 0.0), (-0.6, -0.8, -0.8)))),
    (0.45, also(STAND, head=(0.0, 0.0), rh=((-0.24, -0.19, 0.25), (0.1, 0.6, 0.8), (-1.0, 0.0, 0.0), (-0.6, -0.8, -0.8)))),
    (0.68, also(STAND, head=(0.0, 14.0), rh=((-0.24, -0.23, 0.22), (0.1, 0.3, 0.9), (-1.0, 0.0, 0.0), (-0.6, -0.8, -0.8)))), (0.9, also(STAND, head=(0.0, 0.0))), (1.2, STAND)])
APART = dict(rh=((-0.16, -0.06, 0.32), (0.35, 0.5, 0.7), (-1.0, 0.0, 0.3), (-0.8, -0.9, -0.3)), lh=((0.16, -0.06, 0.32), (-0.35, 0.5, 0.7), (1.0, 0.0, 0.3), (0.8, -0.9, -0.3)))
CLAPPED = dict(rh=((-0.045, -0.05, 0.33), (0.15, 0.6, 0.75), (-1.0, 0.0, 0.1), (-0.8, -0.9, -0.3)), lh=((0.045, -0.05, 0.33), (-0.15, 0.6, 0.75), (1.0, 0.0, 0.1), (0.8, -0.9, -0.3)))
CLAP = clip('Clap', [(0.0, STAND), (0.3, also(STAND, head=(0.0, -2.0), **APART))]
            + [(0.4 + 0.12 * i, also(STAND, head=(0.0, -2.0 + (i % 4)), **(APART if i % 2 else CLAPPED))) for i in range(12)] + [(2.2, STAND)])
SLUMPED = dict(cp=17.0, hp=4.0, head=(0.0, 36.0), hips=(0.0, 0.945, -0.02),
               rh=((-0.24, -0.40, 0.10), (0.05, -1.0, 0.1), (-1.0, 0.0, 0.0), (-0.4, 0.0, -1.0)), lh=((0.24, -0.40, 0.10), (-0.05, -1.0, 0.1), (1.0, 0.0, 0.0), (0.4, 0.0, -1.0)))
SLUMP = clip('Slump', [
    (0.0, STAND), (0.25, also(STAND, cp=-5.0, head=(0.0, -12.0))), (0.75, also(STAND, **SLUMPED)), (1.1, also(STAND, **{**SLUMPED, 'head': (16.0, 34.0)})),
    (1.4, also(STAND, **{**SLUMPED, 'head': (-16.0, 34.0)})), (1.7, also(STAND, **{**SLUMPED, 'head': (8.0, 32.0)})), (2.4, STAND)])
RAGE = clip('Rage', [
    (0.0, STAND), (0.25, also(STAND, cp=-10.0, head=(0.0, -22.0), rh=((-0.24, 0.42, 0.10), (0.1, 0.8, 0.2), (-1.0, 0.0, 0.0), (-0.9, -0.2, 0.0)),
                              lh=((0.27, -0.14, 0.24), (-0.1, 0.4, 0.8), (1.0, 0.0, 0.0), (0.6, -0.9, -0.5)))),
    (0.48, low(0.55, cp=34.0, head=(0.0, 30.0), rh=((-0.20, -0.36, 0.26), (0.1, -0.9, 0.5), (-1.0, 0.0, 0.0), (-0.9, -0.1, -0.5)),
               lh=((0.30, -0.26, -0.04), (0.1, -0.8, -0.3), (1.0, 0.0, 0.0), (0.7, 0.0, -1.0)))),
    (0.75, also(STAND, hips=(0.04, 0.94, 0.0), cp=8.0, head=(-6.0, 26.0), rf=(-0.11, 0.22, -8.0, 0.0, 0.20), **BENT)),
    (0.9, also(STAND, hips=(0.0, 0.92, 0.02), cp=16.0, head=(-6.0, 32.0), rf=(-0.11, 0.18, -8.0, 0.0, 0.0), **BENT)),
    (1.2, also(STAND, cy=26.0, hy=10.0, cp=4.0, head=(48.0, 10.0), lh=HIP, rh=((-0.30, -0.36, 0.0), (0.0, -1.0, 0.0), (-1.0, 0.0, 0.0), (-0.5, 0.0, -1.0)))),
    (1.7, also(STAND, cy=14.0, hy=6.0, cp=6.0, head=(30.0, 22.0), lh=HIP)), (2.3, STAND)])
ON_HEAD = dict(rh=((-0.16, 0.375, 0.02), (0.75, 0.45, -0.15), (-0.3, 0.8, 0.0), (-1.0, 0.2, 0.35)), lh=((0.16, 0.375, 0.02), (-0.75, 0.45, -0.15), (0.3, 0.8, 0.0), (1.0, 0.2, 0.35)))
HEAD_HANDS = clip('Hands on head', [
    (0.0, STAND), (0.4, also(STAND, cp=-9.0, head=(0.0, -14.0), hips=(0.0, 0.95, 0.03), **ON_HEAD)), (1.1, also(STAND, cp=-6.0, head=(10.0, -6.0), hips=(0.0, 0.95, 0.03), **ON_HEAD)),
    (1.6, also(STAND, cp=8.0, head=(0.0, 24.0), **ON_HEAD)), (1.95, also(STAND, cp=12.0, head=(0.0, 30.0), rh=((-0.25, -0.30, 0.16), (0.0, -0.9, 0.4), (-1.0, 0.0, 0.0), (-0.6, 0.0, -1.0)),
                                                                     lh=((0.25, -0.30, 0.16), (0.0, -0.9, 0.4), (1.0, 0.0, 0.0), (0.6, 0.0, -1.0)))), (2.5, STAND)])
KNEES = dict(hips=(0.0, 0.76, -0.17), hp=30.0, cp=46.0,
             rh=hand((-0.17, 0.60, 0.20), (0.2, -0.6, 0.7), (-0.5, 0.6, 0.6), (-0.9, 0.2, -0.5)), lh=hand((0.17, 0.60, 0.20), (-0.2, -0.6, 0.7), (0.5, 0.6, 0.6), (0.9, 0.2, -0.5)))
SO_CLOSE = clip('So close', [
    (0.0, STAND), (0.22, also(STAND, cp=-8.0, head=(0.0, -10.0), **BENT)), (0.6, also(STAND, head=(0.0, 4.0), **KNEES)), (1.0, also(STAND, head=(0.0, 44.0), **KNEES)),
    (1.3, also(STAND, head=(10.0, 46.0), **KNEES)), (1.55, also(STAND, head=(-8.0, 40.0), **KNEES)), (2.3, STAND)])
WINCE = clip('Wince', [
    (0.0, STAND), (0.13, low(0.25, cr=7.0, cy=-12.0, head=(-30.0, 20.0), **BENT)), (0.4, low(0.18, cr=6.0, cy=-10.0, head=(-26.0, 18.0), **BENT)),
    (0.7, also(STAND, head=(0.0, 8.0), lh=((0.30, -0.18, 0.24), (0.4, 0.1, 0.9), (0.2, -1.0, 0.0), (0.6, -0.9, -0.6)))), (1.1, STAND)])
SHRUG = clip('Shrug', [
    (0.0, STAND), (0.3, also(STAND, cp=-1.0, head=(8.0, 2.0), rh=((-0.36, -0.13, 0.22), (-0.7, 0.1, 0.6), (0.2, -1.0, 0.2), (-0.3, -1.0, -0.4)),
                             lh=((0.36, -0.13, 0.22), (0.7, 0.1, 0.6), (-0.2, -1.0, 0.2), (0.3, -1.0, -0.4)))),
    (0.75, also(STAND, cp=1.0, head=(-10.0, 6.0), rh=((-0.35, -0.15, 0.22), (-0.7, 0.0, 0.6), (0.2, -1.0, 0.2), (-0.3, -1.0, -0.4)),
                lh=((0.35, -0.15, 0.22), (0.7, 0.0, 0.6), (-0.2, -1.0, 0.2), (0.3, -1.0, -0.4)))), (1.3, STAND)])
BRIM = ((0.115, 0.30, 0.205), (-0.75, 0.25, 0.15), (0.3, 0.2, 0.9), (0.95, -0.6, 0.4))
TIP = clip('Tip of the cap', [
    (0.0, STAND), (0.45, also(STAND, lh=BRIM)), (0.75, also(STAND, lh=((0.115, 0.275, 0.235), *BRIM[1:]), cp=8.0, head=(0.0, 20.0))),
    (1.05, also(STAND, lh=BRIM, head=(0.0, 0.0))), (1.6, STAND)])

# What is added to whatever else they do: how they hold themselves, and a lean to help the disc along
HELD = [still('Upright', STAND), still('Downcast', also(STAND, **{k: SLUMPED[k] for k in ('cp', 'hp')}, head=(0.0, 26.0))),
        still('Proud', also(STAND, cp=-5.0, head=(0.0, -4.0))),
        still('Lean left', also(STAND, cr=20.0, cy=0.0, head=(0.0, 2.0))), still('Lean right', also(STAND, cr=-20.0, head=(0.0, 2.0)))]


def turned_only(c):
    """A held pose's back and head alone: the rest as it stands."""
    keep = ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head')
    base, own = solve(unflat(flat(STAND))), c[2](0.0)
    row = [own[j] if n in keep else base[j] for j, n in enumerate(mc.NAMES)]
    return (c[0], c[1], lambda u: row)


CLIPS = ([IDLE, *GOING, WAIT_HIP, WAIT_FLIP, WAIT_FOLD, WAIT_SHADE, PICK, TAKE]
         + run_clips('Backhand run', back_run) + run_clips('Forehand run', fore_run())
         + [still('Backhand pull %d' % i, p) for i, p in enumerate(BACK_PULLS)]
         + [still('Forehand pull %d' % i, p) for i, p in enumerate(FORE_PULLS)]
         + [still('Putt pull %d' % i, p) for i, p in enumerate(PUTT_PULLS)]
         + [BACK_DRIVE, BACK_THROW, FORE_DRIVE, FORE_THROW, PUTT_THROW]
         + [JOY, PUMP, NOD, CLAP, SLUMP, RAGE, HEAD_HANDS, SO_CLOSE, WINCE, SHRUG, TIP]
         + [turned_only(c) for c in HELD])


def write(path):
    """The skeleton and all clips, and no mesh."""
    from make_test_glbs import Glb
    import struct
    g = Glb()
    nodes = []
    for j, n in enumerate(mc.NAMES):
        node = {'name': n, 'translation': list(mc.REST[j][0]), 'rotation': list(mc.REST[j][1])}
        kids = [k for k in range(len(mc.NAMES)) if mc.PARENT[k] == j]
        if kids:
            node['children'] = kids
        nodes.append(node)
    anims = []
    for c in CLIPS:
        n = max(round(c[1] * mc.RATE), 1)
        rows = [c[2](f / n) for f in range(n + 1)]
        times = g.floats([(f / mc.RATE,) for f in range(n + 1)], 'SCALAR', True)
        samplers, channels = [], []
        for j in range(len(mc.NAMES)):
            for what, i, typ in ([('translation', 0, 'VEC3')] if j == 0 else []) + [('rotation', 1, 'VEC4')]:
                keys = [r[j][i] for r in rows]
                samplers.append({'input': times, 'output': g.floats(keys, typ)})
                channels.append({'sampler': len(samplers) - 1, 'target': {'node': j, 'path': what}})
        anims.append({'name': c[0], 'samplers': samplers, 'channels': channels})
    ibm = g.accessor(g.view(b''.join(struct.pack('<16f', *mc.columns(m)) for m in mc.bind_matrices())), 5126, len(mc.NAMES), 'MAT4')
    g.write(path, {'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes, 'animations': anims,
                   'skins': [{'joints': list(range(len(mc.NAMES))), 'inverseBindMatrices': ibm, 'skeleton': 0}]})


if __name__ == '__main__':
    print(len(CLIPS), 'clips')
