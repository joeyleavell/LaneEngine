# Parade's assets and scenes, generated: nothing here comes from anyone's model or motion data.
#
#   python samples/games/parade/tools/make_assets.py
#
# Writes (all committed):
#   assets/figure.glb       the figure of tools/assetc/make_character.py with the clips a character
#                           needs to be steered: Idle, Walk, Run, Back, Left, Right, Jump, Fall,
#                           Land, Wave, Aim, Aim up, Aim down, Reload, Strike (which goes 0.9 m ahead)
#                           and Up from the back and front, for who has fallen
#   assets/brute.glb        someone built otherwise: short legs, long thick arms that hang at rest,
#                           bones with other names and other axes, and no clips. It plays figure.glb's
#   assets/step.wav, hit.wav   a foot down, and a strike that lands
#   assets/yard.glb         a checkered floor, steps, a ramp, a platform, curbs, a gun: a mesh each
#   scenes/parade.lscene    the yard, a player and a few others
#   scenes/crowd.lscene     a wide floor, the player and a thousand
import json, math, os, random, struct, sys, wave as wav

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(GAME)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'assetc'))
import make_character as mc
from make_character import axis, qmul, slerp, down, pose, stride, idle, wave
from make_test_glbs import Glb

TAU = 2 * math.pi


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def merge(base, over, k):
    """Turns `over` on top of `base` by k."""
    none = (0.0, 0.0, 0.0, 1.0)
    out = dict(base)
    for n in over:
        out[n] = slerp(base.get(n, none), over[n], k)
    return out


# ---------------------------------------------------------------- motion


def sidestep(u, way):
    """A cycle to the figure's left (way 1) or right (-1): the leg on that side leads at 0."""
    t = {}
    for side, k in (('Left', 1), ('Right', -1)):
        a = TAU * (u + (0.0 if k == 1 else 0.5))
        out = 13 * math.cos(a) * way                # degrees to the left
        lift = max(math.sin(a + math.pi), 0.0) ** 1.5
        t[side + 'UpLeg'] = qmul(axis(0, 0, 1, out + 5 * k), axis(1, 0, 0, -(9 + 20 * lift)))
        t[side + 'Leg'] = axis(1, 0, 0, 16 + 38 * lift)
        t[side + 'Foot'] = qmul(axis(1, 0, 0, -7 - 14 * lift), axis(0, 0, 1, -out - 5 * k))
        t.update(down(side, 4 * math.cos(a), 16, 26))
    a = TAU * u
    t['Hips'] = axis(0, 0, 1, 2 * math.sin(a) * way)
    t['Spine'] = axis(1, 0, 0, 4)
    return pose(t, (0.0, -0.012 + 0.01 * math.cos(2 * a), 0))


def crouch(k):
    """Knees bent by k (0..1), weight over the feet."""
    t = {'Spine': axis(1, 0, 0, 24 * k), 'Head': axis(1, 0, 0, -12 * k)}
    for side in ('Left', 'Right'):
        t[side + 'UpLeg'] = axis(1, 0, 0, -48 * k)
        t[side + 'Leg'] = axis(1, 0, 0, 88 * k)
        t[side + 'Foot'] = axis(1, 0, 0, -40 * k)
        t.update(down(side, -30 * k, 12, 20 + 30 * k))
    return t, (0, -0.235 * k * (0.35 + 0.65 * k), 0.0)


def airborne(sway):
    t = {'Spine': axis(1, 0, 0, 8), 'Head': axis(1, 0, 0, 6)}
    for side, k in (('Left', 1), ('Right', -1)):
        t[side + 'UpLeg'] = axis(1, 0, 0, -(34 if k == 1 else 8) + 3 * sway)
        t[side + 'Leg'] = axis(1, 0, 0, (52 if k == 1 else 34) - 4 * sway)
        t[side + 'Foot'] = axis(1, 0, 0, 22)
        t.update(down(side, 14 * k, 52 + 5 * sway, 34))
    return t


def jump(u):
    bend, hips = crouch(0.55 * (1 - smooth(u / 0.45)))
    return pose(merge(bend, airborne(0.0), smooth(u / 0.9)), hips)


def fall(u): return pose(airborne(math.sin(TAU * u)))


def land(u):
    k = smooth(u / 0.25) * (1 - smooth((u - 0.25) / 0.75))
    bend, hips = crouch(0.75 * k)
    return pose(merge(airborne(0.0), bend, smooth(u / 0.2)), hips)


def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def turned(turns):
    """Where `turns` take every joint: how it is turned from the T-pose, and its place."""
    turn, place = {}, {}
    for j, n in enumerate(mc.NAMES):
        p = mc.JOINTS[j][1]
        d = turns.get(n, (0.0, 0.0, 0.0, 1.0))
        turn[n] = qmul(turn[p], d) if p else d
        place[n] = mc.add(place[p], mc.qrot(turn[p], mc.sub(mc.PLACE[j], mc.PLACE[mc.PARENT[j]]))) if p else mc.PLACE[j]
    return turn, place


def arc(a, b):
    """The shortest turn that takes direction a to b."""
    a, b = mc.unit(a), mc.unit(b)
    return mc.unit((*cross(a, b), 1.0 + mc.dot(a, b)))


def arm_to(turns, side, hand, pole):
    """`turns` with this arm bent so that its hand's joint is at `hand`, the elbow toward `pole`."""
    turn, place = turned(turns)
    s = place[side + 'Arm']
    upper, lower = 0.28, 0.25                       # as JOINTS has them
    way = mc.sub(hand, s)
    d = min(mc.length(way), upper + lower - 0.001)
    way = mc.unit(way)
    k = (upper * upper + d * d - lower * lower) / (2 * d)
    out = mc.unit(mc.sub(pole, mc.mul(way, mc.dot(pole, way))))
    elbow = mc.add(s, mc.add(mc.mul(way, k), mc.mul(out, math.sqrt(max(upper * upper - k * k, 0.0)))))
    rest = (1.0 if side == 'Left' else -1.0, 0.0, 0.0)
    a = arc(rest, mc.sub(elbow, s))
    b = arc(rest, mc.sub(mc.add(s, mc.mul(way, d)), elbow))
    out = dict(turns)
    out[side + 'Arm'] = qmul(mc.qconj(turn[side + 'Shoulder']), a)
    out[side + 'ForeArm'] = qmul(mc.qconj(a), b)
    return out


# The left shoulder ahead, a long gun at the right one. The left hand is only near it: figure.lanim's
# "Hold" puts it on the gun's Grip.
STANCE = arm_to(arm_to(
    {'Spine1': axis(0, 1, 0, -12), 'Spine2': axis(0, 1, 0, -16), 'Head': axis(0, 1, 0, 28)},
    'Right', (-0.10, 1.31, 0.17), (-0.7, -1.0, 0.0)), 'Left', (0.04, 1.27, 0.40), (0.5, -1.0, 0.0))


def aim_turns(pitch, breath=0.0):
    """The stance, the arms and what they hold `pitch` degrees up."""
    t = dict(STANCE)
    up = axis(1, 0, 0, -pitch * 0.8 + breath)
    for n in ('Spine1', 'Spine2'):
        t[n] = qmul(axis(1, 0, 0, -pitch * 0.1), t[n])
    t['Head'] = qmul(t['Head'], axis(1, 0, 0, -pitch * 0.55))
    # (about the body's own side to side, whichever way the chest is turned)
    chest = turned({n: STANCE[n] for n in ('Spine1', 'Spine2')})[0]['Spine2']
    for n in ('LeftArm', 'RightArm'):
        t[n] = qmul(qmul(qmul(mc.qconj(chest), up), chest), t[n])
    return t


def gun_in_hand():
    """Where the gun is on the RightHand joint, so that it points ahead in the stance."""
    turn, place = turned(STANCE)
    hand = qmul(turn['RightHand'], mc.TURN[mc.NAMES.index('RightHand')])
    fist = mc.qrot(turn['RightHand'], (-0.07, -0.01, 0.0))
    back = mc.qconj(hand)
    return mc.qrot(back, fist), back


GRIP = (0.045, -0.045, 0.24)                       # the left wrist, from the gun's handle
# The gun's boxes: half sizes and centres, from its handle, the barrel along z.
GUN = [((0.018, 0.034, 0.19), (0.0, 0.055, 0.06)), ((0.009, 0.009, 0.15), (0.0, 0.065, 0.39)),
       ((0.014, 0.045, 0.09), (0.0, 0.02, -0.21)), ((0.013, 0.05, 0.020), (0.0, -0.02, 0.0)),
       ((0.022, 0.020, 0.085), (0.0, 0.025, 0.30))]


def aim(u): return pose(aim_turns(0.0, 0.8 * math.sin(TAU * u)))
def aim_at(pitch): return lambda u: pose(aim_turns(pitch))


def reload(u):
    """The left hand goes to the hip and back while the right one tips."""
    away = smooth(u / 0.3) * (1 - smooth((u - 0.65) / 0.3))
    t = merge(aim_turns(0.0), down('Left', -12, 14, 62), away)
    t['RightForeArm'] = qmul(t['RightForeArm'], axis(0, 1, 0, 24 * away))
    t['Head'] = qmul(t['Head'], axis(1, 0, 0, 16 * away))
    return pose(t)


def strike(u):
    """A lunge: a step ahead with the left foot, a punch with the right hand at 0.45, the right foot after it."""
    go = smooth(u / 0.45)
    back = smooth((u - 0.6) / 0.4)
    k = go * (1 - back)
    t = {}
    left = max(math.sin(math.pi * min(u / 0.45, 1.0)), 0.0)
    right = max(math.sin(math.pi * max((u - 0.6) / 0.4, 0.0)), 0.0)
    t['LeftUpLeg'] = axis(1, 0, 0, -34 * k - 26 * left)
    t['LeftLeg'] = axis(1, 0, 0, 36 * k + 44 * left)
    t['LeftFoot'] = axis(1, 0, 0, -4 * k)
    t['RightUpLeg'] = axis(1, 0, 0, 30 * k - 20 * right)
    t['RightLeg'] = axis(1, 0, 0, 10 * k + 44 * right)
    t['RightFoot'] = axis(1, 0, 0, 12 * k)
    wind = smooth(u / 0.2) * (1 - smooth((u - 0.25) / 0.2))
    out = smooth((u - 0.25) / 0.2) * (1 - back)
    t['Spine'] = qmul(axis(0, 1, 0, -22 * wind + 26 * out), axis(1, 0, 0, 12 * k))
    t['Spine2'] = axis(0, 1, 0, -14 * wind + 18 * out)
    t['Head'] = axis(0, 1, 0, 28 * wind - 36 * out)
    t.update(down('Left', 24 * k, 14, 14 + 74 * max(wind, out)))
    guard = down('Right', -26 * wind, 14, 14 + 90 * wind)
    t = merge(dict(t, **guard), {'RightArm': axis(0, 1, 0, 82), 'RightForeArm': axis(0, 1, 0, 4)}, out)
    return pose(t, (0, -0.10 * k, 0.9 * (0.62 * go + 0.38 * back)))


def limb_to(turns, names, at, pole):
    """`turns` with a limb of two bones (its upper, lower and end joint) bent so that its end is at `at`, from
    the unmoved hips; the middle one toward `pole`."""
    turn, place = turned(turns)
    upper, lower, end = (mc.NAMES.index(n) for n in names)
    r1, r2 = mc.sub(mc.PLACE[lower], mc.PLACE[upper]), mc.sub(mc.PLACE[end], mc.PLACE[lower])
    l1, l2 = mc.length(r1), mc.length(r2)
    way = mc.sub(at, place[names[0]])
    d = max(min(mc.length(way), l1 + l2 - 0.0005), 0.05)
    way = mc.unit(way)
    k = (l1 * l1 + d * d - l2 * l2) / (2 * d)
    out = mc.unit(mc.sub(pole, mc.mul(way, mc.dot(pole, way))))
    middle = mc.add(mc.mul(way, k), mc.mul(out, math.sqrt(max(l1 * l1 - k * k, 0.0))))
    a, b = arc(r1, middle), arc(r2, mc.sub(mc.mul(way, d), middle))
    t = dict(turns)
    t[names[0]] = qmul(mc.qconj(turn[mc.NAMES[mc.PARENT[upper]]]), a)
    t[names[1]] = qmul(mc.qconj(a), b)
    return t


def rising(keys):
    """A clip of someone getting up: at each key when, the hips' height and place ahead, how they lean, turns,
    where each ankle is (height, ahead) and how its foot points down, the knees' way, and where the hands
    are on the floor (aside, height, ahead), or None. The limbs are solved in between, so what is on the
    floor stays on it."""
    def mix(a, b, k): return a + (b - a) * k

    def at(u):
        for a, b in zip(keys, keys[1:]):
            if u <= b['u'] + 1e-9:
                break
        k = smooth((u - a['u']) / (b['u'] - a['u']))
        none = (0.0, 0.0, 0.0, 1.0)
        names = set(a['turns']) | set(b['turns'])
        t = {n: mc.slerp(a['turns'].get(n, none), b['turns'].get(n, none), k) for n in names}
        t['Hips'] = axis(1, 0, 0, mix(a['lean'], b['lean'], k))
        up, ahead = mix(a['hips'][0], b['hips'][0], k), mix(a['hips'][1], b['hips'][1], k)
        moved = (0.0, up - 0.98, ahead)
        held = [1.0 if key['hands'] else 0.0 for key in (a, b)]
        hold = mix(held[0], held[1], k)
        for i, (side, x) in enumerate((('Left', 1), ('Right', -1))):
            p, q = a['feet'][i], b['feet'][i]
            ankle = (0.10 * x, mix(p[0], q[0], k), mix(p[1], q[1], k))
            pole = tuple(mix(m, n, k) for m, n in zip(a['knees'], b['knees']))
            t = limb_to(t, (side + 'UpLeg', side + 'Leg', side + 'Foot'), mc.sub(ankle, moved), pole)
            t[side + 'Foot'] = qmul(mc.qconj(turned(t)[0][side + 'Leg']), axis(1, 0, 0, mix(p[2], q[2], k)))
            if hold > 0.0:
                h, j = a['hands'] or b['hands'], b['hands'] or a['hands']
                hand = (mix(h[0], j[0], k) * x, mix(h[1], j[1], k), mix(h[2], j[2], k))
                free = {n: t.get(side + n, none) for n in ('Arm', 'ForeArm')}
                t = limb_to(t, (side + 'Arm', side + 'ForeArm', side + 'Hand'), mc.sub(hand, moved), (x, 0.6, -0.4))
                for n, f in free.items():
                    t[side + n] = mc.slerp(f, t[side + n], hold)
        return pose(t, moved)
    return at


def key(u, hips, lean, feet, knees=(0, 1, 1), hands=None, head=0, back=0, arms=(0, 9, 14)):
    t = dict(down('Left', *arms), **down('Right', *arms))
    t.update({'Head': axis(1, 0, 0, head), 'Spine': axis(1, 0, 0, back * 0.6), 'Spine1': axis(1, 0, 0, back * 0.4)})
    return dict(u=u, hips=hips, lean=lean, feet=feet, knees=knees, hands=hands, turns=t)


FLAT = (0.09, -0.01, 0)                            # an ankle of one who stands
# On the back, the feet ahead: sits up on the hands, draws the feet in, comes over them, stands. The hips
# begin 0.35 m behind where they end (parade.lane's BACK).
UP_BACK = rising([
    key(0.0, (0.125, -0.35), -88, [(0.09, 0.53, -65)] * 2, arms=(8, 26, 20)),
    key(0.32, (0.14, -0.33), -26, [(0.09, 0.16, 0), (0.09, 0.24, 0)], hands=(0.30, 0.05, -0.52), back=34, head=8),
    key(0.62, (0.40, -0.12), 26, [(0.09, 0.0, 0), (0.09, 0.03, 0)], back=38, head=-24, arms=(52, 16, 40)),
    key(1.0, (0.98, 0.0), 0, [FLAT] * 2)])
# On the front, the head ahead: pushes up onto hands and knees, brings one foot under, then the other.
UP_FRONT = rising([
    key(0.0, (0.125, 0.0), 88, [(0.10, -0.88, 140)] * 2, knees=(0, -1, 0.5), hands=(0.36, 0.05, 0.34), head=-8),
    key(0.17, (0.30, -0.01), 85, [(0.09, -0.82, 138)] * 2, knees=(0, -1, 0.8), hands=(0.28, 0.05, 0.40), head=-26),
    key(0.34, (0.54, -0.02), 80, [(0.09, -0.46, 135)] * 2, knees=(0, -1, 1), hands=(0.22, 0.06, 0.44), head=-34),
    key(0.50, (0.54, -0.08), 66, [(0.17, -0.16, 25), (0.13, -0.46, 110)], knees=(0, -0.2, 1), hands=(0.22, 0.06, 0.40), head=-34),
    key(0.64, (0.58, -0.12), 38, [FLAT, (0.16, -0.42, 60)], knees=(0, 0.2, 1), back=26, head=-28, arms=(56, 14, 24)),
    key(0.80, (0.74, -0.06), 22, [FLAT, (0.15, -0.16, 25)], knees=(0, 0.2, 1), back=18, head=-16, arms=(26, 12, 20)),
    key(1.0, (0.98, 0.0), 0, [FLAT] * 2, knees=(0, 0.2, 1))])


CLIPS = [
    mc.CLIPS[0], mc.CLIPS[1], mc.CLIPS[2],
    ('Back', 1.0, lambda u: stride(1.0 - u, 19, (8, 44), 15, 16, -2, 0.010, 8)),
    ('Left', 0.8, lambda u: sidestep(u, 1)),
    ('Right', 0.8, lambda u: sidestep(u, -1)),
    ('Jump', 0.4, jump), ('Fall', 1.0, fall), ('Land', 0.4, land),
    mc.CLIPS[3],
    ('Aim', 3.0, aim), ('Aim up', 0.1, aim_at(55)), ('Aim down', 0.1, aim_at(-55)),
    ('Reload', 1.6, reload),
    ('Strike', 0.8, strike),
    ('Up from the back', 1.7, UP_BACK), ('Up from the front', 1.6, UP_FRONT),
]

# ---------------------------------------------------------------- the brute

HANG = 48.0                                        # degrees its arms hang down at rest


def brute():
    """Its joints (name, parent, place) and shapes, as make_character has the figure's."""
    s, c = math.sin(math.radians(HANG)), math.cos(math.radians(HANG))
    joints = [
        ('pelvis', None, (0, 0.72, 0)), ('spine_01', 'pelvis', (0, 0.86, -0.01)), ('spine_02', 'spine_01', (0, 1.06, -0.015)),
        ('neck_01', 'spine_02', (0, 1.36, 0.02)), ('head', 'neck_01', (0, 1.43, 0.045))]
    shapes = [
        ('pelvis', (0.07, 0.70, 0), (-0.07, 0.70, 0), 0.145, 0.145, 2),
        ('spine_01', (0, 0.80, 0.015), (0, 0.94, 0.02), 0.185, 0.19, 1),
        ('spine_02', (0.12, 1.18, 0.0), (-0.12, 1.18, 0.0), 0.175, 0.175, 1),
        ('neck_01', (0, 1.32, 0.015), (0, 1.42, 0.03), 0.080, 0.075, 0),
        ('head', (0, 1.48, 0.055), (0, 1.55, 0.05), 0.092, 0.095, 0),
        ('head', (0, 1.485, 0.145), (0, 1.505, 0.15), 0.018, 0.013, 0)]
    for side, k in (('_l', 1), ('_r', -1)):
        def out(far): return (0.27 * k + c * far * k, 1.26 - s * far, 0.0)     # along the arm
        joints += [
            ('clavicle' + side, 'spine_02', (0.06 * k, 1.28, 0)), ('upperarm' + side, 'clavicle' + side, out(0)),
            ('lowerarm' + side, 'upperarm' + side, out(0.33)), ('hand' + side, 'lowerarm' + side, out(0.64)),
            ('thigh' + side, 'pelvis', (0.13 * k, 0.68, 0)), ('calf' + side, 'thigh' + side, (0.14 * k, 0.40, 0.012)),
            ('foot' + side, 'calf' + side, (0.14 * k, 0.11, -0.01)), ('ball' + side, 'foot' + side, (0.145 * k, 0.035, 0.14))]
        shapes += [
            ('clavicle' + side, (0.08 * k, 1.25, 0), (0.24 * k, 1.25, 0), 0.105, 0.095, 1),
            ('upperarm' + side, out(0.0), out(0.31), 0.088, 0.066, 1), ('lowerarm' + side, out(0.33), out(0.62), 0.072, 0.050, 0),
            ('hand' + side, out(0.67), out(0.79), 0.054, 0.034, 0),
            ('thigh' + side, (0.13 * k, 0.67, 0), (0.14 * k, 0.42, 0.012), 0.115, 0.082, 2),
            ('calf' + side, (0.14 * k, 0.40, 0.012), (0.14 * k, 0.14, -0.01), 0.080, 0.052, 2),
            ('foot' + side, (0.14 * k, 0.062, -0.03), (0.145 * k, 0.050, 0.12), 0.054, 0.050, 3),
            ('ball' + side, (0.145 * k, 0.046, 0.13), (0.145 * k, 0.040, 0.18), 0.046, 0.038, 3)]
    return joints, shapes


def bone_axes(joints):
    """Its bones have x along them, to the next joint."""
    turn = []
    for n, p, at in joints:
        kids = [k for k in joints if k[1] == n]
        way = mc.sub(kids[-1 if n == 'pelvis' else 0][2], at) if kids else None
        if way is None:                            # (as the bone before it)
            way = mc.sub(at, next(k for k in joints if k[0] == p)[2])
        if n == 'pelvis':
            way = (0.0, 1.0, 0.0)
        turn.append(arc((1.0, 0.0, 0.0), way))
    return turn


def write_brute(path):
    had = {k: getattr(mc, k) for k in ('JOINTS', 'NAMES', 'PARENT', 'PLACE', 'TURN', 'REST', 'SHAPES', 'MATERIALS')}
    mc.JOINTS, mc.SHAPES = brute()
    mc.NAMES = [j[0] for j in mc.JOINTS]
    mc.PARENT = [mc.NAMES.index(j[1]) if j[1] else None for j in mc.JOINTS]
    mc.PLACE = [j[2] for j in mc.JOINTS]
    mc.TURN = bone_axes(mc.JOINTS)
    mc.REST = [mc.local_rest(j) for j in range(len(mc.JOINTS))]
    mc.MATERIALS = BRUTE_COLORS
    mc.write_character(path, 0.045, [], '')   # (a thousand fit the renderer: under 2,097 vertices)
    for k, v in had.items():
        setattr(mc, k, v)


BRUTE_COLORS = [('Brute skin', (0.42, 0.44, 0.30), 0.6), ('Brute shirt', (0.30, 0.17, 0.08), 0.9),
                ('Brute trousers', (0.10, 0.12, 0.08), 0.9), ('Brute shoes', (0.05, 0.05, 0.05), 0.6)]


def gun_in_brutes_hand():
    """The gun on its hand_r, so that it lies in the hand as it does in the figure's."""
    joints, _ = brute()
    names = [j[0] for j in joints]
    arm = mc.sub(joints[names.index('hand_r')][2], joints[names.index('lowerarm_r')][2])
    own = bone_axes(joints)[names.index('hand_r')]
    # From the figure's hand to its (eng/anim/fit.lane): its arm laid as the figure's T-pose has it.
    fix = qmul(mc.qconj(mc.TURN[mc.NAMES.index('RightHand')]), qmul(arc(arm, (-1.0, 0.0, 0.0)), own))
    at, turn = gun_in_hand()
    return mc.qrot(mc.qconj(fix), mc.mul(at, 1.2)), qmul(mc.qconj(fix), turn)


# ---------------------------------------------------------------- sounds


def sound(path, seconds, pitch, dull, loud):
    """A thud: a falling tone under noise that dies away."""
    rate, r = 48000, random.Random(5)
    out, low, turn = [], 0.0, 0.0
    for i in range(int(rate * seconds)):
        t = i / rate
        low += (r.uniform(-1, 1) - low) * dull
        turn += TAU * pitch * (0.5 + 0.5 * math.exp(-t * 30)) / rate
        x = (low * 1.6 * math.exp(-t * 55) + 0.6 * math.sin(turn) * math.exp(-t * 28)) * min(t * 2000, 1.0)
        out.append(int(max(min(x * loud, 1.0), -1.0) * 32767))
    with wav.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(struct.pack('<%dh' % len(out), *out))


# ---------------------------------------------------------------- the yard

FACES = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 0, 1)),
         ((0, -1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 0)), ((0, 0, -1), (0, 1, 0))]


def box(half):
    pos, nrm, idx = [], [], []
    for n, u in FACES:
        v = cross(n, u)
        b = len(pos)
        for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pos.append(tuple((n[i] + u[i] * a + v[i] * c) * half[i] for i in range(3)))
            nrm.append(tuple(map(float, n)))
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return pos, nrm, idx


def tiles(side, size, odd):
    """Every other tile, `size` metres wide, of a floor at y 0."""
    pos, nrm, idx = [], [], []
    n = side // size
    for i in range(n):
        for k in range(n):
            if (i + k) % 2 != odd:
                continue
            b = len(pos)
            x, z, s = i * size - side / 2, k * size - side / 2, size
            pos += [(x, 0.0, z), (x, 0.0, z + s), (x + s, 0.0, z + s), (x + s, 0.0, z)]
            nrm += [(0.0, 1.0, 0.0)] * 4
            idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return pos, nrm, idx


RISE, RUN, STEPS = 0.18, 0.32, 8
TOP = RISE * STEPS
# name, half sizes, centre, turn about x (degrees), material
PIECES = []
for i in range(STEPS):
    h = RISE * (i + 1) / 2
    PIECES.append(('Step %d' % (i + 1), (1.6, h, RUN / 2), (0.0, h, -4.0 - RUN * (i + 0.5)), 0, 2))
BACK = -4.0 - RUN * STEPS
PIECES.append(('Platform', (3.4, TOP / 2, 1.5), (1.8, TOP / 2, BACK - 1.5), 0, 3))


def ramp(name, x, degrees, width):
    """Up to the platform's front edge from the yard."""
    a = math.radians(degrees)
    along = TOP / math.sin(a)
    t = 0.12                                       # its thickness, below the walked surface
    mid = (BACK + TOP / math.tan(a) / 2, TOP / 2)  # of the surface: z, y
    c = (x, mid[1] - t * math.cos(a), mid[0] - t * math.sin(a))
    PIECES.append((name, (width, t, along / 2), c, degrees, 4))


ramp('Ramp', 2.85, 18, 1.05)
ramp('Steep ramp', 4.55, 36, 0.6)
for i, h in enumerate((0.05, 0.10, 0.15, 0.20)):
    PIECES.append(('Curb %d' % (i + 1), (0.8, h / 2, 0.8), (-4.0, h / 2, 3.0 - 2.6 * i), 0, 3))


def write_yard(path):
    g = Glb()
    meshes, nodes = [], []

    def add(name, part, material):
        pos, nrm, idx = part
        uv = [(p[0] + p[1] * 0.5, p[2] + p[1] * 0.5) for p in pos]
        meshes.append({'name': name, 'primitives': [{'attributes': {
            'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats(nrm, 'VEC3'), 'TEXCOORD_0': g.floats(uv, 'VEC2')},
            'indices': g.indices(idx, 5123), 'material': material}]})
        nodes.append({'name': name, 'mesh': len(meshes) - 1})
        far = max(mc.length(p) for p in pos)
        return [0.0, 0.0, 0.0, round(far, 5)]
    bounds = []
    for side, size in ((24, 1), (90, 3)):
        for odd in (0, 1):
            bounds.append(add('Floor %d %s' % (side, 'light' if odd else 'dark'), tiles(side, size, odd), odd))
    for name, half, _, _, material in PIECES:
        bounds.append(add(name, box(half), material))
    pos, nrm, idx = [], [], []
    for half, at in GUN:
        p, n, i = box(half)
        idx += [k + len(pos) for k in i]
        pos += [mc.add(v, at) for v in p]
        nrm += n
    bounds.append(add('Gun', (pos, nrm, idx), 5))
    g.write(path, {'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes,
                   'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': c, 'roughnessFactor': 0.9, 'metallicFactor': 0.0}}
                                 for n, c in YARD_COLORS]})
    return bounds


YARD_COLORS = [('Dark', [0.13, 0.15, 0.17, 1.0]), ('Light', [0.19, 0.21, 0.23, 1.0]), ('Steps', [0.45, 0.42, 0.36, 1.0]),
               ('Platform', [0.33, 0.35, 0.36, 1.0]), ('Ramps', [0.50, 0.33, 0.17, 1.0]), ('Gun', [0.035, 0.037, 0.045, 1.0])]

# ---------------------------------------------------------------- the scenes


def write_scene(path, yard_bounds, wide, others):
    stroll = json.load(open(os.path.join(ROOT, 'samples', 'games', 'stroll', 'scenes', 'stroll.lscene'), encoding='utf-8'))
    env = stroll['environment']
    env['local_shadows'] = False
    none = [0.0, 0.0, 0.0, 1.0]
    assets = [{'kind': 'file', 'path': 'assets/figure.glb', 'bounds': [0.0, 0.9, 0.0, 1.3]},
              {'kind': 'file', 'path': 'assets/yard.glb', 'bounds': [0.0, 0.0, 0.0, 64.0]},
              {'kind': 'machine', 'path': 'assets/figure.lanim'},
              {'kind': 'file', 'path': 'assets/brute.glb', 'bounds': [0.0, 0.8, 0.0, 1.2]}]
    figure = [m for m in mc.MATERIALS]
    materials = [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': 0.0, 'model': 0, 'model_material': i}
                 for i, (n, c, r) in enumerate(figure)]
    materials += [{'name': n, 'base_color': c, 'roughness': 0.9, 'metallic': 0.0, 'model': 1, 'model_material': i}
                  for i, (n, c) in enumerate(YARD_COLORS)]
    brute_material = len(materials)
    materials += [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': 0.0, 'model': 3, 'model_material': i}
                  for i, (n, c, r) in enumerate(BRUTE_COLORS)]
    materials.append({'name': 'Red shirt', 'base_color': [0.55, 0.09, 0.07, 1.0], 'roughness': 0.85, 'metallic': 0.0})
    meshes = [{'asset': 0, 'asset_mesh': i, 'bounds': [0.0, 0.9, 0.0, 1.3]} for i in range(4)]
    meshes += [{'asset': 1, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(yard_bounds)]
    gun_mesh, brute_mesh = len(meshes) - 1, len(meshes)
    meshes += [{'asset': 3, 'asset_mesh': i, 'bounds': [0.0, 0.8, 0.0, 1.2]} for i in range(4)]
    ents = []

    def add(name, place, parent=-1, turn=none, **more):
        ents.append({'name': name, 'parent': parent, 'visible': True, 'position': [round(c, 5) for c in place],
                     'rotation': [round(c, 6) for c in turn], 'scale': 1.0, **more})
        return len(ents) - 1

    def character(name, place, shirt, components, big=False):
        more = {'files': [0]} if big else {}
        # (the crowd falls; the game says when)
        falls = {} if 'player' in components else {'ragdoll': {'limp': False, 'mass': 110 if big else 75}}
        e = add(name, place, components=components, animator={'machine': 2, 'speed': 1.0, 'loop': True, 'autoplay': True, **more}, **falls)
        for i in range(4):
            if big:
                add(BRUTE_COLORS[i][0], (0, 0, 0), e, mesh=brute_mesh + i, material=brute_material + i)
            else:
                add(figure[i][0], (0, 0, 0), e, mesh=i, material=shirt if i == 1 else i)
        at, turn = gun_in_brutes_hand() if big else gun_in_hand()
        gun = add('Gun', at, e, turn, bone='RightHand', mesh=gun_mesh, material=4 + 5)
        add('Grip', GRIP, gun)

    half = 45.0 if wide else 12.0
    floor = add('Floor', (0, 0, 0), collider={'shape': 'box', 'center': [0.0, -0.5, 0.0], 'half': [half, 0.5, half], 'trigger': False, 'layer': 0})
    for odd in (0, 1):
        add('Light tiles' if odd else 'Dark tiles', (0, 0, 0), floor, mesh=4 + (2 if wide else 0) + odd, material=4 + odd)
    if not wide:
        yard = add('Yard', (0, 0, 0))
        for i, (name, h, at, degrees, material) in enumerate(PIECES):
            add(name, at, yard, axis(1, 0, 0, degrees), mesh=4 + 4 + i, material=4 + material,
                collider={'shape': 'box', 'center': [0.0, 0.0, 0.0], 'half': [round(c, 5) for c in h], 'trigger': False, 'layer': 0})
        # Someone at each end of the platform, looking out over the edge.
        for name, x, way in (('Post by the steep ramp', 4.85, 90), ('Post behind', 1.0, 180)):
            add(name, (x, TOP, BACK - (1.5 if way == 90 else 2.7)), turn=axis(0, 1, 0, way), components={'post': {'every': 4.0}})
    character('Player', (0, 0, 43 if wide else 0), len(materials) - 1, {'player': {}})
    character('Crowd', (0, 0, 5) if not wide else (0, 0, 0), 1, {'crowd': {'count': others, 'reach': 40.0 if wide else 5.0}})
    character('Brutes', (0, 0, 5) if not wide else (0, 0, 0), 1, {'brutes': {'share': 0.33}}, True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        doc = {'version': 1, 'environment': env}
        text = json.dumps(doc, indent=2)[:-2]
        for key, rows in (('assets', assets), ('materials', materials), ('meshes', meshes), ('entities', ents)):
            text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in rows) + '\n  ]'
        f.write(text + '\n}\n')


if __name__ == '__main__':
    mc.write_character(os.path.join(GAME, 'assets', 'figure.glb'), 0.038, CLIPS)
    write_brute(os.path.join(GAME, 'assets', 'brute.glb'))
    sound(os.path.join(GAME, 'assets', 'step.wav'), 0.16, 95.0, 0.12, 0.5)
    sound(os.path.join(GAME, 'assets', 'hit.wav'), 0.3, 70.0, 0.4, 0.9)
    b = write_yard(os.path.join(GAME, 'assets', 'yard.glb'))
    write_scene(os.path.join(GAME, 'scenes', 'parade.lscene'), b, False, 12)
    write_scene(os.path.join(GAME, 'scenes', 'crowd.lscene'), b, True, 1000)
