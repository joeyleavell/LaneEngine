"""Grows make.py's three hairstyles on the human head (data/human.glb, see make_skin_head.py):

    blender -b --factory-startup -P samples/hair/make_human_hair.py

It writes data/human_long.hair.glb, human_short.hair.glb and human_tail.hair.glb. The styles are
written in the measures of make.py's plain head, so the human one is stretched to those, combed,
and stretched back with its hair. The long one then hangs by its weight until it lies on the head and
shoulders (hung): the engine takes a style as how hair rests, and does not pull in what stands off.
"""

import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make

ROUNDS, FALL, GATHER, BEND = 320, 0.0015, 0.004, 0.12   # of hung: steps, meters a step, shares
EYES = -0.024   # their height, on both heads


def skull(o):
    """(half its width, its front, its back, its top), above the eyebrows."""
    high = [v.co for v in o.data.vertices if v.co.z > 0.02]
    return (max(abs(p.x) for p in high), min(p.y for p in high), max(p.y for p in high),
            max(p.z for p in high))


def human():
    bpy.ops.import_scene.gltf(filepath=os.path.join(make.HERE, "data", "human.glb"))
    o = next(o for o in bpy.context.selected_objects if o.type == "MESH")
    mesh = o.data.copy()
    mesh.transform(o.matrix_world)
    bpy.data.objects.remove(o)
    b = bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1.0e-6)   # (the picture's seams)
    b.to_mesh(mesh)
    b.free()
    return placed("Human", mesh)


def placed(name, mesh):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    return o


def shoulders(head):
    mesh = head.data.copy()
    b = bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().z > -0.12], context="FACES")
    b.to_mesh(mesh)
    b.free()
    return placed("Shoulders", mesh)


def hung(head, bust, guides):
    """The guides as they hang: each falls by its weight, does not stretch, and comes to lie on the head,
    the neck and the shoulders, what grows higher over what grows lower."""
    out, step = [], make.STEP
    for g in guides:
        root, p = g[0], [q.copy() for q in g]
        side = 1.0 if g[min(4, len(g) - 1)].x > 0.014 else -1.0
        over = 0.004 + 0.018 * make.ease(-0.09, 0.09, root.z)
        first = (g[1] - g[0]).normalized()
        for turn in range(ROUNDS):
            for k in range(1, len(p)):
                q = p[k] + Vector((0, 0, -FALL))
                if q.z < -0.03:
                    # hair holds together: below the ears it goes in, to the neck
                    q += (Vector((0.030 * side, 0.030, q.z)) - q) * GATHER
                if q.y < -0.02 and q.z > -0.13:
                    q += Vector((side * 0.3, 0.9, 0)) * FALL * 0.8   # away from the face
                # it bends, but not at once
                if k == 1:
                    q += (root + first * step - q) * 0.5
                else:
                    q += (p[k - 1] * 2 - p[k - 2] - q) * BEND
                lift = over * make.ease(0.0, 0.03, k * step)
                q = make.out_of(head, q, lift)
                if q.z < -0.10:
                    q = make.out_of(bust, q, 0.004 + over * 0.6)
                p[k] = p[k - 1] + (q - p[k - 1]).normalized() * step
        out.append(p)
    return out


def over_face(guide):
    """Whether a guide (on the human head) hangs before the forehead or the eyes."""
    return any(p.y < -0.058 and p.z < 0.035 and abs(p.x) < 0.066 for p in guide)


def standing(head, bust, guides):
    """How far the hair is from what it lies on, in millimeters: the middle of all, and nine tenths are within."""
    far = sorted(min((t.find_nearest(q)[0] - q).length for t in (head, bust)) * 1000 for g in guides for q in g[3:])
    wide = max(abs(q.x) for g in guides for q in g) * 1000
    return round(far[len(far) // 2], 1), round(far[len(far) * 9 // 10], 1), "widest", round(wide)


def fitted(head):
    """What gives the head the measures of the plain one, which the styles are made for."""
    plain = make.make_head()
    (pw, pf, pb, pt), (w, f, b, t) = skull(plain), skull(head)
    print("plain", pw, pf, pb, pt, "human", w, f, b, t)
    y = (pb - pf) / (b - f)
    z = (pt - EYES) / (t - EYES)
    bpy.data.objects.remove(plain)
    return Matrix(((pw / w, 0, 0, 0), (0, y, 0, pf - f * y), (0, 0, z, EYES - EYES * z), (0, 0, 0, 1)))


def main():
    make.clear()
    head = human()
    fit = fitted(head)
    head.data.transform(fit)
    bust = shoulders(head)
    bpy.context.view_layer.update()
    at_head, at_bust = make.tree_of(head), make.tree_of(bust)
    for name, grow in (("long", make.long_hair), ("short", make.short_hair), ("tail", make.tail_hair)):
        scalp = make.scalp_of(head, "Scalp " + name)
        bpy.context.view_layer.update()
        grown = grow(at_head, at_bust, scalp)
        if name == "long":
            print("as combed", standing(at_head, at_bust, grown))
            grown = hung(at_head, at_bust, grown)
            print("as it hangs", standing(at_head, at_bust, grown))
            # (hair there goes with the guides beside them)
            many, back = len(grown), fit.inverted()
            grown = [g for g in grown if not over_face([back @ q for q in g])]
            print("over the face", many - len(grown))
        guides = make.lines("Guides " + name, grown)
        for o in (scalp, guides):
            o.data.transform(fit.inverted())
        make.save("human_" + name + ".hair", [scalp, guides])
        print(name, len(scalp.data.polygons), "faces,", len(guides.data.vertices), "points")


if __name__ == "__main__":
    main()
