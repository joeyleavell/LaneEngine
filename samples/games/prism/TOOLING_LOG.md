# Prism Relay: tooling log

An AI agent (Claude) built Prism Relay to test LaneEngine's newer systems end to end: collision (`eng.collision`), procedural assets (`eng/procgen`) and the material system's three domains (surface, volume, post process). This log covers each system: what was easy, what was missing or broken, the workarounds, and timings. [Lantern Run's log](../lantern/TOOLING_LOG.md) is the model, and its gaps are referred to as Lantern's.

How it was built: code with file tools. The scene, bakes, materials, environment and screenshots went through the editor's commands, run headless from the agent's own worktree build (`editor.exe Prism.lproject --no-remote --commands FILE --exit-after-commands`), as Lantern's second pass did. The user's editor was never touched.

## Fixed since

- **Playing the game** (gap 1): `play_step` runs fixed ticks with scripted input (WASD, E/Q, jump, mouse look and buttons) off real time, `game_state` returns the game's `inspect` values with the tick and camera, `play_run` runs real time, and screenshots in Play include the HUD. [tools/play_chamber1.py](tools/play_chamber1.py) solves chamber 1 through them. See "Playing the game" in [tools/mcp/README.md](../../../tools/mcp/README.md).
- **Baked models keep their materials** (gap 2): the baker writes each `.lmat` into the `.glb` (`extras.lmat`), and a model placed from the Content panel or `create_entity` without `materials` gets them. A model the loaded scene already used no longer spawns as cubes and spheres.
- **Compiler changes** (gap 4): a `--commands` run whose project does not open stops at once with why (exit code 2), `status` says why in `project_error`, `save_scene` without a project needs an absolute path, and `build_game` says when the build came from another `lane.exe` than the editor's.
- `extrude` takes either winding; string ids are echoed; edit tools reply with the entity as it ended up (clamped values, mesh and material paths).

## Top gaps, ranked by how much they would help the next AI-built game

1. **The agent still can't play the game** (Lantern's gap 1, unchanged).
   - Nothing presses E, so no tool can solve a chamber in Play.
   - For the screenshots I set the solved angles on the components and moved the pilgrim before pressing Play, then never saved.
   - The playthrough was checked only by a test that loads the saved scene and walks a scripted path.
   - `screenshot` still leaves out the HUD.
   - Fix: a `step` tool with an Input (buttons included), and a `game_state` tool.
2. **A baked model with several materials loses them** (worked around).
   - A built mesh recipe takes a list of `.lmat` paths, but the `.glb` it writes keeps only each material's *name* with a grey factor.
   - `create_entity` of the mirror (brass and silvered glass) gave both parts plain grey, found in the first textured screenshot.
   - Fix here: `create_entity` takes `materials`, a `.lmat` per mesh in order. The generator lists them per model.
   - Real fix: the baker writes each `.lmat` path into the `.glb` (material `extras`), and the importer and the editor's model drop use it. A model dragged in from the Content panel is still grey.
3. **Material instances only on scene materials, and no tools for fog or post** (fixed here).
   - Surface materials apply only to scene material records, not to `.lmat` files. Model parts draw with `.lmat` files, and palette records are shared, so `set_surface_material` had nothing per-entity to change.
   - Added: `own: true` gives the entity a scene material of its own first. Every crystal, relay and beam style has its own, so the game can drive each one's `glow`.
   - There was no tool for fog volumes or the post chain. Added: `set_fog` (a scene file's fog object, material and values by name), and `post` in `set_environment` and `get_environment`.
4. **A compiler update mid-session breaks a headless run quietly.**
   - Another session replaced `Lane-stages\bin\lane.exe` at 02:37. The game's next build no longer matched my editor's compiler, so the project would not open ("Build game and editor with the same Lane compiler").
   - Every later command of that run failed with "No entity ...", and only the first said "No project is open".
   - Its `save_scene` then wrote the starter scene to `scene.lscene` in the working folder (it got into a commit and was removed).
   - Fix: a `--commands` run should stop at the first command when the project did not open. `status` should say why it did not open.
5. **No bulk placement or prefabs** (Lantern's gap 2).
   - 240 commands built the temple: 6 chambers, 41 collider entities, 26 pieces with gems, props, shafts and beam styles. I wrote them with a Lane program ([tools/layout](tools/layout/main.lane)), which is generated data passing through a script rather than through tools.
   - Uniform scale also drives the design (Lantern's gap 5). Walls are baked per chamber, and invisible collider entities carry the boxes. The beam is drawn as hundreds of 0.5 m pieces, because a scaled rod would be fat.

## Collision (`eng.collision`)

**Easy:**
- The beam is a stack of `raycast` calls (`trace` in [rules.lane](src/rules.lane)). It worked on the first test run.
- `add_scene` turns the scene's box colliders into the level. The game adds its own pieces with an owner and a layer.
- `set_box` followed by `refit` turns a mirror, and opens a door by moving its box out of the level.
- `move_character` gave sliding along walls, stopping at a closed door and walking through an open one with no tuning: `Character{ radius, height, step }` and a gravity term.
- Determinism came for free: the digest test and every scene test pass at lane counts 4 to 64.

**Missing, broken, worked around:**
- Reflecting at the hit point drifts the beam. A mirror's box has thickness, so a reflected beam leaves 0.1 m off the grid line, and after a few mirrors it misses a 0.3 m relay. The first test caught it.
  - Workaround: reflect at the glass's centre plane (from the mirror's own normal), and start the new ray outside the box.
  - Not an engine bug, but a "first hit on a thin box, and where its mid-plane is" helper would have saved it.
- Mesh colliders need the loaded model, which a game doesn't have at `configure`. All colliders are boxes, on 41 entities with no mesh of their own.
- Triggers weren't needed: the goal is a distance check.
- Scenes have no layer names, so the game's own layers are bits 20 and 21.

**Timings:** 9 scene tests and 8 unit tests ran in 138 s in the interpreter at four lane counts. Tracing a chamber is at most 10 raycasts a step.

## Procedural assets (`eng/procgen`)

**Easy:**
- Six texture recipes and twelve built mesh recipes, about 1,250 lines, written from the README and Lantern's recipes. There was one compile error: `pg.params` returns a value, not a pointer.
- The contact sheets showed every asset before it was in a scene. They caught the brass looking flat and the sandstone's joints being too dark.
- Tuning went through `bake_asset` `params` (sandstone joints, broken flagstones, tarnish) with no code change.

**Missing, broken, worked around:**
- The column's fluted shaft came out black. `pg.extrude` wants the outline counter-clockwise in its (x, z) frame, I gave it clockwise, and nothing said so. The contact sheet's normals panel showed it only as darker.
  - Fix: `extrude` could check the winding and flip it, or the docs could say which way.
- The baked `.glb` loses its `.lmat` paths (gap 2 above).
- Mesh recipes are plain `fn`s, and eng.procgen's hashes are `spmd`, so they can't be called from them (L0105). I wrote a scalar hash. A scalar `pg.rnd` would help.
- A turned frame for `lathe` is missing: a gem's nose and a lamp's barrel point along x. I wrote `lathe_axis`.
- The mesh contact sheet's wireframe is still offset from the model (already noted in the procgen hand-over).
- `bake_asset` replies echo string `id`s as 0, so six images saved over each other. Numeric ids work.
- Recipe edits change the code hash, so baked files go stale after `lane fmt`. I formatted first and re-baked before committing (Lantern's item 10).

**Timings:**
- Texture bakes at 512², on the CPU: 80–150 ms each (the recipe 12–45 ms, maps 35–67 ms).
- Mesh bakes: 0.2–6 ms (a chamber is 3,928 triangles in 5.7 ms).
- Building the recipe library: under 1 s.

## Surface materials (`crystal`, `beam`)

**Easy:**
- A surface material is a parameter struct and an `spmd fn` to `SurfaceOutput`, with the G-buffer stage copied from `samples/materials`.
- Animated veins came from `s.frame` and world-space waves.
- Driving parameters at runtime worked from `pose`: `material.set_floats` on an instance of the record's params, then mark the record dirty.

**Missing, broken, worked around:**
- The game needs boilerplate to change one float (`surface_floats` in [prism.lane](src/prism.lane), about 30 lines): find the record, its definition, an `Instance`, `set_floats`, and copy back. A `scene.set_surface_float(w, mid, name, value)` would make it one line.
- Changing a parameter's default in the struct doesn't reach existing instances, because the scene saved their parameter bytes. I lowered the beam's `strength` in code and nothing changed until I set it on the four instances.
- Emissive colors bleach to white through tone mapping and bloom. The red and blue beams read as pink-white and pale blue until the emission was lowered from 40 to 12 and the grade's starting saturation raised.
- Play didn't restore surface parameters or the post chain on Stop. The materials session fixed this minutes before I pushed the same fix (63d9cd3), so mine was dropped.

## Volume material (`light_shaft`)

**Easy:**
- It took the sample's injection stage with one `case`.
- The shafts showed up as hazy columns in the first screenshot.
- `brightness` driven per frame through `set_fog` worked.

**Missing:**
- There was no tool to place one (`set_fog` added).
- Fog shapes are boxes and spheres only. A slanted shaft is a rotated box, so its ends are square.

## Post-process material (`temple_grade`)

**Easy:**
- A parameter struct and a fragment stage. Driving `exposure` and `saturation` from `pose` through `World.post` worked.

**Missing:**
- There was no tool for the chain (added to `set_environment`).
- Nothing in the editor's own screenshot says which post passes ran. The editor's viewport looks the same in edit mode, so the scene is dim while editing too.

## Engine changes made for the game

- `ece58d8` **`eng.game`.**
  - `View.target`, so the camera can frame the current chamber (Lantern's gap 4).
  - Buttons `USE` (E) and `USE_BACK` (Q). Before this, a game had only movement and R.
  - The editor holds every button pressed in a frame until the next step.
- `153fc37` **Editor tool commands.** `set_fog`, `post` in `set_environment` and `get_environment`, and `own` in `set_surface_material`.
- `1a23d88` **`create_entity` `materials`.** A `.lmat` per mesh of a model.

## What worked especially well

- **The headless `--commands` loop.** A scene rebuild with bakes is 250 commands in about 8 s. A look round with Play and screenshots takes about 6 s. There was no pipe, and the user's editor was never involved.
- **Tests on the saved scene.** Loading `scenes/temple.lscene` in a test made the shipped level verifiable: solutions, isolation between chambers, and a full walk-through. It caught two of my own miscounts.
- **Play needed no extra glue.** The game's `reserve` and `draw` drew the beam, the hidden style entities supplied its meshes and materials, and the same build ran in the editor and in `prism.exe`.

## Numbers

- **Game code:** 3 Lane files, about 1,200 lines. 12 tests in 2 files.
- **Recipes:** 3 Lane files, about 1,250 lines. 6 textures at 512² and 19 baked meshes.
- **Material library:** 4 Lane files, about 330 lines. 2 surface, 1 volume and 1 post material.
- **Scene:** 207 entities from 240 commands, then 10 tool edits (beam strengths, colors, the sanctum's camera).
- **Headless editor runs:** about 25, each 5–15 s.
- **Compile errors:** about 10 over the whole game, each fixed from the diagnostic's line and column.
