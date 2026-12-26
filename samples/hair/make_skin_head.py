"""Makes the Skin scene's head and eyes from the Blender Studio's "Human Base Meshes" 1.4.1, which is
public domain (CC0): https://www.blender.org/download/demo-files/#assets

    blender -b --factory-startup --disable-autoexec human_base_meshes_bundle.blend -P samples/hair/make_skin_head.py

It writes data/human.glb, the skin, in meters, with the sockets where the plain head of make.py has
its eyes. The scenes put data/eye.glb (samples/eye, its blue a softer one) in them: 24 mm wide, at SOCKETS.
"""

import os

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "GEO-head_sculpting_realistic"
EYES = Vector((0.0, -0.075, -0.024))   # between them, z up, the face toward -y


def baked(names, move):
    """One new mesh of the named objects as they look, in the world's space, moved."""
    made = []
    for name in names:
        o = bpy.data.objects[name]
        for m in o.modifiers:
            if m.type == "MULTIRES":
                m.levels = m.total_levels
        bpy.context.view_layer.update()
        seen = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = bpy.data.meshes.new_from_object(seen)
        mesh.transform(Matrix.Translation(move) @ o.matrix_world)
        mesh.materials.clear()
        mesh.shade_smooth()
        n = bpy.data.objects.new(name + "_out", mesh)
        scene.collection.objects.link(n)
        made.append(n)
    bpy.ops.object.select_all(action="DESELECT")
    for n in made:
        n.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    if len(made) > 1:
        bpy.ops.object.join()


def save(file, names, move):
    baked(names, move)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(HERE, "data", file + ".glb"),
        export_format="GLB",
        use_selection=True,
        export_materials="NONE",
        export_animations=False,
        export_yup=True,
    )


scene = bpy.data.scenes.new("out")
for name in [NAME] + [NAME + ".sclera" + side for side in (".L", ".R")]:
    scene.collection.objects.link(bpy.data.objects[name])
bpy.context.window.scene = scene
bpy.context.view_layer.update()
middle = sum((bpy.data.objects[NAME + ".sclera" + s].matrix_world.translation for s in (".L", ".R")), Vector()) / 2
move = EYES - middle
print("SOCKETS", [bpy.data.objects[NAME + ".sclera" + s].matrix_world.translation + move for s in (".L", ".R")])
save("human", [NAME], move)
