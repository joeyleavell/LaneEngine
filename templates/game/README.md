# $Name$

A LaneEngine game, made by File > New Project from the engine's `templates/game` (whose Lane files are stored as `.lane.in`).

- `src/` is the game: `src/game.lane` defines its components and its fixed step behind eng.game, and exports it (`lane_game`) for the editor and the player.
- `app/main.lane` is its own executable: `player.run` with the game compiled in. Edit it or replace it to own the loop.
- `scenes/` holds its scenes; `project.imports` says where the engine's `eng` modules are.

Build with `lane request build` here. Play in the editor (press Play; WASD moves the Player, R restarts), run `lane-out\$name$\$name$.exe`, or package it: `<engine>\lane-out\player\player.exe $Name$.lproject --package out`.
