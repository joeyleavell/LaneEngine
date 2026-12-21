# eng.game

The contract between a host and a game. A `Game` is a value: the game's own state behind a pointer and the functions a host calls on it. The host owns the frame clock, input, Play/Stop, snapshots, live tuning and replays; the game owns its components, systems and presentation. The editor ([editor/play.lane](../../editor/play.lane)) and [eng.player](../player/README.md) (a game's own executable, and the engine's player.exe) host games this way, loading the game named by the project's `editor.gameplay` setting from the project's working build.

| Function | When the host calls it |
|---|---|
| `register(state, world)` | Before loading the project's scenes: put the game's components in the world's schema (the host clears the schema first, so switching projects switches components) |
| `configure(state, world)` | Play: read the authored world and reset; "" or why not (shown in the status bar) |
| `retune(state, world)` | At a step boundary in Play, when authored data changed: take new tuning without resetting; "" or why not, and then the game is unchanged |
| `step(state, Input)` | Each fixed step. `Input` is movement axes in screen space and buttons (`RESTART` on R, `USE` on E, `USE_BACK` on Q); games map them |
| `seed`, `ticks`, `digest`, `summary` | Replays (seed and per-tick digests), the Play clock, end-of-run reports |
| `reserve(state, arena, renderer)` | Once per renderer: render rows of its own, if it draws any |
| `pose(state, world)` | After the steps of a frame: write the game's state into authored entities |
| `draw`, `clear`, `hud`, `view` | Presentation: its own rows, the overlay, the camera the host shows in Play |
| `definitions`, `sources` | Development: the file that defines its components and the systems that use each (the Inspector's links to FastIDE) |

Replays record `Input` with `encode_input` (12 bytes per step), so recordings are the host's, not a game's. Live tuning makes a Play unrepeatable from its recording, so the editor does not keep such a Play for Replay.

[Step reload](reload.lane) can replace the single fixed-step callback in an opted-in editor. See [the launch instructions and contract](../../docs/gameplay.md#native-fixed-step-reload). The module must retain no jobs, callbacks or pointers into DLL data across steps. Keep the game's layout and the API version current when adding fields or systems.

([src/arena.lane](../../samples/games/arena/src/arena.lane)) adapts Arena; ([Spin](../../samples/games/spin/README.md)) is a minimal second game that keeps the host honest (its own component, posing scene entities, no render rows of its own).

## A game's DLL

A game is a project whose `project.lane` builds `build.dll("game", "src")`. Its root module exports one function, filled in by `entry`:

~~~lane
@export pub fn lane_game(out: *game.Module) { game.entry(out, make, destroy, step_layout(), step); }
~~~

`Module` carries the interface hash (`interface_id`, so a host refuses a game built against another engine), the step API, the reload contract (`layout`) and the create, destroy and fixed-step functions. [host.lane](host.lane) loads a project's game for any host: `load_working` reads `lane-out/builds/current.json` and loads that build's `game/game.dll`. When there is no working build, or another Lane compiler made it, it first runs `lane request <project> build` with the compiler that built the host (`.compiler-path` beside the host's build), since a game must come from the host's compiler.
