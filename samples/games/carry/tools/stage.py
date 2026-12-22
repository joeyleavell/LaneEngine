"""Writes everything about Carry the Day that is laid out by numbers: the materials (.lmat), the
bakes to make (.lproc) and the requests that build scenes/mountain.lscene.

    python tools/stage.py                 # writes them, .cache/stage.txt and .cache/bakes.txt
    python tools/bake.py                  # makes the bakes
    python tools/editor_pipe.py run .cache/stage.txt      # lays the scene out and saves it
"""
import json, math, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, ".."))
MAT, MESH, SND, FX = "assets/materials", "assets/meshes", "assets/sounds", "assets/effects"
for d in (MAT, MESH, SND, FX, ".cache"):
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


def lproc(path, recipe, params=None, **more):
    write(path, {"version": 1, "recipe": recipe, **more, "params": params or {}})
    bakes.append(path)


# --- surfaces -----------------------------------------------------------------------------
lproc(f"{MAT}/grain.lproc", "grain", {"wood": 0.0}, size=512)
lproc(f"{MAT}/plank.lproc", "grain", {"wood": 1.0, "rough": 0.8}, size=512, seed=3)
lproc(f"{MAT}/land.lproc", "land_map", {}, size=1024, device="cpu")


def mat(name, color, on="grain", rough=1.0, metal=0.0, normal=1.0):
    d = {"version": 1, "base_color": {"factor": srgb(color) + [1], "texture": f"{MAT}/{on}_color.png"}}
    d["normal"] = {"texture": f"{MAT}/{on}_n.png", "scale": normal}
    d["sampler"] = {"filter": "linear", "wrap_u": "repeat", "wrap_v": "repeat"}
    d["metal_rough"] = {"roughness": rough, "metalness": metal, "texture": ""}
    write(f"{MAT}/{name}.lmat", d)


mat("rock", "8E857B", rough=0.95, normal=1.6)
mat("stone", "A1968A", rough=0.95, normal=1.4)
mat("slate", "4D525C", rough=0.7, normal=1.2)
mat("wood", "7A5C42", on="plank", rough=0.9)
mat("iron", "33322F", rough=0.6, metal=0.7)
mat("lime", "D8CDB8", rough=0.95, normal=0.8)
mat("dark", "14100D", rough=0.9)
mat("brass", "D9A441", rough=0.33, metal=1.0, normal=0.4)
mat("paint", "A63E2A", on="plank", rough=0.75)

# --- meshes -------------------------------------------------------------------------------
lproc(f"{MESH}/ground.lproc", "ground", {"far": 0})
lproc(f"{MESH}/ground_far.lproc", "ground", {"far": 1})
for k in range(5): lproc(f"{MESH}/tuft_{k}.lproc", "tuft", {"piece": k})
for k in range(4): lproc(f"{MESH}/pine_{k}.lproc", "pine", {"piece": k})
lproc(f"{MESH}/leaf.lproc", "sunleaf", {"piece": 0})
lproc(f"{MESH}/stalk.lproc", "sunleaf", {"piece": 1})
lproc(f"{MESH}/stars.lproc", "stars")
for k, (tall, seed) in enumerate([(0.62, 1), (0.85, 5), (1.25, 9), (0.5, 14)]):
    lproc(f"{MESH}/rock_{k}.lproc", "rock", {"size": 1.0, "tall": tall}, seed=seed)
for k, (tall, ring) in enumerate([(3.7, 1.0), (2.9, 0.0), (3.2, 0.0), (2.2, 0.0)]):
    lproc(f"{MESH}/menhir_{k}.lproc", "menhir", {"tall": tall, "ring": ring}, seed=k + 2)
MADE = ["shrine", "house", "hut", "boat", "jetty", "beacon", "cairn_a", "cairn_b", "lantern", "staff", "sea", "tarn", "pane", "hut_pane", "flame"]
for k, n in enumerate(MADE): lproc(f"{MESH}/{n}.lproc", "made", {"piece": k})


# --- sounds -------------------------------------------------------------------------------
def sound(name, recipe=None, seed=1, **params): lproc(f"{SND}/{name}.lproc", recipe or name, params, seed=seed)


sound("step", length=0.22); sound("step_leaf", "step", 2, length=0.24, pitch=1.5, body=0.5, bright=0.5)
sound("step_ice", "step", 3, length=0.2, pitch=1.9, body=0.4, bright=1.3); sound("land", "step", 4, length=0.4, pitch=0.6, body=1.8)
sound("give", "pour", length=2.6); sound("lit", "pour", 5, length=1.6, pitch=1.5, bright=1.6); sound("raise", "pour", 7, length=0.9, pitch=1.0, body=0.4)
sound("wake", "pour", 8, length=2.2, pitch=0.75); sound("flare", "pour", 9, length=5.0, pitch=0.5, body=1.6)
sound("refuse", "struck", length=0.5, pitch=0.5, body=0.4, bright=0.1); sound("bell", "struck", length=2.6, pitch=2.0, bright=1.3)
sound("note", "struck", length=4.0, bright=0.6); sound("ice", "struck", 3, length=1.6, pitch=3.3, body=0.5, bright=1.8)
sound("leaf", length=1.1); sound("page", length=0.4); sound("dark", length=3.2)
sound("wind", length=12.0); sound("sea", length=15.0); sound("night", length=12.0)
for k, n in enumerate(["ground", "steps", "tune", "high"]): sound("music_" + n, "music", stem=k)
sound("dawn", bpm=66)

open(".cache/bakes.txt", "w").write("\n".join(bakes))

# --- particles ----------------------------------------------------------------------------
def fade(*rows): return [dict(zip(("at", "color", "opacity", "size"), r)) for r in rows]


write(f"{FX}/beacon.lfx", {"version": 1, "layers": [
    {"rate": 90, "shape": "disc", "radius": 0.55, "direction": [0, 1, 0], "spread": 9, "speed": [1.6, 3.4], "life": [0.5, 1.2],
     "gravity": [0, 1.5, 0], "drag": 0.5, "curl": 3.0, "curl_scale": 0.9, "curl_speed": 0.6, "size": [0.7, 1.2], "rotation": [0, 360],
     "spin": [-50, 50], "additive": 0.9, "lit": 0,
     "over_life": fade((0, [5, 2.6, 0.8], 0, 0.6), (0.15, [4, 1.9, 0.45], 0.5, 1), (0.6, [3, 0.8, 0.1], 0.3, 0.7), (1, [0.8, 0.1, 0.01], 0, 0.2))},
    {"rate": 26, "shape": "disc", "radius": 0.5, "spread": 24, "speed": [2, 5], "life": [1.5, 3.5], "drag": 0.4, "wind": [0.6, 0.9, 0.2],
     "curl": 5, "curl_scale": 0.6, "size": [0.03, 0.06], "stretch": 0.02, "additive": 1, "lit": 0,
     "over_life": fade((0, [30, 11, 2], 1, 1), (1, [8, 1, 0.1], 0, 1))}]})
write(f"{FX}/sparks.lfx", {"version": 1, "layers": [
    {"burst": 70, "shape": "sphere", "radius": 0.1, "direction": [0, 1, 0], "spread": 180, "speed": [0.5, 2.6], "life": [0.7, 2.2], "drag": 1.6,
     "gravity": [0, 0.25, 0], "curl": 1.5, "curl_scale": 1.2, "size": [0.012, 0.03], "additive": 1, "lit": 0,
     "over_life": fade((0, [26, 13, 3.5], 1, 1), (1, [12, 3, 0.4], 0, 0.5))}]})
write(f"{FX}/fireflies.lfx", {"version": 1, "layers": [
    {"rate": 7, "shape": "box", "extent": [14, 1.4, 14], "direction": [0, 1, 0], "spread": 180, "speed": [0.05, 0.3], "life": [3, 6],
     "drag": 0.3, "curl": 0.7, "curl_scale": 0.35, "curl_speed": 0.3, "size": [0.02, 0.035], "additive": 1, "lit": 0,
     "over_life": fade((0, [4, 9, 6], 0, 1), (0.25, [5, 11, 7], 1, 1), (0.6, [4, 9, 6], 0.4, 1), (1, [3, 8, 6], 0, 1))}]})


# --- the requests layout.py makes ---------------------------------------------------------
def cmd(command, **args): out.append({"id": len(out) + 1, "command": command, "args": args})


def ground(points):
    """The land's height under each (x, z), from tools/survey."""
    exe = os.path.join("lane-out", "survey", "survey.exe")
    text = subprocess.run([exe] + [str(v) for p in points for v in p], capture_output=True, text=True, check=True).stdout
    return [float(l.split()[1]) for l in text.splitlines()]


def entity(name, mesh=None, at=(0, 0, 0), yaw=0, parent=None, scale=None, part=None, hidden=False):
    a = {"name": name, "position": [round(v, 3) for v in at], "rotation": [0, yaw, 0]}
    if mesh: a["mesh"] = mesh if mesh in ("cube", "sphere") else f"assets/{'figure' if mesh == 'carrier' else 'meshes'}/{mesh}.glb"
    if parent: a["parent"] = parent
    if scale: a["scale"] = scale
    cmd("create_entity", **a)
    if part is not None: cmd("set_component", entity=name, component="part", fields={"part": part})
    if hidden: cmd("set_visible", entity=name, visible=False)
    return name


def paint(name, *surfaces):
    """A surface material for each mesh of an entity, the last for all that are left (editor_pipe.py runs it)."""
    cmd("paint", entity=name, surfaces=list(surfaces))


if __name__ == "__main__":
    layout = os.path.join(HERE, "layout.py")
    if os.path.exists(layout):
        exec(compile(open(layout, encoding="utf-8").read(), layout, "exec"))
        with open(".cache/stage.txt", "w") as f:
            f.write("\n".join(json.dumps(r) for r in out) + "\n")
    print(f"{len(bakes)} bakes, {len(out)} requests")
