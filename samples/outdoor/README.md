# Outdoor

A valley of 4 x 4 km: hills, a level meadow, cliffs, mountains at its edge and a path through it,
under the atmosphere and clouds, with grass that bends in the wind and under whoever walks through,
and 360,000 trees and bushes: autumn woods, conifers up the mountains, dead trunks between them. A brook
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
    outdoor.exe --shot out.ppm --view 1 one picture; views 0 to 14 (10 to 14: the lake, the brook, its fall, in the spray, the lake's middle)
    outdoor.exe --prove --size 640x360  is the depth the same with occlusion culling as without
    outdoor.exe --ask-water             nanoseconds to ask for the water at a place

| Option | |
|---|---|
| `--quality low\|medium\|high\|ultra` | The engine's presets (default high) |
| `--sun` | `noon`, `low`, `overcast` or `clear` (no clouds) |
| `--wind M` | Meters a second, in place of the sample's 4 |
| `--walkers N` | That many go in rings ahead of the camera, laying the grass down |
| `--move M` | A shot's camera goes sideways, meters a second |
| `--no-plants`, `--no-grass`, `--no-water`, `--no-spray`, `--no-contact`, `--no-ao` | Without one thing |
| `--swell 0.3`, `--swell-length 12`, `--boats 6` | Waves on the lake, meters high and long, and boats that lie on them |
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
