"""Writes the frost sample: assets/frost.glb and scenes/frost.lscene.

A sheer silk cloth (light through it, glTF's diffuse transmission), a frosted pane and a clear one stand side by side, with things just
behind each (a sphere, a rod touching the cloth) and a lit wall far behind, and a pillar in
front of the frosted pane (no halo may show around it). The cloth's frost is glTF extras
(blended cloth has no standard value); the panes' comes from transmission with roughness.
"""
import json
from math import cos, sin, pi, sqrt
from pathlib import Path
from struct import pack

ROOT = Path(__file__).resolve().parent
blob = bytearray()
views, accessors, primitives = [], [], []
meshes, materials, entities = [], [], []
gltf_materials = [dict(name="Neutral")]


def accessor(rows, indices=False):
    offset = len(blob)
    if indices:
        blob.extend(pack(f"<{len(rows)}I", *rows))
    else:
        for row in rows:
            blob.extend(pack("<3f", *row))
    views.append(dict(buffer=0, byteOffset=offset, byteLength=len(blob) - offset))
    acc = dict(bufferView=len(views) - 1, count=len(rows), type="SCALAR" if indices else "VEC3",
               componentType=5125 if indices else 5126)
    if not indices:
        acc.update(min=list(map(min, zip(*rows))), max=list(map(max, zip(*rows))))
    accessors.append(acc)
    return len(accessors) - 1


def mesh(points, normals, indices, gm=0):
    attrs = dict(POSITION=accessor(points), NORMAL=accessor(normals))
    primitives.append(dict(attributes=attrs, indices=accessor(indices, True), material=gm))
    radius = max(sqrt(sum(c * c for c in p)) for p in points)
    meshes.append(dict(asset=0, asset_mesh=len(meshes), bounds=[0, 0, 0, round(radius, 6)]))
    return len(meshes) - 1


def box(size, gm=0):
    points, normals, indices = [], [], []
    for axis in range(3):
        for side in (-1, 1):
            base = len(points)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0] * 3
                p[axis], p[(axis + 1) % 3], p[(axis + 2) % 3] = side, u * side, v
                points.append([a * b * 0.5 for a, b in zip(p, size)])
                normals.append([side if i == axis else 0 for i in range(3)])
            indices.extend(base + i for i in (0, 1, 2, 0, 2, 3))
    return mesh(points, normals, indices, gm)


def sphere(gm=0, rings=32, segments=64):
    points, normals, indices = [], [], []
    for j in range(rings + 1):
        t = pi * j / rings
        for i in range(segments):
            a = 2 * pi * i / segments
            n = (sin(t) * cos(a), -cos(t), sin(t) * sin(a))
            points.append(n)
            normals.append(n)
            if j:
                p, q = (j - 1) * segments + i, (j - 1) * segments + (i + 1) % segments
                indices.extend((p, p + segments, q, q, p + segments, q + segments))
    return mesh(points, normals, indices, gm)


def quad(width, height, gm):
    pts = [(x * width / 2, y * height / 2, 0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return mesh(pts, [(0, 0, 1)] * 4, [0, 1, 2, 0, 2, 3], gm)


def material(name, rgb, rough, metal=0.0, glow=0.0, see=None):
    """`see`: a glTF material of its own (glow, blend, transmission); else a scene material."""
    mat = dict(name=name, base_color=[*rgb, 1], roughness=rough, metallic=metal)
    if glow or see is not None:
        g = dict(name=name)
        if glow:
            g.update(emissiveFactor=rgb,
                     extensions={"KHR_materials_emissive_strength": {"emissiveStrength": glow}})
        if see is not None:
            g.update(see)
            mat["base_color"] = g["pbrMetallicRoughness"]["baseColorFactor"]
        mat.update(model=0, model_material=len(gltf_materials))
        gltf_materials.append(g)
    materials.append(mat)
    return len(materials) - 1


def gm_of(mat):
    return materials[mat].get("model_material", 0)


def node(name, pos=(0, 0, 0), **fields):
    entities.append(dict(name=name, parent=-1, position=[round(x, 5) for x in pos], **fields))
    return len(entities) - 1


def place(name, shape, mat, pos, scale=1, rot=(0, 0, 0, 1)):
    return node(name, pos, rotation=rot, scale=scale, mesh=shape, material=mat)


def light(name, pos, color, power, reach, shadow=True):
    node(name, pos, light=dict(kind="point", color=color, intensity=power, range=reach,
                               shadows=shadow))


floor = material("Slate", [0.09, 0.09, 0.1], 0.6)
wall = material("Plaster", [0.55, 0.52, 0.48], 0.9)
copper = material("Copper", [1, 0.38, 0.18], 0.25, 1)
porcelain = material("Porcelain", [0.85, 0.81, 0.69], 0.3)
teal = material("Teal", [0.05, 0.35, 0.4], 0.5)
brass = material("Brass", [0.9, 0.6, 0.25], 0.3, 1)
warm = material("Warm lamp", [1, 0.55, 0.2], 0.4, glow=6)
cool = material("Cool lamp", [0.35, 0.7, 1], 0.4, glow=5)
silk = material("Silk", [0.85, 0.22, 0.18], 0.45, see=dict(
    doubleSided=True, alphaMode="BLEND",
    pbrMetallicRoughness=dict(baseColorFactor=[0.85, 0.22, 0.18, 0.55], metallicFactor=0,
                              roughnessFactor=0.45),
    extensions={"KHR_materials_diffuse_transmission": {"diffuseTransmissionFactor": 0.6}},
    extras=dict(frost=0.7)))
frosted = material("Frosted glass", [0.92, 0.96, 1], 0.8, see=dict(
    doubleSided=True,
    pbrMetallicRoughness=dict(baseColorFactor=[0.92, 0.96, 1, 1], metallicFactor=0,
                              roughnessFactor=0.8),
    extensions={"KHR_materials_transmission": {"transmissionFactor": 0.95}}))
clear = material("Clear glass", [0.92, 0.96, 1], 0.05, see=dict(
    doubleSided=True,
    pbrMetallicRoughness=dict(baseColorFactor=[0.92, 0.96, 1, 1], metallicFactor=0,
                              roughnessFactor=0.05),
    extensions={"KHR_materials_transmission": {"transmissionFactor": 0.95}}))

ball = sphere()
place("Floor", box((14, 0.2, 22)), floor, (0, -0.1, -6))
place("Far wall", box((14, 6, 0.3)), wall, (0, 3, -14))
# the far wall's lamps: bright shapes to blur
for i in range(7):
    x = -6 + 2 * i
    lamp = warm if i % 2 else cool
    place(f"Wall lamp {i + 1}", box((0.25, 3.2, 0.1), gm_of(lamp)), lamp, (x, 2.4, -13.8))
    place(f"Far sphere {i + 1}", ball, porcelain if i % 2 else teal, (x + 0.6, 0.6, -10), 0.6)

stands = [(-2.6, silk, "Silk cloth"), (0, frosted, "Frosted pane"), (2.6, clear, "Clear pane")]
for x, mat, name in stands:
    place(name, quad(2.0, 2.4, gm_of(mat)), mat, (x, 1.4, 0))
    place(f"{name}: frame", box((2.1, 0.06, 0.06)), brass, (x, 2.62, 0))
    # just behind: a sphere a hand's width back, a copper one an arm's length back
    place(f"{name}: near sphere", ball, porcelain, (x - 0.45, 0.85, -0.18), 0.16)
    place(f"{name}: far sphere", ball, copper, (x + 0.4, 1.2, -1.6), 0.35)
# an arm touching the cloth from behind, a pillar in front of the frosted pane
place("Rod touching the cloth", box((0.06, 1.2, 0.06)), brass, (-2.3, 1.6, -0.04))
place("Pillar in front", box((0.18, 2.6, 0.18)), teal, (0.35, 1.3, 0.9))

light("Key", (0, 3.2, 3), [1, 0.92, 0.82], 30, 14)
light("Behind", (0, 2.5, -4), [0.9, 0.95, 1], 22, 12)

environment = dict(sun_intensity=0, shadows=False, local_shadows=True, cluster_near=0.2,
                   cluster_far=48, environment_intensity=0.25, ambient_intensity=0.5,
                   ambient=[0.76, 0.84, 1], sky=[0.02, 0.025, 0.04], exposure=1.0, bloom=0.06,
                   ao=True, aa="smaa", taa=True, temporal_ao=True)
assets = [dict(kind="file", path="assets/frost.glb", bounds=[0, 0, 0, 16])]
scene = dict(version=1, environment=environment, assets=assets, materials=materials,
             meshes=meshes, entities=entities)
lines = []
for key, value in scene.items():
    if isinstance(value, list):
        text = "[\n    " + ",\n    ".join(map(json.dumps, value)) + "\n  ]"
    else:
        text = json.dumps(value)
    lines.append(f'  "{key}": {text}')
(ROOT / "scenes/frost.lscene").write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf8")

doc = dict(asset={"version": "2.0"}, scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
           meshes=[dict(primitives=primitives)], materials=gltf_materials,
           extensionsUsed=["KHR_materials_emissive_strength", "KHR_materials_transmission",
                           "KHR_materials_diffuse_transmission"],
           buffers=[dict(byteLength=len(blob))], bufferViews=views, accessors=accessors)
header = json.dumps(doc, separators=(",", ":")).encode()
header += b" " * (-len(header) % 4)
chunks = pack("<I4s", len(header), b"JSON") + header + pack("<I4s", len(blob), b"BIN\0") + blob
(ROOT / "assets/frost.glb").write_bytes(pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)
print("wrote", ROOT / "assets/frost.glb", "and", ROOT / "scenes/frost.lscene")
