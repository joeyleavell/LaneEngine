"""The sample project the editor opens by default: one asset of every kind,
small, in a project's folder layout.

  Sample.lproject                     the project (roots, cache, startup scene)
  assets/models/cases.glb             copied from samples/model/data
  assets/models/textures.glb
  assets/textures/bricks.png          a color map, its normal map, its
  assets/textures/bricks_n.png        metallic-roughness map (128 x 128)
  assets/textures/bricks_mr.png
  assets/materials/bricks.lmat        a material using the three
  assets/materials/gold.lmat          materials of constants only
  assets/materials/clay.lmat
  assets/audio/chime.wav              half a second of a decaying chord (22050 Hz, 16-bit mono)
  scenes/main.lscene                  the startup scene: a floor, the textures.glb shapes, a bricks cube, a sun
  assets/textures/puff.png            four puffs of smoke, 2 x 2 (128 x 128, with alpha)
  assets/effects/*.lfx                particle effects: a campfire, a fountain, smoke from puff.png
  scenes/gallery.lscene               a second scene (cases.glb and two spheres)
  scenes/effects.lscene               the three effects on entities

Paths in the files are relative to the project's folder.

  python samples/project/make_project.py
"""
import math, os, random, shutil, struct, wave, zlib

root = os.path.dirname(os.path.abspath(__file__))
repo = os.path.dirname(os.path.dirname(root))
N = 128
random.seed(7)

def path(*p):
    full = os.path.join(root, *p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    return full

def text(rel, s):
    open(path(*rel.split("/")), "w", encoding="utf-8", newline="\n").write(s)

def png(rel, rows):  # rows: list of bytes, RGB
    raw = b"".join(b"\x00" + r for r in rows)
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(path(*rel.split("/")), "wb").write(data)

# Bricks: 8 rows of 4, offset every other row, 2-texel mortar; a height for the normal map.
noise = [[random.random() for _ in range(N)] for _ in range(N)]
tint = [[0.8 + 0.4 * random.random() for _ in range(8)] for _ in range(8)]
B = N // 8
def brick(x, y):
    row = y // B
    xs = (x + (B // 2 if row % 2 else 0)) % N
    col = xs // (2 * B)
    mortar = (y % B) < 2 or (xs % (2 * B)) < 2
    return mortar, row, col
height = [[0.0] * N for _ in range(N)]
color, mr = [], []
for y in range(N):
    c, m = bytearray(), bytearray()
    for x in range(N):
        mortar, row, col = brick(x, y)
        n = noise[y][x]
        if mortar:
            v = 150 + 30 * n
            c += bytes([int(v), int(v * 0.97), int(v * 0.9)])
            m += bytes([255, 240, 0])
        else:
            t = tint[row][col]
            c += bytes([min(255, int((150 + 40 * n) * t)), int((70 + 25 * n) * t), int((50 + 20 * n) * t)])
            m += bytes([255, int(150 + 60 * n), 0])
            height[y][x] = 1.0 + 0.15 * n
    color.append(bytes(c)); mr.append(bytes(m))
normal = []
for y in range(N):
    r = bytearray()
    for x in range(N):
        dx = height[y][(x + 1) % N] - height[y][(x - 1) % N]
        dy = height[(y + 1) % N][x] - height[(y - 1) % N][x]
        nx, ny, nz = -dx * 2.0, dy * 2.0, 1.0
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        r += bytes([int((nx / l * 0.5 + 0.5) * 255), int((ny / l * 0.5 + 0.5) * 255), int((nz / l * 0.5 + 0.5) * 255)])
    normal.append(bytes(r))
png("assets/textures/bricks.png", color)
png("assets/textures/bricks_n.png", normal)
png("assets/textures/bricks_mr.png", mr)

text("assets/materials/bricks.lmat", """{
  "version": 1,
  "base_color": { "factor": [1, 1, 1, 1], "texture": "assets/textures/bricks.png" },
  "normal": { "texture": "assets/textures/bricks_n.png", "scale": 1 },
  "metal_rough": { "roughness": 1, "metalness": 1, "texture": "assets/textures/bricks_mr.png" },
  "sampler": { "filter": "linear", "wrap_u": "repeat", "wrap_v": "repeat" }
}
""")
text("assets/materials/gold.lmat", """{
  "version": 1,
  "base_color": { "factor": [1.0, 0.77, 0.34, 1] },
  "metal_rough": { "roughness": 0.3, "metalness": 1 }
}
""")
text("assets/materials/clay.lmat", """{
  "version": 1,
  "base_color": { "factor": [0.7, 0.32, 0.2, 1] },
  "metal_rough": { "roughness": 0.75, "metalness": 0 }
}
""")

rate = 22050
with wave.open(path("assets", "audio", "chime.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    frames = bytearray()
    for i in range(rate // 2):
        t = i / rate
        v = sum(math.sin(2 * math.pi * f * t) for f in (523.25, 659.25, 783.99)) / 3
        v *= math.exp(-5.0 * t) * min(1.0, t * 200)
        frames += struct.pack("<h", int(v * 30000))
    w.writeframes(bytes(frames))

for name in ("cases.glb", "textures.glb"):
    shutil.copyfile(os.path.join(repo, "samples", "model", "data", name), path("assets", "models", name))

def entity(name, parent, pos, scale, mesh=None, mat=None, rot=(0, 0, 0, 1)):
    e = '    { "name": "%s", "parent": %d, "visible": true, "position": [%g, %g, %g], "rotation": [%g, %g, %g, %g], "scale": %g' % (
        name, parent, pos[0], pos[1], pos[2], rot[0], rot[1], rot[2], rot[3], scale)
    if mesh is not None:
        e += ', "mesh": %d, "material": %d' % (mesh, mat)
    return e + " }"

def scene(rel, assets, materials, meshes, entities):
    text(rel, '{\n  "version": 1,\n  "assets": [\n%s\n  ],\n  "materials": [\n%s\n  ],\n  "meshes": [\n%s\n  ],\n  "entities": [\n%s\n  ]\n}\n' % (
        ",\n".join(assets), ",\n".join(materials), ",\n".join(meshes), ",\n".join(entities)))

scene("scenes/main.lscene",
    ['    { "kind": "builtin", "path": "cube", "bounds": [0, 0, 0, 1.7320508] }',
     '    { "kind": "file", "path": "assets/models/textures.glb", "bounds": [0, 0, 0, 2] }',
     '    { "kind": "material", "path": "assets/materials/bricks.lmat", "bounds": [0, 0, 0, 0] }'],
    ['    { "name": "Floor", "base_color": [0.55, 0.55, 0.53, 1], "roughness": 0.9, "metallic": 0 }',
     '    { "name": "red", "base_color": [0.8, 0.2, 0.15, 1], "roughness": 0.5, "metallic": 0 }',
     '    { "name": "blue", "base_color": [0.2, 0.35, 0.8, 1], "roughness": 0.4, "metallic": 0 }',
     '    { "name": "bricks", "base_color": [1, 1, 1, 1], "roughness": 1, "metallic": 1, "asset": 2 }'],
    ['    { "asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1.7320508] }'] +
    ['    { "asset": 1, "asset_mesh": %d, "bounds": [0, 0, 0, 1] }' % k for k in range(4)],
    [entity("Floor", -1, (0, -3.5, 0), 3, 0, 0),
     entity("Shapes", -1, (0, 0, 0), 1)] +
    [entity("Shape %d" % k, 1, (k * 1.3 - 2.6, 0, (k % 2) * 0.8 - 0.4), 0.6, 1 + k, 1 + k % 2) for k in range(4)] +
    [entity("Brick Crate", -1, (2.8, 0.0, -1.2), 0.5, 0, 3, (0, 0.2588, 0, 0.9659)),
     # The sun: a directional light aimed as the renderer's default sun.
     '    { "name": "Sun", "parent": -1, "visible": true, "position": [0, 6, 0], "rotation": [0.2369, 0, -0.2106, 0.9484], "scale": 1,\n'
     '      "light": { "kind": "directional", "color": [1, 0.97, 0.92], "intensity": 2.7, "shadows": true } }'])

scene("scenes/gallery.lscene",
    ['    { "kind": "builtin", "path": "sphere", "bounds": [0, 0, 0, 1] }',
     '    { "kind": "file", "path": "assets/models/cases.glb", "bounds": [0, 0, 0, 2] }',
     '    { "kind": "material", "path": "assets/materials/gold.lmat", "bounds": [0, 0, 0, 0] }',
     '    { "kind": "material", "path": "assets/materials/clay.lmat", "bounds": [0, 0, 0, 0] }'],
    ['    { "name": "gold", "base_color": [1, 0.77, 0.34, 1], "roughness": 0.3, "metallic": 1, "asset": 2 }',
     '    { "name": "clay", "base_color": [0.7, 0.32, 0.2, 1], "roughness": 0.75, "metallic": 0, "asset": 3 }'],
    ['    { "asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1] }',
     '    { "asset": 1, "asset_mesh": 0, "bounds": [0, 0, 0, 1] }'],
    [entity("Gold Orb", -1, (-1.5, 0.6, 0), 0.6, 0, 0),
     entity("Clay Orb", -1, (1.5, 0.6, 0), 0.6, 0, 1),
     entity("Case", -1, (0, 0.5, -1), 1, 1, 1)])

# Four puffs of smoke: soft lumps, white, the shape in alpha.
def puff_png(rel):
    r = random.Random(11)
    H = N // 2
    puffs = [[(r.uniform(-0.42, 0.42), r.uniform(-0.42, 0.42), r.uniform(0.2, 0.42), r.uniform(0.5, 1.0))
              for _ in range(14)] for _ in range(4)]
    raw = bytearray()
    for y in range(N):
        raw.append(0)
        for x in range(N):
            u = ((x % H) + 0.5) / H * 2 - 1
            v = ((y % H) + 0.5) / H * 2 - 1
            clear = 1.0
            shade = 0.0
            weight = 0.0
            for (cx, cy, size, dense) in puffs[(y // H) * 2 + x // H]:
                d = math.hypot(u - cx, v - cy) / size
                if d < 1:
                    a = dense * (1 - d * d) ** 2
                    clear *= 1 - 0.75 * a
                    shade += a * (0.86 - 0.14 * (v - cy) / size)
                    weight += a
            edge = max(0.0, 1 - max(0.0, math.hypot(u, v) - 0.72) / 0.24)
            a = (1 - clear) * min(1.0, edge)
            c = int(255 * min(1.0, shade / weight)) if weight > 0 else 255
            raw += bytes([c, c, c, int(255 * a)])
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 6, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    open(path(*rel.split("/")), "wb").write(data)

puff_png("assets/textures/puff.png")
for name in ("campfire.lfx", "fountain.lfx"):
    shutil.copyfile(os.path.join(repo, "samples", "particles", "effects", name), path("assets", "effects", name))
text("assets/effects/smoke.lfx", """{
  "version": 1,
  "layers": [
    {
      "name": "Smoke",
      "rate": 16, "shape": "disc", "radius": 0.12, "spread": 6,
      "speed": [0.9, 1.3], "life": [3, 4.5], "drag": 0.35, "wind": [0.35, 0.8, 0],
      "curl": 0.7, "curl_scale": 0.6,
      "size": [0.7, 1.0], "rotation": [0, 360], "spin": [-20, 20],
      "texture": "assets/textures/puff.png",
      "flipbook": { "frames": 4, "columns": 2, "fps": 0, "random": true },
      "over_life": [
        { "color": [0.9, 0.9, 0.92], "opacity": 0, "size": 0.35 },
        { "at": 0.12, "opacity": 0.6, "size": 0.7 },
        { "at": 1, "color": [1, 1, 1], "opacity": 0, "size": 2.8 }
      ]
    }
  ]
}
""")

def emitter(name, pos, asset, more=""):
    return entity(name, -1, pos, 1)[:-2] + ',\n      "particles": { "asset": %d%s } }' % (asset, more)

scene("scenes/effects.lscene",
    ['    { "kind": "builtin", "path": "cube", "bounds": [0, 0, 0, 1.7320508] }',
     '    { "kind": "effect", "path": "assets/effects/campfire.lfx", "bounds": [0, 0, 0, 0] }',
     '    { "kind": "effect", "path": "assets/effects/fountain.lfx", "bounds": [0, 0, 0, 0] }',
     '    { "kind": "effect", "path": "assets/effects/smoke.lfx", "bounds": [0, 0, 0, 0] }'],
    ['    { "name": "Floor", "base_color": [0.42, 0.42, 0.41, 1], "roughness": 0.9, "metallic": 0 }',
     '    { "name": "Stone", "base_color": [0.3, 0.29, 0.28, 1], "roughness": 0.8, "metallic": 0 }'],
    ['    { "asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1.7320508] }'],
    [entity("Floor", -1, (0, -8, 0), 8, 0, 0),
     entity("Chimney", -1, (3, 0.4, -0.5), 0.4, 0, 1),
     emitter("Fountain", (-3, 0, 0), 2),
     emitter("Campfire", (0, 0.05, 0.5), 1),
     emitter("Smoke", (3, 0.8, -0.5), 3, ', "size": 1.2'),
     '    { "name": "Fire Light", "parent": -1, "visible": true, "position": [0, 0.7, 0.5], "rotation": [0, 0, 0, 1], "scale": 1,\n'
     '      "light": { "kind": "point", "color": [1, 0.5, 0.18], "intensity": 6, "range": 7 } }',
     '    { "name": "Sun", "parent": -1, "visible": true, "position": [0, 6, 0], "rotation": [0.2369, 0, -0.2106, 0.9484], "scale": 1,\n'
     '      "light": { "kind": "directional", "color": [1, 0.97, 0.92], "intensity": 2, "shadows": true } }'])

text("Sample.lproject", """{
  "version": 1,
  "name": "Sample",
  "roots": ["assets", "scenes"],
  "cache": ".cache",
  "startup_scene": "scenes/main.lscene",
  "editor": {
    "sample_group": "Basics",
    "layout": ".cache/editor_layout.txt"
  }
}
""")
print("wrote", root)
