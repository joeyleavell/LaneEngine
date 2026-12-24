"""Frost's cost in the frost sample at 2560 x 1440, High: frost on and off (--no-frost), three
runs each in turn, under the bench lock. Prints the medians of the runs' medians."""
import os, re, subprocess, sys, time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
EXE = ROOT / "lane-out" / "sponza" / "sponza.exe"
LOCK = Path(os.environ.get("TEMP", "")) / "claude" / "laneengine-bench.lock"
ARGS = ["--project", "samples/frost/Frost.lproject", "--scene", "scenes/frost.lscene",
        "--eye", "0,1.6,5.2", "--target", "0,1.3,0", "--1440p", "--bench", "--frames", "600"]
ROWS = ["GPU frame", "Frost stack", "OIT Count", "OIT Classify", "OIT Shade", "OIT Resolve",
        "OIT Total"]


def run(extra):
    out = subprocess.run([str(EXE), *ARGS, *extra], cwd=ROOT, capture_output=True, text=True).stdout
    found = {}
    for line in out.splitlines():
        m = re.match(r"\|\s*\**([A-Za-z ]+?)(?: \(\d+ levels\))?\**\s*\|\s*\**([\d.]+)", line)
        if m and m.group(1).strip() in ROWS:
            found[m.group(1).strip()] = float(m.group(2))
    return found


while True:
    try:
        LOCK.mkdir(parents=True)
        break
    except FileExistsError:
        time.sleep(5)
(LOCK / "frost.txt").write_text("frost sample cost " + time.ctime())
try:
    results = {"on": [], "off": []}
    for k in range(3):
        for case in ("on", "off") if k % 2 == 0 else ("off", "on"):
            results[case].append(run([] if case == "on" else ["--no-frost"]))
finally:
    (LOCK / "frost.txt").unlink()
    LOCK.rmdir()
print("| | frost on | frost off |")
print("|---|---:|---:|")
for row in ROWS:
    on = [r[row] for r in results["on"] if row in r]
    off = [r[row] for r in results["off"] if row in r]
    print(f"| {row} | {median(on) if on else '-'} | {median(off) if off else '-'} |")
