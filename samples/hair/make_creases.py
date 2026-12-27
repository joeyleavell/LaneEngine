"""Paints the creases of data/human_face.glb's skin, which show as the face moves:

    blender -b --factory-startup --disable-autoexec -P samples/hair/make_creases.py

It writes data/skin_creases.png: x and y of two normal maps, for a material's "creases". Red and
green are for brows that go up, eyes that narrow and cheeks and lips that are drawn; blue and alpha
for a frown and for lids that are shut. How much of them shows, and where, is up to the joints
(eng/scene/face.lane: crease_at). Painted at full depth: idle faces seldom get to half of it.
"""

import os
import sys
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("SKIN_SIZE", "2048")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

from make_skin import DATA, F, MM, SIZE, laid_out, noise, octaves, smooth


def groove(d, wide):
    """A crease `d` mm away, `wide` mm: down in the middle, with the skin it pushes up at its sides."""
    return -np.exp(-((d / wide) ** 2)) + 0.33 * np.exp(-((d / (2.6 * wide)) ** 2))


def soft(d, wide):
    """A fold: wider, and nothing stands up beside it."""
    return -0.75 * np.exp(-((d / wide) ** 2)) - 0.25 * np.exp(-((d / (0.4 * wide)) ** 2))


def along(x, z, points):
    """How far x, z (mm) is from a line through `points`, and how much of its way that is."""
    best, way = np.full(x.shape, 1e3, F), np.zeros(x.shape, F)
    n = len(points) - 1
    for i, ((ax, az), (bx, bz)) in enumerate(zip(points, points[1:])):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        d = np.hypot(x - ax - t * dx, z - az - t * dz)
        way = np.where(d < best, (i + t) / n, way)
        best = np.minimum(best, d)
    return best, way


def ends(t, a=0.18, b=0.18):
    return smooth(0, a, t) * smooth(1, 1 - b, t)


def curve(points, n=14):
    """Smooth, through three or four places (Bezier)."""
    p = np.array(points, float)
    out = []
    for t in np.linspace(0, 1, n):
        q = p
        while len(q) > 1:
            q = q[:-1] + (q[1:] - q[:-1]) * t
        out.append(tuple(q[0]))
    return out


def paint(p):
    """The heights (mm) of both sets at places p (meters)."""
    side = np.where(p[..., 0] > 0, 1, 0)
    # (no line is straight, nor the same on both sides)
    bend = 1.1 * octaves(p, 0.013, 200) + 0.35 * noise(p, 0.004, 210)
    x = np.abs(p[..., 0]) * 1000 + 0.8 * octaves(p, 0.014, 220) + 0.6 * side
    y, z = p[..., 1] * 1000, p[..., 2] * 1000 + bend
    front = smooth(-45, -62, y)
    broken = 0.72 + 0.45 * octaves(p, 0.010, 230)

    # --- raised, narrowed, drawn
    a = np.zeros(x.shape, F)
    for k, (h, deep, reach) in enumerate(((9, 0.16, 46), (15.5, 0.26, 50), (23, 0.30, 50), (31, 0.26, 46), (39, 0.16, 40))):
        arch = h + 2.5 * np.sin(np.clip(x, 0, 60) / 60 * np.pi) - (x / 34.0) ** 2
        a += deep * groove(z - arch, 0.75) * smooth(reach + 8, reach - 14, x) * broken * front
    # beside the eye: x and how far back it goes, along the skin
    out = np.where(x > 47, 47 + np.hypot(x - 47, np.maximum(y + 70, 0)), x)
    for turn, near, long, deep in ((38, 6, 19, 0.13), (17, 5, 23, 0.20), (-3, 5, 23, 0.22), (-23, 6, 20, 0.18), (-42, 7, 16, 0.11)):
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        u, v = out - 47, z + 26
        t = (u * c + v * s - near) / (long - near)
        d = -u * s + v * c + 0.02 * (u * u) * (-1 if turn > 0 else 1)
        a += deep * groove(d, 0.55) * ends(t, 0.3, 0.6) * broken
    # under the eye, around the ball
    ex, ez = x - 32, z + 24
    r = np.hypot(ex, ez * 1.25)
    below = smooth(-4, -9, ez) * smooth(19, 10, np.abs(ex)) * front
    for far, deep in ((16.0, 0.07), (18.4, 0.10), (21.2, 0.09)):
        a += deep * groove(r - far, 0.5) * below * broken
    # from the nose down past the mouth
    # (and the cheek that bulges over it: joints that shift skin do not turn its normals, so that is here)
    line = curve(((17, -66), (24, -75), (33, -86), (36, -106)))
    d, t = along(x, z, line)
    past = np.where(x > np.interp(z, [q[1] for q in line[::-1]], [q[0] for q in line[::-1]]), d, -d)
    a += 2.0 * soft(past, 1.9) * ends(t, 0.4, 0.6) * (0.8 + 0.2 * broken) * front
    a += 3.2 * smooth(-3, 12, past) * smooth(34, 12, past) * ends(t, 0.3, 0.6) * smooth(-40, -56, z) * front
    d, t = along(x, z, curve(((29.5, -93), (32, -97), (31.5, -105))))
    a += 0.20 * soft(d, 1.0) * ends(t, 0.5, 0.5) * front
    # across the lips
    lips = np.exp(-(((z + 97) / 9) ** 2)) * smooth(27, 17, x) * front
    a += 0.07 * lips * -np.abs(noise(np.stack([p[..., 0] / 1.5, p[..., 1] * 0.1, p[..., 2] / 12], -1) * 1000, 1.0, 240))

    # --- a frown, and lids that are shut
    b = np.zeros(x.shape, F)
    for foot, top, deep in (((8.5, -11), (7.0, 13), 0.36), ((13.0, -5), (12.5, 8), 0.15)):
        lean = 0.75 + 0.35 * side
        d, t = along(x, z, curve((foot, (foot[0] - 1.8, (foot[1] + top[1]) / 2), top)))
        b += deep * lean * soft(d, 1.35) * ends(t, 0.45, 0.55) * (0.6 + 0.4 * broken) * front
    d, t = along(x, z, [(-1, -17), (6, -16), (9, -14.5)])
    b += 0.16 * groove(d, 0.7) * smooth(1, 0.6, t) * front
    lid = smooth(16, 13, r) * smooth(2.5, 5, ez) * front
    b += 0.035 * np.sin((r + 0.5 * noise(p, 0.005, 250)) * 2 * np.pi / 1.7) * lid * broken
    return np.stack([a, b], -1)


def main():
    p, there, points = laid_out(SIZE)
    print("NOSE", points[np.argmin(points[:, 1])] * 1000)
    all_ = p[there]
    parts = [all_[i:i + 100000] for i in range(0, len(all_), 100000)]
    with ThreadPoolExecutor(12) as pool:
        done = np.concatenate(list(pool.map(paint, parts)))
    height = np.zeros((SIZE, SIZE, 2), F)
    height[there] = done
    out = []
    for k in (0, 1):
        h = height[..., k]
        nx = -(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * MM
        ny = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * MM
        # (nothing at the pieces' edges, where the next pixel is elsewhere)
        inside = there.copy()
        for axis, by in ((0, 1), (0, -1), (1, 1), (1, -1)):
            inside &= np.roll(there, by, axis)
        nx, ny = np.where(inside, nx, 0), np.where(inside, ny, 0)
        n = 1 / np.sqrt(1 + nx * nx + ny * ny)
        print("SLOPE", k, float(np.hypot(nx, ny).max()))
        out += [nx * n, ny * n]
    rgba = np.stack(out, -1) * 0.5 + 0.5
    i = bpy.data.images.new("skin_creases", SIZE, SIZE, alpha=True)
    i.pixels.foreach_set(np.clip(rgba, 0, 1).astype(F).ravel())
    i.filepath_raw = os.path.join(DATA, "skin_creases.png")
    i.file_format = "PNG"
    i.save()
    print("DONE")


if __name__ == "__main__":
    main()
