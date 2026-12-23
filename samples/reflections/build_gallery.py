"""Regenerate the editable reflection gallery and its shared geometry (Python 3).

--mirrors writes the mirror room (scenes/mirrors.lscene) instead, --glass the transparency sample.
"""
import json
import sys
from math import cos, sin, pi, sqrt
from pathlib import Path
from struct import pack

ROOT = Path(__file__).resolve().parent
glass = "--glass" in sys.argv
mirrors = "--mirrors" in sys.argv
layers = int(sys.argv[2]) if glass and len(sys.argv)>2 else None
if glass:
    ROOT = ROOT.parent / "transparency"
    if layers is not None:
        ROOT = ROOT / ".cache" / f"panes{layers}"
    ROOT.mkdir(parents=True,exist_ok=True)
    project = json.loads(Path(__file__).with_name("Reflections.lproject").read_text())
    project["name"] = "Transparency"
    (ROOT / "Transparency.lproject").write_text(json.dumps(project,indent=2)+"\n")
MODEL = "assets/mirrors.glb" if mirrors else "assets/gallery.glb"
SCENE = "scenes/mirrors.lscene" if mirrors else "scenes/gallery.lscene"
for path in (MODEL, SCENE):
    (ROOT / path).parent.mkdir(exist_ok=True)

# One glTF primitive per reusable mesh. Dimensions live in the geometry so
# the scene only needs uniform scale. Materials and placements live in .lscene.
blob = bytearray()
views, accessors, primitives = [], [], []
meshes, materials, entities = [], [], []
lamps = [dict(name="Neutral")]


def accessor(rows, indices=False):
    offset = len(blob)
    if indices:
        blob.extend(pack(f"<{len(rows)}I", *rows))
    else:
        for row in rows:
            blob.extend(pack("<3f", *row))
    views.append(dict(buffer=0, byteOffset=offset, byteLength=len(blob)-offset))
    acc = dict(bufferView=len(views)-1, count=len(rows), type="SCALAR" if indices else "VEC3",
               componentType=5125 if indices else 5126)
    if not indices:
        acc.update(min=list(map(min, zip(*rows))), max=list(map(max, zip(*rows))))
    accessors.append(acc)
    return len(accessors)-1


def mesh(points, normals, indices, lamp=0):
    attrs = dict(POSITION=accessor(points), NORMAL=accessor(normals))
    primitives.append(dict(attributes=attrs, indices=accessor(indices, True), material=lamp))
    radius = max(sqrt(sum(c*c for c in p)) for p in points)
    meshes.append(dict(asset=0, asset_mesh=len(meshes), bounds=[0, 0, 0, round(radius, 6)]))
    return len(meshes)-1


boxes = {}


def box(size, lamp):
    key = (size, lamp)
    if key in boxes:
        return boxes[key]
    points, normals, indices = [], [], []
    for axis in range(3):
        for side in (-1, 1):
            base = len(points)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0]*3
                p[axis], p[(axis+1)%3], p[(axis+2)%3] = side, u*side, v
                points.append([a*b*0.5 for a, b in zip(p, size)])
                normals.append([side if i == axis else 0 for i in range(3)])
            indices.extend(base+i for i in (0, 1, 2, 0, 2, 3))
    boxes[key] = mesh(points, normals, indices, lamp)
    return boxes[key]


def lathe(profile, segments=96, lamp=0):
    # Each profile vertex gives radius, height and its normal in that plane.
    points, normals, indices = [], [], []
    for j, (r, y, nr, ny) in enumerate(profile):
        for i in range(segments):
            t = 2*pi*i/segments
            points.append((r*cos(t), y, r*sin(t)))
            normals.append((nr*cos(t), ny, nr*sin(t)))
            if j:
                a = (j-1)*segments+i
                b = (j-1)*segments+(i+1)%segments
                if profile[j-1][0] > 0:
                    indices.extend((a, a+segments, b))
                if r > 0:
                    indices.extend((b, a+segments, b+segments))
    return mesh(points, normals, indices, lamp)


def drum(radius, height, bevel, lamp=0):
    r, h, b = radius, height/2, bevel
    return lathe([(0,-h,0,-1), (r-b,-h,0,-1), (r,-h+b,1,0),
                  (r,h-b,1,0), (r-b,h,0,1), (0,h,0,1)], 64, lamp)


def material(name, rgb, rough, metal=0, glow=0):
    mat = dict(name=name, base_color=[*rgb, 1], roughness=rough, metallic=metal)
    if glow:
        mat.update(model=0, model_material=len(lamps))
        lamps.append(dict(name=name, emissiveFactor=rgb,
                          extensions={"KHR_materials_emissive_strength": {"emissiveStrength": glow}}))
    materials.append(mat)
    return len(materials)-1


def node(name, parent=-1, pos=(0, 0, 0), **fields):
    entities.append(dict(name=name, parent=parent, position=[round(x, 5) for x in pos], **fields))
    return len(entities)-1


def place(name, shape, mat, pos, parent, scale=1, rot=(0, 0, 0, 1)):
    return node(name, parent, pos, rotation=rot, scale=scale, mesh=shape, material=mat)


def panel(name, mat, size, pos, parent):
    return place(name, box(size, materials[mat].get("model_material", 0)), mat, pos, parent)


def light(name, pos, color, power, reach, shadow=False):
    node(name, lights, pos, light=dict(kind="point", color=color, intensity=power,
                                      range=reach, shadows=shadow))


warm = [1, 0.45, 0.125]
cool = [0.35, 0.72, 1]
amber = material("Amber neon", warm, 0.3, glow=5)
ice = material("Ice neon", cool, 0.3, glow=4)
white = material("Daylight diffuser", [1, 0.92, 0.8], 0.4, glow=4)
stone = material("Basalt", [0.055, 0.065, 0.088], 0.76)
tile = material("Black glass", [0.105, 0.132, 0.16], 0.115, 0.68)
steel = material("Graphite", [0.14, 0.17, 0.21], 0.28, 0.84)
brass = material("Brushed brass", [0.9, 0.53, 0.18], 0.28, 0.93)
mirror = material("Silver mirror", [0.97, 0.97, 0.97], 0.035, 1)
gold = material("Gold", [1, 0.64, 0.19], 0.17, 1)
copper = material("Copper", [1, 0.38, 0.18], 0.23, 1)
ivory = material("Porcelain", [0.85, 0.81, 0.69], 0.25)
blue = material("Petrol blue", [0.021, 0.13, 0.18], 0.56)
red = material("Oxide red", [0.34, 0.063, 0.03], 0.59)

sphere = lathe([(sin(pi*i/48), -cos(pi*i/48), sin(pi*i/48), -cos(pi*i/48))
                for i in range(49)])
room = node("01  |  Hall")
lights = node("02  |  Lighting")
stage = node("03  |  Material studies")
sweep = node("04  |  Roughness   0.00 - 0.50")
panel("Foundation", stone, (16, 0.24, 18), (0, -0.15, 3), room)
for i in range(8):
    for j in range(9):
        panel(f"Obsidian {i+1}.{j+1}", tile, (1.993, 0.03, 1.993), (2*i-7, -0.015, 2*j-5), room)

def gallery():
    # Open front for the editor's orbit camera. The two recessed side mirrors
    # face one another. Thin rails, fins and light slits stress Hi-Z boundaries.
    panel("Backdrop", stone, (16, 7.2, 0.25), (0, 3.6, -5.8), room)
    for i in range(-18, 19):
        panel(f"Flute {i+19}", steel, (0.12, 7, 0.16), (i*0.42, 3.5, -5.57), room)
    for side, tint, lamp, paint in [(-1, warm, amber, red), (1, cool, ice, blue)]:
        bay = node("West | Amber" if side < 0 else "East | Ice", room)
        x = 7.85*side
        panel("Lacquer", paint, (0.25, 6.8, 9), (x, 3.4, -1.25), bay)
        panel("Mirror", mirror, (0.08, 4.55, 5.4), (x*0.98, 2.69, -1.55), bay)
        for y in (0.35, 5.03):
            panel("Mirror trim", brass, (0.15, 0.08, 5.6), (x*0.975, y, -1.55), bay)
        for j in range(5):
            xx = side*(3.35+0.82*j)
            panel("Wall blade", paint, (0.72, 5.7, 0.42), (xx, 2.85, -5.22), bay)
            panel("Light slit", lamp, (0.05, 5.2, 0.09), (xx-0.29*side, 2.85, -4.985), bay)
        for z in (-4.65, 1.45, 2.9):
            panel("Pier", steel, (0.43, 6.8, 0.4), (side*7.43, 3.4, z), bay)
            panel("Uplight", lamp, (0.08, 6.1, 0.08), (side*7.2, 3.25, z+0.18), bay)
            light("Wall wash", (side*6.85, 2.7, z-0.3), tint, 7, 5)
        for j in range(3):
            z = 4.15+1.36*j
            panel("Return", stone, (0.22, 6.6, 1.32), (x, 3.3, z), bay)
            panel("Return light", lamp, (0.06, 5.95, 0.045), (x-side*0.12, 3.3, z-0.59), bay)
        for j in range(13):
            panel("Baluster", brass, (0.032, 0.88, 0.032), (side*6.63, 0.44, -3.5+j*0.43), bay)
        panel("Handrail", brass, (0.075, 0.06, 5.3), (side*6.63, 0.89, -0.92), bay)
        for j in range(4):
            panel("Aisle guide", lamp, (0.026, 0.01, 2.8), (side*6.1, 0.006, j*3-1), bay)
        light("Rim", (side*3.85, 3.4, -3.7), tint, 19, 8, True)
        light("Softbox", (side*4.3, 4.4, 3.7), tint, 26, 10, True)
        light("Rail wash", (side*5.2, 1.15, 0.4), tint, 3, 4)
    for z in (-4, -2, 0, 2):
        panel("Truss", steel, (15.3, 0.28, 0.52), (0, 6.55, z), room)
        panel("Light bar", white, (12.9, 0.035, 0.16), (0, 6.39, z), room)

    # Floating concentric luminous tubes behind the central specimen.
    for radius, thickness, mat in [(2.29, 0.034, white), (2.47, 0.015, amber)]:
        ring = lathe([(radius+thickness*cos(pi*i/6), thickness*sin(pi*i/6),
                       cos(pi*i/6), sin(pi*i/6)) for i in range(13)], 144,
                     materials[mat]["model_material"])
        place("Halo", ring, mat, (0, 3.02, -4.78), stage, rot=(sqrt(0.5), 0, 0, sqrt(0.5)))
    light("Halo wash", (0, 3.3, -4.15), [1, 0.72, 0.36], 10, 6)
    light("Key", (-1, 5.1, 0.65), [1, 0.94, 0.82], 36, 11, True)
    light("Fill", (0, 2.6, 6.2), [0.76, 0.87, 1], 14, 9)

    plinth = drum(1.1, 0.88, 0.045)
    trim = drum(1.115, 0.055, 0.012)
    for x, mat, scale in [(-4.95, ivory, 0.74), (-2.75, copper, 0.95), (0, gold, 1.27),
                          (2.75, mirror, 0.95), (4.95, blue, 0.74)]:
        group = node(materials[mat]["name"], stage, (x, 0, -2.32))
        place("Plinth", plinth, steel, (0, 0.44*scale, 0), group, scale)
        for y in (0.09, 0.79):
            place("Inlay", trim, brass, (0, y*scale, 0), group, scale)
        place("Specimen", sphere, mat, (0, 1.88*scale, 0), group, scale)

    base = drum(0.46, 0.18, 0.022)
    band = drum(0.463, 0.018, 0.003)
    for i in range(0 if glass and layers is None else 11):
        roughness = i/20
        name = f"Chrome {roughness:.2f}"
        mat = material(name, [0.89, 0.92, 0.96], roughness, 1)
        group = node(name, sweep, ((i-5)*1.07, 0, 2.12))
        place("Chrome", sphere, mat, (0, 0.595, 0), group, 0.415)
        place("Stand", base, steel, (0, 0.09, 0), group)
        place("Edge", band, brass, (0, 0.14, 0), group)



def mirror_room():
    # What the mirrors show is mostly behind the camera, so the screen does not have it: a wall of
    # colors and neon at the back, columns, and lamps whose shadows fall there too.
    front = node("Mirror wall", room)
    panel("Backdrop", stone, (16, 6.6, 0.25), (0, 3.3, -5.9), front)
    for i in range(3):
        x = (i-1)*4.9
        panel("Mirror", mirror, (4.6, 5.0, 0.08), (x, 2.85, -5.7), front)
        for y in (0.3, 5.4):
            panel("Mirror trim", brass, (4.7, 0.08, 0.14), (x, y, -5.68), front)
    for i in range(4):
        panel("Mirror post", brass, (0.12, 5.2, 0.16), ((i-1.5)*4.9, 2.85, -5.67), front)

    west = node("West | Metals", room)
    panel("West wall", stone, (0.25, 6.6, 19), (-8, 3.3, 3.5), west)
    for i, rough in enumerate((0.05, 0.12, 0.2, 0.3, 0.4)):
        steel_sheet = material(f"Sheet {rough:.2f}", [0.78, 0.8, 0.83], rough, 1)
        panel(f"Sheet {rough:.2f}", steel_sheet, (0.1, 4.4, 3.0), (-7.82, 2.7, -3.6+3.4*i), west)
    east = node("East | Paint", room)
    panel("East wall", blue, (0.25, 6.6, 19), (8, 3.3, 3.5), east)
    for i, (rgb, glow) in enumerate([([0.9, 0.16, 0.1], 0), ([0.95, 0.62, 0.1], 0),
                                     ([0.12, 0.55, 0.3], 0), ([0.6, 0.2, 0.75], 0)]):
        paint = material(f"Canvas {i+1}", rgb, 0.7, 0, glow)
        panel("Frame", brass, (0.08, 2.5, 2.7), (7.84, 2.8, -3+4.1*i), east)
        panel(f"Canvas {i+1}", paint, (0.1, 2.3, 2.5), (7.82, 2.8, -3+4.1*i), east)

    back = node("Back wall", room)
    panel("Back wall", stone, (16, 6.6, 0.25), (0, 3.3, 13), back)
    hues = [[0.85, 0.12, 0.08], [0.95, 0.5, 0.06], [0.92, 0.83, 0.2], [0.15, 0.6, 0.25],
            [0.08, 0.45, 0.65], [0.15, 0.18, 0.7], [0.5, 0.15, 0.65], [0.85, 0.25, 0.45]]
    tiles = [material(f"Mosaic {i+1}", rgb, 0.6) for i, rgb in enumerate(hues)]
    for i in range(12):
        for j in range(4):
            panel("Mosaic", tiles[(i*3+j*5) % 8], (1.1, 1.1, 0.1),
                  ((i-5.5)*1.24, 0.95+1.24*j, 12.82), back)
    for x, lamp in ((-4.4, amber), (4.4, ice)):
        ring = lathe([(1.2+0.05*cos(pi*i/6), 0.05*sin(pi*i/6), cos(pi*i/6), sin(pi*i/6))
                      for i in range(13)], 96, materials[lamp]["model_material"])
        place("Neon ring", ring, lamp, (x, 2.8, 12.4), back, rot=(sqrt(0.5), 0, 0, sqrt(0.5)))

    panel("Ceiling", ivory, (16, 0.2, 19), (0, 6.7, 3.5), room)
    for z in (-3, 2, 7, 11):
        panel("Light bar", white, (9, 0.05, 0.3), (0, 6.55, z), room)
        light("Bar", (0, 5.9, z), [1, 0.92, 0.8], 30, 12, z in (2, 7))
    light("Amber", (-4.4, 2.8, 11.2), warm, 16, 8, True)
    light("Ice", (4.4, 2.8, 11.2), cool, 16, 8, True)

    pillar = drum(0.42, 6.4, 0.05)
    for i, z in enumerate((3.6, 6.6, 9.6)):
        place("Column", pillar, red, (-5.6, 3.2, z), stage)
        place("Column", pillar, ivory, (5.6, 3.2, z), stage)
    plinth = drum(1.1, 0.5, 0.045)
    place("Plinth", plinth, steel, (0, 0.25, -1.6), stage)
    place("Great chrome", sphere, mirror, (0, 1.95, -1.6), stage, 1.45)
    for x, mat in ((-4.6, gold), (-2.9, copper), (2.9, brass), (4.6, mirror)):
        place("Plinth", plinth, steel, (x, 0.2, -2.6), stage, 0.62)
        place("Specimen", sphere, mat, (x, 0.95, -2.6), stage, 0.62)
    base = drum(0.46, 0.18, 0.022)
    for i in range(9):
        rough = i*0.05
        mat = material(f"Chrome {rough:.2f}", [0.89, 0.92, 0.96], rough, 1)
        place(f"Chrome {rough:.2f}", sphere, mat, ((i-4)*1.1, 0.595, 2.12), sweep, 0.415)
        place("Stand", base, steel, ((i-4)*1.1, 0.09, 2.12), sweep)


if mirrors:
    mirror_room()
else:
    gallery()
place("Travelling copper", sphere, copper, (0, 0.42, 0.25), -1, 0.42)

if glass:
    group = node("05  |  Transmission")
    def pane(name, tint, pos, width, height, yaw=0, blend=False):
        mat = material(name, tint, 0.17)
        row = materials[mat]
        row.update(model=0, model_material=len(lamps))
        if blend:
            row["base_color"][3] = 0.38
        lamps.append(dict(name=name, doubleSided=True,
                          alphaMode="BLEND" if blend else "OPAQUE",
                          pbrMetallicRoughness=dict(baseColorFactor=row["base_color"],
                                                   metallicFactor=0, roughnessFactor=0.17),
                          extensions={} if blend else {"KHR_materials_transmission":{"transmissionFactor":0.97}}))
        quad = mesh([(x*width/2,y*height/2,0) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))],
                    [(0,0,1)]*4,[0,1,2,0,2,3],row["model_material"])
        holder = place(name,quad,mat,pos,group,rot=(0,sin(yaw/2),0,cos(yaw/2)))
        if layers is None:
            for sign in (-1,1):
                panel("Edge", brass, (0.024,height,0.026),(sign*width/2,0,0),holder)
                panel("Cap", steel, (width,0.034,0.04),(0,sign*height/2,0),holder)
                panel("Light trim", white, (width*0.23,0.009,0.012),
                      (sign*width*0.38,height/2,0.024),holder)

    tints = [[0.48,0.94,1],[1,0.68,0.32],[0.93,0.51,0.94],[0.52,1,0.68]]
    if layers is None:
        for j,x in enumerate((-4.8,-1.6,1.6,4.8)):
            for i in range(j+1):
                pane(f"Bay {j+1} / sheet {i+1}",tints[i],(x+0.34*(i-j/2),1.91,1+0.14*i),
                     2.35,3.48,(-1)**i*0.26)
            panel("Brass shoe",brass,(2.98,0.16,1.12),(x,0.08,1.18),group)
            for i in range(j+1):
                panel("Layer marker",white,(0.12,0.03,0.018),(x+(i-j/2)*0.22,0.09,1.75),group)
        pane("Alpha veil",[0.2,0.38,0.95],(0,0.82,3.55),2.3,1.18,0.22,True)
        panel("Veil base",steel,(2.48,0.23,0.72),(0,0.115,3.55),group)
        panel("Veil light",ice,(2.18,0.018,0.02),(0,0.145,3.92),group)
        for j in range(4):
            x = (j-1.5)*3.2
            place("Chrome reference", sphere, mirror, (x,0.7,-0.32), group, 0.49)
            place("Stand", base, steel, (x,0.09,-0.32), group)
    else:
        # Scale about bookmark 0's eye to keep the same projected rectangle.
        for i in range(layers):
            s = 1-0.035*i
            pane(f"Sheet {i+1}",tints[i%4],(0,2.15-0.56*s,10-5.6*s),6.2*s,2.75*s)

environment = dict(ssr=True, ssr_current=False, ssr_min_lanes=4,
                   sun_intensity=0, shadows=False, local_shadows=True,
                   local_shadow_max=1024, local_shadow_budget=0,
                   cluster_near=0.2, cluster_far=48, environment_intensity=0.23,
                   ambient_intensity=0.65, ambient=[0.76, 0.84, 1], sky=[0.012, 0.019, 0.035],
                   exposure=1.1, bloom=0.075, ao=True, ao_radius=0.65, ao_strength=1,
                   aa="smaa", taa=True, temporal_ao=True)
if glass or mirrors:
    del environment["local_shadow_budget"]
if mirrors:
    for key in ("ssr", "ssr_current", "ssr_min_lanes", "local_shadow_max", "aa", "taa",
                "temporal_ao", "ao"):
        del environment[key]
    environment.update(diffuse_gi="voxel", specular_gi="ray_traced", exposure=0.9,
                       environment_intensity=0.1)
assets = [dict(kind="file", path=MODEL, bounds=[0, 0, 0, 12.1])]
scene = dict(version=1, environment=environment, assets=assets, materials=materials,
             meshes=meshes, entities=entities)
# Keep one record per line for readable diffs.
lines = []
for key, value in scene.items():
    if isinstance(value, list):
        text = "[\n    " + ",\n    ".join(map(json.dumps, value)) + "\n  ]"
    else:
        text = json.dumps(value)
    lines.append(f'  "{key}": {text}')
(ROOT / SCENE).write_text("{\n"+",\n".join(lines)+"\n}\n", encoding="utf8")

doc = dict(asset={"version": "2.0"}, scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
           meshes=[dict(primitives=primitives)], materials=lamps,
           extensionsUsed=["KHR_materials_emissive_strength"] + (["KHR_materials_transmission"] if glass else []), buffers=[dict(byteLength=len(blob))],
           bufferViews=views, accessors=accessors)
header = json.dumps(doc, separators=(",", ":")).encode()
header += b" " * (-len(header) % 4)
chunks = pack("<I4s", len(header), b"JSON") + header + pack("<I4s", len(blob), b"BIN\0") + blob
(ROOT / MODEL).write_bytes(pack("<4sII", b"glTF", 2, 12+len(chunks)) + chunks)
