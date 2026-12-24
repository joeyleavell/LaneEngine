# Outdoor

A valley of 4 x 4 km: hills, a level meadow, cliffs, mountains at its edge and a path through it,
under the atmosphere and clouds, with grass that bends in the wind and under whoever walks through,
and 360,000 trees and bushes: autumn woods of oak, maple and birch, conifers up the mountains, dead trunks between them, and on
the meadows drifts of daisies, poppies, asters and lupins. A brook
falls over two ledges into a lake.
It shows and measures [eng.terrain](../../eng/terrain/README.md), the
[grass](../../eng/render/README.md#grass), the [trees](../../eng/render/README.md#trees-and-plants) and the [water](../../eng/render/README.md#water).

**Bake the materials first.** They are not in the repository (37 MB). From the repository's root:

    lane build --target outdoor
    lane-out\outdoor\outdoor.exe

The first run bakes them, and the trees, from the `.lproc` files in `assets/materials` and `assets/plants`, then opens a window: hold
the right mouse button to look, WASD, E and Q to fly, Shift for speed, F to walk on the ground.

**Walk through it.** `lane build` in this folder, then `lane-out\walk\walk.exe`, or open
[Outdoor.lproject](Outdoor.lproject) in the editor and press Play: WASD walks, the mouse looks, the
left button runs, Space jumps. [src/walk.lane](src/walk.lane) is all its code. The character is
[Stroll](../games/stroll/README.md)'s.

**The land** is [assets/terrain/valley.lterrain](assets/terrain/valley.lterrain), a page of numbers.
Change them there, in the editor's Render Settings > Terrain, or with the editor's tools.

## Measuring

    outdoor.exe --bench                 a 40 s flight at walking height, up and back, at 1440p
    outdoor.exe --shot out.ppm --view 1 one picture; views 0 to 19 (10 to 14: the lake, the brook, its fall, in the spray, the lake's middle; 15 and 16: leaves close by, a crown; 17 and 18: flowers; 19: leaves against a low sun, with `--sun low`)
    outdoor.exe --prove --size 640x360  is the depth the same with occlusion culling as without
    outdoor.exe --mist-shots FILE       mist in seven views: FILE0.ppm to FILE6.ppm
    outdoor.exe --mist-bench            what it costs in each, by the frame with it and without
    outdoor.exe --air-bench --wind 5    what leaves, trails and butterflies cost: with and without in turn, in one run (3 minutes)
    outdoor.exe --ask-water             nanoseconds to ask for the water at a place

| Option | |
|---|---|
| `--quality low\|medium\|high\|ultra` | The engine's presets (default high) |
| `--sun` | `noon`, `low`, `overcast` or `clear` (no clouds) |
| `--mist` | With mist in the valleys; in the window, M lets it come and go |
| `--mist-amount`, `--mist-level`, `--mist-softness`, `--mist-pooling`, `--mist-grade`, `--mist-base` | Its settings ([Mist](../../eng/render/README.md#mist)) |
| `--mist-bank`, `--mist-paint` | A bank on the highest mountain; mist painted away from the lake and up the western slopes |
| `--mist-edge`, `--mist-edge-width`, `-height`, `-amount`, `-open` | A bank that hides the terrain's border, and its settings (open: 1 west, 2 east, 4 north, 8 south, added up) |
| `--mist-roll` | A shot's mist comes from none to all over its frames |
| `--mist-march` | The near part marched too, not in the froxel fog |
| `--mist-bench --view K`, `--passes` | One view (0 to 6; 7 to 10 have the border's bank); the passes that cost more or less with mist |
| `--wind M` | Meters a second, in place of the sample's 4 |
| `--air L,T,B` | How much drifts in it, 0 to 2: leaves, wind trails, butterflies (`1,0.5,1`; `0,0,0` for none) |
| `--season R`, `--season-at x,y,z` | A circle of spring so many meters wide, 12 m ahead of a shot's camera or there |
| `--season-from R`, `--season-soft M`, `--season-all S` | A shot's circle grows from that radius; its soft edge; the season elsewhere (0 autumn, 1 spring) |
| `--walkers N` | That many go in rings ahead of the camera, laying the grass down |
| `--move M` | A shot's camera goes sideways, meters a second |
| `--ahead M` | The same, forward |
| `--clip N` | A shot's last N frames, each to a file of its own: `out0000.ppm` and on |
| `--no-pictures`, `--tree-detail N` | Far trees by their leaves and hulls; how long trees keep detail, in place of the quality's (4: leaves nearly everywhere) |
| `--project FILE --land PATH` | Another project's land, with the materials its editor has baked |
| `--eye x,y,z --look x,y,z` | A view of one's own |
| `--no-plants`, `--no-grass`, `--no-water`, `--no-spray`, `--no-contact`, `--no-ao` | Without one thing |
| `--swell 0.3`, `--swell-length 12`, `--boats 6` | Waves on the lake, meters high and long, and boats that lie on them |
| `--foam 0.6`, `--sail 4` | Foam on those waves, and boats that sail so many meters a second |
| `--bench --view 14` | That view alone |
| `--far near\|far\|both` | Materials only, far map only, or both (the default) |
| `--range M`, `--far-from S` | Meters of full detail; samples a pixel from which the far map is taken |
| `--none` | Without the terrain: what the rest of the frame costs |
| `--occlusion auto\|always\|never` | Whether patches that others hide are left out |
| `--mirrors` | A ball and slabs of metal in the meadow and on the path |
| `--reflections none\|screen\|rays` | Where reflections come from; `rays` traces the terrain too |
| `--ray-ground N` | Samples around the camera that rays meet at full detail (default 96; 0: rays pass through the terrain) |
| `--edit` | A brush at work in every frame of the bench |
| `--bake` | Bake the materials again |
| `--validation`, `--size WxH`, `--frames N` | |
