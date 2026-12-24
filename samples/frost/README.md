# Frost

See-through materials that blur what is behind them ([the renderer's notes](../../eng/render/README.md#frost)).
From left to right: a sheer silk cloth (blended, frost 0.7 from glTF `extras.frost`, with
light through it), a frosted pane (glTF transmission with roughness 0.8) and a clear one
(roughness 0.05). Each has a porcelain sphere a hand's width behind it and a copper one an
arm's length behind, and a lit wall far behind. A brass rod touches the cloth from behind and
a teal pillar stands in front of the frosted pane: the rod stays sharp, and no halo shows
around the pillar.

Open [Frost.lproject](Frost.lproject) in the editor, or from the engine root:

```powershell
& $env:LANE build --target sponza
.\lane-out\sponza\sponza.exe --project samples/frost/Frost.lproject --scene scenes/frost.lscene --eye 0,1.6,5.2 --target 0,1.3,0
.\lane-out\sponza\sponza.exe --project samples/frost/Frost.lproject --scene scenes/frost.lscene --eye 0,1.6,5.2 --target 0,1.3,0 --no-frost
python samples/frost/bench.py
```

`--no-frost` draws it as before frost (Quality.frost_levels 0). `python build_frost.py`
writes the model and the scene again.

## Cost

Not measured yet: run `python samples/frost/bench.py` on a quiet PC (it takes the bench lock).
Early, noisy runs at 2560 x 1440, High, gave 0.035 to 0.09 ms for the stack and about
0.017 ms for reading it in the count and the classification.
