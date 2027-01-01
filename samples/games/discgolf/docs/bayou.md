# Lantern Bayou

Eighteen holes in a mangrove swamp, par 60 and 1.8 km, a loop that is walked over boardwalks with lanterns. There is water on nearly every hole and little room, so it asks for accuracy, not for power.

| Hole | Par | Meters | |
|---|---|---|---|
| 1 First Lantern | 3 | 70 | Planks down the middle over an inlet, dry all along the left |
| 2 The Low Roof | 3 | 62 | Under three live oaks and a leaning trunk: low and flat |
| 3 Stepping Stone | 3 | 89 | An island halfway, or all of it in one |
| 4 The Stilt House | 4 | 160 | The house stands in the corner of the bank; its porch can be landed on |
| 5 Lily Island | 3 | 51 | Over the lilies to a small island |
| 6 High Boards | 3 | 92 | Off a deck 4.6 m up |
| 7 Cypress Nave | 3 | 78 | Planks between two rows of cypresses, or by the island on the left |
| 8 River's Bend | 5 | 263 | Around on the bank, or across the bend by an island |
| 9 Rowboat Landing | 3 | 47 | A narrow spit with a boat moored at its end |
| 10 Mud Season | 4 | 161 | Five wallows, and planks past them |
| 11 Willow Curtain | 3 | 66 | A gate between two willows |
| 12 The Long Pier | 3 | 73 | The basket is at the pier's end; the bank goes around to the pier |
| 13 Cypress Knees | 3 | 59 | Five cypresses, and mud among them |
| 14 Crooked Walk | 4 | 143 | A boardwalk zigzags from islet to islet |
| 15 Frog Choir | 3 | 92 | Over the marsh, or by the bank on its right |
| 16 The Needle's Eye | 3 | 52 | Between two trunks that lean on each other |
| 17 The Ferry | 4 | 176 | Around over the islands, or across by an islet and the ferry |
| 18 Last Light | 3 | 96 | Home from island to island |

## What is different here

- *Boards count as land*: a disc that stops on a boardwalk, a deck, the pier or the porch is played from there. They are smooth, so it skips and slides on, and may slide off into the water. A disc that goes into the water after boards comes back to them.
- *Mud* stops a disc dead: the dark wallows of holes 10 and 13, and the shore below the grass. The mown ground is a little slower than in the wood.
- The lanterns burn by day and light the planks after dusk. Fireflies come with the evening, frogs call from the water, more of them in the dark.

## How it is made

From [tools/bayou_holes.txt](../tools/bayou_holes.txt), whose head says what each line means:

```
lane-out\course\course.exe land bayou
python tools/make_scene.py bayou
```

The land, water, paint and plants are in [tools/course/site_bayou.lane](../tools/course/site_bayou.lane), all that is built there and the light in [tools/at_bayou.py](../tools/at_bayou.py), what the game does its own way there in [src/at_bayou.lane](../src/at_bayou.lane). `course make bayou` also bakes plants, materials and sounds that are new; `course picture bayou` paints `maps/bayou.png`.

- The water is one still square at height 0. The ways of the holes and their islands are about 1 m over it (`isle`, `span bank`); boardwalks are 1.15 m over it.
- Each boardwalk from a basket to the next tee is laid by `make_scene.py`, not by the holes file.
- A solid box named `Planks` is what the game takes for boards (at most 128 of them), an entity named `Lantern light` for a lantern's light (at most 160).
