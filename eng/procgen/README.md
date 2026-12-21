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
