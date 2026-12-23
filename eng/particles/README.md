# eng.particles

GPU particles: effects from files, emitters and bursts, simulation, and the far-to-near list a draw
needs. The renderer draws them in the lit frame ([eng.render](../render/README.md#particles)). Design, choices and measurements:
[docs/particles/DESIGN.md](../../docs/particles/DESIGN.md).

```lane
var s = particles.create(&arena, { particles = 131072, .. });
let fx = particles.add_effect(&s, &effect);                    // read_lfx's, or built in code
let torch = particles.start(&s, fx, particles.at(position));   // until stop, kill or its durations end
particles.burst(&s, fx, particles.at(hit));                    // once
particles.move(&s, torch, particles.at(there));                // births follow the way between

render.set_particles(&r, &s);                                  // once; then in each frame
render.step_particles(&r, seconds);                            // fixed 1/60 s ticks, at most 4
```

Without the renderer:

```lane
let ticks = particles.begin_frame(&s, seconds);
particles.record(&g, &s, cmd, slot, ticks, view, { .. });      // barriers included
gpu.draw_indirect(dev, cmd, particles.draw_args(&g), 1, 16);   // six vertices a sprite
```

| | File |
|---|---|
| Effects, emitters, the pool's pages, ticks, `Stats` | `particles.lane` |
| `.lfx` files: `read_lfx`, `bind_definition` | `file.lane` (the format is at its top) |
| Writing one again, and a layer's keys over life, for editors: `write_lfx`, `key_at`, `set_keys` | `write.lane` |
| Buffers, pipelines, `record` | `gpu.lane` |
| How long an effect runs, and where its particles go (for pictures of it) | `measure.lane` |
| Tables shared with the GPU | `data/data.lane` |
| The step, in parts a library's kernel shares | `shaders/sim/sim.lane` |
| Cull, pack and the radix sort | `shaders/sort/sort.lane` |
| Where a sprite's corners are, for every stage that draws them | `shaders/quad/quad.lane` |

## Rules

- **The CPU decides births and never reads a particle.** A page is 64 slots of one running layer. It
  is free again once its last birth plus the layer's longest life has passed.
- **A full pool drops the newest births** and says so: `Stats.dropped`, `dropped_last`,
  `effect_dropped`, and `full_text` for a status line. Emitters without a free source row are
  `Stats.refused`; ticks a long frame skipped are `Stats.late`.
- **Repeatable.** A particle's random numbers come from the system's seed, its emitter's and its
  number, never its slot. After `reset` the same calls give the same particles. A layer with
  `"collide"` is not: it also depends on the camera and the frame rate.
- **`"collide": true` bounces off what the last frame showed** (`record_step`'s `screen`, which the
  renderer fills). Nothing off the screen or behind something collides; `"plane"` is a height that
  always does, and a layer can have both. Without a renderer (`record`, `--sheet`, `--bench`)
  only the plane works.
- **Visual only.** Nothing here may feed the game: GPUs may differ in the last bits.
- **Pause** by not calling `begin_frame`: `record` with 0 ticks still culls and sorts for the camera.

- **The GPU's buffers grow with what is alive.** `create_gpu` makes room for `slots` particles, and `record_step` twice
  that when births need it, with a copy in the same commands: no wait, and the same picture as a full pool from the
  start. The renderer begins with 4096 (2.5 MB with its tables and uploads; Ultra's whole pool is 19). It does not shrink.
- **A budget below the pool** (`set_budget`, quality's `particle_budget`) stops births at that many
  slots; what lives already lives on.

## Flames, and what else stands on something

A flame from a flipbook is a few sprites that stay where they are, each playing the sheet from a
frame of its own, fading in and out over one another:

```json
{ "name": "Flame", "rate": 1.3, "burst": 2, "life": [1.8, 2.8],
  "hold": true, "speed": 0.7, "gravity": [0, 5, 0], "drag": 6,
  "size": [0.44, 0.54], "width": 0.5, "pivot": -0.92, "align": "velocity",
  "texture": "assets/fire_16x4.png", "flipbook": { "frames": 64, "columns": 16, "fps": 30, "random": true } }
```

- `"width"`: over the height, which is `"size"`: a sheet of 2048 x 1024 with 16 x 4 frames has frames
  twice as high as wide, so 0.5. `"pivot": -1` puts the picture's lower edge at the particle.
- `"align": "velocity"`: the picture's up is the particle's velocity as the camera sees it.
- `"hold": true`: the particle keeps its place on the emitter, through its turns too, and its velocity
  only aims it. `"gravity"` lifts it, and `"drag"` pulls it to the air's movement past it, so a carried
  torch leans back and a blade's fire trails its swing. Without gravity and drag it is stiff.
- `"ramp"`: three colors for the dark, middle and bright parts of a gray sheet, so one sheet of heat
  is a torch's orange here and a spell's violet there. The alpha is the cover, as always.
- `Placement.strength` (an emitter's Strength) turns a running effect down: 0 is out, 1 all of it, and
  up to 2 it flares.

## Custom updates

A library's kernel has the built-in's parameters and body with a switch in it, registered with
`material.particle_step` and swapped in by `set_step`. `library_step` in `tests.lane` is a whole one:

```lane
let at = sim.start(h, l, s, page, motion, looks, global_id.x, local_id.x);
var p = sim.look(l, s, sim.move(h, l, at.particle, at.input), at.input);
switch (l.definition)
{
    case 1: { p = vortex(p, at.input, sim.params(Vortex, layers, s.layer)); }
    default: {}
}
sim.finish(p, at.live, motion, looks, global_id.x);
```

An update may end a life (`life = 0`) but not lengthen one: the page goes when its time is up.

## In scenes and games

A scene entity runs an effect with a [particle emitter](../scene/README.md#particle-emitters), a
game with [`game.burst` and `game.start_effect`](../game/README.md#particles); both take `.lfx`
files of the project. `samples/project/scenes/effects.lscene` has three.

## Looking and measuring

```powershell
lane build --target particles
lane-out\particles\particles.exe --sheet samples\particles\effects\explosion.lfx sheet.png
lane-out\particles\particles.exe --bench
lane-out\particles\particles.exe
lane-out\particles\particles.exe --shot yard.png --time 5.2 --day --quality medium
lane-out\particles\particles.exe --fill
```

Without an option it opens a lit yard with a campfire, a fountain cut by a pane of glass and an
explosion every three seconds. `--shot` draws one frame of it, and `--fill` measures drawing.

`--sheet` draws eight moments of an effect in one image (`--seconds`, `--distance`, `--height`,
`--moving`) with plain round sprites: no textures, lighting or depth.

`lane test eng/particles`, also with `--native` and `--gpu`.
