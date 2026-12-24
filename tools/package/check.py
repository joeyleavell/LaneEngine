"""Package sample games and run each package from a folder away from the engine and Lane.

  python tools/package/check.py

Arena: its own executable. Spin with no "standalone": the engine player and game.dll.
Spin with an imported .glb in its scene, a material file and a scene texture: the asset is cooked, the source is not shipped.
A project made by the editor's File > New Project (editor.exe --new-project): its own executable.
Each package runs headless (the same digest as the engine player in the project) and in a
window under Vulkan validation. Needs lane-out/player/player.exe built (lane build --target player)."""
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zlib

engine = Path(__file__).resolve().parents[2]
player = engine / "lane-out/player/player.exe"
lane = (player.parent / ".compiler-path").read_text()
games = engine / "samples/games"
env = dict(os.environ, VK_LAYER_PATH=os.path.join(os.environ.get("VULKAN_SDK", ""), "Bin"),
           VK_KHRONOS_VALIDATION_VALIDATE_SYNC="true")


def run(args, cwd=None):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, cwd=cwd, env=env, timeout=600)
    return r.returncode, r.stdout + r.stderr


def copy_game(name, tmp, edit=None, label=""):
    dest = tmp / f"{label or name} project"
    shutil.copytree(games / name, dest, ignore=shutil.ignore_patterns("lane-out", ".cache"))
    (dest / "project.imports").write_text(f"eng={engine / 'eng'}\n")
    if edit:
        edit(dest)
    return dest


def check(label, proj, tmp, expect_exe, expect_files=()):
    lproject = next(proj.glob("*.lproject"))
    out = tmp / f"{label} package"
    code, text = run([player, lproject, "--package", out])
    assert code == 0, f"{label}: packaging failed\n{text}"
    # Away from the project and the engine: a fresh folder with only the package.
    shipped = tmp / "shipped" / label
    shutil.copytree(out, shipped)
    exe = shipped / expect_exe
    assert exe.exists(), f"{label}: no {expect_exe} in {sorted(p.name for p in shipped.iterdir())}"
    for f in expect_files:
        assert (shipped / f).exists(), f"{label}: missing {f}"
    assert not list(shipped.rglob("*.glb")), f"{label}: a .glb source was shipped"
    assert not list(shipped.rglob("*.lane")), f"{label}: source code was shipped"
    _, dev = run([player, lproject, "--ticks", 1200, "--patrol"])
    code, got = run([exe, "--ticks", 1200, "--patrol"], cwd=tmp)
    assert code == 0 and got.strip().splitlines()[-1] == dev.strip().splitlines()[-1], f"{label}: headless differs\n{dev}\n{got}"
    code, win = run([exe, "--validation", "--frames", 90], cwd=tmp)
    bad = [l for l in win.splitlines() if re.search(r"VUID|Validation Error|SYNC-|device lost|[Cc]annot|not supported", l)]
    assert code == 0 and not bad, f"{label}: window run failed ({code})\n{win}"
    size = sum(p.stat().st_size for p in shipped.rglob("*") if p.is_file()) // 1000
    print(f"{label}: {expect_exe}, {size} KB, headless {got.strip().splitlines()[-1]}, window ok")


def no_standalone(dest):
    f = next(dest.glob("*.lproject"))
    f.write_text(re.sub(r'"standalone": "[^"]*", ', "", f.read_text()))


def png(w, h, rgb):
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + bytes(rgb) * w) * h)) + chunk(b"IEND", b""))


PNG = png(8, 8, (128, 128, 255))


def with_model(dest):
    no_standalone(dest)
    (dest / "assets").mkdir()
    shutil.copyfile(engine / "samples/project/assets/models/textures.glb", dest / "assets/textures.glb")
    scene = dest / "scenes/spin.lscene"
    s = json.loads(scene.read_text())
    s["assets"].append({"kind": "file", "path": "assets/textures.glb", "bounds": [0, 0, 0, 1]})
    s["meshes"].append({"asset": len(s["assets"]) - 1, "asset_mesh": 0, "bounds": [0, 0, 0, 1]})
    s["entities"].append({"name": "Model", "parent": -1, "position": [0, 2.5, 0], "scale": 1,
                          "mesh": len(s["meshes"]) - 1, "material": 0})
    # a material file with a texture, and a texture a scene material reads itself
    for name in ("paint_color.png", "paint_n.png", "map.png", "glaze.png"):
        (dest / "assets" / name).write_bytes(PNG)
    (dest / "assets/paint.lmat").write_text(json.dumps({
        "version": 1, "base_color": {"factor": [1, 0.5, 0.2, 1], "texture": "assets/paint_color.png"},
        "normal": {"texture": "assets/paint_n.png", "scale": 1}}))
    # one of a surface material (this project has no library: it draws as Standard), its own texture shipped
    (dest / "assets/glaze.lmat").write_text(json.dumps({
        "version": 1, "surface": {"material": "glaze", "textures": {"albedo": "assets/glaze.png"}}}))
    for kind, path in (("material", "assets/paint.lmat"), ("material", "assets/glaze.lmat"), ("texture", "assets/map.png")):
        s["assets"].append({"kind": kind, "path": path, "bounds": [0, 0, 0, 1]})
    scene.write_text(json.dumps(s, indent=1))


with tempfile.TemporaryDirectory(prefix="Package check ") as t:
    tmp = Path(t)
    try:
        check("Arena", copy_game("arena", tmp), tmp, "arena.exe", ["Arena.lproject", "scenes/arena.lscene"])
        check("Spin", copy_game("spin", tmp, no_standalone), tmp, "Spin.exe", ["game/game.dll", ".compiler"])
        made = tmp / "New Game project"
        code, text = run([engine / "lane-out/editor/editor.exe", engine / "samples/project/Sample.lproject",
                          "--new-project", made / "New Game.lproject", "--play", "--frames", 90])
        assert code == 0 and "Loaded new_game" in text, f"New Project failed\n{text}"
        check("New Game", made, tmp, "new_game.exe", ["scenes/main.lscene"])
        check("Spin model", copy_game("spin", tmp, with_model, "spin model"), tmp, "Spin.exe",
              ["cooked/assets/textures.glb.lasset", "assets/paint.lmat", "cooked/assets/paint_color.png.lasset",
               "cooked/assets/paint_n.png.lasset", "assets/glaze.lmat", "cooked/assets/glaze.png.lasset",
               "cooked/assets/map.png.lasset"])
    finally:
        for p in tmp.glob("* project"):
            subprocess.run([lane, "request", p, "stop"], capture_output=True, timeout=30)
print("package: ok")
