"""Finds z-fighting before anyone sees it: faces of different materials that lie in one plane,
face the same way and overlap. No depth buffer can order those.

    python tools/coplanar.py          # every mesh, then the whole scene as the editor shows it

Lists what it finds and exits 1 when there is any. Run it after changing a recipe or tools/layout.py.
"""
import glob, json, math, os, struct, sys
from collections import defaultdict

SAMPLE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
GAP = 0.0004     # planes nearer than this (m) count as one
LEAST = 0.0005   # smaller overlaps (m2) are left out
# where nobody can be: behind the house's back wall, under its floor and above the ceilings
UNSEEN = lambda c: c[2] > 29.0 or c[1] < -1.9 or c[1] > 13.6 or abs(c[0]) > 16.7 or c[2] < -12.6
meshes = {}


def mesh(path):
    """[(a, b, c, material name)] of a .glb."""
    if path in meshes:
        return meshes[path]
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j, data, out = json.loads(b[20:20 + n]), b[28 + n:], []

    def read(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        f = "<" + {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[a["componentType"]] * {"SCALAR": 1, "VEC3": 3}[a["type"]]
        at, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride") or struct.calcsize(f)
        return [struct.unpack_from(f, data, at + k * step) for k in range(a["count"])]

    for m in j["meshes"]:
        for p in m["primitives"]:
            at, ix = read(p["attributes"]["POSITION"]), [x[0] for x in read(p["indices"])]
            name = j["materials"][p["material"]].get("name", str(p["material"])) if "material" in p else ""
            out += [(at[ix[k]], at[ix[k + 1]], at[ix[k + 2]], name) for k in range(0, len(ix), 3)]
    meshes[path] = out
    return out


def overlap(a, b):
    """The area two triangles share, in their plane."""
    if sum(b[i][0] * b[i - 2][1] - b[i - 2][0] * b[i][1] for i in range(3)) < 0:
        b = b[::-1]
    out = list(a)
    for i in range(3):
        p, q = b[i], b[(i + 1) % 3]
        side = lambda v: (q[0] - p[0]) * (v[1] - p[1]) - (q[1] - p[1]) * (v[0] - p[0])
        inp, out = out, []
        for k in range(len(inp)):
            u, v = inp[k], inp[(k + 1) % len(inp)]
            du, dv = side(u), side(v)
            if du >= 0:
                out.append(u)
            if (du >= 0) != (dv >= 0):
                t = du / (du - dv)
                out.append((u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1])))
        if len(out) < 3:
            return 0.0
    return abs(sum(out[i][0] * out[i - 1][1] - out[i - 1][0] * out[i][1] for i in range(len(out)))) / 2


def scan(tris, unseen=lambda c: False):
    """{(owner and material, owner and material): m2} for [(a, b, c, (owner, material))]."""
    planes = defaultdict(list)
    for a, b, c, who in tris:
        if unseen([(a[i] + b[i] + c[i]) / 3 for i in range(3)]):
            continue
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        l = math.sqrt(sum(x * x for x in n))
        if l < 1e-7:
            continue
        n = [x / l for x in n]
        ax = max(range(3), key=lambda q: abs(n[q]))
        p = [tuple(q[i] for i in range(3) if i != ax) for q in (a, b, c)]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        if n[1] < -0.99 and max(a[1], b[1], c[1]) < 0.01:
            continue   # what stands on the floor, from below
        planes[tuple(round(x, 2) + 0.0 for x in n)].append(
            (sum(n[i] * a[i] for i in range(3)), p, min(xs), max(xs), min(ys), max(ys), who, abs(n[ax])))
    found = defaultdict(float)
    for rows in planes.values():
        rows.sort(key=lambda r: r[0])
        for i, r in enumerate(rows):
            for k in range(i + 1, len(rows)):
                s = rows[k]
                if s[0] - r[0] > GAP:
                    break
                if s[6][1] != r[6][1] and s[2] < r[3] and s[3] > r[2] and s[4] < r[5] and s[5] > r[4]:
                    found[tuple(sorted((r[6], s[6])))] += overlap(r[1], s[1]) / r[7]
    return {k: v for k, v in found.items() if v > LEAST}


def turn(q, v):
    x, y, z, w = q
    t = [2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])]
    return [v[0] + w * t[0] + y * t[2] - z * t[1], v[1] + w * t[1] + z * t[0] - x * t[2], v[2] + w * t[2] + x * t[1] - y * t[0]]


def scene_triangles():
    d = json.load(open(os.path.join(SAMPLE, "scenes", "theatre.lscene")))
    all_, done, out = d["entities"], {}, []

    def place(i):   # what takes a point of entity i to the world, innermost first
        if i not in done:
            e = all_[i]
            up = e.get("parent", -1)
            done[i] = [(e["position"], e["rotation"], e["scale"])] + (place(up) if up is not None and up >= 0 else [])
        return done[i]

    seen = set()
    for i, e in enumerate(all_):
        a = d["assets"][d["meshes"][e["mesh"]]["asset"]] if "mesh" in e else None
        up = e.get("parent", -1)
        owner = up if e["name"].startswith("inst_") else i
        if not a or a["kind"] != "file" or all_[owner]["name"].startswith("Style") or owner in seen:
            continue
        seen.add(owner)   # (one part per material: the .glb has them all)

        def world(v):
            for at, q, s in place(owner):
                v = [at[k] + s * x for k, x in enumerate(turn(q, v))]
            return v
        for p, q, r, m in mesh(os.path.join(SAMPLE, a["path"])):
            out.append((world(p), world(q), world(r), (all_[owner]["name"], m)))
    return out


if __name__ == "__main__":
    bad = 0
    for f in sorted(glob.glob(os.path.join(SAMPLE, "assets", "meshes", "*.glb"))):
        name = os.path.basename(f)[:-4]
        hidden = UNSEEN if name in ("house", "shell", "arch", "stage") else lambda c: False
        for (a, b), v in scan([(p, q, r, ("", m)) for p, q, r, m in mesh(f)], hidden).items():
            bad += 1
            print(f"{name}: {a[1]} and {b[1]} share {v:.4f} m2")
    tris = scene_triangles()
    for (a, b), v in sorted(scan(tris, UNSEEN).items(), key=lambda x: -x[1]):
        if a[0] != b[0]:
            bad += 1
            print(f"scene: {a[0]} ({a[1]}) and {b[0]} ({b[1]}) share {v:.4f} m2")
    print(f"{len(meshes)} meshes, {len(tris)} triangles in the scene: {bad or 'no'} coplanar overlaps")
    sys.exit(1 if bad else 0)
