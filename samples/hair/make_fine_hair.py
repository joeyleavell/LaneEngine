"""Grows the finest hair of the human head (data/human.glb, see make_skin_head.py):

    blender -b --factory-startup --disable-autoexec -P samples/hair/make_fine_hair.py

It writes data/human_edge.hair.glb, the short hair along the hairline, and human_fuzz.hair.glb, the down on the
face. Styles like any other: the scenes put them on the skin beside the hair, in every head's own color.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make
import make_brows
import make_human_hair

MM = 0.001
EYE = Vector((0.03214, -0.075, -0.024))
LIPS = -0.0975   # where they meet, in the middle
HIGH = 12 * MM   # how far into the hair the short ones along its edge go


def flat(v, n):
    """v along the skin."""
    return (v - n * v.dot(n)).normalized()


def hair(tree, p, way, bend, long, lift):
    """A guide from p along the skin, going from `way` over to `bend`, `lift` off it in the end."""
    q, g = p.copy(), [p.copy()]
    for k in range(1, 9):
        s = k / 8
        at, n, _, _ = tree.find_nearest(q)
        q = q + flat(way.lerp(bend, s), n) * (long / 8)
        at, n, _, _ = tree.find_nearest(q)
        q = at + n * (0.1 * MM + lift * s ** 0.8)
        g.append(q.copy())
    return g


def edge(tree):
    """Along the hairline from ear to ear: sparse and short on the outside, so that the hair has no edge."""
    rng = random.Random(11)
    round_, across, wide = 121, 9, 1.27

    def place(a, over):
        z = -make.hairline(Vector((math.sin(a), -math.cos(a), 0))) + over
        out = Vector((math.sin(a), -math.cos(a), 0))
        p, n, _, _ = tree.ray_cast(out * 0.3 + Vector((0, 0, z)), -out)
        return p, n

    def low(a):
        # (no line: it comes and goes)
        return (-2.5 + 2.0 * math.sin(a * 11 + 1) + 1.5 * math.sin(a * 23)) * MM

    rows = []
    for i in range(round_):
        a = -wide + 2 * wide * i / (round_ - 1)
        rows.append([place(a, low(a) + (HIGH - low(a)) * k / (across - 1))[0] for k in range(across)])
    points = [p for r in rows for p in r]
    faces = []
    for i in range(round_ - 1):
        for k in range(across - 1):
            a = i * across + k
            f = [a, a + across, a + across + 1, a + 1]
            u, v, w = points[f[0]], points[f[1]], points[f[3]]
            if (v - u).cross(w - u).dot(Vector((u.x, u.y, 0))) < 0:
                f.reverse()
            faces.append(f)
    guides = []
    for i in range(1000):
        a = rng.uniform(-wide, wide)
        share = rng.random()   # 0 on the outside
        p, n = place(a, low(a) + (HIGH - low(a)) * share)
        side = 1.0 if p.x > 0.014 else -1.0
        front = make.ease(1.1, 0.3, abs(a))
        # back with the hair in front, down before the ears
        way = Vector((side * 0.8, 0.8, 0.5 * front - 0.5 * (1 - front)))
        turn = rng.gauss(0, 0.45)
        t = flat(way, n)
        way = t * math.cos(turn) + n.cross(t) * math.sin(turn)
        long = (5 + 17 * share + rng.uniform(-2, 6)) * MM
        guides.append(hair(tree, p, way, way + Vector((side * 0.3, 0.5, -0.4)), long, rng.uniform(0.4, 2.2) * MM))
    return points, faces, guides


def bare(p, n):
    """Where the face has no down: the lids, the lips and the nostrils."""
    x = abs(p.x)
    lid = ((x - EYE.x) / 0.019) ** 2 + ((p.z - EYE.z) / 0.012) ** 2
    lip = (x / 0.029) ** 2 + ((p.z - LIPS) / 0.0115) ** 2
    nose = x < 0.017 and -0.076 < p.z < -0.058 and n.z < -0.35
    return (p.y < -0.05 and (lid < 1 or lip < 1)) or nose


def down(p):
    """(which way the face's down lies at p, how long it is in mm)."""
    side = 1.0 if p.x > 0 else -1.0
    x = abs(p.x)
    if p.z > 0.004:   # the forehead: up and out from the middle
        return Vector((side * (0.3 + x * 20), 0.5, 0.7 - x * 22)), 1.7
    if p.z < LIPS - 0.008 and x < 0.022:   # the chin
        return Vector((side * 0.4, 0.2, -1)), 1.8
    if p.z > LIPS and p.z < -0.066 and x < 0.024:   # over the lip
        return Vector((side * 0.9, 0.1, -0.7)), 1.9
    if x < 0.014:   # the nose
        return Vector((side * 0.6, 0.4, -0.6)), 0.9
    # the cheeks: back and down, longer toward the ears
    return Vector((side * 0.3, 0.7, -0.75)), 1.3 + 0.7 * make.ease(-0.065, 0.0, p.y)


def fuzz(tree, head):
    rng = random.Random(13)
    mesh = head.data
    keep, used, points = [], {}, []
    for f in mesh.polygons:
        c = f.center
        if c.z < -0.128 or c.y > 0.012 or abs(c.x) > 0.075 or make.hairline(c) > 0.002 or bare(c, f.normal):
            continue
        # (not what is inside: the sockets, the mouth, the nose)
        out = Vector((c.x, c.y - 0.02, 0)).normalized()
        hit, _, _, _ = tree.ray_cast(c + out * 0.2, -out)
        if hit is None or (hit - c).length > 0.002:
            continue
        for v in f.vertices:
            if v not in used:
                used[v] = len(points)
                points.append(mesh.vertices[v].co.copy())
        keep.append([used[v] for v in f.vertices])
    skin = make_brows.scalp("Face", points, keep)
    bpy.context.view_layer.update()
    guides = []
    for p, n in make.spread(skin, 950, 17)[:1000]:
        way, long = down(p)
        t = flat(way, n)
        turn = rng.gauss(0, 0.3)
        t = t * math.cos(turn) + n.cross(t) * math.sin(turn)
        long *= rng.uniform(0.8, 1.2) * MM
        guides.append(hair(tree, p, t, t, long, long * 0.3))
    return skin, guides


def main():
    make.clear()
    head = make_human_hair.human()
    fit = make_human_hair.fitted(head)   # (the hairline is that of the plain head's measures)
    head.data.transform(fit)
    bpy.context.view_layer.update()
    points, faces, guides = edge(make.tree_of(head))
    made = [make_brows.scalp("Scalp", points, faces), make.lines("Guides", guides)]
    for o in made:
        o.data.transform(fit.inverted())
    make.save("human_edge.hair", made)
    print("MADE edge", len(guides), "guides")
    head.data.transform(fit.inverted())
    bpy.context.view_layer.update()
    skin, guides = fuzz(make.tree_of(head), head)
    make.save("human_fuzz.hair", [skin, make.lines("Guides", guides)])
    print("MADE fuzz", len(skin.data.polygons), "faces,", len(guides), "guides")


if __name__ == "__main__":
    main()
