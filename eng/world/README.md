# eng.world

Entities as rows of tables, a transform hierarchy, and the renderer's object rows kept in step with it. Plain functions on plain data: no objects, no virtual calls, no per-entity allocation.

```lane
var w = world.make(&arena, { capacity = 65536, render_rows = 65536 });
world.bind(&w, &renderer, &arena);                         // reserves the render rows (load time)
let sun = world.create(&w, world.NONE, world.IDENTITY);    // a root
let earth = world.create(&w, sun, { position = f32x3(10.0, 0.0, 0.0), rotation = world.IDENTITY.rotation, scale = 1.0 });
world.attach_mesh(&w, earth, sphere_mesh, blue);
let ship = world.spawn_asset(&w, &asset, first_mesh, first_material, world.NONE, place);   // an asset's instances under one root

// each fixed step
world.set_local(&w, earth, t);                             // or set_locals(&w, entities, pos_scale, rotation), or teleport
world.update(&w);                                          // dirty subtrees' world transforms

// each frame, between render.begin_frame and render.end_frame
world.sync(&w, &renderer, alpha);                          // moved rows, interpolated, into the frame's row updates
```

`samples/world` is a galaxy of orbiting bodies, 7,969 entities six levels deep, with a stats window (`--systems N` for more, `--bench` for the numbers below).

## API

| Function | |
|---|---|
| `make(arena, Desc{ capacity, render_rows })` | A world: every table allocated at its capacity, once |
| `create(w, parent, local) -> Entity` | A new entity under `parent` (`NONE`: a root). `NONE` when full, the parent is stale, or deeper than `MAX_DEPTH` (16) |
| `destroy(w, e) -> bool` | `e` and everything under it |
| `set_parent(w, e, parent, keep_world) -> bool` | Reparent a subtree; refuses cycles and too-deep results. `keep_world` changes the local transform so the entity stays put; without it the local transform stays and the jump is not interpolated |
| `set_local(w, e, t)`, `teleport(w, e, t)` | The local transform from the next update on; a teleport is not interpolated |
| `set_locals(w, entities, pos_scale, rotation) -> u32` | Many at once, in one SPMD pass (stale handles are skipped) |
| `local_of`, `world_of(w, e)`, `interpolated_of(w, e, alpha)` | The local transform; the world transform as of the last update; the one rendering draws |
| `set_mount(w, e, t)`, `clear_mount`, `mount_of` | A transform between `e` and its parent: world = parent, mount, local. What `e` is attached to on its parent (a bone) moves without its local transform changing |
| `set_placed(w, e, on)`, `is_placed` | The GPU has `e`'s render row's transform (`render.attach`): `sync` writes only its mesh, material and visibility. `world_of` is then not where it is drawn |
| `frame_of(w, e)` | What `e`'s local transform is relative to: its parent's world transform and its mount |
| `parent_of`, `depth_of`, `valid`, `entity_at(w, row)` | |
| `attach_mesh(w, e, mesh, material)`, `detach_mesh`, `set_visible`, `set_casts_shadows` | `e` is drawn: it owns one of the world's render rows |
| `spawn_asset(w, &asset, first_mesh, first_material, parent, place) -> Entity` | An `eng.asset` file's instances as entities with meshes, under one new root (after `render.add_asset`) |
| `update(w) -> u32` | The end of a simulation step: world transforms of dirty subtrees; returns how many moved |
| `use_pool(w, &pool, min_rows)` | Levels of `min_rows` rows or more run as a kernel on the pool's threads (`PARALLEL_ROWS`, 32,768, is a good value) |
| `bind(w, &renderer, scratch)` | Reserves `render_rows` rows of the renderer's object table, cleared (load time) |
| `sync(w, &renderer, alpha) -> bool` | Writes the render rows that changed, at `alpha` between the last two updates |
| `collect(w, alpha, cap) -> u32` | What `sync` writes, without a renderer (`w.out_list`, `out_ps`, `out_rot`): for tests |
| `make_snapshot(arena, w) -> Snapshot`, `capture(&s, w)`, `restore(w, &s)` | A copy of the world's entities, put back exactly (Play-in-Editor): see Snapshots |

`Transform` is position, rotation (a unit quaternion) and a uniform scale: closed under composition, and what a render row (`data.Object`) holds. Host math: `compose`, `relative`, `quat_mul`, `quat_rotate`, `quat_axis_angle`, `nlerp`.

## Design

**Handles.** An `Entity` is a `packed struct : u32`, a 20-bit slot index and a 12-bit generation. Free slots are a stack. A slot's generation goes up each time it is handed out (skipping 0, so the all-zero handle is `NONE`), and every call checks the handle's generation against the slot's, so a stale handle is refused. After 4,095 reuses of one slot a generation comes round again.

**Rows in hierarchy order.** Each live entity is one row of a set of columns (`Rows`, structure of arrays): slot, parent row, flags, local, world and previous-world transforms (`f32x4` position-and-scale and `f32x4` rotation each), render row, mesh and material. The rows are kept sorted by depth: all roots, then all of depth 1, and so on (`level_start[d]`). A parent's row is always before its children's, and a level reads only the level before it.

- **Inserting** at depth d: each deeper level gives its first row to its own end, so the hole moves up to the end of level d. That is one row move per non-empty deeper level.
- **Removing** works the other way: the level's last row fills the hole, then each deeper level's last row fills the hole before its start.
- **Moving a row** copies every column through reflection: `comptime for` over `meta.field_count(Rows)`, with `RowValues` as the one-row mirror. A new column is two lines. The moved entity's children are re-pointed through the slot's child list (a doubly linked list by slot).
- **Reparenting** to another depth moves each row of the subtree out of its old level and into its new one, parents first. `destroy` removes rows deepest first. A structural change costs O(depth) row moves per entity it touches, never O(entities).

**The update.** `update` runs one SPMD pass per level (`update_level`). Each row reads its flags and its parent's (a gather). A row is dirty when its own local transform changed or its parent moved in this pass (`MOVED`/`SNAPPED` on the parent become `DIRTY`/`SNAP` here). Rows that moved in the last update first copy their world transform into `prev` (the start of interpolation). Dirty rows compose `parent world ∘ local`: a gather of the parent's two `f32x4`s and a quaternion product. A gang where no lane has anything to do skips the math with a real branch (`if (any(...))`). Every row is visited every update and the math runs only for dirty subtrees, so the cost is bounded by the entity count, and with nothing moving it is the flag scan alone. With a pool, a level of `min_rows` rows or more is a kernel over `cpu.dispatch`: each gang runs `update_level` on its own `lane_count` rows, with the same result bit for bit (tested).

**Interpolation.** `prev` and `world` are the transforms after the last two updates. Rendering draws `lerp(prev, world, alpha)` for position and scale, and `nlerp` (shorter arc) for rotation. A new entity, a `teleport` and a reparent without `keep_world` set `SNAP`, which makes `prev = world` for that subtree: a jump is drawn as a jump. A row that stops moving has `prev = world` after the next update and stays exact from then on.

**Render rows.** `bind` reserves `render_rows` rows at the end of the renderer's object table, zeroed (invisible). `attach_mesh` hands one out, from a free list or the high-water mark. A row of a destroyed or detached entity is cleared at the next sync and only then handed out again, so no frame writes one row twice (the GPU's `apply_updates` gives no order between duplicates).

**Sync.** The update sets `GPU` on every row with a mesh that moved or stopped moving. `sync` first clears released rows. It then picks rows with `GPU` set, scanning from where the last capped frame stopped and compacting with `prefix_add`, up to the frame's budget (`data.MAX_UPDATES`, 4,096, minus what the frame already used). It interpolates them at `alpha`, packs each rotation to snorm16, and writes them straight into the frame's upload slot with `render.reserve_updates` (one SPMD pass, no call per row). A written row that did not move in the last update is done; a moving one stays set, because the next frame's alpha differs.

- **Over the cap,** the rest wait for the next frame, and the next frame starts after the last row written: round robin, so every row is written within ⌈rows / 4,096⌉ frames (tested). `w.stats.deferred` counts the rows left waiting. `samples/world --systems 40` (9,960 moving rows) runs this way. A row that waits a frame is drawn one frame late, so a world that moves more than 4,096 drawn entities every step should raise `data.MAX_UPDATES` (the upload slot is 48 bytes a row, per frame in flight).

**Snapshots.** `make_snapshot` allocates buffers at the world's capacity once; `capture` and `restore` allocate nothing. A snapshot copies every column of the rows in use (`copy_rows`, the same reflection as `move_row`), the level bounds, the counts, and the slot tables (generation, row, depth, parent and sibling links) of the slots ever handed out: `slot_high` bounds them, since the free stack starts as every slot in order and a slot at or above it has never been popped, so only the part of the free stack above those untouched slots is copied too. After `restore`, every handle live at the capture is live with the same generation, every handle made since is stale, the next `create` returns the handle it returned after the capture, and every transform and flag is as it was (tested: create, destroy, reparent, move, restore, twice). Render rows stay the renderer's: a restored entity keeps its row and is written again at the next sync (`GPU`), and a row that only entities made since used goes on the hide list. Rows already cleared stay on the free list, so a restore clears only what was drawn. The editor's Play mode is `eng.scene`'s snapshot, which is this plus its side tables.

**Isochronous.** Every per-frame and per-step pass is fixed work over the tables: the update visits every row, the sync scans every row and writes at most the cap, and nothing allocates. What varies with the scene is how many gangs run the transform math and how many rows are written, and both are bounded.

## Measured

`samples/world --bench`: worlds of 1/85 roots, each with fans of 4 down to depth 3 (85% of entities at depth 2 or 3, and they have meshes). Medians of 5 runs within each of 3 runs; the machine was also running other work (about 40% CPU load), so these are upper bounds. AVX2, 8 lanes.

| Entities | Threads | `update`, all moving | 1% moving | none moving | `collect`, 4,096 rows |
|---|---|---|---|---|---|
| 4,080 | one | 44 µs | 8.6 µs | 5.4 µs | 55 µs |
| 65,535 | one | 763 µs | 146 µs | 85 µs | 133 µs |
| | pool | 517 µs | 160 µs | 144 µs | 159 µs |
| 1,048,560 | one | 14.9 ms | 3.9 ms | 1.43 ms | 1.29 ms |
| | pool | 8.3 ms | 1.12 ms | 0.91 ms | 1.44 ms |

The pool runs levels of 32,768 rows or more (at 4,080 entities it is not used). At 65,535 entities, with nothing moving, the pool costs more than it saves, because waking the threads costs more than the scan.

- **In cache, it is the compiler's code that costs.** 4,080 rows of all-moving transforms is about 11 ns a row. In Lane's x86 backend a gather of an `f32x4` costs ≈3.5 ns a lane and a contiguous `f32x4` load and store ≈1.7 ns (a plain `f32` copy is ≈0.4 ns), and each row does two gathers and six such accesses.
- **At a million rows it is memory.** Each moving row touches about 170 bytes, which is ≈12 GB/s on one thread, the same rate a plain `f32x4` copy gets here. The pool roughly halves it.
- **Nothing moving** costs the flag scan: ≈1.5 ns a row on one thread.

In `samples/world` (7,969 entities, 3,984 with meshes, everything moving, 120 Hz steps at 145 fps), medians of 5 runs:

| | Median | Best |
|---|---|---|
| A step: the bodies' motion (SPMD orbits, then `set_locals` for 7,968 entities) | 207 µs | 137 µs |
| A step: `world.update` (7,969 entities, all moving) | 166 µs | 118 µs |
| A frame: `world.sync` (3,984 rows interpolated, packed and written to the upload slot) | 119 µs | 98 µs |

With `--systems 40` (19,921 entities, 9,960 rows with meshes, over the cap), `world.update` takes 471 µs and `world.sync` writes 4,096 rows a frame in 272 µs (medians of 3).

- **`sync` writes rows in place.** Calling `render.set_object` once per row cost ≈25 ns a row; `render.reserve_updates` and one SPMD pass cost about half that, including the interpolation.

## Tests

`lane test eng/world` (the interpreter at lane counts 4, 8, 16 and 64, and `--native` against AVX2):

- handles: reuse bumps the generation, stale handles are refused, generations wrap past 0;
- hierarchy: every table invariant (levels, parent before child, child lists, row maps) after 400 random creates, 300 random reparents (with and without `keep_world`, cycles refused) and destroys; the depth cap;
- transforms: against a scalar reference that walks up to the root, after creation, a subtree change (only that subtree moves), reparenting with `keep_world`, and random changes;
- interpolation: halfway between two updates, ends that meet after a quiet step, teleports, and what `collect` packs;
- mounts: against the reference, one moving only its subtree, through reparents, snapshots and reused slots;
- render rows: the 4,096 cap, the rest in the next frame, round robin, one more write when a row stops, then none;
- destroy and render-row reuse; `spawn_asset`; `set_locals` against `set_local`; the pool's kernel against one thread, bit for bit.
- snapshots: capture, then creates, destroys, a reparent, moves and render rows taken, then restore: the same handles, rows, parents and transforms bit for bit, rows to clear only where no restored entity draws, the same next handle; twice from one snapshot.

## What this needs from Lane

Found while writing this:

1. **Varying `sin` and `cos` cost ≈22 ns a lane**: they are scalar calls per lane. `samples/world` turns its orbits with a per-body rotation (cos and sin of a step) instead.
2. **Gathers and small-vector memory access are slow in the x86 backend** (see Measured): an `f32x4` gather is about 9× a scalar `f32` load.
3. **A varying index passed to an `spmd fn` loses its contiguous pattern**, so a helper taking `r: varying u32` cannot load `a[r]` as a vector (L0301). The per-row code therefore lives in `update_level`'s `foreach`, and the kernel calls `update_level` for its gang's rows (`broadcast_first(global_id.x)`).
4. **An `spmd fn` cannot return a tuple** (L0107); `put_locals` returns a `u32x2`.
5. **`==` on packed structs** is L0206: handles compare through `bitcast(u32, e)` (`world.same`).
6. Spec'd, but a trap to remember: `select` evaluates both sides, so `select(p == NO_ROW, NO_ROW, row_of[p])` indexes out of bounds. Use an `if`.
