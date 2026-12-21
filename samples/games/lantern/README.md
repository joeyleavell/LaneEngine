# Lantern Run

Night in a hedge maze. You carry a lantern that slowly burns down. Braziers along the way fill it again. While you stand in the dark (the lantern below half and no brazier near), the shades drift toward you through the hedges; in the light they back away. Reach the gate at the top right to win. A shade's touch, or the lantern going out, loses.

**Controls:** WASD moves, R restarts.

It is a sample game behind [eng.game](../../../eng/game/README.md), like [Spin](../spin/README.md) and [Arena](../arena/README.md). It was built by an AI agent through the editor's tools as a test of them; [TOOLING_LOG.md](TOOLING_LOG.md) records where those tools fell short.

## Layout

- [src/rules.lane](src/rules.lane): the components (Lantern, Brazier, Shade, Exit, Maze), reading them from the scene and the fixed step.
- [src/lantern.lane](src/lantern.lane): the Game the editor and the player call: posing the player, the dimming lantern, the flickering braziers and the shades; the HUD; the camera.
- [src/tests.lane](src/tests.lane): the rules on a level built in code, and the saved maze.
- [scenes/lantern.lscene](scenes/lantern.lscene): the maze, 96 hedge blocks under the `Maze` entity, with 6 braziers, 4 shades and the exit.
- `assets/`: procedural textures (from [tools/textures.py](tools/textures.py)) and materials.
- [tools/maze.py](tools/maze.py): the maze generator (6 x 6 rooms, fixed seed) that printed the editor commands for the hedges.

## Conventions the scene follows

- The player is the one entity with a **Lantern**. Its light is its own, or its first child's.
- A **Brazier**'s flame light is its own, or its first child's. Its relight radius fills the lantern; its safe radius keeps you out of the dark.
- Every entity with a mesh under a **Maze** entity is a hedge block: a box of half-size its world scale, less the inset. Built-in cubes span -1 to 1.
- The game's camera looks at the scene origin, so the maze is centred there.

## Build, test, play

```text
lane request build
lane test src
..\..\..\lane-out\editor\editor.exe Lantern.lproject
```

In the editor press Play. `lane-out\lantern\lantern.exe` is the game on its own.
