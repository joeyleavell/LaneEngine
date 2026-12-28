# eng.procgen.places

Whole places from one name: a land worn by water, its ground and grass, what grows and lies there, and
the light, weather and season over it. The Nature shelf (Whole places), the agents' `use_place` and
`landview place` read the same list.

```
let s = places.shelf(&arena);
let p = places.named(s, "Oak wood");
places.write_files(s, p, project_dir);   // the .lproc files it is baked from; nothing is written over
places.whole_land(s, p, &land);          // a terrain of its own, or
places.lay(s, p, &land, false);          // only its ground, grass and plants, on a land that is there
places.light(p, &env);                   // sun, sky, mist, wind, season
```

What comes out is an ordinary terrain with ordinary files and settings. Nothing remembers the place.

| File | |
|---|---|
| `places.lane` | `Place`, `Stand`, `Grower`, `Weather`, and the helpers a place is written down with |
| `woods.lane`, `cold.lane`, `open.lane`, `warm.lane` | the places |
| `lay.lane` | their files, land, light and scene |

A new place: a function like those in `woods.lane`, from a landscape of `eng.terrain.scape`, looks of
`eng.procgen.materials` and presets of `eng.procgen.nature`. To look at it without a window:

```
landview place C:\some\folder "Oak wood"
outdoor --project C:\some\folder\Landview.lproject --scene Oak_wood.lscene --shot C:\pics\oak --eyes "0,1.7,0,40,2,-20"
```

`--eyes` takes eye and look as x, meters over the ground (or the sea), z; more of them after `;`. The
shelf's picture is `editor/places/<name>.jpg`, 640 x 360, of the place's first view.

A land holds about a million plants: past that, the last sets stay out of a part of it. `landview`
does not say so; look at the far corners too.
