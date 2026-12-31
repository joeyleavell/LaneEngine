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
- `nearest_each(level, queries, shape, tmax, mask, hits)` and `nearest_wide`: the same
  answers one query at a time through an 8-wide tree that build collapses from the binary
  one (wide.lane): one pass tests a node's eight child boxes, children are visited nearest
  first and skipped once past the best hit, and a node's leaf primitives are tested together.
  Faster for scattered queries (about 2.5x on rays and 4-5.5x on sweeps across Sponza), slower for
  short ones (a character's sweeps), which `nearest` keeps on the batch walk.
- `all_hits(level, origin, dir, tmax, shape, mask, out)` and `overlap_all`: every hit of
  one query, nearest first. The walk collects candidate primitives, the gang tests them
  together and compacts the hits (`prefix_add`), then a merge sort orders them.

## The ground (`ground.lane`): a height field

`set_ground(level, ground)` adds a terrain ([eng.terrain](../terrain/README.md)) to a level
without making primitives of it: a view of its 16-bit heights and of the lowest and highest
height of its patches. Every level query answers for it too, with the same triangles and the
same tests as if each had been added, at every lane count. A hit's `prim` then has the bit
`GROUND`: use `is_ground`, `owner_of` and `triangle_of`, not the level's arrays. The ground may
change between queries; there is nothing to build again.

**Large lands.** A terrain that is read as one goes has its own samples only near the camera.
`come_near(level, at, reach)` before a query brings them there (it does nothing on other terrains).

**Trunks** (`trunks.lane`). `Ground.trunks` adds the trees that stand on it ([eng.plants](../plants/README.md)): each
trunk a prism of six sides, worked out from its 16-byte plant when a query passes near, found by
tile, then cluster, then plant. A hit has the bit `TRUNK` beside `GROUND`: `is_trunk` tells, `plant_of` says
which, `ground_corners` and `ground_beyond` answer for it. Crowns and bushes stop nothing.

`box_all` lists the ground's triangles in a box, for `eng.physics`; `box_prims` does not.
`ground_corners` and `ground_beyond` give one triangle's corners and what is across its edges.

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

`move_character_among` is the same among boxes, spheres and capsules that are not in the level:
bodies near the character this step. [eng.physics](../physics/README.md)'s `walk` gathers them,
and rides and pushes them too.

`make_hull` ([hull.lane](hull.lane)) makes the convex hull of points, with its faces, edges, mass
properties and principal axes, for [eng.physics](../physics/README.md#hulls). In a level a hull is
its triangles: `add_hull_faces`.

## From a scene (`authoring/`)

`eng.collision.authoring` turns an eng.scene's colliders into level primitives:
`add_scene(level, world)` adds every visible entity's box, sphere and capsule collider
where its world transform puts it (owner: the entity's slot; layers: the collider's
layer bit, or `TRIGGER` for triggers), takes the world's terrain as the level's ground, and returns how many mesh colliders there are;
`add_mesh(level, world, entity, asset)` adds one entity's mesh, its full-detail LOD, as
triangles from the loaded model. Then `build`. `level_of` does it all, hulls included; `level_with` adds boxes of the game's own, which it switches on and off by `Level.layers` (doors). The editor's `raycast` and `overlap`
tool commands do this per call ([tools/mcp](../../tools/mcp/README.md)). Colliders are
a built-in scene component, not a reflected one; [eng/scene](../scene/README.md#colliders)
says why.

`footing.lane`: `stand` keeps such a level for the feet of characters that no game drives (hosts call
it once a frame), made only when a scene has one, and again when its colliders changed.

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

## Rigid bodies

[eng.physics](../physics/README.md) moves bodies over a level of this module.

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
Static Sponza setup: eng.collision BVH 149.9 ms, Jolt MeshShape 311.7 ms.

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
| sponza_rays_1k | 1000 rays | 0.886 / 1.071 | 0.760 / 0.958 | 1.17x | 0.152 / 1.794 | 0.186 / 0.212 | 0.81x |
| sponza_rays_10k | 10000 rays | 10.873 / 11.123 | 7.135 / 7.287 | 1.52x | 0.790 / 1.299 | 1.453 / 1.501 | 0.54x |
| sponza_rays_100k | 100000 rays | 107.785 / 111.245 | 75.606 / 85.095 | 1.43x | 8.103 / 8.486 | 15.111 / 15.675 | 0.54x |
| moving_rays_1k | move 1000 bodies, 1000 rays | 1.002 / 1.046 | 0.601 / 0.646 | 1.67x | 0.537 / 1.298 | 0.550 / 0.700 | 0.98x |
| moving_rays_10k | move 10000 bodies, 10000 rays | 19.525 / 19.931 | 9.751 / 12.033 | 2.00x | 6.392 / 7.742 | 5.734 / 6.904 | 1.11x |
| moving_rays_100k | move 100000 bodies, 100000 rays | 339.526 / 443.669 | 254.303 / 282.611 | 1.34x | 82.135 / 86.598 | 94.138 / 116.436 | 0.87x |
| broad_phase_1k | move 1000 bodies, update | 0.037 / 0.038 | 0.218 / 0.226 | 0.17x | 0.037 / 0.038 | 0.218 / 0.226 | 0.17x |
| broad_phase_10k | move 10000 bodies, update | 0.330 / 0.342 | 2.989 / 3.269 | 0.11x | 0.330 / 0.342 | 2.989 / 3.269 | 0.11x |
| broad_phase_100k | move 100000 bodies, update | 3.916 / 4.162 | 59.653 / 63.482 | 0.07x | 3.916 / 4.162 | 59.653 / 63.482 | 0.07x |
| sweeps_1k | 500 sphere + 500 capsule sweeps | 20.041 / 20.428 | 14.014 / 14.516 | 1.43x | 2.357 / 2.620 | 1.464 / 1.730 | 1.61x |
| sweeps_10k | 5000 sphere + 5000 capsule sweeps | 181.476 / 199.283 | 136.910 / 139.020 | 1.33x | 13.370 / 15.043 | 9.482 / 10.046 | 1.41x |
| sweeps_100k | 50000 sphere + 50000 capsule sweeps | 1883.578 / 1975.792 | 1406.856 / 1433.187 | 1.34x | 139.113 / 160.249 | 117.603 / 169.119 | 1.18x |
| overlaps_1k | 1000 overlaps among 1000 bodies | 0.707 / 0.728 | 0.372 / 0.411 | 1.90x | 0.156 / 4.318 | 0.168 / 0.198 | 0.93x |
| overlaps_10k | 10000 overlaps among 10000 bodies | 7.926 / 8.017 | 4.720 / 5.230 | 1.68x | 0.628 / 0.836 | 1.330 / 1.361 | 0.47x |
| overlaps_100k | 100000 overlaps among 100000 bodies | 106.436 / 110.458 | 72.157 / 83.302 | 1.48x | 7.808 / 8.495 | 13.841 / 14.461 | 0.56x |
| characters_100 | 100 characters, one step | 0.259 / 0.435 | 0.153 / 0.221 | 1.69x | 0.138 / 0.252 | 0.104 / 0.130 | 1.33x |
| characters_1k | 1000 characters, one step | 2.672 / 4.731 | 1.775 / 3.610 | 1.51x | 0.323 / 0.533 | 0.882 / 0.979 | 0.37x |
| characters_10k | 10000 characters, one step | 30.899 / 52.863 | 18.342 / 29.376 | 1.68x | 3.209 / 5.408 | 9.259 / 9.630 | 0.35x |

Rays against moving bodies, the two phases apart (median ms, one thread / many):

| scenario | eng.collision update | Jolt update | eng.collision rays | Jolt rays |
|---|---:|---:|---:|---:|
| moving_rays_1k | 0.327 / 0.400 | 0.230 / 0.377 | 0.676 / 0.127 | 0.368 / 0.163 |
| moving_rays_10k | 4.376 / 5.058 | 3.013 / 4.300 | 15.104 / 1.234 | 6.351 / 1.394 |
| moving_rays_100k | 58.124 / 63.916 | 66.920 / 81.417 | 280.639 / 18.291 | 183.168 / 12.351 |

### Where Jolt wins, and why

On one thread Jolt is 1.2-2x faster on everything but the broad-phase update, where
eng.collision is 6-15x faster. On 24 threads eng.collision is about 2x faster on rays against
Sponza and on overlaps (10k and up), about 3x on characters (1,000 and up) and level on rays
against moving bodies; Jolt keeps a 1.2-1.6x lead on sweeps.

The first run of this comparison had Jolt 3-8x ahead on everything but the broad phase.
The biggest cause was ours: `nearest_batch` gives each lane its own query and walks the tree
for the gang, which suits coherent batches (Arena's shots) but not these scattered ones,
where a gang visits the union of eight paths. Scattered batches now go one query at a time
through an 8-wide tree (`nearest_each`, wide.lane): one pass tests a node's eight child boxes,
children are visited nearest first, nodes past the best hit are skipped, and a node's leaf
primitives are tested together. That made rays against Sponza about 2.5x faster and sweeps
4-5.5x.
What is left:

- **Exact tests built from pieces.** A sweep is a ray against a union of capsules and
  prisms: exact, but heavy in square roots and divisions (a capsule against a triangle is
  about 14 pieces). Jolt has dedicated pair tests. Sweeps, at 1.3x, are still the closest
  to the line.
- **Characters** were 6-8x behind, and the cause was not the walk but the test: a capsule
  against a box was about 250 sub-tests (measured: 3.2 sweeps a step, 1.9 primitives within
  reach, several microseconds a sweep). Now a capsule along one of a box's axes (an upright
  character against walls and floors) is a sphere against the box stretched by the capsule's
  length, and a rounded box is first tested as the box grown by its radius, which answers
  any hit over a face at once; both checked against the exact pieces on random cases. That
  made a character step 4-6x faster. Gathering the nearby primitives once a step and
  sweeping against that list (Jolt's way) was tried and was slower here: with one query a
  pass the primitive's data is uniform across the gang, which makes the exact tests cheap,
  and the gathered list loses that. For such short queries the wide walk was slower than
  a batch of one too, so `nearest` keeps the batch walk. Jolt's lead left is its CharacterVirtual
  doing fewer sweeps a step.
- **Overlaps** (0.6 candidates and 0.3 hits a query at 10k) were 2.6-2.8x behind. Measured
  per query: the binary-tree walk 708 ns, the exact test 572 ns, the sort 33 ns. The walk now
  goes through the wide tree (309 ns), and a still shape against a box is its distance from
  the box against the radius instead of the rounded box's pieces; 1.5-1.9x behind now. The
  exact test still costs about 490 ns for 0.6 candidates, which is codegen (below).
- **Code generation.** Disassembling the native benchmark (MSVC dumpbin with the PDB) shows
  heavy stack traffic, large spmd functions called rather than inlined with big frames
  (`sweep_prim` 4,206 instructions, `test_candidates` 3,126, 1,891 of them scalar moves), and
  gathers from arrays of vectors (`[]f32x3`) lowered to a scalar loop per lane (gathers of
  `f32` use vpgatherdd). Gathering the components as `f32` instead made no measurable
  difference, so the fixed cost of each call is what weighs; a query that does one test pays
  for thousands of instructions. An LLVM backend for Lane, to build the same code both ways,
  is the way to measure how much of the remaining gap is code generation.
- **Moving bodies:** eng.collision rebuilds a BVH every frame (its grid holds no boxes);
  the rebuild is about as fast as Jolt's update, and its rays then go through the batch walk.

**Where eng.collision is ahead:** the broad-phase update (a counting-sort grid, 6-15x faster
than Jolt keeping its quadtree current with `SetPosition` and `OptimizeBroadPhase`), building
the static Sponza tree (about 2x), and scaling: 10-15x on 24 threads where the work is all
queries, to Jolt's 2-5x in this harness (rays against moving bodies scale less on both: the
update is one thread). `GetNarrowPhaseQueryNoLock` did not change Jolt's scaling, and why it scales less
here is not established (job overhead or memory traffic in its traversal are guesses). The
one-thread columns are the comparison of the code; the 24-thread ones say as much about
scaling.

**Disagreements.** Within tolerance (1e-3 plus 1e-4 of the distance for rays, 2e-3 of the
motion for sweeps) the engines agree on every overlap set and on all but 5 of the other
333,000 answers. The 4 rays left over were checked in double precision: eng.collision's
answer is the exact one (within 1e-6) every time; Jolt's is off by up to 0.013 near a ray's
origin against Sponza, by 0.0055 on a grazing sphere, and misses one grazing sphere hit.
The one sweep left over (a hit only Jolt finds, at fraction 0.014) is not checked exactly.

**What the comparison found in eng.collision**, all fixed and tested: `all_hits`' merge sort
repeated one hit and dropped another when the hits were already in order; the ray-sphere
test lost precision for far origins; a shape resting exactly on a box face was missed. And
one in Lane-stages' native code: an spmd fn returning early with a var still holding its
broadcast start value returns it in lane 0 only, which made natively built batches of sweeps
against triangles report false hits at t = 0. `sweep_triangle` avoids that form, and
`lane test --native eng/collision` runs a batch walk as native code against the interpreter
to catch it.

### Lane's code generation: the native backend against LLVM

Lane can now build executables through LLVM (`lane build --backend llvm`, Lane 0f4b964:
varying values as `<8 x T>`, masks as `<8 x i1>`, compiled by clang -O2 for x86-64-v3), so
the same eng.collision code runs through both backends. Three rounds, each running Lane's own
x86 backend, the LLVM build and Jolt one after another on the machine above; each cell is
the best of the three rounds' medians (ms per frame; first one thread, then 24). Every answer
agrees with Jolt's as before.

| scenario | Lane x86 | Lane LLVM | Jolt | Jolt faster than LLVM | Lane x86 | Lane LLVM | Jolt | Jolt faster than LLVM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sponza_rays_1k | 0.806 | 0.619 | 0.613 | 1.01x | 0.094 | 0.076 | 0.168 | 0.46x |
| sponza_rays_10k | 8.604 | 6.490 | 6.848 | 0.95x | 0.665 | 0.512 | 1.412 | 0.36x |
| sponza_rays_100k | 93.141 | 71.155 | 67.120 | 1.06x | 7.263 | 5.248 | 14.099 | 0.37x |
| moving_rays_1k | 0.742 | 0.563 | 0.552 | 1.02x | 0.180 | 0.135 | 0.513 | 0.26x |
| moving_rays_10k | 11.738 | 9.694 | 8.764 | 1.11x | 1.339 | 1.206 | 5.238 | 0.23x |
| moving_rays_100k | 175.795 | 190.890 | 220.493 | 0.87x | 19.091 | 15.169 | 70.535 | 0.22x |
| broad_phase_1k | 0.034 | 0.020 | 0.202 | 0.10x | 0.034 | 0.020 | 0.202 | 0.10x |
| broad_phase_10k | 0.317 | 0.197 | 2.377 | 0.08x | 0.317 | 0.197 | 2.377 | 0.08x |
| broad_phase_100k | 3.731 | 3.036 | 49.785 | 0.06x | 3.731 | 3.036 | 49.785 | 0.06x |
| sweeps_1k | 17.346 | 13.415 | 12.486 | 1.07x | 2.438 | 1.941 | 1.349 | 1.44x |
| sweeps_10k | 172.528 | 131.591 | 123.206 | 1.07x | 11.943 | 9.914 | 7.925 | 1.25x |
| sweeps_100k | 1736.769 | 1371.354 | 1262.600 | 1.09x | 130.556 | 110.741 | 81.802 | 1.35x |
| overlaps_1k | 0.720 | 0.478 | 0.336 | 1.42x | 0.117 | 0.094 | 0.160 | 0.59x |
| overlaps_10k | 8.336 | 5.436 | 4.089 | 1.33x | 0.708 | 0.424 | 1.276 | 0.33x |
| overlaps_100k | 94.780 | 66.283 | 65.711 | 1.01x | 7.264 | 4.515 | 12.837 | 0.35x |
| characters_100 | 0.251 | 0.176 | 0.159 | 1.11x | 0.109 | 0.068 | 0.090 | 0.75x |
| characters_1k | 2.808 | 2.022 | 1.581 | 1.28x | 0.308 | 0.187 | 0.842 | 0.22x |
| characters_10k | 31.589 | 23.995 | 17.179 | 1.40x | 2.793 | 1.773 | 8.477 | 0.21x |

**Noise.** A Logitech agent kept one core busy and an editor another during these runs.
Jolt's medians moved at most about 10% between rounds; Lane's, both backends, up to 2x
(characters at 10k: 31.6, 58.0 and 33.7 ms). It is not Lane's thread pool (the same with one
thread), and the cause is not established; best-of-three is reported for all three engines.

On one thread LLVM makes the same code 1.2-1.6x faster than Lane's own backend, and with it
eng.collision is level with Jolt (within 10%) on rays against Sponza, rays against 1k moving
bodies, sweeps and overlaps at 100k, and 1.1-1.5x behind on the rest of overlaps, characters
and rays against 10k-100k moving bodies. The broad phase is 10-16x faster than Jolt's. On 24
threads eng.collision is 2-5x faster than Jolt everywhere except sweeps (Jolt 1.25-1.45x)
and characters at 100 (level). Most of the single-thread gap left was Lane's code generation
(the stack traffic and per-call overhead seen in the disassembly), not the algorithms.

**Rays against moving bodies** were rebuilding the whole tree every frame; now the bodies
move (`set_sphere`, `set_box`) and the tree is refit (`refit`): the update went from 4.2 to
0.3 ms at 10k and 55 to 3.4 ms at 100k, 6-15x faster than Jolt's (`SetPosition` and
`OptimizeBroadPhase`). The rays then go through the wide tree (a struct literal the formatter
had split kept an earlier edit from ever selecting it, so the first comparison of the two
walks measured the batch walk twice), and a ray against a sphere or a box takes its own short
test. Measured (wide walk, 10k, per ray): 7.5 wide nodes and 6.5 candidates; the walk alone
6.7 ms on x86 and 4.7 on LLVM, the tests the rest. The moving-body rows above are from three
further rounds after those changes: level with Jolt at 1k and ahead at 100k on both backends,
1.1x (LLVM) and 1.3x (x86) behind at 10k, and 3-5x ahead on 24 threads. What is left at 10k is
about 60 ns a node and 60 ns a candidate, mostly gathers of vectors, which both backends still
do one lane at a time.

**Next:** native code as good as LLVM's (or LLVM as the release backend, and a much faster
development backend: planned in Lane); dedicated sphere and capsule tests against triangles; capsules against boxes they are not aligned with.

Run `lane test eng/collision`.
