"""Writes Cockpit's two scenes with their meshes: scenes/cockpit.lscene with assets/cockpit.glb, and the war's,
scenes/wide.lscene with assets/war.glb, where lay_war.py says. Running it again overwrites changes made in
the editor.

    python samples/games/cockpit/tools/make_scene.py

In metres, y up, -z ahead. The jet's own origin is on the cockpit's floor under the pilot's eyes.
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(GAME)))
sys.path[:0] = [os.path.join(ROOT, 'tools', 'assetc'), HERE]
from livery_names import LIVERIES
from make_test_glbs import Glb

WAR = json.load(open(os.path.join(HERE, 'war.json'))) if 'war' in sys.argv[1:] else None
SCENE, MESHES, LAND = ('wide', 'war', 'Wide Alps') if WAR else ('cockpit', 'cockpit', 'Alps')
MATERIALS = [
    ('Olive', [0.10, 0.12, 0.06], 0.7, 0.0), ('Sand', [0.42, 0.36, 0.25], 0.9, 0.0),
    ('Steel', [0.52, 0.53, 0.52], 0.4, 0.0), ('Concrete', [0.40, 0.39, 0.37], 0.9, 0.0),
    ('Asphalt', [0.075, 0.077, 0.080], 0.92, 0.0), ('Rubber', [0.030, 0.030, 0.032], 0.8, 0.0),
    ('Paint', [0.72, 0.72, 0.70], 0.7, 0.0), ('Light white', [0.9, 0.9, 0.85], 0.5, 0.0), ('Light red', [0.6, 0.02, 0.01], 0.5, 0.0)]
if WAR:
    MATERIALS += [('Raider', [0.115, 0.165, 0.205], 0.5, 0.0), ('Raider nose', [0.30, 0.32, 0.32], 0.5, 0.0), ('Raider glass', [0.012, 0.014, 0.014], 0.08, 0.0),
                  ('Raider dark', [0.022, 0.024, 0.026], 0.7, 0.0), ('Raider metal', [0.20, 0.17, 0.14], 0.4, 0.0)]
MATERIALS += [('Sand skin', [0.46, 0.36, 0.235], 0.5, 0.0), ('Sand skin dark', [0.27, 0.185, 0.11], 0.5, 0.0), ('Sand nose', [0.10, 0.085, 0.07], 0.5, 0.0), ('Flame', [1.0, 0.45, 0.15], 0.9, 0.0)]
GLOWS = {'Light white': [1.0, 0.95, 0.8], 'Light red': [1.0, 0.05, 0.02], 'Flame': [1.0, 0.42, 0.16]}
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


# The jet's model, from make_cockpit.py: its meshes are named "Part.Material"
def read_model(path):
    data = open(path, 'rb').read()
    j = json.loads(data[20:20 + int.from_bytes(data[12:16], 'little')])
    parts = {}
    for i, m in enumerate(j['meshes']):
        prim, = m['primitives']
        a = j['accessors'][prim['attributes']['POSITION']]
        mid = [(x + y) / 2 for x, y in zip(a['min'], a['max'])]
        parts.setdefault(m['name'].split('.')[0], []).append((i, prim['material'], [round(c, 4) for c in mid] + [round(math.dist(a['max'], mid), 4)]))
    controls = [n for n in j['nodes'] if 'mesh' not in n and n['name'].split()[0] in MOVES]
    return parts, j['materials'], controls


# A control's kind: the parts of it that move, and where they turn (src/switches.lane)
MOVES = {'Toggle': [('Bat', (0, 0.004, 0))], 'Guard': [('Bat', (0, 0.004, 0)), ('Lid', (0, 0.002, -0.013))],
         'Knob': [('Knob', (0, 0, 0))], 'Button': [('Cap', (0, 0, 0))]}


MODEL, MODEL_MATERIALS, CONTROLS = read_model(os.path.join(GAME, 'assets', 'jet.glb'))


def modelled(name, parent, part=None, at=(0, 0, 0)):
    """An entity with the part's first mesh, and one under it for each more."""
    first = None
    for mesh, material, _ in MODEL[part or name]:
        if first is None:
            e = first = add(name, parent, at=at)
        else:
            e = add(name + ' ' + MODEL_MATERIALS[material]['name'].lower(), first)
        entities[e].update(mesh=('jet', mesh), material=len(MATERIALS) + material)
    return first


# The jet. The game moves it; everything under it is in the cockpit's own space.
jet = add('Jet', -1, at=(1297, 339.7, 631), components={'jet': {}})
# (the model has the places src/ knows: see make_cockpit.py)
for name in ('Tub', 'Consoles', 'Dash', 'Buttons', 'Seat', 'Canopy', 'Hull'):
    modelled(name, jet)
modelled('Stick', jet, at=(0, 0.42, -0.36))
modelled('Throttle', jet, at=(-0.33, 0.67, -0.23))
modelled('Nose wheel', jet, at=(0, -0.1, -1.6))
for s in (-1, 1):
    modelled('Main wheel', jet, at=(1.3 * s, -0.1, 3.7))
modelled('Gear handle', jet, at=(-0.40, 0.70, -0.50))
for n in CONTROLS:
    e = add(n['name'], jet, at=[round(v, 5) for v in n.get('translation', (0, 0, 0))])
    entities[e]['rotation'] = [round(v, 6) for v in n.get('rotation', (0, 0, 0, 1))]
    for part, at in MOVES[n['name'].split()[0]]:
        modelled(part, e, at=at)
for side in ('Left', 'Right'):   # the game shows one of the two
    hand = add(side + ' hand', jet)
    modelled(side + ' open', hand, side + ' hand')
    modelled(side + ' fist', hand)

# The other player's jet (src/wing.lane): the same from outside, in the second paint
far = add('Far jet', -1, at=(0, -90, 0))
for part in ('Hull', 'Bubble', 'Canopy', 'Seat'):
    for mesh, material, _ in MODEL[part]:
        name = MODEL_MATERIALS[material]['name'].lower()
        paint = part == 'Hull' and M.get('Sand ' + name)
        e = add('Far ' + name if paint else '%s %s far' % (part, name), far)
        entities[e].update(mesh=('jet', mesh), material=paint or len(MATERIALS) + material)
for part, at in (('Nose wheel', (0, -0.1, -1.6)), ('Main wheel', (-1.3, -0.1, 3.7)), ('Main wheel', (1.3, -0.1, 3.7))):
    modelled('Far wheel', far, part, at=at)
add('Far flame', far, join(*[spun([(9.5, 0.30), (10.3, 0.27), (11.6, 0.16), (13.2, 0.02)], 12, 2, (0.51 * s, 0.19, 0)) for s in (-1, 1)]), 'Flame')

# src/bombs.lane puts these under the wings
bomb = join(spun([(-1.12, 0.02), (-0.95, 0.07), (-0.6, 0.125), (-0.2, 0.137), (0.35, 0.13), (0.8, 0.075), (1.0, 0.06)], 10),
            box(-0.19, -0.008, 0.68, 0.19, 0.008, 1.05), box(-0.008, -0.19, 0.68, 0.008, 0.19, 1.05))
for _ in range(6):
    add('Bomb', -1, bomb, 'Olive', at=(0, -50, 0))
for _ in range(6):
    add('Far bomb', -1, bomb, 'Olive', at=(0, -50, 0))

# What there is to bomb
truck = join(box(-1.25, 0.9, -1.6, 1.25, 1.2, 4.2), solid((-1.2, -3.6, 1.2, -1.7, 0.7), (-1.1, -3.0, 1.1, -1.7, 2.7)), box(-1.25, 1.2, -1.4, 1.25, 3.1, 4.2),
             *[box(s * 1.1 - 0.2, 0.0, z - 0.5, s * 1.1 + 0.2, 1.0, z + 0.5) for s in (-1, 1) for z in (-2.7, 1.6, 3.2)])
tanks = join(*[spun([(0.0, 6.0), (8.0, 6.0), (9.2, 0.6)], 20, 1, (x, 0, z)) for x, z in ((-8, -7), (8, -7), (0, 8))])
store = join(box(-9, 0, -16, 9, 5, 16), solid((-10, -17, 10, 17, 5), (-0.3, -17, 0.3, 17, 8.5)))
radar = join(box(-4, 0, -4, 4, 3.2, 4), spun([(3.2, 1.1), (9.0, 0.8)], 10, 1), moved(spun([(-0.9, 1.2), (0.0, 4.6), (0.25, 4.6), (-0.5, 0.8)], 18), 0, 12.0, -0.8))
arch = [(k / 14 * math.pi) for k in range(15)]
hangar = flat([[(15 * math.cos(a), 11 * math.sin(a), -19), (15 * math.cos(b), 11 * math.sin(b), -19), (15 * math.cos(b), 11 * math.sin(b), 19), (15 * math.cos(a), 11 * math.sin(a), 19)][::-1]
               for a, b in zip(arch, arch[1:])] + [[(15 * math.cos(a), 11 * math.sin(a), z) for a in (arch if z > 0 else arch[::-1])] for z in (-19, 19)])
# four sites on the road up the valley, their ground levelled in Alps.tiles
for name, part, material, at, turn, radius in () if WAR else (
        ('Truck', truck, 'Olive', (-1762, 90.04, 5615), 20, 18), ('Truck', truck, 'Olive', (-1748, 90.04, 5596), 35, 18),
        ('Truck', truck, 'Olive', (-1735, 90.04, 5578), 10, 18), ('Fuel tanks', tanks, 'Steel', (-1600, 109.8, 4640), 0, 32),
        ('Store', store, 'Sand', (-1565, 109.8, 4590), 70, 28), ('Radar', radar, 'Steel', (-1300, 133.79, 3740), 200, 24),
        ('Hangar', hangar, 'Concrete', (-640, 153.96, 2900), 25, 30)):
    k = add(name, -1, part, material, at, components={'target': {'radius': radius}})
    entities[k]['rotation'] = [0, round(math.sin(math.radians(turn) / 2), 6), 0, round(math.cos(math.radians(turn) / 2), 6)]

# The airfield, on a plain south of the targets: along -z from its start, x to the right
LONG, HALF = 1342.0, 22.5
FIELD, YAW = (1330.0, 338.0, 608.0), math.radians(125.0)
if WAR:
    FIELD, YAW = WAR['field'], math.radians(WAR['turn'])


def turned(a): return [0, round(math.sin(a / 2), 6), 0, round(math.cos(a / 2), 6)]
def on_field(x, y, z):
    s, c = math.sin(YAW), math.cos(YAW)
    return (round(FIELD[0] + x * c + z * s, 3), round(FIELD[1] + y, 3), round(FIELD[2] - x * s + z * c, 3))
def place(name, part, material, x, z, y=0.08, turn=0.0, **more):
    entities[add(name, -1, part, material, on_field(x, y, z), **more)]['rotation'] = turned(YAW + math.radians(turn))
def mark(x0, z0, x1, z1): return box(min(x0, x1), 0.0, min(z0, z1), max(x0, x1), 0.10, max(z0, z1))


SEGMENTS = {'0': 'abcdef', '2': 'abged', '3': 'abgcd', '5': 'afgcd'}
def digit(d, x, z, w=5.0, h=14.0, t=1.3):
    """Seven strokes, read by one who looks along -z; its foot at z."""
    bars = {'a': (x, z - h, x + w, z - h + t), 'g': (x, z - h / 2 - t / 2, x + w, z - h / 2 + t / 2), 'd': (x, z - t, x + w, z),
            'f': (x, z - h, x + t, z - h / 2), 'b': (x + w - t, z - h, x + w, z - h / 2), 'e': (x, z - h / 2, x + t, z), 'c': (x + w - t, z - h / 2, x + w, z)}
    return [bars[k] for k in SEGMENTS[d]]


def one_end(number):
    m = [(s * (3.0 + k * 4.4), -8.0, s * (5.2 + k * 4.4), -38.0) for s in (-1, 1) for k in range(4)]     # the threshold
    m += digit(number[0], -6.4, -50.0) + digit(number[1], 1.4, -50.0)
    return m + [(s * 6.0, -280.0, s * 13.0, -325.0) for s in (-1, 1)]                                    # where to aim


ends = ('20', '02') if WAR else ('23', '05')
marks = one_end(ends[0]) + [(-x0, -LONG - z0, -x1, -LONG - z1) for x0, z0, x1, z1 in one_end(ends[1])]
marks += [(-0.5, -80.0 - k * 50, 0.5, -110.0 - k * 50) for k in range(24)] + [(s * 21.2, -4, s * 22.0, -LONG + 4) for s in (-1, 1)]
rubber = [(s * (2.2 + k * 1.1), z0, s * (2.9 + k * 1.1), z1) for s in (-1, 1) for k, (a, b) in enumerate(((250, 520), (290, 610), (270, 440)))
          for z0, z1 in ((-a, -b), (-LONG + a, -LONG + b))]
place('Runway', join(box(-HALF, -0.6, -LONG, HALF, 0.08, 0), box(-150, -0.6, -420, -HALF, 0.08, -230)), 'Asphalt', 0, 0, y=0.0)
place('Runway paint', join(*[mark(*m) for m in marks]), 'Paint', 0, 0, y=0.0)
place('Runway rubber', join(*[box(min(a, c), 0, min(b, d), max(a, c), 0.09, max(b, d)) for a, b, c, d in rubber]), 'Rubber', 0, 0, y=0.0)
for z in (-275, -325, -375):
    place('Shelter', hangar, 'Concrete', -132, z, turn=90)
tower = join(box(-3.5, 0, -3.5, 3.5, 14, 3.5), solid((-3.5, -3.5, 3.5, 3.5, 14), (-5, -5, 5, 5, 15.2)), solid((-5, -5, 5, 5, 15.2), (-5.6, -5.6, 5.6, 5.6, 18.2)), box(-6, 18.2, -6, 6, 18.8, 6))
place('Tower', tower, 'Sand', -128, -222)
lamp = box(-1.5, 0.3, -0.35, 1.5, 2.1, 0.35)
for name, material in (('Glide white', 'Light white'), ('Glide red', 'Light red')):
    for k in range(4):
        place(name, lamp, material, 34 + 7 * k, -LONG + 300)
place('Runway start', None, None, 0, -40, y=1.68, components={'start': {'speed': 0.0, 'throttle': 0.0, 'fuel': 1.0}})
# On the way down to the runway from the valley, at 3.8 degrees
down = add('Approach start', -1, at=on_field(0, 1.7 + 1900 * math.tan(math.radians(3.8)), -LONG + 300 - 1900), components={'start': {'speed': 84.0, 'throttle': 0.14, 'fuel': 0.25}})
half, dip = (YAW + math.pi) / 2, math.radians(-3.8) / 2
entities[down]['rotation'] = [round(v, 6) for v in (math.cos(half) * math.sin(dip), math.sin(half) * math.cos(dip), -math.sin(half) * math.sin(dip), math.cos(half) * math.cos(dip))]
if not WAR:
    add('Valley start', -1, at=(-2300, 900, 7400), components={'start': {'speed': 200.0, 'throttle': 0.6, 'fuel': 0.7}})
else:
    # Where the valley bends south to the front, looking down it
    p, q = (9000.0, 6600.0), WAR['posts'][3]['at']
    aloft = add('Valley start', -1, at=(p[0], 1200, p[1]), components={'start': {'speed': 200.0, 'throttle': 0.6, 'fuel': 0.8}})
    entities[aloft]['rotation'] = turned(math.atan2(p[0] - q[0], p[1] - q[1]))

    add('War', -1, components={'war': {'front': 11.0}})
    for k, post in enumerate(WAR['posts']):
        yaw, (px, pz) = math.radians(post['turn']), post['at']
        def there(x, z): return (round(px + x * math.cos(yaw) + z * math.sin(yaw), 3), post['y'], round(pz - x * math.sin(yaw) + z * math.cos(yaw), 3))
        add(post['name'], -1, at=there(0, 0), components={'post': {'along': post['along'] / 1000}})
        if k == 0:
            continue
        built = [('Store', store, 'Sand', -40, -32, 90, 28), ('Fuel tanks', tanks, 'Steel', 38, -36, 0, 32)]
        built += [('Radar', radar, 'Steel', 44, 42, 20, 24)] if k % 2 else [('Hangar', hangar, 'Concrete', 36, 40, 0, 30)]
        built += [('Hangar', hangar, 'Concrete', -42, 40, 0, 30)] if k == len(WAR['posts']) - 1 else []
        for name, part, material, x, z, turn, radius in built:
            e = add(name, -1, part, material, there(x, z), components={'target': {'radius': radius}})
            entities[e]['rotation'] = turned(yaw + math.radians(turn))
    deck = join(box(-5.5, -1.2, -48, 5.5, 0, 48), *[box(s * 5.5 - 0.2, 0, -48, s * 5.5 + 0.2, 1.1, 48) for s in (-1, 1)],
                *[box(-4.5, -9, z - 1.2, 4.5, -1.2, z + 1.2) for z in (-24, 0, 24)])
    for b in WAR['bridges']:
        e = add('Bridge', -1, deck, 'Concrete', (b['at'][0], b['y'], b['at'][1]))
        entities[e]['rotation'] = turned(math.radians(b['turn']))
    # src/war.lane drives these: lorries on the road, and guns on their own tracks (their barrels to -z)
    gun = join(solid((-1.5, -3.2, 1.5, 3.2, 0.5), (-1.7, -3.6, 1.7, 3.4, 1.5)), box(-1.75, 0, -3.0, -1.1, 1.0, 3.0), box(1.1, 0, -3.0, 1.75, 1.0, 3.0),
               solid((-1.4, -0.6, 1.4, 3.0, 1.5), (-1.2, -0.2, 1.2, 2.8, 2.9)), box(-0.14, 2.1, -6.2, 0.14, 2.4, -0.4), box(-0.24, 2.0, -6.8, 0.24, 2.5, -6.2))
    for _ in range(30):
        add('War truck', -1, truck, 'Olive', at=(0, -50, 0))
    for _ in range(8):
        add('War gun', -1, gun, 'Olive', at=(0, -50, 0))
    # src/planes.lane flies these
    import raider
    for _ in range(4):
        e = add('War jet', -1, raider.PARTS['Raider'], 'Raider', at=(0, -90, 0))
        for name, part in raider.PARTS.items():
            if name != 'Raider':
                add(name, e, part, name)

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
g.write(os.path.join(GAME, 'assets', MESHES + '.glb'), {
    'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': gm,
    'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1.0], 'roughnessFactor': r, 'metallicFactor': m}}
                  for n, c, r, m in MATERIALS]})
env = json.load(open(os.path.join(ROOT, 'samples', 'outdoor', 'scenes', 'outdoor.lscene'), encoding='utf-8'))['environment']
env.update({'terrain': LAND + '.lterrain', 'ground_color': [0.20, 0.25, 0.17], 'shadow_distance': 600.0, 'ev100': 13.6, 'clouds': [
    {'kind': 'cumulus', 'coverage': 0.33, 'density': 1.0, 'base': 2600.0, 'thickness': 1100.0, 'size': 0.6, 'detail': 1.0, 'wind': 8.0, 'wind_from': 250.0},
    {'kind': 'cirrus', 'coverage': 0.35, 'density': 1.0, 'base': 8800.0, 'thickness': 500.0, 'size': 1.0, 'detail': 1.0, 'wind': 30.0, 'wind_from': 250.0}]})
model_meshes = sorted(m for part in MODEL.values() for m in part)
for e in entities:
    if isinstance(e.get('mesh'), tuple):
        e['mesh'] = len(meshes) + e['mesh'][1]
text = json.dumps({'version': 1, 'environment': env}, indent=2)[:-2]
for key, table in (
        ('assets', [{'kind': 'file', 'path': 'assets/%s.glb' % MESHES, 'bounds': [0, 0, 0, 30]},
                    {'kind': 'file', 'path': 'assets/jet.glb', 'bounds': [0, 0, 0, 12]}] +
                   [{'kind': 'material', 'path': 'assets/liveries/%s.lmat' % n, 'bounds': [0, 0, 0, 0]} for n, *_ in LIVERIES]),
        ('materials', [{'name': n, 'base_color': [*c, 1.0], 'roughness': r, 'metallic': m, 'model': 0, 'model_material': i,
                        **({'emissive': GLOWS[n], 'emissive_intensity': 250000.0} if n in GLOWS else {})}
                       for i, (n, c, r, m) in enumerate(MATERIALS)] + [
                       {'name': 'Jet ' + m['name'].lower(), 'base_color': m['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1]),
                        'roughness': m['pbrMetallicRoughness'].get('roughnessFactor', 1.0), 'metallic': m['pbrMetallicRoughness'].get('metallicFactor', 1.0),
                        'model': 1, 'model_material': i} for i, m in enumerate(MODEL_MATERIALS)] + [
                       # (src/liveries.lane finds them by these names)
                       {'name': 'Livery %d' % (i + 1), 'base_color': [1, 1, 1, 1], 'roughness': 0.5, 'metallic': 0.0, 'asset': 2 + i} for i in range(len(LIVERIES))]),
        ('meshes', [{'asset': 0, 'asset_mesh': i, 'bounds': b} for i, b in enumerate(bounds)] +
                   [{'asset': 1, 'asset_mesh': i, 'bounds': b} for i, _, b in model_meshes]), ('entities', entities)):
    text += ',\n  "%s": [\n    ' % key + ',\n    '.join(json.dumps(r) for r in table) + '\n  ]'
with open(os.path.join(GAME, 'scenes', SCENE + '.lscene'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(text + '\n}\n')
print(SCENE + ':', len(entities), 'entities,', len(meshes), 'meshes')
if not WAR:
    subprocess.check_call([sys.executable, os.path.abspath(__file__), 'war'])
