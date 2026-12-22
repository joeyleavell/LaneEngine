"""Prints the editor commands that built Breach's yard (scenes/breach.lscene), one JSON
request a line, for `editor.exe Breach.lproject --commands FILE --exit-after-commands`.
The scene file is the level since then; this is a record of how it was laid out.

    python tools/yard.py > .cache/yard.txt
    ..\\..\\..\\lane-out\\editor\\editor.exe Breach.lproject --commands .cache/yard.txt --exit-after-commands --no-remote
"""
import json

out = []


def cmd(command, **args):
    out.append({"id": len(out) + 1, "command": command, "args": args})


def model(name, mesh, position, rotation=(0, 0, 0), parent=None, material=None, scale=None):
    a = {"name": name, "mesh": f"assets/meshes/{mesh}.glb", "position": list(position), "rotation": list(rotation)}
    if parent:
        a["parent"] = parent
    if material:
        a["material"] = f"assets/materials/{material}.lmat"
    if scale:
        a["scale"] = scale
    cmd("create_entity", **a)


def empty(name, position=(0, 0, 0), rotation=(0, 0, 0), parent=None):
    a = {"name": name, "position": list(position), "rotation": list(rotation)}
    if parent:
        a["parent"] = parent
    cmd("create_entity", **a)


def box_collider(name, center, half):
    cmd("set_component", entity=name, component="collider",
        fields={"shape": "box", "center": list(center), "half": list(half)})


# The night: a dim blue moon, a dark sky, a little fog for the lamps to light.
cmd("set_environment", environment={
    "sun_toward": [-0.35, 0.75, 0.55], "sun_color": [0.55, 0.65, 1.0], "sun_intensity": 0.45,
    "sky": [0.012, 0.016, 0.035], "ambient": [0.45, 0.55, 1.0], "ambient_intensity": 0.12,
    "exposure": 1.35, "bloom": 0.14, "fog_density": 0.018, "fog_height": 0.5, "fog_falloff": 0.4,
    "fog_distance": 60, "fog_albedo": [0.7, 0.75, 0.9], "fog_anisotropy": 0.5,
})

# The yard: a 32 m square, walls 5 m high.
empty("Yard")
model("Floor", "yard_floor", (0, 0, 0), parent="Yard")
box_collider("Floor", (0, -0.25, 0), (18, 0.25, 18))
k = 0
for side, (axis, sign) in enumerate([("z", -1), ("z", 1), ("x", -1), ("x", 1)]):
    for i, c in enumerate([-12, -4, 4, 12]):
        k += 1
        name = f"Wall {k}"
        if axis == "z":
            model(name, "yard_wall", (c, 0, sign * 16.3), (0, 0, 0), parent="Yard")
        else:
            model(name, "yard_wall", (sign * 16.3, 0, c), (0, 90, 0), parent="Yard")
        box_collider(name, (0, 2.5, 0), (4, 2.5, 0.3))
for i, (x, z) in enumerate([(-16.3, -16.3), (16.3, -16.3), (-16.3, 16.3), (16.3, 16.3), (-6, -6), (6, -6), (-6, 6), (6, 6)]):
    name = f"Pillar {i + 1}"
    model(name, "pillar", (x, 0, z), parent="Yard")
    box_collider(name, (0, 2.7, 0), (0.6, 2.7, 0.6))

# Cover.
empty("Cover")
for i, (p, r) in enumerate([((-10, 0, 9.5), 0), ((-12, 0, 4), 90)]):
    name = f"Container {i + 1}"
    model(name, "container", p, (0, r, 0), parent="Cover")
    box_collider(name, (0, 1.3, 0), (3.05, 1.3, 1.2))
crates = [(3, 0, -11, 0), (4.25, 0, -11.3, 12), (3.5, 1.2, -11.1, 40), (-12, 0, -2, 0), (-12, 0, -0.75, 8),
          (12, 0, 5, 20), (12.2, 1.2, 5.1, 5), (-3, 0, 9.5, 30), (1, 0, -3, 0)]
for i, (x, y, z, r) in enumerate(crates):
    name = f"Crate {i + 1}"
    model(name, "crate", (x, y, z), (0, r, 0), parent="Cover")
    box_collider(name, (0, 0.6, 0), (0.6, 0.6, 0.6))
barriers = [(0, 4, 0), (-5, -3, 90), (6.5, 2, 35), (-7, -10, 0), (8, 10, -20), (3, 7.5, 0)]
for i, (x, z, r) in enumerate(barriers):
    name = f"Barrier {i + 1}"
    model(name, "barrier", (x, 0, z), (0, r, 0), parent="Cover")
    box_collider(name, (0, 0.5, 0), (1.2, 0.5, 0.32))

# Up: a balcony 3.2 m up along the north wall, stairs up its middle, a ramp at its east
# end, a stack of blocks to jump up at its west end, and open edges to drop from.
import math
empty("Upper")
model("Balcony", "balcony", (0, 0, -16), parent="Upper")
box_collider("Balcony", (0, 3.075, 1.6), (12, 0.125, 1.6))
for i, x in enumerate([-12, -6, 6, 12]):
    empty(f"Balcony column {i + 1}", (x, 0, -13.1), parent="Balcony")
    box_collider(f"Balcony column {i + 1}", (0, 1.475, 0), (0.22, 1.475, 0.22))
# stairs: they collide as their slope (a slab under the steps), as games do: with a box a
# step the capsule rides each step's edge going down and sails off (see FEEDBACK.md)
model("Stairs", "stairs", (0, 0, -6.95), parent="Upper")
sa = math.atan2(3.2, 5.85)
sn = (0, math.cos(sa), math.sin(sa))
empty("Stairs slope", (0, 1.6 - sn[1] * 0.15, -2.925 - sn[2] * 0.15), (math.degrees(sa), 0, 0), parent="Stairs")
box_collider("Stairs slope", (0, 0, 0), (1.2, 0.15, math.hypot(3.2, 5.85) / 2))
# the ramp: its slab's collider on a child turned with it (20 degrees)
a = math.atan2(3.2, 8.8)
half = math.hypot(3.2, 8.8) / 2
model("Ramp", "ramp", (10.5, 0, -4.0), parent="Upper")
n = (0, math.cos(a), math.sin(a))      # the slab's up after the turn
mid = (0, 1.6 - n[1] * 0.15, -4.4 - n[2] * 0.15)
empty("Ramp slab", mid, (math.degrees(a), 0, 0), parent="Ramp")
box_collider("Ramp slab", (0, 0, 0), (1.2, 0.15, half))
empty("Ramp post", (0, 0, -8.4), parent="Ramp")
box_collider("Ramp post", (0, 1.45, 0), (1.0, 1.45, 0.3))
# rails each side of the stairs' head; the rest of the edge is open to drop from
for i, x in enumerate([-2.6, 2.6]):
    model(f"Railing {i + 1}", "railing", (x, 3.2, -12.9), parent="Upper")
    box_collider(f"Railing {i + 1}", (0, 0.5, 0), (1.3, 0.5, 0.06))
# ledges to jump up: stacks of 1, 2 and 3 blocks (0.8 m each) against the balcony
k = 0
for j, z in enumerate([-8.8, -10.4, -12.0]):
    for h in range(j + 1):
        k += 1
        model(f"Block {k}", "block", (-9.5, 0.8 * h, z), parent="Upper")
        box_collider(f"Block {k}", (0, 0.4, 0), (0.8, 0.4, 0.8))

# Lamps on the walls' inner faces, a warm light under each.
empty("Lamps")
lamps = [((-8, 4.6, -15.94), 0), ((8, 4.6, -15.94), 0), ((-8, 3.8, 15.94), 180), ((8, 3.8, 15.94), 180),
         ((15.94, 3.8, -8), -90), ((15.94, 3.8, 8), -90), ((-15.94, 3.8, -8), 90), ((-15.94, 3.8, 8), 90)]
for i, (p, r) in enumerate(lamps):
    name = f"Lamp {i + 1}"
    model(name, "wall_lamp", p, (0, r, 0), parent="Lamps")
    cmd("create_entity", name=f"Lamp light {i + 1}", light="point", parent=name, position=[0, -0.3, 0.45])
    cmd("set_light", entity=f"Lamp light {i + 1}", color=[1.0, 0.62, 0.32], intensity=9, range=15)

# Mist: a low bank of noisy fog over the yard, drifting on the wind, that the lamps, the
# muzzle flash and the drones' lights shine through.
MIST = {"shape": "box", "half": [16, 2.2, 16], "density": 0.2, "edge": 0.35, "subtract": False,
        "albedo": [0.74, 0.78, 0.88], "emission": [0, 0, 0], "strength": 1.0, "period": 5,
        "wind": [0.55, 0.03, 0.22], "erosion": 0.5, "turbulence": 0.6}
empty("Mist", (0, 1.7, 0))
cmd("set_fog", entity="Mist", fog=MIST)

# The game: the player, the waves, the spawn points.
empty("Player", (0, 0, 12))
cmd("set_component", entity="Player", component="player", fields={})
# the rifle's tuning, an entity each (an entity holds at most 12 numbers of components)
for name, c in [("Gun", "gun"), ("Recoil", "recoil"), ("Spread", "spread")]:
    empty(name, parent="Player")
    cmd("set_component", entity=name, component=c, fields={})
empty("Waves")
cmd("set_component", entity="Waves", component="waves", fields={})
for i, (x, y, z) in enumerate([(-13, 6, -13), (13, 6, -13), (13, 6, 13), (-13, 6, 13), (0, 8, -14), (0, 1.5, 0)]):
    empty(f"Spawn {i + 1}", (x, y, z))
    cmd("set_component", entity=f"Spawn {i + 1}", component="spawn", fields={})

# The rifle in the player's hands: posed by the game in front of the eye every frame.
empty("Viewmodel", (0, 1.45, 11.7))
cmd("set_component", entity="Viewmodel", component="viewmodel", fields={})
model("Rifle", "rifle", (0, 0, 0), parent="Viewmodel")
model("Magazine", "magazine", (0, -0.03, -0.12), parent="Viewmodel")
model("Flash", "muzzle_flash", (0, 0, -0.64), parent="Viewmodel")
# the flashlight: a spot under the barrel shining along it (a spot shines down its local
# -y: turned 90 degrees about x, along -z); its beam shows in the mist
cmd("create_entity", name="Flashlight", light="spot", parent="Viewmodel", position=[0.03, -0.005, -0.47], rotation=[90, 0, 0])
cmd("set_light", entity="Flashlight", color=[0.92, 0.95, 1.0], intensity=80, range=30, inner=8, outer=16, shadows=True)
cmd("set_environment", environment={"fog_anisotropy": 0.1})   # near isotropic: a beam pointing away still shows
cmd("create_entity", name="Muzzle light", light="point", parent="Viewmodel", position=[0, 0.05, -1.0])
cmd("set_light", entity="Muzzle light", color=[1.0, 0.6, 0.28], intensity=16, range=13, shadows=False)
empty("Lens", (0, 0.075, -0.08), parent="Viewmodel")
# a weak, short light over the rifle so it reads at night (it reaches little else)
cmd("create_entity", name="Fill light", light="point", parent="Viewmodel", position=[-0.12, 0.22, 0.1])
cmd("set_light", entity="Fill light", color=[0.75, 0.8, 1.0], intensity=0.35, range=1.4, shadows=False)

# Styles: templates the game draws its rows with, out of sight under the floor (a hidden
# entity gets no GPU mesh, so the game could not draw with it).
empty("Styles", (0, -5, 0))
styles = [("Drone style", "drone", None, 0), ("Eye style", "drone_eye", None, 1),
          ("Eye hot style", "drone_eye", "eye_hot", 2), ("Bolt style", "bolt", None, 3),
          ("Spark style", "spark", None, 4), ("Tracer style", "tracer", None, 5),
          ("Decal style", "bullet_hole", None, 6), ("Trim style", "drone_trim", None, 7),
          ("Mate style", "mate", None, 8), ("Mate arms style", "mate_arms", None, 9),
          ("Mate trim style", "mate_trim", None, 10)]
for name, mesh, mat, kind in styles:
    model(name, mesh, (0, 0, 0), parent="Styles", material=mat)
    cmd("set_component", entity=name, component="style", fields={"kind": kind})

cmd("save_scene", path="scenes/breach.lscene")
for o in out:
    print(json.dumps(o))
