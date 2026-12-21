# Sample games

Games bundled with LaneEngine. Each folder is a Lane project of its own, outside the engine's build: its `project.lane` builds the standalone and headless game (`app`) and `game.dll` (`native`), which the editor loads from the project's working build. `project.imports` maps `eng` to the engine's modules, the only thing a sample may import besides `std` and its own modules (not `editor`, not another sample).

| Sample | Shows |
|---|---|
| [arena](arena/README.md) | Reflected components, prefabs and variants, eng.table rows in SIMD passes, replays, stress timing, native reload |
| [spin](spin/README.md) | The smallest game behind eng.game: one component, posing scene entities |

To start a game of your own, copy a sample's folder anywhere and set its `project.imports` to the engine's `eng` folder (an absolute path, or relative to the copy). `python tools/samples/check.py` does exactly that for every sample in a temporary folder outside the engine, then builds it and runs its tests, so a sample that leans on anything but `eng` fails there.

In a sample's folder: `lane request build` (its own build coordinator), `lane test <dir>` for its tests, then open its `.lproject` in the editor. Engine changes that alter the game interface make the editor refuse an older game build: rebuild the sample.
