"""Writes Cockpit's meshes (assets/cockpit.glb) and scene (scenes/cockpit.lscene). Running it again
overwrites changes made in the editor.

    python samples/games/cockpit/tools/make_scene.py

In metres, y up, -z ahead. The jet's own origin is on the cockpit's floor under the pilot's eyes.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(GAME)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'assetc'))
from make_test_glbs import Glb

MATERIALS = [
    ('Hull', [0.33, 0.36, 0.39], 0.45, 0.0), ('Tub', [0.06, 0.07, 0.08], 0.8, 0.0),
    ('Panel', [0.13, 0.14, 0.15], 0.6, 0.0), ('Button', [0.34, 0.35, 0.36], 0.6, 0.0),
    ('Grip', [0.65, 0.22, 0.04], 0.5, 0.0), ('Glove', [0.62, 0.60, 0.55], 0.8, 0.0),
    ('Olive', [0.10, 0.12, 0.06], 0.7, 0.0), ('Sand', [0.42, 0.36, 0.25], 0.9, 0.0),
    ('Steel', [0.52, 0.53, 0.52], 0.4, 0.0), ('Concrete', [0.40, 0.39, 0.37], 0.9, 0.0)]
M = {name: i for i, (name, *_) in enumerate(MATERIALS)}


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    l = math.sqrt(sum(x * x for x in a)) or 1.0
    return tuple(x / l for x in a)


def flat(faces):
    pos, nrm, idx = [], [], []
    for f in faces:
        n, b = unit(cross(sub(f[1], f[0]), sub(f[2], f[0]))), len(pos)
        pos += f
        nrm += [n] * len(f)
        for k in range(1, len(f) - 1):
            idx += [b, b + k, b + k + 1]
    return pos, nrm, idx


def solid(low, high):
    """Between two level rectangles (x0, z0, x1, z1, y)."""
    p = [(x, r[4], z) for r in (low, high) for z in (r[1], r[3]) for x in (r[0], r[2])]
    return flat([[p[a] for a in q] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])


def box(x0, y0, z0, x1, y1, z1): return solid((x0, z0, x1, z1, y0), (x0, z0, x1, z1, y1))


def join(*parts):
    pos, nrm, idx = [], [], []
    for p, n, i in parts:
        b = len(pos)
        pos, nrm, idx = pos + p, nrm + n, idx + [k + b for k in i]
    return pos, nrm, idx


def sides(f): return join(f(-1), f(1))


def mirrored(s, x0, y0, z0, x1, y1, z1):
    a, b = sorted((s * x0, s * x1))
    return box(a, y0, z0, b, y1, z1)


def spun(rings, n=12, axis=2, at=(0, 0, 0)):
    """A round thing: rings of (place along the axis, radius), closed at both ends."""
    def p(k, along, r):
        a = k / n * math.tau
        q = [r * math.cos(a), r * math.sin(a)]
        q.insert(axis, along)
        return tuple(x + y for x, y in zip(q, at))
    sign = -1 if axis == 1 else 1
    faces = [[p(k, *rings[0]) for k in range(n)][::-1], [p(k, *rings[-1]) for k in range(n)]]
    for a, b in zip(rings, rings[1:]):
        faces += [[p(k, *a), p(k + 1, *a), p(k + 1, *b), p(k, *b)] for k in range(n)]
    return flat([f[::sign] for f in faces])


def moved(part, x, y, z):
    return [(p[0] + x, p[1] + y, p[2] + z) for p in part[0]], part[1], part[2]


meshes, entities, shared = [], [], {}


def add(name, parent, part=None, material=None, at=(0, 0, 0), **more):
    e = {'name': name, 'parent': parent, 'visible': True, 'position': list(at), 'rotation': [0, 0, 0, 1], 'scale': 1.0}
    if part:
        if name not in shared:   # (one mesh for all of a name)
            shared[name] = len(meshes)
            meshes.append((name, part, M[material]))
        e.update(mesh=shared[name], material=M[material])
    entities.append({**e, **more})
    return len(entities) - 1


# The jet. The game moves it; everything under it is in the cockpit's own space.
jet = add('Jet', -1, at=(-2300, 900, 7400), components={'jet': {}})
add('Tub', jet, join(box(-0.46, -0.06, -0.95, 0.46, 0.0, 0.62),
                     sides(lambda s: mirrored(s, 0.24, 0.0, -0.62, 0.42, 0.58, 0.45)),
                     box(-0.24, 0.0, 0.05, 0.24, 0.42, 0.40), box(-0.22, 0.42, 0.24, 0.22, 1.22, 0.38)), 'Tub')
add('Dash', jet, solid((-0.42, -0.95, 0.42, -0.56, 0.35), (-0.36, -0.95, 0.36, -0.74, 0.88)), 'Panel')


def on_dash(part):
    """From (along, up the dash's face, out of it) to the cockpit: src/screens.lane has the same face."""
    turn = lambda p: (p[0], p[1] * 0.9469 + p[2] * 0.3216, p[2] * 0.9469 - p[1] * 0.3216)
    pos, nrm, idx = part
    return [tuple(a + b for a, b in zip((0.0, 0.735, -0.6907), turn(p))) for p in pos], [turn(n) for n in nrm], idx


# The game draws the screens' pictures in front of these
add('Screens', jet, on_dash(join(*[box(x - 0.105, -0.124, -0.02, x + 0.105, 0.124, 0.010) for x in (-0.24, 0.0, 0.24)])), 'Tub')
add('Buttons', jet, on_dash(join(*[box(x + k * 0.036 - 0.014, y - 0.009, 0.0, x + k * 0.036 + 0.014, y + 0.009, 0.018)
                                   for x in (-0.24, 0.0, 0.24) for k in range(-2, 3) for y in (-0.107, 0.107)])), 'Button')
add('Hull', jet, join(
    sides(lambda s: mirrored(s, 0.42, -0.2, -1.0, 0.50, 0.80, 0.80)),
    solid((-0.22, -5.2, 0.22, -0.95, 0.10), (-0.10, -4.6, 0.10, -0.95, 0.42)),
    solid((-0.50, -2.6, 0.50, -0.95, -0.20), (-0.36, -2.2, 0.36, -0.95, 0.74)),
    box(-0.50, -0.2, 0.62, 0.50, 1.05, 7.0),
    sides(lambda s: solid(*[(min(s * 0.5, s * o), z0, max(s * 0.5, s * o), z1, y)
                            for o, z0, z1, y in ((5.0, 2.6, 4.6, 0.16), (4.9, 2.7, 4.5, 0.28))])),
    sides(lambda s: solid((s * 0.45 - 0.05, 5.2, s * 0.45 + 0.05, 7.4, 1.0), (s * 1.0 - 0.03, 6.4, s * 1.0 + 0.03, 7.6, 2.7))),
    sides(lambda s: join(*[box(s * x - 0.04, -0.02, 2.9, s * x + 0.04, 0.20, 4.1) for x in (1.7, 2.6, 3.5)])),   # pylons
    # the canopy's frame
    sides(lambda s: solid((s * 0.46 - 0.02, -0.66, s * 0.46 + 0.02, -0.61, 0.80), (s * 0.27 - 0.02, -0.46, s * 0.27 + 0.02, -0.41, 1.50))),
    box(-0.29, 1.48, -0.46, 0.29, 1.52, -0.41)), 'Hull')
# The HUD's glass is drawn by the game (src/glass.lane has the same corners); this holds it
add('HUD frame', jet, join(
    box(-0.10, 0.86, -0.90, 0.10, 0.93, -0.72),
    sides(lambda s: solid((s * 0.198 - 0.004, -0.80, s * 0.198 + 0.004, -0.78, 0.87), (s * 0.198 - 0.004, -0.70, s * 0.198 + 0.004, -0.68, 1.33)))), 'Tub')
stick = add('Stick', jet, join(box(-0.012, 0, -0.012, 0.012, 0.20, 0.012), box(-0.04, -0.02, -0.04, 0.04, 0.02, 0.04)),
            'Panel', at=(0, 0.42, -0.36))
add('Stick grip', stick, solid((-0.018, -0.022, 0.018, 0.022, 0.18), (-0.024, -0.030, 0.024, 0.024, 0.32)), 'Grip')
lever = add('Throttle', jet, join(box(-0.03, -0.03, -0.05, 0.03, 0.03, 0.05), box(-0.008, -0.09, -0.012, 0.008, -0.03, 0.012)),
            'Grip', at=(-0.33, 0.67, -0.23))
for name in ('Left hand', 'Right hand'):
    add(name, jet, join(box(-0.016, -0.05, -0.045, 0.016, 0.05, 0.045), box(-0.014, -0.14, -0.042, 0.014, -0.05, 0.042)), 'Glove')

# src/bombs.lane puts these under the wings
bomb = join(spun([(-1.12, 0.02), (-0.95, 0.07), (-0.6, 0.125), (-0.2, 0.137), (0.35, 0.13), (0.8, 0.075), (1.0, 0.06)], 10),
            box(-0.19, -0.008, 0.68, 0.19, 0.008, 1.05), box(-0.008, -0.19, 0.68, 0.008, 0.19, 1.05))
for _ in range(6):
    add('Bomb', -1, bomb, 'Olive', at=(0, -50, 0))

# What there is to bomb: four sites on the road up the valley, their ground levelled in Alps.tiles
truck = join(box(-1.25, 0.9, -1.6, 1.25, 1.2, 4.2), solid((-1.2, -3.6, 1.2, -1.7, 0.7), (-1.1, -3.0, 1.1, -1.7, 2.7)), box(-1.25, 1.2, -1.4, 1.25, 3.1, 4.2),
             *[box(s * 1.1 - 0.2, 0.0, z - 0.5, s * 1.1 + 0.2, 1.0, z + 0.5) for s in (-1, 1) for z in (-2.7, 1.6, 3.2)])
tanks = join(*[spun([(0.0, 6.0), (8.0, 6.0), (9.2, 0.6)], 20, 1, (x, 0, z)) for x, z in ((-8, -7), (8, -7), (0, 8))])
store = join(box(-9, 0, -16, 9, 5, 16), solid((-10, -17, 10, 17, 5), (-0.3, -17, 0.3, 17, 8.5)))
radar = join(box(-4, 0, -4, 4, 3.2, 4), spun([(3.2, 1.1), (9.0, 0.8)], 10, 1), moved(spun([(-0.9, 1.2), (0.0, 4.6), (0.25, 4.6), (-0.5, 0.8)], 18), 0, 12.0, -0.8))
arch = [(k / 14 * math.pi) for k in range(15)]
hangar = flat([[(15 * math.cos(a), 11 * math.sin(a), -19), (15 * math.cos(b), 11 * math.sin(b), -19), (15 * math.cos(b), 11 * math.sin(b), 19), (15 * math.cos(a), 11 * math.sin(a), 19)][::-1]
               for a, b in zip(arch, arch[1:])] + [[(15 * math.cos(a), 11 * math.sin(a), z) for a in (arch if z > 0 else arch[::-1])] for z in (-19, 19)])
for name, part, material, at, turn, radius in (
        ('Truck', truck, 'Olive', (-1762, 90.04, 5615), 20, 18), ('Truck', truck, 'Olive', (-1748, 90.04, 5596), 35, 18),
        ('Truck', truck, 'Olive', (-1735, 90.04, 5578), 10, 18), ('Fuel tanks', tanks, 'Steel', (-1600, 109.8, 4640), 0, 32),
        ('Store', store, 'Sand', (-1565, 109.8, 4590), 70, 28), ('Radar', radar, 'Steel', (-1300, 133.79, 3740), 200, 24),
        ('Hangar', hangar, 'Concrete', (-640, 153.96, 2900), 25, 30)):
    k = add(name, -1, part, material, at, components={'target': {'radius': radius}})
    entities[k]['rotation'] = [0, round(math.sin(math.radians(turn) / 2), 6), 0, round(math.cos(math.radians(turn) / 2), 6)]

g = Glb()
gm, nodes, bounds = [], [], []
for name, (pos, nrm, idx), material in meshes:
    uv = [((p[0] + p[1] * 0.5) * 0.25, (p[2] + p[1] * 0.5) * 0.25) for p in pos]
    gm.append({'name': name, 'primitives': [{'attributes': {
        'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats(nrm, 'VEC3'), 'TEXCOORD_0': g.floats(uv, 'VEC2')},
        'indices': g.indices(idx, 5123), 'material': material}]})
    nodes.append({'name': name, 'mesh': len(gm) - 1})
    lo, hi = [min(p[i] for p in pos) for i in range(3)], [max(p[i] for p in pos) for i in range(3)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    bounds.append([round(c, 4) for c in mid] + [round(max(math.dist(p, mid) for p in pos), 4)])
g.write(os.path.join(GAME, 'assets', 'cockpit.glb'), {
    'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': gm,
    'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1.0], 'roughnessFactor': r, 'metallicFactor': m}}
                  for n, c, r, m in MATERIALS]})
env = json.load(open(os.path.join(ROOT, 'samples', 'outdoor', 'scenes', 'outdoor.lscene'), encoding='utf-8'))['environment']
env.update({'terrain': 'Alps.lterrain', 'ground_color': [0.20, 0.25, 0.17], 'shadow_distance': 600.0, 'ev100': 13.6, 'clouds': [
    {'kind': 'cumulus', 'coverage': 0.33, 'density': 1.0, 'base': 2600.0, 'thickness': 1100.0, 'size': 0.6, 'detail': 1.0, 'wind': 8.0, 'wind_from': 250.0},
    {'kind': 'cirrus', 'coverage': 0.35, 'density': 1.0, 'base': 8800.0, 'thickness': 500.0, 'size': 1.0, 'detail': 1.0, 'wind': 30.0, 'wind_from': 250.0}]})
text = json.dumps({'version': 1, 'environment': env}, indent=2)[:-2]
for key, table in (
        ('assets', [{'kind': 'file', 'path': 'assets/cockpit.glb', 'bounds': [0, 0, 0, 30]}]),
        ('materials', [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': m, 'model': 0, 'model_material': i}
                       for i, (n, c, r, m) in enumerate(MATERIALS)]),
        ('meshes', [{'asset': 0, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(bounds)]), ('entities', entities)):
    text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in table) + '\n  ]'
with open(os.path.join(GAME, 'scenes', 'cockpit.lscene'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(text + '\n}\n')
print(len(entities), 'entities,', len(meshes), 'meshes')
