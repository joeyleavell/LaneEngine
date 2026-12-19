"""Fixtures for samples/assets and eng/assetdb's tests, one of each kind
besides models (samples/model/data has those):

  bricks.png, bricks_n.png, bricks_mr.png   a color map, its normal map, its
                                            metallic-roughness map (256 x 256)
  bricks.lmat                               a material using the three
  gold.lmat                                 a material of constants only
  chime.wav                                 a second of a decaying chord (22050 Hz, 16-bit mono)
  demo.lscene                               textures.glb's four meshes and a builtin cube, in a row

  python samples/assets/make_data.py [out_dir]
"""
import math, os, random, struct, sys, wave, zlib

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "data")
os.makedirs(out, exist_ok=True)
N = 256
random.seed(7)

def png(path, rows):  # rows: list of bytes, RGB
    raw = b"".join(b"\x00" + r for r in rows)
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(data)

# Bricks: 8 rows of 4, offset every other row, 4-texel mortar; a height for the normal map.
noise = [[random.random() for _ in range(N)] for _ in range(N)]
tint = [[0.8 + 0.4 * random.random() for _ in range(8)] for _ in range(8)]
def brick(x, y):
    row = y // 32
    xs = (x + (16 if row % 2 else 0)) % N
    col = xs // 64
    mortar = (y % 32) < 4 or (xs % 64) < 4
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
            height[y][x] = 0.0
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
        nx, ny, nz = -dx * 2.0, dy * 2.0, 1.0   # glTF: +Y up in the image
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        r += bytes([int((nx / l * 0.5 + 0.5) * 255), int((ny / l * 0.5 + 0.5) * 255), int((nz / l * 0.5 + 0.5) * 255)])
    normal.append(bytes(r))
png(os.path.join(out, "bricks.png"), color)
png(os.path.join(out, "bricks_n.png"), normal)
png(os.path.join(out, "bricks_mr.png"), mr)

open(os.path.join(out, "bricks.lmat"), "w", newline="\n").write("""{
  "version": 1,
  "base_color": { "factor": [1, 1, 1, 1], "texture": "samples/assets/data/bricks.png" },
  "normal": { "texture": "samples/assets/data/bricks_n.png", "scale": 1 },
  "metal_rough": { "roughness": 1, "metalness": 1, "texture": "samples/assets/data/bricks_mr.png" },
  "sampler": { "filter": "linear", "wrap_u": "repeat", "wrap_v": "repeat" },
  "emissive": { "factor": [0, 0, 0], "texture": "" },
  "alpha": { "mode": "opaque", "cutoff": 0.5 },
  "double_sided": false,
  "uv": { "scale": [2, 2], "offset": [0, 0] }
}
""")
open(os.path.join(out, "gold.lmat"), "w", newline="\n").write("""{
  "version": 1,
  "base_color": { "factor": [1.0, 0.77, 0.34, 1] },
  "metal_rough": { "roughness": 0.3, "metalness": 1 }
}
""")

rate = 22050
with wave.open(os.path.join(out, "chime.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    frames = bytearray()
    for i in range(rate):
        t = i / rate
        v = sum(math.sin(2 * math.pi * f * t) for f in (523.25, 659.25, 783.99)) / 3
        v *= math.exp(-3.0 * t) * min(1.0, t * 200)
        frames += struct.pack("<h", int(v * 30000))
    w.writeframes(bytes(frames))

ents = []
def ent(name, parent, pos, scale, mesh=None, mat=None):
    e = '    {\n      "name": "%s",\n      "parent": %d,\n      "visible": true,\n      "position": [%g, %g, %g],\n      "rotation": [0, 0, 0, 1],\n      "scale": %g' % (name, parent, pos[0], pos[1], pos[2], scale)
    if mesh is not None:
        e += ',\n      "mesh": %d,\n      "material": %d' % (mesh, mat)
    ents.append(e + "\n    }")
ent("Root", -1, (0, 0, 0), 1)
for k in range(4):
    ent("Shape %d" % k, 0, (k * 1.3 - 2.6, 0.0, (k % 2) * 0.8), 0.6, k, k % 2)
ent("Crate", 0, (2.6, 0.0, 0.4), 0.45, 4, 2)
open(os.path.join(out, "demo.lscene"), "w", newline="\n").write("""{
  "version": 1,
  "assets": [
    { "kind": "file", "path": "samples/model/data/textures.glb", "bounds": [0, 0, 0, 2] },
    { "kind": "builtin", "path": "cube", "bounds": [0, 0, 0, 0.866] }
  ],
  "materials": [
    { "name": "red", "base_color": [0.8, 0.2, 0.15, 1], "roughness": 0.5, "metallic": 0 },
    { "name": "blue", "base_color": [0.2, 0.35, 0.8, 1], "roughness": 0.4, "metallic": 0 },
    { "name": "floor", "base_color": [0.6, 0.6, 0.58, 1], "roughness": 0.9, "metallic": 0 }
  ],
  "meshes": [
    { "asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1] },
    { "asset": 0, "asset_mesh": 1, "bounds": [0, 0, 0, 1] },
    { "asset": 0, "asset_mesh": 2, "bounds": [0, 0, 0, 1] },
    { "asset": 0, "asset_mesh": 3, "bounds": [0, 0, 0, 1] },
    { "asset": 1, "asset_mesh": 0, "bounds": [0, 0, 0, 0.866] }
  ],
  "entities": [
%s
  ]
}
""" % ",\n".join(ents))
print("wrote", out)
