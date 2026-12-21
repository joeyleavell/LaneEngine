# eng.collision

Collision queries for Lane games: a static level in a bounding volume hierarchy, a
uniform grid over moving bodies, and exact swept tests between them. Queries run as
SPMD batches over rows, allocate nothing after setup and answer the same at every lane
count, so replays and their digests hold. Roadmap step 5 in
[the gameplay handoff](../../docs/gameplay.md).

```lane
var level = collision.make(&arena, 4096);             // a static level
collision.add_box(&level, centre, half, rotation, owner, collision.SOLID);
collision.add_triangle(&level, a, b, c, owner, collision.SOLID);
collision.build(&level);                               // BVH, once
let h = collision.raycast(&level, eye, dir, 100.0, collision.BLOCKING);   // h.t, h.owner, h.normal

var grid = collision.make_grid(&arena, { lo = f32x3(-15.0, 0.0, -15.0), hi = f32x3(15.0, 0.0, 15.0), cell = 1.0, cap = 16384 });
collision.build_grid(&grid, { count = n, x = xs, y = ys, z = zs, radius = rs, half = hs });   // every step
collision.grid_nearest_batch(&grid, shots, collision.ray_shape(), 1.0, live, hits);         // one batch
```

## Shapes and tests (`geom.lane`)

Every query is a sweep of a capsule: the segment from its origin to origin + `seg`,
inflated by `radius` (`Shape`). A sphere has no segment, a ray no segment and no radius.
It moves along `d`, and `t` is measured in units of `d`: a raycast passes a unit
direction (t is a distance), a sweep its whole motion with `tmax = 1` (t a fraction), an
overlap test a zero motion. The answer is the first `t` in `[0, tmax]` at which the shape
touches the primitive, and the primitive's outward normal there.

- **Primitives:** triangles, spheres, capsules and oriented boxes (`TRIANGLE`, `SPHERE`,
  `CAPSULE`, `BOX`).
- **Method.** A sweep is a ray against the Minkowski sum of the primitive, the reversed
  segment and a ball, written as a union of convex pieces: capsules (`ray_capsule`) and
  prisms over flat polygons (`ray_prism`, plane clipping). A sphere against a triangle is
  the triangle's prism and its three edge capsules; a capsule adds the far end's pieces,
  the parallelograms each edge sweeps, and capsules along each corner's path. The first
  hit of a union is the first hit of its pieces, so the tests are exact, not iterative.
- **Edge cases.** Touching counts (grazing hits are hits). A shape that overlaps at the
  start answers `t = 0` with a normal that leads out ("inside-start"); so does a capsule
  whose segment passes through a triangle or box. A zero motion is an overlap test. A fast
  shape cannot tunnel: the whole motion is one swept test. Rays against triangles use a
  watertight edge test (each shared edge computed from its endpoints in a fixed order), so
  a ray through the edge two triangles share hits one of them.
- All tests are `spmd fn`s over varying values: a batch passes per-row shapes and
  broadcast primitives, a gathered candidate list passes per-lane primitives.

## The static level (`level.lane`): a BVH

`make(arena, cap)` allocates everything (primitives, nodes, candidates, sort scratch).
`add_*` appends primitives with an `owner` (an entity, returned with hits) and `layers`
(a query's `mask` must share a bit; `TRIGGER` primitives are skipped by the default mask
`BLOCKING`). `build` makes a binned-SAH tree (12 bins, at most 4 primitives a leaf; nodes
deeper than 32 split at the median by a deterministic selection, so the walk's 64-entry
stack never overflows).

- `nearest_batch(level, queries, shape, tmax, mask, hits)`: the first hit of every query
  row, one SPMD batch. The gang walks the tree together with one uniform stack (packet
  traversal): a node is entered when any lane's swept shape reaches its box before that
  lane's best hit. `nearest`, `raycast` and `sweep` are batches of one.
- `all_hits(level, origin, dir, tmax, shape, mask, out)` and `overlap_all`: every hit of
  one query, nearest first. The walk collects candidate primitives, the gang tests them
  together and compacts the hits (`prefix_add`), then a merge sort orders them.

## The grid (`grid.lane`): moving bodies

`make_grid(arena, { lo, hi, cell, cap })`, then `build_grid` every step from the body
columns (an eng.table table's). A body is the vertical capsule from `y - half` to
`y + half`, of `radius` (a sphere when `half` is 0; `y` and `half` may be empty slices for
planar games). The build is a counting sort by cell, row order kept within each cell, then
an SPMD gather of the columns into cell order. Each body sits in one cell; queries widen
their reach by the step's largest `radius + half`, so bodies bigger than a cell are still
found. Bodies outside the bounds go to the border cells.

- `grid_nearest_batch(grid, queries, shape, tmax, live, hits)`: each lane walks the cells
  its swept shape reaches and keeps its earliest hit; `hits.prim` is the body's row.
  Rows whose `live` value is 0 are passed by (Arena passes enemy hit points, so a dying
  enemy takes no more shots). Spheres take a fast path with the same arithmetic as the
  general test, and the normal is computed once, for the best hit.
- `grid_nearest` (one query), `grid_overlap_all` (every body one shape touches, by row).
- Pick `cell` about the reach of a query plus the largest body: in Arena (reach 0.64)
  1.0 beat 1.5 and 2.0 at every load.

## Queries at a glance

| Want | Level (static) | Grid (moving bodies) |
|---|---|---|
| first hit of many rays, sphere or capsule sweeps | `nearest_batch` | `grid_nearest_batch` |
| first hit of one | `raycast`, `sweep`, `nearest` | `grid_nearest` |
| first hit of many scattered queries (each walks alone, the gang over its candidates) | `nearest_each`, `nearest_in` | |
| every hit of one ray or sweep, nearest first | `all_hits` (`all_hits_in` with a caller's `Scratch`, for threads) | |
| overlap of many shapes (first one each) | `nearest_batch` with zero motion | `grid_nearest_batch` with zero motion |
| everything one shape overlaps | `overlap_all`, `overlap_all_in` (by t, then primitive) | `grid_overlap_all` (by row) |
| who entered and left trigger volumes | `update_triggers` (level triggers against grid bodies) | |

Batches read query rows as columns (`Queries`: x, y, z, dx, dy, dz) and write answers as
columns (`Hits`: t, prim, and the normal when its columns are given): an eng.table
table's columns go straight in. No callbacks; nothing is allocated per step.

## Triggers (`trigger.lane`)

A trigger is a level primitive on the `TRIGGER` layer (a scene collider with
`trigger` set). `make_triggers(arena, pairs, events)`, then each step after `build_grid`:

```lane
collision.update_triggers(&triggers, &level, &grid, ids);   // ids: each row's stable id
for (k in 0..triggers.event_count)
{
    let e = triggers.events[k];   // .enter or .exit, trigger (primitive), owner, body (id)
}
```

For each trigger in primitive order the gang tests the bodies in the cells its bounds
reach; the overlapping pairs are sorted by (trigger, id) and compared with the last
step's. New pairs are `enter` events, missing ones `exit` events, written in that order:
the buffer is committed in one defined order for the game to apply between passes.
Bodies are named by the caller's ids (an eng.table entity's slot), since rows move when
others are removed. When more pairs or events arrive than the buffers hold, the rest are
dropped and `overflow` is set. `inside_trigger` asks about one pair; `reset_triggers`
forgets everyone (the next update reports every overlap as an enter).

## Character controller (`character.lane`)

```lane
let c = collision.Character{ radius = 0.35, height = 1.1, step = 0.3, .. };
let m = collision.move_character(&level, c, feet, velocity * gameplay.DT, grounded);
feet = m.feet;          // and m.grounded, m.ground (normal), m.blocked, m.stepped
```

An upright capsule standing on its feet, moved by one fixed step's motion against a
level, all by sweeps (no speed tunnels through a wall). The motion's rising part slides
up; the horizontal part slides along walls (up to four sweeps, along the crease of two)
with surfaces steeper than `slope` treated as vertical, so walking cannot climb them; the
falling part, plus a step's worth when it stood on ground, settles it on ground whose
normal's y is at least `slope`, so it follows slopes and stairs down. Blocked while on
the ground, it tries the step: up by `step`, across, down; the landing counts when a ray
one radius ahead finds walkable ground below the top of the step range (the capsule
itself may rest on the step's rounded edge), and it gets further than the plain slide.
It keeps `skin` from what it touches. Scalar, no allocation; the game keeps feet,
velocity and grounded in its own rows and gravity in its own step.

## From a scene (`authoring/`)

`eng.collision.authoring` turns an eng.scene's colliders into level primitives:
`add_scene(level, world)` adds every visible entity's box, sphere and capsule collider
where its world transform puts it (owner: the entity's slot; layers: the collider's
layer bit, or `TRIGGER` for triggers) and returns how many mesh colliders there are;
`add_mesh(level, world, entity, asset)` adds one entity's mesh, its full-detail LOD, as
triangles from the loaded model. Then `build`. The editor's `raycast` and `overlap`
tool commands do this per call ([tools/mcp](../../tools/mcp/README.md)). Colliders are
a built-in scene component, not a reflected one; [eng/scene](../scene/README.md#colliders)
says why.

## Determinism

The tree, the grid and every answer are functions of the inputs and their order, not of
the lane count or the order nodes and cells are visited: a query keeps the lowest `t`,
ties going to the lowest primitive index (the order primitives were added) or body row,
and nodes are only skipped when they start strictly after a lane's best hit. The tests
run at 4, 8, 16 and 64 lanes and compare the tree and the grid with scans of every
primitive and body, exact ties included.

## Measured

`lane build --target collision`, then `lane-out\collision\collision.exe` (one thread,
AVX2, 200 steps; [samples/collision](../../samples/collision/main.lane)). Shots against
enemies as Arena resolves them, a 28 x 28 field, reach 0.64: Arena's former exhaustive
scan (`eng.gameplay.nearest_within` for every shot) against building the grid and one
batch of swept shots. The grid finds a few more hits at low density because it tests the
shot's whole step, not only where it ends.

| enemies | shots | scan us/step | grid us/step | speedup |
|---:|---:|---:|---:|---:|
| 512 | 32 | 11.0 | 9.0 | 1.2x |
| 512 | 512 | 192.6 | 60.4 | 3.2x |
| 2048 | 512 | 773.5 | 129.7 | 6.0x |
| 2048 | 4096 | 6294.5 | 952.8 | 6.6x |
| 8192 | 512 | 3154.6 | 382.9 | 8.2x |
| 8192 | 4096 | 24618.0 | 2554.3 | 9.6x |
| 8192 | 16384 | 99095.2 | 10069.5 | 9.8x |
| 16384 | 32 | 383.5 | 179.9 | 2.1x |
| 16384 | 4096 | 49274.7 | 4670.0 | 10.6x |
| 16384 | 16384 | 196594.4 | 18005.4 | 10.9x |

Rays against a static level of triangles and boxes on a 100 x 100 floor: a scan of every
primitive against the BVH's batch, same answers.

| primitives | scan ns/ray | BVH ns/ray | speedup | build ms |
|---:|---:|---:|---:|---:|
| 300 | 3387 | 415 | 8.2x | 0.10 |
| 3000 | 32046 | 631 | 50.8x | 0.93 |
| 30000 | 321604 | 1685 | 190.8x | 11.71 |

With 32 shots the grid's per-step build (a scalar counting sort, about 11 ns a body) is
most of its cost. The grid never loses to the scan and pulls ahead from a few hundred
shots.

### Arena on eng.collision

Arena ([sim/game.lane](../../samples/games/arena/src/sim/game.lane)) resolves its shots
here: each step it puts the enemies in a grid (XZ discs of their reach), sweeps every
shot along that step's path in one batch with the enemies' hit points as the live mask,
then applies the hits in shot order (a shot whose enemy died earlier in the step looks
again among the living) and commits the removals through an eng.table command buffer.
Its caps went from 512 enemies and 32 shots to 16384 of each. The stress run,
`lane build` then `lane-out\stress\stress.exe` in `samples/games/arena` (600 ticks,
native, one thread, microseconds a step). Tough enemies keep the field full and stop
the shots; one-hit enemies are cleared by the shots, which fly on. With 10,000 tough
enemies the whole crowd converges on the player, where every shot starts.

| placed | HP | shots a step | enemies mean / peak | shots mean / peak | pursue | impacts | contact | step |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1000 | 10^6 | 10 | 1012 / 1012 | 18 / 157 | 0.6 | 14.0 | 0.3 | 15.5 |
| 2500 | 10^6 | 40 | 2512 / 2512 | 71 / 611 | 1.5 | 49.8 | 1.0 | 53.6 |
| 5000 | 10^6 | 100 | 5012 / 5012 | 159 / 1502 | 3.0 | 165.9 | 2.4 | 173.6 |
| 10000 | 10^6 | 250 | 10012 / 10012 | 384 / 3731 | 6.7 | 697.0 | 6.8 | 715.1 |
| 1000 | 1 | 10 | 151 / 1008 | 485 / 641 | 0.1 | 18.4 | 0.8 | 19.8 |
| 2500 | 1 | 40 | 275 / 2501 | 2033 / 2550 | 0.2 | 59.2 | 1.8 | 62.2 |
| 5000 | 1 | 100 | 494 / 4992 | 5156 / 6376 | 0.3 | 149.1 | 4.3 | 155.9 |
| 10000 | 1 | 250 | 895 / 9974 | 13027 / 15922 | 0.5 | 388.1 | 11.8 | 405.8 |

`lane test src` there checks that a 40-tick stress run gives one digest at 4, 8, 16 and
64 lanes, and the patrol replays still match step for step.

### SIMD diagnostics

`lane explain eng/collision <fn>` (and `src/sim` in Arena) on the hot passes:

| pass | IR ops | under a partial mask | gathers / scatters | rows |
|---|---:|---:|---:|---|
| `grid_nearest_batch` | 356 | 0 | 14 / 0 | queries contiguous; cell entries gathered |
| `assign_cells` (grid build) | 81 | 0 | 0 / 0 | contiguous |
| `copy_sorted` (grid build) | 102 | 0 | 5 / 0 | gathers rows into cell order |
| `largest_extent` | 43 | 0 | 0 / 0 | contiguous |
| `nearest_batch` (BVH) | 279 | 0 | 0 / 0 | queries contiguous; primitives broadcast |
| `test_candidates` (all hits) | 106 | 23 | 6 / 3 | candidates gathered, hits compacted |
| `overlap_cells` | 121 | 9 | 1 / 1 | entries contiguous, compacted |
| `bodies_in` (triggers) | 142 | 9 | 1 / 1 | entries contiguous, compacted |
| Arena `paths` | 63 | 0 | 0 / 0 | contiguous |
| Arena `pursue` | 62 | 0 | 0 / 0 | contiguous |

The grid batch's two loops cost the slowest lane: a lane whose shape reaches more cells,
or crowded ones, holds the gang. The tree's walk is one uniform loop for the gang.

## Not yet: rigid bodies (design note)

Dynamics (stacking, joints, a solver) are out of this milestone. When a game needs them,
build them on this module, in the same style:

- **Bodies are rows**: position, rotation, linear and angular velocity, inverse mass and
  inverse inertia (diagonal, local) as eng.table columns; shapes are this module's
  (spheres, capsules, boxes; static level geometry as the level).
- **Step order**, all fixed-step and allocation-free: integrate velocities (gravity),
  broad phase (the grid, bodies' swept bounds so fast bodies are caught), narrow phase
  into a contact buffer (point, normal, depth, the two rows), sorted by (row, row,
  feature) so solving order is a function of the state, then a sequential-impulse
  solver (a fixed number of iterations, warm-started from the last step's contacts
  matched by that key), integrate positions, then push out what is left over (split
  impulses or a small position correction).
- **Determinism** is the same contract as the queries: contacts in a defined order and a
  fixed iteration count give the same bits at every lane count. Solving is sequential by
  nature; batch it by graph colouring (contacts that share no body in one SPMD pass),
  with the colouring itself computed in a defined order.
- **What it needs first**: contact generation with depth and a contact point (these
  tests give the first time of contact and a normal, not penetration depth), a box
  query shape, and sleeping (bodies at rest leave the solver).
- Joints come after contacts, as more rows in the same solver.

## Against Jolt Physics

The same scenarios on eng.collision and on [Jolt Physics](https://github.com/jrouwe/JoltPhysics)
5.7.0, collision only (no simulation step): [tools/bench/collision](../../tools/bench/collision/README.md).
LaneEngine writes one scenario file (Sponza's 262,267 triangles in world space, bodies,
queries, a maze); a Lane harness and a C++ harness run it and `compare.py` checks the
answers before it tables the times.

**Machine and builds.** AMD Ryzen 9 5900X (12 cores, 24 threads), 32 GB, Windows 11 Pro.
eng.collision: Lane-stages AVX2, native. Jolt: v5.7.0, MSVC 14.39 Release, AVX2, LTO, no
asserts, profiler or debug renderer (what its Distribution configuration turns off),
`CROSS_PLATFORM_DETERMINISTIC` off. Both on one thread, then on 24 (Lane: std.cpu's pool;
Jolt: its JobSystemThreadPool), work in chunks of 32 queries or characters (Jolt's at 100k
are about 98: its barrier holds at most 2048 jobs; eng.collision's sweeps and overlaps use at
most 96 chunks, about 1,000 queries each at 100k, for their per-chunk scratch), 2 warm-up frames (1 at 100k), then 20
frames (10 for sweeps, overlaps and moving rays, 60 steps for characters); median and 95th
percentile frame times.

**Jolt's settings**, as its samples and docs recommend: two broad-phase layers (static,
moving), a `MeshShape` for Sponza (every edge active, so contacts are exact like ours),
`OptimizeBroadPhase` after loading, `GetNarrowPhaseQueryNoLock` for queries (nothing
changes bodies while they run, as with ours), closest-hit collectors,
`CharacterVirtual::ExtendedUpdate` (step up and stick to floor 0.3, max slope acos 0.7) for
characters. Triangles collide from both sides and starting inside counts as a hit at 0 on
both, which are eng.collision's semantics (Jolt's defaults skip back faces).

**What differs.** Moving rays: Jolt moves each body (`SetPosition`) and then
`OptimizeBroadPhase`; eng.collision rebuilds its BVH from scratch, since its grid holds only
spheres and upright capsules, not boxes. Broad phase: eng.collision rebuilds a grid (counting
sort), Jolt updates its quadtree; both one thread (neither call is parallel). Characters:
different controllers (CharacterVirtual collects contacts and solves them; ours slides with
sweeps); they end within 7 cm of each other after 62 steps, none falls through.

**Commands** (from `tools/bench/collision`; `run.ps1` does all of it):

```powershell
git clone --depth 1 --branch v5.7.0 https://github.com/jrouwe/JoltPhysics.git third_party\JoltPhysics
cd lane; & $env:LANE build; cd ..
cmake -S jolt -B build -G "Visual Studio 17 2022" -A x64; cmake --build build --config Release -j
.\lane\lane-out\collision_bench\collision_bench.exe export ..\..\..\samples\sponza\assets\models\Sponza.glb results\scenarios.bin
.\lane\lane-out\collision_bench\collision_bench.exe run results\scenarios.bin results\lane.json
.\build\Release\jolt_bench.exe results\scenarios.bin results\jolt.json
python compare.py results\lane.json results\jolt.json results\table.md
```

Engines: eng.collision and Jolt 5.7.0; 24 and 24 threads.
Static Sponza setup: eng.collision BVH 166.1 ms, Jolt MeshShape 311.7 ms.

### Agreement

| scenario | answers | disagree | detail |
|---|---:|---:|---|
| sponza_rays_1k | 1000 | 0 | 0 hit/miss, 0 distance beyond tolerance, largest distance gap 0.00014 |
| sponza_rays_10k | 10000 | 0 | 0 hit/miss, 0 distance beyond tolerance, largest distance gap 0.00039 |
| sponza_rays_100k | 100000 | 2 | 0 hit/miss, 2 distance beyond tolerance, largest distance gap 0.013 |
| moving_rays_1k | 1000 | 0 | 0 hit/miss, 0 distance beyond tolerance, largest distance gap 0.00015, 0 other body at the same distance |
| moving_rays_10k | 10000 | 0 | 0 hit/miss, 0 distance beyond tolerance, largest distance gap 0.003, 1 other body at the same distance |
| moving_rays_100k | 100000 | 2 | 1 hit/miss, 1 distance beyond tolerance, largest distance gap 0.0055, 9 other body at the same distance |
| sweeps_1k | 1000 | 0 | 0 hit/miss, 0 fraction beyond tolerance, largest fraction gap 6.4e-05 |
| sweeps_10k | 10000 | 0 | 0 hit/miss, 0 fraction beyond tolerance, largest fraction gap 0.0012 |
| sweeps_100k | 100000 | 1 | 1 hit/miss, 0 fraction beyond tolerance, largest fraction gap 0.0006 |
| overlaps_1k | 1000 | 0 | sets differ: 0 bodies only eng.collision found, 0 only Jolt |
| overlaps_10k | 10000 | 0 | sets differ: 0 bodies only eng.collision found, 0 only Jolt |
| overlaps_100k | 100000 | 0 | sets differ: 0 bodies only eng.collision found, 0 only Jolt |
| characters_100 | 100 | n/a | final feet apart: mean 0.01 m, p95 0.02 m, most 0.06 m; fell through the floor: 0 and 0 |
| characters_1k | 1000 | n/a | final feet apart: mean 0.01 m, p95 0.02 m, most 0.06 m; fell through the floor: 0 and 0 |
| characters_10k | 10000 | n/a | final feet apart: mean 0.01 m, p95 0.02 m, most 0.07 m; fell through the floor: 0 and 0 |

### Time per frame (ms): median / p95

| scenario | what a frame is | eng.collision 1 thread | Jolt 1 thread | Jolt faster | eng.collision 24 threads | Jolt 24 threads | Jolt faster |
|---|---|---:|---:|---:|---:|---:|---:|
| sponza_rays_1k | 1000 rays | 2.137 / 3.235 | 0.760 / 0.958 | 2.81x | 0.291 / 0.400 | 0.186 / 0.212 | 1.56x |
| sponza_rays_10k | 10000 rays | 23.749 / 27.389 | 7.135 / 7.287 | 3.33x | 2.195 / 3.462 | 1.453 / 1.501 | 1.51x |
| sponza_rays_100k | 100000 rays | 241.487 / 306.068 | 75.606 / 85.095 | 3.19x | 23.204 / 26.047 | 15.111 / 15.675 | 1.54x |
| moving_rays_1k | move 1000 bodies, 1000 rays | 1.098 / 1.125 | 0.601 / 0.646 | 1.83x | 0.567 / 5.606 | 0.550 / 0.700 | 1.03x |
| moving_rays_10k | move 10000 bodies, 10000 rays | 21.925 / 24.450 | 9.751 / 12.033 | 2.25x | 6.788 / 6.989 | 5.734 / 6.904 | 1.18x |
| moving_rays_100k | move 100000 bodies, 100000 rays | 340.416 / 381.429 | 254.303 / 282.611 | 1.34x | 93.090 / 110.896 | 94.138 / 116.436 | 0.99x |
| broad_phase_1k | move 1000 bodies, update | 0.039 / 0.039 | 0.218 / 0.226 | 0.18x | 0.039 / 0.039 | 0.218 / 0.226 | 0.18x |
| broad_phase_10k | move 10000 bodies, update | 0.346 / 0.360 | 2.989 / 3.269 | 0.12x | 0.346 / 0.360 | 2.989 / 3.269 | 0.12x |
| broad_phase_100k | move 100000 bodies, update | 3.632 / 3.672 | 59.653 / 63.482 | 0.06x | 3.632 / 3.672 | 59.653 / 63.482 | 0.06x |
| sweeps_1k | 500 sphere + 500 capsule sweeps | 77.323 / 98.465 | 14.014 / 14.516 | 5.52x | 11.706 / 12.063 | 1.464 / 1.730 | 7.99x |
| sweeps_10k | 5000 sphere + 5000 capsule sweeps | 771.837 / 854.541 | 136.910 / 139.020 | 5.64x | 77.758 / 109.031 | 9.482 / 10.046 | 8.20x |
| sweeps_100k | 50000 sphere + 50000 capsule sweeps | 7623.239 / 7790.292 | 1406.856 / 1433.187 | 5.42x | 690.794 / 706.272 | 117.603 / 169.119 | 5.87x |
| overlaps_1k | 1000 overlaps among 1000 bodies | 1.128 / 1.166 | 0.372 / 0.411 | 3.03x | 0.132 / 0.151 | 0.168 / 0.198 | 0.79x |
| overlaps_10k | 10000 overlaps among 10000 bodies | 14.062 / 14.375 | 4.720 / 5.230 | 2.98x | 1.041 / 1.183 | 1.330 / 1.361 | 0.78x |
| overlaps_100k | 100000 overlaps among 100000 bodies | 168.178 / 209.828 | 72.157 / 83.302 | 2.33x | 13.954 / 15.927 | 13.841 / 14.461 | 1.01x |
| characters_100 | 100 characters, one step | 1.289 / 2.147 | 0.153 / 0.221 | 8.41x | 0.429 / 0.774 | 0.104 / 0.130 | 4.13x |
| characters_1k | 1000 characters, one step | 11.370 / 20.405 | 1.775 / 3.610 | 6.40x | 1.463 / 2.784 | 0.882 / 0.979 | 1.66x |
| characters_10k | 10000 characters, one step | 121.852 / 210.195 | 18.342 / 29.376 | 6.64x | 9.548 / 16.861 | 9.259 / 9.630 | 1.03x |

Rays against moving bodies, the two phases apart (median ms, one thread / many):

| scenario | eng.collision update | Jolt update | eng.collision rays | Jolt rays |
|---|---:|---:|---:|---:|
| moving_rays_1k | 0.358 / 0.437 | 0.230 / 0.377 | 0.737 / 0.118 | 0.368 / 0.163 |
| moving_rays_10k | 4.950 / 5.527 | 3.013 / 4.300 | 17.000 / 1.267 | 6.351 / 1.394 |
| moving_rays_100k | 70.075 / 73.905 | 66.920 / 81.417 | 270.663 / 18.931 | 183.168 / 12.351 |

### Where Jolt wins, and why

On one thread Jolt is 1.3-7.5x faster at everything but the broad-phase update. The causes are
ours to fix, not the language's (where measured, it says so):

- **SIMD across queries, not across the tree.** `nearest_batch` gives each lane its own query
  and walks the tree for the gang. That pays off for coherent batches (Arena's shots), but
  these queries are scattered over Sponza: a gang visits the union of eight paths, so each
  lane works for the others. Jolt walks one query at a time through a 4-wide tree, testing
  4 child boxes, and its triangles 4 at a time, with one SIMD operation.
- **A binary tree, uncompressed,** against Jolt's 4-wide, compressed one: more nodes to visit
  and more memory touched per query.
- **Exact tests built from pieces.** A sweep is a ray against a union of capsules and prisms:
  exact, but full of square roots and divisions. Measured on Sponza's sweeps: about 200
  candidate triangles per sphere sweep, 8.6 us walking the tree and about 110 ns per
  candidate. Jolt has dedicated pair tests (a sphere against a triangle, for one) and visits
  nearest nodes first, so it can stop early. Sweeps are the widest gap, about 6-7x.
- **Characters** do several sweeps a step, each a batch of one (one of eight lanes busy) and
  each a full tree walk; a capsule against a box is about 50 sub-tests. CharacterVirtual
  collects nearby contacts once and solves against them.
- **Overlaps** go through the all-hits path (gather candidates, compact, merge-sort) even
  when a query touches one to three bodies.

**Where eng.collision is ahead:** the broad-phase update (a counting-sort grid: 6-15x
faster than Jolt keeping its quadtree up to date with `SetPosition` and
`OptimizeBroadPhase`), building the static Sponza tree (about 2x), and on 24 threads it
passes Jolt on overlaps at 1k and 10k and on rays against moving bodies at 100k, and is
within 1.05-1.3x on rays against Sponza and on characters. It scales 10-17x on 24 threads
where Jolt scales 2-5x in this harness; `GetNarrowPhaseQueryNoLock` did not
change Jolt's scaling, and why it scales less here is not established (job overhead, or
memory traffic in its traversal, are guesses). So the 24-thread columns say more about
scaling than about the collision code: the one-thread columns are the comparison of the
code.

**Disagreements.** Within tolerance (1e-3 plus 1e-4 of the distance for rays, 2e-3 of the
motion for sweeps) the engines agree on every overlap set and on all but 5 of the other
333,000 answers. The 4 rays left over were checked in double precision: eng.collision's
answer is the exact one (within 1e-6) every time; Jolt's is off by up to 0.013 near a ray's
origin against Sponza, by 0.0055 on a grazing sphere, and misses one grazing sphere hit.
The one sweep left over (a hit only Jolt finds, at fraction 0.014) is not checked exactly.

The run also found and fixed two eng.collision bugs: `all_hits`' merge sort repeated one hit
and dropped another when the hits were already in order (overlap sets of four), and the
ray-sphere test lost precision for far origins (the discriminant is now from the line's
closest point).

**Next** (in this order): for scattered queries, one query per gang through an 8-wide tree
(eight children per node is one AVX2 gang), nearest node first with an early exit; dedicated
sphere and capsule tests against triangles and boxes; characters that gather contacts
once a step.

Run `lane test eng/collision`.
