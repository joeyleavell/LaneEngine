# Lantern Run

Night in a hedge maze. You carry a lantern that slowly burns down. Braziers along the way fill it again. While you stand in the dark (the lantern below half and no brazier near), the shades come for you through the maze; in the light they back away. Reach the gate at the top right to win. A shade's touch, or the lantern going out, loses.

**Controls:** WASD moves, R restarts.

It is a sample game behind [eng.game](../../../eng/game/README.md), like [Spin](../spin/README.md) and [Arena](../arena/README.md). It was built by an AI agent through the editor's tools as a test of them; [TOOLING_LOG.md](TOOLING_LOG.md) records where those tools fell short.

## Layout

- [src/rules.lane](src/rules.lane): the components (Lantern, Brazier, Shade, Exit), reading them from the scene and the fixed step. The shades find their way with [eng.nav](../../../eng/nav/README.md): `mind.chase`, `mind.flee`, or home. The eye menu's Navigation overlay shows it in Play.
- [src/lantern.lane](src/lantern.lane): the Game the editor and the player call: posing the player, the dimming lantern, the flickering braziers and the shades; the HUD; the camera.
- [src/tests.lane](src/tests.lane): the rules on a level built in code, and the saved maze.
- [scenes/lantern.lscene](scenes/lantern.lscene): the maze, 96 hedge blocks under the `Maze` entity, with 6 braziers, 4 shades and the exit.
- [assets/recipes](assets/recipes): the art as Lane recipes (eng.procgen), built as the project's `procgen` library: textures `boxwood`, `garden_gravel`, `forged_iron` and `dressed_stone`, and meshes `garden_floor`, `brazier_plinth` and `fire_basket`.
- `assets/materials/*.lproc` and `assets/meshes/*.lproc`: what to bake from them; the PNGs, `.lmat` and `.glb` files beside them are the bakes.
- [tools/maze.py](tools/maze.py): the maze generator (6 x 6 rooms, fixed seed) that printed the editor commands for the hedges.

## Art

Everything but the player, the flames and the shades is baked from the recipes. The editor re-bakes a `.lproc` when it or the recipe's Lane file is saved, and its parameters are sliders in the asset viewer. Before and after the procedural pass:

| Before | After |
|---|---|
| ![](docs/before_overview.jpg) | ![](docs/after_overview.jpg) |
| ![](docs/before_corridor.jpg) | ![](docs/after_corridor.jpg) |
| ![](docs/before_brazier.jpg) | ![](docs/after_brazier.jpg) |
| ![](docs/before_exit.jpg) | ![](docs/after_exit.jpg) |

## Conventions the scene follows

- The player is the one entity with a **Lantern**. Its light is its own, or its first child's.
- A **Brazier**'s flame light is its own, or its first child with a light. The braziers are drawn as a baked stone plinth (`set_mesh`) with the iron fire basket on a child. Its relight radius fills the lantern; its safe radius keeps you out of the dark.
- A hedge is a block with a box collider, 5 cm smaller than it looks; the ground has one too. The colliders stop the player, and the maze's ways are made from them.
- The game's camera looks at the scene origin, so the maze is centred there.

## Build, test, play

```text
lane request build
lane test src
..\..\..\lane-out\editor\editor.exe Lantern.lproject
```

In the editor press Play. `lane-out\lantern\lantern.exe` is the game on its own.
