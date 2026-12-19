# eng.scene

The authoring layer over [`eng.world`](../world/README.md): names, ordered
children, hierarchical visibility, mesh/material/asset records, Play-in-Editor
snapshots and `.lscene` JSON persistence, shared by games and the editor so
shipped builds never depend on editor code.

```lane
var w = scene.create(&arena, { .. });
scene.bind_render(&w, &r, &scratch);   // reserves the render rows (load time)
let (aid, _) = scene.mount_asset(&w, &r, "level.glb", &loaded.asset);
let (root, _) = scene.spawn_asset_instances(&w, &loaded.asset, aid, "Level", scene.IDENTITY_TRANSFORM);
...
scene.set_position(&w, root, f32x3(0.0, 1.0, 0.0));
scene.sync_render(&w, &r);   // world.update, material edits, world.sync
```

## What is the world's, and what is the scene's

`scene.World` holds an `eng.world` World, `w.core`. The scene's `Entity` is
`world.Entity` (a 20-bit slot and a 12-bit generation, `NO_ENTITY` is
`world.NONE`) and its `Transform` is `world.Transform`.

| `eng.world` (`w.core`) | `eng.scene` (side tables by slot, `e.index`) |
|---|---|
| handles, generations, the free list | names (`NAME_CAP` bytes each, editable in place with `name_buf`) |
| the hierarchy: parent, depth, rows in depth order | children in the order they were added, and the roots in theirs (`first_root`, `first_child_of`, `next_sibling_of`, `next_in_tree`): the hierarchy panel and saved files keep that order |
| local, world and previous world transforms; `update` | `visible` as authored and `world_visible` (hiding an entity hides its subtree), pushed into the render rows' visible bit |
| render rows: `attach_mesh`, `set_visible`, `bind`, `sync` | the mesh and material record each entity draws with (`mesh[s]`, `material[s]`, `has_mesh`), and `unbound`: entities whose records have no GPU ids yet |
| `world.Snapshot` | asset, mesh and material records, material uploads and edits (`render.set_material`), `.lscene` I/O, scene snapshots (a world snapshot plus the side tables) |

- **Transforms.** `get_transform`/`set_transform`/`set_position`/`set_rotation`/`set_scale`
  are `world.local_of`/`world.set_local`; `world_transform` is `world.world_of` (as of the last
  `update_transforms`, which is `world.update`). `set_parent` keeps the local transform
  (`world.set_parent` without `keep_world`) and refuses cycles and hierarchies deeper than
  `world.MAX_DEPTH` (16).
- **Render rows.** `set_mesh` attaches a render row (`world.attach_mesh`) as soon as the mesh's
  `gpu_mesh` and the material's `gpu_material` exist; until then the entity is `unbound` and
  `sync_render` tries again each frame (a loaded `.lscene` binds this way once its assets are
  mounted and its materials uploaded). `sync_render` then runs `world.update`, pushes dirty
  materials and runs `world.sync(&w.core, r, 1.0)`: the editor draws the latest transforms, no
  interpolation. `bind_render` (`world.bind`) must run once first; it reserves one row per
  entity the scene can hold.
- **Visibility.** `set_visible` sets the authored flag and recomputes `world_visible` down the
  subtree as far as it changes; `set_parent` does the same for the moved subtree.
- **Quaternions.** `quat_mul`, `quat_rotate`, `quat_conjugate` and `quat_normalize` are
  `eng.world`'s; `quat_from_euler`/`quat_to_euler` (YXZ) are the scene's.
- **Play-in-Editor snapshots.** `alloc_snapshot` allocates once; `capture_snapshot` and
  `restore_snapshot` copy a `world.Snapshot` (every column, the slot and generation tables, the
  free list, level bounds) and the side tables and materials, with no allocation. A restore
  brings back the same handles (the editor's undo history and selection keep theirs), writes
  every restored render row again and clears the rows of entities made during Play.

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

Entities are written depth first (parents before children, children and roots in
their order), and `parent` is the parent's position in the `entities` array (`-1`
for roots), so handles never reach a file and a load rebuilds the same order.
Files saved before the move to `eng.world` list entities in slot order, with
parents sometimes after their children; they load the same (entities are made
first, then parented).

## Files

- `scene.lane`: `World`, `Entity`, side tables, ordered hierarchy, visibility, meshes, materials, assets, snapshots.
- `transform.lane`: quaternion wrappers, YXZ Euler conversion, transform access, world/scene bounds.
- `sync.lane`: `pack_material`, `object_of`, `bind_render`, `mount_asset`, `spawn_asset_instances`, `sync_render`.
- `io.lane`: `.lscene` JSON `write_json` / `read_json` and `save_file` / `load_file`.
- `tests.lane`: `lane test eng/scene` and `lane test --native eng/scene`.
