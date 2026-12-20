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
