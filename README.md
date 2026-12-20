# LaneEngine

A game engine written in [Lane](../Lane). The design is `../Lane/spec/engine.md`.

```
eng/        engine modules (platform, core, gfx, render, sim)
samples/    one project per prototype milestone (p0, p1, ...)
tools/      asset baker and other offline tools
```

Build with `..\Lane\bin\lane.exe build <project dir>`.

The pre-commit hook in `.githooks` runs `lane fmt` on the staged `.lane` files (Lane's canonical
layout) and stages the result. Turn it on in a clone with `git config core.hooksPath .githooks`.

## Showcase: Sponza at night

`samples/sponza` is the engine's flagship scene: Crytek's Sponza atrium at night, an editor
project (`samples/sponza/Sponza.lproject`, startup scene `scenes/night.lscene`) lit by 43
point and spot lights, every one casting shadows through the local shadow atlas: torches on
the columns, lamps in the arcades and galleries, spots through the arches and onto the lion
heads, a cool wisp circling the courtyard, and a dim moon (PCSS) with a deep blue sky.
GTAO (thin occluders, multi-bounce, specular occlusion), TAA and the Hill ACES tone map are
on. The model is not in the repository (its licence and credits: `samples/sponza/ATTRIBUTION.md`):

```
python samples/sponza/fetch_sponza.py    # Khronos glTF-Sample-Assets -> assets/models/Sponza.glb (git-ignored)
lane build --target sponza
lane-out\sponza\sponza.exe               # a window: 1-6 bookmarks, Space flies the path, P pauses, F1 profiler
lane-out\sponza\sponza.exe --shot night.ppm --view 0     # headless, 1920x1080 (--4k), after 64 frames
lane-out\sponza\sponza.exe --bench [--4k]                # one loop of the camera path, GPU time per pass
lane-out\editor\editor.exe samples\sponza\Sponza.lproject
```

The sample animates what the scene names: lights called `Torch ...` flicker (intensity and a
centimetre of sway, so their shadows shimmer) and `Wisp` moves, so those lights compete for the local shadow
update budget and TAA resolves moving shadows. The camera flies a 48-second
Catmull-Rom loop through six bookmarks, so `--bench` repeats. `--day` shows the model with
the renderer's default daylight and no local lights. `make_project.py` writes the project
and the scene from the model's tables (one mesh per glTF primitive, each material the
model's own, so its textures come with the model).

Baseline before local shadow caching and hardware compare sampling,
`--bench`, Radeon RX 7900 XTX, one loop (2880 frames after 120 of warm-up), lights animated;
on average 41 lights in view, all shadowed, over 208 atlas tiles, 66 draws:

| GPU time (ms) | 1920×1080 median | p95 | 3840×2160 median | p95 |
|---|---|---|---|---|
| **frame** | **7.91** | **9.23** | **17.15** | **27.50** |
| culling (view, sun cascades, lights) | 0.14 | 0.96 | 0.15 | 3.14 |
| G-buffer | 0.14 | 0.20 | 0.41 | 1.13 |
| sun shadows (cascades, PCSS) | 1.17 | 2.50 | 2.81 | 9.58 |
| local shadows (select, cull, atlas) | 3.64 | 4.45 | 3.93 | 7.46 |
| GTAO | 0.31 | 1.17 | 1.19 | 3.52 |
| lighting | 1.41 | 1.67 | 5.64 | 6.76 |
| bloom, tone map, SMAA, TAA | 0.31 | 1.97 | 1.21 | 6.69 |
| CPU frame | 0.23 | 0.69 | 0.34 | 0.84 |

(The rows are each pass group's own median; they do not add up to the frame's.) The local
shadow atlas was the largest cost at 1080p. Every light's tiles were drawn every frame, twice
over the draw list since Sponza has alpha-tested leaves (`eng/render/README.md`, materials).
Validation with synchronization checks (`--validation`) reports nothing, in a window, headless
and in the editor.

### Stochastic local light benchmark

Build Sponza as above. The default is the existing clustered reference. Add
`--stochastic` for [four exact and four sampled lights](eng/render/README.md#lights-and-shadows)
in dense froxels. Both switches also work in the window and with `--shot`.

```powershell
foreach ($n in 43, 250, 1000, 10000) {
    .\lane-out\sponza\sponza.exe --bench --lights $n
    .\lane-out\sponza\sponza.exe --bench --lights $n --stochastic
}
```

`--lights N` pads the authored scene to at least N lights (target capped at 10,000).
The original 43 shadow casters and their animation stay intact. Extras are static,
unshadowed points with radius 3, fixed positions across runs and intensity 10/N.
This measures growing overlap with a similar shadow workload.

Radeon RX 7900 XTX, 1920x1080, 120 warm-up frames then one 2,880-frame camera loop
per configuration. Times in ms. Each pair is **reference / 4+4**. The last column
compares 64-frame bookmark 0 captures after tone mapping and TAA, in 8-bit RGB
levels per channel. A still image cannot measure flicker.

| Lights | Mean visible | Cull + clusters median | HDR lighting median | GPU frame median | GPU frame p95 | Mean absolute difference |
|---:|---:|---:|---:|---:|---:|---:|
| 43 | 41 | 0.009 / 0.045 | 0.843 / 0.406 | 2.583 / 2.198 | 2.879 / 2.830 | 1.49 |
| 250 | 192 | 0.013 / 0.105 | 1.381 / 0.402 | 3.133 / 2.258 | 3.402 / 2.501 | 1.80 |
| 1,000 | 748 | 0.028 / 0.320 | 3.122 / 0.397 | 4.993 / 2.456 | 5.611 / 2.680 | 1.98 |
| 10,000 | 7,329 | 0.158 / 2.668 | 7.099 / 0.379 | 9.250 / 4.864 | 9.736 / 5.839 | 2.05 |

The reference drops rows after 256 intersections per froxel. Above 256 scene lights,
differences can therefore include missing reference lights. At 10,000 lights the original serial
distribution build accounted for over half the prototype's median frame time.

### Parallel 4+4 distribution build

The stochastic path now assigns a subgroup to each froxel. To reproduce the comparison,
build Sponza at `c94bd4e` (serial with the isolated cluster timer) and at the parallel
revision. Run the `--bench --lights $n --stochastic` command above for both builds.
The cluster timer excludes frustum culling and is a subset of the combined timing.

Radeon RX 7900 XTX, 1920x1080, 120 warm-up frames and one 2,880-frame loop per run.
Pairs are **serial / parallel** in ms. Both runs use the same four exact lights,
four stochastic evaluations and 64-slot distribution. Compare frame times within
this table, as shadow timings differed from the earlier reference benchmark.

| Lights | Build median | Build p95 | Median speedup | GPU frame median | GPU frame p95 |
|---:|---:|---:|---:|---:|---:|
| 43 | 0.043 / 0.015 | 0.045 / 0.017 | 2.9x | 3.438 / 3.390 | 4.470 / 4.475 |
| 250 | 0.103 / 0.026 | 0.120 / 0.029 | 4.0x | 3.570 / 3.308 | 4.567 / 4.528 |
| 1,000 | 0.319 / 0.062 | 0.392 / 0.074 | 5.1x | 4.030 / 3.549 | 4.823 / 4.567 |
| 10,000 | 2.762 / 0.444 | 3.577 / 0.569 | 6.2x | 6.736 / 4.541 | 8.390 / 5.279 |

Parallel accumulation changes floating-point addition order and can move a sample
across a weight boundary. Across the four 64-frame bookmark 0 comparisons, the largest
mean absolute RGB difference was 0.00471 on a 0-255 scale. At 10,000 lights, first
frames across all six bookmarks differed by at most 0.00406 on average per channel
per view. Individual channel differences reached 58. These checks cover stills only.
