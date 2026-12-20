"""Build and replace the Spin and Arena steps in an isolated project. No renderer or editor."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
LANE = os.environ.get("LANE", str(ROOT.parent / "Lane-stages/bin/lane.exe"))


def check(p):
    for module in ("eng", "games/spin", "games/arena", "tools/reload"):
        for src in (ROOT / module).rglob("*.lane"):
            dst = p / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    (p / "project.lane").write_text("""import std.build;
pub const project = build.Project{
    name = "spin-reload",
    outputs = [build.exe("host", "tools/reload"), build.dll("arena_step", "games/arena/native"), build.dll("spin_step", "games/spin/native")],
    cpu_targets = [build.avx2],
    gpu_lane_count = 32,
};
""")

    def build(success=True):
        r = subprocess.run([LANE, "request", "--json", p, "build"], capture_output=True, text=True, timeout=90)
        result = json.loads(r.stdout)
        assert (result["state"] == "ok") == success, result
        return Path(result["working_dir"])

    src = p / "games/spin/spin.lane"
    original = src.read_text()
    first = build()
    faster = original.replace("1.0 + s.boost", "2.0 + s.boost")
    assert faster != original
    src.write_text(faster)
    sim = p / "games/arena/sim/game.lane"
    sim.write_text(sim.read_text().replace("g.cooldown = g.weapon.interval;", "g.cooldown = g.weapon.interval + 7;"))
    second = build()
    src.write_text("pub fn broken(")
    assert build(False) == second
    # Same size but incompatible field order.
    edited = original.replace("boost: f32,\n    ticks: u32,", "ticks: u32,\n    boost: f32,")
    assert edited != original
    src.write_text(edited)
    incompatible = build()
    foreign = p / "foreign"
    foreign.mkdir()
    (foreign / ".compiler").write_bytes(bytes(32))
    subprocess.run([first / "host/host.exe", first, second, incompatible, foreign],
                   cwd=ROOT, check=True, timeout=30)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Spin reload ") as d:
        try:
            check(Path(d))
        finally:
            subprocess.run([LANE, "request", d, "stop"], timeout=15)
            time.sleep(0.5)
