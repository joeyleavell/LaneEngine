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

**Still water** is a level and an outline of up to 128 points; a land has up to 128 of them. Water is where the land is under the
level, so the outline may reach under the shore, and the land draws the shoreline. It digs only
when told to. With `deep` and without `dig`, that is the depth told in place of the land's: for a basin
made of meshes.

A bay that goes to the horizon needs only an outline that goes far beyond the land. Take 40 km: at 9 km its
edge is seen from a hill. Past the land's end it looks deep, and answers with a depth of 5 m or more, never dry.

How it **looks**, for rivers and still water alike: `color` where it is deep (linear), `clear`, about how many meters
one sees into it (4), `ripple`, times what the wind makes (1; near 0 for a sheltered pool), and `foam`, how
deep it still foams at a shore (0.2 m; 0 for none).

## Swell

`swell` gives still water four long low waves that lift what floats: meters from trough to crest, 0.1 to 0.3 for a
harbor or a lake, 1 and more for an open sea; 0, as it is unless told, for none. `swell_long` is the longest, from crest to crest (0: 45
times the height, 8 to 300 m), and `swell_from` the degrees they come from, as the wind's: 0 north (-z), 90 east.
The scene's wind does not steer them: physics and a server know no scene.

They run at the speed that waves of their length have in deep water, and only lift: the surface goes up and
down in place, so what is asked at a point needs no search. An answer's `y`, `slope` and `flow` have them.

They die away toward shores and quays, where the water is under six crests deep; at the edge of their
outline; and where a river comes in, so that waters which meet have no step there. A map of cells of 2 m, 512 a
side at most, says how much is left, made with the water. **Land sculpted later moves the shore at once, but not this map**, until the water
is built again (the editor does that with any change to the water). Two bays that share an edge at one level are level along
it.

## Foam

`wave_foam`, 0 to 1, gives still water foam where it moves: white crests on its swell, with lace behind them that thins
as they move on; waves that come in, break and run up the shore, with a white edge and wet ground behind it; a
ring round [ships](#ships), and a wake behind those that sail. 0, as it is unless told, for none. More wind and
higher waves make more of it: 0.3 is a harbor on a fair day, 0.6 a bay in a breeze, 1 a storm. Without a swell only
ships make any.

It is for the picture alone. What `at_many` answers does not know the waves that run up a shore: they stand up to 0.7
of the swell's height over it, near the shore. The outline has to reach that much farther under the land, or the
water ends there. How far each place is from the shore is a map on the cells of that of the calm (`Water.shore`), made with
the water where it has a swell and foam.

`foam` is another thing: how deep any water still laps white at what stands in it.

## Ships

A lake's surface goes through a ship that floats in it. `eng.water.hull` says where it does not: a box in the ship's
space, narrower toward the bow (+z) and the stern, `hull.place`d where the ship is. [The renderer](../render/README.md#water)
draws no water inside, and `hull.is_inside` asks the same on the CPU. In a scene it is an entity's
[dry hull](../scene/README.md). `at_many` does not know ships: inside one it answers with the lake.

## Rivers into still water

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
simulation's, and moves only a swell: in a step, the time at its end. A scene's water is `World.water`.

Waters that meet run into each other: a river gives way to the bay or the river it is in toward its
sides and its end, so height, depth and flow have no step there that would push a boat. Waters more
than a meter apart in height lie over each other instead, and the highest answers. What is below
`y - depth` is under the bed, and dry: a tunnel under a river.

`near` never misses water, and says more than there is at times. A body on `.still` water may
sleep; on `.moving`, which water with a swell is, it may not. `revision` is another after each change.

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
| All in the lake, with a swell | 68 |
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
| `waves/` | The four waves (`eng.water.waves`), one code for this and the shader |
| `hull/` | The inside of a ship, where no water is drawn (`eng.water.hull`) |
| `calm.lane` | How much of a swell is left where |
| `shore.lane` | How far the shore is, for the waves that run up it |
| `lay.lane` | Digging beds and banks into a field, and painting them |

## Tests

`lane test eng/water` (half a minute): a river in its bed, over a fall and into a bay; many points at once
against each alone; waters that meet, without a step;
nothing built up in still water; falls, each once; given depths; a swell whole in the open and gone at the
shore and a river's mouth; how far the shore is; and digests of every bit, with and without a swell, the same at 4, 8, 16 and 64 lanes.
