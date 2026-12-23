# Sky showcase

A lake valley under the physically based atmosphere, with mountains out to 25 km.
Open [Sky.lproject](Sky.lproject) and turn the sun: select **Sun**, or drag its
direction in the environment's **Sky** section.

| Sun elevation | What to look at |
| --- | --- |
| 35° and up | Blue overhead, whiter at the horizon; far ridges fade to blue |
| 5 to 15° | Warm light through more air, the glow of haze around the sun |
| 0 to 2° | Orange along the horizon, and the last light on the peaks |
| -5° | Dusk: ozone's purple, and the lanterns take over |

Its sky is fair weather cumulus under a little cirrus. Pick another in Render Settings >
**Clouds** > Weather, or change a layer's kind, cover and wind there. The clouds shade the
valley, the haze and the mist, and the spheres and the lake reflect them.

The row of metal spheres goes from mirror to matte, and the last is chalk: all of
their ambient light and reflections come from the sky and follow the sun. The mist
over the lake is the froxel fog, which lies on top of the distance haze.

`python build_sky.py` makes the model and the scene again (about 20 seconds,
standard library only). To measure, from the engine root:

```powershell
lane-out\sponza\sponza.exe --bench --1440p --project samples/sky/Sky.lproject --view 0
```

Add `--sunset` to move the sun every frame.
