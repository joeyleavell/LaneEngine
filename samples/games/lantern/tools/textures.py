"""Lantern Run's procedural textures: tileable hedge leaves and a gravel path.

Writes RGBA8 PNGs (pure Python, no numpy) to the folder given, default
../assets/textures. They go into the project through the editor's
import_asset tool; see TOOLING_LOG.md for why not write_texture.
"""
import math, os, random, struct, sys, zlib

N = 256


def png(path, w, h, rgba):
    raw = b"".join(b"\0" + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(data)


def lattice(period, seed):
    r = random.Random(seed)
    return [[r.random() for _ in range(period)] for _ in range(period)]


def value_noise(grid, period, x, y):
    """Smooth periodic value noise; x, y in lattice units."""
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - x0, y - y0
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = grid[y0 % period][x0 % period]
    b = grid[y0 % period][(x0 + 1) % period]
    c = grid[(y0 + 1) % period][x0 % period]
    d = grid[(y0 + 1) % period][(x0 + 1) % period]
    return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy


def fbm(octaves, x, y):
    v, amp, tot = 0.0, 0.5, 0.0
    for period, grid in octaves:
        v += amp * value_noise(grid, period, x * period, y * period)
        tot += amp
        amp *= 0.5
    return v / tot


def cells(points, x, y):
    """Distance to the nearest of points on the unit torus (Worley F1)."""
    best = 9.0
    for px, py in points:
        dx = abs(x - px); dx = min(dx, 1 - dx)
        dy = abs(y - py); dy = min(dy, 1 - dy)
        best = min(best, dx * dx + dy * dy)
    return math.sqrt(best)


def normal_map(height, strength):
    out = bytearray(N * N * 4)
    for y in range(N):
        for x in range(N):
            dx = height[y * N + (x + 1) % N] - height[y * N + (x - 1) % N]
            dy = height[((y + 1) % N) * N + x] - height[((y - 1) % N) * N + x]
            nx, ny, nz = -dx * strength, -dy * strength, 1.0
            l = math.sqrt(nx * nx + ny * ny + nz * nz)
            i = (y * N + x) * 4
            out[i:i + 4] = bytes([int((nx / l * 0.5 + 0.5) * 255), int((ny / l * 0.5 + 0.5) * 255),
                                  int((nz / l * 0.5 + 0.5) * 255), 255])
    return out


def clamp8(v):
    return max(0, min(255, int(v * 255 + 0.5)))


def hedge():
    octs = [(p, lattice(p, 10 + p)) for p in (4, 8, 16, 32, 64)]
    r = random.Random(7)
    leaves = [(r.random(), r.random()) for _ in range(260)]
    color, height = bytearray(N * N * 4), [0.0] * (N * N)
    for y in range(N):
        for x in range(N):
            u, v = x / N, y / N
            n = fbm(octs, u, v)
            c = cells(leaves, u, v) * 16.0   # 0 at a leaf's middle, ~1 at its edge
            leaf = max(0.0, 1.0 - c)
            h = 0.55 * n + 0.45 * leaf
            height[y * N + x] = h
            shade = 0.35 + 0.9 * h
            g = 0.52 * shade
            rr = 0.20 * shade + 0.10 * leaf * n
            b = 0.10 * shade
            i = (y * N + x) * 4
            color[i:i + 4] = bytes([clamp8(rr), clamp8(g), clamp8(b), 255])
    return color, height


def gravel():
    octs = [(p, lattice(p, 50 + p)) for p in (4, 8, 16, 32, 64)]
    r = random.Random(3)
    stones = [(r.random(), r.random()) for _ in range(500)]
    color, height = bytearray(N * N * 4), [0.0] * (N * N)
    for y in range(N):
        for x in range(N):
            u, v = x / N, y / N
            n = fbm(octs, u, v)
            d = cells(stones, u, v) * 22.0
            stone = max(0.0, 1.0 - d * d)
            h = 0.6 * stone + 0.4 * n
            height[y * N + x] = h
            base = 0.40 + 0.30 * n
            k = base * (0.65 + 0.5 * stone)
            i = (y * N + x) * 4
            color[i:i + 4] = bytes([clamp8(k * 1.05), clamp8(k * 0.95), clamp8(k * 0.82), 255])
    return color, height


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets", "textures")
    os.makedirs(out, exist_ok=True)
    c, h = hedge()
    png(os.path.join(out, "hedge_color.png"), N, N, c)
    png(os.path.join(out, "hedge_normal.png"), N, N, normal_map(h, 6.0))
    c, h = gravel()
    png(os.path.join(out, "gravel_color.png"), N, N, c)
    png(os.path.join(out, "gravel_normal.png"), N, N, normal_map(h, 5.0))
    print("wrote", out)
