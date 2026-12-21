# Tooling log

One line each time the engine or its tools blocked, misled or forced a workaround.
- Changing a component's fields and calling `build_game` keeps the old schema in the open project: scenes then save the old field names and the game refuses to load them ("Unknown or invalid gameplay component or field", without saying which). Restarting the editor fixes it. ~5 min.
- When the game stops on a runtime error during `play_step` (here an index out of range), the command never answers: the client waits forever. The error is only in the editor's own output. My client now gives up after 40 s. ~6 min.
- `render.reserve_updates` returns at most 4,096 rows a frame without saying so; asking for 6,144 gives a shorter slice and an index error later. A game that draws everything as rows has to budget for it.
- Reading a style's mesh from a template entity (as Breach does) finds one part: a baked mesh with several materials makes a child per material, so the game has to walk the children.
- `create_entity`'s model UVs are triplanar from position, so a color atlas is not possible with built meshes; one material per color (at most 8 a recipe) is.
- With the editor open, a rebuilt game swaps only its step; a change to what `make`, `draw` or `inspect` do, or to a struct, needs the project reopened. The status bar says so ("reopen project for full changes"), `build_game`'s reply does not. My scripts restart the editor after such changes. ~10 min.
- After a rebase the game no longer matched my older editor, which quietly opened its starter scene; commands then failed with "No entity Player". The reason is only in `status` (`project_error`). ~3 min.
- The mixer's pool holds 16.8 million samples for all of a project's sounds (about 3 minutes of stereo). Past that a sound never loads, and the warning says it is "still loading, or no such .wav". Four tunes in two stems hit it; I folded the ground stems to mono. ~10 min.
- `find_sound` in the editor is deferred: the first play of a long sound can start nothing, so two stems started together may not both sound. The game checks for `NO_VOICE` and starts the pair again.
- The player refused the scene the editor had saved and played: "scene exceeds World capacity", without saying which count. 
  The player's own limits were 256 materials and 64 assets, the editor's 4,096 and 512; the player now uses the same (eng/player). ~5 min.
- **Engine bug, fixed.** Once a project had more than 1,023 asset jobs (every generated material counts), one asset stayed "queued" for good and every `screenshot` waited two minutes for it, holding the tools pipe with it. `list_assets` said all 320 assets were ready, because it leaves generated ones out. The asset database's job ring reused the slot of a recipe-library rebuild without clearing its flag (`eng/assetdb/db.lane`). ~50 min, most of it spent blaming my own scripts: an answer such as "waiting for 1 asset: <path>" would have made it five.
