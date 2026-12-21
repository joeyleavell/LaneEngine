"""The grey room: every piece of the cast and the set as a plain box of the right size (the
`slab` recipe), and the scene that plays with them. The art replaced it; it is kept as the
record of what the shooting was tuned in.

    python tools/grey.py            # writes .cache/grey (meshes) and .cache/grey.txt
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, ".."))
M = "assets/meshes/grey"
os.makedirs(M, exist_ok=True)
out = []


def cmd(command, **args):
    out.append({"id": len(out) + 1, "command": command, "args": args})


def slab(name, hx, hy, hz, x=0.0, y=0.0, z=0.0):
    json.dump({"version": 1, "recipe": "slab", "params": {"hx": hx, "hy": hy, "hz": hz, "x": x, "y": y, "z": z}},
              open(f"{M}/{name}.lproc", "w", newline="\n"), indent=2)


def entity(name, mesh=None, at=(0, 0, 0), rot=(0, 0, 0), parent=None, mat=None, scale=None):
    a = {"name": name, "position": list(at), "rotation": list(rot)}
    if mesh: a["mesh"] = f"{M}/{mesh}.glb"
    if parent: a["parent"] = parent
    if mat: a["material"] = f"assets/materials/{mat}.lmat"
    if scale: a["scale"] = scale
    cmd("create_entity", **a)


def box(name, center, half, layer=0):
    cmd("set_component", entity=name, component="collider",
        fields={"shape": "box", "center": list(center), "half": list(half), "layer": layer})


STYLES = [  # kind, mesh sizes (half x y z, offset), material
    (0, "needle", (.012, .012, .16), (0, 0, 0), "needle"), (1, "link", (.011, .011, .255), (0, 0, 0), "thread"),
    (2, "link", None, None, "thread_hot"), (4, "string", (.008, .008, .255), (0, 0, 0), "string"),
    (5, "blot", (.16, .16, .16), (0, 0, 0), "ink"), (6, "splat", (.45, .004, .45), (0, 0, 0), "ink"),
    (7, "rose", (.12, .05, .12), (0, 0, 0), "thread_hot"),
    (8, "confetti", (.05, .004, .035), (0, 0, 0), "white"), (9, "confetti", None, None, "grey_light"),
    (10, "confetti", None, None, "thread"), (11, "confetti", None, None, "ring"),
    (12, "heart", (.07, .07, .02), (0, 0, 0), "grey_dark"), (13, "heart", None, None, "thread_hot"),
    (14, "heart", None, None, "white"), (15, "puff", (.05, .05, .02), (0, 0, 0), "white"),
    (16, "torso", (.24, .31, .05), (0, .29, 0), "grey_light"), (17, "head", (.2, .22, .05), (0, .22, 0), "grey_light"),
    (18, "limb", (.06, .28, .04), (0, -.27, 0), "grey"), (19, "sabre", (.05, .62, .03), (0, -.6, 0), "grey_dark"),
    (20, "leg", (.08, .46, .04), (0, -.45, 0), "grey"),
    (21, "torso", None, None, "ink"), (22, "head", None, None, "grey_light"), (23, "limb", None, None, "ink"),
    (24, "sabre", None, None, "ink"), (25, "skirt", (.34, .46, .05), (0, -.46, 0), "ink"),
    (26, "bulk", (.42, .46, .08), (0, .44, 0), "grey"), (27, "head", None, None, "grey_light"),
    (28, "limb", None, None, "grey"), (29, "leg", None, None, "grey_dark"), (30, "button", (.7, .7, .05), (0, 0, 0), "grey_dark"),
    (31, "blade", (.03, .06, .5), (0, 0, -.2), "needle"), (32, "blade", None, None, "needle"),
    (33, "dummy", (.25, .9, .06), (0, .95, 0), "grey_light"),
    (36, "btorso", (1.0, 1.1, .15), (0, 1.0, 0), "grey_light"), (37, "bhead", (.75, .85, .15), (0, .85, 0), "grey_light"),
    (38, "barm", (.16, 1.0, .1), (0, -1.0, 0), "grey"), (39, "bhand", (.55, .6, .12), (0, -.3, 0), "grey_light"),
    (40, "bleg", (.22, 1.45, .12), (0, -1.45, 0), "grey"), (41, "bskirt", (1.6, .9, .16), (0, -.6, 0), "grey_dark"),
    (42, "cord", (.035, .035, .255), (0, 0, 0), "string"), (43, "cord", None, None, "thread_hot"),
] + [(44 + i, "patch", (.75, .75, .04), (0, 0, 0), m) for i, m in enumerate(["grey", "ring", "thread", "white", "ink", "grey_light", "grey_dark", "needle", "ring_hot"])] \
  + [(54 + i, "guest", (.4, .55, .12), (0, .55, 0), "grey_dark") for i in range(4)] \
  + [(3, "RING", None, None, "ring"), (58, "RING", None, None, "ring_hot"), (59, "RING", None, None, "ring")]

cmd("set_environment", environment={"sun_toward": [0.35, 0.8, 0.5], "sun_intensity": 2.0, "sky": [.25, .27, .3],
                                    "ambient_intensity": 0.7, "exposure": 1.0, "bloom": 0.08})
slab("floor", 16, .25, 11.5, 0, -.25, -1)
slab("wall", 16, 6, .2, 0, 6, 0)
slab("side", .2, 6, 11.5, 0, 6, -1)
entity("Stage", "floor"); box("Stage", (0, -.5, -1), (20, .5, 14))
entity("Back", "wall", (0, 0, -12.2)); box("Back", (0, 7, -.4), (18, 7, .5))
for s, n in ((-1, "Side left"), (1, "Side right")):
    entity(n, "side", (15.2 * s, 0, 0)); box(n, (.4 * s, 7, -1), (.5, 7, 14))
entity("Lip"); box("Lip", (0, 7, 9.3), (18, 7, .5), 1)
entity("House"); box("House", (0, 5, 28), (20, 10, .5), 2)
entity("Flies"); box("Flies", (0, 13.6, 8), (20, .5, 22), 2)
for i, p in enumerate([(-6, 0, -3), (5.5, 0, -5.5), (-10, 0, -8), (10.5, 0, -1)]):
    slab("post", .3, 4, .3, 0, 4, 0)
    entity(f"Tree {i+1}", "post", p); box(f"Tree {i+1}", (0, 7, 0), (.32, 7, .32), 3)
slab("block", 2, .5, 1.6, 0, .5, 0); slab("low", 1.4, .45, .3, 0, .45, 0)
entity("Hill", "block", (9, 0, -7.5)); box("Hill", (0, .5, 0), (2, .5, 1.6), 3)
entity("Low 1", "low", (-2, 0, -1)); box("Low 1", (0, .45, 0), (1.4, .45, .3), 3)
entity("Low 2", "low", (4, 0, 1.5), (0, 35, 0)); box("Low 2", (0, .45, 0), (1.4, .45, .3), 3)
entity("Player", None, (0, 0, 6.0)); cmd("set_component", entity="Player", component="player", fields={})
entity("Gun tuning", parent="Player"); cmd("set_component", entity="Gun tuning", component="needlegun", fields={})
entity("Gun feel", parent="Player"); cmd("set_component", entity="Gun feel", component="feel", fields={})
slab("gun", .035, .045, .17, 0, 0, -.15)
entity("Viewmodel", None, (0, 1.4, 5.5)); entity("Needle gun", "gun", parent="Viewmodel", mat="grey_dark")
entity("Styles", None, (0, -6, 0))
json.dump({"version": 1, "recipe": "ring", "params": {}}, open(f"{M}/RING.lproc", "w", newline="\n"))
for kind, mesh, half, off, mat in STYLES:
    if half: slab(mesh, *half, *off)
    entity(f"Style {kind}", mesh, (0, 0, 0), parent="Styles", mat=mat)
    cmd("set_component", entity=f"Style {kind}", component="style", fields={"kind": kind})
cmd("save_scene", path="scenes/theatre.lscene")
os.makedirs(".cache", exist_ok=True)
with open(".cache/grey.txt", "w") as f:
    for o in out: f.write(json.dumps(o) + "\n")
print(len(out), "requests")
