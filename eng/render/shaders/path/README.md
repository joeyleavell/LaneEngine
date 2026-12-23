# eng.render.shaders.path

The light that would really be there, for measuring the real-time effects by: a path tracer over
the [scene for ray queries](../../ray_scene/README.md). A path per pixel and frame, all of them
averaged until something moves. It takes the lit image's place in the frame (`frame.Config.path`),
so exposure, bloom, tone mapping, the debug views and the UI go on as they are.

```
render.set_path_tracing(&r, { on = true });                  // from the next frame on
render.set_path_tracing(&r, { on = true, samples = 1024, bounces = 4 });   // stop at 1024
render.path_samples(&r);                                     // how many each pixel has
render.path_problem(&r);                                     // why there is none, or ""
```

In the editor: **View Mode**, **Path Traced** (the button counts the samples). For tools:
`path_trace`. In the sample: `sponza.exe --path [--bounces N] [--samples N]`. How far the real-time
frame is from it: [eng.render.compare](../../compare/README.md).

## What it shares with the real-time frame

Materials, the BRDF (`deferred.lobes`), the lights' falloff and cones, the sun and its clouds' shadows,
the sky, the environment and the exposure are the same functions and the same tables. So a difference
between the two pictures is a difference in how light gets there, not in what a surface or a lamp is.

## How a pixel gets its light

1. **`start_paths`**, a group per 8 x 8 pixels: a ray through the pixel (its middle, or anywhere in it
   for anti-aliasing), the surface, a ray to the sun and one to a lamp or a glowing surface.
2. The surface says where the path goes on: by the normals of its glossy lobe that the eye sees, or by
   the cosine. Paths that bring little end here (Russian roulette) and the others count for them. In
   Sponza more than half end. Those that go on are written close together (`Walk`), so that every GPU
   lane of the next step has one to follow.
3. **`follow_paths`**: the rest of each, up to `bounces` turns, with a ray to one light at each.
4. `join` and `add` keep the running mean in nits, so that a new exposure needs no new picture.

- **Sun and glowing surfaces** have a size, so a bounce can run into them too. Both ways of finding them
  are weighed by how likely each was (multiple importance sampling, balance heuristic).
- **Many lights** (`lists.lane`): lamps are sorted once a picture into cells of 4 m, each with 64 slots
  shared out by how much light its lamps bring there. Lamps that reach very far are in a list of
  their own. A surface draws a few from both and keeps one, by what it would give (resampled
  importance sampling). A ray to a lamp that would show little is traced only sometimes and then counts
  for the others.
- **Numbers**: Owen-scrambled (0, 2)-sequences over the samples, shifted per pixel by blue noise, so
  the first frames look like fine grain.
- Nothing is clamped.

## What it does not cover

- **Terrain** is not in the scene for ray queries yet: rays go through the ground.
- Fog, glass, particles, depth of field, motion blur and the custom post passes are not drawn.
- Surfaces with a [shader of their own](../../../material/README.md) are lit with the material's plain
  base color, roughness and metalness.
- Occlusion maps of materials are ignored: the rays find what is in the way themselves, but not
  what is only painted.
- Paths end after `bounces` turns (8, at most 24), which leaves out a little in white rooms.
- An environment picture with a small bright sun in it is found by chance only, so it is noisy.
- Moving clouds are averaged over the time that passes.
- It traces the finest level of detail; the frame may draw a coarser one.

## What it costs

Sponza at 2560 x 1440 on an RX 7900 XTX, GPU time per frame with one path per pixel, medians. The budget is
8 ms for the whole frame at 4 bounces.

| View | Bounces | Path tracer | Whole frame | 95% of frames under |
|---|---:|---:|---:|---:|
| 0, 160 lamps | 4 | 7.1 ms | 7.7 ms | 8.1 ms |
| 0, 160 lamps | 0 | 4.0 ms | 4.6 ms | 4.9 ms |
| 1, 160 lamps | 4 | 6.9 ms | 7.3 ms | 7.7 ms |
| 0, day | 4 | 4.9 ms | 5.5 ms | 5.8 ms |

It holds 128 MiB at that size, most of it a quarter picture's worth of paths (`BANDS`; the whole picture
at once is 0.3 ms faster and holds 318 MiB), and the scene for ray queries besides. Off, nothing of it
exists: no pass, no buffer, no pipeline.

## Is it right?

`eng/render/path_tests` compares pictures with answers worked out without a ray: a surface under an
even sky, under a sharp and a soft sun, under 160 lamps and under a glowing panel, for four materials,
and the inside of a glowing ball, where light goes round until it settles. The largest
difference is 0.24% (a soft sun in a shiny metal), and most are under 0.1%.
