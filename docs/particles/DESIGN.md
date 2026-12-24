# GPU particles (design)

Status, 2026-12-21: simulation, sort, emitters, files and the domain's registration are built
([`eng/particles`](../../eng/particles/README.md)), and the renderer draws them, lit, in fog and
around glass (`eng/render/sprites.lane`, `eng/render/shaders/sprites`). What waits is in
[section 11](#11-integration-steps-that-wait). Numbers marked *estimate* are arithmetic, not
measurements; measured ones are in [section 12](#12-results).

## 1. Summary

- **An effect is data** (`.lfx`, JSON): one to eight layers (fire, smoke, sparks), each with
  built-in spawn, motion and look settings. Most effects need no code.
- **A particle definition is code**, in the project's material library: a parameter struct and up
  to three functions (`spawn`, `update`, `shade`). A layer names one and overrides its parameters.
- **One shared pool, handed out in pages of 64 slots by the CPU.** The CPU decides every spawn and
  knows every layer's longest life, so it knows when a page is empty again without asking the GPU.
  There is no dead list, no atomic and no readback, slots are the same on every run, and "the pool
  is full" is known at the moment it happens, with the name of the effect.
- **One step kernel, one draw, for every effect.** A page is a workgroup and belongs to one
  layer, so a custom update is a uniform `switch`, as in the fog injection stage. Sprites of all
  effects are sorted together and drawn by one indirect draw.
- **Opacity:** GPU-sorted premultiplied alpha. Froxel injection is an option for large, slow, soft
  smoke. No WBOIT.
- **Glass:** sprites are split at the nearest pane, per pixel: what is behind is drawn before the
  glass, what is in front after it.
- **Visual only:** the game writes emitters and bursts and can read nothing back.

## 2. Authoring

### 2.1 Spawn, update, shade: kept, with two changes

| Function | Runs | Built-in version |
|---|---|---|
| `spawn` | once per new particle | shape (point, sphere, box, disc, cone), speed, spread, inherited velocity, life |
| `update` | once per live particle per tick | gravity, drag, curl noise, wind, collision; size, color and opacity over life, spin, flipbook frame, stretch |
| `shade` | once per covered pixel | texture or soft round sprite × tint, opacity, emission, lighting |

1. **Spawn is part of the step kernel**, not a pass. A page's record says which of its slots are
   born this tick; the kernel initializes those and updates all of them. One dispatch, and a
   particle born partway through a tick is moved for the rest of it.
2. **Custom functions wrap the built-ins, they do not replace the kernel.** A custom `update` gets
   the particle after the built-in motion, so "curl noise plus my vortex" is one line of code.
   A layer turns a built-in off by leaving its setting at 0.

```lane
pub struct Vortex { @range(0.0, 20.0) @label("Pull") pull: f32 = 4.0, @color glow: f32x3 }

pub spmd fn vortex(p: varying material.Particle, i: varying material.ParticleInput,
                   v: uniform Vortex) -> varying material.Particle
{
    var out = p;
    out.velocity -= (p.position - i.emitter) * (v.pull * i.dt);
    return out;
}
```

An update may kill a particle (`life = 0`). It can never lengthen a life past the layer's
maximum: the page is reused when that maximum has passed.

### 2.2 The domain

`material.Domain` has one free value (`reserved`); it becomes `particle`. Definitions use the
existing `describe`, `Schema`, 96-byte payload, slots by name and last-known-good reload.

- **Budget:** 16 definitions, 32 at most (`Budgets.particle`), Standard Particle included.
- **Dispatch:** as the Volume domain does. The library has one step kernel and one shade stage,
  each made from the engine's steps plus a `switch` over its cases (`material.particle`,
  `material.particle_step`; the shade stage's registration comes with the integration).
- **Pipelines:** a fixed 2 (built-in step and draw), 4 with a custom library, whatever the number
  of definitions. `pipelines()` and `worst_case()` count them.

Why the switch is right here, when [PROPOSAL.md §0.3](../materials/PROPOSAL.md#03-where-this-pushes-back-on-the-brief)
refuses it for surfaces:

- *Step kernel:* a page has one layer, so the branch is uniform and runs one case.
- *Shade stage:* opaque surfaces can be drawn grouped by pipeline, because order does not matter.
  Blended sprites from two effects interleave in depth, and one draw cannot change pipeline
  midway. Each case is guarded: `if (any(k == case)) { if (k == case) { ... } }`. A subgroup then
  runs only the cases it contains, usually one or two. The cost that remains is registers: every
  wave reserves those of the hungriest case. **The integration must measure this** with 1, 4 and
  16 definitions. If it is bad, the fallback is a pipeline per definition, sorted only within
  itself, with a layer order set by the artist.

**Hot reload.** A new library makes both pipelines before either is swapped; a failure keeps the
old pair. Live particles stay, since their layout is the engine's. Parameters move by name as for
volumes. A layer whose definition disappears falls back to the built-ins and is reported. Editing
an `.lfx` rewrites its layer rows; live particles take the new motion and look at once and keep
the life they were born with, so nothing restarts.

## 3. Data and the frame

### 3.1 Layout

| Table | Row | Notes |
|---|---:|---|
| motion | 32 B | position, age, velocity, life (0: dead) |
| look | 16 B | color (rgb9e5), opacity, flipbook frame, size, stretch, rotation, one free value (half floats) |
| pages | 24 B | source, layer, first particle's number, slots used, newest births and their tick |
| keys, indices | 2 × 8 B | sort key and slot, double-buffered |
| layers, sources | 392 B, 96 B | what the CPU sends: layers when edited, a source (one running layer) every tick |

64 bytes per particle in all: 8.4 MB at 131,072 and 67 MB at 2^20, the most a pool can have.
A particle's random numbers come from (system seed, emitter seed, its number), so they are not
stored and do not depend on slots, lane count or GPU order.

### 3.2 Pages instead of a dead list

AMD's 2014 design ([slides](https://www.slideshare.net/slideshow/holy-smoke-faster-particle-rendering-using-direct-compute-by-gareth-thomas/35656271))
keeps a GPU dead list and an alive list, filled with atomics. That packs slots tightly, but the
slot a particle gets depends on GPU timing, the CPU learns about a full pool frames later, and one
workgroup mixes effects.

Here the CPU appends an emitter's births to its open page and takes a free page when that is full.
A page returns to the free list once its last birth plus the layer's longest life has passed.

- **Cost:** holes. Occupancy is about mean life over longest life, and an emitter with 10 live
  particles holds 64 slots. 1,000 torches of 45 particles need about 2,000 pages, 8 MB.
- **CPU work** is per page and per emitter, never per particle: one 28-byte update per page with
  births.
- **Pool full:** births that find no page are dropped, newest first, counted per effect in that
  call (`dropped`, `full_text`), and shown in the editor's status bar and log, the player's
  console and `game_state`. Later: priorities, so a torch cannot starve an explosion.

### 3.3 Passes

```
tick (0 to 4 per frame)   apply_pages  compute  changed page records -> pages
                          step         compute  one workgroup per page: births, motion, look
frame                     cull         compute  alive, in the frustum, over a pixel -> key; count per page
                          scan         compute  offsets, live count, dispatch and draw arguments
                          pack         compute  compact keys and slots, in slot order
                          sort x 2     compute  count, scan, scatter: indirect
                          draw         graphics one indirect draw, 6 vertices per sprite
```

The step is dispatched over the pages the CPU has in use, a number it knows. Everything after
`scan` depends on the live count and is indirect. Compaction uses prefix sums, as object culling
does, so the draw list has one possible order.

### 3.4 Time

- **Fixed ticks of 1/60 s**, at most 4 a frame; time beyond that is dropped and counted (`late`).
  Render-rate simulation is simpler, but an effect would look different at 30 and 165 Hz, and a
  tool could not ask for "the same effect at 0.4 s" twice.
- **Drawing moves each sprite forward** by velocity × the time since the last tick, so motion is
  smooth at any rate with no stored previous position. Bounces can overshoot by one tick; the
  depth test hides that.
- **Births are spread over the tick** and along the emitter's path, so a fast rocket leaves a line
  and not beads. A burst appears at the next tick, at most 17 ms later.
- **Pause:** no ticks, drawing goes on. **Single step:** the ticks that fit the game's step.
  **Play, Stop and restart:** `reset`, all pages free, tick 0, the scene's seed.
- **Off screen:** simulation goes on (it is cheap and the camera may turn); sprites are culled one
  by one. Later: a layer's `max_distance`, past which it stops spawning, and `warmup`, ticks run
  at the start for effects that must already be going when first seen.

## 4. Opacity

### 4.1 The choice

**Sorted premultiplied alpha** (`src = one`, `dst = one_minus_src_alpha`). Opacity 0 with color is
additive, so fire and smoke share one blend state, one sort and one draw. This agrees with the
starting recommendation. What the sources add:

| Option | For | Against |
|---|---|---|
| Sorted premultiplied | right for any color and opacity; fire inside smoke works | a sort; sprites that swap order pop |
| WBOIT | no sort and [no popping](https://casual-effects.blogspot.com/2014/03/weighted-blended-order-independent.html), and its authors do name smoke as a use | see below |
| Froxel injection | real shadows, scattering and glass order for free | coarse, trails, see 4.3 |
| Per-tile compute (AMD) | 35K sprites: 27.3 ms rasterized, 6.2 ms tiled, on an R9 290X filled with smoke | its own rasterizer, no hardware derivatives; a later option behind the same sort |

WBOIT is not dismissed by its authors for particles, so the case against it is about our content:

- Its result is a weighted average of the layers. The weight must be tuned to a depth range, and
  the author states that it gives [less distinction between layers close in depth](http://casual-effects.blogspot.com/2015/03/implemented-weighted-blended-order.html).
  A bright core inside dark smoke is exactly close layers with very different colors: it goes gray.
- The curves are tuned for opacity of about 0.2 to 0.9. Neither post covers emissive layers of
  opacity 0, which are half of all effects.
- It does not save much here: see the sort's measured cost in section 12.

(The JCGT paper itself could not be fetched; this rests on its author's two posts.)

### 4.2 Sort

A least-significant-digit radix sort of **16-bit keys, 8 bits at a time: two rounds**. General
sorts such as [FidelityFX](https://gpuopen.com/fidelityfx-parallel-sort/) do eight rounds of 4 bits
for 32-bit keys. The key is the top bits of the depth as a float, which are nearly its logarithm and
the same on every device: 4,096 steps in each octave from 6.25 cm to 4,096 m, at most 0.025% of the
distance, 2.5 mm at 10 m, far below what a flat sprite's depth means. The sort is stable and its
input is in slot order, so equal keys keep their order and never flicker.
[Onesweep](https://arxiv.org/abs/2206.01784) makes fewer memory passes, but its workgroups wait
for each other, which Vulkan does not promise will finish. Count, scan and scatter is safe.

**Popping.** Two overlapping sprites swap when their centers cross in depth, and the pixel jumps by
at most `a1 * a2 * |c1 - c2|`: 0.01 at opacity 0.1, 0.25 at 0.5 between black and white. Soft smoke
of many faint sprites hides it; a few dense ones do not. No sort of flat sprites fixes this. The
mitigations are more, fainter sprites, soft depth fades, and froxel injection for the large ones.

### 4.3 Froxel injection, per layer

[Frostbite](https://www.slideshare.net/DICEStudio/physically-based-and-unified-volumetric-rendering-in-frostbite)
adds particle extinction to the volume with integer atomics and normalizes by covered volume so
that no density is lost. It costs them 0.03 to 0.25 ms per 1,000 particles in a 32^3 volume on
PS4, and they list trails from animated media and moving lights as unsolved. In this engine:

- **Resolution.** 8-pixel tiles and 64 logarithmic slices to 64 m. At 10 m a froxel is about
  9 cm wide but **0.74 m deep** (0.2 m at 2 m, 3.3 m at 48 m). Anything thinner blinks between
  slices as it moves.
- **History.** Each frame keeps 0.875 and reprojects only the camera. Light takes 17 frames,
  0.29 s at 60 Hz, to fall to 10%: smoke at 5 m/s would drag a 1.4 m trail.

So a layer can set `"render": "volume"`, meant for a radius over about 0.5 m and a speed under
about 1 m/s; the loader warns outside that. Such a layer is not sorted or drawn as sprites. The
medium is lit, shadowed, and seen through glass by the fog itself. Sparks, fire and fast smoke
never go there.

### 4.4 Half resolution

Fill, not simulation, is what big smoke costs, and it falls to about a quarter at half resolution.
The known price is blocky edges and lost detail
([GPU Gems 3, ch. 23](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-23-high-speed-screen-particles)).
That chapter could not mix additive and blended sprites in one offscreen target. Premultiplied
output can: accumulate color, and multiply transmittance in alpha.

Choice: a quality setting for the whole sprite layer, full at High and Ultra, half at Medium and
Low, with the nearest of four depths kept and a depth-aware upsample. It is not a per-effect
choice, because two resolutions cannot be sorted together.

### 4.5 What a prototype has to measure

1. Sort and simulation at 10k, 100k and 1M (done here, section 12).
2. Fill: full against half resolution, 1080p and 4K, with smoke filling the screen.
3. The shade switch with 1, 4 and 16 definitions.
4. Sorted against WBOIT, side by side on fire in smoke, with the mean error against a 32-bit sort
   and per-pixel reference.
5. Volume layers: injection cost, and trails at 0.5, 1 and 5 m/s.

## 5. Glass

[Adaptive transparency](../../eng/render/README.md#adaptive-transparency) counts glass layers per
pixel after fog, copies the HDR behind them (`classify`), shades up to three into a buffer (more
are averaged), and resolves them over HDR, before bloom.

**Rule: a sprite's pixel is behind the glass if it is farther than the nearest pane there.**

```
fog_apply -> OIT count -> particles behind -> OIT classify, shade, resolve -> particles in front -> bloom
```

- The glass then tints, reflects over and (later) refracts what is behind it, and sprites in front
  cover it. With one pane this is exact, per pixel, also for a sprite that crosses the pane.
- **The nearest pane's depth** is a second R32F target of the count pass, with `max` blending
  (reverse Z). `particle_pane` copies it to a depth buffer of the sprites' size, and the depth test
  splits the two draws. Sprites behind are in HDR before `classify` copies it.
- **Cost without glass:** none, one draw. **With glass:** the sorted list is drawn twice, but the
  hardware drops whole tiles with no pane. A `discard` in the shader gave the same picture and made
  the draw behind cost 1,350 us where it now costs 134 (1,000 smoke sprites, 1080p).
- **Wrong case:** smoke between two panes counts as behind both, so the far pane draws over it.
  Fixing it means putting sprites in the per-pixel lists, which hold three layers: smoke would
  overflow them at once. A volume layer is right there.

## 6. Lighting and the depth buffer

- **Lights: per vertex by default.** Four corners read the ambient probe, one sun cascade tap and
  the cluster's lights with a phase function instead of a normal. Smoke has no surface, and per
  pixel the cost would be lights × overdraw. A layer can ask for `"lighting": "pixel"` (with a
  normal) or `"none"`. idTech's
  [light atlas](https://www.slideshare.net/slideshow/siggraph2016-the-devil-is-in-the-details-idtech-666/64714659)
  is the later step for very large sprites.
- **Fog:** the integrated volume, read per vertex and applied per pixel, as Frostbite does.
- **Soft intersections:** opacity × `saturate((scene depth - sprite depth) / soften)`, also faded
  near the camera. The scene's depth is sampled, not tested; the depth test is the glass's (section 5).
- **Collision** (`"collide": true`): `step` runs before the G-buffer, so the depth image still holds
  the last frame, and the tick's header carries its index and that frame's matrices, jitter included
  (`data.Screen`). A particle that ends a tick behind the pixel it is on reads the four around it.
  Their positions, from the neighbour nearer in depth each way, give the surface's plane, and it bounces
  if its way crossed that plane from the front.
  - **The plane test replaces a thickness.** What passes behind a pillar, or was behind it all along,
    did not cross its plane, so it goes on. 10 cm of slack (`SKIN`) keeps what rests on a surface
    from sinking when the surface moves or curves.
  - **Normals come from depth,** not the G-buffer: those have normal maps in them.
  - **Only what the camera saw collides.** Off the screen, behind a thing, and in the frame after a
    camera cut particles fall on; what falls through a floor out of view stays gone. `"plane"` is a height that
    always works, and a layer can have both.
- **Pre-exposure:** the HDR image is exposed already (`eng/render/exposure.lane`). Sprites multiply their emission, in nits, by `LightingHeader.exposure.x`, and light rows by `.y`. A layer's `nits` says how bright its unlit part is; 0, the default, is as
  bright as an unlit surface at any exposure, so a fire looks the same by day and by night.
- **Bloom, exposure, tone mapping:** sprites write linear HDR before bloom, so sparks bloom.
- **Anti-aliasing:** sprites write no motion vectors at first; SMAA T2x averages two frames, so a
  fast spark shows a faint double. The velocity is known (previous = position - velocity × dt), so
  writing it where opacity is over 0.5 is a small addition if it is seen.

## 7. Game, scene and files

- **Never read back.** `game.Particles` has only commands. Particles are left out of digests and
  recordings, so replays stay exact whether they are on, off or full.
- **Game** (`eng/game/particles.lane`, `Game.bind_particles`): `find_effect(p,
  "assets/effects/hit.lfx")`, `burst(p, fx, position, direction)`, `start_effect(...) -> handle`,
  `move_effect(p, handle, at)`, `stop_effect`, and `start_particles(p, entity)` for a scene's
  emitter. Like `game.Audio`: null is a host that draws nothing, and a missing file is reported once.
- **Scene** (`eng/scene/emitter.lane`): an emitter component: effect, autoplay, size, seed, tint.
- **Host** (`game.ParticleHost`): one for the editor and the player, so an effect looks the same in
  both. While editing, effects that end start again after 0.75 s, and the selected entity's emitter
  runs even without autoplay. A changed `.lfx` or texture is read again at once; one that no longer
  reads keeps its last good version running.
- **`.lfx`:** JSON, version 1, layers with the members of section 2.1, all optional. A wrong type,
  an unknown shape or a range out of order is refused with the member's name.

## 8. Quality

| | Low | Medium | High | Ultra |
|---|---:|---:|---:|---:|
| `particle_budget` | 32,768 | 65,536 | 131,072 | 262,144 |
| `particle_half` | on | on | off | off |
| `particle_ambient`: births of layers around the camera | 0.35 | 0.6 | 1 | 1.5 |
| Volume layers (later) | sprites | on | on | on |

By the engine's rule the scene says what an effect is; quality only limits it. A lower budget drops
births when it is reached and says so.

## 9. Tools for agents

- `write_effect` (path, layers; errors name the member), `list_effects`.
- **`preview_effect`**: one PNG with the effect at several times (default 8, evenly spaced) from
  one fixed camera framed on its bounds, each cell labeled with its time and live count. Fixed
  ticks make it repeatable. The reply has the live counts, the pool slots taken, dropped births and
  the bounds. It is drawn by a renderer of its own on a thread, so the editor's frames go on. The
  floor is checkered: dark smoke, pale smoke and sparks each need a different background.
- `game_state` has `particles`: slots, budget, dropped by effect, late ticks. The living are not
  there: only the GPU knows them.
- `set_component` with `"particles"` puts an effect on an entity.

## 9b. Flames

A flame from a flipbook is few sprites, each standing where it was born and playing the sheet from a
frame of its own. What that needed, all per layer:

- **A place that is kept** (`hold`): the row of its emitter gives the particle its place each tick,
  through the emitter's turns; its velocity is only a direction. Drag pulls it toward the air's
  movement past it, so what is carried trails, with no other state.
- **An aim** (`align`, `width`, `pivot`): the picture's up is the velocity in the view, or the
  particle's rotation, about a point of the picture. One function (`shaders/quad`) places the
  corners for the vertex stages and the cull.
- **A color from the effect** (`ramp`): the sheet is heat and cover, and three colors read the heat.
- **A strength** (`Placement.strength`): births, opacity and size follow one number a game sets.

## 10. Scope

First version: camera-facing sprites, velocity-stretched sparks, flipbooks, soft intersections,
scene lighting and fog, plane and depth collision. Later, and what must not block it:

- **Mesh particles:** the sorted list is slots, not vertices; opaque ones can append `Object` rows.
- **Ribbons:** numbers are consecutive within an emitter, so a trail's order is known without
  links.
- **Sub-emitters and GPU events:** need births the CPU did not decide. The CPU would reserve pages
  for the most a parent can cause; the event buffer fills them. The page record already separates
  "slots reserved" from "slots born".

## 11. Integration steps that wait

Built: the passes and resources (`frame.lane`), the sprite stages with lighting, fog, soft depth and
flipbooks, half size, glass, the quality fields, the profiler's group; and the component, the game
API, `.lfx` files with their textures as assets, the editor, the player and its packages, and the
tools of section 9. Left, in order:

1. (Built: the editor for a layer's members, `editor/viewers/effect.lane`.)
2. `eng/material`: the library's shade stage (`particle_stages`), whose inputs are already in
   `particle.lane`, and `bind_definition` after a library reload. Until then a layer that names a
   `"material"` runs as the Standard Particle, and the host says so. Retire a replaced step pipeline
   (`set_step` returns it) as `retire_pipeline` does.
3. `eng/render/shaders/fog`: read the injected density in `global_medium`, for volume layers, and
   `"render": "volume"` in `.lfx`.
4. Motion vectors, if a double is seen.
5. Measure section 4.5, items 3 to 5.

## 12. Results

`samples/particles --bench`, Radeon RX 7900 XTX, desktop in use. Sixteen emitters, two-second lives,
so births and deaths every tick; every particle alive and in view, the most a sort can get. One
tick, one view and one full sort a frame. Medians of 1,600 frames after 200 of warm-up, in
microseconds; the range is over three runs.

| Alive | Step | Step, curl noise | Cull, scan, pack | Sort | Sum | With curl | CPU |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10,000 | 4.5 | 4.8 | 5.6 | 48 | 58 | 59 | 11 to 21 |
| 100,000 | 9.1 to 9.2 | 12.3 to 12.4 | 9.5 to 9.6 | 54 | 73 | 76 | 12 to 19 |
| 1,000,000 | 45 to 46 | 74 | 45 | 101 to 106 | 196 | 222 | 21 to 22 |

- **Sum** adds the medians. The bench also prints the median of whole frames: the same at 10k and
  100k, but 246 to 281 at 1M, because about one frame in twenty waits 0.8 to 2 ms
  somewhere in the middle: other programs' GPU work, most likely (not traced).
- **The sort is mostly a fixed 48 us**, whatever the count: six passes with a barrier each, two of
  which sum a 256 x 256 table that small counts leave nearly empty. Particles add about 0.055 us per
  1,000. Dispatching the sum over the blocks in use is the first thing to try if it matters.
- **Against the alternatives:** at High's budget (131,072) the whole system costs under 0.1 ms before
  drawing, so the sort is no reason to prefer WBOIT.
- **CPU** is `begin_frame` and `record` for a frame, 16 emitters; it never touches a particle.
- **Memory:** 9.8 MiB for 106,112 slots and 91.5 MiB for 1,033,408. That is 92 to 97 bytes a slot:
  64 of particle and sort data, and the upload buffer, which here has 16 frame slots (a renderer
  has two or three).

After each run the bench reads the last list back: keys ascending, equal keys in slot order, and each
living particle in it exactly once. All were right. Validation and synchronization validation gave no
messages, in the bench and in three effects drawn with the sample's own stages.

Tests (`lane test eng/particles`) run at 4, 8, 16 and 64 lanes, natively (bit for bit), and on the
GPU at 32 and 64. A definition's `update` runs there through a kernel written as a library's would
be; `set_step`, which loads such a kernel as a pipeline, has only been type-checked.

### Drawing in the frame

`samples/particles --fill`, Radeon RX 7900 XTX, 1080p and 4K, High, the user's desktop and an
editor running. Sprites stand still in a box before the camera, lit by the sun, the sky and one shadowed
light. Smoke is 2.5 m wide, so it covers the screen many times over; the rest is 4 cm. Medians of
200 frames, in microseconds, of the passes that draw (not of the simulation and sort, under 85).

| Alive | 1080p full | 1080p half | 4K full | 4K half |
|---:|---:|---:|---:|---:|
| none | 1 | 8 | 433 | 506 |
| 200 smoke | 184 | 83 | 1,121 | 812 |
| 1,000 smoke | 875 | 263 | 4,013 | 1,520 |
| 10,000 sparks | 30 | 52 | 568 | 651 |
| 100,000 sparks | 245 | 236 | 887 | 906 |
| 100,000 lit dust | 256 | 254 | 783 | 926 |

- **Fill is the cost,** as expected: smoke filling the screen takes 0.9 ms at 1080p, more than
  100,000 sparks simulated, sorted and drawn. Half size makes it about 3.3 times cheaper. For small
  sprites it saves nothing: the depth and the blend cost what the pixels save.
- **Where the 0.9 ms go** (variants of the stage, 1,000 smoke): the sprites cover 156 million pixels,
  75 layers over each one of the screen. Writing a constant color to them takes 0.45 ms, blending it
  0.67, reading the scene's depth for the soft edge 0.2 more. An RGBA16F target costs the same, and
  so does unlit smoke, since light is per vertex.
- **Code for textures in the stage costs even when no sprite has one:** the first version, with
  derivatives and the flipbook's arithmetic per pixel, took 1.74 ms. With both done per vertex it takes
  1.29, and a stage without texture code 0.88: that one is used while no effect has a texture.
- **Budgets stay** as in section 8: they bound the simulation and the sparks, which are cheap. They
  do not bound smoke. An effect's own sizes and rates do, and quality's half size.
- **Bouncing off the scene** costs 4 us: 100,000 sparks on the ground, a step of 17 us instead of 13
  (measured later, 1080p, `--fill`).
- **A pane in view** adds 15 us at 1080p (44 at 4K), and what is drawn behind it: 13 to 134 us at
  1080p in the cases above.
- The table is of the scene without glass. **At 4K most rows hold 400 to 540 us that are not the
  sprites':** with nothing alive the first pass after the lighting shows them too, and with glass
  in view the glass count does. What it waits for was not traced.

Full size with and without the hardware split is the same picture, to the bit. Validation and
synchronization validation gave no messages in the scene at Low, Medium and High, with fog, without glass, at 4K,
in a window, and while systems and sizes changed.
