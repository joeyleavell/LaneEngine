# eng.procgen: procedural textures and shapes in Lane

The math for making assets from code: noise, color, patterns, maps from height fields,
and (in `eng.procgen.sdf`) signed distance functions for meshes. Everything is SPMD Lane
(`spmd fn`s and kernels), so the same code runs on the CPU's SIMD lanes and on the GPU.

```lane
import eng.procgen as pg;

spmd fn stone(uv: varying f32x2, seed: uniform u32) -> varying f32x3
{
    let p = uv * 8.0;                                             // 8 cells across
    let cells = pg.worley2_tiled(p, i32x2(8, 8), 0.9, seed);      // tiles over [0, 1)
    let grain = pg.fbm2_tiled(p * 2.0, i32x2(16, 16), .perlin, 5, 0.5, seed + 1);
    let crack = 1.0 - pg.mask(pg.border(cells), 0.04, 0.03);       // dark cell borders
    return pg.gradient2(pg.hex(0x5A5650), pg.hex(0x9C978C), pg.to_unit(grain)) * (1.0 - 0.7 * crack);
}
```

[samples/procgen](../../samples/procgen/README.md) is an editor project of example recipes.
Recipes, the baker, `.lproc` assets and the `bake_asset` tool are described under
[Texture recipes](#texture-recipes) and [Mesh recipes](#mesh-recipes) below.

## Deterministic on every target

Lane's float `+ - *`, the fused `a * b + c`, `floor` and integer operations give the same
bits on the interpreter, x86 and the GPU; division, `sqrt` and the transcendental
functions are only bounded on the GPU. eng.procgen uses only the exact ones:

- `recip`, `div`, `rsqrt`, `sqrt_d`, `length2/3`, `normalize2/3`: Newton's method from a
  bit-trick first guess (relative error below 2e-7);
- `sin_d`, `cos_d`: an exact reduction to a quarter turn, then polynomials (below 2e-6);
- hashes instead of permutation tables (a GPU kernel can hold no array constants).

So a texture baked on the GPU equals the CPU's bake bit for bit, and a recipe gives the
same image at every lane count. The tests check it: `lane test --gpu eng/procgen`
compares all 230 dispatches with the interpreter bit for bit, and a checksum of every
noise is the same at lane counts 4, 8, 16, 64 and on the GPU.

## Noise (`noise.lane`, `cells.lane`, `fractal.lane`, `hash.lane`)

Every noise takes a `seed` and returns about [-1, 1] (`to_unit` maps to [0, 1]).

| | 2D | 3D |
|---|---|---|
| Hashes | `hash`, `hash2i`, `rand2`, `unit`, `signed`, `next` | `hash3i`, `rand3` |
| Value | `value2` | `value3` |
| Perlin (gradient) | `perlin2` | `perlin3` |
| Simplex | `simplex2` | `simplex3` |
| Worley / Voronoi | `worley2(p, jitter, seed) -> Cells{ f1, f2, id, point }`, `border` (F2 - F1) | `worley3 -> Cells3`, `border3` |
| fBm | `fbm2(p, basis, octaves, lacunarity, gain, seed)` | `fbm3` |
| Ridged multifractal | `ridged2` ([0, 1]) | `ridged3` |
| Turbulence | `turbulence2` ([0, 1]) | `turbulence3` |
| Domain warp | `warp2(p, amount, octaves, seed) -> f32x2` | `warp3` |

`Basis` picks what a fractal sums: `.value`, `.perlin`, `.simplex` or `.worley`.

**Seamless versions.** Every 2D and 3D noise has a `_tiled` version taking an integer
period per axis (`i32x2`, `i32x3`; 0 in an axis does not wrap): sample it at
`uv * period` with uv in [0, 1) and the texture tiles. The lattice coordinates are wrapped
in integers before hashing, so the noise at `p` and `p + period` uses the same lattice
points and gradients. Fractal `_tiled` versions use lacunarity 2, doubling the period with
the frequency. Simplex noise uses the lattices of Gustavson and McEwan's psrdnoise:
a sheared triangle grid in 2D (its y period must be even) and the A3* lattice in 3D
(any periods). Worley 2D searches 5 x 5 cells (exact F1 and F2); 3D searches 3 x 3 x 3.

## Color, curves and masks (`color.lane`)

- Colors: `hex(0xRRGGBB)` and `srgb(r, g, b)` (sRGB to linear, a polynomial fit within
  0.003), `luminance`.
- Ramps: `gradient2`, `gradient3`, `ramp(Ramp{ c0, c1, c2, c3, t1, t2 }, t)`.
- Blend modes: `multiply`, `screen`, `overlay`, `soft_light`, `add`, `subtract`,
  `difference`, `lighten`, `darken`, and `blend(base, layer, opacity)`.
- Curves: `remap`, `linearstep`, `smoothstep`, `smootherstep`, `bias`, `gain`,
  `curve(t, y0, y1, y2, y3)` (four points, Catmull-Rom), `contrast`, `posterize`.
- Masks: `mask(x, threshold, softness)`, `band`, `above`; `saturate`, `lerp`, `lerp3`,
  `fract`, `modulo`.

## Patterns (`pattern.lane`)

2D signed distances (`circle`, `box2`, `round_box2`, `segment`) and tilings that give
each piece an id, a cell, coordinates from its center and its distance to the edge:
`bricks(uv, columns, rows, offset, seed)`, `planks(uv, rows, min_len, seed)`,
`grid(uv, n, seed)`, all returning `Tile`. They tile over [0, 1).

## Maps from a height field (`height.lane`)

Kernels over a w x h grid of heights (row-major, top row first), wrapping at the edges:

- `height_normals(heights, size, depth, out)`: a tangent-space normal map in glTF's
  convention (+Y up the image); `depth` is how deep height 1 is as a fraction of the
  texture's width.
- `height_curvature(heights, size, radius, scale, out)`: positive on crests, negative in
  creases.
- `height_ao(heights, size, depth, radius, steps, out)`: horizon-based ambient occlusion in
  8 directions.

## Signed distances (`eng.procgen.sdf`)

`import eng.procgen.sdf;` Distances are negative inside. Primitives are centered at the
origin; move one by giving it `p - center`.

- Primitives: `sphere`, `box`, `round_box`, `capsule`, `cylinder` (along y), `torus` (in
  xz), `cone` (a capped cone or frustum along y), `plane`.
- Combining: `union`, `subtract`, `intersect`, `smooth_union`, `smooth_subtract`,
  `smooth_intersect` (k the blend width), `rounded`, `onion`.
- Moving the point: `repeat`, `repeat_limited`, `mirror_x`, `mirror_z`, `twist`, `bend`,
  `rotate_x/y/z`.
- `displace(d, p, amount, frequency, octaves, seed)`: fBm simplex roughness.

## Tests

`lane test eng/procgen` and `lane test eng/procgen/sdf` (every lane count), and the same
with `--gpu`:

- **Range and statistics** of 14 noises over 4096 points: each stays in its range, its
  mean is near where it should be, and it varies.
- **Tiling:** for each of the 14 at periods 4, 6 and 8, the noise at p, p + (P, 0),
  p + (0, P) and p - (P, P) agree within 2e-4; across the texture's seam (1e-4 cells
  either side of the edge) it moves less than 0.05.
- **Determinism:** a checksum of the bits of every noise on 1024 points is a constant,
  so it is the same at lane counts 4, 8, 16 and 64 and on the GPU.
- **Helpers:** `recip`, `sqrt_d`, `sin_d`, `cos_d` against the builtins.
- **Color, curves, patterns:** ramps at their stops, blend modes, curves through their
  points, masks, bricks and planks tiling.
- **Height maps:** normals lean away from a slope and are unit length; AO is darker in a
  pit; curvature is negative on a pit's floor, positive on its rim, 0 on an even slope.
- **SDFs:** known distances for every primitive (faces, edges, corners, inside), every
  operator, and a checksum of a displaced, twisted, bent scene, bit for bit on the GPU.

## The engine's own materials (`eng.procgen.materials`)

Every project has these recipes in the editor, beside its own (whose names go first): it needs no
`build.dll("procgen", ...)` for them. A file for each family (`metal.lane`,
`wood.lane`, `building.lane` ..) has its recipes, registered in `<family>_register`, and their
ready-made looks in `<family>_looks`: `looks.lane` is the library that the Modeling window's shelf
shows, `wear.lane` what they share (scratches, dents, dirt, moss). A `u32` whose label is like
"Weave: plain, twill" is a choice of those. `matview <out.png> [text]` (tools/matview) draws the
looks: tiled, on a ball and close up.

## Texture recipes

A recipe is Lane code that makes an asset: an `spmd fn` from a texture coordinate to a
`pg.Texel` (every channel of a material at that point), with parameters in a struct whose
fields carry `@range` and `@label`, as gameplay components declare theirs. A `.lproc` file
in a project's assets names a recipe and gives its parameters; the asset database bakes it
into PNGs and a `.lmat`, which convert like any texture and material.

```lane
pub struct Moss
{
    @range(1.0, 32.0) @label("Clumps") clumps: f32 = 8.0,
    @range(0, 6) @label("Octaves") octaves: u32 = 4,
    @label("Tint") tint: f32x3,                       // a color: f32x3, linear
}

spmd fn moss(p: uniform Moss, uv: varying f32x2, seed: uniform u32) -> varying pg.Texel
{
    let n = pg.fbm2_tiled(uv * p.clumps, i32x2(i32(p.clumps)), .simplex, p.octaves, 0.5, seed);
    var t = pg.surface(p.tint * (0.6 + 0.4 * pg.to_unit(n)), pg.to_unit(n), 0.8);
    t.occlusion = 1.0;                                  // darken by the baked AO
    return t;
}

// The same function for the GPU and the CPU: copy these three, renamed.
kernel moss_gpu(out: []pg.Texel, g: pg.Grid, p: Moss) grid(2) group(64, 1)
{
    if (pg.inside(g, global_id.xy)) { scatter(out, pg.index(g, global_id.xy), moss(p, pg.uv(g, global_id.xy), g.seed)); }
}
spmd fn moss_rows(job: uniform pg.Rows, p: uniform Moss)
{
    foreach (i in job.first..job.last) { job.out[i] = moss(p, pg.uv_at(job.grid, i), job.grid.seed); }
}
fn moss_cpu(job: pg.Rows, p: *const void) { moss_rows(job, pg.params(Moss, p)); }

@export pub fn lane_procgen(r: *pg.Registry)
{
    pg.texture(Moss, r, "moss", Moss{ tint = pg.color(0x4A6B2A), .. }, moss_cpu, gpu.spirv(moss_gpu), gpu.kernel_info(moss_gpu));
}
```

```json
{ "version": 1, "recipe": "moss", "size": 512, "seed": 3, "params": { "clumps": 12, "tint": [0.1, 0.2, 0.05] } }
```

- **`pg.Texel`**: `base_color` (linear), `height` ([0, 1]; the normal map and the ambient
  occlusion are derived from it), `roughness`, `metalness`, `occlusion` (how much the
  baked AO reduces indirect light) and `emissive`. `pg.surface(color, height, roughness)`
  makes one with no metal, emission or occlusion.
- **Parameters** are `f32` and `u32` fields with `@range` (and `@label`), and `f32x3`
  colors; at most 24, in 88 bytes (they travel to the GPU as push constants). A field
  default (`= 8.0`) is the recipe's default; colors take theirs from the defaults value
  given to `pg.texture` (`pg.color(0xRRGGBB)` is an sRGB hex color, linear). `pg.texture`
  refuses another field type, a number without `@range`, or a kernel whose parameters are
  not `(out: []pg.Texel, g: pg.Grid, p: Params)`, with the reason in the registry.
- **What a recipe cannot do on the GPU:** local arrays and module variables (Lane's SPIR-V
  backend, L0601). eng.procgen's functions use neither.
- `pg.texture_with` also sets the bake's size (default 512), the height's depth as a
  fraction of the width (default 0.02, for normals and AO) and the channels.

### A project's recipe library

A project's recipes are one Lane module, built by its `project.lane` as a library named
`procgen`; the module's root exports `lane_procgen`:

```lane
outputs = [build.dll("game", "src"), build.dll("procgen", "assets/recipes"), build.exe(...)],
```

Keeping the module under an asset root (here `assets/recipes`) lets the asset database's
watcher see its files: saving a `.lane` file there builds the library again and re-bakes
what changed. [The procgen sample's recipes](../../samples/procgen/assets/recipes) are the
examples: `hedge_leaves`, `cobblestone`, `mossy_brick`, `worn_metal`, `wood_planks` and
`dirt_pebbles`.

### `.lproc` files and baking (`eng.procgen.bake`)

```json
{ "version": 1, "recipe": "cobblestone", "size": 512, "seed": 1, "device": "gpu", "params": { "stones": 10 } }
```

Every member but `recipe` may be left out: the recipe's size, seed 1, `auto` (the CPU
below 1024 x 1024, the GPU from 1024) and the recipe's defaults. A parameter the recipe
does not have is an error, so a misspelled name is noticed; values outside a parameter's
range are clamped.

Baking `<dir>/<stem>.lproc` writes beside it:

| File | What | Its usage (from the name) |
|---|---|---|
| `<stem>_color.png` | base color, sRGB | color (BC7 sRGB) |
| `<stem>_n.png` | the tangent-space normal map from the height (glTF's convention) | normal (BC5) |
| `<stem>_mr.png` | glTF's occlusion, roughness, metalness in R, G, B | data (BC7 linear, weighted AO in R) |
| `<stem>_e.png` | emissive, when any texel emits | color |
| `<stem>.lmat` | the material: those textures, repeat sampling, and a `procgen` stamp | |

The baker (`bake.create`, `rebuild`, `load_current`, `bake_file`):
- **builds** the library with the Lane build coordinator (`lane request --json <project>
  build`, the same path as the editor's `build_game`): there is no second compiler path.
  The coordinator's diagnostics come back as its JSON (file, line, column, code, message);
- **loads** `lane-out/builds/<id>/procgen/procgen.dll` from the working build with
  `std.lib`, and asks `lane_procgen` for the recipes. Nothing in the library runs threads,
  so an old library is closed as soon as a new one is loaded;
- **runs** the recipe over every texel: on the CPU, its `_cpu` entry on 8 threads, each a
  band of rows through the SPMD `_rows` function (AVX2, 8 lanes); on the GPU, its kernel on
  a compute device of the baker's own, into a readback buffer. The two give the same bits
  (eng.procgen is exact on every target; the tests and `procbake --bench` check it);
- **derives** the normal map and ambient occlusion from the height with eng.procgen's
  kernels: on the GPU in the same submit as the recipe when it baked there, else on the
  CPU pool; encodes the PNGs and replaces each file atomically (unchanged bytes are not
  written at all).

`tools/procbake` does the same from the command line:
`procbake <project dir> [file.lproc ...] [--build] [--lane PATH] [--bench N] [--validation]`.

### Measured

AMD Radeon RX 7900 XTX, 8 CPU threads (AVX2), `procbake --bench 7` (medians). "Recipe" is
evaluating it over every texel (the GPU's includes the dispatch and reading 40 bytes a
texel back); the CPU and the GPU gave the same bits in every run.

| Recipe | 512² CPU | 512² GPU | 1024² CPU | 1024² GPU | 2048² CPU | 2048² GPU |
|---|---:|---:|---:|---:|---:|---:|
| hedge_leaves | 9.0 ms | 4.9 ms | 34.7 ms | 16.5 ms | 152 ms | 70 ms |
| cobblestone | 9.6 ms | 6.2 ms | 29.2 ms | 16.7 ms | 132 ms | 63 ms |
| mossy_brick | 4.7 ms | 5.1 ms | | | | |
| worn_metal | 4.8 ms | 5.0 ms | | | | |
| wood_planks | 2.8 ms | 4.9 ms | | | | |
| dirt_pebbles | 7.6 ms | 5.1 ms | | | | |

A whole `bake_file` (the recipe, normals and AO, three compressed PNGs on three threads,
the files):

| | 512² (CPU) | 1024² (GPU) | 2048² (GPU) |
|---|---:|---:|---:|
| hedge_leaves | 72 ms (recipe 9, maps 16, PNGs 39) | 155 ms (28, 32, 92) | 547 ms (96, 126, 314) |
| cobblestone | 59 ms | 189 ms | 722 ms |
| the other four | 48–64 ms | | |

- The GPU's first bake of a recipe after each library load also compiles its pipeline in
  the driver: 140–400 ms. That, and an even race at 512², is why `auto` bakes on the CPU
  below 1024 x 1024. From 1024 the GPU evaluates 2–2.4x faster and makes the normals and
  occlusion in the same submit; PNG encoding is then the largest part.
- PNGs are compressed (Paeth filtering, LZ77, fixed Huffman codes: `eng.tooling.encode_png_small`):
  about 40% smaller than stored blocks, 0.45–0.65 MB a 512² channel.
- Building the library: 0.3 s for the procgen sample's twelve recipes (the coordinator's `ms`);
  loading it 3–33 ms.
- In the editor, saving a recipe's `.lane` file rebuilds the library and re-bakes that
  recipe's assets: about 3 s from save to new textures.
- In the editor, from saving a `.lproc` (or letting go of a slider) to the material
  changing: the watcher's 100 ms quiet period, the bake (40–70 ms), the PNGs' BC7/BC5
  conversion and the upload; `bake_asset` returns in about 0.5 s with its pictures.
- With Vulkan's validation layer and synchronization validation on (`procbake
  --validation`, the editor's `--validation`), baking and the previews report nothing.

## Sound recipes

Sounds and music are recipes too (`pg.sound`): an `fn` that writes a sound with
[eng.synth](../synth/README.md), with parameters in a struct as texture recipes declare
theirs (f32 and u32 with `@range`, shown as sliders). The baker gives it a `synth.Sound` at
48 kHz with the `.lproc`'s seed and an arena; it calls `synth.begin` with its length and
channels and writes samples (or builds a song and renders it).

```lane
fn shot_sound(s: *synth.Sound, p: *const void) { shot(s, ptr_cast(Shot, p)); }
pg.sound(Shot, r, "gunshot", Shot{ .. }, shot_sound);
```

Baking `<stem>.lproc` writes `<stem>.wav` beside it (16-bit PCM, mono or stereo; the bake's
stamp in an `lprc` chunk, which eng.assetdb reads to know it is current; a `smpl` loop for
songs that loop). `synth.fail(s, why)` (a pattern that does not parse, say) makes the bake
fail with that message. Sounds bake on the CPU, on the baker's thread. `bake_asset` answers
with the sound's numbers (length, peak, LUFS, clipping, onset, tail, brightness, bands) and
a picture (waveform, spectrogram, loudness); `procbake` prints the same numbers and writes
the picture to `<project>\.cache\sound-previews\<stem>_preview.png`. The examples are in
[samples/sound](../../samples/sound/README.md). A library built before sound recipes (its
registry's api is not `REGISTRY_API`) is refused with "build it again" rather than read.

## Mesh recipes

Meshes come from code too, two ways, both recipes with parameters (`.lproc` files, live
rebuild on save, `bake_asset` previews):

**SDF recipes** (`pg.sdf_mesh`): an `spmd fn` giving the signed distance and a material
at a point, written with `eng.procgen.sdf`'s shapes and operators.

```lane
spmd fn arch(p: uniform Arch, x: varying f32x3, seed: uniform u32) -> varying pg.Shape
{
    let pillars = sdf.round_box(sdf.mirror_x(x) - f32x3(1.0, p.height * 0.5, 0.0), f32x3(0.2, p.height * 0.5, 0.3), 0.03);
    let q = x - f32x3(0.0, p.height, 0.0);
    let ring = max(max(abs(pg.length2(q.xy) - 1.0) - 0.2, abs(q.z) - 0.3), -q.y);
    return pg.shape(sdf.displace(min(pillars, ring), x, 0.02, 7.0, 3, seed), 0);
}
spmd fn arch_rows(job: uniform pg.SdfJob, p: uniform Arch)
{
    foreach (i in job.first..job.last)
    {
        let s = arch(p, job.points[i], job.seed);
        job.out[i] = s.d;
        job.materials[i] = s.material;
    }
}
fn arch_cpu(job: pg.SdfJob, p: *const void) { arch_rows(job, pg.params(Arch, p)); }

// the box it is sampled in (center, half-size) and the grid spacing, in meters
pg.sdf_mesh(Arch, r, "stone_arch", Arch{ .. }, arch_cpu, f32x3(0.0, 1.65, 0.0), f32x3(1.5, 1.75, 0.45), 0.025, mats[..]);
pg.mesh_options(r, 1.0, 12000);   // UV units per meter, the triangle budget
```

The baker samples it on the grid (the recipe's SPMD batch on 8 threads), then:
- **dual contouring**: a vertex per cell the surface crosses, placed by minimizing the
  squared distances to the planes at its edges' crossings (the SDF's gradient as their
  normals, a little pull toward their mean), so sharp edges and corners stay sharp
  where marching cubes would round them; a quad per crossed grid edge;
- **simplification** by quadric edge collapse (Garland and Heckbert), in passes, to the
  recipe's triangle budget or until a collapse would cost more than 2% of a cell's
  squared size; vertices where materials meet stay, and no triangle may turn over;
- `pg.either(a, b)` keeps each shape's material; `pg.without(a, d)` cuts one away.

**Field recipes** (`pg.field_mesh`) are SDF recipes whose box and detail follow from their sliders. `prepare` fills a
`pg.Frame` once a bake: the box, how many triangles the mesh may have (the grid's spacing follows from that), how `steep` the
field is where it is no true distance, and a `state` of its own worked out from the sliders (in the arena it gets), which every
batch is handed. `open` cuts the shape off exactly at the box's sides, for pieces that join. A batch gets `job.cell`, how far
apart its points are, and leaves out what is finer.

The mesh stays light; the field behind it has every crack. With `Frame.picture` above 0 the baker lays the mesh out on
UVs of its own, follows the field from each texel to its true surface, and asks the recipe's `skin` what lies there, telling it
which way the surface faces, how it bends (`bends` close by, `wides` over a wider area: edges above 0, cracks below) and how much
it sees of its surroundings (`open`). It writes `<stem>_color.png`, `_n.png`, `_mr.png` (`_e.png` where the skin gives
light) and `<stem>.lmat`, and the `.glb` names that `.lmat` for all of itself. A `grain` batch, if there is one, makes detail maps
that tile, for looks closer than a texel. With `picture` 0 the mesh gets the `.lproc`'s materials by its slots, as any other.
More triangles are only a matter of `Frame.triangles`: the same shape comes out with more of its detail as geometry.

**Built recipes** (`pg.built_mesh`): an `fn` that emits triangles with a small library
for low-poly architecture and props (at most 16 million vertices or triangles: a recipe
that makes more fails its bake and says so):

| | |
|---|---|
| `box(m, center, half, bevel)` | a box with 45-degree chamfered edges |
| `extrude(m, outline, y0, y1)` | a prism from a simple polygon in xz (ear clipped caps); either winding, the walls face out |
| `lathe(m, center, profile, segments)` | a surface of revolution from (radius, height) points |
| `sweep(m, path, profile, closed)` | a profile swept along a path (parallel-transport frames) |
| `mark`, `translate`, `rotate_y`, `scale` | move the part built since a mark |
| `array(m, mark, count, offset)`, `array_radial(m, mark, count, pivot)` | copies of it, in a row or round an axis |
| `mirror(m, mark, axis, pivot)` | a mirrored copy, its triangles turned to face out |
| `vertex`, `triangle`, `quad`, `use_material` | by hand |

A staircase is `box` once and `array` once; a crate a `box`, two battens and an
`array_radial` (`samples/procgen/assets/recipes/meshes.lane`):

```lane
fn stairs(m: *pg.Mesh, pp: *const void)
{
    let p = pg.params(Stairs, pp);
    let first = pg.mark(m);
    pg.box(m, f32x3(0.0, p.rise * 0.5, p.run * 0.5), f32x3(p.width * 0.5, p.rise * 0.5, p.run * 0.5), 0.01);
    pg.array(m, first, p.steps, f32x3(0.0, p.rise, p.run));
}
```

Either way the baker then gives the mesh **normals** (smooth across edges under 50
degrees, split over them) and **triplanar UVs** (each triangle projected along its
normal's largest axis, `uv_scale` units per meter; a builder may set `m.uv_scale`, or give corners UVs of
their own with `triangle_uv` and `quad_uv`, as bark needs to run along a branch), and
writes `<stem>.glb` beside the `.lproc`: positions, normals, UVs, one mesh and node per
material, named for it, with the `.lmat` path the recipe gave it in the material's
`extras.lmat`, and the bake's stamp in `asset.extras`. The asset database converts it like
any `.glb`; a model placed from it (the Content panel's drag, `create_entity` without a
material) gets those `.lmat` files (`assetdb.model_materials`), not grey. Mesh recipes
bake on the CPU (no GPU kernel).

In a scene, `create_entity` with the `.glb` and a `.lmat` gives every part that material;
`set_mesh` swaps an existing entity's mesh for the model's (its components, children and
transform stay): a gameplay entity drawn as a scaled cube can become a baked model.

### Why not polygon CSG

There is no BSP or polygon boolean here, on purpose. Polygon CSG cuts one mesh by
another's planes, and it breaks on exactly the cases generated geometry produces all the
time: coplanar faces (two boxes sharing a wall), touching edges, T-junctions, and float
error near a plane, which leave slivers, cracks and flipped or missing faces. An agent
cannot see those in a screenshot until much later, and cannot fix them by changing a
parameter. Signed distances make the same operations a `min`, a `max` or a smooth blend of
two numbers: the result is always a closed surface, the blend radius is a parameter, and
the mesher turns any of it into a watertight mesh. Hard-surface pieces that do not need
booleans are better built directly with the builder above.

### Measured (meshes)

8 CPU threads, `procbake`; "shape" is sampling the SDF on its grid, "meshing" is dual
contouring, simplification, normals and UVs.

| Recipe | Triangles | Grid | Shape | Meshing | Whole bake |
|---|---:|---|---:|---:|---:|
| stone_arch (SDF, simplified to 12,000) | 11,968 | 123 x 143 x 39 | 6–8 ms | 240–275 ms | 250–290 ms |
| rock (SDF, simplified to 3,000) | 3,000 | 77 x 43 x 77 | 4–5 ms | 21–25 ms | 26–32 ms |
| brazier (built: lathe, sweep, radial array) | 1,104 | | 0.1 ms | 0.5 ms | 1–2.5 ms |
| crate (built) | 396 | | | | 1.6 ms |
| ground_slab (built) | 12 | | | | 1.6 ms |

## Tests (recipes and meshes)

`lane test eng/procgen/bake`:
- a recipe's parameters from `@range`, `@label` and colors; the CPU and the GPU bake the
  same bits, and the GPU's normals and occlusion equal the CPU's pixel for pixel; a
  `.lproc` baked into its files, a misspelled parameter and an unknown recipe refused; a
  `.lproc` written and read back with every parameter, values clamped to their ranges;
- an SDF mesh (a ball cut flat, two materials) contoured and simplified within its
  budget, its bounds what the shape says, and a built crate (box, array, mirror): both
  `.glb` files converted by `eng.asset` with one mesh per material.

`lane test eng/assetdb` has the asset database's side (baking a `.lproc`, its outputs
converted, the stamp, parameters written back), `lane test eng/tooling` the compressed
PNG encoder.
