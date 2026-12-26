"""Paints the white of the eyes, with its veins, and puts it in data/eye.glb (needs Pillow):

    python samples/hair/make_eye_white.py
"""

import io
import json
import math
import os
import random
import struct

from PIL import Image, ImageChops, ImageDraw, ImageFilter

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "eye.glb")
SIZE = 2048          # painted; the file has half. The ball fills it, the iris is about its middle half
R = SIZE / 2
rng = random.Random(12)


def vein(draw, r, a, way, wide, stop):
    """From the rim toward the iris, wandering, with branches."""
    while r > stop and wide > 0.5:
        way += rng.gauss(0, 0.22)
        way *= 0.93
        x, y = R + math.cos(a) * r, R + math.sin(a) * r
        r -= 9 * math.cos(way)
        a += 9 * math.sin(way) / r
        draw.line((x, y, R + math.cos(a) * r, R + math.sin(a) * r), fill=int(min(60 + wide * 38, 215)), width=max(int(round(wide)), 1))
        wide *= 0.988
        if rng.random() < 0.035:
            vein(draw, r, a, way + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9), wide * 0.68, stop + rng.uniform(0, 120))


def layer(count, wide, soft):
    m = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(m)
    for _ in range(count):
        # most of them from the two corners
        a = rng.choice((0, math.pi)) + rng.gauss(0, 0.5)
        vein(d, R * rng.uniform(0.92, 1.0), a, rng.gauss(0, 0.3), wide * rng.uniform(0.5, 1.2), R * rng.uniform(0.56, 0.84))
    return m.filter(ImageFilter.GaussianBlur(soft))


rim = Image.new("L", (SIZE // 8, SIZE // 8))
rim.putdata([
    int(255 * min(max((math.hypot(x / (SIZE / 16) - 1, (y / (SIZE / 16) - 1) * 0.92) - 0.55) / 0.45, 0), 1) ** 1.6)
    for y in range(SIZE // 8) for x in range(SIZE // 8)
])
rim = rim.resize((SIZE, SIZE), Image.BICUBIC)
patchy = Image.effect_noise((24, 24), 60).resize((SIZE, SIZE), Image.BICUBIC)
white = Image.composite(Image.new("RGB", (SIZE, SIZE), (250, 238, 226)), Image.new("RGB", (SIZE, SIZE), (255, 252, 250)), patchy)
white = Image.composite(Image.new("RGB", (SIZE, SIZE), (226, 160, 146)), white, rim)
deep, near = layer(34, 5.5, 5.0), layer(46, 3.6, 1.2)
white = Image.composite(Image.new("RGB", (SIZE, SIZE), (214, 130, 124)), white, deep.point(lambda v: int(v * 0.55)))
white = Image.composite(Image.new("RGB", (SIZE, SIZE), (186, 62, 54)), white, near.point(lambda v: int(v * 0.70)))
out = io.BytesIO()
white.resize((SIZE // 2, SIZE // 2), Image.LANCZOS).save(out, "PNG", optimize=True)
png = out.getvalue()

data = open(FILE, "rb").read()
long = struct.unpack("<I", data[12:16])[0]
j = json.loads(data[20:20 + long])
body = data[28 + long:28 + long + struct.unpack("<I", data[20 + long:24 + long])[0]]
images = j["images"]
old = next((i for i in images if i.get("name") == "white"), None)
if old:   # (painted before: it is the last thing in the file)
    body = body[:j["bufferViews"][old["bufferView"]]["byteOffset"]]
    j["bufferViews"].pop(old["bufferView"])
    images.remove(old)
    j["textures"].pop()
body += b"\0" * (-len(body) % 4)
j["bufferViews"].append({"buffer": 0, "byteOffset": len(body), "byteLength": len(png)})
images.append({"name": "white", "bufferView": len(j["bufferViews"]) - 1, "mimeType": "image/png"})
j["textures"].append({"source": len(images) - 1})
for m in j["materials"]:
    if m["name"] in ("Blue eye", "Brown eye"):
        m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(j["textures"]) - 1}
body += png + b"\0" * (-len(png) % 4)
j["buffers"][0]["byteLength"] = len(body)
text = json.dumps(j, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
with open(FILE, "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(body)))
    f.write(struct.pack("<I4s", len(text), b"JSON") + text)
    f.write(struct.pack("<I4s", len(body), b"BIN\0") + body)
print("white", len(png), "bytes")
