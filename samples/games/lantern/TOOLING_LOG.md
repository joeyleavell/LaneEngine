# Lantern Run: tooling log

Lantern Run was built by an AI agent (Claude) through the running editor's MCP tools (`tools/mcp`, as of `c9a0fbf`). It's a capstone test of whether an AI can make a whole game with them. This log records every place the tools or the engine fell short, and what worked well. Code was written with file tools. Everything an editor user would do went through the tools: the scene, the materials, the textures, the lights, the environment, saving, building, Play.

Costs are the agent's: tool calls, tokens of JSON it had to write out, and rounds of trial and error.

## Fixed since

- **Playing the game** (gap 1): `play_step` runs fixed ticks with scripted input (WASD, E/Q, jump, mouse look and buttons) off real time, `game_state` returns the game's `inspect` values with the tick and camera, `play_run` runs real time, and screenshots in Play include the HUD. Prism Relay's [play_chamber1.py](../prism/tools/play_chamber1.py) solves a chamber through them. See "Playing the game" in [tools/mcp/README.md](../../../tools/mcp/README.md).
- **Baked models keep their materials** (Prism's gap 2): the baker writes each `.lmat` into the `.glb` (`extras.lmat`), and a model placed from the Content panel or `create_entity` without `materials` gets them. A model the loaded scene already used no longer spawns as cubes and spheres.
- **Compiler changes** (Prism's gap 4): a `--commands` run whose project does not open stops at once with why (exit code 2), `status` says why in `project_error`, `save_scene` without a project needs an absolute path, and `build_game` says when the build came from another `lane.exe` than the editor's.
- `set_mesh` takes the model's material unless one is given (item 2 below). `extrude` takes either winding; string ids are echoed; edit tools reply with the entity as it ended up (clamped values, mesh and material paths).

## Top gaps, ranked by how much they would help the next AI-built game

1. **The agent can't play the game.** `play` starts Play, but no tool presses keys, and no tool reads the game's state.
   - I could watch the shades close in on an idle player in screenshots. I could not walk the maze, check collision or reach the exit in the real game.
   - Everything about movement was checked only in unit tests, against a level built in code.
   - Fix: a `play_input` tool that holds WASD/buttons for N ticks, or better, `step` (run N fixed steps with a given `game.Input`, paused, deterministic; the host already records Input per tick for replays). Add a `game_state` tool that returns `game.summary` and `ticks`, and a hook (`game.inspect`) so a game can publish key-values (fuel, phase).
2. **No prefabs or bulk placement.** The maze is 96 hedge blocks, and each brazier is a block, a flame and a light.
   - All of it went through `create_entity`, one JSON object per entity, typed out in full: about 15 KB for the hedges alone, and 55 commands for 6 braziers, 4 shades, the player and the exit.
   - The engine has prefabs (`eng/scene/prefab.lane`), but no tool exposes them.
   - Fix: `make_prefab` / `instantiate` (with position and overrides, many at once), and a way to `batch` from a file the agent writes, so generated levels needn't pass through the agent's output.
3. **A project whose game doesn't compile can't be opened.**
   - `open_project` gives up when `prepare_game` fails ("The game did not build"). A new game's first build has to happen on the command line, because `build_game` needs an open project.
   - Worse, `status` then crashed the editor (fixed here: see "Fixed on the way").
   - Fix: open the project without a game: Play disabled, the status bar saying why, and `build_game` working. Also add a `new_project` tool around `templates/game` (File > New Project has no tool).
4. **The game camera always looks at the scene origin.**
   - `game.View` is an eye and a field of view, and the editor and the player aim at (0, 0, 0). The camera can't follow the player, so Lantern Run uses a fixed overview, and the maze has to be centred on the origin.
   - A follow camera (the lantern's pool of light up close) would have suited the game much better.
   - Fix: `View.target` (and the editor's `game_camera` using it).
5. **Uniform scale only, and no meshes from data.**
   - A hedge can't be a long, thin, short box, so every wall is a 2 m cube: 96 entities where about 30 boxes would do, and hedges as tall as they are wide (sunk into the ground to look lower).
   - Fix: per-axis scale on transforms, or a `create_mesh`/box-with-size tool (procedural meshes).

## Everything else, in order of discovery

### Starting a project (small cost)
- Wanted: a new game project. Did: copied Spin's `Lantern.lproject`, `project.lane`, `project.imports` and `app/main.lane` by hand.
- No tool makes a project, and the template's `.lane.in` placeholders need File > New Project.
- Fix: `new_project` (see gap 3).

### `status` crashed the editor (fixed)
- `editor/commands.lane` used `select(a.has_db, u64(assetdb.record_count(a.db)), 0)`. Lane's `select` evaluates both arms, so with no asset database (a project that failed to open) the first `status` call crashed the editor.
- Cost: one start_editor, a crash with no message through MCP ("not running"), and running `editor.exe --commands` by hand to see the stack.
- Fixed here: an `if`. The MCP server could also report the editor's exit (code, last stderr lines) instead of "not running".

### `create_entity` ignored `.lmat` paths on built-in shapes (fixed)
- `create_entity {mesh: "cube", material: "assets/materials/hedge.lmat"}` silently used a palette color. The code applied a file material only when the mesh was *not* built-in, though the schema promises both.
- Cost: noticed only from a screenshot (flat olive hedges), then a second batch of 114 `set_material` commands.
- Fixed here: a material that isn't a palette number is a file material, for any mesh.
- Also: a tool should echo what it applied (create_entity returns only id and name), so the agent sees "material: palette 1" instead of finding it in a screenshot.

### No emissive materials
- Wanted: glowing brazier flames. `.lmat` parses `emissive`, but the renderer ignores it ("reserved").
- Did: an orange sphere for the flame, with the point light just above it so the sphere's top catches the light. A light inside the sphere would leave it black.
- Fix: render emissive, ideally with bloom.

### `write_texture` needs the pixels inline
- It takes base64 RGBA in the call. That's fine for an 8 x 8 noise (the shade texture: 344 base64 characters).
- A 256 x 256 texture is 350 KB of base64 (hundreds of thousands of tokens), which an agent would have to compute and then copy into its own output.
- Did: generated PNGs with a script (`tools/textures.py`, gone since the second pass) into a scratch folder and brought them in with `import_asset`, which worked very well (each import about 20 ms).
- Fix: `write_texture` with a `source` file path, or a small procedural spec (noise, cells, gradient, normal-from-height) evaluated in the editor.

### Components: numbers only, no references
- Fields are f32 or u32, at most 12 per entity across all its components. There's no entity-reference field, so a brazier can't name its flame light, and a player can't name its lantern.
- Did: conventions. The light is the entity's own or its first child's, and hedges are any meshes under the Maze entity.
- Fix: an entity-reference field type, shown as a picker in the Inspector.

### Seeing what Play is doing
- `screenshot` shows the scene only, without the game's HUD (the lantern's oil bar and the end message).
- `get_log` has no game output, and `summary` is never shown.
- I couldn't tell from tools whether the run ended in "caught" or "burnt out". Fix: see gap 1, and a `screenshot` option that includes the game's HUD.

### The log drowns in batch lines
- A 96-entity batch writes "A tool added an entity (Ctrl+Z takes it away)" 96 times, and `get_log` (50 lines) then shows nothing else.
- Fix: one status line per batch ("A tool added 96 entities").

### Lighting by trial and error (3 rounds)
- The first lights (point 30, lantern 24) blew out the corridors. The first textures were authored too dark: an sRGB value of 40 is about 0.02 linear, so the hedges were black under moonlight.
- Each round meant changing intensities and taking a screenshot: cheap (about 40 ms a screenshot), but blind.
- Would help: a `measure` tool (luminance or exposure at a point or region of the screenshot), or a histogram with the screenshot.

### Not attempted
- **Audio.** The game has none. There's no tool to place sounds, and I didn't look for a game-side audio API.
- **Shadow budget.** 9 shadowed point lights fit in `local_shadow_budget` 16. No tool says which lights actually got a shadow slot.

## What worked especially well

- **`build_game`** gave structured diagnostics with file, line, column, length and the compiler's code (a deliberate `return 0.5` from a `u32` function came back as `L0200 expected u32, found float literal` at line 96, column 41). A good build loads into the editor by itself, in about 1.6 s.
- **Components from code.** `list_component_types` showed the five components with labels and ranges right after the first build. `set_component` took field names.
- **`batch` as one undo step.** The 96 hedges were one Ctrl+Z for the user. 114 commands ran in one call without trouble.
- **Materials hot-reload.** Rewriting `shade.lmat` changed the shades in the next screenshot, and re-importing a texture did too.
- **`import_asset`.** It converted and reported ready in one call, with the size.
- **`set_environment`.** One call set night: moon, sky, ambient, fog, GTAO and the shadow budget. It returns the full environment, so the agent sees what stuck.
- **The game contract.** `configure`, `step` and `pose` are plain functions, so the rules were testable on a level built in code (6 tests, 1.5 s). That's what made gap 1 survivable.
- **Speed.** Tools answered in a frame, so the whole scene, from empty to saved, took about 15 tool calls.

## Numbers

- Tool calls to build the scene: 3 entity batches (3 + 96 + 55 commands), 1 batch of 114 `set_material` (bug workaround), and 4 lighting rounds.
- Assets: 4 imported 256 x 256 textures, 1 inline 8 x 8 texture and 6 materials.
- Game code: 2 Lane files (about 600 lines) and 6 tests. 2 compile errors in total: an enum-to-u32 cast at the first CLI build, and the deliberate one.
- Engine fixes made on the way: 2 (`editor/commands.lane`).

## Second pass: the art from eng.procgen recipes (main at `68d412f`)

The hedges, the ground and the braziers were redone with the procedural tools: texture recipes (`.lproc` + `bake_asset`, since `c339cd9`) and mesh recipes with `set_mesh` (since `929b924`). Lantern Run now has its own recipe library, [assets/recipes](assets/recipes), built by `project.lane` as `build.dll("procgen", "assets/recipes")`:

| Recipe | Kind | What | Used by |
|---|---|---|---|
| `boxwood` | texture | oval leaves in three layers over soft clumps | `assets/materials/hedge.lproc` |
| `garden_gravel` | texture | pebbles of a few tones in packed earth, a fallen leaf here and there | `gravel.lproc` |
| `forged_iron` | texture | hammer dishes, blue-black forge scale, soot, rust | `iron.lproc` |
| `dressed_stone` | texture | coursed blocks, chisel strokes, chipped joints, lichen | `stone.lproc` |
| `garden_floor` | built mesh | the cube's box with the gravel tiled every 2 m | the Ground entity |
| `brazier_plinth` | built mesh | a beveled block and cap | each Brazier entity |
| `fire_basket` | built mesh | a post, three curved legs, a deep bowl, a band, eight prongs | a new child of each Brazier |

The `.lproc` files bake beside themselves over the old materials' paths (`hedge.lmat`, `gravel.lmat`, `stone.lmat`), so the 96 hedges and the exit took the new look without a single scene edit. `tools/textures.py` and its four PNGs are gone. Before and after: [docs/](docs/).

Gameplay didn't change and the 6 tests pass. A brazier's light is still found among its children (`light_entity` scans them all), so a third child for the basket was safe.

### What was easy

- **Writing a recipe.** It's an `spmd fn` from uv to a `pg.Texel`, with parameters as `@range`/`@label` fields, just like gameplay components. The README's example and the six samples were enough to write four new textures without reading the baker.
  - Two compile errors in total, both the same one: `for (k in 0..2)` makes `k` an `i32`, and a `u32` seed needs `bitcast(u32, k)`. The coordinator's diagnostics pointed at the column.
- **`bake_asset`'s contact sheet.** Every channel, a lit sphere and a lit plane in one picture. It was the main way to judge a texture.
  - It caught the first hedge showing too much dark inside, and the stone's joints and lichen being too harsh, before anything was in the scene.
  - Each bake took 50 to 75 ms (512², CPU) plus the conversion. A round of four textures came back in about 4 s, including starting the editor.
- **Tuning through `params`.** The hedge's second and third rounds were `bake_asset {path, params: {...}}`: no code change, and the values stay in the `.lproc` for the user's sliders.
- **Baking over an existing material's path.** It updates every entity that uses it at once.
- **Built meshes in cube units.** `box`, `lathe`, `sweep` and `array_radial` made the fire basket in about 60 lines. Making it in the built-in cube's units meant `set_mesh` needed no transform changes. The mesh contact sheet (four turns, wires, normals) showed the leg curve and the prongs were right first time.
- **Speed.** Building the library took 0.25 s, a mesh bake 1 to 4 ms.

### What was missing or broken

1. **`set_mesh` takes only a model's first mesh.** A built recipe with two materials (stone plinth, iron basket) bakes to a `.glb` with one mesh per material. `set_mesh` uses `instances[0]` and drops the rest without a word: the brazier showed its plinth and no basket.
   - Did: split it into two recipes, `brazier_plinth` on the brazier entity and `fire_basket` on a new child entity (`create_entity` with the `.glb`, which does make every part).
   - Cost: a screenshot to notice it, a recipe split, and 6 extra entities in the scene.
   - Fix: `set_mesh` puts the extra parts on children (the way `create_entity` does), or at least refuses a multi-mesh model with a reason ("this model has 2 meshes").
2. **`set_mesh` keeps the entity's old material.** When the entity already has a mesh, the model's material is ignored unless `material` is given. That contradicts its description ("with the model's material unless one is given"). It looked right by luck (the old cube was already `stone.lmat`).
   - Did: always pass `material`.
   - Fix: take the model's material when none is given, as described.
3. **No way to wait for the asset database.** After the editor opens, `set_mesh` on a freshly baked `.glb` fails ("not converted yet"), and `screenshot` happily returns untextured or entirely black frames, because textures and meshes are still streaming.
   - Did: put a `bake_asset` of a 12-triangle mesh first in every command file. It waits for its outputs' conversion, so it works as a barrier.
   - Cost: two wasted runs of black screenshots before I understood why.
   - Fix: a `wait_assets` tool (or a `settle` flag on `screenshot`) that returns once the database is idle and the viewport has everything resident.
4. **The tools reach whichever editor holds the pipe.** The user had the Sample project open in their own editor under FastIDE. It held the pipe and locked main's `editor.exe` and `mcp.exe` against rebuilding. My session's `mcp.exe` was also the old build, without `bake_asset` or `set_mesh`.
   - Did: built the editor in my worktree and ran every step headless: `editor.exe Lantern.lproject --no-remote --commands FILE --exit-after-commands`, with a small script that saves the images out of the JSON replies.
   - This worked well: 2 to 5 s a round, the whole art pass in about 20 runs, and nothing touched the user's editor.
   - Fix: let `start_editor` (or the MCP server) start a private editor on its own pipe name for an agent, and say in `status` which editor and project the tools reach.
5. **`get_entity` reports a baked mesh as a number.** After `set_mesh`, `"mesh": 2` instead of `assets/meshes/plinth.glb`, so the agent can't confirm from the reply what an entity draws.
6. **A meshes contact sheet ignores the recipe's materials.** It renders grey, so the iron basket and stone plinth were first seen together only in the scene. Its wireframe also sits offset from the lit model (already noted in the procgen hand-over).
7. **No delete tool for assets.** The first two-material `brazier.lproc`/`.glb` were removed with file tools. The database noticed, but an editor user would expect to delete from the asset browser, and an agent through a tool.
8. **`bake_asset` reported `bake_ms: 0`** for a hedge rebake whose `params` changed. The files on disk were new, so the bake happened (probably by the watcher seeing the `.lproc` write first), but the reply's times were empty.
9. **"not found" with no path.** Opening a project path that didn't exist (Git Bash had rewritten my `/samples/...` environment variable) logged only "not found" and fell back to the starter scene. `status` showed `project: null`. The log line should name the path.
10. **The pre-commit `lane fmt` re-stamps the bakes.** The hook reformatted three recipe files, which changed their code hash. The next time the editor opened the project it re-baked the meshes, leaving the committed `.glb` files out of date.
   - Did: rebuilt, let it re-bake, and committed the new bakes.
   - Fix: run `lane fmt` before baking (a recipe library's save could format first), or hash the recipe's tokens rather than its bytes.

### Still not done (out of scope for this pass)

- The flames are still orange spheres lit from above (no emissive; see "No emissive materials"), and the shades plain spheres.
- Hedges are still 2 m cubes sharing one texture tile each (gap 5). A rounded, lumpy hedge block from an SDF recipe would look better, but adjacent blocks would show seams until per-axis scale lets one mesh span a wall.

### Numbers (second pass)

- Recipe library: 5 Lane files, about 600 lines. 4 texture recipes and 3 mesh recipes.
- Bakes: 4 textures at 512² (3 to 4 rounds of tuning for the hedge, 2 for the iron and stone), 3 meshes (12, 88 and 2060 triangles).
- Scene edits: one `batch` of 13 commands (Ground and 6 braziers `set_mesh`, 6 baskets `create_entity`), then `save_scene`.
- Headless editor runs: about 20, each 2 to 5 s.
