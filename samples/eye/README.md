# Eye

Eyes with a clear cornea over the iris ([the renderer's notes](../../eng/render/README.md#eyes)). Four eyeballs, ten
times life size so a camera can come close: a blue one looking ahead, a brown one turned aside, a gold one whose
iris glows, and one whose iris is painted in its base color map (its pupil painted at 0.3 of the iris, shown at
0.5). All four are eye materials from their glTF material's `extras.eye`.

From the engine root:

```powershell
& $env:LANE build --target sponza
.\lane-out\sponza\sponza.exe --project samples/eye/Eye.lproject --scene scenes/eye.lscene --eye 0,1.55,0.55 --target 0,1.5,0
.\lane-out\sponza\sponza.exe --project samples/eye/Eye.lproject --scene scenes/eye.lscene --eye 0,1.55,0.55 --target 0,1.5,0 --no-eyes
```

`--no-eyes` draws them as `Quality.eyes` off does: the painted balls, lit as any surface. `python build_eye.py`
writes the model, its painted texture and the scene again.

## Making an eye

- The eyeball is its own part of the model with its own material.
- Its UV is the ball's front mapped flat along the way it looks: the iris's center at (0.5, 0.5) and the ball's
  edge 0.5 away, so the ball fills the UV square. Other layouts set `center`, `ball` and `iris` (UV units).
- Its material's glTF `extras` (or an `.lmat`'s `"eye"`, or `write_material`'s `eye`):

  ```json
  "eye": { "iris_color": [1, 1, 1], "painted": 0.3, "pupil": 0.35, "iris": 0.25, "depth": 2.5, "glow": 0 }
  ```

  With a painted base color map, `painted` is the pupil's radius as painted (a share of the iris's) and
  `iris_color` tints the painted iris (white: as painted). Without one, leave `painted` at 0 and the iris is drawn
  in `iris_color`. `pupil` is the pupil shown; `glow` makes the iris give off its own color.
- A game changes it as it plays: `scene.set_material_eye(world, material, eye)`, with `scene.material_eye` for the
  values it has.

## Cost

At 2560 x 1440, High, on an RX 7900 XTX, from `--eye 0,1.55,1.4 --target 0.15,1.5,0 --1440p --bench` with and
without `--no-eyes` (three runs each, in turn, the medians): the four eyes, about 216 pixels wide each, add 0.001 ms
to the G-buffer and 0.001 ms to the lighting.
