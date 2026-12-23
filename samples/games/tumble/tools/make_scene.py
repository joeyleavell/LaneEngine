"""Writes scenes/tumble.lscene: a floor, stacks, a wall, a pile, a lift, a sweeper, things on
joints (a door, a bridge, a wrecking ball), balls to throw."""
import json, math, os, random

random.seed(4)
R3 = 3 ** 0.5
entities = []


def add(name, at, scale, mesh, material, body=None, shape="box", yaw=0.0, components=None):
    e = {"name": name, "parent": -1, "visible": True, "position": [round(x, 4) for x in at],
         "rotation": [0, round(math.sin(yaw / 2), 6), 0, round(math.cos(yaw / 2), 6)],
         "scale": scale, "mesh": mesh, "material": material}
    e["collider"] = {"shape": shape, "center": [0, 0, 0]}
    if shape == "box":
        e["collider"]["half"] = [1, 1, 1]
    else:
        e["collider"]["radius"] = 1
    if body:
        e["body"] = body
    if components:
        e["components"] = components
    entities.append(e)


WOOD, BRICK, STEEL, RUBBER, FLOOR = 1, 2, 3, 4, 0
wood = {"kind": "dynamic", "density": 600, "friction": 0.6}
brick = {"kind": "dynamic", "density": 1800, "friction": 0.7}
rubber = {"kind": "dynamic", "density": 300, "friction": 0.8, "restitution": 0.6}

add("Floor", [0, -30, 0], 30, 0, FLOOR)
for i in range(4):      # steps to walk up
    add(f"Step {i + 1}", [12 + i * 0.6, 0.15 + i * 0.3 - 2, -4], 2, 0, FLOOR)
for s in range(6):      # stacks, ten high
    for k in range(10):
        add(f"Crate {s + 1}.{k + 1}", [-10 + s * 1.6, 0.3 + k * 0.6, -9], 0.3, 0, WOOD, wood)
for row in range(8):    # a wall of cubes, each row half a cube along
    for k in range(14 - row % 2):
        add(f"Brick {row + 1}.{k + 1}", [-3.25 + k * 0.5 + (row % 2) * 0.25, 0.25 + row * 0.5, -14],
            0.25, 0, BRICK, brick)
for k in range(150):    # a pile that falls when Play starts
    at = [6 + (k % 5) * 0.75 + random.uniform(-0.1, 0.1), 1.0 + (k // 25) * 0.8 + 2,
          -14 + (k // 5 % 5) * 0.75 + random.uniform(-0.1, 0.1)]
    if k % 3 == 0:
        add(f"Ball {k + 1}", at, 0.28, 1, RUBBER, rubber, "sphere")
    else:
        add(f"Box {k + 1}", at, 0.26, 0, WOOD if k % 2 else BRICK, wood, "box", random.uniform(0, 3))
add("Heavy crate", [3, 0.6, -5], 0.6, 0, STEEL, {"kind": "dynamic", "density": 2500, "friction": 0.5})
add("Light crate", [1, 0.45, -5], 0.45, 0, WOOD, {"kind": "dynamic", "density": 150, "friction": 0.5})
kin = {"kind": "kinematic", "friction": 0.8}
add("Lift", [-6, -0.9, -3], 1, 0, STEEL, kin, components={"mover": {"rise": 3, "period": 8}})
add("Sweeper", [9, 0.5, 5], 0.5, 0, STEEL, kin,
    components={"mover": {"radius": 2.5, "period": 6, "turn": 1}})
for k in range(12):
    a = k * math.pi / 6
    add(f"Skittle {k + 1}", [9 + 2.4 * math.cos(a), 0.2, 5 + 2.4 * math.sin(a)], 0.2, 0, WOOD, wood)


def group(name, at, half, material, body, cubes, joints, components=None):
    """A body with a box collider, drawn as cubes (scales are uniform), and the joints it holds:
    each an entity of its own under it, placed where the two meet, its Y the axle."""
    parent = len(entities)
    e = {"name": name, "parent": -1, "visible": True, "position": at, "rotation": [0, 0, 0, 1], "scale": 1,
         "collider": {"shape": "box", "center": [0, 0, 0], "half": half}}
    if body:
        e["body"] = body
    entities.append(e)
    r = min(half)
    n = [round(h / r) for h in half]
    for i in range(n[0] * n[1] * n[2] if cubes else 0):
        k = (i % n[0], i // n[0] % n[1], i // n[0] // n[1])
        entities.append({"name": f"{name} part {i + 1}", "parent": parent, "visible": True,
                         "position": [round((2 * k[a] + 1 - n[a]) * r, 4) for a in range(3)],
                         "rotation": [0, 0, 0, 1], "scale": round(r * 0.96, 4), "mesh": 0, "material": material})
    for jname, where, turn, joint in joints:
        entities.append({"name": jname, "parent": parent, "visible": True, "position": where, "rotation": turn,
                         "scale": 1, "joint": joint})


UP, ALONG_Z = [0, 0, 0, 1], [0.70710678, 0, 0, 0.70710678]
# Two doors that swing both ways, in a frame.
for side in (-1, 1):
    group(f"Post {'left' if side < 0 else 'right'}", [-3 + side * 1.1, 1, 0], [0.15, 1.05, 0.15], STEEL, None, True, [])
    group(f"Door {'left' if side < 0 else 'right'}", [-3 + side * 0.48, 1, 0], [0.45, 0.9, 0.15], WOOD,
          {"kind": "dynamic", "density": 150, "friction": 0.4, "angular_damping": 0.8}, True,
          [(f"Hinge {'left' if side < 0 else 'right'}", [side * 0.45, 0, 0], UP,
            {"kind": "hinge", "to": f"Post {'left' if side < 0 else 'right'}", "low": -100, "high": 100})])
# A bridge between two blocks: planks, each hinged to the one before.
PLANKS = 9
for side in (-1, 1):
    add(f"Bridge end {1 if side < 0 else 2}", [-5 + side * 3.8, 0.0, 9], 1.0, 0, BRICK)
    for k in range(3):
        add(f"Stair {1 if side < 0 else 2}.{k + 1}", [-5 + side * (5.0 + k * 0.4), -0.25 - k * 0.25, 9], 1.0, 0, BRICK)
for k in range(PLANKS):
    x = -5 + (k - (PLANKS - 1) / 2) * 0.6
    joints = [(f"Plank joint {k + 1}", [-0.3, 0, 0], ALONG_Z,
               {"kind": "hinge", "to": f"Plank {k}" if k else "Bridge end 1"})]
    if k == PLANKS - 1:
        joints.append(("Plank joint last", [0.3, 0, 0], ALONG_Z, {"kind": "hinge", "to": "Bridge end 2"}))
    group(f"Plank {k + 1}", [round(x, 4), 0.76, 9], [0.24, 0.24, 0.96], WOOD, wood, True, joints)
# A wrecking ball on a chain, held back by nothing but sleep: hit it, and it swings into the wall.
LINKS, LEAN, HOOK = 6, 0.9, [0, 7.5, -10.5]
add("Hook", HOOK, 0.25, 0, STEEL)
at = lambda d: [HOOK[0], round(HOOK[1] - d * math.cos(LEAN), 4), round(HOOK[2] + d * math.sin(LEAN), 4)]
for k in range(LINKS):
    i = len(entities)
    add(f"Link {k + 1}", at(0.8 + k * 0.8), 0.18, 1, STEEL,
        {"kind": "dynamic", "mass": 15, "friction": 0.4, "asleep": True}, "sphere")
    entities.append({"name": f"Link joint {k + 1}", "parent": i, "visible": True, "rotation": [0, 0, 0, 1], "scale": 1,
                     "position": [0, 0, 0],
                     "joint": {"kind": "distance", "to": f"Link {k}" if k else "Hook"}})
i = len(entities)
add("Wrecking ball", at(0.8 * LINKS + 0.9), 0.7, 1, STEEL,
    {"kind": "dynamic", "mass": 600, "friction": 0.4, "asleep": True}, "sphere")
entities.append({"name": "Ball joint", "parent": i, "visible": True, "rotation": [0, 0, 0, 1], "scale": 1,
                 "position": [0, 0, 0], "joint": {"kind": "distance", "to": f"Link {LINKS}"}})
for k in range(24):     # thrown by the player, in turn; they wait out of sight, asleep
    add(f"Shot {k + 1}", [-20 + k * 0.7, -70, 0], 0.2, 1, STEEL,
        {"kind": "dynamic", "mass": 8, "friction": 0.4, "restitution": 0.3, "gravity": 1, "asleep": True},
        "sphere", components={"shot": {"speed": 22}})
q = lambda e: {**e}
entities.append(q({"name": "Start", "parent": -1, "visible": True, "position": [0, 0, 2],
                   "rotation": [0, 0, 0, 1], "scale": 1,
                   "components": {"walker": {"speed": 5, "strength": 600, "mass": 80}}}))
entities.append(q({"name": "Sun", "parent": -1, "visible": True, "position": [0, 12, 0],
                   "rotation": [0.2369, 0, -0.2106, 0.9484], "scale": 1,
                   "light": {"kind": "directional", "color": [1, 0.97, 0.92], "intensity": 2.7, "shadows": True}}))


def material(name, color, rough, metal=0):
    return {"name": name, "base_color": color + [1], "roughness": rough, "metallic": metal}


scene = {
    "version": 1,
    "assets": [{"kind": "builtin", "path": "cube", "bounds": [0, 0, 0, 1.7320508]},
               {"kind": "builtin", "path": "sphere", "bounds": [0, 0, 0, 1]}],
    "materials": [material("Floor", [0.42, 0.45, 0.48], 0.9), material("Wood", [0.62, 0.42, 0.22], 0.7),
                  material("Brick", [0.62, 0.22, 0.16], 0.8), material("Steel", [0.75, 0.77, 0.8], 0.3, 1),
                  material("Rubber", [0.12, 0.35, 0.6], 0.5)],
    "meshes": [{"asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1.7320508]},
               {"asset": 1, "asset_mesh": 0, "bounds": [0, 0, 0, 1]}],
    "entities": entities,
}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scenes", "tumble.lscene")
with open(out, "w", newline="\n") as f:
    head = {k: v for k, v in scene.items() if k != "entities"}
    text = json.dumps(head)[:-1] + ',\n"entities": [\n' + ",\n".join(json.dumps(e) for e in entities) + "\n]}\n"
    f.write(text)
print(len(entities), "entities")
