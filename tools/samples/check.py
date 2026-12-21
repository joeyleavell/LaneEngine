"""Check that every bundled sample game stands on its own: copied outside the engine with its
project.imports pointing at the engine, it imports only std, eng and its own modules, builds,
and passes its tests. Run from anywhere: python tools/samples/check.py [sample ...]"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

engine = Path(__file__).resolve().parents[2]
# LANE, else Lane-stages next to the engine (or next to a folder above it: worktrees)
lane = os.environ.get("LANE") or next((str(d / "Lane-stages/bin/lane.exe") for d in engine.parents
                                       if (d / "Lane-stages/bin/lane.exe").exists()), "lane")
samples = engine / "samples/games"
SKIP = {"lane-out", ".cache"}


def own_modules(root):
    return {d.name for d in root.iterdir() if d.is_dir() and d.name not in SKIP and any(d.rglob("*.lane"))}


def check(src, tmp):
    name = src.name
    dest = tmp / name
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(*SKIP))
    (dest / "project.imports").write_text(f"eng={engine / 'eng'}\n")
    allowed = {"std", "eng"} | own_modules(dest)
    for f in dest.rglob("*.lane"):
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:pub\s+)?import\s+([A-Za-z_]\w*)", line)
            if m and m.group(1) not in allowed:
                raise SystemExit(f"{name}: {f.relative_to(dest)} imports '{m.group(1)}': samples may import only std, eng and their own modules")
    r = subprocess.run([lane, "build", dest], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{name}: build failed outside the engine\n{r.stdout}{r.stderr}")
    if not (dest / "lane-out/game/game.dll").exists():
        raise SystemExit(f"{name}: no game/game.dll (project.lane needs build.dll(\"game\", ...))")
    tested = 0
    for d in sorted(own_modules(dest)):
        if not any('test "' in f.read_text(encoding="utf-8") for f in (dest / d).rglob("*.lane")):
            continue
        t = subprocess.run([lane, "test", dest / d], capture_output=True, text=True, cwd=dest)
        last = (t.stdout.strip().splitlines() or [""])[-1]
        if t.returncode:
            raise SystemExit(f"{name}: lane test {d} failed outside the engine\n{t.stdout}{t.stderr}")
        print(f"{name}: {d}: {last}")
        tested += 1
    print(f"{name}: builds and passes {tested} test folder(s) outside the engine")


names = sys.argv[1:] or sorted(d.name for d in samples.iterdir() if (d / "project.lane").exists())
with tempfile.TemporaryDirectory(prefix="lane-samples-") as t:
    for n in names:
        check(samples / n, Path(t))
print("samples: ok")
