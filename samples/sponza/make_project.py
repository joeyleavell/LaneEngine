"""The Sponza showcase project: Sponza at night, lit by torches, lamps and spots.

  Sponza.lproject             the project (roots, cache, startup scene)
  scenes/night.lscene         the startup scene: the model, the night, the lights
  scenes/stress.lscene        the night plus about 3,200 lights, for stochastic lighting
  assets/models/Sponza.glb    from fetch_sponza.py (git-ignored)

Run fetch_sponza.py first: the scene's mesh and material tables come from the
model (one mesh per glTF primitive, its bounds and material). Lights are named
for what samples/sponza animates: "Torch ..." flicker, "Wisp" moves.

  python samples/sponza/fetch_sponza.py
  python samples/sponza/make_project.py
"""
import json, math, os, struct

root = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(root, "assets", "models", "Sponza.glb")


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    length, kind = struct.unpack_from("<II", data, 12)
    assert kind == 0x4E4F534A
    return json.loads(data[20:20 + length])


def text(rel, s):
    full = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def num(v):
    return ("%.5f" % v).rstrip("0").rstrip(".") if v != int(v) else str(int(v))


def vec(v):
    return "[" + ", ".join(num(x) for x in v) + "]"


def srgb(c):  # linear 0..1 -> the sRGB value the file keeps
    return [(12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055) for x in c]


def quat_toward(d):
    """The rotation that turns -Y onto d (scene.light_rotation_toward)."""
    l = math.sqrt(sum(x * x for x in d))
    b = [x / l for x in d]
    a = [0.0, -1.0, 0.0]
    dd = sum(x * y for x, y in zip(a, b))
    if dd < -0.999999:
        return [1.0, 0.0, 0.0, 0.0]
    c = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    q = c + [1.0 + dd]
    n = math.sqrt(sum(x * x for x in q))
    return [x / n for x in q]


gltf = read_glb(GLB)
acc = gltf["accessors"]
prims = gltf["meshes"][0]["primitives"]
scale = gltf["nodes"][0]["scale"][0]

meshes, part_material = [], []
lo_all, hi_all = [1e30] * 3, [-1e30] * 3
for p in prims:
    a = acc[p["attributes"]["POSITION"]]
    lo, hi = a["min"], a["max"]
    c = [(l + h) / 2 for l, h in zip(lo, hi)]
    r = math.sqrt(sum(((h - l) / 2) ** 2 for l, h in zip(lo, hi)))
    meshes.append('    { "asset": 0, "asset_mesh": %d, "bounds": %s }' % (len(meshes), vec(c + [r])))
    part_material.append(p["material"])
    lo_all = [min(x, y) for x, y in zip(lo_all, lo)]
    hi_all = [max(x, y) for x, y in zip(hi_all, hi)]
center = [(l + h) / 2 * scale for l, h in zip(lo_all, hi_all)]
radius = math.sqrt(sum(((h - l) / 2 * scale) ** 2 for l, h in zip(lo_all, hi_all)))

# Every material is the model's own (its textures come with the model).
materials = []
for k, m in enumerate(gltf["materials"]):
    pbr = m.get("pbrMetallicRoughness", {})
    materials.append(
        '    { "name": "mat_%d", "base_color": %s, "roughness": %s, "metallic": %s, "model": 0, "model_material": %d }'
        % (k, vec(pbr.get("baseColorFactor", [1, 1, 1, 1])), num(pbr.get("roughnessFactor", 1)),
           num(pbr.get("metallicFactor", 1)), k))

entities = []


def entity(name, parent, pos=(0, 0, 0), rot=(0, 0, 0, 1), scale=1.0, extra=""):
    entities.append('    { "name": "%s", "parent": %d, "visible": true, "position": %s, "rotation": %s, "scale": %s%s }'
                    % (name, parent, vec(pos), vec(rot), num(scale), extra))
    return len(entities) - 1


def light(name, parent, pos, kind, color, intensity, rng, shadows=True, toward=None, inner=0.35, outer=0.6):
    l = '"kind": "%s", "color": %s, "intensity": %s' % (kind, vec(color), num(intensity))
    if kind != "directional":
        l += ', "range": %s' % num(rng)
    if kind == "spot":
        l += ', "inner": %s, "outer": %s' % (num(inner), num(outer))
    l += ', "shadows": %s' % ("true" if shadows else "false")
    rot = quat_toward(toward) if toward else (0, 0, 0, 1)
    return entity(name, parent, pos, rot, 1.0, ',\n      "light": { %s }' % l)


model = entity("Sponza", -1)
for k in range(len(prims)):
    entity("part_%d" % k, model, scale=scale,
           extra=', "mesh": %d, "material": %d' % (k, part_material[k]))

# --- The lights -----------------------------------------------------------
# Sponza's courtyard runs along X (about -11.4 to 10.4) between two arcades:
# ground-floor columns at x = COLUMNS on z = -2.2 and z = 1.6, the first
# floor's gallery above them (floor at y = 3.3), the second floor at y = 7.3,
# and the sky above an open roof (y = 10.5).
COLUMNS = [-7.65, -4.95, -1.95, 0.95, 3.9, 6.7]
FLAME = [1.0, 0.52, 0.2]
LAMP = [1.0, 0.68, 0.38]
MOON = [0.55, 0.68, 1.0]

lights = entity("Lights", -1)
# Torches on the columns' courtyard faces, at head height.
for i, x in enumerate(COLUMNS):
    light("Torch S%d" % i, lights, (x, 1.95, -1.82), "point", FLAME, 2.4, 6.5)
    light("Torch N%d" % i, lights, (x, 1.95, 1.22), "point", FLAME, 2.4, 6.5)
# Lamps in the ground-floor arcades, behind the columns.
for i, x in enumerate([-6.3, -3.45, -0.5, 2.4, 5.3]):
    light("Arcade Lamp S%d" % i, lights, (x, 2.2, -3.9), "point", LAMP, 1.8, 5.0)
    light("Arcade Lamp N%d" % i, lights, (x, 2.2, 3.3), "point", LAMP, 1.8, 5.0)
# The first floor's gallery: warm lamps behind the curtains.
for i, x in enumerate([-6.3, -0.5, 5.3]):
    light("Gallery Lamp S%d" % i, lights, (x, 5.2, -3.9), "point", LAMP, 1.8, 6.0)
    light("Gallery Lamp N%d" % i, lights, (x, 5.2, 3.3), "point", LAMP, 1.8, 6.0)
# The second floor: dim lamps under its vaults, so the top of the courtyard is not a void.
for i, x in enumerate([-6.3, -0.5, 5.3]):
    light("Upper Lamp S%d" % i, lights, (x, 8.7, -2.9), "point", LAMP, 1.2, 5.0)
    light("Upper Lamp N%d" % i, lights, (x, 8.7, 2.3), "point", LAMP, 1.2, 5.0)
# Spots through the ground-floor arches, from the arcades across the courtyard floor.
for i, (x, z, dz) in enumerate([(-6.3, -4.6, 1), (-0.5, -4.6, 1), (5.3, -4.6, 1),
                                (-3.45, 4.0, -1), (2.4, 4.0, -1), (-6.3, 4.0, -1)]):
    light("Arch Spot %d" % i, lights, (x, 2.9, z), "spot", [1.0, 0.8, 0.55], 10.0, 11.0,
          toward=(0.0, -0.45, dz), inner=0.25, outer=0.45)
# The lion heads at both ends, lit from below.
light("Lion Spot W", lights, (-9.4, 0.3, -0.3), "spot", FLAME, 6.0, 6.0,
      toward=(-1.0, 0.75, 0.0), inner=0.3, outer=0.6)
light("Lion Spot E", lights, (8.4, 0.3, -0.3), "spot", FLAME, 6.0, 6.0,
      toward=(1.0, 0.75, 0.0), inner=0.3, outer=0.6)
# A will-o'-the-wisp circling the courtyard (samples/sponza moves it).
light("Wisp", lights, (6.4, 1.3, -0.3), "point", [0.45, 0.8, 1.0], 3.5, 6.0)
# The moon itself: low and dim, through the roof.
light("Moon", -1, (0, 12, 0), "directional", MOON, 0.55, 0, toward=(-0.35, -0.8, -0.45))

ambient = srgb([0.3, 0.42, 0.75])
environment = """  "environment": {
    "sun_toward": [0.35, 0.8, 0.45], "sun_color": %s, "sun_intensity": 0.55,
    "sky": [0.02, 0.03, 0.06], "ambient": %s, "ambient_intensity": 0.12, "exposure": 2.1,
    "bloom": 0.07, "tone_map": "aces", "environment_intensity": 0.1,
    "ao_radius": 1.2, "ao_strength": 1.0, "ao_thin_occluders": 0.45, "ao_power": 2.2,
    "ao_multibounce": true, "specular_occlusion": true, "taa": true, "temporal_ao": true,
    "shadows": true, "shadow_distance": 40, "split_lambda": 0.8, "shadow_back": 60,
    "sun_shadow_mode": "pcss", "shadow_softness": 0.02,
    "local_shadows": true, "local_shadow_max": 512, "local_shadow_scale": 1.0,
    "cluster_near": 0.5, "cluster_far": 80
  }""" % (vec(MOON), vec(ambient))

text("scenes/night.lscene", '{\n  "version": 1,\n%s,\n  "assets": [\n%s\n  ],\n  "materials": [\n%s\n  ],\n  "meshes": [\n%s\n  ],\n  "entities": [\n%s\n  ]\n}\n' % (
    environment,
    '    { "kind": "file", "path": "assets/models/Sponza.glb", "bounds": %s }' % vec(center + [radius]),
    ",\n".join(materials), ",\n".join(meshes), ",\n".join(entities)))

# --- The stress scene ------------------------------------------------------
# scenes/stress.lscene: the night scene plus about 3,200 lights, for working on
# stochastic local lights (4+4, Lighting.stochastic, on here). Deterministic
# (seeded). Each group stresses something:
#   String ...  fairy lights on wires across the courtyard, two levels: very
#               dense froxels of small, dim lights
#   Wash ...    coloured lights in the arcades and galleries, hues and
#               intensities spread wide (chroma noise, a heavy tail of dim ones)
#   Beam ...    narrow spots hanging from the galleries (cone importance), 32
#               shadowed
#   Hero ...    a few very bright shadowed lights among the many
#   Swarm ...   small lights samples/sponza flies around the courtyard (history
#               lag, moving sampled lights; static in the editor)
# The floors (material 9) are glossy.
import random
rng = random.Random(4096)
stress = list(entities)
base_count = len(stress)


def stress_light(name, pos, kind, color, intensity, rng_, shadows=False, toward=None, inner=0.35, outer=0.6):
    global entities
    keep = entities
    entities = stress
    light(name, stress_root, pos, kind, color, intensity, rng_, shadows, toward, inner, outer)
    entities = keep


def hue(h, s=0.85):
    h = (h % 1.0) * 6.0
    i = int(h)
    f = h - i
    p, q, t = 1 - s, 1 - s * f, 1 - s * (1 - f)
    return [(1, t, p), (q, 1, p), (p, 1, t), (p, q, 1), (t, p, 1), (1, p, q)][i % 6]


stress.append('    { "name": "Stress Lights", "parent": -1, "visible": true, "position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": 1 }')
stress_root = len(stress) - 1
BULBS = [[1.0, 0.75, 0.45], [1.0, 0.2, 0.15], [0.2, 1.0, 0.3], [0.25, 0.4, 1.0], [1.0, 0.6, 0.1]]
for level, (y, sag, n) in enumerate([(3.45, 0.8, 40), (7.45, 0.6, 30)]):
    for k in range(25):
        x = -8.0 + k * 0.62
        for b in range(n):
            t = b / (n - 1)
            z = -2.15 + t * 3.7
            yy = y - sag * 4.0 * t * (1.0 - t)
            stress_light("String %d-%d-%d" % (level, k, b), (x + rng.uniform(-0.05, 0.05), yy, z), "point",
                         BULBS[(k + b) % len(BULBS)], 0.04, 1.2)
for i in range(600):
    z = rng.choice([-3.9, 3.3]) + rng.uniform(-0.6, 0.6)
    y = rng.choice([rng.uniform(0.4, 3.0), rng.uniform(3.6, 6.6)])
    stress_light("Wash %d" % i, (rng.uniform(-10.2, 9.4), y, z), "point", hue(rng.random()),
                 math.exp(rng.uniform(math.log(0.02), math.log(0.6))), rng.uniform(2.5, 4.0))
for i in range(256):
    side = -1.95 if i % 2 == 0 else 1.45
    x = -8.2 + (i // 2) * (15.4 / 127)
    toward = (rng.uniform(-0.3, 0.3), -1.0, rng.uniform(-0.6, 0.6) - 0.3 * side)
    stress_light("Beam %d" % i, (x, 3.15, side), "spot", hue(rng.random(), 0.5), rng.uniform(1.0, 2.5),
                 rng.uniform(6.0, 8.0), shadows=i % 8 == 0, toward=toward,
                 inner=rng.uniform(0.05, 0.15), outer=rng.uniform(0.18, 0.35))
for i, x in enumerate([-7.0, -4.2, -1.4, 1.4, 4.2, 7.0]):
    stress_light("Hero %d" % i, (x, 1.1, -0.3 + (0.8 if i % 2 else -0.8)), "point", hue(i / 6.0, 0.35), 8.0,
                 10.0, shadows=True)
for i in range(512):
    stress_light("Swarm %d" % i, (rng.uniform(-8.0, 7.0), rng.uniform(0.5, 6.0), rng.uniform(-1.8, 1.4)),
                 "point", hue(0.35 + rng.uniform(-0.1, 0.15), 0.7), 0.15, 1.5)
stress_env = environment.replace('"cluster_near": 0.5, "cluster_far": 80',
                                 '"cluster_near": 0.5, "cluster_far": 80, "stochastic": true')
assert stress_env != environment
glossy = [m.replace('"roughness": 1,', '"roughness": 0.25,') if '"model_material": 9 ' in m + ' ' else m
          for m in materials]
assert glossy != materials
text("scenes/stress.lscene", '{\n  "version": 1,\n%s,\n  "assets": [\n%s\n  ],\n  "materials": [\n%s\n  ],\n  "meshes": [\n%s\n  ],\n  "entities": [\n%s\n  ]\n}\n' % (
    stress_env,
    '    { "kind": "file", "path": "assets/models/Sponza.glb", "bounds": %s }' % vec(center + [radius]),
    ",\n".join(glossy), ",\n".join(meshes), ",\n".join(stress)))
print("wrote scenes/stress.lscene -", sum(1 for e in stress if '"light"' in e), "lights")

text("Sponza.lproject", """{
  "version": 1,
  "name": "Sponza",
  "roots": ["assets/models", "scenes"],
  "cache": ".cache",
  "startup_scene": "scenes/night.lscene",
  "editor": {
    "sample_group": "Lighting",
    "layout": ".cache/editor_layout.txt"
  }
}
""")
print("wrote", root, "-", sum(1 for e in entities if '"light"' in e), "lights")
