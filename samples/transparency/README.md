# Transparency showroom

Open [Transparency.lproject](Transparency.lproject) in the editor. From left to
right, the four stands hold one through four intersecting tinted sheets. The
blue foreground pane uses ordinary alpha blending. Move past the edges and
watch the chrome references and travelling copper sphere through the glass.
In the Standard Surface material editor, **Blend** takes coverage from base
color alpha. **Transmission** controls how much light comes through the
covered part. For glass, start with opaque coverage and zero metalness.

## Running

Lane's Vulkan device must enable `fragmentStoresAndAtomics` when supported.
The local Lane-stages commit `18b454d` does this. For an older compiler tree,
apply [the one-line std.gpu patch](../../docs/lane-fragment-atomics.patch)
in that tree before building the editor and sample. GPUs lacking the device
feature draw the material as opaque.

From the engine root, with `LANE` pointing at the compiler, run

```powershell
& $env:LANE build --target sponza
.\lane-out\sponza\sponza.exe --glass
.\lane-out\sponza\sponza.exe --glass --1440p --view 0 --shot glass.ppm --frames 48 --validation
python samples/transparency/bench.py
```

Use F1 for GPU timings, 1–6 for fixed views, Space for the flythrough.
`python samples/reflections/build_gallery.py --glass` regenerates the
project, mesh and scene from the shared gallery generator.

## Matched-coverage test

The benchmark generates five separate projects in `.cache`. Each has the
same opaque geometry, lights and camera. Cases 1–4 scale successive panes
about the eye so they project to the same rectangle, about 23% of the
screen. The zero-pane project has no transparent material. The last run is
the actual showroom, with different geometry and partial overlap.

RX 7900 XTX at 2560 × 1440, three runs per case in rotating order. Each
run warms up for 120 frames and measures 600. Times below are the median
across runs of each GPU statistic, in milliseconds. OIT total sums the
four stages per frame before taking percentiles.

| Layers | Count | Classify | Shade | Resolve | Total | Total p95 | GPU frame |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | — | — | — | — | — | — | 5.855 |
| 1 | 0.018 | 0.032 | 0.118 | 0.006 | 0.177 | 1.789 | 6.685 |
| 2 | 0.025 | 0.035 | 0.247 | 0.421 | 0.827 | 2.825 | 7.348 |
| 3 | 0.033 | 0.035 | 0.368 | 0.491 | 0.977 | 3.250 | 7.488 |
| 4 | 0.040 | 0.097 | 0.548 | 0.476 | 1.246 | 3.652 | 7.854 |
| Showroom | 0.026 | 0.035 | 0.333 | 0.063 | 0.907 | 3.498 | 7.448 |

The single-layer case issues an indirect dispatch with zero groups. The
timestamp interval still includes command and barrier overhead. Timings
varied substantially between runs, particularly at p95. Reversing the
draw order of the matched two-, three- and four-pane scenes produced
pixel-identical screenshots at view 0 after 32 frames.

See [the renderer notes](../../eng/render/README.md#adaptive-transparency)
for the three-layer limit, weighted overflow and memory use.
