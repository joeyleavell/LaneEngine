# Moonglade

Eighteen holes by moonlight, par 62, 2.3 km: off a round hill, up the northeastern height, west along the north, down the west and home along the south to a glowing tree that stands high over everything. It begins at 23:30 with a clear sky and a big moon; the time and the weather chosen in the menu here are kept for this course alone.

| Hole | Par | Meters | |
|---|---|---|---|
| 1 Moonrise | 3 | 85 | Down off the hill, with a first cap to the right of the line |
| 2 The Weepers | 3 | 74 | A lane between weeping trees |
| 3 Glass Water | 3 | 100 | Across the glowing pond, around it on the right, or onto the cap before it |
| 4 Moth Bend | 4 | 161 | A bend to the left, with a cap inside it |
| 5 Toadstool Stair | 3 | 92 | 13 m up, beside four steps of mushrooms |
| 6 Crystal Crown | 3 | 86 | To a mound among crystals: what comes in low rings on them |
| 7 Falling Star | 3 | 109 | 14 m down, over the spores |
| 8 Wood's Breath | 4 | 172 | Two clearings where the wood breathes out |
| 9 The Old Ring | 3 | 90 | In at one gate of the standing stones and out at the other, or around them |
| 10 Sleepwalker | 5 | 288 | A long bend to the left over a belt of moss |
| 11 The Drum Line | 3 | 91 | Five caps across the whole way: over them, or off them |
| 12 The Nursery | 3 | 78 | A basket in a hollow full of small mushrooms |
| 13 Moss River | 4 | 184 | Right around the deep moss, or left and narrow |
| 14 Moon's Eye | 3 | 97 | To the far shore, 40 m over the water |
| 15 Weightless | 3 | 89 | A basket under rising air: throw lower than it looks |
| 16 The Sentinels | 4 | 166 | Seven standing stones down the middle |
| 17 Leap | 3 | 95 | Over the thorns, around them on the left, or off the cap |
| 18 The Great Tree | 5 | 276 | Left and left again, home to the light |

No hole needs a cap. The water on the 14th is the one carry that has no way around it.

## What is different here

- *Bouncing caps* are pink, and nothing else is. A disc that comes down on one goes up again, stays as flat as it came, keeps its line and gets its spin back: a slow putter or midrange flies some 30 to 40 m on, while a fast driver fades hard. So a soft throw onto the cap is the clever one. The guide shows the bounce when it is within what the guide tells.
- *Spores.* Where amber lights rise out of a puffball, so does the air, 12 m about it and 17 m up. A disc through it comes some 4 m higher and flies about 5 to 11 m farther, slowly breathing with time, the same for everyone.
- *Deep moss*, dark teal, takes a disc in where it lands: no skip, hardly a hop or a roll. It lies beside all the ways, and in belts on the 10th and 13th.

## What stands here

The glowing tree by the last basket, a ring of ten standing stones with two gates on the 9th, seven stones on the 16th and two by the tree, tall crystals about the 6th, and the mushrooms. All of it is solid.

## Making it

`course land moon`, then `make_scene.py moon`; [tools/moon_holes.txt](../tools/moon_holes.txt) has the holes and says what each line of its own is. A cap's number is its radius and height, each in tenths of a meter; the game reads it from the entity named "Bounce cap" and its scale ([src/at_moon.lane](../src/at_moon.lane)), and warm air from one named "Spore vent".
