# Navigation benchmark

What [eng.nav](../../../eng/nav/README.md) costs on Sponza: the whole mesh on one thread and on all,
a changed tile, an obstacle that moves, 1,000 paths, rays and nearest points. It also checks that
the mesh and the paths are the same bits at one thread and at all.

```powershell
python tools/bench/nav/triangles.py samples/sponza/assets/models/Sponza.glb tools/bench/nav/lane-out/sponza.tris
lane build --release tools/bench/nav
tools/bench/nav/lane-out/nav_bench/nav_bench.exe tools/bench/nav/lane-out/sponza.tris [--threads N] [--tile CELLS]
```

`triangles.py` writes the model's triangles in world space (plain float32, 9 a triangle; 9.4 MB,
not committed).
