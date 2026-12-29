# eng.xr

A headset, through OpenXR: its session and frame timing, where the eyes are, and the images they
are drawn into. The PC's active runtime (Meta's, SteamVR's) is found and loaded as Khronos' loader
does it, so there is no DLL to ship; API layers are not loaded.

```lane
let (x, there) = xr.open(&arena, "My game", 1.0);     // false: no runtime, or no headset
let (r, ok) = render.create(&arena, { width = x.width, height = x.height, lit = true, host = xr.host(x), .. });
let h = render.headset_preset(.medium);
render.set_quality(&r, h.quality);
render.set_fovea(&r, h.fovea);                         // the share lit pixel by pixel
xr.start(x, &arena, r.dev);
xr.set_scale(x, &r, h.scale);                          // any time between frames, up to open's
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
            render.eye(&r, e);
            render.end_frame(&r, xr.view(x, e, origin));
            xr.release(x, e);
        }
    }
    xr.end_frame(x);
}
xr.stop(x); render.destroy(&r); xr.close(x);
```

`samples/vr` is that loop with a project's scene, hands, and things to pick up and throw. One unit is
one meter; `Origin` is where the floor of the player's room is in the world, and how it is turned and tilted.

## Hands

`begin_frame` reads the controllers for the moment the frame is shown ([hands.lane](hands.lane)):

```lane
let h = xr.hand(x, xr.RIGHT, origin);          // in the world: position, rotation, velocity, spin, aim
if (h.tracked && h.squeeze > 0.6) { ... }      // trigger, squeeze, stick, lower (A, X), upper (B, Y), menu
xr.buzz(x, xr.RIGHT, 0.5, 0.04);               // strength, seconds
origin.position += xr.heading(x, origin) * (h.stick.y * 1.8 * dt);   // walking
origin = xr.turn(x, origin, angle);            // around the head, wherever in the room it is
```

- Touch, Index, Windows Mixed Reality and Khronos' simple controller have bindings (`suggest_all`);
  for others the runtime maps one of these. The actions are the same few for every program.
- While the headset's menu is open nothing is pressed and the hands may not be tracked.
- Step with the time between two `x.display_time`s, not between two turns of the loop: a hand and
  what it holds are then where they will be seen. The sample's `move_things` carries a held body by
  its velocity, so that it stays among the others and walls stop it.

## The pictures' size

`xr.set_scale` makes the eyes' pictures larger or smaller while it runs: the headset's images stay,
the picture fills a corner of them. It makes the renderer's images again, so it is for now and then,
not for every frame. `xr.better_scale` says what size would keep the headset's pace, from the GPU's
time for both eyes; samples/vr follows it unless `--scale` or the right stick says otherwise, and
has buttons for the level and the fovea too. It prints the choice as options to start with.

## What it is not yet

- **Fast.** The renderer draws a whole frame for each eye. Only the shadow maps are shared
  (`render.eye`); culling, the solids and every pixel's light are done twice. Drawing the solids
  for both eyes at once (multiview) would save little: they are a tenth of an eye's time, and the
  rest goes by the number of pixels.
- **Smooth where cut out.** Edges have 4 samples a pixel (`render.Desc.samples`, `--samples` in
  samples/vr) and SMAA 1x after, but leaves cut out of a picture have only the latter. Nothing may
  be gathered over frames, as the frame before was the other eye's (`render.for_headset`,
  `render.eye`), so fog and clouds have no history either.
- **Thrifty with pixels.** The renderer's view space needs the middle of the picture straight ahead,
  while an eye sees farther outward than toward the nose. Each eye draws the wider side both ways
  and `end_frame` tells the runtime so. The picture is spread over more than the eye sees, so it is
  a little softer than the headset's recommended size would be.
- **For characters and particles.** Meshes and lights are seen to work; what is set anew every frame
  (skinning, cloth, hair) has not been tried with two `begin_frame`s to a step.
- **Complete.** No picture in the PC's window, no HUD (`render.canvas`), no finger tracking, and
  nothing that keeps the player out of walls.
