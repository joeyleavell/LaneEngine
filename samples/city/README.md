# City

A town of 72 furnished houses, for LODs and occlusion culling: 16,144 entities, 15,956 meshes, 112
of them moving (people walk, carts roll). From a street nearly all of it is behind a wall; from the
edge of town, looking out over the meadow, nothing is.

```
lane build --target city
lane-out\city\city.exe                      # a window; the first run makes the meshes and textures
lane-out\city\city.exe --shot street.ppm --view 0 [--mode neither|lod|occlusion|both]
lane-out\city\city.exe --bench              # four modes, the camera's path and six views
lane-out\city\city.exe --prove [--show bits|shadows]
lane-out\city\city.exe --save               # writes scenes/city.lscene, for the editor:
lane-out\editor\editor.exe samples\city\City.lproject
```

In the window: Space flies the path, 1-6 hold a view, W A S D Q E and the right mouse button fly;
O occlusion culling, L LODs, F freezes the culling (fly on and look at what was drawn), P stops the
town, F1 the GPU profiler.

The meshes and textures are made by code (`app/assets.lane`: `eng.procgen` and the asset recipes, 43
assets in about 3 s on a Ryzen 9 5900X). Git holds only their recipes and materials; what they make,
some 79 MB with the cache, and the saved scene are ignored.

- `app/town.lane` lays the town out and moves it.
- `app/bench.lane` is `--bench`: GPU time by pass, draws, triangles and the CPU's time.
- `app/prove.lane` is `--prove`: a run made to break occlusion culling, drawn without it, with it and
  without it again, compared pixel for pixel. A fourth run draws from frozen lists and has to
  differ, so the comparison is known to see something. `--show bits` compares the depth buffer's
  bits and `--show shadows` the shadow maps', which have to be the same in every frame.

The results are in [eng.render](../../eng/render/README.md#occlusion-culling).
