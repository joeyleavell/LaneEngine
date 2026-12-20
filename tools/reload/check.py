"""Run a project's native reload scenario in a disposable project with spaces in its path."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

engine = Path(__file__).resolve().parents[2]
lane = os.environ.get("LANE", str(engine.parent / "Lane-stages/bin/lane.exe"))
root = Path(sys.argv[1]).resolve()


def check(p):
    spec = json.loads((root / "tests/reload.json").read_text())
    for src in root.rglob("*.lane"):
        if "lane-out" in src.parts or ".cache" in src.parts:
            continue
        dest = p / src.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    (p / "project.imports").write_text(f"eng={engine / 'eng'}\n")
    (p / "project.lane").write_text("""import std.build;
pub const project = build.Project{
    name = "reload-check",
    outputs = [build.exe("host", "tests/reload"), build.dll("game", "native")],
    cpu_targets = [build.avx2],
    gpu_lane_count = 32,
};
""")

    def build(success=True):
        result = subprocess.run([lane, "request", "--json", p, "build"], capture_output=True, text=True, timeout=90)
        reply = json.loads(result.stdout)
        assert (reply["state"] == "ok") == success, reply
        return Path(reply["working_dir"])

    src = p / spec["source"]
    original = src.read_text()
    first = build()
    changed = original.replace(*spec["change"])
    assert changed != original
    src.write_text(changed)
    second = build()
    src.write_text("pub fn broken(")
    assert build(False) == second
    args = [first, second]
    if "incompatible" in spec:
        edited = original.replace(*spec["incompatible"])
        assert edited != original
        src.write_text(edited)
        args.append(build())
        foreign = p / "foreign"
        foreign.mkdir()
        (foreign / ".compiler").write_bytes(bytes(32))
        args.append(foreign)
    subprocess.run([first / "host/host.exe", *args], cwd=root, check=True, timeout=30)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="Game reload ") as tmp:
        try:
            check(Path(tmp))
        finally:
            subprocess.run([lane, "request", tmp, "stop"], timeout=15)
            time.sleep(0.5)
