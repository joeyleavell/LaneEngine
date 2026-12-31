"""Makes a dry recording of a voice sound like it comes over a jet's radio.

    python tools/radio.py IN.wav OUT.wav [--far 0..1]      how weak the signal is

The microphone's key clicks, the receiver opens with a breath of noise, the voice goes through a
band of 350 to 2900 Hz, is pressed flat and driven until it is rough, with noise under it that the
voice pushes down; then the key goes up and the squelch closes with a short burst of noise.
"""
import array, math, random, sys, wave


def read(path):
    with wave.open(path, 'rb') as w:
        a = array.array('h'); a.frombytes(w.readframes(w.getnframes())); n = w.getnchannels()
        return w.getframerate(), [x / 32768 for x in a[::n]]


def write(path, rate, x):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(array.array('h', [int(max(-1, min(1, v)) * 32000) for v in x]).tobytes())


def biquad(x, rate, kind, hz, q=0.707, db=0.0):
    w = 2 * math.pi * hz / rate; c, s = math.cos(w), math.sin(w); al = s / (2 * q)
    if kind == 'low': b0, b1, b2 = (1 - c) / 2, 1 - c, (1 - c) / 2; a0, a1, a2 = 1 + al, -2 * c, 1 - al
    elif kind == 'high': b0, b1, b2 = (1 + c) / 2, -1 - c, (1 + c) / 2; a0, a1, a2 = 1 + al, -2 * c, 1 - al
    else: g = 10 ** (db / 40); b0, b1, b2 = 1 + al * g, -2 * c, 1 - al * g; a0, a1, a2 = 1 + al / g, -2 * c, 1 - al / g
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
    x1 = x2 = y1 = y2 = 0.0; out = []
    for v in x: y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2, x1, y2, y1 = x1, v, y1, y; out.append(y)
    return out


def band(x, rate):
    for kind, hz, q in (('high', 350, 0.54), ('high', 350, 1.31), ('low', 2900, 0.54), ('low', 2900, 1.31)): x = biquad(x, rate, kind, hz, q)
    return x


def trimmed(x, rate):
    loud = [i for i in range(0, len(x), 240) if max(map(abs, x[i:i + 240])) > 0.012]
    return x[max(0, loud[0] - rate // 50):loud[-1] + rate // 25] if loud else x


def radio(rate, x, far=0.25, seed=1):
    r = random.Random(seed); x = band(trimmed(x, rate), rate); x = biquad(x, rate, 'peak', 1700, 0.9, 5.0)
    # an automatic level, quick to press and slow to let go, then the drive
    env, out = 0.0, []; up, down = math.exp(-1 / (0.004 * rate)), math.exp(-1 / (0.16 * rate))
    for v in x:
        a = abs(v); k = up if a > env else down; env = a + (env - a) * k
        out.append((math.tanh(v / (env + 0.02) * 1.5), env))
    lead, tail = int(0.10 * rate), int(0.16 * rate); n = lead + len(out) + tail
    hiss = band([r.gauss(0, 1) for _ in range(n)], rate); y = [0.0] * n
    # (a weak signal fades and flutters)
    slow, to = 1.0, 1.0
    for i in range(n):
        if i % (rate // 14) == 0: to = 1 - far * 0.55 * r.random()
        slow += (to - slow) * 40 / rate
        v, e = out[i - lead] if lead <= i < lead + len(out) else (0.0, 0.0)
        noise = (0.035 + 0.10 * far) * (1 - 0.6 * min(e * 6, 1)) * (2 - slow)
        if i >= lead + len(out): noise = 0.34 * math.exp(-((i - lead - len(out)) / (0.07 * rate)) ** 2)
        elif i < lead: noise *= min(i / (0.01 * rate), 1)
        y[i] = 0.44 * v * slow + hiss[i] * noise
    for at, size in ((0, 0.5), (lead + len(out) - int(0.01 * rate), 0.35)):
        for i in range(int(0.012 * rate)): y[at + i] += size * math.sin(i * 2 * math.pi * 1250 / rate) * math.exp(-i / (0.0022 * rate))
    return biquad(y, rate, 'low', 3600)


if __name__ == '__main__':
    a = sys.argv[1:]; far = float(a[a.index('--far') + 1]) if '--far' in a else 0.25
    rate, x = read(a[0]); write(a[1], rate, radio(rate, x, far))
