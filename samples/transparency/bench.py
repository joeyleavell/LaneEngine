"""Generate matched panes and run a fixed camera, rotating case order between runs."""
import argparse
import re
from pathlib import Path
from statistics import median
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "lane-out/sponza/sponza.exe"
GENERATOR = ROOT / "samples/reflections/build_gallery.py"


def run(case, frames):
    args = [SAMPLE, "--glass", "--bench", "--1440p", "--frames", str(frames), "--view", "0"]
    if case != "showroom":
        args += ["--project", f"samples/transparency/.cache/panes{case}/Transparency.lproject"]
    log = subprocess.check_output(args, cwd=ROOT, text=True)
    values = {}
    for line in log.splitlines():
        match = re.match(r"\| (GPU frame|OIT \w+) \| ([\d.]+) \| ([\d.]+) \|", line.replace("*", ""))
        if match:
            values[match[1]] = float(match[2])
            values[match[1] + " p95"] = float(match[3])
    if ("OIT Total" in values) != (case != 0) or "GPU frame" not in values:
        raise RuntimeError(log)
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--frames", type=int, default=600)
    opts = parser.parse_args()
    if min(opts.frames, opts.runs) < 1:
        parser.error("Choose positive runs and frames")
    results = {case: [] for case in [0, 1, 2, 3, 4, "showroom"]}
    for case in range(5):
        subprocess.run([sys.executable, GENERATOR, "--glass", str(case)], cwd=ROOT, check=True)
    cases = list(results)
    for _ in range(opts.runs):
        for case in cases:
            row = run(case, opts.frames)
            results[case].append(row)
            print(case, row, flush=True)
        cases = cases[2:] + cases[:2]
    keys = ["OIT Count", "OIT Classify", "OIT Shade", "OIT Resolve", "OIT Total", "OIT Total p95", "GPU frame"]
    print("Median across runs (ms)")
    print("Layers | " + " | ".join(keys))
    for case, rows in results.items():
        print(case, "|", " | ".join(f"{median(row[k] for row in rows):.3f}" if k in rows[0] else "-" for k in keys))


if __name__ == "__main__":
    main()
