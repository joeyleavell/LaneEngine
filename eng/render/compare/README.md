# eng.render.compare

How far the real-time frame is from the light that would really be there, by the
[path tracer](../shaders/path/README.md): numbers, and pictures of where.

In the editor: **View Mode**, **Error of Real Time**. Its menu picks the picture (side by side, too bright
or too dark, visible difference) and the light (all, direct, diffuse bounce, reflections, ambient
occlusion). For tools: `compare_to_truth`. Over fixed views of a project, into a table:

```powershell
.\lane-out\editor\editor.exe samples\sponza\Sponza.lproject --commands tools\truth\sponza.jsonl --exit-after-commands --no-remote
```

## What it does

1. The real-time frame runs without fog, glass, particles, bloom, lens effects and anti-aliasing
   for `settle` frames, so that its histories fill.
2. `frames` of it are averaged and taken apart (`shaders/live.lane`): light from around and
   reflections are made again from what the lighting passes read, and direct light is the rest.
3. The path tracer makes the same picture, through the pixels' middles, with the same parts, until it
   has `samples`.
4. Both are compared where they show the same lit surface: not in the sky, at silhouettes (more than 2%
   apart in depth), on unlit surfaces or on those with their own shader.

Far terrain is coarser in the path tracer than drawn: where their depths are more than 2% apart it is left
out like a silhouette (`edges_percent` says how much).

What moves in the scene once step 2 is done makes it begin again.

## The numbers

| | |
|---|---|
| **Bias** | The real-time mean less the true one, over the true one. Over 0: too bright. |
| **Error** | How far apart the pixels are on average, over the true mean. In linear light, so what is bright counts most. |
| **Error, of all light** | The same over the mean of all light: what this part does to the whole picture. |
| **FLIP** | How visible the difference is to someone who flips between the pictures as shown (exposed and tone mapped), 0 to 1 (Andersson et al. 2020, 67 pixels a degree). For a part: as if it were alone on the screen. |
| **Worst at** | The middle of the 64 x 64 pixels with the most error. |
| **Noise** | The error that the path tracer's own noise can make, at most: worked out as if its samples were independent, while they are spread evenly and do better. An error below it may mean nothing. |

Ambient occlusion has its own scale: how much of the surroundings within the effect's radius a surface
sees, 0 to 1, against the same measured with rays. Light from glowing surfaces counts as bounce light
and reflections, as in the engine.

## The first table

Means over five fixed views a scene, 2026-12-22, quality High, 1024 samples: bias / error, each over the true
light of that part. Every view is in [tools/truth/results.md](../../../tools/truth/results.md).

| Scene (5 views each) | All light | FLIP | Direct and shadows | Diffuse bounce | Reflections | Ambient occlusion |
|---|---:|---:|---:|---:|---:|---:|
| Sponza night, as it ships (no GI, no reflections) | -16% / 18% | 0.103 | +1% / 6% | -98% / 98% | -98% / 98% | +5% / 16% |
| Breach, as it ships (no GI, no reflections) | -8% / 12% | 0.047 | +2% / 4% | -68% / 75% | -78% / 82% | +1% / 8% |
| Light Lab, as it ships (screen GI and reflections) | -23% / 27% | 0.175 | -6% / 16% | -78% / 78% | -60% / 65% | +0% / 9% |
| Sponza night, voxel GI and screen reflections | -4% / 9% | 0.051 | +1% / 6% | -26% / 38% | -38% / 49% | +5% / 16% |
| Breach, the same | +3% / 11% | 0.040 | +2% / 4% | +32% / 77% | -15% / 67% | +1% / 8% |
| Light Lab, the same | +7% / 27% | 0.162 | -6% / 16% | +80% / 97% | -28% / 55% | +0% / 9% |
| Sponza day, voxel GI and screen reflections | -14% / 24% | 0.044 | +7% / 14% | -46% / 54% | -54% / 64% | +5% / 16% |
| Light Lab, voxel GI and ray-traced reflections | +11% / 26% | 0.153 | -6% / 16% | +80% / 97% | -0% / 44% | +0% / 9% |

Where the frame is furthest off:

1. **Bounce light that is not there.** Sponza and Breach ship with GI off, and on average 16% and 8% of all their
   light is missing. That is most of what is wrong with them.
2. **Voxel GI near glowing surfaces and lamps is far too bright**: 1.6 to 2 times the truth in Light Lab, 2.3 times
   on Breach's yard under its lamp.
3. **Voxel GI is too dark where light has to travel**: 26% on average in Sponza at night, 46% by day, and 75% in the
   side aisle by day, whose light all comes off the sunlit floor outside.
4. **Screen reflections** lose what is off the screen: 15 to 54% too dark by scene. Rays bring the mean right in
   Light Lab, but pixels are still 44% off: what is reflected is lit by the same voxel GI.
5. **Direct light and shadows** are the closest: within 2% on average in Sponza at night and Breach. Sun
   shadows' edges are too bright by day (7%, and 28% in the side aisle, where little other direct light is), lamps
   leak along ledges and folds of cloth, and Light Lab's 6% are highlights on balls (see below).
6. **Ambient occlusion** is right on average but for Sponza from above, 22% too open.

## Memory

While a comparison is on it holds 112 bytes a pixel, and the path tracer 48 more than usual to keep the parts:
394 + 297 MiB at 2560 x 1440, and the scene for ray queries. Off, all of it is freed.

## What to know when reading them

- **Reflections of bounce light are only as good as `live.lane`'s copy of the passes.** An effect that
  adds light from around must be added there, or its light counts as direct.
- **Specular anti-aliasing counts as error.** The G-buffer makes shiny surfaces rougher where their normals
  turn within a pixel (`deferred/gbuffer.lane`), which spreads highlights on small balls: too dark in their
  middle, too bright around it. A few such pixels are so bright that they weigh on the mean (Light Lab's low
  view: 30% too dark) though no one sees it (FLIP 0.006).
- **The sky's diffuse light is 4% too bright on every rough surface.** The frame gives it all to the
  diffuse color; the truth, and the frame's own direct light, first take what Fresnel reflects.
