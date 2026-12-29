# mcp: the editor as tools for AI agents

`lane-out\mcp\mcp.exe` is an [MCP](https://modelcontextprotocol.io) server on stdio.
Its tools are the running editor's commands: an agent can read the scene, build it,
import and make assets, look at the result, build the game's code and tell the user
what to try, all while the user watches and can undo any of it.

```text
lane build --target mcp
claude mcp add laneengine -- C:\Development\LaneEngine\lane-out\mcp\mcp.exe
```

The repository's `.mcp.json` registers it for Claude Code sessions opened here.

## How it works

The editor serves a named pipe, `\\.\pipe\LaneEngine.Editor` (`editor/remote.lane`; the
first editor to open takes it). Requests and replies are one JSON object a line:

```text
{"id": 1, "command": "create_entity", "args": {"mesh": "cube", "position": [0, 1, 0]}}
{"id": 1, "ok": true, "result": {"id": 1048584, "name": "Cube 3"}}
{"id": 2, "ok": false, "error": "No entity Crate: list_entities gives the ids and names"}
```

A screenshot's reply adds `"image"`, a base64 PNG. Requests run between the frame's UI
and its submit, one a frame; a screenshot, an import or a build replies on a later frame.
`mcp.exe` turns MCP's `tools/call` into these requests and the replies into tool results
(text, and an image for screenshots). With no editor running, every tool says so;
`start_editor` opens one (`lane-out\editor\editor.exe`, beside `lane-out\mcp`) and
replies with its `status`, as an error when the project did not open.

**Every command answers.** When something goes wrong while one waits, its reply is the
reason, at once:

- The game stops on a runtime error (an index out of range, a failed `expect`): the error's
  text with its file, line and column, and where the game was. Play has stopped and the
  editor goes on; `status` keeps it as `last_error`. A crash (a bad pointer, a stack
  overflow) or an arena out of space still ends the editor.
- Play stops, the project changes or the editor exits while a command waits: the reply
  says which. An editor that ends without a word: `mcp.exe` gives its exit code.
- The project did not open: every command that fails for it ends with `The project did not
  open: ...` and the whole reason, which the editor shows the user too.
- The editor is minimized, so no frame runs: a command that needs one says so.
- Another tool is connected: the pipe serves one at a time, and `mcp.exe` says so.

A native file dialog is the exception: the editor answers nothing while one is open.

**What a long command waits for.** With `"progress": true` beside `"command"`, a command
that waits longer than two seconds sends lines `{"id": 3, "progress": "Waiting for 12
assets: ..."}` before its reply, every two seconds (`mcp.exe` asks for them when the client
gives a `progressToken`, and passes them on as `notifications/progress`). The status bar
and the log say the same every ten. A reply that gave up names the assets and their states.

A request's `id` may be a number or a string; the reply echoes it as sent.

The same requests run without the pipe: `editor.exe Project.lproject --commands FILE
--exit-after-commands` answers each line of FILE on stdout (scripts, tests, CI). When the
project does not open, such a run answers one error (`"The project did not open, so no
command ran: <path>: <why>"`) and exits with code 2; `status` says why in
`project_error`. Without a project, `save_scene` needs an absolute path, so nothing lands
in the working folder.

**An editor of your own.** `editor.exe Project.lproject --pipe NAME` serves the tools on
`\\.\pipe\LaneEngine.Editor.NAME` (a full `\\.\pipe\...` path is taken as it is),
so an agent's editor never meets the user's, which holds the default pipe. Set
`LANE_EDITOR_PIPE=NAME` for `mcp.exe` to talk to it (its `start_editor` passes `--pipe
NAME` on). Any program can also speak the pipe's lines directly:
[samples/games/prism/tools/play_chamber1.py](../../samples/games/prism/tools/play_chamber1.py)
does.

## The tools

`eng/tooling/tooling.lane` lists them (names, descriptions, JSON schemas); the editor
test `every eng.tooling command has a handler` keeps that list and `editor/commands.lane`
in step.

- **Reading:** `status`, `list_entities`, `get_entity`, `list_component_types`,
  `list_assets`, `get_environment`, `get_quality`, `get_log`, `asset_status`.
- **Culling:** `culling` reads and sets frustum, LOD and occlusion culling, freezes them, and
  shows the "Culling and LODs" view.
- **Ground truth:** `path_trace` shows the picture that light would really make, traced ray by ray
  (`samples` waits until each pixel has that many), and `compare_to_truth` says how far the real-time
  frame is from it, for each part of the light, and can add its numbers to a table
  ([eng.render.compare](../../eng/render/compare/README.md)).
- **Seeing:** `set_camera`, `focus`, `screenshot` (the viewport's scene, without the
  editor's overlays, scaled to `max_width`; in Play with the game's HUD unless `hud:
  false`, and the reply carries `state`, as `game_state`). A screenshot waits until the
  material library, model conversions and the scene's render rows are done, so it never
  shows a half-loaded scene. After `wait` seconds (default 120) it takes the picture anyway
  and `warning` names what is missing.
- **Cutscenes:** `preview_cutscene` holds the viewport at any second of a `.lcine` without playing the
  game, for a `screenshot` of the shot, and returns the camera, the shots, the cues and the names the
  scene has no entity for ([eng.cine](../../eng/cine/README.md#in-the-editor)).
- **Editing the scene:** `create_entity` (empty, cube, sphere, a project model, a light),
  `open_prefab`, `close_prefab`, `make_prefab`, `place_prefab`, `update_prefab`, `revert_prefab`, `unlink_prefab`,
  `delete_entities`, `set_transform`, `rename_entity`, `set_parent`, `set_visible`, `set_casts_shadows`,
  `set_material`, `set_light`, `remove_light`, `set_component`, `remove_component`
  (gameplay components and the built-in `collider`, `body`, `sound`, `particles`, `dry_hull` and `animator`),
  `set_environment` (the scene's render settings), `set_quality` (a preset or single
  settings, for this run only: no undo step, and the user's saved choice stays), `batch`, `undo`, `redo`, `select`,
  `save_scene`, `open_scene`. `set_component` refuses a value outside its field's range;
  `open_scene` says which entity, component and field, or which count and limit, a scene
  failed on; `save_scene` adds a `warning` when the project's game is newer than the loaded
  one and has other components.
- **Terrain:** `list_landscapes` (the presets by group, each kind's sliders with their ranges, the
  stamps), `create_terrain` (`{"landscape": {"preset": "Fjord", "seed": 3}}` with its ground materials and
  rivers, or plain numbers: hills, mountains, cliffs, a level meadow; paths as lists of points, materials
  with rules), `set_terrain` (change them; `landscape: {sliders: {height: 900}}` changes one slider, `stamp:
  {kind: "crater", x, z, size}` adds a stamp, `{index: 0, x: 40}` moves it; what was sculpted stays on top),
  `edit_terrain` (sculpt, paint, cut holes or lay a path, along points; `grow` and `thin` its trees, or
  `plant` single ones), `import_heightmap`, and
  `get_terrain`, whose `points` answer the ground's height, slope and material: place things with
  it. With `radius` they list the trees around them too. `raycast` hits the terrain and trunks
  (`"terrain": true, "plant": "wood/oak"`). A wood is one call: `set_terrain {"plants": [{"name", "spacing",
  "on", "kinds": [{"model", "tints"}]}]}`. `season_tints`, `season_leaves`, `season_from`, a grass's `season_tip` and a
  layer's `season_layer` say how it is at a season of 1; `set_environment` with `season_outside`, or `season_inside`,
  `season_center` and `season_radius`, brings that season. A stream is too:
  `set_terrain {"rivers": [{"name": "brook", "bed": 4, "points": [[x, z, width], ...]}]}` lies on the ground and
  digs its bed; with `[x, y, z, width]` you give the surface's height. `still` holds bays and ponds;
  `color`, `clear`, `ripple` and `foam` say how water looks, and `swell` gives still water long waves that lift boats,
  `wave_foam` white crests on them, surf at the shore and wakes
  (`set_component` with `dry_hull` keeps the water out of a boat). `get_terrain`
  with `points` tells the water's surface, depth and flow there. See
  [eng.terrain](../../eng/terrain/README.md).
- **Models and everything that makes them:** `list_tools`, `describe_tool` and `run_tool` are one list of
  every tool of the Modeling window and every generator there is. See
  [Modeling with tools](#modeling-with-tools). `get_model` tells what a `.lmodel` is made of and what the window
  is set to; `model_screenshot` draws it from any `side` without moving the user's view, or their whole Modeling
  window with `"of": "window"`. `edit_model` is the older, shorter form: the same tools as `steps` of
  `{"do": ...}`, each an undo step of its own, on a new `shape`, an entity's model, a `path` or the open one.
- **Hidden land:** `hide_land` lays a bank of mist over a circle of the terrain or all of it, and
  rolls it back with `show`. To look at only: no scene file or undo has it.
- **Collision:** `raycast` (a ray, or a sphere with `radius`, through the scene's
  colliders: entity, distance, point and normal, the first hit or `all` of them nearest
  first) and `overlap` (the entities whose colliders a sphere or upright capsule at
  `center` touches). Both build an [eng.collision](../../eng/collision/README.md) level
  from the visible entities' colliders (mesh colliders from their models' data; a reply
  says `meshes_skipped` when a model could not be loaded); triggers count only with
  `triggers: true`. Colliders themselves are set with `set_component` and
  `remove_component` on the built-in component `"collider"`: fields `shape` (box,
  sphere, capsule, mesh, or hull: the model without its hollows, set on its root, which can be a
  moving body), `center` and `half` ([x, y, z]), `radius`, `height`, `trigger`
  and `layer` (0-30); a new one fits the entity's mesh. `get_entity` shows an entity's
  collider and `list_component_types` lists it.
- **Navigation:** `find_path` answers whether someone who walks can get `from` one place `to`
  another (entities or [x, y, z]): `reachable`, `length`, the `corners` and which `jumps` it takes;
  when it cannot, `ends_at` and `short_by`. `navmesh` tells what can be walked on, which links lead
  nowhere and, `at` a place, how much can be reached from there; `show: true` draws it over the
  viewport for a screenshot. Both make the [navmesh](../../eng/nav/README.md) anew first when the scene
  changed. The component `"nav"` makes an entity an agent, a link, an
  area, or a region: in a world wider than 1 km, a box around each place agents walk in.
- **Rigid bodies:** the built-in component `"body"` makes an entity with a collider a [rigid
  body](../../eng/scene/README.md#rigid-bodies): fields `kind` (dynamic, kinematic, fixed), `mass`
  (kg; 0: from `density`), `density`, `friction`, `restitution`, `gravity`, `linear_damping`,
  `angular_damping` and `asleep`. `play_step` moves them, in a project without a game too;
  `get_entity` then gives their places, and `stop` puts them back.
- **Joints:** the built-in component `"joint"` on an entity under a rigid body holds that body to
  another ([how](../../eng/scene/README.md#joints)): fields `kind` (point, hinge, distance), `to` (the
  other entity's name; empty: the world), `low` and `high` (degrees about its Y axis; for distance
  metres, -1: as placed), `swing`, `speed` and `torque` (a hinge's motor), `collide`. `get_entity`
  gives its `problem` when it does nothing.
- **Ragdolls:** the built-in component `"ragdoll"` on an entity with an animator lets that character
  fall ([how](../../eng/scene/README.md#ragdolls)): fields `limp` (falls when Play starts), `mass`,
  `thickness`, `looseness`, `strength`, `stiffness`, `friction`. `get_entity` gives its `problem` when
  its skeleton is not a person's.
- **Sound:** sound emitters are the built-in component `"sound"` of `set_component` and
  `remove_component`: fields `sound` (a `.wav` of the project, e.g.
  `assets/sounds/hum.wav`), `volume`, `pitch`, `loop`, `autoplay` (starts with Play),
  `spatial` (3D at the entity), `near` and `radius` (metres: full volume up to `near`,
  silent from `radius`), `group` (`music`, `sfx`, `ui`). `get_entity` shows it and
  `list_entities` names its sound. `play_sound` plays a `.wav` of the project in the
  editor for the user to hear (`stop: true` stops it); to judge a sound yourself, bake
  its recipe with `bake_asset` (its waveform, spectrogram and loudness).
- **Particles:** `write_effect` writes a `.lfx` (its `layers`; an error names the member and
  writes nothing), `preview_effect` draws it at several times in one picture, with how many
  particles live in each, so look before placing it, and `list_effects` lists them. An entity runs
  one with the built-in component `"particles"`: fields `effect`, `autoplay` (starts with Play; it
  runs while editing too), `size`, `seed` (0: another each time), `tint`. Writing an effect again
  changes the ones that run. Textures come first (`write_texture`, `import_asset`).
- **Animation:** a character's root has the built-in component `"animator"`: `set_component`
  fields `clip` (a name; `get_entity` lists its `clips`), `files` (model files whose clips it can
  play too, fitted to its skeleton whatever its proportions and its bones' names: Mixamo
  animations without a skin, or another character; `fits` in `get_entity` says how many bones matched
  and the size), `speed`, `loop`,
  `autoplay`, `root_motion` (a clip that goes somewhere, like a walk not made in place, moves the
  entity in Play). Import a character and its animations with `import_asset`, `create_entity` the
  character, then set `files`. To put something in its hand: `set_parent` with `parent` the
  character and `bone` a name of its `bones` (`get_entity`), then `set_transform` from the bone.
- **State machines:** `write_machine` writes a `.lanim` ([the format](../../eng/anim/README.md#state-machines));
  a mistake writes nothing and names its line and place. `set_component "animator"` with `machine`
  gives it to a character. `set_machine_values` sets its values and steps it some seconds, and answers
  with the state each layer is in, the events its clips passed, how far they carried it and how much each limb of its `ik` shows: with `screenshot`, a way to check every transition without the game.
- **Shaders** use `create_shader` with `{"domain":"surface","name":"Water"}`. This writes a [marked source file](../../eng/shadergen/README.md), updates project registration and requests an asynchronous build. Edit the returned source and leave `generated.lane` to the engine. Use `set_surface_material` with `own` for distinct scene instances.
- **Profiles** use `material_profile`. Find reusable assets with `list_assets` and `kind` set to `profile`. Use `action` set to `read` to inspect the version, kind and data before applying. For example, save a layer with `{"action":"save","path":"assets/profiles/Moss.lprofile","kind":"layer","index":1}`, then copy it to another existing layer with `{"action":"apply","path":"assets/profiles/Moss.lprofile","index":2}`. Save refuses to replace a file unless `overwrite` is true. Indices start at zero. Water indices start with rivers followed by still bodies. Vegetation uses an index on save and matches the name on apply. See [profile types and local overrides](../../editor/README.md#reusable-profiles).
- **Assets:** `write_material` (a `.lmat`), `write_texture` (RGBA pixels as a PNG:
  procedural textures), `import_asset` (copies a .png, .jpg, .glb, .wav, .lmat, .lfx or
  .lscene into the project), `rescan_assets`. These wait until the asset database has
  the file converted, and fail with its message when the conversion does.
  `list_assets` leaves generated assets out, but counts all that are not ready in `pending`
  and names some in `pending_names`; `state: "pending"` or `"failed"` lists them all,
  generated ones too.
- **Procedural assets:** `bake_asset` bakes a `.lproc` (a recipe from the project's Lane
  recipe library, [eng/procgen](../../eng/procgen/README.md#texture-recipes), and its
  parameters) and returns a contact sheet image with the bake's numbers. Give `recipe` and
  `params` to write or change the file first (params merge over the file's), `size`,
  `seed`, `device`; `rebuild: true` compiles the recipes first (after editing their
  `.lane` files) and, when they do not compile, returns `{"compiled": false,
  "diagnostics": [...]}` with the compiler's file, line, column, code and message.
  - A sound recipe's ([eng.synth](../../eng/synth/README.md)) picture is its waveform, its
    spectrogram (30 Hz to 20 kHz, log) and its loudness over time; the reply has its
    numbers (`seconds`, `peak_db`, `rms_db`, `lufs`, `clipped_samples`, `onset_s`,
    `tail_s`, `centroid_hz`, `energy` bands, `lr_correlation`, `loop_seam`) and what each
    row of the picture shows.
  - A texture recipe's sheet is 4 x 2 tiles of 256: base color, normal, roughness,
    metalness; occlusion, emissive, the material on a lit sphere, on a lit plane (the
    material viewer's preview renderer).
  - A mesh recipe's is 3 x 2: the model lit from four sides, as wires, as normals; the
    reply adds its triangles and bounds.
  - The reply: `path`, `recipe`, `kind`, `output` (the `.lmat` or `.glb` written),
    `bake_ms`, `recipe_ms` (the recipe over every texel), `derive_ms` (normals and
    occlusion), `device` (`GPU: <name>` or `CPU: 8 threads`), `size`, `sheet` (the tiles'
    names, row by row).
  - It waits for the bake, the outputs' conversion and the pictures: about 0.5 s on a
    512² recipe.
- `set_mesh` swaps an entity's mesh in place for a built-in shape, `none`, or a project
  model's (a baked mesh recipe's `.glb`), keeping its components, children and transform;
  one undo step. It takes the model's material unless `material` is given.
  `create_entity` with a model and a `.lmat` gives every part of the model that material,
  `materials` one `.lmat` per part in order. Without them, a baked model's parts get the
  `.lmat` files its recipe named (the baker writes each into the `.glb`'s material
  `extras.lmat`), as a model dragged from the Content panel does.
- **Code:** `build_game` builds the project's game through its Lane build coordinator
  (`lane request --json <project> build`) and returns its diagnostics (file, line,
  column, message). A working build is loaded into the open project, at Stop if it plays:
  components keep their values by field name, and `editor` in the reply says what happened
  (`game_loaded`, `components_changed`, `scene_unsaved`, and `why`). `needs_reopen` is true
  when the game could not be loaded into the open project, which then keeps the one it has. When
  the build came from another Lane compiler than the editor's (its `lane.exe` was
  replaced after the editor was built), it fails with that reason instead of leaving a
  build the editor cannot load: rebuild the editor with the new compiler.
  `play`, `stop`.
- **Playing:** see [Playing the game](#playing-the-game).
- **The user:** `notify_user` shows a banner over the viewport (a click shuts it).

Each command that edits is one undo step (`History.begin_group`): Ctrl+Z takes back a
whole `batch`. Edits are refused in Play mode. Entities are named by id (from
`list_entities`: the slot and its generation, so a deleted entity's id never names a
new one) or by name. Rotations are in degrees, colors linear, positions local to the
parent.

## Modeling with tools

`list_tools` tells the groups and the names in them; with `group` or `find` also what each does.
`describe_tool` tells a tool's settings: type, range or choices, default, unit, meaning. `run_tool` uses it:

```json
{"shape": "box", "picture": "corner", "steps": [
  {"tool": "select", "faces": "up"},
  {"tool": "inset", "amount": 0.2},
  {"tool": "extrude", "amount": 0.5},
  {"tool": "material", "material": "Oak bark", "size": 2}
]}
```

- **Which model:** `shape` for a new one (it goes into the scene at the end), `entity`, `path`, or none of these for the
  one open in the Modeling window.
- **One call is one undo step.** All steps are checked before the first one is done. If one fails, its reason says what
  to change and the model is as it was before the call. `undo` and `redo` are tools too.
- **Selection:** tools work on what is selected and select what they made. A model that is not open in the window is
  saved and closed after each call, and its selection and undo steps are gone then: select and use in one call, or open it
  for the user with `open_model`.
- **Watching:** with `watch`, or when the user has the model in the window, they see each step there, `pause` seconds
  apart. The model stays open and unsaved unless `save` is true. `Esc` stops it: the steps that are done stay, as one undo
  step. The window opens only for `watch`, `keep_open` and the tools that open a model: ask first. Another model they have open
  is left alone unless `replace` is true.
- **Alone:** tools that `describe_tool` marks so (files, undo, generators) are the only step of a call.
  `adjust_material` has to be the last. A call has at most 30 steps of painting.

**Generators** are not listed anywhere by hand: every mesh, material and sound recipe that the engine or the project
registers is a tool by its own name, with its sliders (`@range`, `@label`) as settings; so is every preset
(`eng.procgen.nature`) and every look of the material library, which start from sliders of their own.

```json
{"tool": "Oak bark", "settings": {"moss": 0.6, "name": "Old oak"}}
{"tool": "make_variations", "settings": {"from": "pebble", "count": 5, "vary": 0.2, "then": "place"}}
```

`{"tool": "use_place", "settings": {"place": "Oak wood"}}` makes a whole place (land, ground, plants, stones, light and
weather) in the scene, on the terrain that is there (`own_land: false`) or as a new scene (`new_scene: true`);
`list_tools` with `group: places` has their names. It answers once all its files are baked, which can take minutes.

Generators write a `.lproc`, and those of the materials it needs, into the project, bake them, and answer once that is done.
`then` puts a model into the scene (`place`), among the terrain's plants (`plant`), or opens an editable copy (`edit`);
the generated one stays. `make` takes any of them by name, `use_made` does the same with one that is there already, and `change_made` changes the file and all that uses it. `bake_asset` with the `.lproc` shows
pictures of it.

What the window has, and the tool for it:

| In the window | Tool |
| --- | --- |
| New, open, edit an entity's model, save, close, Place in Scene | `new_model`, `open_model`, `edit_entity`, `save_model`, `close_model`, `place_model` |
| Undo, redo, the list of steps | `undo`, `redo` with `count` |
| Points, Edges, Faces, Objects (1 to 4, Tab) | `pick_by` |
| Click, Shift+click, a loop | `select`, `select_points`, `select_edges` (`loop`), `select_at` |
| Dragging a box, see-through | `select_in_view` (`through`), `select_box` for a box in the model |
| All, none, others, more, less, linked | `select_all`, `select_none`, `select_others`, `select_more`, `select_less`, `select_linked` |
| Hide, hide the others, show all, an object's eye | `hide`, `hide_others`, `show_all`, `hide_object` |
| Move, Rotate, Scale: the handles, G, R, S, typed amounts | `move`, `move_to`, `rotate`, `scale`, `place_points` |
| Snap, its step and what it meets, turn around, falloff, local axes | settings of those (`snap`, `pivot`, `reach`, `local`); the user's own: `moving_options` |
| The 3D cursor | `cursor` |
| Extrude, Inset, Bevel, Loop Cut, Knife | `extrude`, `inset`, `bevel`, `cut`, `knife`, `knife_in_view` |
| Weld, Merge, Subdivide, Fill or bridge, Dissolve, Connect | `weld`, `merge`, `subdivide`, `fill`, `dissolve`, `connect` |
| Triangles, Quads, Smooth, Hard, Flip, Face Outward | `triangles`, `quads`, `smooth`, `hard`, `flip`, `face_outward` |
| Slide, Rip, Separate, Duplicate, Delete | `slide`, `rip`, `separate`, `duplicate`, `delete` |
| Add a shape and its sizes | `add_object`, `shape_size` |
| Hierarchy: rename, duplicate, delete, join, put under, work on | `rename_object`, `duplicate_object`, `delete_object`, `join_objects`, `put_under`, `work_on`, `select_objects` |
| Mirror, an object's origin, the model's | `mirror`, `origin`, `model_origin` |
| Unwrap, seams, pack, same scale | `unwrap`, `seam`, `clear_seam`, `seams_by_uvs`, `pack`, `same_scale` |
| The UV pane: pieces selected, moved, turned, sized; corners | `select_pieces`, `move_uvs`, `turn_uvs`, `scale_uvs`, `place_uvs` |
| Colors, materials, the library, how a texture lies | `color`, `material`, `lay_texture` |
| Roughness and metalness, a material's sliders, Make Unique | `surface`, `adjust_material`, `unique_material` |
| Set Up for Painting, the picture's size | `set_up_paint` |
| The brush, erasing, covering or clearing a layer, taking a color | `paint`, `paint_in_view`, `cover`, `take_color`; the user's own brush: `brush` |
| Layers: add, worn edges, dirt, moss, mud, all sliders, order, hide, delete | `add_layer`, `edit_layer`, `move_layer`, `delete_layer` |
| Saved stacks | `save_layers`, `add_layers` |
| Views, perspective, wireframe, lengths, orbit or fly, panes, stages | `view` |

A new tool of the window is one entry in `editor/modeling_tools_*.lane` with its settings and the function that the
button calls too: agents have it then.

## Playing the game

An agent plays through three tools, deterministically:

- `play_step` starts Play if needed and takes it off real time: the game's clock waits for
  tools (the editor keeps drawing; the toolbar's Resume gives the clock back to the user).
  It runs fixed ticks (`gameplay.HZ`, 120 a second) with a scripted input and replies
  with `game_state`, or with a screenshot (HUD included) when `screenshot: true`.
  - One span: `{"ticks": 60, "input": {"hold": ["w", "jump"], "look": [4, 0]}}`.
  - Several, in order: `{"inputs": [{"ticks": 30, "hold": ["d"]}, {"press": ["use"]},
    {"ticks": 60}]}`.
  - An input: `hold` (names held through the span: `w`, `a`, `s`, `d`, `use` or `e`,
    `use_back` or `q`, `jump` or `space`, `restart` or `r`, `primary` or `mouse_left`,
    `secondary` or `mouse_right`), `press` (buttons pressed on the span's first tick),
    `move` ([x, y] axes in screen space, x right, y down; overrides w/a/s/d), `look`
    ([dx, dy] mouse pixels each tick). The game gets them as
    [eng.game's Input](../../eng/game/README.md).
    For games with menus also `menu`, `map`, `next`, `previous`, `arrow_up`, `arrow_down`,
    `arrow_left`, `arrow_right`, `run`, `cancel` and `1` to `6`, and `pointer` ([x, y] over the
    view, 0 to 1), which stays through the span.
  - Each step is also a frame to the game (its `frame` hook, 1/120 s, on the step), so its
    animation, camera and sounds go on as they do for a player.
  - The same steps from the same scene give the same state (`digest` says so).
- **In a headset**, without one: an input's `headset` puts head and hands into the game
  (`Input.headset`), and `eye` (`left`, `right`, `both` side by side) of `play_step` and `screenshot`
  answers with what the eyes see, at the headset's level of the editor's quality.
  - `{"input": {"headset": {}}}` first: worn, looking ahead. Games take the seat from that.
  - `{"ticks": 60, "input": {"headset": {"right": {"at": [0, -0.53, -0.36], "squeeze": 1}}}, "eye": "both"}`:
    `at` is `[right, up, back]` in meters from where the eyes rest, `turn` `[right, up, lean]` in degrees
    from straight ahead with the thumb up. `head` and `turn` of `headset` itself are the head's.
  - Head and hands glide there over the span; `trigger`, `squeeze`, `stick` and `press` (`stick`, `lower`,
    `upper`, `menu`) are there at once. What is left out stays as it was, in later calls too. A hand that
    is `false` is not tracked, `"headset": false` takes it off.
  - The controllers are also the gamepad they are in the player. `game_state` has `headset`: head, where it
    looks, and hands in the world. Such a Play is not kept for Replay.
  - The pictures have one sample a pixel and no fovea, and say nothing about frame rate or comfort.
- `game_command {"line": "go Forge"}` hands the game a line of text: what it offers is its own.
- `play_run {"seconds": 2}` runs Play on real time, then pauses it again; with `"input": {"hold":
  ["w"], "look": [2, 0]}` it holds those through the run, `look` in mouse pixels each frame. That is
  how an agent sees what a player sees at the display's own frame rate (frames that hold one step or
  none): a game can log its frames and show them through `inspect` (Breach's `frame_*` values).
- `game_state`: `playing`, `paused`, `scripted`, `tick`, `seconds`, `digest`, `summary`,
  `view` (the game's camera: eye, target, fov), `camera` (the editor's), and `values`,
  what the game shows tools through its `inspect` hook (player position, health, score,
  flags; see eng/game's README), `packet` for a networked game (the state's `bytes`, the `most` so
  far and the `limit`), and `sound`: the audio device, voices playing, the output's peak
  and loudest peak since Play, and the game's sounds (voices started, `silent_plays` that found no
  sound, lookups and `unresolved` ones, the last `warning`). A silent game shows why there. `particles` has the pool (`slots` of `budget`), what was `born`,
  `dropped` for a full pool, and each effect the game or scene uses, `failed` when it does not
  read. Prism Relay shows the player, the piece at hand, every
  mirror, crystal and door; Lantern Run the player, fuel, phase and nearest shade.

**Several players**, for a networked game such as Breach:

- `set_players {"count": 2, "connection": "poor"}` before Play: how many this editor plays (1 to 4), which is `shown`, and their connection to the game's server (perfect, good, poor, terrible). The connection and the shown player can change during Play. `"window": true` starts the game's own program and joins it to this Play.
- `play_step`, `game_state` and `screenshot` take `player` (from 1). `game_state` with `player: 0` shows what the server itself has, so you can compare it with what a player sees.
- `others` in `play_step` and `play_run` says what other players do meanwhile: `"others": [{"player": 2, "hold": ["w", "primary"]}]`. Players not named do nothing.
- `game_state` lists the `seats`: name, `ping_ms`, `lost_percent`, `bytes_a_second`, `late_steps` and `picture_delay_ms`.
- Players in the editor are on simulated time, so the same steps give the same state on a bad connection too. A joined window is on real time, so with one they do not.

[two_players.py](../../samples/games/breach/tools/two_players.py) plays both sides of a match this way.

`stop` ends Play and puts the scene back. A session that solves Prism Relay's first chamber
through these tools alone, with screenshots on the way:
[play_chamber1.py](../../samples/games/prism/tools/play_chamber1.py) (it starts its own
editor on `--pipe agent`).

## Checking the failure cases

`python tools/mcp/check_editor.py` (after `lane build --target editor` and `--target mcp`)
runs an editor of its own on a copy of Spin made to fail in each of these ways, over the
pipe and through `mcp.exe`: about 40 seconds, `all passed` at the end.

## Measured

On the sample project, through `mcp.exe` and the pipe: most tools 10 to 20 ms a call
(one editor frame), a 420 x 245 screenshot 33 ms, a 64 x 64 `write_texture` with its
conversion 27 ms, `build_game` of Spin about half a second.

Not done: audio placement, prefab tools, waiting on a condition inside `play_step`
(an agent steps in spans and reads `game_state` between them),
reading the Inspector's selection-driven UI as text.

## Custom material instances

After the project library builds, call `list_shaders` to discover field names, ranges,
choice codes and storage. On a fresh project the list can be empty during the first build.
Use logical values for half and normalized fields, and integer codes for enums.
`write_material` creates a reusable asset. For example, in the Packed sample use

```json
{"path":"assets/Gold.lmat","surface":"Finish","values":{"roughness":0.24,"metallic":1,"red":0.95,"green":0.68,"blue":0.18}}
```

Use `textures` for a map from shader texture field names to project paths.
`set_surface_material` accepts the same shader arguments for scene overrides.
