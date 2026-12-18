"""Test vectors for eng.asset.image, with Python's standard library only.

    python tools/assetc/make_test_images.py eng/asset/image/testdata

Writes:
  z_*.z / z_*.raw        zlib streams (stored, fixed, dynamic, RLE, long matches,
                         several blocks) and what they inflate to
  png_*.png / *.rgba     PNGs of every color type, bit depth 1-16, tRNS and Adam7,
                         every scanline filter, and their pixels as RGBA8
  jpg_*.jpg / *.rgba     baseline JPEGs from the small encoder below (4:4:4,
                         4:2:2, 4:2:0, gray, restart intervals, a non-interleaved
                         one), and the source pixels they were encoded from
  tex_*.rgba             images for the BC7 / BC5 tests (raw, with a 8-byte
                         width/height header)
"""

import math
import os
import struct
import sys
import zlib


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def pattern(w, h, seed=1, alpha=False):
    """Gradients, a hard edge and some noise: RGBA8 rows."""
    out = bytearray()
    s = seed * 2654435761 & 0xFFFFFFFF
    for y in range(h):
        for x in range(w):
            s = (s * 1103515245 + 12345) & 0x7FFFFFFF
            n = (s >> 16) & 15
            r = (x * 255 // max(w - 1, 1) + n) & 255
            g = (y * 255 // max(h - 1, 1)) & 255
            b = 220 if (x + y) % 7 < 3 else 30 + n
            a = ((x * 37 + y * 11) & 255) if alpha else 255
            out += bytes((r, g, b, a))
    return out


# ---------------------------------------------------------------------------
# zlib

def zlib_vectors(d):
    text = b"".join(b"the quick brown fox %d jumps over the lazy dog %d\n" % (i, i * i) for i in range(300))
    noise = bytes((i * 2654435761 >> 13) & 255 for i in range(5000))
    runs = b"a" * 3000 + b"b" * 7 + bytes(range(256)) * 3 + b"\x00" * 40000
    far = noise[:2000] + b"x" * 30000 + noise[:2000]   # a match 32000 back
    cases = {
        "stored": zlib.compress(noise, 0),
        "fixed": (lambda c: c.compress(text) + c.flush())(zlib.compressobj(9, zlib.DEFLATED, 15, 9, zlib.Z_FIXED)),
        "dynamic": zlib.compress(text, 9),
        "rle": (lambda c: c.compress(runs) + c.flush())(zlib.compressobj(9, zlib.DEFLATED, 15, 9, zlib.Z_RLE)),
        "far": zlib.compress(far, 9),
        "empty": zlib.compress(b"", 9),
        # several blocks of each kind in one stream
        "mixed": None,
    }
    raws = {"stored": noise, "fixed": text, "dynamic": text, "rle": runs, "far": far, "empty": b""}
    c = zlib.compressobj(6)
    mixed = c.compress(text)
    mixed += c.flush(zlib.Z_FULL_FLUSH)
    mixed += c.compress(noise[:3000])   # incompressible: stored blocks
    mixed += c.flush(zlib.Z_FULL_FLUSH)
    mixed += c.compress(runs[:5000])
    mixed += c.flush()
    cases["mixed"] = mixed
    raws["mixed"] = text + noise[:3000] + runs[:5000]
    for k, v in cases.items():
        assert zlib.decompress(v) == raws[k]
        write(os.path.join(d, "z_%s.z" % k), v)
        write(os.path.join(d, "z_%s.raw" % k), raws[k])


# ---------------------------------------------------------------------------
# PNG

def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def filter_rows(rows, bpp):
    """Every row with filter (row index % 5), so all five are exercised."""
    out = bytearray()
    prior = bytes(len(rows[0])) if rows else b""
    for i, row in enumerate(rows):
        f = i % 5
        out.append(f)
        for x in range(len(row)):
            a = row[x - bpp] if x >= bpp else 0
            b = prior[x]
            c = prior[x - bpp] if x >= bpp else 0
            pred = [0, a, b, (a + b) // 2, paeth(a, b, c)][f]
            out.append((row[x] - pred) & 255)
        prior = row
    return out


PASSES = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]


def pack_row(samples, depth):
    if depth == 8:
        return bytes(samples)
    if depth == 16:
        return b"".join(struct.pack(">H", s) for s in samples)
    out = bytearray()
    acc, n = 0, 0
    for s in samples:
        acc = (acc << depth) | s
        n += depth
        if n == 8:
            out.append(acc)
            acc, n = 0, 0
    if n:
        out.append(acc << (8 - n))
    return bytes(out)


def make_png(path, w, h, color, depth, interlace=False, trns=None, seed=1):
    """Returns the RGBA8 pixels the PNG decodes to."""
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
    maxv = (1 << depth) - 1
    src = pattern(w, h, seed, alpha=color in (4, 6))
    palette = [(i * 7 & 255, 255 - i, i * 13 & 255) for i in range(1 << min(depth, 8))] if color == 3 else None
    samples = []      # per pixel, in the file's depth
    rgba = bytearray()
    for i in range(w * h):
        r, g, b, a = src[i * 4: i * 4 + 4]
        if color == 3:
            idx = (r + g * 3) % len(palette)
            samples.append([idx])
            pr, pg, pb = palette[idx]
            pa = trns[idx] if trns and idx < len(trns) else 255
            rgba += bytes((pr, pg, pb, pa))
            continue
        if depth == 16:
            vals = [r * 257 + (g & 1), g * 257, b * 257, a * 257]
        else:
            vals = [v * maxv // 255 for v in (r, g, b, a)]
        gray = vals[0]
        if color == 0:
            s = [gray]
        elif color == 4:
            s = [gray, vals[3]]
        elif color == 2:
            s = vals[:3]
        else:
            s = vals[:4]
        samples.append(s)
        hb = (lambda v: v >> 8) if depth == 16 else (lambda v: v * 255 // maxv)
        if color in (0, 4):
            gv = hb(gray)
            av = hb(vals[3]) if color == 4 else 255
            if color == 0 and trns is not None and gray == trns[0]:
                av = 0
            rgba += bytes((gv, gv, gv, av))
        else:
            rv, gv, bv = hb(vals[0]), hb(vals[1]), hb(vals[2])
            av = hb(vals[3]) if color == 6 else 255
            if color == 2 and trns is not None and tuple(vals[:3]) == tuple(trns):
                av = 0
            rgba += bytes((rv, gv, bv, av))
    bpp = max(channels * depth // 8, 1)
    raw = bytearray()
    passes = PASSES if interlace else [(0, 0, 1, 1)]
    for (x0, y0, dx, dy) in passes:
        rows = []
        for y in range(y0, h, dy):
            row = []
            for x in range(x0, w, dx):
                row += samples[y * w + x]
            if row:
                rows.append(pack_row(row, depth))
        if rows and rows[0]:
            raw += filter_rows(rows, bpp)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, color, 0, 0, 1 if interlace else 0))
    if palette:
        png += chunk(b"PLTE", b"".join(bytes(p) for p in palette))
    if trns is not None:
        if color == 3:
            png += chunk(b"tRNS", bytes(trns))
        elif color == 0:
            png += chunk(b"tRNS", struct.pack(">H", trns[0]))
        else:
            png += chunk(b"tRNS", struct.pack(">HHH", *trns))
    png += chunk(b"tEXt", b"Comment\x00skipped")
    z = zlib.compress(bytes(raw), 9)
    # split IDAT in two, as large files are
    png += chunk(b"IDAT", z[: len(z) // 2]) + chunk(b"IDAT", z[len(z) // 2:])
    png += chunk(b"IEND", b"")
    write(path, png)
    return bytes(rgba)


def png_vectors(d):
    specs = [
        ("rgba8", 6, 8, False, None),
        ("rgb8", 2, 8, False, None),
        ("gray8", 0, 8, False, None),
        ("graya8", 4, 8, False, None),
        ("pal8", 3, 8, False, [0, 128, 255, 7]),
        ("pal4", 3, 4, False, None),
        ("pal2", 3, 2, False, None),
        ("pal1", 3, 1, False, None),
        ("gray4", 0, 4, False, None),
        ("gray2", 0, 2, False, None),
        ("gray1", 0, 1, False, None),
        ("rgb16", 2, 16, False, None),
        ("rgba16", 6, 16, False, None),
        ("gray16", 0, 16, False, None),
        ("graya16", 4, 16, False, None),
        ("rgb8_key", 2, 8, False, (255, 0, 220)),
        ("gray8_key", 0, 8, False, (0,)),
        ("rgba8_adam7", 6, 8, True, None),
        ("pal4_adam7", 3, 4, True, None),
        ("rgb16_adam7", 2, 16, True, None),
    ]
    for name, color, depth, il, trns in specs:
        for (w, h) in ((13, 7),):
            rgba = make_png(os.path.join(d, "png_%s.png" % name), w, h, color, depth, il, trns, seed=len(name))
            write(os.path.join(d, "png_%s.rgba" % name), rgba)
    # tiny interlaced images: passes without pixels
    rgba = make_png(os.path.join(d, "png_tiny_adam7.png"), 3, 2, 6, 8, True)
    write(os.path.join(d, "png_tiny_adam7.rgba"), rgba)


# ---------------------------------------------------------------------------
# JPEG: a baseline encoder (Annex K's tables), just enough for test files.

ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20,
          13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59,
          52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63]
QY = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56,
      14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
      49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]
QC = [17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99, 24, 26, 56, 99, 99, 99, 99, 99,
      47, 66, 99, 99, 99, 99, 99, 99] + [99] * 32
DC_L_BITS = [0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
DC_L_VALS = list(range(12))
DC_C_BITS = [0, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
DC_C_VALS = list(range(12))
AC_L_BITS = [0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 0x7D]
AC_L_VALS = bytes.fromhex(
    "01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a434445464748494a535455565758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9fa")
AC_C_BITS = [0, 2, 1, 2, 4, 4, 3, 4, 7, 5, 4, 4, 0, 1, 2, 0x77]
AC_C_VALS = bytes.fromhex(
    "0001020311040521310612415107617113223281081442 91a1b1c109233352f0156272d10a162434e125f11718191a2627"
    "28292a35363738393a434445464748494a535455565758595a636465666768696a737475767778797a82838485868788"
    "898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae2"
    "e3e4e5e6e7e8e9eaf2f3f4f5f6f7f8f9fa".replace(" ", ""))


def huff_codes(bits, vals):
    codes = {}
    code, k = 0, 0
    for l in range(1, 17):
        for _ in range(bits[l - 1]):
            codes[vals[k]] = (code, l)
            code += 1
            k += 1
        code <<= 1
    return codes


class BitWriter:
    def __init__(self):
        self.out = bytearray()
        self.acc = 0
        self.n = 0

    def put(self, code, length):
        for i in range(length - 1, -1, -1):
            self.acc = (self.acc << 1) | ((code >> i) & 1)
            self.n += 1
            if self.n == 8:
                self.out.append(self.acc)
                if self.acc == 0xFF:
                    self.out.append(0)
                self.acc, self.n = 0, 0

    def flush(self):
        if self.n:
            self.put((1 << (8 - self.n)) - 1, 8 - self.n)


def scaled(q, quality):
    s = 5000 // quality if quality < 50 else 200 - quality * 2
    return [min(max((v * s + 50) // 100, 1), 255) for v in q]


def fdct(block):
    out = [0.0] * 64
    for v in range(8):
        for u in range(8):
            cu = math.sqrt(0.5) if u == 0 else 1.0
            cv = math.sqrt(0.5) if v == 0 else 1.0
            s = 0.0
            for y in range(8):
                for x in range(8):
                    s += block[y * 8 + x] * math.cos((2 * x + 1) * u * math.pi / 16) * math.cos((2 * y + 1) * v * math.pi / 16)
            out[v * 8 + u] = 0.25 * cu * cv * s
    return out


def category(v):
    v = abs(v)
    n = 0
    while v:
        n += 1
        v >>= 1
    return n


def bits_of(v, n):
    return v if v >= 0 else v + (1 << n) - 1


def make_jpeg(path, w, h, rgba, sampling, quality=92, restart=0, gray=False, separate=False):
    """sampling: (h, v) of the luma component; chroma is 1x1. separate: one scan per component."""
    hs, vs = (1, 1) if gray else sampling
    ncomp = 1 if gray else 3
    planes = []
    ys, cbs, crs = [], [], []
    for i in range(w * h):
        r, g, b = rgba[i * 4: i * 4 + 3]
        ys.append(0.299 * r + 0.587 * g + 0.114 * b)
        cbs.append(-0.168736 * r - 0.331264 * g + 0.5 * b + 128)
        crs.append(0.5 * r - 0.418688 * g - 0.081312 * b + 128)
    mcuw, mcuh = 8 * hs, 8 * vs
    mx, my = (w + mcuw - 1) // mcuw, (h + mcuh - 1) // mcuh
    qy, qc = scaled(QY, quality), scaled(QC, quality)

    def sample(plane, x, y):
        return plane[min(y, h - 1) * w + min(x, w - 1)]

    def chroma(plane, x, y):   # box average of the hs x vs pixels
        s = 0.0
        for dy in range(vs):
            for dx in range(hs):
                s += sample(plane, x * hs + dx, y * vs + dy)
        return s / (hs * vs)

    comps = [(1, hs, vs, 0, 0, 0, lambda x, y: sample(ys, x, y))]
    if not gray:
        comps.append((2, 1, 1, 1, 1, 1, lambda x, y: chroma(cbs, x, y)))
        comps.append((3, 1, 1, 1, 1, 1, lambda x, y: chroma(crs, x, y)))
    dc_codes = [huff_codes(DC_L_BITS, DC_L_VALS), huff_codes(DC_C_BITS, DC_C_VALS)]
    ac_codes = [huff_codes(AC_L_BITS, AC_L_VALS), huff_codes(AC_C_BITS, AC_C_VALS)]
    quants = [qy, qc]

    def block_coefs(comp, bx, by):
        f = comp[6]
        blk = [f(bx * 8 + x, by * 8 + y) - 128 for y in range(8) for x in range(8)]
        d = fdct(blk)
        q = quants[comp[3]]
        return [int(round(d[ZIGZAG[k]] / q[ZIGZAG[k]])) for k in range(64)]

    def encode_block(bw, coefs, pred, comp):
        dcd, acd = dc_codes[comp[4]], ac_codes[comp[5]]
        diff = coefs[0] - pred
        n = category(diff)
        bw.put(*dcd[n])
        bw.put(bits_of(diff, n), n)
        run = 0
        for k in range(1, 64):
            v = coefs[k]
            if v == 0:
                run += 1
                continue
            while run > 15:
                bw.put(*acd[0xF0])
                run -= 16
            n = category(v)
            bw.put(*acd[(run << 4) | n])
            bw.put(bits_of(v, n), n)
            run = 0
        if run:
            bw.put(*acd[0x00])
        return coefs[0]

    out = bytearray(b"\xff\xd8")
    out += b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    for t, q in enumerate(quants[: 1 if gray else 2]):
        out += b"\xff\xdb" + struct.pack(">HB", 67, t) + bytes(q[ZIGZAG[k]] for k in range(64))
    out += b"\xff\xc0" + struct.pack(">HBHHB", 8 + 3 * ncomp, 8, h, w, ncomp)
    for c in comps:
        out += bytes((c[0], (c[1] << 4) | c[2], c[3]))
    tables = [(0, 0, DC_L_BITS, DC_L_VALS), (1, 0, AC_L_BITS, AC_L_VALS)]
    if not gray:
        tables += [(0, 1, DC_C_BITS, DC_C_VALS), (1, 1, AC_C_BITS, AC_C_VALS)]
    for tc, th, bits, vals in tables:
        out += b"\xff\xc4" + struct.pack(">HB", 19 + len(vals), (tc << 4) | th) + bytes(bits) + bytes(vals)
    if restart:
        out += b"\xff\xdd" + struct.pack(">HH", 4, restart)

    def scan(scomps, units):
        """units: list of [(comp, bx, by), ...] per MCU."""
        nonlocal out
        out += b"\xff\xda" + struct.pack(">HB", 6 + 2 * len(scomps), len(scomps))
        for c in scomps:
            out += bytes((c[0], (c[4] << 4) | c[5]))
        out += bytes((0, 63, 0))
        bw = BitWriter()
        preds = {}
        rst = 0
        for i, mcu in enumerate(units):
            if restart and i and i % restart == 0:
                bw.flush()
                out += bw.out
                out += bytes((0xFF, 0xD0 + rst))
                rst = (rst + 1) & 7
                bw = BitWriter()
                preds = {}
            for (c, bx, by) in mcu:
                preds[c[0]] = encode_block(bw, block_coefs(c, bx, by), preds.get(c[0], 0), c)
        bw.flush()
        out += bw.out

    if separate and not gray:
        for c in comps:
            cw = (w * c[1] + hs - 1) // hs
            ch = (h * c[2] + vs - 1) // vs
            units = [[(c, bx, by)] for by in range((ch + 7) // 8) for bx in range((cw + 7) // 8)]
            scan([c], units)
    elif gray:
        units = [[(comps[0], bx, by)] for by in range((h + 7) // 8) for bx in range((w + 7) // 8)]
        scan(comps, units)
    else:
        units = []
        for uy in range(my):
            for ux in range(mx):
                mcu = []
                for c in comps:
                    for v in range(c[2]):
                        for hh in range(c[1]):
                            mcu.append((c, ux * c[1] + hh, uy * c[2] + v))
                units.append(mcu)
        scan(comps, units)
    out += b"\xff\xd9"
    write(path, out)


def jpeg_vectors(d):
    w, h = 37, 21
    rgba = pattern(w, h, 5)
    # smooth content: JPEG's error bounds hold
    smooth = bytearray()
    for y in range(h):
        for x in range(w):
            smooth += bytes((int(128 + 100 * math.sin(x * 0.2)), int(128 + 90 * math.cos(y * 0.25)), (x * 4 + y * 3) & 255, 255))
    for name, samp, extra in [
        ("444", (1, 1), {}),
        ("422", (2, 1), {}),
        ("420", (2, 2), {}),
        ("420_rst", (2, 2), {"restart": 3}),
        ("420_separate", (2, 2), {"separate": True}),
        ("gray", (1, 1), {"gray": True}),
    ]:
        make_jpeg(os.path.join(d, "jpg_%s.jpg" % name), w, h, smooth, samp, **extra)
        write(os.path.join(d, "jpg_%s.rgba" % name), bytes(smooth))
    make_jpeg(os.path.join(d, "jpg_noisy.jpg"), w, h, rgba, (2, 2), quality=95)
    write(os.path.join(d, "jpg_noisy.rgba"), bytes(rgba))


def texture_vectors(d):
    # A photo-like image (smooth with edges), and a normal map.
    w, h = 64, 48
    img = bytearray()
    for y in range(h):
        for x in range(w):
            r = int(127 + 120 * math.sin(x * 0.13) * math.cos(y * 0.07))
            g = int(127 + 110 * math.sin((x + y) * 0.05))
            b = 200 if (x // 16 + y // 16) % 2 else 40
            a = 255 if x < 48 else int(255 * y / (h - 1))
            img += bytes((r & 255, g & 255, b, a))
    write(os.path.join(d, "tex_color.rgba"), struct.pack("<II", w, h) + img)
    nm = bytearray()
    for y in range(h):
        for x in range(w):
            nx = 0.6 * math.sin(x * 0.3) * math.cos(y * 0.2)
            ny = 0.5 * math.cos(x * 0.15 + y * 0.1)
            nz = math.sqrt(max(1.0 - nx * nx - ny * ny, 0.0))
            nm += bytes((int((nx * 0.5 + 0.5) * 255 + 0.5), int((ny * 0.5 + 0.5) * 255 + 0.5), int((nz * 0.5 + 0.5) * 255 + 0.5), 255))
    write(os.path.join(d, "tex_normal.rgba"), struct.pack("<II", w, h) + nm)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "eng/asset/image/testdata"
    os.makedirs(d, exist_ok=True)
    zlib_vectors(d)
    png_vectors(d)
    jpeg_vectors(d)
    texture_vectors(d)
    print("wrote", len(os.listdir(d)), "files to", d)


if __name__ == "__main__":
    main()
