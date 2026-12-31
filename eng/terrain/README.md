# eng.terrain

Land: hills, cliffs, meadows and paths, up to 16 x 16 km in memory and 65 x 65 km
read as one goes, as one field of heights that is
drawn, walked on, sculpted and saved from the same numbers. `eng.render` draws it
([render's README](../render/README.md#terrain)), `eng.collision` answers rays and sweeps
against it, the editor and its tools shape it.

```lane
var l = &mem.alloc(&arena, land.Land, 1)[0];
land.load(&arena, &pool, "assets/terrain/valley.lterrain", l);     // or land.make from numbers
let s = terrain.surface_at(&l.field, x, z);                        // height, normal, hole
let r = terrain.stroke(&l.field, { kind = .raise, radius = 12.0, amount = 3.0, .. }, a, b);
collision.set_ground(&level, terrain.ground_of(&l.field, 0, collision.SOLID));
render.set_terrain(&renderer, &l.field, layers[..]);
```

## What is stored

| | Size | Where |
|---|---|---|
| Height | R16, one a sample, `y = origin.y + h * range / 65535` | CPU and GPU |
| Paint | u8: material (5 bits) and strength (3 bits), 0 where nobody painted | CPU |
| Ground | u8: the material that won there and by how much, the rules and the paint together | GPU |
| Bounds | lowest and highest height of each 16 x 16 patch, and of the patches of every coarser level | both |

Normals, slopes and tangents are worked out from the heights where they are needed. At 1 m a
sample, 4 x 4 km takes 32 MB of heights and 16 MB of ground on the GPU. A range of 512 m gives
steps of 8 mm.

Samples lie in tiles of 256 x 256, each on its own: a table says which slot a tile is in, and
nothing else knows. Only tiles that changed are sent to the GPU (the rows that changed) and
saved. A land larger than memory reads its tiles as one goes ([Large lands](#large-lands)).

The cell between four samples is two triangles, split along (0, 0)-(1, 1): what is drawn
nearest the camera, and exactly what everything collides with.

## Modules

| Module | |
|---|---|
| `eng.terrain.data` | The layout shared with shaders: `Grid`, sample addressing, slopes, the quadtree, the rules (`ground_at`) |
| `eng.terrain` | `Field`: making one, `shape` (land from numbers), brushes, paths, `surface_at`, `layer_at`, the collision `Ground` |
| `eng.terrain.scape` | Landscapes worn by water, their presets, stamps, and the rivers out of their drainage |
| `eng.terrain.land` | A terrain as a file: text plus a file of heights and one of paint a tile; undo; heightmap import |
| `eng.terrain.mount` | A scene's terrain (`environment.terrain`) loaded, given to the world and shown: the editor and the player |

## Landscapes

`eng.terrain.scape` makes land that water has worn: ridges with branching valleys, fans and flat
floors, and what noise cannot do (dunes, canyons, volcanoes, fjords, deltas). A landscape is a kind,
a seed and a few sliders (`Scape`); `presets` are named ones with the ground materials that suit them.
The same numbers give the same land on every machine and any number of threads. A 4 x 4 km land takes
5 to 15 seconds on all cores.

In a `.lterrain` it stands in place of `shape`:

    "landscape": {"preset": "Alpine peaks", "kind": "alpine", "seed": 7, "water": true,
                  "sliders": {"height": 700, ...}},
    "stamps": [{"kind": "crater", "x": 200, "z": -350, "turn": 0, "size": 1200, "height": 150,
                "blend": 0.3, "level": 0.6, "seed": 1, "water": false}]

**Stamps** (`mountain`, `ridge`, `hill`, `volcano`, `crater`, `mesa`, `cliff`, `cirque`, `lake`, `bend`)
lie on any land, also on one from `shape`, and stay a list: move or turn one and the land is laid
again. What was sculpted stays on top of both, as a difference to the land under it.

**Ground that follows.** With a land come four masks, and a layer's `rule` can ask for them, each
`[from, to]` with `mask_soft`: `wet` (near water, 1 in it), `silt` (what water laid down), `scree` (what
fell from cliffs) and `patch` (the kind's own: a field, a band of rock, an old lava stream). Plants
follow the layers they grow `on`. On other lands the masks are 0.

With `water`, rivers and lakes come out of the drainage as the engine's own. They are marked
`"made": true` and follow the land until one is changed by hand; then all are the user's.

`tools/landview` makes pictures of a preset without a window: `landview sheet out.png "Fjord"`.

## Materials: rules, then paint

Up to 31 layers, each a material and a rule: how much it wants a sample by slope, by height, by
hollow or crest, broken up by noise. The layer that wants a sample most gets it, and the margin is
kept as its strength. Paint overrides the rules, and its strength falls evenly over a brush's edge:
where two strengths meet says where between the samples the edge runs, so a path's edge is
smooth though samples are 1 m apart.

The CPU answers `layer_at` with the same function the GPU runs, from operations that give the
same bits on both ([eng.procgen](../procgen/README.md)), so no copy of the result is kept for it.

## Grass

`grasses` of the file are up to 8 kinds of grass, each a name, a shape and colors (`data.Grass`,
`land.grass_fields`), and a layer's `grass` names the one that grows on it. To thin it by hand, or
grow another kind in one place, paint a layer with the same material and another grass: the brush,
undo and files are the paint's, and no other map is stored. Blades exist only on the GPU, for a frame
([how](../render/README.md#grass)); game code asks `layer_at` what grows somewhere.

## Trees and plants

Foliage painting publishes each changed dab synchronously before the next draw. `mount.follow`
and `mount.show_plants` include collision in that update. The old `hurry` call and `show_plants`
timing argument are gone. Height sculpting still defers plant growth until brush release.

Ground and map revisions select tiles for procedural growth. Hand placement, removal and their
undo steps also invalidate affected tiles without reloading models. The mount publishes changed
[plant ranges](../plants/README.md#editing-a-stand) to rendering and collision together.

`plants` of the file are up to 32 sets, 128 kinds in all ([eng.plants](../plants/README.md)): where they grow, by slope, height,
patches and ground material, and which models, how many of each, how large and in what colors.

```json
{"name": "wood", "spacing": 5.5, "amount": 0.8, "slope": [0, 0.5], "on": [2],
 "kinds": [{"model": "assets/plants/oak.glb", "bark": "assets/materials/bark.lmat", "leaves": "oak", "share": 3,
            "size": [0.75, 1.35], "tints": [[0.42, 0.29, 0.055], [0.31, 0.085, 0.025]]}]}
```

`on` names layers by number. A set that grows on one layer only follows it: paint forest floor, and the
wood grows there; paint a path, and it makes way. `tints` are the colors a tree's leaves lie
between, another for each tree. `leaves` is their shape: `oval` (when it is left out), `oak`, `maple`, `birch`, `needles`,
`daisy`, `poppy` or `spike`; conifers want `needles`. `"picture": "assets/materials/oak leaves.lmat"` puts that cut-out material on
the model's leaf cards instead; a model whose material 1 is a cut-out has it without being told. `"give": 0` is a plant no wind moves. A set's `drifts` (0 to 1) keeps its kinds to patches of their own,
as flowers grow. `solid` (default true): its trunk stands in the way.

[Sizes by place](../plants/README.md#where-they-stand): a set's `"stretches": 0.6, "stretch_width": 200` makes parts of a wood old and tall and others
young and low, `"rim": 0.25, "rim_width": 12` lets it step down at its edge, and a kind's `"giants": 0.012, "giant_size": [2.0, 2.4]` puts a
few very large ones among the others. Left out, sizes are by chance within `size` alone.

Where a brush set how many there are, the set's map holds for that tile in place of its rule:
`valley.tiles/x_z.NAME.density`. Single ones by hand are lines in `valley.placed`: `wood/oak 12.5 -7.25 90 1.2`
(x, z, degrees, size). Both are written only when there are any.

## Seasons

A scene has a [season](../render/README.md#season), 0 to 1: one everywhere (`season_outside`) and one in a circle
(`season_inside`), which a game may change every frame. The land says what it is at 1:

```json
"layers": [{"material": "assets/materials/meadow.lmat", "grass": "meadow"},
           {"material": "assets/materials/forest.lmat", "season_layer": 0}],
"grasses": [{"name": "meadow", "season_root": [0.016, 0.04, 0.008], "season_tip": [0.115, 0.25, 0.04]}],
"plants": [{"name": "wood", "on": [1], "kinds": [
   {"model": "assets/plants/oak.glb", "tints": [[0.42, 0.29, 0.055]], "season_tints": [[0.12, 0.22, 0.035]],
    "season_leaves": [0.2, 1.0]},
   {"model": "assets/plants/daisies.glb", "leaves": "daisy", "season_from": 0.3}]}]
```

`season_layer` is the layer (by number) whose material and grass a layer has at 1. `season_leaves` is the share of its leaves
that a plant has at 0 and at 1. `season_from` (over 0) is for what is there only from that season on. (A trunk stands in the way
at every season: `"solid": false` for those.) A grass's `season`
(0 to 1; 1 when a season's color is given) says how far it takes those colors on. All of it only changes looks:
`layer_at` answers the layer the ground is at 0, and a set grows `on` that one.

## Rivers and still water

`water` of the file are up to 16 rivers and 16 bays, lakes or ponds ([eng.water](../water/README.md)):

```json
"water": {
  "rivers": [{"name": "brook", "points": [[-240, 64, 60, 5], [-60, 62, 30, 7], [-56, 57, 30, 8]], "bed": 4}],
  "still": [{"name": "bay", "level": 0, "outline": [[-900, 400], [900, 400], [900, 2000], [-900, 2000]]}]
}
```

A river's bed is dug and painted again whenever the land is made from its numbers, as paths are. Tiles
that were sculpted keep their heights, and get new beds dug into them; an old bed there stays until
it is sculpted away. Trees do not grow in water; grass does, unless `bed` names a layer without any.
`color`, `clear`, `ripple` and `foam` say how each looks ([eng.water](../water/README.md#what-one-says)).
`swell`, `swell_long` and `swell_from` give still water [waves](../water/README.md#swell) that lift what floats,
and `wave_foam` [foam](../water/README.md#foam) on them, at the shore and round ships.
`land.wet` is what to ask where water is.

## Large lands

With `"streams": true` in its `.lterrain`, a game has only the tiles around the camera in memory and
on the GPU (`eng/terrain/land/stream.lane`). The editor still loads the land whole, so sculpting and saving
are as with any other.

- **The tiles' file.** The first start makes it from the whole land, in `.cache/kept/tiles-*.parts`:
  every tile's heights, its ground with rules and paint worked out, and its plants, and the same of every
  2nd, 4th .. 64th sample. It is made again when the land's file or its tiles change, not when the game
  is built again. 64 x 64 tiles take 1.2 GB, 4 GB of memory while it is made, and about 4.5 minutes on 24
  threads. The folder `.cache` is not in a package: a player's first start would make it too.
- **What is there.** Each coarseness has the tiles within 3 to 6 of its own around the camera, by the quality;
  the coarsest are always there. A tile that is not has a coarser one in its place (`Field.slots` says
  which), so what is late looks rough and nowhere is a hole.
- **When.** A thread reads. One tile a frame goes to the GPU, up to 8 after a jump; before the first
  picture all of them are waited for (0.1 s).
- **Collision** asks for the land's own samples with `collision.come_near(level, at, reach)` before its
  queries, so they answer the same in every run. Further out it meets the coarser ones. Something that
  asks far from the camera without it (navigation, a bullet's far end) gets those too.
- **Plants** are on the finest tiles only, so none is further than about 6 km, and with a sample every 4 m about 3 km.
  A layer's `"woods": [r, g, b]` colors its ground from afar as the trees on it would, so a wood does not end there. There can be any number on
  the land. The editor, which has it whole, stands the first 1,048,576 and says how many it left out.
- `"cell": 16` in `"landscape"` is the meters of the cells that it is worn in; without it a large land has
  1/2048 of its side, too coarse for valleys.

Not there: 16 rivers are the most for a whole land, however large. The world's origin does not move with
the camera: positions are in steps of 2 mm from 16 km on and 4 mm from 33 km on, where shadows on a
cockpit get stripes. So 64 tiles of 4 m a sample around the origin are as far as it goes.

## Files

`valley.lterrain` is text a person or an agent can edit: extent, `shape` (seed, hills,
mountains, cliffs, a level meadow), `layers`, `grasses`, `plants`, `water`, and `ways` (paths, laid again whenever the land is
shaped; one with a `level` is dead level at that height, for a runway or a yard). Beside it, `valley.tiles/` holds `x_z.r16` and `x_z.paint` for tiles that were
sculpted or painted by hand, and only for those: land made from numbers costs a kilobyte.

`land.read_heightmap` reads 16-bit gray PNGs and square `.r16`/`.raw` files; `lay_heights` lays
one over the terrain, stretched to fit.

## Collision

`collision.Ground` is a view of the field: rays, sweeps and overlaps walk its patches by their
bounds and test the cells they reach. Hits name the triangle (`collision.is_ground`), and
`collision.triangle_of` gives its corners. A character walks on it like on any level. Holes are
samples painted `HOLE`: no triangle touches them, drawn or solid.

Trunks are part of it (`collision.Trunks`): a hit on one is ground too, `collision.is_trunk` tells, and
`plant_of` says which plant. [Navmeshes](../nav/README.md) have a hole
around each, and are made anew where trees change in the editor.

Rigid bodies rest on it, fall through its holes and wake when it is sculpted
([eng.physics](../physics/README.md#terrain)).

## Tests

`lane test eng/terrain` (about 2 minutes) checks the collision against the same triangles in a
plain level: rays, sweeps, overlaps, a walk up a slope and into a wall. `lane test
eng/terrain/land` (some minutes) checks files, undo, ways, grass, trees and water.
