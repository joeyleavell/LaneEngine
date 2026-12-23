# eng.water

Rivers, streams, falls, bays and ponds on a terrain: what they are, the beds they dig, and what
water there is at a place. [eng.terrain.land](../terrain/README.md#rivers-and-still-water) keeps them in the
`.lterrain` file, and [eng.render](../render/README.md#water) draws them.

```lane
water.build(&arena, &desc, &field, 0.0);                // from rivers and outlines; again when they change
let p = water.at_one(&w, time, place);                  // surface, depth, flow, slope, kind
water.at_many(&w, time, places[..], points[..]);        // the same for many, to the bit
water.near(&w, box_lo, box_hi)                          // cheap: .none, .still or .moving water in a box
```

## What one says

A **river** is up to 64 points, each `x, y, z` of the surface and a width, going downstream; `y` never
rises. A smooth line goes through them, so 10 to 30 m apart is enough, closer in bends. Two points
close together with a drop between them are a **fall**. It digs its own bed and banks unless `dig` is
false: for land that has them, or a quay of stone.

**Still water** is a level and an outline of up to 128 points. Water is where the land is under the
level, so the outline may reach under the shore, and the land draws the shoreline. It digs only
when told to. With `deep` and without `dig`, that is the depth told in place of the land's: for a basin
made of meshes.

A bay that goes to the horizon needs only an outline that goes far beyond the land. Take 40 km: at 9 km its
edge is seen from a hill. Past the land's end it looks deep, and answers with a depth of 5 m or more, never dry.

How it **looks**, for rivers and still water alike: `color` where it is deep (linear), `clear`, about how many meters
one sees into it (4), `ripple`, times what the wind makes (1; near 0 for a sheltered pool), and `foam`, how
deep it still foams at a shore (0.2 m; 0 for none).

A river that ends in still water slows down before it and comes to its level. Inside that water it digs if its
bed is lower, but builds nothing up: no banks run out into a lake.

How fast it runs follows from its slope: 0.25 m/s where it is level, 1.8 at a tenth, at most 8, measured along its
surface, all times the river's `speed`.

## Falls

A drop of 1 m or more that is steeper than a half is a fall: `Water.falls` has the lip, the foot, the way, the
width and the drop of each, up to 32. Under it the water is churned for a few widths (`Station.churn`).

A fall's bed is 0.35 m under its water measured across the fall, so `depth`, which is straight down, says more the
steeper it is. Where it lands the bed is dug back by a land sample and a half, or the ground, straight from one
sample to the next, would stand in the water.

`eng.water.spray` runs mist and drops at the foot of each by [eng.particles](../particles/README.md), as wide
as the fall and livelier the higher it is. The editor and the player do this themselves (`game.ParticleHost`);
nobody has to place an effect. Another program calls `spray.follow(&state, &system, &water)`, again
whenever the water may have changed.

## Asking

`at_many` only reads: no allocation, no lock, no scratch, so any number of threads may ask at once. A
point's answer depends on the point, the time and the water, never on the points asked with it or on
how many lanes the processor has, so a replay and a server get the same water. `time` is the
simulation's; until there are waves it changes nothing. A scene's water is `World.water`.

Waters that meet run into each other: a river gives way to the bay or the river it is in toward its
sides and its end, so height, depth and flow have no step there that would push a boat. Waters more
than a meter apart in height lie over each other instead, and the highest answers. What is below
`y - depth` is under the bed, and dry: a tunnel under a river.

`near` never misses water, and says more than there is at times. A body on `.still` water may
sleep; on `.moving` it may not. `revision` is another after each change.

Depth is the land's height under the surface, looked up when asked: sculpting needs no call here.

A grid finds the stretches of river near a point, and a 64 x 64 map of each outline tells most points
inside or outside at once; only a cell that the outline cuts walks its edges.

What asking costs, a point, on one thread (Ryzen desktop, 4,096 points at once in the outdoor
sample, `--ask-water`; other work ran on the machine at the time):

| Points | ns |
|---|---|
| Dry land | 14 |
| All in the lake | 33 |
| Lake, brook and land mixed | 48 |
| All in the brook | 100 |

## Modules

| File | |
|---|---|
| `water.lane` | `Desc` (rivers and stills as data) and `build`: the line, its slope and speed, the grid, the maps |
| `query.lane` | `at_many`, `at_one`, `point_at` (in spmd code), `near` |
| `search.lane` | The stretches of river near a point |
| `cover.lane` | Triangles over an outline and a river's two sides, to draw them |
| `falls.lane` | Where the falls are, and the churned water under them |
| `spray/` | Their mist and drops (`eng.water.spray`) |
| `lay.lane` | Digging beds and banks into a field, and painting them |

## Tests

`lane test eng/water` (half a minute): a river in its bed, over a fall and into a bay; many points at once
against each alone; waters that meet, without a step;
nothing built up in still water; falls, each once; given depths; and one digest of every bit, the same
at 4, 8, 16 and 64 lanes.
