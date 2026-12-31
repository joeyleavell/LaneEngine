"""Lays the war's road, posts and airfield out on "Wide Alps": the land's "ways", tools/war.json
(which make_scene.py builds the scene from) and src/road.lane. Wants numpy (Blender's Python has it) and
the tiles' file of the land, which the game's first start writes:

    python tools/lay_war.py .cache/kept/tiles-*.parts [picture.png]

Run it on a land without ways (take "ways" out of the file and start the game once), else it lays the
road on the old one.
"""
import heapq, json, math, os, re, struct, sys, zlib
import numpy as np

GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAND = os.path.join(GAME, 'Wide Alps.lterrain')
FROM, TO = (2428, 5552), (-3968, 27776)   # near where the two sides begin
SIDE, T, N = 65536, 256, 1024
CELL = SIDE // N
STEP = 50.0              # of the road's points in the game
POSTS = 8
GRASS, GRAVEL, FIELD = 3, 7, 10     # layers of the land without trees; the last is the airfield's meadow


def read(path):
    """Heights every 32 m, and the rivers and lakes."""
    f = open(path, 'rb')
    h = struct.unpack('<QQ2Iff2I6Q', f.read(88))
    first = sum((64 >> k) ** 2 for k in range(3))
    a = np.zeros((8 * T, 8 * T), np.float32)
    for i in range(64):
        f.seek(h[12] + (first + i) * T * T * 3)
        z, x = i // 8 * T, i % 8 * T
        a[z:z + T, x:x + T] = np.frombuffer(f.read(T * T * 2), np.uint16).reshape(T, T)
    f.seek(h[11])
    w = f.read(h[12] - h[11])
    lines = []
    for k in range(16):
        n, = struct.unpack_from('<I', w, 1120 * k + 1068)
        lines.append([struct.unpack_from('<4f', w, 1120 * k + 44 + 16 * i) for i in range(n)])
    lakes = []
    for k in range(struct.unpack_from('<I', w, 17924 + 1136 * 128)[0]):
        n, = struct.unpack_from('<I', w, 17924 + 1136 * k + 1068)
        lakes.append([struct.unpack_from('<2f', w, 17924 + 1136 * k + 44 + 8 * i) for i in range(n)])
    return h[4] + a * h[5] / 65535, lines, lakes


fine, rivers, lakes = read(sys.argv[1])
pairs = fine.reshape(N, 2, N, 2)
h, rough = pairs.mean((1, 3)), pairs.max((1, 3)) - pairs.min((1, 3))


def ground(x, z):
    u, v = (x + SIDE / 2) / 32, (z + SIDE / 2) / 32
    i, j = int(v), int(u)
    a, b = v - i, u - j
    return float((fine[i, j] * (1 - b) + fine[i, j + 1] * b) * (1 - a) + (fine[i + 1, j] * (1 - b) + fine[i + 1, j + 1] * b) * a)


wet = np.full((N, N), 1e4)      # meters to the nearest water, near it
def soak(x, z, r):
    i0, j0, q = int((z + SIDE / 2) / CELL), int((x + SIDE / 2) / CELL), int(r / CELL) + 5
    for i in range(max(0, i0 - q), min(N, i0 + q + 1)):
        for j in range(max(0, j0 - q), min(N, j0 + q + 1)):
            wet[i, j] = min(wet[i, j], math.hypot(j * CELL - SIDE / 2 + CELL / 2 - x, i * CELL - SIDE / 2 + CELL / 2 - z) - r)
water = []
for line in rivers:
    for p, q in zip(line, line[1:]):
        n = max(1, int(math.hypot(q[0] - p[0], q[2] - p[2]) / 20))
        water += [[p[c] + (q[c] - p[c]) * k / n for c in (0, 2)] + [(p[3] + (q[3] - p[3]) * k / n) / 2] for k in range(n)]
for lake in lakes:
    x, z = np.mean(lake, 0)
    water.append([x, z, max(math.dist((x, z), p) for p in lake)])
water = [p for p in water if abs(p[0]) < SIDE / 2 and abs(p[1]) < SIDE / 2]
for p in water: soak(*p)
W = np.array(water)
def dry(x, z): return float((np.hypot(W[:, 0] - x, W[:, 1] - z) - W[:, 2]).min())


def cell_of(p): return int((p[1] + SIDE / 2) / CELL), int((p[0] + SIDE / 2) / CELL)
def find_way(a, b):
    cost = 1 + (np.maximum(rough - 2, 0) / 6) ** 1.6 + np.where(wet < 0, 60, np.where(wet < 120, 6 * (1 - wet / 120), 0))
    s, e = cell_of(a), cell_of(b)
    best, back, heap = {s: 0}, {}, [(0, s)]
    steps = [(i, j) for i in range(-2, 3) for j in range(-2, 3) if math.gcd(i, j) == 1]
    while heap:
        f, u = heapq.heappop(heap)
        if u == e: break
        if f - math.dist(u, e) > best[u] + 1e-6: continue
        for i, j in steps:
            v = u[0] + i, u[1] + j
            if not (0 <= v[0] < N and 0 <= v[1] < N): continue
            far = math.hypot(i, j)
            c = best[u] + far * (cost[u] + cost[v]) / 2 * (1 + (abs(h[v] - h[u]) / (far * CELL) / 0.05) ** 2)
            if c < best.get(v, 1e18):
                best[v], back[v] = c, u
                heapq.heappush(heap, (c + math.dist(v, e), v))
    way = [e]
    while way[-1] != s: way.append(back[way[-1]])
    return np.array([(j * CELL - SIDE / 2 + CELL / 2, i * CELL - SIDE / 2 + CELL / 2) for i, j in way[::-1]])


def even(p, step):
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    t = np.linspace(0, s[-1], max(int(round(s[-1] / step)), 1) + 1)
    return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)


def smooth(p, r):
    k = np.hanning(2 * r + 3)[1:-1]
    pad = np.concatenate([np.repeat(p[:1], r, 0), p, np.repeat(p[-1:], r, 0)])
    out = np.stack([np.convolve(pad[:, c], k / k.sum(), 'valid') for c in (0, 1)], 1)
    out[0], out[-1] = p[0], p[-1]
    return out


def rounded(p):
    """The curve that the land lays (eng/terrain/land/land.lane)."""
    out = []
    for k in range(len(p) - 1):
        a, b, c, d = p[max(k, 1) - 1], p[k], p[k + 1], p[min(k + 2, len(p) - 1)]
        for i in range(8):
            t = i / 8
            out.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * 0.5)
    return np.array(out + [p[-1]])


# The airfield: the levelest strip near FROM. Its line runs along -z of its entity; the pad is wider to
# its left, where the apron is.
LONG, PAD_WIDE, PAD_AT, OVER = 1342.0, 330.0, -55.0, 260.0
best = None
for turn in range(0, 360, 5):
    s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
    def on(x, z, o): return o[0] + x * c + z * s, o[1] - x * s + z * c
    for ox in range(FROM[0] - 2600, FROM[0] + 2601, 100):
        for oz in range(FROM[1] - 2600, FROM[1] + 2601, 100):
            pts = [on(x, z, (ox, oz)) for x in (-210, -55, 100) for z in range(int(OVER), -int(LONG + OVER) - 1, -266)]
            if not all(wet[cell_of(p)] > 110 for p in pts): continue
            y = [h[cell_of(p)] for p in pts]
            ahead = [h[cell_of(on(0, z, (ox, oz)))] for z in (1500, 2500, 3500, -2800, -3800, -4800)]
            m = float(np.mean(y))
            worst = max(abs(v - m) for v in y) + 0.25 * max(0, max((v - m) / d * 1000 for v, d in zip(ahead, (1.5, 2.5, 3.5, 1.5, 2.5, 3.5))) / 1000 - 45)
            if best is None or worst < best[0]: best = worst, turn, ox, oz, m, max(ahead) - m
worst, turn, ox, oz, level, over = best
print('airfield at', ox, oz, 'turned', turn, 'y %.1f' % level, 'ground within %.1f m' % worst, 'highest ahead %.0f m' % over)
s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
def on(x, z): return ox + x * c + z * s, oz - x * s + z * c
level = round(level, 1)
def strip(wide, bank, layer, x, z0, z1): return {'width': wide, 'bank': bank, 'layer': layer, 'level': level, 'points': [on(x, z0), on(x, z1)]}
# The rough field, mown grass beside the asphalt, and gravel under it, where nothing grows (make_scene.py's
# 'Runway' lies on it)
ways = [strip(PAD_WIDE, 90.0, FIELD, PAD_AT, OVER, -LONG - OVER),
        strip(112.0, 8.0, GRASS, 0, 60, -LONG - 60), strip(150.0, 8.0, GRASS, -100, -190, -460),
        strip(51.0, 1.0, GRAVEL, 0, 3, -LONG - 3), strip(130.0, 1.0, GRAVEL, -86, -227, -423)]

gate = min((on(-215, -325), on(110, -325)), key=lambda p: math.dist(p, TO))   # where the road leaves it
way = even(smooth(even(find_way(gate, TO), 50.0), 5), 420.0)
curves, roads = [], []
for k in range(0, len(way) - 1, 22):
    roads.append(way[k:k + 23])
    curves.append(rounded(roads[-1]))
line = even(np.concatenate([q[:-1] for q in curves[:-1]] + [curves[-1]]), STEP)
near = [dry(*p) for p in line]
print('road %.1f km in %d ways, nearest to water %.0f m at %s' % (len(line) * STEP / 1000, len(roads), min(near), line[int(np.argmin(near))]))
y = np.array([ground(*p) for p in line])
print('steepest %.2f' % (np.abs(np.diff(y)) / STEP).max(), 'from', y[0], 'to', y[-1])

# Where the road meets water
bridges = []
for i in range(1, len(line) * 5 - 5):
    p = line[i // 5] + (line[i // 5 + 1] - line[i // 5]) * (i % 5) / 5
    if dry(*p) < 0 and not (bridges and math.dist(p, bridges[-1]['at']) < 70):
        d = line[min(i // 5 + 2, len(line) - 1)] - line[max(i // 5 - 1, 0)]
        d = d / np.hypot(*d)
        e = [ground(*(p + d * u)) for u in (-45, 45)]
        bridges.append({'at': [float(p[0]), float(p[1])], 'y': round(max(e) + 0.4, 1), 'turn': math.degrees(math.atan2(-d[0], -d[1]))})
        print('bridge at', np.round(p), 'banks', np.round(e, 1))

# A post beside the road every so often, at the levelest place there is
posts, pads = [{'name': 'Airfield', 'along': 0.0, 'at': on(-130, -325), 'y': level, 'turn': turn}], []
last = (len(line) - 1) * STEP - 200.0
for k in range(1, POSTS):
    want = last * k / (POSTS - 1)
    top = None
    for i in range(int((want - 900) / STEP), min(int((want + 900) / STEP), len(line) - 3)):
        d = line[i + 2] - line[i - 2]
        d = d / np.hypot(*d)
        for side in (-1, 1):
            m = line[i] + np.array([-d[1], d[0]]) * side * 105.0
            q = [m + d * u + np.array([-d[1], d[0]]) * v for u in (-90, 0, 90) for v in (-80, 0, 80)]
            v = [ground(*p) for p in q]
            bad = max(v) - min(v) + max(0, 150 - dry(*m)) * 0.5
            if top is None or bad < top[0]: top = bad, i, m, d, float(np.mean(v))
    bad, i, m, d, py = top
    print('post %d at %.1f km, y %.0f, uneven by %.1f m, water %.0f m' % (k, i * STEP / 1000, py, bad, dry(*m)), np.round(m))
    posts.append({'name': 'Post %d' % k, 'along': i * STEP, 'at': [float(v) for v in m], 'y': round(py, 1), 'turn': math.degrees(math.atan2(-d[0], -d[1]))})
    pads.append({'width': 160.0, 'bank': 45.0, 'layer': GRAVEL, 'level': round(py, 1), 'points': [m - d * 80, m + d * 80]})
# (a strip without trees first: from the air a road in a wood is not to be seen)
ways += [{'width': 110.0, 'bank': 30.0, 'layer': GRASS, 'points': r} for r in roads]
ways += pads + [{'width': 12.0, 'bank': 14.0, 'layer': GRAVEL, 'points': r} for r in roads]

def nums(p): return [[round(float(v), 1) for v in q] for q in p]
text = open(LAND, encoding='utf-8').read()
text = re.sub(r',\n  "ways": \[.*?\n  \]', '', text, flags=re.S).rstrip()
assert text.endswith('}')
text = text[:-1].rstrip() + ',\n  "ways": [\n' + ',\n'.join('    ' + json.dumps({**w, 'points': nums(w['points'])}) for w in ways) + '\n  ]\n}\n'
open(LAND, 'w', encoding='utf-8', newline='\n').write(text)
json.dump({'field': [ox, level, oz], 'turn': turn, 'posts': [{**p, 'at': nums([p['at']])[0], 'turn': round(p['turn'], 1)} for p in posts],
           'bridges': [{**b, 'at': nums([b['at']])[0], 'turn': round(b['turn'], 1)} for b in bridges]},
          open(os.path.join(GAME, 'tools', 'war.json'), 'w', newline='\n'), indent=1)
with open(os.path.join(GAME, 'src', 'road.lane'), 'w', newline='\n') as f:
    f.write('// The road of the war, a point every %d m from the airfield on. Written by tools/lay_war.py.\n\n' % STEP)
    f.write('const ROAD_STEP: f32 = %.1f;\nconst ROAD_POINTS: u32 = %d;\nconst ROAD: [ROAD_POINTS]f32x2 = [\n' % (STEP, len(line)))
    f.write(''.join('    f32x2(%.1f, %.1f),\n' % tuple(p) for p in line) + '];\n')

if len(sys.argv) > 2:
    gy, gx = np.gradient(h, CELL)
    light, t = np.clip(0.75 - (gx + gy) * 0.5, 0.2, 1.2), np.clip(h / 2000, 0, 1)
    rgb = np.clip(np.stack([60 + t * 170, 100 + t * 120, 50 + t * 180], -1) * light[..., None], 0, 255).astype(np.uint8)
    rgb[wet < 0] = 40, 90, 255
    for p in line: i, j = cell_of(p); rgb[i, j] = 255, 40, 20
    for p in posts: i, j = cell_of(p['at']); rgb[i - 2:i + 3, j - 2:j + 3] = 255, 230, 0
    for z in range(0, -1342, -60): rgb[cell_of(on(0, z))] = 255, 255, 255
    rgb = rgb[500:1024, 480:880].repeat(2, 0).repeat(2, 1)
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(sys.argv[2], 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', rgb.shape[1], rgb.shape[0], 8, 2, 0, 0, 0))
                                  + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + r.tobytes() for r in rgb))) + chunk(b'IEND', b''))
