# Arena

Survive on the tiled platform. Move the cyan player with WASD. Shots automatically target the nearest red enemy. Each hit kills one enemy. Contact costs one of five HP and triggers one second of immunity. Waves arrive every five seconds. R restarts with the same seed and Escape exits.

Arena is a sample game bundled with LaneEngine and a Lane project of its own: it imports only the engine's modules, through `project.imports` (`eng=../../../eng`). Copy the folder anywhere and point that line at the engine's `eng` folder to start your own game ([sample games](../README.md)). In this folder, build with `lane request build` (or `lane build`) and run lane-out\arena\arena.exe. Add --seed N to change spawns. The graphical host supports --frames N and --validation.

Run lane-out\arena\arena.exe --headless --ticks 3600 --seed 42 for a fixed square patrol without creating a window or renderer. It prints one JSON object and exits at the tick budget or death. Death is a valid result. A missing or invalid unsigned seed or tick argument returns 2. Run `lane test sim`, `lane test level` and `lane test app` here for the mechanics and patrol tests, and `python integration/check.py` for the editor tests that use Arena (they run against the engine's editor sources).

### Edit gameplay during Play

Use native fixed-step reload ([native fixed-step reload](../../../docs/gameplay.md#native-fixed-step-reload); from the engine root, `tools/reload/play.ps1 samples\games\arena\Arena.lproject`) to change fire, pursuit or other simulation code during Play. Schema and presentation changes require restarting the editor from a new build.

### Replays and stress

Add --record run.lreplay to a headless run or a windowed game to save each tick's input and a digest of the state after it ([eng/replay](../../../eng/replay/README.md)). lane-out\arena\arena.exe --replay run.lreplay replays it headless from the recorded seed. It prints whether the build and scene match the recording, then either the final state and "replay matched every step" (exit 0) or the first mismatching step with both digests (exit 3). The digest covers tuning, the RNG, timers, counters and every live enemy and shot row.

--stress runs the patrol for 36,000 ticks (or --ticks) with an invulnerable player, so waves fill the 512-enemy cap, and prints time per system and enemy and shot rows. Each timer read costs about 30 ns, which dominates the cheap systems. Use replays and the scenario for correctness and --stress only for timings.

See [the running handoff](../../../docs/gameplay.md) for architectural constraints and next steps.

## Edit and play

Build Arena first (`lane request build` here): the editor loads the game from this project's working build. Then open [Arena.lproject](Arena.lproject) with File → Open Project, or run this from this folder.

~~~powershell
..\..\..\lane-out\editor\editor.exe Arena.lproject
~~~

Use the project file so the editor sees the gameplay setting. Play starts a fresh run with seed 42 using current Inspector edits, including unsaved changes. Pause freezes it. The right chevron advances one tick while paused. Stop or Escape returns to the original scene and editor camera. Save edits in Edit mode with Ctrl+S. Add --play to launch straight into the game.

Each Play is recorded. On Stop it is saved as `last-play.lreplay` in the project's cache folder (`.cache`). The circular-arrow button beside Play, **Replay last Play**, plays from the authored scene again with the recorded inputs. It checks the state after every tick and pauses at the end, or at the first tick that differs, with the result in the status bar. Resume carries on playing and recording from there. Because the file outlives the editor, you can stop, change code, rebuild, reopen the project and replay to get back to where you were. The status bar notes when the scene, its components or the editor build changed since the recording; then a difference may be intended. Recording stops after 30 minutes of Play.

Select an entity in the Hierarchy. The Inspector lists its gameplay components above Transform. Use **Add component** to attach one, drag or type a value to edit it and use **Remove component** (in the header's ⋯ menu) to detach it. Ctrl+Z and Ctrl+Y work on component edits. Try changing the Weapon interval from 18 to 60 ticks and press Play. The player now fires twice a second.

Entity names are display labels. Arena binds the following components on scene roots. Position comes from Transform and gameplay uses the XZ plane.

| Component | Settings and placement |
|---|---|
| Player | Starting HP and move speed. Attach to a visible mesh. Position is the start and restart point. |
| Weapon | Fire interval in simulation ticks. Attach to the player. |
| Game camera | Field of view in radians. Position sets the eye looking at the origin. Keep Y at least 1. WASD follows the view. |
| Enemy spawn | One of each side (0 east, 1 south, 2 west, 3 north). Half-width spreads spawns along Z on east/west sides and X on north/south sides. |
| Enemy | Base speed and increase per wave (capped at 10 units per second), hit points, the first wave it spawns in and its spawn weight. Each Enemy prefab is a kind of enemy; see below. |
| Projectile | Shot speed. |

Use one of each component except Enemy spawn and Enemy. Projectile uses a hidden mesh template, and its scale is visual. The platform tiles are decorative, the playable bounds are ±14 and a spawn too close to the player is mirrored across the origin. Duplicating an entity copies its components. Resolve duplicate roles or spawn sides before Play.

### Enemy prefabs

Each prefab with an Enemy component is a kind of enemy that waves spawn: the shipped scene has **Runner**, **Brute** and **Swarmer**, lined up beside the platform and hidden during Play. A kind looks like its prefab (mesh, material and scale), and its scale is also its size: a shot hits an enemy of the standard 0.45 within 0.64 of its centre and the player touches it within 1.05, both growing with its size. Each wave picks kinds by spawn weight among those whose first wave has come (Runner from wave 1, Swarmer from 2, Brute from 3).

Brute and Swarmer are variants: prefabs based on the Runner (the Inspector's prefab row shows the base). They override its stats, material and scale and take its mesh, so changing the Runner's mesh changes all three. Overridden fields have an accent bar on their left. Right-click a field to take the base's value again, or press **Revert** to drop every override. Components come from the base: add or remove them on the Runner.

Base an entity that is not a prefab on an enemy prefab (the button next to Prefab) to place one: it is in the arena at every start, with its own overrides, and waves never pick it. Plain entities with an Enemy component and no base still act as kinds, as older scenes expect. At most 16 kinds and placed enemies in all.

The shipped scene has been converted. For older custom scenes, attach the components above and set each spawn half-width to its former transform scale. Rebuild the editor before saving component scenes. Older editors discard unknown JSON fields.

The standalone game reads the project startup scene. Pass --scene path/to/file.lscene to test a different saved scene in a window or with --headless. Its renderer currently supports built-in meshes and inline materials. The editor can also mount imported assets.
