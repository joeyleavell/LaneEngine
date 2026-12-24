# eng.render.debug

View modes for the editor and other tools, kept out of the runtime renderer.
Only tools import this module (the editor and `samples/lights`); a game that
does not import it compiles none of its shaders, and the renderer's own
shaders (compose, tone mapping, post) have no view-mode code at all.

```
let (made, ok) = debug.create(&r);         // after render.create: this module's own pipelines
var views = made;
defer debug.destroy(&views);               // before render.destroy
debug.show(&views, &r, .world_normals);    // from the next end_frame on; .lit: the runtime frame
```

`show` hands the renderer a `render.ViewPass` (`render.set_view_pass`). While one
is set, the frame graph lists a `view` pass in place of `tonemap`, with bloom and
TAA off, after `compose`. It reads `render.ViewInputs` (the lighting header, the
cluster counts, HDR, the G-buffer, depth, motion vectors and, with AO, the
resolved visibility) and writes perceptual sRGB into the SDR target, which the
display pass shows like a tone-mapped frame. The pass is recorded by this
module, with its pipeline, from `shaders/views.lane`.

| Mode | Shows |
|---|---|
| `.lit` | the runtime frame (no view pass) |
| `.base_color`, `.roughness`, `.metallic` | G-buffer values (roughness filtered) |
| `.path` | the path traced picture (`Views.path` says how), with no view pass: bloom and tone mapping run on it |
| `.versus` | nothing of this module's: the caller shows `eng.render.compare` |
| `.world_normals` | normals mapped from signed to unsigned |
| `.depth` | 10 / (10 + view distance) |
| `.motion` | previous minus current pixel position in red and green, centered on 0.5, speed in blue saturating at 16 pixels per frame (the G-buffer writes motion vectors while it is shown) |
| `.ao` | Baked material visibility multiplied by GTAO when enabled |
| `.cascades` | the lit frame, unexposed, tinted by shadow cascade |
| `.clusters` | the lit frame, unexposed, under a heat map of each cluster's light count (64 = white) |
| `.sampled` | `Quality.stochastic`: this frame's four sampled local lights, unexposed (black where none are sampled or 4+4 is off) |
| `.accumulated` | their accumulation over frames, as `stochastic_resolve` adds it to the lit frame |
| `.history` | the lit frame, unexposed, under a heat map of the accumulation's age (white at 16 frames; dark where nothing is sampled) |
| `.voxel_color` | the off-screen scene (`render/voxels.lane`) by a ray per pixel: base color and emission |
| `.voxel_normals`, `.voxel_levels` | its normals; the grid that was hit (red, orange, green, blue, violet from fine to coarse; pale: a moving one) |
| `.voxel_steps` | heat map of the steps each ray took (white at 64) |
| `.voxel_error` | heat map of how far the hit is from the pixel's surface (white at 3 voxels); green: the surface it got looks away (corners, folds); magenta: a hole; dim blue: a hit where there is sky |
| `.voxel_rays` | what a random ray from each pixel's surface hits, as bounce light would trace it |
| `.voxel_light` | what the camera's rays hit, as lit as the voxels are |
| `.voxel_bounce` | the light 16 random rays from each pixel's surface bring: one bounce and the sky, without the surface's own color (slow: 10 to 30 ms) |
| `.probe_light` | the same light as the screen probes give it (`shaders/screen_probes`) |
| `.probe_fit` | how well the probes about a pixel fit its surface: white, well; black, none does |
| `.probe_places` | a ball for each screen probe, with the light it holds for every way a surface could face. A probe moves within its tile each frame; its ball stays in the middle (`Views.keep` shows the places themselves); lines between their tiles, a red dot in a tile without one |
| `.probe_age` | the same balls, as a heat map of the frames each has averaged (white at 12) |
| `.gi_light` | the lit frame's diffuse light from around (probes or sky, and SSGI), as on a white surface |
| `.gi_screen` | what SSGI adds to the probes' or the sky's light (brighter than gray) or takes from it (darker) |
| `.gi_age` | heat map of the frames each pixel's diffuse light has averaged (white at 64): the probes' light, or SSGI's where that is alone |
| `.reflections` | reflections as they are added to the frame |
| `.reflection_source` | green: found on the screen; red: the screen probes' light; blue: the sky |
| `.wireframe` | Cyan triangle edges of the opaque mesh draw lists at their current LOD, on a dark background. The scene depth hides edges behind surfaces. Separate passes such as terrain, glass, hair strands and particles contribute no lines. The debug pass pulls indices from the selected LOD and shades triangle edges by their distance in pixels. Its indirect draw buffer costs 16 MiB after the first use. |
| `.culling` | surfaces by the LOD they are drawn with (gray 0, green 1, yellow 2, orange 3), and the boxes of what is not drawn, seen through everything: red, hidden by others; blue, over no pixel; gray, out of view (seen with `Culling.freeze`); magenta, drawn after all by the second pass |
| `.ray_color`, `.ray_normals` | the scene for ray queries (`render/rays.lane`) by a ray per pixel: base color and emission; its mapped normals |
| `.ray_error` | heat map of how far that ray's hit is from the pixel's surface (white at 1% of its distance); green: another color; magenta: no hit where something was drawn; blue: a hit where nothing was |

The five of bounce light and reflections (`.gi_light` to `.reflection_source`) and the probe places show the lit frame's own light: under them SSGI, SSR and the
probes run on as the scene's settings have them (`ViewPass.gi`; the other modes leave them out).
Without TAA the frame is not jittered, so what jitter alone does to their history is not seen.
`Views.keep` holds the probes as they were when it was set, each on the pixel it had, to fly about
among them.

The voxel modes build the off-screen scene while one is shown, and free it after; the ray modes the
scene for ray queries (without ray queries on the GPU they show the lit frame).
`Views.method` picks how they trace: `.blocks` or `.distances`. Their two pipelines are
made the first time one is shown.

Every mode but `.lit` bypasses tone mapping, bloom and TAA. The sky
is black (white in `.ao`).

The pipelines are the module's own: made by `create`, destroyed by `destroy`,
never in the renderer's set, so changing a view mode's shader changes neither the
renderer's pipelines nor a game's executable. (Neither has a pipeline cache yet:
every pipeline is made from SPIR-V embedded in the executable. If one is added,
tools should keep theirs apart.)

`tests.lane` draws a white floor in every mode and checks the middle pixel.
