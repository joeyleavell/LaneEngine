"""Writes Cockpit's meshes (assets/cockpit.glb) and scene (scenes/cockpit.lscene). Running it again
overwrites changes made in the editor.

    python samples/games/cockpit/tools/make_scene.py

In metres, y up, -z ahead. The jet's own origin is on the cockpit's floor under the pilot's eyes.
"""
import json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(GAME)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'assetc'))
from make_test_glbs import Glb

random.seed(11)
MATERIALS = [
    ('Grass', [0.10, 0.17, 0.06], 0.95, 0.0), ('Road', [0.30, 0.30, 0.29], 0.9, 0.0),
    ('Concrete', [0.45, 0.43, 0.40], 0.85, 0.0), ('Rock', [0.22, 0.20, 0.18], 0.95, 0.0),
    ('Hull', [0.33, 0.36, 0.39], 0.45, 0.0), ('Tub', [0.06, 0.07, 0.08], 0.8, 0.0),
    ('Panel', [0.13, 0.14, 0.15], 0.6, 0.0), ('Screen', [0.02, 0.10, 0.06], 0.15, 0.0),
    ('Grip', [0.65, 0.22, 0.04], 0.5, 0.0), ('Glove', [0.62, 0.60, 0.55], 0.8, 0.0)]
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


meshes, entities = [], []


def add(name, parent, part=None, material=None, at=(0, 0, 0), **more):
    e = {'name': name, 'parent': parent, 'visible': True, 'position': list(at), 'rotation': [0, 0, 0, 1], 'scale': 1.0}
    if part:
        meshes.append((name, part, M[material]))
        e.update(mesh=len(meshes) - 1, material=M[material])
    entities.append({**e, **more})
    return len(entities) - 1


# The land: roads every 500 m, a town, hills around it
R = 8000
land = add('Land', -1)
add('Ground', land, box(-R, -2, -R, R, 0, R), 'Grass')
add('Roads', land, join(*[box(k * 500 - 5, 0, -R, k * 500 + 5, 0.4, R) for k in range(-15, 16)],
                        *[box(-R, 0, k * 500 - 5, R, 0.3, k * 500 + 5) for k in range(-15, 16)]), 'Road')
town = []
for _ in range(260):
    x, z = random.gauss(0, 900), random.gauss(-2600, 900)
    if min(abs((c + 250) % 500 - 250) for c in (x, z)) < 40:
        continue
    w, d, h = random.uniform(10, 28), random.uniform(10, 28), random.uniform(8, 30) + max(0, random.gauss(0, 35))
    town.append(box(x - w, 0, z - d, x + w, h, z + d))
add('Town', land, join(*town), 'Concrete')
hills = []
for k in range(46):
    a, far = k / 46 * math.tau, random.uniform(5200, 7200)
    x, z, r, h = far * math.cos(a), far * math.sin(a), random.uniform(400, 900), random.uniform(180, 620)
    t = r * random.uniform(0.05, 0.3)
    hills.append(solid((x - r, z - r, x + r, z + r, -1), (x - t, z - t, x + t, z + t, h)))
add('Hills', land, join(*hills), 'Rock')

# The jet. The game moves it; everything under it is in the cockpit's own space.
jet = add('Jet', -1, at=(0, 400, 1500), components={'jet': {}})
add('Tub', jet, join(box(-0.46, -0.06, -0.95, 0.46, 0.0, 0.62),
                     sides(lambda s: mirrored(s, 0.24, 0.0, -0.62, 0.42, 0.58, 0.45)),
                     box(-0.24, 0.0, 0.05, 0.24, 0.42, 0.40), box(-0.22, 0.42, 0.24, 0.22, 1.22, 0.38)), 'Tub')
add('Dash', jet, solid((-0.42, -0.95, 0.42, -0.62, 0.35), (-0.36, -0.95, 0.36, -0.70, 0.88)), 'Panel')
add('Screens', jet, join(*[box(x - 0.085, y - 0.085, z - 0.03, x + 0.085, y + 0.085, z)
                           for x, y, z in ((-0.2, 0.68, -0.655), (0.2, 0.68, -0.655), (0.0, 0.52, -0.63))]), 'Screen')
add('Hull', jet, join(
    sides(lambda s: mirrored(s, 0.42, -0.2, -1.0, 0.50, 0.80, 0.80)),
    solid((-0.22, -5.2, 0.22, -0.95, 0.10), (-0.10, -4.6, 0.10, -0.95, 0.42)),
    solid((-0.50, -2.6, 0.50, -0.95, -0.20), (-0.36, -2.2, 0.36, -0.95, 0.74)),
    box(-0.50, -0.2, 0.62, 0.50, 1.05, 7.0),
    sides(lambda s: solid(*[(min(s * 0.5, s * o), z0, max(s * 0.5, s * o), z1, y)
                            for o, z0, z1, y in ((5.0, 2.6, 4.6, 0.16), (4.9, 2.7, 4.5, 0.28))])),
    sides(lambda s: solid((s * 0.45 - 0.05, 5.2, s * 0.45 + 0.05, 7.4, 1.0), (s * 1.0 - 0.03, 6.4, s * 1.0 + 0.03, 7.6, 2.7))),
    # the canopy's frame
    sides(lambda s: solid((s * 0.46 - 0.02, -0.66, s * 0.46 + 0.02, -0.61, 0.80), (s * 0.27 - 0.02, -0.46, s * 0.27 + 0.02, -0.41, 1.50))),
    box(-0.29, 1.48, -0.46, 0.29, 1.52, -0.41)), 'Hull')
stick = add('Stick', jet, join(box(-0.012, 0, -0.012, 0.012, 0.20, 0.012), box(-0.04, -0.02, -0.04, 0.04, 0.02, 0.04)),
            'Panel', at=(0, 0.42, -0.36))
add('Stick grip', stick, solid((-0.018, -0.022, 0.018, 0.022, 0.18), (-0.024, -0.030, 0.024, 0.024, 0.32)), 'Grip')
lever = add('Throttle', jet, join(box(-0.03, -0.03, -0.05, 0.03, 0.03, 0.05), box(-0.008, -0.09, -0.012, 0.008, -0.03, 0.012)),
            'Grip', at=(-0.33, 0.67, -0.23))
for name in ('Left hand', 'Right hand'):
    add(name, jet, join(box(-0.016, -0.05, -0.045, 0.016, 0.05, 0.045), box(-0.014, -0.14, -0.042, 0.014, -0.05, 0.042)), 'Glove')

add('Sun', -1, light={'kind': 'directional', 'color': [1, 0.96, 0.9], 'intensity': 2.9, 'shadows': True})
entities[-1]['rotation'] = [0.2369, 0, -0.2106, 0.9484]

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
env = json.load(open(os.path.join(ROOT, 'samples', 'games', 'joyride', 'scenes', 'joyride.lscene'), encoding='utf-8'))['environment']
env.update({'shadow_distance': 600.0})
text = json.dumps({'version': 1, 'environment': env}, indent=2)[:-2]
for key, table in (
        ('assets', [{'kind': 'file', 'path': 'assets/cockpit.glb', 'bounds': [0, 0, 0, 12000]}]),
        ('materials', [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': m, 'model': 0, 'model_material': i}
                       for i, (n, c, r, m) in enumerate(MATERIALS)]),
        ('meshes', [{'asset': 0, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(bounds)]), ('entities', entities)):
    text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in table) + '\n  ]'
with open(os.path.join(GAME, 'scenes', 'cockpit.lscene'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(text + '\n}\n')
print(len(entities), 'entities,', len(meshes), 'meshes')
