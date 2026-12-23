# Navigation benchmark

What [eng.nav](../../../eng/nav/README.md) costs on Sponza: the whole mesh on one thread and on all,
a changed tile, an obstacle that moves, 1,000 paths, rays and nearest points. Then a step of a
[crowd](../../../eng/nav/README.md#crowds) of 1,000: in a town of rooms and doors made here (160 x 120 m), each its own
way and all to one place, with and without shared fields; and in Sponza, whose 141 m2 of floor they fill. It
also checks that the mesh, the paths and the crowds are the same bits at one thread and at all.

```powershell
python tools/bench/nav/triangles.py samples/sponza/assets/models/Sponza.glb tools/bench/nav/lane-out/sponza.tris
lane build --release tools/bench/nav
tools/bench/nav/lane-out/nav_bench/nav_bench.exe tools/bench/nav/lane-out/sponza.tris [--threads N] [--tile CELLS]
```

`triangles.py` writes the model's triangles in world space (plain float32, 9 a triangle; 9.4 MB,
not committed).

## Beside Recast/Detour

Recast/Detour 1.6.0 (clang -O3, AVX2, RecastDemo's pipeline) with the same triangles, agent, 0.1 m cells, tiles
of 32 and ends of paths, on a Ryzen 9 5900X. Two rounds in turn, while other programs ran: read them as
about. Its code is not in this repository.

| | eng.nav | Recast/Detour |
|---|---|---|
| Sponza's mesh, 1 thread | 115-170 ms | 143-158 ms |
| the same, 24 threads | 15-23 ms | 17-20 ms (its tiles on threads of the benchmark's) |
| an obstacle moved | 0.3-0.5 ms (made faster later, timed without Detour beside it) | **0.07-0.11 ms** (its tile cache) |
| 1,000 paths, 1 thread | **2.8-3.2 ms** | 3.9-4.2 ms |
| 1,000 places looked up | **0.3-0.5 ms** | 0.7-1.0 ms |
| 1,000 rays along the ground | 0.5-0.7 ms | **0.25 ms** |
| 1,000 who walk in the town, 1 thread | **1.2-1.7 ms** | 2.3-6.3 ms, by its settings |
| the same, 24 threads | **0.3-0.6 ms** | its crowd has no threads |

Our paths are 1.1% longer on average. Through a door of 1.2 m, 100 people one way: 95 of ours are over in
40 s, overlapping by 0.19 m at most; Detour at its best avoidance, seeing 1 m, has 96 over in 25 s, by 0.38 m.
