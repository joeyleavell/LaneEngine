# Redstone

18 holes in a red canyon, par 63 and 2.5 km. The river's floor is at 2 m, the shelves at 10 to 16, the rim at 62; one goes up through the rock by the eastern side canyon, a slot and a hidden valley, off the rim on the 15th, and home over the western shelves.

| Hole | Par | Meters | |
|---|---|---|---|
| 1 Red Carpet | 3 | 94 | Flat and baked: let it skip |
| 2 Wallflower | 3 | 97 | The river behind the basket, a wall on the left to come off |
| 3 The Notch | 3 | 102 | Up through a cut in the cliff, and left |
| 4 Warm Shoulder | 4 | 171 | Along the north wall, where the air rises on the left |
| 5 Rattlesnake | 4 | 164 | Between rocks and prickly pears, up the side canyon |
| 6 The Wash | 3 | 115 | Down a dry stream bed to the river |
| 7 Two Banks | 4 | 192 | Over the river at once, or along it and over at the end |
| 8 Echo Canyon | 5 | 265 | An S up the eastern canyon, right of the Joshua tree |
| 9 Stone Company | 3 | 89 | A slalom of hoodoos |
| 10 Bank Shot | 3 | 109 | A slot 12 m wide with a bend: off the wall is the good line |
| 11 Hidden Valley | 4 | 162 | 19 m up between cliffs |
| 12 Rimrock | 3 | 75 | Up onto the rim: high, or skip up short of it first |
| 13 Tightrope | 4 | 182 | A corner on the rim, left of the tree, the drop beside it |
| 14 The Butte | 3 | 62 | To a rock that stands by itself: the 45 m of air are for everyone |
| 15 The Long Way Down | 3 | 185 | 60 m down off the rim and over the river, some 16 seconds in the air |
| 16 Doorstep | 3 | 85 | 10 m up onto a ledge |
| 17 The Window | 3 | 113 | Through the arch |
| 18 Ride Home | 5 | 267 | Along the shelf, off it, and down the river |

A natural arch stands on the 17th, hoodoos on the 9th and here and there, a balanced rock on the 13th, a wind pump by the first tee, a rope bridge to the butte and a footbridge over the river on the 7th. All of it is solid.

## What plays differently

- **The ground** is baked: a disc skips and slides about half as far again as on mown grass, farthest on bare pans, cracked earth and rock. Sand by the river stops it. (`canyon_turf` in [src/at_canyon.lane](../src/at_canyon.lane))
- **Rock** gives a disc back: it keeps most of its speed along a wall and half of what it had into it, and flies on. A trunk stops it as anywhere. (`canyon_hit`)
- **Hot air** rises along walls that the evening sun is on, on holes 4, 5, 8, 13, 15 and 17: up to 2.6 m/s, in a strip 34 m wide. It carries what floats: Willow some 20 m farther, Comet hardly. Dust and straw go up in it, and vultures circle over it. It is weaker in the morning, at night and in fog and rain, and gone in a storm. The guide knows of it. (`canyon_air`)
- *Over the edge* is out of bounds, as on the cliffs: a disc that rests on a steep face goes back to the last safe ground it flew over. A disc on the canyon's floor inside the stakes is played from there.

## Making it

`course land canyon` and `python tools/make_scene.py canyon`, from [tools/canyon_holes.txt](../tools/canyon_holes.txt). The land is the engine's "Desert canyon", 62 m deep in place of 430. The notch, the slot, the valley, the wash and the gap under the arch are cut into it (`CUTS` in [tools/course/site_canyon.lane](../tools/course/site_canyon.lane): lines with heights, how wide, how steep the walls). Leveling a hole would wear the walls beside it away and fill the river: `finish_canyon` puts both back. At the land's edge the canyon closes and the ground is at 62.4 m, where the desert outside, with its mesas, joins it (`far_desert` in [tools/at_canyon.py](../tools/at_canyon.py)).

In the holes file, besides what [tools/holes.txt](../tools/holes.txt) explains: `saguaros x,z NUMBER RADIUS`, `span updraft x,z x,z` for a strip of rising air, and the things `arch`, `hoodoo`, `balanced` and `windpump`. A `bramble` here is prickly pear.

It has about 450 of the 1024 solids a scene has room for.
