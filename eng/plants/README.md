# eng.plants

Trees, bushes and other plants on a terrain, by the hundred thousand: what a model becomes when it is
one of them, and where they stand. [eng.render](../render/README.md#trees-and-plants) draws them,
[eng.terrain.land](../terrain/README.md#trees-and-plants) keeps their rules, maps and single ones in
the terrain's file, `eng.collision` stops characters and bodies at their trunks.

```lane
let (shape, why) = plants.shape_of(&arena, &scratch, &asset);    // any imported tree or bush
var stand = plants.stand(&arena, &field);
plants.grow(&stand, &field, &pool, sets, singles, which_tiles);  // on the CPU, when something changed
plants.pack(&stand, kinds);
render.set_plants(&r, &stand);
```

## A plant is 16 bytes

Where its foot is (three floats), and 32 bits of kind, turn, size and tint. No scene entity, no matrix.
`Stand` keeps them by tile, then in clusters of 64 near each other with a box around them: what
the GPU culls first. 361,665 plants with their clusters take 9.4 MB.

## What a model becomes

A model needs no preparation and no special materials. A mesh made of many small separate pieces, of
four triangles or fewer each, is taken for leaves; all else is wood. From them come three things:

- **Wood**: the model's own trunk and branches, with the importer's LODs.
- **Leaves**: 16 bytes each (place, two directions, size, how open it is to the sky). Those on the
  outside of the crown come first, each part in an order of chance, so "a ninth of the leaves" is a
  shorter count and not another list.
- **A hull**: a closed surface around the crown, made by measuring how far its leaves reach at each
  height and side. Three shapes, 9 x 10, 5 x 6 and 2 x 5 rings and sides.

What a leaf looks like is not in the model but in its kind, `leaf_shape`: `oval`, `oak`, `maple`, `birch`, `needles`,
and for flowers `daisy`, `poppy`, `spike` (`LEAF_NAMES`). The model says where a leaf is, which way and how large; the renderer
puts a twig of seven such leaves there, modeled close by and a cut-out picture of the same twig farther off, and takes
pictures of whole plants by itself ([how](../render/README.md#trees-and-plants)). So two kinds may share a model and differ in leaves.

**Flowers** are plants like others: stems and blades are the wood, each head is a leaf, and petals make a cup.

**Leaves with a picture of their own.** Where material 1 of a model is a cut-out, or its kind names a `picture`, the model's own
cards are drawn with it: each keeps its place, its size and its part of the picture. So a kind takes any cut-out material, and
two kinds of one model may have two. Without one, cards are shown as the built-in shapes above.

**Solid parts** may have up to 4 materials (wood, fruit, caps, dead wood), cut-outs among them. A plant with none but these is
drawn as itself until it is small on the screen. `give` 0 keeps a kind still in any wind: stones, mushrooms, cacti.

A land has at most 128 kinds (`MAX_KINDS`) in 32 sets (`MAX_SETS`).

A crown with more than 8,192 leaves is thinned to that. The trunk's radius and height, for collision, are
measured from the wood a stride over the ground.

## Editing a stand

For density painting, `grow_maps` takes a per-tile set mask and the bounds of changed density
texels. The first dab converts that set's rule into a sampled map for the tile, so it can change
plants outside the brush. Later dabs merge candidates in grid order using an 8-byte cell key per
plant. Other sets sharing a forest edge only need new sizes near the changed cells. Growth caches
rule samples for these edges (up to 32 MiB per stand) and falls back to sampling when needed.

The terrain mount uses `pack_tiles` after `grow`. A tile keeps a run of pages, each with room for
64 plants and one cluster. A growing tile can move without changing another tile's indices.
Regenerating a rim can visit neighboring tiles. Only a change to the generated sequence marks
a tile for packing. Dirty flags survive multiple growth passes before publication.

`count` is the number alive. Use `near`, `of_tile` or `ranges[t].first` and `ranges[t].count` to find them.
`extent` includes holes and bounds the backing slice for collision. Empty clusters have count zero.
A fragmented or full page pool falls back to dense packing, preserving the 20-bit index limit.
For a standalone dense array the original pair `pack` and `render.set_plants` still works.

## Where they stand

A `Set` is a rule (slope, height, hollows, patches of noise, amount), the ground materials it grows on,
and up to 8 kinds with their share and sizes. The land is cut into squares of `spacing` meters; each
has one place in it by hash, and its plant if the rule's share there is larger than the place's number.
So the same land has the same plants every time, on every machine, thread count and vector width, and
nothing about them is saved.

A tile's `map` (128 x 128 bytes: a cell is 2 x 2 samples) takes the rule's place where somebody painted.
`Single` ones stand where they are put. `near` finds the plants around a point: for picking fruit, felling,
or not placing a hut inside an oak.

**Drifts.** With `drifts` over 0 the kinds of a set keep to patches of their own, some 12 places across with wavering edges,
as flowers do in a meadow; at 0 they are mixed place by place.

**Outcrops.** With `downhill` each plant looks (+z) down the slope it stands on, give or take 25 degrees, in place of any way
by chance: rocks of one hill then lie as one bed. Long rocks need a deep foot (`sunk`), as the ground falls away under their front.

**Sizes by place** ([sizes.lane](sizes.lane)). By chance alone neighbors even out, and a wood looks level from afar. A set may also have

- `stretches` (0 to 1): how far a tree's size, within its kind's `size`, follows a broad noise in place of chance, so one part
  of a wood is old and tall and the next young and low; `stretch_width` meters from one old part to the next, about. The noise is
  the land's, the same for all sets.
- `rim` (0 to 0.95): how much smaller trees are at the wood's edge, over `rim_width` meters (at most 100). All sets with a rim are
  one wood together: where one goes over into another is no edge. Where a map or a rule fills half of its places is wood;
  water, holes and other ground are not.

and a kind `giants`, the share of its plants that have a size of their own, `giant_size`, wherever they stand. All at 0 gives exactly the plants
there were without them. A size is worked out when a plant is grown and kept in its nine bits (up to 3.99 times the model), so
drawing, shadows, culling and trunks know nothing of all this and nothing is slower for it.

In narrow or patchy woods most trees are near an edge: keep the rim weak and a dozen meters wide there, or everything just gets
smaller. A rim only makes trees smaller, so widen `size` upward with it.

Only tiles that changed are grown again, and of the tiles around them the sets with a rim. The Outdoor sample's 4 x 4 km, 831,532
plants, take 4.4 s when they are all grown (5.4 s with rims and stretches) and one tile 25 ms (79 ms with its neighbors' rims); a land whose
woods are painted, 396,245 plants on 408 tiles, 1.2 s (1.3 s) and 0.2 ms (2.7 ms).

## Tests

`lane test eng/plants` (10 s): a made-up tree's wood, leaves, trunk and hull; the same plants at every
lane count; slopes, ground materials, amounts and maps; stretches, rims and giants; clusters; `near` against all there are.
