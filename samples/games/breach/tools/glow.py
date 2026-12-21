"""How much the mist and the muzzle flash show, by numbers, in frames the player captured
at real time (breach.exe --frames N --captures K DIR [--hold primary] [--scene S]).

    python tools/glow.py DIR [DIR ...]

For each folder: per frame, the mean brightness (0-255, Rec. 709 luma) of the air in front
of the gun (a box around the screen's middle, above the rifle), and of the whole view; then
their medians and the brightest frame. Comparing a firing run with an idle one at the same
place says how much a shot lights the air; a run with the mist against one without, how
much the mist shows. The noise's contrast is the spread (standard deviation) of
brightness inside the box on an idle frame.
"""
import os, statistics, sys
from PIL import Image


def luma(px):
    r, g, b = px[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def measure(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    box = (int(w * 0.30), int(h * 0.30), int(w * 0.62), int(h * 0.58))   # the air ahead
    a = im.crop(box).resize((64, 48))
    vals = [luma(p) for p in a.getdata()]
    whole = [luma(p) for p in im.resize((96, 54)).getdata()]
    return statistics.mean(vals), statistics.pstdev(vals), statistics.mean(whole)


def run(d):
    frames = sorted((f for f in os.listdir(d) if f.endswith(".png")), key=lambda f: int(f[6:-4]))
    rows = [measure(os.path.join(d, f)) for f in frames]
    ahead = [r[0] for r in rows]
    return {
        "frames": len(rows),
        "ahead_median": round(statistics.median(ahead), 1),
        "ahead_max": round(max(ahead), 1),
        "ahead_min": round(min(ahead), 1),
        "noise_spread": round(statistics.median(r[1] for r in rows), 2),
        "view_median": round(statistics.median(r[2] for r in rows), 1),
    }


if __name__ == "__main__":
    for d in sys.argv[1:]:
        print(os.path.basename(d.rstrip("/\\")), run(d))
