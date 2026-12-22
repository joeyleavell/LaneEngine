# Binary FBX test files, laid out as Mixamo's exports are, of the generated figure
# (make_character.py): nothing in them comes from Mixamo.
#
#   python tools/assetc/make_fbx.py
#
# Writes to samples/model/data:
#   character.fbx   the crowd figure with its skin, FBX 7.7 (64-bit records), centimetres, y up;
#                   its geometry is z up in metres under a turned and scaled node; joints have
#                   pre-rotations and Mixamo's names; one clip, the wave ("mixamo.com")
#   walk.fbx        the skeleton and the walk only ("without skin"), FBX 7.4 (32-bit records),
#                   authored z up in metres; arrays not deflated; the hips have cubic keys
#   cutout.fbx      two cards: images shared by name, opacity in an image of its own, an empty take
# and to samples/games/stroll/assets: character.fbx again, and idle, walk and run.fbx
import math, os, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_character as mc
from make_character import axis, qconj, qmul, qrot, trs, mm, inverse, mv

TICKS = 46186158000


class L(int):
    """An i64 property (a plain int is an i32)."""


class Arr:
    def __init__(self, kind, values):
        self.kind, self.values = kind, values


def prop(v, deflate):
    if isinstance(v, Arr):
        raw = struct.pack('<%d%s' % (len(v.values), {'d': 'd', 'f': 'f', 'i': 'i', 'l': 'q'}[v.kind]), *v.values)
        packed = zlib.compress(raw) if deflate and len(raw) > 128 else raw
        return v.kind.encode() + struct.pack('<III', len(v.values), int(packed is not raw), len(packed)) + packed
    if isinstance(v, bool):
        return b'C' + bytes([v])
    if isinstance(v, L):
        return b'L' + struct.pack('<q', v)
    if isinstance(v, int):
        return b'I' + struct.pack('<i', v)
    if isinstance(v, float):
        return b'D' + struct.pack('<d', v)
    if isinstance(v, bytes):
        return b'R' + struct.pack('<I', len(v)) + v
    v = v.encode('latin-1')
    return b'S' + struct.pack('<I', len(v)) + v


def record(rec, at, wide, deflate):
    """rec: (name, [properties], [children])."""
    name, props, kids = rec[0].encode(), rec[1], rec[2] if len(rec) > 2 else []
    body = b''.join(prop(p, deflate) for p in props)
    head = 25 if wide else 13
    out = name + body
    if kids:
        for k in kids:
            out += record(k, at + head + len(out), wide, deflate)
        out += bytes(head)
    end = at + head + len(out)
    return struct.pack('<QQQB' if wide else '<IIIB', end, len(props), len(body), len(name)) + out


def write(path, version, roots, deflate):
    out = b'Kaydara FBX Binary  \0\x1a\0' + struct.pack('<I', version)
    wide = version >= 7500
    for r in roots:
        out += record(r, len(out), wide, deflate)
    out += bytes(25 if wide else 13) + bytes(160)
    with open(path, 'wb') as f:
        f.write(out)
    print('%-16s %d bytes' % (os.path.basename(path), len(out)))


def P(name, kind, *values):
    return ('P', [name, kind, '', 'A', *values])


def euler(q):
    """Degrees about x, then y, then z."""
    x, y, z, w = q
    r = trs((0, 0, 0), q, (1, 1, 1))
    s = min(max(-r[2][0], -1.0), 1.0)
    return tuple(math.degrees(a) for a in (math.atan2(r[2][1], r[2][2]), math.asin(s), math.atan2(r[1][0], r[0][0])))


def settings(up_z, unit):
    ax = (('UpAxis', 2), ('UpAxisSign', 1), ('FrontAxis', 1), ('FrontAxisSign', -1), ('CoordAxis', 0), ('CoordAxisSign', 1)) \
        if up_z else (('UpAxis', 1), ('UpAxisSign', 1), ('FrontAxis', 2), ('FrontAxisSign', 1), ('CoordAxis', 0), ('CoordAxisSign', 1))
    return ('GlobalSettings', [], [('Properties70', [], [P(n, 'int', v) for n, v in ax] + [P('UnitScaleFactor', 'double', float(unit))])])


class Doc:
    def __init__(self):
        self.objects, self.links, self.next = [], [], 1000

    def add(self, kind, name, cls, sub, kids):
        self.next += 7
        self.objects.append((kind, [L(self.next), name + '\0\x01' + cls, sub], kids))
        return self.next

    def link(self, child, parent, prop_=None):
        self.links.append(('C', ['OP' if prop_ else 'OO', L(child), L(parent)] + ([prop_] if prop_ else [])))

    def roots(self, up_z, unit):
        return [('FBXHeaderExtension', [], [('FBXVersion', [7400])]), settings(up_z, unit),
                ('Objects', [], self.objects), ('Connections', [], self.links)]


def skeleton(d, scale, root):
    """The joints, with their rest turns as pre-rotations. `root`: turns the hips into the file's axes."""
    ids = []
    for j, n in enumerate(mc.NAMES):
        t, q = mc.REST[j]
        if j == 0:
            t, q = qrot(root, t), qmul(root, q)
        ids.append(d.add('Model', 'mixamorig:' + n, 'Model', 'LimbNode', [('Version', [232]), ('Properties70', [], [
            P('PreRotation', 'Vector3D', *map(float, euler(q))), P('RotationActive', 'bool', 1),
            P('Lcl Translation', 'Lcl Translation', *[c * scale for c in t]),
            P('Lcl Rotation', 'Lcl Rotation', 0.0, 0.0, 0.0), P('Lcl Scaling', 'Lcl Scaling', 1.0, 1.0, 1.0)])]))
        d.link(ids[j], ids[mc.PARENT[j]] if mc.PARENT[j] is not None else 0)
    return ids


def animate(d, ids, clip, scale, root, cubic, start):
    poses = mc.frames(clip)
    n = len(poses)
    times = [start + round(i * TICKS / mc.RATE) for i in range(n)]
    stack = d.add('AnimationStack', 'mixamo.com', 'AnimStack', '', [('Properties70', [], [
        P('LocalStart', 'KTime', L(times[0])), P('LocalStop', 'KTime', L(times[-1]))])])
    layer = d.add('AnimationLayer', 'BaseLayer', 'AnimLayer', '', [])
    d.link(layer, stack)

    def node(j, what, rows, smooth):
        cn = d.add('AnimationCurveNode', what[0], 'AnimCurveNode', '', [('Properties70', [], [
            P('d|' + a, 'Number', float(rows[0][k])) for k, a in enumerate('XYZ')])])
        d.link(cn, layer)
        d.link(cn, ids[j], 'Lcl ' + {'T': 'Translation', 'R': 'Rotation'}[what[0]])
        for k, a in enumerate('XYZ'):
            v = [r[k] for r in rows]
            if max(v) - min(v) < 1e-9 and not smooth:
                continue                                       # the curve node's own value stands
            kids = [('Default', [0.0]), ('KeyVer', [4009]), ('KeyTime', [Arr('l', times)]), ('KeyValueFloat', [Arr('f', v)])]
            if smooth:
                # a slope after each key, and the one before the next
                m = [(v[min(i + 1, n - 1)] - v[max(i - 1, 0)]) * mc.RATE / (min(i + 1, n - 1) - max(i - 1, 0)) for i in range(n)]
                data = []
                for i in range(n):
                    data += [m[i], m[min(i + 1, n - 1)], 0.0, 0.0]
                kids += [('KeyAttrFlags', [Arr('i', [0x108] * n)]), ('KeyAttrDataFloat', [Arr('f', data)]), ('KeyAttrRefCount', [Arr('i', [1] * n)])]
            else:
                kids += [('KeyAttrFlags', [Arr('i', [0x104])]), ('KeyAttrDataFloat', [Arr('f', [0.0] * 4)]), ('KeyAttrRefCount', [Arr('i', [n])])]
            c = d.add('AnimationCurve', '', 'AnimCurve', '', kids)
            d.link(c, cn, 'd|' + a)

    node(0, 'T', [tuple(c * scale for c in qrot(root, p[0][0])) for p in poses], cubic)
    for j in range(len(mc.NAMES)):
        rest = qmul(root, mc.REST[j][1]) if j == 0 else mc.REST[j][1]
        rows, last = [], None
        for p in poses:
            q = qmul(root, p[j][1]) if j == 0 else p[j][1]
            e = euler(qmul(qconj(rest), q))
            if last:
                e = tuple(a - 360.0 * round((a - b) / 360.0) for a, b in zip(e, last))
            last = e
            rows.append(e)
        node(j, 'R', rows, False)


def flat(m):
    return Arr('d', [float(m[i][j]) for j in range(4) for i in range(4)])


def write_character(path):
    d = Doc()
    cm = 100.0
    none = (0.0, 0.0, 0.0, 1.0)
    ids = skeleton(d, cm, none)
    # the figure again as one polygon mesh over shared points
    pos, quads = mc.surface(0.038)
    region = [min(mc.SHAPES, key=lambda s: mc.capsule(p, s))[5] for p in pos]
    # z up, metres, under a node that turns and scales it back
    place = trs((0.0, 0.0, 0.0), axis(1, 0, 0, -90), (cm, cm, cm))
    back = axis(1, 0, 0, 90)
    pts, nrm = [], []
    for p in pos:
        pts += list(qrot(back, p))
        nrm.append(qrot(back, mc.gradient(p)))
    idx, normals, uv, uvi, slots = [], [], [], [], []
    for q in quads:
        idx += [q[0], q[1], q[2], ~q[3]]
        for i in q:
            normals += list(nrm[i])
            uvi.append(i)
        votes = [region[i] for i in q]
        slots.append(max(set(votes), key=votes.count))
    for p in pos:
        uv += [p[0] * 2.0, 1.0 - p[1] * 2.0]
    geo = d.add('Geometry', 'Figure', 'Geometry', 'Mesh', [
        ('Vertices', [Arr('d', [float(c) for c in pts])]), ('PolygonVertexIndex', [Arr('i', idx)]), ('GeometryVersion', [124]),
        ('LayerElementNormal', [0], [('MappingInformationType', ['ByPolygonVertex']), ('ReferenceInformationType', ['Direct']),
                                     ('Normals', [Arr('d', [float(c) for c in normals])])]),
        ('LayerElementUV', [0], [('MappingInformationType', ['ByPolygonVertex']), ('ReferenceInformationType', ['IndexToDirect']),
                                 ('UV', [Arr('d', uv)]), ('UVIndex', [Arr('i', uvi)])]),
        ('LayerElementMaterial', [0], [('MappingInformationType', ['ByPolygon']), ('ReferenceInformationType', ['IndexToDirect']),
                                       ('Materials', [Arr('i', slots)])])])
    model = d.add('Model', 'Figure', 'Model', 'Mesh', [('Version', [232]), ('Properties70', [], [
        P('Lcl Rotation', 'Lcl Rotation', -90.0, 0.0, 0.0), P('Lcl Scaling', 'Lcl Scaling', cm, cm, cm)])])
    d.link(model, 0)
    d.link(geo, model)
    for name, c, rough in mc.MATERIALS:
        m = d.add('Material', name, 'Material', '', [('ShadingModel', ['phong']), ('Properties70', [], [
            P('DiffuseColor', 'Color', *map(float, c)), P('ShininessExponent', 'Number', ((1.0 - rough) * 10.0) ** 2)])])
        d.link(m, model)
    skin = d.add('Deformer', '', 'Deformer', 'Skin', [])
    d.link(skin, geo)
    by = {}
    for i, p in enumerate(pos):
        for j, w in mc.weights(p):
            by.setdefault(j, []).append((i, w))
    for j in range(len(mc.NAMES)):
        link = trs([c * cm for c in mc.PLACE[j]], mc.TURN[j], (1, 1, 1))
        pairs = by.get(j, [])
        kids = [('Version', [100])]
        if pairs:
            kids += [('Indexes', [Arr('i', [i for i, _ in pairs])]), ('Weights', [Arr('d', [w for _, w in pairs])])]
        c = d.add('Deformer', '', 'SubDeformer', 'Cluster', kids + [
            ('Transform', [flat(mm(inverse(link), place))]), ('TransformLink', [flat(link)])])
        d.link(c, skin)
        d.link(ids[j], c)
    animate(d, ids, mc.CLIPS[3], cm, none, False, 0)
    write(path, 7700, d.roots(False, 1.0), True)


def png(width, height, rows):
    """An RGB or RGBA PNG of 8-bit rows."""
    channels = len(rows[0]) // width
    raw = b''.join(b'\0' + bytes(r) for r in rows)
    def chunk(name, body):
        return struct.pack('>I', len(body)) + name + body + struct.pack('>I', zlib.crc32(name + body))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, {3: 2, 4: 6}[channels], 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def write_cutout(path):
    """Materials as Mixamo's characters have them: a body, and lashes that name the body's image
    (embedded once) and have their opacity in one of their own. And a "Take 001" of no curves."""
    d = Doc()
    model = d.add('Model', 'Card', 'Model', 'Mesh', [('Version', [232])])
    d.link(model, 0)
    geo = d.add('Geometry', 'Card', 'Geometry', 'Mesh', [
        ('Vertices', [Arr('d', [0., 0., 0., 1., 0., 0., 1., 1., 0., 0., 1., 0., 2., 0., 0., 2., 1., 0.])]),
        ('PolygonVertexIndex', [Arr('i', [0, 1, 2, ~3, 1, 4, 5, ~2])]), ('GeometryVersion', [124]),
        ('LayerElementUV', [0], [('MappingInformationType', ['ByPolygonVertex']), ('ReferenceInformationType', ['Direct']),
                                 ('UV', [Arr('d', [0., 0., 1., 0., 1., 1., 0., 1.] * 2)])]),
        ('LayerElementMaterial', [0], [('MappingInformationType', ['ByPolygon']), ('ReferenceInformationType', ['IndexToDirect']),
                                       ('Materials', [Arr('i', [0, 1])])])])
    d.link(geo, model)
    skin = png(8, 8, [[200, 120, 80] * 8] * 8)
    mask = png(4, 4, [[255, 255, 255, 255] * 2 + [0, 0, 0, 255] * 2] * 4)   # solid at the left

    def texture(name, file, data, material, prop):
        t = d.add('Texture', name, 'Texture', '', [('RelativeFilename', ['a.fbm\\' + file])])
        v = d.add('Video', name, 'Video', 'Clip', [('RelativeFilename', ['b/' + file])] + ([('Content', [data])] if data else []))
        d.link(v, t)
        d.link(t, material, prop)
    for name, files in (('Body', [('Skin', 'Skin.png', skin, 'DiffuseColor')]),
                        ('Lash', [('Skin1', 'Skin.png', None, 'DiffuseColor'), ('Opacity', 'Opacity.png', mask, 'TransparentColor')])):
        m = d.add('Material', name, 'Material', '', [('ShadingModel', ['phong'])])
        d.link(m, model)
        for n, file, data, prop in files:
            texture(n, file, data, m, prop)
    stack = d.add('AnimationStack', 'Take 001', 'AnimStack', '', [])
    d.link(d.add('AnimationLayer', 'Base Layer', 'AnimLayer', '', []), stack)
    write(path, 7700, d.roots(False, 1.0), True)


def write_clip(path, clip):
    d = Doc()
    root = axis(1, 0, 0, 90)                 # y up to z up
    ids = skeleton(d, 1.0, root)
    animate(d, ids, clip, 1.0, root, True, TICKS // 2)
    write(path, 7400, d.roots(True, 100.0), False)


if __name__ == '__main__':
    out = os.path.join(mc.ROOT, 'samples', 'model', 'data')
    write_character(os.path.join(out, 'character.fbx'))
    write_clip(os.path.join(out, 'walk.fbx'), mc.CLIPS[1])
    write_cutout(os.path.join(out, 'cutout.fbx'))
    # Stroll's: a character and an animation a file, as one downloads them from Mixamo
    out = os.path.join(mc.ROOT, 'samples', 'games', 'stroll', 'assets')
    os.makedirs(out, exist_ok=True)
    write_character(os.path.join(out, 'character.fbx'))
    for name, clip in (('idle', 0), ('walk', 1), ('run', 2)):
        write_clip(os.path.join(out, name + '.fbx'), mc.CLIPS[clip])
