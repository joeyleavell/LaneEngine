"""Paints the skin of data/human.glb: its color, its pores and how it shines.

    blender -b --factory-startup --disable-autoexec -P samples/hair/make_skin.py

It writes data/skin_color.png, skin_n.png and skin_mr.png, which the skin*.lmat files use. All of it
is made here from noise and from where things are on the face; no photograph is in it.
"""

import os
from concurrent.futures import ThreadPoolExecutor

import bpy
import numpy as np

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SIZE = int(os.environ.get("SKIN_SIZE", 4096))   # the bumps; color and shine are half of it
PER_METER = 1.4    # of the texture's width, on the face
MM = PER_METER * SIZE / 1000.0   # pixels

F = np.float32


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blob(p, at, size):
    """1 in the middle of an ellipsoid (meters), softly 0 outside."""
    d = sum(((p[..., i] - at[i]) / size[i]) ** 2 for i in range(3))
    return np.exp(-d)


def both(p, at, size):
    return blob(p, at, size) + blob(p, (-at[0], at[1], at[2]), size)


def hashed(ix, iy, iz, seed):
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 13)) & 0xFFFFFF).astype(F) / F(0xFFFFFF)


def noise(p, size, seed):
    """-1..1, in space (so no seams), `size` meters a bump."""
    q = p / size + 1000.0
    i = np.floor(q).astype(np.int64)
    f = (q - i).astype(F)
    f = f * f * (3 - 2 * f)
    out = 0
    for c in range(8):
        d = (c & 1, c >> 1 & 1, c >> 2)
        w = 1
        for a in range(3):
            w = w * (f[..., a] if d[a] else 1 - f[..., a])
        out = out + w * hashed(i[..., 0] + d[0], i[..., 1] + d[1], i[..., 2] + d[2], seed)
    return out * 2 - 1


def octaves(p, size, seed, n=3):
    return sum(noise(p, size / 2**k, seed + k) * 0.5**k for k in range(n)) / 1.4


def cells(uv, size, seed):
    """Of points scattered `size` pixels apart: how far the nearest is, how much farther the next
    one (0 on the line between), and the nearest one's own random number."""
    q = uv / size
    i = np.floor(q).astype(np.int64)
    f = (q - i).astype(F)
    one = np.full(f.shape[:-1], 9, F)
    two = one.copy()
    own = np.zeros_like(one)
    for y in (-1, 0, 1):
        for x in (-1, 0, 1):
            a, b = i[..., 0] + x, i[..., 1] + y
            dx = x + hashed(a, b, 0, seed) - f[..., 0]
            dy = y + hashed(a, b, 0, seed + 1) - f[..., 1]
            d = np.sqrt(dx * dx + dy * dy)
            closer = d < one
            two = np.where(closer, one, np.minimum(two, d))
            own = np.where(closer, hashed(a, b, 0, seed + 2), own)
            one = np.where(closer, d, one)
    return one * size, (two - one) * size, own


def laid_out(size):
    """Where each pixel is on the head (meters; z up, the face toward -y), and where there is any."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(DATA, "human.glb"))
    o = next(o for o in bpy.data.objects if o.type == "MESH")
    m = o.data
    m.calc_loop_triangles()
    uv = np.zeros(len(m.loops) * 2, F)
    m.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * size - 0.5
    at = np.zeros(len(m.vertices) * 3, F)
    m.vertices.foreach_get("co", at)
    at = at.reshape(-1, 3)
    p = np.zeros((size, size, 3), F)
    there = np.zeros((size, size), bool)
    for t in m.loop_triangles:
        a, b, c = uv[list(t.loops)]
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1, size)
        whole = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(whole) < 1e-9:
            continue
        y, x = np.mgrid[y0:y1, x0:x1]
        v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / whole
        w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / whole
        u = 1 - v - w
        s = (u > -0.01) & (v > -0.01) & (w > -0.01)
        k = at[list(t.vertices)]
        p[y0:y1, x0:x1][s] = (u[..., None] * k[0] + v[..., None] * k[1] + w[..., None] * k[2])[s]
        there[y0:y1, x0:x1] |= s
    # a rim around each piece, for the smaller copies of the picture
    for _ in range(12):
        for axis, by in ((0, 1), (0, -1), (1, 1), (1, -1)):
            q, h = np.roll(p, by, axis), np.roll(there, by, axis)
            new = h & ~there
            p[new] = q[new]
            there = there | h
    return p, there, at


def write(name, rgb):
    h, w = rgb.shape[:2]
    i = bpy.data.images.new(name, w, h, alpha=False)
    full = np.ones((h, w, 4), F)
    full[..., :3] = np.clip(rgb, 0, 1)
    i.pixels.foreach_set(full.ravel())
    i.filepath_raw = os.path.join(DATA, name + ".png")
    i.file_format = "PNG"
    i.save()


def half(a):
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


if __name__ == "__main__":
    p, there, points = laid_out(SIZE)
    nose = points[np.argmin(points[:, 1])]
    rows, columns = np.nonzero(there)
    # (an ear has a piece of the picture to itself, at its left edge)
    of_ear = p[int(0.55 * SIZE):int(0.65 * SIZE), int(0.03 * SIZE):int(0.10 * SIZE)].reshape(-1, 3)
    ear = np.abs(np.median(of_ear, 0)) * (1, 0, 0) + np.median(of_ear, 0) * (0, 1, 1)
    print("NOSE", nose, "EAR", ear)


def paint(part):
    """The height (millimeters), color (linear) and roughness of some of the pixels."""
    p = everywhere[part]
    x, y = columns[part].astype(F), rows[part].astype(F)
    uv = np.stack([x, y], -1)
    u, v = x / SIZE, y / SIZE

    # --- where things are
    in_front = smooth(-0.01, -0.06, p[..., 1])
    lips_at = ((u - 0.5) / 0.044) ** 2 + ((v - 0.621) / np.where(v > 0.621, 0.021, 0.024)) ** 2
    wobble = 0.12 * noise(p, 0.004, 90)
    lips = smooth(1.18, 0.82, lips_at + wobble)
    nose_mask = blob(p, nose + (0, 0.008, 0.002), (0.019, 0.022, 0.016))
    wings = both(p, (0.015, nose[1] + 0.018, nose[2] - 0.004), (0.008, 0.012, 0.010))
    cheeks = both(p, (0.046, -0.072, nose[2] + 0.002), (0.025, 0.040, 0.022))
    under_eyes = both(p, (0.030, -0.085, -0.040), (0.017, 0.020, 0.0075))
    lids = both(p, (0.032, -0.085, -0.020), (0.018, 0.020, 0.010))
    corners = both(p, (0.0205, -0.082, -0.0265), (0.0032, 0.010, 0.0028))
    # the lids' edges: skin that touches the ball
    off = np.sqrt((np.abs(p[..., 0]) - 0.03214) ** 2 + (p[..., 1] + 0.075) ** 2 + (p[..., 2] + 0.024) ** 2) - 0.012
    wet = smooth(0.0011, 0.0004, off) * smooth(-0.076, -0.079, p[..., 1])
    chin = blob(p, (0, -0.095, -0.127), (0.020, 0.03, 0.014))
    forehead = blob(p, (0, -0.095, 0.030), (0.050, 0.05, 0.026))
    ears = np.clip(1.5 * both(p, ear, (0.013, 0.021, 0.034)), 0, 1)
    oily = np.clip(nose_mask + 0.7 * forehead + 0.5 * chin + 0.35 * cheeks, 0, 1)

    # --- the bumps, in millimeters up
    pore_at, _, pore = cells(uv, 0.95 * MM, 3)
    open_ = 0.35 + 0.65 * np.clip(1.2 * nose_mask + 0.9 * wings + 0.9 * cheeks + 0.45 * forehead + 0.5 * chin, 0, 1)
    wide = (0.16 + 0.17 * pore * open_) * MM
    pits = np.exp(-((pore_at / wide) ** 2)) * smooth(0.12, 0.4, pore) * open_ * (1 - lips)
    warped = uv + np.stack([noise(p, 0.003, 11), noise(p, 0.003, 12)], -1) * 0.5 * MM
    _, line, _ = cells(warped, 1.25 * MM, 21)
    _, fine, _ = cells(warped, 0.62 * MM, 31)
    lines = np.exp(-line / (0.13 * MM)) + 0.6 * np.exp(-fine / (0.11 * MM))
    stretch = np.stack([u * SIZE / (0.85 * MM), v * SIZE / (6.0 * MM), np.zeros_like(u)], -1)
    creases = -np.abs(noise(stretch + noise(p, 0.004, 41)[..., None] * 0.6, 1.0, 40))
    height = (
        -0.065 * pits
        - 0.011 * lines * (1 - lips)
        + 0.055 * octaves(p, 0.0045, 50) * (1 - lips)
        + 0.10 * creases * lips
    )

    # --- the color (linear): how much blood and how much brown is in it
    red = (
        0.55 * cheeks + 0.62 * nose_mask + 0.55 * wings + 0.6 * ears + 0.35 * chin + 0.35 * lids
        + 0.35 * corners
    ) * (1 + 0.45 * octaves(p, 0.011, 60))
    red = red + 0.24 * octaves(p, 0.016, 63) + 0.20 * octaves(p, 0.0035, 66, 2)
    brown = 0.20 * octaves(p, 0.030, 70) + 0.13 * octaves(p, 0.0022, 73, 2) + 0.55 * under_eyes + 0.12 * forehead
    spot_at, _, spot = cells(uv, 4.2 * MM, 80)
    freckles = smooth(1.0, 0.45, spot_at / ((0.35 + 0.65 * spot) * MM)) * smooth(0.45, 0.8, spot)
    brown = brown + freckles * (0.10 + 0.75 * np.clip(cheeks + 0.8 * nose_mask + 0.3 * forehead, 0, 1))
    mole_at, _, mole = cells(uv, 62 * MM, 86)
    moles = smooth(1.0, 0.6, mole_at / (0.95 * MM)) * (mole > 0.6)
    brown = brown + 1.9 * moles * (1 - lips)

    skin = np.array([0.560, 0.345, 0.245], F)
    blood = np.array([0.16, 0.62, 0.52], F)      # what each takes away of red, green and blue
    melanin = np.array([0.42, 0.68, 0.95], F)
    color = skin * np.exp(-red[..., None] * blood * 0.85 - brown[..., None] * melanin * 0.55)
    lip = np.array([0.400, 0.160, 0.135], F) * (1 + 0.16 * octaves(p, 0.003, 95) + 0.22 * creases)[..., None]
    color = color + (lip - color) * (lips * 0.85)[..., None]
    color = color + (np.array([0.60, 0.27, 0.22], F) - color) * (0.7 * wet)[..., None]
    color = color * (1 - 0.16 * pits - 0.035 * lines * (1 - lips))[..., None]

    # --- the shine: oil on the forehead, the nose and the chin, dry elsewhere
    rough = 0.56 - 0.17 * oily + 0.07 * octaves(p, 0.010, 100) + 0.05 * octaves(p, 0.0025, 104, 2)
    rough = rough + 0.10 * pits
    rough = rough + (0.36 + 0.06 * octaves(p, 0.003, 108) - rough) * lips
    rough = rough - 0.12 * corners
    rough = rough + (0.20 - rough) * wet
    return height, color, rough


if __name__ == "__main__":
    everywhere = p[there]
    parts = [slice(i, i + 150000) for i in range(0, len(everywhere), 150000)]
    with ThreadPoolExecutor(12) as pool:
        done = list(pool.map(paint, parts))


    def whole(which, empty):
        out = np.full((SIZE, SIZE) + np.shape(empty), empty, F)
        out[there] = np.concatenate([d[which] for d in done])
        return out


    height = whole(0, 0.0)
    slope = 0.5 * MM
    nx = -(np.roll(height, -1, 1) - np.roll(height, 1, 1)) * slope
    ny = -(np.roll(height, -1, 0) - np.roll(height, 1, 0)) * slope
    nx, ny = np.where(there, nx, 0), np.where(there, ny, 0)
    nz = 1 / np.sqrt(1 + nx * nx + ny * ny)
    write("skin_n", np.stack([nx * nz, ny * nz, nz], -1) * 0.5 + 0.5)

    color = half(whole(1, (0.560, 0.345, 0.245)))
    write("skin_color", np.where(color < 0.0031308, color * 12.92, 1.055 * np.maximum(color, 1e-6) ** (1 / 2.4) - 0.055))
    rough = half(whole(2, 0.56))
    write("skin_mr", np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], -1))
    print("DONE")
