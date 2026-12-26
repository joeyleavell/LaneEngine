"""Grows make.py's three hairstyles on the human head (data/human.glb, see make_skin_head.py):

    blender -b --factory-startup -P samples/hair/make_human_hair.py

It writes data/human_long.hair.glb, human_short.hair.glb and human_tail.hair.glb. The styles are
written in the measures of make.py's plain head, so the human one is stretched to those, combed,
and stretched back with its hair.
"""

import os
import sys

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make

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


def main():
    make.clear()
    plain, head = make.make_head(), human()
    (pw, pf, pb, pt), (w, f, b, t) = skull(plain), skull(head)
    print("plain", pw, pf, pb, pt, "human", w, f, b, t)
    y = (pb - pf) / (b - f)
    z = (pt - EYES) / (t - EYES)
    fit = Matrix(((pw / w, 0, 0, 0), (0, y, 0, pf - f * y), (0, 0, z, EYES - EYES * z), (0, 0, 0, 1)))
    head.data.transform(fit)
    bust = shoulders(head)
    bpy.context.view_layer.update()
    at_head, at_bust = make.tree_of(head), make.tree_of(bust)
    for name, grow in (("long", make.long_hair), ("short", make.short_hair), ("tail", make.tail_hair)):
        scalp = make.scalp_of(head, "Scalp " + name)
        bpy.context.view_layer.update()
        guides = make.lines("Guides " + name, grow(at_head, at_bust, scalp))
        for o in (scalp, guides):
            o.data.transform(fit.inverted())
        make.save("human_" + name + ".hair", [scalp, guides])
        print(name, len(scalp.data.polygons), "faces,", len(guides.data.vertices), "points")


main()
