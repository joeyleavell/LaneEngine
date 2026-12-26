"""Grows eyebrows and eyelashes on the human head (data/human.glb, see make_skin_head.py):

    blender -b --factory-startup --disable-autoexec -P samples/hair/make_brows.py

It writes data/human_brows.hair.glb and human_lashes.hair.glb, styles like any other.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make

EYE, BALL = Vector((0.03214, -0.075, -0.024)), 0.012   # where the scenes put it, and its radius
MM = 0.001
# of the left brow, from the nose out: x, the middle's height, half its width (mm)
BROW = ((13, -3.5, 3.6), (19, -1.0, 4.0), (27, 1.6, 3.7), (36, 3.2, 3.0), (44, 1.6, 2.1), (51, -2.6, 1.1), (54, -5.0, 0.5))


def along(table, x):
    for a, b in zip(table, table[1:]):
        if x <= b[0]:
            t = max((x - a[0]) / (b[0] - a[0]), 0)
            return [p + (q - p) * t for p, q in zip(a[1:], b[1:])]
    return table[-1][1:]


def seen(tree, x, z):
    """Where the skin is, seen from the front: (place, the way out of it)."""
    p, n, _, _ = tree.ray_cast(Vector((x, -0.3, z)), Vector((0, 1, 0)))
    return p, n


def strip(points, faces, rows):
    """A patch of scalp from rows of places, looking to the front."""
    first, wide = len(points), len(rows[0])
    for r in rows:
        points += r
    for i in range(len(rows) - 1):
        for k in range(wide - 1):
            a = first + i * wide + k
            f = [a, a + 1, a + 1 + wide, a + wide]
            p = [points[j] for j in f]
            if (p[1] - p[0]).cross(p[3] - p[0]).y > 0:
                f.reverse()
            faces.append(f)


def scalp(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    return o


def brows(tree):
    rng = random.Random(7)
    points, faces, guides = [], [], []
    for side in (1, -1):
        rows = []
        for i in range(43):
            x = 12.5 + i
            middle, half = along(BROW, x)
            rows.append([seen(tree, side * x * MM, (middle + half * t) * MM)[0] for t in (-1, -0.5, 0, 0.5, 1)])
        strip(points, faces, rows)
        for i in range(29):
            for t in (-0.95, -0.6, -0.2, 0.2, 0.6, 0.95):
                x = 12.5 + 1.42 * (i + rng.uniform(-0.3, 0.3))
                middle, half = along(BROW, x)
                p, n = seen(tree, side * x * MM, (middle + half * t) * MM)
                # by the nose they stand up; further out they lie along it, from both edges inward
                out = make.ease(12, 24, x)
                lean = math.radians(78 - 62 * out - 30 * t * out - 12 * make.ease(38, 54, x) + rng.uniform(-9, 9))
                way = Vector((side * math.cos(lean), 0, math.sin(lean)))
                long = (6.0 + 3.2 * make.ease(12, 24, x) - 3.0 * make.ease(38, 54, x) + rng.uniform(-0.8, 0.8)) * MM
                q, g = p.copy(), [p.copy()]
                for k in range(1, 9):
                    s = k / 8
                    # (it bends down toward the ear as it goes)
                    w = way - Vector((0, 0, 0.45 * s * out))
                    at, m, _, _ = tree.find_nearest(q)
                    w = (w - m * w.dot(m)).normalized()
                    q = q + w * (long / 8)
                    at, m, _, _ = tree.find_nearest(q)
                    q = at + m * (0.15 + 1.15 * math.sin(s * 2.0)) * MM
                    g.append(q.copy())
                guides.append(g)
    return points, faces, guides


def lids(tree, x):
    """The heights of the lower and the upper lid's edge at x; None beside the eye."""
    lo = hi = None
    for k in range(-300, 301):
        z = EYE.z + k * 0.03 * MM
        d = BALL * BALL - (x - EYE.x) ** 2 - (z - EYE.z) ** 2
        p, _ = seen(tree, x, z)
        if d > 0 and (p is None or EYE.y - math.sqrt(d) < p.y):
            lo, hi = (z if lo is None else lo), z
    return None if lo is None else (lo, hi)


def smoothed(v):
    for _ in range(4):
        v = [v[0]] + [(a + 2 * b + c) / 4 for a, b, c in zip(v, v[1:], v[2:])] + [v[-1]]
    return v


def lash(start, way, long, bend, side):
    """The line of one hair: from `start` along the angles `bend` (radians up, at its root and tip)."""
    n = 9
    q, line = start.copy(), []
    for j in range(n + 1):
        t = j / n
        a = bend[0] + (bend[1] - bend[0]) * t ** 0.8
        fan = way[0] + (way[1] - way[0]) * t
        w = Vector((math.sin(fan) * math.cos(a), -math.cos(fan) * math.cos(a), math.sin(a)))
        line.append(Vector((q.x * side, q.y, q.z)))
        q = q + w * (long / n)
    return line


def lashes(tree):
    rng = random.Random(9)
    guides = []
    xs = [EYE.x + i * 0.25 * MM for i in range(-46, 55)]
    found = [(x, lids(tree, x)) for x in xs]
    found = [(x, e) for x, e in found if e]
    xs = [x for x, _ in found]
    for upper, count in ((True, 104), (False, 54)):
        up = 1 if upper else -1
        edge = smoothed([e[1] if upper else e[0] for _, e in found])
        skin = [[seen(tree, x, z + up * d * MM)[0].y for x, z in zip(xs, edge)] for d in (0.1, 0.45, 0.8)]
        skin = [smoothed(s) for s in skin]
        for side in (1, -1):
            i = 0
            while i < count:
                # a few that lean together, as wet lashes do
                together = rng.choice((1, 2, 3, 3, 4)) if upper else rng.choice((1, 1, 2, 3))
                turned, lift = rng.uniform(-0.10, 0.10), rng.uniform(-0.12, 0.12)
                for k in range(min(together, count - i)):
                    s = 0.05 + 0.945 * (i + rng.uniform(-0.25, 0.25)) / (count - 1)   # 0 by the nose
                    i += 1
                    s = min(max(s, 0.03), 0.995)
                    at = s * (len(xs) - 1)
                    a, m = min(int(at), len(xs) - 2), 0
                    m = at - a
                    row = rng.randrange(3 if upper else 2)
                    z = edge[a] + (edge[a + 1] - edge[a]) * m + up * (0.1, 0.45, 0.8)[row] * MM
                    y = skin[row][a] + (skin[row][a + 1] - skin[row][a]) * m + 0.15 * MM
                    fan = -0.45 + 1.2 * s + turned
                    lean = (k - (together - 1) / 2) * -0.075   # their tips meet
                    if upper:
                        long = (5.0 + 3.9 * make.ease(0.0, 0.72, s) - 1.0 * make.ease(0.88, 1.0, s)) * rng.uniform(0.80, 1.08)
                        bend = (-0.10, 1.05 + lift)
                    else:
                        long = (3.0 + 2.6 * make.ease(0.1, 0.8, s)) * rng.uniform(0.72, 1.1)
                        bend = (-0.05, -0.62 + lift)
                    rng.random()   # (keeps the lashes that were picked)
                    start = Vector((xs[a] + (xs[a + 1] - xs[a]) * m, y, z))
                    guides.append(lash(start, (fan, fan + lean), long * MM, bend, side))
    return guides


def rooted(guides):
    """What a style of just these hairs is made of: a speck of scalp at each root, and its line three
    times, as a strand goes between the three guides nearest to it."""
    points, faces = [], []
    for g in guides:
        u, v = Vector((0.01 * MM, 0, 0)), Vector((0, 0, 0.01 * MM))
        faces.append([len(points), len(points) + 1, len(points) + 2])
        points += [g[0] - u - v, g[0] + u - v, g[0] + v]
    return [scalp("Scalp", points, faces), make.lines("Guides", [g for g in guides for _ in range(3)])]


def main():
    make.clear()
    bpy.ops.import_scene.gltf(filepath=os.path.join(make.HERE, "data", "human.glb"))
    head = next(o for o in bpy.context.selected_objects if o.type == "MESH")
    tree = make.tree_of(head)
    points, faces, guides = brows(tree)
    make.save("human_brows.hair", [scalp("Scalp", points, faces), make.lines("Guides", guides)])
    print("MADE brows", len(guides), "guides")
    guides = lashes(tree)
    make.save("human_lashes.hair", rooted(guides))
    print("MADE lashes", len(guides))


def save_mesh(name, points, faces):
    """A model in the head's space, data/`name`.glb."""
    o = scalp(name, points, faces)
    o.data.shade_smooth()
    uv = o.data.uv_layers.new()
    for l in o.data.loops:
        p = o.data.vertices[l.vertex_index].co
        uv.data[l.index].uv = (p.x * 20 + 0.5, p.z * 20 + 0.5)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(make.HERE, "data", name + ".glb"), export_format="GLB", use_selection=True,
        export_materials="NONE", export_animations=False, export_yup=True)
    print("MADE", name, len(o.data.polygons), "faces")


if __name__ == "__main__":
    main()
