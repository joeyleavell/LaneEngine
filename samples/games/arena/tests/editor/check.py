"""Run game-owned editor integration tests with the installed editor sources."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
lane = os.environ.get("LANE") or next((str(d / "Lane-stages/bin/lane.exe") for d in root.parents if (d / "Lane-stages/bin/lane.exe").exists()), "lane")
eng = (root / (root / "project.imports").read_text().strip().split("=", 1)[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    (p / "project.lane").write_text("// integration test\n")
    (p / "project.imports").write_text(f"eng={eng}\nsim={root / 'src/sim'}\nlevel={root / 'src/level'}\nmodule={root / 'src'}\n")
    shutil.copytree(eng.parent / "editor", p / "editor")
    shutil.copyfile(root / "tests/editor/editor.lane.in", p / "editor/tests_project.lane")
    subprocess.run([lane, "test", p / "editor"], cwd=root, check=True)
