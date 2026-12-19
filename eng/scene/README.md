# eng.scene

CPU-side scene tables, hierarchy, GPU sync and `.lscene` JSON persistence—shared
by games and the editor so shipped builds never depend on editor code.

```lane
var world = scene.create(&arena, { .. });
let (aid, _) = scene.mount_asset(&world, &r, "level.glb", &loaded.asset);
let (root, _) = scene.spawn_asset_instances(&world, &loaded.asset, aid, "Level", { .. });
...
scene.set_position(&world, root, f32x3(0.0, 1.0, 0.0));
scene.sync_render(&world, &r);   // updates dirty transforms and pushes changed GPU rows
```

## Design

- **Flat generational tables & 1-bit bitsets.** Entities are `Entity{ index, generation }`
  handles into fixed-capacity SoA columns allocated once from an arena (same handle model
  as `eng.audio.Voice`). All per-entity flags (`alive`, `visible`, `world_visible`,
  `has_mesh`, `transform_dirty`, `render_dirty`) are `std.bits.Bitset` columns (1 bit per
  entity, 64 entities per word), so `update_transforms`, `scene_bounds`, and `sync_render`
  iterate only set bits via `bits.iter` / `bits.iter_and3` (`ctz`). Destroying an entity destroys its child
  subtree, bumps its generation so stale handles fail `is_alive`, and queues its GPU row
  for retirement.
- **Zero-leak names.** Entity and material names live in fixed-stride buffers
  (`NAME_CAP = 64`), so `name_buf(&w, e)` hands out a `([]u8, *u32)` directly
  editable in place by `eng.ui.input_text`.
- **Dirty-only propagation & sync.** `update_transforms` does an iterative
  root-to-leaf walk over `first_child`/`next_sibling` (O(1) when clean) and
  marks moved subtrees `render_dirty`. `sync_render` hides retired GPU rows
  (`visible = 0`), recycles them, and pushes dirty entities via `render.set_object`
  / `render.add_object`, gracefully deferring overflow across frames if a batch
  exceeds `data.MAX_UPDATES`.
- **Stable asset/mesh/material tables.** Entities reference scene-local
  `MeshRecord` and `MaterialRecord` indices (each `MeshRecord` keeps its
  object-space bounding sphere on the CPU for picking and framing). GPU ids are
  bound at mount time and never written to `.lscene`.
- **Play-in-Editor snapshots.** `alloc_snapshot`, `capture_snapshot` and
  `restore_snapshot` copy entity, hierarchy, transform and material tables in
  place with zero allocations, retiring any GPU rows created during Play.

## `.lscene` format

Human-readable JSON (`SCENE_VERSION = 1`) parsed with `eng.asset.json` and
written with `std.str.Builder`:

```json
{
  "version": 1,
  "assets": [{ "kind": "file", "path": "samples/model/data/cases.glb", "bounds": [0, 0, 0, 1] }],
  "materials": [{ "name": "Mat", "base_color": [0.8, 0.8, 0.8, 1.0], "roughness": 0.5, "metallic": 0.0 }],
  "meshes": [{ "asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1] }],
  "entities": [
    {
      "name": "Root",
      "parent": -1,
      "visible": true,
      "position": [0, 0, 0],
      "rotation": [0, 0, 0, 1],
      "scale": 1.0,
      "mesh": 0,
      "material": 0
    }
  ]
}
```

Entity `parent` indices are compacted to dense `0..N-1` indices on save (`-1` for
roots), so destroyed slots never leak into saved files and parent links survive
arbitrary slot reuse.

## Files

- `scene.lane`: `World`, `Entity`, tables, hierarchy, materials, assets, snapshots.
- `transform.lane`: quaternions, YXZ Euler conversion, iterative transform propagation, world/scene bounds.
- `sync.lane`: `pack_material`, `object_of`, `mount_asset`, `spawn_asset_instances`, `sync_render`.
- `io.lane`: `.lscene` JSON `write_json` / `read_json` and `save_file` / `load_file`.
- `tests.lane`: `lane test eng/scene` and `lane test --native eng/scene`.
