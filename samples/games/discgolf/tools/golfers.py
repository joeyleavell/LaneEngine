"""The players' bodies, for tools/make_scene.py: `put` adds the scene's eight."""
import math

from shapes import cross, join, sub, unit


def limb(a, b, ra, rb, n=14):
    """A round limb from a to b, its ends round."""
    d = unit(sub(b, a))
    line = [(a, 0.0), *[(tuple(a[j] - d[j] * ra * math.cos(t) for j in range(3)), ra * math.sin(t)) for t in (.5, 1.0, math.pi / 2)]]
    line[0] = (tuple(a[j] - d[j] * ra for j in range(3)), 0.0)
    line += [(tuple(b[j] + d[j] * rb * math.cos(t) for j in range(3)), rb * math.sin(t)) for t in (math.pi / 2, 1.0, .5)]
    line += [(tuple(b[j] + d[j] * rb for j in range(3)), 0.0)]
    u = unit(cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)))
    v = cross(d, u)
    pos, nrm, idx = [], [], []
    for k, (p, r) in enumerate(line):
        end = a if k < 4 else b
        for i in range(n):
            c, s = math.cos(i / n * math.tau), math.sin(i / n * math.tau)
            q = tuple(u[j] * c + v[j] * s for j in range(3))
            at = tuple(p[j] + q[j] * r for j in range(3))
            pos.append(at)
            nrm.append(unit(sub(at, end)))
    for k in range(len(line) - 1):
        for i in range(n):
            e, f, g_, h = k * n + i, k * n + (i + 1) % n, (k + 1) * n + i, (k + 1) * n + (i + 1) % n
            idx += [e, f, h, e, h, g_]
    return pos, nrm, idx


def flat(part, about, k):
    """The part squeezed front to back."""
    return [(x, y, about + (z - about) * k) for x, y, z in part[0]], [unit((a, b, c / k)) for a, b, c in part[1]], part[2]


# A player, looking down -z: the game turns them and the arm (src/view.lane)
legs = join(limb((-.10, .88, 0), (-.13, .10, .02), .085, .05), limb((.10, .88, 0), (.13, .10, .02), .085, .05),
            limb((-.13, .05, .03), (-.13, .04, -.13), .05, .045), limb((.13, .05, .03), (.13, .04, -.13), .05, .045))
shirt = join(flat(limb((0, 1.00, 0), (0, 1.32, 0), .165, .185, 24), 0, .72), limb((-.19, 1.38, 0), (-.27, 1.14, .01), .065, .052))
head = join(limb((0, 1.44, 0), (0, 1.55, 0), .055, .055), flat(limb((0, 1.62, -.01), (0, 1.70, -.01), .092, .098, 24), 0, 1.1),
            limb((-.27, 1.14, .01), (-.24, .92, -.07), .042, .034))
arm = join(limb((.05, 0, -.10), (.02, -.02, -.42), .055, .042), limb((.02, -.02, -.42), (0, -.03, -.68), .042, .034))


def put(add, mesh, shirts):
    LEGS, HEAD, ARM = mesh('Legs', legs, 'Trousers'), mesh('Head', head, 'Skin'), mesh('Arm', arm, 'Skin')
    for i in range(8):
        p = add('Golfer %d' % (i + 1), -1, None, (0, -50, 0), components={'golfer': {'player': i + 1}})
        add('Shirt', p, mesh('Shirt %d' % (i + 1), shirt, 'Shirt %d' % (i + 1)))
        add('Legs', p, LEGS)
        add('Head', p, HEAD)
        add('Arm', p, ARM, (0, 1.30, 0))
