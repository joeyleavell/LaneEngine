"""Makes a coat map (eng/hair/README.md, Fur) for a skinned body, from rules by joint:

    python tools/coat_map.py BODY.glb RULES.json OUT.png [--size 1024] [--material NAME]

It needs numpy; Blender's own Python has it. The map is on the body's first UVs, linear RGBA:

    R  length, 0..1 of the coat's
    G  density, 0..1
    B  which way the hair lies along the picture: 0 left, 1 right
    A  the same: 0 up, 1 down (both one half: nothing said)

RULES.json, all in the body's space as modeled, meters:

    { "joints": [ { "name": "Ear", "length": 0.15, "way": [0, 1, 0] },
                  { "name": "Tail", "length": 1, "from": [0, 0.27, -0.16] },
                  { "name": "", "length": 0.8, "density": 1 } ],
      "balls":  [ { "at": [0.023, 0.298, 0.313], "radius": 0.009, "length": 0, "soft": 0.004 } ],
      "smooth": 6, "least": 300 }

The first of "joints" whose name is part of the joint's own holds for it, and a vertex has the mix
that its weights say. "way" is a direction; "from" a point the hair lies away from. A ball sets what
is inside it, and "soft" meters more fade to it; one with "mirror": true does so at -x too. "smooth"
is how often a vertex is averaged with its neighbors. Pieces of the mesh that hang together by fewer
than "least" triangles, such as whiskers, claws and eyes, stay bald.
"""

import json
import struct
import sys
import zlib

import numpy as np


def read(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n])
    data = b[28 + n :]

    def accessor(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        kind = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        size = np.dtype(kind).itemsize
        step = v.get("byteStride", size * width)
        raw = np.frombuffer(data, "u1", step * (a["count"] - 1) + size * width, at)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], size * width), (step, 1))
        out = np.frombuffer(rows.tobytes(), kind).reshape(-1, width)
        if a.get("normalized"):
            out = out / float(np.iinfo(np.dtype(kind)).max)
        return out

    return j, accessor


def body_of(j, accessor, material):
    parts = []
    for m in j["meshes"]:
        for p in m["primitives"]:
            has = p["attributes"]
            if "JOINTS_0" not in has or "TEXCOORD_0" not in has:
                continue
            look = j["materials"][p["material"]] if "material" in p else {}
            if material and look.get("name") != material:
                continue
            if not material and look.get("alphaMode", "OPAQUE") != "OPAQUE":
                continue
            parts.append(p)
    if not parts:
        sys.exit("no skinned mesh with UVs there")
    p = max(parts, key=lambda q: j["accessors"][q["indices"]]["count"])
    a = p["attributes"]
    return (
        accessor(a["POSITION"]).astype(float),
        accessor(a["TEXCOORD_0"]).astype(float),
        accessor(a["JOINTS_0"]).astype(int),
        accessor(a["WEIGHTS_0"]).astype(float),
        accessor(p["indices"]).reshape(-1, 3).astype(int),
    )


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def values_of(rules, names, at, joints, weights):
    n = len(at)
    length, density, way = np.zeros(n), np.zeros(n), np.zeros((n, 3))
    total = np.zeros(n)
    for k, name in enumerate(names):
        rule = next((r for r in rules["joints"] if r["name"] in name), None)
        if rule is None:
            continue
        w = (weights * (joints == k)).sum(1)
        length += w * rule.get("length", 1.0)
        density += w * rule.get("density", 1.0)
        total += w
        if "way" in rule:
            way += w[:, None] * unit(np.array(rule["way"], float))
        if "from" in rule:
            way += w[:, None] * unit(at - np.array(rule["from"], float))
    total = np.maximum(total, 1e-6)
    return length / total, density / total, way


def smoothed(times, at, tri, values):
    """Averages over the neighbors; vertices at one place (along UV seams) count as one."""
    _, one = np.unique(np.round(at, 6), axis=0, return_inverse=True)
    one = one.reshape(-1)
    count = one.max() + 1
    t = one[tri]
    a = np.concatenate([t[:, 0], t[:, 1], t[:, 2], t[:, 1], t[:, 2], t[:, 0]])
    b = np.concatenate([t[:, 1], t[:, 2], t[:, 0], t[:, 0], t[:, 1], t[:, 2]])
    out = []
    for v in values:
        flat = v.reshape(len(v), -1)
        s = np.zeros((count, flat.shape[1]))
        s[one] = flat
        for _ in range(times):
            total, near = np.zeros_like(s), np.zeros(count)
            np.add.at(total, a, s[b])
            np.add.at(near, a, 1.0)
            s = 0.5 * s + 0.5 * total / np.maximum(near, 1.0)[:, None]
        out.append(s[one].reshape(v.shape))
    return out


def small_pieces(at, tri, least):
    """Which vertices are in pieces of fewer triangles than that."""
    _, one = np.unique(np.round(at, 6), axis=0, return_inverse=True)
    one = one.reshape(-1)
    t = one[tri]
    name = np.arange(one.max() + 1)
    while True:
        low = name[t].min(1)
        new = name.copy()
        for k in range(3):
            np.minimum.at(new, t[:, k], low)
        if (new == name).all():
            break
        name = new
    count = np.bincount(name[t[:, 0]], minlength=len(name))
    return count[name[one]] < least


def paint(size, at, uv, tri, length, density, way):
    out = np.full((size, size, 4), 0.5)
    done = np.zeros((size, size), bool)
    for t in tri:
        q = uv[t] * size - 0.5
        lo = np.maximum(np.floor(q.min(0)).astype(int), 0)
        hi = np.minimum(np.ceil(q.max(0)).astype(int) + 1, size)
        if (hi <= lo).any():
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        e, g = q[1] - q[0], q[2] - q[0]
        d = e[0] * g[1] - e[1] * g[0]
        if abs(d) < 1e-2:
            # (too small for a texel's middle: whiskers may have a line, or a point)
            for spot in np.clip(np.round(q).astype(int), 0, size - 1):
                if not done[spot[1], spot[0]]:
                    out[spot[1], spot[0], 0] = length[t].mean()
                    out[spot[1], spot[0], 1] = density[t].mean()
                    done[spot[1], spot[0]] = True
            continue
        px, py = x - q[0][0], y - q[0][1]
        b = (px * g[1] - py * g[0]) / d
        c = (py * e[0] - px * e[1]) / d
        a = 1 - b - c
        slack = -0.75 / max(abs(d) ** 0.5, 1.0)   # (a little past its edges)
        inside = (a >= slack) & (b >= slack) & (c >= slack)
        if not inside.any():
            continue
        w = np.clip(np.stack([a, b, c], -1)[inside], 0, 1)
        w /= w.sum(1, keepdims=True)
        lie = w @ way[t]
        # that direction, as so much of each edge, along the same edges in the picture
        p, r = at[t[1]] - at[t[0]], at[t[2]] - at[t[0]]
        pp, pr, rr = p @ p, p @ r, r @ r
        det = max(pp * rr - pr * pr, 1e-20)
        lp, lr = lie @ p, lie @ r
        flat = np.outer((lp * rr - lr * pr) / det, e) + np.outer((lr * pp - lp * pr) / det, g)
        firm = np.minimum(np.linalg.norm(lie, axis=1) * 3, 1)[:, None]
        rows, cols = y[inside], x[inside]
        out[rows, cols, 0] = w @ length[t]
        out[rows, cols, 1] = w @ density[t]
        out[rows, cols, 2:] = 0.5 + 0.5 * unit(flat) * firm
        done[rows, cols] = True
    # The empty parts take on what is beside them, so that smaller mips do not mix with nothing.
    while not done.all():
        total, near = np.zeros_like(out), np.zeros((size, size))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            there = np.roll(done, (dy, dx), (0, 1))
            total += np.roll(out, (dy, dx), (0, 1)) * there[..., None]
            near += there
        new = ~done & (near > 0)
        if not new.any():
            break
        out[new] = total[new] / near[new][:, None]
        done |= new
    return out


def write_png(path, picture):
    h, w = picture.shape[:2]
    rows = np.clip(np.round(picture * 255), 0, 255).astype("u1")
    raw = b"".join(b"\0" + rows[y].tobytes() for y in range(h))

    def chunk(kind, body):
        crc = zlib.crc32(kind + body)
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", crc)

    head = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head))
        f.write(chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    args = sys.argv[1:]
    size, material = 1024, None
    if "--size" in args:
        size = int(args[args.index("--size") + 1])
    if "--material" in args:
        material = args[args.index("--material") + 1]
    if len(args) < 3:
        sys.exit(__doc__)
    rules = json.load(open(args[1], encoding="utf-8"))
    j, accessor = read(args[0])
    at, uv, joints, weights, tri = body_of(j, accessor, material)
    names = [j["nodes"][k].get("name", "") for k in j["skins"][0]["joints"]]
    length, density, way = values_of(rules, names, at, joints, weights)
    length, density, way = smoothed(rules.get("smooth", 4), at, tri, (length, density, way))
    for ball in rules.get("balls", []):
        middles = [np.array(ball["at"], float)]
        if ball.get("mirror"):
            middles.append(middles[0] * (-1, 1, 1))
        for middle in middles:
            far = np.linalg.norm(at - middle, axis=1) - ball["radius"]
            inside = np.clip(1 - far / max(ball.get("soft", 0.0), 1e-6), 0, 1)
            length += (ball.get("length", 0.0) - length) * inside
            density += (ball.get("density", 1.0) - density) * inside
    bald = small_pieces(at, tri, rules.get("least", 300))
    length[bald], density[bald] = 0, 0
    write_png(args[2], paint(size, at, uv, tri, length, density, way))
    print(f"{args[2]}: {size}x{size}, {len(tri)} triangles, length {length.min():.2f}..{length.max():.2f}")


if __name__ == "__main__":
    main()
