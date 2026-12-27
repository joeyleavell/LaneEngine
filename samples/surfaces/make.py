"""Makes the project's materials, labels and scene: python samples/surfaces/make.py (needs Pillow).

A row for each thing Standard Surface can do, five balls from little to much. To add one, add it to LEFT or RIGHT.
"""
import json, math, os, random, struct
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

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
    ("Decals", "dirt crack sign puddle gold", [
        (n, {"base": CREAM, "roughness": 0.6, "decal": n.lower()})
        for n in ("Dirt", "Crack", "Sign", "Puddle", "Gold")]),
    ("Detail maps", "0 to 2", ramp("detail", 0.0, 2.0, (1.0, 1.0, 1.0), bricks=True, tiling=6)),
    ("Triplanar", "blend 0 to 1", ramp("triplanar", 0.0, 1.0, (1.0, 1.0, 1.0), bricks=True, repeat=2.5)),
    ("Depth", "0 to 0.12", ramp("depth", 0.0, 0.12, (1.0, 1.0, 1.0), cube=True, label="assets/textures/stones.png",
                               bumps="assets/textures/stones_n.png", roughness=0.85)),
]
# Where moss is painted on a rock: x, y, z the way out from its middle, 1 long
PAINTS = {
    "side": lambda x, y, z: 0.5 - 2.5 * x,
    "ring": lambda x, y, z: 2.0 - 6 * abs(y - 0.1),
    "spiral": lambda x, y, z: 0.5 + 2.5 * math.sin(math.atan2(z, x) + 7 * y),
    "spots": lambda x, y, z: 6 * math.sin(5 * x + 1) * math.sin(5 * y) * math.sin(5 * z) - 0.5,
    "drips": lambda x, y, z: 2.5 * (y - 0.35 + 0.5 * math.cos(6 * math.atan2(z, x))),
}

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
    ("Decal opacity", "0 to 1", ramp("decal_opacity", 0.0, 1.0, RED, roughness=0.3, decal="dirt")),
    ("Detail tiling", "1 to 21", ramp("tiling", 1.0, 21.0, CREAM, roughness=0.55, detail=1.0)),
    # (one material on five shapes: by their UVs the first, by where they are the rest)
    ("One rock texture", "by UV, then triplanar", [
        (f"{k + 1}", {"base": (1, 1, 1), "roughness": 0.9, "label": "assets/textures/rock.png",
                      "bumps": "assets/textures/rock_n.png", "rock": k,
                      **({"triplanar": 0.3, "repeat": 1.5} if k else {})}) for k in range(5)]),
    # (the project's own shader, src/shaders/Layered.lane)
    ("Layers", "moss on rock, 0 to 1", [
        (f"{c}", {"base": (1, 1, 1), "rock": (1, 2, 3, 1, 4)[k], "layered": {"cover": c}})
        for k, c in enumerate((0.0, 0.27, 0.34, 0.42, 1.0))]),
    # (one material on them all: the meshes' vertex colors say where)
    ("Painted", "one moss, by vertex", [
        (n, {"base": (1, 1, 1), "rock": 5 + k, "layered": {"cover": 0.75}})
        for k, n in enumerate(PAINTS)]),
    ("Scatter color", "none skin wax jade marble", [
        (n, {"base": b, "roughness": 0.35, "bumps": "assets/textures/rock_n.png",
             **({"scatter": 50.0, "scatter_color": c} if c else {})})
        for n, b, c in (("None", (0.75, 0.6, 0.35), None), ("Skin", SKIN, (1, 0.3, 0.05)),
                        ("Wax", (0.75, 0.6, 0.35), (1, 0.6, 0.3)), ("Jade", (0.12, 0.42, 0.2), (0.35, 1, 0.45)),
                        ("Marble", (0.78, 0.77, 0.75), (1, 0.9, 0.75)))]),
]
# A decal's material: its picture has the shape in its alpha
DECALS = {
    "dirt": {"base": (1, 1, 1), "roughness": 0.95},
    "crack": {"base": (1, 1, 1), "roughness": 0.9, "bumps": "assets/textures/decal_crack_n.png"},
    "sign": {"base": (1, 1, 1), "roughness": 0.35},
    "puddle": {"base": (1, 1, 1), "roughness": 0.03},
    "gold": {"base": (1, 1, 1), "roughness": 0.2, "metalness": 1.0},
}


def lmat(m):
    def map_of(name):
        return f"assets/textures/{name}.png" if m.get("bricks") else ""
    out = {
        "version": 1,
        "base_color": {"factor": [*m["base"], 1.0], "texture": m.get("label", map_of("bricks"))},
        "normal": {"texture": m.get("bumps", map_of("bricks_n")), "scale": m.get("normal_scale", 1.0)},
        "metal_rough": {"roughness": m.get("roughness", 1.0), "metalness": m.get("metalness", 0.0),
                        "texture": map_of("bricks_mr")},
        "emissive": {"factor": [1.0, 0.45, 0.1], "texture": "", "intensity": m.get("nits", 0.0)},
        "transmission": m.get("transmission", 0.0),
        "scatter": m.get("scatter", 0.0),
        "frost": m.get("frost", 0.0),
    }
    if "layered" in m:
        out["surface"] = {"material": "Layered", "values": m["layered"], "textures": {
            "under": "assets/materials/one_rock_texture_2.lmat", "over": "assets/materials/moss.lmat"}}
    if "scatter_color" in m:
        out["scatter_color"] = m["scatter_color"]
    if m.get("depth"):
        out["depth"] = m["depth"]
    if "triplanar" in m:
        out["triplanar"] = {"space": "world", "blend": m["triplanar"]}
        out["uv"] = {"scale": [m["repeat"], m["repeat"]], "offset": [0, 0], "rotation": 0}
    if "detail" in m:
        out["detail"] = {"tiling": m["tiling"],
                         "color": {"texture": "assets/textures/grit.png", "strength": m["detail"]},
                         "normal": {"texture": "assets/textures/grit_n.png", "strength": m["detail"]}}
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


def noise(seed, cells, size=512):
    """Soft gray noise, `cells` across at its coarsest."""
    rand = random.Random(seed)
    out = Image.new("L", (size, size), 128)
    for k in range(4):
        n = cells << k
        layer = Image.frombytes("L", (n, n), bytes(rand.randrange(256) for _ in range(n * n)))
        out = Image.blend(out, layer.resize((size, size), Image.BICUBIC), 0.6 if k == 0 else 0.3)
    return out


def bumps(high, by):
    """The normal map of heights, which repeat."""
    def slope(ax, ay):
        return ImageChops.subtract(ImageChops.offset(high, ax, ay), ImageChops.offset(high, -ax, -ay), by, 128)
    return Image.merge("RGB", (slope(1, 0), slope(0, -1), Image.new("L", high.size, 255)))


def repeating(seed, size, layers):
    """Gray noise that repeats: (cells across, how much of it) for each layer."""
    rand = random.Random(seed)
    high = Image.new("L", (size, size), 128)
    for n, much in layers:
        cells = Image.frombytes("L", (n, n), bytes(rand.randrange(256) for _ in range(n * n)))
        wide = Image.new("L", (3 * n, 3 * n))
        for x in range(3):
            for y in range(3):
                wide.paste(cells, (x * n, y * n))
        layer = wide.resize((3 * size, 3 * size), Image.BICUBIC).crop((size, size, 2 * size, 2 * size))
        high = Image.blend(high, layer, much)
    return high


def rock_pictures(to):
    high = repeating(5, 512, ((5, 0.9), (11, 0.45), (23, 0.4), (60, 0.3), (128, 0.25)))
    ramps = [[round(a + (b - a) * max(0, min(1, (v - 70) / 120))) for v in range(256)]
             for a, b in ((58, 158), (54, 146), (50, 128))]
    # (its height in the alpha, for shaders that blend it with another)
    Image.merge("RGBA", [high.point(r) for r in ramps] + [ImageOps.autocontrast(high)]).save(f"{to}/rock.png")
    bumps(high, 0.25).save(f"{to}/rock_n.png")


def stone_pictures(to):
    """Cobbles, which repeat, with their height in the alpha."""
    rand, size, n = random.Random(4), 512, 6
    at = [[(x + rand.uniform(0.15, 0.85), y + rand.uniform(0.15, 0.85), rand.uniform(0.75, 1.0)) for x in range(n)] for y in range(n)]
    high, tint = Image.new("L", (size, size)), Image.new("L", (size, size))
    hp, tp = high.load(), tint.load()
    for j in range(size):
        for i in range(size):
            u, v = i / size * n, j / size * n
            near = []
            for y in range(int(v) - 1, int(v) + 2):
                for x in range(int(u) - 1, int(u) + 2):
                    px, py, top = at[y % n][x % n]
                    near.append((math.hypot(px + x - x % n - u, py + y - y % n - v), top))
            near.sort()
            edge = min(max((near[1][0] - near[0][0] - 0.05) / 0.4, 0), 1)
            hp[i, j] = round(255 * near[0][1] * math.sqrt(1 - (1 - edge) ** 2))   # (round shoulders)
            tp[i, j] = round(255 * (near[0][1] - 0.75) * 4)
    grain = repeating(12, size, ((40, 0.5), (90, 0.5), (200, 0.4)))
    high = Image.blend(high, ImageChops.multiply(high, grain), 0.25)
    joints = high.point(lambda v: min(255, v * 4))
    look = Image.blend(tint, grain, 0.6)
    ramps = [[round(a + (b - a) * v / 255) for v in range(256)] for a, b in ((86, 176), (82, 164), (78, 150))]
    earth = [grain.point([round(c * (0.6 + 0.6 * v / 255)) for v in range(256)]) for c in (58, 47, 36)]
    rgb = [Image.composite(look.point(r), e, joints) for r, e in zip(ramps, earth)]
    high = ImageOps.autocontrast(high)
    Image.merge("RGBA", rgb + [high]).save(f"{to}/stones.png")
    bumps(high, 0.35).save(f"{to}/stones_n.png")


def moss_pictures(to):
    high = repeating(8, 512, ((9, 0.8), (40, 0.5), (90, 0.5), (170, 0.45)))
    ramps = [[round(a + (b - a) * max(0, min(1, (v - 70) / 120))) for v in range(256)]
             for a, b in ((38, 116), (56, 138), (16, 44))]
    Image.merge("RGBA", [high.point(r) for r in ramps] + [ImageOps.autocontrast(high)]).save(f"{to}/moss.png")
    bumps(high, 0.35).save(f"{to}/moss_n.png")


def rock(path, seed, size, paint=None):
    """A lumpy ball with a globe's UVs, stretched to `size` (half its width, height and depth)."""
    rand, across, down = random.Random(seed), 64, 40
    cuts = []
    for _ in range(9):   # flat faces
        d = [rand.gauss(0, 1) for _ in range(3)]
        n = math.sqrt(sum(x * x for x in d))
        cuts.append(([x / n for x in d], rand.uniform(0.62, 0.9)))
    waves = [([rand.uniform(-5, 5) for _ in range(3)], rand.uniform(0, 6.3)) for _ in range(6)]

    def at(u, v):
        a, b = u * 2 * math.pi, v * math.pi
        d = (math.sin(b) * math.cos(a), math.cos(b), math.sin(b) * math.sin(a))
        # (the nearest of them, with rounded edges)
        r = (1 + sum((max(sum(x * y for x, y in zip(d, c)), 0) / far) ** 18 for c, far in cuts)) ** (-1 / 18)
        r += sum(0.012 * math.sin(sum(x * y for x, y in zip(d, w)) + p) for w, p in waves)
        return [x * r * s for x, s in zip(d, size)]

    def normal(u, v):
        e, v = 0.004, min(max(v, 0.006), 0.994)
        a, b, c, d = at(u + e, v), at(u - e, v), at(u, v + e), at(u, v - e)
        s, t = [x - y for x, y in zip(a, b)], [x - y for x, y in zip(c, d)]
        n = [s[1] * t[2] - s[2] * t[1], s[2] * t[0] - s[0] * t[2], s[0] * t[1] - s[1] * t[0]]
        out = sum(x * y for x, y in zip(n, at(u, v)))
        k = math.copysign(math.sqrt(sum(x * x for x in n)), out) or 1.0
        return [x / k for x in n]

    grid = [(i / across, j / down) for j in range(down + 1) for i in range(across + 1)]
    points = [at(*g) for g in grid]
    index = []
    for j in range(down):
        for i in range(across):
            a, b = j * (across + 1) + i, (j + 1) * (across + 1) + i
            index += [a, a + 1, b, a + 1, b + 1, b]
    parts = [b"".join(struct.pack("<3f", *p) for p in points),
             b"".join(struct.pack("<3f", *normal(*g)) for g in grid),
             b"".join(struct.pack("<2f", *g) for g in grid),
             b"".join(struct.pack("<H", k) for k in index)]
    views, start = [], 0
    for p in parts:
        views.append({"buffer": 0, "byteOffset": start, "byteLength": len(p)})
        start += len(p)
    if paint:   # how much of it, 0 to 1, by the way out from the middle: in the vertex colors' red
        data = b""
        for u, v in grid:
            a, b = u * 2 * math.pi, v * math.pi
            much = min(max(paint(math.sin(b) * math.cos(a), math.cos(b), math.sin(b) * math.sin(a)), 0), 1)
            data += struct.pack("<4B", round(much * 255), 0, 0, 255)
        views.append({"buffer": 0, "byteOffset": start + -start % 4, "byteLength": len(data)})
        parts += [bytes(-start % 4), data]
    kinds = ((5126, len(grid), "VEC3"), (5126, len(grid), "VEC3"), (5126, len(grid), "VEC2"), (5123, len(index), "SCALAR"))
    accessors = [{"bufferView": k, "componentType": t, "count": n, "type": kind} for k, (t, n, kind) in enumerate(kinds)]
    names = {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}
    if paint:
        names["COLOR_0"] = 4
        accessors.append({"bufferView": 4, "componentType": 5121, "normalized": True, "count": len(grid), "type": "VEC4"})
    accessors[0].update(min=[min(c) for c in zip(*points)], max=[max(c) for c in zip(*points)])
    data = b"".join(parts)
    data += bytes(-len(data) % 4)
    text = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
                       "meshes": [{"primitives": [{"attributes": names, "indices": 3}]}],
                       "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}]}).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(data)))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text)
        f.write(struct.pack("<I4s", len(data), b"BIN\0") + data)


def detail_pictures(to):
    """Pits and grains around middle gray, which repeat."""
    high = repeating(21, 256, ((16, 0.5), (32, 0.5), (64, 0.4)))
    high.point(lambda v: max(0, min(255, round(128 + (v - 128) * 0.9)))).convert("RGB").save(f"{to}/grit.png")
    bumps(high, 0.35).save(f"{to}/grit_n.png")


def decal_pictures(to):
    size = 512
    # how far inside the picture: 255 at its middle, 0 by its edge
    inside = Image.radial_gradient("L").resize((size, size)).point(lambda v: max(0, 255 - v * 255 // 175))

    def save(name, color, alpha):
        color = color if isinstance(color, Image.Image) else Image.new("RGB", (size, size), color)
        color.putalpha(alpha)
        color.save(f"{to}/decal_{name}.png")

    def blot(seed, cells, low, high):
        x = ImageChops.add(noise(seed, cells), inside, 1, -128)
        return x.point(lambda v: max(0, min(255, (v - low) * 255 // (high - low))))

    speck = noise(5, 24)
    save("dirt", Image.merge("RGB", [speck.point(lambda v, k=k: int(v * k)) for k in (0.62, 0.45, 0.28)]),
         blot(1, 6, 60, 170))
    save("puddle", (30, 27, 22), blot(3, 3, 80, 105))
    save("gold", (255, 214, 120), blot(8, 5, 90, 98))

    # A crack: walks out from the middle that fork; its bumps from how deep it is
    rand = random.Random(11)
    deep = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(deep)

    def walk(x, y, way, wide, steps):
        while steps > 0 and wide > 1:
            nx, ny = x + math.cos(way) * 16, y + math.sin(way) * 16
            d.line((x, y, nx, ny), 255, round(wide))
            x, y, way, wide, steps = nx, ny, way + rand.uniform(-0.55, 0.55), wide * 0.95, steps - 1
            if rand.random() < 0.16:
                walk(x, y, way + rand.choice((-0.9, 0.9)), wide * 0.7, steps * 2 // 3)

    for i in range(5):
        walk(size / 2, size / 2, i * 2 * math.pi / 5 + rand.uniform(-0.3, 0.3), 11, 14)
    soft = deep.filter(ImageFilter.GaussianBlur(3))
    save("crack", (22, 19, 17), ImageChops.lighter(deep.filter(ImageFilter.GaussianBlur(1)), soft))
    bumps(ImageChops.invert(soft), 0.6).save(f"{to}/decal_crack_n.png")

    # A sign, with letters: a mirrored or upside down one shows
    shape = Image.new("L", (size, size), 0)
    ImageDraw.Draw(shape).polygon(((256, 40), (492, 460), (20, 460)), 255)
    sign = Image.new("RGB", (size, size), (20, 18, 16))
    d = ImageDraw.Draw(sign)
    d.polygon(((256, 88), (452, 438), (60, 438)), (250, 190, 20))
    d.text((256, 322), "LANE", (20, 18, 16), ImageFont.load_default(104), anchor="mm")
    save("sign", sign, shape)


def main():
    for d in ("materials", "models", "textures"):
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
    rock_pictures(f"{HERE}/assets/textures")
    stone_pictures(f"{HERE}/assets/textures")
    moss_pictures(f"{HERE}/assets/textures")
    detail_pictures(f"{HERE}/assets/textures")
    decal_pictures(f"{HERE}/assets/textures")
    rocks = []
    for k, half in enumerate(((0.42, 0.4, 0.42), (0.42, 0.4, 0.42), (0.3, 0.62, 0.3), (0.46, 0.22, 0.4), (0.24, 0.24, 0.24))):
        path = f"assets/models/rock_{k + 1}.glb"
        rock(f"{HERE}/{path}", max(k, 1), half)   # (the first two are the same)
        assets.append({"kind": "model", "path": path, "bounds": [0, 0, 0, max(half) * 1.8]})
        rocks.append((2 + k, half[1], {"asset": len(assets) - 1, "asset_mesh": 0, "bounds": [0, 0, 0, max(half) * 1.8]}))
    for k, (name, paint) in enumerate(PAINTS.items()):
        path = f"assets/models/rock_{name}.glb"
        rock(f"{HERE}/{path}", 1, (0.42, 0.4, 0.42), paint)
        assets.append({"kind": "model", "path": path, "bounds": [0, 0, 0, 0.76]})
        rocks.append((7 + k, 0.4, {"asset": len(assets) - 1, "asset_mesh": 0, "bounds": [0, 0, 0, 0.76]}))
    material("Moss", {"base": (1, 1, 1), "roughness": 0.95, "label": "assets/textures/moss.png",
                      "bumps": "assets/textures/moss_n.png"})
    decals = {n: material(f"Decal {n}", {**m, "label": f"assets/textures/decal_{n}.png"}) for n, m in DECALS.items()}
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
            see_through = side > 0 and 5 <= r <= 9   # the glass rows, and the one behind them
            row = add(name, (first, r * RISE, -r * 2 * TILE))
            # (by number: a name with "roughness" in it would be read as data, not as a color)
            text = f"assets/textures/label_{len(rows) * (side > 0) + r + 1}.png"
            label(f"{HERE}/{text}", name, under)
            sign = material(f"Label {name}", {"base": (1, 1, 1), "roughness": 0.9, "label": text})
            add(f"{name} label", (0, 0.4, 0), 0.4, 0, sign, row)
            for i, (value, m) in enumerate(balls):
                at = (1 + i) * 2 * TILE
                look = material(f"{name} {value}", m)
                if m.get("cube"):
                    add(f"{name} {value}", (at, RADIUS * 0.8, 0), RADIUS * 0.8, 0, look, row)
                    continue
                if "rock" in m:
                    mesh, high, _ = rocks[m["rock"]]
                    add(f"{name} {value}", (at, high * 0.8, 0), 1.0, mesh, look, row)
                    continue
                add(f"{name} {value}", (at, RADIUS, 0), RADIUS, 1, look, row)
                if "decal" in m:
                    # over the ball's front, a little from above
                    e = entities[add(f"{name} {value} decal", (at, RADIUS + 0.09, RADIUS * 0.6), 1.0, None, None, row)]
                    e["rotation"] = [-0.173648, 0, 0, 0.984808]
                    e["decal"] = {"material": decals[m["decal"]], "size": [0.75, 0.75, RADIUS * 1.6],
                                  "opacity": m.get("decal_opacity", 1.0), "angle": 85}
            for i in range(STEPS + 1):
                add(f"{name} step", (i * 2 * TILE, -TILE, 0), TILE, 0, checker if see_through else step, row)
    cobbles = material("Cobbles", {"base": (1, 1, 1), "roughness": 0.85, "depth": 0.06,
                                   "label": "assets/textures/stones.png", "bumps": "assets/textures/stones_n.png"})
    for x in (-1, 0, 1):
        add("Cobbles", (x * 2, -1.1, 4), 1.0, 0, cobbles, ground)
    # Two on the floor, across its blocks
    for name, x, size in (("Crack", -1.4, 1.8), ("Sign", 1.0, 1.2)):
        e = entities[add(f"{name} on the floor", (x, -0.1, 1.4))]
        e["rotation"] = [-0.707107, 0, 0, 0.707107]
        e["decal"] = {"material": decals[name.lower()], "size": [size, size, 0.3], "opacity": 1, "angle": 75}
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
                   {"asset": 1, "asset_mesh": 0, "bounds": [0, 0, 0, 1]}] + [r[2] for r in rocks],
        "entities": entities,
    }
    with open(f"{HERE}/scenes/surfaces.lscene", "w", newline="\n") as f:
        json.dump(scene, f, indent=1)
        f.write("\n")


main()
