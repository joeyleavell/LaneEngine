"""Writes Throng's level (assets/level.glb) and scenes (scenes/*.lscene). Nothing comes from anyone else: the figure is
Parade's own (copied from ../parade/assets, made by its tools/make_assets.py).

    python samples/games/throng/tools/make_scene.py

The level, x to the east and z to the south, in metres:

    a square in the west with columns, a cart that goes to and fro, and crates
    a wall at x 0 with three doors that slide up, and rooms behind them
    a gallery in the east, 2.16 up: stairs and a ramp lead there; one may drop off its edge,
    and jump the gap to the terrace beside it
"""
import json, math, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
PARADE = os.path.join(os.path.dirname(GAME), 'parade')
sys.path.insert(0, os.path.join(PARADE, 'tools'))
import make_assets as pa
mc = pa.mc

COLORS = [('Dark', [0.13, 0.15, 0.17, 1.0]), ('Light', [0.19, 0.21, 0.23, 1.0]), ('Wall', [0.46, 0.44, 0.40, 1.0]),
          ('Steps', [0.40, 0.37, 0.32, 1.0]), ('Ramp', [0.50, 0.33, 0.17, 1.0]), ('Door', [0.16, 0.30, 0.38, 1.0]),
          ('Wood', [0.45, 0.30, 0.16, 1.0]), ('Cart', [0.55, 0.42, 0.10, 1.0])]
DARK, LIGHT, WALL, STEPS, RAMP, DOOR, WOOD, CART = range(8)
SHIRTS = [('Red shirt', [0.55, 0.09, 0.07, 1.0])]

W, D = 24, 16                 # half the floor
RISE, RUN, COUNT = 0.18, 0.30, 12
TOP = RISE * COUNT            # 2.16
WALL_H = 3.0

pieces = []                   # name, half sizes, centre, turn about z (degrees), material, extra


def box(name, lo, hi, material, turn=0, **extra):
    half = tuple((b - a) / 2 for a, b in zip(lo, hi))
    pieces.append((name, half, tuple((a + b) / 2 for a, b in zip(lo, hi)), turn, material, extra))


def wall(name, x0, z0, x1, z1, h=WALL_H, y=0.0):
    t = 0.12
    box(name, (min(x0, x1) - t, y, min(z0, z1) - t), (max(x0, x1) + t, y + h, max(z0, z1) + t), WALL)


# Around it all.
for n, a in (('North', (-W, -D, W, -D)), ('South', (-W, D, W, D)), ('West', (-W, -D, -W, D)), ('East', (W, -D, W, D))):
    wall(n + ' wall', *a, h=1.2)
# The wall with the doors: 1.8 m wide, and 2.2 high under a lintel.
DOORS = (-10.0, 0.0, 10.0)
last = -D
for i, z in enumerate(DOORS):
    wall('Wall %d' % (i + 1), 0, last, 0, z - 0.9)
    box('Lintel %d' % (i + 1), (-0.12, 2.2, z - 0.9), (0.12, WALL_H, z + 0.9), WALL)
    box('Door %d' % (i + 1), (-0.05, 0.02, z - 0.88), (0.05, 2.18, z + 0.88), DOOR,
        body={'kind': 'kinematic'}, components={'door': {'rise': 2.1, 'within': 2.0}},
        nav={'kind': 'area', 'ground': 'door', 'half': [0.3, 1.2, 0.95], 'open': True})
    last = z + 0.9
wall('Wall 4', 0, last, 0, D)
# Rooms behind them, with openings of their own.
wall('Room 1', 0, -5, 5.0, -5)
wall('Room 2', 7.0, -5, 10, -5)
wall('Room 3', 0, 5, 3.0, 5)
wall('Room 4', 5.0, 5, 10, 5)
# The gallery, its stairs (from the west) and its ramp (from the south).
box('Gallery', (14, 0, -8), (20, TOP, 2), STEPS)
for i in range(COUNT):
    x = 14 - RUN * (COUNT - i)
    box('Step %d' % (i + 1), (x, 0, -4), (x + RUN, RISE * (i + 1), -1), STEPS)
box('Terrace', (14, 0, 3.3), (20, TOP, 8), STEPS)
slope = math.radians(17)
along = TOP / math.sin(slope)
pieces.append(('Ramp', (along / 2, 0.12, 1.2),
               (14 - TOP / math.tan(slope) / 2 + 0.12 * math.sin(slope), TOP / 2 - 0.12 * math.cos(slope), 6.4), 17, RAMP, {}))
# The square: columns, crates, a cart.
for i in range(3):
    for k in range(2):
        x, z = -18 + i * 6, -7 + k * 14
        box('Column %d' % (i * 2 + k + 1), (x - 0.4, 0, z - 0.4), (x + 0.4, 3.4, z + 0.4), WALL)
for i, (x, z) in enumerate(((-6, -3), (-5.2, -3.4), (-6.4, 3), (-13, 11), (6, -11), (7, 11))):
    box('Crate %d' % (i + 1), (x - 0.4, 0.0, z - 0.4), (x + 0.4, 0.8, z + 0.4), WOOD,
        body={'kind': 'dynamic', 'density': 120, 'friction': 0.5})
box('Cart', (-10.8, 0.05, -12.6), (-9.2, 1.0, -10.4), CART,
    body={'kind': 'kinematic'}, components={'cart': {'along_x': 0.0, 'along_z': 22.0, 'period': 16.0}})
PLACES = [('Fountain', (-12, 0, 0), 5, 3), ('West gate', (-21, 0, -10), 3, 2.5), ('Bakery', (-20, 0, 11), 6, 2.5),
          ('Store', (5, 0, -11), 6, 3), ('Hall', (5, 0, 0), 4, 3), ('Workshop', (5, 0, 11), 6, 3),
          ('Gallery', (17, TOP, -4), 8, 3), ('Terrace', (17, TOP, 6), 5, 1.8), ('Garden', (17, 0, -12), 5, 3),
          ('Back yard', (21, 0, 12), 4, 2)]


def write_level(path):
    g = pa.Glb()
    meshes, nodes, bounds = [], [], []

    def add(name, part, material):
        pos, nrm, idx = part
        uv = [(p[0] + p[1] * 0.5, p[2] + p[1] * 0.5) for p in pos]
        meshes.append({'name': name, 'primitives': [{'attributes': {
            'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats(nrm, 'VEC3'), 'TEXCOORD_0': g.floats(uv, 'VEC2')},
            'indices': g.indices(idx, 5123), 'material': material}]})
        nodes.append({'name': name, 'mesh': len(meshes) - 1})
        bounds.append([0.0, 0.0, 0.0, round(max(mc.length(p) for p in pos), 5)])
    for odd in (0, 1):
        pos, nrm, idx = pa.tiles(48, 2, odd)
        # (the floor is 48 x 32)
        keep = [q for q in range(len(pos) // 4) if all(abs(pos[q * 4 + c][2]) <= D for c in range(4))]
        pos = [pos[q * 4 + c] for q in keep for c in range(4)]
        idx = [q * 4 + c for q in range(len(keep)) for c in (0, 1, 2, 0, 2, 3)]
        add('Floor %s' % ('light' if odd else 'dark'), (pos, nrm[:len(pos)], idx), odd)
    for name, half, _, _, material, _ in pieces:
        add(name, pa.box(half), material)
    g.write(path, {'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes,
                   'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': c, 'roughnessFactor': 0.9, 'metallicFactor': 0.0}}
                                 for n, c in COLORS]})
    return bounds


def write_scene(path, bounds, count):
    stroll = json.load(open(os.path.join(pa.ROOT, 'samples', 'games', 'stroll', 'scenes', 'stroll.lscene'), encoding='utf-8'))
    env = stroll['environment']
    env['local_shadows'] = False
    assets = [{'kind': 'file', 'path': 'assets/figure.glb', 'bounds': [0.0, 0.9, 0.0, 1.3]},
              {'kind': 'file', 'path': 'assets/level.glb', 'bounds': [0.0, 0.0, 0.0, 34.0]},
              {'kind': 'machine', 'path': 'assets/figure.lanim'}]
    materials = [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': 0.0, 'model': 0, 'model_material': i}
                 for i, (n, c, r) in enumerate(mc.MATERIALS)]
    first = len(materials)
    materials += [{'name': n, 'base_color': c, 'roughness': 0.9, 'metallic': 0.0, 'model': 1, 'model_material': i}
                  for i, (n, c) in enumerate(COLORS)]
    red = len(materials)
    materials += [{'name': n, 'base_color': c, 'roughness': 0.85, 'metallic': 0.0} for n, c in SHIRTS]
    meshes = [{'asset': 0, 'asset_mesh': i, 'bounds': [0.0, 0.9, 0.0, 1.3]} for i in range(4)]
    meshes += [{'asset': 1, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(bounds)]
    ents = []

    def add(name, place, parent=-1, turn=(0.0, 0.0, 0.0, 1.0), **more):
        ents.append({'name': name, 'parent': parent, 'visible': True, 'position': [round(c, 5) for c in place],
                     'rotation': [round(c, 6) for c in turn], 'scale': 1.0, **more})
        return len(ents) - 1

    def character(name, place, shirt, **more):
        e = add(name, place, animator={'machine': 2, 'speed': 1.0, 'loop': True, 'autoplay': True}, **more)
        for i in range(4):
            add(mc.MATERIALS[i][0], (0, 0, 0), e, mesh=i, material=shirt if i == 1 else i)
    floor = add('Floor', (0, 0, 0), collider={'shape': 'box', 'center': [0.0, -0.5, 0.0], 'half': [W, 0.5, D],
                                              'trigger': False, 'layer': 0})
    for odd in (0, 1):
        add('Light tiles' if odd else 'Dark tiles', (0, 0, 0), floor, mesh=4 + odd, material=first + odd)
    level = add('Level', (0, 0, 0))
    for i, (name, half, at, turn, material, extra) in enumerate(pieces):
        add(name, at, -1 if extra else level, mc.axis(0, 0, 1, turn), mesh=4 + 2 + i, material=first + material,
            collider={'shape': 'box', 'center': [0.0, 0.0, 0.0], 'half': [round(c, 5) for c in half], 'trigger': False, 'layer': 0},
            **extra)
    places = add('Places', (0, 0, 0))
    for name, at, stay, around in PLACES:
        add(name, at, places, components={'place': {'stay': stay, 'around': around}})
    character('Player', (-12, 0, 6), red, components={'player': {}})
    character('Someone', (-14, 0, 0), 1, components={'people': {'count': count, 'hurry': 0.25}},
              nav={'kind': 'agent', 'radius': 0.3, 'height': 1.8, 'speed': 1.5, 'acceleration': 8.0, 'priority': 0.5})
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        text = json.dumps({'version': 1, 'environment': env}, indent=2)[:-2]
        for key, rows in (('assets', assets), ('materials', materials), ('meshes', meshes), ('entities', ents)):
            text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in rows) + '\n  ]'
        f.write(text + '\n}\n')


if __name__ == '__main__':
    for name in ('figure.glb', 'figure.lanim'):
        shutil.copyfile(os.path.join(PARADE, 'assets', name), os.path.join(GAME, 'assets', name))
    b = write_level(os.path.join(GAME, 'assets', 'level.glb'))
    write_scene(os.path.join(GAME, 'scenes', 'throng.lscene'), b, 80)
    write_scene(os.path.join(GAME, 'scenes', 'thousand.lscene'), b, 1000)
