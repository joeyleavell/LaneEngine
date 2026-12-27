"""The inside of the human head's mouth: teeth, gums and a tongue, for make_face_rig.py, which puts them on
the skeleton. The upper teeth and their gum are the skull's; the lower ones and the tongue are the jaw's.

The head is modeled with a hollow behind its lips. Its wall is some 97 mm to the front at the upper lip
and 95 at the lower one, and the lips meet 95 mm below the head's middle: that is what the rows fit in.
"""

import math

import bmesh
import bpy
from mathutils import Vector, noise

MM = 0.001

# Each tooth from the middle to the side: its width, its height, its thickness at the gum, how far its
# edge is short of the row's, and its kind.
UPPER = [(8.6, 10.4, 6.6, 0.0, "incisor"), (6.7, 9.0, 6.0, 0.7, "incisor"), (7.7, 10.2, 7.6, 0.1, "canine"),
         (7.0, 8.4, 8.6, 0.8, "premolar"), (6.8, 7.8, 8.8, 1.0, "premolar"), (10.0, 7.2, 10.4, 1.2, "molar"),
         (9.4, 6.8, 10.2, 1.4, "molar")]
LOWER = [(5.4, 8.8, 5.6, 0.0, "incisor"), (6.0, 9.0, 5.8, 0.1, "incisor"), (6.9, 9.8, 7.0, -0.2, "canine"),
         (7.0, 8.4, 7.4, 0.5, "premolar"), (7.1, 8.0, 7.8, 0.8, "premolar"), (11.0, 7.4, 9.6, 1.0, "molar"),
         (10.4, 7.0, 9.4, 1.1, "molar")]


def ease(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Row:
    """A row of teeth along half an ellipse. In mm, in the head's space: x to its left, y to the back, z up."""

    def __init__(self, teeth, wide, deep, front, edge, down):
        self.teeth, self.edge, self.down = teeth, edge, down   # (down: 1 the upper row, whose teeth hang; -1 the lower)
        self.way, length = [], 0.0
        last = None
        for i in range(2001):
            a = math.pi / 2 * i / 2000
            p = Vector((wide * math.sin(a), front + deep * (1 - math.cos(a)), 0))
            length += (p - last).length if last else 0.0
            self.way.append((length, p))
            last = p
        self.at = []   # (the middle of each tooth on the way, and its half width)
        s = 0.0
        for w, *_ in teeth:
            self.at.append((s + w / 2, w / 2))
            s += w
        self.end = s

    def place(self, s):
        """The point at s along the row (less than 0: the right side), the way along and that to the inside."""
        side, far = (1 if s >= 0 else -1), abs(s)
        lo, hi = 0, len(self.way) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if self.way[m][0] <= far else (lo, m)
        (a, p), (b, q) = self.way[lo], self.way[hi]
        at = p + (q - p) * ((far - a) / (b - a))
        t = (q - p).normalized()
        t = Vector((t.x, t.y * side, 0))
        return Vector((at.x * side, at.y, 0)), t, Vector((-t.y, t.x, 0))


def tooth(row, k, side, points, faces):
    width, high, thick, short, kind = row.teeth[k]
    middle, half = row.at[k]
    at, along, inward = row.place(side * middle)
    along = along * side                         # away from the middle of the face
    up = row.down                               # from the edge to the gum
    uneven = noise.noise(Vector((k * 3.1, side * 5.7, row.down * 2.3)))
    turn = 0.05 * noise.noise(Vector((k * 1.7, side * 2.9, row.down * 7.1)))
    along, inward = along + inward * turn, inward - along * turn
    n, m = 40, 26
    first = len(points)
    edge = row.edge + up * (short + 0.25 * uneven)
    for i in range(m + 1):
        # v: 0 at the edge, 1 at the gum, and on into it; closer together where the edge is round
        v = (i / m) ** 1.6 * 1.45
        round_off = math.sqrt(max(1 - (1 - min(v / 0.10, 1.0)) ** 2, 0.0))
        neck = 0.80 if kind in ("incisor", "canine") else 0.88
        w = half * (1.0 - (1.0 - neck) * ease(0.35, 1.05, v)) * 0.995
        w *= 0.93 + 0.07 * ease(0.0, 0.25, v)
        if kind == "canine":
            w *= 0.55 + 0.45 * ease(-0.12, 0.34, v)
        if kind in ("incisor", "canine"):
            d = 1.3 + (thick - 1.3) * ease(-0.10, 1.05, v) ** 1.15
            back = 0.0
        else:
            d = thick * (0.80 + 0.20 * ease(0.0, 0.5, v))
            back = thick * 0.10 * (1 - ease(0.0, 0.5, v))
        # the front of it bulges a little over the gum
        front = 0.55 * (1 - math.sin(math.pi * min(0.18 + v * 0.62, 1.0))) + back
        w, d0 = w * (0.72 + 0.28 * round_off), d
        d = d * (0.35 + 0.65 * round_off)
        front += (d0 - d) * 0.45
        for j in range(n):
            a = 2 * math.pi * j / n
            c, s = math.cos(a), math.sin(a)
            power = 2 / 2.9
            x = math.copysign(abs(c) ** power, c) * w
            y = math.copysign(abs(s) ** power, s)
            # (narrower to the inside)
            x *= 1.0 - 0.16 * (y * 0.5 + 0.5)
            # (its corners off the face's front: the outer one more)
            across = x / half
            z = v * high
            if v < 0.3:
                corner = max(across, 0.0) ** 4 * 0.9 + max(-across, 0.0) ** 5 * 0.35
                z += corner * (1 - v / 0.3)
                if kind == "canine":
                    z += abs(across) * 1.7 * (1 - v / 0.3)
                if kind in ("premolar", "molar"):
                    lumps = 1 if kind == "premolar" else 2
                    z += 0.55 * (1 - abs(math.sin(math.pi * lumps * (across * 0.5 + 0.5)))) * (1 - v / 0.3)
            # two faint furrows down the front of the incisors
            deep = front + (y * 0.5 + 0.5) * d
            if kind == "incisor" and y < 0:
                deep += 0.10 * math.exp(-((abs(across) - 0.33) / 0.13) ** 2) * ease(1.0, 0.2, v)
            p = at + along * x + inward * deep
            points.append(Vector((p.x, p.y, edge + up * z)))
    ends = [len(points), len(points) + 1]
    for i in (0, m):
        ring = points[first + i * n:first + i * n + n]
        points.append(sum(ring, Vector()) / n)
    # (the groove between a back tooth's cusps)
    if kind in ("premolar", "molar"):
        points[ends[0]].z += up * 1.1
    for i in range(m):
        for j in range(n):
            a, b = first + i * n + j, first + i * n + (j + 1) % n
            faces.append([a, b, b + n, a + n])
    for j in range(n):
        faces.append([ends[0], first + (j + 1) % n, first + j])
        faces.append([ends[1], first + m * n + j, first + m * n + (j + 1) % n])


def gum(row, points, faces):
    """A ridge along the row that the teeth stand in, highest between them."""
    up = row.down
    n, first = 420, len(points)
    rings = 0
    for i in range(n + 1):
        s = (i / n * 2 - 1) * (row.end + 2.5)
        far = min(abs(s), row.end - 0.001)
        k = next(k for k, (c, h) in enumerate(row.at) if far <= c + h)
        middle, half = row.at[k]
        _, high, thick, short, _ = row.teeth[k]
        # (between two teeth what they have is mixed, or there would be a step)
        t = (far - middle) / half
        o = min(max(k + (1 if t > 0 else -1), 0), len(row.teeth) - 1)
        mix = 0.5 * abs(t) ** 3
        high = high + (row.teeth[o][1] - high) * mix
        thick = thick + (row.teeth[o][2] - thick) * mix
        short = short + (row.teeth[o][3] - short) * mix
        between = abs(t) ** 2.6
        neck = short + high - 2.9 * between
        at, _, inward = row.place(s)
        last = ease(row.end + 2.5, row.end, abs(s))
        lump = 0.25 * noise.noise(Vector((s * 0.35, row.down * 9.0, 0)))
        root = 0.35 * (1 - between)
        profile = [
            (4.2, high + short + 13.0), (2.2, high + short + 9.0), (0.55 - root + lump, high + short + 5.0),
            (-0.10 - root + lump * 0.5, high + short + 2.6), (-0.30 + 0.30 * between, neck + 1.1),
            (-0.22 + 0.45 * between, neck + 0.45), (0.10 + 0.75 * between, neck + 0.05), (0.9 + 0.9 * between, neck - 0.1),
            (thick * 0.5, neck + 0.6), (thick - 0.5, neck + 0.2), (thick + 0.5, neck + 0.9), (thick + 1.4, high + short + 3.0),
            (thick + 3.0, high + short + 7.0), (thick + 4.0, high + short + 13.0)]
        rings = len(profile)
        for d, z in profile:
            d = thick * 0.5 + (d - thick * 0.5) * (0.35 + 0.65 * last)
            z = z + (1 - last) * 3.0
            p = at + inward * d
            points.append(Vector((p.x, p.y, row.edge + up * z)))
    for i in range(n):
        for j in range(rings):
            a, b = first + i * rings + j, first + i * rings + (j + 1) % rings
            faces.append([a, b, b + rings, a + rings])
    for i in (0, n):
        faces.append([first + i * rings + j for j in range(rings)])


def tongue(points, faces):
    n, m, first = 48, 60, len(points)
    for i in range(m + 1):
        t = i / m                                  # from its tip to its root
        a = math.pi * t
        y = -84.0 + 25.0 * (1 - math.cos(a))
        full = math.sin(a) ** 0.55 if 0 < t < 1 else 0.0
        wide = full * (13.5 + 5.0 * ease(0.1, 0.6, t))
        high = full * (4.2 + 4.5 * ease(0.1, 0.7, t))
        middle = -101.0 + 4.0 * ease(0.0, 0.6, t)
        for j in range(n):
            b = 2 * math.pi * j / n
            c, s = math.cos(b), math.sin(b)
            x = math.copysign(abs(c) ** 0.85, c) * wide
            z = middle + s * high
            if s > 0:   # the furrow along the middle, and a rough top
                z -= 1.3 * math.exp(-(x / 2.6) ** 2) * full
                z += 0.16 * noise.noise(Vector((x * 0.9, y * 0.9, 3.0))) * full
            points.append(Vector((x, y, z)))
    for i in range(m):
        for j in range(n):
            a, b = first + i * n + j, first + i * n + (j + 1) % n
            faces.append([a, b, b + n, a + n])


def solid(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p * MM for p in points], [], faces)
    b = bmesh.new()
    b.from_mesh(mesh)
    # (each of them is closed)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(mesh)
    b.free()
    mesh.shade_smooth()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    return o


def mouth():
    """The teeth, and the gums with the tongue, and of each how many of its points come first and are the skull's."""
    upper = Row(UPPER, 28.0, 48.0, -94.4, -97.0, 1)
    lower = Row(LOWER, 25.8, 45.0, -91.6, -96.2, -1)
    # (a file has its meshes by name, and scenes count on the order: head, tears, teeth, tongue)
    out = []
    points, faces, skull = [], [], 0
    for row in (upper, lower):
        for k in range(len(row.teeth)):
            for side in (1, -1):
                tooth(row, k, side, points, faces)
        skull = skull or len(points)
    out.append((solid("Teeth", points, faces), skull))
    points, faces = [], []
    gum(upper, points, faces)
    skull = len(points)
    gum(lower, points, faces)
    tongue(points, faces)
    out.append((solid("Tongue", points, faces), skull))
    return out
