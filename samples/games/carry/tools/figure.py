"""Makes assets/figure/carrier.glb: the carrier, a child in a hooded cloak a size too big, and
every clip they play. The engine has no way to make a skinned character, so this borrows the
mesher and the .glb writer of tools/assetc/make_character.py and brings its own body and motions.

    python tools/figure.py          # about a minute, standard library only
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "tools", "assetc"))
import make_character as mc
from make_character import axis, qmul, slerp, down, pose

SKIN, CLOAK, LEGS, BOOTS, SCARF = range(5)

# bone, from, to, radii at both ends, region. The figure is built at 1.8 m and scaled in the scene.
S = [
    ('Hips', (0, 0.56, 0), (0, 0.80, 0), 0.315, 0.265, CLOAK),          # the cloak's bell
    ('Hips', (0, 0.80, 0), (0, 0.98, 0), 0.265, 0.225, CLOAK),
    ('Spine', (0, 0.98, 0), (0, 1.12, 0), 0.225, 0.20, CLOAK),
    ('Spine1', (0, 1.12, 0), (0, 1.26, 0), 0.20, 0.185, CLOAK),
    ('Spine2', (0.06, 1.35, 0), (-0.06, 1.35, 0), 0.155, 0.155, CLOAK),
    ('Neck', (0, 1.45, 0.0), (0, 1.50, 0.0), 0.155, 0.15, SCARF),       # a scarf, wound twice
    ('Spine2', (0.06, 1.42, -0.13), (0.10, 1.10, -0.23), 0.055, 0.045, SCARF),
    ('Head', (0, 1.68, -0.035), (0, 1.72, -0.045), 0.185, 0.18, CLOAK),  # the hood
    ('Head', (0, 1.80, -0.12), (0, 1.86, -0.24), 0.105, 0.035, CLOAK),   # and its peak, fallen back
    ('Head', (0, 1.655, 0.075), (0, 1.70, 0.075), 0.115, 0.115, SKIN),
    ('Head', (0, 1.665, 0.185), (0, 1.675, 0.19), 0.017, 0.013, SKIN),
]
for side, k in (('Left', 1), ('Right', -1)):
    S += [
        (side + 'Shoulder', (0.06 * k, 1.42, 0), (0.17 * k, 1.435, 0), 0.10, 0.095, CLOAK),
        (side + 'Arm', (0.18 * k, 1.44, 0), (0.45 * k, 1.44, 0), 0.085, 0.080, CLOAK),
        (side + 'ForeArm', (0.46 * k, 1.44, 0), (0.67 * k, 1.44, 0), 0.080, 0.092, CLOAK),
        (side + 'Hand', (0.72 * k, 1.44, 0.0), (0.82 * k, 1.435, 0.005), 0.050, 0.036, SKIN),
        (side + 'UpLeg', (0.10 * k, 0.92, 0), (0.10 * k, 0.53, 0.01), 0.10, 0.082, LEGS),
        (side + 'Leg', (0.10 * k, 0.51, 0.01), (0.10 * k, 0.26, -0.01), 0.078, 0.066, LEGS),
        (side + 'Leg', (0.10 * k, 0.24, -0.01), (0.10 * k, 0.12, -0.01), 0.088, 0.076, BOOTS),
        (side + 'Foot', (0.10 * k, 0.075, -0.03), (0.10 * k, 0.065, 0.10), 0.072, 0.064, BOOTS),
        (side + 'ToeBase', (0.10 * k, 0.062, 0.11), (0.10 * k, 0.058, 0.17), 0.062, 0.052, BOOTS),
    ]
mc.SHAPES[:] = S
mc.MATERIALS[:] = [
    ('Skin', (0.62, 0.36, 0.24), 0.6),
    ('Cloak', (0.055, 0.12, 0.155), 0.95),
    ('Legs', (0.09, 0.075, 0.065), 0.95),
    ('Boots', (0.20, 0.095, 0.045), 0.6),
    ('Scarf', (0.70, 0.18, 0.045), 0.9),
]

_body_parts = mc.body


def body(cell):
    """make_character's body for four materials, for as many as we have."""
    pos, quads = mc.surface(cell, (-0.93, -0.03, -0.40), (1.86, 2.02, 0.80))
    regions = [min(mc.SHAPES, key=lambda s: mc.capsule(p, s))[5] for p in pos]
    normals = [mc.gradient(p) for p in pos]
    w = [mc.weights(p) for p in pos]
    parts = [dict(material=m, map={}, pos=[], nrm=[], uv=[], w=[], idx=[]) for m in range(len(mc.MATERIALS))]
    for q in quads:
        votes = [regions[i] for i in q]
        part = parts[max(set(votes), key=votes.count)]
        ids = []
        for i in q:
            if i not in part['map']:
                part['map'][i] = len(part['pos'])
                part['pos'].append(pos[i]); part['nrm'].append(normals[i])
                part['uv'].append((pos[i][0] * 2.0, pos[i][1] * 2.0)); part['w'].append(w[i])
            ids.append(part['map'][i])
        part['idx'] += [ids[0], ids[1], ids[2], ids[0], ids[2], ids[3]]
    return [p for p in parts if p['idx']]


mc.body = body

PI2 = 2 * math.pi


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def staff_arm(lift=0.0, sway=0.0):
    """The right arm that carries the staff: out in front, elbow bent; lift raises it high."""
    arm = qmul(axis(1, 0, 0, -(38 + 62 * lift) + sway), axis(0, 0, 1, 76 - 8 * lift))
    return {'RightArm': arm, 'RightForeArm': axis(0, 1, 0, 78 - 56 * lift)}


def stride(u, leg, knee, arm, elbow, lean, bob, foot, sway):
    t = {}
    for side, ph in (('Left', 0.0), ('Right', 0.5)):
        a = PI2 * (u + ph)
        swing = leg * math.cos(a) + leg * 0.15
        lift = knee[0] + knee[1] * max(math.sin(a + math.pi), 0.0) ** 1.5
        t[side + 'UpLeg'] = axis(1, 0, 0, -swing)
        t[side + 'Leg'] = axis(1, 0, 0, lift)
        t[side + 'Foot'] = axis(1, 0, 0, swing - lift + foot * math.sin(a + math.pi + 0.5))
        t[side + 'ToeBase'] = axis(1, 0, 0, -foot * 0.5 * max(math.sin(a + 0.9), 0.0))
    a = PI2 * u
    t.update(down('Left', -arm * math.cos(a), 16.0, elbow + arm * 0.35 * (1 - math.cos(a))))
    t.update(staff_arm(0.0, sway * math.sin(2 * a)))
    t['Hips'] = qmul(axis(0, 1, 0, 6 * math.cos(a)), axis(0, 0, 1, 3.5 * math.sin(a)))
    t['Spine'] = qmul(axis(1, 0, 0, lean), axis(0, 1, 0, -5 * math.cos(a)))
    t['Spine2'] = axis(0, 1, 0, -4 * math.cos(a))
    t['Head'] = axis(1, 0, 0, -lean * 0.7 + 1.5 * math.cos(2 * a))
    return pose(t, (0.012 * math.sin(a), bob * math.cos(2 * a) - bob, 0))


def standing(u, lift=0.0, look=5.0):
    a = PI2 * u
    t = {'Spine1': axis(1, 0, 0, 1.8 * math.sin(a) - 4 * lift), 'Spine2': axis(1, 0, 0, 1.4 * math.sin(a - 0.4)),
         'Head': qmul(axis(0, 1, 0, look * math.sin(a)), axis(1, 0, 0, -10 * lift)),
         'Hips': axis(0, 0, 1, 1.0 * math.sin(a))}
    t.update(down('Left', 2 * math.sin(a), 15 + math.sin(a), 14))
    t.update(staff_arm(lift, 1.2 * math.sin(a)))
    for side in ('Left', 'Right'):
        t[side + 'UpLeg'] = axis(0, 0, 1, -1.0 * math.sin(a))
    return t, (0.006 * math.sin(a), -0.004 + 0.004 * math.cos(a), 0)


def air(u):
    t, _ = standing(u, 0.25, 0)
    t['LeftUpLeg'] = axis(1, 0, 0, -48 + 6 * math.sin(PI2 * u))
    t['LeftLeg'] = axis(1, 0, 0, 62)
    t['RightUpLeg'] = axis(1, 0, 0, 12)
    t['RightLeg'] = axis(1, 0, 0, 34)
    t['Spine'] = axis(1, 0, 0, 9)
    t.update(down('Left', -20, 42, 24))
    return pose(t)


def give(u):
    """Lights a lamp: the staff goes up and reaches out, holds, and comes back."""
    k = smooth(u * 4.0) * (1.0 - smooth((u - 0.74) * 4.0))
    t, h = standing(0.0, k)
    t['Spine'] = axis(1, 0, 0, 7 * k)
    t['LeftArm'] = slerp(down('Left', 0, 15, 14)['LeftArm'], qmul(axis(1, 0, 0, -40), axis(0, 0, 1, -60)), k)
    t['LeftUpLeg'] = axis(1, 0, 0, -16 * k)
    t['LeftLeg'] = axis(1, 0, 0, 14 * k)
    t['RightUpLeg'] = axis(1, 0, 0, 13 * k)
    t['Head'] = axis(1, 0, 0, -15 * k)
    return pose(t, h)


def sit(u):
    """On the beacon's step, looking out."""
    a = PI2 * u
    t = {'Spine': axis(1, 0, 0, 14), 'Spine1': axis(1, 0, 0, 6 + 1.6 * math.sin(a)),
         'Head': qmul(axis(0, 1, 0, 7 * math.sin(a)), axis(1, 0, 0, -16))}
    for side, k in (('Left', 1), ('Right', -1)):
        t[side + 'UpLeg'] = qmul(axis(0, 1, 0, 9 * k), axis(1, 0, 0, -82))
        t[side + 'Leg'] = axis(1, 0, 0, 74)
        t[side + 'Foot'] = axis(1, 0, 0, 6)
    t.update(down('Left', 26, 12, 40))
    t.update({'RightArm': qmul(axis(1, 0, 0, -44), axis(0, 0, 1, 72)), 'RightForeArm': axis(0, 1, 0, 62)})
    return pose(t, (0, -0.50, 0))


def fall(u):
    """The dark: folds down over the staff."""
    k = smooth(u * 1.15)
    t, _ = standing(0.0, 0.0)
    t['Spine'] = axis(1, 0, 0, 34 * k)
    t['Spine1'] = axis(1, 0, 0, 18 * k)
    t['Head'] = axis(1, 0, 0, 24 * k)
    for side in ('Left', 'Right'):
        t[side + 'UpLeg'] = axis(1, 0, 0, -74 * k)
        t[side + 'Leg'] = axis(1, 0, 0, 128 * k)
        t[side + 'Foot'] = axis(1, 0, 0, 34 * k)
    return pose(t, (0, -0.52 * k, 0))


mc.CLIPS[:] = [
    ('Idle', 3.4, lambda u: pose(*standing(u))),
    ('Walk', 1.0, lambda u: stride(u, 25, (6, 50), 22, 12, 4, 0.012, 14, 3)),
    ('Run', 0.62, lambda u: stride(u, 41, (20, 82), 40, 58, 13, 0.035, 22, 6)),
    ('Air', 1.0, air),
    ('Raise', 2.0, lambda u: pose(*standing(u, 1.0, 3.0))),
    ('Give', 3.0, give),
    ('Sit', 4.0, sit),
    ('Fall', 1.4, fall),
]

if __name__ == '__main__':
    out = os.path.join(HERE, '..', 'assets', 'figure')
    os.makedirs(out, exist_ok=True)
    mc.write_character(os.path.join(out, 'carrier.glb'), 0.028)
