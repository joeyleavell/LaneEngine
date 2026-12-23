# Reflection showroom

Open [Reflections.lproject](Reflections.lproject) to edit the gallery. All assets
are included. The normal project camera frames the display. Under **Quality**
open **Advanced** to change the source or traversal cutoff.

From the engine root, build and run the shared sample viewer:

```powershell
lane build --target sponza
.\lane-out\sponza\sponza.exe --showroom
```

The sample animates the sphere named **Travelling copper** across the gap between
the rows every eight seconds. The editor shows its authored pose. Press **P** to
pause object motion, **1–6** to hold a camera, **Space** to fly, **R** to go
through no reflections, screen space and ray traced, **C** to switch radiance sources, and **F1** for pass timings.

| Key | Shot index | What to inspect |
| --- | --- | --- |
| 1 | 0 | Eleven chrome spheres from roughness 0 to 0.50 in steps of 0.05 |
| 2 | 1 | Reflected strips during a lateral camera move |
| 3 | 2 | Floor at grazing incidence and thin railing silhouettes |
| 4 | 3 | Moving copper, the gold sphere and emissive halos |
| 5 | 4 | Side mirrors and screen-edge fallback |
| 6 | 5 | Tile seams, reflections and occlusion from above |

The 48-second loop repeats after 2,880 frames at a fixed simulation rate.
Compare the same path after 120 warm-up frames. Screen-space rays can only
hit visible geometry, so the mirrors also expose missing off-screen detail.

```powershell
.\lane-out\sponza\sponza.exe --showroom --bench --no-ssr
.\lane-out\sponza\sponza.exe --showroom --bench --ssr
.\lane-out\sponza\sponza.exe --showroom --bench --ssr-current
.\lane-out\sponza\sponza.exe --showroom --view 0 --shot gallery.ppm
```

## The mirror room

`scenes/mirrors.lscene` is made for ray-traced reflections (Render Settings >
Global Illumination > Specular method > **Ray Traced**; it needs a GPU with ray
queries). The mirrors, the chrome ball and the metal wall show the mosaic, the
neon rings and the columns behind the camera, which screen space cannot. Open it
in the editor, or in the viewer, where **R** goes through the three methods:

```powershell
.\lane-out\sponza\sponza.exe --showroom --scene scenes/mirrors.lscene
```

`--rt`, `--ssr` and `--no-ssr` pick a method for any scene of the viewer, in
`--bench` and `--shot` too: `--showroom --rt` is the gallery with rays.

The viewer reads the scene's SSR settings unless overridden. Add `--4k` for
3840x2160 or `--ssr-lanes 0` to disable the occupancy cutoff.

[build_gallery.py](build_gallery.py) uses only Python's standard library.
Running it overwrites both the shared GLB and the editable scene; with
`--mirrors` it writes the mirror room instead. Save custom
variations under a different name before regenerating.
