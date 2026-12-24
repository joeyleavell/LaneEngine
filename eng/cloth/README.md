# eng.cloth

Cheap cloth: flags and banners in the scene's [wind](../wind/README.md), and clothes (cloaks, coat tails, skirts) on
characters. A **pattern** is a net of beads over a mesh. The GPU moves the beads, and every vertex goes where the three beads
around it went, so the cost follows the net and not the mesh. [eng.render](../render/README.md#cloth) says how and what it costs.

In a scene it is a component, Cloth ([eng.scene](../scene/README.md#cloth)). In the editor: add a Flag or a Banner, or select
a mesh and press Make a Flag or Make Clothes in the Inspector's Cloth section. `samples/cloth` has flags, banners before a wall and a walker in a cloak.

## Settings

| | |
| --- | --- |
| Held at | the edge or corners that stay where they are; Top edge, lower corners for a sail; The body for clothes |
| Held part (%) | how much of it is held, from there. Clothes: down to where they come loose |
| Stiffness | 0 silk, 1 leather |
| Weight (g/m2) | 80 silk, 200 a flag, 350 a banner, 500 a cloak |
| Wind | times the scene's |
| Loose (cm) | clothes: how far the freest part may get from the animation |
| Wall behind | never goes behind where it was made, and has less wind |
| Painted map | instead of Held part: a picture over the mesh's own texture coordinates, white moves, black is held |

## A mesh for a flag or a banner

Any mesh with enough triangles to fold: 20 x 14 squares do for a flag. A plain rectangle of two triangles cannot bend. The
built-in `flag` (1.5 x 1 m, from its pole's edge) and `banner` (1 x 2 m, hanging down from the entity) are ready to
use with any material. Model it flat, in the entity's space, with its held edge where the pole or the rod is.

## Parts of a larger model

A ship's flags, sails and signal lines can stay in the ship's file. Every mesh of a model is an entity of its own under the model's, and
that entity can have the component. Give cloth a material of its own, so that it is a mesh of its own.

- One mesh may be many flags. **Pieces that do not touch are each held at their own edge**: a line of signal flags with Held at Top edge
  hangs flag by flag. All of them have the same settings.
- A sheet may have its back at the same places, as most tools export one; it is still one cloth.
- A sail: Held at Top edge, lower corners, with Wall behind on (so it never goes into its mast) and Wind 2, as the wind before a wall is weaker.
- One net has 600 beads at most, for all pieces of a mesh together.

`samples/cloth/data/mast.glb` is such a model (`make.py` writes it). In a scene file: `"cloth": { "held_at": "sail", "wall": true, "wind": 2 }`.

## Clothes

1. The cloak is a skinned mesh of its own, bound to the character's skeleton, in the same file or not: only that mesh gets the
   component. Weight it as if there were no cloth, since far away it is just that.
2. Triangles of 5 to 8 cm fold well. Model it 2 cm or more off the body, and arms outside it.
3. Held at The body, Held part down to about the shoulder blades. If that is not enough to say where it moves, paint a map
   and name it `NAME_coat.png`.
4. It keeps out of 14 capsules along the limbs and the trunk, made from the skeleton. Not out of hands, other
   characters, the ground or itself.

## By hand

```lane
let (p, why) = cloth.make(&arena, &scratch, &source, { hold = .left, .. });   // why: "" when it is good
render.set_cloth_patterns(&r, patterns[..]);   // starts all cloth anew
```

`eng.cloth.stage` does this for a scene, in the editor and in games: `follow` before the frame, `show` after the scene is synced.
