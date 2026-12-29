# eng.xr

A headset, through OpenXR: its session and frame timing, where the eyes are, and the images they
are drawn into. The PC's active runtime (Meta's, SteamVR's) is found and loaded as Khronos' loader
does it, so there is no DLL to ship; API layers are not loaded.

```lane
let (x, there) = xr.open(&arena, "My game", 1.0);     // false: no runtime, or no headset
let (r, ok) = render.create(&arena, { width = x.width, height = x.height, lit = true, host = xr.host(x), .. });
render.set_quality(&r, render.for_headset(render.quality_preset(.medium)));
xr.start(x, &arena, r.dev);
while (!x.over)
{
    xr.poll(x);
    if (!x.running) { window.sleep_ms(10); continue; }
    let (going, draw) = xr.begin_frame(x);             // waits: the headset sets the pace
    if (draw)
    {
        for (e in 0..xr.EYES)
        {
            let (image, got) = xr.acquire(x, e);
            render.set_output(&r, image);
            render.begin_frame(&r);                    // the scene's changes: with eye 0 only
            render.camera_cut(&r);
            render.end_frame(&r, xr.view(x, e, origin));
            xr.release(x, e);
        }
    }
    xr.end_frame(x);
}
xr.stop(x); render.destroy(&r); xr.close(x);
```

`samples/vr` is that loop with a project's scene. One unit is one meter; `Origin` is where the floor
of the player's room is in the world.

## What it is not yet

- **Fast.** The renderer draws a whole frame for each eye: culling, shadows and all, twice.
- **Sharp at the edges.** SMAA 1x or FXAA, no MSAA. Nothing may be gathered over frames, as the
  frame before was the other eye's (`render.for_headset`, `camera_cut`), so fog and clouds have no
  history either.
- **Thrifty with pixels.** The renderer's view space needs the middle of the picture straight ahead,
  while an eye sees farther outward than toward the nose. Each eye draws the wider side both ways
  and `end_frame` tells the runtime so. The picture is spread over more than the eye sees, so it is
  a little softer than the headset's recommended size would be.
- **For characters and particles.** Meshes and lights are seen to work; what is set anew every frame
  (skinning, cloth, hair) has not been tried with two `begin_frame`s to a step.
- Controllers, haptics, a picture in the PC's window, and the HUD (`render.canvas`).
