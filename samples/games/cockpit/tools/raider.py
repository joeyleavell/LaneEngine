"""The enemy's jet, for make_scene.py: a twin-engined, twin-tailed fighter, 17 m long, its middle at the origin and
its nose to -z. PARTS: {material: (positions, normals, indices)}, a mesh each."""
import math


def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def unit(a):
    l = math.sqrt(dot(a, a)) or 1.0
    return tuple(x / l for x in a)


def smooth(faces, crease=40.0):
    """A triangle mesh of the faces, round where they meet at less than the crease."""
    at, normals = {}, []
    for f in faces:
        n = [0.0, 0.0, 0.0]
        for p, q in zip(f, f[1:] + f[:1]):   # (its length is twice the face's area)
            n = [a + b for a, b in zip(n, cross(p, q))]
        normals.append(n)
        for p in f:
            at.setdefault(tuple(round(v, 4) for v in p), []).append(len(normals) - 1)
    least, pos, nrm, idx = math.cos(math.radians(crease)), [], [], []
    for f, n in zip(faces, normals):
        b, own = len(pos), unit(n)
        for p in f:
            near = [normals[k] for k in at[tuple(round(v, 4) for v in p)] if dot(unit(normals[k]), own) > least]
            pos.append(tuple(p))
            nrm.append(unit([sum(v[i] for v in near) for i in range(3)]))
        for k in range(1, len(f) - 1):
            idx += [b, b + k, b + k + 1]
    return pos, nrm, idx


def loft(rings):
    """Closed rings of as many points each, one after the other, with both ends shut; faces look outward."""
    faces, n = [list(rings[0]), list(rings[-1])[::-1]], len(rings[0])
    for a, b in zip(rings, rings[1:]):
        faces += [[a[(k + 1) % n], a[k], b[k], b[(k + 1) % n]] for k in range(n)]
    mid = [sum(p[i] for r in rings for p in r) / (n * len(rings)) for i in range(3)]
    out = sum(dot(cross([f[1][i] - f[0][i] for i in range(3)], [f[2][i] - f[0][i] for i in range(3)]),
                  [f[0][i] - mid[i] for i in range(3)]) for f in faces if len(f) == 4)
    return faces if out > 0 else [f[::-1] for f in faces]


def ring(x, y, z, half, tall, e=2.0, n=24):
    """A rounded box (e = 2: an ellipse) across the jet."""
    def c(v): return math.copysign(abs(v) ** (2 / e), v)
    return [(x + half * c(math.cos(k / n * math.tau)), y + tall * c(math.sin(k / n * math.tau)), z) for k in range(n)]


def wing(*sections):
    """Sections (leading edge, trailing edge, half its thickness), from the root to the tip."""
    a, b = sections[0], sections[-1]
    n = unit(cross([q - p for p, q in zip(a[0], a[1])], [q - p for p, q in zip(a[0], b[0])]))
    out = [(0, 0), (0.03, 0.45), (0.15, 0.85), (0.4, 1.0), (0.7, 0.65), (1.0, 0.04)]
    return loft([[tuple(p + (q - p) * u + m * t * v for p, q, m in zip(lead, trail, n))
                  for u, v in out + [(u, -v) for u, v in out[:0:-1]]] for lead, trail, t in sections])


skin = loft([ring(0, y, z, h, t, e) for z, y, h, t, e in (
    (-7.3, 0.00, 0.33, 0.34, 2.0), (-6.4, 0.08, 0.47, 0.53, 2.0), (-5.2, 0.17, 0.58, 0.70, 2.2), (-3.8, 0.22, 0.68, 0.78, 2.4), (-2.0, 0.22, 0.82, 0.74, 2.6),
    (0.0, 0.18, 0.95, 0.62, 2.6), (2.5, 0.12, 0.95, 0.48, 2.6), (5.0, 0.06, 0.70, 0.34, 2.4), (7.6, 0.02, 0.32, 0.18, 2.0), (8.6, 0.00, 0.10, 0.08, 2.0))])
skin += loft([ring(0, y, z, h, t) for z, y, h, t in ((-3.0, 0.75, 0.40, 0.42), (-1.5, 0.62, 0.42, 0.40), (0.5, 0.45, 0.36, 0.34), (3.0, 0.25, 0.22, 0.26))])
nose = loft([ring(0, y, z, h, h * 1.03) for z, y, h in ((-9.0, -0.12, 0.01), (-8.85, -0.11, 0.07), (-8.4, -0.08, 0.17), (-7.8, -0.04, 0.27), (-7.3, 0.0, 0.33))])
glass = loft([ring(0, y, z, h, t) for z, y, h, t in ((-5.75, 0.62, 0.05, 0.05), (-5.3, 0.70, 0.27, 0.30), (-4.6, 0.78, 0.36, 0.50), (-3.8, 0.80, 0.39, 0.50), (-3.0, 0.75, 0.39, 0.41))])
dark, hot = [], []
for s in (-1, 1):
    skin += loft([ring(s * x, y, z, h, t, e) for z, x, y, h, t, e in (
        (-2.3, 1.30, -0.42, 0.42, 0.50, 5.0), (-0.5, 1.32, -0.42, 0.50, 0.52, 4.0), (2.5, 1.25, -0.25, 0.58, 0.54, 2.8), (5.5, 1.15, -0.10, 0.60, 0.58, 2.2), (7.2, 1.10, -0.05, 0.55, 0.55, 2.0))])
    dark += loft([ring(s * 1.30, -0.42, z, 0.36, 0.44, 5.0) for z in (-2.34, -2.28)])
    hot += loft([ring(s * 1.10, -0.05, z, r, r) for z, r in ((7.2, 0.52), (7.9, 0.49), (8.5, 0.40))])
    dark += loft([ring(s * 1.10, -0.05, z, 0.34, 0.34) for z in (8.45, 8.53)])
    skin += wing(((s * 0.45, 0.22, -5.0), (s * 0.45, 0.18, 4.6), 0.10), ((s * 0.95, 0.20, -3.2), (s * 0.95, 0.16, 4.6), 0.12), ((s * 1.75, 0.16, -0.9), (s * 1.75, 0.12, 4.4), 0.12),
                 ((s * 5.6, 0.02, 2.25), (s * 5.6, 0.02, 3.95), 0.035), ((s * 5.7, 0.02, 2.5), (s * 5.7, 0.02, 3.9), 0.01))
    skin += wing(((s * 1.5, 0.0, 5.4), (s * 1.5, 0.0, 8.1), 0.07), ((s * 3.8, -0.05, 7.4), (s * 3.8, -0.05, 8.8), 0.02))
    skin += wing(((s * 1.62, 0.15, 3.7), (s * 1.62, 0.15, 7.0), 0.07), ((s * 2.05, 2.7, 6.0), (s * 2.05, 2.7, 7.6), 0.02))
    dark += wing(((s * 2.05, 2.70, 5.99), (s * 2.05, 2.70, 7.61), 0.022), ((s * 2.09, 2.95, 6.2), (s * 2.09, 2.95, 7.6), 0.015))
PARTS = {'Raider': smooth(skin), 'Raider nose': smooth(nose), 'Raider glass': smooth(glass, 60), 'Raider dark': smooth(dark), 'Raider metal': smooth(hot)}
