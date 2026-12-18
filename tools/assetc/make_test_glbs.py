# Synthetic .glb files for eng.asset's converter: every case it handles.
#
#   python tools/assetc/make_test_glbs.py <out dir> [--huge N]
#
# Writes:
#   cases.glb       small (committed as samples/model/data/cases.glb): u8, u16 and
#                   u32 indices; an interleaved strided buffer; normalized u8 and u16
#                   UVs and tiling float UVs; a primitive without normals; a
#                   non-indexed primitive; a node hierarchy with translation,
#                   rotation, non-uniform scale and a matrix; several materials
#   split.glb       one indexed primitive of 300 x 300 = 90000 vertices (more than
#                   65536: the converter splits it), u32 indices, no normals, u8 UVs
#   no_nodes.glb    two meshes and no nodes or scenes
#   huge.glb        (with --huge N) N primitives of 65536 vertices: millions of
#                   vertices, float normals and UVs, u32 indices, for benchmarks
import json, math, os, struct, sys


class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.views = []
        self.accessors = []

    def align(self, a=4):
        while len(self.bin) % a:
            self.bin += b'\0'

    def view(self, data, stride=None):
        self.align(4)
        v = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data)}
        if stride:
            v['byteStride'] = stride
        self.bin += data
        self.views.append(v)
        return len(self.views) - 1

    def accessor(self, view, ctype, count, typ, offset=0, normalized=False, lo=None, hi=None):
        a = {'bufferView': view, 'componentType': ctype, 'count': count, 'type': typ}
        if offset:
            a['byteOffset'] = offset
        if normalized:
            a['normalized'] = True
        if lo is not None:
            a['min'] = lo
            a['max'] = hi
        self.accessors.append(a)
        return len(self.accessors) - 1

    def floats(self, rows, typ, bounds=False):
        n = len(rows[0])
        data = b''.join(struct.pack('<%df' % n, *r) for r in rows)
        lo = hi = None
        if bounds:
            lo = [min(r[i] for r in rows) for i in range(n)]
            hi = [max(r[i] for r in rows) for i in range(n)]
        return self.accessor(self.view(data), 5126, len(rows), typ, lo=lo, hi=hi)

    def indices(self, idx, ctype):
        fmt = {5121: 'B', 5123: 'H', 5125: 'I'}[ctype]
        return self.accessor(self.view(struct.pack('<%d%s' % (len(idx), fmt), *idx)), ctype, len(idx), 'SCALAR')

    def write(self, path, doc):
        doc['asset'] = {'version': '2.0', 'generator': 'make_test_glbs.py'}
        doc['bufferViews'] = self.views
        doc['accessors'] = self.accessors
        self.align(4)
        doc['buffers'] = [{'byteLength': len(self.bin)}]
        js = json.dumps(doc, separators=(',', ':')).encode('utf-8')
        js += b' ' * ((4 - len(js) % 4) % 4)
        total = 12 + 8 + len(js) + 8 + len(self.bin)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, total))
            f.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
            f.write(struct.pack('<II', len(self.bin), 0x004E4942) + bytes(self.bin))
        print('%-12s %9d bytes' % (os.path.basename(path), total))


def cube():
    faces = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 0, 1)),
             ((0, -1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 0)), ((0, 0, -1), (0, 1, 0))]
    pos, nrm, uv, idx = [], [], [], []
    for n, u in faces:
        v = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
        b = len(pos)
        for su, sv, t in ((-1, -1, (0, 0)), (1, -1, (1, 0)), (1, 1, (1, 1)), (-1, 1, (0, 1))):
            pos.append(tuple(n[i] + su * u[i] + sv * v[i] for i in range(3)))
            nrm.append(n)
            uv.append(t)
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return pos, nrm, uv, idx


def sphere(stacks, slices, r=1.0):
    pos, nrm, uv, idx = [], [], [], []
    for i in range(stacks + 1):
        th = i / stacks * math.pi
        for j in range(slices + 1):
            ph = j / slices * 2 * math.pi
            p = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
            pos.append(tuple(c * r for c in p))
            nrm.append(p)
            uv.append((j / slices * 3.0 - 1.0, i / stacks * 2.0))   # tiling: -1..2, 0..2
    a_round = slices + 1
    for i in range(stacks):
        for j in range(slices):
            a = i * a_round + j
            b = a + a_round
            idx += [a, a + 1, b + 1, a, b + 1, b]
    return pos, nrm, uv, idx


def grid(n, size=10.0, wave=0.5):
    pos, uv, idx = [], [], []
    for i in range(n):
        for j in range(n):
            x = (j / (n - 1) - 0.5) * size
            z = (i / (n - 1) - 0.5) * size
            pos.append((x, math.sin(x * 1.3) * math.cos(z * 0.7) * wave, z))
            uv.append((j / (n - 1), i / (n - 1)))
    for i in range(n - 1):
        for j in range(n - 1):
            a = i * n + j
            idx += [a, a + n, a + n + 1, a, a + n + 1, a + 1]
    return pos, uv, idx


def quat(axis, angle):
    l = math.sqrt(sum(c * c for c in axis))
    s = math.sin(angle / 2)
    return [axis[0] / l * s, axis[1] / l * s, axis[2] / l * s, math.cos(angle / 2)]


def make_cases(path):
    g = Glb()
    prims = []
    # 0: cube, interleaved position/normal/uv in one strided view (32 bytes), u8 indices.
    pos, nrm, uv, idx = cube()
    inter = b''.join(struct.pack('<3f3f2f', *p, *n, *t) for p, n, t in zip(pos, nrm, uv))
    v = g.view(inter, stride=32)
    lo = [min(p[i] for p in pos) for i in range(3)]
    hi = [max(p[i] for p in pos) for i in range(3)]
    a_pos = g.accessor(v, 5126, len(pos), 'VEC3', 0, lo=lo, hi=hi)
    a_nrm = g.accessor(v, 5126, len(pos), 'VEC3', 12)
    a_uv = g.accessor(v, 5126, len(pos), 'VEC2', 24)
    prims.append({'attributes': {'POSITION': a_pos, 'NORMAL': a_nrm, 'TEXCOORD_0': a_uv},
                  'indices': g.indices(idx, 5121), 'material': 0})
    # 1: sphere, u16 indices, tiling float UVs, no min/max on POSITION.
    pos, nrm, uv, idx = sphere(12, 24)
    prims.append({'attributes': {'POSITION': g.floats(pos, 'VEC3'), 'NORMAL': g.floats(nrm, 'VEC3'),
                                 'TEXCOORD_0': g.floats(uv, 'VEC2')},
                  'indices': g.indices(idx, 5123), 'material': 1})
    # 2: sphere, u32 indices, normalized u16 UVs, no normals.
    pos, nrm, uv, idx = sphere(8, 16, 0.7)
    uv16 = struct.pack('<%dH' % (2 * len(uv)), *[int(round(min(max(c / 3.0, 0), 1) * 65535)) for t in uv for c in t])
    a_uv = g.accessor(g.view(uv16), 5123, len(uv), 'VEC2', normalized=True)
    prims.append({'attributes': {'POSITION': g.floats(pos, 'VEC3', True), 'TEXCOORD_0': a_uv},
                  'indices': g.indices(idx, 5125), 'material': 2})
    # 3: non-indexed triangles, normalized u8 UVs with a stride of 4, no material.
    tri_pos = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    uv8 = b''.join(struct.pack('<BBxx', int(p[0] * 255), int(p[1] * 255)) for p in tri_pos)
    a_uv = g.accessor(g.view(uv8, stride=4), 5121, len(tri_pos), 'VEC2', normalized=True)
    prims.append({'attributes': {'POSITION': g.floats(tri_pos, 'VEC3', True),
                                 'NORMAL': g.floats([(0, 0, 1)] * 6, 'VEC3'), 'TEXCOORD_0': a_uv}})
    meshes = [{'primitives': [prims[0]]}, {'primitives': [prims[1], prims[2]]}, {'primitives': [prims[3]]}]
    mats = [
        {'pbrMetallicRoughness': {'baseColorFactor': [0.8, 0.2, 0.1, 1.0], 'roughnessFactor': 0.3, 'metallicFactor': 0.0}},
        {'pbrMetallicRoughness': {'baseColorFactor': [0.1, 0.5, 0.9, 1.0], 'roughnessFactor': 0.8}},
        {'pbrMetallicRoughness': {'metallicFactor': 0.5}},
    ]
    nodes = [
        {'children': [1, 2], 'translation': [0, 1, 0], 'rotation': quat((0, 1, 0), 0.6)},
        {'mesh': 0, 'translation': [2, 0, 0], 'scale': [0.5, 0.5, 0.5]},
        {'mesh': 1, 'translation': [-2, 0, 0], 'rotation': quat((1, 0, 0), 0.4), 'scale': [1, 2, 1], 'children': [3]},
        {'mesh': 2, 'matrix': [1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 3, 1]},
        {'name': 'not in the scene', 'mesh': 0},
    ]
    g.write(path, {'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes, 'meshes': meshes, 'materials': mats})


def png_rgba(w, h, rgba, color=6):
    """A PNG of RGBA8 rows (color 6) or their RGB (color 2), every row filtered with Paeth."""
    import zlib
    ch = 4 if color == 6 else 3
    rows = []
    for y in range(h):
        row = bytearray()
        for x in range(w):
            row += rgba[(y * w + x) * 4:(y * w + x) * 4 + ch]
        rows.append(bytes(row))
    raw = bytearray()
    prior = bytes(len(rows[0]))
    for row in rows:
        raw.append(4)
        for i in range(len(row)):
            a = row[i - ch] if i >= ch else 0
            b = prior[i]
            c = prior[i - ch] if i >= ch else 0
            pr = a + b - c
            pa, pb, pc = abs(pr - a), abs(pr - b), abs(pr - c)
            pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
            raw.append((row[i] - pred) & 255)
        prior = row
    def chunk(k, body):
        return struct.pack('>I', len(body)) + k + body + struct.pack('>I', zlib.crc32(k + body) & 0xFFFFFFFF)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, color, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


def texture_images():
    """Base color (RGBA), normal map, metallic-roughness: RGBA8 rows."""
    w, h = 64, 48
    color, normal, mr = bytearray(), bytearray(), bytearray()
    for y in range(h):
        for x in range(w):
            color += bytes((int(127 + 120 * math.sin(x * 0.13) * math.cos(y * 0.07)) & 255,
                            int(127 + 110 * math.sin((x + y) * 0.05)) & 255,
                            200 if (x // 16 + y // 16) % 2 else 40, 255 if x < 48 else int(255 * y / (h - 1))))
            nx = 0.6 * math.sin(x * 0.3) * math.cos(y * 0.2)
            ny = 0.5 * math.cos(x * 0.15 + y * 0.1)
            nz = math.sqrt(max(1.0 - nx * nx - ny * ny, 0.0))
            normal += bytes((int((nx * 0.5 + 0.5) * 255 + 0.5), int((ny * 0.5 + 0.5) * 255 + 0.5),
                             int((nz * 0.5 + 0.5) * 255 + 0.5), 255))
            mr += bytes((0, int(255 * x / (w - 1)), 255 if y > h // 2 else 0, 255))
    return w, h, color, normal, mr


def make_textures(path):
    """Textured materials: PNG and JPEG base colors, a normal map, a metallic-roughness
    map, samplers; and an image the converter cannot read (a uri)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_test_images
    w, h, color, normal, mr = texture_images()
    tmp = path + '.tmp.jpg'
    make_test_images.make_jpeg(tmp, w, h, color, (2, 2), quality=90)
    with open(tmp, 'rb') as f:
        jpeg = f.read()
    os.remove(tmp)
    g = Glb()
    images = []
    for data, mime in ((png_rgba(w, h, color), 'image/png'), (jpeg, 'image/jpeg'),
                       (png_rgba(w, h, normal, 2), 'image/png'), (png_rgba(w, h, mr, 2), 'image/png')):
        images.append({'bufferView': g.view(data), 'mimeType': mime})
    images.append({'uri': 'missing.png'})
    textures = [{'source': 0, 'sampler': 0}, {'source': 1}, {'source': 2, 'sampler': 1}, {'source': 3}, {'source': 4}]
    samplers = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33648},
                {'magFilter': 9728, 'minFilter': 9728}]
    mats = [
        {'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'roughnessFactor': 0.5, 'metallicFactor': 0.0}},
        {'pbrMetallicRoughness': {'baseColorTexture': {'index': 1}, 'baseColorFactor': [1, 0.5, 0.5, 1]}},
        {'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 3}},
         'normalTexture': {'index': 2}},
        {'pbrMetallicRoughness': {'baseColorTexture': {'index': 4}}, 'normalTexture': {'index': 2, 'texCoord': 1}},
    ]
    prims = []
    pos, nrm, uv, idx = cube()
    prims.append({'attributes': {'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats(nrm, 'VEC3'),
                                 'TEXCOORD_0': g.floats(uv, 'VEC2')}, 'indices': g.indices(idx, 5123), 'material': 0})
    for m in (1, 2, 3):
        pos, nrm, uv, idx = sphere(10, 20)
        prims.append({'attributes': {'POSITION': g.floats(pos, 'VEC3', True), 'NORMAL': g.floats(nrm, 'VEC3'),
                                     'TEXCOORD_0': g.floats(uv, 'VEC2')}, 'indices': g.indices(idx, 5123), 'material': m})
    meshes = [{'primitives': [p]} for p in prims]
    nodes = [{'mesh': i, 'translation': [i * 2.5 - 3.75, 0, 0]} for i in range(4)]
    g.write(path, {'scene': 0, 'scenes': [{'nodes': [0, 1, 2, 3]}], 'nodes': nodes, 'meshes': meshes,
                   'materials': mats, 'images': images, 'textures': textures, 'samplers': samplers})


def make_split(path, n=300):
    g = Glb()
    pos, uv, idx = grid(n)
    uv8 = struct.pack('<%dB' % (2 * len(uv)), *[int(round(c * 255)) for t in uv for c in t])
    a_uv = g.accessor(g.view(uv8), 5121, len(uv), 'VEC2', normalized=True)
    prim = {'attributes': {'POSITION': g.floats(pos, 'VEC3', True), 'TEXCOORD_0': a_uv}, 'indices': g.indices(idx, 5125)}
    g.write(path, {'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': [prim]}]})


def make_no_nodes(path):
    g = Glb()
    meshes = []
    for k, (st, sl) in enumerate(((6, 12), (10, 20))):
        pos, nrm, uv, idx = sphere(st, sl, 1.0 + k)
        meshes.append({'primitives': [{'attributes': {'POSITION': g.floats(pos, 'VEC3', True),
                                                      'NORMAL': g.floats(nrm, 'VEC3')}, 'indices': g.indices(idx, 5123)}]})
    g.write(path, {'meshes': meshes})


def make_huge(path, count):
    # `count` primitives of 256 x 256 = 65536 vertices each (the most a mesh
    # holds, so none is split), float normals and UVs, u32 indices, one node
    # each: millions of vertices for benchmarks.
    import array
    g = Glb()
    n = 256
    pos, uv, idx = grid(n, 1.0, 0.05)
    P0 = array.array('f', [c for p in pos for c in p])
    N = array.array('f', [0.0, 1.0, 0.0] * len(pos)).tobytes()
    T = array.array('f', [c for t in uv for c in t]).tobytes()
    I = array.array('I', idx).tobytes()
    prims = []
    side = int(math.ceil(math.sqrt(count)))
    for k in range(count):
        ox, oz = k % side - side / 2, k // side - side / 2
        P = array.array('f', P0)
        P[0::3] = array.array('f', [x + ox for x in P0[0::3]])
        P[2::3] = array.array('f', [z + oz for z in P0[2::3]])
        lo = [min(P[i::3]) for i in range(3)]
        hi = [max(P[i::3]) for i in range(3)]
        a_p = g.accessor(g.view(P.tobytes()), 5126, len(pos), 'VEC3', lo=lo, hi=hi)
        a_n = g.accessor(g.view(N), 5126, len(pos), 'VEC3')
        a_t = g.accessor(g.view(T), 5126, len(pos), 'VEC2')
        a_i = g.accessor(g.view(I), 5125, len(idx), 'SCALAR')
        prims.append({'attributes': {'POSITION': a_p, 'NORMAL': a_n, 'TEXCOORD_0': a_t}, 'indices': a_i})
    meshes = [{'primitives': [p]} for p in prims]
    nodes = [{'mesh': i} for i in range(len(meshes))]
    g.write(path, {'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes})


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    make_cases(os.path.join(out, 'cases.glb'))
    make_textures(os.path.join(out, 'textures.glb'))
    make_split(os.path.join(out, 'split.glb'))
    make_no_nodes(os.path.join(out, 'no_nodes.glb'))
    if '--huge' in sys.argv:
        make_huge(os.path.join(out, 'huge.glb'), int(sys.argv[sys.argv.index('--huge') + 1]))
