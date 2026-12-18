# eng.render

A GPU-driven renderer with a fixed frame, on Lane's GPU library (`std.gpu`, Lane's spec §9.3): no Vulkan in the engine. This first version draws a G-buffer (albedo + roughness, octahedral normals, reverse-Z depth) with no culling, to settle the data model and the frame structure.

`samples/gbuffer`: 1024 objects, two meshes, 16 materials, every draw built on the GPU and drawn with one indirect multi-draw through Lane's own vertex and fragment stages:

| Albedo | Normals |
|---|---|
| ![albedo](gbuffer-albedo.png) | ![normals](gbuffer-normal.png) |

## Modules

| Module | What | Compiles today |
|---|---|---|
| `data` | Every GPU table and per-frame struct, defined once; packing helpers (host encode, GPU decode) | yes, tested |
| `graph` | Frame-graph description and `bake`, which computes every barrier and layout transition at compile time, as `gpu.Stages` / `gpu.Access` / `gpu.Layout` | yes, tested |
| `frame` | This renderer's passes and resources, and its baked variants `GBUFFER` and `GBUFFER_READBACK` | yes, tested |
| `kernels` | `apply_updates`, `build_draws` | yes, tested on the interpreter, AVX2 and the GPU |
| `stages` | G-buffer `vertex` / `fragment` stages | yes (Lane's spec §9.4) |
| `camera` | `look_at`, reverse-Z infinite `perspective`, quaternions | yes, tested |
| `render` (this directory) | The renderer on Lane's GPU library (`std.gpu`): startup, loading, the frame | yes; `samples/gbuffer` renders, clean under validation |

## Data model

All scene data lives in GPU tables in one device-local buffer; each table is a `gpu.range` of it. The CPU keeps counts, nothing else.

| Table | Row | Notes |
|---|---|---|
| positions | `f32x3`, 12 B | its own stream, so depth-only passes read only this |
| attrs | `VertexAttr`, 8 B | octahedral normal (snorm16×2), uv (unorm16×2) |
| indices | `u32` | one shared index buffer |
| meshes | `Mesh`, 32 B | index range, vertex offset, bounding sphere |
| objects | `Object`, 32 B | position + uniform scale, snorm16 quaternion, packed mesh/material/visible |
| materials | `Material`, 8 B | RGBA8 base color, roughness/metalness |
| draws | `DrawIndexed`, 20 B | written by `build_draws`, read by `vkCmdDrawIndexedIndirectCount` |

Host code, kernels and stages all import `eng.render.data`, so there is one definition of each layout. Lane lays structs out the same on the CPU and the GPU, and tests pin the sizes.

Changes reach the GPU as **row updates**. Each frame slot has an upload area (`FrameUpload`: a header plus up to 4096 `ObjectUpdate`s). The CPU appends to it, and the `apply_updates` kernel scatters the updates into the object table. The draw count is read by the GPU straight from the header (`object_count`).

## The frame

```
apply_updates   compute    objects  ← this slot's updates
build_draws     compute    draws    ← objects × meshes     (culling goes here)
gbuffer         graphics   albedo, normal, depth ← one indirect multi-draw
[readback]      transfer   targets → host-visible buffer  (GBUFFER_READBACK only)
```

- **Baked at compile time.** `graph.bake` walks the passes twice: once to learn the state a frame leaves things in, once to produce the steady-state barriers. The result is a `const`; see `frame.lane`'s tests for what it produces. Variants are separate constants, and you pick one at startup.
- **Recorded once.** Each frame slot's command buffer is recorded at startup and resubmitted every frame. Kernels dispatch over the tables' full capacity, and lanes past the live count turn off, so nothing in a command buffer depends on the scene.
- **The CPU's frame:** wait for the slot, append updates, write the header (view and counts), `gpu.submit`. 1024 objects with 64 updates a frame cost **≈40–60 µs** per frame on the CPU, and it is the same work every frame.
- **Validated.** The sample runs clean under the Khronos validation layer, synchronization validation included.

## What this needs from Lane

Found while writing this, most important first:

1. ~~Graphics stages~~: done (Lane's spec §9.4).
2. **Atomics** are in the spec but not implemented. Culling needs them to compact the draw list (or a two-pass `prefix_add` scheme).
3. **`gpu.push_constants` can't take a `resources` struct**, so kernels and stages take each table as its own slice parameter.
4. **One function for both uniformities**: an `spmd fn` with varying parameters can't be called from `fn` code, so every pack/unpack pair is written twice (host encode, GPU decode).
5. Small things: `static_assert` only inside functions; an exhaustive `switch` still counts as falling off the end (L0207); no `unreachable`, `tan`, or `offset_of`; `all()` doesn't work on vector compares in `fn` code; `var (a, b) = f();` doesn't parse; `resources` is a keyword, so it can't be a field name.
