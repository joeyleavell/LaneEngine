import os
"""Writes everything about Seam Ripper that is laid out by numbers: the materials (.lmat), the
bakes to make (.lproc) and the requests that build scenes/theatre.lscene.

    python tools/stage.py                 # writes them, .cache/stage.txt and .cache/bakes.txt
    ../../../lane-out/procbake/procbake.exe . --build $(cat .cache/bakes.txt)
    python tools/editor_pipe.py run .cache/stage.txt
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, ".."))
MAT, MESH, SND = "assets/materials", "assets/meshes", "assets/sounds"
for d in (MAT, MESH, SND, ".cache"):
    os.makedirs(d, exist_ok=True)
bakes, out = [], []


def write(path, data):
    text = json.dumps(data, indent=2) + "\n"
    if os.path.exists(path) and open(path, encoding="utf-8").read() == text:
        return
    with open(path, "w", newline="\n") as f:
        f.write(text)


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [round(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4, 4) for x in c]


# --- surfaces ---------------------------------------------------------------
def lproc(path, recipe, params=None, **more):
    write(path, {"version": 1, "recipe": recipe, **more, "params": params or {}})
    bakes.append(path)


lproc(f"{MAT}/paper.lproc", "paper", size=512)
lproc(f"{MAT}/boards.lproc", "boards", size=1024)
lproc(f"{MAT}/cloth.lproc", "cloth", size=512)


def mat(name, color, on="paper", rough=1.0, metal=0.0, emit=None, power=0.0, normal=1.0):
    d = {"version": 1, "base_color": {"factor": srgb(color) + [1], "texture": f"{MAT}/{on}_color.png" if on else ""}}
    if on:
        d["normal"] = {"texture": f"{MAT}/{on}_n.png", "scale": normal}
        d["sampler"] = {"filter": "linear", "wrap_u": "repeat", "wrap_v": "repeat"}
    d["metal_rough"] = {"roughness": rough, "metalness": metal, "texture": ""}
    if emit:
        d["emissive"] = {"factor": srgb(emit), "intensity": power, "texture": ""}
    write(f"{MAT}/{name}.lmat", d)


P = 0.86
for name, color in dict(kraft="B98A57", cream="F3E6C8", red="C8232C", ink="1D1B2A", white="FBF7EC", blue="2F6FA8",
                        pine="1F4A3A", green="3F7D45", lime="8DB255", orange="E08A34", night="1B2550",
                        navy="17365F", aqua="4FB3BF", dusk="E8A79A", violet="4B3478", rose="C2476E").items():
    mat(name, color, rough=P)
mat("gold", "E5A93A", rough=0.42, metal=0.55)
mat("silver", "C9CFD8", rough=0.36, metal=0.6)
mat("velvet", "8E1220", on="cloth", rough=0.9)
mat("black", "1A141C", on="cloth", rough=0.95)
mat("wall", "4A1E2A", on="cloth", rough=0.95)
mat("gilt", "C98F2E", rough=0.38, metal=0.85)
mat("walnut", "9A6A45", on="boards", rough=0.5)
mat("guest_wine", "6B2436", on="cloth")
mat("guest_teal", "24545C", on="cloth")
mat("guest_plum", "46305F", on="cloth")
mat("guest_moss", "4C5A2C", on="cloth")
mat("enamel", "14161F", on="", rough=0.22)
mat("brass", "D9A441", on="paper", rough=0.28, metal=1.0, normal=0.35)
mat("steel", "D5D9E0", on="", rough=0.22, metal=1.0)
mat("wet_ink", "05060C", on="", rough=0.08)
mat("cord", "D9CDB0", on="", rough=0.8, emit="D9CDB0", power=0.12)
mat("thread", "D3121C", on="", rough=0.6, emit="FF1A22", power=0.55)
mat("thread_hot", "FF5A3C", on="", rough=0.5, emit="FF3A1E", power=9.0)
mat("glow", "FFE3AE", on="", rough=0.8, emit="FFC46B", power=7.0)
mat("ring", "FFC64A", on="", rough=0.8, emit="FFB02E", power=1.4)

# --- meshes -----------------------------------------------------------------
STYLE = {}
for k in list(range(16, 34)) + list(range(36, 42)):
    STYLE[k] = f"cast_{k}"
    lproc(f"{MESH}/cast_{k}.lproc", "cast", {"piece": k})
for k in list(range(0, 16)) + [42, 43, 58, 59]:
    STYLE[k] = f"prop_{k}"
    lproc(f"{MESH}/prop_{k}.lproc", "prop", {"piece": k})
for k in range(44, 53):
    STYLE[k] = f"patch_{k}"
    lproc(f"{MESH}/patch_{k}.lproc", "patch", {"piece": k})
for k in range(54, 58):
    STYLE[k] = f"guest_{k}"
    lproc(f"{MESH}/guest_{k}.lproc", "guest", {"piece": k})
lproc(f"{MESH}/needle_gun.lproc", "gun")


def pieces(recipe, names):
    for i, n in enumerate(names):
        lproc(f"{MESH}/{n}.lproc", recipe, {"piece": i})


pieces("theatre", ["stage", "arch", "curtain_left", "curtain_right", "valance", "leg", "border", "footlights",
                   "house", "seats", "chandelier", "lamp", "shell"])
pieces("wood", ["wood_back", "tree", "fir", "mound", "hedge", "wood_wing", "mushrooms", "garland"])
pieces("sea", ["sea_back", "sea_wave", "ship", "sea_rock", "sea_wing", "cloud", "fish"])
pieces("palace", ["palace_back", "column", "balustrade", "palace_wing", "stars"])


# --- the scene --------------------------------------------------------------
def cmd(command, **args):
    out.append({"id": len(out) + 1, "command": command, "args": args})


def entity(name, mesh=None, at=(0, 0, 0), rot=(0, 0, 0), parent=None, scale=None):
    a = {"name": name, "position": [round(v, 3) for v in at], "rotation": list(rot)}
    if mesh: a["mesh"] = f"{MESH}/{mesh}.glb"
    if parent: a["parent"] = parent
    if scale: a["scale"] = scale
    cmd("create_entity", **a)
    return name


def component(name, key, **fields):
    cmd("set_component", entity=name, component=key, fields=fields)


def solid(name, center, half, layer=0):
    component(name, "collider", shape="box", center=list(center), half=list(half), layer=layer)


def light(name, kind, color, intensity, reach=None, at=None, parent=None, aim=None, cone=None, shadows=None):
    entity(name, None, at or (0, 0, 0), aim or (0, 0, 0), parent)
    a = {"entity": name, "type": kind, "color": srgb(color), "intensity": intensity}
    if reach: a["range"] = reach
    if cone: a["inner_degrees"], a["outer_degrees"] = cone
    if shadows is not None: a["shadows"] = shadows
    cmd("set_light", **a)


exec(open("tools/layout.py", encoding="utf-8").read()) if os.path.exists("tools/layout.py") else None
open(".cache/stage.txt", "w", newline="\n").write("".join(json.dumps(o) + "\n" for o in out))
# --- sounds -----------------------------------------------------------------
os.makedirs("assets/sounds", exist_ok=True)


def sound(name, recipe=None, seed=1, **params):
    lproc(f"assets/sounds/{name}.lproc", recipe or name, params, seed=seed)


sound("shot", length=0.34); sound("shot_b", "shot", 2, length=0.34, pitch=1.06); sound("dry", length=0.12)
sound("pull", length=0.36); sound("caught", length=0.16); sound("stick", length=0.24); sound("pierce", length=0.16)
sound("head", length=0.4); sound("shears", length=0.34); sound("burst", length=0.75); sound("clank", length=0.35)
sound("twang", length=0.8); sound("torn", length=0.9); sound("snip", length=0.4); sound("told", length=0.42)
sound("swing", "swish", length=0.26); sound("jump", "swish", 2, length=0.2, pitch=0.7); sound("step", "boards_knock", length=0.16, body=0.6)
sound("thump", "boards_knock", 2, length=0.24, pitch=0.75, body=1.6); sound("land", "boards_knock", 3, length=0.2, pitch=1.4)
sound("gulp", length=0.18); sound("slap", length=0.32); sound("hurt", length=0.4); sound("zip", length=0.32)
sound("bouquet", length=1.4); sound("heal", length=1.2); sound("choose", length=1.7); sound("roll", length=1.3)
sound("applause", length=2.6); sound("ovation", "applause", 5, length=5.0, body=1.6); sound("drapes", length=2.0)
sound("sewn", length=1.1); sound("death", length=1.8); sound("slam", length=1.2); sound("crash", length=2.4)
for name, bpm in (("march", 134), ("shanty", 184), ("tarantella", 150)):
    sound(f"{name}_ground", name, bpm=bpm, stem=0); sound(f"{name}_parade", name, bpm=bpm, stem=1)
sound("waltz", bpm=112); sound("fanfare", bpm=126)

open(".cache/bakes.txt", "w", newline="\n").write("\n".join(bakes) + "\n")
print(len(bakes), "bakes,", len(out), "requests")
