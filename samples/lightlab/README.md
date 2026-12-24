# Light Lab

Open [LightLab.lproject](LightLab.lproject) in the editor. The startup
[scene](scenes/lightlab.lscene) has both screen-space effects enabled.
The model and emissive materials are included. All point lights are neutral.

- In Render Settings, Global Illumination, switch **Diffuse method** between
  None and Screen Space. Look for
  vermilion and cyan light on the white side walls, steps and chalk spheres.
  Check the occluder edges for leaks.
- Switch **Specular method** the same way. Look at the halo and colored panels
  reflected in the floor, then compare the chrome sphere and the three pairs
  of satin spheres at roughness 0.09, 0.22 and 0.40.
- For motion, run the sample viewer. The copper sphere crosses the aisle.
  Watch its reflected silhouette and the thin ceiling strips as the camera
  moves. Reflections and bounce fade toward environment lighting when the
  source leaves the screen.

## Depth of field

Open `scenes/lens.lscene`: a table with things near and far and small lamps behind. In Render
Settings, **Camera**, try the f-stop, **Pick focus** on a sphere, **Aperture blades** and the
**Depth of field** checkbox. Put the camera low and about a meter from the red sphere, which it keeps
in focus. How finely it samples is in the Quality menu. `samples/lens` measures it against the truth.

Motion blur is on in it too: turn or fly the camera, then change **Shutter 1/s** or **Shutter angle**
under Camera. A slower shutter blurs more.

## Camera reel

Open LightLab.lproject, open scenes/lens.lscene, then choose **Window > Cutscene** and select [lens.lcine](lens.lcine). Play the full 21 seconds before scrubbing. Keep the viewport size fixed. Repeat with Depth of field disabled and then with Motion blur disabled separately.

| Seconds | Camera | Inspect |
| --- | --- | --- |
| 0–6 | Fixed, focus from 1.28 to 2.16 m and back | Red sphere softens, rear posts sharpen, no halo at the near edges |
| 6–12 | Tracking arc locked on Subject | Stable center and focus while the foreground crosses the frame |
| 12–16 | Hard cut to the other side, f/1.4 to f/11 | No history from the preceding shot, gradual sharpening behind the blue sphere |
| 16–21 | Two-second blend into a pullback | No sudden change of speed or lens at the join |

For tools, open scenes/lens.lscene and use `preview_cutscene {"path":"lens.lcine","seconds":12}` followed by `screenshot`. Check that `missing` is empty. Still captures check framing. Play across 12 seconds to judge temporal history. The [review script](../README.md) times the separate lens workload, not editor playback.


## The viewer

Build the shared viewer from the engine root. **R** toggles reflections,
**G** toggles bounce, **P** pauses the sphere, **1–6** select views,
**Space** resumes the camera path and **F1** shows pass timings.

```powershell
lane build --target sponza
$viewer = ".\lane-out\sponza\sponza.exe"
& $viewer --lightlab
& $viewer --lightlab --1440p --view 0 --shot both.ppm
& $viewer --lightlab --1440p --view 0 --no-ssr --shot diffuse.ppm
& $viewer --lightlab --1440p --view 0 --no-ssgi --shot reflections.ppm
& $viewer --lightlab --1440p --bench
```

The headless benchmark renders 120 warm-up frames and then one 2,880-frame
camera loop. Check the model name (`assets/lightlab.glb`) and resolution in
the log. Each total sums that effect's pass times per frame before computing
the median and p95. Depth generation is shared with GTAO and listed separately.

## 1440p reference measurements

Radeon RX 7900 XTX, both effects enabled, recursive SSR, one loop per
configuration. Times are milliseconds. The baseline used the same viewer
and scene with the renderer from 6e48e1c. Other GPU work can affect timings.

| Scene | SSR before → after (median) | SSGI before → after (median) | SSR p95 after | SSGI p95 after |
| --- | ---: | ---: | ---: | ---: |
| Light Lab | 1.994 → 0.528 | 3.382 → 0.580 | 0.599 | 0.644 |
| Reflections showroom | 2.933 → 0.889 | 3.163 → 0.588 | 0.989 | 0.838 |
| Polished Sponza | 2.369 → 0.926 | 3.699 → 0.898 | 1.868 | 1.404 |

For the other scenes replace `--lightlab` with `--showroom --ssgi`
or `--polished --ssr --ssgi`. The full-resolution composite uses a
half-resolution reflection history and a diffuse grid with one ray per
3×3 pixels. Watch for softness on thin mirror details and residual noise
on the white walls, especially during fast camera moves.
