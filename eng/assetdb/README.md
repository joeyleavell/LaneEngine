# eng.assetdb: the engine side of an asset browser

An index of the `.glb` and `.lasset` files under a few folders (the roots), kept current by a watcher thread; conversion to `.lasset` on a converter thread; thumbnails on a thumbnail thread with a renderer of its own. The main thread only coordinates: once a frame `poll` takes what the threads sent through lock-free rings, updates the tables, queues work, uploads finished thumbnails into one atlas texture, and returns what changed. Nothing on the main thread waits for a file, a conversion or the GPU.

`samples/assets` is a browser on it (the prototype of the editor's panel): a grid of thumbnails with names and stats, details and actions for the selected asset, search, filters and sorting, all live as files change.

![samples/assets on rummage-rats' 94 models](browser.jpg)

```lane
let roots: [1][]const u8 = ["assets/models"];
let (db, ok) = assetdb.open(&arena, roots[..]);       // lists the folders, starts the threads
assetdb.attach(db, &renderer);                          // thumbnails go into an atlas on this renderer
defer assetdb.close(db);                                // before render.destroy

while (frame)
{
    let changes = assetdb.poll(db);                     // never waits; ≈1.3 µs when nothing happened
    for (i in 0..len(changes))
    {
        if (changes[i].kind == .ready && changes[i].converted) { reload(changes[i].id); }   // hot reload
    }
    var f = assetdb.Filter{ text = search, sort = .name, .. };
    let ids = assetdb.view(db, &f);                     // cached; rebuilt only when something moved
    for (k in 0..len(ids))
    {
        let (r, _) = assetdb.get(db, ids[k]);           // r.stem, r.state, r.info.meshes, ...
        let t = assetdb.thumbnail(db, ids[k]);          // the atlas and a uv rectangle, or a placeholder
        if (ui.image_tile(&gui, "##tile", t.texture, t.uv, 148.0, r.stem, detail, selected)) { ... }
    }
}
```

| File | What |
|---|---|
| `db.lane` | `Db`, `Desc`, `open`/`open_with`, `close`, `attach`, `poll`; the record tables, lookups, scanning, the index file; queries (`get`, `find`, `view`, `cache_path`); `thumbnail`, `request_thumbnail`; actions (`convert`, `rescan`, `reveal`, `spawn`) |
| `types.lane` | Records' enums (`Kind`, `State`, `Cache`, `ThumbState`), `Info`, `Change`; the messages between threads (`Event`, `Job`, `JobResult`, `ThumbJob`, `ThumbDone`) |
| `ring.lane` | `Ring`: a single-producer, single-consumer queue with atomics, slots filled and read in place |
| `watch.lane` | The watcher thread: `ReadDirectoryChangesW` on every root, overlapped |
| `debounce.lane` | Coalescing a path's events, due after 100 ms of quiet (pure data, tested alone) |
| `convert.lane` | The converter thread: cache checks, `eng.asset`'s converter, atomic cache writes |
| `thumbs.lane` | The thumbnail thread, its headless renderer, the `.thumb` file format, the sky key and downsampling |
| `atlas.lane` | The thumbnail atlas on the main renderer's device, uploads without waiting |
| `win32.lane`, `paths.lane` | The Win32 calls (UTF-16 paths, listing, file times, partial reads, atomic replace, events, Explorer) and path helpers |
| `tests.lane` | `lane test --lanes 8 eng/assetdb` from the repository's root (or every lane count) |

## The API for a browser panel

| Call | |
|---|---|
| `open(arena, roots) -> (*Db, bool)`, `open_with(arena, roots, Desc)` | Index the roots and start the threads. `Desc`: `cache_dir` (default `lane-out\cache`), `auto_convert`, `watch`, `quiet_ms` (100), `convert_threads` (half the cores), `thumbnails`, `thumbs_per_second` (8), `uploads_per_poll` (4), `validation` |
| `attach(db, *render.Renderer) -> bool` | The thumbnail atlas on that renderer (once; `close` frees it) |
| `poll(db) -> []const Change` | Once a frame. A `Change` is `{ kind, converted, id, generation }`: `added`, `removed`, `renamed`, `modified` (reconversion queued), `converting`, `ready` (`converted`: a new cache: load it again), `failed`, `thumbnail`. Changes from `rescan` and `convert` between polls come with the next poll |
| `view(db, *Filter) -> []const u32` | The ids to show, in order. `Filter{ text, kind (.any, .glb, .lasset), sort (.name, .size, .date), descending }`; the name match ignores ASCII case. Kept between calls, so calling it every frame costs a comparison |
| `get(db, id) -> (Record, bool)` | `id, kind, state, cache, thumb, generation, path, name, stem, size, mtime, hash, info, message, latency_ns, convert_ns`. `stem` is the file name without its extension (what a browser shows); `info` is the `.lasset` header's counts, bounds and size |
| `find(db, path) -> u32`, `record_count(db)`, `cache_path(db, id, out)` | By path (relative or absolute, case ignored), the count, the `.lasset` to load |
| `thumbnail(db, id) -> Thumb` | `{ texture, uv, shown, state }` for `draw2d.image`: the record's picture in the atlas, or the placeholder (a grey cube; a red one for a failure) while it is on its way. Asking marks it used this frame and requests it when it is missing or of an older version. The atlas holds 254 thumbnails; the least recently asked-for make room |
| `request_thumbnail(db, id)` | The same request without an atlas (the file is written; tests use it) |
| `convert(db, id, force)` | Convert again (`force`: even when the cache is current) |
| `rescan(db)` | List every root again (the watcher does this by itself when folders change) |
| `reveal(db, id)` | Explorer with the file selected (`explorer.exe /select,"path"` through `ShellExecuteW`) |
| `spawn(db, arena, *scene.World, *render.Renderer, id, place) -> (scene.Entity, bool)` | Loads the cache, mounts it on the renderer the first time its path is spawned (`scene.mount_asset`, so `.lscene` files name the source), and makes its entities (`scene.spawn_asset_instances`) under a root named for the file |
| `close(db)` | Stops the threads (a conversion under way finishes), saves the index, frees the atlas |

No delete or rename yet. `db.stats` has the counters the sample shows (scan, poll and upload times, conversions, thumbnails, events).

## How it works

**Records** are rows of fixed tables (4096 of them; `MAX_ASSETS`), one array per field, indexed by slot: path, kind, size, write time, source hash, cache state, header info, conversion state and message, generation, thumbnail state and atlas slot. Ids and paths find slots through two open-addressing tables (rebuilt when records go). Memory: ≈ 9 MB, allocated once in `open`.

**Ids** stay the same across rescans, renames and runs. A rename the watcher sees moves the record (and its cache, which is renamed instead of converted again). A file that appears while a record of the same kind, size and write time disappears in the same scan takes over that record's id (a rename nobody watched: NTFS keeps the time). `lane-out\cache\assetdb.index` keeps every record's id, size, time and source hash by path, so the next run gives a file its old id, and trusts its hash while its size and time are unchanged: opening then reads 80 bytes of each cache instead of hashing every source. Programs share the file: each writes its own records and keeps the others'.

**Scanning** is `FindFirstFileW`/`FindNextFileW` (which give size and write time), recursively, skipping hidden folders, folders starting with `.` and `lane-out`. Caches are named as `eng.asset.cache_path` names them (`<stem>-<hash of the full path>.lasset`, tested against it), so a game's `asset.load_or_convert` finds them; nothing is ever written next to a source.

**Watching.** One thread, `ReadDirectoryChangesW` on each root (whole tree, overlapped, 64 KB buffers) and a quit event, all in one `WaitForMultipleObjects`. Events for `.glb` and `.lasset` paths go into the debouncer: one entry per path, coalesced (a write is a dozen events), renames merged (`t.tmp → t.glb → u.glb` is one rename from the first name), due 100 ms after the path's last event. A due file is then opened for reading while sharing only reading, which fails while anyone has it open for writing: a file still being written goes back to waiting. A folder added, removed or renamed, or a buffer overflow, asks for a rescan of the root.

**Converting.** One thread with a `cpu.Pool` of its own (half the cores, so conversions leave the frame room) and a fresh arena per job. A job reads the cache's header: with a trusted hash that matches, it is done; otherwise it reads and hashes the source, and converts when the cache is missing or stale. The cache goes to `<cache>.partial` and is moved over the old one (`MoveFileExW`), so a reader sees the old cache or the new one, never half of one. Results carry the record's generation: a result for a version of the file that changed since is ignored.

**Thumbnails.** 128 × 128 RGBA8 (sRGB, straight alpha), in `lane-out\cache\thumbs\<source hash>.thumb` (a 32-byte header: magic, version, size, source hash, converter version; then the pixels). The thread loads a thumbnail's file at once; otherwise it renders it, at most `thumbs_per_second` a second, with an `eng.render` renderer of its own: no window, `lit` and `readback`, 256 × 256, made when the first render is needed (≈ 90 ms). Per asset: `render.clear_scene`, `add_asset`, `add_instances`, a 3/4 view from the front right framed from the header's bounds, the sun from the upper left with shadows, one frame read back. The sky's color (read once from an empty frame) is the key: each output pixel averages 2 × 2 rendered pixels in linear light, with alpha the share that is not sky, and clear pixels take their neighbours' color so filtering does not darken edges. The main renderer's frame graph and frames are untouched; the thumbnail renderer's device is separate, so neither waits for the other.

**The atlas** (`atlas.lane`): one 2048² `rgba8_srgb` image on the main renderer's device, 256 slots (2 for the placeholders), so every thumbnail is one bindless texture and a uv rectangle. Each poll's thumbnails (4 by default) are copied into a staging area of their own (one of 4) and recorded into one command buffer: the atlas from `read` to `copy_dst` (after earlier frames' sampling), a copy per thumbnail, back to `read` (before later frames'), submitted with a timeline value. A staging area whose last submit the GPU has not finished is skipped, and its thumbnails wait in the ring for the next poll.

**Threads and rings.** Five rings, each with one producer and one consumer: watcher → main (events), main → converter (jobs), converter → main (results), main → thumbnails (jobs), thumbnails → main (finished thumbnails), and main → thumbnails (free pixel buffers: 16 of them carry pixels without copies or locks). `head` is written only by the producer and `tail` only by the consumer, each read by the other with acquire and written with release. Threads sleep on events when idle; the main thread is never woken, it polls.

## Measured

AMD RX 7900 XTX; the machine was shared with other work, so these are medians where there are several samples. `samples/assets --bench` on rummage-rats' models (94 `.glb`, 180 MB) and `samples/model/data` (2):

| | First run (no caches) | Next runs |
|---|---|---|
| `open` (index, listing 96 files in 2 folders, saving the index) | 4.1 ms (listing 1.0 ms) | 3.8–5.0 ms (listing 0.7–0.8 ms) |
| every cache current | 307 ms after open (94 converted on half the cores) | 11.7–21 ms (header reads only: the index's hashes) |
| every thumbnail | 12.5 s (94 rendered, at the budget of 8 a second) | 85–144 ms (96 from files) |
| a thumbnail render (thumbnail thread) | 3.5–3.9 ms (load the cache, upload, one 256² lit frame, read back, downsample, write the file); 6.0 ms under validation | |
| `poll` on the main thread, per frame | median 1.2–1.4 µs | median 1.2–1.5 µs |
| a poll that uploads thumbnails | ≈ 7 µs per thumbnail into staging, ≈ 15–19 µs per thumbnail recording and submitting (one submit a poll): 55–100 µs for 4; the worst poll seen was 180–390 µs (the first uploads); ≈ 0.45 ms per thumbnail under validation | |

**Hot reload** (`--hot lane-out\assets-hot`: the sample writes `cases.glb` and `textures.glb` over `hot.glb` in turn, once a second): save to ready (the `ready` change in `poll`) median **120.6 ms** over 13 saves (114–134 ms): the 100 ms quiet period, the conversion (0.1 ms for `cases.glb`, 3–9 ms for `textures.glb` with its BC7/BC5 maps) and the next frame. The watcher's first event comes within 0.5 ms of the write. The thumbnail is drawn again and swapped in the atlas by the next poll after its render.

Everything runs clean under the Khronos validation layer with synchronization validation (`samples/assets --validation` with 95 thumbnails rendered, including the Siamese Cat's 4096² textures).

## Tests

`lane test --lanes 8 eng/assetdb` (all lane counts pass too): the debouncer (coalescing, the quiet period, retries for files still open, removed-then-written, a double rename, a full table); the ring with a producer thread and a consumer (5,000 values through 8 slots, in order, none lost); cache names against `eng.asset.cache_path`; a fixture folder (`lane-out\assetdb-tests`, made and removed): records, hidden folders and other files skipped, both caches converted and loadable, a rescan that changes nothing, a rename without the watcher (same id, cache moved, not converted), a second run (same ids, nothing converted), a corrupt cache converted again, a source changed, a broken file failing with a message, a removal; the view's filters and sorts with a `.lasset` among the `.glb`s; the watcher: a file copied in is converted, written again is converted again (new generation, same id), renamed and removed; a thumbnail of `textures.glb` (sky clear around it, the model opaque, lit and varied), and asking again loads the file instead of rendering.

## Next, for the editor's panel

- Copy `samples/assets`' grid into `editor/panel_*` and route `Change.ready` with `converted` to a reload: `eng.scene` has no way yet to swap a mounted asset's meshes (re-mount, then point its `MeshRecord`s' `gpu_mesh` at the new rows and re-emit the entities' render rows); `spawn` mounts once per path, so after a reload it still uses the first upload.
- Drag a tile into the viewport (`spawn` at the ray's hit), double-click to frame it.
- A path label that cuts long paths, keyboard navigation in the grid, and folders as a tree (records carry their root; subfolders come from the path).
- Thumbnails ask in view order: the ones scrolled to come after earlier requests (a priority for visible tiles would help large folders).

## What this needs from Lane

1. **`std.fs` has no folder listing, file times, partial reads, atomic replace or directory watching**, so `win32.lane` declares `FindFirstFileW`, `GetFileAttributesExW`, `CreateFileW`/`ReadFile`, `MoveFileExW`, `ReadDirectoryChangesW` and the rest. A `std.fs.list(dir)`, `std.fs.stat(path)`, `read_prefix`, `replace` and a watch API belong in the standard library. `std.mem` has no arena reset: each job reserves and releases an arena (zeroed pages are part of `alloc`'s contract, so resetting `used` would break it).
2. **`&` of a `for` loop variable** reads invalid memory in the interpreter: `for (k in 0..u32(3)) { expect(get32(&k) == k); }` fails with "invalid memory access" (`fn get32(p: *const u32) -> u32 { return slice(p, 1)[0]; }`); a `let` or `var` works.
3. **The x86 backend's limits on large values**: `(Renderer, bool)` stops compiling (L0701 "a result type") when `Renderer` grows by one more `[2048]` array (so `texture_images` is an arena slice); `Painter{ .., color = undefined }` and `Painter{ .. }` with a `[4096]u8` field inside are L0701 ("undef"/"make of this type"), so it is allocated from an arena.
4. `bench` is a keyword (a variable named `bench` does not parse).
