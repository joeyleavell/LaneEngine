# Makes data/pole.glb and data/wall.glb for the scene. (tools/assetc/make_character.py makes cloaked.glb.)
import json, math, os, struct

HERE = os.path.dirname(os.path.abspath(__file__))


def write(name, positions, normals, indices):
    p = b"".join(struct.pack("<3f", *v) for v in positions)
    n = b"".join(struct.pack("<3f", *v) for v in normals)
    i = b"".join(struct.pack("<H", k) for k in indices)
    low = [min(v[a] for v in positions) for a in range(3)]
    high = [max(v[a] for v in positions) for a in range(3)]
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2}]}],
        "buffers": [{"byteLength": len(p) + len(n) + len(i)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(p)},
            {"buffer": 0, "byteOffset": len(p), "byteLength": len(n)},
            {"buffer": 0, "byteOffset": len(p) + len(n), "byteLength": len(i)},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3", "min": low, "max": high},
            {"bufferView": 1, "componentType": 5126, "count": len(normals), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5123, "count": len(indices), "type": "SCALAR"},
        ],
    }
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    data = p + n + i
    data += b"\0" * (-len(data) % 4)
    with open(os.path.join(HERE, "data", name + ".glb"), "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(data)))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text)
        f.write(struct.pack("<I4s", len(data), b"BIN\0") + data)


def pole(radius, height, sides=16):
    at, to, tris = [], [], []
    for k in range(sides + 1):
        a = 2.0 * math.pi * k / sides
        d = (math.cos(a), 0.0, math.sin(a))
        for y in (0.0, height):
            at.append((d[0] * radius, y, d[2] * radius))
            to.append(d)
    for k in range(sides):
        a = 2 * k
        tris += [a, a + 1, a + 2, a + 2, a + 1, a + 3]
    top = len(at)
    for k in range(sides):
        a = 2.0 * math.pi * k / sides
        at.append((math.cos(a) * radius, height, math.sin(a) * radius))
        to.append((0.0, 1.0, 0.0))
    for k in range(1, sides - 1):
        tris += [top, top + k + 1, top + k]
    write("pole", at, to, tris)


def box(name, low, high):
    at, to, tris = [], [], []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, 1):
            n = [0.0, 0.0, 0.0]
            n[axis] = 1.0 if side else -1.0
            first = len(at)
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0.0, 0.0, 0.0]
                p[axis] = (low, high)[side][axis]
                p[u] = (low, high)[a][u]
                p[v] = (low, high)[b][v]
                at.append(tuple(p))
                to.append(tuple(n))
            turn = (0, 1, 2, 0, 2, 3) if side else (0, 2, 1, 0, 3, 2)
            tris += [first + k for k in turn]
    write(name, at, to, tris)


pole(0.035, 4.0)
box("wall", (-9.0, 0.0, -0.3), (9.0, 5.0, 0.0))
