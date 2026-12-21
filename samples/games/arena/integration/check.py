"""Run game-owned editor integration tests with the installed editor sources."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
lane = os.environ.get("LANE", str(root.parent / "Lane-stages/bin/lane.exe"))
eng = (root / (root / "project.imports").read_text().strip().split("=", 1)[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    (p / "project.lane").write_text("// integration test\n")
    (p / "project.imports").write_text(f"eng={eng}\nsim={root / 'sim'}\nlevel={root / 'level'}\nmodule={root / 'module'}\n")
    shutil.copytree(eng.parent / "editor", p / "editor")
    shutil.copyfile(root / "integration/editor.lane.in", p / "editor/tests_project.lane")
    subprocess.run([lane, "test", p / "editor"], cwd=root, check=True)
