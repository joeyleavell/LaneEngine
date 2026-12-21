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

Recipes, the baker, `.lproc` assets and the `bake_asset` tool are described under
[Texture recipes](#texture-recipes) below.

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
  baked AO darkens the base color) and `emissive`. `pg.surface(color, height, roughness)`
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
what changed. [Lantern Run's recipes](../../samples/games/lantern/assets/recipes) are the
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
| `<stem>_color.png` | base color, sRGB, darkened by `occlusion` x AO | color (BC7 sRGB) |
| `<stem>_n.png` | the tangent-space normal map from the height (glTF's convention) | normal (BC5) |
| `<stem>_mr.png` | glTF's occlusion, roughness, metalness in R, G, B | data (BC5 of G and B) |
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

AMD Radeon RX 7900 XTX, 8 CPU threads (AVX2), `procbake --bench 5` (medians). "Recipe" is
evaluating it over every texel (the GPU's includes the dispatch and reading 40 bytes a
texel back); "bake" is a whole `bake_file`: recipe, normals and AO, PNGs and files.

| Recipe | 512² CPU | 512² GPU | 1024² CPU | 1024² GPU | 2048² CPU | 2048² GPU |
|---|---:|---:|---:|---:|---:|---:|
| hedge_leaves | 11.8 ms | 5.7 ms | 47.2 ms | 18.9 ms | 192 ms | 80 ms |
| cobblestone | 10.0 ms | 5.4 ms | 39.1 ms | 17.5 ms | 158 ms | 63 ms |
| mossy_brick | 5.9 ms | 4.8 ms | | | | |
| worn_metal | 6.7 ms | 5.3 ms | | | | |
| wood_planks | 3.6 ms | 4.9 ms | | | | |
| dirt_pebbles | 10.5 ms | 5.2 ms | | | | |

| Whole bake | 512² (CPU) | 1024² (GPU) | 2048² (GPU) |
|---|---:|---:|---:|
| hedge_leaves | 56 ms | 165 ms | 747 ms |

- The GPU's first bake of a recipe after each library load also compiles its pipeline in
  the driver: 140–400 ms. That, and an even race at 512², is why `auto` bakes on the CPU
  below 1024 x 1024.
- Building the library: 0.3 s for Lantern Run's six recipes (the coordinator's `ms`);
  loading it 3–33 ms.
- In the editor, `bake_asset` on a 512² recipe measured 78–80 ms from the converter
  picking up the job to the files written (6.6 ms of it the recipe), plus the watcher's
  100 ms quiet period and the textures' BC conversion before the material shows it.
- With Vulkan's validation layer and synchronization validation on (`procbake
  --validation`, the editor's `--validation`), baking and the previews report nothing.
