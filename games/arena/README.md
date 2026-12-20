# Arena

Survive on the tiled platform. Move the cyan player with WASD. Shots automatically target the nearest red enemy. Each hit kills one enemy. Contact costs one of five HP and triggers one second of immunity. Waves arrive every five seconds. R restarts with the same seed and Escape exits.

From the engine root, build with lane build --target arena and run lane-out\arena\arena.exe. Add --seed N to change spawns. The graphical host supports --frames N and --validation.

Run lane-out\arena\arena.exe --headless --ticks 3600 --seed 42 for a fixed square patrol without creating a window or renderer. It prints one JSON object and exits at the tick budget or death. Death is a valid result. A missing or invalid unsigned seed or tick argument returns 2. Run lane test games/arena for the patrol and mechanics tests.

See [the running handoff](../../docs/gameplay.md) for architectural constraints and next steps.

## Edit and play

Open [Arena.lproject](Arena.lproject) with File → Open Project, or run this from the repository root.

~~~powershell
.\lane-out\editor\editor.exe games/arena/Arena.lproject
~~~

Use the project file so the editor sees the gameplay setting. Play starts a fresh run with seed 42 using current Inspector edits, including unsaved changes. Pause freezes it. The right chevron advances one tick while paused. Stop or Escape returns to the original scene and editor camera. Save edits in Edit mode with Ctrl+S. Add --play to launch straight into the game.

Keep these unique names at the scene root. Select a row in the Hierarchy to edit it.

| Root | Effect |
|---|---|
| Player | Arena spawn → Start XZ sets the start and restart position. Y sets visual height. Keep a visible mesh. |
| Camera | Position sets the eye looking at the origin. Keep Y above the platform (at least 1). WASD follows the view. |
| Spawn East, Spawn West | Start XZ is the centre. Half-width spreads enemies along Z. |
| Spawn South, Spawn North | Start XZ is the centre. Half-width spreads enemies along X. |
| Enemy, Shot | Hidden templates supply the mesh, material and visual scale for each batch. |
| Platform | Editable tiles. This group is decorative and can be renamed. |

Start XZ and Half-width edit the normal transform position and uniform scale, so undo, scene serialization and Play snapshots work together. Gameplay stays on the XZ plane within ±14. A spawn too close to the player is mirrored across the origin. Moving tiles or resizing meshes does not change collision boundaries. Use the render settings and lights to edit lighting.

The standalone game reads the project startup scene. Pass --scene path/to/file.lscene to test a different saved scene in a window or with --headless. Its renderer currently supports built-in meshes and inline materials. The editor can also mount imported assets.
