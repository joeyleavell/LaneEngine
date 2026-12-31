# Castle Hill

Up olive terraces from a warm bay to a ruined hill fort, through its gate, over its walls and off its keep, and home under a broken aqueduct. 18 holes, par 64, 2450 m, between 3 and 76 m over the sea; wind from the southwest, off the water.

| Hole | Par | Meters | |
|---|---|---|---|
| 1 Salt Terrace | 3 | 92 | Along the lowest terrace, the bay on the left |
| 2 Olive Steps | 4 | 182 | Bends right and climbs 12 m over three old walls |
| 3 The Long Wall | 3 | 88 | Up beside the fort's outer wall, which sends a disc back clean |
| 4 Goat Road | 4 | 162 | Around the hill's shoulder between stone pines |
| 5 The Gatehouse | 4 | 157 | Up to the fort and through its gate, 5.6 m wide and 6.8 high; or through the fallen wall on the right, which is longer |
| 6 High or Low | 3 | 93 | From the bastion across the lower court to the upper: over the wall between them, or through its arch |
| 7 The Breach | 3 | 104 | Out through the gap in the east wall, and 15 m down |
| 8 The Round Tower | 3 | 96 | The basket stands in a tower without a roof: over its low front from above, or in by the fallen side |
| 9 The Keep | 3 | 118 | From the top of the keep, 36 m down to the terraces |
| 10 Oil and Stone | 4 | 166 | Down between the olives, right of the mando, and around the corner to the left |
| 11 Nine Arches | 5 | 262 | Down the valley and under the aqueduct: an arch is 9 m wide |
| 12 Lavender | 3 | 92 | Up between the rows, over a low wall |
| 13 The Avenue | 4 | 160 | 22 m down between two rows of cypresses |
| 14 Sailors' Chapel | 3 | 80 | Uphill to a basket inside a ruined chapel |
| 15 Smugglers' Drop | 3 | 114 | 24 m down to the shore |
| 16 The Strand | 4 | 157 | Along the beach, where the sand holds what lands in it |
| 17 The Temple | 3 | 75 | Between columns, with a little over 3 m from one to the next |
| 18 Evening Bell | 5 | 252 | Right of the mando, around the corner and home to the bell wall |

## What plays differently

- **Stone**: a disc comes off a wall clean, with most of its speed along it and half of that into it. Trees stop one as anywhere.
- **Paving** in the fort's courts: a disc skips far and slides on. Come in low and early, or high and soft.
- **Dry grass** off the fairways grabs what lands in it; **sand** more so.
- **Beside a wall** one steps aside for the arm, on the disc's side of it and no nearer to the basket if that can be. From on top of a wall one steps down.
- **After dusk** torches burn on the gate, in the courts, at the chapel and at the bell.

All that stands there is solid, as it looks: merlons, broken arches, columns and the larger fallen stones too. Banners, slits, bands of cut stone and stones under a hand's height are not.

## How it is made

- `tools/castle_holes.txt`: the holes. `tools/course/site_castle.lane`: the land, with the hill, its terraces and the courts leveled in it. The fort's place and heights are both there and in `tools/at_castle.py`, which builds what stands there: change them in both.
- After a change: `lane-out/course/course.exe make castle`, `python tools/make_scene.py castle`, and `lane-out/course/course.exe picture castle` for the map, which draws the walls from `tools/castle_walls.txt`.
- About 900 solid boxes, of the 1024 a scene may have. One is 40 m long at most (`Block`); `Building.block` splits a longer one.
- `src/at_castle.lane`: the ground, the bounces, where one stands beside a wall, and the torches.
