"""Gives the human head (data/human.glb, see make_skin_head.py) joints for its lids and eyes:

    blender -b --factory-startup --disable-autoexec -P samples/hair/make_face_rig.py

It writes data/human_face.glb: the head, the water along its lids (make_wet_eyes.py) and the
inside of its mouth (make_teeth.py), on one skeleton with the names that an animator's idle eyes
look for (eng/scene/face.lane):

    Chest, Neck, Head             for breath and for a head that turns: the foot of the bust stays
    Eye.L, Eye.R                  turn about the middle of the eyeball; the scene's eyes are on them
    LidUpper.L.1 ... LidUpper.L.4   a chain at that same place. Each turns a quarter of the way, so
                                  that skin that goes half the way still slides over the ball
    LidLower.L
    Jaw                           turns at the ears; LipLower is on it
    LipUpper, LipLower, LipCorner.L, Cheek.L, BrowIn.L, BrowOut.L
                                  shift the skin about them by a millimeter or two
    Squint.L                      by the outer corner of the eye: only says how creased the skin is

A lid is shut when its joints have turned CLOSED and RAISED. The weights say how far each part of
the skin goes then: above every point of the lower lid's edge the upper one comes just down to it.
"""

import heapq
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make
from make_brows import BALL, EYE, MM, lids, seen, smoothed
from make_teeth import mouth as inside_of_mouth
from make_wet_eyes import tears

CLOSED, RAISED = 48.0, 5.0   # degrees, as face.lane has them
CHEST, NECK, SKULL = Vector((0, 0.03, -0.25)), Vector((0, 0.045, -0.20)), Vector((0, 0.005, -0.075))
JAW = Vector((0, -0.005, -0.055))
OVER = 1.5                   # degrees that the upper lid goes past the lower one's edge
LINKS = 4
# From the nose down past the mouth, x and z in mm: a cheek that rises folds over it (make_creases.py paints it there).
FOLD = [(15, -62), (18, -70), (25, -76.5), (31, -86), (35, -96), (36, -108)]


def up_angle(y, z):
    """How far up a place is, in degrees, seen from the middle of the ball."""
    return math.degrees(math.atan2(z - EYE.z, EYE.y - y))


def edge_angle(tree, x, z, way):
    """That of the lid's edge at x, z: of the first skin from there on, not what is seen between them."""
    for k in range(1, 20):
        p = seen(tree, x, z + way * k * 0.05 * MM)[0]
        if p and p.y < EYE.y:
            return up_angle(p.y, p.z)
    return up_angle(EYE.y - BALL, z)


class Opening:
    """The edges of the lids, as angles, by x."""

    def __init__(self, tree):
        found = [(i, lids(tree, EYE.x + i * 0.25 * MM)) for i in range(-60, 61)]
        found = [(i, e) for i, e in found if e]
        self.xs = [EYE.x + i * 0.25 * MM for i, _ in found]
        # (past what is seen of the ball: the pink corner by the nose, and the skin where the lids meet)
        self.ends = (self.xs[0] - 3.6 * MM, self.xs[-1] + 2.4 * MM)   # (pocket finds the first)
        edges = []
        for k, way in ((0, -1), (1, 1)):
            z = smoothed([e[k] for _, e in found])
            edges.append(smoothed([edge_angle(tree, x, h, way) for x, h in zip(self.xs, z)]))
        self.low, self.high = edges
        self.pocket(tree)
        print("OPEN", max(h - l for l, h in zip(self.low, self.high)))

    def pocket(self, tree):
        """Goes on toward the nose, where no ball is seen: the pink corner lies in a pocket, and the lids
        go around it, lower than by the ball."""
        def rim(x):
            row = [(seen(tree, x, z * 0.05 * MM)[0], z * 0.05 * MM) for z in range(-640, -470)]
            row = [(p.y, z) for p, z in row if p]
            inside = [k for k, (_, z) in enumerate(row) if -30 * MM < z < -25.5 * MM]
            k = max(inside, key=lambda k: row[k][0])
            deep = row[k][0]
            if deep + 84.35 * MM < 0.35 * MM:
                return None
            out = []
            for way in (-1, 1):
                j = k
                while 0 < j < len(row) - 1 and row[j][0] > deep - 0.75 * (deep + 84.35 * MM):
                    j += way
                out.append(up_angle(*row[j]) + way)
            return out

        step, first = 0.25 * MM, self.xs[0]
        # (over the first of the ball the one goes over into the other)
        low, high = rim(first - step)
        for k in range(10):
            self.low[k] = min(self.low[k], low + (self.low[10] - low) * k / 10)
            self.high[k] = max(self.high[k], high + (self.high[10] - high) * k / 10)
        k = 1
        while (found := rim(first - k * step)) and k < 24:
            self.xs.insert(0, first - k * step)
            self.low.insert(0, found[0])
            self.high.insert(0, found[1])
            k += 1
        self.low, self.high = smoothed(self.low), smoothed(self.high)
        self.ends = (self.xs[0] - 0.8 * MM, self.ends[1])
        for x, l, h in list(zip(self.xs, self.low, self.high))[:30:2]:
            print("POCKET", round(x / MM, 2), round(l, 1), round(h, 1))

    def at(self, x):
        """The lower edge, the upper one, and how much of the way they go to shut."""
        xs = self.xs
        if x <= xs[0] or x >= xs[-1]:
            i = 0 if x <= xs[0] else -1
            end = self.ends[i]
            left = max(1 - abs(x - xs[i]) / abs(end - xs[i]), 0)
            low, high = self.low[i], self.high[i]
            middle = (low + high) / 2
            low, high = middle + (low - middle) * left, middle + (high - middle) * left
            return low, high, (high - low + OVER * left) / (CLOSED + RAISED)
        k = min(int((x - xs[0]) / (xs[1] - xs[0])), len(xs) - 2)
        t = (x - xs[k]) / (xs[1] - xs[0])
        low = self.low[k] + (self.low[k + 1] - self.low[k]) * t
        high = self.high[k] + (self.high[k + 1] - self.high[k]) * t
        return low, high, (high - low + OVER) / (CLOSED + RAISED)


def head_shares(o, opening):
    """For each vertex how far it goes with the upper and the lower lid (0..1), and which side."""
    v = [x.co for x in o.data.vertices]
    # (a place has a vertex on each side of a seam)
    ids, names = [], {}
    for p in v:
        ids.append(names.setdefault((round(p.x * 1e6), round(p.y * 1e6), round(p.z * 1e6)), len(names)))
    n = len(names)
    share, free = [[0.0, 0.0] for _ in range(n)], [False] * n
    for i, p in enumerate(v):
        x = abs(p.x)
        if abs(x - EYE.x) > 24 * MM or p.y > EYE.y + 2 * MM or abs(p.z - EYE.z) > 32 * MM:
            continue
        a = up_angle(p.y, p.z)
        low, high, much = opening.at(x)
        middle = low + (high - low) * 0.4
        if a > middle:
            # (the brow stays where it is)
            still = make.ease(19 * MM, 11 * MM, p.z - EYE.z)
            share[ids[i]] = [much * make.ease(30, 6, a - high) * still if a > high else much, 0.0]
        else:
            share[ids[i]] = [0.0, much * make.ease(28, 5, low - a) if a < low else much]
        # away from the edges it may be smoothed
        free[ids[i]] = (a > high + 3 and p.z < EYE.z + 17 * MM) or a < low - 3
    near = [set() for _ in range(n)]
    for e in o.data.edges:
        a, b = (ids[k] for k in e.vertices)
        if a != b:
            near[a].add(b)
            near[b].add(a)
    for _ in range(8):
        new = [list(s) for s in share]
        for i in range(n):
            if free[i] and near[i]:
                for k in (0, 1):
                    new[i][k] = share[i][k] * 0.4 + 0.6 * sum(share[j][k] for j in near[i]) / len(near[i])
        share = new
    return [(share[ids[i]], p.x > 0) for i, p in enumerate(v)]


def head_part(p):
    """What of the skin at p goes with the bust's foot, the chest, the neck and the head."""
    # from under the chin up to the nape
    over = p.z - (-0.140 + (p.y + 0.06) * 0.385)
    head = make.ease(-0.045, 0.002, over)
    neck = make.ease(-0.232, -0.160, p.z)
    foot = make.ease(-0.236, -0.264, p.z)
    return {"Foot": foot * (1 - neck), "Chest": (1 - foot) * (1 - neck), "Neck": neck * (1 - head), "Head": neck * head}


class Mouth:
    """Where the lips meet, by x (it is shut in the model, but the lips are apart: a hollow is behind)."""

    def __init__(self, tree):
        rows = []
        for i in range(0, 40):
            hits = [(seen(tree, i * MM, z * 0.1 * MM)[0], z * 0.1 * MM) for z in range(-1010, -930)]
            p, z = max(((p, z) for p, z in hits if p), key=lambda h: h[0].y)
            inside = -1010 * 0.1 * MM < z < -931 * 0.1 * MM
            if not inside:
                break
            rows.append((z, p.y))
        self.line = smoothed([z for z, _ in rows])
        self.front = [y for _, y in rows]
        self.corner = min(len(rows) - 1, 27) * MM
        k = int(round(self.corner / MM))
        self.at = Vector((self.corner, self.front[k], self.line[k]))
        print("MOUTH", [round(c * 1000, 1) for c in self.at])

    def height(self, p):
        """Of p over the line where the lips meet."""
        return p.z - self.line[min(int(round(abs(p.x) / MM)), int(round(self.corner / MM)))]

    def upper(self, mesh):
        """For each vertex about the mouth whether it is the upper lip's: between the lips, by the way along the skin."""
        ids, names, at = [], {}, []
        for v in mesh.vertices:
            key = tuple(round(c * 1e6) for c in v.co)
            if key not in names:
                names[key] = len(names)
                at.append(v.co)
            ids.append(names[key])
        near = [[] for _ in at]
        for e in mesh.edges:
            a, b = (ids[k] for k in e.vertices)
            if a != b:
                near[a].append(b)
                near[b].append(a)
        far, above, line = [1e9] * len(at), [self.height(p) > 0 for p in at], []
        for i, p in enumerate(at):
            k = min(int(round(abs(p.x) / MM)), len(self.front) - 1)
            if abs(p.x) < 40 * MM and 2.5 * MM < abs(self.height(p)) < 25 * MM and p.y < self.front[k]:
                far[i] = 0.0
                line.append((0.0, i))
        heapq.heapify(line)
        while line:
            d, i = heapq.heappop(line)
            if d > far[i] or d > 25 * MM:
                continue
            for j in near[i]:
                there = d + (at[i] - at[j]).length
                if there < far[j]:
                    far[j], above[j] = there, above[i]
                    heapq.heappush(line, (there, j))
        return [above[i] for i in ids]

    def shares(self, p, above):
        """How far p goes with the jaw, the upper lip and the lower one."""
        x = abs(p.x)
        up = self.height(p)
        near = make.ease(self.corner, self.corner - 9 * MM, x)
        if above:
            jaw = 0.5 * (1 - near) * make.ease(20 * MM, 0, up)
        else:
            jaw = 1 - 0.5 * (1 - near) * make.ease(20 * MM, 0, -up)
        jaw *= make.ease(0.0, -0.055, p.y) * head_part(p)["Head"]
        lip = make.ease(self.corner, self.corner - 14 * MM, x) * make.ease(-0.078, -0.090, p.y)
        lip *= make.ease(14 * MM, 2 * MM, abs(up))
        return jaw, lip if above else 0.0, 0.0 if above else lip


def past_fold(x, z):
    """How far x, z is to the outside of FOLD, in meters; less than 0: on the mouth's side."""
    best = None
    for (ax, az), (bx, bz) in zip(FOLD, FOLD[1:]):
        a, way = Vector((ax, az)) * MM, Vector((bx - ax, bz - az)) * MM
        t = min(max((Vector((x, z)) - a).dot(way) / way.dot(way), 0.0), 1.0)
        off = Vector((x, z)) - a - way * t
        side = off.x * -way.y + off.y * way.x
        if best is None or off.length < abs(best):
            best = math.copysign(off.length, side)
    return best


def face_shares(p, above, mouth):
    """The joints of the lower face and the brows that p goes with: shares, each step's of what the ones before leave."""
    x, side = abs(p.x), "L" if p.x > 0 else "R"
    jaw, upper, lower = mouth.shares(p, above)
    at = Vector((x, p.y, p.z))
    corner = make.ease(22 * MM, 3 * MM, (at - mouth.at).length)
    # (it ends below the lid)
    off = at - Vector((0.037, -0.080, -0.072))
    cheek = make.ease(36 * MM, 15 * MM, Vector((off.x, off.y, off.z * 0.9)).length)
    cheek *= make.ease(EYE.z - 10 * MM, EYE.z - 24 * MM, p.z)
    cheek *= make.ease(-1.5 * MM, 3.5 * MM, past_fold(x, p.z)) * make.ease(-0.030, -0.050, p.y)
    # (first: what moves the skin comes before it)
    squint = 0.9 * make.ease(26 * MM, 8 * MM, (at - Vector((0.053, -0.062, -0.026))).length)
    out = [{f"Squint.{side}": squint}, {"Jaw": jaw}, {"LipUpper": upper}, {"LipLower": lower}, {f"LipCorner.{side}": corner}, {f"Cheek.{side}": cheek}]
    # the brows and the forehead over them, up to the hair
    brow = make.ease(-15 * MM, -6 * MM, p.z) * make.ease(46 * MM, 8 * MM, p.z) * make.ease(-0.030, -0.055, p.y)
    outer = make.ease(20 * MM, 38 * MM, x)
    left = make.ease(-9 * MM, 9 * MM, p.x)
    inner = brow * (1 - outer)
    outer *= brow * make.ease(66 * MM, 52 * MM, x)
    return out + [{"BrowIn.L": inner * left, "BrowIn.R": inner * (1 - left), f"BrowOut.{side}": outer}]


def bones():
    data = bpy.data.armatures.new("Face")
    rig = bpy.data.objects.new("Face", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, at, parent):
        b = data.edit_bones.new(name)
        b.head, b.tail, b.roll = at, at + Vector((0, 0, 0.01)), 0.0   # (its x is the head's x)
        b.parent = parent
        return b

    foot = bone("Foot", Vector((0, 0, 0)), None)
    head = bone("Head", SKULL, bone("Neck", NECK, bone("Chest", CHEST, foot)))
    for side, s in (("L", 1), ("R", -1)):
        at = Vector((EYE.x * s, EYE.y, EYE.z))
        bone(f"Eye.{side}", at, head)
        up = head
        for k in range(LINKS):
            up = bone(f"LidUpper.{side}.{k + 1}", at, up)
        bone(f"LidLower.{side}", at, head)
    jaw = bone("Jaw", JAW, head)
    bone("LipUpper", Vector((0, -0.095, -0.090)), head)
    bone("LipLower", Vector((0, -0.095, -0.102)), jaw)
    for side, s in (("L", 1), ("R", -1)):
        bone(f"LipCorner.{side}", Vector((s * 0.027, -0.088, -0.098)), head)
        bone(f"Cheek.{side}", Vector((s * 0.040, -0.078, -0.064)), head)
        bone(f"BrowIn.{side}", Vector((s * 0.017, -0.095, 0.0)), head)
        bone(f"BrowOut.{side}", Vector((s * 0.042, -0.080, 0.002)), head)
        bone(f"Squint.{side}", Vector((s * 0.053, -0.062, -0.026)), head)
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def bind(o, rig, shares, mouth=None):
    groups = {b.name: o.vertex_groups.new(name=b.name) for b in rig.data.bones}
    above = mouth.upper(o.data) if mouth else None
    for i, ((upper, lower), left) in enumerate(shares):
        side = "L" if left else "R"
        v = o.data.vertices[i]
        w = head_part(v.co)
        for step in face_shares(v.co, above[i], mouth) if mouth else ():
            left_over = 1 - sum(step.values())
            w = {**{n: y * left_over for n, y in w.items()}, **step}
        if upper > 0.001:
            t = min(upper, 1.0) * LINKS
            k = min(int(t), LINKS - 1)
            rest = {n: y * (1 - t) for n, y in w.items()} if k == 0 else {f"LidUpper.{side}.{k}": 1 - (t - k)}
            w = {**rest, f"LidUpper.{side}.{k + 1}": t - k}
        elif lower > 0.001:
            t = min(lower, 1.0)
            w = {**{n: y * (1 - t) for n, y in w.items()}, f"LidLower.{side}": t}
        # (a file has four for each vertex)
        most = sorted(w.items(), key=lambda s: -s[1])[:4]
        whole = sum(x for _, x in most)
        for name, x in ((n, x / whole) for n, x in most):
            if x > 0:
                groups[name].add([i], x, "REPLACE")
    o.parent = rig
    o.modifiers.new("Face", "ARMATURE").object = rig


def main():
    make.clear()
    bpy.ops.import_scene.gltf(filepath=os.path.join(make.HERE, "data", "human.glb"))
    head = next(o for o in bpy.context.selected_objects if o.type == "MESH")
    head.name = head.data.name = "Head"
    tree = make.tree_of(head)
    opening = Opening(tree)
    points, faces = tears(tree)
    mesh = bpy.data.meshes.new("Tears")
    mesh.from_pydata(points, [], faces)
    mesh.shade_smooth()
    water = bpy.data.objects.new("Tears", mesh)
    bpy.context.collection.objects.link(water)
    rig = bones()
    bind(head, rig, head_shares(head, opening), Mouth(tree))
    # (the lower lid's of both eyes, then the upper's)
    half = len(points) // 2
    shares = []
    for i, p in enumerate(points):
        much = opening.at(abs(p.x))[2]
        shares.append(((0.0, much) if i < half else (much, 0.0), p.x > 0))
    bind(water, rig, shares)
    inside = inside_of_mouth()
    for o, skull in inside:
        count = len(o.data.vertices)
        o.vertex_groups.new(name="Head").add(range(skull), 1.0, "REPLACE")
        o.vertex_groups.new(name="Jaw").add(range(skull, count), 1.0, "REPLACE")
        o.parent = rig
        o.modifiers.new("Face", "ARMATURE").object = rig
    bpy.ops.object.select_all(action="DESELECT")
    for o in (rig, head, water, *(o for o, _ in inside)):
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(make.HERE, "data", "human_face.glb"), export_format="GLB", use_selection=True,
        export_materials="NONE", export_animations=False, export_yup=True)
    print("MADE human_face", len(rig.data.bones), "joints")


if __name__ == "__main__":
    main()
