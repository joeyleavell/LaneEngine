# Collision benchmark: eng.collision against Jolt Physics

Not part of the engine's build. One scenario file, two harnesses, one comparison:

- `lane/` (its own Lane project): `collision_bench export Sponza.glb scenarios.bin` writes
  the scenarios (Sponza's 262,267 triangles in world space, bodies, queries, a maze; format
  in [lane/scenarios.lane](lane/scenarios.lane)); `collision_bench run scenarios.bin
  lane.json` runs them on [eng.collision](../../../eng/collision/README.md).
- `jolt/`: `jolt_bench scenarios.bin jolt.json` runs the same file on Jolt Physics, collision
  only (no simulation step). Jolt's source goes in `third_party/` (untracked, never
  committed; [run.ps1](run.ps1) says how).
- `compare.py lane.json jolt.json table.md`: checks that both found the same things, then
  tables the medians and 95th percentiles.

Each scenario runs on one thread, then on every core (Lane: std.cpu's pool; Jolt: its
JobSystemThreadPool), work handed out in chunks of 32 queries or characters, after 2
warm-up frames (1 at 100k). `run.ps1` runs everything. The results and what they mean are in
[eng/collision/README.md](../../../eng/collision/README.md#against-jolt-physics).

## Dynamics

The same for rigid bodies: [eng.physics](../../../eng/physics/README.md) against Jolt's
simulation step. `run_dynamics.ps1` does all of it.

- `collision_bench export-dynamics Sponza.glb dynamics.bin` writes the scenarios
  ([lane/dynamics_scenarios.lane](lane/dynamics_scenarios.lane)): piles of mixed shapes, stacks,
  a brick wall, a pyramid, bodies dropped into Sponza's triangles, 20,000 bodies of which
  most sleep, chains, bridges and ragdolls of joints, a hundred people of 16 bodies with
  a person's limits falling limp (`people_1600`) and holding a pose (`driven_1600`), convex hulls in a pile and in Sponza, and
  bodies rolling over a terrain (Jolt's side: its height field shape).
- `collision_bench dynamics` ([lane/dynamics.lane](lane/dynamics.lane)) and `jolt_dynamics`
  ([jolt/dynamics.cpp](jolt/dynamics.cpp)) step them on one thread, then on `--threads`.
  `--only NAME` runs one.
- `--fine N` on both takes N steps for each frame, to see what a finer step changes. It is not
  for timing.
- `collision_bench check` puts either engine's final poses into one world and measures depth,
  how far bodies went, and which fell through: one checker for both.
- `compare_dynamics.py` writes the tables.
- `collision_bench float` ([lane/floating.lane](lane/floating.lane)) needs no files: what 4,000
  floating bodies cost a step, ours only.
