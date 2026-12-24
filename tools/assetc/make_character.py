# The sample character and the skinning test files, generated: nothing here comes from
# anyone's model or motion data.
#
#   python tools/assetc/make_character.py
#
# Writes (all committed):
#   samples/character/data/character.glb   a figure of about 5,000 vertices, 23 joints with
#                                          Mixamo's names, clips Idle, Walk, Run and Wave
#   samples/character/data/crowd.glb       the same at under 2,000 vertices
#   samples/cloth/data/cloaked.glb         the crowd figure in a cloak (eng.cloth), a mesh of its
#                                          own on the same skeleton
#   samples/model/data/rig.glb             a small rig with everything the converter handles:
#                                          cubic, step and sparse linear keys, normalized
#                                          integers, five influences a vertex, a scaled and
#                                          turned armature; and, in its extras, where its
#                                          vertices are at some times (worked out here)
# (make_fbx.py writes the crowd figure as Mixamo would export it.)
#
# The body is a smooth union of capsules around the bones, meshed with surface nets; a vertex's
# weights fall off with its distance from each bone. Units are metres, y up, facing +z.
import json, math, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from make_test_glbs import Glb

# ---------------------------------------------------------------- vectors, quaternions (x y z w)


def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def length(a): return math.sqrt(dot(a, a))
def unit(a): return mul(a, 1.0 / (length(a) or 1.0))


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qconj(q): return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    r = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qconj(q))
    return r[:3]


def axis(x, y, z, degrees):
    a = unit((x, y, z))
    h = math.radians(degrees) / 2
    return (a[0] * math.sin(h), a[1] * math.sin(h), a[2] * math.sin(h), math.cos(h))


def slerp(a, b, t):
    d = dot(a, b)
    if d < 0:
        b, d = mul(b, -1), -d
    if d > 0.999999:
        return unit(add(mul(a, 1 - t), mul(b, t)))
    th = math.acos(d)
    return add(mul(a, math.sin((1 - t) * th) / math.sin(th)), mul(b, math.sin(t * th) / math.sin(th)))


def trs(t, q, s):
    """A 4x4 as rows."""
    c = [mul(qrot(q, e), k) for e, k in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), s)]
    return [[c[0][i], c[1][i], c[2][i], t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def mm(a, b): return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def mv(a, p): return tuple(a[i][0] * p[0] + a[i][1] * p[1] + a[i][2] * p[2] + a[i][3] for i in range(3))


def inverse(m):
    n = [list(map(float, r)) + [1.0 if i == j else 0.0 for j in range(4)] for i, r in enumerate(m)]
    for c in range(4):
        p = max(range(c, 4), key=lambda r: abs(n[r][c]))
        n[c], n[p] = n[p], n[c]
        k = n[c][c]
        n[c] = [x / k for x in n[c]]
        for r in range(4):
            if r != c:
                k = n[r][c]
                n[r] = [x - k * y for x, y in zip(n[r], n[c])]
    return [r[4:] for r in n]


def columns(m): return [m[i][j] for j in range(4) for i in range(4)]   # glTF's order


# ---------------------------------------------------------------- the skeleton

# name, parent, position in the T-pose
JOINTS = [
    ('Hips', None, (0, 0.98, 0)),
    ('Spine', 'Hips', (0, 1.08, 0)),
    ('Spine1', 'Spine', (0, 1.20, 0)),
    ('Spine2', 'Spine1', (0, 1.32, 0)),
    ('Neck', 'Spine2', (0, 1.49, 0)),
    ('Head', 'Neck', (0, 1.58, 0.01)),
    ('HeadTop_End', 'Head', (0, 1.80, 0.01)),
]
for side, k in (('Left', 1), ('Right', -1)):
    JOINTS += [
        (side + 'Shoulder', 'Spine2', (0.05 * k, 1.44, 0)),
        (side + 'Arm', side + 'Shoulder', (0.18 * k, 1.44, 0)),
        (side + 'ForeArm', side + 'Arm', (0.46 * k, 1.44, 0)),
        (side + 'Hand', side + 'ForeArm', (0.71 * k, 1.44, 0)),
        (side + 'UpLeg', 'Hips', (0.10 * k, 0.93, 0)),
        (side + 'Leg', side + 'UpLeg', (0.10 * k, 0.51, 0.01)),
        (side + 'Foot', side + 'Leg', (0.10 * k, 0.09, -0.01)),
        (side + 'ToeBase', side + 'Foot', (0.10 * k, 0.03, 0.12)),
    ]
NAMES = [j[0] for j in JOINTS]
PARENT = [NAMES.index(j[1]) if j[1] else None for j in JOINTS]
PLACE = [j[2] for j in JOINTS]


def rest_turn(name):
    """The joint's axes in the T-pose: along the bone, as exporters leave them, not the world's."""
    if 'Arm' in name or 'Hand' in name or 'Shoulder' in name:
        return axis(0, 0, 1, -90 if name.startswith('Left') else 90)
    if 'Leg' in name:
        return axis(1, 0, 0, 180)
    if 'Foot' in name or 'Toe' in name:
        return axis(1, 0, 0, 120)
    return (0.0, 0.0, 0.0, 1.0)


TURN = [rest_turn(n) for n in NAMES]


def local_rest(j):
    p = PARENT[j]
    if p is None:
        return PLACE[j], TURN[j]
    back = qconj(TURN[p])
    return qrot(back, sub(PLACE[j], PLACE[p])), qmul(back, TURN[j])


REST = [local_rest(j) for j in range(len(JOINTS))]

# ---------------------------------------------------------------- the body

# bone, from, to, radii at both ends, region
SHAPES = [
    ('Hips', (0.05, 0.95, 0), (-0.05, 0.95, 0), 0.125, 0.125, 2),
    ('Spine', (0, 1.02, 0), (0, 1.12, 0), 0.125, 0.125, 1),
    ('Spine1', (0, 1.12, 0.005), (0, 1.24, 0.01), 0.125, 0.135, 1),
    ('Spine2', (0.07, 1.34, 0.005), (-0.07, 1.34, 0.005), 0.12, 0.12, 1),
    ('Neck', (0, 1.44, 0), (0, 1.56, 0), 0.055, 0.052, 0),
    ('Head', (0, 1.62, 0.015), (0, 1.70, 0.01), 0.088, 0.098, 0),
    ('Head', (0, 1.625, 0.10), (0, 1.645, 0.105), 0.014, 0.010, 0),   # a nose: which way it faces
]
for side, k in (('Left', 1), ('Right', -1)):
    SHAPES += [
        (side + 'Shoulder', (0.06 * k, 1.42, 0), (0.17 * k, 1.435, 0), 0.075, 0.07, 1),
        (side + 'Arm', (0.18 * k, 1.44, 0), (0.45 * k, 1.44, 0), 0.062, 0.047, 1),
        (side + 'ForeArm', (0.46 * k, 1.44, 0), (0.70 * k, 1.44, 0), 0.046, 0.034, 0),
        (side + 'Hand', (0.73 * k, 1.44, 0.0), (0.84 * k, 1.435, 0.005), 0.040, 0.022, 0),
        (side + 'Hand', (0.74 * k, 1.44, 0.02), (0.78 * k, 1.44, 0.06), 0.018, 0.014, 0),
        (side + 'UpLeg', (0.10 * k, 0.92, 0), (0.10 * k, 0.53, 0.01), 0.092, 0.064, 2),
        (side + 'Leg', (0.10 * k, 0.51, 0.01), (0.10 * k, 0.12, -0.01), 0.062, 0.040, 2),
        (side + 'Foot', (0.10 * k, 0.055, -0.03), (0.10 * k, 0.045, 0.10), 0.045, 0.042, 3),
        (side + 'ToeBase', (0.10 * k, 0.040, 0.11), (0.10 * k, 0.036, 0.16), 0.040, 0.034, 3),
    ]
MATERIALS = [
    ('Skin', (0.78, 0.50, 0.36), 0.55),
    ('Shirt', (0.10, 0.27, 0.42), 0.85),
    ('Trousers', (0.13, 0.13, 0.15), 0.9),
    ('Shoes', (0.42, 0.10, 0.06), 0.45),
]


def capsule(p, s):
    a, b = s[1], s[2]
    ab, ap = sub(b, a), sub(p, a)
    t = min(max(dot(ap, ab) / dot(ab, ab), 0.0), 1.0)
    return length(sub(ap, mul(ab, t))) - (s[3] + (s[4] - s[3]) * t)


def field(p):
    """Distance to the body: a smooth union, blending neighbours over about 3 cm."""
    k = 0.03
    d = 10.0
    for s in SHAPES:
        e = capsule(p, s)
        if e > d + k:
            continue
        h = max(k - abs(d - e), 0.0) / k
        d = min(d, e) - h * h * k * 0.25
    return d


def gradient(p):
    h = 0.002
    return unit(tuple(field(add(p, e)) - field(sub(p, e)) for e in ((h, 0, 0), (0, h, 0), (0, 0, h))))


def surface(cell, lo=(-0.93, -0.03, -0.19), size=(1.86, 1.87, 0.42)):
    """Surface nets over a box that holds the whole figure: a vertex in every cell the surface crosses, a quad for every crossed edge."""
    n = [int(math.ceil(e / cell)) + 1 for e in size]
    grid = {}
    # only near the surface: the distance bounds how far it is safe to skip
    for x in range(n[0]):
        for z in range(n[2]):
            y = 0
            while y < n[1]:
                d = field((lo[0] + x * cell, lo[1] + y * cell, lo[2] + z * cell))
                grid[x, y, z] = d
                skip = max(int((abs(d) - 0.03) / cell) - 1, 0)
                for q in range(1, min(skip, n[1] - y - 1) + 1):
                    grid[x, y + q, z] = d
                y += skip + 1
    vertex = {}
    pos = []
    edges = [((i, j, k), a) for a in range(3) for i in (0, 1) for j in (0, 1) for k in (0, 1) if (i, j, k)[a] == 0]
    for x in range(n[0] - 1):
        for y in range(n[1] - 1):
            for z in range(n[2] - 1):
                total, count = (0.0, 0.0, 0.0), 0
                inside = grid[x, y, z] < 0
                if all((grid[x + i, y + j, z + k] < 0) == inside for i in (0, 1) for j in (0, 1) for k in (0, 1)):
                    continue
                for c, a in edges:
                    e = tuple(c[i] + (1 if i == a else 0) for i in range(3))
                    d0, d1 = grid[x + c[0], y + c[1], z + c[2]], grid[x + e[0], y + e[1], z + e[2]]
                    if (d0 < 0) != (d1 < 0):
                        t = d0 / (d0 - d1)
                        total = add(total, tuple(c[i] + (t if i == a else 0) for i in range(3)))
                        count += 1
                p = tuple(lo[i] + ((x, y, z)[i] + total[i] / count) * cell for i in range(3))
                for _ in range(3):                      # onto the surface itself
                    p = sub(p, mul(gradient(p), field(p)))
                vertex[x, y, z] = len(pos)
                pos.append(p)
    quads = []
    for (x, y, z), d in grid.items():
        for a in range(3):
            e = [x, y, z]
            e[a] += 1
            e = tuple(e)
            if e not in grid or (d < 0) == (grid[e] < 0):
                continue
            u, v = (a + 1) % 3, (a + 2) % 3
            corners = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = [x, y, z]
                c[u] += du
                c[v] += dv
                corners.append(vertex.get(tuple(c)))
            if None in corners:
                continue
            quads.append(corners if d < 0 else corners[::-1])
    return pos, quads


def weights(p):
    """Up to four (joint, weight), summing to 1: near a joint its two bones share."""
    near = {}
    for s in SHAPES:
        j = NAMES.index(s[0])
        near[j] = min(near.get(j, 9.0), capsule(p, s))
    best = sorted(near.items(), key=lambda kv: kv[1])[:4]
    d0 = best[0][1]
    raw = [(j, max(1.0 - (d - d0) / 0.05, 0.0) ** 2) for j, d in best]
    total = sum(w for _, w in raw)
    return [(j, w / total) for j, w in raw if w / total > 0.004]


def body(cell):
    """The figure, one part per material: (material, positions, normals, uvs, weights, indices)."""
    pos, quads = surface(cell)
    regions = []
    for p in pos:
        regions.append(min(SHAPES, key=lambda s: capsule(p, s))[5])
    normals = [gradient(p) for p in pos]
    w = [weights(p) for p in pos]
    parts = [dict(material=m, map={}, pos=[], nrm=[], uv=[], w=[], idx=[]) for m in range(4)]
    for q in quads:
        votes = [regions[i] for i in q]
        part = parts[max(set(votes), key=votes.count)]
        ids = []
        for i in q:
            if i not in part['map']:
                part['map'][i] = len(part['pos'])
                part['pos'].append(pos[i])
                part['nrm'].append(normals[i])
                part['uv'].append((pos[i][0] * 2.0, pos[i][1] * 2.0))
                part['w'].append(w[i])
            ids.append(part['map'][i])
        part['idx'] += [ids[0], ids[1], ids[2], ids[0], ids[2], ids[3]]
    return parts


CLOAK = ('Cloak', (0.36, 0.05, 0.04), 0.9)


def cloak(across=24, down=30):
    """Around the neck and over the shoulders, open in front, down to the calves. The chest holds
    all of it above the hips' height, and shares with them below: where it hangs without cloth."""
    # height, half width, half depth, how far round from the back (degrees)
    rings = [(1.54, 0.085, 0.085, 125), (1.525, 0.13, 0.12, 120), (1.49, 0.20, 0.165, 100), (1.40, 0.225, 0.19, 78),
             (1.20, 0.235, 0.215, 68), (0.95, 0.26, 0.24, 68), (0.60, 0.32, 0.28, 76), (0.28, 0.36, 0.32, 82)]
    far = [0.0]
    for a, b in zip(rings, rings[1:]):
        far.append(far[-1] + math.dist(a[:3], b[:3]))
    part = dict(material=len(MATERIALS), pos=[], nrm=[], uv=[], w=[], idx=[])
    chest, hips = NAMES.index('Spine2'), NAMES.index('Hips')
    for y in range(down + 1):
        d = far[-1] * y / down
        i = max(k for k in range(len(rings) - 1) if far[k] <= d + 1e-9)
        t = (d - far[i]) / (far[i + 1] - far[i])
        h, wide, deep, turn = (a + (b - a) * t for a, b in zip(rings[i], rings[i + 1]))
        for x in range(across + 1):
            a = math.radians(turn) * (2.0 * x / across - 1.0)
            part['pos'].append((-math.sin(a) * wide, h, -math.cos(a) * deep))
            part['uv'].append((x / across, y / down))
            low = min(max((1.15 - h) / 0.3, 0.0), 1.0) * 0.6
            part['w'].append([(chest, 1.0 - low)] + ([(hips, low)] if low > 0.0 else []))
    row = across + 1
    for y in range(down):
        for x in range(across):
            a = y * row + x
            c = a + row
            part['idx'] += [a, c, a + 1, a + 1, c, c + 1] if (x + y) % 2 == 0 else [a, c, c + 1, a, c + 1, a + 1]
    nrm = [(0.0, 0.0, 0.0)] * len(part['pos'])
    for k in range(0, len(part['idx']), 3):
        a, b, c = part['idx'][k:k + 3]
        u, v = sub(part['pos'][b], part['pos'][a]), sub(part['pos'][c], part['pos'][a])
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        for i in (a, b, c):
            nrm[i] = add(nrm[i], n)
    part['nrm'] = [unit(n) for n in nrm]
    return part


# ---------------------------------------------------------------- motion

RATE = 30


def pose(turns, hips=(0, 0, 0)):
    """Local rotations from turns about the body's own axes (x to its left, y up, z ahead)."""
    out = []
    for j, n in enumerate(NAMES):
        t, q = REST[j]
        d = turns.get(n)
        if d is not None:
            q = qmul(q, qmul(qmul(qconj(TURN[j]), d), TURN[j]))
        out.append((add(t, hips) if j == 0 else t, q))
    return out


def down(side, swing=0.0, out=8.0, bend=0.0):
    """An arm lowered from the T-pose, swung ahead by `swing` and bent."""
    k = 1 if side == 'Left' else -1
    arm = qmul(axis(1, 0, 0, -swing), axis(0, 0, 1, -k * (90 - out)))
    return {side + 'Arm': arm, side + 'ForeArm': axis(0, 1, 0, -k * bend)}


def stride(u, leg, knee, arm, elbow, lean, bob, foot):
    """A step cycle at phase u (0..1): the left leg ahead at 0."""
    t = {}
    for side, ph in (('Left', 0.0), ('Right', 0.5)):
        a = 2 * math.pi * (u + ph)
        swing = leg * math.cos(a) + leg * 0.15
        lift = knee[0] + knee[1] * max(math.sin(a + math.pi), 0.0) ** 1.5
        t[side + 'UpLeg'] = axis(1, 0, 0, -swing)
        t[side + 'Leg'] = axis(1, 0, 0, lift)
        t[side + 'Foot'] = axis(1, 0, 0, swing - lift + foot * math.sin(a + math.pi + 0.5))
        t[side + 'ToeBase'] = axis(1, 0, 0, -foot * 0.5 * max(math.sin(a + 0.9), 0.0))
        t.update(down(side, -arm * math.cos(a), 10.0, elbow + arm * 0.35 * (1 - math.cos(a))))
    a = 2 * math.pi * u
    t['Hips'] = qmul(axis(0, 1, 0, 6 * math.cos(a)), axis(0, 0, 1, 2.5 * math.sin(a)))
    t['Spine'] = qmul(axis(1, 0, 0, lean), axis(0, 1, 0, -5 * math.cos(a)))
    t['Spine2'] = axis(0, 1, 0, -6 * math.cos(a))
    t['Head'] = axis(1, 0, 0, -lean * 0.6)
    return pose(t, (0.012 * math.sin(a), bob * math.cos(2 * a) - bob, 0))


def idle(u):
    a = 2 * math.pi * u
    t = {'Spine1': axis(1, 0, 0, 1.6 * math.sin(a)), 'Spine2': axis(1, 0, 0, 1.2 * math.sin(a - 0.4)),
         'Head': axis(0, 1, 0, 7 * math.sin(a)), 'Hips': axis(0, 0, 1, 1.2 * math.sin(a))}
    for side in ('Left', 'Right'):
        t.update(down(side, 2 * math.sin(a), 9 + math.sin(a), 14))
        t[side + 'UpLeg'] = axis(0, 0, 1, -1.2 * math.sin(a))
    return pose(t, (0.008 * math.sin(a), -0.004 + 0.004 * math.cos(a), 0))


def wave(u):
    a = 2 * math.pi * u
    up = 0.5 - 0.5 * math.cos(min(u * 4, 1, (1 - u) * 4) * math.pi)
    t = dict(down('Left', 0, 9, 14))
    t['RightArm'] = slerp(axis(0, 0, 1, 81), axis(0, 0, 1, -30), up)
    t['RightForeArm'] = slerp(axis(0, 1, 0, 14), axis(0, 0, 1, -55 + 24 * math.sin(a * 4)), up)
    t['Head'] = axis(0, 1, 0, -12 * up)
    return pose(t)


CLIPS = [
    ('Idle', 3.0, idle),
    ('Walk', 1.0, lambda u: stride(u, 24, (6, 52), 22, 12, 3, 0.012, 14)),
    ('Run', 0.7, lambda u: stride(u, 38, (22, 80), 40, 62, 12, 0.03, 22)),
    ('Wave', 2.4, wave),
]


def frames(clip):
    n = round(clip[1] * RATE)
    return [clip[2](f / n) for f in range(n + 1)]


# ---------------------------------------------------------------- .glb


def u8x4(g, rows, normalized):
    return g.accessor(g.view(b''.join(struct.pack('<4B', *r) for r in rows)), 5121, len(rows), 'VEC4', normalized=normalized)


def bytes_of(w):
    js = [j for j, _ in w] + [0] * (4 - len(w))
    q = [int(round(k * 255)) for _, k in w] + [0] * (4 - len(w))
    q[0] += 255 - sum(q)
    return js, q


def bind_matrices():
    return [inverse(trs(PLACE[j], TURN[j], (1, 1, 1))) for j in range(len(NAMES))]


def write_character(path, cell, clips=None, prefix='mixamorig:', cloaked=False):
    g = Glb()
    prims = []
    total = 0
    for part in body(cell) + ([cloak()] if cloaked else []):
        b = [bytes_of(w) for w in part['w']]
        total += len(b)
        prims.append({'attributes': {
            'POSITION': g.floats(part['pos'], 'VEC3', True), 'NORMAL': g.floats(part['nrm'], 'VEC3'),
            'TEXCOORD_0': g.floats(part['uv'], 'VEC2'),
            'JOINTS_0': u8x4(g, [x[0] for x in b], False), 'WEIGHTS_0': u8x4(g, [x[1] for x in b], True)},
            'indices': g.indices(part['idx'], 5123), 'material': part['material']})
    nodes = []
    for j, n in enumerate(NAMES):
        node = {'name': prefix + n, 'translation': list(REST[j][0]), 'rotation': list(REST[j][1])}
        kids = [k for k in range(len(NAMES)) if PARENT[k] == j]
        if kids:
            node['children'] = kids
        nodes.append(node)
    nodes.append({'name': 'Figure', 'mesh': 0, 'skin': 0})
    if cloaked:
        nodes.append({'name': 'Cloak', 'mesh': 1, 'skin': 0})
    ibm = g.accessor(g.view(b''.join(struct.pack('<16f', *columns(m)) for m in bind_matrices())), 5126, len(NAMES), 'MAT4')
    anims = []
    for clip in CLIPS if clips is None else clips:
        f = frames(clip)
        times = g.floats([(i / RATE,) for i in range(len(f))], 'SCALAR', True)
        samplers, channels = [], []

        def channel(j, path_, rows, typ):
            samplers.append({'input': times, 'output': g.floats(rows, typ)})
            channels.append({'sampler': len(samplers) - 1, 'target': {'node': j, 'path': path_}})
        channel(0, 'translation', [p[0][0] for p in f], 'VEC3')
        for j in range(len(NAMES)):
            channel(j, 'rotation', [p[j][1] for p in f], 'VEC4')
        anims.append({'name': clip[0], 'samplers': samplers, 'channels': channels})
    g.write(path, {
        'scene': 0, 'scenes': [{'nodes': [0] + list(range(len(NAMES), len(nodes)))}], 'nodes': nodes,
        'meshes': [{'name': 'Figure', 'primitives': prims[:4]}] + [{'name': 'Cloak', 'primitives': prims[4:]}][:len(prims) - 4],
        'skins': [{'joints': list(range(len(NAMES))), 'inverseBindMatrices': ibm, 'skeleton': 0}],
        'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1.0], 'roughnessFactor': r, 'metallicFactor': 0.0},
                       **({'doubleSided': True} if n == 'Cloak' else {})}
                      for n, c, r in MATERIALS + ([CLOAK] if cloaked else [])],
        **({'animations': anims} if anims else {})})
    print('             %d vertices, %d triangles' % (total, sum(len(p['idx']) for p in []) or sum(g.accessors[p['indices']]['count'] for p in prims) // 3))


# ---------------------------------------------------------------- the converter's rig


def write_rig(path):
    """A 0.4 x 4 x 0.4 box, four joints up it, under an armature turned to z-up in centimetres."""
    g = Glb()
    pos, nrm, w8, idx = [], [], [], []
    rings = 9
    for r in range(rings):
        y = r / (rings - 1) * 400.0
        for k in range(4):
            c = [(20, 20), (-20, 20), (-20, -20), (20, -20)][k]
            pos.append((c[0], y, c[1]))
            nrm.append(unit((c[0], 0, c[1])))
            # five influences: the largest four are kept
            d = [max(1.5 - abs(y / 100.0 - j), 0.02) for j in range(4)] + [0.01]
            w8.append([x / sum(d) for x in d])
    for r in range(rings - 1):
        for k in range(4):
            a, b = r * 4 + k, r * 4 + (k + 1) % 4
            idx += [a, a + 4, b + 4, a, b + 4, b]
    # skin joints in another order than the nodes, with one (5) that a tiny weight names
    order = [3, 1, 2, 4, 5]
    slot = [1, 2, 0, 3, 4]          # chain joint k is skin joint slot[k]
    j0, j1, k0, k1 = [], [], [], []
    for w in w8:
        js, ws = [0] * 8, [0.0] * 8
        for i, x in enumerate(w):
            js[i + 2] = slot[i]     # spread over both sets
            ws[i + 2] = x
        j0.append(js[:4]); j1.append(js[4:]); k0.append(ws[:4]); k1.append(ws[4:])
    chain_t = [(0, 0, 0), (0, 100, 0), (0, 100, 0), (0, 100, 0)]
    chain_q = [axis(0, 1, 0, 30), axis(1, 0, 0, 10), axis(0, 0, 1, -15), (0, 0, 0, 1)]
    arm = trs((1.0, 2.0, 0.0), axis(1, 0, 0, -90), (0.01, 0.01, 0.01))
    nodes = [
        {'name': 'Armature', 'matrix': columns(arm), 'children': [1, 5]},
        {'name': 'A', 'translation': chain_t[0], 'rotation': chain_q[0], 'children': [2]},
        {'name': 'B', 'translation': chain_t[1], 'rotation': chain_q[1], 'children': [3]},
        {'name': 'C', 'translation': chain_t[2], 'rotation': chain_q[2], 'children': [4]},
        {'name': 'D', 'translation': chain_t[3], 'rotation': chain_q[3]},
        {'name': 'Loose', 'translation': [5, 0, 0]},
        {'name': 'Box', 'mesh': 0, 'skin': 0, 'translation': [9, 9, 9]},     # ignored: joints place it
        {'name': 'Unrelated', 'translation': [1, 1, 1]},
    ]
    # bound straight: joint k at (0, 100k, 0) of the mesh, whatever the rest pose is now
    binds = [trs((0, -100.0 * k, 0), (0, 0, 0, 1), (1, 1, 1)) for k in range(4)] + [trs((-5, 0, 0), (0, 0, 0, 1), (1, 1, 1))]
    ibm = [None] * 5
    for k in range(5):
        ibm[slot[k]] = binds[k]

    def out(rows, typ): return g.floats(rows, typ)
    samplers, channels, truth = [], [], {}

    def channel(node, path_, times, rows, mode, short=False):
        t = g.floats([(x,) for x in times], 'SCALAR', True)
        if short:
            o = g.accessor(g.view(b''.join(struct.pack('<4h', *[int(round(c * 32767)) for c in r]) for r in rows)), 5122, len(rows), 'VEC4', normalized=True)
        else:
            o = out(rows, 'VEC4' if path_ == 'rotation' else 'VEC3')
        samplers.append({'input': t, 'output': o, 'interpolation': mode})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path_}})
        truth[node, path_] = (times, rows, mode)
    # the clip runs from 1 s to 3 s: it is trimmed to start at 0
    channel(1, 'translation', [1.0, 2.0, 3.0], [(0, 0, 0), (40, 10, 0), (0, 0, 0)], 'LINEAR')
    channel(2, 'rotation', [1.0, 3.0], [axis(1, 0, 0, 10), axis(1, 0, 0, 160)], 'LINEAR', short=True)
    channel(2, 'scale', [1.0, 3.0], [(1, 1, 1), (1, 1, 1)], 'LINEAR')        # as the rest: dropped
    q0, q1 = axis(0, 0, 1, -15), axis(0, 0, 1, 45)
    z = (0, 0, 0, 0)
    channel(3, 'rotation', [1.0, 3.0], [z, q0, (0, 0, 0.5, 0), (0, 0, 0.2, 0), q1, z], 'CUBICSPLINE')
    channel(4, 'scale', [1.0, 2.0, 3.0], [(1, 1, 1), (1.5, 1.5, 1.5), (1, 1, 1)], 'STEP')
    channel(4, 'translation', [1.0], [(0, 120, 0)], 'LINEAR')                # constant
    channels.append({'sampler': 0, 'target': {'node': 7, 'path': 'translation'}})   # not a joint

    def at(node, path_, t, rest):
        if (node, path_) not in truth:
            return rest
        times, rows, mode = truth[node, path_]
        i = max([k for k, x in enumerate(times) if x <= t] or [0])
        per = 3 if mode == 'CUBICSPLINE' else 1
        a = rows[i * per + (1 if per == 3 else 0)]
        if i + 1 == len(times) or mode == 'STEP':
            return a
        dt = times[i + 1] - times[i]
        u = (t - times[i]) / dt
        b = rows[(i + 1) * per + (1 if per == 3 else 0)]
        if per == 3:
            m0, m1 = mul(rows[i * 3 + 2], dt), mul(rows[(i + 1) * 3], dt)
            v = add(add(mul(a, 2 * u**3 - 3 * u**2 + 1), mul(m0, u**3 - 2 * u**2 + u)),
                    add(mul(b, 3 * u**2 - 2 * u**3), mul(m1, u**3 - u**2)))
            return unit(v) if path_ == 'rotation' else v
        return slerp(a, b, u) if path_ == 'rotation' else add(a, mul(sub(b, a), u))

    def skinned(t):
        world = [arm]
        for k in range(4):
            tr = at(k + 1, 'translation', t, chain_t[k])
            q = at(k + 1, 'rotation', t, chain_q[k])
            s = at(k + 1, 'scale', t, (1, 1, 1))
            world.append(mm(world[-1], trs(tr, q, s)))
        world.append(mm(arm, trs((5, 0, 0), (0, 0, 0, 1), (1, 1, 1))))
        verts = []
        for p, w in zip(pos, w8):
            keep = sorted(range(5), key=lambda i: -w[i])[:4]
            total = sum(w[i] for i in keep)
            v = (0, 0, 0)
            for i in keep:
                v = add(v, mul(mv(mm(world[i + 1], binds[i]), p), w[i] / total))
            verts.append(v)
        return verts
    expected = []
    # times on the converted clip's own frames (30 a second), so resampling adds nothing
    for f in (0, 13, 29, 31, 47, 60):
        flat = [round(c, 6) for v in skinned(1.0 + f / 30.0) for c in v]
        expected.append({'time': f / 30.0, 'positions': flat})

    prim = {'attributes': {'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats(nrm, 'VEC3'),
                           'JOINTS_0': u8x4(g, j0, False),
                           'WEIGHTS_0': g.floats(k0, 'VEC4'),
                           'JOINTS_1': g.accessor(g.view(b''.join(struct.pack('<4H', *r) for r in j1)), 5123, len(j1), 'VEC4'),
                           'WEIGHTS_1': g.floats(k1, 'VEC4')},
            'indices': g.indices(idx, 5123)}
    ib = g.accessor(g.view(b''.join(struct.pack('<16f', *columns(m)) for m in ibm)), 5126, 5, 'MAT4')
    skin_nodes = [None] * 5
    for k in range(5):
        skin_nodes[slot[k]] = k + 1
    g.write(path, {'scene': 0, 'scenes': [{'nodes': [0, 6, 7]}], 'nodes': nodes, 'meshes': [{'primitives': [prim]}],
                   'skins': [{'joints': skin_nodes, 'inverseBindMatrices': ib}],
                   'animations': [{'name': 'Bend', 'samplers': samplers, 'channels': channels}],
                   'extras': {'expected': expected}})


if __name__ == '__main__':
    model = os.path.join(ROOT, 'samples', 'model', 'data')
    data = os.path.join(ROOT, 'samples', 'character', 'data')
    os.makedirs(data, exist_ok=True)
    write_rig(os.path.join(model, 'rig.glb'))
    worn = os.path.join(ROOT, 'samples', 'cloth', 'data')
    os.makedirs(worn, exist_ok=True)
    write_character(os.path.join(worn, 'cloaked.glb'), 0.038, cloaked=True)
    write_character(os.path.join(data, 'crowd.glb'), 0.038)
    write_character(os.path.join(data, 'character.glb'), 0.0245)
