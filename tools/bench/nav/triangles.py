"""The world-space triangles of a .glb, as the bench reads them: 9 f32 each.

    python triangles.py Sponza.glb lane-out/sponza.tris
"""
import array
import json
import struct
import sys

data = open(sys.argv[1], "rb").read()
length = struct.unpack_from("<I", data, 12)[0]
doc = json.loads(data[20:20 + length])
blob = memoryview(data)[28 + length:]


def accessor(i):
    a = doc["accessors"][i]
    v = doc["bufferViews"][a["bufferView"]]
    code, size = {5126: ("f", 4), 5125: ("I", 4), 5123: ("H", 2), 5121: ("B", 1)}[a["componentType"]]
    wide = {"SCALAR": 1, "VEC3": 3}[a["type"]]
    at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    step = v.get("byteStride", size * wide)
    row = struct.Struct("<%d%s" % (wide, code))
    return [row.unpack_from(blob, at + k * step) for k in range(a["count"])]


def times(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def matrix(n):
    if "matrix" in n:
        m = n["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    s = n.get("scale", [1, 1, 1])
    t = n.get("translation", [0, 0, 0])
    turn = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[turn[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0, 0, 0, 1]]


out = array.array("f")


def visit(i, above):
    n = doc["nodes"][i]
    m = times(above, matrix(n))
    if "mesh" in n:
        for p in doc["meshes"][n["mesh"]]["primitives"]:
            at = [
                [m[r][0] * v[0] + m[r][1] * v[1] + m[r][2] * v[2] + m[r][3] for r in range(3)]
                for v in accessor(p["attributes"]["POSITION"])]
            order = [k[0] for k in accessor(p["indices"])] if "indices" in p else range(len(at))
            for k in order:
                out.extend(at[k])
    for c in n.get("children", []):
        visit(c, m)


for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
    visit(root, [[float(r == c) for c in range(4)] for r in range(4)])
out.tofile(open(sys.argv[2], "wb"))
print(len(out) // 9, "triangles", [(min(out[k::3]), max(out[k::3])) for k in range(3)])
