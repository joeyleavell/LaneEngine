# eng.render

A GPU-driven renderer with a fixed frame, on Lane's GPU library (`std.gpu`, Lane's spec §9.3): no Vulkan in the engine. It draws a G-buffer (albedo + roughness, octahedral normals, reverse-Z depth). Each frame the GPU culls every object against the view frustum, picks its level of detail from its size on screen, and compacts the visible ones into one indirect multi-draw; the CPU does the same few steps whatever the scene holds.

`samples/gbuffer`: 1024 objects, two meshes, 16 materials, every draw built on the GPU and drawn with one indirect multi-draw through Lane's own vertex and fragment stages:

| Albedo | Normals |
|---|---|
| ![albedo](gbuffer-albedo.png) | ![normals](gbuffer-normal.png) |

## Modules

Code that runs only on the GPU lives under `shaders/`, in one folder (one module) per purpose and one file per pass of the frame graph. Every engine module with GPU code uses that layout (`eng/draw2d/shaders/canvas` too), next to a `data` module holding the layouts it shares with the host.

| Module | What | Compiles today |
|---|---|---|
| `data` | Every GPU table and per-frame struct, defined once; packing helpers (host encode, GPU decode) | yes, tested |
| `graph` | Frame-graph description and `bake`, which computes every barrier and layout transition at compile time, as `gpu.Stages` / `gpu.Access` / `gpu.Layout` | yes, tested |
| `frame` | This renderer's passes and resources, and its baked variants `GBUFFER`, `GBUFFER_READBACK`, `GBUFFER_PRESENT` and `PRESENT_2D` | yes, tested |
| `shaders/scene` | Keeping the GPU's scene tables current: `apply_updates.lane` (compute) | yes, tested on the interpreter, AVX2 and the GPU |
| `shaders/culling` | Which objects are drawn, at which LOD, as a compact draw list: `cull.lane`, `scan.lane` (`scan_blocks`), `build_draws.lane` (compute); shared constants and the overview in `common.lane` | yes, tested on the interpreter, AVX2 and the GPU |
| `shaders/gbuffer` | The G-buffer's vertex and fragment stages: `gbuffer.lane` | yes (Lane's spec §9.4) |
| `shaders/lighting` | Lighting the G-buffer into the swapchain image: `compose.lane` (vertex and fragment) | yes |
| `shapes` | Procedural cube and sphere meshes, a sphere with LODs, hue colors | yes |
| `camera` | `look_at`, reverse-Z infinite `perspective`, quaternions | yes, tested |
| `render` (this directory) | The renderer on Lane's GPU library (`std.gpu`): startup, loading, the frame, presenting, resizing, GPU timestamps | yes; `samples/gbuffer`, `samples/window` and `samples/culling` render, clean under validation |

The window is `eng.platform.window` (Win32, from Lane: the class's procedure is `DefWindowProcA` itself; input comes from the message loop. Lane now has `extern "C" fn` callbacks, so a real window procedure is possible).

## Data model

All scene data lives in GPU tables in one device-local buffer; each table is a `gpu.range` of it. The CPU keeps counts, nothing else.

| Table | Row | Notes |
|---|---|---|
| positions | `u32x2`, 8 B | x, y, z quantized to 21 bits each in the mesh's bounds cube (`bounds.xyz ± bounds.w`); its own stream, so depth-only passes read only this |
| attrs | `VertexAttr`, 8 B | octahedral normal (snorm16×2), uv (half float ×2: tiling UVs work) |
| indices | `u16` | one shared index buffer, relative to the mesh's first vertex: a mesh has at most 65536 vertices |
| meshes | `Mesh`, 68 B | bounding sphere (also the positions' quantization cube); vertex offset and LOD count (packed); 4 × `Lod` (first index, index count, error) |
| objects | `Object`, 32 B | position + uniform scale, snorm16 quaternion, packed mesh/material/visible; up to 2^20 rows |
| materials | `Material`, 8 B | RGBA8 base color, roughness/metalness |
| drawn | `Drawn`, 4 B | per object, written by `cull`: visible, LOD, mesh (packed) |
| blocks, offsets | `u32x4`, `u32` | per 256 objects: visible objects at each LOD, and the block's first draw |
| count | `u32` | the draw count, written by `scan_blocks`, read by `vkCmdDrawIndexedIndirectCount` |
| draws | `DrawIndexed`, 20 B | the visible objects' draws, compacted, written by `build_draws` |
| stats | `DrawStats`, 32 B | per frame slot, in host-visible memory: draws, draws per LOD, objects tested |

Host code, kernels and stages all import `eng.render.data`, so there is one definition of each layout. Lane lays structs out the same on the CPU and the GPU, and tests pin the sizes.

**Vertex streams.** A vertex is 16 bytes (8 position, 8 attributes) and an index 2: they were 20 and 4 (`f32x3` positions, unorm16 UVs, `u32` indices). The G-buffer vertex stage decodes a position with its mesh's bounds (`gather(meshes, o.refs.mesh)`, then `data.decode_position`): 21 bits per axis is a step of 2r / (2^21 − 1), a millionth of the mesh's size. These are the formats `eng.asset`'s `.lasset` files hold, so loading an asset is one copy per section (`render.add_asset`, `render.add_instances`); `render.add_mesh` / `add_mesh_lods` take plain `f32x3` positions and `u32` indices and encode them on the CPU (at most 65536 vertices). See `eng/asset/README.md`.

Changes reach the GPU as **row updates**. Each frame slot has an upload area (`FrameUpload`: a header plus up to 4096 `ObjectUpdate`s). The CPU appends to it, and the `apply_updates` kernel scatters the updates into the object table. The header also carries the view, the live object count and the culling settings; the draw count is the GPU's own (see Culling and LOD).

## The frame

```
apply_updates   compute    objects  ← this slot's updates
cull            compute    drawn, blocks  ← objects × meshes × the view
scan            compute    offsets, count, stats  ← blocks
build_draws     compute    draws    ← drawn × offsets × meshes
gbuffer         graphics   albedo, normal, depth ← one indirect multi-draw, `count` draws
[readback]      transfer   targets → host-visible buffer  (GBUFFER_READBACK only)
[compose]       graphics   albedo, normal → swapchain image  (GBUFFER_PRESENT only)
[present]       -          swapchain image → presentation    (GBUFFER_PRESENT only)
stats / host    -          stats (and readback) → the CPU, after the frame's semaphore
```

- **Baked at compile time.** `graph.bake` walks the passes twice: once to learn the state a frame leaves things in, once to produce the steady-state barriers. The result is a `const`; see `frame.lane`'s tests for what it produces. Variants are separate constants, and you pick one at startup.
- **Recorded once.** Each frame slot's command buffer is recorded at startup and resubmitted every frame. Kernels dispatch over the tables' full capacity, and lanes past the live count turn off, so nothing in a command buffer depends on the scene.
- **In a window.** The swapchain image is a graph resource of its own kind: every frame starts with a newly acquired image (its first barrier chains from the acquire semaphore's color-output stage) and ends in `present`. There is one recorded command buffer per frame slot and swapchain image; `end_frame` acquires, submits the buffer for that slot and image (waiting on the slot's acquire semaphore, signaling the timeline and the image's render semaphore) and presents. A resize, or an out-of-date or suboptimal swapchain, waits for the GPU, makes the swapchain and targets again and records every buffer again.
- **The CPU's frame:** wait for the slot, append updates, write the header (view and counts), `gpu.submit`. 1024 objects with 64 updates a frame cost **≈40–60 µs** per frame on the CPU, and it is the same work every frame. In `samples/window`, with all 1024 objects updated every frame (a quaternion each), acquire, submit and present: **≈180–200 µs**, at the display's rate (≈144 fps here).
- **Validated.** Both samples run clean under the Khronos validation layer, synchronization validation included; `samples/window --frames 300 --resize` exercises a resize too.

## Culling and LOD

Every mesh has a bounding sphere and up to four LODs, each a range of the mesh's indices over the mesh's one vertex range, with its geometric error in object units (LOD 0 is the full mesh, error 0). `render.add_mesh_lods(&r, positions, attrs, indices, lods: []const data.Lod, bounds: f32x4)` loads one; `render.add_mesh` is the one-LOD case, with the sphere computed from the positions. `shapes.sphere_lods` builds a sphere at several tessellations in one vertex range.

The frame decides what to draw in three compute passes, over the object table's full capacity (lanes past the live count turn off), so the recorded command buffers never change and the CPU never reads a count back:

- **`cull`**, a lane per object: the object's world-space sphere (from `pos_scale`, the rotation and the mesh's sphere) against the six frustum planes taken from `view_proj` (with the infinite far plane of `camera.perspective`, the far plane never culls). Then the LOD: the coarsest one whose error, projected at the sphere's nearest view depth, covers at most `lod_error_px` pixels. The verdict goes into `drawn`, and each workgroup's count of visible objects per LOD into `blocks`.
- **`scan_blocks`**, one workgroup: the blocks' exclusive prefix sum into `offsets`, the total into `count`, and the frame's `DrawStats`.
- **`build_draws`**, a lane per object again: each visible object writes its draw at its block's offset plus its rank in the block (`prefix_add` across the gang, gang totals across the workgroup).

Lane has no atomics yet, so the compaction is a prefix sum rather than an atomic counter. It costs one extra small dispatch, and the draw list comes out in object order every frame, which an atomic counter would not give.

`render.set_culling(&r, render.Culling{ frustum, lod, lod_error_px })` changes it between frames (a header field, nothing re-recorded). `r.stats` is the `DrawStats` of the last finished frame of this slot (two frames late), and `r.pass_ns` / `render.pass_ns(&r, frame.Pass.cull)` / `r.gpu_ns` its GPU time per pass, from timestamps written after every pass (`Desc.timestamps`, on by default).

### Measured

`samples/culling --bench --objects N`: N objects (6 in 7 a sphere with LODs of 1024, 256, 100 and 36 triangles, the rest a 12-triangle cube with one LOD) on a field, the camera flying over it at 1600×900, 1024 object updates a frame. The same 150-frame flight in each mode, after 30 frames of warm-up; GPU times from timestamps, averaged. AMD Radeon RX 7900 XTX.

| Objects | Mode | Draws | GPU frame | cull + scan + build | G-buffer | CPU / frame |
|---|---|---|---|---|---|---|
| 100,000 | culling + LOD | 29,841 | 0.66 ms | 0.07 ms | 0.56 ms | ≈260 µs |
| | frustum culling only | 29,841 | 2.22 ms | 0.07 ms | 2.12 ms | ≈270 µs |
| | no culling, LOD 0 | 100,000 | 6.37 ms | 0.06 ms | 6.25 ms | ≈260 µs |
| 262,144 | culling + LOD | 78,679 | 1.54 ms | 0.08 ms | 1.44 ms | ≈280 µs |
| | frustum culling only | 78,679 | 5.32 ms | 0.07 ms | 5.21 ms | ≈290 µs |
| | no culling, LOD 0 | 262,144 | 8.39 ms | 0.04 ms | 8.32 ms | ≈260 µs |
| 1,048,576 | culling + LOD | 313,600 | 5.48 ms | 0.11 ms | 5.34 ms | ≈200–300 µs |
| | frustum culling only | 313,600 | 9.69 ms | 0.06 ms | 9.60 ms | ≈200–280 µs |
| | no culling, LOD 0 | 1,048,576 | 31.3 ms | 0.05 ms | 31.2 ms | ≈240–340 µs |

At a million objects the LOD split is about 44,600 / 300 / 2,200 / 266,500 draws (LOD 0 is almost all cubes, which have one LOD: most of the field is far away).

- **Deciding is cheap.** Culling, LOD and compaction of a million objects take 50–110 µs of GPU time (the cull kernel 35–70 µs, the scan 7–18, the compaction 12–22; the spread is mostly the GPU's clock, lower when the frame is light).
- **The draws are the cost, not the triangles.** Culling cuts the G-buffer pass in proportion to the draws (3.3× at a million objects). With LOD on, the same draws cost half as much or less (9.6 → 5.3 ms). Even so, at ≈300,000 draws the command processor is the limit (≈17 ns a draw), with almost every one of them a 36-triangle sphere: the next step is to group draws of one mesh and LOD into instanced draws, or meshlets, which the culled, compacted list makes possible.
- **The CPU's frame does not depend on the scene.** It is the same work with culling on or off, at 100,000 objects or a million: 1024 object updates, the 2D overlay, the header, submit and present, ≈0.2–0.3 ms. (The spread between rows is noise from the machine; it does not follow the mode or the count.) Loading a million objects is one copy: ≈3–4 ms.
- **Validated.** `samples/culling` (1M objects, and `--bench` at 100,000 through all three modes) runs clean under the validation layer with synchronization validation.

## What this needs from Lane

Found while writing this, most important first:

1. ~~Graphics stages~~: done (Lane's spec §9.4).
2. **GPU atomics** are in the spec but not implemented (CPU atomics are: `cpu.atomic_*`). Culling compacts the draw list with a prefix sum instead (`cull` → `scan_blocks` → `build_draws`); an atomic counter would save a dispatch.
3. **`gpu.push_constants` can't take a `resources` struct**, so kernels and stages take each table as its own slice parameter.
4. **One function for both uniformities**: an `spmd fn` with varying parameters can't be called from `fn` code, so every pack/unpack pair is written twice (host encode, GPU decode).
5. **The SPIR-V backend** cannot index an array value at run time, or with a constant (so `Mesh` holds `lod0`..`lod3`, the same bytes as a `[4]Lod`, and `kernels.Frustum` six named planes), nor load a struct that holds a matrix (so `frustum_of` takes `view_proj` alone). A matrix's columns cannot be indexed (`m[c]`, in the spec): `m * e_c` stands in.
6. **The x86 backend** lost the `f32` field of a small struct local (`bool, bool, f32`) kept live across a loop full of calls in `samples/culling`: it read as ~1e-9 from the second iteration on, and adding prints made it go away. The sample keeps the settings in the renderer instead.
7. Small things: `static_assert` only inside functions; no `unreachable` or `tan`; `all()` doesn't work on vector compares in `fn` code; `resources` is a keyword, so it can't be a field name. (Exhaustive switches, `offset_of` and `var (a, b) = f();` are done.)
