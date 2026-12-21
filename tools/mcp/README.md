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
`start_editor` opens one (`lane-out\editor\editor.exe`, beside `lane-out\mcp`).

The same requests run without the pipe: `editor.exe Project.lproject --commands FILE
--exit-after-commands` answers each line of FILE on stdout (scripts, tests, CI).

## The tools

`eng/tooling/tooling.lane` lists them (names, descriptions, JSON schemas); the editor
test `every eng.tooling command has a handler` keeps that list and `editor/commands.lane`
in step.

- **Reading:** `status`, `list_entities`, `get_entity`, `list_component_types`,
  `list_assets`, `get_environment`, `get_log`, `asset_status`.
- **Seeing:** `set_camera`, `focus`, `screenshot` (the viewport's scene, without the
  editor's overlays, scaled to `max_width`).
- **Editing the scene:** `create_entity` (empty, cube, sphere, a project model, a light),
  `delete_entities`, `set_transform`, `rename_entity`, `set_parent`, `set_visible`,
  `set_material`, `set_light`, `remove_light`, `set_component`, `remove_component`,
  `set_environment` (every render setting), `batch`, `undo`, `redo`, `select`,
  `save_scene`, `open_scene`.
- **Assets:** `write_material` (a `.lmat`), `write_texture` (RGBA pixels as a PNG:
  procedural textures), `import_asset` (copies a .png, .jpg, .glb, .wav, .lmat or
  .lscene into the project), `rescan_assets`. These wait until the asset database has
  the file converted, and fail with its message when the conversion does.
- **Code:** `build_game` builds the project's game through its Lane build coordinator
  (`lane request --json <project> build`) and returns its diagnostics (file, line,
  column, message). A working build reloads into Play by itself (native reload).
  `play`, `stop`.
- **The user:** `notify_user` shows a banner over the viewport (a click shuts it).

Each command that edits is one undo step (`History.begin_group`): Ctrl+Z takes back a
whole `batch`. Edits are refused in Play mode. Entities are named by id (from
`list_entities`: the slot and its generation, so a deleted entity's id never names a
new one) or by name. Rotations are in degrees, colors linear, positions local to the
parent.

## Measured

On the sample project, through `mcp.exe` and the pipe: most tools 10 to 20 ms a call
(one editor frame), a 420 x 245 screenshot 33 ms, a 64 x 64 `write_texture` with its
conversion 27 ms, `build_game` of Spin about half a second.

Not done: a mesh made from data (procedural meshes), audio placement, prefab tools,
reading the Inspector's selection-driven UI as text.
