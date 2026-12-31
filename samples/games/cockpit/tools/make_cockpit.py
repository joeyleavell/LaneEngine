"""Models the jet: its cockpit as the pilot sees it, and its outside. Writes assets/jet.glb.

    python samples/games/cockpit/tools/make_cockpit.py          (runs Blender; BLENDER says where it is)

then make_scene.py, which puts the parts in the scene. In metres, y up, -z ahead, from the cockpit's
floor under the pilot's eyes. An object is named "Part.Material"; what moves (the stick, the throttle,
the wheels, the hands) has its own origin, where make_scene.py puts its entity.

What src/ also knows and must stay: the dash's face and its screens and buttons (screens.lane), the
stick's foot, the throttle's way and the eyes (cockpit.lane), the gear's handle and wheels (gear.lane),
the HUD's glass (glass.lane) and the bombs' places (bombs.lane).
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import panels

ASSETS = os.path.join(os.path.dirname(HERE), 'assets')
SHEET = os.path.join(os.path.dirname(HERE), '.cache', 'panels.png')

try:
    import bpy
except ImportError:
    import shutil, subprocess
    os.makedirs(os.path.dirname(SHEET), exist_ok=True)
    panels.draw(SHEET)
    blender = os.environ.get('BLENDER') or shutil.which('blender') or r'F:\SteamLibrary\steamapps\common\Blender\blender.exe'
    sys.exit(subprocess.call([blender, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.abspath(__file__)]))

import bmesh
import numpy as np
import paint
from mathutils import Matrix, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module='io_scene_gltf2')
SCENE = bpy.context.scene
rad = math.radians


# ---------------------------------------------------------------------------
# Materials: small tiling pictures of a surface's bumps, and the panels' sheet

def picture(name, rgb, data=False):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, is_data=data)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rgb
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def noise(n, low, high, seed):
    """Tiles; made of waves of `low` to `high` a picture."""
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)))
    k = np.fft.fftfreq(n) * n
    d = np.hypot(*np.meshgrid(k, k))
    v = np.real(np.fft.ifft2(f * ((d >= low) & (d <= high)) / np.maximum(d, 1.0) ** 0.5))
    return v / v.std()


def bumps(name, height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return picture(name, n * 0.5 + 0.5, True)


N = 512
yy, xx = np.mgrid[0:N, 0:N] / N * math.tau
crinkle = bumps('crinkle', np.maximum(noise(N, 26, 60, 1), -0.4), 0.16)
leather = bumps('leather', -np.abs(noise(N, 14, 34, 2)) ** 0.6, 0.35)
weave = bumps('weave', np.where(np.sin(xx * 32 + yy * 0) * np.sin(yy * 32) > 0, np.abs(np.sin(xx * 32)), np.abs(np.sin(yy * 32))) + 0.1 * noise(N, 60, 160, 3), 0.9)
stripe = picture('stripes', np.where(((xx + yy) / math.tau * 4 % 1 < 0.5)[..., None], [0.80, 0.53, 0.02], [0.02, 0.02, 0.02]))
sheet = bpy.data.images.load(SHEET)
sheet.pack()

MATERIALS = {}


def material(name, color, rough, metal=0.0, bump=None, much=1.0, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1.0)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if image:
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = image
        t.links.new(n.outputs['Color'], b.inputs['Base Color'])
    if bump:
        n, k = t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeNormalMap')
        n.image = bump
        k.inputs['Strength'].default_value = much
        t.links.new(n.outputs['Color'], k.inputs['Color'])
        t.links.new(k.outputs['Normal'], b.inputs['Normal'])
    MATERIALS[name] = m


# (metres a repeat of the bumps)
REPEAT = {'Gray': 0.06, 'Black': 0.05, 'Cover': 0.10, 'Cloth': 0.035, 'Strap': 0.025, 'Glove': 0.06, 'Palm': 0.05, 'Sleeve': 0.035, 'Stripes': 0.05}
material('Gray', (0.135, 0.150, 0.160), 0.62, 0.0, crinkle, 0.5)
material('Black', (0.018, 0.019, 0.020), 0.55, 0.0, crinkle, 0.6)
material('Cover', (0.022, 0.022, 0.023), 0.85, 0.0, leather, 0.9)
material('Cloth', (0.060, 0.068, 0.040), 0.95, 0.0, weave, 0.8)
material('Strap', (0.200, 0.185, 0.130), 0.90, 0.0, weave, 0.8)
material('Rubber', (0.020, 0.020, 0.021), 0.75)
material('Metal', (0.560, 0.565, 0.570), 0.35, 1.0)
material('Key', (0.095, 0.100, 0.105), 0.50)
material('White', (0.700, 0.700, 0.680), 0.55)
material('Red', (0.420, 0.018, 0.010), 0.45)
material('Stripes', (1, 1, 1), 0.60, image=stripe)
material('Panel', (1, 1, 1), 0.60, image=sheet)
material('Glove', (0.070, 0.085, 0.050), 0.85, 0.0, leather, 0.6)
material('Palm', (0.110, 0.085, 0.055), 0.70, 0.0, leather, 0.9)
material('Sleeve', (0.085, 0.100, 0.055), 0.95, 0.0, weave, 0.8)
material('Skin', (0.340, 0.365, 0.390), 0.50)
material('Skin dark', (0.205, 0.225, 0.245), 0.50)
material('Nose', (0.075, 0.080, 0.086), 0.45)
material('Glass', (0.016, 0.018, 0.018), 0.06)
material('Hot metal', (0.230, 0.205, 0.180), 0.45, 1.0)


# ---------------------------------------------------------------------------
# Shapes. Each makes an object; `part` is what it belongs to.

def put(part, mat, verts, faces, bevel=0.0, steps=2, sharp=35, at=None, uv=None):
    me = bpy.data.meshes.new(part)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    o = bpy.data.objects.new(part, me)
    SCENE.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if at is not None:
        bm.transform(at)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATERIALS[mat])
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, steps, 'ANGLE', rad(30)
        b.harden_normals = False
        b.use_clamp_overlap = True
    o['part'], o['mat'], o['sharp'], o['uv'] = part, mat, sharp, uv is not None
    apply(o)
    if uv is not None:
        layer = o.data.uv_layers.new(name='UVMap')
        for loop in o.data.loops:
            layer.data[loop.index].uv = uv(o.data.vertices[loop.vertex_index].co)
    return o


def apply(o):
    if not o.modifiers:
        return
    bpy.context.view_layer.objects.active = o
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me


def box(part, mat, lo, hi, bevel=0.003, **k):
    x, y, z = zip(lo, hi)
    v = [(x[i], y[j], z[l]) for i in (0, 1) for j in (0, 1) for l in (0, 1)]
    return put(part, mat, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], bevel, **k)


def loft(part, mat, rings, close=True, caps=True, **k):
    """Skin over rings of as many points each."""
    n = len(rings[0])
    v = [p for r in rings for p in r]
    f = []
    for a in range(len(rings) - 1):
        for i in range(n if close else n - 1):
            j = (i + 1) % n
            f.append((a * n + i, a * n + j, (a + 1) * n + j, (a + 1) * n + i))
    if caps:
        f += [tuple(range(n)), tuple((len(rings) - 1) * n + i for i in range(n))]
    return put(part, mat, v, f, **k)


def plate(part, mat, outline, depth, at, bevel=0.0015, hole=None, **k):
    """An outline (x, y) as thick as `depth` toward -z, under the matrix `at`; with a hole of as many corners."""
    n = len(outline)
    if hole is None:
        v = [(x, y, z) for z in (0, -depth) for x, y in outline]
        f = [tuple(range(n)), tuple(n + i for i in range(n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    else:
        v = [(x, y, z) for z in (0, -depth) for ring in (outline, hole) for x, y in ring]
        f = []
        for i in range(n):
            j = (i + 1) % n
            f += [(i, j, n + j, n + i), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i), (i, j, 2 * n + j, 2 * n + i), (n + i, n + j, 3 * n + j, 3 * n + i)]
    return put(part, mat, v, f, bevel, at=at, **k)


def rounded(x0, y0, x1, y1, r, n=5):
    out = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        out += [(cx + r * math.cos(rad(a + 90 * i / n)), cy + r * math.sin(rad(a + 90 * i / n))) for i in range(n + 1)]
    return out


def turn(part, mat, profile, at, n=20, **k):
    """A profile of (radius, height) turned about the matrix's y axis."""
    rings = [[(max(r, 1e-5) * math.cos(i / n * math.tau), h, max(r, 1e-5) * math.sin(i / n * math.tau)) for i in range(n)] for r, h in profile]
    return loft(part, mat, rings, at=at, **k)


def frames(path):
    """Along a path: at each point a matrix whose z goes along it."""
    path = [Vector(p) for p in path]
    out, side = [], None
    for i, p in enumerate(path):
        way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        side = way.orthogonal().normalized() if side is None else (side - way * side.dot(way)).normalized()
        up = way.cross(side)
        out.append(Matrix((side, up, way)).transposed().to_4x4())
        out[-1].translation = p
    return out


def tube(part, mat, path, r, n=12, **k):
    r = r if isinstance(r, (list, tuple)) else [r] * len(path)
    return loft(part, mat, [[m @ Vector((q * math.cos(i / n * math.tau), q * math.sin(i / n * math.tau), 0)) for i in range(n)]
                            for m, q in zip(frames(path), r)], **k)


def curve(points, n=6):
    """Smooth through the points."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    return out + [p[-2]]


def squircle(cx, cy, hx, hy, z, e=2.6, n=32):
    out = []
    for i in range(n):
        a = i / n * math.tau
        c, s = math.cos(a), math.sin(a)
        out.append((cx + hx * math.copysign(abs(c) ** (2 / e), c), cy + hy * math.copysign(abs(s) ** (2 / e), s), z))
    return out


def shift(x, y, z): return Matrix.Translation((x, y, z))


def cut(o, tool, how='DIFFERENCE'):
    m = o.modifiers.new('c', 'BOOLEAN')
    m.object, m.operation, m.solver = tool, how, 'EXACT'
    apply(o)
    bpy.data.objects.remove(tool)


# ---------------------------------------------------------------------------
# Panels and what is on them. `at`: from the panel's u, -v and out of it.

def screw(part, at, r=0.0036):
    turn(part, 'Metal', [(0, 0), (r, 0), (r, 0.0010), (r * 0.8, 0.0016), (0, 0.0016)], at, 10)
    box(part, 'Rubber', (-r * 0.75, 0.0014, -0.0004), (r * 0.75, 0.0019, 0.0004), 0, at=at @ Matrix.Rotation(r * 1e4, 4, 'Y'))


def panel(part, name, at, corners=True):
    """at: x right, y up the panel, z out; its middle at the origin."""
    w, h, _, controls = panels.PANELS[name]
    x, y, pw, ph = panels.places()[name]
    sw, sh = panels.SHEET
    back = at.inverted()

    def uv(p):
        q = back @ p
        return ((x + (q.x / w + 0.5) * pw) / sw, 1 - (y + (0.5 - q.y / h) * ph) / sh)
    plate(part, 'Panel', rounded(-w / 2, -h / 2, w / 2, h / 2, 0.004), 0.004, at, 0.0012, uv=uv)
    stand = at @ Matrix.Rotation(rad(90), 4, 'X')    # y out of the panel, -z up it
    if corners:
        for sx in (-1, 1):
            for sy in (-1, 1):
                screw(part, stand @ shift(sx * (w / 2 - 0.007), 0, sy * (h / 2 - 0.007)))
    for i, (kind, u, v, words, above, below) in enumerate(controls):
        control(part, kind, stand @ shift(u - w / 2, 0, v - h / 2), i, words)


KINDS = {panels.T: 'Toggle', panels.G: 'Guard', panels.K: 'Knob', panels.B: 'Button'}


def control(part, kind, at, i, words):
    """What stands still of a switch, and an empty where it is: make_scene.py puts the moving part there."""
    if kind == panels.T or kind == panels.G:
        turn(part, 'Metal', [(0, 0), (0.0062, 0), (0.0062, 0.0022), (0, 0.0022)], at, 6)
        turn(part, 'Metal', [(0, 0), (0.0042, 0), (0.0042, 0.0055), (0.0030, 0.0065), (0, 0.0065)], at, 12)
    elif kind == panels.B:
        box(part, 'Black', (-0.0092, 0, -0.0092), (0.0092, 0.0040, 0.0092), 0.0012, at=at)
    elif kind == panels.W:
        box(part, 'Black', (-0.020, 0, -0.0100), (0.020, 0.0030, 0.0100), 0.0012, at=at)
        for k in range(4):
            wheel = at @ shift(-0.0135 + 0.009 * k, 0.0005, 0) @ Matrix.Rotation(rad(90), 4, 'Z')
            turn(part, 'White' if k == 3 else 'Key', [(0, -0.0036), (0.0068, -0.0036), (0.0072, -0.0026), (0.0072, 0.0026), (0.0068, 0.0036), (0, 0.0036)], wheel, 14)
    if kind in KINDS:
        place = bpy.data.objects.new(KINDS[kind] + ' ' + words, None)
        assert place.name == KINDS[kind] + ' ' + words, 'two controls of a kind need two names'
        SCENE.collection.objects.link(place)
        place.matrix_world = at


# The parts that move, one of each: y out of the panel, -z up it (src/switches.lane turns them)
turn('Bat', 'Metal', [(0, 0), (0.0016, 0), (0.0026, 0.0125), (0.0027, 0.0150), (0.0018, 0.0168), (0, 0.0172)], shift(0, 0, 0), 10)
turn('Knob', 'Black', [(0, 0), (0.0125, 0), (0.0125, 0.0025), (0.0100, 0.0040), (0.0092, 0.0145), (0.0080, 0.0158), (0, 0.0158)], shift(0, 0, 0), 28)
box('Knob', 'White', (-0.0007, 0.0150, -0.0088), (0.0007, 0.0162, -0.0015), 0)
box('Cap', 'Key', (-0.0072, 0.0030, -0.0072), (0.0072, 0.0072, 0.0072), 0.0016)
# a guard, from its hinge: two cheeks and what joins them
cheek = [(-0.001, 0.0), (-0.001, 0.026), (0.009, 0.026), (0.0195, 0.019), (0.0215, 0.009), (0.018, 0.0)]
for s in (-1, 1):
    loft('Lid', 'Red', [[(x, y, z) for y, z in cheek] for x in (s * 0.0085, s * 0.0072)], bevel=0.0004)
over = [(0.018, 0.0), (0.0215, 0.009), (0.0195, 0.019), (0.009, 0.026), (-0.001, 0.026)]
under = [(-0.001, 0.0246), (0.0084, 0.0246), (0.0184, 0.0181), (0.0201, 0.0089), (0.0166, 0.0004)]
loft('Lid', 'Red', [[(x, y, z) for y, z in over + under] for x in (-0.0085, 0.0085)], bevel=0.0004)


def flat(x, y, z): return shift(x, y, z) @ Matrix.Rotation(rad(-90), 4, 'X')   # a panel that lies, read from behind


# ---------------------------------------------------------------------------
# The tub: floor, side walls and consoles

box('Tub', 'Black', (-0.44, -0.05, -1.05), (0.44, 0.0, 0.62), 0)
box('Tub', 'Black', (-0.44, -0.05, -1.10), (0.44, 0.785, -1.05), 0)
box('Tub', 'Black', (-0.45, 0.770, -1.10), (0.45, 0.795, -0.74), 0)
box('Tub', 'Gray', (-0.44, 0.0, 0.52), (0.44, 1.02, 0.56), 0.006)
for s in (-1, 1):
    # the wall, from behind the console up to the sill, round it, and down outside
    wall = [(0.425, 0.0), (0.425, 0.56), (0.430, 0.66), (0.442, 0.745), (0.452, 0.785), (0.466, 0.803), (0.486, 0.806), (0.503, 0.796), (0.508, 0.775), (0.508, 0.0)]
    ends = [(-1.04, 0.90), (-0.80, 0.965), (-0.55, 1.0), (0.0, 1.0), (0.56, 1.0)]
    loft('Tub', 'Gray', [[(s * x * k, y, z) for x, y in wall] for z, k in ends], sharp=50)
    # ribs, and a bundle of cables along it
    for z in (-0.40, 0.02, 0.36):
        loft('Tub', 'Gray', [[(s * x, y, z + d) for x, y in ((0.428, 0.57), (0.420, 0.58), (0.432, 0.735), (0.450, 0.765))] for d in (-0.012, 0.012)], bevel=0.003)
    for k, r in ((0, 0.0060), (1, 0.0045)):
        tube('Tub', 'Rubber', curve([(s * (0.416 - 0.010 * k), 0.600 + 0.012 * k, z) for z in (-0.36, -0.2, 0.0, 0.2, 0.5)], 3), r, 8)
    # the console: a lip, a black bed for the panels, a side that leans to the knees
    side = [(0.232, 0.0), (0.246, 0.50), (0.243, 0.556), (0.247, 0.578), (0.256, 0.584), (0.262, 0.578), (0.262, 0.566), (0.4255, 0.566), (0.4255, 0.0)]
    loft('Tub', 'Gray', [[(s * x, y, z) for x, y in side] for z in (-0.64, 0.50)], bevel=0.002)
    box('Tub', 'Black', (min(s * 0.262, s * 0.4255), 0.560, -0.625), (max(s * 0.262, s * 0.4255), 0.570, 0.495), 0)
X = 0.3435
for name, z in (('left 1', -0.510), ('quadrant', -0.2325), ('left 3', 0.040), ('left 4', 0.235)):
    panel('Consoles', name, flat(-X, 0.5745, z))
for name, z in (('right 1', -0.510), ('right 2', -0.305), ('right 3', -0.105), ('right 4', 0.090)):
    panel('Consoles', name, flat(X, 0.5745, z))
box('Consoles', 'Rubber', (-0.338, 0.572, -0.345), (-0.322, 0.5756, -0.075), 0.001)              # the throttle's slot
for x, z0, z1 in ((X, 0.190, 0.350), (X, 0.355, 0.490), (-X, 0.335, 0.490)):
    plate('Consoles', 'Black', rounded(-0.0825, -(z1 - z0) / 2, 0.0825, (z1 - z0) / 2, 0.004), 0.004, flat(x, 0.5745, (z0 + z1) / 2), 0.0012)
# a grille for air, and a map case
for k in range(9):
    box('Consoles', 'Gray', (X - 0.060, 0.5735, 0.212 + k * 0.0145), (X + 0.060, 0.5775, 0.219 + k * 0.0145), 0.0012)
box('Consoles', 'Gray', (-X - 0.070, 0.5735, 0.345), (-X + 0.070, 0.5830, 0.480), 0.004)

# ---------------------------------------------------------------------------
# The dash. FACE: x along it, y up it, z out of it, as src/screens.lane has it.

FACE = Matrix(((1, 0, 0, 0), (0, 0.9469, 0.3216, 0.735), (0, -0.3216, 0.9469, -0.6907), (0, 0, 0, 1)))
face = [(-0.392, -0.150), (-0.398, 0.02), (-0.372, 0.122), (-0.345, 0.143), (0.345, 0.143), (0.372, 0.122), (0.398, 0.02), (0.392, -0.150)]
plate('Dash', 'Gray', face, 0.05, FACE, 0.004)
for x in (-0.24, 0.0, 0.24):
    out = shift(x, 0, 0)
    plate('Dash', 'Rubber', rounded(-0.095, -0.095, 0.095, 0.095, 0.004), 0.012, FACE @ out @ shift(0, 0, 0.0095), 0)
    plate('Dash', 'Black', rounded(-0.1125, -0.1285, 0.1125, 0.1285, 0.012), 0.016, FACE @ out @ shift(0, 0, 0.0155), 0.0025,
          hole=rounded(-0.0905, -0.0905, 0.0905, 0.0905, 0.006))
    for row in (-0.107, 0.107):
        for k in range(-2, 3):
            key = FACE @ out @ shift(k * 0.036, row, 0)
            plate('Buttons', 'Key', rounded(-0.0125, -0.0080, 0.0125, 0.0080, 0.003), 0.012, key @ shift(0, 0, 0.0185), 0.0018, steps=3)
            box('Buttons', 'White', (-0.0040, -0.0006, 0.0180), (0.0040, 0.0006, 0.0187), 0, at=key)
    for sx in (-1, 1):
        for sy in (-1, 1):
            screw('Dash', FACE @ out @ shift(sx * 0.1055, sy * 0.1215, 0.0155) @ Matrix.Rotation(rad(90), 4, 'X'), 0.0028)
for x in (-0.378, 0.378):
    for y in (-0.135, 0.0):
        screw('Dash', FACE @ shift(x, y, 0) @ Matrix.Rotation(rad(90), 4, 'X'), 0.0045)

# under it, between the legs
MIDDLE = shift(0, 0.520, -0.622) @ Matrix.Rotation(rad(-14), 4, 'X')
loft('Dash', 'Gray', [[(x, y, z) for x in (-w, w)] + [(x, y, -0.90) for x in (w, -w)] for y, z, w in ((0.605, -0.628, 0.105), (0.425, -0.662, 0.105), (0.30, -0.700, 0.075), (0.0, -0.720, 0.070))], bevel=0.006)
panel('Dash', 'middle', MIDDLE @ shift(0, 0, 0.018))
for s in (-1, 1):
    # knee boards beside it, and an air outlet in each
    loft('Dash', 'Gray', [[(s * x, y, z) for x, y, z in ((0.105, 0.605, -0.655), (0.395, 0.605, -0.655), (0.395, 0.590, -0.70), (0.105, 0.590, -0.70))]] +
         [[(s * x, y, z) for x, y, z in ((0.120, 0.470, -0.735), (0.395, 0.470, -0.735), (0.395, 0.470, -0.77), (0.120, 0.470, -0.77))]], bevel=0.005)
    ball = shift(s * 0.185, 0.548, -0.690) @ Matrix.Rotation(rad(62), 4, 'X')
    turn('Dash', 'Black', [(0.026, -0.01), (0.026, 0.006), (0.023, 0.009), (0.019, 0.006), (0.017, -0.004), (0, -0.004)], ball, 24)
    for k in range(-2, 3):
        box('Dash', 'Key', (-0.016, -0.004, k * 0.0068 - 0.0008), (0.016, 0.003, k * 0.0068 + 0.0008), 0, at=ball)
    # pedals
    pedal = shift(s * 0.135, 0.20, -0.86) @ Matrix.Rotation(rad(-25), 4, 'X')
    plate('Dash', 'Metal', rounded(-0.048, -0.075, 0.048, 0.075, 0.012), 0.010, pedal, 0.002)
    for k in range(5):
        box('Dash', 'Rubber', (-0.042, -0.058 + k * 0.027, 0.0), (0.042, -0.048 + k * 0.027, 0.005), 0.0015, at=pedal)
    tube('Dash', 'Metal', [(s * 0.135, 0.17, -0.87), (s * 0.135, 0.10, -1.0), (s * 0.135, 0.06, -1.05)], 0.012, 10)

# the coaming: a hood over the screens, covered and sewn
def hood(z, half, top, side, e=4.0, n=28, lower=0.0):
    out = []
    for i in range(n + 1):
        t = -1 + 2 * i / n
        out.append((half * math.copysign(1 - (1 - abs(t)) ** 1.35, t), top - (top - side) * abs(t) ** e - lower, z))
    return out
over = [(-0.672, 0.396, 0.9040, 0.862), (-0.685, 0.400, 0.9140, 0.868), (-0.715, 0.402, 0.9180, 0.868), (-0.80, 0.398, 0.9170, 0.860), (-0.92, 0.384, 0.9080, 0.846), (-1.08, 0.350, 0.8900, 0.818)]
under = [(z, w - 0.006, t, s) for z, w, t, s in reversed(over)]
rings = [hood(*r) for r in over] + [hood(z, w, t, s, lower=0.016) for z, w, t, s in under] + [hood(-0.668, 0.392, 0.9000, 0.856, lower=0.004)]
o = loft('Dash', 'Cover', rings + rings[:1], close=False, caps=False, sharp=60)
for z, half, top, side in ((-0.700, 0.4015, 0.9164, 0.8682), (-1.0, 0.367, 0.8992, 0.8322)):
    tube('Dash', 'Rubber', hood(z, half, top, side), 0.0016, 6)

# the HUD: its box, the arms that hold the glass, and the glass's edge (src/glass.lane draws the picture)
base = [(-0.100, 0.0), (-0.100, 0.022), (-0.078, 0.036), (0.078, 0.036), (0.100, 0.022), (0.100, 0.0)]
loft('Dash', 'Black', [[(x * k, 0.900 + y * j, z) for x, y in base] for z, k, j in ((-0.725, 0.92, 0.72), (-0.745, 1.0, 1.0), (-0.905, 1.0, 1.0), (-0.945, 0.86, 0.5))], bevel=0.004)
turn('Dash', 'Rubber', [(0.062, 0), (0.062, 0.003), (0.055, 0.004), (0.053, 0.001), (0, 0.001)], shift(0, 0.9355, -0.825), 32)
def glass(x, up): return Vector((x, 1.13 + 0.195 * up, -0.735 + 0.043 * up))
for s in (-1, 1):
    arm = [glass(s * 0.199, u) for u in (-0.98, -0.6, 0.0, 0.55, 0.93)]
    loft('Dash', 'Black', [[p + Vector((s * dx, 0, dz)) for dx, dz in ((0, -w), (0.005, -w), (0.005, w), (0, w))] for p, w in zip(arm, (0.017, 0.013, 0.009, 0.007, 0.004))], bevel=0.0015)
    tube('Dash', 'Black', curve([glass(s * 0.202, -0.93), (s * 0.196, 0.928, -0.790), (s * 0.150, 0.916, -0.800), (s * 0.090, 0.914, -0.805)], 5), 0.0075, 12)
for u in (-1.0, 1.0):
    tube('Dash', 'Black', [glass(-0.199, u), glass(0.199, u)], 0.0016, 8)

# the handle of the gear: its plate on the wall
wall = shift(-0.4290, 0.700, -0.470) @ Matrix.Rotation(rad(90), 4, 'Y') @ Matrix.Rotation(rad(7), 4, 'X')
panel('Consoles', 'gear', wall, corners=False)

# ---------------------------------------------------------------------------
# The seat

def cushion(mat, path, half, thick, e=4.0, n=28, sew=True):
    rings = []
    m = frames(path)
    for i, (f, h) in enumerate(zip(m, thick)):
        y = Vector((0, 1, 0)) if abs(f.col[2].y) < 0.7 else Vector((0, 0, 1))
        way = Vector(f.col[2][:3])
        up = way.cross(Vector((1, 0, 0))).normalized()
        k = half[i] if isinstance(half, (list, tuple)) else half
        c = f.translation
        rings.append([c + Vector((1, 0, 0)) * x + up * v for x, v, _ in squircle(0, 0, k, h, 0, e, n)])
    loft('Seat', mat, rings, sharp=70)

cushion('Cloth', [(0, 0.420, z) for z in (-0.155, -0.150, -0.135, -0.05, 0.02, 0.026, 0.032, 0.12, 0.20, 0.215)], [0.180, 0.196, 0.203, 0.205, 0.204, 0.199, 0.204, 0.205, 0.200, 0.180], [0.012, 0.030, 0.040, 0.044, 0.041, 0.035, 0.041, 0.046, 0.040, 0.015])
def back_at(t): return (0, 0.44 + 0.62 * t, 0.262 + 0.100 * t)
cushion('Cloth', [back_at(t) for t in (0.0, 0.01, 0.04, 0.30, 0.330, 0.36, 0.62, 0.645, 0.67, 0.94, 0.985, 1.0)], [0.165, 0.182, 0.192, 0.200, 0.196, 0.200, 0.198, 0.193, 0.197, 0.186, 0.176, 0.160], [0.010, 0.028, 0.036, 0.040, 0.030, 0.040, 0.040, 0.030, 0.040, 0.036, 0.025, 0.008])
box('Seat', 'Black', (-0.215, 0.05, -0.150), (0.215, 0.392, 0.300), 0.012, steps=3)
loft('Seat', 'Black', [[(x, y, z) for x, z in ((-0.205, z0), (0.205, z0), (0.205, z0 + 0.12), (-0.205, z0 + 0.12))] for y, z0 in ((0.38, 0.285), (1.08, 0.392))], bevel=0.010)
# the box behind the head
loft('Seat', 'Black', [squircle(0, 1.215, w, h, z, 5.0, 32) for z, w, h in ((0.300, 0.115, 0.115), (0.312, 0.128, 0.130), (0.345, 0.140, 0.145), (0.500, 0.150, 0.150), (0.520, 0.140, 0.140))], sharp=60)
loft('Seat', 'Cover', [squircle(0, 1.215, w, h, z, 4.0, 32) for z, w, h in ((0.270, 0.080, 0.075), (0.276, 0.094, 0.090), (0.290, 0.102, 0.098), (0.306, 0.104, 0.100))], sharp=70)
for s in (-1, 1):
    rail = [(s * 0.222, 0.10, 0.30), (s * 0.222, 0.70, 0.385), (s * 0.205, 1.12, 0.430), (s * 0.170, 1.36, 0.455)]
    tube('Seat', 'Metal', curve(rail, 5), 0.012, 12)
    box('Seat', 'Gray', (min(s * 0.206, s * 0.226), 0.20, -0.145), (max(s * 0.206, s * 0.226), 0.435, 0.27), 0.008, steps=3)
    # belts: over the shoulder, and from the hip
    def belt(path, half, up):
        rings = []
        for f in frames(path):
            way = Vector(f.col[2][:3])
            across = way.cross(up).normalized()
            out = across.cross(way).normalized()
            c = f.translation
            rings.append([c + across * a + out * b for a, b in ((-half, 0), (-half, 0.0028), (half, 0.0028), (half, 0))])
        loft('Seat', 'Strap', rings, sharp=50)
    front = Vector((0, 0.15, -1))
    top = [(s * 0.070, 1.105, 0.330), (s * 0.075, 1.085, 0.312), (s * 0.082, 0.95, 0.298), (s * 0.090, 0.76, 0.268), (s * 0.075, 0.60, 0.240), (s * 0.040, 0.500, 0.205)]
    belt(curve(top, 6), 0.0225, front)
    box('Seat', 'Metal', (-0.028, -0.018, -0.006), (0.028, 0.018, 0.003), 0.003, at=shift(s * 0.0895, 0.775, 0.262) @ Matrix.Rotation(rad(9), 4, 'X'))
    belt(curve([(s * 0.205, 0.450, 0.195), (s * 0.170, 0.4700, 0.170), (s * 0.100, 0.4690, 0.120), (s * 0.045, 0.4690, 0.085)], 6), 0.0225, Vector((0, 1, 0)))
    box('Seat', 'Metal', (-0.024, -0.002, -0.030), (0.024, 0.006, 0.010), 0.003, at=shift(s * 0.060, 0.470, 0.095) @ Matrix.Rotation(rad(-55 * s), 4, 'Y'))
# the handle that throws it out, between the thighs
loop = [(-0.030, 0.415, -0.158), (-0.036, 0.455, -0.166), (-0.034, 0.492, -0.170), (-0.018, 0.512, -0.171), (0.018, 0.512, -0.171), (0.034, 0.492, -0.170), (0.036, 0.455, -0.166), (0.030, 0.415, -0.158)]
tube('Seat', 'Stripes', curve(loop, 5), 0.0085, 12)
box('Seat', 'Black', (-0.045, 0.385, -0.172), (0.045, 0.425, -0.140), 0.005)

# ---------------------------------------------------------------------------
# The canopy's frame

def bow(z0, z1, half, top, w, t, mat='Gray', n=40):
    """An arch from sill to sill that leans from z0 at its feet to z1 at its top."""
    rings = []
    for i in range(n + 1):
        a = math.pi * i / n
        x, up = half * math.copysign(abs(math.cos(a)) ** 0.85, math.cos(a)), math.sin(a) ** 0.85
        x2, up2 = (half - t) * math.copysign(abs(math.cos(a)) ** 0.85, math.cos(a)), (1 - t / top) * math.sin(a) ** 0.85
        z = z0 + (z1 - z0) * up
        c = 0.35 * t
        rings.append([(x, 0.800 + top * up, z - w), (x, 0.800 + top * up, z + w), (x2 * 0.995 + x * 0.005, 0.800 + top * up2, z + w - c), (x2 * 0.995 + x * 0.005, 0.800 + top * up2, z - w + c)])
    loft('Canopy', mat, rings, bevel=0.003, sharp=40)
bow(-0.640, -0.400, 0.476, 0.735, 0.020, 0.022)
bow(0.480, 0.520, 0.476, 0.735, 0.030, 0.030)
for s in (-1, 1):
    # rails along the sill, with hooks, and handles on the bow
    loft('Canopy', 'Gray', [[(s * x * k, y, z) for x, y in ((0.468, 0.800), (0.466, 0.822), (0.474, 0.832), (0.488, 0.832), (0.498, 0.820), (0.500, 0.800))] for z, k in ((-1.04, 0.90), (-0.80, 0.965), (-0.55, 1.0), (0.0, 1.0), (0.56, 1.0))], bevel=0.0025)
    for z in (-0.30, -0.02, 0.26):
        box('Canopy', 'Metal', (min(s * 0.456, s * 0.470), 0.806, z - 0.018), (max(s * 0.456, s * 0.470), 0.824, z + 0.018), 0.003)
    grab = [(s * 0.437, 1.130, -0.526), (s * 0.408, 1.150, -0.505), (s * 0.402, 1.200, -0.490), (s * 0.398, 1.250, -0.478), (s * 0.402, 1.282, -0.480)]
    tube('Canopy', 'Black', curve(grab, 5), 0.0085, 10)
box('Canopy', 'Black', (-0.026, 1.488, -0.412), (0.026, 1.514, -0.385), 0.006, steps=3)
tube('Canopy', 'Gray', curve([(-0.462, 0.808, -0.98), (-0.425, 0.803, -1.10), (-0.27, 0.788, -1.24), (0, 0.775, -1.31), (0.27, 0.788, -1.24), (0.425, 0.803, -1.10), (0.462, 0.808, -0.98)], 6), 0.013, 10)   # the windscreen's foot

# ---------------------------------------------------------------------------
# The stick. From its foot; a hand holds it 0.25 m up.

turn('Stick', 'Black', [(0.052, -0.030), (0.052, -0.020), (0.046, -0.014), (0, -0.014)], Matrix(), 24)
turn('Stick', 'Rubber', [(0.044, -0.016), (0.046, -0.008), (0.038, -0.002), (0.042, 0.006), (0.034, 0.012), (0.037, 0.020), (0.029, 0.026), (0.031, 0.034), (0.022, 0.040), (0.018, 0.050), (0, 0.050)], Matrix(), 24, sharp=80)
tube('Stick', 'Metal', curve([(0, 0.03, 0), (0, 0.10, 0.004), (0, 0.150, 0.006), (0, 0.185, 0.003)], 4), 0.0125, 16)
turn('Stick', 'Metal', [(0.0165, 0), (0.0185, 0.002), (0.0185, 0.012), (0.0165, 0.014), (0, 0.014)], shift(0, 0.158, 0.005), 20)
grip = [  # y, middle x and z, half wide and deep
    (0.170, 0.0, 0.004, 0.0160, 0.0180), (0.174, 0.0, 0.004, 0.0270, 0.0280), (0.181, 0.001, 0.004, 0.0290, 0.0300), (0.187, 0.001, 0.003, 0.0245, 0.0260),
    (0.196, 0.0, 0.001, 0.0185, 0.0215), (0.215, 0.0, 0.000, 0.0172, 0.0220), (0.235, 0.0, -0.001, 0.0178, 0.0228), (0.255, 0.0, -0.003, 0.0180, 0.0222),
    (0.275, 0.0, -0.005, 0.0186, 0.0228), (0.292, 0.0, -0.007, 0.0205, 0.0255), (0.306, -0.001, -0.009, 0.0232, 0.0285), (0.322, -0.002, -0.011, 0.0245, 0.0300),
    (0.336, -0.002, -0.013, 0.0238, 0.0290), (0.343, -0.002, -0.014, 0.0205, 0.0250), (0.346, -0.002, -0.014, 0.0120, 0.0160)]
rings = []
for y, cx, cz, hx, hz in grip:
    tilt = 0.30 * max(y - 0.29, 0) / 0.05
    rings.append([(x, y + tilt * (z - cz) * 0.9, z) for x, z, _ in squircle(cx, cz, hx, hz, 0, 2.5, 28)])
loft('Stick', 'Black', rings, sharp=70)
for k in range(5):   # where the fingers lie
    y = 0.206 + 0.0165 * k
    tube('Stick', 'Rubber', [(0.0165 * math.cos(a) , y, -0.001 - 0.0215 * math.sin(a)) for a in np.linspace(0.35, math.pi - 0.35, 12)], 0.0022, 6)
top = shift(-0.002, 0.3445, -0.012) @ Matrix.Rotation(rad(16), 4, 'X')
hat = top @ shift(-0.009, 0.0, 0.006)
turn('Stick', 'Metal', [(0.0085, -0.003), (0.0085, 0.0015), (0.0065, 0.0025), (0, 0.0025)], hat, 20)
turn('Stick', 'Key', [(0.0035, 0.001), (0.0040, 0.006), (0.0070, 0.0075), (0.0070, 0.0100), (0.0045, 0.0090), (0, 0.0085)], hat, 16, sharp=50)
turn('Stick', 'Red', [(0.0062, -0.002), (0.0062, 0.0040), (0.0050, 0.0052), (0, 0.0056)], top @ shift(0.010, 0, -0.004), 18)
turn('Stick', 'Key', [(0.0048, -0.002), (0.0048, 0.0030), (0.0038, 0.0042), (0, 0.0044)], top @ shift(0.009, -0.001, 0.013), 16)
trigger = [(0.0, 0.303, -0.036), (0.0, 0.296, -0.0455), (0.0, 0.285, -0.0450), (0.0, 0.272, -0.0410), (0.0, 0.262, -0.0425)]
tube('Stick', 'Red', curve(trigger, 5), [0.0058] * 6 + [0.0052] * 9 + [0.0045] * 5 + [0.0035], 10)
box('Stick', 'Key', (-0.006, 0.196, -0.032), (0.006, 0.214, -0.020), 0.002)

# ---------------------------------------------------------------------------
# The throttle: a grip on an arm that goes through its slot. From the middle of the grip.

body = []
for z, hx, hy, cy in ((-0.056, 0.012, 0.013, 0.002), (-0.052, 0.020, 0.021, 0.002), (-0.040, 0.0265, 0.027, 0.002), (-0.018, 0.0275, 0.029, 0.000), (0.008, 0.0265, 0.0285, -0.001), (0.032, 0.0255, 0.0270, -0.002), (0.046, 0.0215, 0.0225, -0.003), (0.052, 0.013, 0.014, -0.004)):
    body.append(squircle(0, cy, hx, hy, z, 3.0, 28))
loft('Throttle', 'Black', body, sharp=70)
for k in range(5):
    z = -0.034 + 0.0155 * k
    tube('Throttle', 'Rubber', [(-0.0262 * math.sin(a), 0.0282 * math.cos(a), z) for a in np.linspace(0.25, math.pi - 0.5, 12)], 0.0020, 6)
thumb = shift(0.0262, 0.004, -0.030) @ Matrix.Rotation(rad(-90), 4, 'Z')
turn('Throttle', 'Metal', [(0.0085, -0.003), (0.0085, 0.0020), (0.0065, 0.0030), (0, 0.0030)], thumb, 20)
turn('Throttle', 'Key', [(0.0035, 0.001), (0.0040, 0.0060), (0.0068, 0.0075), (0.0068, 0.0095), (0.0045, 0.0088), (0, 0.0085)], thumb, 16, sharp=50)
box('Throttle', 'Key', (-0.0045, -0.001, -0.0085), (0.0045, 0.0055, 0.0085), 0.0018, at=shift(0.0258, 0.006, -0.006) @ Matrix.Rotation(rad(-90), 4, 'Z'))
turn('Throttle', 'Red', [(0.0050, -0.002), (0.0050, 0.0035), (0.0040, 0.0046), (0, 0.0048)], shift(0.0252, 0.006, 0.014) @ Matrix.Rotation(rad(-90), 4, 'Z'), 16)
loft('Throttle', 'Metal', [[(x, y, z + dz) for x, z in ((-0.0045, -d), (0.0045, -d), (0.0045, d), (-0.0045, d))] for y, d, dz in ((-0.020, 0.018, 0), (-0.055, 0.012, 0.0), (-0.105, 0.010, 0.0))], bevel=0.0015)

# the gear's handle, pointing at the pilot: a wheel on an arm
tube('Gear handle', 'Metal', [(0, 0, -0.004), (0, 0, 0.066)], 0.0042, 12)
turn('Gear handle', 'Metal', [(0.011, -0.012), (0.011, 0.012), (0, 0.012)], Matrix.Rotation(rad(90), 4, 'Z'), 16, bevel=0.001)
knob = shift(0, 0, 0.082) @ Matrix.Rotation(rad(90), 4, 'Z')
turn('Gear handle', 'White', [(0.0125, -0.0085), (0.0185, -0.0085), (0.0205, -0.0060), (0.0212, 0.0), (0.0205, 0.0060), (0.0185, 0.0085), (0.0125, 0.0085)], knob, 28, sharp=50)
turn('Gear handle', 'Metal', [(0.0128, -0.0065), (0.0128, 0.0065), (0, 0.0065)], knob, 20)

# ---------------------------------------------------------------------------
# Hands: the right one; the left is its mirror. The palm faces -x, fingers held out go along -y, the
# thumb is at -z. In a fist what is held lies along z through the origin.

def blob(parts, size):
    """One skin over balls and capsules: [(from, to, r0, r1)]."""
    bm = bmesh.new()
    for a, b, r0, r1 in parts:
        a, b = Vector(a), Vector(b)
        way = b - a
        m = Matrix.Translation(a) @ way.to_track_quat('Z', 'Y').to_matrix().to_4x4() if way.length > 1e-6 else Matrix.Translation(a)
        n, rings = 14, []
        for j in range(5):
            t = math.pi / 2 * (1 - j / 4)
            rings.append((-r0 * math.sin(t), r0 * math.cos(t)))
        for j in range(5):
            t = math.pi / 2 * j / 4
            rings.append((way.length + r1 * math.sin(t), r1 * math.cos(t)))
        v = [[bm.verts.new(m @ Vector((max(r, 1e-5) * math.cos(i / n * math.tau), max(r, 1e-5) * math.sin(i / n * math.tau), z))) for i in range(n)] for z, r in rings]
        for p, q in zip(v, v[1:]):
            for i in range(n):
                bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
        bm.faces.new(v[0]); bm.faces.new(v[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('blob')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('blob', me)
    SCENE.collection.objects.link(o)
    r = o.modifiers.new('r', 'REMESH')
    r.mode, r.voxel_size = 'VOXEL', size
    s = o.modifiers.new('s', 'SMOOTH')
    s.factor, s.iterations = 0.5, 5
    d = o.modifiers.new('d', 'DECIMATE')
    d.ratio = 0.35
    apply(o)
    return o


def hand(part, fist):
    knuckle = [(0.026, -0.036, -0.032), (0.029, -0.040, -0.011), (0.028, -0.038, 0.011), (0.024, -0.032, 0.031)]
    thick = [0.0105, 0.0108, 0.0104, 0.0092]
    skin = []
    # the palm
    for z, x in ((-0.026, 0.023), (-0.009, 0.026), (0.009, 0.026), (0.026, 0.023)):
        skin.append(((x, -0.030, z * 1.12), (x + 0.001, 0.045, z * 0.72), 0.0125, 0.0145))
    skin.append(((0.016, 0.030, -0.024), (0.014, 0.002, -0.032), 0.0155, 0.0130))      # the ball of the thumb
    skin.append(((0.018, 0.036, 0.020), (0.018, 0.004, 0.026), 0.0120, 0.0105))
    fingers, long = [], (0.0, 0.004, 0.002, -0.010)
    for k in range(4):
        x, y, z = knuckle[k]
        if fist or k > 0:
            loose = 0.0 if fist else 0.005
            r = 0.0300 + loose
            path = [(x, y, z)] + [(r * math.cos(rad(a)), r * 1.02 * math.sin(rad(a)), z * (0.98 - 0.0008 * i)) for i, a in enumerate((-72, -130, -188 - long[k] * 900))]
        else:
            path = [(x, y, z), (x - 0.003, y - 0.044, z - 0.003), (x - 0.008, y - 0.070, z - 0.005), (x - 0.014, y - 0.091, z - 0.006)]
        for i in range(3):
            skin.append((path[i], path[i + 1], thick[k] * (1 - 0.07 * i), thick[k] * (0.93 - 0.07 * i)))
        fingers.append(path)
    thumb = [(0.012, 0.022, -0.036), (-0.004, 0.004, -0.050), (-0.020, -0.012, -0.050), (-0.032, -0.026, -0.044)] if fist else \
            [(0.012, 0.022, -0.036), (0.006, 0.000, -0.054), (-0.002, -0.022, -0.060), (-0.008, -0.042, -0.058)]
    for i in range(3):
        skin.append((thumb[i], thumb[i + 1], 0.0130 - 0.0010 * i, 0.0120 - 0.0010 * i))
    skin.append(((0.022, 0.045, 0.0), (0.022, 0.085, 0.0), 0.026, 0.025))              # the wrist
    o = blob(skin, 0.0032)
    # palm and the fingers' insides are leather
    me = o.data
    me.materials.append(MATERIALS['Glove']); me.materials.append(MATERIALS['Palm'])
    for p in me.polygons:
        c, inside = p.center, False
        r = math.hypot(c.x, c.y)
        if fist or c.y > -0.036:
            inside = p.normal.x * -c.x + p.normal.y * -c.y > 0.25 * max(r, 1e-6) and r < 0.034 or (p.normal.x < -0.45 and c.y > -0.04 and c.x > 0)
        else:
            inside = p.normal.x < -0.35
        p.material_index = 1 if inside else 0
    o['part'], o['sharp'], o['uv'] = part, 80, False
    cuff = [(0.050, 0.0270, 0.0320), (0.054, 0.0305, 0.0350), (0.070, 0.0315, 0.0365), (0.074, 0.0290, 0.0335)]
    loft(part, 'Palm', [[(x + 0.022, y, z) for x, z, _ in squircle(0, 0, a, b, 0, 2.2, 28)] for y, a, b in cuff], sharp=60)
    box(part, 'Strap', (0.050, 0.055, -0.012), (0.0555, 0.069, 0.016), 0.0015)
    arm = [(0.068, 0.030, 0.034, 0.0), (0.078, 0.036, 0.040, 0.001), (0.105, 0.0385, 0.0425, 0.002), (0.112, 0.0365, 0.0405, 0.002), (0.150, 0.0420, 0.0460, 0.004), (0.200, 0.0455, 0.0490, 0.006), (0.205, 0.0430, 0.0465, 0.006), (0.290, 0.0510, 0.0530, 0.010), (0.292, 0.0460, 0.0480, 0.010)]
    loft(part, 'Sleeve', [[(x + 0.022 + 0.0015 * math.sin(5 * math.atan2(z, x) + y * 60), y, z) for x, z, _ in squircle(0, 0, a, b, 0, 2.1, 32)] for y, a, b, _ in arm], sharp=70)


for side in ('Right', 'Left'):
    for fist in (False, True):
        before = set(SCENE.collection.objects)
        name = side + (' fist' if fist else ' hand')
        hand(name, fist)
        if side == 'Left':
            for o in set(SCENE.collection.objects) - before:
                o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
                o.data.flip_normals()

# ---------------------------------------------------------------------------
# Outside: a twin-engined carrier fighter's shape, with the long extensions of its wings beside the
# cockpit, twin tails that lean out before the tailplanes, and two engines side by side. About 16 m
# long and 11.4 wide. Low where the pilot looks over the nose.

#        z     half   top    bottom  corner
body = [(-3.90, 0.300, 0.300, -0.300, 2.1), (-3.30, 0.360, 0.400, -0.345, 2.2), (-2.40, 0.435, 0.565, -0.385, 2.5), (-1.60, 0.490, 0.700, -0.410, 2.8), (-1.10, 0.515, 0.770, -0.425, 3.1),
        (-0.60, 0.530, 0.796, -0.435, 3.4), (0.60, 0.550, 0.800, -0.455, 3.4), (1.30, 0.600, 0.920, -0.470, 3.2), (2.20, 0.720, 0.985, -0.490, 3.0), (3.20, 0.900, 0.980, -0.500, 3.0),
        (4.60, 1.050, 0.920, -0.500, 3.0), (6.20, 1.090, 0.800, -0.440, 3.0), (7.60, 1.050, 0.690, -0.320, 3.0), (8.70, 0.960, 0.600, -0.200, 3.0)]
def section(z, half, top, bottom, e, grow=0.0): return squircle(0, (top + bottom) / 2, half + grow, (top - bottom) / 2 + grow, z, e, 48)
hull = loft('Hull', 'Skin', [section(*r) for r in body], sharp=50)
pit = [(-0.4, -0.02), (0.4, -0.02), (0.4545, 0.10), (0.4545, 1.3), (-0.4545, 1.3), (-0.4545, 0.10)]
cut(hull, loft('Hull', 'Skin', [[(x * k, y, z) for x, y in pit] for z, k in ((-1.12, 0.86), (-0.55, 1.0), (0.58, 1.0))]))
tip = [(-5.62, 0.012, 0.012), (-5.57, 0.040, 0.040), (-5.40, 0.092, 0.092), (-5.00, 0.170, 0.170), (-4.45, 0.243, 0.243), (-3.90, 0.300, 0.300)]
loft('Hull', 'Nose', [squircle(0, -0.075 * ((-z - 3.9) / 1.72) ** 1.4, a, b, z, 2.05, 48) for z, a, b in tip], sharp=60)
for s in (-1, 1):   # what measures the air
    tube('Hull', 'Metal', [(s * 0.285, -0.130, -3.55), (s * 0.350, -0.165, -3.62), (s * 0.352, -0.167, -3.92)], [0.016, 0.013, 0.007], 8)
# a dark patch before the windscreen, so that it does not dazzle
strip = []
for a, b in zip(body[:4], body[1:5]):   # (between the hull's own rings, so that it lies on them)
    for t in np.linspace(0, 1, 4):
        ring = [Vector(p).lerp(Vector(q), t) for p, q in zip(section(*a), section(*b))]
        strip.append([p + Vector((p.x * 0.02, 0.006, 0)) for p in ring[6:19]])
loft('Hull', 'Nose', strip, close=False, caps=False, sharp=70)
# the canopy behind the pilot, and the spine it ends in
loft('Hull', 'Glass', [squircle(0, 0.86, a, b, z, 2.3, 40) for z, a, b in ((0.545, 0.470, 0.665), (0.60, 0.476, 0.670), (1.00, 0.462, 0.625), (1.50, 0.425, 0.500), (2.00, 0.370, 0.345), (2.45, 0.300, 0.190))], sharp=60)
loft('Hull', 'Skin', [squircle(0, 0.86, a, b, z, 2.4, 40) for z, a, b in ((2.02, 0.400, 0.350), (2.06, 0.415, 0.352), (2.60, 0.410, 0.285), (3.60, 0.360, 0.185), (5.20, 0.270, 0.085), (6.90, 0.160, -0.10 + 0.115))], sharp=50)
# as others see it, there is glass over the pilot too (src/ shows it on their jets)
loft('Bubble', 'Glass', [squircle(0, 0.76, a, b, z, 2.2, 40) for z, a, b in ((-1.62, 0.050, 0.02), (-1.45, 0.235, 0.135), (-1.15, 0.345, 0.345), (-0.75, 0.425, 0.560), (-0.30, 0.465, 0.700), (0.20, 0.480, 0.765), (0.56, 0.478, 0.770))], sharp=60)

def wing(part, mat, sections, bevel=0.0):
    """[(leading edge, trailing edge)] as points, with the thickness of each: a thin round-nosed section."""
    rings = []
    for lead, trail, thick in sections:
        a, b, t = Vector(lead), Vector(trail), thick
        up = Vector(sections[1][0]) - Vector(sections[0][0])
        n = (b - a).cross(up).normalized()
        out = [(0, 0), (0.02, 0.42), (0.10, 0.80), (0.35, 1.0), (0.70, 0.62), (1.0, 0.03)]
        rings.append([a + (b - a) * u + n * t * v for u, v in out] + [a + (b - a) * u - n * t * v for u, v in out[:0:-1]])
    loft(part, mat, rings, sharp=40)
# the edge of the wing's extension: z, how far out, how high, half as thick at the hull
edge = curve([(0.505, 0.470, -2.05), (0.590, 0.455, -1.70), (0.760, 0.425, -1.00), (0.905, 0.395, -0.20), (1.060, 0.360, 0.60), (1.270, 0.320, 1.30), (1.560, 0.275, 1.86), (1.960, 0.225, 2.30)], 3)
for s in (-1, 1):
    rings = []
    for p in edge:
        inner, thick = max(0.470, 0.470 + (p.z - 0.9) * 0.22), 0.012 + 0.058 * min((p.z + 2.05) / 3.0, 1.0)
        across = [(0.0, 1.0), (0.45, 0.80), (0.85, 0.34), (1.0, 0.0), (0.85, -0.34), (0.45, -0.80), (0.0, -1.0)]
        rings.append([(s * (inner + (p.x - inner) * u), p.y + thick * v, p.z) for u, v in across])
    last = rings[-1]
    rings.append([(x, y, 3.2) for x, y, z in last])
    loft('Hull', 'Skin', rings, sharp=35)
    # the fence on it
    loft('Hull', 'Skin', [[(s * x + d, y, z) for x, y, z, d in ((1.10, y0, z0, -0.006), (1.10 + 0.05 * (y1 - y0), y1, z0 + 0.10, -0.004), (1.10 + 0.05 * (y1 - y0), y1, z0 + 0.10, 0.004), (1.10, y0, z0, 0.006))]
                          for z0, y0, y1 in ((0.95, 0.33, 0.35), (1.25, 0.32, 0.52), (1.95, 0.27, 0.53), (2.05, 0.27, 0.35))], sharp=30)
    wing('Hull', 'Skin', [((s * 0.80, 0.22, 1.74), (s * 0.80, 0.22, 5.62), 0.100), ((s * 1.95, 0.21, 2.29), (s * 1.95, 0.21, 5.66), 0.085), ((s * 5.55, 0.15, 4.10), (s * 5.55, 0.15, 5.80), 0.026), ((s * 5.60, 0.15, 4.22), (s * 5.60, 0.15, 5.78), 0.010)])
    tube('Hull', 'Skin dark', [(s * 5.65, 0.15, 3.55), (s * 5.65, 0.15, 3.80), (s * 5.65, 0.15, 5.85), (s * 5.65, 0.15, 6.05)], [0.02, 0.048, 0.048, 0.02], 14)
    # the tailplanes, and the tails before them
    wing('Hull', 'Skin', [((s * 0.88, 0.10, 7.70), (s * 0.88, 0.10, 9.90), 0.055), ((s * 3.28, 0.02, 9.62), (s * 3.28, 0.02, 10.45), 0.016), ((s * 3.32, 0.02, 9.74), (s * 3.32, 0.02, 10.42), 0.008)])
    wing('Hull', 'Skin', [((s * 0.86, 0.55, 5.35), (s * 0.86, 0.55, 7.95), 0.075), ((s * 1.74, 2.94, 7.42), (s * 1.74, 2.94, 8.62), 0.022)])
    wing('Hull', 'Skin dark', [((s * 1.738, 2.935, 7.415), (s * 1.738, 2.935, 8.625), 0.0235), ((s * 1.795, 3.09, 7.60), (s * 1.795, 3.09, 8.62), 0.014)])
    # intakes under the extensions, their upper lip ahead
    duct = [(1.150, 0.268, 0.332, 0.975, -0.100), (1.190, 0.292, 0.356, 0.975, -0.100), (1.60, 0.310, 0.372, 0.970, -0.100), (2.60, 0.325, 0.385, 0.960, -0.105), (4.00, 0.330, 0.370, 0.930, -0.100), (5.60, 0.270, 0.290, 0.870, -0.060), (7.00, 0.130, 0.150, 0.850, 0.020)]
    def lip(ring, z, cy): return [(x, y, z0 - (y - cy) * 0.42 * max(0.0, 1.0 - (z - 1.15) / 1.4)) for x, y, z0 in ring]
    loft('Hull', 'Skin', [lip(squircle(s * cx, cy, a, b, z, 3.6, 36), z, cy) for z, a, b, cx, cy in duct], sharp=50)
    loft('Hull', 'Rubber', [lip(squircle(s * 0.975, -0.100, a, b, z, 3.6, 36), 1.15, -0.100) for z, a, b in ((1.138, 0.245, 0.309), (1.146, 0.247, 0.311))])
    # the engines' ends
    loft('Hull', 'Skin dark', [squircle(s * x, y, r, r, z, 2.0, 40) for z, x, y, r in ((7.90, 0.500, 0.200, 0.300), (8.55, 0.510, 0.195, 0.462), (9.02, 0.510, 0.190, 0.470), (9.06, 0.510, 0.190, 0.455))], sharp=50)
    turn('Hull', 'Hot metal', [(0.452, -0.03), (0.440, 0.22), (0.372, 0.70), (0.356, 0.70), (0.400, 0.25), (0.400, -0.2), (0, -0.2)], shift(s * 0.51, 0.19, 9.06) @ Matrix.Rotation(rad(90), 4, 'X'), 32, sharp=30)
    for k in range(16):
        a = k / 16 * math.tau
        tube('Hull', 'Rubber', [(s * 0.51 + 0.443 * math.cos(a), 0.19 + 0.443 * math.sin(a), 9.26), (s * 0.51 + 0.374 * math.cos(a), 0.19 + 0.374 * math.sin(a), 9.74)], 0.006, 5)
    # what the bombs hang on
    for x in (1.7, 2.6, 3.5):
        loft('Hull', 'Skin dark', [[(s * x + dx * k, y, z) for dx, z in ((0, z0), (0.040, z0 + 0.16), (0.040, z1 - 0.2), (0, z1), (-0.040, z1 - 0.2), (-0.040, z0 + 0.16))] for y, k, z0, z1 in ((-0.02, 0.9, 2.85, 4.10), (0.04, 1.0, 2.80, 4.20), (0.20, 0.9, 3.05, 4.40))], bevel=0.006)

# the wheels: from where their legs turn
def tyre(part, r, half, at):
    turn(part, 'Rubber', [(r * 0.58, -half), (r * 0.90, -half), (r, -half * 0.55), (r, half * 0.55), (r * 0.90, half), (r * 0.58, half)], at, 32, sharp=30, caps=False)
    turn(part, 'White', [(0, -half * 0.55), (r * 0.42, -half * 0.55), (r * 0.60, -half * 0.95), (r * 0.60, half * 0.95), (r * 0.42, half * 0.55), (0, half * 0.55)], at, 28, sharp=30)
axle = Matrix.Rotation(rad(90), 4, 'Z')
tube('Nose wheel', 'White', [(0, 0.10, 0), (0, -0.75, 0)], 0.055, 18)
tube('Nose wheel', 'Metal', [(0, -0.70, 0), (0, -1.16, 0)], 0.038, 16)
for s in (-1, 1):
    tube('Nose wheel', 'White', curve([(s * 0.03, -1.10, 0), (s * 0.115, -1.15, 0), (s * 0.120, -1.38, 0)], 4), 0.022, 10)
tube('Nose wheel', 'White', [(0, -0.05, 0.60), (0, -0.70, 0.03)], 0.025, 10)
tube('Nose wheel', 'Metal', [(-0.13, -1.38, 0), (0.13, -1.38, 0)], 0.022, 12)
tyre('Nose wheel', 0.27, 0.085, shift(0, -1.38, 0) @ axle)
tube('Main wheel', 'White', [(0, 0.20, 0), (0, -0.80, 0)], 0.075, 18)
tube('Main wheel', 'Metal', [(0, -0.75, 0), (0, -1.22, 0)], 0.052, 16)
tube('Main wheel', 'White', [(0, 0.05, -0.75), (0, -0.72, -0.04)], 0.032, 10)
tube('Main wheel', 'White', [(-0.05, -1.31, 0), (0.05, -1.31, 0)], 0.075, 16)
tyre('Main wheel', 0.34, 0.13, shift(0, -1.31, 0) @ axle)

# ---------------------------------------------------------------------------
# One mesh for each part and material, and out

groups = {}
for o in list(SCENE.collection.objects):
    me = o.data
    if me is None:                # (a control's place)
        continue
    if len(me.materials) > 1:     # (the gloves)
        for i, m in enumerate(me.materials):
            q = o.copy()
            q.data = me.copy()
            SCENE.collection.objects.link(q)
            bm = bmesh.new()
            bm.from_mesh(q.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != i], context='FACES')
            for f in bm.faces:
                f.material_index = 0
            bm.to_mesh(q.data)
            bm.free()
            q.data.materials.clear()
            q.data.materials.append(m)
            groups.setdefault((o['part'], m.name), []).append(q)
            q['whole'] = True
        bpy.data.objects.remove(o)
        continue
    groups.setdefault((o['part'], o['mat']), []).append(o)
paint.lay_out([o for (part, mat), objects in groups.items() if part == 'Hull' and mat in paint.PAINTED for o in objects])
total = 0
for (part, mat), objects in groups.items():
    for o in objects:
        me = o.data
        for p in me.polygons:
            p.use_smooth = True
        if not me.uv_layers:
            # each face from the side it looks to, as large as the bumps are
            layer = me.uv_layers.new(name='UVMap')
            k = 1.0 / REPEAT.get(mat, 0.25)
            for p in me.polygons:
                axis = max(range(3), key=lambda i: abs(p.normal[i]))
                u, v = [(2, 1), (0, 2), (0, 1)][axis]
                for i in p.loop_indices:
                    c = me.vertices[me.loops[i].vertex_index].co
                    layer.data[i].uv = (c[u] * k, c[v] * k)
        me.set_sharp_from_angle(angle=rad(o['sharp']))
        o.modifiers.new('t', 'TRIANGULATE').keep_custom_normals = True
        apply(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = part + '.' + mat
    o.data.calc_loop_triangles()
    total += len(o.data.loop_triangles)
    print(f'{o.name:24} {len(o.data.loop_triangles):7} triangles')
print('total', total)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=os.path.join(ASSETS, 'jet.glb'), export_format='GLB', export_yup=False, export_apply=False, export_tangents=True,
                          export_animations=False, export_extras=False, export_image_format='AUTO')
