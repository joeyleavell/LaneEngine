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
add('Screens', jet, on_dash(join(*[box(x - 0.105, -0.124, -0.02, x + 0.105, 0.102, 0.010) for x in (-0.24, 0.0, 0.24)])), 'Tub')
add('Buttons', jet, on_dash(join(*[box(x + k * 0.036 - 0.014, -0.116, 0.0, x + k * 0.036 + 0.014, -0.098, 0.018)
                                   for x in (-0.24, 0.0, 0.24) for k in range(-2, 3)])), 'Button')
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
        ('assets', [{'kind': 'file', 'path': 'assets/cockpit.glb', 'bounds': [0, 0, 0, 12]}]),
        ('materials', [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': m, 'model': 0, 'model_material': i}
                       for i, (n, c, r, m) in enumerate(MATERIALS)]),
        ('meshes', [{'asset': 0, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(bounds)]), ('entities', entities)):
    text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in table) + '\n  ]'
with open(os.path.join(GAME, 'scenes', 'cockpit.lscene'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(text + '\n}\n')
print(len(entities), 'entities,', len(meshes), 'meshes')
