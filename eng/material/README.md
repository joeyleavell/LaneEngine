# eng.material

A shader defines the layout and behavior. An instance supplies values, either as a reusable
`.lmat` in Content or on a scene material. Start with [Packed](../../samples/packed/README.md)
for a runnable example. See [shadergen](../shadergen/README.md) for registration.

| What | Where |
|---|---|
| `Row` (128 B): `Header` (32 B: `RowInfo` slot, domain, coverage, two-sided, geometry program, cutoff; the `@coverage` texture and its UV transform; schema revision) and a 96 B payload | `material.lane` |
| `Texture` (`packed struct : u32`): bindless image, sampler, UV transform | `material.lane` |
| `describe(comptime T, name, defaults, out)`: a parameter struct into a `Schema` | `material.lane` |
| `Budgets`, `HARD`, `check_budgets`, `worst_case` | `material.lane` |
| `Registry`: `init` (built-ins), `register`, `register_geometry`, `retire`, `retire_all`, `slot_of`, `pipelines` | `material.lane` |
| The Volume domain: `VolumeInput`, `VolumeOutput`, `Noise`, `perlin_worley`, `smoothstep` | `volume.lane` |
| The Post Process domain: `Payload`, `payload`, `post_pixel` | `post.lane` |
| The Surface domain: `SurfaceInput`, `SurfaceOutput`, `surface_defaults`, `sample_texture` | `surface.lane` |
| The Cloud domain: `CloudInput`, `CloudOutput`, `CloudNoise` | `cloud.lane` |
| The Particle domain: `Particle`, `ParticleInput`, `ShadeInput`, `ShadeOutput` | `particle.lane` |
| Libraries: `Library`, `budgets`, `particle`, `particle_step`, `volume`, `volume_stage`, `cloud`, `cloud_kernels`, `definition`, `volume_cases`, `cloud_cases`; instances (`instance`, `set_floats`); loading (`Loaded`, `load_current`, `load_library`, `load_entry`) | `library.lane` |

## Parameters

A definition has up to 32 leaf fields. Use unique leaf names of at most 32 bytes,
including across nested structs. Nested structs group fields in the Inspector.
Supported fields include `f32`, `f32x2/3/4`, signed and unsigned integers up to 32 bits,
`bool`, enums (32 choices total), `material.Texture` and packed integer fields within a word.
A packed `u1` appears as a checkbox and occupies one bit. Generated surfaces allow 256 bytes and four texture assets. Other domains retain their
existing payload budgets. The editor uses attributes reflected by `std.meta`.

```lane
pub struct WetStone
{
    @color @label("Tint") @category("Surface") tint: f32x3,
    @range(0.0, 1.0) @label("Wetness") @tooltip("0 dry, 1 soaked") wetness: f32 = 0.5,
    @texture("srgb") @coverage @label("Albedo") albedo: material.Texture,
    @texture("normal") normal: material.Texture,
}
```

- `@label`, `@category`, `@tooltip`: what the editor shows (the label defaults to the name).
- `@range(lo, hi)` bounds scalar edits. `@initial(x)` supplies a logical scalar default, including inside packed structs.
- `@half` interprets a `u16` as binary16. Use it on both halves of a packed `u32` and call `data.unpack_half2(bitcast(u32, p.pair))` in the shader. This avoids requiring native x86 `f16` constants. The shader helper flushes half subnormals to zero.
- `@unorm` and `@snorm` expose integer bits as 0 to 1 or −1 to 1. Shader code decodes the stored bits.
- `@hidden`, `@readonly`, `@flags` (enum), `@angle` (degrees in the editor, radians in storage), and `@logarithmic` (positive float range) control the widget.
- `@color`: an `f32x3` or `f32x4` is a color.
- `@texture("srgb" | "linear" | "normal")`: how a texture is read (default `"srgb"`).
- `@coverage`: the texture whose alpha the masked coverage tests, in every pass (the
  `rigid_masked` geometry program reads it from the row's header). At most one.

The field's name is its id in files; its offset is where it sits in the payload. `describe`
refuses anything else and says why (`Schema.why`).

A texture parameter is always a valid texture (the host fills a zero image with a default), so
`sample_texture` is safe anywhere. A handle a stage computes itself is not: a texture sampled
inside a varying `if` is sampled on every lane on the GPU, so the handle must be valid on the
lanes that do not take the branch too (eng/render's README, Materials and textures).

## Layers

A generated surface can take other materials of the project as parameters and blend them its own way. A `material.Layer` field is
picked in the editor like a texture, and its file is a `.lmat` of Standard Surface. The shade function then takes the
material table as a third argument, which the generator notices:

```lane
// @material(surface, "Mossy")
pub struct Mossy
{
    rock: material.Layer,
    moss: material.Layer,
}

pub spmd fn shade_Mossy(
    s: varying material.SurfaceInput,
    p: varying Mossy,
    materials: uniform []const data.Material,
) -> varying material.SurfaceOutput
{
    let rock = deferred.sample_sides(materials, p.rock, s);
    let moss = deferred.sample_above(materials, p.moss, s);
    return material.height_blend(rock, moss, material.facing_up(rock.normal, 0.4, 0.8), 0.15);
}
```

| Function | |
|---|---|
| `deferred.sample_material(materials, layer, s)` | The layer's color, normal, roughness and so on, by the mesh's UVs |
| `deferred.sample_material_at(..., uv)` | The same by other UVs |
| `deferred.sample_sides`, `sample_above` | By place in the world: from three sides, or once from above |
| `material.blend(a, b, share)` | a, and b over a share of it |
| `material.height_blend(a, b, mask, soft)` | b fills the low places of a first. A material's height is the alpha of its color texture |
| `material.height_share`, `facing_up` | The share alone; a mask by how much a normal points up |

The mask is any number from 0 to 1 that the shader comes up with. `rock.normal` has the rock's normal map in it and `s.normal`
is only the mesh's: a mask by the first follows the bumps. The height counts only where the mask is between 0 and 1, so for moss that
runs down the crevices the mask needs it as well (Layered.lane's `crevices`). The blending is all in the G-buffer pass: lighting sees one
surface. A definition has at most four textures and layers together. What only a material's row says (coat, fuzz, scatter,
specular, creases) does not come through a layer; its detail maps do. A layer that is itself of a custom surface, or none, is
plain white. Reflections, rays and the voxels' light take the first layer's color, roughness and metalness.
[Layered.lane](../../samples/surfaces/src/shaders/Layered.lane) is one to copy.

## Vertex colors

`s.color` is the color painted on the mesh there: glTF's `COLOR_0`, linear, between the vertices blended. A shader uses it for what it
likes: a mask between layers, a tint, wind. A mesh without any is white, so a mask by it is 1 there. Only painted meshes store
colors, 4 bytes a vertex in a table of their own (`data.Mesh.colors`; `data.MAX_PAINTED` vertices in all); a level of detail shares its
mesh's. Standard Surface does not use them.

## Generated surface tables

`material.table_surface` registers a generated stage. The draw's first instance selects
the object, whose material ID indexes a 32-bit lookup containing the dense row index,
two-sided flag and alpha cutoff. The draw bucket selects a shader and the base of its
array. Each record has stride `size_of(T)`, including Lane padding. Arrays start at
16-byte boundaries in a per-frame upload buffer. A change invalidates all frame copies.
Each copy is rebuilt when safe to reuse and needed. The engine reserves worst-case
capacity and keeps the existing material table for depth, coverage and legacy stages.
The Shaders panel's byte count is active parameter data, not total GPU allocation.

Use `material.surface_words(def)` and `material.set_values` for surface floats,
or `read_scalar` and `write_scalar` with a reflected field for individual values.
On live reload, scene surfaces and their material undo entries migrate by field name
and kind. New fields keep their defaults. Material files already store named overrides.
Rebuild game and material DLLs together when updating the engine.

## The registry

Each domain has a fixed array of slots (`HARD`: 31 surface (slot 31 is the engine's eyes), 16 geometry programs, 16 volume,
32 post, 32 particle, 16 cloud). A project's `Budgets` say how many it may use (defaults 16, 8, 8, 16, 16, 8). Slot 0 of each
domain is the engine's: Standard Surface (opaque and masked, rigid), Standard Volume, Standard Particle, the engine's kinds of cloud; geometry
programs 0 and 1 are `rigid` and `rigid_masked`.

- `register(&r, name, features)` gives a definition the slot it had (a reload: same slot,
  `generation` + 1), else the lowest free slot within the budget, else -1 and a message naming
  the definition and the budget to raise.
- `retire` frees a slot. The caller reuses it only once no row and no frame in flight uses it.
- `pipelines(&r)` is the proposal's formula for what the registered set costs:
  `Î£ surface coverage modes + geometry programs Ã— depth classes + volume injection (1, or 2
  with a custom volume) + post definitions + particle step and shade (2, or 4 with a custom
  definition) + cloud march and light (2, with a custom cloud)`. `worst_case(budgets, editor)` is the same at full
  budgets: 80 pipelines at the defaults in the editor, 150 at `HARD`, plus the engine's 43
  (`ENGINE_PIPELINES`, the eyes' 2 among them).

## Libraries

A project's definitions are a material library: `build.dll("materials", "assets/shaders")` in
its `project.lane`, whose root exports `@export pub fn lane_materials(lib: *material.Library)`.
[`samples/materials`](../../samples/materials/README.md) is one, with seven volume and two cloud materials.

```lane
@export pub fn lane_materials(lib: *material.Library)
{
    material.budgets(lib, { .. });
    material.volume(Mist, lib, "mist", mist_defaults(), 1);   // its case in the stage's switch
    material.volume_stage(lib, gpu.spirv(volume_inject_fs), gpu.stage_info(volume_inject_fs).name);
}
```

- **A volume material** is a parameter struct and an `spmd fn (input: varying VolumeInput,
  p: uniform T, n: uniform Noise) -> varying VolumeOutput`. The library's injection stage is
  the engine's steps (`eng.render.shaders.fog`: `froxel`, `global_medium`, `shape`,
  `add_standard`, `add_custom`, `light`) with a `switch` on each volume's case. Lane has no
  function values in GPU code, so the stage names each case's function; registration says
  which case a definition is. The switch is on a uniform value, so it branches: a volume runs
  only its own material.
- **A particle material** is a parameter struct and an `spmd fn (p: varying Particle, i: varying
  ParticleInput, v: uniform T) -> varying Particle`, run after the built-in motion and look in the
  library's own step kernel ([eng.particles](../particles/README.md#custom-updates)). Its shade
  function is typed but not drawn yet ([design](../../docs/particles/DESIGN.md)).
- **A cloud material** is the shape of a layer of the atmosphere's clouds: a parameter struct and
  an `spmd fn (i: varying CloudInput, p: uniform T, n: uniform CloudNoise) -> varying
  CloudOutput`, which returns the extinction, albedo and light of its own at a place in the
  layer's tile. The library has two kernels, the engine's steps (`eng.render.shaders.clouds`,
  `march` and `volume`) with a `switch` on each layer's case; `material.cloud(T, lib, name,
  defaults, case)` and `material.cloud_kernels` register them, and hosts make them with
  `render.set_cloud_stage`. The renderer keeps the light, the shadows, the air in front and the
  accumulation. It runs at every step of every ray: compose the baked noise, compute none, and
  repeat with `place` after 1. A layer names its material (`render.CloudLayer.material_name`) and
  saves like a fog volume's.
- **Instances** of volume materials are a slot and 96 parameter bytes on the CPU (`Instance`,
  a fog component's `material` and `params`), copied into the frame's fog volume records: at
  most 32 volumes a frame, so they need no GPU table and no update queue.
- **Loading.** `load_current(l, staging, scratch, dir)` loads the working build of the project
  in `dir` (`lane-out\builds\current.json`, which `lane request build` writes) when it is
  not the one loaded. Definitions register into a copy of the loaded registry with every
  definition retired, so a name registered again keeps its slot, and a slot never named is
  used before a retired one. A library that is refused (over its budgets, a parameter struct
  that does not fit, two volumes with one case, volumes without a stage) leaves the loaded one
  in place, and that build is not tried again (`refused_id`). `render.set_volume_stage` makes
  the new pipeline; the one before is destroyed once no frame in flight uses it.

- **A post-process material** is a parameter struct and a fragment stage of the library that runs with the engine's vertex stage (`eng.render.shaders.post`'s `material_vs`): the same uniform parameters (the lighting header, the point's `color`, `depth`, `normal`, a sampler) with its own struct last, where the engine pushes the instance's 96 bytes (`Payload`). `material.post(T, lib, name, defaults, hdr, gpu.spirv(stage), gpu.stage_info(stage).name)` registers it; `hdr` stages run after lighting or before tone mapping, the others after tone mapping. Each is a pipeline (`render.set_post_stage`, at its slot); a scene's chain (`scene.PostChain`, `World.post`) says which run where, in order, with their parameters (`render.set_post_chain`): at most 4 per point and 8 in all.

- **A hand-written legacy surface material** is a parameter struct (at most `SURFACE_PAYLOAD`, 80 bytes), an evaluation returning a `SurfaceOutput`, and the library's G-buffer fragment stage, which runs with the engine's `gbuffer_vs` and finishes with `deferred.gbuffer_targets` (the engine's normal filtering, packing and motion), discarding where `deferred.cut` says (masked instances). Its instances are ordinary material rows: a 16-byte header (cutoff, sampler, coverage map, flags with the definition's slot and the renderer's view bucket) and the parameters from byte 16 (`render.surface_row`). The stage reads its row as the library's own row struct (`struct WetRow { header: u32x4, p: Wet, _pad: [data.ROW_REST - size_of(Wet)]u8 }`). The renderer draws each (definition, coverage) pair in a bucket of its own with its own pipeline; shadows draw them like Standard Surface, by coverage (an `@coverage` texture becomes the row's coverage map). Scene materials name theirs (`scene.MaterialSurface`), saved by name and values, and their texture parameters' files (asset records of kind `texture`, given GPU images by the host: `scene.set_texture_image`). An `.lmat` file can be an instance too (`"surface": { "material", "values", "textures" }`, all by name; `eng/assetdb`'s `lmat.lane`): the asset database builds its row once the host binds the library (`assetdb.bind_material_library`), else draws it as Standard Surface. All three domains share one clock in seconds, for animation that is the same at any frame rate: `SurfaceInput.time`, `VolumeInput.time` and, in a post stage, `common.seconds(l)` (the renderer's `fog_time` when set, else its own clock; `frame` is for per-frame noise). `SurfaceInput.season` is the scene's [season](../render/README.md#season) at the fragment, 0 to 1: ivy that greens as a circle grows over a wall. Hosts make the library's stages with `render.set_surface_stages`; a definition without one draws as Standard Surface.

**Hosts.** The editor (`editor/materials.lane`) and the player (`eng/player`) load the
project's library before its scene, build it in the background (the editor), and bind a
scene to it (`scene.bind_materials`): a fog volume stores its material's *name*, and the
binding gives it the slot (`scene.UNRESOLVED` when the library has no such definition: the
volume is not drawn but keeps its parameters). A packaged game carries
`materials\materials.dll` beside the executable. Scenes save a volume material's name, its
96 parameter bytes, and its values by name, which are read first when the library knows the
definition, so a reordered parameter struct keeps its values.

`lane test eng/material` checks the layouts, the reflection, refusals, slot lifetime, the
formula against 200 random registered sets, and libraries loading, reloading and being refused
(`load_entry`, with registration functions of the test).
