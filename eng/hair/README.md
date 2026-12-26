# eng.hair

Hair as strands. A style is a **scalp** (a mesh) and a few hundred **guides** (lines that begin on it). The GPU
grows the strands between the guides anew every frame, so a head of hair is a few hundred kilobytes and
moves, curls and is lit strand by strand. [eng.render](../render/README.md#hair) draws it.

In a scene it is a component, Hair ([eng.scene](../scene/README.md#hair)): add it to an entity, or drop a style from
the Content panel with a character selected. `samples/hair/Hair.lproject` has a scene with three. By hand:

```
let (style, why) = hair.read_glb(&arena, &scratch, bytes, 50000, 0.01);   // why: "" when it is good
render.set_hair_styles(&r, styles[..]);                                   // before the frame's put_hair
render.put_hair(&r, { id = 1, style = 0, look = look, object = head_row, around = ball, .. });   // each frame
```

`50000` is how many strands grow at most (up to 65536), `0.01` how far apart the middles of locks are, in
meters. Quality decides how many are drawn.

## Making a style in Blender

1. Copy the faces of the head that hair grows on into a mesh of their own: the scalp. It is not drawn. Its origin
   is the head's: the style is in the space of the object it is put on.
2. Draw the guides: hair curves, or any curves, each beginning on the scalp. 200 to 400 make a whole head. A
   strand follows the three guides nearest to its root, less those that go another way, so along a parting set a row of
   guides close to each side of the line.
3. Turn the curves into a mesh (Object > Convert > Mesh): lines without faces. Curves with a bevel would become
   tubes: set it to 0 first.
4. Select the scalp and the guides, File > Export > glTF 2.0, format glTF Binary, with Selected Objects on and
   Data > Mesh > Loose Edges on. Name it `NAME.hair.glb` and put it in the project: that ending makes it a
   hairstyle (a plain `.glb` is a model). The Content panel shows its guides, or what is wrong with it.

For a character, model the scalp and the guides around it as it stands in its own file (its bind pose), and leave them
there: dropped on it, the style goes on the bone named Head just where it was made. Export again and the editor
takes the new one at once.

The file's triangles are the scalp and its lines the guides; names do not matter. `samples/hair/make.py` makes
three styles this way by script.

## The look

`data.Look`, applied by the GPU as it grows the strands; `data.plain_look()` is brown hair.

| field | |
|---|---|
| `root`, `tip` | colors at both ends, linear: what one strand lets through. Black is about 0.01, blond 0.6 |
| `thickness`, `taper` | a strand's diameter in meters, and the tip's share of it. Below 0.00004 it is down, drawn the fainter the finer it is |
| `length`, `uneven` | of the guides' length; how much shorter some strands are |
| `clump`, `clump_from` | 0: strands lie evenly, 1: each lock ends in a point; where along it that begins |
| `curl`, `curls`, `curl_uneven` | a curl's radius in meters, turns to a meter, how much locks differ |
| `frizz`, `frizz_size`, `stray` | how far strands wander, over what length, and the share that keep to no lock |
| `braid`, `braid_wide`, `tuft` | see below, meters |
| `hairline` | over how far hair thins toward the scalp's edge, meters; 0: not at all |
| `roughness`, `shift`, `shine` | how wide the highlights are, how far apart, how strong the white one is |
| `through` | light from behind |
| `uneven_color`, `gray` | how much strands differ in lightness; the share that has no color |
| `stiffness`, `damping`, `wind`, `gravity` | how it moves |

## Tails and braids

Guides that end within 3 cm of each other are a tail. With `braid` more than 0 that much of it, from its end, is braided
from three parts about the guide in the middle, and moves with it: draw the guides together through the tie and on, all
of them about one line. `braid_wide` is its width and `tuft` what hangs loose below its tie. Loose hair and several
braids can be in one style. Where braids are a style of their own beside the hair, give that
fewer `strands` (a field of the Hair component: 0.3 is three tenths of a whole head's). Every style is given as many as
a head, and all heads share one store of points: braids with too many take them from the hair beside them.

## Fur

**Hair on skin that moves** (`HairPiece.skin`; "On skin that moves" in the Inspector, `"on_skin": true` in a scene)
goes along with it: each guide keeps to the triangle its root is nearest to (`ride.lane`). For lashes and brows on
a face with joints. Its movement is worked out as if the skin were still.

Fur is the same strands without a style: they grow from the skin itself, over a whole body, with its movement and in its color. Give
an entity that has a mesh the Hair component as fur (Add Fur in the Inspector), or by hand:

```
var f = render.plain_fur(mesh_row);      // the body's mesh row: the skinned one, if it has a skeleton
f.map = coat_texture;                    // bindless indices; without a color, the material's is taken
render.put_hair(&r, { id = 1, style = render.FUR, look = data.fur_look(), object = row, around = ball, fur = f, .. });
```

`long` is the coat's length in meters, `density` its strands to a square meter, `lift` how much they stand up, `lock` how wide the locks are that
`Look.clump` gathers, `way` where they lie toward (in the mesh's space). `Look.root` and `tip` are times the skin's color. Of the rest, what is
about guides, braids and curls does nothing.

`edge` is light the coat gives of its own where it is seen edge-on, in the units of a material's emission (0, 0, 0: none, at no cost). A
game turns it as it plays with `scene.light_fur(&w, e, color, strength)`: 1 is a faint line that blooms a little.

**What a body needs.** UVs without overlaps, a color picture that looks like the finished coat (it is what is seen far
off), and triangles of about even size, below 2 cm on a cat. What must stay bald and shiny, as eyes, is better a mesh of its own.

**A coat map** is one more picture on the same UVs. Name it `..._coat.png`, so that it is read as data and not as a color:

| channel | |
|---|---|
| R | length, 0..1 of the coat's |
| G | density, 0..1 |
| B, A | which way hair lies along the picture: B 0 left, 1 right; A 0 up, 1 down. Both one half: `way` holds |

`tools/coat_map.py` makes one from a skinned `.glb` and a few rules by joint (short on the head and paws, long on the tail, lying away
from the nose), and turns directions on the body into those of the picture. `samples/fur/coat.json` are the rules of the fox there; Blender's own Python
has the numpy it needs. `samples/fur/make.py` makes the fox itself.

## Why guides and not a hair mesh

Growing strands from layers of prisms (a *hair mesh*) would suit the same renderer, but its authors say it is
patented and ask to be contacted before it is used. Guides on a scalp are the older way, as in Frostbite and TressFX.
