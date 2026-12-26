"""Makes the project's materials, labels and scene: python samples/surfaces/make.py (needs Pillow).

A row for each thing Standard Surface can do, five balls from little to much. To add one, add it to LEFT or RIGHT.
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = 5
RADIUS, TILE, RISE = 0.42, 0.5, 0.5   # a ball's, half a step's width, a step's height


def ramp(name, low, high, base, **rest):
    """Five materials, `name` going from low to high."""
    out = []
    for i in range(STEPS):
        x = round(low + (high - low) * i / (STEPS - 1), 3)
        m = {"base": base, **rest}
        out.append((f"{x:g}", {**m, name: x}))
    return out


def metals(*named):
    return [(n, {"base": c, "metalness": 1.0, "roughness": 0.25}) for n, c in named]


RED, CREAM, BLUE = (0.45, 0.03, 0.02), (0.6, 0.52, 0.4), (0.03, 0.12, 0.4)
BLACK = (0.02, 0.02, 0.02)
STEEL = (0.75, 0.76, 0.78)
COPPER, SKIN, GLASS = (0.96, 0.52, 0.29), (0.62, 0.36, 0.25), (0.75, 0.92, 0.95)

# (name, the label's second line, its materials), the front row first; two blocks, side by side
LEFT = [
    ("Roughness", "0.05 to 1", ramp("roughness", 0.05, 1.0, RED)),
    ("Metal roughness", "0.05 to 1", ramp("roughness", 0.05, 1.0, COPPER, metalness=1.0)),
    ("Metalness", "0 to 1", ramp("metalness", 0.0, 1.0, COPPER, roughness=0.25)),
    ("Metals", "gold silver copper aluminum iron", metals(
        ("Gold", (1.0, 0.77, 0.34)), ("Silver", (0.97, 0.96, 0.92)), ("Copper", (0.96, 0.64, 0.54)),
        ("Aluminum", (0.91, 0.92, 0.92)), ("Iron", (0.56, 0.57, 0.58)))),
    ("Specular", "0 to 1", ramp("specular", 0.0, 1.0, BLACK, roughness=0.2)),
    ("Index of refraction", "1 to 2.4", ramp("ior", 1.0, 2.4, BLACK, roughness=0.2)),
    ("Diffuse roughness", "0 to 1", ramp("diffuse_roughness", 0.0, 1.0, CREAM, roughness=0.95)),
    ("Normal scale", "0 to 2", ramp("normal_scale", 0.0, 2.0, (1.0, 1.0, 1.0), bricks=True)),
    ("Anisotropy", "0 to 1", ramp("anisotropy", 0.0, 1.0, STEEL, roughness=0.45, metalness=1.0)),
    ("Anisotropy angle", "0 to 90", ramp("anisotropy_angle", 0.0, 90.0, STEEL, roughness=0.45, metalness=1.0,
                                          anisotropy=0.85)),
]
RIGHT = [
    ("Fuzz", "0 to 1", ramp("fuzz", 0.0, 1.0, BLUE, roughness=0.8, fuzz_color=(0.5, 0.65, 1.0))),
    ("Fuzz roughness", "0.1 to 1", ramp("fuzz_roughness", 0.1, 1.0, RED, roughness=0.8, fuzz=1.0,
                                        fuzz_color=(1.0, 0.5, 0.4))),
    ("Coat", "0 to 1", ramp("coat", 0.0, 1.0, RED, roughness=0.7)),
    ("Coat roughness", "0 to 1", ramp("coat_roughness", 0.0, 1.0, BLUE, roughness=0.35, metalness=1.0, coat=1.0)),
    ("Scatter", "0 to 12 mm", ramp("scatter", 0.0, 12.0, SKIN, roughness=0.45)),
    ("Transmission", "0 to 1", ramp("transmission", 0.0, 1.0, GLASS, roughness=0.05)),
    ("Frost", "0 to 1", ramp("frost", 0.0, 1.0, GLASS, roughness=0.15, transmission=0.95)),
    ("Glass, index of refraction", "1 to 2.4", ramp("ior", 1.0, 2.4, (1.0, 1.0, 1.0), roughness=0.05, transmission=1.0,
                                                     thickness=2 * RADIUS)),
    ("Glass, color depth", "2 to 0.2 m", ramp("depth", 2.0, 0.2, (0.15, 0.55, 0.3), roughness=0.05, transmission=1.0,
                                             thickness=2 * RADIUS)),
    ("Emission", "0 to 20000 nits", ramp("nits", 0.0, 20000.0, (0.02, 0.02, 0.02), roughness=0.5)),
]


def lmat(m):
    def map_of(name):
        return f"assets/textures/{name}.png" if m.get("bricks") else ""
    out = {
        "version": 1,
        "base_color": {"factor": [*m["base"], 1.0], "texture": m.get("label", map_of("bricks"))},
        "normal": {"texture": map_of("bricks_n"), "scale": m.get("normal_scale", 1.0)},
        "metal_rough": {"roughness": m.get("roughness", 1.0), "metalness": m.get("metalness", 0.0),
                        "texture": map_of("bricks_mr")},
        "emissive": {"factor": [1.0, 0.45, 0.1], "texture": "", "intensity": m.get("nits", 0.0)},
        "transmission": m.get("transmission", 0.0),
        "scatter": m.get("scatter", 0.0),
        "frost": m.get("frost", 0.0),
    }
    if "diffuse_roughness" in m:
        out["diffuse_roughness"] = m["diffuse_roughness"]
    if "fuzz" in m:
        out["fuzz"] = {"weight": m["fuzz"], "color": m["fuzz_color"], "roughness": m.get("fuzz_roughness", 0.5)}
    if "specular" in m or "ior" in m:
        out["specular"] = {"weight": m.get("specular", 1.0), "color": [1, 1, 1], "ior": m.get("ior", 1.5)}
    if "thickness" in m:
        out["glass"] = {"thickness": m["thickness"], "depth": m.get("depth", 0.0)}
    if "anisotropy" in m:
        out["anisotropy"] = {"amount": m["anisotropy"], "angle": m.get("anisotropy_angle", 0.0)}
    if "coat" in m:
        out["coat"] = {"weight": m["coat"], "color": [1, 1, 1], "roughness": m.get("coat_roughness", 0.0)}
    return out


def label(path, name, under):
    size = 512
    im = Image.new("RGB", (size, size), (38, 40, 44))
    d = ImageDraw.Draw(im)

    def lines(text, top, points, color):
        font = ImageFont.load_default(points)
        line, rows = "", []
        for w in text.split():
            if line and d.textlength(f"{line} {w}", font) > size - 40:
                rows.append(line)
                line = w
            else:
                line = f"{line} {w}".strip()
        for r in rows + [line]:
            d.text((size / 2, top), r, color, font, anchor="mt")
            top += points * 1.15
        return top

    lines(under, lines(name, 70, 86, (240, 240, 240)) + 30, 60, (255, 190, 90))
    im.transpose(Image.FLIP_TOP_BOTTOM).save(path)   # (a cube's faces have v going up)


def main():
    for d in ("materials", "textures"):
        os.makedirs(f"{HERE}/assets/{d}", exist_ok=True)
    os.makedirs(f"{HERE}/scenes", exist_ok=True)
    for f in ("bricks", "bricks_n", "bricks_mr"):
        with open(f"{HERE}/../assets/data/{f}.png", "rb") as a, open(f"{HERE}/assets/textures/{f}.png", "wb") as b:
            b.write(a.read())
    assets = [{"kind": "builtin", "path": "cube", "bounds": [0, 0, 0, 1.732051]},
              {"kind": "builtin", "path": "sphere", "bounds": [0, 0, 0, 1]}]
    materials, entities = [], []

    def material(name, m):
        path = f"assets/materials/{name.lower().replace(' ', '_').replace('.', '_')}.lmat"
        with open(f"{HERE}/{path}", "w", newline="\n") as f:
            json.dump(lmat(m), f, indent=2)
            f.write("\n")
        assets.append({"kind": "material", "path": path, "bounds": [0, 0, 0, 0]})
        materials.append({"name": name, "base_color": [1, 1, 1, 1], "roughness": 1, "metallic": 0,
                          "asset": len(assets) - 1})
        return len(materials) - 1

    def add(name, at, scale=1.0, mesh=None, mat=None, parent=-1):
        e = {"name": name, "parent": parent, "visible": True, "position": [round(x, 4) for x in at],
             "rotation": [0, 0, 0, 1], "scale": scale}
        if mesh is not None:
            e.update(mesh=mesh, material=mat)
        entities.append(e)
        return len(entities) - 1

    floor = material("Floor", {"base": (0.22, 0.22, 0.23), "roughness": 0.9})
    step = material("Step", {"base": (0.32, 0.32, 0.33), "roughness": 0.85})
    size = 64
    squares = Image.new("RGB", (size, size), (190, 190, 190))
    for x in range(size):
        for y in range(size):
            if (x // 8 + y // 8) % 2:
                squares.putpixel((x, y), (60, 60, 66))
    squares.save(f"{HERE}/assets/textures/checker.png")
    checker = material("Checker", {"base": (1, 1, 1), "roughness": 0.85, "label": "assets/textures/checker.png"})
    sun = entities[add("Sun", (0, 8, 0))]
    sun["rotation"] = [-0.084263, 0.913301, 0.314475, 0.244718]   # over the camera's right shoulder
    sun["light"] = {"kind": "directional", "color": [1, 0.97, 0.92], "intensity": 100000, "shadows": True}
    # (small blocks: the editor opens as far away as the scene is large)
    ground = add("Floor", (0, 0, 0))
    for x in range(-4, 5):
        for z in range(-5, 2):
            add("Floor block", (x * 2, -1.1, z * 2), 1.0, 0, floor, ground)
    for side, rows in ((-1, LEFT), (1, RIGHT)):
        first = side * 3.6 - 2.5
        for r, (name, under, balls) in enumerate(rows):
            see_through = side > 0 and r >= 5   # the glass rows, and the one behind them
            row = add(name, (first, r * RISE, -r * 2 * TILE))
            # (by number: a name with "roughness" in it would be read as data, not as a color)
            text = f"assets/textures/label_{len(rows) * (side > 0) + r + 1}.png"
            label(f"{HERE}/{text}", name, under)
            sign = material(f"Label {name}", {"base": (1, 1, 1), "roughness": 0.9, "label": text})
            add(f"{name} label", (0, 0.4, 0), 0.4, 0, sign, row)
            for i, (value, m) in enumerate(balls):
                at = (1 + i) * 2 * TILE
                add(f"{name} {value}", (at, RADIUS, 0), RADIUS, 1, material(f"{name} {value}", m), row)
            for i in range(STEPS + 1):
                add(f"{name} step", (i * 2 * TILE, -TILE, 0), TILE, 0, checker if see_through else step, row)
    scene = {
        "version": 1,
        "environment": {
            "ev100": 14.3, "exposure_mode": "manual",
            "sky_mode": "atmosphere", "clouds": [], "tone_map": "aces",
            "diffuse_gi": "screen", "specular_gi": "ray_traced", "shadow_distance": 40.0,
        },
        "assets": assets,
        "materials": materials,
        "meshes": [{"asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1.732051]},
                   {"asset": 1, "asset_mesh": 0, "bounds": [0, 0, 0, 1]}],
        "entities": entities,
    }
    with open(f"{HERE}/scenes/surfaces.lscene", "w", newline="\n") as f:
        json.dump(scene, f, indent=1)
        f.write("\n")


main()
