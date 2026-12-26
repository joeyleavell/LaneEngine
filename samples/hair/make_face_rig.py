"""Gives the human head (data/human.glb, see make_skin_head.py) joints for its lids and eyes:

    blender -b --factory-startup --disable-autoexec -P samples/hair/make_face_rig.py

It writes data/human_face.glb: the head and the water along its lids (make_wet_eyes.py), on one
skeleton with the names that an animator's idle eyes look for (eng/scene/face.lane):

    Chest, Neck, Head             for breath and for a head that turns: the foot of the bust stays
    Eye.L, Eye.R                  turn about the middle of the eyeball; the scene's eyes are on them
    LidUpper.L.1 ... LidUpper.L.4   a chain at that same place. Each turns a quarter of the way, so
                                  that skin that goes half the way still slides over the ball
    LidLower.L

A lid is shut when its joints have turned CLOSED and RAISED. The weights say how far each part of
the skin goes then: above every point of the lower lid's edge the upper one comes just down to it.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make
from make_brows import BALL, EYE, MM, lids, seen, smoothed
from make_wet_eyes import tears

CLOSED, RAISED = 48.0, 5.0   # degrees, as face.lane has them
CHEST, NECK, SKULL = Vector((0, 0.03, -0.25)), Vector((0, 0.045, -0.20)), Vector((0, 0.005, -0.075))
OVER = 1.5                   # degrees that the upper lid goes past the lower one's edge
LINKS = 4


def up_angle(y, z):
    """How far up a place is, in degrees, seen from the middle of the ball."""
    return math.degrees(math.atan2(z - EYE.z, EYE.y - y))


def edge_angle(tree, x, z, way):
    """That of the lid's edge at x, z: of the first skin from there on, not what is seen between them."""
    for k in range(1, 20):
        p = seen(tree, x, z + way * k * 0.05 * MM)[0]
        if p and p.y < EYE.y:
            return up_angle(p.y, p.z)
    return up_angle(EYE.y - BALL, z)


class Opening:
    """The edges of the lids, as angles, by x."""

    def __init__(self, tree):
        found = [(i, lids(tree, EYE.x + i * 0.25 * MM)) for i in range(-60, 61)]
        found = [(i, e) for i, e in found if e]
        self.xs = [EYE.x + i * 0.25 * MM for i, _ in found]
        # (past what is seen of the ball: the pink corner by the nose, and the skin where the lids meet)
        self.ends = (self.xs[0] - 3.6 * MM, self.xs[-1] + 2.4 * MM)
        edges = []
        for k, way in ((0, -1), (1, 1)):
            z = smoothed([e[k] for _, e in found])
            edges.append(smoothed([edge_angle(tree, x, h, way) for x, h in zip(self.xs, z)]))
        self.low, self.high = edges
        print("OPEN", max(h - l for l, h in zip(self.low, self.high)))

    def at(self, x):
        """The lower edge, the upper one, and how much of the way they go to shut."""
        xs = self.xs
        if x <= xs[0] or x >= xs[-1]:
            i = 0 if x <= xs[0] else -1
            end = self.ends[i]
            left = max(1 - abs(x - xs[i]) / abs(end - xs[i]), 0)
            low, high = self.low[i], self.high[i]
            middle = (low + high) / 2
            low, high = middle + (low - middle) * left, middle + (high - middle) * left
            return low, high, (high - low + OVER * left) / (CLOSED + RAISED)
        k = min(int((x - xs[0]) / (xs[1] - xs[0])), len(xs) - 2)
        t = (x - xs[k]) / (xs[1] - xs[0])
        low = self.low[k] + (self.low[k + 1] - self.low[k]) * t
        high = self.high[k] + (self.high[k + 1] - self.high[k]) * t
        return low, high, (high - low + OVER) / (CLOSED + RAISED)


def head_shares(o, opening):
    """For each vertex how far it goes with the upper and the lower lid (0..1), and which side."""
    v = [x.co for x in o.data.vertices]
    # (a place has a vertex on each side of a seam)
    ids, names = [], {}
    for p in v:
        ids.append(names.setdefault((round(p.x * 1e6), round(p.y * 1e6), round(p.z * 1e6)), len(names)))
    n = len(names)
    share, free = [[0.0, 0.0] for _ in range(n)], [False] * n
    for i, p in enumerate(v):
        x = abs(p.x)
        if abs(x - EYE.x) > 24 * MM or p.y > EYE.y + 2 * MM or abs(p.z - EYE.z) > 32 * MM:
            continue
        a = up_angle(p.y, p.z)
        low, high, much = opening.at(x)
        middle = low + (high - low) * 0.4
        if a > middle:
            # (the brow stays where it is)
            still = make.ease(19 * MM, 11 * MM, p.z - EYE.z)
            share[ids[i]] = [much * make.ease(30, 6, a - high) * still if a > high else much, 0.0]
        else:
            share[ids[i]] = [0.0, much * make.ease(28, 5, low - a) if a < low else much]
        # away from the edges it may be smoothed
        free[ids[i]] = (a > high + 3 and p.z < EYE.z + 17 * MM) or a < low - 3
    near = [set() for _ in range(n)]
    for e in o.data.edges:
        a, b = (ids[k] for k in e.vertices)
        if a != b:
            near[a].add(b)
            near[b].add(a)
    for _ in range(8):
        new = [list(s) for s in share]
        for i in range(n):
            if free[i] and near[i]:
                for k in (0, 1):
                    new[i][k] = share[i][k] * 0.4 + 0.6 * sum(share[j][k] for j in near[i]) / len(near[i])
        share = new
    return [(share[ids[i]], p.x > 0) for i, p in enumerate(v)]


def head_part(p):
    """What of the skin at p goes with the bust's foot, the chest, the neck and the head."""
    # from under the chin up to the nape
    over = p.z - (-0.140 + (p.y + 0.06) * 0.385)
    head = make.ease(-0.045, 0.002, over)
    neck = make.ease(-0.232, -0.160, p.z)
    foot = make.ease(-0.236, -0.264, p.z)
    return {"Foot": foot * (1 - neck), "Chest": (1 - foot) * (1 - neck), "Neck": neck * (1 - head), "Head": neck * head}


def bones():
    data = bpy.data.armatures.new("Face")
    rig = bpy.data.objects.new("Face", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, at, parent):
        b = data.edit_bones.new(name)
        b.head, b.tail, b.roll = at, at + Vector((0, 0, 0.01)), 0.0   # (its x is the head's x)
        b.parent = parent
        return b

    foot = bone("Foot", Vector((0, 0, 0)), None)
    head = bone("Head", SKULL, bone("Neck", NECK, bone("Chest", CHEST, foot)))
    for side, s in (("L", 1), ("R", -1)):
        at = Vector((EYE.x * s, EYE.y, EYE.z))
        bone(f"Eye.{side}", at, head)
        up = head
        for k in range(LINKS):
            up = bone(f"LidUpper.{side}.{k + 1}", at, up)
        bone(f"LidLower.{side}", at, head)
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def bind(o, rig, shares):
    groups = {b.name: o.vertex_groups.new(name=b.name) for b in rig.data.bones}
    for i, ((upper, lower), left) in enumerate(shares):
        side = "L" if left else "R"
        w = head_part(o.data.vertices[i].co)
        if upper > 0.001:
            t = min(upper, 1.0) * LINKS
            k = min(int(t), LINKS - 1)
            w = {"Head" if k == 0 else f"LidUpper.{side}.{k}": 1 - (t - k), f"LidUpper.{side}.{k + 1}": t - k}
        elif lower > 0.001:
            w = {"Head": 1 - min(lower, 1.0), f"LidLower.{side}": min(lower, 1.0)}
        for name, x in w.items():
            if x > 0:
                groups[name].add([i], x, "REPLACE")
    o.parent = rig
    o.modifiers.new("Face", "ARMATURE").object = rig


def main():
    make.clear()
    bpy.ops.import_scene.gltf(filepath=os.path.join(make.HERE, "data", "human.glb"))
    head = next(o for o in bpy.context.selected_objects if o.type == "MESH")
    head.name = head.data.name = "Head"
    tree = make.tree_of(head)
    opening = Opening(tree)
    points, faces = tears(tree)
    mesh = bpy.data.meshes.new("Tears")
    mesh.from_pydata(points, [], faces)
    mesh.shade_smooth()
    water = bpy.data.objects.new("Tears", mesh)
    bpy.context.collection.objects.link(water)
    rig = bones()
    bind(head, rig, head_shares(head, opening))
    # (the lower lid's of both eyes, then the upper's)
    half = len(points) // 2
    shares = []
    for i, p in enumerate(points):
        much = opening.at(abs(p.x))[2]
        shares.append(((0.0, much) if i < half else (much, 0.0), p.x > 0))
    bind(water, rig, shares)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (rig, head, water):
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(make.HERE, "data", "human_face.glb"), export_format="GLB", use_selection=True,
        export_materials="NONE", export_animations=False, export_yup=True)
    print("MADE human_face", len(rig.data.bones), "joints")


if __name__ == "__main__":
    main()
