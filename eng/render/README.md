# eng.render

A GPU-driven renderer with a runtime frame graph, on Lane's GPU library (`std.gpu`, Lane's spec §9.3): no Vulkan in the engine. It draws a G-buffer (albedo + roughness, octahedral normals, metalness, baked visibility, HDR emission, unlit flag, reverse-Z depth) from textured materials (BC7 / BC5, bindless), and lights it: a sun with four cascaded shadow maps, and up to 65,536 point and spot lights, culled into clusters. Each frame the GPU culls every object against the view frustum (and against each shadow cascade), picks its level of detail from its size on screen, and compacts the visible ones into one indirect multi-draw; it lists the lights that touch each cluster of the view and shades every pixel with the lights of its cluster. The CPU does the same few steps whatever the scene holds.

`samples/lights`: 40,000 objects on a ground, 10,000 moving point lights (2,900 in view), a low sun through four shadow cascades, shown here before HDR and GTAO:

![lights](lights.png)

`samples/gbuffer`: 1024 objects, two meshes, 16 materials, every draw built on the GPU and drawn with one indirect multi-draw through Lane's own vertex and fragment stages:

| Albedo | Normals |
|---|---|
| ![albedo](gbuffer-albedo.png) | ![normals](gbuffer-normal.png) |

## Modules

Code that runs only on the GPU lives under `shaders/`, in one folder (one Lane module) per technique. Closely related passes can share a file. Every engine module with GPU code uses that layout (`eng/draw2d/shaders/canvas` too), next to a `data` module holding the layouts it shares with the host.

| Module | What | Compiles today |
|---|---|---|
| `data` | Every GPU table and per-frame struct, defined once; packing helpers (host encode, GPU decode) | yes, tested |
| `graph` | Frame-graph description and `bake`, which computes every barrier and layout transition for the active passes as `gpu.Stages` / `gpu.Access` / `gpu.Layout` | yes, tested |
| `frame` | `build(Config)` assembles the active passes and their resource accesses, then calls `graph.bake` | yes, tested |
| `debug` | Tools only (editor, lights sample): view modes as a pass of their own, with their own shaders (`debug/shaders`) and pipelines, hooked in with `set_view_pass`. Runtime builds do not import it | yes, tested |
| `shaders/scene` | Keeping the GPU's scene tables current: `apply_updates.lane` (compute) | yes, tested on the interpreter, AVX2 and the GPU |
| `shaders/culling` | Which objects are drawn, at which LOD, as a compact draw list: `cull.lane`, `scan.lane` (`scan_blocks`), `build_draws.lane` (compute); shared constants and the overview in `common.lane` | yes, tested on the interpreter, AVX2 and the GPU |
| `shaders/common` | Fullscreen triangle and stage types, view transforms, reprojection and sRGB conversion | yes |
| `shaders/deferred` | `gbuffer.lane` writes material attributes. `shade.lane` reads them and evaluates `brdf.lane` in the frame graph's `compose` pass | yes, light falloff tested |
| `shaders/occlusion` | What others hide, in two passes, for the view and the cascades: `first.lane`, `plan.lane`, `far.lane` (the farthest-depth pyramid), `retest.lane`; the overview in `common.lane` | yes, tested on the interpreter, AVX2 and the GPU |
| `shaders/clustered` | `light_cull.lane` compacts visible lights and `clusters.lane` assigns them to clusters. `common.lane` maps pixels and depths to clusters | yes, tested |
| `shaders/ssr` | Shared Hi-Z tracing, stochastic reflections, diffuse GI and HDR filtering | yes, coordinates tested |
| `shaders/voxels` | The off-screen scene: finding what changed, filling the grids, the distances, and `trace.lane`, the rays through them; its tests that need whole scenes are in `shaders/voxel_scenes` | yes, tested; the scenes on the CPU |
| `reflect_tests` | Ray-traced reflections against the same things seen directly | yes, on the GPU |
| `ray_scene`, `shaders/rays` | The scene for ray queries, only while something asks for it: acceleration structures of the loaded and skinned meshes and of the object table, and what a shader needs to trace them and read a hit's surface ([README](ray_scene/README.md)). Its tests are in `ray_tests` | yes, tested on the GPU |
| `path.lane`, `shaders/path` | The path tracer: the light that would really be there, to measure the real-time effects by ([README](shaders/path/README.md)). Nothing of it is made until it is asked for | yes, against known answers (`path_tests`) |
| `compare` | How far the frame is from that, as numbers and pictures; tools only ([README](compare/README.md)) | yes |
| `shaders/screen_probes` | The off-screen scene's light, gathered at a probe per 16 x 16 pixels | yes, tested |
| `shaders/ao` | Ground-truth ambient occlusion in `gtao.lane`, its prefiltered depth levels in `depth.lane` and history accumulation in `temporal.lane` | yes, projection tested |
| `shaders/aa` | Spatial and temporal anti-aliasing in `fxaa.lane`, `smaa.lane` and `taa.lane`; several samples a pixel in `msaa.lane` | yes |
| `shaders/decals` | [Decals](../scene/README.md#decals): pictures projected onto what is in the G-buffer, in the 64x64 tiles they may reach; `decals.lane` lists those |  |
| `shaders/skin` | Light that spreads under skin: the kernel in `skin.lane`, the passes in `blur.lane` (the light they spread is `shaders/deferred`'s `under.lane`) | yes, tested |
| `shaders/dof` | Depth of field: circles and tiles, the gather, its history and the blend, in `dof.lane` | yes, taps tested |
| `shaders/motion` | Motion blur: motion and tiles, the gather and the blend, in `motion_blur.lane` | yes, packing tested |
| `shaders/post` | `bloom.lane` runs the reduction and reconstruction passes and calls `tonemap.lane` for display through the same pipeline | yes |
| `shaders/shadows` | Cascade rendering in `depth.lane`, split range in `depth_range.lane` and hard, PCF and PCSS sampling in `sampling.lane` | yes, `depth_range` tested |
| `shaders/local_shadows` | Point and spot light shadows in one atlas: `select.lane` (tile sizes and packing), `schedule.lane` (cache and budget), `cull.lane` (objects against scheduled tiles), `depth.lane` (one render pass, clip distances per tile) and `sampling.lane` (PCF in compose) | yes, select, faces and cull tested |
| `shaders/mist`, `shaders/mist_medium` | Mist out to the horizon: the map it lies by, the march and the composition; how thick it is at a place and along a ray, for whoever asks | yes, tested |
| `shaders/sprites` | Particles: `draw.lane` lights and shades the sorted sprites, `half.lane` is their half-size depth and blend, `pane.lane` the glass's depth | yes, half size tested |
| `shapes` | Procedural cube and sphere meshes, a sphere with LODs, hue colors | yes |
| `camera` | `look_at`, reverse-Z infinite `perspective`, `inverse`, quaternions | yes, tested |
| `cascades` | Fitting the sun's cascades to the view (host): practical splits, the split range (quantized, with hysteresis), stable bounding spheres, texel snapping | yes, tested |
| `render` (this directory) | The renderer on Lane's GPU library (`std.gpu`): startup, loading, the frame, lights and the sun, presenting, resizing, GPU timestamps | yes; `samples/gbuffer`, `samples/window`, `samples/culling` and `samples/lights` render, clean under validation |

The window is `eng.platform.window` (Win32, from Lane: the class's procedure is `DefWindowProcA` itself; input comes from the message loop. Lane now has `extern "C" fn` callbacks, so a real window procedure is possible).

## Data model

All scene data lives in GPU tables in one device-local buffer; each table is a `gpu.range` of it. The CPU keeps counts, nothing else.

| Table | Row | Notes |
|---|---|---|
| positions | `u32x2`, 8 B | x, y, z quantized to 18 bits each in the mesh's bounds cube (`bounds.xyz ± bounds.w`), and in 10 the way u grows over the surface, a turn around the normal (`data.way_of`; a file's have 21 bits and no tangent, `tangents.lane` packs them again on loading); its own stream, so depth-only passes read only this |
| attrs | `VertexAttr`, 8 B | octahedral normal (snorm16×2), uv (half float ×2: tiling UVs work) |
| indices | `u16` | one shared index buffer, relative to the mesh's first vertex: a mesh has at most 65536 vertices |
| meshes | `Mesh`, 68 B | bounding sphere (also the positions' quantization cube); vertex offset and LOD count (packed); 4 × `Lod` (first index, index count, error) |
| objects | `Object`, 32 B | position + uniform scale, snorm16 quaternion, packed mesh/material/visible/casts shadows (`no_shadow`: left out of the sun's and the local lights' shadow maps); up to 2^20 rows |
| materials | `Material`, 112 B | Five bindless maps, factors, flags, sampler, a UV transform per map, and how it reflects and is coated |
| lights | `Light`, 32 B | position + radius, RGB9E5 color × candela / 64, octahedral spot axis, half-float cone (scale, offset), packed kind/visible; up to 2^16 rows |
| visible | `ViewLight`, 28 B | written by `light_cull`: the lights in the view frustum, in view space, compacted, and their count |
| cluster counts, cluster lights | `u32`, `u16` | per cluster: how many lights, and their rows (a fixed list of 256 per cluster) |
| shadow drawn, blocks, offsets, count, draws | as for the view | one set per cascade, for the culling kernels; 2^18 draws per cascade (more are dropped) |
| drawn | `Drawn`, 4 B | per object, written by `cull`: visible, LOD, mesh (packed) |
| blocks, offsets | `u32x4`, `u32` | per 256 objects: visible objects at each LOD; and per draw bucket, the block's visible objects, then (after the scan) its first draw in the bucket's region |
| count | `u32` per bucket | each bucket's draw count, written by `scan_blocks`, read by `vkCmdDrawIndexedIndirectCount` |
| draws | `DrawIndexed`, 20 B | the visible objects' draws, compacted into one equal region per draw bucket, written by `build_draws` |
| stats | `DrawStats`, 32 B | per frame slot, in host-visible memory: draws, draws per LOD, objects tested |

Host code, kernels and stages all import `eng.render.data`, so there is one definition of each layout. Lane lays structs out the same on the CPU and the GPU, and tests pin the sizes.

**Room for models.** Loaded models share one vertex buffer (`MAX_VERTICES`, 12.6 million vertices, 192 MiB) and one index buffer, and nothing in them is freed one by one: a model that changed takes new room. A model that does not fit is not drawn; `models_left_out` counts them, and the editor says so in a message window with the counts (`left_out_text`). From 90 percent on (`data.NEARLY_FULL`), the editor's status bar, `build_game`, the player's console and `--package` (per scene) say so (`data.room_text`). A mesh's first vertex is a 24-bit number and the skinned vertices follow the loaded ones, so `MAX_VERTICES + MAX_SKINNED_VERTICES` may be 2^24 at most, which a test checks. Past that, the first vertex would have to count in a larger unit, for example steps of 4 vertices with each mesh's vertices padded to one.

**Vertex streams.** A vertex is 16 bytes (8 position, 8 attributes) and an index 2: they were 20 and 4 (`f32x3` positions, unorm16 UVs, `u32` indices). The G-buffer vertex stage decodes a position with its mesh's bounds (`gather(meshes, o.refs.mesh)`, then `data.decode_position`): 21 bits per axis is a step of 2r / (2^21 − 1), a millionth of the mesh's size. These are the formats `eng.asset`'s `.lasset` files hold, so loading an asset is one copy per section (`render.add_asset`, `render.add_instances`); `render.add_mesh` / `add_mesh_lods` take plain `f32x3` positions and `u32` indices and encode them on the CPU (at most 65536 vertices). See `eng/asset/README.md`.

Changes reach the GPU as **row updates**. Each frame slot has an upload area (`FrameUpload`: the headers, up to 4096 `ObjectUpdate`s and up to 16,384 `LightUpdate`s). The CPU appends to it, and the `apply_updates` and `apply_lights` kernels scatter the updates into the object and light tables. A game that writes rows itself (`reserve_updates`) shares those 4096 with everything else that changed that frame: it gets a shorter slice when fewer are left (check its length), and the renderer counts what was cut (`short[0].cut_frames`, `updates_cut_text`; the editor says it in its status bar and log). The `FrameHeader` carries the view, the live object count and the culling settings; the `LightingHeader` the inverse view-projection, the sun, the cascade splits, the cluster slicing and the live light count; then four `Cascade`s and, per cascade, a `FrameHeader` of its own. The draw count is the GPU's own (see Culling and LOD).

## The G-buffer

What each target holds, for the passes that read it (lighting). Formats are `render.ALBEDO_FORMAT`, `NORMAL_FORMAT`, `MATERIAL_FORMAT` and `DEPTH_FORMAT`; all are cleared to zero, so a zero normal marks a pixel nothing was drawn on.

| Target | Format | Channels |
|---|---|---|
| `albedo` | `rgba8_unorm` | RGB: base color, **linear** (the factor × the base color map, which the GPU decodes from sRGB); A: perceptual roughness (glTF's, the factor × the map's) |
| `normal` | `rg16_snorm` | the world-space shading normal (the normal map applied), octahedral (`data.fold_normal`; `data.unfold_normal` reads it) |
| `material` | `rgba16_unorm` | R packs metalness (8 bits), material visibility (7) and a bit that says the 8 are not a metalness: 0 is unlit, 1 to 127 a leaf (how much light it lets through), 128 skin, 248 on an eye. GB hold emission as RGB9E5, A the surface's row in the material table (`data.row`; an eye's GBA are its own). |
| `depth` | `d32_float` | reverse-Z (1 near, 0 far: `camera.perspective`'s infinite far plane) |

## Materials and textures

Each 112-byte row contains five bindless texture indices and a shared sampler. The renderer supplies flat normal and white fallback textures. Each map uses UV0, scaled, rotated in radians about the origin and then offset. The normal map uses derivatives of its transformed UVs and scales tangent X and Y before normalization.

The material attachment costs eight bytes per pixel, up from one. Lighting combines material occlusion with GTAO for indirect light only. Emission enters HDR before bloom. Unlit surfaces use base color plus emission and skip direct, indirect and stochastic lighting. They still participate in depth, shadows and post-processing.

- **`render.add_asset`** makes an image per texture of the asset (`bc7_srgb`, or `bc5_unorm` for normals and `bc7_unorm` for linear ORM maps), copies every level from the file through staging (a level larger than what staging has left goes in bands of block rows), and rewrites the asset's material rows: map k + 1 becomes the k-th new image's index, and the sampler mode (wrap u, wrap v, nearest; `asset.SamplerMode`) a sampler, made the first time a mode is met (`textures.lane`). `r.texture_count`, `r.texture_bytes` (on the GPU) and `r.texture_raw_bytes` (the same levels as RGBA8) count them; `samples/model` shows them.
- **`render.add_materials`** takes rows with bindless indices of images the caller made (and 0 for none); `data.material(color, roughness, metalness)` makes a row with factors only.
- **Masking and sidedness** are independent. Single-sided opaque geometry uses the fast path. When a mask or double-sided surface is present, culling sorts every pass's draws into two **buckets** (`data.bucket_of`): opaque, and masked or double-sided. Each pass draws each bucket's region of its list with that bucket's pipeline (Culling and LOD), so every object is drawn once. The masked bucket's pipeline disables hardware culling and tests the face and transformed base alpha in the fragment shader. Back-face normals face the viewer. All implicit texture samples and derivatives finish before discard.
- **Normal maps** use a tangent frame from screen-space derivatives of the world position and the UV (Schüler's cotangent frame, `perturb` in `shaders/deferred/gbuffer.lane`): the vertex streams carry no tangents (glTF's `TANGENT` is not stored). The map's X and Y are BC5; Z is rebuilt. glTF's +Y is up in the image, toward decreasing v. Without UV derivatives (no UVs, a degenerate triangle) the surface normal is kept.
- **A texture sampled inside a varying `if` is sampled on every lane.** On the GPU a varying `if` is straight-line code: both sides run, and only loads and stores get a branch around them, not samples (Lane's spec, §9.1). So `if (row has a map) { sample(bitcast(tex2d<f32x4>, handle), ...) }` samples `handle` on the rows without one too, and a handle made of other bits (a frosted pane's frost, a library row's parameters, a sprite's `0 - 1`) is a bindless index of a freed image or of nothing: the driver faults, the whole PC's graphics reset. Choose the handle before sampling, valid on every lane, and use the result only where it means something: `select(has, map, u32(m.base_color_map))` (any row's base color map is a valid texture; `data.transmission_map` does this for the glass). Loads are the other half of the trap: a `gather` inside a varying `if` (or in a function called there, as `deferred.standard`) is masked, and the lanes outside it get no value, so a handle made from what it loaded is garbage on them, and the samples after it are not masked: the frost count pass called `standard` for blended panes only, and the transmitting panes beside them sampled with garbage handles. Load a row at the top of the stage, on every lane, and sample with handles from it. A uniform `if` (`any(...)`, or a uniform condition) is a real branch, but `any` only skips the gang when no lane takes it: the lanes that do not still sample. The same goes for what is read after a varying `return` or `discard`, and for frame data read through a pointer there (`l.clouds`, `l.air`): read such handles at the top of the stage and hand them down (`cloud_shadow.sun_left_by`, `sky.air_by`, `mist_medium.before_by`). Push constants are safe either way. `python tools/shaders/handles.py` finds the reads of this kind that are left, in seconds and without the graphics card (`tools/shaders/README.md`).
- `samples/model --capture prefix` renders an asset once without a window and writes these targets as PNGs (albedo, normal, metalness, roughness).
- **`render.clear_scene`** empties the scene (every vertex, index, mesh, material and object row is free again, and `add_asset`'s images are destroyed; lights and settings stay), waiting for the GPU. It is for a renderer that draws one thing at a time: `eng.assetdb`'s thumbnail thread renders each asset with a headless renderer of its own (`lit`, `readback`, 256 × 256), so the main renderer's frame graph is untouched. `add_asset` keeps the images' handles for it (`texture_images`, a slice in the renderer's arena).

## Adaptive transparency

Standard Surface glass and alpha blends share one forward draw bucket. The
G-buffer and shadow draws exclude them. Editor picking still sees the geometry.
The GPU device must enable `fragmentStoresAndAtomics`. See the
[showroom](../../samples/transparency/README.md) for setup.

After fog and before bloom, both raster passes use the same reverse-Z test
against opaque depth, sidedness and alpha cutoff. The first adds 1/255 to
an R8_UNORM count. A 16 × 16 compute pass saves the opaque HDR background
at covered pixels and schedules tiles with overlap. The second draw uses
clustered forward lighting, sun shadows, the environment probe and fog at
each pane. For an already fogged background B, pane throughput T, surface
radiance L and front fog (F, f), it composes `f L + (1 - T) F + T B`.

* One layer writes directly to HDR. Two or three append to per-pixel
  slots with a 32-bit atomic. An indirect compute pass sorts in reverse-Z
  order and resolves from back to front. Equal depths break ties on the
  packed colors and transmittance.
* Four or more use weighted accumulation for all contributions at that
  pixel and sum optical depth per channel. Very dense stacks can saturate
  the R8 count and eventually overflow fixed-point sums.
* The first glass bucket triggers allocation. Each pixel reserves a background
  word, a cursor and three depth/RGB9E5/RGB10 records, plus R8 coverage.
  Only the count image and dispatch X are cleared globally. Classification
  initializes cursors and overflow sums only where needed. Above 65,535
  possible tiles the resolve dispatch uses a full 2D grid with mask checks.
  The bucket stays resident until renderer teardown, so hiding every pane
  still leaves the count and classification passes.
* A blended surface without transmission can be sheer cloth (`data.light_through`, "Light
  through" in the editor, `KHR_materials_diffuse_transmission` in glTF): the sun and the
  lamps behind it shine through as through a leaf (`deferred.sheer`), spread out and in its
  color, strongest looking toward the light. The sky's light from behind is not added.
* Transparent surfaces do not write opaque velocity or depth, cast shadows,
  or receive local shadow maps. The transmission texture is retained
  on glTF model materials. Standalone `.lmat` files expose the factor.

### Glass that bends what is behind it

A transmitting material with a thickness (`data.finish_glass`; `glass` in an `.lmat`, "Thickness m" in the editor) bends what is
behind it by its index of refraction. Without one it is a thin pane, as it always was, at no cost. Code: `shaders/frost/bend.lane`.

- For each pixel the view ray is bent into the surface, goes through the thickness and out again: as out of a ball where the
  surface curves about as much as a ball that thick, parallel to itself where it is flat. The ray is then followed in 18 growing
  steps until it goes through something in the depth buffer, and that pixel is shown. A ball so turns the scene upside down.
- The count pass writes how many pixels away that is (`glass_bend`, RGBA32F), and the classification fetches the background from
  there, frosted if the pane is.
- What is outside the picture is not known: near its edges, and beyond, the sky's probe is shown.
- What something hides is not known either. A ray that only passes behind an object goes on, and where it then meets nothing,
  what is seen in its direction stands in: a hard edge can show between the two.
- `depth` is how many meters of glass have the material's color: a longer way through is deeper, a shorter one paler. 0: the
  same color everywhere.
- Glass is not seen bent through other glass: it stays where it is. Where bending panes overlap, the nearest one's bend shows.
- Thickness is in meters of the world: an object's scale does not change it.

### Frost

A blended or transmitting material can blur what is behind it, from clear (frost 0, today's
picture and cost) to frosted (1). It is in the material row (`data.frost`, flag `FROST`, bits
16 to 23 of the AO strength word, after AO and the transmission or light-through factor; a
transmission map gives way to it), in `.lmat` files (`"frost"`), in glTF (`extras.frost`, else
a transmitting material's roughness: up to 0.2 clear, 0.8 and above frosted), in the material
editor (**Frost**, with **Blend** or a transmission) and in `write_material`.

In frames with a frosted row, glass and `Quality.frost_levels` above 0 (`frost.lane`):

1. The glass's count pass also writes each frosted pane's mark (RGBA16F, blended with max): its
   frost, the share of the background it blurs, and 1 over its view depth (the nearest
   frosted pane's wins). Glass blurs all of the background; a blended cloth keeps (1 - opacity)^2 of it
   sharp, the gaps between its threads.
2. After the particles behind the glass, before its classification, a stack of the picture:
   level 0 at half size (each texel the mean of 2 x 2 pixels), each further one half of the last
   (a dual-filter downsample), to 1/64 (6 levels; 4 on Medium, none on Low). Colors are
   premultiplied by a weight: 1 for a pixel a frosted pane covers, 0.001 for any other, so what
   stands in front of a pane does not smear into its blur.
3. Beside it, the mean view depth behind the frosted panes over each 8 x 8 pixels (16 of
   them; R16F, an eighth of the size).
4. The classification, which saves each covered pixel's background for the panes, saves it
   frosted: blurred as wide as frost x 0.06 radians of scattering seen over the gap between the
   pane and the opaque surface behind it, over that surface's distance (an arm touching a
   cloth stays sharp, trees far behind go soft), then mixed with the sharp picture by the
   share. Where the neighbourhood (the depth map, as a cubic B-spline) is farther than the
   pixel, the wider blur of what is around spills 40% over it, as scattering does: a near
   thing's outline softens into the far blur around it, and it keeps its own detail. Each
   blur is read from the two levels around its width, each level as a cubic B-spline (four
   bilinear taps), so neither squares nor diamonds show. The level is chosen per pixel, so
   the levels are walked with a uniform index, reading those some lane needs.

Every layer over a pixel then composes over the frosted background, so a cloth's front and
back faces do not blur it twice. The tint is the material's own: glass's transmission is
tinted by its color as before, and a frosted blend tints what it shows through it by its
color as far as it is frosted. With Light through, the light from behind still shines through
the cloth on top of the soft world behind it.

Why a stack and not a separable Gaussian, or a blur accumulated over frames: the width
changes per pixel with the gap behind the pane, which a fixed-radius Gaussian cannot follow
without a pass per width; and a temporal blur smears behind a moving cape. Its cost is not
measured yet on a quiet PC (samples/frost/bench.py); early, noisy runs at 2560 x 1440 gave
0.04 to 0.09 ms for the whole stack.

Known limits: see-through things do not see each other through the blur (the stack is of the
picture before any of them); a pixel takes the most frost and the nearest pane of those over
it; the stack is made whenever a frosted material is in the scene, not only in view.

## The frame

With editor picking enabled, the renderer replays the
visible indirect draws with unjittered positions and a separate reverse-Z depth
target. R32_UINT stores the renderer row plus one, with zero for background.
A compute dispatch reads one requested texel into the frame slot’s stats buffer.
The CPU reads it after the slot wait.

At upload, the editor caches each mesh's local minimum and maximum from its
packed positions. After temporal resolve and before the UI, the selection
pass draws twelve instanced edge quads using the selected object's transform.
It clips them at the near plane, expands them in pixels and samples the ID
pass's depth to dim occluded segments. The ID image is only used for picking.

The ground grid (`shaders/ground`) draws just before the selection box, from
the same depth: one quad on y = 0 around the camera, out to `EditorGrid.radius`
(at least 8 times the camera's height). Its fragment stage computes one-pixel
anti-aliased lines from the world position's derivatives. Each level of ten
fades out as its cells shrink below 12 pixels, and the next one fades in, so
the grid never aliases toward the horizon. It is hidden where the ID pass's
depth is nearer, and limited to `EditorGrid.rect`. `step` 0 turns it off. The
editor sets `r.grid` every frame.

A fully enabled lit frame runs these passes in order. The output path depends on the renderer mode.

```
apply_updates   compute    objects  ← this slot's object updates
apply_lights    compute    lights   ← this slot's light updates
cull            compute    drawn, blocks  ← objects × meshes × the view
scan            compute    offsets, count, stats  ← blocks
build_draws     compute    draws    ← drawn × offsets × meshes
shadow_cull     compute    per cascade, cull with the cascade's header
shadow_scan     compute    per cascade, scan_blocks
shadow_build    compute    per cascade, build_draws
light_cull      compute    visible lights (view space, compacted), their count  ← lights × the view
clusters        compute    cluster counts and lists  ← visible lights × each cluster's box
local_select    compute    one workgroup: the shadowed lights in view, their tiles packed into the local atlas
local_cull      compute    every object × scheduled tiles → the local atlas's draws (an atomic append)
particle_step   compute    a system is set: births and movement, one dispatch a tick, bouncing off the last frame's depth
particle_cull   compute    pages x the view -> keys and slots of the living sprites
particle_sort   compute    radix sort, far to near, and the draw's arguments
gbuffer         graphics   albedo, normal, material, depth ← one indirect multi-draw, `count` draws
occlusion x5    compute    plan, mid-frame farthest depths, retest and the second draw list (Occlusion culling)
gbuffer (late)  graphics   what the first pass left out by mistake
terrain         graphics   a terrain is set (terrain_* passes): its patches chosen, drawn, the hidden ones tested again
grass           both       something grows on it: the frame's blades made, then drawn
plants          both       trees stand on it: listed for the camera and each cascade (plants_make), drawn (plants_draw, plants_shadow)
depth_range     compute    per 64² tile, the nearest and farthest covered depth → stats (the split range)
ao_depth        compute    depth → weighted linear AO depths and nearest reverse Z for SSR and SSGI in separate R32F images, and the farthest for the next frame's occlusion culling
contact_shadow  compute    `Lighting.contact_shadows`: depth marched toward the sun -> R8 visibility
shadow × 4      graphics   the shadow atlas, one quarter per cascade ← the cascade's draws, positions only
local_shadow    graphics   the local atlas, scheduled tiles in one indirect multi-draw, positions only
gtao            graphics   depth, normals, STBN and the depth levels -> visibility and view depth
temporal_ao     graphics   current AO, depth and previous AO -> resolved AO and current depth
sun_shadow      graphics   PCSS only, RG8 visibility and width
shadow_blur     compute    PCSS only, both bilateral filter axes -> R8 visibility
compose         graphics   G-buffer, shadow atlas or PCSS mask, lights, clusters, AO, environment -> linear HDR
stochastic_resolve graphics   Quality.stochastic: the sampled lights' history -> added into HDR
gather_light    compute    diffuse_gi voxel: the screen probes -> each pixel's diffuse light, before compose
gi_trace        compute    one diffuse ray per 3x3 pixels, plus receiver normal and depth
gi_temporal     compute    bilateral filter and temporally accumulate incoming radiance and coverage
gi_composite    compute    joint bilateral upsample and replace the covered part of diffuse IBL
ssr_trace       compute    one visible GGX reflection ray per 2x2 pixels through Hi-Z
reflect_rays    compute    specular_gi ray_traced: a ray for each block ssr_trace did not answer
reflect_shade   compute    the light on what those rays hit
ssr_resolve     compute    four nearby hits and the radiance pyramid -> radiance, confidence and distance
ssr_temporal    compute    reproject, reject and clip history -> filtered half-resolution reflections
ssr_composite   compute    replace specular IBL and generate next frame's radiance pyramid
decals          compute    there are decals; after what is solid and before drift, plants and grass: over albedo, normal and material
skin_find       compute    a loaded material has skin: the 16x16 tiles with skin that is near enough, listed
skin_light      compute    those tiles only: the light that goes into the skin, without its color
skin_across     compute    those tiles only: that, spread along one axis
skin_down       compute    and along the other -> what it changes, in the skin's color, into HDR
water_take      compute    water is in view: the lit picture and its depth, copied (water_shrink: and at a quarter of the size)
water           graphics   the surface -> HDR, depth and velocity, before the clouds, the sky and the fog
hair_make       compute    hair is put on some head, before compose: strands, volumes, their light, the shadows they cast
hair_draw       graphics   after the sky: the strands, into samples of their own, resolved
hair_lay        graphics   that over HDR; its depth and velocity where it covers most of a pixel
particle_depth  compute    Quality.particle_half: the nearest of 2x2 depths
particle_pane   graphics   with glass: its nearest depth as a depth buffer of the sprites' size
particles_back  graphics   the sprites behind the nearest pane -> HDR, before the glass (oit_* passes)
particles_front graphics   the rest -> HDR, after the glass
particle_blend  graphics   Quality.particle_half, after each of the two: the half-size image over HDR
dof_setup       compute    `Lighting.depth_of_field`: HDR -> half size with circles of confusion, tiles
dof_reach       compute    the largest circle in front that reaches each tile
dof_gather      compute    what is in front of the focus and what is behind, blurred
dof_settle      compute    both into their history
dof_blend       graphics   over HDR
dof_fine        compute    small circles, at full size
dof_lay         graphics   those in place of HDR
motion_setup    compute    `Lighting.motion_blur`: velocity and depth -> how things move while the shutter is open, tiles
motion_reach    compute    the fastest motion that reaches each tile
motion_gather   compute    the blur at half size
motion_even     compute    unless Quality.motion_half: the blur of tiles that move as one, at full size
motion_blend    graphics   over HDR
bloom_down x5   graphics   HDR -> half through 1/32 resolution
bloom_up x4     graphics   tent reconstruction with detail from each finer level
tonemap         graphics   HDR and bloom -> perceptual sRGB SDR
[view]          graphics   in place of tonemap, a tool's view mode (eng.render.debug) -> SDR
msaa_split      graphics   Desc.samples > 1, after all solids: the nearest samples -> G-buffer
msaa_blend      graphics   after the fog: pixels several surfaces cover, mixed; msaa_lay puts them back
smaa_edges      graphics   color edge detection in perceptual sRGB
smaa_weights    graphics   orthogonal + diagonal + corner weights (AreaTex / SearchTex)
smaa_blend      graphics   SMAA 1x neighborhood blending into alternating SDR target
taa             graphics   SMAA T2x 2-phase perceptual resolve -> sRGB swapchain or lit image
fxaa            graphics   FXAA from the tone-mapped image -> sRGB swapchain or lit image (in place of display)
[overlay]       graphics   UI on the same attachment, timed separately (window)
[present]       -          swapchain image → presentation    (window)
[readback]      transfer   the lit image → host-visible buffer  (headless capture)
stats / host    -          stats (and readback) → the CPU, after the frame's semaphore
```

The G-buffer frames (used by `samples/gbuffer` and `samples/model --capture`) stop after `gbuffer` (and copy albedo, normals and metalness out).

- **On-demand baking.** At the first `end_frame` and whenever the active features change, `frame.build` assembles the passes. `graph.bake` walks them twice to find the end layouts and then the steady-state barriers. Hard and PCF share a graph and select their pipeline during recording. Changing settings requires no idle wait.
- **One recording per frame.** `begin_frame` waits for the slot. After acquiring the window image, if any, `end_frame` records that slot's command buffer with `.once` and submits it. The CPU records fixed-size dispatches and indirect draws regardless of the object count.
- **Layout tracking.** Before pass zero, the renderer transitions persistent images from their tracked layouts to the graph's expected layouts. Unused images retain their layouts. A graph change also synchronizes prior readers whose stages may differ. Resize waits for the GPU and recreates window-sized images in discard layout. The shadow atlas survives. The acquired image follows the graph's separate discard-to-present path.
- **Optional work.** Zero bloom skips the pyramid and binds HDR as both tone-map inputs. Zero AO strength or radius skips GTAO and its resolve. When TAA still needs prior depth, a depth-only pass writes the history pair using the AO shader's early return. With AA disabled, a display pass converts the raw SDR image for output and the overlay.
- **Timestamps.** Each submission stores the graph generation in its slot. After a switch, the profiler waits for a matching slot and resets its averages, including when frozen.
- **A pass several times.** A `graph.PassDesc` has an `arg` (`Graph.args`): the shadow pass is listed four times, with its cascade as the argument, so each cascade has its own barriers and its own timestamp (`render.pass_ns_at`).

## Culling and LOD

Every mesh has a bounding sphere and up to four LODs, each a range of the mesh's indices over the mesh's one vertex range, with its geometric error in object units (LOD 0 is the full mesh, error 0). `render.add_mesh_lods(&r, positions, attrs, indices, lods: []const data.Lod, bounds: f32x4)` loads one; `render.add_mesh` is the one-LOD case, with the sphere computed from the positions. `shapes.sphere_lods` builds a sphere at several tessellations in one vertex range.

The frame decides what to draw in three compute passes, over the object table's full capacity (lanes past the live count turn off), so recording needs no CPU readback of the draw count:

- **`cull`**, a lane per object: the object's world-space sphere (from `pos_scale`, the rotation and the mesh's sphere) against the six frustum planes taken from `view_proj` (with the infinite far plane of `camera.perspective`, the far plane never culls). Then the LOD: the coarsest one whose error, projected at the sphere's nearest view depth, covers at most `lod_error_px` pixels. The verdict goes into `drawn`, and each workgroup's count of visible objects per LOD into `blocks`.
- **`scan_blocks`**, one workgroup: per draw bucket, the blocks' exclusive prefix sum into `offsets` (in place over each block's count), the bucket's total into `count[b]` (at most the bucket's capacity), and the frame's `DrawStats`.
- **`build_draws`**, a lane per object again: each visible object writes its draw into its bucket's region, at its block's offset plus its rank among the block's objects of that bucket (`prefix_add` across the gang, gang totals across the workgroup).

**Buckets.** A pass's draw list is split into `FrameHeader.buckets` equal regions, bucket b's at `b × bucket_capacity` (capacity: the list's size over the bucket count), and the CPU records one `draw_indexed_indirect_count` per bucket with that bucket's pipeline: the region, and `count[b]`. A view bucket selects a surface definition and coverage or the shared forward transparency pipeline. Shadow views use coverage buckets. The limit is `data.MAX_BUCKETS` (32). The CPU never reads a count, and does not track which object uses which material: regions are equal, so a scene with more visible objects of one bucket than its region holds drops the rest, as a cascade's list always has past `MAX_SHADOW_DRAWS`. The local atlas's `local_cull` appends with an atomic count per bucket into the same kind of regions.

The compaction is a prefix sum rather than an atomic counter, so the draw list comes out in object order in every bucket, every frame. Workgroups past the live rows return at once, and the scan stops before them.

`render.set_culling(&r, render.Culling{ frustum, lod, lod_error_px, .. })` changes it between frames (occlusion adds and removes passes; the rest are header fields). `r.stats` is the `DrawStats` of the last finished frame of this slot (two frames late), and `r.pass_ns` / `render.pass_ns(&r, frame.Pass.cull)` / `r.gpu_ns` its GPU time per pass, from timestamps written after every pass (`Desc.timestamps`, on by default). The editor and lights sample both expose the GPU profiler. It reads individual timestamps in graph order, including the overlay that continues the tone mapping rendering scope. Pass times include the barriers before each pass. The present and host rows cover GPU barriers only.

### Occlusion culling

What others hide is not drawn, in the view and in the sun's cascades (`shaders/occlusion`,
`render/occlusion.lane`). Two passes, so nothing is ever late: what the first pass leaves out by
mistake the second draws in the same frame, and the picture is the one without culling.

```
cull (first)      every object: out of view, over no pixel's centre, or behind the last frame's
                  farthest depths (a guess). The rest is the first draw list.
gbuffer           the first list
occlusion plan    how much the passes below have to do: nothing at all if the guess dropped nothing
occlusion depth   the farthest-depth pyramid of what is drawn so far
occlusion retest  what the guess dropped, against that: the second draw list (late scan, late build)
gbuffer (late)    the second list, over the first
depth levels      with the AO and SSR pyramids: the finished frame's farthest depths, the next guess
```

**One dispatch, three pyramids.** The guess needs the farthest depths of the finished frame. The
depth levels pass (`shaders/ao/depth.lane`) already reads every depth for GTAO's weighted mean and
SSR's nearest, so it writes these as a third output, for +0.008 ms at 1440p. The second pass needs
a pyramid of the first pass's depth, in mid-frame. That one cannot be shared: its depths are not
the frame's yet, and AO and SSR want the finished ones. It is a dispatch of its own
(`far_depth`, 32 x 32 pixels a group like the shared one) that writes only this pyramid and is
dispatched indirectly, so a frame whose guess dropped nothing skips it. The whole mid-frame part
(plan, pyramid, retest, lists) costs 0.038 ms at 1440p. Without AO, SSR and SSGI there is no
shared pass, and `far_depth` runs again at the end. The pyramid lives in a buffer, not in mips:
level 0 has a texel per 4 x 4 pixels, and sizes that are not powers of two keep every pixel.

**Why it cannot drop what shows.** Only the retest decides. It takes the object's box (turned with
it, a little larger than its vertices), the pixels it could cover out to a tenth of a pixel more,
and drops it where its nearest point is behind the farthest depth of all of them: at most 4 x 4
texels of the level that spans it. A box that crosses the near plane is always drawn. What is
smaller than a pixel is dropped only where it covers no pixel's centre. Moving, skinned and
alpha-tested objects go through the same test: a mask's holes are in the depth buffer, so they hide
nothing. A camera cut, a resize or a new scene makes a bad guess, not a wrong picture: the second
pass then draws more.

**The sun.** The cascades use the same kernels, as views of their own: what is behind others from
the sun changes no texel of the map. A cascade folds its depth once a frame, between its passes,
and that pyramid is the next frame's guess too. A cascade where little is hidden
(`SHADOW_WORTH`, 256 objects) is only asked again every 16th frame.

**When it runs.** From 256 objects in view on, a patch of the terrain counting as one
(`OCCLUSION_LEAST`; for the sun, objects in the far cascade).
Below, the passes are not in the frame at all.

**Glass** is culled by the same tests, with everything else, and its draws come from both lists. It
hides nothing. **Local lights' shadow maps** are not occlusion culled: their tiles are cached, and
only what moves draws them again.

**Seeing it.** `Culling.occlusion`, `.shadow_occlusion`, `.lod` and `.freeze` (the draw lists stay
as they are while the camera flies on), `.count_triangles`; `r.occlusion_stats` beside `r.stats`;
"Occlusion", "Shadow occlusion" and the late passes in the profiler; the "Culling and LODs" view
(`eng.render.debug`); the editor's View & Stats panel; the `culling` command for tools.

**Proved, not assumed.** `samples/city --prove` draws 252 frames without it, with it, and without it
again: five times walking speed, 37 degrees a frame, a jump every frame, flights through walls, a
nose on a railing, houses that vanish and come back. The depth buffer's bits and the shadow maps'
bits are the same in all 252. The lit frames are the same but for a few pixels in a few frames, and
such pixels also differ between two runs without culling. They are surfaces with the same depth to
the last bit, where the GPU keeps whichever comes first.

**Results.** `samples/city --bench`: 16,144 entities, 2560x1440, High, AMD Radeon RX 7900 XTX. GPU
times in ms, averaged over 840 frames of the camera's path:

| | neither | LODs | occlusion | both |
|---|---|---|---|---|
| **GPU frame (ms)** | 7.506 | 6.959 | 6.457 | 6.233 |
| G-buffer | 1.428 | 1.170 | 0.758 | 0.757 |
| Culling: frustum, LOD, draw lists | 0.016 | 0.016 | 0.019 | 0.019 |
| Occlusion: plan, middle pyramid, retest, second lists | 0.000 | 0.000 | 0.038 | 0.038 |
| Depth levels (AO, SSR and occlusion pyramids) | 0.032 | 0.032 | 0.040 | 0.040 |
| Sun shadows | 4.829 | 4.580 | 4.380 | 4.193 |
| AO, lighting, sky, glass | 0.679 | 0.666 | 0.641 | 0.642 |
| The rest (anti-aliasing, bloom, output) | 0.609 | 0.609 | 0.601 | 0.605 |
| Draws | 5,359 | 5,359 | 1,349 | 1,349 |
| of them by the second pass | 0 | 0 | 115 | 115 |
| Triangles (M) | 8.786 | 4.996 | 2.445 | 1.732 |
| CPU (ms) | 0.367 | 0.366 | 0.412 | 0.414 |
| Sun shadows: culling | 0.035 | 0.035 | 0.038 | 0.038 |
| Sun shadows: the cascades' maps | 4.449 | 4.192 | 3.923 | 3.731 |
| Sun shadows: filtering | 0.366 | 0.368 | 0.373 | 0.374 |
| Sun shadows: draws | 21,993 | 21,994 | 14,918 | 14,919 |
| Sun shadows: occlusion (plan, pyramids, retest, second lists) | 0.000 | 0.000 | 0.065 | 0.065 |

Held views, GPU frame in ms, and what is drawn:

| View | neither | LODs | occlusion | both | faster | draws | triangles (M) |
|---|---|---|---|---|---|---|---|
| street | 8.12 | 7.37 | 6.65 | 6.38 | 1.27x | 8,623 to 910 | 15.50 to 1.25 |
| crossing | 7.33 | 6.76 | 6.35 | 6.10 | 1.20x | 4,747 to 956 | 8.91 to 1.22 |
| room | 7.12 | 6.56 | 5.84 | 5.68 | 1.25x | 4,956 to 304 | 9.03 to 0.35 |
| plaza | 7.78 | 7.17 | 6.78 | 6.50 | 1.20x | 5,906 to 1,629 | 11.06 to 2.36 |
| over the roofs | 11.08 | 10.46 | 9.69 | 9.13 | 1.21x | 14,587 to 6,090 | 20.56 to 6.46 |
| meadow (open) | 5.92 | 5.39 | 5.84 | 5.39 | 1.10x | 642 to 585 | 2.98 to 0.50 |

Everything occlusion culling adds comes to 0.12 ms here: 0.05 for the view and 0.07 for the sun.

What is left is not the number of draws. With both on the view has about 1,350, and 17 ns each is
0.02 ms. The shadow maps are the largest part, and their cost is vertices: bevelled pieces with
split normals and UVs (paving, walls, floors) keep all their triangles at every LOD, because the
simplifier only reuses the vertices a mesh has ([eng.asset](../asset/README.md)). Instanced draws
would save the command processor's part of some 15,000 shadow draws, at most about 0.25 ms.

### Measured

`samples/culling --bench --objects N`: N objects (6 in 7 a sphere with LODs of 1024, 256, 100 and 36 triangles, the rest a 12-triangle cube with one LOD) on a field, the camera flying over it at 1600×900, 1024 object updates a frame. The same 150-frame flight in each mode, after 30 frames of warm-up; GPU times from timestamps, averaged. AMD Radeon RX 7900 XTX. (Measured before lighting: in a window the frame now also culls and draws four shadow cascades and lights the image, see Lights and shadows.)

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

### Terrain

`render.set_terrain(&r, &field, layers)` draws a height field ([eng.terrain](../terrain/README.md));
null takes it away, with its passes and its memory. The caller edits the field between frames and
only what changed is sent. Code: `terrain.lane`, `shaders/terrain/`.

**Geometry.** Patches of 16 x 16 cells, drawn instanced from one index buffer, with no vertex data:
a vertex reads its height. A compute pass walks the quadtree from the coarsest level and cuts a
patch into four while the camera is nearer than its level's range, dropping what the frustum or the
occlusion pyramid hides (the two passes of the occlusion culling, so the ground hides objects and
objects hide the ground; `r.terrain_stats` counts them). Within a level the odd vertices slide onto the parent's as the patch
nears the end of its range, which is why there are no cracks and nothing pops. Coarser levels
average the heights around a vertex: taken one by one, a distant cliff turns to teeth. The nearest level is
the terrain's own triangles, the ones physics uses.
Mesh shaders or tessellation would bring finer triangles than the data has, which the materials'
normal maps already show; a clipmap of rings is as cheap but has no good way to leave out what is
hidden, and here a hill hides much.

**Materials.** Each sample of the ground names one material and how firmly it holds, one byte.
A pixel lies among three samples and blends the two that weigh most, by weight and by the
materials' own heights: gravel stays between stones, grass grows over a path's edge. So a pixel
costs at most 6 texture samples, however many of the 31 materials the terrain has. Each sample also
turns and shifts its material by chance, which hides the repetition, and lays it on the plane that
suits its slope: cliffs cost no more than meadows, without triplanar sampling.

**Distance.** Where a pixel covers more than about a third of a sample, it takes the far map: five
levels (up to seven on a land over 20 km) of 768 x 768 around the camera with the blended color and roughness, filled in strips as
the camera moves. Drawn all from the far map the ground is cheaper still, but blurred near the
camera; drawn all from the materials it costs about
the same, with two of them a pixel where a pixel covers many samples. The default uses both.

**Measured.** `outdoor.exe --bench`: 4 x 4 km at 1 m, six materials, a 40 s flight that begins at
walking height; 1440p, RX 7900 XTX, medians in ms.

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| The flight: geometry, materials, culling | 0.29 | 0.32 | 0.35 | 0.35 |
| Looking down at the feet | 0.35 | 0.35 | 0.34 | 0.33 |
| From 400 m up, where nothing is hidden | 0.17 | 0.26 | 0.42 | 0.66 |
| In the sun's cascades (budget 0.20) | 0.05 | 0.06 | 0.06 | 0.06 |
| Occlusion culling, all of it | 0.05 | 0.03 | 0.03 | 0.03 |

The budget is 0.60 at High. In a run with nothing else on the GPU the flight's 99th frame of 100 took
0.59 and its worst 0.63, just over. With other programs drawing, single frames of any pass take up to
1 ms more. The cascades' worst was 0.10 to 0.42 in different runs, over its budget in some. A low sun
raises them to 0.09. Leaving out what hills hide saves 0.07 of the flight's draw and 0.10 of the view
at the feet, before the 0.03 it costs. CPU time does not differ measurably from the same frame without
the terrain. GPU memory: 50.7 MB of heights, materials and bounds, 11.8 MB far map, 8.9 MB lists and
uploads; without a terrain, none, and no passes.

What was tried, at an earlier setting (160 samples of full detail): materials only 0.30, both 0.30,
the far map only 0.11 but blurred underfoot. Drawing from a cached blend near the camera too would
need texels of a few millimeters there, so it was not built. Full detail to 160, 256 and 512
samples costs 0.30, 0.35 and 0.40; at 160 distant cliffs turned into mounds.

**For rays** it is there as coarser chunks around the camera, built only while something traces
([the ray scene](ray_scene/README.md)): ray-traced reflections and the path tracer see it.

**What it does not do yet.** Local lights' shadow maps do not see the terrain. Its far map holds no
normals, so distant ground is lit by its shape alone.

### Grass

`render.set_grass(&r, kinds, of_layer)` grows grass on the terrain's materials; none takes it away with
its passes and memory. Code: `grass.lane`, `shaders/grass/`. The scene's terrain does this itself
([eng.terrain](../terrain/README.md)). It follows Eric Wohllaib's "Procedural Grass in Ghost of
Tsushima" (GDC 2021), from what is generally known of the talk; neither slides nor video were at hand.

**No blade is stored.** Each frame compute passes choose the squares of ground in view, then work out
every blade: where it stands (a grid of 16 a meter, each cell its own by hash), what grows there
(the ground's own material byte, so rules, paint and paths decide), its height, lean and tuft, and how
wind and feet bend it. What is in view and not hidden goes into two lists: near blades of 7 rows of
vertices, others of 3. A blade is 32 bytes and a quadratic curve. The CPU sends 4 KB a frame, whatever
grows.

**Distance.** Past `grass_near` a cell of 2 x 2 keeps one of its four blades, past twice that again. The
three that go shrink into the ground at their own moment while the fourth widens, so no ring shows
and nothing pops. No blade is thinner than 1.4 pixels, and blades take the ground's normal and the
grass's mean color as they get small, or a field would glitter. The terrain has that color too: in its
far map, and between the blades where they are thinned.

**No glitter in the sun.** From where a blade is 2.8 pixels wide to 0.7 (some 8 to 30 m at 1440p), a pixel shows one of several blades, and
each had its own normal: white specks against a low sun, others each frame. There a blade takes the normal all of them have together,
turned to the eye as the side one sees of each is (not the ground's, which made a far meadow a third brighter), and the gloss
widens to match. It goes by a blade's width in pixels, so it holds at any resolution and field of view.
Measured in the Outdoor sample at High and Low, 1080p, a slow sideways move under a clear low sun ahead: past the nearest
blades, pixels that flash for one frame fall by about a third to a half, and the field is up to 5% darker. The pass costs the same
within the noise (0.32 ms at 1440p). Medium and Ultra are not measured. The moving edges of the blades still flicker: that is
anti-aliasing's work, not the gloss's.

**Hiding.** Squares and blades are tested against the depth pyramid of this same frame (Occlusion
culling), after the ground and the objects are drawn, so nothing arrives a frame late.

**Light.** The G-buffer marks a surface as a leaf and how much light passes it (`data.leaf`): the sun
shines through from behind, and shadows are looked up on the side it is lit from. Blades are not
drawn into shadow maps. They shade each other with contact shadows, which a scene has to switch on.

**Wind and feet.** The scene's wind (`eng/wind`) bends them: fronts cross the field, the blades lie over as
one passes and spring back, and are paler while they lie. Beyond the blades the ground carries that brightness on. `render.press_grass(&r, { id, at, radius })` each frame lays grass down around something; it
rises again over some seconds. The scene does it for characters and moving bodies. The map of what
lies is 32 x 32 m around the camera and is only updated while something lies in it. Motion vectors have both.

**Measured.** `outdoor.exe --bench`, 1440p, RX 7900 XTX, medians in ms, making and drawing together:

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| Budget | 0.35 | 0.65 | 1.00 | |
| The flight | 0.03 | 0.06 | 0.10 | 0.16 |
| A meadow to the horizon | 0.13 | 0.20 | 0.33 | 0.46 |
| Looking down at the feet | 0.20 | 0.28 | 0.41 | 0.55 |
| Blades in the meadow | 36,000 | 100,000 | 258,000 | 402,000 |

The worst frame at High was 0.6; in a second run 1.2, where every pass took twice as long for a moment.
(With trees in the scene, which hide some of it; the count of blades is from before the trees.) GPU
memory: 20.5 MB. Eight
things walking through it cost nothing measurable.

**What it does not do yet.** Contact shadows cost more over it: 0.27 ms in the meadow.
A still camera sees fine blades flicker by about 2 of 255 from frame to frame (0.3 without grass),
because the temporal anti-aliasing blends only two frames. Lamps do not shine through leaves, only the
sun does. Voxel GI, ray tracing and reflections beyond the screen have no blades.

### Trees and plants

`render.set_plant_kinds(&r, kinds)` and `render.set_plants(&r, &stand)` draw what stands on the terrain; none takes it
away with its passes and memory. Code: `plants.lane`, `shaders/plants/`. The scene's terrain does this itself.
What a model is made into and where plants stand: [eng.plants](../plants/README.md).

For live terrain, `render.set_plant_tiles` takes the stand from `plants.pack_tiles` and the terrain
origin and width. Keep the stand alive until unmount. The renderer stages changed tiles and old
and new cluster ranges in the next frame's retired upload slot. Queue barriers order copies against
earlier reads. The canopy stays on a fixed terrain grid. Its dirty rectangle includes removed crowns
and is rebuilt from overlapping tiles in tile order. Replacing models still waits for outstanding frames.

**Close by, leaves are modeled; behind that, twigs are cut-out pictures; far, the whole tree is one.** All three come from
the same outlines (`shaders/plants/leaf.lane`), so nothing changes shape between them.

**Distance.** Two numbers decide: how long a middling leaf is on the screen, and how tall the plant is.

| | It is drawn as |
|---|---|
| a twig over 100 pixels | twigs of seven modeled leaves, with folds and veins (needles: as the next) |
| 9 to 100 | every twig, a cut-out picture |
| 5 to 9 | the outer twigs, over a small dark hull in the crown's middle |
| 3 to 5 | a third of them |
| the plant under 110 pixels tall (55 for one under 5 m, 27 under 1.2), or a leaf under 3.2 | a picture |

**Leaf shapes** (`leaf_masks.lane`). A picture of a twig is 256 x 256 texels: coverage, where on its leaf a place is
(for veins), and a hue, so that leaves of one twig differ in color. One is made for each shape in use, when kinds are set.
Pictures are drawn twice, first depth alone with the cut, then color where the depth is equal: no pixel is
shaded for a leaf that another hides.

**Kinds with a leaf picture of their own** show it on the model's cards at every distance until the whole plant is a picture,
and their far pictures hold colors too. They have no hull behind the leaves: fewer cards farther off are larger ones
instead. The smaller mips of a cut-out picture keep as much of it as the first one has (`bc.keep_cover`), so crowns do not
thin with distance; pictures imported before that get it when they are next converted.

**The pictures of plants** (`impostors.lane`, `shaders/plants/far.lane`): each shape seen from 7 x 7 ways over the upper half of
a sphere, 128 texels a tile (64 for what is under 5 m, 32 under 1.2), made on the GPU from the plant's own wood and leaves when kinds
are set. They hold normals, how open a place is to the sky, coverage, depth and what is leaf: no color and no light, so
kinds of one shape share them and the sun, the clouds and the tints light them as they do leaves. All of it is stored
times coverage, so the mips are right down to a tree of 4 pixels.

A pixel takes one of the three ways nearest to the view, by a chance that lies on the plant: a blend of three makes
smooth lumps of crowns, and a chance on the screen boils (at rest 2.3 levels of 255 from frame to frame, against 0.35 now
and 0.34 for the leaves themselves). A picture comes in before its leaves go, from where the crown is thickest. Against
the same trees drawn with leaves for as long as can be, they cover within 5% as much. Near the change they are within 6% as bright;
farther off maples are up to 21% brighter, and pines in a low sun up to 28% darker.

`Quality.plant_picture_mb` is the room for them (Low 32 MB, else 128): the lowest plants get coarser ones first, and at 0,
or where they do not fit, there are none and far plants are leaves and then hulls. Colors change without making them anew.

**The shade under woods** (`canopy.lane`, `shaders/canopy`): the sun's shadow maps end at `Lighting.shadow_distance`. Beyond,
a map from above of how much the crowns cover, and how high, darkens the ground under them, the crowns' feet, and what
lies behind a wood as the sun stands. One texture, 1024 texels at most, made when plants are set; two reads of it a pixel.

**Made on the GPU, each frame.** Compute passes test clusters of 64 plants against each view, then each
plant in them, against the depth pyramid of this same frame too, and write one list of parts for the
camera and one for each sun cascade. 21 indirect calls show them, whatever grows. The CPU sends a
constant buffer.

**Shadows** come from hulls and wood, and leaves close by: three solid leaves for a twig, one farther off, and no
cut-out picture, which would cost a shader for each pixel of each cascade. In a shadow map a crown is a little smaller than the
one the camera sees, or it would lie in its own shadow.

**Light.** Leaves and hulls are marked as leaves in the G-buffer: the sun shines through them, and ambient
occlusion found on the screen darkens them by 60% at most, since a leaf in front of a leaf is no wall.

**Wind** (`eng/wind`) leans the whole tree as a front passes, and it swings back past where it stood: tall ones slowly,
saplings quickly, firs less than maples (`give`). Branches follow later, the further out the later, and leaves flutter
most at the front and turn their paler sides out. How far over is worked out once a plant (`place_plants`), and has an
end: a storm holds a tree over and shakes it, no further. Branches stop where a tree is under 70 to 140 pixels tall and
the lean under 5 to 10; the brightness goes on to the horizon. Shadows and motion vectors have all of it but the
brightness. All the wind's readers together cost 0.04 ms at a forest's edge at 1440p (RX 7900 XTX, High); water's share
is not measured.

**In the air** (`drift.lane`, `shaders/drift/`; the scene's `wind_leaves`, `wind_trails` and `butterflies`, each 0 to 2, and
the quality's `drift`): what drifts in the same wind within some 30 m of the camera. The GPU moves it all, a lane a thing, from
one page of numbers a frame; nothing of it reaches the CPU, so a game cannot ask for it.
- *Leaves*, up to 1,024 (2,048 at most): a gust tears them from the places, in the shape and in the color of real leaves
  on the side of a crown that is down the wind; the harder it blows the more, and a few fall in a calm. They tumble, are lifted by
  eddies, land on the terrain, lie some seconds, and may go up again with the next gust. In long grass they sink out of sight.
  Conifers, bushes and bare trees give none.
- *Butterflies*, up to 32 (64), go from flower to flower and sit on them, by day, and stay away from winds over 6 to 11 m/s.
- *Wind trails*, up to 4 (16): a point rides on a front, a little faster than it, weaves over the land and may curl once; a thin
  ribbon through where it was in the last two seconds, thickest near its head. They are lit like haze and drawn over the
  picture after the particles, without fog.

Leaves and butterflies are in the G-buffer with the plants, so sun and shadow fall on them; they cast none themselves. With all
three at 0 (or without wind, but for butterflies) there are no passes. At 2560 x 1440 on a Radeon RX 7900 XTX, High and the default settings in a wind of 5 m/s, they take
0.02 to 0.03 ms of the GPU: 0.013 to move, 0.002 for the trails and 0.007 to 0.018 more in the plants' pass (`outdoor.exe
--air-bench --wind 5`: with and without in turn; other programs were running). What the CPU does for them was lost in the noise.
The budget is 0.10 ms at High. They are no effects of `eng.particles`: those
can ride the wind too (petals, dust, spray: [what the wind carries](../particles/README.md#what-the-wind-carries)), but cannot start at a
tree's leaves, land only where the camera sees, and have no ribbons.

**Measured.** `outdoor.exe --bench`, 774,316 plants on 4 x 4 km (361,000 trees and bushes, the rest clumps of flowers), 1440p,
RX 7900 XTX, ms: medians. Other programs drew at the time, so worst frames are not known. Budget to draw them:
0.50 at Low, 0.70 at Medium, 1.00 at High; for their shadows 0.50 at High.

| Drawn into the G-buffer | Low | Medium | High | Ultra |
|---|---|---|---|---|
| Forest edge, trees to the horizon | 0.60 | 0.70 | 0.88 | 1.24 |
| Conifers on a slope | 0.50 | 0.55 | 0.86 | 1.21 |
| In the wood | 0.41 | 0.45 | 0.83 | 1.16 |
| Leaves close by | | | 0.63 | |
| From above, as over a table | | | 0.43 | |
| A meadow of flowers | | | 0.26 | |

Low misses its budget. Choosing plants takes 0.03 to 0.08 more, and the sun's cascades, 0.03 to 0.09 at Low, 0.07 to 0.20 at Medium, 0.05 to 0.35 at High (Ultra: up to 0.62).
Flowers take about 0.12 of a meadow's frame, shadows included. Leaves with shapes cost 0.1 to 0.2 more than plain ones did.
On the CPU trees cannot be told from noise; ground, grass and trees together take about 0.14 ms a frame,
over the 0.10 they were to stay under. GPU memory: 79 MB, of which the pictures and the map of crowns are most;
the pictures of twigs are 0.35 MB a shape.

**What it does not do yet.** Ray tracing and local lights' shadow maps have no trees; reflections beyond the
screen only where voxels bring them. Only the sun shines through leaves. From
straight below, a far tree shows its side. Turning around a far tree, its leaves trade places between two ways.

### Season

One number at each place, 0 to 1, that plants, grass and the ground go by, so that a wood turns from autumn to
spring as a game says, all of it or in one circle:

```lane
l.season_outside = 0.0;                 // everywhere
l.season_inside = 1.0;                  // and in the circle
l.season_center = f32x2(x, z);
l.season_radius = grown;
l.season_soft = 6.0;
render.set_lighting(&r, l);             // each frame, if it grows
```

It lies in the frame's numbers (`data.Season`, `data.season_at`): changing it each frame makes nothing anew, no
plants, tiles, pictures or maps, and shadows are of the same frame. With `season_soft`, the edge lies inside the radius, so a
radius of 0 is nowhere. What a season does is said by what stands there, and without that it does nothing:

- **Plants** (`PlantKind`), by the season at their foot. `late`: the leaves' tints at 1. `gone`: the share of its leaves that a
  plant lacks at 0 and at 1, always the same leaves, with its shadow and the dark inside of its crown; far pictures lose
  as much and one sees through. `from`: a kind that is there only from a season on, each plant coming up at its own moment.
- **Grass**, by the season at a blade's root: `late_root` and `late_tip`, as far as `late` says.
- **Ground** (`GroundLayer.turns`): the layer that a layer is at 1. In between they lie in patches, the higher parts of the
  new one first, and grass goes and comes blade by blade with it. From afar the ground's mean color goes over.
- **Surface materials** read it as `SurfaceInput.season`.

There is one circle. Voxels (bounced light), rays, the shade of far woods and what walks or collides know nothing of it: they have
the land as it is at 0.

**Measured.** `outdoor.exe --bench`, 1440p, RX 7900 XTX, High, medians in ms, the best of three runs. Without a season it costs
nothing (the ground then has the stage it had). The ground costs 0.02 more in a meadow with a circle or all of it at 1, 0.04 at a forest edge, and
0.18 where all one sees lies between the two, which reads two materials a sample. Plants cost 0.02 more at most. What
comes with a season costs as it does anywhere: grass on a wood's floor 0.25.

### Wetness

`Lighting.wetness`, 0 to 1, is what rain does to all that is lit: its color is darker and its roughness less, most of all
where it lies level (`data.wetted`, when the G-buffer is shaded). It is one number of the frame, so it may change every
frame and costs a few multiplications a pixel. It knows no roofs, and water, glass and bounced light are as they are.

### Cloth

`render.set_cloth_patterns(&r, patterns)` and each frame `render.put_cloth(&r, piece)` move flags, banners and clothes
([eng.cloth](../cloth/README.md) makes a pattern of a mesh). Code: `cloth.lane`, `shaders/cloth/`. One pass, `cloth`, after the skinning
passes and before culling. Without cloth in view it has nothing to do.

**It is a skinned mesh to everything else.** A cloth has a mesh row, vertices and last frame's positions of its own, as an
animated character has; the pass writes over them. So culling, shadows, motion vectors, ray-traced reflections and both sides'
light need nothing for cloth. A cloth has no simpler levels of detail: those are made from the flat mesh and cannot fold.

**Near** (`hang.lane`) a workgroup of 256 lanes simulates one cloth, position-based (Mueller et al. 2007), in the group's shared memory: steps
of 1/120 s whatever the frame rate, two turns through the links in each. What is drawn lies between the last two steps.
A flag is dragged and pushed by the air at each bead ([eng.wind](../wind/README.md)). Clothes are drawn back to the animated
pose, by less the freer they are and never further than `loose`; behind the pose they get 5.5 cm at most (`SINK`), for the body is there. They are pushed out of up to 14 capsules, outward along the pose's normal so that a
leg does not end up on the wrong side. A jump of the character takes its clothes along.

**Far**, a flag is a wave in the same wind, from the same place on the pole, with no state. Clothes are as they are
animated. `Quality.cloth_near` is the size on the screen, in pixels, from which on cloth is simulated; over the next half of that size
one goes over into the other.

**Not there**: cloth does not meet itself, other cloth, the ground or other characters. At most 256 cloths move in a frame, the nearest. When the
set of patterns changes, all cloth starts anew.

**Cost** (`samples/cloth --bench --1440p`; RX 7900 XTX, 2560x1440, ms, 240 frames of 1/60 s, two steps in each; the PC was in use):

| | Median | Lowest tenth |
|---|---|---|
| No cloth in the scene | 0 | 0 |
| One flag | 0.067 | 0.047 |
| 40 flags in view, all simulated | 0.071 | 0.050 |
| 40 flags, all far enough to be waves | 0.031 | 0.030 |
| 40 flags behind the camera, one of them near enough to count | 0.066 | 0.047 |
| Six characters in cloaks | 0.128 | 0.086 |
| The same, running | 0.129 | 0.087 |
| The same, at 30 frames a second | 0.212 | 0.169 |
| 40 flags and six characters | 0.132 | 0.091 |

One cloth takes about as long as forty: they run side by side, and each waits for its own rounds. So the cost goes with the steps in a frame, and
a frame of 1/30 s has four.

### Hair

`render.set_hair_styles(&r, styles)` and each frame `render.put_hair(&r, piece)` put strands on a head
([eng.hair](../hair/README.md) has what a style is). Code: `hair.lane`, `shaders/hair/`. The piece names a row of the object
table, so the head may hang on a bone: the CPU does not need to know where it is. Without hair there are no
passes and no memory.

**Strands.** The GPU moves the guides, then grows every strand between them (`grow.lane`): it follows three guides,
gathers toward its lock, curls and strays. The strands are in an order of chance, so the first tenth of them is hair as
well: far away the last ones grow thin and vanish while the others grow wider.

**Volumes.** Each head of hair has 48 x 48 x 48 voxels that turn with it. A voxel holds the area its strands
cast shadows with over its volume; along a ray that adds up to the number of strands met. From it come, for each voxel, the strands
before the sun, the two lamps that matter most, the eye and the sky.

**Light** (`light.lane`) is worked out at the strands' points, not at pixels. It costs the same at every resolution and sample
count and does not flicker. A strand has its white highlight, its colored one and the light through it (Karis 2016). Light
that met n strands on the way goes on colored n times and spread wider (after Zinke 2008): light hair glows, black hair
does not.

**Seen strands.** One that is wholly behind the head, off the picture or behind the worth of three or four others is neither lit
nor drawn. The outer ones are drawn first, so the depth test hides most of the rest.

**Drawing.** Strips into `hair_samples` samples a pixel, against the picture's depth, resolved and laid over it. No strand is
sorted or blended.

**Shadows** (`veil.lane`): each pixel's rays to the sun and to two lamps march the volumes, and compose takes that from the
light (`LightingHeader.contact.w`). So a fringe shades a brow and a head's shadow on the wall has its hair. Skin near hair sees less
of the sky. One pixel of four is looked into; the others take what it found if they are of the same surface.

**Cost** (`samples/hair --bench --1440p`; RX 7900 XTX, 2560x1440, ms, the lowest tenth of 240 frames, all of the hair's passes):

| | Low | High | Ultra |
|---|---|---|---|
| One head, long hair, front view | 0.40 | 0.99 | 2.24 |
| Its face from close by | 0.53 | 1.36 | 2.61 |
| Five heads at a table | 0.51 | 0.96 | |

Drawing is half of it, and grows with the pixels hair covers.

**Fur** (`HairPiece.style = render.FUR`; `fur.lane`) is another way to grow the same strands; how they are drawn, lit and laid over the picture
is as above. A lane for each triangle of the body (`sprout`) leaves out those that face away or are off the picture and says how many strands the others
have; a lane for each strand (`coat`) puts its root on the triangle by a hash, so it stays there while the skin moves, takes the
color of the body's texture there and bends the strand along the skin. A coat has no volumes: how much hair is above a point follows from
its depth in the coat. Light comes back out of a coat as from skin of its color, so a body keeps its brightness when fur
fades out with distance: strands grow fewer and thicker from about 28 pixels of length down, and a body smaller than 36 pixels is its mesh alone. Fur casts no
shadow of its own; the body's is there. If a frame has more strands than there is room for, the whole coat is thinned in the next.

**Its cost** (`samples/fur --bench --1440p`, measured as above):

| | Low | High | Ultra |
|---|---|---|---|
| One fox that fills the picture from the side | 0.16 | 0.42 | 1.13 |
| Its head and neck from close by | 0.24 | 0.62 | 0.99 |
| Ten at 5 m | 0.12 | 0.22 | 0.47 |

A cat, with a coat of 28 mm: 0.47 from close by, 0.40 filling the picture from the side, 0.18 for ten at 5 m (High, medians, the
card at rest). Light at its edges (`Fur.edge`) adds nothing that can be measured.

Closer than that it does not grow: there is room for 196,608 strands and 1,048,576 points in a frame, 318 MB with all else at
High. It is there as long as something has hair or fur.

Depth of field lays a sharp hair's own light once more over what it has blurred behind it (`dof_hair_fs`):
a pixel holds both, with one depth, and would else keep a sharp speck of a lamp, or lose a thin strand. It costs
0.08 ms for a face close by at 2560x1440 (busy PC).

### Skin

Light that enters skin comes out again a little beside where it went in, red farther than blue. So a shadow's edge
on a face is soft and reddish, and small wrinkles are not as dark as in stone. This is the separable kernel of
[Jimenez et al. 2015](https://graphics.unizar.es/papers/Separable-Subsurface-Scattering.pdf). Code: `skin.lane`,
`shaders/skin/`, `shaders/deferred/under.lane`.

**A material** has it with `data.scatter(&row, millimeters)`: "Scatter mm" in the editor, `scatter` in an `.lmat`, a
material's `extras` with `"scatter"` in glTF (a custom property in Blender). It is how far red light gets (the standard deviation
of its far part); green gets 0.3 and blue 0.05 times as far, unless the material says otherwise (below). The paper gives its profiles no unit, so the width is the artist's to
choose: 1 to 4 for a face. Only opaque and cut out Standard Surface materials have it. Metalness does not count there. The
G-buffer says only that it is skin; the width is read from the material's row, in steps of 0.1 mm up to 12 and of 0.8 up to 120.

**Its color** (`data.scatter_color`; `scatter_color` in an `.lmat`, "Scatter color" in the editor) is how far red, green and blue
go, 0 to 1 of the width each. Skin is (1, 0.3, 0.05), what a material without one has; wax about (1, 0.6, 0.3), jade
(0.35, 1, 0.45), marble (1, 0.9, 0.75). The taps lie where they do for skin; a table made with them has their weights for 32
distances, and each color of a pixel reads its row. That costs about 0.3 ms more where such a surface or skin fills the picture, and
nothing until a material has a color of its own. Things larger than a face want a larger width too: a head-sized
lump of wax 20 mm or more.

**How it takes a light** (`deferred.skin_lobes`): four numbers of the material (`data.skin_look`; `skin` in an `.lmat`, under
"Scatter mm" in the editor), 0 to 1, after the hand-made curves of The Callisto Protocol's faces. `oil` is the share of a second,
tighter highlight; `edge` darkens glancing angles; `back` brightens them when the light is behind the camera; `soft` fades
light out sooner before the shadow side. All at 0, or `Lighting.skin_shading` off ("Skin" in Render Settings, to compare), it is
Lambert and one GGX lobe. They act on the sun and lamps, not on the sky's light, reflections or the path tracer.

**The passes** run only for 16 x 16 tiles with skin whose blur is large enough to show. `skin_light` lights the skin once
more, with everything compose uses, but keeps only the light that goes into the surface, before the
surface's own color (and without its reflections). Two blurs spread that, one along each axis. The change alone is added to the
picture, times the skin's color: painted detail and highlights stay sharp, and compose has no part in it.

**The kernel** (`skin.lane`): a near and a far Gaussian for each color (the paper's "production" profile), with its taps
where red light goes. A tap weighs what the profile holds up to its neighbours. What lies at another depth counts less, by a
single factor; what is not skin does not count, and the skin at the middle stands in for both, so no light is lost. The
taps near the middle turn by a random angle at each pixel.

**Cost**: `Quality.skin_taps` along each axis: none at Low, 11, 17 at High, 25 at Ultra. `samples/hair --bald --bench --1440p`
(RX 7900 XTX, 2560x1440, ms, the lowest tenth of 240 frames, the four passes together):

| | Medium | High | Ultra |
|---|---|---|---|
| A head that fills the picture | 0.30 | 0.31 | 0.39 |
| The same at 4K | | 0.69 | |
| A head at the distance of a talk | | 0.12 | 0.14 |
| No skin in view | | 0.06 | |

Without a skin material loaded there are no passes and no memory. With one: 16 bytes a pixel.

**Through thin skin.** An ear, a nostril or a finger with a light behind it glows red
([Jimenez et al. 2010](https://www.iryoku.com/translucency/)). A shadow map holds where the light went in, so how thick the
skin is there (`shadows.sun_thickness`, `local_shadows.local_thickness`); past that thickness the same profile says what is
left of each color (`shaders/deferred/through.lane`). It is light like the rest, so it is spread too. Only lights that cast shadows
come through, and only through what casts one. A real ear is 2 to 4 mm thick; a stylized figure's thicker ones want a wider scatter width
(8 mm for ears of 1 cm). A head at the distance
of a talk with a lamp behind it costs 0.003 ms more for it (1440p, High).

**What it does not do.** The bounce light SSGI adds is not spread, and does not come through. The path tracer, custom
surfaces and transparent ones have none.

### Fuzz

Cloth, felt and velvet: a layer of fine fibers over an opaque or cut out Standard Surface (`data.fuzz`; `fuzz` in an `.lmat`,
"Fuzz" in the editor), as OpenPBR's fuzz: a weight, a color and a roughness. Edges seen at a glancing angle shine softly.

The model is Zeltner, Burley and Chiang 2022 (`deferred.under_fuzz`), with the fits of its tables MaterialX uses, so it has no
texture. What the fibers send back the surface below does not get. It acts on the sun, lamps, the sky's and bounced light, on what
reflections show and in the path tracer. It is read from the material's row: the G-buffer has nothing of it.

Not on blended surfaces, nor with `scatter`. A froxel's sampled lights (over 8) are chosen without it. The sky's part is taken
around the normal, not along the lobe.

### Specular and clear coat

The last 16 bytes of a material's row (`data.Finish`) say how a Standard Surface reflects and what coat it has. All 0 is the plain
surface: 4% straight on, no coat. The G-buffer has none of it: lighting reads the row (`data.layers_at`).

**Specular** (`data.finish_specular`; `specular` in an `.lmat`): a weight, a color and an index of refraction (1 to 3, default
1.5), for what is no metal. It acts on glass and blended surfaces too. Glass does not bend what is behind it.

**Anisotropy** (`data.finish_anisotropy`; `anisotropy` in an `.lmat`): brushed metal, satin. Highlights and reflections stretch along
the way the texture's u grows (each vertex has it), turned by an angle; without UVs, level around the mesh. The two roughnesses are OpenPBR's
(`deferred.brushed_alpha`). The direction is in the G-buffer where the emission is (`data.way_bits`), so a material that glows has
none.

- The sun and lamps use GGX with a roughness each way, and so do the rays of screen space and traced reflections and their filter.
- The sky is looked at 8 times along the stretch (`deferred.mirrored_sky`). What the screen probes add on rough surfaces is not stretched.
- Under a coat only the surface's own light stretches, not the coat's.
- glTF's anisotropy is not imported, and there are no maps for it.

**Clear coat** (`data.finish_coat`; `coat` in an `.lmat`): varnish, car lacquer, water over an opaque or cut out surface, after
OpenPBR's: a weight, a color, a roughness, an index of refraction (default 1.6) and a darkening. The coat reflects with a lobe of its
own and keeps that light from what is under it. Light that comes up from below is partly thrown back down (darkening), so
what is under a coat is darker and deeper in color.

- The G-buffer's roughness is the coat's where there is one, so screen space and traced reflections are the coat's. The
  surface under it shows them only as far as it is about as smooth, else the probes'.
- The roughness under the coat is the material's number: a roughness map does not show there.
- The coat follows the surface's normal map: it has none of its own, nor maps for its values.
- Where only part of a surface is coated, all of it is shaded as if the coat lay evenly thin over it.
- Not with `scatter`, glass, blending, eyes or a shader of its own. A froxel's sampled lights (over 8) are chosen without it.

A shader that declares its own row struct ends it with `_pad: [data.ROW_REST - size_of(its parameters)]u8`.

### Water

`render.set_water(&r, &water, &desc)` draws a land's [water](../water/README.md); null takes it away with
its passes and memory. Code: `water.lane`, `shaders/water/`. The scene's terrain does this itself.

**The surface** is the outline's triangles at the water's level, made once. The depth test takes away what land and
trees hide before anything is shaded, and the land draws the shoreline. It is drawn after the light and
before the clouds, the sky's air and the fog, and writes depth and motion: they all lie over it as over
land, and temporal anti-aliasing, depth of field and motion blur know it.

**Ripples** are one tile of 48 waves, laid three times at 2.3, 7.9 and 27 m, each drifting at the speed waves of its
size have, across the wind. The scene's wind says how steep they are (Cox and Munk's slopes), and a
gust roughens the water it runs over. A mip
holds the mean square of the slopes too: what is too small to see makes the water rougher, so far water shines
in a wide band and does not sparkle.

**Under it**: the picture without the water, shifted by the ripples where the water is deep enough, and dimmed by how
much water the light went through, there and back. Where the shifted place lies in front of the
water, the straight one is taken: what stands in the water is never smeared into it.

**In it**: a march through the depth of the picture, 20 places at High, and past the picture's edge or behind things the
sky's light, as reflections elsewhere fall back. What it finds is taken from a picture as soft as the
ripples spread a pixel; calm water mirrors sharply. The sun and lamps glint on it, in their shadows.

**Rivers** are ribbons, two triangles a stretch, drawn by the same shading (`river_fs`). A corner knows how the water
flows there, how steep it is and how far the bank is. The flow carries ripples of its own, up to
three layers, each in two sets that take turns so that none is stretched for long (Max and Becker 1996).
The faster and steeper, the rougher; then foam, which on a fall becomes streaks, and churns where it
lands. A fall frays at its sides. Where a river digs, its ribbon goes a meter into the banks, which hide its edge. Where it ends in still water it takes on that water's
looks, at its sides first, so that the join does not show, up to a mouth of 260 m.

**Swell.** Water with a [swell](../water/README.md#swell) has a pipeline of its own (`waves_fs`); level water and
rivers cost what they did. There is no mesh of waves. The outline's triangles are drawn as high as a crest, and
a pixel goes on down its ray to the surface, with the same four waves as `water.at_many`: in two steps where no wave is
steep enough to hide another, else by trying five places first. It writes the depth it finds, so what floats is cut by the water where the
water is. Far off, where a ray would meet many waves, they are drawn lower, and as
the eye comes within two crests of the water they sink too; their slopes stay in the light, those finer than a pixel as roughness.

Their clock is `render.set_water_time(&r, seconds)`, each frame: the time of the simulation's state that is shown
(`game.water_seconds`), so that a ship's waterline fits. The player and the editor's Play do it; under 0, or never called,
they go by the ripples' own clock.

**Ships.** `render.set_hulls(&r, hulls)`, each frame: up to 64 [hulls](../water/README.md#ships) inside which no water is
drawn; the 16 nearest of those in view on the water count. A scene's come from its entities' dry hulls by themselves. Still water that
one in view lies in goes through `waves_fs`, which can leave a pixel out, and rivers through `river_dry_fs`; else nothing changes.

**Many waters.** A land has up to 128 still waters (fountains, wells, troughs, ponds). Each frame `eng.render.pools` finds those in
view. Level ones are drawn together, however many they are. Water with waves, with a ship in it or with a ship's foam takes one of
16 places: the nearest in view get them, and any further ones are drawn level that frame. The mist lies on the 16 largest.

**Foam.** Water whose [`wave_foam`](../water/README.md#foam) is over 0 is drawn by `foam_fs`, `waves_fs` with foam
(`foam.lane`, `wake.lane`, `shaders/water/foam.lane`). There is no history and no pass more: all of it follows from
place and time, so it is the same at any frame rate and after a cut.
- *Crests*: where the four waves pinch the water together over a bar, which wind, height and the setting lower. A pixel looks
  back at six moments, turning the waves' sines, and has the lace of the crests that went by.
- *Shore*: a map of how far the shore is, and which way, gives when each wave arrives: it slows, steepens, breaks, runs up the
  land and slides back. The land it left is darker and dries.
- *Ships*: a ring from the hulls' boxes, and a wake along the last 24 places of each of the 8 nearest that sail, which the CPU keeps.

How much foam there is says which part of a tile of lace is white. The tile's values are spread evenly from 0 to 1, so
half covered is half white at any distance, and far off it is the average alone. Three scales of it, turned, hide the
repetition. Foam is rough and lit as a surface, and hides the mirror under it.

Each water with waves has a draw of its own, its index in the push constants: read by an index that differs from pixel to
pixel, its numbers filled so many registers that foam cost twice as much.

**Its looks** are the scene's, per water: `color`, `clear` (meters one sees into it), `ripple`, `foam`, `wave_foam`. Quality has only
how many places the march tries (`water_steps`); under 16 a river carries two layers of ripples, at 0 one.

**Measured.** `outdoor.exe --bench`, the camera moving at 1.5 m/s, 1440p, RX 7900 XTX, ms of all three passes:
the median of 120 frames, and the worst.

| | Low | Medium | High | Ultra | Budget (Low, Medium, High) |
|---|---|---|---|---|---|
| The lake, 46% of the picture | 0.25, 0.30 | 0.37, 0.58 | 0.44, 0.52 | 0.59, 0.65 | 0.30, 0.50, 0.80 |
| with a swell of 0.3 m | 0.31, 0.34 | 0.44, 0.50 | 0.52, 0.60 | 0.67, 0.93 | 0.30, 0.50, 0.80 |
| The brook, with its lower fall | 0.11, 0.36 | 0.14, 0.18 | 0.14, 0.54 | 0.16, 0.20 | 0.40 |
| The high fall and the brook | 0.09, 0.18 | 0.10, 0.30 | 0.10, 0.16 | 0.11, 0.16 | |
| A river 240 m wide in the lake's place | 0.33, 0.52 | 0.48, 0.54 | 0.60, 0.62 | 0.81, 1.24 | as the lake's |
| 6 m from the high fall, in its mist | 0.22, 0.69 | 0.28, 0.31 | 0.32, 0.36 | 0.38, 0.54 | with its spray 0.70 at High |
| and its spray | 0.14, 0.78 | 0.14, 0.16 | 0.24, 0.29 | 0.24, 0.62 | |

A swell adds 0.07 to 0.08 ms where water is 46% of the picture, and 0.12 at 70%, over the 0.05 set aside for it. More than half
of that is that its shader writes the depth, for which the GPU gives up rejecting hidden pixels early; Lane has no way
yet to say that the depth only ever gets farther. A ship in view adds 0.11 at 70% where the water is level, none where it has a swell;
eight cost 0.03 more than one. The map of the swell is 0.26 MB at most.

**Foam, measured** (the same bench, medians, High unless told; what `wave_foam` adds to the water's passes):

| | Without | With | Adds |
|---|---|---|---|
| Swell of 0.8 m, 46% of the picture, `wave_foam` 0.3 | 0.64 | 0.73 | 0.09 |
| the same in a wind of 14 m/s, `wave_foam` 1 | 0.64 | 0.73 | 0.09 |
| the same at Low, 0.6 | 0.41 | 0.51 | 0.10 |
| the same at Medium, 0.6 | 0.55 | 0.64 | 0.09 |
| Swell of 0.3 m, 70% of the picture, 0.6 | 0.85 | 0.97 | 0.12 |
| and six ships, at anchor or sailing | 0.85 | 1.04 | 0.19 |

(The lake without a swell read 0.53 at High that day, with this change and without it, not the 0.44 of the table above;
why has not been looked into.) Water without it costs what it did. It was to cost 0.05 for half the picture, 0.10 at the most: about 0.05 of it is the shore, and
how much is white makes no difference. Memory: 0.7 MB for the tile, up to 2 MB for a map of the shores.

The spray is [eng.particles](../particles/README.md)' passes. They run wherever a land with a fall is drawn, the fall in
view or not: 0.05 ms at High and Ultra, 0.10 at Medium and Low, where sprites are drawn at half size.

Over budget at Low: a river that fills half the picture, by 0.03, and the lake with a swell, by 0.01. The worst frames are single ones, and
some hold a wait for other programs on the same GPU.
Water that is in the picture's sides but behind a hill costs the copy, 0.05; none in view, 0.007 or less.
CPU, on a quiet PC, with the passes' barriers: 0.02 to 0.04 ms a frame, and the particle passes of a land with a
fall 0.02 to 0.04 more, so 0.04 to 0.07 together, over the budget of 0.02. (0.009, said here before, was timed while
other programs ran.) GPU memory at 1440p: 23.9 MB, of 24, and 0.1 MB more for each km of river. In a scene
that has no other particles, two falls add 2.5 MB, the pool that all effects of a scene share.

**What it does not do yet.** Waves break as foam: none curls over, and no spray
flies off. Things inside a dry hull still float where physics asks the water. A fall's sheet follows the rock and
does not arc free of it, and its mist does not drift in the scene's wind. From below it is drawn as from above,
with no fog of water around the camera. A mirrored thing that is not in the picture is missing, most
seen at the picture's sides. While the camera moves, mirrored trees are a little grainy in rippled water. Path-traced pictures, voxel GI and ray-traced reflections have no water, and
nothing under it is lit in moving patterns.

### Eyes

An eye is not an opaque painted ball: its iris lies 2 to 3 mm under a clear cornea, so it moves behind the cornea as the eye
turns, and the cornea's wet highlight is sharper than anything under it. Code: `eye.lane`, `shaders/deferred/eye.lane`,
`eye_light` in `shaders/deferred/shade.lane`.

**A material** is an eye with `data.eye(&row, e)`: a row of surface slot `data.EYE_SLOT` (31; material libraries have the
slots below it), whose bytes from 16 on are a `data.Eye` instead of a Surface. In an `.lmat` it is an `"eye"` object, in glTF a
material's `extras.eye`, in the editor the material's Eye section, for the tools `write_material`'s `eye`; all take the same
values (`eng.asset.gltf`'s `read_eye`). A game changes them as it plays with `scene.set_material_eye` (a pupil that widens in
the dark, an iris that glows), and a model mounted again keeps them.

**The layout.** The eye is the ball of the model, with a material of its own. Its front is mapped flat along the way it looks:
the iris's center at `center` (UV), the ball's edge `ball` UV units from it (0.5: the ball fills the UV square), the iris `iris`
UV units wide. The base color map is the painted eye: the white (times the base color) and, where `painted` is above 0, an iris
whose pupil is `painted` of its radius (times the iris color). With `painted` 0 the iris is drawn: fibres, a lighter ring around
the pupil, the iris color. `pupil` is the pupil the eye shows; a painted one is widened or narrowed to it. `size` is the ball's
width in millimeters (24), `depth` how far the iris lies under the top of the cornea, `wet` the cornea's roughness, `glow` the
light the iris gives off, times its color, and the iris color's alpha how dark the ring is where iris and white meet.

**The G-buffer.** One opaque surface: depth of field, hair, shadows and reflections take it as any other. The stage finds the
way the eye looks from the surface's normal and where the pixel is across the ball (the screen derivatives give which way u and
v run). Over the iris the normal is a smaller sphere's, the cornea (7.8 mm on a 24 mm ball), blended into the ball's past the
iris. The view ray is bent where it enters the cornea and followed down to the iris's plane, and the iris is looked up there.
The normal target holds the cornea's normal, the roughness its `wet`; in place of the emission, the material target holds the
normal of what is under the cornea (the white's, or the iris's, a shallow bowl's) and the glow. Codes 248 to 255 of the
metalness byte (skin's widest are 12 mm now) say it is an eye and how much of the pixel is iris.

**The light** (`eye_light`): the cornea's sharp GGX highlight, over the white's softer light and the iris's. The iris is lit by
the light the cornea bends toward it, on its bowl: the side away from the light takes more, as the cornea gathers it there. The
white spreads light a little (`data.EYE_SPREAD`, 0.6 mm) in the skin pass, when a face's skin material has it running.
Reflections of the room use the cornea's normal and roughness.

**Cost.** Only the eyes' pixels run the stage and the eye light; the slot's pipelines are made the first time a row is an eye.
`Quality.eyes` (off at Low) draws the painted ball instead, with the usual light. Measured with `samples/eye`
(RX 7900 XTX, 2560 x 1440, High, the medians of three runs each, eyes on and off in turn, under the bench lock): four
eyes about 216 pixels wide (more eye than four faces close up) cost 0.001 ms more in the G-buffer and 0.001 ms more in
the lighting; with no eye on screen, nothing.

**What it does not do.** The path tracer and the ray-traced reflections see the ball's base color only. Lids, the shadow
under the upper lid and the wet line on the lower one are the head's. Sampled lights (`Quality.stochastic`) light an eye as an
ordinary surface.

### Skinned meshes

A character is animated and skinned **on the GPU, once per frame**, in compute passes. The
CPU sends a clip, a time and a blend a character; its joints and vertices never leave the GPU:

1. `pose`: an invocation a character samples its clips, walks its skeleton and writes its skin's
   matrices and the box they reach.
2. `skin_bounds`: each skinned mesh's cube and mesh row, from that box.
3. `skin`: the vertices, into vertex ranges of the character's own.
4. `attach`: the objects on its bones.

Every later pass draws those as it draws any mesh. The alternative, skinning in each vertex
stage, would repeat the work in the G-buffer, four sun cascades, every local shadow view and
picking, and twice more for the previous frame's position. It would also need a skinned variant
of every one of those shaders, and of every material's. The price is memory: 24 bytes per skinned
vertex, per character.

**Data.** Each skinned *instance* of a mesh owns a mesh row and a vertex range:

| Table | Added | |
|---|---|---|
| `positions` | `2 x MAX_SKINNED_VERTICES` after the static vertices | this frame's positions, then last frame's: the previous position of vertex v is at `v + MAX_SKINNED_VERTICES` |
| `attrs` | `MAX_SKINNED_VERTICES` | the normal skinned, the UV copied |
| `meshes` | rows from `FIRST_SKINNED_MESH` | the source mesh's LODs and index ranges, its own vertex offset, and bounds the passes rewrite each frame |
| `skin_weights` | 8 B per vertex of a skinned source mesh | four joints (u8) and four weights (unorm8, summing to 255) |
| `skin_matrices` | `MAX_MATRIX_ROWS` | 3x4 matrices, of each posed skeleton and its skin: the frame's only |
| `skin_states` | `MAX_SKINNED_MESHES` | each instance's last box and its two cubes |
| animation tables | what the `anim.Library` has | joints, tracks, keys and skin joints as they are, in host-written memory; made when first used, and appended to with no wait |
| upload slot | poses, jobs, groups, attached | 112 B per character (and 32 B a clip of one that plays a [mix](../anim/README.md#mixes)), 64 B per mesh, 4 B per 64 vertices, 64 B per object on a bone |

Because the instance has its own mesh row, culling, LOD choice, indirect draws, shadows, the
selection outline and picking work on it unchanged. `MAX_SKINNED_VERTICES` is 2,097,152 (48 MB):
100 characters of 20,000 vertices, or 1,000 of 2,000.

**Skeletons** (`shaders/skinning/pose.lane`). A lane a character, which need share
nothing: rigs can all differ. A lane takes its joints in order, so the pass is as long as
the longest skeleton for up to about a GPU's width of characters. The sums are `eng.anim`'s
(`pose_models`, `palette`), and the tests compare the two. The CPU does not know where a joint is;
code that needs one samples that character with `eng.anim`.

**Vertices** (`shaders/skinning/skin.lane`), after the object updates and before culling. A
workgroup takes 64 vertices of one job. For each it moves the current position to the previous
range and writes the new one.

**Things on bones** (`shaders/skinning/attach.lane`, `render.attach`). A job is a row of the object
table, a joint of one of the frame's poses, the row of a mesh that pose moves, and where the thing
sits on the joint. The kernel writes the row's position, rotation and scale, and saves the old ones
after those of the row updates, for motion vectors and cached local shadows. A job is needed only
in frames where the pose or the character moves, and once after (`ATTACH_SETTLE`). The CPU's own
updates of such a row carry `data.KEEP_PLACE`. Up to `MAX_ATTACHED` (4,096) a frame.

**Motion vectors.** The G-buffer's vertex stage takes the previous position from the previous
range, and the previous object transform as for any object, so both a walk cycle and the
character's own movement reach the velocity target. On a spawn or a cut (`cut = true`) previous
is set to current: no streak. A paused character is skinned one frame more, to make the two equal,
then costs nothing.

**Bounds.** Both ranges are quantized in one cube, the union of this pose's bounds and the last
one's. It is what culling and the local shadows' staleness test see.

**With no skinned mesh** in a frame the passes are not in the graph. The G-buffer's vertex shader still
has the code for a skinned vertex's previous position, whatever shape it is written in (a branch, a
flag, selects). That costs 3.5% of the G-buffer when vertices are all there is to it: a million
objects at LOD 0, 41.6 to 43.0 ms. With LODs on the same scene does not lose (5.58, now 5.47 ms),
nor do the 40,000 objects of `samples/lights` (0.285 ms both; frames within 1%). A second pipeline
per material would remove it.

**Measured** with `samples/character --bench` (RX 7900 XTX, 1920x1080, medians of 200 frames; the
crowd figure: 1,970 vertices, 23 joints; all in view, each at its own time in its clip; ms):

| Characters | Vertices | CPU: poses | Skeletons | Vertices skinned | G-buffer | Sun cascades |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,970 | 0.001 | 0.029 | 0.003 | 0.071 | 0.047 |
| 100 | 197,000 | 0.020 | 0.039 | 0.010 | 0.123 | 0.233 |
| 1,000 | 1,970,000 | 0.359 | 0.039 | 0.070 | 0.315 | 1.953 |

When the CPU sampled and wrote the matrices, its part was 0.331 ms at 100 and 3.290 at 1,000.
Characters that hold their pose skin nothing and take no CPU time.

`--stress` gives each its own skeleton and clips, as [scene entities](../scene/README.md#animators)
(552 vertices in 4 meshes, 23 joints; ms a frame, CPU all of `advance_animators` and `sync_render`,
the better of two runs):

| 1,000 characters | CPU, sampled there | CPU now | Skeletons (GPU) |
|---|---:|---:|---:|
| copies of one | 3.46 | 0.35 | 0.034 |
| a skeleton and clips each | 9.52 | 0.37 | 0.215 |
| a skeleton each, a clip from one file | 9.13 | 0.34 | 0.166 |
| the same, each with a mesh [on a bone](../scene/README.md#bones) | | 0.41 | 0.168, and 0.004 to place them |
| the same, on a bone but placed by the CPU | | 1.08 | 0.168 |

A skeleton each costs the GPU more only because its joints and keys are read from more places.
Mixamo's Remy (21,459 vertices in 7 meshes, 66 joints): 96 take 0.09 ms of CPU, 0.10 for skeletons and
0.07 for 2,060,064 vertices. That is `MAX_SKINNED_VERTICES`; characters of several meshes can meet
`MAX_SKINNED_MESHES` (4,096) first.

**Mixes** (`samples/character --mixes`: characters as scene entities, 23 joints, 4 meshes each; ms
a frame, CPU all of building the mix, `set_mix` and `sync_render`). A character that plays one clip
or a crossfade has no rows, and its skeleton costs what it did before there were mixes (0.037 ms
for 1,000 with `--bench`, both; its CPU part went from 0.197 to 0.211):

| Each plays | CPU | Skeletons (GPU) |
|---|---:|---:|
| 1,000 copies of one: one clip | 0.36 | 0.031 |
| a mix of 1 | 0.53 | 0.038 |
| a blend of 2 | 0.58 | 0.048 |
| a blend of 3 | 0.63 | 0.055 |
| a blend of 3, an arm of its own, a clip added | 0.79 | 0.081 |
| a [state machine](../anim/README.md#state-machines): a blend of 3 and an arm, stepped once | 1.24 | 0.063 |
| 532 with a skeleton each: one clip | 0.22 | 0.120 |
| those, with the mix of 5 | 0.44 | 0.380 |

A machine asked for its [events and travel](../anim/README.md#events-and-moving-by-the-clip)
(`step_told`), with every character moved by three clips, costs 0.55 ms more CPU for 1,000 (1.90 beside
1.35 for the plain machine in the same runs, on a machine half busy with other work) and nothing on the
GPU. One that is not asked pays nothing.

Characters whose machine has [limbs](../anim/README.md#limbs-feet-on-the-ground-a-hand-on-a-gun-a-look), in one run
beside the plain machine (machine partly busy; CPU 1.47, GPU 0.068): 1,000 with feet on uneven
ground, 3 goals each, CPU 6.5 and GPU 0.097; with a look and a hand too, 6 goals, CPU 7.1 and GPU 0.115. The CPU's
part is ankles and rays, and a game asks for it near the camera only (`LimbWork.far`). `render.bend_pose(r, pose,
goals)` gives a pose goals; one without them costs what it did.

```lane
let (id, ok) = render.add_skinned(&r, mesh);                 // load time or in a frame: a mesh row to draw with
render.use_library(&r, &lib);                                // each frame: what the clips' library got since
let (pose, room) = render.pose(&r, &lib, model, skin, &play);  // each frame it moves: what it plays
let (mixed, _) = render.pose_mix(&r, &lib, model, skin, rows);  // or the rows of a mix
render.skin(&r, id, pose, object_row, cut);                  // each mesh of that skin
render.remove_skinned(&r, id);
```

## Lights and shadows

`render.add_light(&r, data.point_light(pos, radius, color, intensity))` appends a light (`data.spot_light(pos, radius, dir, color, intensity, inner, outer)` a spot), `render.set_light(&r, row, l)` changes one, `render.remove_light(&r, row)` hides it (the row stays; the CPU keeps no free list) and `render.set_light_count` sets how many rows are live. Each is a row update in the frame's slot, applied by `apply_lights` at the start of the frame, as objects are. `render.set_sun(&r, toward, color, intensity)` sets the sun (a header field), and `render.set_lighting(&r, render.Lighting{ .. })` the rest: the sky color (where nothing was drawn) and the ambient light's color and intensity (sRGB RGBA8 `u32`s, as `Desc.background`; struct fields cannot default to vectors), the exposure (scales the lit color before its shoulder, not the sky), shadows on or off, the shadow distance, the split lambda, and the clusters' depth range. The defaults light the frame as it always was (ambient white at 1, exposure 1). `clear_scene` keeps the light rows; `set_light_count(&r, 0)` drops them. Lit frames: every frame in a window that draws a scene, and `render.Desc{ lit = true }` without one (`readback` too: `render.lit_pixels`).

**Clusters.** The view is cut into 16 × 9 screen tiles and 24 depth slices, exponential from 0.5 to 500 units (the first slice reaches the camera and the last infinity: the projection has no far plane). Two compute passes list each cluster's lights:

- **`light_cull`**, one workgroup: walks the live rows a group's width at a time, keeps the lights that are shown, have a radius and touch the view frustum, and writes them in view space, compacted in row order (a prefix sum per chunk), with their count. Each visible row caches luminance and light flags so the stochastic distribution only needs to fetch full light records for spots.
- **`clusters`**, a workgroup per cluster (3,456): the cluster's box in view space (from the tile's sides in NDC at the slice's two depths, for `camera.perspective`'s reverse-Z infinite projection) against every visible light's sphere, 64 lights at a time. The sphere must reach between the tile's four sides too: the last slice's box has no far side, and alone would hold every light past 500 units, for every tile; the ones that touch it go into the cluster's own list of 1,024, in row order (a prefix sum across the group, as `build_draws` compacts draws).

Lane has no GPU atomics yet, so a cluster's list is a fixed slot of its own rather than a range of one shared pool: 7 MB for every cluster at 1,024 lights (and with stochastic lighting 14 MB more for the running sums, below). A cluster with more lights keeps its first 1,024. At 256 the stress scene's froxels lost most of their light, in the exact reference too.

**Stochastic local lights.** Set `Quality.stochastic` (the editor's
Quality menu; `samples/sponza --stochastic` or L). Its cost per pixel
stays flat as lights grow: froxels with more than eight lights shade four exact and four
sampled lights, accumulated over frames, in the spirit of Epic's MegaLights (Narkowicz and
Costa, SIGGRAPH 2025), with shadow maps for visibility. A frame, in order:

1. `weighted_clusters` (in place of `clusters`): the same lists, and for each froxel its
   four most important lights (its heads) and the others' importance as a running sum.
2. `stochastic_sample` (compute): for each 2x2 block of pixels, four draws from one
   reservoir of candidates (the screen tile's visible light list from last frame and 32
   lights drawn from the froxel's running sum), scored at one of the block's pixels by GGX
   luminance through their shadow (Sampling, below).
3. `compose`: the heads, shaded exactly, then the four lights of the pixel's block, shaded
   with shadows at the pixel. The sampled light goes to `stoch_tail`, the two brightest
   picks to `stoch_picks`.
4. `stochastic_shift`: for surfaces that moved into a froxel with other heads, what their
   history needs to match the new heads (Stochastic history, below).
5. `stochastic_resolve`: the history.
6. `stochastic_filter`: the history, filtered where still noisy, into HDR.
7. `stochastic_tiles`: the next frame's visible light lists from the picks.

It switches between frames: its pipelines and targets are made the first frame it is on,
and frames with it off have none of its passes. A froxel with up to eight lights shades
them all, in list order, as the reference does.

**Weighted clusters** (`shaders/clustered/weighted.lane`), a workgroup per froxel, walk the
visible lights twice. The first walk ranks every light that touches the froxel's box by
importance (luminance times a range window over the squared distance to the box, softened
near zero; for spots, the cone's falloff, 75% at the box's center and 25% in the best
direction of its bounding sphere, so a partial beam keeps a chance) and keeps the four
best as the heads: each lane its own four, then the subgroup's by four reductions, then
the group's. Last frame's heads rank twice as high (`clustered.STICKY`), so near-equal
lights do not trade places as the camera moves. The second walk writes the list, as
`clusters` does, and the running sum of the importance of every listed light but the heads
(`data.CLUSTER_CDF_AT`, an f32 in two u16s), with a guide to it: for each of 64 equal parts
of the sum, the first light whose span reaches it (`data.CLUSTER_GUIDE_AT`). This frame's
heads and last frame's are kept beside it (`CLUSTER_HEADS_AT`, `CLUSTER_PREVIOUS_HEADS_AT`).
The importance knows nothing of the surface; the pixel's scores do (below).

**Sampling.** The sampled lights are chosen once per 2x2 block of pixels, from one weighted
reservoir (MegaLights' sampling, and like it at quarter rate): `deferred.sample_blocks`, a
compute lane per block, scores the candidates at one pixel of the block (blue noise picks
which each frame, so each takes its turn) and writes its four lights (row + 1), each one's
score as a bfloat16 and the reservoir's total, after the visible lists in `cluster_lights`
(`data.BLOCK_SAMPLES_AT`, `BLOCK_SLOTS` u16s a block; compose's push constants are full). Compose shades them at each
pixel of the block whose chosen pixel is on its surface (same froxel, depth within 2%,
normals within about 25 degrees), else at a neighbouring block's on the pixel's side,
else (silhouettes) its own block's anyway. Froxel tiles are whole blocks wide, so only
depth splits a block's froxel. Unbiased where they match (every light that reaches
the surface scores above zero at the chosen pixel) but for one cap: a light's sample at a
pixel is kept within `deferred.FIREFLY` (4) times the score the chosen pixel gave it, in
luminance. On a glossy, normal-mapped floor neighbouring highlights differ: a light the
chosen pixel barely saw, faint here, came with a weight of hundreds, and froxel-sized
patches of white dots appeared that the exact reference did not show. The cap took the
camera path's pixels over 40 levels brighter than the reference from 878 to 485 a frame
(median) and lowered its error and block error; still views gain a little bias (view 0:
1.04 to 1.09). Choosing (scoring 40 candidates) was
most of compose's cost; shading stays per pixel. Choosing in compose as well, where no
block matched, held its registers for every pixel (0.6 ms) for no measurable gain.

- **Visible light lists.** `stochastic_tiles` (`shaders/clustered/tiles.lane`, a
  workgroup per 8x8 screen tile) counts the lights the tile's pixels' picks lit this frame
  (compose writes each pixel's two brightest, row + 1, to the R32UI `stoch_picks`) and
  keeps the 8 most picked, after the clusters' lists in `cluster_lights`
  (`data.LIGHT_TILES_AT`). Next frame a pixel reprojects (camera motion) to last frame's
  tiles and reads one of the four nearest by bilinear weight with blue noise, so the lists
  blend at tile edges. Every light on it is a sure candidate; a light found once in a
  glossy reflection (which the froxel's importance ranks low) stays found.
- **Drawn candidates.** `deferred.PROBES` (32) lights drawn from the froxel's running sum,
  stratified by the chosen pixel's own blue noise (draw k takes the light whose span holds
  (k + noise) / 32 of the sum; the guide finds it in a step or two), each weighted 1 / (its
  expected count among them). Neighbouring blocks draw different lights, so the noise is
  the block's own. A shared table of draws per froxel, rebuilt every frame with one random
  offset, made whole froxels brighten and darken together (16x16 blocks jumping by up to 3.7
  levels on a still frame). A light on the visible list, or a head, is left out of these, so
  each light counts once.
- **Scores.** Each candidate scores the luminance of the shading GGX BRDF, as MegaLights
  weighs lights (a Blinn-Phong lobe without Fresnel missed grazing reflections), times the
  light's shadow where it casts one (`deferred.SHADOWED_SCORE`: never below 5% of the
  unshadowed score, so every light that can reach the pixel keeps a chance). Unshadowed, a
  bright light behind a pillar took most of a pixel's draws, each lit nothing, and the
  floor's reflections went black that frame. Four draws are kept in proportion, each from
  one blue-noise value warped as candidates pass (Ogaki 2021; dithered across the four,
  Georgiev et al. 2016), and shaded in full with shadows, weighted total / (4 x score):
  resampled importance sampling, unbiased.

**Stochastic history.** SMAA T2x averages at most two frames, after tone mapping,
and none in fast motion, so it is no accumulator. With `Quality.stochastic`, compose
writes the four sampled lights to their own RGBA16F target (`stoch_tail`) instead of
HDR, divided by the surface's reflectance (`deferred.reflectance`: diffuse albedo
plus F0), so the history holds light rather than texture. The exact lights, the
sun and the environment never enter a history. `stochastic_resolve`
(`shaders/deferred/stochastic.lane`), right after compose:

- takes the mean of the 3x3 neighbours at the pixel's depth
  with the same exact lights: each froxel picks its own four, so its sampled part is a
  different sum of lights. Compose tags sampled pixels with a hash of the froxel's heads
  (`deferred.exact_tag`, in the tail's alpha);
- converts a history with another tag when it is the tag of the heads the surface had
  last frame: `stochastic_shift` (`deferred.shift_fs`) finds the froxel the surface was in
  (reprojection) and its heads then, and writes what the history gains (the old heads that
  are not new, less the new that were not old, shaded exactly, over the reflectance) with
  the old tag. Such a history keeps at most 4 frames (`MOVED_AGE`: it lags the view). Other
  tags are dropped. Dropping every other tag restarted the history wherever a surface
  crossed a froxel's edge: in motion the froxel grid flickered. In its own pass: shading up
  to eight lights in compose cost every pixel registers (0.3 ms of lighting);
- reprojects last frame's accumulation with the G-buffer motion, unjittered (the
  raster jitter only moves samples within the pixel), from the pixel's own texel
  when it is still and bilinearly in motion, dropping taps whose view depth (the
  temporal AO's history) disagrees;
- in motion, keeps a glossy surface's history short (down to one frame from a pixel a
  frame, by roughness: 1 at 0.25 and below, 0 from 0.6; compose writes it into the tail's
  alpha beside the tag): reflections move with the view, not the surface the history
  follows, and trailed behind. By the surface, not the samples: where a reflection has
  just left, the frame samples nothing there;
- trusts a history less the further its luminance strays from the 3x3 mean, in units of
  how far that mean may stray by chance (`TRUST` = 6 times the spread of the mean): its age
  falls with the square of the excess, down to 3 frames (MegaLights' confidence: light
  that moved, came or went is let go quickly);
- does not clamp it to the neighbours: a 3x3 window of sampled pixels rarely holds the
  rare bright samples a history has seen, so clamping darkened the image froxel by froxel
  (in the stress scene, 3.2 levels of bias and froxel-shaped patches); changed light fades
  out over the 16 frames instead;
- blends in the frame with weight 1 / age, up to 16 frames; young pixels blend
  the neighbours' mean instead of their own sample;
- writes the accumulation, its tag and its age into an RGBA16F history pair (`stoch_shift`
  is a third RGBA16F target).

`stochastic_filter` then adds it to HDR (blending one, one), times the reflectance, filtered
where it is still noisy and never written back (MegaLights' order: the history stays sharp).
A pixel's noise is this frame's spread over its 3x3 neighbours over the history's age; above
5% of its light, 8 taps on a Vogel disk turned by blue noise, up to 6 pixels across as the
noise grows, weighted by depth, normal, exact-light tag and light (SVGF's edge stops).

Camera cuts, resizes and graph changes restart the history; with AO
and TAA both off there is no previous depth, so the resolve filters spatially only.
`samples/sponza --noise` measures it against the reference (README: Stochastic history).
See the [Sponza comparison](../../README.md#stochastic-local-light-benchmark).

**Shading** (`compose`, one fragment per pixel): the world position from the depth (the inverse view-projection), the cluster from the pixel and the view depth (`near / depth`), then GGX specular (height-correlated Smith visibility, Schlick Fresnel, and the light of the bounces after the first by Turquin 2019, without which rough metals are too dark) and energy-preserving Oren-Nayar diffuse (`matte_diffuse`; `Lighting.rough_diffuse` off: Lambert), with roughness and metalness from the G-buffer. What no texture varies is not there: `data.light_look` reads it from the material table by the row the G-buffer has. That is a skin's look and scatter width, and of any other surface how rough it is to diffuse light, `data.diffuse_roughness` (0 smooth to 1 dusty; without one, 0.7 times the roughness squared). Terrain, grass, plants, leaves in the air and library materials have none of their own: they go by their roughness. A new value of that kind needs bits in the row and a line in `light_look`, no G-buffer bits. Lights fall off as the inverse square, windowed to zero at their radius; spots by their cone. The lighting pass and bloom use linear R11G11B10F by default. Set `Desc.rgba16f` to use RGBA16F for both. The probe also uses packed RGB by default. Set `Desc.float_probe` to retain RGBA32F for the probe. Only the indirect term receives ambient occlusion.

### Contact shadows

`Lighting.contact_shadows` adds screen-space shadows for the sun. Shadow maps lose what is
a few texels wide: a blade of grass, a pocket's flap, the gap where a thing meets the floor.
`contact_shadow` marches the depth buffer from each pixel toward the sun, and the lighting
takes `min(maps, contact)`, so nothing is darkened twice. Off, there is no pass and no image;
on, one R8 image of the target's size.

It follows [Bend Studio's method](https://www.bendstudio.com/blog/inside-bend-screen-space-shadows/)
and is ported from their code (Apache 2.0: `shaders/contact/LICENSE-bend.txt`; what differs is
listed at the top of `shaders/contact/contact.lane`). All rays to the sun meet at one place on
the screen, so 64 pixels along a ray are one workgroup and share the depths they read. There
is no noise and no history.

| Setting | Where | Default | |
|---|---|---|---|
| `contact_shadows` | scene | off | needs `shadows`; "Contact shadows" in Render Settings |
| `contact_length` | scene | 0.3 | how far a shadow reaches toward the sun, in world units |
| `contact_thickness` | scene | 0.05 | how thick what is seen is taken to be |
| `allow_contact_shadows` | quality | on from Medium | |
| `contact_samples` | quality | 28, 60, 124 (Medium, High, Ultra) | pixels a ray marches at most |

It is off by default, as SSGI and reflections are: scenes saved before keep their look, and
the thickness is a guess that suits some scenes and not others. A thickness of 0.1 smears
grass; under 0.02 its shadows break up.

An object that does not cast (`ObjectRefs.no_shadow`, "Casts shadows" off) is still in the
depth buffer, so it still has contact shadows. Grass is what the pair is for.

Limits:

- **The reach is in pixels.** 60 pixels end a shadow before `contact_length` does when it is
  close to the camera, and sooner at a higher resolution. Long evening shadows of grass need
  the maps (or Ultra, for twice the reach).
- **What the camera does not see casts nothing**: off the screen, or behind something nearer.
- The thickness is assumed. A thin stick has a few dark pixels along its far edge, and dense
  grass seen against the sun a few on its blades.
- A surface facing away from the sun that its normals light anyway (grass shaded like the
  ground) does not shadow itself. The maps do shadow it, so backlit grass is brighter.
- Grass in motion flickers more than with maps: with a still camera 0.88 levels of mean change
  between frames against 0.76, and 0.61 with neither. TAA is what steadies it.

#### Measured

`samples/grass --bench`, 48,000 tufts, High, RX 7900 XTX, GPU idle otherwise, median of 5 runs
(they agree within 2%). In ms:

| Grass is in | Contact pass, 1440p | Sun maps, 1440p | Frame, 1440p | Contact pass, 4K | Sun maps, 4K | Frame, 4K |
|---|---|---|---|---|---|---|
| nothing | - | 0.08 | 2.39 | - | 0.09 | 4.97 |
| the maps | - | 1.15 | 3.57 | - | 1.22 | 6.44 |
| contact shadows | 0.35 | 0.08 | 2.76 | 0.79 | 0.09 | 5.77 |
| both | 0.33 | 1.18 | 3.95 | 0.75 | 1.23 | 7.20 |

The pass alone: 0.22 at Medium and 0.63 at Ultra at 1440p, 0.50 and 1.41 at 4K. Its cost goes
with the pixels, not with the grass. A frame's error against 8192-texel maps with the grass in
them (mean difference in levels, standing in the field): 12.3 without grass shadows, 9.5 with
contact shadows, 4.8 with 2048 maps, 5.7 with both. So contact shadows ground grass for a
fraction of the maps' cost; they do not replace maps where the shadows are long.

### View modes

The runtime renderer has none: compose, tone mapping and the rest of post carry
no view-mode branch, flag or specialization. The editor's and the lights
sample's view modes (G-buffer channels, depth, motion vectors, AO, cascade tint,
cluster light count) are `eng.render.debug` (`debug/README.md`), a module with
its own shaders and pipelines that only tools import. It hooks in through
`render.set_view_pass`: while a pass is set, the frame graph lists a `view` pass
in place of `tonemap` (bloom and TAA off) that reads the frame's targets
(`render.ViewInputs`) and writes the SDR image. A build that never sets one
compiles none of it and records the same frame as before.

### Particles

`set_particles(&r, &system)` gives the renderer an [eng.particles](../particles/README.md) system to
simulate, sort and draw; `step_particles(&r, seconds)`, once in each frame, moves it on (without it they
stand still). The system stays the caller's, who starts and stops its emitters. Sprites are
lit at their corners by the sun, the sky and the cluster's lights with their shadows, take the fog, fade into
surfaces, and pass behind and in front of glass. Smoke between two panes counts as behind both. They
write no motion vectors and cast no shadows. A set system keeps its passes when nothing is alive, so
that an explosion does not reset the temporal history. `sprites.lane`, `shaders/sprites`;
measurements in [docs/particles/DESIGN.md](../../docs/particles/DESIGN.md#drawing-in-the-frame).

### Quality

`render.Lighting` is the scene's look, `render.Quality` what the user's machine spends on it.
`render.combine(look, quality)` makes the `FrameLighting` the passes read (`Renderer.lighting`):
a feature runs when the scene wants it and quality allows it, and scales such as
`shadow_distance_scale` only reduce. Games set it from an options menu:

```
render.set_quality(&r, render.quality_preset(.medium));
var q = render.quality_of(&r);
q.allow_ssr = false;
render.set_quality(&r, q);                 // render.quality_level(q) is now .custom
```

High is the default. [eng.quality](../quality/README.md) keeps a choice in a file. A change may
make targets again and wait for the GPU once, so it is not meant for every frame.

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| Anti-aliasing | FXAA Medium | SMAA Medium, T2x | SMAA High, T2x | SMAA Ultra, T2x |
| Sun shadows | PCF, 60% distance, LOD 4 px | PCF, 80%, 2 px | PCSS, 100%, 1 px | PCSS, 100%, 0.5 px |
| Local shadows: tile, faces a frame, scale | 256, 6, 0.5 | 512, 8, 0.75 | 1024, 16, 1 | 2048, 32, 1.5 |
| Fog: tile, slices, cap | 16 px, 32, 120x68 | 16 px, 64, 120x68 | 8 px, 64, 240x135 | 8 px, 128, 240x135 |
| Mist, if the scene has it: size, stretches, near part in the fog | 1/4, 6, no | 1/2, 8, yes | 1/2, 10, yes | 1/2, 16, yes |
| Ambient occlusion | off | on | on | on |
| Global illumination, if the scene wants it | off | off | on | on |
| Reflections, if the scene wants them | off | on | on | on, traces run to the end |
| Ray-traced reflections, if the scene wants them: rays a frame, up to roughness | off (nor screen space) | 196,608, 0.3 | 393,216, 0.45 | 1,048,576, 0.6, two shadow rays |
| Contact shadows, if the scene wants them | off | 28 pixels | 60 | 124 |
| Terrain: full detail within, far map from | 160 samples, 0.2 samples a pixel | 256, 0.28 | 512, 0.35 | 768, 0.6 |
| Grass: all blades within, last ones at | 9 m, 70 m | 15, 110 | 24, 180 | 30, 250 |
| Trees: detail, the same in shadows, last ones at | 0.5, 0.25, 2 km | 0.75, 0.3, 3 | 1, 0.3, 4 | 1.5, 0.4, 6 |
| Water: places tried for what it mirrors | 0, the sky alone | 10 | 20 | 40 |
| Stochastic lights | off | off | off | off |
| Depth of field, if the scene wants it: taps | 12 | 20 | 36 | 64 |
| Particles: alive at most, size | 32,768, half | 65,536, half | 131,072, full | 262,144, full |

GPU frame medians of `samples/sponza --bench` on an RX 7900 XTX, the lowest of 4 to 7 runs (another
program shared the GPU, so read them as upper bounds):

| ms | Low | Medium | High | Ultra |
|---|---|---|---|---|
| 1080p | 1.63 | 2.16 | 2.43 | 2.72 |
| 1080p, `--fog --mist` | 1.74 | 2.49 | 3.13 | 4.12 |
| 4K | 5.79 | 8.21 | 8.23 | 8.37 |
| 4K, `--fog --mist` | 6.62 | 7.83 | 9.72 | 10.52 |

At 4K the lighting pass takes 3.1 ms at every preset, so the steps are smaller there.

Fog's error is mostly in depth. Against 4 px and 128 slices (Sponza at night with fog and
mist, the mean of 32 frames, 1080p), 8 px and 128 slices reach 60 dB where 4 px and 64 stop at
55, no better than 8 px and 64. So Ultra adds slices and keeps the tiles.

### Screen-space diffuse global illumination

Set `Lighting.diffuse_gi` to `.screen` for one diffuse bounce. The default is `.none`, and
`Quality.allow_ssgi` (on from High) must allow it. Scenes save it as
`environment.diffuse_gi`: `none`, `screen` or `voxel`. Press **G** in the sample viewer to
toggle it. With the Sponza model installed, compare the same view and run
the full camera path with these commands.

```
lane-out/sponza/sponza.exe --view 4 --shot off.ppm
lane-out/sponza/sponza.exe --view 4 --ssgi --shot on.ppm
lane-out/sponza/sponza.exe --ssgi --bench
```

The approach follows [Shubham Sachdeva's screen-space diffuse GI](https://gamehacker1999.github.io/posts/SSGI/).
It shares the nearest-depth pyramid and traversal with SSR. One cosine-weighted
ray per 3×3 block rotates through its receivers. Each neighborhood of 4×4
rays covers 16 hemisphere strata with two shifted STBN samples for jitter.
STBN repeats every 32 frames, which is shorter than the history, so each
32-frame cycle shifts the STBN lookup and rotates its values. Otherwise a still
view converges to the same fixed grain. A hit reads current HDR lighting before
either screen-space effect or fog. This avoids recursively accumulating light. The source includes
specular highlights, so the trace limits peak radiance to 16 while retaining hue.

A 5×5 bilateral filter combines radiance and hit coverage at one third of
each screen dimension. The trace caches decoded normals and depth at this
resolution. Each tap is compared with the depth the receiver's plane has on
that tap's view ray, so walls seen at a grazing angle are still filtered. Each cell's history stands for one fixed pixel of its block (`gi_pixel`), staggered
between cells so that faces a pixel or two wide still own cells. A frame in which
no ray reached a cell's surface counts as no sample, not as darkness. Velocity
reprojects the block independently of ray phase. Each of the four bilinear taps is
checked against stored view depth and normal. When none matches, because jitter
flipped a cell on an edge to its other surface, the 3×3 cells around it are searched.
At rest a cell keeps to its surface: it looks for it among the block's nine pixels,
and if jitter hid the surface altogether, holds its history for one frame (negative
age). Depth tolerances grow with the surface's slope (`gi_slack`), because the depth of
a nearly edge-on face changes by far more than 2.5% within one cell.
History settles over 256 frames while still and 32 in fast motion. A lighting
change must shorten that, but one frame can't tell a change from noise: a
sparse emitter can drop out of the whole 5×5 window. `gi_drift` (RG16F) keeps
each cell's mean difference between new frames and history over about 16 frames,
and its mean square over about 64. Once the mean exceeds 3 standard deviations the
history limit falls toward 8 frames and variance clipping turns on, fully at
about 5. Clipping every frame instead kept a still view from settling and
darkened the bounce near emitters.
A 3×3 joint bilateral upsample applies the receiver's diffuse albedo. Hit coverage
replaces the corresponding diffuse probe contribution, accounting for the
same material occlusion and GTAO as deferred lighting. Misses keep the probe.
Pixels with no matching cell take a rough average of the cells around them.
Metallic surfaces receive no diffuse bounce. SSR runs afterwards when enabled.

Only visible surfaces can contribute. Occlusion changes and screen edges can
change the bounce as the camera moves. Use the GPU profiler's SSGI passes
to time trace, temporal filtering and composite. The depth pass is shared
with AO and SSR and excluded from the sample's SSGI total.

### Off-screen scene (voxels)

The geometry around the camera as voxels, for rays that leave the screen or pass behind
something. It is built, traced, lit, and its light is gathered at the screen; with
`Lighting.diffuse_gi = .voxel` that light is in the frame (see "In the frame"). It is off by default, and then
has no passes and no memory.

```
look.diffuse_gi = .voxel;                        // all of it, in the lit frame (set_lighting)
render.set_voxel_scene(&r, { on = true, .. });   // build it (a view of it does so by itself)
render.set_voxel_scene(&r, { on = true, light = true, .. });   // and light it
render.set_voxel_scene(&r, { on = true, gather = true, .. });  // and gather that light on screen
let st = render.voxel_stats(&r);                 // what the last finished frame did
let bytes = render.voxel_bytes(&r);
```

`samples/voxels` shows and measures it; the editor has its views under View Mode >
Off-screen Scene ([debug](debug/README.md)).

```
lane-out/voxels/voxels.exe --scene room                       # fly around; also shapes, movers, crowd
lane-out/voxels/voxels.exe --scene room --view error --shot room.ppm
lane-out/voxels/voxels.exe --scene crowd --bench              # the tables below
lane-out/voxels/voxels.exe --model Sponza.glb --eye -9.6,1.6,-0.3 --target 4,2.4,-0.2 --bench
```

![Sponza as voxels: color, normals, what a random ray from each pixel hits, and the error](voxels.jpg)

**Grids.** Five levels of 128 x 128 x 128 voxels around the camera, 20 cm at the finest and
twice that at each next: 25.6 m to 410 m wide, so 205 m of reach (`Lighting.voxel_size`: 0.025 for faces, which 20 cm leaves in dark patches). A filled voxel has
two sides that look opposite ways; each keeps base color, emission, a normal and where along
it the surface lies. Levels wrap around, so moving
the camera redoes only the bricks (8 voxels a side) that come into view
(`data/voxels.lane` has the layout).

**At rest and moving.** The GPU compares every object's row with the last frame's. What did
not change for 32 frames is in the grids at rest; anything else, and everything skinned, is
in five levels of 64 x 64 x 64 that are cleared and filled every frame. Nobody marks
anything. Glass is left out. Work at rest is capped at `budget` clusters of 64 triangles a
frame (4096) and goes on in the next frame, the coarsest level first; until a brick is
filled, rays use the next coarser level. While most of a level is unfilled, after a jump,
rays skip it altogether.

**Filling** is conservative along the triangle's main axis: every voxel column a triangle
touches gets a voxel, so there are no holes. In the moving grids most triangles far smaller
than a voxel are skipped (one of 4 or 16 is kept).

**Terrain** (`shaders/voxels/ground.lane`, eng.terrain) is filled from its height samples, a
column of voxels at a time, into the grids at rest: from its lowest to its highest place in the
column's square, one voxel thick, so cliffs have no holes. A voxel's normal and place are those of
the ground that passes through it, its color the materials' mean. Only the side out of the ground
is filled: seen from below it is dark. Where the terrain changes, the bricks that hold it, before
and after, are redone a frame later; a new look of a ground material redoes all bricks. At 1440p on
the outdoor sample's flight, filling takes about 70 us (45 without the terrain), and 85 with a brush
at work in every frame (medians).

**Trees and bushes** (`shaders/voxels/plants.lane`, eng.plants) are filled from their hulls as a job begins, at
rest whatever the wind does. Three things keep a wood from being black inside:

- **Gaps.** `Kind.gap`, worked out from the leaves when a model is imported, is the share of light that gets
  between them through the whole crown. That share of the hull's voxels, by chance, is left out. Chance goes by
  the voxel's place in the world, so nothing changes as the camera moves.
- **Leaves let light on.** A leaf voxel says how much of the light on its other side comes out of this one
  (`data.voxel_through`), so a crown in the sun glows from below in its own color. A ray that begins among
  leaves is not stopped by them (`trace_off`).
- **Crowded crowns share their leaves.** Trees grow into each other in a wood, each with the leaves of one that
  stands alone. Each counts for less by how many share its place.

What is narrower than a voxel is left out as often as it would leave the voxel empty, so far trunks do not
become towers. `set_plants` finds what differs from the plants before, and only the bricks around that are
redone (0.8 ms of CPU for one of 361,665 plants; nothing without voxels). Limits: 65,535 hulls in one level's
box, no wind, no grass blades.

Measured in the outdoor sample's woods, 1440p, RX 7900 XTX, us; median / 99th of 100 / worst of 350 frames,
the camera moving 6 m/s:

| | Without trees | In the wood | Forest edge |
|---|---|---|---|
| Filling the grids at rest | 22 / 80 / 95 | 25 / 370 / 638 | 25 / 746 / 1052 |
| Lighting the voxels | 137 / 469 / 482 | 237 / 666 / 687 | 252 / 693 / 934 |

The peaks are frames in which new ground comes into the finest grids: a large crown is few triangles of many
voxels, and one lane walks all of a triangle's.

**Tracing** (`shaders/voxels/trace.lane`) walks the grids at rest either by *blocks*, plain
voxels that skip empty blocks of 8, 4 and 2, or by *distances*, a 4-bit distance per voxel
to the nearest filled one. Where nothing is within 8 voxels the distances go on in the
next coarser level, and come back to the finer one near something. Moving grids are always
walked by blocks, and only inside a box around all that moves. Both ways end in the same
voxel, and both then intersect the plane of the side that looks at the ray.

What was hit is read after the loop: reading it inside, though once a ray, made every step
slower (25% in all).

#### Measured

RX 7900 XTX, 2560 x 1440, `--bench`, medians in microseconds.

| Grids at rest, a frame | GPU |
|---|---|
| Nothing to fill | 21 |
| Walking or running, the 2 to 25% of frames that fill | 32 to 152 |
| Jumping 60 m into Sponza, 6 frames | up to 350 |
| Building the distances, part of the above | 1 to 29 |

(Other programs on the GPU add 0.6 to 0.9 ms to a random pass now and then, also to idle
ones: the bench gives a 90th percentile, and such frames can still show in it.)

| Moving grids, every frame | GPU |
|---|---|
| Nothing moves | 7 |
| 50 characters of 8,700 triangles | 96 to 113 |
| 50 characters of 35,196 triangles (a Mixamo character) | 345 to 427 |
| 4,096 boxes and spheres | 355 |

| A ray a pixel (3.7 million) | Blocks | Distances |
|---|---|---|
| Sponza, from the camera | 846 | 667 |
| Sponza, random from each surface | 2083 | 1507 |
| Room, from the camera | 962 | 621 |
| Room, random | 1574 | 1207 |
| Shapes, random | 2846 | 1652 |
| 50 characters, random | 3145 | 2300 |

Memory is 190.4 MiB, all of it fixed: 166 for the grids at rest (5 of them distances) and
the rest for the moving ones and tables. Nearly all of it is empty: 0.3 to 5.4% of the bricks at
rest hold anything in these scenes (`VoxelStats.filled`), so bricks from a pool would take a
fraction of it.

**Distances win** and are the default: 18 to 42% faster for 5 MiB and at most 29 us in a frame
that fills. They do not look better: the pictures of the two are the same but for a few pixels,
because the smoothness comes from the plane in the voxel, which both have. On a sphere the hit
is 2 cm off on average, and 19 cm at worst.

Characters are close to the 0.5 ms they may take, and their cost grows with their triangles.
Meshes have no LODs yet; the fill picks the coarsest that fits a voxel once they do.

#### Thin walls

A wall never has holes, however thin (tested to 2 cm). Its two faces look opposite ways, so
they are a voxel's two sides whatever way the wall stands (`data.voxel_side`), and a ray gets
the one that looks at it. A sheet with a two-sided material fills both.

Two surfaces that look much the same way still share a side, and the larger triangle wins: at
corners and in folds of cloth a ray can get a surface that looks away from it. The error view
shows these places in green: 1% of the picture outside the room with 10 cm walls (13% when a
voxel had one side) and 10% in Sponza (24%). `voxels.radiance` counts such a hit as dark.

#### Light

![One bounce in the room, by sun and by a lamp; Sponza's voxels under 200 lamps, and their bounce](voxels_light.jpg)

`shaders/voxels/light.lane` lights every side of every filled voxel (`VoxelSettings.light`), and
`voxels.radiance` gives what a ray's hit sends back: the light on it, its color, its emission.
Shadows are rays through the voxels, whatever the lights' and objects' shadow settings, so
nothing depends on shadow maps or on what the camera sees.

- *Direct*: the sun, and two of the lamps in reach, picked by how much they give. New each time,
  with no history, so a lamp that goes out is gone at the voxel's next turn.
- *Around*: a ray in a random direction, averaged over about 16 turns (1 s), kept apart from the
  direct light. It brings the sky's light, or that of the voxel it hits, which has its own light
  from around: so light bounces without end, a bounce further each turn. A change in the light
  takes about 1 s a bounce to settle.
- A ray that begins inside a wall at rest brings nothing (`Hit.buried`): in corners it would see
  the next wall's outer side, and bounces would spread that. A brick not lit yet
  (`VOXEL_UNLIT`) gives none.
- Bricks at rest take turns, a quarter of them a frame (`light_every`); one just filled is lit
  at once, with 8 sky rays. What moves is lit every frame, with one.
- Lamps count from the voxel's surface; no nearer than half a voxel, or a voxel beside a lamp
  would blaze.

| Lighting, every frame, 2560 x 1440 | GPU, us |
|---|---|
| Room | 106 |
| Sponza, sun and sky | 132 |
| Sponza, 200 lamps, no sun | 166 |
| Sponza, 1000 lamps, no sun | 194 |
| 50 characters of 8,700 triangles | 346 |
| 50 characters of 35,196 triangles | 387 to 468 |
| Frames that fill bricks at rest | up to 700 |

It takes 177 MiB more: 367 MiB with the grids. The sides are spread over workgroups one by one:
with a workgroup per brick, sides waited for each other's rays and all of it took 2.6 times as
long.

**Leaks.** `samples/voxels --scene sealed` is the room with its doorway walled up: any light in it
is a leak. Under full sun and sky, and with a lamp outside, no voxel in it is lit. Of 15 million
rays from its pixels 4 got out, through the edge where voxels meet. A test in
`shaders/voxel_scenes` has it at an angle, and so far off that its 10 cm walls are in voxels of 40
and 80 cm.

A ray that starts at a surface may start in a neighboring voxel, behind it: use
`voxels.trace_off`, which goes on through what looks away near the start. It does not at rest
where a voxel has two sides, as that may be a thin wall, so a few places where a thin thing
stands on the floor stay dark.

A single voxel's light is noisy with many lamps, or a small opening to the sky; it is meant to be
read by many rays.

#### Screen probes

![The light that reaches each surface: brute force and the probes, in Sponza (brightened) and the shapes scene](screen_probes.jpg)

`shaders/screen_probes` (`VoxelSettings.gather`, `gather.lane`) gives every pixel the light that
comes to it from all around, off the screen too. `screen_probes.probe_light` reads it.

- *Place*: a probe per tile of 16 x 16 pixels, on the surface of one of its pixels, another one
  each frame.
- *Rays*: 64 a probe, so one for every four pixels. 63 go out, spread by the cosine, and bring
  the voxels' light or the sky's. One goes back to its own surface, for pixels that face a bit
  away from it. A ray brings at most 16 (exposed): a small thing far brighter than that would
  show as specks, so it gives less light than it should.
- *Sum*: spherical harmonics, second order, 9 numbers a color. A pixel takes them for its normal.
- *Smooth*: with the 8 probes beside it, then over up to 12 frames, only among probes on the same
  surface. A change in the light takes about that long to show in full.
- *Pixel*: the four probes about it that lie on its surface. Where none does, on a thin thing or
  at an edge, the twelve around those are asked, and if none of them does, the nearest have to do; `Probe Fit` shows where (black).

Against the brute-force view (16 rays a pixel, the mean of 40 frames), means of 4 x 4 pixels:

| Scene | Mean light | Error, median | 90% are within |
|---|---|---|---|
| Shapes | -0.4% | 1.3% | 8% |
| Room | -0.2% | 7% | 23% |
| Sponza | -0.2% | 11% | 52% |

What is wrong is what is small: contact shadows, folds of cloth, the inside of corners. A probe
every 16 pixels cannot have it; SSGI, which works at that scale, adds what is near. From one frame to
the next, at rest, a pixel in Sponza changes by 1.1% (median), and one in ten by more than 11%, in
the darkest parts. In the walled-up room the probes stay black.

| Every frame, 2560 x 1440, us | Rays | Averages | Each pixel's light | With filling and lighting the voxels |
|---|---|---|---|---|
| Room | 540 | 24 | 308 | 1000 |
| Shapes | 620 | 20 | 303 | |
| Sponza | 610 | 26 | 313 | 1100 |
| 50 characters of 8,700 triangles | 900 | 20 | 299 | 1700 |
| 50 characters of 35,196 triangles | 1240 | 20 | 300 | 2400 |

These are 10th percentiles: another program had most of the GPU, and the medians of the rays were
10 to 100% higher (`--bench --probes-only` prints both). With the camera walking, rays among
characters take 10 to 17% more. Global illumination is to take 2 ms in all, so **the last row is
over it**, before SSGI. The probes take 24 MiB.

The cost is in the rays, and most of that in the few that go far along the ground. Spreading them
by the cosine sends fewer there, and adding them up in a pass of its own frees the lanes whose
rays are done: together 2.0 to 1.0 ms with 50 characters.

#### In the frame

`Lighting.diffuse_gi = .voxel` lights the frame with the probes, and with SSGI for what is too small
for voxels. `Quality.allow_voxel_gi` (on from High) must allow it, or it is `.screen`; without
`Quality.allow_ssgi` it is the voxels alone, to look at them. In the editor: Render Settings, Global
Illumination, Diffuse method. In the sample: `samples/voxels --view lit --gi --ssgi`.

- *Diffuse*: `gather_light` writes each pixel's light from the probes, and `compose` takes it
  instead of the environment's, times AO. The pixel averages it too, each frame counted by how
  well its probes fit the pixel (`probe_held`): on a thing a few pixels wide, or round, one frame's
  probe is on it and the next one's is not, and on a ribbed wall one is on a rib and the next
  between two, so such things flickered. It averages up to 64 frames while the light only wobbles.
  When the frames stay on one side of the average the light has changed (`probe_drift`: their
  difference with its sign, against that without), and it averages 16, or 4 where the probes fit
  well and have long averaged themselves. The images take 56 bytes a pixel, 197 MiB at 2560 x 1440.
  When the sun goes out, 95% of the change shows within 10 frames.
- *Turned on*, or in a new scene, the frame goes on as it was until the voxels are filled and
  have had 24 frames of light (`warm_up`), each brick lit every frame: about half a second. Before
  that rays find the sky where walls are to come, and the picture was blotchy and too bright. SSGI
  stays as it was too, and the other effects keep what they have gathered.
- *Reflections* that the screen does not have come from the probes too, on rough surfaces
  (`probe_shine`, `deferred.reflected`). `gather_light` reads them along the reflection, as broad as
  the roughness makes it, less the part of the lobe behind the surface. Nine numbers hold nothing
  sharper than roughness 0.6: a mirror by them is a milky haze. So they come in from roughness 0.25
  to 0.55, and below that it is the sky, dimmed by how much less light comes to the pixel than an
  open one would give, or walls indoors would shine with what is behind them. That leaves glossy
  metal indoors too dark where the screen has nothing for it. The probes know how much of each way
  is sky (the w of four of their words): there its own reflection makes theirs sharp again.
  `Reflection Source` shows which is which. It takes 35 us more in `gather_light` and 4 in the
  averages at 2560 x 1440.
- *SSGI* becomes a correction (`gi_trace_probes`): a hit brings how much what it sees differs from
  what the probes say comes from there, more or less, and a miss nothing. Only hits within 4 to 8
  voxels count. Further ones made the picture depend on what is on screen, and grainy while the
  camera moved.

In a gap no wider than a voxel (two boxes 10 cm apart), rays begin in the wall across from them:
its sides are darker than they should be.

It uses no light from what is not in the voxels. Glass, particles and fog still take the
environment's light.

| Every frame, 2560 x 1440, us | Lighting voxels | Probes: rays, averages, pixels | SSGI alone | SSGI with it |
|---|---|---|---|---|
| Room | 112 | 485 + 23 + 354 | 560 | 610 |
| Sponza | 129 | 551 + 25 + 390 | 630 | 675 |
| 50 characters of 8,700 triangles | 267 | 887 + 18 + 270 | 400 | 445 |

Filling the voxels comes on top. This is the first version that looks right, not a fast one.

### The scene for ray queries

For effects that trace rays on ray tracing hardware. It is off, with no pass and no GPU memory, until
`set_ray_scene` or a view of it asks; `ray_scene/README.md` has how to trace it, what it costs and
what it leaves out.

### Stochastic screen-space reflections

Set `Lighting.specular_gi` to `.screen` for lit frames (default `.none`; `Quality.allow_ssr`, on from
Medium, must allow it). SSR runs after stochastic
lighting, before after-lighting materials and fog. Tool view passes skip SSR.
The additional images are allocated on first use and retained. With packed
HDR, budget about 87 MiB at 1080p or 341 MiB at 4K before driver alignment.

- One 32x32 tile per workgroup generates the two depth pyramids. GTAO keeps its
  far-weighted linear depths. SSR stores nearest reverse Z (max) in a separate
  atlas at levels 1 through 5 and reads level zero from the G-buffer. Either
  reduction can run alone.
- Each 2x2 block traces from its first pixel (`block_pixel`). Rotating the origin
  made blocks on edges alternate between surfaces and sparkle. Two offset STBN samples select a
  visible GGX normal. Roughness up to 0.05 uses the mirror direction. The
  shared traversal clips each ray to the frustum once and walks at most 64
  cells. Only candidate 2×2 cells trigger full-resolution validation at both
  ends of the segment. A rejected candidate gets one retry. Starting at
  step 16, every eight steps rays above roughness 0.08 stop
  when fewer than `Quality.ssr_min_lanes` lanes remain (default 4, zero
  disables the cutoff). Reflections fade to the probe over roughness 0.5-0.6.
- Half-resolution resolve weights four nearby hits by geometry, specular
  response and inverse sampling PDF. Hit velocity reprojects the reflected
  object into the previous HDR pyramid. Level-zero alpha holds view depth.
  Invalid reprojections sample current lighting. `Quality.ssr_current` forces
  that unfiltered source for comparison. Misses retain probe lighting.
- The separate reflection history tracks the virtual image behind a static
  reflector using weighted ray length, shortened by the mirror equation where the
  surface curves (`image_distance`; the curvature comes from the 3×3 normals, along
  and across the plane of incidence). A ball's image stands just behind its surface,
  so a flat mirror's distance would drag ghosts over it. Moving reflectors and failed
  candidates fall back to surface velocity. Depth, normal and roughness reject mismatches.
  Where nothing in the 3×3 neighbourhood moves, history from any surface in it is
  accepted, because jitter alone flips which one a block on an edge shows. The sign
  of the stored age marks blocks where something moved: if nothing moved there last
  frame either, history is kept whatever the geometry says, because ribs and rims
  thinner than a block flip further than the neighbourhood shows. A block that lands
  on a surface without reflections beside one with them takes its neighbours' rays
  and keeps its history (`beside`). Dropping it restarted rims from one ray.
  History is read with a Catmull-Rom filter held inside its four texels
  (`sharp_history`), since bilinear widens mirrored lines while the camera moves.
  The resolve reduces the weight of bright ray hits before reconstruction.
  A 3×3 filter on the ray grid combines premultiplied
  radiance and confidence. Weights fall with distance, luminance and changes
  in depth, normal and roughness. Both stages normalize their weights to
  preserve uniform highlights. Mirrors bypass this smoothing below 0.045
  roughness and it reaches full strength at about 0.112.
  Over the first pixel/frame of jitter-free motion, smoothly introduce
  jitter correction and raise the trusted EMA response from 1/64 to 1/16.
  Fade in an 8% correction toward the local variance bounds for history
  outside them, so a matching reflector can shed stale highlights.
  Geometry disagreement and parallax lost on fallback increase both variance
  clipping and the EMA response. Independently moving hits (velocity minus
  camera motion) always clip and use a 1/4 response. The sign of the resolved
  distance carries the moving-hit flag. Camera cuts, resize, graph changes
  and source switches reset history.
- The composite bilinearly upsamples the history and replaces specular IBL
  using deferred lighting's specular factor. It writes HDR and builds the next frame's RGBA16F radiance atlas
  in one dispatch with one thread per output pixel in a 16×16 tile. The first
  reduction uses luminance weights, followed by box averages through level 4. Feedback excludes fog, bloom and tone mapping.

### Ray-traced reflections

`Lighting.specular_gi = .ray_traced` is screen space with rays for what it misses (`reflections.lane`,
`shaders/ssr/reflect.lane`): a mirror shows what is behind the camera, a metal room its own walls. It is
off by default, and off it costs nothing: no pass, no memory. It needs a GPU with ray queries, and
`Quality.allow_ray_reflections`; without either it is `.screen`. It keeps the scene for ray queries
(`ray_scene/README.md`), whose memory and time come on top.

- **Only what the screen does not answer.** A block whose march hits is done. One that the march is
  half sure of (the fade at the screen's edge) is the screen's in half of the frames and a ray's in the
  other half, by blue noise, so the two meet in a dither the filters even out and not in a line. Blocks
  rougher than `Quality.reflection_roughness` trace none, and over the last 0.1 before it fewer and
  fewer do. `Quality.reflection_rays` is the most a frame starts; past it blocks take turns, and one
  without its turn keeps its history or takes its neighbours'.
- **The same ray.** It has the direction the march had (`lobe_of`) and leaves the drawn surface by as
  much as that can be off the finest mesh, which is what rays meet: `Culling.lod_error_px` at that
  distance, outward and toward the eye, where nothing is in the way. If it ends at a place that is on
  the screen after all, the block becomes a hit of the screen's: that light is exact.
- **Hits are lit** (`reflect_shade`) with emission, the sun and the lamps, one ray for the sun's shadow
  and `Quality.reflection_lamps` for those of the lamps (picked by how much light they give; lamps
  without shadows are all added). Past 24 lamps the hits look them up in nested grids around the camera
  (`reflect_lamps`). The light from all around is the voxels' with `diffuse_gi` `.voxel`, and else the
  environment's, which does not know walls. A mirror in a mirror is followed `Quality.reflection_bounces`
  times.
- **The filters are screen space's**, as kernels of their own (`resolve_rays`, `temporal_rays`,
  `composite_rays`: the same code with `comptime` branches, so `.screen` is unchanged). `ssr_rays`
  holds each ray's light and how far it went; a hit on something that moved or is skinned is marked as
  moving, as the screen's are. The composite does not dim what rays found by ambient occlusion.

- **Smooth where half size shows.** A sharp ray starts anywhere in its block of 2x2 pixels, so the edges
  in a mirror are averaged and not stairs. What is lit by voxels in a sharp reflection reads them over a
  disc a few voxels wide, or their cells would show. Rough surfaces share four more neighbours in the
  resolve, and a lobe's outer tenth is left out, which would be white specks around lamps.

What it does not do: hits have base color, roughness, metalness and emission, no normal maps, and
library materials only their constant values; glass, sprites, clouds and fog are not in reflections of
what is off screen; metal in a reflection has the voxels' or the environment's own reflection past the
last bounce. `reflect_tests` compares a mirror's picture with the same things seen directly.

What rays add to screen-space reflections, at 2560x1440 on an RX 7900 XTX: GPU ms, medians of 240 frames
of a still view (`samples/sponza --bench --1440p --ssr`, then `--rt`; the budget at High was 1.0).

| | Medium | High | Ultra |
|---|---:|---:|---:|
| Reflections sample, gallery, view 4 | 0.42 | 0.67 | 0.93 |
| Reflections sample, mirror room, view 0 | 0.48 | 0.77 | 0.90 |
| Sponza at night, `--polished`, view 0 | 0.44 | 0.62 | 0.84 |
| of it in Sponza: rays, light on hits, filters | 0.16, 0.13, 0.15 | 0.17, 0.25, 0.20 | 0.18, 0.42, 0.24 |

With the camera on its whole path at High: 0.61 in Sponza, 0.91 in the mirror room, where metal fills
the picture for much of the way; single frames there are over 1.0.

The scene for ray queries is not in these: 0.06 ms a frame in the two samples, nothing in a still Sponza.
At High the effect holds 18 MB, beside that scene's own (21 MB for the mirror room).
Outdoors, the terrain in that scene adds 0.03 to 0.05 ms for the light on hits and 35 MB in a still view,
and 1.3 ms at the 95th percentile of a flight, in frames that build ground as the camera moves on
([the ray scene](ray_scene/README.md)).

For a stationary stability check, run
`lane-out/sponza/sponza.exe --showroom --noise --view 0 --frames 32`.
The reference row uses deterministic local lighting with SSR enabled. Repeat
with `--no-ssr` for the residual from other effects. For motion replace
`--view 0` with `--move --time 8`. Motion includes real image changes.
See [Light Lab](../../samples/lightlab/README.md) for the combined 1440p
benchmark and a scene that isolates diffuse bounce and reflection quality.

`--polished` overrides Sponza's mat_9 in memory only. Drop it for the authored
materials. Replace `--shot FILE` with `--bench` for the 2,880-frame flythrough.
Add `--4k` or `--ssr-lanes N` to compare resolution and occupancy.

```
lane-out/sponza/sponza.exe --polished --shot off.ppm --view 0
lane-out/sponza/sponza.exe --polished --ssr --shot recursive.ppm --view 0
lane-out/sponza/sponza.exe --polished --ssr-current --shot current.ppm --view 0
```

Original measurements before the stationary history change on RX 7900 XTX, Sponza night with `--polished`, 120 warm-up frames,
one camera loop. GPU times in ms. The SSR total is the median of the per-frame
sums of its four passes. The shared depth pass is timed separately.

| Resolution | Frame off | Frame recursive | SSR median | SSR p95 | Depth levels |
|---|---:|---:|---:|---:|---:|
| 1920x1080 | 3.347 | 4.941 | 1.174 | 2.714 | 0.025 |
| 3840x2160 | 9.385 | 14.242 | 5.254 | 7.377 | 0.086 |

At 1080p, trace medians for cutoffs 0, 2, 4 and 8 were 0.448, 0.411,
0.375 and 0.310 ms. On view 0 after 64 frames, the mean absolute RGB
difference from cutoff 0 in the floor crop (380,700)-(1540,1080) was
0.066 levels at 4 and 0.278 at 8 on a 0-255 scale. Keep 4 as the default.

### Volumetric fog

Set `Lighting.fog_density` to extinction per world unit at `fog_height` (world Y).
Zero disables the global medium. Without local volumes all three passes then skip.
Positive `fog_falloff` lowers density exponentially
above that height. Use zero falloff for uniform fog. `fog_albedo` is sRGB, and
`fog_anisotropy` controls Henyey-Greenstein scattering (positive toward the light).
`fog_distance` ends integration at a view depth of 64 by default. The sky and more
distant surfaces receive that last slice. Sponza's `--fog` sets density to 0.022.

Local fog uses the same grid, anisotropy, lights, integration range and history.
`scene.apply_environment` packs visible boxes and spheres into the frame upload
(up to 32). Injection tests the sample in each volume's local coordinates and
smoothly fades toward the boundary. It sums extinction, scattering coefficients
and emission, then scales the mixture by the fraction of extinction left after
subtraction. This makes overlapping cutouts independent of authoring order.
The loop costs time per visible volume even if it is off camera.

The renderer bakes a periodic 32-cubed Perlin-Worley texture on first fog use.
Each R8 slice repeats its first column and row in a 33 by 1056 atlas (34,848 bytes).
Two bilinear taps interpolate in Z. Wind translates the pattern relative to the
volume center in world axes. Turbulence adds a second octave that travels at a
different speed. Erosion thresholds the pattern before strength mixes it with
uniform density. Set `Renderer.fog_time` to nonnegative seconds to drive playback
or capture a repeatable frame. The default follows the renderer's clock.

- **Fog lighting** shades one sample per froxel in an atlas of 64 logarithmic
  depth slices, 8 by 8. Each slice is one eighth of the target dimensions rounded up, capped
  at 240 by 135. That is High; `Quality.fog_tile`, `fog_slices`, `fog_max_columns` and
  `fog_max_rows` set others (`fog_grid`), and the targets are made again on a change. At High the two RGBA16F history images and the integrated volume together use
  at most 47.5 MiB of texels, allocated on first use and retained when disabled.
  Injection uses the ambient tint, the sun with a cascade comparison, and every light
  listed in the sample's cluster with local atlas visibility, even when surface shading
  is stochastic. Dense clusters therefore cost more. This is single scattering with
  shadows from geometry. The medium itself does not cast shadows.
- **Fog integration** walks each column front to back in compute. It integrates the
  source and extinction analytically over the ray length of each segment. Injection
  jitters the depth sample and reprojects the cell center before integration. The
  default history weight is 0.875; in a frame where a light row or the sun jumps in brightness by more than half again (a muzzle flash, a light switched on or off: `fog.jumped`, `LightingFlags.light_jump`), cells whose in-scattered light changed by more than about a factor of two drop their history in proportion, so short bright lights show at full strength and leave no trail (extinction always blends). Every other frame keeps the full weight: jitter alone changes a cell that much at the edges of cones and shadows. A light close to a cell against the slice's length (`SPLIT`, `MAX_SPLIT` in `shaders/fog`) is sampled at up to 4 depths in the slice each frame: the tip of a spot light's beam changes too fast inside one slice for a single jittered sample, and shimmered with the camera still. Reduce `Quality.fog_history` for fast lights that leave
  trails, or set it to zero to disable history and jitter. A camera cut, resize, graph
  change or fog distance change resets history.
- **Volume materials.** A material library's injection stage (`render.set_volume_stage`; `eng/material/README.md`) replaces `fog_inject` in frames that have a volume whose `FogVolume.material.x` (its definition's slot) is not 0, Standard Volume. The stage is built from the same steps as the built-in one (`froxel`, `global_medium`, `shape`, `add_standard`, `add_custom`, `light` in `shaders/fog`), so the built-in frame is bit for bit what it was. Each volume record carries its material instance's 96 parameter bytes. With volume materials the anisotropy is the scattering-weighted mean of each volume's `g` and the global one. A volume whose slot the library does not have is left out.
- **Surface materials** (`surface_materials.lane`, `eng/material/README.md`): a library's G-buffer stage per definition slot (`render.set_surface_stage`: an opaque and a no-cull pipeline). The view's draw buckets are one per (definition, coverage) pair material rows use, assigned as rows are written (`assign_bucket`, into the row's flags; up to `data.MAX_BUCKETS`, 32); culling reads the row's bucket in the view (`FrameHeader.bucket_view`) and its coverage in depth views. Buckets are kept for the renderer's life, not reset with the scene, since rows written by others (an asset database's) keep theirs, so custom surfaces cast shadows like Standard Surface. `render.surface_row` makes an instance's row. Sponza with 16 definitions: G-buffer 0.175 → 0.126 ms at 1080p (simpler than Standard's five maps), culling 0.017 → 0.036 ms.
- **Post-process materials** (`post_materials.lane`, `eng/material/README.md`) run at four points of the frame: after compose and stochastic lighting (HDR, before fog), after fog (HDR, before bloom and tone mapping), after tone mapping (SDR, before anti-aliasing) and before UI (SDR, after anti-aliasing: TAA does not smear what it adds). Before UI, TAA and FXAA write `sdr_alt` still sRGB-encoded (`taa_gamma_fs`, `fxaa_gamma_fs`), the chain alternates it with `sdr_raw`, and `Pass.post_display` writes the display's target, which the grid, the selection and the overlay continue (`Config.post_ui`). A screenshot's capture is taken before anti-aliasing, so it leaves the before-UI chain out. `render.set_post_stage` makes a library stage a pipeline; `render.set_post_chain` sets the frame's passes (4 per point, 8 in all), which `frame.build` lists as `Pass.post` (arg: the chain entry) from `Config.post_lighting`, `post_hdr` and `post_sdr`. A chain ping-pongs between the point's target (`hdr`, `sdr_raw`) and its alternate (`hdr_alt`, `sdr_alt`, made on first use); an odd chain ends with a `post_copy` back, so the passes after the point read their usual target. Without a chain the frame is what it was. `graph.MAX_PASSES` is 152 and `MAX_BARRIERS` 448 for the longest chains.
- **Fog composition** samples the integrated volume at the surface depth with two
  bilinear taps clamped inside their slices. HDR blending adds the scattered radiance
  to the attenuated scene after stochastic lighting and before bloom.

### Sky and atmosphere

`Lighting.sky_mode = .atmosphere` replaces the environment image with
[Hillaire's 2020 sky](https://sebh.github.io/publications/egsr2020.pdf), seen from near the
ground (`sky.lane`, `shaders/sky/`). The default is `.image`; new scenes from the editor use
the atmosphere. Rayleigh scattering, Mie scattering and ozone are Earth's, times `air_rayleigh`,
`air_mie` and `air_ozone`. A world unit is a meter, and `sea_level` is the world Y of altitude 0.

- **The sun** is in lux above the atmosphere (about 128,000). With `sun_through_air` (on by
  default) its light on the scene is colored and dimmed by the air in front of it, and is gone
  below the horizon; off, the scene gets it as authored. `sun_size` is the disk in degrees.
- **Tables** (`sky_tables`): transmittance, 256 x 64, and multiple scattering, 32 x 32. They
  hold no sun, so they are made only when the air changes.
- **View** (`sky_view`): the sky in 192 x 108, with rows packed toward the horizon and columns
  by the angle from the sun. Made when the sun, the air or the camera's altitude changes.
- **Air** (`sky_air`): light and transmittance in front of things, 32 x 32 x 32 out to 32 km,
  every frame. `air_distance` scales how much air there is.
- **Light** (`sky_light`): the sky in a 256-square octahedral probe, blended over time on the
  GPU. Each update halves the blended image down to 8 x 8, then filters the glossy levels
  with GGX samples that each read the size covering their share of the lobe (from the finest,
  the sun's glow showed once per sample), and makes the diffuse level by projecting it into spherical harmonics (L2) and convolving with the cosine. It stops 1.5 s
  after the last change. SSR, SSGI, glass, particles and fog read this probe.
- **Composition** (`sky_apply`): the sky, the sun's disk and the air go over the opaque scene
  after lighting and before the froxel fog, so the fog lies on top with its own transmittance.
  Glass and particles apply the air at their own depth, then the fog.

Distance haze has no shadows: a mountain does not darken the air behind it. The froxel fog does
have them, up close. Under clouds it
has theirs. Space views, the moon and stars are not done.

On an RX 7900 XTX (`--project samples/sky/Sky.lproject`, median ms):

| Pass | 1440p, still sun | 1440p, moving sun | 4K, moving sun |
| --- | --- | --- | --- |
| View | 0 | 0.018 | 0.018 |
| Air | 0.025 | 0.024 | 0.024 |
| Light | 0 | 0.112 | 0.115 |
| Composition | 0.072 | 0.072 | 0.162 |

A change of the air itself adds 0.03 ms for the tables.

### Clouds

`Lighting.clouds` is up to four layers of cloud in the atmosphere's sky (`clouds.lane`,
`shaders/clouds`). `cloud_sky(.fair)` and the others (`broken`, `overcast`, `rain`, `storm`,
`high`, `mackerel`, `layered`) fill all four; `cloud_layer(.cumulus)` is one layer as its kind
usually is, for each of the eleven kinds from stratus to cirrus. A layer has its cover, density,
base, thickness, size, detail and wind. Without layers, with an environment image for a sky, or
with `Quality.allow_clouds` off, there are no passes, images or pipelines.

```text
var l = render.Lighting{ sky_mode = .atmosphere, .. };
l.clouds = render.cloud_sky(.fair);
render.set_lighting(r, l);
```

- **Baked noise, put together.** Nothing is computed at a sample: the first frame bakes four
  tiling textures on the GPU (`noise.lane`; weather 512^2, shapes 128^3, detail 32^3, sheets
  1024^2, 2.8 ms once), and a kind is weights over them. The weather map alone says most of a sky
  is empty, and how far the next cloud is. Heaps and decks are marched; thin high cloud
  (altocumulus, altostratus, cirrus, cirrostratus, cirrocumulus) is a sheet of three reads.
- **Light.** A layer repeats after 33 km times its size, so a volume over one tile (512 x 512 x
  16 to a deep layer, 256 below High) holds the optical depth toward the sun and straight up
  everywhere, the layers above included; 1/32 of it is made again each frame. A sample then needs
  one read of it, and one more density toward the sun. The sun is scattered in three lobes: once,
  a few times, and as diffusion has it for thick cloud. The sky lights it from above, and the
  lit ground and low sky from below. All in the atmosphere's units and colors.
- **March** (`cloud_march`): one texel of every 2 x 2 of an image of half the frame's size (a third
  at Low), offset by blue noise. Rays end at land where a texel is all land, and otherwise go on
  past its edge, so the land's outline never shows in the clouds.
- **Accumulation** (`cloud_resolve`): reprojected by the clouds' distance, the camera and the wind,
  held within what is there now. After a cut or a change of weather it starts over.
- **Haze and fog.** The air in front of a cloud is taken from the sky's own light, so it is counted
  once; the froxel fog lies over it all. Land that reaches the clouds goes into them. Seen from
  among or above the clouds, they lie over the land and the sea too.
- **Shadows** (`shaders/cloud_shadow`, `sun_left`): one 512 x 512 map of what the clouds leave of
  the sun, read by surfaces, glass, particles, voxels, the distance haze and the froxel fog, which
  gives shafts through the gaps.
- **Sky light.** The probe sees the clouds in a 128 x 128 panorama, a sixteenth of it new each
  frame. With clouds the probe's update is spread over four frames.

GPU time all of it adds on an RX 7900 XTX at 1440p, ms (`samples/clouds --bench`, median of 200
frames against the same frame with clouds off):

| Sky and view | Low | Medium | High | Ultra |
| --- | --- | --- | --- | --- |
| Fair, half sky | 0.23 | 0.31 | 0.36 | 0.43 |
| Layered (two deep layers), half sky | 0.32 | 0.36 | 0.42 | 0.50 |
| Broken, straight up | 0.22 | 0.38 | 0.40 | 0.48 |
| Storm, mostly sky | 0.30 | 0.42 | 0.47 | 0.61 |

The worst frames are 0.3 to 0.6 ms over the median, as they are without clouds. A change of the
layers makes the light whole in one frame: 0.8 ms at High. Memory at 1440p: 17 MB of noise, 25 MB
of images (11 at Low) and 8.4 MB of light for each deep layer (2.1 below High), so 51 MB for a
fair sky at High.

Against a reference of the same clouds (`--compare`: six-meter steps, every pixel, a finer light
volume, standing still), in levels of 255, fair sky at 1080p:

| Mean error | Low | Medium | High |
| --- | --- | --- | --- |
| At rest in the wind | 3.5 | 2.4 | 1.4 |
| Turning 120 degrees a second | 3.2 | 2.0 | 1.6 |
| One frame after a cut | 4.4 | 2.9 | 1.9 |
| From frame to frame, at rest | 0.08 | 0.08 | 0.07 |

A layer can have a **cloud material** instead of its kind's shapes: a function in a project's
library that returns density, color and light of its own, edited while the editor runs
([eng.material](../material/README.md#libraries), `set_cloud_stage`). In the stratocumulus' place
`rolls` of samples/materials costs 0.27, 0.28 and 0.30 ms at Low, Medium and High, against its
0.29, 0.31 and 0.34; `thunderhead`, 8.5 km deep, 0.34, 0.39 and 0.45.

Known limits: a layer's pattern repeats (33 km times its size), which shows from high up in small
sizes, and near the horizon a deck's far side is a little grainy. For a few frames after a cut
edges are blocky, and where a ridge only just reaches a deck's base a pale line a few pixels long
can show on it. Flying through clouds works but is neither tuned nor measured. Shadows are as fine as the
map, 64 m times the size. A layer shades only what is under the lowest one, and the panorama is
seen from the ground. The moon does not light clouds, since there is none.

### Mist

`Lighting.mist` is mist that pools in valleys, lies on lakes and leaves the mountains' tops out,
from the camera to the horizon (`mist.lane`, `shaders/mist`, `shaders/mist_medium`). It is off by
default; a scene without it, or `Quality.allow_mist` off, has no passes, images or buffers for it.

```text
l.mist = true;
l.mist_amount = 3.0;    // 0 none; at 1 one sees about 500 m into it
l.mist_level = 30.0;    // meters it reaches over the low ground
render.set_lighting(r, l);
```

| Setting | Default | |
|---|---|---|
| `mist_amount`, `mist_level`, `mist_softness` | 2, 35 m, 0.6 | How thick, how high, how gradually its top thins out |
| `mist_color` | near white | The light it scatters |
| `mist_patches`, `mist_patch_size`, `mist_drift` | 0.5, 1,400 m, 1 | It gathers and thins from place to place, and that moves with the scene's `wind` |
| `mist_pooling` | 1 | 1: it lies in each hollow, high or low. 0: one level sea over `mist_base` |
| `mist_grade` | 0.08 | The steepest ground it rests on, meters up a meter |
| `mist_base` | 0 | World Y of the level sea, and of the layer in a scene without a terrain |
| `mist_clear` | 0 (off) | Meters from the camera in which it thins to a tenth, so that who stands there is clear |
| `mist_edge` | false | A bank that hides where the terrain ends (below) |
| `mist_edge_width`, `mist_edge_height`, `mist_edge_amount` | 600 m, 240 m, 5 | Over how many meters in from the border it rises, how high over the land there, how thick |
| `mist_edge_box` | 0 (the terrain's) | World x, z of the least and the greatest corner it follows, where the land ends before the terrain does or the sea goes on past it. Another box while a game is at another land |
| `mist_edge_open` | 0 | `MIST_OPEN_WEST`, `_EAST`, `_NORTH` (-z), `_SOUTH`: sides that have none |

All but `mist_grade` can change in every frame, from a game or a cutscene: the shaders read them,
nothing is made again and the history stays. Mist that comes from none to all in two seconds is
1.6 of 255 behind the picture it ends in. A color or amount for one place is a fog volume's.

- **Where it lies.** A 256 x 256 map over the terrain holds the height of the floor the mist lies
  on: the highest surface under the ground (and on still water) that climbs no more than
  `mist_grade`. So valleys fill and steep slopes stand out. The same map holds how high the land's
  shadow reaches, toward the sun. It is made again on the GPU when the land, the sun or the paint
  changes: 0.42 ms, only in those frames. Past the terrain's edge a level sea goes on.
- **The border.** With `mist_edge` a bank rises toward the terrain's border and goes on past it to
  the horizon, over land and over a sea that ends there. It stands on the highest land or water
  thereabouts (a second map, 256 x 256), heaps up in billows that drift with the wind, catches the
  sun on them, and comes in by tongues and bays; round at the corners. At the border itself it is
  whole. It is the same column as the rest of the mist, higher and thicker, so the froxels, water's
  mirror, glass and particles have it too. It needs `mist` on (the amount may be 0) and a terrain.
- **Hidden places.** `render.set_mist_hidden` takes 128 x 128 bytes over the terrain: 255 lies under
  a bank like the border's, 0 is open. A game uses `scene.hide_land` and `show_land`.
- **Paint.** `render.set_mist_paint` takes a byte a texel over the terrain: 128 leaves the mist as
  it lies, 0 takes it away, 255 lets it climb the slope there. The editor has no brush for it yet.
- **The march** (`mist_march`) is half size. A ray is cut to where mist can be, then takes 3 to
  `mist_steps` stretches, longer with distance. The density has a known integral over height, so a
  stretch takes no small steps. Its light is the sun's, through the clouds' shadow map and the land's
  shadow, and the sky's. Up to 12 frames are gathered. Against 64 stretches it is 0.2 to 1.5 of 255
  off, the mean over seven views.
- **Over the picture** (`mist_apply`) one filtered read a pixel, and four weighted by depth where a
  block has an edge, so ridges stay sharp.
- **Near the camera** the froxels have the same mist, with its shadows and local lights. The two
  cross over from 0.55 to 1 of `fog_distance`. This turns the froxel fog on in a scene that has no
  other. `Quality.mist_near` off (Low) marches the near part too.
- **Boxes and spheres.** A fog volume with `far` on (the editor's Seen from afar) is marched to any
  distance, for a bank on a mountainside. `Lighting.mist` must be on; the amount may be 0. At
  most 8, of Standard Volume with a positive density; from afar they are without their noise.
- **Order.** Sky, clouds, mist, froxel fog. Water mirrors it (the layer, not the boxes); glass and
  particles have the mist before them, by a shorter sum.

GPU time at 2560 x 1440 on an RX 7900 XTX (`samples/outdoor --mist-bench`, the fastest tenth of 120
frames, twice; other programs shared the GPU). The budget for march and composition together was
0.25 ms at High and 0.10 at Low:

| ms | High: march + over = both | Low |
|---|---|---|
| A valley from a ridge | 0.101 + 0.029 = 0.130 | 0.064 |
| The same at a low sun | 0.102 + 0.029 = 0.131 | 0.066 |
| Inside a bank | 0.141 + 0.064 = 0.205 | **0.105**, over the budget |
| Above the clouds | 0.130 + 0.023 = 0.153 | 0.065 |
| A lake at a low sun | 0.131 + 0.030 = 0.161 | 0.077 |
| In its top, along it | 0.151 + 0.040 = 0.191 | 0.086 |
| Only sky | 0.047 + 0.021 = 0.068 | 0.045 |

With `mist_edge` (views 7 to 10, nothing else on the GPU):

| ms at High | march + over = both |
|---|---|
| The border from above the clouds | 0.211 + 0.025 = 0.236 |
| The border's bank from the land | 0.234 + 0.040 = **0.274**, over the budget |
| The same from the air at a low sun | 0.208 + 0.031 = 0.239 |
| Inside it | 0.187 + 0.053 = 0.240 |

Views without a bank take 0.13 to 0.21 (above), so it is up to about 0.15 ms more where it fills the
view. A scene without
one runs a kernel that has none of its code. Its top is searched in 4 steps: against 9 the picture is 0.2
to 0.9 of 255 off.

**The froxels are not in these.** They take another 0.20 ms at High and 0.10 at Medium in a scene
that has no other fog, and nothing at Low; with them, High is 0.26 to 0.41 ms. No other pass gets
slower. Memory at 1440p: 32 MB, 10 at Low.

Not handled: reflections on anything but water, the sky's light on surfaces and the path tracer do
not know of the mist. The far part has no local lights. A lamp glows in mist only within
`fog_distance`. A camera that moves
sideways at 30 m/s can show a faint band (6 of 255) along a ridge before bright mist.

### Environment and post-processing

- **Image-based lighting.** Set `Desc.environment` to a square octahedral image of linear RGB floats, in row order with +Z at the center and the same axes as `data.fold_normal`. The source only needs to live through `create`. An empty image selects the built-in daylight sky. At startup the CPU bakes a 256-square probe with GGX specular levels 0 through 4 and cosine-weighted diffuse at level 5. The shader uses a split-sum BRDF fit and samples level 0 for the sky. The probe stays fixed when the direct sun moves.
- **GTAO.** Three slices, two quadratic steps per side, distance falloff toward the normal horizon and fast inverse cosine, following [XeGTAO](https://github.com/GameTechDev/XeGTAO). The inverse view-projection maps a pixel step along each slice to world space at the center depth. Dividing `Lighting.ao_radius` (default 1.5 world units) by that step gives the search radius in pixels, capped at a quarter of the target's height. Each tap reads a depth level chosen by its distance in pixels (level floor(log2(distance) - 3.3), as in XeGTAO): near taps read full-resolution linear view depth, far taps a prefiltered level, so they stay in the texture cache and close-ups cost about what distant views do. The `ao_depth` compute pass, right after `depth_range` so GTAO's wait on it never drains the shadow draws, builds all five levels in one dispatch of 32 x 32 pixel tiles: each texel is the mean of the four below it, weighted toward the farthest so near edges do not leave halos. std.gpu writes whole images, so the levels share one R32F image (level 0 at the corner, levels 1-4 in a column to its right, sizes padded to whole tiles). On an RX 7900 XTX at 4K the AO passes together (levels, GTAO, temporal) went from 1.07 ms far / 1.91 ms close (`--close`) to 1.17 / 1.22 ms; at 1080p from 0.25 / 0.33 to 0.28 / 0.30 ms. A tap's position is the center ray plus the per-pixel ray steps times its depth, with no matrix per tap. Samples outside the viewport are skipped. The falloff uses 3D distance, with the part along the view direction counted (1 + `Lighting.ao_thin_occluders`) times (XeGTAO's thin-occluder compensation, default 0.3): a pole or leaf in front of a surface fades out of the falloff sooner instead of darkening it like a wall. The visibility is raised to `Lighting.ao_power` (default 2.2, XeGTAO's final value power) before `ao_strength`. Compose applies it to the environment light only: the diffuse part with Jimenez et al.'s multi-bounce fit on the diffuse albedo (`ao_multibounce`), the specular part through Lagarde's specular occlusion from visibility, N·V and roughness (`specular_occlusion`). Not done: XeGTAO's edge-aware spatial denoiser (temporal accumulation stands in), bent normals.
- **Temporal GTAO.** The renderer embeds a scalar 32 x 32 x 32 [spatiotemporal blue noise](https://developer.nvidia.com/blog/rendering-in-real-time-with-spatiotemporal-blue-noise-textures-part-1/) tile for rotation and step jitter. Regenerate it with `python tools/stbn.py`. Each frame a 3x3 depth-aware resolve reprojects the current world point into the last submitted camera, rejects mismatched depths per bilinear tap, clamps history to the local visibility range and retains up to 87.5% history. The two RG16F images alternate with the frame slots and store visibility and current view depth. Camera and rigid object motion come from the G-buffer. Depth rejection estimates the previous distance from camera motion, so fast movement along the view axis can discard history. Resize, scene clear, AO radius/strength changes and temporal toggles invalidate history. Call `render.camera_cut` on camera cuts (it also restarts the shadow split range). Set `Lighting.temporal_ao = false` for spatial filtering with fixed noise. Use the AO view mode (`eng.render.debug`) to view visibility and `ao_strength` (default 1) to scale the effect. `Lighting.ao = false` (or a zero strength or radius) takes the depth levels, GTAO and temporal passes out of the graph, and compose then skips the AO lookup and the multi-bounce and specular occlusion math behind uniform branches. Sponza at night, 1080p on an RX 7900 XTX: GPU frame 4.74 ms with AO, 4.56 ms without.
- **Anti-aliasing modes.** `Quality.aa` picks `.none` (display only), `.fxaa` or `.smaa`. With `.smaa`, `Quality.taa` (default on) adds the temporal part below (T2x); off, it is SMAA 1x: the same three passes, no jitter and no history, shown by the display pass. `smaa_quality` sets the edge threshold, orthogonal and diagonal search steps and corner rounding through `LightingHeader.aa` (Low 0.15/4/none, Medium 0.1/8/none, High 0.05/16/8 with 25% rounding, the earlier fixed values, Ultra 0.05/32/16). FXAA (`shaders/aa/fxaa.lane`) is one pass on the tone-mapped image: it skips pixels below a contrast threshold, blends toward the 3x3 average where a feature is under a pixel wide (`fxaa_subpixel`, default 0.75), and otherwise walks the edge through the pixel both ways to its ends (4, 8 or 12 steps for `fxaa_quality` Low, Medium and High) and resamples across it by the distance to the nearer end. Sponza at night on an RX 7900 XTX, tone map plus anti-aliasing plus the output pass (`--bench`, median): none 0.03 / 0.11 ms (1080p / 4K), FXAA High 0.07 / 0.26, SMAA 1x High 0.18 / 0.68, SMAA T2x High 0.30 / 1.19.
- **Several samples a pixel** (`msaa.lane`, `Desc.samples` 2 or 4, fixed at `create`). For a headset, where nothing may be gathered over frames. The G-buffer is drawn with that many samples; `msaa_split` takes each pixel's nearest one into the usual G-buffer, so every later pass is as before and a pixel is lit once. When what is solid is lit and in its air, `msaa_blend` mixes the pixels that several surfaces cover: a sample behind the nearest takes its color from the neighbor that shows its surface best (depth and normal), and bright ones weigh less, as after tone mapping. It is not forward shading, so there is no second shader for each material. Occlusion culling reads the farthest samples. Limits: leaves cut out of a picture, shadows' edges and glints inside a surface are not helped (SMAA 1x after it does the first two some good); a surface that no neighbor shows takes the nearest thing's color; water, hair, glass and particles are drawn with one sample over it. Normals are `@centroid`, or they would be read past their triangle's edge and glint. Sponza, 1400x1000, RX 7900 XTX: 3.0 ms with one sample, 3.3 with 2, 3.35 with 4.
- **Two eyes** (`pair.lane`). `render.eye(r, e)` in place of `camera_cut` says the frame is eye 0 or 1 of one moment. Eye 1 leaves out the passes that make shadow maps, the sun's and the lamps', and reads eye 0's, whose cascades reach 9 cm farther for it. It draws its own when it is farther off or turned (canted screens). The clouds are gathered over frames for each eye apart (`CloudHistory`); all else that gathers starts over with every picture. Sponza, 1400x1000, RX 7900 XTX: 3.56 ms for the first eye, 3.14 for the second.
- **A headset's quality** (`headset.lane`). `headset_preset(level)` gives each level its own values for a headset: a `Quality`, a `fovea` and a first guess at the pictures' scale. They are guesses until someone has tuned them in one. `set_fovea(r, share)` lights only the middle of the picture pixel by pixel; around it 2x2 pixels share one light (`gpu.set_coarse`, on GPUs with fragment shading rates), and `msaa_blend` takes that into account, so that outlines stay as sharp as in the middle and only textures, shadows and highlights are coarser. It needs `Desc.samples` above 1. The G-buffer is drawn in full everywhere. `set_size(r, w, h)` changes the size of a renderer without a window. Sponza, 2000x2176, High, RX 7900 XTX: an eye's light took 3.3 ms in full and 1.4 with a fovea of 0.4.
- **SMAA T2x.** Post-tonemap anti-aliasing in perceptual sRGB space: alternates two opposite quarter-pixel jitter offsets (`(-0.25, +0.25)` and `(+0.25, -0.25)`), runs subsample-aware SMAA 1x (color edge detection, orthogonal + diagonal pattern search using CPU-baked 160×560 `AreaTex` and 66×33 `SearchTex`, and neighborhood blending) into an alternating pair of `RGBA8_UNORM` SDR targets, then resolves the current and previous SMAA 1x frames non-recursively (at most 50% history, 3×3 closest-depth velocity dilation, 5-tap Catmull-Rom history in motion, perceptual YCoCg variance clamping, and motion disocclusion rejection) into the sRGB swapchain or lit target before the UI overlay. Static objects reproject from fragment world position in the G-buffer to avoid large-triangle interpolation drift. A cut, resize, debug view or disabled frame invalidates history and passes through cleanly. Set `Quality.taa = false` (SMAA 1x) or use `--no-taa` in the lights sample for unjittered output. GTAO keeps its own history. GGX roughness filtering uses shaded normal derivatives independently of AA.
- **Bloom.** Five threshold-free 13-tap reductions with Karis weighting on the first level, then four normalized 3x3 tent reconstructions. The display pass mixes half-resolution bloom into the original at `Lighting.bloom` (0.055). See [Physically Based Bloom](https://learnopengl.com/Guest-Articles/2022/Phys.-Based-Bloom).
- **Exposure** (`exposure.lane`). Point and spot lights are in candela, the sun in lux, emission and the environment in nits. `Lighting.ev100` says how bright that looks: luminance is multiplied by `2^exposure_compensation / (1.2 * 2^ev100)`. The default EV (`UNIT_EV`, -0.26) multiplies by 1, so small numbers read as themselves; sunlight (100,000 lux) wants 15.
  - *Pre-exposure.* The multiplication happens while lighting, so the HDR image, bloom and HDR post materials see values around 1 in any units. `LightingHeader.exposure` holds this frame's factor (emission), the same for light rows, and the ratio to last frame's; `FrameHeader.exposure` the one the G-buffer stores emission with. A pass that adds light must multiply it, and one that reads last frame's lit color must multiply by the ratio. Unlit surfaces take only the compensation: white is white at any EV.
  - *Auto* (`exposure_mode = .auto`). The `meter` pass reads 64 pixels in each of 32 x 18 tiles of the view and writes each tile's mean log luminance to host memory. The CPU folds the 576 numbers a frame slot later, leaves out the darkest and brightest tenth, and moves the EV toward what makes the rest middle grey, within `auto_min_ev`..`auto_max_ev`, at `auto_speed_up` and `auto_speed_down`. After a camera cut it jumps. On an RX 7900 XTX: 2.5 to 2.8 us at 1440p and at 4K, and 1.4 us of CPU. In manual mode the pass is not in the frame. `render.current_ev(r)` is where it has got to.
  - *Camera* (`exposure_mode = .camera`). The EV100 is what the lens settings below expose for: `log2(f_stop^2 / shutter * 100 / iso)`. `render.expose_for(lens, ev)` finds the ISO (and, past what cameras have, the shutter) that keeps an exposure; the editor uses it when you switch, so the view does not jump. Compensation counts in every mode.
- **The camera's lens** (`lens.lane`; `Lighting.f_stop`, `shutter` in seconds, `iso`, `sensor_height` in millimeters, `focus_distance` in meters).
  - *What meets the exposure.* Aperture and shutter do two jobs, so the scene picks which. With exposure on manual or auto they are only the look: the f-stop sets the blur of what is out of focus, the shutter that of what moves, and the ISO is taken to be whatever gives the exposure. Opening the aperture for a softer background does not make the picture brighter. With exposure on camera they also expose, as in a real one. The defaults are manual, so scenes from before look the same.
  - *Focal length* is not stored. The view's field of view is the truth, and `render.focal_length(fov, sensor_height)` and `render.fov_of(focal, sensor_height)` turn one into the other. A smaller sensor sees the same picture with less blur.
  - *Focus.* `Lighting.focus_distance`, unless `render.focus_on(r, point, true)` follows a point (what `scene.Environment.focus` does for an entity), unless the game's view asks for its own (`game.View.focus` and `f_stop`, through `render.view_lens`). With `Lighting.autofocus` (and depth of field on) it is instead what is in the middle of the view: `dof_focus` reads 64 depths there, the CPU a frame slot later takes the nearest thing that fills a quarter of them, and the focus moves to it at `autofocus_speed`, at once after a camera cut. A followed point and the game's view come first. Distances are along the view, from the eye to the plane that is sharp. `render.focus_of(r)` is the last frame's. `render.picked_depth(r)` is the depth under a picked pixel.
- **No banding.** The lit image is RGBA16F. Packed RGB (`Desc.packed_hdr`) has 6 bits of fraction, 5 in blue: steps up to three times those of the screen, which a dither at the end cannot hide. Tone mapping then adds half an 8-bit step of blue noise either way (`dither`, the GTAO noise tile, the same every frame), where the image becomes RGBA8; the anti-aliasing after it keeps it. In the sky showcase the difference from a smooth gradient, over 4 x 4 pixels, went from 0.15 to 0.07 of a step. Bloom stays packed. It costs about 0.06 ms at 4K on an RX 7900 XTX.
- **Display.** The HDR image is exposed already (Exposure, below). Set `tone_map` to `.aces` (default, Stephen Hill's fit of the ACES RRT and sRGB ODT), `.gt7` (Gran Turismo 7's operator for SDR, from Polyphony Digital's MIT sample: hues hold as they brighten, then fade to white) or `.reinhard`. GT7 is a 64³ table the GPU bakes in the first frame that uses it (`tone_table.lane`, `shaders/post/gt7.lane`), scaled so that middle gray matches ACES. The sRGB target handles encoding. The UI draws after tone mapping.

The lights sample accepts `--packed` (the earlier packed RGB image) and `--float-probe` independently. Use `--4k` for headless 3840x2160 output. Use `--shot FILE` with `--ao`, `--no-ao`, `--no-ibl`, `--no-bloom` or `--reinhard` for comparisons. Add `--no-temporal` for spatial AO or `--fly-shot --frames 32` for a moving camera ending at the same pose. Before temporal AO, with the original RGBA16F targets on an RX 7900 XTX at 1080p with 10,000 lights and shadows, `--bench` measured 1.97 ms median GPU time including 0.193 ms for GTAO, 0.041 ms for bloom and 0.011 ms for tone mapping. The AO resolve now has its own pass.

**Cascaded shadows.** Four cascades of 2048² texels in one `d16_unorm` atlas (4096², 32 MiB of texels, `Desc.shadow_size`), reverse-Z (1 nearest the sun):

- **Splits:** the practical distribution, lambda 0.9 (`split_lambda`), over the view depths the pixels cover (`Lighting.sdsm`, on by default; off: all of [near, `shadow_distance`]). Sample distribution shadow maps, the split range only: after the G-buffer, `shaders/shadows/depth_range.lane` writes each 64² tile's nearest and farthest covered depth (the sky skipped) to the frame slot's stats, and the CPU folds them when the slot comes round again (a frame slot late: the shadow passes run before the G-buffer). `cascades.track` holds the range still: each end quantized outward (the far end in quarter octaves, the near end in half octaves and at most far / 2), grown at once, shrunk only after 20 frames well inside, then eased in over about 20 frames. Nothing covered, the first frames, and the frames after `render.camera_cut` (also on resize and `clear_scene`) use the full range. Cascade 0 still reaches back to the near plane, so nothing nearer than the range loses its shadow; past the far end there is no shadow (as past the shadow distance). The cascades themselves are fitted as before; a cascade is never fitted to its own pixels, which would make it shimmer.
- **Stable:** each cascade is a bounding sphere of its slice of the view frustum, whose radius depends only on the slice's depths and the projection (rounded up to 1/16 unit), so its texels keep their size as the camera turns; its center, across the sun, moves in whole texels, so the edges of shadows stay still as the camera moves (`eng.render.cascades`, tested).
- **Culled on the GPU:** each cascade's `FrameHeader` holds its orthographic matrix as the view, so `shaders/culling`'s three kernels run unchanged per cascade: the cascade's frustum culls, and its texel size picks the LOD (an orthographic matrix's depth row is constant, which makes the cull kernel's "pixels per unit" the cascade's texels per unit). Culling and depth use two boxes, the same across the sun. Culling (the header's view) reaches `Lighting.shadow_back` (200 units) toward the sun past the sphere, so casters outside it are kept. The shadow pass draws with the cascade's own matrix (the header's `prev_vp`), whose depth spans only the sphere and a guard band of 24 texels at each end (the receivers' normal offset, bias and receiver-plane extrapolation), so `d16_unorm` spends its 65,536 steps where receivers are: a step is about 1/32 of a texel for Hard and PCF, where over the 200-unit box it was 0.003 units or more, more than cascade 0's half-texel bias. Casters nearer the sun draw past the near end and depth clamp flattens them onto it (pancaking): they still shadow everything behind them, which is all Hard and PCF ask. PCSS also needs blocker distances, so in that mode depth reaches 12 units (`shadows.MAX_BLOCKER_DIST`) plus 72 texels (the blocker search's extrapolation) further toward the sun: the penumbra is capped at `shadow_softness × 12`, and each blocker tap's distance is clamped to 12, so a flattened caster reads exactly as a farther one (`cascades.reach`, tested). The receiver bias is half a texel and never less than one D16 step; a texel's depth comes from the depth row (`params.x × length(row2.xyz)`), not from the bias.
- **Drawn depth only:** `shadows.shadow_vs` reads the 8-byte positions stream and nothing else of a vertex; one indirect multi-draw per cascade into its quarter of the atlas (the render area and viewport).
- **Sun shadow mode** is selected with `render.Quality.sun_shadow_mode` or the editor's Quality menu. The default is PCSS. Try `samples/lights` with `--hard`, `--pcf` or `--pcss`. All modes share the same projection, slope-scaled normal offset, receiver-plane bias and distance fade.
- **Hard** and **PCF** read the atlas through a compare sampler (`Renderer.shadow_cmp`: bilinear, clamped, `greater_equal` for reverse-Z), so each tap is the hardware's 2x2 bilinear PCF (`sample_cmp_lod`). A tap's reference is the receiver plane's depth at the tap, raised to the plane's depth at the highest of its four texels, so a flat receiver never shadows itself; taps are kept a texel inside the cascade's quadrant. **Hard** is one tap and ignores `shadow_softness`. **PCF** is 8 taps on a Vogel disk rotated by frame-locked STBN slice 0 (it was 16 single-texel loads with jitter). Its radius is in world units, `shadow_softness × 4` (0.06 at the default), so the penumbra keeps its width across cascades and as SDSM tightens them up close; it clamps to 1.15–6 texels of the cascade sampled, less half a texel for the taps' own width. Both modes blend adjacent cascades over the last 10% of each split and fit only that overlap. Specialized `compose` pipelines sample the atlas directly using the reconstructed world position and normal. Visibility stays in floating point. The GPU profiler includes sampling in lighting and omits both `sun_shadow` and `shadow_blur`.
- **PCSS (default)** runs `sun_shadow` followed by one `shadow_blur` dispatch. `sun_shadow` runs a fixed 9-load blocker search (1 center tap in cascade `k0` + 8 Vogel-disk taps in the single coarse cascade covering the search radius, 33% wider than max penumbra) and a fixed 12-load single-cascade stochastic-bilinear Vogel-disk PCF (with slope-scaled normal offset, analytic receiver-plane depth bias, nested cascade promotion, and static STBN slice-0 blue noise), outputting `RG8_UNORM` `(visibility, penumbra_px)`. `shadow_blur` filters 16×16 output tiles at native resolution. A four-pixel halo covers the widest five-tap stride on each axis. Tiles with uniform visibility including the halo skip depth and normal reads. Other tiles share linear depth and decoded normals for the tangent-plane and normal-aware Gaussian weights. The horizontal RG8 result stays in workgroup memory for the vertical filter, which writes R8 visibility. `compose` reads the filtered shadow mask with a single `load`. SDSM floors cascade 3's far split to preserve the full PCSS penumbra budget on close pans, and shadows fade smoothly over the last 10% of `Lighting.shadow_distance`.

**Local shadows.** Point and spot lights whose `LightInfo.shadows` is set (`data.with_shadows`; a scene light's "casts shadows") cast shadows through one `d16_unorm` atlas, `Desc.local_shadow_size` on a side (8192 by default: 128 MiB; 0 turns them off). Atlas capacity and redraw work have separate limits.

- **Tile sizes from importance.** Each frame `local_select` (one workgroup, after `light_cull`) lists each visible shadowed light with the square tile it wants: its side about the light's sphere's diameter on screen in pixels, times the share a face sees (half for a cube face, the cone's tangent for a spot), times `Quality.local_shadow_scale` and a global scale (below), rounded up to a power of two from 64 to `Quality.local_shadow_max` (1024 by default). Far lights and narrow spots get small tiles. A spot light is one tile; a point light six, a cube's faces, consecutive in Morton order over the atlas's 64² cells, so every tile is aligned to its own size. Lights past `MAX_LOCAL_LIGHTS` (1,024) or `MAX_LOCAL_VIEWS` (4,096 faces), the smallest, get none.
- **A light keeps its tile.** The `schedule` dispatch gives each light its own cells for as long as it stays in view: nothing another light does moves it, so a light entering or leaving view costs only its own tile. (The tiles used to be repacked every frame and matched back to the previous frame's slots; on Sponza's stress scene, with the atlas nearly full, one light entering view shifted the layout under many others, which then went unshadowed until the face budget redrew them: shadows and their reflections on the glossy floor popped.) A light whose wanted size differs gets a new tile, and until that tile is drawn it keeps sampling its old one with the projection and cube center it was drawn from: a stale shadow, never none. Its old cells stay its own until then. New tiles go where the cells are free (a 2,048-word bitmap in workgroup memory; large tiles from the atlas's start, small from its end); a light that shrinks may reuse its own cells, so a shrink always fits; a growth that does not fit keeps the smaller tile and tries again later.
- **Hysteresis.** A tile changes size when the wanted level differs by two or more, or by one for `LEVEL_HOLD` (16) frames running, so a light whose size on screen sits at a power of two does not flip between sizes.
- **The atlas never runs out.** When the tiles the lights want would cover more than 85% of the atlas, a global scale on their sizes (`LocalShadows.scale`) shrinks 3% a frame, and below 65% it grows back 1% a frame up to 1: the smallest lights drop a level first, through the same hysteresis and budget, instead of the least important lights losing their shadow. A new light that finds no room even at 64² stays unshadowed (it never had a shadow), and later new lights with as many faces do not search that frame. On the stress scene (84 shadowed lights, ~80 in view, nearly all wanting 512² at scale 1) the scale settles between about 0.27 and 0.6.
- **Fade in.** A new shadow's strength rises over 8 frames (the top byte of `light_view`, which compose multiplies in), so a light that gets its first tile in motion does not pop in either.
- **Cache.** Moving or resizing a light, changing its cone, or touching its sphere with an old or new caster bound invalidates the map. Color and intensity changes leave depth alone. Material updates conservatively dirty all maps. A deferred light samples its previous depth with the matching projection and cube center.
- **Updates.** `Quality.local_shadow_budget` defaults to 16 faces per frame (0 for all dirty maps, positive values at least 6). The oldest dirty lights get the first quarter. The rest are ranked: shrinking lights (they make room) and lights without a tile first, then by tile level, waiting time, light movement and proximity. A cube takes six faces together, even across the reserve boundary. The queue is taken one light at a time, allocating as it goes, and stops before exceeding the budget; only a light that is drawn spends it. View & Stats shows refreshes, dirty faces, resident hits, evictions, oldest wait, lights waiting on a stale tile and the global scale. `LightStats.local_dropped` counts lights in view that lost the shadow they had (0 on the stress path: it was 156 in 938 frames), `local_resized` tile size changes. `samples/sponza --shot F --move --time 8 --trace` prints them each frame.
- **One cull dispatch.** `local_cull` runs one lane per object row over every scheduled light (a sphere test) and its faces (the face frustum's four sides and near plane), and appends a draw per (object, tile) with an atomic count, at the LOD the tile's texels call for (`shadow_lod_px`). Up to 2^20 draws a frame.
- **One render pass.** `local_shadow` loads the atlas, writes far depth only over scheduled tiles, then draws casters with one `draw_indexed_indirect_count` over the whole atlas. The vertex stage reads its tile from `draw_view[draw_id]`, maps the face's clip space into the tile, and writes the tile's four sides as `@clip_distance` (Lane's `ClipDistance` output), so no triangle leaves its tile. (A viewport index would need a viewport per tile, and GPUs offer about 16.)
- **The faces.** Perspective, reverse-Z with no far plane: depth = near / distance along the face's axis, near at 1% of the light's radius (D16 then steps about radius / 650 at the light's edge). A cube face spans 90° plus a border of 3 texels, and a spot's face its cone plus the border, so PCF taps near an edge stay in the tile. No paraboloids: their curved projection bends long triangles (the ground) wrongly.
- **Sampling.** `compose` looks up a light's first tile (`LocalShadows.light_view[row]`), picks the cube face from the direction to the pixel, and takes four bilinear compare taps (the same compare sampler as the sun) at ±0.5 texels, which weight the 3×3 texels around the point as a tent (it was 16 nearest loads on a Vogel disk of 1.5 texels turned by STBN); the footprint stays a texel and a half from the point, inside the border. The receiver moves along its normal by 0.6–2 texels (more where it turns from the light) plus a pixel's width at its depth: the view may draw a coarser LOD than the tile did, whose flat faces sit inside the finer caster. The depth bias is half a texel's depth, at least 1.5 D16 steps.
- **Settings.** `Lighting.local_shadows` (the passes leave the graph when off) is the scene's; `Quality.local_shadow_budget`, `local_shadow_max` and `local_shadow_scale` are in the editor's Quality menu. `samples/lights --local-shadows N` makes the first N lights cast shadows (every third a spot), and with `--bench` times the passes.
- **Compose** tests a light's shadow flag per lane, and takes the lookup only when some lane of the gang needs it (`any`), so lights without shadows cost what they did.

`samples/lights --bench --lights 4000 --local-shadows N` (1920×1080, RX 7900 XTX, medians of 150 frames; 8192² atlas, tiles up to 1024):

| shadowed lights in view (placed) | tiles | draws | tiles (select) | local cull | local atlas | lighting | GPU frame |
|---|---|---|---|---|---|---|---|
| 0 (local shadows off) | 0 | 0 | | | | 0.47 ms | 2.07 ms |
| 12 | 50 | 352 | 0.03 ms | 0.04 ms | 0.03 ms | 0.46 ms | 2.16 ms |
| 106 | 462 | 2,934 | 0.03 ms | 0.25 ms | 0.20 ms | 0.46 ms | 2.48 ms |
| 931 (of 1,205; the atlas is full) | 3,802 | 24,212 | 0.04 ms | 2.02 ms | 1.62 ms | 0.53 ms | 5.81 ms |

The "tiles (select)" column predates the schedule kernel; select and schedule together now take 0.036 ms (12 lights), 0.054 ms (106) and 0.7 ms (971, where the sample's moving lights dirty ~4,000 faces against a budget of 16 every frame and both ranking passes are quadratic; 0.96 ms before lights kept their tiles).

The atlas pass is geometry: every caster once per tile it touches. The cull grows with lights × objects near them; at hundreds of lights it is the pass to profile next.

Shadows off (`Lighting.shadows = false`) drops cascade culling, depth range, shadow draws, mask generation and filtering. Lighting uses full visibility.

| Cascades (debug view) | Light count per cluster (debug view) |
|---|---|
| ![cascades](lights-cascades.png) | ![clusters](lights-clusters.png) |

### Depth of field

`dof.lane` and `shaders/dof`. `Lighting.depth_of_field` turns it on for a scene (default off), and
the lens above decides the rest: `f_stop`, `sensor_height`, `focus_distance` and the view's field of
view. `max_blur` (0.04 of the image's height, at most 0.06) is the largest radius, and
`aperture_blades` (0 round, 3 to 12) the shape of a highlight. `Quality.dof_taps` is what it may cost.
With the scene or the quality off there is no pass, no image (they go 300 frames after the last use)
and no shader work; its pipelines are made the first time a scene asks.

**The circle of confusion** is the thin lens's: a radius of `f^2 / (2 N (s - f))` on the sensor at an
endless distance, for focal length `f`, f-stop `N` and focus `s`, and `1 - s / d` times that at
distance `d`. With reverse Z (`depth = near / d`) it is linear in the depth buffer's value.

**A sharp range.** A lens close to a face at f/2 has a few centimeters in focus: the eyes and not the
ears. `render.sharp_between(r, near, far)` (what `game.View.sharp_near` and `sharp_far` ask for; off by
default) keeps everything between two distances sharp, whatever the aperture. Behind it the circle is
that of a focus at `far`, before it that of a focus at `near`, each with the strength the focus and the
f-stop give, so the blur grows from nothing at both ends and never passes what the lens alone would
make. The focus is always in the range. `scene.bone_reach` says how far a character reaches along a view.

**The passes** follow Jorge Jimenez, [Next Generation Post Processing in Call of Duty: Advanced
Warfare](https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/)
(2014): half size, a kernel per tile, and what is in front of the focus apart from what is behind it.
The noise and the history are not from there.

**Small circles** are blurred at full size (`dof_fine`), up to a radius of 2 pixels, and the half-size
layers take over between 2 and 3. Half size cannot hold the edge of what is only a little out of
focus: its steps are as wide as the blur, and show as stairs along a face. The pass goes over the
picture with the layers in it, 5 x 5 texels a pixel without noise: what is nearer than the pixel is
spread over it by its own circle, the rest is what the pixel's circle sees. Texels that full size
blurs count for next to nothing where the half-size ones are averaged and scaled up, or their steps
would show on the blurred background beside them.

1. `dof_setup`: the lit image at half size with its circles, two coarser levels in the same image, and
   each 8 x 8 tile's extremes. Four texels become one with the weight on the nearest, and in front of
   the focus the texel remembers how many of the four it stands for, so a wire does not grow.
2. `dof_reach`: per tile, the largest circle in front that reaches it.
3. `dof_gather`: taps in rings of equal area, turned and moved by spatiotemporal blue noise, reading the
   level whose texels are about as far apart as they are. The *front* layer is light and coverage:
   each tap spreads its own circle, so an edge in front bleeds over what is sharp. The *behind*
   layer takes only what is not in front, so nothing sharp or near bleeds into it; under the front
   layer it is filled from what is seen around. Fewer rings where circles are small, a plain average
   where everything around has the same circle, and nothing behind where the front hides it.
4. `dof_settle`: both layers into their history (up to 16 frames behind, a tenth new in front),
   moved by the velocity and held within 1.5 standard deviations of the pixel's neighbours.
5. `dof_blend`: over the full-size image, which stays untouched where it is sharp. The pixel's own
   depth picks between sharp and blurred.

**Where in the frame**: after glass, particles and fog, before HDR post materials, the meter, bloom and
tone mapping. Before bloom, because bloom happens in the lens and a blurred lamp should glow as a disc. Before tone
mapping, because a disc's brightness is a sum of light. After glass and fog, because they would otherwise
stay sharp over a blurred scene. SMAA T2x comes after, and sees an image that is already steady.

**Against the truth.** `samples/lens --compare` averages 512 views from points across the lens.
Mean error of 255 at 1080p, standing still, and in brackets with the camera moving:

| View | Low (12 taps) | Medium (20) | High (36) |
|---|---|---|---|
| 0: a subject between near posts and far lights | 1.79 (2.37) | 1.58 (2.36) | 1.58 (2.34) |
| 1: a floor from near to far | 1.16 | 1.14 | 1.03 |
| 2: thin wires before, in and behind the focus | 2.49 (2.90) | 2.40 (2.85) | 2.18 (2.71) |
| 3: everything out of focus | 2.57 (3.65) | 2.49 (3.47) | 1.89 (2.98) |
| 4: lights alone | 1.32 | 1.17 | 1.05 |

Flicker in view 0 with nothing moving: 0.12 of 255 a frame at High,
0.18 at Low. With SMAA T2x, 0.15 and 0.19 against 0.20 without depth of field.

**Cost**, `samples/lens --bench`, RX 7900 XTX, median of 200 frames, ms:

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| 1440p, worst of three views | 0.27 | 0.33 | 0.43 | 0.60 |
| 1440p, view 3 (behind the focus, most of the screen) | 0.22 | 0.25 | 0.31 | 0.40 |
| 1440p, view 0 at f/11, little blur | 0.21 | 0.25 | 0.24 | 0.24 |
| 4K, view 0 | 0.64 | 0.76 | 0.97 | 1.35 |
| Budget, 1440p worst case | 0.20 | 0.35 | 0.60 | |

**Low misses its budget** by 0.07 ms. Of its 0.27, 0.18 does not depend on the taps: the half-size image
(0.085, mostly memory traffic), the tiles (0.017), the history (0.044) and the blend (0.033).
The images take 55 MB at 1440p and 124 MB at 4K.

**Known artifacts**

- Glass, particles and fog take the blur of the opaque surface behind them: a glass in focus blurs with the
  background, and sparks before a far wall do too.
- What a near object hides is not known, only guessed from around it. A lamp behind a blurred wire can be missing or smeared.
- Highlights have a rim about a pixel wide too soft, from half size.
- Things out of the picture do not blur into it, so the edge bands of near objects differ.
- After the focus jumps, small bright lamps are noisy for a few frames. A camera cut starts a new history.
- A layer is in front relative to the largest circle nearby. Two near things at different distances share a layer.

### Motion blur

`motion_blur.lane` and `shaders/motion`. `Lighting.motion_blur` turns it on for a scene (default off).
The lens's `shutter` says how long things blur for, in seconds, so they blur as much at 30 frames a second
as at 240. `shutter_angle` in degrees of the frame (180 is film's) takes its place where it is not 0, and
then blurs less at higher frame rates. `max_motion` (0.06 of the view's height, at most 0.1) is the longest
blur. `camera_motion_blur` false leaves the camera's own motion out, and `camera_motion` (0 to 1) says how
much of it counts. What the camera follows stays sharp either way. `Quality.motion_taps` is what it may
cost, and `motion_half` keeps all of it at half size. With the scene or the quality off there is no pass, no
image (they go 300 frames after the last use) and no shader work.

`frame_time` tells the renderer how much time the scene moved by for the next frame; the editor and
`eng.player` call it. Without it, frames shown go by the clock and frames rendered to memory as 1/60 s.

**The passes** follow Jorge Jimenez, [Next Generation Post Processing in Call of Duty: Advanced
Warfare](https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/)
(2014) and McGuire et al., *A Reconstruction Filter for Plausible Motion Blur* (2012). The shutter opens
around the frame: half of the blur is before it and half after.

1. `motion_setup`: from the velocity and the depth, how things move while the shutter is open and how far
   they are, in 32 bits at half size, and each 32 x 32 pixel tile's fastest. The velocity buffer has moved
   objects, skinned meshes and the camera. The sky is not in it and gets the camera's motion here.
2. `motion_reach`: per tile, the fastest motion that reaches it, along its line, and how much motions differ.
3. `motion_gather`, half size: half of the taps look along the fastest motion for what passes *in
   front* of the pixel (at least 0.3% nearer, and moving another way), each by its own motion. The
   other half go along the pixel's own motion, for its surface and what that uncovers, which is
   guessed from what is seen closest beside it. So what stands still behind or before something fast
   is sharp. Tiles where nothing moves cost next to nothing.
4. `motion_even`, full size, at High and Ultra: tiles whose motions are within a quarter of each other (a
   camera that turns) take a plain average, and keep their full sharpness across the motion.
5. `motion_blend`: over the full-size image, averaging the taps' noise over five pixels along the motion.

**Where in the frame**: after depth of field, before HDR post materials, the meter, bloom and tone mapping.
Lamps then draw bright streaks, and SMAA T2x sees the blurred image. A camera cut has no blur.

**Against the truth.** `samples/lens --motion --compare` averages the frame at 128 moments while a
1/60 s shutter is open. Mean error of 255 at 1080p:

| View | Low (8 taps, half) | Medium (12, half) | High (16) |
|---|---|---|---|
| 0: things that move, a still camera | 0.32 | 0.31 | 0.32 |
| 1: the camera turns, 92 degrees a second | 1.95 | 1.88 | 0.96 |
| 2: it flies ahead at 14 m/s | 3.71 | 3.56 | 3.52 |
| 3: it follows a ball at 6 m/s, past wires a meter away | 6.23 | 5.95 | 5.76 |
| 4: it and the things move | 2.79 | 2.51 | 2.37 |

Views 2 and 3 have things that blur further than the longest blur allows, which is part of their error.
At 30, 60, 120 and 240 frames a second views 0 and 4 come out the same (0.32 and 2.36 to 2.38). With
depth of field too, against 512 moments and points of the lens: 1.89 and 4.64.

Noise while everything keeps moving alike: a pixel changes by 0.77 of 255 a frame in view 1 at High, 1.36 at
Low. What stands still does not change at all.

**Cost**, `samples/lens --motion --bench`, RX 7900 XTX, median of 200 frames, ms:

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| 1440p, nothing moves | 0.05 | 0.05 | 0.07 | 0.07 |
| 1440p, a few things move (view 0) | 0.06 | 0.06 | 0.08 | 0.09 |
| 1440p, worst of the views | 0.15 | 0.17 | 0.26 | 0.37 |
| the same with the longest blur at its limit | 0.17 | 0.19 | 0.26 | 0.37 |
| 4K, view 0 | 0.14 | 0.14 | 0.18 | 0.20 |
| 4K, worst, the longest blur at its limit | 0.40 | 0.46 | 0.67 | 0.95 |
| Budget, 1440p worst case | 0.12 | | 0.30 | |

**Low misses its budget** by 0.03 ms, 0.05 at the limit. Of its 0.15, 0.08 does not depend on the taps:
the motion and its tiles (0.03) and the blend (0.05). The images take 41 MB at 1440p and 91 MB at 4K, or
11 and 25 with `motion_half`.

**Known artifacts**

- Shadows and reflections of moving things do not blur, nor does light that moves over a still surface.
- Glass, particles and fog take the motion of the opaque surface behind them.
- What a fast thing uncovers is guessed from beside it: a lamp next to a fast wire can show twice.
- Paths are straight lines: a bar that turns 24 degrees while the shutter is open is visibly too straight.
- Things out of the picture do not blur into it.
- What a game moves only on its fixed steps, and does not draw in between, blurs in some frames and not
  in others where frames come faster than steps (Arena's shots).
- Bright lamps among other motion are grainy at Low.

### Inline sun shadow benchmark

Run `samples/lights --bench` with `--hard`, `--pcf` or `--pcss`. These GPU times in milliseconds compare the standalone mask at `941d905` with inline Hard and PCF on a Radeon RX 7900 XTX at 1920×1080, with 40,000 objects plus the ground. Each cell shows before → after, taking the median of five runs per version, each with 40 warm-up and 150 measured frames. Shading sums the reported pass medians for sun visibility, filtering and compose within each run. The full frame is timed separately.

| Mode | Moving lights | Shading (ms) | GPU frame (ms) |
|---|---:|---:|---:|
| Hard | 0 | 0.090 → 0.077 | 1.692 → 1.691 |
| Hard | 1,000 | 0.439 → 0.415 | 2.093 → 2.006 |
| Hard | 10,000 | 0.750 → 0.678 | 2.732 → 2.535 |
| PCF | 0 | 0.146 → 0.134 | 1.850 → 1.729 |
| PCF | 1,000 | 0.499 → 0.457 | 2.147 → 2.068 |
| PCF | 10,000 | 0.811 → 0.717 | 2.825 → 2.565 |
| PCSS | 0 | 0.300 → 0.304 | 1.838 → 1.894 |
| PCSS | 1,000 | 0.652 → 0.650 | 2.456 → 2.517 |
| PCSS | 10,000 | 0.931 → 0.926 | 2.857 → 2.929 |

Hard and PCF reduced shading time at every light count. PCSS retained its separate passes and shading stayed within 0.005 ms. Its full frame measured 0.056–0.072 ms slower. Other pass timings varied between runs, so the full-frame differences cannot be attributed entirely to shading.

### Hardware compare sampling

Hard, PCF and the local shadows moved from `load` + compare in shader code to a compare sampler (Lane's `sample_cmp_lod`, at `6669cae`; Sponza at `8285fe3`). Compose ("lighting") GPU time in ms on a Radeon RX 7900 XTX, median of three runs of `samples/lights --bench` each (40 warm-up, 150 measured frames), shadows on; Sponza's is the median over its camera loop. The GPU frame times moved by up to ±0.3 ms between identical runs (the GPU was shared), so compose's own time is the measure.

| Mode | Resolution | Lights | Compose before → after |
|---|---|---:|---:|
| PCF | 1920×1080 | 0 / 1,000 / 10,000 | 0.169 → 0.113 / 0.494 → 0.454 / 0.757 → 0.727 |
| PCF | 3840×2160 | 0 / 1,000 / 10,000 | 0.681 → 0.461 / 1.625 → 1.411 / 2.710 → 2.523 |
| PCF, `--close` | 1920×1080 | 0 / 1,000 / 10,000 | 0.204 → 0.130 / 0.206 → 0.131 / 0.323 → 0.249 |
| Hard | 1920×1080 / 3840×2160 | 10,000 | 0.708 → 0.711 / 2.433 → 2.436 |
| Local, 931 shadowed in view | 1920×1080 | 8,000 (`--local-shadows 4000`) | 0.635 → 0.592 |
| Local | 3840×2160 | 8,000 (`--local-shadows 4000`) | 2.359 → 2.222 |
| `samples/sponza --bench` (43 shadowed lights, 208 tiles) | 1920×1080 / 3840×2160 | 43 | 1.42 → 0.70 / 5.76 → 2.87 |

Hard is one tap either way (now bilinear, so its edges are a texel softer). Shots differ only along shadow edges: at most 0.1% of pixels by more than 8 of 255 for Hard and PCF, and local shadows by at most 9 of 255 (less noise; the old disk's rotation showed as grain).

### Measured before HDR, IBL and GTAO

`samples/lights --bench`: headless at 1920×1080, 40,000 objects (6 in 7 a sphere with four LODs) and the ground, the camera flying low over the field, the sun at 26° elevation; every light moves every frame (a row update each). Medians of 150 frames after 40 of warm-up, from timestamps, in ms; AMD Radeon RX 7900 XTX.

| Lights (in view) | Shadows | GPU frame | updates | view cull | shadow cull | light cull | clusters | g-buffer | shadows 0 / 1 / 2 / 3 | lighting |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | on | 0.73 | 0.003 | 0.029 | 0.085 | 0.002 | 0.002 | 0.213 | 0.024 / 0.030 / 0.074 / 0.180 | 0.064 |
| 0 | off | 0.41 | 0.002 | 0.029 | 0.083 | 0.002 | 0.002 | 0.213 | 0.010 / 0.003 / 0.003 / 0.003 | 0.060 |
| 1,000 (302) | on | 1.08 | 0.003 | 0.029 | 0.085 | 0.005 | 0.009 | 0.212 | 0.024 / 0.030 / 0.074 / 0.179 | 0.39 |
| 1,000 (302) | off | 0.76 | 0.003 | 0.029 | 0.085 | 0.005 | 0.009 | 0.212 | 0.009 / 0.003 / 0.003 / 0.003 | 0.37 |
| 10,000 (3,056) | on | 1.49 | 0.003 | 0.030 | 0.089 | 0.025 | 0.063 | 0.214 | 0.025 / 0.032 / 0.077 / 0.187 | 0.61 |
| 10,000 (3,056) | off | 1.12 | 0.003 | 0.031 | 0.088 | 0.026 | 0.064 | 0.216 | 0.009 / 0.003 / 0.003 / 0.003 | 0.61 |

The view draws 11,360 objects; the cascades 8,900 between them (about 30 / 180 / 840 / 7,700: the last covers the most ground).

- **Listing lights is cheap.** 10,000 lights, 3,056 of them in view, cost 0.09 ms to cull and cluster; the cluster pass grows with the visible lights (3,456 clusters × 3,056 sphere-box tests).
- **Shading is the cost.** The lighting pass goes from 0.06 ms with no lights to 0.39 ms with 302 in view and 0.61 ms with 3,056: per pixel it loops over its cluster's lights, and the slices near the horizon, many pixels deep, hold the most.
- **Shadows cost 0.32 ms here**, nearly all of it in drawing the outer cascade (7,700 draws of mostly coarse LODs). Culling for four cascades costs 0.085 ms whether shadows are on or not (four dispatches over the object table's capacity, as for the view).
- **The CPU's frame** is 40 µs with no lights and 0.65–0.72 ms with 10,000 that all move: the sample computes 10,000 positions (`sin`, `cos`, hashes) and writes 10,000 40-byte rows a frame. Lights that do not change cost nothing.

## What this needs from Lane

Found while writing this, most important first:

1. ~~Graphics stages~~: done (Lane's spec §9.4).
2. **GPU atomics** are in the spec but not implemented (CPU atomics are: `cpu.atomic_*`). Culling compacts the draw list with a prefix sum instead (`cull` → `scan_blocks` → `build_draws`); an atomic counter would save a dispatch. The clusters do the same within each workgroup, and give every cluster a fixed list of its own: with atomics, the lists could share one pool sized for the lights actually listed.
3. **`gpu.push_constants` can't take a `resources` struct**, so kernels and stages take each table as its own slice parameter.
4. **One function for both uniformities**: an `spmd fn` with varying parameters can't be called from `fn` code, so every pack/unpack pair is written twice (host encode, GPU decode).
5. **The SPIR-V backend** cannot index an array value at run time, or with a constant (so `Mesh` holds `lod0`..`lod3`, the same bytes as a `[4]Lod`, and `kernels.Frustum` six named planes), nor load a struct that holds a matrix (so `frustum_of` takes `view_proj` alone). A matrix's columns cannot be indexed (`m[c]`, in the spec): `m * e_c` stands in.
6. **The x86 backend** lost the `f32` field of a small struct local (`bool, bool, f32`) kept live across a loop full of calls in `samples/culling`: it read as ~1e-9 from the second iteration on, and adding prints made it go away. The sample keeps the settings in the renderer instead. (Very likely the bug fixed in Lane 898055d, values not kept across a call that starts a block, which also corrupted an `asset.Asset` returned by `asset.load_or_convert`; the sample's workaround has not been retried.)
7. **Debug information:** with `graph.MAX_BARRIERS` at 128 instead of 64, `lld-link` crashed writing the PDB of every executable that uses the renderer: CodeView field lists have a 16-bit length, and the field list of `create`'s `(Renderer, bool)` passed 64 KB. Fixed in Lane `main` (8d4fe5c: long field lists continue through `LF_INDEX`); the graph now reserves 80 barriers for the extended lit frame.
8. **`select` evaluates both arms**, also when one is a call with an `expect` (`gpu.swapchain_format` without a swapchain): an `if` stands in.
9. Small things: `static_assert` only inside functions; no `unreachable` or `tan`; `all()` doesn't work on vector compares in `fn` code; `resources` is a keyword, so it can't be a field name. (Exhaustive switches, `offset_of` and `var (a, b) = f();` are done.)
