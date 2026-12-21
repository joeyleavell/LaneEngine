# Procgen: example recipes for eng.procgen

An editor project whose assets are all made by Lane code
([eng/procgen](../../eng/procgen/README.md)): twelve recipes in
[assets/recipes](assets/recipes), built as the project's `procgen` library, and a `.lproc`
per example in `assets/examples`. The editor bakes them when it opens the project (their
outputs are not committed); `scenes/showcase.lscene` puts them together.

![The showcase scene](showcase.jpg)

```text
lane-out\editor\editor.exe samples\procgen\Procgen.lproject
lane-out\procbake\procbake.exe samples\procgen samples\procgen\assets\examples\cobblestone.lproc --build --bench 5
```

| Recipe | Kind | File | What it shows |
|---|---|---|---|
| `hedge_leaves` | texture | [hedge.lane](assets/recipes/hedge.lane) | scattering: layers of turned, tinted leaves, the topmost wins (`pg.feature2`) |
| `cobblestone` | texture | [stone.lane](assets/recipes/stone.lane) | Worley stones with rounded tops, grime in the gaps, moss in low places, wet stones |
| `mossy_brick` | texture | [stone.lane](assets/recipes/stone.lane) | `pg.bricks`, worn mortar lines, burnt and faded bricks, moss on the bottoms |
| `worn_metal` | texture | [surfaces.lane](assets/recipes/surfaces.lane) | plates, rivets, brushed scratches, chipped paint and rust (metalness from masks) |
| `wood_planks` | texture | [surfaces.lane](assets/recipes/surfaces.lane) | `pg.planks`, warped grain rings, knots, worn edges |
| `dirt_pebbles` | texture | [surfaces.lane](assets/recipes/surfaces.lane) | lumpy ground, scattered pebbles, grass tufts, puddles; "Repeats" for large surfaces |
| `ground_slab` | built mesh | [meshes.lane](assets/recipes/meshes.lane) | the cube's box with its UVs tiled (`m.uv_scale`), for `set_mesh` on a scaled cube |
| `brazier` | built mesh | [meshes.lane](assets/recipes/meshes.lane) | `lathe`, `sweep` round the rim, `array_radial` feet |
| `stone_arch` | SDF mesh | [meshes.lane](assets/recipes/meshes.lane) | pillars and a ring, joints carved near the surface, weathering (`sdf.displace`) |
| `rock` | SDF mesh | [meshes.lane](assets/recipes/meshes.lane) | a squashed ball cut by random planes |
| `stairs`, `crate` | built mesh | [meshes.lane](assets/recipes/meshes.lane) | a few lines each: `box` and `array`, `box` and `array_radial` |

`iron.lproc` and `arch_stone.lproc` are the same recipes as `worn_metal` and `mossy_brick`
with other parameters: a `.lproc` is a recipe and its values, so variants cost nothing.

The scene was built through the editor's tools (`bake_asset` for every `.lproc`, then
`create_entity`, `set_mesh` for the ground, `save_scene`), as an agent would.
