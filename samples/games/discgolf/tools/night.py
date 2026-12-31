"""What a round at night has: the stars, and two small lamps, which the game puts at the tee that is played
(src/sky_light.lane, src/sky_night.lane). For tools/make_scene.py. By itself it paints the ring that a drop leaves on
water (assets/effects/ring.png)."""
import math, os, random, struct, sys, zlib

from shapes import cross, unit

# (The game has them give off light after dusk, by these names)
MATERIALS = [('Stars', [0.0, 0.0, 0.0], 1.0, 0.0), ('Lamp post', [0.03, 0.035, 0.03], 0.6, 0.0),
             ('Lamp glass', [0.95, 0.72, 0.40], 0.35, 0.0)]


def stars(count=2600, radius=4000.0):
    """Small squares on a ball that face its middle, where the eye is; a third of them in a band across the sky."""
    dice = random.Random(11)
    pos, nrm, idx = [], [], []
    for k in range(count):
        a = dice.uniform(0, math.tau)
        if k % 3 == 0:
            d = unit((math.cos(a), math.sin(a) * 0.8, math.sin(a) * 0.6 + (dice.random() + dice.random() - 1) * 0.34))
        else:
            y = dice.uniform(-1, 1)
            r = math.sqrt(1 - y * y)
            d = (math.cos(a) * r, y, math.sin(a) * r)
        size = radius * (0.00050 + 0.0010 * dice.random() ** 6)
        u = unit(cross(d, (0.31, 0.2, 0.93)))
        v = cross(d, u)
        b = len(pos)
        for x, y in ((0, -1), (-1, 0), (0, 1), (1, 0)):
            pos.append(tuple(d[j] * radius + (u[j] * x + v[j] * y) * size for j in range(3)))
            nrm.append(tuple(-c for c in d))
        # (the side one sees is the one toward the middle)
        way = cross(tuple(pos[b + 1][j] - pos[b][j] for j in range(3)), tuple(pos[b + 2][j] - pos[b][j] for j in range(3)))
        inward = sum(way[j] * d[j] for j in range(3)) < 0
        idx += [b, b + 1, b + 2, b, b + 2, b + 3] if inward else [b, b + 2, b + 1, b, b + 3, b + 2]
    return pos, nrm, idx


def put(add, mesh, lathe):
    post = lathe([(0.055, -0.10), (0.055, 0.02), (0.018, 0.05), (0.018, 0.31), (0.05, 0.33), (0.05, 0.345), (0.0, 0.345)], 20)
    glass = lathe([(0.0, 0.345), (0.046, 0.345), (0.052, 0.39), (0.046, 0.435), (0.0, 0.435)], 20)
    cap = lathe([(0.0, 0.435), (0.075, 0.435), (0.06, 0.455), (0.0, 0.485)], 20)
    m = mesh('Lamp post', post, 'Lamp post'), mesh('Lamp glass', glass, 'Lamp glass'), mesh('Lamp cap', cap, 'Lamp post')
    for _ in range(2):
        e = add('Lamp', -1, m[0], (0, -50, 0), visible=False)
        add('Glass', e, m[1], casts_shadows=False)
        add('Cap', e, m[2])
    add('Stars', -1, mesh('Stars', stars(), 'Stars'), (0, 0, 0), visible=False, casts_shadows=False)


def ring(path, n=64):
    rows = b''
    for y in range(n):
        rows += b'\0'
        for x in range(n):
            r = math.hypot(x + 0.5 - n / 2, y + 0.5 - n / 2) / (n / 2)
            a = math.exp(-((r - 0.80) / 0.07) ** 2) + 0.45 * math.exp(-((r - 0.48) / 0.07) ** 2)
            rows += bytes((255, 255, 255, int(255 * min(a, 1.0) * (r < 1))))
    def chunk(what, data):
        return struct.pack('>I', len(data)) + what + data + struct.pack('>I', zlib.crc32(what + data))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


if __name__ == '__main__':
    ring(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'effects', 'ring.png'))
