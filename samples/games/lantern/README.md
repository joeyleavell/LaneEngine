# Lantern Run

Night in a hedge maze. You carry a lantern that slowly burns down. Braziers along the way fill it again. While you stand in the dark (the lantern below half and no brazier near), the shades drift toward you through the hedges; in the light they back away. Reach the gate at the top right to win. A shade's touch, or the lantern going out, loses.

**Controls:** WASD moves, R restarts.

It is a sample game behind [eng.game](../../../eng/game/README.md), like [Spin](../spin/README.md) and [Arena](../arena/README.md). It was built by an AI agent through the editor's tools as a test of them; [TOOLING_LOG.md](TOOLING_LOG.md) records where those tools fell short.

## Layout

- [src/rules.lane](src/rules.lane): the components (Lantern, Brazier, Shade, Exit, Maze), reading them from the scene and the fixed step.
- [src/lantern.lane](src/lantern.lane): the Game the editor and the player call: posing the player, the dimming lantern, the flickering braziers and the shades; the HUD; the camera.
- [src/tests.lane](src/tests.lane): the rules on a level built in code, and the saved maze.
- [scenes/lantern.lscene](scenes/lantern.lscene): the maze, 96 hedge blocks under the `Maze` entity, with 6 braziers, 4 shades and the exit.
- [assets/recipes](assets/recipes): the game's procedural asset recipes in Lane ([eng/procgen](../../../eng/procgen/README.md)), built as the `procgen` library: six texture recipes and six mesh recipes.
- `assets/materials`: the materials. The hedge, ground, iron, stone and arch materials are baked from their `.lproc` files beside them (a recipe and its parameters); the shade, flame and cloak are plain `.lmat`s.
- `assets/meshes`: baked meshes (`.glb` from `.lproc`): the ground slab, the brazier, the exit's stone arch and the rocks.
- `assets/procgen`: one `.lproc` per example recipe (cobblestone, worn metal, wood planks, a crate, stairs...); the editor bakes them when it opens the project (their outputs are not committed).
- [tools/maze.py](tools/maze.py): the maze generator (6 x 6 rooms, fixed seed) that printed the editor commands for the hedges.

## Procedural art

The first version's art was flat: a 256-pixel blob texture on every hedge cube, one gravel
texture stretched across the whole 30 m ground, grey cubes for braziers and the exit. An
agent then rebuilt it with Lane recipes through the editor's tools, as a test of
[procedural assets](../../../eng/procgen/README.md#texture-recipes):

- `bake_asset` with a recipe and parameters wrote each `.lproc` and returned a contact
  sheet (channels, the material on a lit sphere and plane; a mesh turned four ways) to
  check it: `hedge.lproc` (`hedge_leaves`), `gravel.lproc` (`dirt_pebbles`), `iron.lproc`
  (`worn_metal`), `stone.lproc` and `arch_stone.lproc` (`mossy_brick`), and the meshes.
  Each material kept its file name, so every hedge changed without touching the scene.
- `set_mesh` turned the ground cube into `ground.glb` (the same box, its texture repeated
  every 2 m) and each Brazier's cube into `brazier.glb` (a turned iron bowl on clawed
  feet), keeping their components, flames and lights; the flames moved into the bowls.
- `create_entity` added the stone arch over the exit and ten rocks round the maze.

Before (left) and after (right), the editor's viewport, the same cameras:

![The maze from the game camera](docs/overview.jpg)

![A path between the hedges](docs/path.jpg)

![The exit](docs/gate.jpg)

Baking every texture takes 40–60 ms at 512 x 512, the arch (12,000 triangles from an SDF)
0.25 s, the other meshes a few ms; [eng/procgen's README](../../../eng/procgen/README.md#measured)
has the measurements.

## Conventions the scene follows

- The player is the one entity with a **Lantern**. Its light is its own, or its first child's.
- A **Brazier**'s flame light is its own, or its first child's. Its relight radius fills the lantern; its safe radius keeps you out of the dark.
- Every entity with a mesh under a **Maze** entity is a hedge block: a box of half-size its world scale, less the inset. Built-in cubes span -1 to 1.
- The ground and brazier meshes are made in the local units of the entities they replaced (the built-in cube's -1 to 1), so their scales and children stayed.
- The game's camera looks at the scene origin, so the maze is centred there.

## Build, test, play

```text
lane request build
lane test src
..\..\..\lane-out\editor\editor.exe Lantern.lproject
```

In the editor press Play. `lane-out\lantern\lantern.exe` is the game on its own.
