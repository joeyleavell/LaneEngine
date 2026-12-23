"""Regenerate the sky showcase: a lake valley under the atmosphere, mountains out to 25 km
(Python 3, standard library only). One unit is a meter; the view is along -z."""
import json
import random
import zlib
from array import array
from math import cos, exp, floor, hypot, pi, sin, sqrt
from pathlib import Path
from struct import pack

ROOT = Path(__file__).resolve().parent
MODEL = "assets/valley.glb"
SCENE = "scenes/valley.lscene"
WATER = -5.0
SNOW = 1150.0

blob = bytearray()
images = []
views, accessors, primitives = [], [], []
meshes, materials, looks, entities = [], [], [], []


# --- The land's height -------------------------------------------------------------------

def lattice(x, y):
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535


def noise(x, y):
    i, j = floor(x), floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a = lattice(i, j) + (lattice(i + 1, j) - lattice(i, j)) * u
    b = lattice(i, j + 1) + (lattice(i + 1, j + 1) - lattice(i, j + 1)) * u
    return a + (b - a) * v


def step(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def height(x, z):
    r = hypot(x, z)
    # the lake: a bowl ahead of the terrace
    shore = hypot(x / 620, (z + 900) / 830) + 0.22 * (noise(x / 170 + 9, z / 170) - 0.5)
    land = 1 - 6.5 * step(8, 60, r) + 22 * step(1.0, 1.7, shore) * noise(x / 90, z / 90)
    low = land + (WATER - 9 - land) * (1 - step(0.86, 1.06, shore))
    if r < 40:
        low += (0 - low) * (1 - step(16, 40, r)) - 0.15 * step(14, 18, r)
    # ridges, higher the farther they are
    ridge, size, weight, total = 0, 5200, 1, 0
    for k in range(7):
        n = 1 - abs(2 * noise(x / size + 31 * k, z / size + 17 * k) - 1)
        ridge += n * n * weight * (0.45 + 0.55 * ridge / total if k else 1)
        total += weight
        weight *= 0.5
        size *= 0.47
    ridge /= total
    far = step(1500, 9000, r)
    return low + step(1100, 3800, r) * (260 + 2100 * far) * max(ridge - 0.12, 0) * 1.25


# --- glTF --------------------------------------------------------------------------------

def accessor(rows, indices=False):
    offset = len(blob)
    if indices:
        blob.extend(array("I", rows).tobytes())
    else:
        for row in rows:
            blob.extend(pack(f"<{len(row)}f", *row))
    views.append(dict(buffer=0, byteOffset=offset, byteLength=len(blob) - offset))
    acc = dict(bufferView=len(views) - 1, count=len(rows), type="SCALAR" if indices else f"VEC{len(rows[0])}",
               componentType=5125 if indices else 5126)
    if not indices:
        acc.update(min=list(map(min, zip(*rows))), max=list(map(max, zip(*rows))))
    accessors.append(acc)
    return len(accessors) - 1


def mesh(points, normals, indices, look, uvs=None):
    attributes = dict(POSITION=accessor(points), NORMAL=accessor(normals))
    if uvs:
        attributes["TEXCOORD_0"] = accessor(uvs)
    primitives.append(dict(attributes=attributes, indices=accessor(indices, True), material=look))
    radius = max(sqrt(sum(c * c for c in p)) for p in points)
    meshes.append(dict(asset=0, asset_mesh=len(meshes), bounds=[0, 0, 0, round(radius, 4)]))
    return len(meshes) - 1


def material(name, color, rough, metal=0, glass=0, glow=0):
    look = dict(name=name, pbrMetallicRoughness=dict(
        baseColorFactor=[*color, 0.4 if glass else 1], roughnessFactor=rough, metallicFactor=metal))
    if glass:
        look.update(alphaMode="BLEND", doubleSided=True,
                    extensions={"KHR_materials_transmission": {"transmissionFactor": glass}})
    if glow:
        look.update(emissiveFactor=color,
                    extensions={"KHR_materials_emissive_strength": {"emissiveStrength": glow}})
    looks.append(look)
    materials.append(dict(name=name, base_color=[*color, 0.4 if glass else 1], roughness=rough,
                          metallic=metal, model=0, model_material=len(looks) - 1))
    return len(looks) - 1


def node(name, parent=-1, pos=(0, 0, 0), **fields):
    entities.append(dict(name=name, parent=parent, position=[round(x, 3) for x in pos], **fields))
    return len(entities) - 1


def put(name, shape, look, pos, parent, scale=1.0):
    return node(name, parent, pos, rotation=[0, 0, 0, 1], scale=round(scale, 3), mesh=shape,
                material=look)


def lathe(profile, look, segments=48):
    """Each row: radius, height and the normal in that plane."""
    points, normals, indices = [], [], []
    for r, y, nr, ny in profile:
        for i in range(segments + 1):
            a = 2 * pi * i / segments
            points.append((r * cos(a), y, r * sin(a)))
            normals.append((nr * cos(a), ny, nr * sin(a)))
    w = segments + 1
    for j in range(len(profile) - 1):
        for i in range(segments):
            a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1
            indices += [a, c, b, b, c, d]
    return mesh(points, normals, indices, look)


def box(size, look):
    points, normals, indices = [], [], []
    for axis in range(3):
        for side in (-1, 1):
            base = len(points)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0] * 3
                p[axis], p[(axis + 1) % 3], p[(axis + 2) % 3] = side, u * side, v
                points.append(tuple(a * b * 0.5 for a, b in zip(p, size)))
                normals.append(tuple(side if i == axis else 0 for i in range(3)))
            indices += [base + i for i in (0, 1, 2, 0, 2, 3)]
    return mesh(points, normals, indices, look)


# --- The land, in rings that widen with distance, split by what covers it ------------------

ground = material("Land", [1, 1, 1], 0.92)
water = material("Lake", [0.012, 0.022, 0.026], 0.045)
paving = material("Terrace", [0.36, 0.34, 0.31], 0.75)
bark = material("Fir", [0.018, 0.04, 0.02], 0.95)
glass = material("Glass", [0.35, 0.72, 0.62], 0.05, glass=0.95)
steel = material("Dark steel", [0.12, 0.13, 0.14], 0.4, 0.8)
lamp = material("Lantern", [1, 0.62, 0.28], 0.5, glow=1500)

RINGS, SPOKES = 215, 256
FIRST, GROW = 3.0, (26000 / 3) ** (1 / (RINGS - 1))


land = node("01  |  Land")
points, normals, uvs, indices = [], [], [], []
for j in range(RINGS + 1):
    r = FIRST * GROW ** (j - 1) if j else 0.0
    for i in range(SPOKES + 1):
        a = 2 * pi * (i % SPOKES) / SPOKES
        x, z = r * cos(a), r * sin(a)
        points.append((x, height(x, z), z))
        uvs.append((i / SPOKES, j / RINGS))
for j in range(RINGS + 1):
    for i in range(SPOKES + 1):
        # across the neighbors, outward and around (the middle point is flat)
        if j == 0:
            normals.append((0.0, 1.0, 0.0))
            continue
        row = j * (SPOKES + 1)
        a, b = points[min(j + 1, RINGS) * (SPOKES + 1) + i], points[row - SPOKES - 1 + i]
        c, d = points[row + (i + 1) % SPOKES], points[row + (i - 1) % SPOKES]
        p, q = [m - n for m, n in zip(a, b)], [m - n for m, n in zip(c, d)]
        n = (q[1] * p[2] - q[2] * p[1], q[2] * p[0] - q[0] * p[2], q[0] * p[1] - q[1] * p[0])
        size = sqrt(sum(m * m for m in n))
        normals.append(tuple(m / size for m in n))
for j in range(RINGS):
    for i in range(SPOKES):
        a = j * (SPOKES + 1) + i
        b, c, d = a + 1, a + SPOKES + 1, a + SPOKES + 2
        indices += [a, b, c, b, d, c]


def between(rows, u, v):
    i, j = min(int(u * SPOKES), SPOKES - 1), min(int(v * RINGS), RINGS - 1)
    s, t = u * SPOKES - i, v * RINGS - j
    a = j * (SPOKES + 1) + i
    b, c, d = a + 1, a + SPOKES + 1, a + SPOKES + 2
    return [(rows[a][k] * (1 - s) + rows[b][k] * s) * (1 - t) + (rows[c][k] * (1 - s) + rows[d][k] * s) * t
            for k in range(3)]


def mix(a, b, t):
    return [p + (q - p) * t for p, q in zip(a, b)]


def srgb(c):
    c = min(max(c, 0), 1)
    return round(255 * (12.92 * c if c < 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))


# What covers it, around (u) and outward (v) as the rings go: meadow, woods, rock, snow.
W, H = 1024, 768
rows = bytearray()
for q in range(H):
    rows.append(0)
    for p in range(W):
        u, v = (p + 0.5) / W, (q + 0.5) / H
        x, y, z = between(points, u, v)
        up = between(normals, u, v)[1]
        size = max(hypot(x, z) * 0.02, 0.6)
        fine = noise(x / size, z / size)
        wide = noise(x / 330 + 5, z / 330)
        c = mix([0.075, 0.115, 0.03], [0.13, 0.14, 0.05], fine * 0.6 + wide * 0.4)
        c = mix(c, [0.022, 0.045, 0.02], step(0.4, 0.6, wide) * step(60, 400, hypot(x, z)))
        c = mix(c, [0.2 + 0.09 * fine, 0.185 + 0.085 * fine, 0.17 + 0.08 * fine],
                max(1 - step(0.72, 0.88, up + 0.1 * (fine - 0.5)), step(520, 860, y + 260 * (wide - 0.5))))
        c = mix(c, [0.2, 0.18, 0.13], 1 - step(WATER + 0.4, WATER + 1.6, y))
        white = step(SNOW - 230, SNOW + 90, y + 420 * (wide - 0.5) + 160 * (fine - 0.5))
        c = mix(c, [0.84, 0.88, 0.93], white * step(0.5, 0.68, up + 0.12 * (fine - 0.5)))
        rows += bytes(map(srgb, c))


def chunk(kind, data):
    return pack(">I", len(data)) + kind + data + pack(">I", zlib.crc32(kind + data))


png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", pack(">2I5B", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))
images.append(dict(bufferView=len(views), mimeType="image/png"))
views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(png)))
blob += png + bytes(-len(png) % 4)
looks[ground]["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=0)
put("Valley", mesh(points, normals, indices, ground, uvs), ground, (0, 0, 0), land)
ring = [(1100 * cos(2 * pi * i / 64), 0, 1100 * sin(2 * pi * i / 64)) for i in range(64)]
lake = mesh([(0, 0, 0)] + ring, [(0, 1, 0)] * 65,
            [v for i in range(64) for v in (0, 1 + (i + 1) % 64, 1 + i)], water)
put("Lake", lake, water, (0, WATER, -930), land)

# --- Firs, for scale: from the terrace to the far shore ------------------------------------

random.seed(7)
profile = []
for k in range(5):
    base, top = 0.1 + 0.17 * k, 0.1 + 0.17 * k + 0.24
    wide = 0.21 * (1 - 0.17 * k)
    profile += [(wide * 0.35, base + 0.03, 0.2, -0.98), (wide, base, 0.75, 0.66), (wide * 0.12, top, 0.75, 0.66)]
fir = lathe([(0.02, -0.05, 1, 0), (0.02, 0.1, 1, 0)] + profile, bark, 9)
wood = node("02  |  Firs")
count = 0
while count < 520:
    a, r = random.uniform(0, 2 * pi), 38 * (1700 / 38) ** random.random()
    x, z = r * cos(a), r * sin(a)
    y = height(x, z)
    # an open view over the lake, and clumps
    if y < WATER + 0.6 or (abs(x) < 0.3 * -z + 8 and r < 260) or noise(x / 60, z / 60) < 0.42:
        continue
    count += 1
    put(f"Fir {count}", fir, bark, (x, y, z), wood, random.uniform(9, 21))

# --- The terrace: metal from mirror to matte, glass, lanterns ------------------------------

stage = node("03  |  Terrace")
put("Paving", lathe([(9, -1.5, 1, 0), (9, 0.12, 1, 0), (9, 0.12, 0, 1), (0, 0.12, 0, 1)], paving, 96),
    paving, (0, 0, 0), stage)
ball = lathe([(sin(pi * i / 32), -cos(pi * i / 32), sin(pi * i / 32), -cos(pi * i / 32))
              for i in range(33)], paving, 64)
plinth = box((0.7, 0.75, 0.7), paving)
for i in range(6):
    silver = material(f"Silver {i * 0.2:.1f}", [0.95, 0.94, 0.92], max(i * 0.2, 0.03), 1)
    x, z = -4.2 + 1.35 * i, -4.6 + 0.12 * (i - 2.5) ** 2
    put(f"Plinth {i + 1}", plinth, paving, (x, 0.49, z), stage)
    put(f"Sphere {i + 1}", ball, silver, (x, 1.35, z), stage, 0.48)
put("Plinth 7", plinth, paving, (4.6, 0.49, -3.9), stage)
put("White sphere", ball, material("Chalk", [0.8, 0.8, 0.78], 0.9), (4.6, 1.35, -3.9), stage, 0.48)
post = box((0.09, 2.5, 0.09), steel)
pane = box((2.3, 2.1, 0.04), glass)
for side in (-1, 1):
    x = 6.6 * side
    for dx in (-1.2, 1.2):
        put("Post", post, steel, (x + dx, 1.37, -3.4), stage)
    put("Pane", pane, glass, (x, 1.45, -3.4), stage)
bulb = lathe([(0.11 * sin(pi * i / 12), -0.16 * cos(pi * i / 12), sin(pi * i / 12), -cos(pi * i / 12))
              for i in range(13)], lamp, 16)
stand = box((0.07, 1.5, 0.07), steel)
for i, (x, z) in enumerate(((-7.9, -1.4), (7.9, -1.4), (-2.6, -7.6), (2.6, -7.6))):
    at = node(f"Lantern {i + 1}", stage, (x, 0.12, z))
    put("Stand", stand, steel, (0, 0.75, 0), at)
    put("Flame", bulb, lamp, (0, 1.68, 0), at)
    node("Light", at, (0, 1.68, 0),
         light=dict(kind="point", color=[1, 0.62, 0.28], intensity=2500, unit="lumen", range=18,
                    shadows=True))

# --- Write ---------------------------------------------------------------------------------

elevation, azimuth = 11.0 * pi / 180, -72.0 * pi / 180
environment = dict(
    sky_mode="atmosphere", sun_color=[1, 1, 1], sun_intensity=128000,
    sun_toward=[round(v, 6) for v in (cos(azimuth) * cos(elevation), sin(elevation),
                                      sin(azimuth) * cos(elevation))],
    exposure_mode="auto", auto_min_ev=1, auto_max_ev=15.5, exposure_compensation=0.3,
    air_mie=1.5, sea_level=WATER - 400, clouds="fair",
    fog_density=0.0035, fog_height=WATER, fog_falloff=0.09, fog_distance=900, fog_anisotropy=0.6,
    shadow_distance=260, shadow_softness=0.0047, local_shadows=True)

while len(blob) % 4:
    blob.append(0)
doc = dict(asset=dict(version="2.0"), extensionsUsed=["KHR_materials_transmission", "KHR_materials_emissive_strength"],
           scene=0, scenes=[dict(nodes=list(range(len(primitives))))],
           nodes=[dict(mesh=i) for i in range(len(primitives))],
           meshes=[dict(primitives=[p]) for p in primitives], materials=looks, images=images, textures=[dict(source=0, sampler=0)],
           samplers=[dict(wrapS=10497, wrapT=33071)], accessors=accessors,
           bufferViews=views, buffers=[dict(byteLength=len(blob))])
text = json.dumps(doc, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
for path in (MODEL, SCENE):
    (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
(ROOT / MODEL).write_bytes(pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob))
                           + pack("<I4s", len(text), b"JSON") + text
                           + pack("<I4s", len(blob), b"BIN\0") + blob)
reach = max(m["bounds"][3] for m in meshes)
scene = dict(version=1, environment=environment,
             assets=[dict(kind="file", path=MODEL, bounds=[0, 0, 0, reach])],
             materials=materials, meshes=meshes, entities=entities)
with open(ROOT / SCENE, "w", newline="\n") as f:
    f.write("{\n")
    for i, (key, value) in enumerate(scene.items()):
        if isinstance(value, list):
            f.write(f' "{key}": [\n' + ",\n".join("  " + json.dumps(v) for v in value) + "\n ]")
        else:
            f.write(f' "{key}": {json.dumps(value)}')
        f.write(",\n" if i < len(scene) - 1 else "\n")
    f.write("}\n")
print(f"{len(points)} land vertices, {len(entities)} entities, {len(blob) >> 10} KB")
