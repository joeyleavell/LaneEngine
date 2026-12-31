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

See the [sample review guide](samples/README.md) for side-by-side feature checks, motion tests and GPU benchmarks.

## Landscapes

`samples/outdoor` is a 4 x 4 km valley with hills, cliffs, a meadow and a path, to walk through.
[eng.terrain](eng/terrain/README.md) holds the land, for drawing, collision, the editor and tools, and
[eng.plants](eng/plants/README.md) the trees that stand on it, [eng.water](eng/water/README.md) its rivers,
lakes and bays.

## VR

[eng.xr](eng/xr/README.md) shows a scene in a headset through OpenXR; `samples/vr` walks through
one, with hands that pick things up and throw them.

## Sound

[eng.audio](eng/audio/README.md) mixes 256 voices (3D: distance, pan, cones, Doppler) through
WASAPI; [eng.synth](eng/synth/README.md) makes sound effects and songs from Lane recipes,
baked to `.wav` by the asset database; games play them through `game.Audio` and scenes
place them with sound emitters ([eng.game](eng/game/README.md#sound),
[eng.scene](eng/scene/README.md#sound-emitters)). [samples/sound](samples/sound/README.md)
has an FPS's effects, two songs and a walk among emitters.

## Characters

Skinned characters from glTF and binary FBX, as Mixamo exports them (a character with its skin, and
an animation a file without): [eng.anim](eng/anim/README.md) holds clips and what each character
plays, and [compute passes](eng/render/README.md#skinned-meshes) animate every skeleton and skin
every character once a frame for all passes, with motion vectors. Scenes hold them as
[animators](eng/scene/README.md#animators), the editor previews them, and games drive them
([eng.game](eng/game/README.md#animation)). A [state machine](eng/anim/README.md#state-machines) in a text
file can choose and blend the clips from the values a game sets. Clips made for one skeleton play
on others, whatever their proportions and their bones' names.
[Stroll](samples/games/stroll/README.md) walks one, [Parade](samples/games/parade/README.md) steers one; [Throng](samples/games/throng/README.md) is a crowd that finds its own way;
[samples/character](samples/character/README.md) measures crowds.

[eng.cine](eng/cine/README.md) is for cutscenes: cameras on splines with focus, roll and handheld shake, cuts and
blends, and timed cues, from text files.

[Contact shadows](eng/render/README.md#contact-shadows) add what the sun's shadow maps are too
coarse for; `samples/grass` is a dense field to judge and time them with. `samples/hair` is a head with strands of hair in
three styles ([eng/hair](eng/hair/README.md) tells how to make one in Blender). `samples/fur` is a fox whose fur grows from its skin.
[Cloth](eng/cloth/README.md) moves flags, banners and cloaks; `samples/cloth` has all three, and a mast with sails.

## Physics

[Rigid bodies](eng/physics/README.md): add a collider and a rigid body to an entity and press Play. Thousands
of boxes, spheres and capsules stack, tumble and sleep, with the same result at every
thread count. [Tumble](samples/games/tumble/README.md) is the sample; the README has the times against Jolt Physics.
In a terrain's lakes and rivers they [float, drift or sink](eng/physics/README.md#water).
Characters fall as [ragdolls](eng/ragdoll/README.md), made from their skeletons: [Parade](samples/games/parade/README.md) shows them.

## Navigation

[eng.nav](eng/nav/README.md) makes a navmesh from a scene's colliders by itself, finds paths and
drops, jumps and ladders over it, and keeps it up to date while the scene is edited or crates
are pushed about. The editor draws it (N) and tests a path between two clicks; tools ask `find_path`
whether a player can reach a place.

## Multiplayer

In progress: a game splits into a server and clients that share one contract
([eng.game](eng/game/README.md#more-than-one-player)) and describe their packets once for both
directions ([eng.net](eng/net/README.md)). Playing alone goes through the same packets in memory. The editor
plays up to 4 players at once on a connection as bad as you like, and other windows can join over
UDP; a player's own steps and shots show at once all the same. Packets are encrypted, and players on other PCs join with a link ([the design](docs/networking/DESIGN.md)).

## Handing out games

[tools/store](tools/store/README.md) publishes a packaged game as a new version, and the launcher (`tools/launcher`)
installs, updates and plays what a store holds.

## Gameplay and Arena

[Running gameplay handoff](docs/gameplay.md) | [Sample games: Arena and Spin](samples/games/README.md)

## Transparency showroom

Open [Transparency.lproject](samples/transparency/Transparency.lproject) or run
`lane-out/sponza/sponza.exe --glass`. The four bays show one through four
overlapping sheets. See [the showroom guide](samples/transparency/README.md)
for the Lane GPU dependency and matched-coverage benchmarks.

## Reflection showroom

Open [Reflections](samples/reflections/README.md) in the editor or use
`lane-out/sponza/sponza.exe --showroom` for six views and a repeatable moving
reflection test. The gallery is self-contained and starts with SSR enabled.
For the polished floor in Sponza itself, use `--polished --ssr` without `--showroom`.

## Sky showcase

Open [Sky](samples/sky/README.md): a lake valley under the physically based atmosphere,
where turning the sun changes the sky, the clouds, the haze, the ambient light and the
reflections. `samples/clouds` takes pictures of every kind of cloud, times them and compares them
with a slow reference ([Clouds](eng/render/README.md#clouds)).

## Showcase: Sponza at night

[samples/city](samples/city/README.md) is a town of 16,000 objects that shows, measures and proves LODs and
[occlusion culling](eng/render/README.md#occlusion-culling).

`samples/voxels` shows and measures the off-screen scene for global illumination to come
([eng.render](eng/render/README.md#off-screen-scene-voxels)).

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
over the draw list since Sponza has alpha-tested leaves (`eng/render/README.md`, materials; since
then each object pass draws each object once, sorted into opaque and masked buckets).
Validation with synchronization checks (`--validation`) reports nothing, in a window, headless
and in the editor.

### Volumetric fog benchmark

Add `--fog` in the window, with `--shot` or with `--bench` to enable
[shadowed height fog](eng/render/README.md#volumetric-fog). For example, compare
`lane-out\sponza\sponza.exe --bench` with the same command plus `--fog`, then
repeat both with `--4k`.

Radeon RX 7900 XTX, night scene with 43 lights and animation enabled, reference
clustered shading, one 2,880-frame loop per configuration after 120 warm-up
frames. Times are median / p95 in ms. Both resolutions use 240 x 135 x 64 froxels.

| GPU time | 1920 x 1080 | 3840 x 2160 |
|---|---:|---:|
| Frame without fog | 3.549 / 4.622 | 9.409 / 11.206 |
| Frame with fog | 4.609 / 5.382 | 10.546 / 12.506 |
| Fog lighting | 0.497 / 0.539 | 0.508 / 0.553 |
| Fog integration | 0.064 / 0.596 | 0.113 / 1.696 |
| Fog composition | 0.016 / 0.016 | 0.066 / 0.070 |
| Three fog passes together | 0.599 / 1.122 | 0.709 / 2.252 |

Fog total sums the three timestamps per frame before taking percentiles.
The frame rows come from separate runs and include changes in other passes.

### Local fog and animated noise

Run `lane-out\sponza\sponza.exe --mist` for a low bank of animated courtyard
mist, a spherical clearing and a blue emissive sphere following the wisp.
`--volumes` gives the same three volumes without noise. Either works alone
or with `--fog` for global haze. Use `--shot mist.ppm --mist --time 4` for
a repeatable still. The sample adds these components in memory.

For the benchmark run `--bench --fog`, then add `--volumes` or `--mist`.
Repeat with `--4k`. Radeon RX 7900 XTX, 43 lights, reference lighting, one
2,880-frame loop after 120 warm-up frames each, 240 x 135 x 64 froxels.
Measured at `187d274`. Each pair is median / p95 in ms.

| Resolution | Fog | Fog lighting | Three fog passes | GPU frame |
|---|---|---:|---:|---:|
| 1080p | Global | 0.549 / 0.598 | 0.682 / 2.322 | 6.670 / 7.817 |
| 1080p | Global + volumes | 0.562 / 0.613 | 0.707 / 2.318 | 6.698 / 7.899 |
| 1080p | Global + animated volumes | 0.584 / 0.636 | 0.719 / 2.325 | 6.736 / 7.889 |
| 4K | Global | 0.565 / 0.616 | 0.786 / 2.466 | 12.628 / 13.967 |
| 4K | Global + volumes | 0.576 / 0.631 | 0.951 / 2.508 | 12.531 / 13.889 |
| 4K | Global + animated volumes | 0.600 / 0.652 | 1.203 / 2.472 | 12.633 / 14.046 |

The volume tests and noise lookups run in fog lighting. Compare that pass
directly to isolate their cost. Frame timings also include variation in other
passes across runs.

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

| Lights | Mean visible | Cull + clusters median | Deferred shading median | GPU frame median | GPU frame p95 | Mean absolute difference |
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
build Sponza at `c94bd4e` (serial with the isolated cluster timer) and at `885e2bb`
(parallel). Run the `--bench --lights $n --stochastic` command above for both builds.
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

### Spotlight cone importance in Sponza

Each pair below is **distance-only 4+4 (`885e2bb`) / cone-aware 4+4**. Both
use the same eight local evaluations in dense froxels, the same 64-slot table
and the same blue noise. For details see [froxel weighting](eng/render/README.md#lights-and-shadows).

GPU timings in ms on a Radeon RX 7900 XTX at 1920x1080. Each build ran one
2,880-frame `--stochastic --bench --lights N` loop after 120 warm-up frames.
The eight authored spotlights stay fixed in number as the stress test adds points.

| Lights | Cull + build median | Build median | HDR median | GPU frame median | GPU frame p95 |
|---:|---:|---:|---:|---:|---:|
| 43 | 0.019 / 0.022 | 0.015 / 0.018 | 0.416 / 0.450 | 3.388 / 3.418 | 4.241 / 4.270 |
| 250 | 0.030 / 0.033 | 0.026 / 0.029 | 0.407 / 0.441 | 3.477 / 3.443 | 4.678 / 4.269 |
| 1,000 | 0.068 / 0.069 | 0.062 / 0.063 | 0.406 / 0.439 | 3.511 / 3.583 | 4.841 / 4.647 |
| 10,000 | 0.474 / 0.436 | 0.440 / 0.401 | 0.401 / 0.436 | 4.497 / 4.519 | 5.522 / 5.013 |

Image error against deterministic shading, in 8-bit RGB levels per channel.
MAE is mean absolute error and RMSE is root mean square error. Compare
`--shot FILE --view K --lights N --frames F` with and without `--stochastic`.
Use all six bookmarks at 43 lights and bookmark 0 at higher counts. For the
1,000- and 10,000-light reference images only, a separate build raised
`MAX_CLUSTER_LIGHTS` to 10,000 so the reference included every intersecting light.

| Lights | First frame MAE | Frame 64 MAE | Frame 64 RMSE |
|---:|---:|---:|---:|
| 43 | 2.191 / 1.013 | 1.060 / 0.505 | 2.371 / 1.311 |
| 250 | 3.133 / 1.764 | 1.800 / 1.034 | 3.515 / 2.209 |
| 1,000 | 3.337 / 2.010 | 1.978 / 1.236 | 4.025 / 2.857 |
| 10,000 | 3.405 / 2.137 | 2.004 / 1.335 | 3.725 / 2.616 |

All six authored views improved on both frames. These stills do not measure
temporal flicker. The HDR pass took about 0.03 ms more across the runs.
### Stochastic history

`sponza.exe --noise --lights N [--view K | --move --time T] [--animate] [--no-taa]` draws the
reference and 4+4 in two headless renderers on identical frames and compares the final
8-bit images over 64 frames after 64 of warm-up (samples/sponza/noise.lane). Pairs are
**before / after** the stochastic resolve (`f575f90` / this change). Error: mean
absolute RGB difference from the reference frame. Std: per-pixel temporal luma
standard deviation (the reference's is 0.08). Flicker: mean frame-to-frame luma change
(the reference's is 0.15 when still). 10,000 lights use builds with
`MAX_CLUSTER_LIGHTS = 10000`, so the reference keeps every light.

| Lights | Still error | Still std | Still flicker | Glossy error | Moving lights error | Camera path error |
|---:|---:|---:|---:|---:|---:|---:|
| 43 | 0.78 / 0.37 | 0.86 / 0.22 | 0.82 / 0.19 | 1.34 / 0.96 | 0.48 / 0.34 | 1.13 / 0.83 |
| 250 | 1.09 / 0.45 | 1.25 / 0.30 | 1.16 / 0.22 | 1.56 / 1.05 | 0.83 / 0.44 | 1.51 / 0.94 |
| 1,000 | 1.28 / 0.56 | 1.47 / 0.38 | 1.31 / 0.24 | 1.76 / 1.18 | 1.04 / 0.57 | 1.67 / 1.01 |
| 10,000 | 1.38 / 0.66 | 1.66 / 0.48 | 1.40 / 0.26 | 1.79 / 1.19 | 1.00 / 0.57 | 1.72 / 1.01 |

Still: bookmark 0, lights frozen. Moving lights: bookmark 1, torches and wisp animated.
Camera path: the loop from t = 0. On the camera path, flicker fell from 5.8-6.2 to
5.1-5.2, below the reference's 5.3-5.4 (TAA's own). What is left in a still frame is
mostly bias (0.27-0.52 for the mean of 64 frames).

`--bench --stochastic`, 1920x1080, one run each: the `stochastic_resolve` pass takes
0.176 / 0.180 / 0.178 ms median (p95 at most 0.183) at 43 / 1,000 / 10,000 lights, about
40% of the lighting pass (0.43 ms, unchanged). GPU frame medians moved by +0.3 to +0.8 ms
between the paired runs, more than the pass itself: another application shared the GPU, so
only the pass time is reliable here.


#### Stress scene

`scenes/stress.lscene` (written by `samples/sponza/make_project.py`) is the night scene plus
3,124 lights built to stress 4+4: about 1,750 fairy lights strung across the courtyard on
two levels, 600 coloured washes with intensities spread over a factor of 30, 256 narrow
spots (32 shadowed), 6 bright shadowed heroes and a swarm of 512 small lights that
`samples/sponza` flies around the courtyard (`--animate`; they stand still in the editor).
The floors are glossy. Pass `--stochastic` for 4+4 (it is a quality setting, not the scene's):

```powershell
.\lane-out\sponza\sponza.exe --scene scenes/stress.lscene --noise --view 0
.\lane-out\sponza\sponza.exe --scene scenes/stress.lscene --stochastic
```

Its froxels hold more than 256 lights, so compare against a build with
`MAX_CLUSTER_LIGHTS = 10000`. Baseline at `4cd804d`, `--noise` (error, std, bias, 16x16
block error): still view 0: 3.97, 2.22, 3.20, 6.29; view 1 animated: 2.73, 2.22, 1.65, 3.74;
camera path from t = 0, animated: 5.07, -, 1.91, 5.44. The image comes out darker than the
reference (-2.7 levels on average), around glossy highlights of the bright lights, along
the strings and in froxel-shaped patches. Without the resolve's history clamp the still
view's bias falls to 1.96 and its block error to 1.71: the clamp, against a 3x3
neighbourhood that rarely contains the rare bright samples, is the first thing to fix.

The resolve no longer clamps its history, and `distribute` keeps a froxel's exact lights
from frame to frame unless another light is twice as important (a change of exact lights
restarts the froxel's history: in motion that was large-scale flicker). `--noise` (error,
bias, 16x16 block error, 16x16 flicker), before / after; the reference's own 16x16 flicker
in brackets:

| Case | Error | Bias | Block error | Block flicker |
|---|---:|---:|---:|---:|
| Stress, still view 0 | 3.97 / 2.79 | 3.20 / 1.92 | 6.29 / 1.54 | 0.207 / 0.176 (0.090) |
| Stress, view 1, lights moving | 2.73 / 2.52 | 1.65 / 1.33 | 3.74 / 3.61 | 0.199 / 0.154 (0.196) |
| Stress, camera path from 0 | 5.07 / 5.12 | 1.91 / 1.73 | 5.44 / 5.45 | 3.84 / 3.82 (3.72) |
| Stress, camera path from 8 | 2.60 / 2.52 | 0.86 / 0.76 | 2.78 / 4.06 | 1.52 / 1.45 (1.48) |
| 1,000 lights, still | 0.55 / 0.51 | 0.43 / 0.37 | 0.66 / 0.27 | 0.050 / 0.049 (0.040) |
| 1,000 lights, camera path | 0.76 / 0.74 | 0.23 / 0.21 | 0.63 / 0.50 | 1.78 / 1.78 (1.79) |

Without the clamp, light that moved lingers for up to 16 frames (the block error on the
second camera path). Shortening the history where it strays from its neighbours cut that,
but still frames lost more than motion gained (the rare bright samples make every history
stray), so it is not in.

Per-pixel resampling (four Blinn-Phong-ranked candidates per quarter of the table), before /
after, with the same columns but noise (std) for flicker:

| Case | Error | Std | Bias | Glossy error | Block error |
|---|---:|---:|---:|---:|---:|
| Stress, still view 0 | 2.79 / 2.08 | 2.10 / 1.49 | 1.92 / 1.37 | 3.18 / 2.75 | 1.54 / 1.00 |
| Stress, view 1, lights moving | 2.52 / 2.36 | 2.07 / 1.90 | 1.33 / 1.18 | 2.77 / 2.57 | 3.61 / 3.70 |
| Stress, still view 5 | 2.60 / 1.80 | 1.92 / 1.28 | 1.71 / 1.09 | 3.15 / 2.20 | 1.52 / 0.98 |
| Stress, camera path from 8 | 2.52 / 2.24 | - | 0.76 / 0.73 | - | 4.06 / 4.05 |
| 1,000 lights, still | 0.51 / 0.44 | 0.38 / 0.30 | 0.37 / 0.32 | 1.07 / 0.99 | 0.27 / 0.28 |
| 1,000 lights, camera path | 0.74 / 0.66 | - | 0.21 / 0.20 | - | 0.50 / 0.51 |

Cost, `--scene scenes/stress.lscene --bench --stochastic`, 1080p, one run each: the
lighting pass goes from 0.434 to 0.841 ms median (p95 0.472 to 0.897) with four candidates a
quarter (`deferred.CANDIDATES`); two candidates take 0.636 ms and give about half the gain
(still view 0: error 2.37, view 5: 2.13).

A noise-guided spatial filter after the history (`stochastic_filter`), before / after:

| Case | Error | Std | Bias | Glossy error | Block error |
|---|---:|---:|---:|---:|---:|
| Stress, still view 0 | 2.08 / 1.75 | 1.49 / 1.24 | 1.37 / 1.19 | 2.75 / 2.53 | 1.00 / 0.97 |
| Stress, view 1, lights moving | 2.36 / 1.96 | 1.90 / 1.66 | 1.18 / 1.05 | 2.57 / 2.19 | 3.70 / 3.68 |
| Stress, camera path from 8 | 2.24 / 2.00 | - | 0.73 / 0.70 | - | 4.05 / 3.97 |
| 1,000 lights, camera path | 0.66 / 0.66 | - | 0.20 / 0.20 | - | 0.51 / 0.47 |

Per-pixel flicker on still frames rises a little (0.80 / 0.86 on the stress scene's view 0):
the disk turns every frame. Cost, `--scene scenes/stress.lscene --bench --stochastic`, 1080p,
one run each: history and filter 0.276 ms median (p95 0.293) against 0.097 ms (0.099) for the
history alone, so about 0.18 ms for the filter (12 G-buffer, tail and history loads for its
noise estimate, 8 taps of four loads each); lighting unchanged (0.859 / 0.865 ms).

Visible light lists per 8x8 tile (MegaLights' sample guiding), candidates scored by GGX and
two table candidates a quarter instead of four, before / after (`MAX_CLUSTER_LIGHTS = 10000`
builds, `--noise`):

| Case | Error | Std | Bias | Glossy error | Block error |
|---|---:|---:|---:|---:|---:|
| Stress, still view 0 | 1.75 / 1.54 | 1.24 / 1.00 | 1.19 / 1.06 | 2.53 / 2.12 | 0.97 / 0.69 |
| Stress, view 1, lights moving | 1.96 / 1.83 | 1.66 / 1.56 | 1.05 / 1.00 | 2.19 / 2.03 | 3.68 / 3.67 |
| Stress, camera path from 8 | 2.00 / 1.92 | - | 0.70 / 0.70 | - | 3.97 / 3.96 |
| Stress, camera path from 24 | 2.75 / 2.44 | - | 0.86 / 0.76 | - | 5.43 / 5.04 |
| 1,000 lights, still | 0.43 / 0.42 | 0.29 / 0.26 | 0.31 / 0.31 | 1.06 / 1.03 | 0.31 / 0.31 |
| 1,000 lights, camera path | 0.66 / 0.64 | - | 0.20 / 0.20 | - | 0.47 / 0.45 |

Glossy reflections no longer stop at froxel edges. Cost, stress scene, 1080p: lighting
0.825 / 0.987 ms, history, filter and tile lists 0.265 / 0.424 ms (the list pass about 0.16
ms), GPU frame 3.11 / 3.44 ms. Four table candidates a quarter scored a little better (still
error 1.48) for 0.29 ms more lighting.

In motion, glossy reflections trailed behind (the history follows the surface, the reflection
the view). Glossy pixels now keep about one frame of history while they move a pixel a frame
or more: on the camera paths, block error 3.96 / 3.67 (from 8) and 5.04 / 4.95 (from 24);
1,000 lights 0.644 / 0.619 error; still views unchanged, cost within noise. Probing four more
lights of the froxel's list a pixel to feed the visible lists (MegaLights' every N-th light)
measured no better for 0.12 ms and is not in.

History confidence (a history's age falls with the square of how far it strays from its
neighbours' mean beyond 6 times that mean's spread, down to 3 frames), before / after: lights
moving error 1.83 / 1.69, block error 3.67 / 2.89; camera path from 8: 1.91 / 1.81, 3.67 / 3.08;
still view 0: 1.545 / 1.568, 0.69 / 0.84 (a little noisier); Sponza 1,000 lights moving: 0.365
/ 0.369. Cost within noise (GPU frame 3.45 / 3.46 ms).

At 3840x2160 (stress scene, one run): 4+4 lighting 4.06 ms, history, filter and tile lists 2.02
ms, GPU frame 11.1 ms; the exact reference (`MAX_CLUSTER_LIGHTS = 10000`) takes 37.7 ms of
lighting and 42.6 ms a frame. MegaLights samples a 2x2 quad once (four samples) and upsamples;
that, not done here, is the next step for 4K.

Still frames flickered: 16x16 blocks jumped by up to 3.7 levels a frame (`--noise --trace`).
Each froxel's table of draws was shared by all its pixels and rebuilt every frame with one
random offset, so a rarely drawn light lit or left a whole froxel at once. Now each pixel
draws its 8 candidates from the froxel's running sum of importance with its own blue noise
(`weighted_clusters` keeps the list, the four heads and the sum; a guide finds a draw's light
in a step or two). Candidates score through their shadow, so draws stop going to a light a
pillar hides (the glossy floor's reflections went black). In motion, a surface that crosses
into a froxel with other heads converts its history (`stochastic_shift`) instead of starting
over, which made the froxel grid flicker. The cluster lists hold 1,024 lights (at 256 the
stress scene lost most of its light, in the reference too). `--noise`, `MAX_CLUSTER_LIGHTS =
10000` build of `33ff758` / this change; "blocks" is the 16x16 blocks a frame that change by
more than a level beyond the reference's own change:

| Case | Error | Std | Bias | Block error | Blocks |
|---|---:|---:|---:|---:|---:|
| Stress, still view 0 | 1.56 / 1.51 | 1.04 / 0.89 | 1.06 / 1.06 | 0.82 / 0.75 | 33 / 10 |
| Stress, still view 2 | 1.43 / 1.37 | 0.99 / 0.84 | 0.95 / 0.95 | 0.66 / 0.56 | 23 / 4 |
| Stress, still view 4 | 1.17 / 1.17 | 0.82 / 0.66 | 0.69 / 0.69 | 0.61 / 0.53 | 18 / 2 |
| Stress, camera path from 0 | 2.67 / 2.40 | - | 0.66 / 0.69 | 2.06 / 1.99 | - |
| Stress, camera path from 8 | 1.75 / 1.59 | - | 0.50 / 0.51 | 1.99 / 2.02 | - |

Tried and not in: sampling every light (no exact heads, the history holding all local light)
cut still blocks further but lagged in motion (camera path from 0: error 4.85); plain every
N-th probing of the list (MegaLights' fallback) doubled the noise without importance; four
draws instead of eight (still error 1.71); a shorter glossy history clipped to its neighbours
(within noise). Shading the history conversion inside compose cost every pixel registers
(0.3 ms of lighting), so it is a pass of its own (0.02 ms).

Cost, `--scene scenes/stress.lscene --bench --stochastic`, 1080p, medians: lighting 1.01 /
1.65 ms, clusters 0.23 / 0.25 ms, history, filter and tile lists 0.45 / 0.47 ms, GPU frame
3.59 / 4.53 ms. The draws cost most of it (8 per pixel, 0.1 ms each): the next step for cost
is still quarter-rate sampling.

Quarter-rate sampling (MegaLights'): the lights are chosen once per 2x2 block, at one of its
pixels (`stochastic_sample`, a compute pass), from 32 drawn candidates instead of 8, and each
pixel shades the block's four. Before / after (`a73321d` / this change, `--noise` as above,
"excess" the per-pixel frame-to-frame change beyond the reference's):

| Case | Error | Std | Block error | Excess flicker | Blocks |
|---|---:|---:|---:|---:|---:|
| Stress, still view 0 | 1.51 / 1.56 | 0.89 / 0.88 | 0.75 / 0.74 | 0.465 / 0.397 | 10 / 11 |
| Stress, still view 1 | 1.35 / 1.44 | 0.76 / 0.71 | 0.70 / 0.55 | 0.383 / 0.317 | 3 / 4 |
| Stress, still view 2 | 1.37 / 1.45 | 0.84 / 0.81 | 0.56 / 0.62 | 0.443 / 0.360 | 4 / 5 |
| Stress, camera path from 0 | 2.40 / 2.47 | - | 1.99 / 1.86 | 1.015 / 1.023 | - |
| Stress, camera path from 8 | 1.59 / 1.75 | - | 2.02 / 1.27 | 0.574 / 0.565 | - |

Less flicker, a little more per-pixel error. With 8 candidates a block it was noisier
(still view 0: error 1.87, 25 blocks); 16 got halfway (1.69). Cost, stress scene, medians:
1080p lighting 1.60 / 0.53 ms, GPU frame 4.38 / 3.88 ms (the block pass about 0.3 ms);
4K lighting 6.41 / 2.22 ms, GPU frame 14.7 / 12.8 ms.
