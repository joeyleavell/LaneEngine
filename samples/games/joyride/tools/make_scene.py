"""Writes Joyride's meshes (assets/course.glb) and scene (scenes/joyride.lscene): three vehicles and a course to drive
them over. Running it again overwrites changes made in the editor.

    python samples/games/joyride/tools/make_scene.py

In metres, x to the east, -z ahead of where the vehicles start:

    ahead     speed bumps, a jump over a gap, a wall of crates; past them the loop
    left      a hill with a flat top to stop on, a seesaw, a plank bridge
    right     ice, and rolling bumps for the buggy
"""
import json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(GAME)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'assetc'))
from make_test_glbs import Glb

random.seed(7)
TAU = math.tau
MATERIALS = [
    ('Asphalt dark', [0.095, 0.100, 0.110], 0.92, 0.0), ('Asphalt light', [0.125, 0.130, 0.140], 0.92, 0.0),
    ('Concrete', [0.42, 0.41, 0.39], 0.85, 0.0), ('Orange', [0.80, 0.26, 0.05], 0.55, 0.0),
    ('Wood', [0.50, 0.33, 0.17], 0.75, 0.0), ('Ice', [0.62, 0.78, 0.88], 0.08, 0.0),
    ('Tyre', [0.025, 0.025, 0.027], 0.90, 0.0), ('Rim', [0.70, 0.71, 0.73], 0.30, 1.0),
    ('Glass', [0.03, 0.04, 0.05], 0.06, 0.0), ('Red paint', [0.55, 0.03, 0.025], 0.28, 0.0),
    ('Yellow paint', [0.82, 0.50, 0.04], 0.35, 0.0), ('Blue paint', [0.04, 0.14, 0.38], 0.32, 0.0),
    ('Dark metal', [0.10, 0.10, 0.11], 0.45, 1.0), ('White', [0.80, 0.80, 0.78], 0.60, 0.0),
    ('Dirt', [0.27, 0.19, 0.12], 0.95, 0.0), ('Headlight', [0.95, 0.93, 0.85], 0.15, 0.0),
    ('Tail light', [0.60, 0.02, 0.02], 0.25, 0.0)]
M = {name: i for i, (name, *_) in enumerate(MATERIALS)}


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    l = math.sqrt(sum(x * x for x in a)) or 1.0
    return tuple(x / l for x in a)


# ---------------------------------------------------------------------------
# Meshes: (positions, normals, indices)

def flat(faces):
    """Faces with corners of their own, counter-clockwise from outside."""
    pos, nrm, idx = [], [], []
    for f in faces:
        n, b = unit(cross(sub(f[1], f[0]), sub(f[2], f[0]))), len(pos)
        pos += f
        nrm += [n] * len(f)
        for k in range(1, len(f) - 1):
            idx += [b, b + k, b + k + 1]
    return pos, nrm, idx


def box(half, at=(0, 0, 0)):
    x, y, z = half
    p = [(at[0] + sx * x, at[1] + sy * y, at[2] + sz * z) for sy in (-1, 1) for sz in (-1, 1) for sx in (-1, 1)]
    return flat([[p[a] for a in q] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])


def hexa(low, high):
    """A box whose top is another rectangle: ((x0, z0, x1, z1), y) below and above."""
    (a, y0), (b, y1) = low, high
    p = [(a[0], y0, a[1]), (a[2], y0, a[1]), (a[0], y0, a[3]), (a[2], y0, a[3]),
         (b[0], y1, b[1]), (b[2], y1, b[1]), (b[0], y1, b[3]), (b[2], y1, b[3])]
    return flat([[p[i] for i in q] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])


def join(*parts):
    pos, nrm, idx = [], [], []
    for p, n, i in parts:
        idx += [k + len(pos) for k in i]
        pos += p
        nrm += n
    return pos, nrm, idx


def lathe(profile, sides, axis='x'):
    """(along, radius) points turned round an axis, with hard edges."""
    faces = []
    put = (lambda a, y, z: (a, y, z)) if axis == 'x' else (lambda a, y, z: (z, a, y))
    for (a0, r0), (a1, r1) in zip(profile, profile[1:]):
        for k in range(sides):
            u, v = TAU * k / sides, TAU * (k + 1) / sides
            q = [put(a0, r0 * math.cos(u), r0 * math.sin(u)), put(a1, r1 * math.cos(u), r1 * math.sin(u)),
                 put(a1, r1 * math.cos(v), r1 * math.sin(v)), put(a0, r0 * math.cos(v), r0 * math.sin(v))]
            if r0 < 1e-6: q = q[:3]
            elif r1 < 1e-6: q = [q[0], q[1], q[3]]
            faces.append(q[::-1])
    return flat(faces)


def tyre(r, w):
    b = 0.12 * r
    return lathe([(-w, r * 0.62), (-w, r - b), (-w + b, r), (w - b, r), (w, r - b), (w, r * 0.62)], 28)


def rim(r, w):
    """A dish and five spokes, so that one sees it turn."""
    parts = [lathe([(-w * 0.9, 0.0), (-w * 0.9, r * 0.62), (w * 0.9, r * 0.62), (w * 0.9, 0.0)], 28)]
    for k in range(5):
        a = TAU * k / 5
        c, s = math.cos(a), math.sin(a)
        for side in (-1, 1):
            p, n, i = box((0.02, r * 0.27, r * 0.07), (side * w * 0.96, r * 0.32, 0))
            turn = lambda q: (q[0], q[1] * c - q[2] * s, q[1] * s + q[2] * c)
            parts.append(([turn(q) for q in p], [turn(q) for q in n], i))
    return join(*parts)


def strip(rows, both=False):
    """A surface through rows of points, smooth along them."""
    pos, nrm, idx = [], [], []
    n, m = len(rows), len(rows[0])
    for i in range(n):
        for k in range(m):
            along = sub(rows[min(i + 1, n - 1)][k], rows[max(i - 1, 0)][k])
            across = sub(rows[i][min(k + 1, m - 1)], rows[i][max(k - 1, 0)])
            pos.append(rows[i][k])
            nrm.append(unit(cross(across, along)))
    for i in range(n - 1):
        for k in range(m - 1):
            a, b, c, d = i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k
            idx += [a, b, c, a, c, d]
    if both:
        b = len(pos)
        pos += pos[:b]
        nrm += [tuple(-x for x in v) for v in nrm[:b]]
        idx += [b + i for t in range(0, len(idx), 3) for i in (idx[t], idx[t + 2], idx[t + 1])]
    return pos, nrm, idx


def tiles(side, size, odd):
    faces, n = [], int(side / size)
    for i in range(n):
        for k in range(n):
            if (i + k) % 2 == odd:
                x, z = i * size - side / 2, k * size - side / 2
                faces.append([(x, 0, z), (x, 0, z + size), (x + size, 0, z + size), (x + size, 0, z)])
    return flat(faces)


meshes = []          # (name, mesh, material)
entities = []


def mesh(name, part, material):
    meshes.append((name, part, M[material]))
    return len(meshes) - 1


def axis(v, degrees):
    a = math.radians(degrees) / 2
    return [round(c * math.sin(a), 6) for c in v] + [round(math.cos(a), 6)]


def add(name, at=(0, 0, 0), parent=-1, turn=(0, 0, 0, 1), m=None, **more):
    e = {'name': name, 'parent': parent, 'visible': True, 'position': [round(c, 4) for c in at],
         'rotation': list(turn), 'scale': 1.0}
    if m is not None:
        e['mesh'], e['material'] = m, meshes[m][2]
    e.update(more)
    entities.append(e)
    return len(entities) - 1


def hits(half, at=(0, 0, 0)):
    return {'shape': 'box', 'center': [round(c, 4) for c in at], 'half': [round(c, 4) for c in half]}


# ---------------------------------------------------------------------------
# Ground

SIDE = 600
floor = add('Ground', collider=hits((SIDE / 2, 1, SIDE / 2), (0, -1, 0)))
add('Ground dark', parent=floor, m=mesh('Ground dark', tiles(SIDE, 7.5, 0), 'Asphalt dark'))
add('Ground light', parent=floor, m=mesh('Ground light', tiles(SIDE, 7.5, 1), 'Asphalt light'))
course = add('Course')


def block(name, half, at, material, turn=(0, 0, 0, 1), body=None, parent=course, **more):
    if body:
        more['body'] = body
        parent = -1
    return add(name, at, parent, turn, mesh(name, box(half), material), collider=hits(half), **more)


def ramp(name, x, z, wide, rise, run, material, turn=0.0, parent=course):
    """A wedge whose foot is at (x, 0, z) and which rises towards -z."""
    w = wide / 2
    lo, hi = [(-w, 0, 0), (w, 0, 0)], [(-w, 0, -run), (w, 0, -run), (-w, rise, -run), (w, rise, -run)]
    faces = [[lo[0], lo[1], hi[3], hi[2]], [hi[0], hi[2], hi[3], hi[1]], [lo[0], hi[2], hi[0]], [lo[1], hi[1], hi[3]],
             [lo[0], hi[0], hi[1], lo[1]]]
    return add(name, (x, 0, z), parent, axis((0, 1, 0), turn), mesh(name, flat(faces), material),
               collider={'shape': 'mesh'})


# Ahead: bumps, the jump, crates.
for k in range(6):
    block(f'Speed bump {k + 1}', (5, 0.06, 0.25), (0, 0.04, -22 - k * 3.5), 'Yellow paint' if k % 2 else 'White')
ramp('Jump', 0, -62, 9, 2.2, 12, 'Orange')
ramp('Landing', 0, -104, 11, 2.0, 16, 'Concrete', 180)
wood = {'kind': 'dynamic', 'density': 90, 'friction': 0.6}
crate = mesh('Crate', box((0.5, 0.5, 0.5)), 'Wood')
for row in range(4):
    for k in range(8 - row):
        add(f'Crate {row + 1}.{k + 1}', (-3.6 + k * 1.03 + row * 0.51, 0.5 + row * 1.0, -138), m=crate,
            collider=hits((0.5, 0.5, 0.5)), body=wood)
# Posts to weave through on the way back.
post = mesh('Post', join(lathe([(-0.45, 0.0), (-0.45, 0.16), (0.45, 0.09), (0.45, 0.0)], 14, 'y')), 'Orange')
for k in range(9):
    add(f'Post {k + 1}', (14, 0.46, -30 - k * 11), m=post, collider=hits((0.13, 0.45, 0.13)),
        body={'kind': 'dynamic', 'mass': 6, 'friction': 0.6})

# The loop: in at the bottom, out beside it.
R, WIDE, ASIDE, N = 11.0, 6.0, 6.6, 96
rows = []
for i in range(N + 1):
    u = i / N
    a = TAU * u
    ease = u - math.sin(TAU * u) / TAU
    x = 30 + ASIDE * ease
    rows.append([(x + WIDE * (k / 6 - 0.5), R - R * math.cos(a) + 0.02, -150 - R * math.sin(a)) for k in range(7)])
add('Loop', parent=course, m=mesh('Loop', strip(rows, True), 'Blue paint'), collider={'shape': 'mesh'})

# Left: a hill to stop on, a seesaw, a bridge.
ramp('Hill up', -40, -20, 10, 5, 13, 'Concrete')
block('Hill top', (5, 2.5, 6), (-40, 2.5, -39), 'Concrete')
ramp('Hill down', -40, -65, 10, 5, 20, 'Concrete', 180)
block('Seesaw foot', (1.6, 0.45, 0.2), (-40, 0.45, -88), 'Dark metal')
s = block('Seesaw', (1.8, 0.10, 6.0), (-40, 1.02, -88), 'Wood', body={'kind': 'dynamic', 'mass': 500, 'friction': 0.6,
                                                                    'angular_damping': 0.6})
add('Seesaw hinge', (0, 0, 0), s, axis((0, 0, 1), 90),
    joint={'kind': 'hinge', 'to': 'Seesaw foot', 'low': -14, 'high': 14})
PLANKS, LONG = 16, 1.0
ramp('Bridge up', -40, -110, 5, 2.2, 10, 'Concrete')
block('Bridge end 1', (2.5, 1.1, 1.5), (-40, 1.1, -121.5), 'Concrete')
first = -123.0
for k in range(PLANKS):
    p = block(f'Plank {k + 1}', (2.0, 0.09, LONG / 2 - 0.02), (-40, 2.11, first - (k + 0.5) * LONG), 'Wood',
              body={'kind': 'dynamic', 'mass': 160, 'friction': 0.6, 'angular_damping': 0.8})
    add(f'Plank joint {k + 1}', (0, 0, LONG / 2), p, axis((0, 0, 1), 90),
        joint={'kind': 'hinge', 'to': f'Plank {k}' if k else 'Bridge end 1'})
    if k == PLANKS - 1:
        add('Plank joint last', (0, 0, -LONG / 2), p, axis((0, 0, 1), 90), joint={'kind': 'hinge', 'to': 'Bridge end 2'})
end = first - PLANKS * LONG
block('Bridge end 2', (2.5, 1.1, 1.5), (-40, 1.1, end - 1.5), 'Concrete')
ramp('Bridge down', -40, end - 13, 5, 2.2, 10, 'Concrete', 180)

# Right: ice, and rolling ground.
block('Ice', (14, 0.05, 22), (52, -0.03, -45), 'Ice', body={'kind': 'fixed', 'friction': 0.05})
rows = []
for i in range(61):
    row = []
    for k in range(41):
        x, z = 40 + k, -85 - i
        edge = min(1.0, min(k, 40 - k, i, 60 - i) / 5)
        h = 0.55 * (math.sin(x * 0.62) * math.sin(z * 0.55) + 0.55 * math.sin(x * 0.23 + z * 0.31) + 0.75)
        row.append((x, 0.02 + max(h, 0.0) * edge, z))
    rows.append(row)
add('Rolling ground', (28, 0, 0), course, m=mesh('Rolling ground', strip(rows), 'Dirt'), collider={'shape': 'mesh'})


# ---------------------------------------------------------------------------
# Vehicles: x right, -z ahead, the entity at the middle of the chassis' collider

def vehicle(name, at, half, mass, car, parts, wheels, turn=0.0):
    e = add(name, at, turn=axis((0, 1, 0), turn), collider=hits(half),
            body={'kind': 'dynamic', 'mass': mass, 'friction': 0.25, 'linear_damping': 0.0, 'angular_damping': 0.1},
            components={'car': car})
    for pname, part, material in parts:
        add(f'{name} {pname}', parent=e, m=mesh(f'{name} {pname}', part, material))
    made = {}
    for wname, place, r, w, more in wheels:
        if (r, w) not in made:
            made[(r, w)] = (mesh(f'{name} tyre {len(made) + 1}', tyre(r, w), 'Tyre'),
                            mesh(f'{name} rim {len(made) + 1}', rim(r, w), 'Rim'))
        t, m = made[(r, w)]
        k = add(f'{name} {wname}', place, e, m=t, components={'wheel': {'radius': r, **more}})
        add(f'{name} {wname} rim', (0, 0, 0), k, m=m)
    return e


def four(x, front, back, y, r, w, drive, **more):
    out = []
    for z, end, steer in ((front, 'front', 1), (back, 'back', 0)):
        for side in (-1, 1):
            out.append((f'{end} {"left" if side < 0 else "right"}', (side * x, y, z), r, w,
                        {'steer': steer, 'drive': drive[0] if steer else drive[1], 'brake': 1.3 if steer else 0.7,
                         'handbrake': 0 if steer else 1, 'axle': 0 if steer else 1, **more}))
    return out


# Its collider's middle is 0.62 above the ground.
vehicle('Coupe', (0, 0.62, 6), (0.88, 0.28, 2.1), 1300,
        {'torque': 330, 'grip': 1.1, 'bounce': 1.9, 'damping': 0.5, 'travel': 0.22, 'steer': 34, 'brakes': 9500, 'downforce': 0.5,
         'final_drive': 3.9, 'anti_roll': 0.6},
        [('body', join(hexa(((-0.88, -2.1, 0.88, 2.1), -0.30), ((-0.90, -2.15, 0.90, 2.12), 0.02)),
                       hexa(((-0.90, -2.15, 0.90, 2.12), 0.02), ((-0.80, -1.95, 0.80, 2.05), 0.27)),
                       box((0.80, 0.02, 0.16), (0, 0.50, 2.0)), box((0.03, 0.10, 0.10), (-0.6, 0.40, 2.0)),
                       box((0.03, 0.10, 0.10), (0.6, 0.40, 2.0))), 'Red paint'),
         ('cabin', hexa(((-0.74, -0.75, 0.74, 1.45), 0.27), ((-0.58, -0.05, 0.58, 0.95), 0.68)), 'Glass'),
         ('roof', hexa(((-0.58, -0.06, 0.58, 0.96), 0.68), ((-0.54, 0.0, 0.54, 0.90), 0.72)), 'Red paint'),
         ('headlights', join(box((0.20, 0.06, 0.03), (-0.6, 0.02, -2.14)), box((0.20, 0.06, 0.03), (0.6, 0.02, -2.14))), 'Headlight'),
         ('tail lights', join(box((0.22, 0.05, 0.03), (-0.6, 0.08, 2.11)), box((0.22, 0.05, 0.03), (0.6, 0.08, 2.11))), 'Tail light')],
        four(0.80, -1.32, 1.30, -0.28, 0.34, 0.12, (0, 1)))

vehicle('Buggy', (7, 0.80, 6), (0.62, 0.24, 1.5), 700,
        {'torque': 190, 'grip': 1.15, 'bounce': 1.5, 'damping': 0.5, 'travel': 0.48, 'steer': 38, 'brakes': 5200, 'downforce': 0,
         'final_drive': 5.0, 'anti_roll': 0.25, 'air_control': 2.5},
        [('tub', join(hexa(((-0.45, -1.45, 0.45, 1.3), -0.24), ((-0.62, -1.2, 0.62, 1.3), 0.12)),
                      box((0.30, 0.10, 0.35), (0, 0.02, -1.45))), 'Yellow paint'),
         ('cage', join(*[box((0.03, 0.42, 0.03), (sx * 0.55, 0.52, z)) for sx in (-1, 1) for z in (-0.35, 0.75)],
                       *[box((0.58, 0.03, 0.03), (0, 0.94, z)) for z in (-0.35, 0.75)],
                       *[box((0.03, 0.03, 0.56), (sx * 0.55, 0.94, 0.2)) for sx in (-1, 1)],
                       box((0.36, 0.22, 0.30), (0, 0.20, 1.15))), 'Dark metal'),
         ('seats', join(*[join(box((0.20, 0.05, 0.22), (sx * 0.27, 0.15, 0.25)), box((0.20, 0.28, 0.05), (sx * 0.27, 0.40, 0.48)))
                          for sx in (-1, 1)]), 'Tyre')],
        four(0.85, -1.25, 1.10, -0.38, 0.42, 0.15, (0.4, 0.6)))

truck_wheels = []
for n, (z, steer, drive) in enumerate(((-2.35, 1, 0), (1.15, 0, 1), (2.35, 0, 1))):
    for side in (-1, 1):
        truck_wheels.append((f'axle {n + 1} {"left" if side < 0 else "right"}', (side * 1.02, -0.72, z), 0.50, 0.16,
                             {'steer': steer, 'drive': drive, 'brake': 1, 'handbrake': drive, 'axle': n}))
vehicle('Truck', (-7, 1.22, 7), (1.15, 0.50, 3.4), 7500,
        {'torque': 1500, 'grip': 0.95, 'bounce': 1.5, 'damping': 0.55, 'travel': 0.30, 'steer': 34, 'brakes': 48000, 'downforce': 0,
         'final_drive': 4.4, 'anti_roll': 1.0, 'redline': 3200},
        [('frame', join(box((0.45, 0.14, 3.3), (0, -0.36, 0.05)), box((1.12, 0.14, 0.12), (0, -0.42, -3.36))), 'Dark metal'),
         ('cab', join(hexa(((-1.12, -3.35, 1.12, -1.35), -0.25), ((-1.12, -3.35, 1.12, -1.35), 0.55)),
                      hexa(((-1.12, -3.35, 1.12, -1.35), 1.25), ((-1.06, -3.10, 1.06, -1.42), 1.42))), 'Blue paint'),
         ('windows', hexa(((-1.10, -3.32, 1.10, -1.38), 0.55), ((-1.08, -3.10, 1.08, -1.38), 1.25)), 'Glass'),
         ('bed', join(box((1.15, 0.06, 2.25), (0, -0.10, 1.12)), box((0.05, 0.36, 2.25), (-1.10, 0.30, 1.12)),
                      box((0.05, 0.36, 2.25), (1.10, 0.30, 1.12)), box((1.10, 0.36, 0.05), (0, 0.30, -1.08)),
                      box((1.10, 0.36, 0.05), (0, 0.30, 3.32))), 'White')],
        truck_wheels)

add('Sun', (0, 12, 0), turn=[0.2369, 0, -0.2106, 0.9484],
    light={'kind': 'directional', 'color': [1, 0.96, 0.9], 'intensity': 2.9, 'shadows': True})

g = Glb()
gm, nodes, bounds = [], [], []
for name, (pos, nrm, idx), material in meshes:
    uv = [((p[0] + p[1] * 0.5) * 0.25, (p[2] + p[1] * 0.5) * 0.25) for p in pos]
    gm.append({'name': name, 'primitives': [{'attributes': {
        'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats(nrm, 'VEC3'), 'TEXCOORD_0': g.floats(uv, 'VEC2')},
        'indices': g.indices(idx, 5123 if len(pos) < 65535 else 5125), 'material': material}]})
    nodes.append({'name': name, 'mesh': len(gm) - 1})
    lo, hi = [min(p[i] for p in pos) for i in range(3)], [max(p[i] for p in pos) for i in range(3)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    bounds.append([round(c, 4) for c in mid] + [round(max(math.dist(p, mid) for p in pos), 4)])
g.write(os.path.join(GAME, 'assets', 'course.glb'), {
    'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': gm,
    'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1.0], 'roughnessFactor': r, 'metallicFactor': m}}
                  for n, c, r, m in MATERIALS]})
env = json.load(open(os.path.join(ROOT, 'samples', 'games', 'throng', 'scenes', 'throng.lscene'), encoding='utf-8'))['environment']
env.update({'sky_mode': 'atmosphere', 'sun_through_air': True, 'shadow_distance': 160.0, 'cluster_far': 800.0,
            'exposure': 2.2})
head = {'version': 1, 'environment': env}
text = json.dumps(head, indent=2)[:-2]
for key, table in (
        ('assets', [{'kind': 'file', 'path': 'assets/course.glb', 'bounds': [0, 0, 0, 300]}]),
        ('materials', [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': m, 'model': 0, 'model_material': i}
                       for i, (n, c, r, m) in enumerate(MATERIALS)]),
        ('meshes', [{'asset': 0, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(bounds)]), ('entities', entities)):
    text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in table) + '\n  ]'
with open(os.path.join(GAME, 'scenes', 'joyride.lscene'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(text + '\n}\n')
print(len(entities), 'entities,', len(meshes), 'meshes')
