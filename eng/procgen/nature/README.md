# eng.procgen.nature

Trees, plants and rocks from sliders, with their pictures. A **recipe** makes a mesh or a picture from numbers; a
**preset** is a recipe with its sliders set, a seed, and a look for each of the mesh's materials. The Nature shelf, the
agents' tools and `natview` all read the same list (`nature.presets`). Whole places made of them: `eng/procgen/places`.

```
lane build --target natview
lane-out\natview\natview.exe out.png oak birch --post --seeds 3        what they look like, without a window
lane-out\natview\natview.exe out.png "mossy boulder" --view close --light behind --set moss 0.8
lane-out\matview\matview.exe out.png "oak leaves"                      a picture by itself
```

## Files

| | |
|---|---|
| `nature.lane` | `Preset`, `add_preset`, and the lists |
| `leaves*.lane` | Pictures of leaves and twigs |
| `trees*.lane` | Trees, and barks |
| `rocks*.lane` | Rocks, boulders, cliffs |
| `flora*.lane` | Bushes, flowers, grasses, mushrooms, cacti, crops |

All files of the folder are one module: a function's name must be the only one of its kind, so start private names with
what the file is about (`oak_`, `cliff_`).

## Rules

- **Meters, y up**, the foot at the origin, on the ground y = 0; what goes into the ground reaches below it. Life size.
- **The seed is the .lproc's**: `m.seed` (`job.seed` in a shape field). It is not a slider. Another seed is another one of
  the same kind, never a broken one; the same seed is the same mesh on every machine.
- **At most 48 sliders** and 240 bytes for a mesh, 24 numbers and 88 bytes for a picture. Each has `@range` and `@label`, and
  labels that belong together start with their group and a colon: `"Shape: Height"`, `"Leaves: Size"`. Group words: Shape, Trunk,
  Branches, Roots, Leaves, Bark, Flowers, Surface, Detail.
- **A `simplify` slider**, 0 to 1 (`"Detail: Simplify"`), wherever it makes sense: 0 realistic, 1 low-poly.
- **Slots.** A tree's or plant's materials: 0 wood or stems, 1 leaf cards, 2 and 3 other solid parts (petals, fruit, caps, dead
  wood). A rock's: 0 its stone, 1 what lies on it.
- **A leaf card** is a separate piece of one or two quads (4 triangles at the most), sharing no vertices with another, with UVs on one cell of
  the picture. Whoever draws plants by the thousand takes these out of the mesh and draws them its own way.
- **A leaf picture is an atlas of 2 x 2 cells**, four different ones of the same kind (a twig with leaves, a frond, one large leaf).
  In each cell the stem comes in at the middle of the lower edge (v largest) and grows up to smaller v; nothing touches the cell's
  edge. The color goes on under what is cut away, so that edges have no dark rim. The picture has `opacity` in its channels, and its
  `.lmat` comes out as cut-out and two-sided.
- **A leaf picture's size in life** is its recipe's `span` ("Twig: Size, m"): what one cell shows, in meters. A card as large as
  that has leaves of the right size; `leaf_span(name)` gives it for a look.
- **Normals of leaves** point as the crown's surface does (`quad_lit`), not as each card does: a crown is lit as one soft thing.
- **Bark** has UVs in meters (`uv_scale` or `quad_uv`), v along the branch, and goes a whole number of times around.
- **Budgets**, closest view: pebble 50 to 200 triangles, boulder 1,500 to 5,000, cliff piece 5,000 to 20,000, flower or fern 50 to 400,
  bush 500 to 2,000 and leaves, tree 3,000 to 10,000 of wood and at most 8,192 leaf cards.
- A mesh in under half a second, so that a slider can be dragged.

## Rocks

| File | Recipe | What it makes |
|---|---|---|
| `rocks_stone.lane` | `stone` | One stone, from a pebble to a boulder |
| `rocks_cliff.lane` | `cliff` | Walls in pieces that join: straight, corners, overhang, ledge, upper edge |
| `rocks_columns.lane` | `rock_columns` | Basalt columns, broken off in steps |
| `rocks_heap.lane` | `stone_heap` | Many stones: heaps and beds that fell and settled, cairns, rows, walls with mortar |
| `rocks_land.lane` | `landmark` | Sea stack, arch, hoodoo, mesa, standing stone, cave, stalagmites, stalactites |
| `rocks_crystal.lane` | `precious` | Crystals on a stone or in a hollow one; ore in veins, nodules or a seam |

`rocks_form.lane` has the shapes they share, `rocks_wear.lane` what time does to any of them (it breaks along its joints, beds
weather, cracks open, holes, roughness, then moss and snow on top), `rocks_skin.lane` the colors: the kind of stone, worn edges, dirt
in hollows, streaks, lichen, earth, moss, water, snow. The `*_presets.lane` hold the presets.

- **A new rock** is a plain form with a distance, given to `rock_wear`. Its distance must be true inside as well: moss and snow are
  the bare shape moved down.
- **Pictures or slots.** A rock has pictures of its own ("Detail: Picture": 0 none, 1 to 4: 512 to 4096 texels a side), painted by its
  Surface sliders; the materials in its slots are then not used. At 0 it takes those: slot 0 its stone, slot 1 what lies on it.
- **More triangles:** "Detail: Times doubled" n gives 2^n times "Detail: Triangles", of the same rock.
- **Joining cliffs.** Pieces of the same recipe, width, height and sliders fit side by side and on top of each other, whatever their
  seeds: toward its borders each fades into rock that is the same for all. Place them exactly one width and one height apart.
  "Shape: Ends at the top" makes the uppermost. They are open behind. `natview --join 8 6` shows six together.
- **Stalactites** hang from a piece of ceiling "Shape: Height" above the origin.
- **To run against:** an entity's collider of shape Hull takes the convex hull of its mesh, right for one stone; Mesh takes
  its triangles, for cliffs, arches and heaps that stand still. A `.glb` has no place for a simpler shape of its own. Until it
  has: the same preset with 300 triangles and Picture 0 on a second entity, its collider's "unseen" set.

## Flora

Recipes: `flower`, `grass_tuft`, `fern`, `bush` (also hedges and trimmed forms), `climber` (over ground, walls, trunks, wires),
`crop`, `cactus`, `rosette`, the mushrooms, litter and water plants. `flora_build.lane` has what they are made of: chance
(`FlRng`), bending stems (`fl_grow`, `fl_tube`), petals and blades (`fl_sheet`), turned bodies (`fl_turn`), leaf cards (`fl_card`).
The presets and their looks lie in the file of their group; pictures of petals, blades, disks, caps, skins and scales are the
`flora_...` recipes of `flora_pictures*.lane`, and `flora_leaf_looks.lane` has pictures with one leaf to a cell.

- **"Detail: Closeness"** (`close`): 0.2 is for a plant in a scene, 0.6 for one beside the path, 1 for a picture that it fills
  (10 to 30 times the triangles). Far stems and blades are drawn wider than they are, or they would vanish between the pixels.
- A spray of leaves is a flat card far off and a bent net (`fl_spray`) from closeness 0.35 on: then its leaves stand at depths of
  their own. A narrow card (`leaf_wide` 0.4 to 0.7) reads as a twig from afar, a square one as one big leaf.
- A hedge is a `bush` with "Shape: Length of a hedge": twigs and stems grow in number with it.
- Several plants of a kind stand in one mesh ("Shape: Plants"): scatter clumps, not single stems.

## Trees

One recipe, `tree`, makes them all; `Tree` in `trees.lane` has its sliders. What it grows (`Grows`):

| | |
|---|---|
| to the light | A trunk, limbs, and twigs that grow to where there is light in the crown. `Goes through` low: the trunk parts early, into limbs without leaves up to the crown; 1: up to the top. Two trunks with a strong `Twist` wind about each other |
| in tiers | Conifers. `Goes through` under 0.3: a crown of several leaders (cedar). `Twigs` 1: ropes with leaves all round (monkey puzzle). `Stilts` are knees |
| from one crown | Palms, yuccas, dragon trees, mushrooms: a stem, or one that parts until there are as many crowns as `Twigs or crowns` |
| as canes | Bamboo |

- **State**: alive, bare, dead, sawn stump, broken stump, sawn log, fallen log, from the same sliders and seed. `put_ages`
  (`trees_set_common.lane`) makes a tree's sapling, young, old, bare and dead one, stumps and logs from its preset.
- **Slot 2** holds what the tree needs: moss (`Fruit` none), fruit, flowers on upright cards (7), the bark of the upper trunk (6: birch,
  Scots pine; slot 3 is then the bark of thin twigs instead of cut wood), or the dry skirt of a palm. So a tree has fruit or moss, not both.
- **Moss** is a second skin over the wood (`trees_moss.lane`): closed where it is thick (v 0 to 0.42 of its picture), with a ragged
  fringe at its edge (v 0.42 to 0.97).
- **Slot 3** is cut wood: a picture of a cut with its rings for what was sawn (`Cut wood`, or pale, pine, larch and gray ones), and
  `Splintered wood`, fibers all over, for what broke.
- **Leaves** of broadleaf trees are cards folded along their middle. Small ones look best: more, not larger, up to 8192.
- **Fronds** are strips of several quads that share vertices, each on a part of one cell.
- A preset has 4,000 (a sapling) to 51,000 triangles with its leaves, grown broadleaf trees about 39,000; `Wood triangles` and `Simplify` bring it down.
