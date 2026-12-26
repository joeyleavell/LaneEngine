"""What makes the human head's eyes wet (data/human.glb, see make_skin_head.py):

    blender -b --factory-startup --disable-autoexec -P samples/hair/make_wet_eyes.py

It writes data/eye_tears.glb, the line of water where the ball meets the lids, and eye_flesh.glb, the
pink flesh in the eyes' corners. Both are for the two eyes at once, in the head's space.
"""

import math
import os
import sys

import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make
from make_brows import BALL, EYE, MM, lids, save_mesh, seen, smoothed

ACROSS = 7   # points of the water's section


def ball(x, z, out=0.0):
    """The eyeball's front at x, z, and `out` meters off it."""
    d = BALL * BALL - (x - EYE.x) ** 2 - (z - EYE.z) ** 2
    p = Vector((x, EYE.y - math.sqrt(max(d, 0)), z))
    return p + (p - EYE).normalized() * out


def facing(points, faces, first):
    for f in faces[first:]:
        a, b, c = (points[i] for i in f[:3])
        at = EYE if a.x > 0 else Vector((-EYE.x, EYE.y, EYE.z))
        if (b - a).cross(c - a).dot(a - at) < 0:
            f.reverse()


def tears(tree):
    points, faces = [], []
    xs = [EYE.x + i * 0.2 * MM for i in range(-60, 66)]
    found = [(x, e) for x, e in ((x, lids(tree, x)) for x in xs) if e]
    print("LIDS", len(found))
    for up, high in ((-1, 0.50), (1, 0.28)):
        edge = smoothed([e[1] if up > 0 else e[0] for _, e in found])
        skin = [seen(tree, x, z + up * 0.30 * MM)[0] for (x, _), z in zip(found, edge)]
        depth = smoothed([p.y for p in skin])
        for side in (1, -1):
            first, start = len(points), len(faces)
            for i, ((x, _), z) in enumerate(zip(found, edge)):
                s = i / (len(found) - 1)
                full = make.ease(0, 0.08, s) * make.ease(1, 0.94, s)
                uneven = 1 + 0.18 * noise.noise(Vector((x / MM * 0.5, up * 7.0, 0)))
                a = ball(x, z - up * high * full * uneven * MM, 0.015 * MM)
                b = Vector((x, depth[i] - 0.02 * MM, z + up * 0.22 * full * MM))
                deep = ball(x, z, 0.12 * MM)
                for k in range(ACROSS):
                    t = k / (ACROSS - 1)
                    p = a * (1 - t) ** 2 + deep * (2 * t * (1 - t)) + b * t * t
                    points.append(Vector((p.x * side, p.y, p.z)))
            for i in range(len(found) - 1):
                for k in range(ACROSS - 1):
                    q = first + i * ACROSS + k
                    faces.append([q, q + 1, q + 1 + ACROSS, q + ACROSS])
            facing(points, faces, start)
    return points, faces


def lump(points, faces, at, size, rough, seed):
    """An uneven ball of flesh, for both eyes."""
    n, m = 28, 18
    for side in (1, -1):
        first, start = len(points), len(faces)
        for i in range(m + 1):
            for k in range(n):
                a, b = math.pi * i / m, 2 * math.pi * k / n
                w = Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)))
                r = 1 + rough * noise.noise(w * 1.6 + Vector((seed, 0, 0))) + rough * 0.4 * noise.noise(w * 4.0)
                p = at + Vector((w.x * size[0], w.y * size[1], w.z * size[2])) * r
                points.append(Vector((p.x * side, p.y, p.z)))
        for i in range(m):
            for k in range(n):
                f = [first + i * n + k, first + i * n + (k + 1) % n, first + (i + 1) * n + (k + 1) % n, first + (i + 1) * n + k]
                a, b, c, d = (points[j] for j in f)
                middle = Vector((at.x * side, at.y, at.z))
                if (c - a).cross(d - b).dot((a + b + c + d) / 4 - middle) < 0:
                    f.reverse()
                faces.append(f)


def flesh(tree):
    points, faces = [], []
    ends = []
    for way in (-1, 1):
        last = None
        for i in range(0, 130):
            x = EYE.x + way * i * 0.1 * MM
            e = lids(tree, x)
            if e:
                last = (x, (e[0] + e[1]) / 2)
        ends.append(last)
    (xi, zi), (xo, zo) = ends
    print("CORNERS", (xi - EYE.x) / MM, (zi - EYE.z) / MM, (xo - EYE.x) / MM, (zo - EYE.z) / MM)
    front = ball(xi + 0.8 * MM, zi).y - 0.45 * MM
    lump(points, faces, Vector((xi + 0.1 * MM, front + 1.5 * MM, zi - 0.15 * MM)), (1.9 * MM, 1.5 * MM, 1.55 * MM), 0.22, 3)
    front = ball(xo - 0.2 * MM, zo).y - 0.05 * MM
    lump(points, faces, Vector((xo + 0.7 * MM, front + 1.3 * MM, zo)), (1.3 * MM, 1.3 * MM, 1.7 * MM), 0.10, 9)
    return points, faces


def main():
    make.clear()
    bpy.ops.import_scene.gltf(filepath=os.path.join(make.HERE, "data", "human.glb"))
    tree = make.tree_of(next(o for o in bpy.context.selected_objects if o.type == "MESH"))
    for name, grow in (("eye_tears", tears), ("eye_flesh", flesh)):
        save_mesh(name, *grow(tree))


if __name__ == "__main__":
    main()
