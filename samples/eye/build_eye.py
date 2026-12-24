"""Writes the eye sample: assets/eye.glb and scenes/eye.lscene.

Three eyeballs (24 mm wide, shown ten times that), their fronts mapped flat along the way they look (+z, the UV's center
the iris's), each an eye material from its glTF extras (eng.render's data.Eye): a blue one
looking ahead, a brown one turned aside, and a gold one whose iris glows. A dark wall stands
behind them and a lamp lights them from above and to the left, another from the right.
"""
import io
import json
import random
from math import atan2, cos, sin, pi, sqrt
from pathlib import Path
from struct import pack

from PIL import Image

ROOT = Path(__file__).resolve().parent
blob = bytearray()
views, accessors, primitives = [], [], []
meshes, materials, entities = [], [], []
gltf_materials = [dict(name="Neutral")]


def accessor(rows, kind):
    offset = len(blob)
    if kind == "SCALAR":
        blob.extend(pack(f"<{len(rows)}I", *rows))
    else:
        for row in rows:
            blob.extend(pack(f"<{len(row)}f", *row))
    views.append(dict(buffer=0, byteOffset=offset, byteLength=len(blob) - offset))
    acc = dict(bufferView=len(views) - 1, count=len(rows), type=kind,
               componentType=5125 if kind == "SCALAR" else 5126)
    if kind == "VEC3":
        acc.update(min=list(map(min, zip(*rows))), max=list(map(max, zip(*rows))))
    accessors.append(acc)
    return len(accessors) - 1


def mesh(points, normals, uvs, indices, gm=0):
    attrs = dict(POSITION=accessor(points, "VEC3"), NORMAL=accessor(normals, "VEC3"))
    if uvs:
        attrs["TEXCOORD_0"] = accessor(uvs, "VEC2")
    primitives.append(dict(attributes=attrs, indices=accessor(indices, "SCALAR"), material=gm))
    radius = max(sqrt(sum(c * c for c in p)) for p in points)
    meshes.append(dict(asset=0, asset_mesh=len(meshes), bounds=[0, 0, 0, round(radius, 6)]))
    return len(meshes) - 1


def ball(gm, rings=40, segments=80):
    """A sphere of radius 1 looking along +z, its UV the front mapped flat: u = 0.5 + x / 2,
    v = 0.5 - y / 2 (glTF's v runs down)."""
    points, normals, uvs, indices = [], [], [], []
    for j in range(rings + 1):
        t = pi * j / rings   # from the front (+z) to the back
        for i in range(segments + 1):
            a = 2 * pi * i / segments
            n = (sin(t) * cos(a), sin(t) * sin(a), cos(t))
            points.append(n)
            normals.append(n)
            uvs.append((0.5 + n[0] * 0.5, 0.5 - n[1] * 0.5))
            if j:
                p, q = (j - 1) * (segments + 1) + i, (j - 1) * (segments + 1) + i + 1
                if i < segments:
                    indices.extend((p, p + segments + 1, q, q, p + segments + 1, q + segments + 1))
    return mesh(points, normals, uvs, indices, gm)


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
    return mesh(points, normals, None, indices, gm)


images, textures = [], []


def painted_eye(size=512, iris=0.25, pupil=0.3):
    """A painted eye, as a head's texture would be: the white, a green iris `iris` UV wide with
    streaks, and a pupil `pupil` of the iris's radius. Returns its glTF texture index."""
    rng = random.Random(7)
    streaks = [rng.uniform(0.75, 1.2) for _ in range(180)]
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            u, v = (x + 0.5) / size - 0.5, (y + 0.5) / size - 0.5
            r = sqrt(u * u + v * v) / iris
            if r < pupil:
                c = (8, 8, 10)
            elif r < 1.0:
                k = streaks[int((atan2(v, u) + pi) / (2 * pi) * 180) % 180]
                t = (r - pupil) / (1 - pupil)
                c = tuple(int(min(255, ch * k * (1.15 - 0.5 * t))) for ch in (70, 130, 60))
            else:
                pink = min(1.0, max(0.0, (sqrt(u * u + v * v) - 0.38) / 0.12))
                c = (int(235 - 10 * pink), int(228 - 40 * pink), int(220 - 40 * pink))
            px[x, y] = c
    data = io.BytesIO()
    img.save(data, "PNG")
    offset = len(blob)
    blob.extend(data.getvalue())
    blob.extend(b"\0" * (-len(blob) % 4))
    views.append(dict(buffer=0, byteOffset=offset, byteLength=len(data.getvalue())))
    images.append(dict(bufferView=len(views) - 1, mimeType="image/png"))
    textures.append(dict(source=len(images) - 1))
    return len(textures) - 1


def material(name, rgb, rough, eye=None, texture=None):
    """`eye`: an eye material of the glTF's own (its extras.eye); else a scene material."""
    mat = dict(name=name, base_color=[*rgb, 1], roughness=rough, metallic=0.0)
    if eye is not None:
        g = dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[*rgb, 1],
                 metallicFactor=0, roughnessFactor=rough), extras=dict(eye=eye))
        if texture is not None:
            g["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=texture)
        mat.update(model=0, model_material=len(gltf_materials))
        gltf_materials.append(g)
    materials.append(mat)
    return len(materials) - 1


def node(name, pos=(0, 0, 0), **fields):
    entities.append(dict(name=name, parent=-1, position=[round(x, 5) for x in pos], **fields))
    return len(entities) - 1


def place(name, shape, mat, pos, scale=1, rot=(0, 0, 0, 1)):
    return node(name, pos, rotation=rot, scale=scale, mesh=shape, material=mat)


def light(name, pos, color, power, reach, shadow=True):
    node(name, pos, light=dict(kind="point", color=color, intensity=power, range=reach,
                               shadows=shadow))


def turned(yaw_deg, pitch_deg=0.0):
    """A quaternion: yaw about y, then pitch about x."""
    y, p = yaw_deg * pi / 360, pitch_deg * pi / 360
    cy, sy, cp, sp = cos(y), sin(y), cos(p), sin(p)
    return [round(v, 6) for v in (cy * sp, sy * cp, -sy * sp, cy * cp)]


WHITE = [0.82, 0.78, 0.74]
wall = material("Wall", [0.16, 0.12, 0.1], 0.8)
blue = material("Blue eye", WHITE, 0.4, eye=dict(iris_color=[0.12, 0.3, 0.55], pupil=0.32))
brown = material("Brown eye", WHITE, 0.4, eye=dict(iris_color=[0.28, 0.14, 0.06], pupil=0.42))
gold = material("Gold eye", WHITE, 0.4, eye=dict(iris_color=[0.9, 0.6, 0.12], pupil=0.2,
                                                 glow=4.0, ring=0.8))
# painted with its pupil at 0.3 of the iris, shown widened to 0.5 (the iris color white: the map's)
painted = material("Painted eye", [1, 1, 1], 0.4, texture=painted_eye(),
                   eye=dict(iris_color=[1, 1, 1], painted=0.3, pupil=0.5))

# Ten times life size, so a camera can come close (the eye's look goes by its UV and its
# material's millimeters, not by its size in the world).
K = 10
R = 0.012 * K   # a 24 mm ball, enlarged
place("Wall", box((0.8 * K, 0.5 * K, 0.02 * K)), wall, (0, 1.5, -0.2 * K))
def gm_of(mat):
    return materials[mat]["model_material"]


shape = ball(gm_of(blue))   # (each entity's material is its own row)
place("Blue eye", shape, blue, (-0.035 * K, 1.5, 0), R)
place("Brown eye", shape, brown, (0, 1.5, 0), R, turned(25, -8))
place("Gold eye", shape, gold, (0.035 * K, 1.5, 0), R, turned(-12, 6))
place("Painted eye", shape, painted, (0.07 * K, 1.5, 0), R, turned(-30, 0))

light("Key", (-0.25 * K, 1.5 + 0.25 * K, 0.35 * K), [1, 0.93, 0.85], 3 * K * K, 2 * K)
light("Fill", (0.3 * K, 1.5 - 0.05 * K, 0.25 * K), [0.7, 0.8, 1], 0.8 * K * K, 2 * K, False)

environment = dict(sun_intensity=0, shadows=False, local_shadows=True, cluster_near=0.2,
                   cluster_far=40, environment_intensity=0.35, ambient_intensity=0.4,
                   ambient=[0.76, 0.84, 1], sky=[0.03, 0.035, 0.05], exposure=1.0, bloom=0.04,
                   ao=True, aa="smaa", taa=True, temporal_ao=True)
assets = [dict(kind="file", path="assets/eye.glb", bounds=[0, 1.5, 0, 4])]
scene = dict(version=1, environment=environment, assets=assets, materials=materials,
             meshes=meshes, entities=entities)
lines = []
for key, value in scene.items():
    if isinstance(value, list):
        text = "[\n    " + ",\n    ".join(map(json.dumps, value)) + "\n  ]"
    else:
        text = json.dumps(value)
    lines.append(f'  "{key}": {text}')
(ROOT / "scenes/eye.lscene").write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf8")

doc = dict(asset={"version": "2.0"}, scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
           meshes=[dict(primitives=primitives)], materials=gltf_materials,
           images=images, textures=textures,
           buffers=[dict(byteLength=len(blob))], bufferViews=views, accessors=accessors)
header = json.dumps(doc, separators=(",", ":")).encode()
header += b" " * (-len(header) % 4)
chunks = pack("<I4s", len(header), b"JSON") + header + pack("<I4s", len(blob), b"BIN\0") + blob
(ROOT / "assets/eye.glb").write_bytes(pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)
print("wrote", ROOT / "assets/eye.glb", "and", ROOT / "scenes/eye.lscene")
