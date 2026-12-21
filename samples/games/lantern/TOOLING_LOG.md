# Lantern Run: tooling log

Lantern Run was built by an AI agent (Claude) through the running editor's MCP tools (`tools/mcp`, as of `c9a0fbf`). It's a capstone test of whether an AI can make a whole game with them. This log records every place the tools or the engine fell short, and what worked well. Code was written with file tools. Everything an editor user would do went through the tools: the scene, the materials, the textures, the lights, the environment, saving, building, Play.

Costs are the agent's: tool calls, tokens of JSON it had to write out, and rounds of trial and error.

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

### Since: procedural assets

Two of these gaps are closed by [eng/procgen](../../../eng/procgen/README.md): textures and
meshes are Lane recipes (`.lproc`), baked by the asset database, previewed with
`bake_asset`, and swapped onto existing entities with `set_mesh`. The art was redone that
way (the README's "Procedural art" has before and after):
- `write_texture` with inline pixels and Python scripts are no longer needed: a texture is a
  recipe and its parameters, and the agent sees a contact sheet of every channel and the
  material lit.
- Gap 5's "no meshes from data" is a mesh recipe: the ground (its texture tiled every 2 m),
  the braziers, the exit's arch and the rocks are baked meshes. Per-axis scale is still
  missing, so the hedges are still 2 m cubes.
- Found on the way: a second textured material could stay white for good (its textures
  were never asked for again after the upload budget skipped them; fixed in eng.assetdb),
  which is why the first screenshots of this sample had flat grey hedges.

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
- Did: generated PNGs with a script (`tools/textures.py`) into a scratch folder and brought them in with `import_asset`, which worked very well (each import about 20 ms).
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
