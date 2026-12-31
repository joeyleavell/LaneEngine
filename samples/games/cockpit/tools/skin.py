"""The jet's painted skin, point by point, and brushes for it (make_liveries.py)."""
import json, math
import numpy as np
import bpy

SIZE = 2048
FINE = 2                    # points a pixel, each way
FONT = r'C:\Windows\Fonts\bahnschrift.ttf'
PARTS = ['body', 'nose', 'patch', 'spine', 'wing', 'tailplane', 'fin', 'fintip', 'rail', 'pylon', 'duct', 'root', 'fence', 'nozzle']


def rgb(text):
    return np.array([int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


# ---------------------------------------------------------------------------
# From the model

def triangles(path):
    """The painted meshes: positions, normals and texture coordinates of each triangle's corners, and its mesh."""
    data = open(path, 'rb').read()
    n = int.from_bytes(data[12:16], 'little')
    j, blob = json.loads(data[20:20 + n]), data[28 + n:]

    def read(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        kind = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]
        wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        return np.frombuffer(blob, kind, a['count'] * wide, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
    out = []
    for n, m in enumerate(j['meshes']):
        if m['name'] in ('Hull.Skin', 'Hull.Skin dark', 'Hull.Nose'):
            p, = m['primitives']
            k = read(p['indices']).astype(int).reshape(-1, 3)
            out.append([read(p['attributes'][name])[k] for name in ('POSITION', 'NORMAL', 'TEXCOORD_0')] + [np.full(len(k), n)])
    return [np.concatenate(q) for q in zip(*out)]


def pieces(at, mesh):
    """Which triangles hang together: a number for each."""
    key = np.round(at.reshape(-1, 3) * 5000).astype(np.int64)
    key = np.concatenate([key, np.repeat(mesh, 3)[:, None]], 1)
    _, corner = np.unique(key, axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    label = np.arange(corner.max() + 1)
    while True:
        low = label[corner].min(1)
        new = label.copy()
        for k in range(3):
            np.minimum.at(new, corner[:, k], low)
        if (new == label).all():
            return np.unique(low, return_inverse=True)[1]
        label = new


def part_of(low, high):
    size, mid = high - low, (high + low) / 2
    if low[0] < -0.1 and high[0] > 0.1:
        if low[2] < -5:
            return 'nose'
        if size[2] > 6:
            return 'body'
        return 'patch' if high[2] < 0 else 'spine'
    if size[1] > 1.2:
        return 'fin'
    if low[1] > 2:
        return 'fintip'
    if abs(mid[0]) > 4.5 and size[0] < 0.3:
        return 'rail'
    if size[0] > 1.7 and size[1] < 0.35:
        return 'wing' if size[0] > 3 else 'tailplane'
    if size[0] < 0.12:
        return 'pylon' if high[1] < 0.25 and size[2] > 1.2 else 'fence'
    if low[2] > 7 and size[2] < 1.6:
        return 'nozzle'
    return 'duct' if low[1] < -0.2 else 'root'


def read(path, size):
    at, facing, uv, mesh = triangles(path)
    label = pieces(at, mesh)
    kind = np.zeros(len(at), np.uint8)
    boxes = {}
    for k in range(label.max() + 1):
        q = at[label == k].reshape(-1, 3)
        name = part_of(q.min(0), q.max(0))
        kind[label == k] = PARTS.index(name)
        boxes.setdefault(name, []).append((q.min(0), q.max(0)))
    n = size * FINE
    where = np.full(n * n, -1, np.int32)
    weight = np.zeros((n * n, 3), np.float32)
    for t, p in enumerate(uv * n):
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, n)
        (ax, ay), (bx, by), (cx, cy) = p
        whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(whole) < 1e-9:
            continue
        x, y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / whole
        w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / whole
        inside = (v >= -1e-4) & (w >= -1e-4) & (v + w <= 1.0001)
        k = (y[inside].astype(int)) * n + x[inside].astype(int)
        where[k] = t
        weight[k] = np.stack([1 - v[inside] - w[inside], v[inside], w[inside]], -1)
    s = Skin()
    s.size, s.n = size, n
    s.cells = np.flatnonzero(where >= 0)
    t, w = where[s.cells], weight[s.cells]
    s.p = np.einsum('ij,ijk->ik', w, at[t]).astype(np.float32)
    f = np.einsum('ij,ijk->ik', w, facing[t]).astype(np.float32)
    s.f = f / np.linalg.norm(f, axis=1, keepdims=True)
    s.kind = kind[t]
    s.boxes, s.tris, s.tri_kind = boxes, (at, uv), kind
    s.x, s.y, s.z = s.p.T
    s.a = np.abs(s.x)
    low, high = at.reshape(-1, 3).min(0), at.reshape(-1, 3).max(0)
    s.half, s.top, s.front, s.back = high[0], high[1], low[2], high[2]
    return s


def noise(p, seed):
    """Smooth, about -1 to 1, a cell a unit."""
    r = np.random.default_rng(seed)
    table = r.standard_normal(4096).astype(np.float32)
    q = np.floor(p).astype(np.int32)
    t = p - q
    t = t * t * t * (t * (t * 6 - 15) + 10)
    out = np.zeros(len(p), np.float32)
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2])
        k = q + d
        h = table[((k[:, 0] * 73856093) ^ (k[:, 1] * 19349663) ^ (k[:, 2] * 83492791)) & 4095]
        w = np.where(d, t, 1 - t)
        out += h * w[:, 0] * w[:, 1] * w[:, 2]
    return out


class Skin:
    """What is known of every point (arrays of one length), and the paint on it."""

    def begin(self):
        self.color = np.ones((len(self.cells), 3), np.float32)
        self.rough = np.full(len(self.cells), 0.5, np.float32)
        self.metal = np.zeros(len(self.cells), np.float32)
        self.own_metal = False
        self.lined = 0.80       # how dark the lines between the panels are

    def on(self, *names):
        return np.isin(self.kind, [PARTS.index(n) for n in names])

    def box(self, name):
        """(lowest, highest) corner of a part; of the right one where there are two."""
        return max(self.boxes.get(name) or [(np.full(3, 99.0), np.full(3, 99.0))], key=lambda b: b[1][0])

    def paint(self, where, color, rough=None, metal=None):
        self.color[where] = rgb(color) if isinstance(color, str) else color
        if rough is not None:
            self.rough[where] = rough
        if metal is not None:
            self.metal[where] = metal

    def blotches(self, across, seed, rough=0.35, squash=(1, 1, 1)):
        p = self.p * np.array(squash, np.float32) / across
        warp = np.stack([noise(p * 1.7 + 11, seed + 7), noise(p * 1.7 + 23, seed + 8), noise(p * 1.7 + 37, seed + 9)], -1)
        return noise(p + warp * 0.35, seed) + rough * noise(p * 2.7, seed + 1) + rough * 0.4 * noise(p * 6.1, seed + 2)

    def chord(self, name):
        """On a wing or tail: 0 at its front edge, 1 at its rear, and 0 to 1 from its foot to its tip."""
        low, high = self.box(name)
        up = name == 'fin'
        span = (self.y - low[1]) / (high[1] - low[1]) if up else (self.a - low[0]) / (high[0] - low[0])
        at, _ = self.tris
        q = at[self.tri_kind == PARTS.index(name)].reshape(-1, 3)
        q = q[q[:, 0] > 0]
        along = (q[:, 1] - low[1]) / (high[1] - low[1]) if up else (q[:, 0] - low[0]) / (high[0] - low[0])
        steps = np.unique(np.round(along, 3))
        steps = [t for t in steps if (np.abs(along - t) < 0.002).sum() > 10]
        lead = [q[np.abs(along - t) < 0.002][:, 2].min() for t in steps]
        trail = [q[np.abs(along - t) < 0.002][:, 2].max() for t in steps]
        a, b = np.interp(span, steps, lead), np.interp(span, steps, trail)
        return (self.z - a) / np.maximum(b - a, 1e-3), span

    # words and marks, seen from one side: 'left', 'right', 'top' or 'under'
    def flat(self, side, x, y, z, turn=0.0):
        """Right and up from that point, for who looks at that side (his up: up, or ahead)."""
        u = {'left': self.z - z, 'right': z - self.z, 'top': self.x - x, 'under': x - self.x}[side]
        v = self.y - y if side in ('left', 'right') else z - self.z
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        faces = {'left': (self.f[:, 0] < -0.35) & (self.x < 0), 'right': (self.f[:, 0] > 0.35) & (self.x > 0), 'top': self.f[:, 1] > 0.35, 'under': self.f[:, 1] < -0.35}[side]
        return u * c + v * s, v * c - u * s, faces

    def words(self, text, high, side, x, y, z, turn=0.0, font=FONT, lean=0.0):
        """Where the words are, their middle there."""
        mask, wide = lettering(text, font)
        u, v, faces = self.flat(side, x, y, z, turn)
        u = (u - v * lean) / high * mask.shape[0] + mask.shape[1] / 2
        v = mask.shape[0] / 2 - v / high * mask.shape[0]
        out = faces & (u >= 0) & (v >= 0) & (u < mask.shape[1]) & (v < mask.shape[0])
        k = np.flatnonzero(out)
        out[k] = mask[v[k].astype(int), u[k].astype(int)]
        return out

    def finish(self):
        """Lines between the panels, and each panel a little other than the next."""
        gap = np.full(len(self.cells), 9.0, np.float32)      # metres to the nearest line
        cell = np.zeros(len(self.cells), np.int64)

        def lines(where, v, places):
            places = np.array(places, np.float32)
            d = np.abs(v[where][:, None] - places[None]).min(1)
            gap[where] = np.minimum(gap[where], d)
            cell[where] = cell[where] * 31 + np.searchsorted(places, v[where])
        hull = self.on('body', 'nose', 'spine', 'duct', 'patch')
        lines(hull, self.z, [self.front + 1.63, -2.95, -1.95, -1.1, 0.62, 1.7, 2.55, 3.6, 4.45, 5.4, 6.3, 7.2, 8.0, 8.9])
        lines(self.on('body'), self.y, [-0.28, 0.12, 0.47])
        for name in ('wing', 'tailplane', 'fin'):
            m = self.on(name)
            if not m.any():
                continue
            low, high = self.box(name)
            u, v = self.chord(name)
            span = high[1] - low[1] if name == 'fin' else high[0] - low[0]
            mid = 1.7 if name == 'wing' else 1.1             # (about a chord's length)
            stations = {'wing': [0.30, 0.62, 0.93], 'tailplane': [0.5], 'fin': [0.22, 0.62]}[name]
            chords = {'wing': [0.10, 0.45, 0.74], 'tailplane': [0.12, 0.6], 'fin': [0.13, 0.70]}[name]
            lines(m, v * span, [t * span for t in stations])
            lines(m, u * mid, [t * mid for t in chords])
        tone = np.random.default_rng(5).uniform(-1, 1, 997).astype(np.float32)[(cell * 7 + self.kind) % 997]
        self.color *= (1 + 0.035 * tone)[:, None]
        self.color = np.clip(self.color, 0, 1)
        self.color[gap < 0.0055] *= self.lined

    def picture(self, value):
        """The points as pixels; what no part uses takes the color beside it."""
        n = self.size
        k = (self.cells // self.n // FINE) * n + self.cells % self.n // FINE
        count = np.bincount(k, minlength=n * n).astype(np.float32)
        out = np.stack([np.bincount(k, value[:, c], n * n) for c in range(3)], -1).astype(np.float32).reshape(n, n, 3)
        return spread(out, count.reshape(n, n, 1))


def spread(total, count):
    here = total / np.maximum(count, 1)
    if total.shape[0] == 1:
        return here
    seen = (count > 0).astype(np.float32)
    a, b = here * seen, seen
    small = a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]
    n = b[0::2, 0::2] + b[1::2, 0::2] + b[0::2, 1::2] + b[1::2, 1::2]
    under = spread(small, n).repeat(2, 0).repeat(2, 1)
    return np.where(count > 0, here, under)


LETTERS = {}


def lettering(text, font):
    """The words as a picture of 200 pixels a line, capitals from edge to edge."""
    if (text, font) in LETTERS:
        return LETTERS[text, font]
    c = bpy.data.curves.new('t', 'FONT')
    c.body, c.font, c.size, c.resolution_u = text, bpy.data.fonts.load(font, check_existing=True), 1.0, 6
    o = bpy.data.objects.new('t', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    v = np.array([q.co[:2] for q in me.vertices])
    low, high = v.min(0), v.max(0)
    k = 200 / (high[1] - low[1])
    w, h = int((high[0] - low[0]) * k) + 1, 200
    mask = np.zeros((h, w), bool)
    for t in me.loop_triangles:
        p = (v[list(t.vertices)] - low) * k
        p[:, 1] = h - p[:, 1]
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
        x1, y1 = np.ceil(p.max(0)).astype(int) + 1
        x, y = np.meshgrid(np.arange(x0, min(x1, w)) + 0.5, np.arange(y0, min(y1, h)) + 0.5)
        e = [(p[(i + 1) % 3][0] - p[i][0]) * (y - p[i][1]) - (p[(i + 1) % 3][1] - p[i][1]) * (x - p[i][0]) for i in range(3)]
        mask[y0:y1, x0:x1] |= np.all([q >= -1e-6 for q in e], 0) | np.all([q <= 1e-6 for q in e], 0)
    bpy.data.objects.remove(o)
    LETTERS[text, font] = mask, w
    return LETTERS[text, font]


# ---------------------------------------------------------------------------
# Pictures

def save(path, picture):
    h, w, _ = picture.shape
    im = bpy.data.images.new('out', w, h, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = picture[::-1]
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save()
    bpy.data.images.remove(im)


def look(s, color, way, up, w, h, room=1.04, back=(0.10, 0.11, 0.12)):
    """The jet from far away, drawn from the picture of its paint; what is not painted is dark."""
    at, uv = s.tris
    way = np.array(way, float) / np.linalg.norm(way)
    right = np.cross(way, up)
    right /= np.linalg.norm(right)
    up = np.cross(right, way)
    q = np.stack([at @ right, -(at @ up), at @ way], -1)
    low, high = q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0)
    k = min(w / (high[0] - low[0]), h / (high[1] - low[1])) / room
    q[..., :2] = (q[..., :2] - (low + high)[:2] / 2) * k + np.array([w / 2, h / 2])
    out = np.tile(np.array(back, np.float32), (h, w, 1))
    deep = np.full((h, w), 1e9)
    n = np.cross(at[:, 1] - at[:, 0], at[:, 2] - at[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    sun = np.array([-0.35, 0.8, -0.45]) / np.linalg.norm([-0.35, 0.8, -0.45])
    light = 0.62 + 0.38 * np.clip(n @ sun, -0.6, 1)
    toward = n @ way < 0
    for t in np.flatnonzero(toward):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = q[t]
        whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(whole) < 1e-9:
            continue
        x0, x1 = max(int(min(ax, bx, cx)), 0), min(int(max(ax, bx, cx)) + 2, w)
        y0, y1 = max(int(min(ay, by, cy)), 0), min(int(max(ay, by, cy)) + 2, h)
        x, y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        b = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / whole
        c = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / whole
        z = az + b * (bz - az) + c * (cz - az)
        m = (b >= -1e-6) & (c >= -1e-6) & (b + c <= 1 + 1e-6) & (z < deep[y0:y1, x0:x1])
        if not m.any():
            continue
        b, c = b[m][:, None], c[m][:, None]
        t_uv = (uv[t][0] * (1 - b - c) + uv[t][1] * b + uv[t][2] * c) * color.shape[0]
        k_ = np.clip(t_uv.astype(int), 0, color.shape[0] - 1)
        out[y0:y1, x0:x1][m] = color[k_[:, 1], k_[:, 0]] * light[t]
        deep[y0:y1, x0:x1][m] = z[m]
    return out


def views(s, color, w, h):
    """From the left above, from above, from the left, from under."""
    a, b = w // 2, h // 2
    return np.concatenate([
        np.concatenate([look(s, color, (0.75, -0.62, 0.85), (0, 1, 0), a, b), look(s, color, (0, -1, 0.001), (1, 0, 0), a, b)], 1),
        np.concatenate([look(s, color, (1, -0.02, 0.0), (0, 1, 0), a, b), look(s, color, (0.7, 0.45, -0.8), (0, 1, 0), a, b)], 1)])


def thumbnail(s, color, w=448, h=320):
    """For the PNT page: from above and before, drawn twice as large."""
    big = look(s, color, (0.62, -0.95, 0.80), (0, 1, 0), w * 2, h * 2, back=(0.04, 0.04, 0.055))
    return big.reshape(h, 2, w, 2, 3).mean((1, 3))
