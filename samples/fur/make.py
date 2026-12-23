"""Makes the animal of samples/fur, a fox, with Blender:

    blender --background --python samples/fur/make.py

data/fox.glb: its body with a skeleton and two clips, Stand and Trot; data/fox_color.png: its skin;
data/fox_coat.png: its coat map, from coat.json by tools/coat_map.py.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import coat_map


def place(x, up, ahead):
    """A point of the engine's space (y up, the animal faces +z) in Blender's."""
    return Vector((x, -ahead, up))


# Parts of the body: points with a radius each, filled between them.
MIDDLE = [
    [(0, 0.300, -0.205, 0.058), (0, 0.300, -0.06, 0.054), (0, 0.295, 0.09, 0.064)],
    [(0, 0.310, 0.100, 0.062), (0, 0.365, 0.160, 0.050), (0, 0.420, 0.210, 0.044)],
    [(0, 0.430, 0.215, 0.046), (0, 0.414, 0.262, 0.032), (0, 0.405, 0.297, 0.019), (0, 0.403, 0.325, 0.0125)],
    [(0, 0.315, -0.245, 0.024), (0, 0.285, -0.33, 0.021), (0, 0.225, -0.42, 0.021), (0, 0.185, -0.52, 0.010)],
]
SIDES = [
    [(0.020, 0.420, 0.235, 0.032), (0.012, 0.408, 0.262, 0.024)],
    [(0.043, 0.275, 0.095, 0.038), (0.046, 0.180, 0.080, 0.021), (0.046, 0.070, 0.092, 0.0125),
     (0.046, 0.028, 0.094, 0.0135), (0.046, 0.017, 0.112, 0.0145)],
    [(0.042, 0.280, -0.195, 0.050), (0.050, 0.185, -0.155, 0.030), (0.048, 0.105, -0.228, 0.0145),
     (0.048, 0.035, -0.212, 0.0125), (0.048, 0.016, -0.192, 0.0145)],
]
EARS = [(0.031, 0.452, 0.212, 0.024), (0.037, 0.482, 0.207, 0.017), (0.041, 0.512, 0.203, 0.0075)]

# name, parent, from, to (engine space)
BONES = [
    ("Hips", None, (0, 0.30, -0.20), (0, 0.30, -0.06)),
    ("Chest", "Hips", (0, 0.30, -0.06), (0, 0.30, 0.10)),
    ("Neck", "Chest", (0, 0.32, 0.12), (0, 0.41, 0.20)),
    ("Head", "Neck", (0, 0.41, 0.20), (0, 0.415, 0.27)),
    ("Nose", "Head", (0, 0.415, 0.27), (0, 0.403, 0.335)),
    ("Tail1", "Hips", (0, 0.315, -0.245), (0, 0.285, -0.33)),
    ("Tail2", "Tail1", (0, 0.285, -0.33), (0, 0.225, -0.42)),
    ("Tail3", "Tail2", (0, 0.225, -0.42), (0, 0.185, -0.53)),
]
for side, s in (("L", 1), ("R", -1)):
    BONES += [
        ("Ear" + side, "Head", (s * 0.034, 0.460, 0.212), (s * 0.041, 0.52, 0.203)),
        ("ForeUpper" + side, "Chest", (s * 0.043, 0.275, 0.095), (s * 0.046, 0.180, 0.080)),
        ("ForeLower" + side, "ForeUpper" + side, (s * 0.046, 0.180, 0.080), (s * 0.046, 0.045, 0.093)),
        ("ForePaw" + side, "ForeLower" + side, (s * 0.046, 0.045, 0.093), (s * 0.046, 0.015, 0.125)),
        ("HindUpper" + side, "Hips", (s * 0.042, 0.280, -0.195), (s * 0.050, 0.185, -0.155)),
        ("HindLower" + side, "HindUpper" + side, (s * 0.050, 0.185, -0.155), (s * 0.048, 0.105, -0.228)),
        ("HindLowerB" + side, "HindLower" + side, (s * 0.048, 0.105, -0.228), (s * 0.048, 0.035, -0.212)),
        ("HindPaw" + side, "HindLowerB" + side, (s * 0.048, 0.035, -0.212), (s * 0.048, 0.013, -0.178)),
    ]


def balls(points, squash=1.0):
    for a, b in zip(points, points[1:]):
        far = math.dist(a[:3], b[:3])
        steps = max(2, int(far / (0.2 * min(a[3], b[3]))))
        for k in range(steps + 1):
            t = k / steps
            x, up, ahead, r = (a[i] + (b[i] - a[i]) * t for i in range(4))
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=place(x, up, ahead))
            bpy.context.object.scale.y = squash


def mirrored(points):
    return [(-x, up, ahead, r) for x, up, ahead, r in points]


def body():
    for part in MIDDLE:
        balls(part)
    for part in SIDES:
        balls(part)
        balls(mirrored(part))
    balls(EARS, 0.45)
    balls(mirrored(EARS), 0.45)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.join()
    fox = bpy.context.object
    fox.name = "Fox"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for kind, values in (
        ("REMESH", {"mode": "VOXEL", "voxel_size": 0.004}),
        ("SMOOTH", {"factor": 0.5, "iterations": 9}),
        ("REMESH", {"mode": "VOXEL", "voxel_size": 0.0058}),
        ("SMOOTH", {"factor": 0.5, "iterations": 4}),
        ("DECIMATE", {"ratio": 0.45}),
    ):
        m = fox.modifiers.new(kind, kind)
        for name, value in values.items():
            setattr(m, name, value)
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.shade_smooth()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(75), island_margin=0.012)
    bpy.ops.object.mode_set(mode="OBJECT")
    return fox


def eyes():
    out = []
    for s in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=16, ring_count=10, radius=0.0085, location=place(s * 0.0275, 0.437, 0.2535))
        bpy.ops.object.shade_smooth()
        out.append(bpy.context.object)
    return out


def skeleton():
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    rig = bpy.context.object
    rig.name = "FoxRig"
    bones = rig.data.edit_bones
    bones.remove(bones[0])
    for name, parent, a, b in BONES:
        e = bones.new(name)
        e.head, e.tail = place(*a), place(*b)
        # (so that a turn about its x is a nod, whichever way it points)
        steep = abs((e.tail - e.head).normalized().z) > 0.7
        e.align_roll((0, -1, 0) if steep else (0, 0, 1))
        if parent:
            e.parent = bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def move(rig, name, seconds, pose):
    """A clip that loops: pose(phase 0..1) gives turns in degrees by bone (x: nod, z: to the side)."""
    action = bpy.data.actions.new(name)
    rig.animation_data_create()
    rig.animation_data.action = action
    frames = round(seconds * 30)
    for frame in range(0, frames + 1, 2):
        turns = pose(frame / frames)
        for bone in rig.pose.bones:
            bone.rotation_mode = "XYZ"
            x, z = turns.get(bone.name, (0, 0))
            bone.rotation_euler = (math.radians(x), 0, math.radians(z))
            bone.keyframe_insert("rotation_euler", frame=frame)
    track = rig.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, action)
    rig.animation_data.action = None


def wave(phase, shift=0.0):
    return math.sin(2 * math.pi * (phase + shift))


def stand(p):
    return {
        "Chest": (0.6 * wave(p), 0), "Neck": (2 * wave(p, 0.1), 5 * wave(p, 0.3)),
        "Head": (-2 * wave(p, 0.2), 9 * wave(p, 0.2)),
        "Tail1": (0, 7 * wave(p)), "Tail2": (0, 9 * wave(p, -0.12)), "Tail3": (0, 11 * wave(p, -0.24)),
        "EarL": (0, 3 * wave(2 * p)), "EarR": (0, 3 * wave(2 * p, 0.3)),
    }


def trot(p):
    out = {
        "Hips": (0, 3 * wave(p)), "Chest": (1.5 * wave(2 * p), -4 * wave(p)), "Neck": (2 * wave(2 * p, 0.2), 2 * wave(p)),
        "Tail1": (4 * wave(2 * p), 7 * wave(p, 0.4)), "Tail2": (5 * wave(2 * p, -0.15), 8 * wave(p, 0.3)),
        "Tail3": (6 * wave(2 * p, -0.3), 9 * wave(p, 0.2)),
    }
    for side, fore, hind in (("L", 0.0, 0.5), ("R", 0.5, 0.0)):
        lift = max(wave(p, fore + 0.25), 0)
        out["ForeUpper" + side] = (24 * wave(p, fore), 0)
        out["ForeLower" + side] = (-45 * lift, 0)
        lift = max(wave(p, hind + 0.25), 0)
        out["HindUpper" + side] = (24 * wave(p, hind), 0)
        out["HindLower" + side] = (-30 * lift, 0)
        out["HindLowerB" + side] = (22 * lift, 0)
    return out


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return (t * t * (3 - 2 * t))[:, None]


def skin(at, normal):
    """The color of a point, linear."""
    x, up, ahead = at.T
    n = np.sin(at @ (91, 37, 53)) * np.sin(at @ (-47, 83, 61)) + 0.5 * np.sin(at @ (173, -131, 149))
    rust, deep = np.array((0.50, 0.17, 0.035)), np.array((0.22, 0.07, 0.02))
    pale, dark = np.array((0.80, 0.74, 0.64)), np.array((0.022, 0.017, 0.015))
    c = rust * (1 + 0.12 * n[:, None])
    along = ramp(up, 0.335, 0.365) * ramp(-ahead, -0.12, -0.06) * ramp(ahead, -0.27, -0.22)
    c = c + (deep - c) * along * 0.6
    under = ramp(-normal[:, 1], 0.25, 0.75) * ramp(up, 0.17, 0.23) * ramp(ahead, -0.24, -0.2)
    bib = ramp(ahead, 0.115, 0.15) * ramp(-up, -0.37, -0.33) * ramp(up, 0.2, 0.26)
    muzzle = ramp(ahead, 0.215, 0.235) * ramp(-up, -0.418, -0.404)
    tip = ramp(-ahead, 0.465, 0.49)
    c = c + (pale - c) * np.maximum.reduce([under, bib, muzzle, tip])
    c = c + (dark - c) * ramp(-up, -0.15, -0.10) * ramp(ahead, -0.3, -0.27)
    c = c + (dark - c) * ramp(up, 0.468, 0.49) * ramp(-normal[:, 2], -0.3, 0.2)
    return c + (dark - c) * ramp(-np.linalg.norm(at - (0, 0.406, 0.336), axis=1), -0.0125, -0.0095)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fox, two = body(), eyes()
    skin_look, eye_look = bpy.data.materials.new("Fox"), bpy.data.materials.new("Eye")
    for look, color, rough in ((skin_look, (0.5, 0.5, 0.5, 1), 0.8), (eye_look, (0.03, 0.012, 0.004, 1), 0.12)):
        look.use_nodes = True
        shader = look.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = color
        shader.inputs["Roughness"].default_value = rough
    fox.data.materials.append(skin_look)
    rig = skeleton()
    bpy.ops.object.select_all(action="DESELECT")
    fox.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for eye in two:
        eye.data.materials.append(eye_look)
        eye.vertex_groups.new(name="Head").add(range(len(eye.data.vertices)), 1.0, "REPLACE")
        eye.modifiers.new("Rig", "ARMATURE").object = rig
        eye.parent = rig
    move(rig, "Stand", 4.0, stand)
    move(rig, "Trot", 0.6, trot)
    out = os.path.join(HERE, "data")
    glb = os.path.join(out, "fox.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_animation_mode="NLA_TRACKS",
                              export_yup=True, export_apply=False)

    sys.argv = ["coat_map", glb, os.path.join(HERE, "coat.json"), os.path.join(out, "fox_coat.png"),
                "--size", "512", "--material", "Fox"]
    coat_map.main()
    j, accessor = coat_map.read(glb)
    at, uv, _, _, tri = coat_map.body_of(j, accessor, "Fox")
    normal = np.zeros_like(at)
    flat = np.cross(at[tri[:, 1]] - at[tri[:, 0]], at[tri[:, 2]] - at[tri[:, 0]])
    for k in range(3):
        np.add.at(normal, tri[:, k], flat)
    c = skin(at, coat_map.unit(normal))
    c = np.where(c < 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - 0.055)
    none = np.zeros_like(at)
    picture = np.ones((512, 512, 4))
    picture[..., :2] = coat_map.paint(512, at, uv, tri, c[:, 0], c[:, 1], none)[..., :2]
    picture[..., 2] = coat_map.paint(512, at, uv, tri, c[:, 2], c[:, 2], none)[..., 0]
    coat_map.write_png(os.path.join(out, "fox_color.png"), picture)


main()
