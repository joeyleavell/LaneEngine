# eng.assetdb: the engine side of an asset browser

An index of the assets under a few folders (the roots), including **profiles** (`.lprofile`, reusable authoring data with model and material dependencies), **models** (`.glb`, `.fbx`, `.lasset`), **textures** (`.png`, `.jpg`, texture `.lasset`s), **materials** (`.lmat`), **audio** (`.wav`), **scenes** (`.lscene`), particle **effects** (`.lfx`), **state machines** (`.lanim`) and **procedural** assets (`.lproc`: a recipe and its parameters, baked by [eng.procgen](../procgen/README.md#texture-recipes)). A watcher thread keeps it current. A converter thread converts sources to `.lasset` caches and reads every kind's metadata and dependencies. A thumbnail thread draws a picture of each asset with a renderer of its own. A loader thread streams textures to the GPU.

The main thread only coordinates. Once a frame, `poll` does the following, without waiting for a file, a conversion or the GPU:
- takes what the threads sent through lock-free rings;
- updates the tables and queues work;
- uploads finished thumbnails into one atlas texture;
- makes textures resident and writes material rows on the main renderer;
- returns what changed.

`samples/assets` is a browser on it, and the prototype of the editor's panel. It has:
- a grid of thumbnails with names and stats;
- search, a filter per kind, and sorting;
- details per kind (a texture drawn from its GPU image, a material's GPU row, a sound's Play button, what an asset uses and what uses it);
- live updates as files change.

![every kind in samples/assets](kinds.jpg)

![samples/assets on rummage-rats' 94 models](browser.jpg)

```lane
let roots: [1][]const u8 = ["assets"];
let (db, ok) = assetdb.open(&arena, roots[..]);       // lists the folders, starts the threads
assetdb.attach(db, &renderer);                          // thumbnails, textures and material rows on this renderer
defer assetdb.close(db);                                // before render.destroy

while (frame)
{
    render.begin_frame(&renderer);
    let changes = assetdb.poll(db);                     // between begin_frame and end_frame (material rows); never waits
    for (i in 0..len(changes))
    {
        if (changes[i].kind == .ready && changes[i].converted) { reload(changes[i].id); }   // a model's hot reload
    }
    var f = assetdb.Filter{ text = search, kind = .texture, sort = .name, .. };
    let ids = assetdb.view(db, &f);                     // cached; rebuilt only when something moved
    for (k in 0..len(ids))
    {
        let (r, _) = assetdb.get(db, ids[k]);           // r.stem, r.kind, r.texture.width, r.material.roughness, ...
        let t = assetdb.thumbnail(db, ids[k]);          // the atlas and a uv rectangle, or a placeholder
        if (ui.image_tile(&gui, "##tile", t.texture, t.uv, 148.0, r.stem, detail, selected)) { ... }
    }
    let (row, _) = assetdb.material_row(db, material_id);       // one shared row: objects use it as refs.material
    let (tex, resident) = assetdb.texture_handle(db, texture_id);   // a bindless index, streamed in
    render.end_frame(&renderer, view);
}
```

| File | What |
|---|---|
| `db.lane` | `Db`, `Desc`, `open`/`open_with`, `close`, `attach`, `poll`; the record tables, lookups, scanning, the index file, dependencies and generated records; queries (`get`, `find`, `view`, `dependencies`, `used_by`, `cache_path`); `thumbnail`, `request_thumbnail`; actions (`convert`, `rescan`, `reveal`, `spawn`) |
| `types.lane` | Kinds and formats (`Kind`, `Format`, `Usage`), states, per-kind metadata (`Info`, `TextureInfo`, `MaterialInfo`, `AudioInfo`, `SceneInfo`), `Change`; the messages between threads (`Event`, `Job`, `JobResult`, `Dep`, `ThumbJob`, `ThumbDone`) |
| `lmat.lane` | `.lmat`: `Lmat`, `read_lmat`, `write_lmat`, `load_lmat`, `save_lmat` |
| `gpu.lane` | Textures streamed onto the main renderer (`texture_handle`), material rows (`material_row`, `edit_material`), the loader thread |
| `effects.lane` | An effect's thumbnail, and `render_effect_sheet`: a picture of it at several times (`preview_effect`), on the caller's thread |
| `sounds.lane` | Previews through `eng.audio`: `play_sound`, `stop_sound`, `sound_playing`, `sound_of` |
| `ring.lane` | `Ring`: a single-producer, single-consumer queue with atomics, slots filled and read in place |
| `watch.lane`, `debounce.lane` | The watcher thread (`ReadDirectoryChangesW` on every root); coalescing a path's events, due after 100 ms of quiet |
| `convert.lane` | The converter thread: per kind, cache checks, conversion, metadata, dependencies, a model's generated materials and textures |
| `thumbs.lane` | The thumbnail thread: its headless renderer (models, materials on a sphere, scenes, with their `.lmat` materials), CPU pictures (textures, waveforms), the `.thumb` format |
| `preview.lane` | Live previews for viewers: the preview thread, its staging slots and image on the main renderer |
| `atlas.lane` | The thumbnail atlas on the main renderer's device, uploads without waiting |
| `win32.lane`, `paths.lane` | The Win32 calls (UTF-16 paths, listing, file times, partial reads, atomic replace, events, Explorer) and path helpers |
| `recipes.lane` | Procedural assets: the rebuild and bake jobs, the recipe library's status and parameters for editors |
| `tests.lane`, `tests_kinds.lane`, `tests_preview.lane`, `tests_procgen.lane` | `lane test --lanes 8 eng/assetdb` from the repository's root (or every lane count) |

`eng.asset` gained `convert_image` (one PNG or JPEG to a texture `.lasset`) and `extract_texture` (one texture of an asset to its own file), in `eng/asset/image_asset.lane`.

## Records

A record is a row of fixed tables (4096 rows; `MAX_ASSETS`), one array per field, indexed by slot. Callers name records by id; `get(db, id)` returns a `Record` copy with these fields:

| Field | For | |
|---|---|---|
| `id`, `path`, `name`, `stem` | every kind | `stem` is the file name without its extension (what a browser shows) |
| `kind`, `format` | | `model` / `texture` / `material` / `audio` / `scene`; `glb`, `lasset`, `png`, `jpg`, `lmat`, `wav`, `lscene` |
| `generated`, `parent` | | written by a model's conversion (its materials and textures), and that model's id |
| `size`, `mtime`, `hash` | | the file; its content hash (a source's, salted with a texture's usage) |
| `state`, `message`, `cache` | | `none`, `queued`, `converting`, `ready`, `failed`; why it failed; a source's cache: `missing`, `stale`, `current` |
| `generation`, `revision` | | `generation` goes up when the file changes; `revision` also goes up when something it uses changes (thumbnails follow it) |
| `latency_ns`, `convert_ns`, `thumb` | | its last change's save-to-ready time, its last conversion, its thumbnail's state |
| `info` | models (and texture `.lasset`s) | the `.lasset` header: meshes, vertices, indices, materials, textures, instances, bounds, converted bytes |
| `texture` | textures | width, height, mips, format (BC7 sRGB / BC5), usage, source bytes, GPU bytes, PSNR of level 0 against the source (from the last conversion, kept in the index) |
| `material` | materials | base color, roughness, metalness, sampler, alpha mode, double-sided; its textures (path hashes); how many named textures are missing |
| `audio` | audio | frames, rate, channels, bits, float, seconds |
| `scene` | scenes | entities, assets, meshes, materials |

`meta_valid` says the kind's metadata has been read. A `.lasset` starts as a model, and becomes a texture when it holds only textures.

**Dependencies** are edges from a record to the path hash of a file it uses. The file may not exist (yet), so a missing texture needs no placeholder record.
- A material uses its textures.
- A scene uses its file assets (builtin shapes are not files).
- A model uses the materials and textures its conversion generated.
- `dependencies(db, id, out)` gives the ids it uses (and how many files it names in all), and `used_by(db, id, out)` gives the ids that use it.

When a record's contents change, what uses it learns:
- A material bumps its revision (a new thumbnail) and rewrites its GPU row.
- A scene bumps its revision and is told (`Change.dependency`). The editor decides what to do.

A file that appears for the first time, such as a texture converted after its material was read, only refreshes; nothing is told.

## The kinds

| Kind | Read by the converter thread | Thumbnail | Hot reload |
|---|---|---|---|
| model (`.glb`, `.fbx`) | its cache checked, converted when stale (`asset.convert`); its materials written out as `.lmat` files and its textures as texture `.lasset` files beside the cache (`<cache stem>-m<k>.lmat`, `-t<k>.lasset`), registered as generated records | rendered: 3/4 view from the bounds, the sun with shadows | converted again (`Change.ready` with `converted`); its generated files written again |
| model (`.lasset`) | its header | rendered | read again |
| texture (`.png`, `.jpg`, texture `.lasset`) | the cache checked, converted when stale (`asset.convert_image`: the full mip chain, BC7 sRGB for color, BC5 for normals and BC7 linear for ORM) | its level nearest 128 texels, decoded on the CPU and fitted into the square (normal maps as their normals' colors, metallic-roughness as glTF shows it) | converted again; resident on the GPU, it streams in again, and every material using it writes its row again |
| material (`.lmat`) | read: its constants, its textures (dependencies), how many are missing | rendered: a sphere with the material, its textures loaded into the thumbnail renderer | read again; its row is written again, so every object using it changes in that frame |
| audio (`.wav`) | its header (`eng.audio`'s parser): length, rate, channels, bits | its waveform (lowest and highest sample per column) | read again; its preview sound loads again at its next play |
| procedural (`.lproc`) | with `Desc.procgen`: baked by the converter's `eng.procgen.bake` baker (see below), unless its output carries the current stamp; its output (`<stem>.lmat`, or `<stem>.glb` for a mesh recipe) is a dependency | its output's: the material on a sphere, or the model | baked again; the watcher then converts the PNGs and the `.lmat`, so every object using the material changes |
| effect (`.lfx`) | read: its layers, how long it runs, its textures (dependencies); a refused one's reason names the member | rendered: the effect part of the way through, on a renderer | read again, and told when a texture it uses changes; the host (`game.effects_changed`) takes it up |
| state machine (`.lanim`) | read: its layers, states and values; a refused one's reason has the line, the column and the place | drawn: its states and transitions, on the CPU | read again; the host (`scene.load_machine`) takes it up |
| hairstyle (`.hair.glb`) | read: its guides and its scalp's triangles; the reason has what is missing | drawn: its guides, on the CPU | read again; `eng.hair.stage` takes it up |
| scene (`.lscene`) | read: entity, asset, mesh and material counts; its file assets (dependencies) | rendered through `eng.scene`: loaded, its assets' caches and the builtin shapes mounted, materials uploaded, rows bound and synced, framed from `scene_bounds` | read again, and told (`Change.modified`, and `Change.dependency` when a model it uses changes); the editor decides |

**Texture usage.** A texture's usage is color, normal or data (glTF's metallic-roughness: roughness in G, metalness in B). It comes from its name, unless a sidecar file overrides it:
- A stem ending in `_n`, `_nrm`, `_norm` or `_normal` is a normal map.
- A stem ending in `_mr`, `_rm`, `_orm`, `_arm`, `_metalrough`, `_roughness`, `_ao`, `_occlusion` or `_coat` uses linear data.
- Anything else is color.
- A sidecar `<texture>.ltex` holding `{ "usage": "color" | "normal" | "data" }` overrides the name, and the watcher watches it.

The usage salts the cache's source hash, so changing it converts the texture again, with the same bytes.

### `.lmat`

JSON, like `.lscene`, so materials diff in git. Every member may be left out:

```json
{
  "version": 1,
  "base_color": { "factor": [1, 1, 1, 1], "texture": "textures/wood.png" },
  "normal": { "texture": "textures/wood_n.png", "scale": 1 },
  "metal_rough": { "roughness": 1, "metalness": 0, "texture": "textures/wood_mr.png" },
  "sampler": { "filter": "linear", "wrap_u": "repeat", "wrap_v": "repeat" },
  "emissive": { "factor": [0, 0, 0], "intensity": 1, "texture": "" },
  "occlusion": { "strength": 1, "texture": "" },
  "unlit": false,
  "alpha": { "mode": "opaque", "cutoff": 0.5 },
  "double_sided": false,
  "uv": { "scale": [1, 1], "offset": [0, 0], "rotation": 0 }
}
```

Base and emission colors are linear factors multiplied by sRGB textures. Emissive intensity can exceed one. Normal scale changes tangent-space X and Y. Occlusion uses R, roughness G and metalness B. For packed ORM, give `occlusion` and `metal_rough` the same texture path. Set `alpha.mode` to `cutout` for a mask. Double sided works independently. Use `blend` for alpha coverage. Standard Surface also accepts a top-level `transmission` number from 0 to 1. This controls the transmitted fraction of dielectric light independently of coverage. Transmitting ones take a `glass` object, in meters: `thickness`, how much of it light is bent through by `specular`'s `ior` (0, the default: a thin pane), and `depth`, after how much of it light has the base color (0: at once). For sheer cloth, a blended material without transmission takes `light_through` from 0 to 1: how much of the light behind it shines through. For cloth, felt and velvet, an opaque or cut out one without `scatter` takes a `fuzz` object: `weight` (0 to 1), `color` (linear, default white) and `roughness` (0.1 to 1, default 0.5). A `specular` object says how it reflects where it is no metal: `weight` (0 to 1), `color` and `ior` (1 to 3, default 1.5). A `coat` object lays a clear coat over an opaque or cut out one without `scatter`: `weight`, `color`, `roughness` (default 0), `ior` (default 1.6) and `darkening` (default 1). For skin, an opaque or cut out one takes `scatter`, how many millimeters light spreads under it (0 to 12; a face is 1 to 4), and a `skin` object with `oil`, `edge`, `back` and `soft`, 0 to 1 each: how it takes the sun and lamps. A `creases` object gives skin a `texture` with two normal maps, X and Y of one in R and G and of the other in B and A, and a `strength` (0 to 2, default 1). They show only where what moves the skin says so (`anim.Held.crease`): the idle face raises brows into the first and frowns into the second. Name the file `..._creases.png`, so that it is read as data. A `detail` object lays a second `color` and `normal` map over the first ones, tiled finer, for what a surface is made of up close: `tiling` (0.125 to 500 times the base color map's, default 8) and for each a `texture` and a `strength` (0 to 2, default 1). Where its color is middle gray (sRGB 128) it changes nothing. The material's sampler must repeat; an eye and a custom surface have none. `scatter`, 0 to 120, is how many millimeters light spreads under an opaque or cut out surface, and `scatter_color` how far of that red, green and blue go (0 to 1 each; without it, as in skin). `depth`, 0 to 0.25, makes a surface look that deep, a share of a repeat of the base color texture, by the heights in that texture's alpha (1 the surface, 0 the deepest): the outline, the shadows on it and its reflections stay those of the flat surface. It is for opaque materials without `scatter` or `triplanar`, which then have no `anisotropy`. A `triplanar` object lays all maps on from three sides, by where the surface is and not by its UVs, one repeat a meter times the `uv` scale: `space` is `world` (neighbors match) or `object` (the maps stay on what moves), `blend` (0 to 1, default 0.3) how softly one side fades into the next. It is for opaque materials without `scatter`, which then have no `anisotropy`; reflections and the path tracer take only the side a surface faces most. `diffuse_roughness`, 0 to 1, says how rough a surface is to diffuse light: 0 smooth, 1 as dust or the moon. Left out, it follows the roughness. An eye's ball takes an `eye` object: its iris behind a clear cornea (eng/render's README, Eyes; the keys are `eng.asset.gltf`'s `read_eye`).

The shared UV transform applies scale, rotation in radians and offset in order. Any texture slot can override it with its own `uv` object. Imported materials preserve independent transforms in these overrides.

Textures are paths to texture assets (a `.png`, `.jpg` or texture `.lasset`), relative to the project's folder (the working folder) or absolute. A missing texture is its constant alone. Unknown members are skipped. A file that is not JSON, is of another version, or has a member of the wrong type is refused with a message, and its record fails.

### Procedural assets (`recipes.lane`)

With `Desc.procgen` (the editor sets it for a project whose `project.lane` builds
`build.dll("procgen", ...)`), the converter thread owns an `eng.procgen.bake` baker:

- **A rebuild job** builds the project with its Lane build coordinator (`Desc.compiler`,
  the editor's own `lane.exe`) and loads the recipe library from the working build. Opening
  the database queues one; so does a `.lane` file saved under a root (the watcher passes
  `.lane` events on), however many are saved at once. When the library changed (its link time and debug record aside),
  every `.lproc` is asked again. `Desc.recipes` registers recipes of the program itself
  instead (tests, tools): nothing is built.
- **A `.lproc` job** bakes it (`bake.bake_file`). The `.lmat` it writes holds a
  `"procgen"` member with the recipe, its code's hash (`bake.recipe_hash`: a texture
  recipe's SPIR-V, which is the same function as its CPU code, its defaults, size and
  depth; a mesh recipe's library) and the `.lproc`'s hash; a job whose output already says
  so bakes nothing (`ProcInfo.baked` false), so opening a project, or saving one recipe,
  re-bakes only what changed. A failed bake (an unknown recipe or parameter, no
  library) fails the record with the reason.
- `recipe_status(db)`: the last build (ok, errors, its time, the coordinator's
  diagnostics JSON); `rebuild_recipes(db)`; `recipe_desc(db, name, out)` and
  `recipe_list`: copies of the loaded recipes' parameters for an editor (a lock the
  converter holds only while it loads a library; the main thread never waits for it);
  `read_lproc_params`, `write_lproc_params`: a `.lproc`'s parameters as the recipe's bytes,
  and written back (the watcher then re-bakes without building); `proc_info(db, id)`,
  `Record.proc`: the recipe, the size, where and how long the last bake took.
- `convert(db, id, true)` bakes a `.lproc` again.
- For a tool's pictures, `preview_hold`, `preview_request_held` and `preview_pixels` take
  the preview thread from the viewers for a moment and read its image back.

## The API for a browser panel and its viewers

| Call | |
|---|---|
| `open(arena, roots) -> (*Db, bool)`, `open_with(arena, roots, Desc)` | Index the roots and start the threads. `Desc`: `cache_dir` (default `lane-out\cache`; the editor passes its project's cache), `project_dir` (the folder relative roots, paths and spawned models' paths are relative to; default the current folder), `auto_convert`, `watch`, `quiet_ms` (100), `convert_threads` (half the cores), `thumbnails`, `thumbs_per_second` (8), `uploads_per_poll` (4), `validation` |
| `attach(db, *render.Renderer) -> bool` | The thumbnail atlas, the texture staging and `MATERIAL_ROWS` (512) material rows on that renderer (once; `close` frees them) |
| `poll(db) -> []const Change` | Once a frame, between `render.begin_frame` and `end_frame`. A `Change` is `{ kind, converted, id, generation }`: `added`, `removed`, `renamed`, `modified`, `converting`, `ready` (`converted`: a new cache), `failed`, `thumbnail`, `dependency` (something it uses changed), `gpu` (its image or row changed). Changes from `rescan`, `convert` and `edit_material` between polls come with the next poll |
| `view(db, *Filter) -> []const u32` | The ids to show, in order. `Filter{ text, kind (.any, .model, .texture, .material, .audio, .scene), sort (.name, .size, .date), descending, generated }`. The name match ignores ASCII case; generated records are left out unless asked for. Kept between calls, so calling it every frame costs a comparison |
| `get(db, id) -> (Record, bool)` | Everything above |
| `find(db, path)`, `record_count(db)`, `cache_path(db, id, out)` | By path (relative or absolute, case ignored); the files found in the roots; the file a record's data is read from (a source's cache, else itself) |
| `dependencies(db, id, out) -> (n, named)`, `used_by(db, id, out) -> n` | What it uses (ids; `named` counts missing files too), and what uses it |
| `thumbnail(db, id) -> Thumb` | `{ texture, uv, shown, state }` for `draw2d.image`: the record's picture in the atlas, or the placeholder (a grey cube; a red one for a failure) while it is on its way. Asking marks it used this frame and requests it when it is missing or of an older revision. The atlas holds 254 thumbnails; the least recently asked-for make room |
| `request_thumbnail(db, id)` | The same request without an atlas (the file is written; tests use it) |
| `texture_handle(db, id) -> (u32, bool)` | A texture's bindless index on the attached renderer (for `draw2d.image`, a viewer's own drawing, material rows), and whether it is resident; asking streams it in. Every level is in the image, so a viewer can show mips by sampling them. An older version stays (and is returned) until the new one is resident |
| `material_row(db, id) -> (u32, bool)` | A material's row in the renderer's material table, made the first time (for `data.Object.refs.material`). Every user of the material shares it |
| `material_gpu_row(db, slot)`, `edit_material(db, id, *Lmat, save)` | The row as it would be written now; an edit in code (the row is rewritten in the next poll; `save` writes the file too) |
| `read_lmat`, `write_lmat`, `load_lmat`, `save_lmat`, `new_lmat`, `texture_of`, `set_texture` | `.lmat` in and out |
| `play_sound(db, *audio.Audio, id, params) -> (Voice, bool)`, `stop_sound`, `sound_playing`, `sound_of` | Previews through `eng.audio` |
| `convert(db, id, force)` | Convert a source again (`force`: even when its cache is current) |
| `rescan(db)` | List every root again (the watcher does this by itself when folders change) |
| `reveal(db, id)` | Explorer with the file selected (`explorer.exe /select,"path"` through `ShellExecuteW`) |
| `load_picture(arena, pool, path, dir) -> Picture` | A PNG or JPEG as a texture without a `Db`: read from the cache in `dir` when that is current, else converted and written there, under the name and hash the converter thread uses. What a player loads material files' textures with |
| `spawn(db, arena, *scene.World, *render.Renderer, id, place) -> (scene.Entity, bool)` | A model as entities: its cache loaded, mounted on the renderer the first time its path is spawned (`scene.mount_asset`), one entity per instance under a root named for the file. The scene's asset record keeps the path relative to `project_dir` |
| `new_request(db, arena, id) -> *PreviewRequest`, `set_request_record(db, q, id)`, `preview_request(db, q)`, `preview_image(db) -> PreviewImage` | A live preview for a viewer (see Previews below): fill a request (record, `mode` lit/normals/wire, `shape` sphere/cube/plane, `channel`, `mip`, `linear`, `show_source`, `yaw`/`pitch`/`zoom`, the material being edited) and send it every frame; only a change is drawn. `PreviewImage{ texture, uv, ready, current, info }`: the image to draw, whether it shows the current request, and what the drawing found (meshes, LODs, materials, triangles, a texture level's size) |
| `close(db)` | Stops the threads (a conversion under way finishes), saves the index, frees the GPU resources |

Delete and rename are the editor's (`editor/moves.lane`; `move_file`, `copy_new_file`, `recycle` here). `db.stats`, `db.gpu.stats` and `db.sounds` have the counters the sample shows.

## How it works

**Ids** stay the same across rescans, renames and runs:
- A rename the watcher sees moves the record. Its cache is renamed instead of converted again, and its generated files follow its new name.
- A file that appears while a record of the same kind, size and write time disappears in the same scan takes over that record's id. That is a rename nobody watched; NTFS keeps the time.
- `lane-out\cache\assetdb.index` keeps every record's id, size, time, source hash and a texture's PSNR, by path. The next run gives a file its old id, and trusts its hash while its size and time are unchanged, so opening reads 80 bytes of each cache instead of hashing every source.
- Programs share the index file: each writes its own records and keeps the others'.

**Scanning** is `FindFirstFileW`/`FindNextFileW` (which give size and write time), recursively. It skips hidden folders, folders starting with `.`, and `lane-out`. A `.glb`'s cache is named as `eng.asset.cache_path` names it (`<stem>-<hash of the full path>.lasset`, tested against it), so a game's `asset.load_or_convert` finds it. Other sources' caches drop their extension the same way. Nothing is ever written next to a source.

**Watching.** One thread waits on `ReadDirectoryChangesW` for each root (whole tree, overlapped, 64 KB buffers) and a quit event, all in one `WaitForMultipleObjects`.
- Events for asset paths and `.ltex` sidecars go into the debouncer: one entry per path, coalesced (a write is a dozen events), renames merged (`t.tmp → t.glb → u.glb` is one rename from the first name), due 100 ms after the path's last event.
- A due file is then opened for reading while sharing only reading. That fails while anyone has it open for writing, so a file still being written goes back to waiting.
- A folder added, removed or renamed, or a buffer overflow, asks for a rescan of the root.

**Converting.** One thread with a `cpu.Pool` of its own (half the cores, so conversions leave the frame room) and a fresh arena per job.
- Bakes (`.lproc`) and recipe library rebuilds wait in a ring of their own, taken only while no other job waits. So a scene's textures and materials show from their caches at once, even while a project's sounds bake for many seconds.
- A source's job reads its cache's header. With a trusted hash that matches, it is done. Otherwise it reads and hashes the source, and converts when the cache is missing or stale.
- Caches and generated files go to `<file>.partial` and are moved over the old ones (`MoveFileExW`), so a reader sees the old file or the new one, never half of one.
- A result's dependencies come just before it, in a ring of their own.
- Results carry the record's generation: a result for a version of the file that changed since is ignored.

**Thumbnails.** 128 × 128 RGBA8 (sRGB, straight alpha), in `lane-out\cache\thumbs\<key>.thumb`. The key is the source hash, salted by kind; for materials and scenes it also mixes in what they use. The file is a 32-byte header (magic, version, size, key, converter version), then the pixels.
- The thread loads a thumbnail's file at once. Otherwise it draws the thumbnail, at most `thumbs_per_second` a second.
- Textures and waveforms are drawn on the CPU.
- Models, materials and scenes are rendered by an `eng.render` renderer of its own: no window, `lit` and `readback`, 256 × 256, made when the first render is needed (≈ 70–90 ms).
- Each render starts with `render.clear_scene` (the one addition to `eng.render`), stages the asset, and reads back one lit frame (a scene takes a few, for its rows). The sky's color is the key: each output pixel averages 2 × 2 rendered pixels in linear light, with alpha the share that is not sky.
- The main renderer's frame graph and frames are untouched. The thumbnail renderer's device is separate, so neither waits for the other.

**The atlas** is one 2048² `rgba8_srgb` image on the main renderer's device, with 256 slots (2 for the placeholders), so every thumbnail is one bindless texture and a uv rectangle. Each poll's thumbnails (4 by default) are copied into a staging area of their own and recorded into one command buffer:
- the atlas from `read` to `copy_dst`, after earlier frames' sampling;
- a copy per thumbnail;
- back to `read`, before later frames' sampling.

The command buffer is submitted with a timeline value; a poll never waits for one.

**Textures on the GPU** (`gpu.lane`). Requesting a texture streams it in over a few polls, never waiting:
- The main thread takes a range of one 64 MB staging buffer made at `attach`. A larger texture gets a buffer of its own.
- The loader thread reads the texture's `.lasset` straight into that mapped memory.
- A later poll makes the image, records a copy per mip level (with the same barriers as the atlas) and submits them with this module's own timeline value.
- The image is usable at once: the frame is submitted after the copies, on the same queue.
- A reloaded texture's old image is destroyed once the renderer's timeline has passed every frame that could have used it.

A poll starts at most 2 uploads and finishes at most 1, because creating the image costs ≈ 0.6–1 ms in `std.gpu`, which allocates device memory per image.

**Material rows.** `attach` makes 512 rows with one `render.add_materials` call, which waits for the GPU once. Each material that asks gets one row. A row is written with `render.set_material`, a row update in the current frame. That happens when:
- its file is read;
- it is edited in code (`edit_material`);
- one of its textures arrives or changes.

A texture that is not resident yet is the renderer's default (white, or a flat normal) until it is.

**Threads and rings.** Each ring has one producer and one consumer:
- watcher → main: events;
- main → converter: jobs;
- converter → main: dependencies, then results;
- main → thumbnails: jobs;
- thumbnails → main: finished thumbnails;
- main → thumbnails: free pixel buffers;
- main → loader: textures to read;
- loader → main: what it read.

`head` is written only by the producer and `tail` only by the consumer, each read by the other with acquire and written with release. Threads sleep on events when idle. The main thread is never woken: it polls.

## Measured

AMD RX 7900 XTX. The machine was shared with other work, so these are medians where there are several samples.

**`samples/assets --bench` on rummage-rats' models** (94 `.glb`, 180 MB) and `samples/model/data` (2):

| | First run (no caches) | Next runs |
|---|---|---|
| `open` (index, listing 96 files in 2 folders, saving the index) | 4.1 ms (listing 1.0 ms) | 3.8–5.0 ms (listing 0.7–0.8 ms) |
| every cache current | 307 ms after open (94 converted on half the cores) | 11.7–21 ms (header reads only: the index's hashes) |
| every thumbnail | 12.5 s (94 rendered, at the budget of 8 a second) | 85–144 ms (96 from files) |
| a model's thumbnail render | 3.5–3.9 ms (load the cache, upload, one 256² lit frame, read back, downsample, write the file); 6.0 ms under validation | |

**The five kinds:** `samples/model/data` and `samples/assets/data`, plus the hot folder for hot reload:

| | |
|---|---|
| `open`, 9 assets in 2 folders | 3.8–6.1 ms (listing 0.3 ms) |
| every record ready, no caches (5 converted: 2 models, 3 256² textures) | 30–32 ms after open |
| every record ready, caches current | 8–14 ms |
| every thumbnail, first time (11 drawn: models, materials, a scene, textures, a waveform) | 1.4 s after open (at 8 a second); a thumbnail 1.4–5.6 ms on average |
| a texture from request to resident on the main renderer (256², 86 KB) | 0.9–3.7 ms (three asked at once: one finished a poll); up to 7–13 ms during `--hot`, which reloads a file every second |
| the bricks material's row | written 3–4 times as its three textures arrive, then on every change |
| hot reload, save to `ready` (`--hot`, a file in turn each second) | `.glb` 127 / 133 ms, `.png` 127 / 121 ms, `.lmat` 121 / 116 ms, `.wav` 115 / 121 ms (medians of 5–9 saves, two runs): the 100 ms quiet period, the work (0.1–9 ms: a BC7 256² texture 7–9 ms) and the next frame |

**`poll` on the main thread:**

| | |
|---|---|
| a frame where nothing happened | median 1.2–2.8 µs |
| uploading thumbnails | ≈ 5–15 µs per thumbnail into staging, ≈ 15–70 µs recording and submitting a poll's batch |
| beginning a texture upload | 13–33 µs |
| finishing a texture upload (`gpu.create_image`, the copies recorded, the submit) | 0.6–1.1 ms; once 5.5 ms on the loaded machine |
| writing a poll's material rows | 27–53 µs |
| the worst poll of a run | ≈ 0.75–1.1 ms, the frame that finishes a texture upload; 0.18–0.39 ms without textures |

Everything runs clean under the Khronos validation layer with synchronization validation:
- `samples/assets --validation` with 95 thumbnails rendered, including the Siamese Cat's 4096² textures;
- the five kinds, with a material's three textures streamed onto the main renderer and its row written.

## Tests

`lane test --lanes 8 eng/assetdb` (all lane counts pass too):
- **The debouncer and the ring:** coalescing, the quiet period, retries for files still open, a double rename, a full table; a producer thread and a consumer passing 5,000 values through 8 slots.
- **Cache names** against `eng.asset.cache_path`.
- **A fixture folder:** records, skipped folders and files, caches converted and loadable, rescans, a rename without the watcher (same id; cache and generated files follow), a second run (same ids, nothing converted), a corrupt cache, a changed source, a broken file, a removal.
- **The view's filters and sorts.**
- **The watcher:** a file copied in, written again (same id, new generation), renamed, and removed with what it generated.
- **A model's thumbnail.**
- **`.lmat`:** a round trip of every member (escaped paths too); defaults; seven bad files refused; every cut of a good file read or refused, never a crash.
- **Textures:** usage by name (color, normal, metallic-roughness) and by sidecar; format, mips, GPU bytes, PSNR above 30 dB; the sidecar changed, so converted again; PSNR from the index on the next run.
- **Materials, sounds and scenes:**
  - metadata, dependencies and used-by;
  - a missing texture counted and left out;
  - a bad `.lmat` failing;
  - the scene's model found, its builtin cube not;
  - a model's generated textures and materials (records with a parent, ready, their textures found, hidden by default);
  - a texture's change reaching its material as `Change.dependency`.
- **On a headless renderer:** three textures streamed in; one row per material; the row holds the textures' bindless indices, and white where the texture is missing; an edit in code rewritten in the next frame; a texture changed on disk replaced, with its old image destroyed.
- **Thumbnails of a texture, a material, a sound and a scene**, with pixel checks. A sound previewed through a mixer with no device: loaded once, mixed, stopped.
- **Procedural assets:** a `.lproc` baked by built-in recipes into a `.lmat` and three PNGs, found and converted with their usages (the material's three textures present), the `.lmat` its dependency; a bad `.lproc` failing with the recipe it names; the editor's view of the recipe's parameters, one written back and baked again without a build; another run baking nothing (the stamp is current).
- **Previews:** a model lit, as normals, as wires and turned (each image differs, the info lists its meshes); a material on a cube, then with a constant edited; a constants-only material is not black; a texture at mip 1 with channel R is grey; source and compressed images agree within 6 levels on average; no record draws nothing.

## Previews

The editor's viewers (`editor/viewers`) draw from one live preview: a model
turned and lit (or its normals, or its wireframe), an effect running, a material on a sphere,
cube or plane while it is edited, a texture's level and channels. It reuses
the thumbnail machinery rather than the main renderer:

- **A thread and a renderer of its own**, made like the thumbnail thread's
  (`eng.render` without a window, `Desc{ lit, readback }`), drawing with the
  same staging code (`stage_model`, `stage_texture_in`, the sky's color as the
  alpha key). The main frame graph is untouched, and a viewer never waits for
  thumbnails nor they for it.
- **One request at a time.** The main thread publishes a `PreviewRequest`
  under a short lock, with a sequence number, only when it changed; the thread
  draws the latest and skips any in between.
- **No copy on the main thread.** The thread writes the 1024² RGBA8 result
  straight into one of two mapped staging slots on the main renderer's device
  (free, written, copying). `poll` records the slot's copy into the preview
  image and submits it with a timeline value; the slot is free once the GPU
  passed it.
- 3D previews render at 1024² and are averaged 2×2 into a 512² square, like
  thumbnails. Wireframes are CPU lines over the decoded positions (at most
  400,000 triangles). Textures are decoded on the CPU (`eng.asset.bc`, or the
  source image for the Source view) at the level asked for.
- **An effect runs.** While `preview_request` keeps coming, the thread draws it again, at most 60
  times a second, moved on by the time that passed; a quarter of a second after the last call it
  rests. The request holds the effect as edited (`effect`), and what is alive takes a change; another
  number of layers or `restarts` starts it again. `save_lfx` writes it to its file.
- **The one renderer change:** the lit readback also copies the normal target
  (`READBACK_LIT` in `eng/render/frame` uses it as a copy source), which the
  Normals view shows. Nothing else in `eng.render` changed.

Scene thumbnails draw a scene's `.lmat` materials too: `stage_scene` loads
each material asset, stages its textures and hands the row to the scene
(`scene.set_material_row`).

## Next

- **GPU meshes of a remounted model** (hot reload) and of a closed project's
  scene are not freed yet.
- **The texture viewer** fits levels larger than 1024 into the 1024² image.
- **Browser features:** a path label that cuts long paths; keyboard
  navigation; thumbnails asked in view order (a priority for visible tiles
  would help large folders); delete and rename.

## What this needs from Lane

1. **`std.fs` has no folder listing, file times, partial reads, atomic replace or directory watching.** `win32.lane` declares the Win32 calls instead. `std.fs.list`, `stat`, `read_prefix`, `replace` and a watch API belong in the standard library.
2. **`std.mem` has no arena reset.** Each job reserves and releases an arena, because zeroed pages are part of `alloc`'s contract.
3. **`std.gpu` allocates device memory per image.** Creating a texture's image costs 0.6–1 ms on the main thread, the one cost a poll cannot spread further. A sub-allocator (or image creation off the main thread) would remove it.
4. **`&` of a `for` loop variable** reads invalid memory in the interpreter. `for (k in 0..u32(3)) { expect(get32(&k) == k); }` fails with "invalid memory access", where `fn get32(p: *const u32) -> u32 { return slice(p, 1)[0]; }`. A `let` or `var` works.
5. **The x86 backend's limits on large values (L0701):**
   - `(Renderer, bool)` stops compiling ("a result type") when `Renderer` grows by one more `[2048]` array, so `texture_images` is an arena slice;
   - a struct literal, `..` or `undefined` of a struct holding a `[4096]u8` field fails ("undef"/"make of this type"), so such structs are allocated from an arena.
6. **A module `const` cannot hold an array of string slices** ("holds a pointer only known at run time"). `const NAMES: [4][]const u8 = [...]` is refused; a function returning the strings stands in.
7. **`bench` is a keyword**, so a variable named `bench` does not parse.
