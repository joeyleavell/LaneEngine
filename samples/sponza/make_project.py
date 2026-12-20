"""The Sponza showcase project: Sponza at night, lit by torches, lamps and spots.

  Sponza.lproject             the project (roots, cache, startup scene)
  scenes/night.lscene         the startup scene: the model, the night, the lights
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

text("Sponza.lproject", """{
  "version": 1,
  "name": "Sponza",
  "roots": ["assets/models", "scenes"],
  "cache": ".cache",
  "startup_scene": "scenes/night.lscene",
  "editor": {
    "layout": ".cache/editor_layout.txt"
  }
}
""")
print("wrote", root, "-", sum(1 for e in entities if '"light"' in e), "lights")
