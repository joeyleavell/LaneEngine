# Materials: definitions, instances and bounded shaders (proposal)

Status: **approved; Phase 1 done** (2026-12-20), with the recommended answer to every open
decision in [section 0.4](#04-open-decisions). Written against `70d86d9`; Phase 1's results
and what it changed in this design are in [§15](#phase-1-results).

This proposal responds to the material-system brief: definitions and instances, fixed
per-domain shader budgets, bounded pipelines, and Surface, Volume and Post Process first.
It follows that brief's own rule to challenge assumptions that add complexity or cost
performance. [Section 0.3](#03-where-this-pushes-back-on-the-brief) lists where it does.

Contents

0. [Summary](#0-summary)
1. [Audit of what exists](#1-audit-of-what-exists)
2. [Architecture and alternatives](#2-architecture-and-alternatives)
3. [Domains](#3-domains)
4. [Lane API](#4-lane-api)
5. [Asset formats](#5-asset-formats)
6. [Compilation, registration and hot reload](#6-compilation-registration-and-hot-reload)
7. [Budgets and the pipeline formula](#7-budgets-and-the-pipeline-formula)
8. [GPU data and memory](#8-gpu-data-and-memory)
9. [GPU-driven batching](#9-gpu-driven-batching)
10. [Frame graph integration](#10-frame-graph-integration)
11. [Lane compiler and std.gpu changes](#11-lane-compiler-and-stdgpu-changes)
12. [Editor](#12-editor)
13. [Backward compatibility](#13-backward-compatibility)
14. [Risks and performance](#14-risks-and-performance)
15. [Plan and acceptance criteria](#15-plan-and-acceptance-criteria)
16. [Appendix: baseline measurements](#16-appendix-baseline-measurements)

---

## 0. Summary

### 0.1 The recommendation in one page

- **A material definition is Lane code; a material instance is data.**
  - A definition is a parameter struct with field attributes (`@range`, `@label`, `@texture`, ...) plus an `spmd fn` evaluation function for its domain. It is registered from the project's **material library**: one `build.dll("materials", "assets/shaders")` per project, loaded the way the asset database already loads the procgen recipe library.
  - An instance is an `.lmat` file, a scene-owned material, or a runtime instance made by gameplay code. It names a definition and overrides parameters, and it becomes **one 128-byte row in one GPU material table** shared by every domain.
  - Creating or editing an instance writes a row. It never compiles a shader or creates a pipeline.
- **The registry is a fixed array of slots per domain.**
  - Slot 0 of each domain is the engine's built-in: Standard Surface (today's G-buffer shader), Standard Volume (today's box and sphere fog with noise) and no built-in post pass.
  - Definitions are matched to slots by name. A hot reload replaces the implementation in the same slot.
  - Scenes cannot register shaders; only the project's library can. So loading scenes can never exceed a budget.
- **One pipeline per definition per pass class. No uber shader, no per-pixel switch.**
  - Lane's vertex and fragment stages are predicated: a varying `switch` runs every case. A per-pixel switch over material shaders in the G-buffer stage would therefore cost the sum of all of them.
  - So surfaces get a pipeline per registered definition, and draws are grouped by slot on the GPU.
- **Surfaces extend the existing GPU culling.**
  - The cull kernel writes each visible object's **bucket**: (surface slot, coverage) for the view, and the geometry program for depth views.
  - `scan` and `build_draws` then compact into **one draw buffer split into per-bucket regions**. Each region's offset and capacity come from per-bucket object counts the CPU already knows, so there is no readback.
  - The CPU records one `draw_indexed_indirect_count` per **resident** bucket, i.e. one that has at least one object. A Sponza with only standard materials records exactly the 12 indirect draws it records today. The new path also stops drawing the whole list twice when alpha-tested materials exist.
- **Depth and shadow passes are keyed by geometry program, not by surface shader.**
  - A geometry program is a pair (vertex deformation, coverage). There are two built-ins: rigid opaque, and rigid masked using a coverage texture named in the instance's header.
  - A custom surface shader that changes neither geometry nor coverage adds **zero** depth, shadow or picking pipelines.
- **Volumes go through one injection pipeline with a uniform switch.**
  - The fog injection loop already walks volumes with a uniform index, so `switch (slot)` per volume is a real branch, not a predicated one. It runs only the visible volumes' own code.
  - There are two pipelines: built-in only, and built-in plus custom. The built-in-only one is used whenever no custom volume is visible.
- **Post-process happens at four named points in the frame graph** (after lighting, before tone map, after tone map, before UI).
  - Passes ping-pong between the existing target and one extra target per color space. That target is allocated on first use.
  - The budgets are 4 active passes per point and 8 in all.
- **Phase order.**
  1. Foundations, including the bucketed draws with built-in materials only. This is a measurable win on Sponza by itself.
  2. Volume.
  3. Post Process.
  4. Custom surface authoring.

### 0.2 Budgets (defaults and hard maxima)

| What | Default | Hard max | Cost when unused |
|---|---:|---:|---|
| Surface definitions (incl. Standard) | 16 | 32 | none (no bucket, no pipeline bind) |
| Geometry programs (incl. 2 built-in) | 8 | 16 | none |
| Volume definitions (incl. Standard) | 8 | 16 | none (built-in-only pipeline) |
| Post-process definitions | 16 | 32 | none |
| Active post passes: per point / total | 4 / 8 | 8 / 16 | none |
| Decal, Light function, Sky, UI | 8, 8, 4, 4 (reserved) | 16, 16, 8, 8 | not implemented |
| Particle definitions (incl. Standard) | 16 | 32 | step and shade: 2 built-in, 2 more with a custom library ([particles](../particles/DESIGN.md)) |
| Material instances (GPU rows) | 16,384 | 65,536 | 2 MiB / 8 MiB |
| Parameter bytes per instance | 96 | 96 | |
| Texture parameters per instance | 8 | 8 | |
| Pipelines owned by materials (formula, [§7](#7-budgets-and-the-pipeline-formula)) | 78 | 150 | |
| All pipelines incl. the engine's 41 | 119 | 191 | std.gpu allows 512 |
| Indirect draws per frame (editor, worst) | 80 | 160 | Sponza: 12, unchanged |
| Post-process scratch memory | 0 / 16.6 / 66 MB | same | 0 when no pass is active (1080p / 4K) |
| Material persistent GPU history | 0 | 0 | temporal history needs the extension API |

Budgets are set in the material library (`mat.Budgets`, [§6](#6-compilation-registration-and-hot-reload)) and checked at load against the engine's hard maxima. GPU tables are sized by the hard maxima; those are a few KiB except the material table itself.

### 0.3 Where this pushes back on the brief

1. **No per-pixel material switch, in any domain that runs in a fragment stage.**
   - Lane's vertex and fragment stages use predicated control flow (`compiler/lower.c:2655`). Only compute kernels get real varying branches.
   - An uber G-buffer shader would therefore run every registered shader for every pixel. It would also have the register pressure of the worst one.
   - Pipelines per slot plus GPU bucketing is both simpler and faster.
2. **Nine insertion points become four.**
   - "After G-buffer" and "before lighting" are not post-processing: changing the G-buffer is the Decal domain's job.
   - "Before volumetrics" is the same point as "after lighting".
   - "After volumetrics" and "before bloom" are the same point as "before tone map", because bloom is mixed in by the tone map pass.
   - Four points, each with a precise resource contract ([§10.2](#102-post-process)).
3. **Custom lighting models are not surface materials.**
   - Shading happens once in `compose`, which is a fragment stage with a per-pixel varying material.
   - A user-extensible BRDF there would be the uber shader again.
   - Shading models (default lit and unlit today; later perhaps subsurface, cloth, two-sided foliage) stay an engine-owned, fixed set, selected by G-buffer bits.
4. **Light functions should be baked, not evaluated in `compose`.**
   - Each light's function would render into a small per-light texture in a compute pass, and `compose` would read it by index.
   - This keeps the lighting shader free of any material switch, so the "Light function 8" budget costs nothing in lighting.
5. **Fixed 128-byte parameter rows, not variable-size parameter buffers.**
   - Fixed rows are indexed with one multiply, updated with the existing row-update path, and never fragment.
   - 96 bytes of parameters fits the standard material exactly and is more than any example in the brief needs.
   - A larger row class (256 B) can come later if a real material needs it. That is open decision D6.
6. **Vertex deformation and coverage are not two independent budgets.**
   - Independent budgets would multiply in depth passes.
   - Instead each definition names one **geometry program**, a registered (deform, coverage) pair with its own budget. Depth pipelines grow with geometry programs only.
7. **No static switches of any kind.**
   - The only engine variant a surface definition can have is its coverage mode: opaque, or masked (2 at most).
   - A user who needs a variant registers another definition, and that counts against the budget.
8. **No separate definition asset.**
   - A definition is its Lane code plus one registration call, the way procgen recipes are today. Its name, domain, defaults and editor metadata come from reflection.
   - The Content Browser shows registered definitions as entries of the library.
9. **Phase order.**
   - The brief puts surfaces last. The GPU bucketing that surfaces need is better built first, with built-in materials only.
   - It removes today's doubled vertex work for alpha-tested scenes. It changes no content, and Sponza can measure it.
   - Custom surface *authoring* stays in Phase 4.
10. **Runtime per-object instances at scale.**
    - A runtime instance is a 128-byte row plus an update per change. That is fine for hundreds of animated objects.
    - For "every one of 50,000 crates has its own tint", per-object custom data in the object table is cheaper. That is open decision D2.
11. **The brief says `.lmat` is binary. It is JSON** (`eng/assetdb/lmat.lane`, version 1), which makes compatibility easy ([§13](#13-backward-compatibility)).
12. **Several variant axes in the brief do not exist in this renderer** and contribute nothing: MSAA, vertex formats, skinning, per-material quality levels, and debug modes (those live in `eng.render.debug`). [§7.2](#72-every-engine-variant-axis) lists every axis that does exist.

### 0.4 Open decisions

| # | Decision | Recommended |
|---|---|---|
| D1 | Default surface budget: 16 (hard 32), or 8 (hard 16)? | 16 / 32: an unused slot costs nothing |
| D2 | Per-object custom data: add 16 B per object (4 floats, +16 MiB at 2^20 objects) that every domain can read, or only runtime instance rows? | Defer to Phase 4 and measure. Rows only until then |
| D3 | Material library convention: one `build.dll("materials", "assets/shaders")` per project? | Yes |
| D4 | Keep writing standard instances as `.lmat` version 1 (unchanged files) and use version 2 only for other definitions and parents? | Yes |
| D5 | Lane extension E1 (generic stage instantiation, [§11](#11-lane-compiler-and-stdgpu-changes)) before Phase 4, or ship Phase 4 with a ~25-line stub per surface definition? | E1 before Phase 4 |
| D6 | A 256-byte row class for large materials later? | Not until a material needs it |
| D7 | The four post-process points in [§10.2](#102-post-process) | Accept |
| D8 | Phase order (bucketing first, custom surfaces last) | Accept |
| D9 | Translucency: today `"blend"` renders opaque. Leave translucent surfaces out of this system (a later forward domain)? | Yes, out of scope |

---

## 1. Audit of what exists

### 1.1 Renderer (`eng/render`)

- **Pipelines.**
  - eng.render can create 49: 31 graphics and 18 compute. `eng.render.debug` adds 1 and `eng.draw2d` adds 1.
  - Each pipeline is a named field of `Renderer` (`renderer.lane:414-553`). Fog and stochastic lighting create theirs lazily.
  - Sponza, measured with the API-dump layer ([§16](#16-appendix-baseline-measurements)), creates **33** (20 graphics, 13 compute) from 53 shader modules. With fog it creates **36** from 58.
  - There is no pipeline cache (std.gpu passes `VK_NULL_HANDLE`, `Lane/std/gpu/resources.lane:602,748`). Every pipeline creates its own `VkShaderModule`s.
- **Pipelines that depend on a material today: 8.**
  - `gbuffer` and `gbuffer_masked`.
  - `shadow` and `shadow_masked` (sun cascades).
  - `local_shadow` and `local_shadow_masked`.
  - `ids` (editor picking; opaque only, so cut-out leaves are pickable as solid).
  - `fog_inject`.
  - The other **41** are material-independent. They are called E below.
- **Draws.**
  - Each object is a 32 B `Object` row: `ObjectRefs` packs `mesh: u12, material: u12, visible: u1, _: u7`.
  - The `cull`, `scan_blocks` and `build_draws` kernels compact the visible rows, in object order, into one `DrawIndexed` list (20 B per draw, 2^20 capacity). `first_instance` carries the object row.
  - The CPU records `draw_indexed_indirect_count` with the GPU's count. The four cascades run the same kernels into their own lists (2^18 each). The local atlas appends with `atomic_add` (so **GPU atomics exist**; the README's "no atomics" notes are stale).
- **Alpha-tested materials.**
  - When any material has a cutoff or is two-sided (`r.masked`), every object pass draws **the whole list twice**: G-buffer, 4 cascades and the local atlas.
  - The first draw is opaque with back-face culling. The second uses the no-cull pipeline with discard. In each, the vertex stage sends the other kind's triangles to `outside_clip()`.
  - Sponza has alpha-tested leaves, so all of its object vertex work is doubled.
- **Materials.**
  - A material is a 96 B `data.Material` row: five bindless u16 texture indices, factors, a sampler, `alpha_cutoff`, flags (`TWO_SIDED`, `UNLIT`) and five UV transforms. There are 4096 rows (u12).
  - Changes reach the table as `MaterialUpdate` rows (104 B, 256 per frame slot), scattered by `apply_updates`.
  - The asset database owns a pool of 512 rows for `.lmat` files (`eng/assetdb/gpu.lane:35`).
  - There is no material-type or shader ID anywhere; the only spare bits are the top 14 of `flags`.
- **G-buffer.**
  - `albedo` is rgba8: linear color, roughness.
  - `normal` is rg16_snorm octahedral.
  - `material` is rgba16_unorm: metalness 8 bits, visibility 7, unlit 1, and sqrt-encoded HDR emission.
  - `velocity` is rg16f. `depth` is d32 reverse-Z.
  - `compose` shades from these in one fragment stage. There are three sun-shadow variants (hard, pcf, pcss), plus three more with stochastic lighting.
- **Push constants.**
  - The limit is 128 B for all stages.
  - The G-buffer block uses 108 B: header, positions, attrs, meshes, objects, materials and the draw kind. `compose` is full.
- **Frame graph.**
  - `frame.build(Config)` is a hard-coded pass list. `graph.bake` derives every barrier and layout.
  - Resources are a fixed `Res` enum of **60 entries against a cap of 64** (`graph.MAX_RESOURCES`). `MAX_PASSES` is 64 (about 56 used with everything on), and `MAX_BARRIERS` is 160.
  - Images are persistent: there is no transient aliasing. History pairs swap through `physical()`.
  - A timestamp is written after each pass.
- **Fog.**
  - The grid is 240 × 135 × 64 froxels at most, stored as 8 × 8 atlases of rgba16f: previous, history and integrated volume, 47.5 MiB.
  - `fog_inject` is a fullscreen fragment stage, one fragment per froxel. It evaluates global height fog, then loops over up to 32 `FogVolume`s (112 B each, in the frame upload) with a **uniform** index. Each gets a coverage smoothstep (box or sphere), optional Perlin-Worley noise with wind, turbulence and erosion, and signed extinction (subtractive volumes carve out).
  - It then lights the froxel: sun cascade, cluster lights with local-shadow visibility, one global Henyey-Greenstein `g`.
  - `fog_integrate` (compute) and `fog_apply` (blend into HDR) follow.
  - Volumes are not culled per froxel. Because the stage is predicated, the noise of every volume runs for every froxel, whether or not the froxel is inside the volume.
- **Formats.**
  - HDR is `b10g11r11_float` by default (`rgba16_float` with `Desc.rgba16f`).
  - After the tone map, the targets are rgba8_unorm perceptual sRGB. The output is `bgra8_srgb`.
  - The UI draws after TAA, on the same attachment.
- **Hot reload of shaders: none.** Engine shaders are SPIR-V embedded in the executable.

### 1.2 Lane (`C:\Development\Lane`)

What exists today:

- **Entry points.** Lane has `kernel`, `vertex` and `fragment`.
  - Each entry point is its own SPIR-V 1.6 module, built at `lane build` time and embedded: `gpu.spirv(entry)` gives a `[]const u32`, and `gpu.stage_info` / `gpu.kernel_info` give entry names and push sizes.
  - `gpu.create_graphics_pipeline` takes any SPIR-V slice, so SPIR-V from a DLL works. Procgen does exactly that.
- **Binding.**
  - Binding is bindless only: set 0 holds sampled images, storage images and samplers, indexed by value.
  - Buffers are device addresses in one 128 B push-constant block, and a slice is `{address, length}`. There are no descriptor sets, UBOs or vertex input.
  - A vertex and a fragment stage must take identical uniform parameters (`gpu.check_pipeline`).
- **Layout.** Host and GPU use the same C layout, which is SPIR-V scalar block layout. `size_of`, `offset_of` and `static_assert` are available, and `packed struct` gives bitfields.
- **Compile time.**
  - `comptime` value and type parameters, monomorphized.
  - `comptime for` and `comptime if`, `static_assert`, and `const` initializers that call functions.
  - The engine uses comptime enum parameters on GPU `spmd fn`s: `shade(comptime mode: SunShadowMode, ...)`.
  - Integer and enum `switch`.
- **Reflection (`std.meta`, compile time).**
  - Field count, names, types, offsets and kinds.
  - **Arbitrary field attributes** (`@range(0.0, 1.0) @label("Wetness")`), read with `meta.has_attr` and `meta.attr`.
  - The engine already builds runtime schemas from them: gameplay components (`eng/scene/components.lane`) and procgen recipes (`eng/procgen/recipe.lane`).
- **Building out of process.**
  - `lane serve` is a build coordinator; `lane request --json <dir> build` asks it for a build.
  - Every good build is snapshotted to `lane-out/builds/<id>`, and a failed build keeps the last working one.
  - Diagnostics come back as JSON. The editor's `build_game` and the procgen baker already use this.
  - About 0.7 ms of SPIR-V per entry point. A small DLL's link takes 130-150 ms.
- **Imports.** `import eng.procgen as pg;` aliases a module, and a folder is one module.

What does not exist:

- Specialization constants, traits or interfaces, generic structs, or function values in SPMD or GPU code (L0200).
- Generic or comptime-parameterized entry points.
- Vector-valued field defaults (`tint: f32x3 = ...` is refused, so procgen takes them from a defaults function).
- Runtime (non-comptime) reflection.
- An in-process compiler, a pipeline cache, shader-module dedup, or shader statistics (register counts).
- Comptime *type* parameters on `spmd fn`s used from GPU code: not verified. Phase 1 checks this.

### 1.3 Assets and editor

- **`.lmat`.**
  - JSON, `"version": 1`, read by `read_lmat` (`eng/assetdb/lmat.lane:176`). Other versions are refused; unknown members are skipped.
  - It holds standard-material fields only: base color, normal, metal-rough, emissive, occlusion, sampler, `alpha.mode` (`opaque`, `cutout`; `blend` renders opaque), `double_sided`, `unlit`, and UV transforms.
  - `material_factors` turns it into a `data.Material`.
- **Scenes.**
  - `.lscene` version 1. Compatibility is by optional members.
  - Materials are a `materials` array of `{name, base_color, roughness, metallic, asset: k}`, where `asset` indexes `{kind: "material", path}`. Entities store `"material": j`.
  - Fog volumes are written by hand (`append_fog`): shape, half, radius, density, edge, subtract, albedo, emission, strength, period, wind, erosion, turbulence.
- **Asset database.**
  - Ids are u32 per path (no GUIDs) and scenes store paths.
  - It tracks dependency edges (a material to its textures) and watches files.
  - An `.lmat` hot reload takes about 120 ms from save to updated row.
- **Editor.**
  - The Inspector is hand-written per component. The one exception is gameplay components, which are reflected from `@range`/`@label`.
  - `.lmat` files are edited in the Details viewer (`editor/viewers/viewers.lane:633`) **without undo** (Revert only). Scene-owned materials have undo (`material_props`).
  - Undo is a ring of 256 fat `Action` structs.
  - Render Settings and the fog panel are hand-written.
  - The procgen recipe sliders (`viewers.lane:930`) are already generated from reflected parameters, with undo.
- **The standalone player does not load `.lmat` files** (`docs/gameplay.md:265`).

### 1.4 Precedents this design reuses

| Need | Precedent |
|---|---|
| User Lane GPU code compiled and loaded at runtime | procgen: `build.dll` + `@export lane_procgen(r)` + `gpu.spirv(kernel)` passed as data; `eng/procgen/bake/bake.lane` reloads and recreates pipelines on a generation change |
| Parameter schema from reflection | `pg.texture(T, ...)` and `register_component(comptime T, ...)` walking `meta.field_*` and `@range`/`@label` |
| Generated parameter UI with undo | procgen sliders, `procgen_params` undo action |
| Background compile with last-known-good | the coordinator's build snapshots; a failed build keeps `current.json` |
| Specialization without permutations | `shade(comptime mode, ...)` with one named entry per mode |
| GPU-side compaction with zero readback | `cull` / `scan_blocks` / `build_draws` and `draw_indexed_indirect_count` |
| Row updates with frames in flight | `FrameUpload.material_updates`, `apply_updates` |

---

## 2. Architecture and alternatives

### 2.1 The pieces

```
 material library (project DLL)               assets / scenes / gameplay
 ┌─────────────────────────────────┐         ┌──────────────────────────────┐
 │ Lane param structs + attributes │         │ .lmat instances (JSON)       │
 │ spmd fn evaluate per definition │         │ scene materials, fog volumes │
 │ stage stubs, gpu.spirv(...)     │         │ runtime instances (code)     │
 │ @export lane_materials(r)       │         └──────────────┬───────────────┘
 └───────────────┬─────────────────┘                        │ params (JSON / values)
                 │ definitions: name, domain, schema,       ▼
                 │ defaults, SPIR-V, features        ┌──────────────────────────┐
                 ▼                                   │ instance → 128 B row     │
 ┌─────────────────────────────────┐  slot id       │ (header + payload)       │
 │ registry: fixed slots per domain│◄───────────────│ one GPU material table   │
 │ budgets, pipeline accounting,   │                └────────────┬─────────────┘
 │ last-known-good, diagnostics    │                             │ row updates
 └───────────────┬─────────────────┘                             ▼
                 │ pipelines per slot × pass class    GPU: cull → bucket → compact
                 ▼                                    → one indirect draw per resident
           eng.render frame graph  ◄──────────────────  bucket; volume switch; post chain
```

- **Definition.**
  - It has a name, which is its stable identity in files; slots are runtime only.
  - It has a domain, a parameter struct type (from which the schema, defaults, editor metadata and byte layout are reflected), an evaluation function, and features: coverage modes and a geometry program for surfaces, a stage for post.
  - Its SPIR-V entry points come from the library.
- **Instance.**
  - It names a definition, and optionally a parent instance, plus overrides by parameter name.
  - It resolves to one row: a 32 B header with the slot, coverage and flags, followed by a 96 B payload holding the parameter struct's bytes.
- **Registry.**
  - Per domain, an array of `hard max` slots, of which `budget` are usable.
  - Each slot holds a definition, its pipelines and a generation number.
  - Slot 0 is the engine's built-in and is always present.

### 2.2 Surface: alternatives considered

| Option | What | Verdict |
|---|---|---|
| A. Uber fragment shader, switch on slot | one G-buffer pipeline; `switch (row.slot)` per fragment | **Rejected.** Fragment stages are predicated in Lane: every case runs. Even with real branches, registers would be the max over all shaders and every compile would touch every material |
| B. Visibility buffer + material classification | the brief excludes it | Rejected (brief) |
| C. Draw the list once per slot, vertex stage skips other slots | the way masked works today | **Rejected.** Vertex work multiplies by the slot count (today: ×2) |
| D. **Bucketed compaction, one indirect-count draw per resident bucket** | cull writes a bucket per object; compaction fills per-bucket regions of one draw buffer | **Chosen.** Pipelines = definitions, vertex work = once, CPU work = resident buckets |
| E. Per-bucket atomic append | D, with `atomic_add` per bucket instead of a prefix sum | Fallback if D's scan costs more than its budget; draw order within a bucket becomes nondeterministic (coplanar ties may flicker) |

### 2.3 Volume: alternatives considered

The brief's four candidates, measured against this renderer:

| Option | Memory | Passes | Overlap | Verdict |
|---|---|---|---|---|
| 1. One injection shader, **uniform** `switch (slot)` inside the volume loop | +0 | +0 | natural (same accumulation as today) | **Chosen**, with 4 |
| 2. One injection pass per volume shader into a medium buffer, then lighting | +33 MB (2 × rgba16f, 240×135×64) | +V passes, +V barriers | read-modify-write between passes | Rejected for ≤ 16 shaders: memory and bandwidth for no gain. Kept as the escape hatch if the budget ever exceeds 16 |
| 3. GPU-generated volume work lists | lists per tile | +2 dispatches | yes | Premature: ≤ 32 visible volumes whose bounds the CPU knows. Per-tile volume lists come later as a cull optimization, not as a material mechanism |
| 4. Hybrid: keep a built-in-only pipeline | +1 pipeline | +0 | | **Chosen** with 1: the common case (no custom volume visible) runs today's shader |

Why the switch is not divergent: the loop index `v` is uniform, so `volumes[v]` is a uniform load and its `slot` is uniform. A `switch` on it is a real branch even in a predicated stage: Lane lowers a uniform `switch` to selection branches (`Lane/spec/ir.md:69`). Phase 2 verifies this in the SPIR-V before building on it (risk R1).

Register pressure: the injection pipeline's occupancy is set by its largest case. Two measures keep that bounded:
- The built-in-only pipeline is used whenever no custom volume is visible.
- Per-definition cost limits ([§7.4](#74-per-shader-cost-limits)) cap the sample count of each case.

### 2.4 Post process: alternatives considered

- **Fixed named points with ping-pong targets.** This is chosen. Each point is a short chain of passes the frame graph knows.
- **An arbitrary user-built frame graph.** This is the advanced extension API's job ([§10.3](#103-advanced-extension-api-not-materials)), not material authoring.
- **Compute versus fragment.** Post materials are fragment stages, so they write the target's own format and the existing attachment path applies. A compute variant is not needed for per-pixel effects.

---

## 3. Domains

Each domain defines an input struct, an output struct, the resources an evaluation may use, the parameter interface (always: one parameter struct in the row payload), a budget, how it plugs into the renderer, and its restrictions. The engine owns every stage; the user writes one `spmd fn`.

### 3.1 Surface

```lane
// eng/material/surface.lane (proposed)
pub struct SurfaceInput
{
    world: f32x3,        // world position
    normal: f32x3,       // interpolated vertex normal, facing the viewer on back faces
    uv: f32x2,           // UV0
    view: f32x3,         // unit vector from the surface toward the camera
    screen: f32x2,       // pixel position
    time: f32,           // renderer seconds (Renderer.time), the same for every draw of a frame
    object: u32,         // the object's row (for hashing per-object variation)
    material: u32,       // the instance's row
}

pub struct SurfaceOutput
{
    base_color: f32x3,   // linear
    opacity: f32,        // only read in the masked coverage mode: < cutoff discards
    normal: f32x3,       // world space, unit
    roughness: f32,      // perceptual
    metalness: f32,
    occlusion: f32,      // baked visibility, 1 = none
    emission: f32x3,     // linear HDR radiance
    unlit: bool,
}
```

- **Runs in.** The G-buffer fragment stage of the definition's own pipeline. The engine's code around it:
  - decodes the varyings;
  - calls `evaluate`;
  - applies the masked discard;
  - filters roughness from normal derivatives;
  - packs the G-buffer exactly as `gbuffer.lane` does today.

  So every surface writes the same G-buffer, and lighting never knows which shader wrote a pixel.
- **Resources.** The row's parameters and textures (bindless), engine sampling helpers, derivatives, and `time`. No buffers, no writes and no other textures. Scene textures are not available: a surface does not read the G-buffer it is writing.
- **Geometry.**
  - The definition names its geometry program (default `rigid`).
  - It declares its coverage modes: `opaque` only, or `opaque` and `masked`. An instance picks one with its header, so this is not a permutation the user controls.
  - Two-sided is part of masked, as today: no culling, plus the face test.
- **Restrictions.**
  - No G-buffer channels beyond the struct.
  - No custom shading model.
  - No translucency.
  - Sample and instruction limits ([§7.4](#74-per-shader-cost-limits)).

### 3.2 Geometry programs (vertex deformation and coverage)

```lane
pub struct VertexInput { local: f32x3, world: f32x3, normal: f32x3, uv: f32x2, time: f32, object: u32 }
pub struct VertexOutput { world: f32x3, normal: f32x3 }   // the deformed position and normal
pub struct CoverageInput { uv: f32x2, world: f32x3, front: bool, material: u32 }
```

- **Built-in geometry programs.**
  - `0 rigid`: positions only in depth passes.
  - `1 rigid_masked`: the header's coverage texture alpha × factor against the cutoff.
- **Coverage texture.** Any surface definition can mark one texture parameter `@coverage`. The engine then copies that texture's index and UV transform into the header, so `rigid_masked` works for every definition with no code of its own. A definition needs a custom program only for *procedural* coverage or vertex deformation.
- **A custom program** supplies `deform` and/or `coverage`. The engine generates the depth, shadow and picking vertex and fragment stages around them.
- **Motion vectors.** A program flagged `@animated` runs `deform` twice in the G-buffer vertex stage: at `time` and at `time - dt`.
- **Local shadow caching.** A light whose tile contains an animated object is dirtied each frame, the way moving lights are today. This cost is shown in diagnostics ([§14](#14-risks-and-performance), R6).

### 3.3 Volume

```lane
pub struct VolumeInput
{
    world: f32x3,        // froxel sample position (jittered)
    local: f32x3,        // in the volume's unit shape: box [-1, 1]^3, sphere |q| <= 1
    coverage: f32,       // the engine's edge fade for the shape, 0..1
    time: f32,           // fog time (Renderer.fog_time or the clock)
    depth: f32,          // view depth
}

pub struct VolumeOutput
{
    extinction: f32,     // per world unit, >= 0; the instance's "subtract" flag makes it carve
    albedo: f32x3,       // scattering fraction
    emission: f32x3,     // radiance per unit distance
    anisotropy: f32,     // Henyey-Greenstein g in [-0.95, 0.95]
}
```

- **The engine owns:**
  - bounds and the shape (box or sphere, from the fog component);
  - the edge fade;
  - additive and subtractive blending (the order-independent `retain` rule of today);
  - lighting (sun, clusters, local shadows), integration, temporal reprojection and composition.
- **Anisotropy.** Today it is one global `g`. With materials it becomes the scattering-weighted mean of the overlapping volumes' `g` and the global medium's, computed in the same pass. Phase 2 measures the cost.
- **Resources.** The row, the engine's Perlin-Worley noise (`mat.perlin_worley(p)` and `mat.perlin_worley_detail(p)`, on the baked 33 × 1056 R8 texture), bindless textures named in parameters, and `time`.
- **Restrictions.**
  - At most 4 texture samples per evaluation (the noise counts).
  - No loops with a non-constant bound.
  - No light or shadow access: lighting stays the engine's.
  - At most 32 visible volume components per frame (today's `MAX_FOG_VOLUMES`), whatever their materials.

### 3.4 Post process

```lane
pub struct PostInput
{
    pixel: u32x2,
    uv: f32x2,
    color: f32x4,        // this point's current color at the pixel (already loaded)
    depth: f32,          // reverse-Z device depth (0 = sky)
    view_depth: f32,
    world: f32x3,        // reconstructed from depth
    time: f32,
}
pub struct PostOutput { color: f32x4 }
```

- **Resources by point** ([§10.2](#102-post-process)): the current color (loadable at any pixel and samplable, for distortion and blur), depth, and the G-buffer normal at the HDR points.
- **Pass order and output.**
  - A pass reads the previous pass's output and writes the next target.
  - Each pass has a priority, and passes at a point run in priority order.
  - The output format is the point's; a definition declares which class of point it targets (HDR or SDR).
- **Restrictions.**
  - No temporal history. That needs the extension API.
  - No resolution changes and no extra targets.
  - At most 16 samples per pixel.

### 3.5 Later domains (designed now, built later)

Each of these fits the same registry, row and diagnostic machinery without restructuring.

| Domain | Evaluation → output | Integration | Note |
|---|---|---|---|
| Decal | projected fragment → partial `SurfaceOutput` + per-channel masks | boxes rasterized after the G-buffer, blending into albedo, normal and material | the "after G-buffer" insertion point of the brief |
| Light function | light-space direction or UV → f32 | compute bake into a per-light texture tile; `compose` samples by index | no switch in lighting (§0.3, 4) |
| Sky | view direction → radiance | one fullscreen pass where depth is 0; one active sky | replaces `Lighting.sky` color |
| UI | UI fragment → color, opacity | an `eng.draw2d` pipeline per definition | |
| Particle | particle update, and later fragment → color, opacity | step kernel registered; drawing waits | 16 definitions, 32 at most |

---

## 4. Lane API

All of the following is Lane as it compiles today, except where marked **(E1)**: that is the generic stage instantiation of [§11](#11-lane-compiler-and-stdgpu-changes). The engine module is `eng.material`, imported as `mat`.

### 4.1 A volume definition (Phase 2)

```lane
// assets/shaders/mist.lane: in the project's material library
import eng.material as mat;

pub struct Mist
{
    @range(0.0, 2.0) @label("Density") density: f32 = 0.4,
    @label("Wind") wind: f32x3,
    @range(0.05, 4.0) @label("Noise scale") noise_scale: f32 = 0.6,
    @range(0.0, 1.0) @label("Erosion") erosion: f32 = 0.35,
    @color @label("Color") color: f32x3,
    @range(-0.9, 0.9) @label("Anisotropy") anisotropy: f32 = 0.35,
}

pub fn mist_defaults() -> Mist
{
    return Mist{ wind = f32x3(0.4, 0.0, 0.1), color = f32x3(0.9), .. };
}

pub spmd fn mist(input: varying mat.VolumeInput, p: uniform Mist) -> varying mat.VolumeOutput
{
    let q = input.world * p.noise_scale + p.wind * input.time;
    let noise = mat.perlin_worley(q);
    let t = clamp((noise - p.erosion) / max(1.0 - p.erosion, 0.01), 0.0, 1.0);
    let density = t * t * (3.0 - 2.0 * t);
    return {
        extinction = density * p.density,
        albedo = p.color,
        emission = f32x3(0.0),
        anisotropy = p.anisotropy,
    };
}
```

- The parameters are `uniform`: a volume's row is the same for every froxel, so a parameter costs scalar registers, not vector ones.
- `@color` is metadata, like `@range`. The engine reads it with `meta.has_attr`.
- Vector defaults come from `mist_defaults()`, because Lane field defaults are scalars only.

The library's volume dispatch, one file per project. The editor's **New volume material** command keeps it up to date; with **(E1)** it becomes a list (§4.4).

```lane
// assets/shaders/volumes.lane: every volume definition in slot order (slot 0 is the engine's)
import eng.material as mat;

pub spmd fn evaluate_volume(
    slot: uniform u32,
    row: uniform *const mat.Row,
    input: varying mat.VolumeInput,
) -> varying mat.VolumeOutput
{
    switch (slot)
    {
        case 1: { return mist(input, mat.params(Mist, row)); }
        case 2: { return torch_smoke(input, mat.params(TorchSmoke, row)); }
        default: { return mat.standard_volume(input, row); }
    }
}

// The injection stage, built into the library so it calls the cases by name. Its body is the
// engine's (fog.inject_begin, fog.inject_volume, fog.inject_light); only the dispatch is the library's.
// (abridged: the uniform parameters are fog.inject_vs's, listed in full in the real file)
pub fragment volume_inject_fs(/* fog.inject_vs's parameters */ input: mat.FullscreenVaryings)
    -> mat.FullscreenTargets
{
    var acc = mat.fog_begin(l, input);
    var v: u32 = 0;
    while (v < mat.visible_volumes(l))
    {
        let vol = volumes[v];                       // uniform: v is uniform
        let frame = mat.volume_frame(&acc, vol);    // shape, local position, edge fade
        if (any(frame.coverage > 0.0))
        {
            let row = &rows[vol.material];
            mat.fog_accumulate(&acc, vol, frame, evaluate_volume(vol.slot, row, mat.volume_input(&acc, frame)));
        }
        v += 1;
    }
    return mat.fog_light(&acc /* , lights, clusters, shadows: as fog.inject_fs */);
}
```

`mat.params(Mist, row)` reads the payload as a `Mist`. It needs one of two things, and Phase 1 verifies which:
- comptime type parameters on GPU `spmd fn`s, or
- `ptr_cast` of a device pointer in SPIR-V (E2).

### 4.2 A surface definition (Phase 4)

```lane
// assets/shaders/wet_stone.lane
import eng.material as mat;

pub struct WetStone
{
    @color @label("Tint") tint: f32x3,
    @range(0.0, 1.0) @label("Wetness") wetness: f32 = 0.5,
    @texture("srgb") @coverage @label("Albedo") albedo: mat.Texture,
    @texture("normal") @label("Normal") normal: mat.Texture,
}

pub fn wet_stone_defaults() -> WetStone
{
    return WetStone{ tint = f32x3(1.0), albedo = mat.WHITE, normal = mat.FLAT_NORMAL, .. };
}

pub spmd fn wet_stone(s: varying mat.SurfaceInput, p: varying WetStone) -> varying mat.SurfaceOutput
{
    let base = mat.sample(p.albedo, s.uv);
    var o = mat.surface(s);   // geometric normal, roughness 1, metalness 0, no emission
    o.base_color = base.xyz * p.tint;
    o.opacity = base.w;
    o.roughness = 0.8 + (0.15 - 0.8) * p.wetness;
    o.normal = mat.normal_map(s, mat.sample(p.normal, s.uv).xy, 1.0);
    return o;
}
```

- `mat.Texture` is `packed struct Texture : u32 { image: u16, sampler: u8, uv: u8 }`: a bindless image index, a sampler index and a UV-transform index into the row.
- `mat.sample` bitcasts the image and sampler as `gbuffer.lane` does today.
- The parameters are `varying`: a fragment gang may hold pixels of several objects, and `@flat material` is a varying value.

The G-buffer stage. With **(E1)** this is one line:

```lane
pub fragment wet_stone_fs = mat.surface_fs(WetStone, wet_stone);   // (E1)
```

Without it, the editor's **New surface material** command writes this stub. It is about 25 lines, because a fragment stage must repeat the vertex stage's uniform parameters:

```lane
pub fragment wet_stone_fs(
    frame: *const mat.FrameHeader,
    positions: []const u32x2,
    attrs: []const mat.VertexAttr,
    meshes: []const mat.Mesh,
    objects: []const mat.Object,
    rows: []const mat.Row,
    draw: u32,
    input: mat.GVaryings,
) -> mat.GTargets
{
    let s = mat.surface_input(frame, input, front_facing);
    let p = mat.params(WetStone, &rows[mat.row_of(input)]);   // non-uniform: see E2
    return mat.gbuffer(frame, s, wet_stone(s, p), mat.masked(draw));
}
```

### 4.3 Registration

The procgen pattern:

```lane
// assets/shaders/library.lane: built as build.dll("materials", "assets/shaders")
import std.gpu;
import eng.material as mat;

pub const BUDGETS = mat.Budgets{ surface = 16, geometry = 8, volume = 8, post = 16, .. };

@export pub fn lane_materials(r: *mat.Registry)
{
    mat.budgets(r, BUDGETS);
    mat.volume(Mist, r, "mist", mist_defaults());
    mat.volume(TorchSmoke, r, "torch_smoke", torch_smoke_defaults());
    mat.volume_dispatch(r, gpu.spirv(volume_inject_fs), gpu.stage_info(volume_inject_fs));
    mat.surface(
        WetStone,
        r,
        "wet_stone",
        wet_stone_defaults(),
        { coverage = .opaque_or_masked, geometry = "rigid" },
        gpu.spirv(wet_stone_fs),
        gpu.stage_info(wet_stone_fs),
    );
    mat.post(Heat, r, "heat_distortion", heat_defaults(), .hdr, gpu.spirv(heat_fs), gpu.stage_info(heat_fs));
}
```

`mat.surface(comptime T, ...)` walks `T` with `std.meta` at compile time, the way `pg.texture` does, and produces:

```lane
pub enum ParamKind : u8 { float, int, uint, bool, vec2, vec3, vec4, color, texture }

pub struct Param
{
    name: []const u8,     // the field's name: the stable id in files
    label: []const u8,    // @label, or the name
    category: []const u8, // @category("Surface"), or ""
    tooltip: []const u8,  // @tooltip("...")
    kind: ParamKind,
    offset: u32,          // meta.field_offset in the payload
    lo: f32, hi: f32,     // @range
    texture: TextureKind, // @texture("srgb" | "linear" | "normal")
    coverage: bool,       // @coverage
}
```

This is checked at compile time: the struct fits in 96 bytes, it has at most 8 textures, and every field kind is supported. A violation is a `static_assert` at the registration line, with the definition's name in the message.

### 4.4 With E1: the dispatch as data

```lane
pub const VOLUMES = mat.volumes(.{ Mist, mist }, .{ TorchSmoke, torch_smoke });   // (E1), sketch
pub fragment volume_inject_fs = mat.volume_inject_fs(VOLUMES);                    // (E1)
```

E1 is precisely what lets a stage be instantiated from compile-time arguments, including `spmd fn`s, which remain compile-time only, never values at run time. Until it exists, the generated `volumes.lane` above does the same job in plain Lane.

### 4.5 Runtime instances (gameplay)

```lane
let (smoke, ok) = render.create_instance(&r, mat_row_of(db, "assets/materials/torch_smoke.lmat"));
// one parameter, by its offset: the struct is known where gameplay uses it
render.set_param(&r, smoke, offset_of(TorchSmoke, density), f32(0.8));
render.set_param(&r, smoke, offset_of(TorchSmoke, color), f32x3(1.0, 0.5, 0.2));
scene.set_fog_material(&s, entity, smoke);
render.destroy_instance(&r, smoke);   // the row is free again two frames later
```

- `set_param` is generic over the value type (`comptime T`). It patches the CPU copy of the row and queues one `MaterialUpdate` per row per frame, however many parameters changed.
- Updates past the frame's 256 wait for the next frame, and the overflow count is reported.

---

## 5. Asset formats

### 5.1 `.lmat` version 2 (instances)

```json
{
  "version": 2,
  "definition": "wet_stone",
  "parent": "assets/materials/stone.lmat",
  "coverage": "masked",
  "cutoff": 0.5,
  "double_sided": false,
  "params": {
    "tint": [0.9, 0.85, 0.8],
    "wetness": 0.7,
    "albedo": { "texture": "assets/textures/stone.png", "uv": { "scale": [2, 2] } }
  }
}
```

- **`definition`** names a registered definition. Slots never appear in files.
- **`parent`** is optional and names another instance. The chain is at most 4 deep and is resolved when the file is loaded. Values not overridden come from the parent, then from the definition's defaults. **Reset to parent** removes a key.
- **`params`** are keyed by field name. Values are written in the kind's natural JSON form: number, bool, array, or `{texture, uv}`.
  - An unknown key is kept in the file and reported as **orphaned**. It is never silently dropped: a schema change can bring it back.
  - A key whose type changed is reported, and its default is used. The file keeps the old value until it is saved.
- **Header members** (`coverage`, `cutoff`, `double_sided`) are engine members shared by every surface definition.
- **Version 1 files** are instances of `standard_surface` with exactly their current meaning ([§13](#13-backward-compatibility)). Per D4, a standard instance with no parent is still written as version 1.
- **Dependencies.** The asset database records an instance's textures, its parent and its definition's library (as a `"library"` dependency). A library rebuild that changes a schema revalidates every instance of that definition.

### 5.2 Scenes

All additions are optional members, so the scene format stays at version 1:

- A scene material record gains `"definition"` and `"params"` for scene-owned instances of any definition. Records without them are standard materials, as today.
- A fog volume gains `"material": k`, an index into `assets`, which is an `.lmat` of the volume domain. A volume without it keeps its inline members, which load as a **scene-owned Standard Volume instance**. That is exactly today's look.
- The environment gains `"post": [{ "material": k, "stage": "before_tonemap", "priority": 100, "enabled": true }]`.

### 5.3 The library

- **Project build.** `project.lane` gains `build.dll("materials", "assets/shaders")`.
- **Editor.** The editor builds it through the coordinator and loads `lane-out/builds/<id>/materials/materials.dll`.
- **Player.** The player loads the same DLL from the build. Shipping uses the same file, so there is no compilation at run time.
- **No library.** A project without one has the built-ins only. Every existing project is in this state.

---

## 6. Compilation, registration and hot reload

### 6.1 Build

- The library is ordinary Lane. `lane build` compiles its stages to SPIR-V and embeds them in the DLL (about 0.7 ms per entry point, plus a 130-150 ms link).
- Nothing compiles at run time. A shipping build carries the DLL; the editor rebuilds it in the background through `lane serve` when a `.lane` file under `assets/shaders` is saved. That trigger already exists for procgen recipes (`eng/assetdb/recipes.lane`).

### 6.2 Registration at load

`lane_materials(r)` runs. The registry then checks the definitions in registration order:

1. **Domain budget.** The first `budget` definitions of a domain get slots. Any more fail with `material "x": the Surface budget is 16 and it is the 17th; raise mat.Budgets.surface (hard maximum 32) or remove a definition`.
2. **Pipeline budget.** Each definition's pipeline cost is computed from its features: surface coverage modes, a geometry program times the depth pass classes, 1 for post. The running total must fit the domain's share of [§7](#7-budgets-and-the-pipeline-formula).
3. **Schema.** It must fit 96 bytes and 8 textures, use known kinds, and declare at most one `@coverage`.
4. **Cost limits.** The registry scans each definition's SPIR-V for instruction counts, image samples and loops ([§7.4](#74-per-shader-cost-limits)).
5. **Pipelines.** Its pipelines are created. A failure here is reported with the Vulkan message and the slot falls back.

**Fallback per domain:**
- A surface instance of a failed or missing definition renders as Standard with a magenta and black checker (a debug texture the renderer owns), so it is visible but safe.
- A volume falls back to its Standard Volume parameters if it has inline ones, and is skipped otherwise.
- A post pass is skipped.

Each fallback is listed in the diagnostics panel with its reason.

### 6.3 Slot lifetime

- **Assignment.** A slot is assigned at the definition's first registration in a session. The same name keeps its slot across reloads.
- **Removal.** A definition missing from a new build is **retired**. Its instances fall back, and its slot is freed once no instance row references it and the frames in flight have retired (the existing frame-slot fences).
- **Reuse.** A freed slot is reused lowest-first. Slots never appear in files, so reuse cannot corrupt content.

### 6.4 Hot reload

1. **Save.** A `.lane` file is saved, the coordinator builds the library and snapshots it, and the editor sees a new `current.json`. This is the same polling `build_status.lane` does.
2. **Failed build.** The old library and pipelines stay. The coordinator's JSON diagnostics (file, line, column, code, message) go to the shader diagnostics panel and the log. Nothing on screen changes.
3. **Successful build.** The editor loads the new DLL **beside** the old one. Its registry is built into a staging registry and checked in full: budgets, pipelines, schemas.
   - All new pipelines are created before anything is swapped.
   - If any check or any creation fails, the staging registry is thrown away, the old one stays, and the errors are reported. This is **last-known-good**.
4. **Swap.** At the next frame boundary (`begin_frame`), each slot's pipelines are replaced. The old ones go on a deferred-destroy list keyed by the frame slot's fence.
   - The old DLL is closed after the registry has copied the strings and defaults it needs.
   - The swap is bounded: at most one full library's pipelines exist twice at the same time. That fits the 512 cap ([§7.3](#73-the-pipeline-formula)).
5. **Schema migration.** Fields are matched by name.
   - Same name and kind: the override is kept and moved to its new offset.
   - Kind changed: the default is used and the instance is reported.
   - Removed: the value stays orphaned in the file.
   - New field: the default.
   - Every affected row is rewritten through row updates, capped at 256 per frame and drained over frames.
6. **Play mode.** The same swap happens in Play. Parameters are untouched, and runtime instances keep their overrides by the same migration.

Hot reload cannot get around a budget: steps 3 and 4 run the same checks as a load.

### 6.5 Caches

- **SPIR-V.** Compiled SPIR-V lives in the DLL; the coordinator's content hashes skip unchanged builds.
- **Pipeline cache** (std.gpu E4). A `VkPipelineCache` saved to `lane-out/cache/pipelines.bin`, keyed by the device and driver UUID, makes editor start and reload pipeline creation incremental.
- **Shader modules** (E4). Dedup by SPIR-V hash, so the stage that 2 × S surface pipelines share is created once per creation batch.

---

## 7. Budgets and the pipeline formula

### 7.1 Definitions

| Symbol | Meaning | Default | Hard max |
|---|---|---:|---:|
| E | engine pipelines that never depend on a material | 41 | fixed |
| S | surface definitions (incl. Standard) | 16 | 32 |
| m_s | coverage modes of definition s (1 opaque, 2 opaque + masked) | ≤ 2 | 2 |
| G | geometry programs (incl. rigid, rigid_masked) | 8 | 16 |
| D | depth pass classes: sun cascade, local atlas, (editor) picking ids | 2 (+1) | 3 |
| V | volume definitions (incl. Standard) | 8 | 16 |
| Q | post-process definitions | 16 | 32 |

E is eng.render's 49 pipelines less the 8 that become material pipelines: gbuffer ×2, shadow ×2, local shadow ×2, ids, fog_inject. It counts every optional engine feature (stochastic lighting, fog integration and apply, the three compose shadow modes, AA modes, editor grid and selection). A given frame creates fewer; Sponza creates 27 of them.

### 7.2 Every engine variant axis

| Axis | Where it exists today | Contribution to material pipelines |
|---|---|---|
| Coverage: opaque, masked (two-sided rides on masked) | G-buffer, cascades, local atlas | ×m_s ≤ 2 in G-buffer only; in depth passes it is part of the geometry program |
| Pass: G-buffer, cascade depth, local atlas depth, picking ids | 4 passes draw objects | G-buffer: per surface definition. The rest: per geometry program, not per surface |
| Sun shadow mode (hard, pcf, pcss) | compose, 3 variants | 0: compose is material-independent |
| Stochastic lighting | compose split variants, 4 passes | 0 |
| Fog on or off, volumes | inject | volume: 1 + [V > 1], not per definition × anything |
| AO, bloom, AA modes, debug views | engine passes | 0 |
| Motion vectors | always in the G-buffer (target 3) | 0 (one G-buffer layout) |
| Vertex format | one: quantized positions + 8 B attributes, vertex pulling | ×1 |
| Skinning | none today | will be a geometry program: counted in G |
| MSAA | none | ×1 |
| Texture availability | bindless with white and flat fallbacks | ×1 |
| Quality settings | none per material | ×1. A quality level that needs different code is another definition, which counts against the budget |
| Editor picking | `ids` pass | +G (editor builds only) |
| Depth formats (d32 view, d16 atlases) | per pass | already per pass class |
| Debug modes | `eng.render.debug`, own pipelines | 0 |

There is no Cartesian product left. Surface definitions multiply only by their own coverage modes (≤ 2), and every depth-like pass multiplies only by geometry programs.

### 7.3 The pipeline formula

```
P_material = Σ_s m_s  +  G · D  +  (1 + [V > 1])  +  Q
           ≤ 2S + G·D + 2 + Q

P_total    = E + P_material   ≤ std.gpu max_pipelines (512)
```

| Configuration | Σ m_s | G·D | Volume | Q | P_material | P_total |
|---|---:|---:|---:|---:|---:|---:|
| Sponza today (measured: 33 created, 36 with fog) | 2 | 2·2 = 4 | (1 with fog) | 0 | 6 (7) | 33 (36) |
| Sponza after Phase 1, built-ins only | 2 | 4 | (1) | 0 | 6 (7) | 33 (36): unchanged |
| Defaults, editor (D = 3) | 32 | 24 | 2 | 16 | **74** | **115** |
| Hard maxima, editor | 64 | 48 | 2 | 32 | **146** | **187** |
| Hard maxima during a full hot reload (old + new) | | | | | 292 | 333 ≤ 512 |

- **Shader modules.** Today std.gpu makes 1 to 2 `VkShaderModule`s per pipeline and destroys them after creation. Sponza: 53 created and 53 destroyed, 0 live. The meaningful measure is **unique SPIR-V entry points**: S fragment stages, plus up to 4 per custom geometry program, plus V cases folded into 1 inject stage, plus Q. The diagnostics panel reports it.
- **Indirect draws and pipeline binds per frame.**

  ```
  MDI = |B_view|  +  4·|B_geo|  +  |B_geo|  (+ |B_geo| in the editor)
  ```

  - `B_view` is the resident (surface definition, coverage) pairs, at most 2S = 32 (64).
  - `B_geo` is the resident geometry programs, at most G = 8 (16).
  - Worst case: 32 + 40 = 72 (editor 80) with defaults; 64 + 80 = 144 (editor 160) at hard maxima.
  - Sponza: 2 + 8 + 2 = **12, as measured today**.
  - Each is one bind, one push and one indirect draw: under 0.1 ms of CPU at the worst case.

### 7.4 Per-shader cost limits

These are checked at registration from SPIR-V, with no driver involved. Over a soft limit gives a warning; over a hard limit is a refusal.

| Domain | Image samples (soft / hard) | Instructions (soft / hard) | Loops |
|---|---|---|---|
| Surface `evaluate` | 12 / 24 | 600 / 2000 | constant trip count only |
| Volume `evaluate` | 4 / 8 | 200 / 600 | constant trip count only |
| Post | 16 / 32 | 600 / 2000 | constant trip count only |

- "Instructions" counts SPIR-V instructions in the function and its callees. It is a proxy, and it is reported as one.
- **Register counts** come from `VK_KHR_pipeline_executable_properties` where the driver offers it (E5). The panel shows VGPRs and occupancy per pipeline, and the soft limits move to registers once that works.

### 7.5 Memory limits

| What | Budget |
|---|---|
| Material table | 128 B × 16,384 = 2 MiB (hard 65,536 = 8 MiB) |
| Row-to-bucket table | 1 B × rows: 16 KiB (64 KiB) |
| Per-view bucket ranges | 64 × 8 B × 5 views = 2.5 KiB per frame slot |
| Culling blocks per bucket | 4096 blocks × resident buckets × 4 B: 2 buckets 32 KiB; worst 64 + 4·16 = 2 MiB |
| Material updates | 256 × 132 B = 33 KiB per frame slot (was 26 KiB) |
| Post-process scratch | per used color space, the window size: HDR alt (4 B/px, b10g11r11; 8 with rgba16f) and SDR alt (4 B/px). 1080p 16.6 MB, 4K 66 MB when both are used; 0 when no pass is active |
| Persistent material history | 0 |
| Fog | unchanged (47.5 MiB at the grid cap). FogVolume upload shrinks from 112 B to 80 B per volume |

---

## 8. GPU data and memory

### 8.1 The row

```lane
pub const ROW_BYTES: u32 = 128;
pub const PAYLOAD: u32 = 96;

pub enum Domain : u3 { surface, volume, post, decal, light_function, sky, ui, _reserved }
pub enum Coverage : u2 { opaque, masked }

pub packed struct RowInfo : u32
{
    slot: u5,          // the definition's slot in its domain (hard max 32)
    domain: u3,
    coverage: u2,
    two_sided: u1,
    geometry: u4,      // geometry program (hard max 16)
    live: u1,          // 0: a free row, drawn as the domain's fallback
    cutoff: u8,        // alpha cutoff × 255 (masked)
    _: u8,
}

pub struct Header   // 32 bytes
{
    info: RowInfo,
    coverage_map: u16,   // bindless image of the @coverage texture (0: none)
    coverage_sampler: u8,
    coverage_channel: u8,
    coverage_uv: MapUV,  // 12 B: the @coverage texture's UV transform (rotation included)
    revision: u32,       // the definition's schema revision, for reload checks
    object_data: u32,    // reserved for D2 (per-object data offset), 0 today
    _pad: u32,
}

pub struct Row      // 128 bytes
{
    header: Header,
    payload: [24]u32,    // the parameter struct's bytes; read as T through mat.params(T, row)
}
```

- **Standard Surface's payload is today's `data.Material`, unchanged** (96 B). The G-buffer shader's math does not change; its table offset moves by 32 bytes.
- **Standard Volume's payload** is the noise and medium members of today's `FogVolume`: albedo, emission, strength, frequency, erosion, wind, turbulence. That is 13 floats, 52 B.
- `ObjectRefs.material` grows from u12 to u16 (`mesh: u12, material: u16, visible: u1, _: u3`), so 65,536 rows are addressable. `Object` stays 32 B.

### 8.2 Updates

- `MaterialUpdate { row: u32, data: Row }` is 132 B, and there are 256 per frame slot, as now.
- `apply_updates` scatters them, and also writes the row's bucket byte into `material_bucket[row]`.
- An edit is one row, whatever changed. CPU cost scales with the instances changed, not with their users.
- Frames in flight: the CPU keeps the authoritative copy of each row. A row edited twice in one frame is queued once (a dirty bit per row), and the upload belongs to the frame slot.

### 8.3 Fog volumes

```lane
pub struct FogVolume   // 80 bytes (was 112)
{
    center: f32x4,     // xyz world position, w signed density scale (negative: subtract)
    axis_x: f32x4,     // inverse-scaled local axes; w: sphere flag, edge width, unused
    axis_y: f32x4,
    axis_z: f32x4,
    material: u32,     // the instance's row
    slot: u32,         // its definition's slot (0: Standard Volume), copied so the loop reads one cache line
    _pad: u32x2,
}
```

### 8.4 Totals against today (default budgets)

| | Today | Proposed | Change |
|---|---:|---:|---:|
| Material table | 384 KiB (4096 × 96 B) | 2 MiB (16,384 × 128 B) | +1.6 MiB |
| Culling blocks (view + 4 cascades, Sponza) | 320 KiB | 5 × 32 KiB = 160 KiB (2 buckets replace u32x4 per block; LOD statistics move to a per-block u32x4 only in the view) | ≈ 0 |
| Draw lists | 20 MiB + 4 × 5 MiB | unchanged (partitioned, not grown) | 0 |
| Upload per frame slot | header + 26 KiB materials + ... | + 7 KiB materials, + 2.5 KiB bucket ranges, - 1 KiB fog | ≈ +8.5 KiB |
| Post scratch | 0 | 0 until a pass is active | 0 |

---

## 9. GPU-driven batching

### 9.1 Buckets

- **View bucket** (G-buffer): `slot · 2 + coverage`, giving at most 64. Today's Sponza resolves to 2: Standard opaque and Standard masked.
- **Depth bucket** (cascades, local atlas, picking): `geometry`, at most 16. A custom surface with rigid geometry lands in the Standard depth buckets.
- **Row-to-bucket table.** The CPU knows each row's two buckets. It writes them into `material_bucket[row]` (a `u8` pair, packed with the view bucket and the depth bucket) whenever a row is written, and `cull` gathers one byte per visible object. (Phase 1 has no table yet: `data.bucket_of` reads the coverage from the `data.Material` row's params and flags words, two gathers per live object.)

### 9.2 Region sizes (no readback)

**Changed in Phase 1.** This section first proposed sizing each bucket's region from per-bucket object counts kept by the CPU. That does not work in this engine: `eng.world`'s sync and the Arena sample write whole object rows (material included) from SPMD code straight into the write-combined upload (`render.reserve_updates`), so the renderer never sees which material an object has. What Phase 1 does instead:

- **Equal regions.** A pass's draw list (2^20 draws for the view, 2^18 per cascade, 2^20 for the local atlas: unchanged sizes) is split into `buckets` equal regions; bucket b's starts at `b × capacity`, with `capacity = list size / buckets`. The CPU knows both numbers (`FrameHeader.buckets`, `bucket_capacity`), so it records each bucket's `draw_indexed_indirect_count` without reading anything back.
- **What it costs.** No memory: the lists are partitioned, not grown. A bucket whose visible objects exceed its region drops the rest, as a cascade's list always has past `MAX_SHADOW_DRAWS`; with two buckets that is 2^19 visible objects in the view, 2^17 per cascade.
- **Which buckets exist.** The CPU knows the material rows (they all go through `add_materials`, `set_material` and `add_asset`), so it knows which buckets *can* be resident; Phase 1 has 1 (no masked material loaded) or 2.
- **Later.** With custom definitions (Phase 4), the bucket count becomes the registered (definition, coverage) pairs rather than the resident ones, and regions stay equal. If a real scene fills a region, the fallback is the stats the GPU already writes (per-bucket totals two frames late) to resize regions, with the drop counted in diagnostics, never a stall.

### 9.3 Kernels

| Kernel | Today | Proposed |
|---|---|---|
| `cull` | per object: frustum, LOD → `drawn`; per block: visible count per LOD (`u32x4`) | + gather `material_bucket[refs.material]` (1 B); `drawn` gains the bucket (`Drawn` has 17 spare bits); per block: visible count per **resident** bucket (bucket → resident index from the header) |
| `scan_blocks` | one workgroup: prefix over 4096 blocks | prefix over 4096 blocks × R resident buckets; per bucket count → `count[r]`; LOD statistics as before |
| `build_draws` | rank in block → `draws[offset + rank]` | rank among the block's lanes **of the same bucket** (a `prefix_add` per distinct bucket in the gang: one pass of the usual case, at most R) → `draws[region[b].first + block_offset[b] + rank]` |
| record | one MDI (two when masked) per pass | one MDI per resident bucket: `draw_indexed_indirect_count(draws at region[b].first, count at 4·r, max region[b].capacity)` |

- **Determinism.** Draws keep object order within each bucket, exactly as today.
- **Scan cost.** With R = 2 the scan reads twice the elements it reads today (8,192). At R = 8 it reads 32,768 in one workgroup. The acceptance limit is in [§15](#15-plan-and-acceptance-criteria). If the scan goes over it, build becomes a per-bucket atomic append (alternative E in [§2.2](#22-surface-alternatives-considered)).
- **Masked double drawing goes away.** Each object is in exactly one bucket, so its vertices are processed once per pass. Today Sponza's vertex work in the G-buffer, 4 cascades and the local atlas is doubled.
- **Vertex stage.** `draw` (DRAW_ALL, DRAW_OPAQUE, DRAW_MASKED) and `skips()`/`outside_clip()` are removed. The push block loses nothing it needs, and `draw` becomes the bucket's coverage mode.

### 9.4 Depth passes for custom geometry

- A custom geometry program's depth stages are generated the same way as the surface stub: the engine's depth vertex stage with `deform` called, and the coverage fragment stage with `coverage` called.
- Opaque rigid programs never have a fragment stage that discards, so early-Z and hardware depth stay as they are today.

### 9.5 Picking

- The ids pass draws per geometry program too. So alpha-tested leaves become unpickable where they are cut out, which fixes today's behavior, and deformed meshes pick where they are drawn.
- The cost is +1 pipeline in the editor (`ids` masked).

---

## 10. Frame graph integration

### 10.1 Volume

- **No new passes.** `fog_inject` binds either the built-in pipeline or the library's `volume_inject_fs`. The choice is made per frame on the CPU: are any visible volumes' slots non-zero? The pass, its resources and its barriers are unchanged.
- **Recommended in Phase 2, measured before and after: move the injection to a compute kernel.** Kernels get real varying branches (SIMT), so the coverage test skips a volume's noise for froxels outside it. Today the stage is predicated and every froxel pays for every volume.
  - The pass writes `fog_history` through binding 1 (storage images) instead of as a color target.
  - It is listed only if the 7900 XTX measurement shows a gain with 3 or more volumes.

### 10.2 Post process

Four points:

| Point | Where in today's list | Color | Format | Depth | Normals | Motion | History |
|---|---|---|---|---|---|---|---|
| `after_lighting` | after `compose` and stochastic resolve, before `fog_apply` | linear HDR, exposed, no fog | b10g11r11 (or rgba16f) | yes | yes (G-buffer) | yes | no |
| `before_tonemap` | after `fog_apply`, before `bloom_down` | linear HDR with fog | as above | yes | yes | yes | no |
| `after_tonemap` | after `tonemap`, before `smaa_edges` | perceptual sRGB, SDR, 0-1 | rgba8_unorm | yes | no | yes | no (TAA follows) |
| `before_ui` | after `taa` / `fxaa` / `display`, before `overlay` | display sRGB, final | the output's format (bgra8_srgb in a window, the lit image's headless) | yes | no | no | no |

- **Ping-pong.**
  - Each color space has one alternate target, created on first use at window size: `hdr_alt` (HDR format) and `sdr_alt` (rgba8).
  - A chain of n passes alternates between the point's target and its alt. `frame.build` knows n, so it knows which one holds the result, and the passes after the point read that one.
  - For an odd n, the last pass writes back to the point's own target. That costs no copy and no extra pass: the chain's last pass writes the original target, reading the alt.
  - So 0 passes cost nothing, and any n costs n fullscreen passes, with no copies.
- **`before_ui`.**
  - The swapchain image cannot be sampled, so the AA output is redirected to `sdr_alt` when a `before_ui` chain is active, and the last pass writes the swapchain.
  - There is no extra target beyond `sdr_alt`.
- **Graph changes.**
  - `Res` gains `hdr_alt` and `sdr_alt`. That makes 62 of 64, so `MAX_RESOURCES` is raised to 96.
  - `Pass` gains `post`, with `arg` set to the chain index (0..15), the same way cascades use `arg`. Each pass gets its own barriers and its own timestamp, `post k`, shown in the GPU profiler by its definition's name.
  - `Config` gains the chain lengths per point. A change rebakes the graph as other settings do, without an idle wait.
- **Push constants.** The block holds the header, the inputs at this point (color, depth, normal) and the row: about 40 B.
- **Execution budget.**
  - At most 4 passes per point and 8 in all. Each listed pass counts, even when the same instance is listed again.
  - A disabled pass costs nothing.
  - Over the budget, the lowest-priority passes are dropped and listed in diagnostics.

### 10.3 Advanced extension API (not materials)

The brief asks for this to stay separate, and it does. It is a sketch only, and is not part of Phases 1-4.

- `render.add_extension(&r, ext.Desc{ passes, resources, record })` would let engine code:
  - declare its own `graph.PassDesc`s and resources (buffers, images, histories), placed relative to named passes;
  - and record its own commands.
- It uses the same `graph.bake` barrier derivation.
- It has its own budget: pipelines from the 512 cap, plus declared memory.
- It is not reachable from material code.

---

## 11. Lane compiler and std.gpu changes

Nothing is needed for Phases 1-3 that Lane cannot do today, except what Phase 1 verifies. The extensions below remove boilerplate or give measurements.

| # | Change | Why | Size | Needed by |
|---|---|---|---|---|
| E1 | **Generic stage instantiation**: `pub fragment name = generic_stage(T, f, ...);` where `generic_stage` is a stage template with `comptime` type and `comptime` `spmd fn` parameters. Instantiated once, like a generic `fn`; function arguments are compile-time only (no function values at run time) | removes the ~25-line stub per surface definition and the hand-kept volume switch; keeps one definition of the stage interface | medium: front end (stage templates, comptime fn arguments) plus monomorphization that exists | Phase 4 (D5) |
| E2 | ~~`ptr_cast` of a device pointer, or comptime types on GPU `spmd fn`s~~ **Not needed** (Phase 1 spike): both work. A uniform row reads as `slice(ptr_cast(P, &rows[i].payload), 1)[0]` in a generic `spmd fn params(comptime P: type, ...)`; a per-lane row through a definition's own row struct (`struct MistRow { header: Header, params: Mist, _pad: [96 - size_of(Mist)]u8 }`) and `gather(slice(ptr_cast(MistRow, rows.ptr), len(rows)), i)`. Both pass `spirv-val`. **Found instead:** a `static_assert` inside a GPU `spmd fn` emits invalid SPIR-V (`spirv-val`: "Type Id is 0"); a Lane bug to fix, worked around by asserting on the host | — | — | Phase 1, done |
| E3 | Vector field defaults (`tint: f32x3 = f32x3(1.0)`) | defaults in the struct, as `@range` is; drops `*_defaults()` functions | small | nice to have |
| E4 | std.gpu: `VkPipelineCache` (create, load, save) and shader-module dedup by SPIR-V hash within a creation batch | editor start and reload pipeline time; listed under std.gpu's "Not yet" | small | Phase 2 |
| E5 | std.gpu: pipeline statistics via `VK_KHR_pipeline_executable_properties` (register counts, spills) | budget register pressure with real numbers, in diagnostics | small | Phase 2 |
| E6 | Coordinator: per-entry-point SPIR-V cache (its README notes coordinated builds re-emit shaders) | faster library rebuilds once libraries hold dozens of stages | medium | later |

Not proposed:
- A shader language or a `@material` declaration attribute. Field attributes plus a registration call are enough.
- Specialization constants. Comptime covers them.
- Runtime reflection. The registry copies compile-time reflection into tables, as components and procgen do.

---

## 12. Editor

| Area | What |
|---|---|
| Content Browser | the library's definitions as entries under **Material definitions** (domain icon, slot, instance count); **New material instance** from a definition; **New surface / volume / post material** writes a `.lane` template and its registration line, then builds |
| Details viewer | instance editing **generated from the schema**: one control per `Param` (drag for floats, toggles, color pickers for `@color`, texture slots with UV overrides for textures), grouped by `@category`, `@tooltip` on hover, a reset-to-parent button per overridden parameter, and the parent picker. Standard Surface keeps today's layout through the same generated path (its schema has categories matching today's headers) |
| Undo | a new `material_params` action, `{asset or row, offset, size ≤ 16, before, after}`, coalescing drags as procgen sliders do. `.lmat` edits gain undo, which they lack today |
| Inspector | the renderable's material: definition and instance with **Edit in Details**; fog volumes gain a **Material** field accepting volume instances (empty means the inline Standard Volume parameters, as today) |
| Render Settings | **Post Processing** gains the chain per point: add, remove, reorder, enable, priority, instance |
| Thumbnails and preview | the thumbnail renderer (its own headless renderer) gets the library's pipelines; surfaces on a sphere as today, volumes in a box against a lit backdrop, post on a fixed test image |
| Shader diagnostics panel (new dock) | per domain: slots used / budget / hard max, definitions with their slot, instance count, pipelines, unique SPIR-V entries, sample and instruction counts (registers with E5), last build time and result; totals: pipelines (material / engine / limit 512), indirect draws per frame, resident buckets, GPU parameter memory, update overflow, active post passes per point; errors: build diagnostics (click to open the file at the line), budget refusals, fallbacks and orphaned parameters |
| Tools (MCP) | `write_material` gains `definition` and `params` (one schema-checked object); new `list_material_definitions`, `material_diagnostics`; `set_material` accepts any surface instance; `set_component` sets a fog volume's material |
| Play | parameters edited during Play apply at once (row updates); library reloads apply at the next frame boundary ([§6.4](#64-hot-reload)) |

---

## 13. Backward compatibility

- **`.lmat` version 1.** These files load as instances of `standard_surface`, with the same values. `material_factors` becomes Standard Surface's payload writer, so their pixels are unchanged. They are written as version 1 again (D4), and tools that write them keep working.
- **`.lscene` version 1.** It is unchanged. Every addition is an optional member.
  - Scene materials without `definition` are standard.
  - Fog volumes without `material` keep their inline members as a scene-owned Standard Volume instance.
  - An environment without `post` has no passes.
- **Glossy, cutout and two-sided content.** It maps to coverage `masked` and `two_sided` in the header, so Sponza's leaves take the masked bucket.
- **The renderer's host API.**
  - `render.add_materials` and `set_material` keep taking `data.Material`: the renderer wraps it in a Standard header.
  - `data.Material` stays 96 B.
  - Existing samples (`gbuffer`, `model`, `lights`, `culling`, `sponza`) need no changes. Their output is checked against shots ([§15](#15-plan-and-acceptance-criteria)).
- **The asset database's 512-row pool.** It grows into the table (16,384). Generated `-m<k>.lmat` files from models are standard instances.
- **The player.** It still ignores `.lmat` today (`docs/gameplay.md:265`). Loading instances and the library in the player is part of Phase 2, so the game build matches the editor.

---

## 14. Risks and performance

| # | Risk | Effect | Mitigation and measurement |
|---|---|---|---|
| R1 | ~~A uniform `switch` in a fragment stage is lowered predicated after all~~ | | **Retired** (Phase 1 spike): a `switch` on a uniform slot inside a fragment stage's volume loop compiles to `OpSelectionMerge` + `OpBranchConditional`, each case a call of its own function only |
| R2 | ~~`mat.params(T, row)` not expressible~~ | | **Retired** (Phase 1 spike, E2) |
| R3 | Scan cost grows with resident buckets | culling time | budget: ≤ +20 µs at Sponza (R = 2), ≤ +50 µs with 1M objects and R = 8; else per-bucket atomic append |
| R4 | Per-bucket MDI with many empty or tiny buckets | command processor time | resident-only recording; a bucket with no visible draws costs one empty indirect draw (≈1-2 µs GPU) |
| R5 | Register pressure of the volume switch | fog lighting occupancy | built-in-only pipeline when no custom volume is visible; sample limits; E5 reports VGPRs |
| R6 | Animated geometry programs dirty local shadows every frame | local atlas redraw budget | shown in diagnostics; such objects count against `local_shadow_budget` as moving lights do |
| R7 | Hot reload spikes (pipeline creation on the main thread) | editor frame hitch of tens of ms | create in the staging step over several frames; E4's pipeline cache |
| R8 | Push-constant room: G-buffer block 108 of 128 B | no room for more uniform inputs | `draw` turns into the coverage mode (same 4 B); new per-frame values go in `FrameHeader`, not push constants |
| R9 | `graph.MAX_RESOURCES` and `MAX_BARRIERS` | post targets need room | raise resources to 96; barriers are 160 (the PDB size limit that once capped them is fixed in Lane `8d4fe5c`) |
| R10 | Fragment-stage derivatives in user code under predication | defined (Lane keeps every lane running) | nothing to do; documented in the authoring guide |
| R11 | The x86 back end's known bugs with local arrays in kernels (shared notes) | CPU fallbacks of material code | material code is GPU only; `lane test` of materials runs in the interpreter, which is correct |

Performance expectations to verify:
- **Standard-only scenes.**
  - Sponza has 2 view buckets and 2 depth buckets, so it records the same 12 indirect draws and the same 33 pipelines as today. Each draw processes half the vertices it does today.
  - Expected: G-buffer and shadow pass times lower, by up to the vertex share of those passes; everything else unchanged.
- **Custom surfaces.**
  - Each resident custom definition adds 1 to 2 pipeline binds and indirect draws to the G-buffer pass, and nothing elsewhere unless it has its own geometry program.
  - Fragment cost is the definition's own, with no uber-shader tax on the others.

---

## 15. Plan and acceptance criteria

All GPU numbers are `samples/sponza --bench` (and `--4k`) medians and p95 on the 7900 XTX, 120 warm-up frames and one 2,880-frame loop, compared to [§16](#16-appendix-baseline-measurements). Pipeline and command counts come from the API-dump method in §16. Every phase also requires:
- Vulkan validation with synchronization checks: 0 messages (sample headless, sample in a window, editor).
- `lane test` of the touched directories.
- Shots of Sponza bookmarks 0-5 compared to the baseline.

### Phase 1: foundations and bucketed draws (built-ins only)

The work:
- `eng/material`:
  - `Row`, `Header`, `Param` and schema reflection;
  - the registry with built-in slots (Standard Surface, Standard Volume), budgets, and the pipeline accounting of §7;
  - diagnostics data.
- The 128 B material table, u16 material refs, and `material_bucket`.
- Bucketed `cull`, `scan_blocks` and `build_draws`; per-bucket recording in the G-buffer, cascades, local atlas and ids. The double draw and `outside_clip` are removed.
- `.lmat` v1 reads as Standard instances (no file changes).
- Spikes: E2 or comptime types on GPU `spmd fn`s, and R1's SPIR-V check.

Acceptance:
- Sponza shots match the baseline within 1/255 per channel at every bookmark. Leaves, cutouts and two-sided surfaces are unchanged.
- The same 33 pipelines (36 with fog) and 12 indirect draws per frame as the baseline.
- GPU frame median ≤ baseline at 1080p and 4K; G-buffer + sun shadows + local shadows medians ≤ baseline.
- cull + scan + build ≤ baseline + 0.02 ms; CPU frame ≤ baseline + 0.02 ms.
- `samples/culling --bench --objects 1048576`: cull + scan + build ≤ baseline + 0.05 ms with 8 resident buckets (a test mode that assigns 8 slots round-robin).
- A unit test for the pipeline formula: the registry's count equals the formula for random feature sets.

### Phase 1 results

Done: bucketed culling and recording (`eng/render`), the `eng.material` module (rows, schemas,
the registry, the pipeline formula; `eng/material/README.md`), and both spikes. Moved to the
start of Phase 2, where the first non-standard definition needs them: the 128-byte material
table, u16 material references and `.lmat` files read as Standard Surface instances. Phase 1's
renderer change needed none of them, and they touch every writer of object rows.

Changed in the design on the way:
- **Regions are equal, not sized from object counts** ([§9.2](#92-region-sizes-no-readback)):
  the renderer cannot know objects' materials.
- **E2 is not needed**; a Lane bug was found instead: `static_assert` in a GPU `spmd fn`
  ([§11](#11-lane-compiler-and-stdgpu-changes)).
- **R1 is retired**: a uniform `switch` in a fragment stage branches.
- **Culling workgroups past the live rows return at once**, and the scan stops before them.
  Without that, the per-bucket work over the full 4096-block table made culling 20-50 µs
  slower; with it, culling is faster than before.

Acceptance, Sponza `--bench`, RX 7900 XTX, medians of two runs each, interleaved with a
baseline built from `origin/main` at `f790055` (ms):

| | 1080p before | 1080p after | 4K before | 4K after |
|---|---:|---:|---:|---:|
| **GPU frame** | **3.812** | **3.488** | **9.915** | **9.750** |
| culling (view) | 0.037 | 0.017 | 0.039 | 0.018 |
| sun shadow culling | 0.102 | 0.032 | 0.114 | 0.034 |
| G-buffer | 0.178 | 0.170 | 0.633 | 0.631 |
| sun shadows (cascades, PCSS) | 1.290 | 1.339 | 2.402 | 2.434 |
| local shadows (select, cull, atlas) | 0.298 | 0.235 | 0.662 | 0.251 |
| CPU frame | 0.192 | 0.198 | 0.270 | 0.274 |

- **Shots.** Bookmarks 0-5 are **bit-identical** to the baseline's. Within each bucket, draws keep object order.
- **Pipelines and commands.** Both are unchanged: 33 pipelines (53 shader modules), and per frame 12 indirect-count draws, 47 binds and 25 dispatches (API dump).
- **Sun shadows.** The cascade pass group is 0.03-0.05 ms slower. Cascade culling plus drawing together are 0.02 ms faster, and the passes' timestamps include waits on what ran before them.
- **CPU frame.** +0.006 / +0.004 ms, within the +0.02 limit.
- **Validation.** Vulkan validation with synchronization checks reports 0 messages:
  - Sponza headless at 1080p, and at 4K with `--fog --mist`;
  - `samples/lights` with 50 local shadows;
  - `samples/culling` with 100,000 objects;
  - the editor on the Sponza project for 300 frames.
- **Tests.**
  - `lane test` passes for `eng/render` (68), `eng/render/frame`, `eng/render/data`, `eng/render/shaders/{culling,local_shadows,deferred}` and `eng/material` (8, including the formula against 200 random sets).
  - Culling also passes `--native` and `--gpu`.
  - `local_shadows --gpu` fails 6 tests the same way before and after: the tests pass a stack header the GPU cannot see.
- **Not measured yet.** The 1M-object, 8-bucket culling limit. Only 2 buckets exist until custom definitions do, so it moves to Phase 4.

### Phase 2: volume materials and the library

The work:
- The library DLL: build, load and reload through the coordinator, with last-known-good, slot lifetime, schema migration and deferred destruction.
- Volume definitions; Standard Volume as slot 0 (today's noise fog); fog components with a material; the generated `volumes.lane`; the two inject pipelines.
- An optional compute injection (§10.1).
- Editor: generated instance controls with undo, the Inspector fog material, and the diagnostics panel.
- Player: the library and instances.
- E4 and E5 in std.gpu.

Acceptance:
- `--fog --mist` shots match the baseline (Standard Volume ≡ today's look).
- Fog lighting median ≤ baseline (0.568 ms at 1080p with 3 animated volumes) when no custom volume is visible, with the library registering 8 volume definitions.
- With 1, 4 and 8 distinct custom volume definitions visible and 4 overlapping volumes: fog lighting reported per count. With the cost limits, a custom volume should cost ≤ 1.5× a Standard noise volume.
- Hot reload:
  - an edit to `mist` shows within 1 s of saving (build + load + swap; measured);
  - a broken edit leaves the frame unchanged and lists the compiler's error with file and line;
  - 100 reloads in a row leave pipeline and slot counts unchanged (no leaks), checked by API dump and the registry's counters.
- Budget exhaustion: a 9th volume definition is refused with the documented message, and its instances render as Standard Volume.
- Parameter edits (UI and runtime) cause 0 pipeline creations (API dump).

### Phase 2 progress

Done:
- **The Volume domain end to end.** The fog injection is built from reusable steps; the built-in frame is bit-identical. The renderer runs a library's injection stage in frames with a volume material.
- **Material libraries.** `build.dll("materials", ...)` with `lane_materials`, loaded from the coordinator's working build. A rebuilt library hot-reloads within a second, and each definition keeps its slot. A refused library leaves the loaded one running and says why once. A replaced pipeline is destroyed once no frame in flight uses it.
- **`samples/materials`**, with seven volume materials, and Sponza's `--materials`, `--custom N` and `--standard N`.

Changed in the design:
- **Volume instances have no GPU table.** Each frame's fog volume records carry their instance's 96 parameter bytes. There are at most 32 volumes a frame, and the injection's push constants (120 of 128 bytes) have no room for another table.
- **Cases are explicit.** The library's stage switches on a *case* that each `material.volume` call names, not on the registry's slot. Slots must stay stable across reloads; a `switch` needs compile-time case values.
- **The 128-byte surface table, u16 material references and `.lmat` files as Standard Surface instances move to Phase 4**, where surfaces first need them.

Measured, Sponza `--bench --fog`, 1080p, RX 7900 XTX, fog lighting median (ms). The three base volumes are Sponza's `--volumes`; "+N" adds N overlapping courtyard boxes:

| Volumes | Standard Volume | Custom materials |
|---|---:|---:|
| 3 (no library) | 0.564 | 0.564 (library loaded, none in view: the built-in pipeline) |
| 3 + 1 | 0.578 | 0.547 |
| 3 + 4 | 0.622 | 0.564 |
| 3 + 7 | 0.669 | 0.579 |

- **Custom volumes cost less than the same boxes as Standard Volume.** The library's stage skips a volume when no froxel of the gang is inside it (`any`), while the built-in stage's predicated loop evaluates every volume's noise for every froxel.
- **A follow-up:** the same skip in the built-in loop would save its cost too, without changing a pixel.

Checked:
- **Validation.** Sync validation reports 0 messages: headless with all 7 materials, and in a window across four hot reloads. Those were a working edit, a build that failed to compile, a library over its budget (refused, the old one kept), and a fix.
- **Shots.** Without volume materials, Sponza is bit-identical to the baseline, with fog and noise and without.
- **Tests.** `lane test` passes for `eng/material` (9: libraries loading, reloading and being refused), `eng/scene`, `eng/render/shaders/fog` and `editor` (36).

Then:
- **Editor** (`editor/materials.lane`):
  - the project's library is built in the background by the coordinator: at open, on a saved `.lane`, and from **Rebuild**;
  - it is loaded and hot-reloaded from any working build;
  - a fog volume gets a **Material** picker and controls generated from the schema, with undo through the volume's existing undo;
  - a **Shaders** panel shows the build, slots per domain against budgets and hard maxima, pipelines now and at full budgets, definitions, and build errors with file and line.
- **Scenes:** a fog volume stores its material's name, and the slot is resolved against the bound library (`scene.bind_materials`). Files carry the name, the parameter bytes and the values by name. Values by name win when the library knows the definition, so a reordered struct keeps them; an unknown material is kept and not drawn.
- **The player** loads the library: a package carries `materials\materials.dll`, otherwise the working build is used.
- **`samples/materials`** is an editor project too (`scenes/volumes.lscene`).
- **Checked.** The editor ran on that project under sync validation with 0 messages. It loaded the library at open, resolved the scene's materials with their defaults, drew the Inspector's generated controls and the Shaders panel, and saved the material by name. `eng/scene` has a round-trip test: same library, a library with the struct reordered, and no library.

Not done in Phase 2:
- **Volume instances as `.lmat` version 2.** Instances live in scenes, so a volume material cannot yet be shared between scenes as a file.
- **Content Browser entries** for definitions.
- **Integer, vector and texture parameters' controls.** Floats, colors, `f32x3` and `bool` have them.
- **The player is untested.** It is built but not run: no sample game uses volume materials.
- **Migrating loaded instances across a reload whose struct changed.** Reopening the scene does it, by name; live instances keep their bytes.
- **std.gpu:** the pipeline cache and pipeline statistics (E4, E5).
- **The compute injection experiment**, and the built-in loop's `any()` skip.

### Phase 3: post-process materials

The work:
- The four points, ping-pong targets, `Pass.post` with `arg`, chains in the environment, the editor chain UI, and profiler rows.

Acceptance:
- With no passes: the graph, barriers and GPU times equal Phase 2, and no `hdr_alt` or `sdr_alt` is allocated.
- 1, 2, 4 and 8 passes: each pass's GPU time reported. A trivial pass (color passthrough) ≤ 0.05 ms at 1080p and ≤ 0.15 ms at 4K.
- Validation clean, including `before_ui` with the swapchain.
- The pass-budget refusal works; a reused instance counts per listing.

### Phase 3 results

Done:
- **Three insertion points** (§10.2): after lighting, before tone mapping, after tone mapping. Each chain ping-pongs between the point's target and an alternate made on first use; an odd chain ends with one copy pass back, so no downstream pass changed. The fourth point, before UI, is not done: it needs the AA output redirected away from the swapchain.
- **The library side:** `material.post(...)`, one pipeline per definition, and four sample post materials (`haze`, `grade`, `vignette`, `fringe`).
- **Scenes and editor:** `scene.PostChain`, saved in the scene's environment (`"post"`). Render Settings > Post Processing edits it with generated controls and undo: snapshots beside the history ring, made on first use.
- **Sponza:** `--post a,b@point,...`, with a "Post materials" bench row. The player loads post stages too.

Changed in the design:
- **Each post definition is its own fragment stage.** It runs with the engine's vertex stage, and the instance's 96 bytes travel as the last push constant, which the stage declares as its own struct (120 of 128 bytes).
- **The chain lives in `World.post`, not inside `Environment`.** Grown by 1.2 KB, `Environment` made the editor's `Editor` value too large for the x86 back end to return.
- **The four points of §10.2 are three for now.**

Measured, Sponza `--bench`, RX 7900 XTX, post passes' GPU time (copies included), median ms:

| Passes | 1080p | 4K |
|---:|---:|---:|
| 1 (vignette, + copy) | 0.021 | 0.078 |
| 2 (grade, vignette, + 2 copies) | 0.045 | 0.165 |
| 4 (haze, grade, vignette, fringe, + 2 copies) | 0.066 | 0.255 |
| 8 (2 + 2 + 4, no copies) | 0.087 | 0.339 |

Checked:
- **Without a chain the frame is bit-identical to Phase 2's.**
- **Validation.** Sync validation reports 0 messages: Sponza at 1080p (4 passes), Sponza at 4K (6 passes, volume materials and fog), and the editor on `samples/materials` with the scene's chain (the vignette darkens the corners from 260 to 137 levels; the screenshot is from the editor's command file).
- **Tests.** `eng/render/frame` (16) covers the chain structure, and the fullest features with 4 + 4 + 4 passes fit the graph. `editor` (39) covers undo and redo of the chain's add, drag, remove and redo.

### Phase 4: custom surface materials

The work:
- E1 (or stubs, per D5).
- Surface definitions; `@coverage`; custom geometry programs (deform, coverage, animated motion vectors); depth and picking stages for them; thumbnails.

Acceptance:
- Sponza with 1, 4, 8 and 16 distinct surface definitions assigned round-robin over its materials:
  - pipelines and draws equal the formula;
  - G-buffer time reported against Standard-only;
  - shadow passes unchanged for rigid definitions.
- 10,000 instances of 4 definitions (a test scene): one draw per resident bucket, and parameter memory = rows × 128 B.
- A rigid custom definition adds 0 depth pipelines; a masked one uses `rigid_masked`.
- Budget and pipeline-budget exhaustion are refused with diagnostics.
- A schema change keeps compatible overrides and reports the others.
- Old `.lmat` and `.lscene` files load unchanged.
- Scene unload and reload, and Play, leave the counters unchanged.

### Phase 4 results

Done:
- **The G-buffer stage is split** into `standard` (Standard Surface's evaluation) and `gbuffer_targets` (normal filtering, packing, motion), plus helpers for library stages. Standard Surface is bit-identical, at all six Sponza bookmarks.
- **View buckets.** Each (surface definition, coverage) pair that rows use gets a view bucket, assigned as rows are written. Culling sorts the view by those buckets, and each bucket draws with its definition's pipeline. Depth views keep coverage buckets, so custom surfaces cast shadows like Standard Surface, with an `@coverage` texture as the masked coverage.
- **The library side:** `material.surface(...)`, and sixteen sample surfaces (`wet`, `posterize`, `hologram`, `marble`, twelve tints).
- **Scenes:** a material record names its surface material, saved by name and values.
- **Editor:** a **Surface** picker in the Inspector, with generated controls, undo and Open in FastIDE.
- **Sponza:** `--surfaces N`.

Changed in the design:
- **No 128-byte table and no u16 references.** A custom instance is an ordinary 96-byte material row: its 16-byte header keeps what culling and shadows read (cutoff, sampler, coverage map, flags now holding the slot and the view bucket), and its 80 bytes from byte 16 are the parameters. Surfaces therefore get 80 parameter bytes, not 96, and 4096 rows.
- **Buckets are assigned by the renderer, not computed from slots.** Only the pairs in use cost a bucket: Standard-only scenes keep their 1 or 2.
- **E1 is still not done.** Each surface stage is a 17-line stub, the same in every definition but its names.
- **The scene's surface data is parallel to its material records** (`World.material_surfaces`). A larger `MaterialRecord` value risks the x86 back end's limits.

Measured, Sponza `--bench`, RX 7900 XTX, its 25 materials given N surface definitions round-robin, medians (ms):

| | Standard only | 1 | 4 | 8 | 16 | 16 at 4K (Standard: 0.640) |
|---|---:|---:|---:|---:|---:|---:|
| G-buffer | 0.175 | 0.135 | 0.133 | 0.124 | 0.126 | 0.403 |
| culling (view) | 0.017 | 0.018 | 0.022 | 0.027 | 0.036 | 0.037 |
| GPU frame | 4.270 | 4.156 | 4.248 | 4.215 | 4.124 | 10.068 (10.133) |

- **Material pipelines.** 44 for the sample library at its budgets, as the registry's formula counts them (at most 74 at full budgets).
- **Culling grows by about 1 µs per extra bucket.**
- **The G-buffer is faster.** The sample surfaces sample fewer maps than Standard Surface.

Checked:
- **Validation.** Sync validation reports 0 messages: Sponza with 4 definitions at 1080p, and at 4K with 16 definitions, volume materials, fog and a post chain.
- **Tests.**
  - `eng/scene` (27): a surface material's round trip.
  - `editor` (40): undo of pick, drag and reset.
  - Also `eng/material`, the culling, local shadow and deferred shader tests, and `eng/render/data`.

### After Phase 4: polish

- **Inspector controls for every parameter kind.**
  - int and uint, vec2, vec4 and color4 get controls in every domain.
  - A surface material's textures are picked from the project's textures. Scenes save them as texture asset records, and the editor gives them their images.
- **Surface instances as `.lmat` files.** A file names a definition, with values and textures by name. The asset database builds the row when it has the library. The Details panel edits a file instance, and the Content pane's New material makes one.
- **Stages in every host.** The editor and the player now make the library's surface stages (only Sponza did). A definition without a stage draws as Standard Surface.
- **View buckets live as long as the renderer.** Resetting them with the scene broke rows the asset database had written.
- **Play mode.** Stopping Play restores surface materials and the post chain.
- **A fourth post point, before UI.**
  - It runs after TAA/FXAA, on gamma-out variants that write sdr_alt, and ends with a display pass into the output.
  - Two AA pipelines and one display pipeline are added. A post stage needs no new pipeline.
- **Fog.** The built-in injection skips a volume no froxel of a group is inside: identical pixels, 0.571 → 0.550 ms with 3 volumes.
- **Still not done.**
  - E1, generic entry points (the 17-line stub per surface).
  - The player loading `.lmat` files and textures.
  - Material previews and thumbnails of surface instances: they show Standard Surface.
  - Compute fog injection.
  - A pipeline cache.

### Phase 5: later

Decals, light functions (baked), sky, UI materials, the extension API, a visual graph that writes Lane definitions (the graph compiles to the same `.lane` + registration), and E6.

---

## 16. Appendix: baseline measurements

`70d86d9`, built in a worktree (`lane build --target sponza`), Radeon RX 7900 XTX, `samples/sponza --bench` (headless, 43 shadowed lights, reference lighting, 120 warm-up frames, one 2,880-frame loop). Median / p95 in ms. On average per frame: 41 lights in view, 208 atlas tiles, 66 visible draws.

| GPU time | 1920 × 1080 | 3840 × 2160 | 1080p `--fog --mist` |
|---|---:|---:|---:|
| **GPU frame** | **4.281 / 5.042** | **9.990 / 11.290** | **5.390 / 6.121** |
| culling | 0.037 / 0.038 | 0.039 / 0.040 | 0.038 / 0.039 |
| sun shadow culling | 0.126 / 1.167 | 0.114 / 1.378 | 0.129 / 1.187 |
| light culling + clusters | 0.009 / 0.010 | 0.009 / 0.039 | 0.009 / 0.010 |
| G-buffer | 0.180 / 0.236 | 0.628 / 0.809 | 0.182 / 0.239 |
| sun shadows (cascades, PCSS) | 1.582 / 2.276 | 2.211 / 3.651 | 1.612 / 2.355 |
| local shadows (select, cull, atlas) | 0.300 / 0.907 | 0.353 / 1.468 | 0.303 / 0.924 |
| GTAO | 0.306 / 0.310 | 1.242 / 1.267 | 0.310 / 0.316 |
| lighting | 0.776 / 0.878 | 3.089 / 3.506 | 0.783 / 0.882 |
| bloom | 0.034 / 0.103 | 0.098 / 1.225 | 0.076 / 1.119 |
| tone map + AA + output | 0.305 / 0.924 | 1.166 / 1.763 | 0.296 / 0.306 |
| fog lighting / integration / composition | | | 0.568 / 0.617, 0.064 / 0.741, 0.016 / 0.017 |
| CPU frame (sync, record, submit) | 0.191 / 0.288 | 0.220 / 0.358 | 0.206 / 0.382 |

(Rows are each group's own median; they do not add up to the frame's.)

**Pipelines and commands.** Counted with the Vulkan SDK's API-dump layer on `sponza --shot F --frames 4`:

```powershell
$env:VK_LAYER_PATH = "$env:VULKAN_SDK\Bin"; $env:VK_INSTANCE_LAYERS = "VK_LAYER_LUNARG_api_dump"
$env:VK_APIDUMP_LOG_FILENAME = "apidump.txt"; $env:VK_APIDUMP_OUTPUT_FORMAT = "text"; $env:VK_APIDUMP_DETAILED = "false"
lane-out\sponza\sponza.exe --shot shot.ppm --frames 4      # then count vkCmd* between vkQueueSubmit2 calls
```

| | Sponza | Sponza `--fog --mist` |
|---|---:|---:|
| Pipelines created (graphics + compute) | 33 (20 + 13) | 36 (22 + 14) |
| Shader modules created (all destroyed after creation) | 53 | 58 |
| Per frame: pipeline binds | 47 | 50 |
| Per frame: `draw_indexed_indirect_count` | 12 (G-buffer 2, cascades 4 × 2, local 2) | 12 |
| Per frame: other draws | 19 | 21 |
| Per frame: dispatches | 25 | 26 |
| Per frame: render passes | 24 | 26 |
| Per frame: barrier calls | 42 | 45 |

The 12 indirect draws are 6 passes × 2, because Sponza's alpha-tested leaves make every object pass draw its whole list twice ([§1.1](#11-renderer-engrender)). Phase 1 keeps the count at 12 and halves the vertex work behind it.
