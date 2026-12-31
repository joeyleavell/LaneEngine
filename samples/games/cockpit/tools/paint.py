"""Lays the jet's painted parts out on one picture, for make_liveries.py to paint and src/liveries.lane
to put on. make_cockpit.py calls lay_out() with those parts, whatever their shape.

Each part is looked at from its six sides; each side is a chart as it is seen from there. The charts are
packed by their outlines, as large as they all fit: the paint is in the model's own metres, so where a
chart lies does not show.
"""
import math
import numpy as np

PAINTED = ('Skin', 'Skin dark', 'Nose')   # materials of the part "Hull"
SIZE = 2048       # pixels a side
CELL = 8          # pixels a cell of the packing
CELLS = SIZE // CELL
FRONT = -1.0      # before this the pilot sees the hull from near: more pixels there
AXES = {'x': (2, 1), 'y': (0, 2), 'z': (0, 1)}


def side_of(n, c, middle):
    """From which side a face is seen; `middle`: its part lies on both sides of the jet's middle."""
    if abs(n[2]) > 0.8:
        return 'z', n[2] > 0, ''
    if abs(n[0]) > abs(n[1]):
        inside = middle and n[0] * c[0] < 0
        return 'x', n[0] > 0, 'inside' if inside else ('front' if middle and c[2] < FRONT else '')
    return 'y', n[1] > 0, 'front' if middle and n[1] > 0 and c[2] < FRONT else ''


DENSE = {'': 1.0, 'front': 1.7, 'inside': 0.1}


class Chart:
    def __init__(self, axis, dense):
        self.axes, self.dense, self.faces = AXES[axis], dense, []

    def close(self):
        p = np.concatenate([f[2] for f in self.faces])
        self.low, self.size = p.min(0), p.max(0) - p.min(0)

    def cells(self, scale):
        """Which cells it covers, with a cell's rim round it."""
        k = scale * self.dense / CELL * 4       # (in quarters of a cell)
        w, h = (int(math.ceil(s * k / 4)) + 3 for s in self.size)
        fine = np.zeros((h * 4, w * 4), bool)
        for _, _, p in self.faces:
            q = (p - self.low) * k + 4
            x0, y0 = np.floor(q.min(0)).astype(int)
            x1, y1 = np.ceil(q.max(0)).astype(int) + 1
            fine[y0:y1, x0:x1] |= covered(q, np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5, 0.75)
        coarse = fine.reshape(h, 4, w, 4).any((1, 3))
        out = coarse.copy()
        out[1:] |= coarse[:-1]; out[:-1] |= coarse[1:]
        wide = out.copy()
        wide[:, 1:] |= out[:, :-1]; wide[:, :-1] |= out[:, 1:]
        return wide


def covered(q, xs, ys, room):
    """The points within `room` of a flat face's outline or in it."""
    x, y = np.meshgrid(xs, ys)
    odd = np.zeros(x.shape, bool)
    near = np.zeros(x.shape, bool)
    for a, b in zip(q, np.roll(q, -1, 0)):
        d = b - a
        crosses = (a[1] > y) != (b[1] > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            odd ^= crosses & (x < a[0] + (y - a[1]) * d[0] / d[1])
        t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(d @ d, 1e-12), 0, 1)
        near |= np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]) < room
    return odd | near


def pack(charts, scale):
    """[(turns, x, y)] in cells, or None: they do not fit. The first free place, from the top."""
    free = np.zeros((CELLS, CELLS), np.float32)
    masks = [c.cells(scale) for c in charts]
    out = [None] * len(charts)
    for i in sorted(range(len(charts)), key=lambda i: -masks[i].sum()):
        spectrum, best = np.fft.rfft2(free, (CELLS * 2, CELLS * 2)), None
        for turns in range(4):
            m = np.rot90(masks[i], turns).astype(np.float32)
            h, w = m.shape
            if h > CELLS or w > CELLS:
                continue
            hits = np.fft.irfft2(spectrum * np.conj(np.fft.rfft2(m, (CELLS * 2, CELLS * 2))), (CELLS * 2, CELLS * 2))
            open_ = hits[:CELLS - h + 1, :CELLS - w + 1] < 0.5
            if open_.any():
                k = int(open_.argmax())
                y, x = divmod(k, open_.shape[1])
                if best is None or y + h < best[0]:
                    best = y + h, turns, x, y, m
        if best is None:
            return None
        _, turns, x, y, m = best
        free[y:y + m.shape[0], x:x + m.shape[1]] += m
        out[i] = turns, x, y, masks[i].shape
    return out


def lay_out(objects):
    """Gives each object's mesh the picture's texture coordinates."""
    charts = {}
    for k, o in enumerate(objects):
        me = o.data
        at = np.array([v.co for v in me.vertices])
        middle = at[:, 0].min() < -0.2 and at[:, 0].max() > 0.2
        layer = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            axis, positive, where = side_of(p.normal, p.center, middle)
            c = charts.setdefault((k, axis, positive, where), Chart(axis, DENSE[where]))
            c.faces.append((layer, list(p.loop_indices), at[list(p.vertices)][:, c.axes]))
    charts = list(charts.values())
    for c in charts:
        c.close()
    low, high, places = 20.0, 400.0, None
    while high / low > 1.015:
        scale = math.sqrt(low * high)
        found = pack(charts, scale)
        if found:
            low, places, used = scale, found, scale
        else:
            high = scale
    for c, (turns, x, y, (h, w)) in zip(charts, places):
        k = used * c.dense / CELL
        for layer, loops, p in c.faces:
            q = (p - c.low) * k + 1.0            # (a cell's rim)
            u, v = q[:, 0], q[:, 1]
            wide, high_ = w, h
            for _ in range(turns):               # as np.rot90 turns the mask
                u, v = v, wide - u
                wide, high_ = high_, wide
            for i, a, b in zip(loops, u, v):
                layer.data[i].uv = ((x + a) / CELLS, 1.0 - (y + b) / CELLS)
    print(f'paint: {len(charts)} charts, {used:.0f} pixels a metre')
