# Makes data/pole.glb, data/wall.glb and data/mast.glb for the scene. (tools/assetc/make_character.py makes cloaked.glb.)
import json, math, os, struct

HERE = os.path.dirname(os.path.abspath(__file__))


def write(name, *parts):
    """Parts: (name, positions, normals, indices), each a mesh of its own."""
    data = b""
    views, accessors, meshes, nodes = [], [], [], []

    def put(raw, target, **more):
        nonlocal data
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw), "target": target})
        accessors.append({"bufferView": len(views) - 1, **more})
        data += raw + b"\0" * (-len(raw) % 4)
        return len(accessors) - 1

    for part, positions, normals, indices in parts:
        low = [min(v[a] for v in positions) for a in range(3)]
        high = [max(v[a] for v in positions) for a in range(3)]
        n = len(positions)
        p = put(b"".join(struct.pack("<3f", *v) for v in positions), 34962, componentType=5126, count=n, type="VEC3", min=low, max=high)
        q = put(b"".join(struct.pack("<3f", *v) for v in normals), 34962, componentType=5126, count=n, type="VEC3")
        i = put(b"".join(struct.pack("<H", k) for k in indices), 34963, componentType=5123, count=len(indices), type="SCALAR")
        meshes.append({"name": part, "primitives": [{"attributes": {"POSITION": p, "NORMAL": q}, "indices": i}]})
        nodes.append({"name": part, "mesh": len(meshes) - 1})
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "buffers": [{"byteLength": len(data)}],
        "bufferViews": views,
        "accessors": accessors,
    }
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(os.path.join(HERE, "data", name + ".glb"), "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(data)))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text)
        f.write(struct.pack("<I4s", len(data), b"BIN\0") + data)


def post(radius, height, sides=16):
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
    return at, to, tris


def box(low, high):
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
    return at, to, tris


def unit(v):
    l = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / l for a in v)


def cloth(place, across, down):
    """A sheet over 0..1, 0..1 with its own back at the same places, as most tools export one."""
    grid = [[place(i / across, k / down) for k in range(down + 1)] for i in range(across + 1)]

    def normal(i, k):
        a, b = grid[min(i + 1, across)][k], grid[max(i - 1, 0)][k]
        c, d = grid[i][min(k + 1, down)], grid[i][max(k - 1, 0)]
        u, v = [x - y for x, y in zip(a, b)], [x - y for x, y in zip(c, d)]
        return unit((v[1] * u[2] - v[2] * u[1], v[2] * u[0] - v[0] * u[2], v[0] * u[1] - v[1] * u[0]))

    at, to, tris = [], [], []
    for side in (1, -1):
        first = len(at)
        for i in range(across + 1):
            for k in range(down + 1):
                at.append(grid[i][k])
                to.append(tuple(side * a for a in normal(i, k)))
        for i in range(across):
            for k in range(down):
                a = first + i * (down + 1) + k
                b, c, d = a + down + 1, a + 1, a + down + 2
                q = (a, c, b, b, c, d) if (i + k) % 2 else (a, c, d, a, d, b)
                tris += q if side == 1 else [q[j] for j in (0, 2, 1, 3, 5, 4)]
    return at, to, tris


def moved(part, by, turned=False):
    """`turned`: lying down along z."""
    at, to, tris = part
    if turned:
        at, to = [(x, z, y) for x, y, z in at], [(x, z, y) for x, y, z in to]
        tris = [tris[k + j] for k in range(0, len(tris), 3) for j in (0, 2, 1)]
    return [tuple(a + b for a, b in zip(p, by)) for p in at], to, tris


def together(*parts):
    at, to, tris = [], [], []
    for p, n, i in parts:
        tris += [k + len(at) for k in i]
        at += p
        to += n
    return at, to, tris


def sail(y, half, drop):
    """Under a yard at height y, across z, its belly toward +x; `half` its width."""

    def place(u, v):
        a = u * 2.0 - 1.0
        belly = 0.2 * drop * math.sin(math.pi * min(v * 0.86 + 0.1, 1.0)) * (1.0 - 0.55 * a * a)
        return (0.14 + belly, y - drop * v, a * half * (0.94 + 0.1 * v))

    return cloth(place, 14, 12)


def signal(k):
    """The k-th flag of a line from the mast's foot to its top."""
    z, y = 3.4 - 0.36 * k, 1.9 + 0.42 * k
    return cloth(lambda u, v: (0.0, y - 0.32 * v, z + 0.28 * u), 6, 6)


def line():
    a, b = (0.0, 1.45, 3.9), (0.0, 6.4, -0.05)
    way = [q - p for p, q in zip(a, b)]
    at, to = [], []
    for p in (a, b):
        for d in ((1, 0, 0), (0, 0.62, 0.78), (-1, 0, 0), (0, -0.62, -0.78)):
            at.append(tuple(q + 0.008 * e for q, e in zip(p, d)))
            to.append(tuple(float(e) for e in d))
    tris = []
    for k in range(4):
        n = (k + 1) % 4
        tris += [k, k + 4, n, n, k + 4, n + 4]
    return at, to, tris


write("pole", ("pole", *post(0.035, 4.0)))
write("wall", ("wall", *box((-9.0, 0.0, -0.3), (9.0, 5.0, 0.0))))
# A ship's mast: its sails are one mesh, and so are its flags of one color.
write(
    "mast",
    (
        "timber",
        *together(
            post(0.09, 7.4),
            moved(post(0.05, 4.4), (0.13, 6.0, -2.2), True),
            moved(post(0.045, 3.0), (0.13, 7.0, -1.5), True),
            line(),
        ),
    ),
    ("sails", *together(sail(5.95, 2.1, 3.0), sail(6.95, 1.4, 0.85))),
    ("pennant", *cloth(lambda u, v: (-1.8 * u - 0.03, 7.35 - (0.25 * u + 0.5 * v * (1.0 - 0.75 * u)) + 0.1, 0.0), 16, 6)),
    ("signals_1", *together(*(signal(k) for k in range(0, 9, 2)))),
    ("signals_2", *together(*(signal(k) for k in range(1, 9, 2)))),
)
