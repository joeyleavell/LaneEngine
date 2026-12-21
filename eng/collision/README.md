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
| every hit of one ray or sweep, nearest first | `all_hits` | |
| overlap of many shapes (first one each) | `nearest_batch` with zero motion | `grid_nearest_batch` with zero motion |
| everything one shape overlaps | `overlap_all` (by t, then primitive) | `grid_overlap_all` (by row) |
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

Run `lane test eng/collision`.
