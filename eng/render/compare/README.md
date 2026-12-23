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

What moves in the scene once step 2 is done makes it begin again.

## The numbers

| | |
|---|---|
| **Bias** | The real-time mean less the true one, over the true one. Over 0: too bright. |
| **Error** | How far apart the pixels are on average, over the true mean. In linear light, so what is bright counts most. |
| **FLIP** | How visible the difference is to someone who flips between the pictures as shown (exposed and tone mapped), 0 to 1 (Andersson et al. 2020, 67 pixels a degree). For a part: as if it were alone on the screen. |
| **Worst at** | The middle of the 64 x 64 pixels with the most error. |
| **Noise** | The error that the path tracer's own noise can make. An error near it means nothing. |

Ambient occlusion has its own scale: how much of the surroundings within the effect's radius a surface
sees, 0 to 1, against the same measured with rays. Light from glowing surfaces counts as bounce light
and reflections, as in the engine.
