"""Makes the sample's plain head and its three hairstyles, in Blender 4 or 5:

    blender -b --factory-startup -P samples/hair/make.py

It writes data/head.glb and data/bust.glb, and for each style data/NAME.hair.glb: a mesh that is the
scalp and loose edges that are the guides, which is all that eng.hair reads. A style made by hand is
exported the same way (eng/hair/README.md).

Blender's space here: z up, the face toward -y, the middle of the skull at the origin, meters.
"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 0.006


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ball(at, size):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, location=at)
    o = bpy.context.object
    o.scale = size
    return o


def tube(a, b, ra, rb):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cone_add(
        vertices=48, radius1=ra, radius2=rb, depth=(b - a).length, location=(a + b) / 2
    )
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(b - a)
    return o


def merged(parts, name, voxel, smooth):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    m = o.modifiers.new("remesh", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = voxel
    s = o.modifiers.new("smooth", "SMOOTH")
    s.iterations = smooth
    s.factor = 0.5
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    o.name = name
    return o


def bump(o, at, size, by):
    """Moves what is near `at` by `by`, a bell of `size` (x, y, z)."""
    for v in o.data.vertices:
        d = v.co - Vector(at)
        e = (d.x / size[0]) ** 2 + (d.y / size[1]) ** 2 + (d.z / size[2]) ** 2
        if e < 9.0:
            v.co += Vector(by) * math.exp(-e)


def make_head():
    parts = [
        ball((0, 0.004, 0.005), (0.077, 0.095, 0.086)),
        ball((0, -0.03, -0.045), (0.062, 0.062, 0.078)),
        ball((0, -0.046, -0.098), (0.043, 0.042, 0.032)),
        ball((0, -0.012, -0.075), (0.057, 0.05, 0.045)),
        tube((0, 0.012, -0.05), (0, 0.022, -0.2), 0.05, 0.052),
    ]
    for s in (-1, 1):
        x = s * 0.072
        parts += chain([(x, 0.0, -0.055, 0.006), (x + s * 0.004, 0.004, -0.03, 0.007),
                        (x + s * 0.008, 0.014, -0.012, 0.0075), (x + s * 0.01, 0.026, -0.018, 0.0075),
                        (x + s * 0.008, 0.026, -0.036, 0.007), (x + s * 0.003, 0.012, -0.06, 0.007)])
        parts.append(ball((x, 0.012, -0.036), (0.008, 0.015, 0.024)))
    o = merged(parts, "Head", 0.0024, 8)
    for s in (-1, 1):
        bump(o, (s * 0.031, -0.09, -0.024), (0.018, 0.03, 0.013), (0, 0.011, 0))
        bump(o, (s * 0.031, -0.082, -0.026), (0.011, 0.03, 0.008), (0, -0.0055, 0))
        bump(o, (s * 0.030, -0.095, -0.006), (0.02, 0.03, 0.008), (0, -0.004, 0))
        bump(o, (s * 0.044, -0.075, -0.055), (0.018, 0.03, 0.016), (0, -0.004, 0))
    bump(o, (0, -0.093, -0.052), (0.0085, 0.03, 0.014), (0, -0.019, 0))
    bump(o, (0, -0.093, -0.034), (0.007, 0.03, 0.018), (0, -0.009, 0))
    bump(o, (0, -0.09, -0.083), (0.019, 0.03, 0.0045), (0, -0.005, 0))
    bump(o, (0, -0.09, -0.0885), (0.019, 0.03, 0.0018), (0, 0.003, 0))
    bump(o, (0, -0.09, -0.0945), (0.015, 0.03, 0.005), (0, -0.0055, 0))
    bump(o, (0, -0.085, -0.116), (0.014, 0.03, 0.01), (0, -0.004, 0))
    return o


def chain(points):
    """Balls along a line of (x, y, z, radius), close enough to be one shape."""
    out = []
    for (a, b) in zip(points, points[1:]):
        n = max(2, int(math.dist(a[:3], b[:3]) / 0.012))
        for i in range(n):
            t = i / n
            x, y, z, r = (a[k] + (b[k] - a[k]) * t for k in range(4))
            out.append(ball((x, y, z), (r, r, r)))
    return out


def make_bust():
    parts = [tube((0, 0.016, -0.1), (0, 0.034, -0.25), 0.049, 0.06)]
    for s in (-1, 1):
        parts += chain([(s * 0.035, 0.045, -0.2, 0.03), (s * 0.085, 0.048, -0.245, 0.036),
                        (s * 0.15, 0.045, -0.275, 0.044), (s * 0.18, 0.042, -0.31, 0.05),
                        (s * 0.19, 0.04, -0.40, 0.044)])
    parts += [
        ball((0, 0.045, -0.31), (0.15, 0.075, 0.09)),
        ball((0, 0.035, -0.42), (0.165, 0.095, 0.17)),
    ]
    o = merged(parts, "Bust", 0.005, 24)
    # cut off flat below the chest
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -0.44),
                           plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary])
    bmesh.ops.triangulate(b, faces=b.faces[:])
    b.to_mesh(o.data)
    b.free()
    return o


def hairline(p):
    """How far above the hairline p is, meters."""
    a = abs(math.atan2(p.x, -p.y))   # 0 in front, pi behind
    marks = [(0.0, 0.043), (0.45, 0.047), (0.8, 0.036), (1.1, 0.004), (1.35, -0.012),
             (1.62, -0.004), (1.95, -0.035), (2.3, -0.075), (math.pi, -0.09)]
    for (x0, y0), (x1, y1) in zip(marks, marks[1:]):
        if a <= x1:
            t = (a - x0) / (x1 - x0)
            return p.z - (y0 + (y1 - y0) * t)
    return p.z - marks[-1][1]


def scalp_of(head, name):
    mesh = head.data.copy()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    b = bmesh.new()
    b.from_mesh(mesh)
    out = [f for f in b.faces if any(hairline(v.co) < 0 or abs(v.co.x) > 0.0785 for v in f.verts)]
    bmesh.ops.delete(b, geom=out, context="FACES")
    # (the largest piece: not the tips of the ears)
    left, best = set(b.faces), []
    while left:
        some, todo = [], [left.pop()]
        while todo:
            f = todo.pop()
            some.append(f)
            for e in f.edges:
                for n in e.link_faces:
                    if n in left:
                        left.discard(n)
                        todo.append(n)
        if len(some) > len(best):
            best = some
    keep = set(best)
    bmesh.ops.delete(b, geom=[f for f in b.faces if f not in keep], context="FACES")
    b.to_mesh(mesh)
    b.free()
    return o


TREES = {}


def scalp_tree(o):
    if o.name not in TREES:
        TREES[o.name] = tree_of(o)
    return TREES[o.name]


def tree_of(o):
    return BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())


def spread(scalp, count, seed):
    """About `count` places on the scalp, evenly far apart: (place, normal)."""
    rng = random.Random(seed)
    mesh = scalp.data
    mesh.calc_loop_triangles()
    tris = [[mesh.vertices[i].co for i in t.vertices] for t in mesh.loop_triangles]
    size = [((b - a).cross(c - a)).length / 2 for a, b, c in tris]
    apart = math.sqrt(sum(size) / count) * 0.8
    out = []
    for (a, b, c) in rng.choices(tris, size, k=count * 40):
        u, v = rng.random(), rng.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        p = a + (b - a) * u + (c - a) * v
        if all((p - q).length_squared > apart * apart for q, _ in out):
            out.append((p, (b - a).cross(c - a).normalized()))
    return out


def out_of(tree, p, least):
    """p, at least `least` outside the surface."""
    at, n, _, _ = tree.find_nearest(p)
    if at is None:
        return p
    d = (p - at).dot(n)
    if d < least and (p - at).length < 0.08:
        return p + n * (least - d)
    return p


def save(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(HERE, "data", name + ".glb"),
        export_format="GLB",
        use_selection=True,
        use_mesh_edges=True,          # the guides
        export_materials="NONE",
        export_normals=False,
        export_texcoords=False,
        export_animations=False,
        export_yup=True,
    )


def lines(name, guides):
    mesh = bpy.data.meshes.new(name)
    points, edges = [], []
    for g in guides:
        first = len(points)
        points += g
        edges += [(first + i, first + i + 1) for i in range(len(g) - 1)]
    mesh.from_pydata(points, edges, [])
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    return o


def ease(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def long_hair(head, bust, scalp):
    """Parted a little to the side, over the shoulders, wavy."""
    rng = random.Random(3)
    out = []
    # A strand goes with the guides nearest to it, so the parting is as straight as the guides
    # along it: a row on each side.
    places, y = [], -0.095
    while y < 0.05:
        for x in (0.011, 0.017):
            at, n, _, _ = scalp_tree(scalp).find_nearest(Vector((x, y, 0.09 - y * y * 2.0)))
            if (at - Vector((x, y, at.z))).length < 0.004:
                places.append((at, n))
        y += 0.007
    places += [(p, n) for p, n in spread(scalp, 420, 5)
               if abs(p.x - 0.014) > 0.007 or p.y > 0.05 or p.z < 0.03]
    for p, n in places:
        side = 1.0 if p.x > 0.014 else -1.0
        high = ease(-0.09, 0.09, p.z)
        front = ease(0.02, -0.075, p.y)
        long = 0.30 + 0.09 * high + rng.uniform(-0.02, 0.02)
        # what grows higher lies over what grows lower
        over = 0.0035 + 0.02 * high + rng.uniform(0, 0.003)
        # (at the back it falls straight down)
        wide = 1.0 - 0.85 * ease(0.03, 0.08, p.y) * (1 - ease(0.03, 0.08, p.z))
        comb = Vector((side * (0.9 + 0.5 * front) * wide, 0.75, 0.25)).normalized()
        way = (n * 1.0 + comb * 0.6).normalized()
        q, g, gone = p.copy(), [p.copy()], 0.0
        while gone < long:
            t = gone / long
            pull = comb * max(0.0, 0.9 - gone / 0.07) + Vector((0, 0, -1)) * (0.35 + 1.6 * t)
            # away from the face
            if q.y < -0.02 and q.z > -0.12:
                pull += Vector((side * 0.5, 0.8, 0)) * 0.5
            way = (way * 1.6 + pull * 0.42).normalized()
            q = q + way * STEP
            lift = over * ease(0.0, 0.05, gone)
            q = out_of(head, q, lift)
            q = out_of(bust, q, 0.006 + over * 0.7)
            way = (q - g[-1]).normalized()
            q = g[-1] + way * STEP
            g.append(q.copy())
            gone += STEP
        out.append(g)
    return out


def short_hair(head, bust, scalp):
    """Combed up and to the side on top, short at the sides."""
    rng = random.Random(4)
    out = []
    for p, n in spread(scalp, 420, 6):
        top = ease(0.03, 0.07, p.z)
        front = ease(0.05, -0.07, p.y)
        long = 0.012 + 0.038 * top + 0.016 * top * front + rng.uniform(-0.003, 0.003)
        comb = Vector((-0.75, -0.15 + 0.5 * front, 0.0)) * top + Vector((0, 0.55, -0.8)) * (1 - top)
        way = (n * 1.0 + comb * 0.25).normalized()
        q, g, gone = p.copy(), [p.copy()], 0.0
        step = 0.003
        while gone < long:
            t = gone / long
            pull = comb * (0.55 + 0.6 * t) + Vector((0, 0, 0.55 * front * top * (1 - t)))
            way = (way * 1.5 + pull * 0.35).normalized()
            q = q + way * step
            q = out_of(head, q, (0.003 + 0.012 * top * (0.4 + 0.6 * front)) * ease(0, 0.02, gone))
            way = (q - g[-1]).normalized()
            q = g[-1] + way * step
            g.append(q.copy())
            gone += step
        out.append(g)
    return out


def tail_hair(head, bust, scalp):
    """Combed back to a tie, and a tail down from it, which the sample braids."""
    rng = random.Random(8)
    tie = Vector((0, 0.118, -0.035))
    out = []
    for p, n in spread(scalp, 420, 7):
        high = ease(-0.09, 0.09, p.z)
        over = 0.003 + 0.007 * high
        q, g = p.copy(), [p.copy()]
        way = (n * 0.6 + (tie - p).normalized()).normalized()
        while (q - tie).length > 0.010 and len(g) < 90:
            to = (tie - q).normalized()
            way = (way + to * 0.45).normalized()
            q = q + way * min(STEP, (q - tie).length)
            q = out_of(head, q, over * ease(0, 0.03, len(g) * STEP))
            g.append(q.copy())
        # the tail, all of it about one line
        a, r = rng.uniform(0, 2 * math.pi), 0.010 * math.sqrt(rng.random())
        down, center = Vector((0, 0.75, -0.6)).normalized(), tie.copy()
        gone = 0.0
        while gone < 0.27:
            down = (down + Vector((0, 0.0, -1)) * 0.10).normalized()
            center = out_of(bust, center + down * STEP, 0.022)
            narrow = 1.0 - 0.45 * gone / 0.27
            x, y = Vector((1, 0, 0)), down.cross(Vector((1, 0, 0)))
            g.append(center + (x * math.cos(a) + y * math.sin(a)) * r * narrow)
            gone += STEP
        out.append(g)
    return out


def main():
    clear()
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    head, bust = make_head(), make_bust()
    save("head", [head])
    save("bust", [bust])
    at_head, at_bust = tree_of(head), tree_of(bust)
    for name, make in (("long", long_hair), ("short", short_hair), ("tail", tail_hair)):
        scalp = scalp_of(head, "Scalp " + name)
        guides = make(at_head, at_bust, scalp)
        save(name + ".hair", [scalp, lines("Guides " + name, guides)])
        print(name, len(scalp.data.polygons), "faces,", len(guides), "guides")


if __name__ == "__main__":
    main()
