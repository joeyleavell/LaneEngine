# eng.player

Runs a project's game the way the editor's Play does, in a window or headless, and packages games.

- `player.run(make)` is a game's own executable: every new project's `app/main.lane` is `return player.run(game.make);`, with the game compiled in (no DLL, no Lane compiler needed to run it). Edit that file or replace the call to own the loop.
- `player.run_dll()` is the engine's `player.exe` ([player/main.lane](../../player/main.lane)): the game from the project's working build, built first with the player's compiler when needed ([eng/game/host.lane](../game/host.lane), as in the editor), or from `game\game.dll` beside the executable in a packaged game.

Both take a project (default: the first `.lproject` beside the executable or in a folder above it), `--ticks N [--patrol]` (headless), `--record F`, `--replay F` (exit 3 at the first step that differs), `--scene S`, `--validation`, `--quality low|medium|high|ultra` (default high), `--frames N`, `--size W H` (the window's inside, in pixels), `--unattended` (a run that nobody plays: the window opens behind the others, never takes the focus and hears no controller) `--long-frames MS` (prints every frame that took longer, with the game's summary and the parts of the frame that took the time), `--captures-of-cuts MS DIR` (a half size picture, HUD included, that long after every camera cut, and `DIR/cuts.txt` with the game's summary at each) and `--command LINE` (a line for the game before it plays, as the editor's `game_command`; any number of them). In a window: WASD moves, R restarts, Escape quits (a game with [a menu of its own](../game/README.md#menus-controllers-and-cutscenes) gets Escape itself). Controllers work.

In a window the player plays sound through the default device: the game's (`game.Audio`) and the scenes' autoplay sound emitters, with the listener at the game camera ([eng.game](../game/README.md#sound)); headless runs and replays are silent. Sound files load from the project's folder (a package has every `.wav` of the project at the same paths).

Particles run in a window: the game's (`game.Particles`) and the scenes' emitters ([eng.game](../game/README.md#particles)). A package has every `.lfx` of the project at the same paths, and the textures they name in `cooked/`.

Scenes may use the built-in meshes and `.glb` or `.lasset` files: from `cooked/` in a package, else through the project's cache. Material files (`.lmat`) and scene materials with a surface material of the project's library are drawn with it, their textures included; without it, and as the ground's layers, they are Standard Surface.

**The start.** A window with the project's name and a bar is there at once, on a thread of its own ([eng/platform/window/loading.lane](../platform/window/loading.lane)), so Windows never calls the game unresponsive; the game's window takes its place once its first pictures are drawn. (With `--unattended` it stays behind the other windows.) Pictures of material files are converted once, into the cache the editor uses too (`assetdb.load_picture`), and are on the renderer once, however many materials name them. `--start-times` prints how long each part takes.

**Quality options.** The player starts at `--quality`; the scene's own look never changes it. A game's options menu calls `render.set_quality(r, render.quality_preset(.medium))` from its `draw` hook, and can keep the choice with [eng.quality](../quality/README.md).

## In a headset

`--vr` plays the project in a headset through [eng.xr](../xr/README.md), at its pace ([headset.lane](headset.lane)); the editor's **VR** button starts it. The window is only for the keyboard and to close. `--quality` is then a `render.headset_preset` (medium unless given), the pictures have the size the headset asks for, always, or `--scale S` times that, and `--fovea F` the share that is lit pixel by pixel. Both sticks pressed: straight ahead is where the head looks now. While nobody wears the headset the game stands still.

A game that does not know about headsets is shown from its camera, upright, and turned by the right stick as fast as the game turns: some people feel sick from that. Its camera's pitch, roll and zoom are not shown. What a game can do for a headset: [eng.game](../game/README.md#in-a-headset).

## Several players

For a networked game ([eng.game](../game/README.md#more-than-one-player)):

```text
breach.exe --server [--port 27960] [--listen this-pc|network] [--key FILE] [--ticks N]
breach.exe --join LINK [--name Ann] [--net good|poor|terrible]
```

`--server` has no window, renderer or sound, runs until it is stopped, and prints the join link. On the same PC and as the same user, `--join 127.0.0.1:27960` does too.

**Playing from other PCs:** start the server with `--listen network` and send your friends the link.

- **Everyone needs the same build** of the game and the same scene; others are told so.
- **On your own network** the link works as printed. Windows may ask whether to allow the program; nothing here changes the firewall.
- **From the internet** put your public address in the link, and have your router forward the UDP port (27960) to this PC. There is no relay server.
- **Anyone with the link can join.** The link stays the same from run to run. For a new one, press New Join Link in the editor's Players menu, or move `%APPDATA%\LaneEngine\server.key` away; the old links then stop working. A server that is already running keeps its link until it is started again. Players can be kicked in the editor's Play, not yet on a `--server`. Give that file to nobody: whoever has it can pass for your server.

 `--join` with `--ticks N --patrol` plays without a window. `--net-lag`, `--net-jitter` (ms) and `--net-loss` (percent) make a line of your own. A player whose game ends, or who cannot join, is told why on screen and in the console. The editor can start such a window itself: Players > Open Another Window.

## Packaging

`player.exe Game.lproject --package OUT` builds the project (`lane build`, optimized, with the player's compiler) and writes a folder that runs with no Lane, no engine checkout and no build coordinator:

| In OUT | From |
|---|---|
| `<standalone>.exe` | the game's own executable, when the project's `editor.standalone` names one of its outputs |
| `<Name>.exe`, `game\game.dll`, `.compiler` | otherwise: this player and the game's DLL (checked to come from the same compiler) |
| `<Name>.lproject`, every `.lscene` | the project, at the same relative paths |
| `cooked\<path>.lasset` | each file asset and texture the scenes name, converted; sources are not shipped |
| `<path>.lmat` | each material file the scenes name, as it is, with its textures in `cooked\` |
| `<path>.lterrain`, its `.tiles\` | each terrain the scenes name, with its sculpted and painted tiles; its materials like the scenes' own |
| `<path>.lanim` | every state machine of the project, checked first |
| `<path>.hair.glb` | every hairstyle, as it is |
| `<path>.lcine` | every [cutscene](../cine/README.md) of the project |
| `<folder>\...` | every file of the folders the project's `editor.ship` names (`"ship": "story maps"`): what the game reads itself with `game.read_project_file` |
| `materials\materials.dll` | the project's material library, when it builds one |

`python tools/package/check.py` packages Arena (own executable), Spin without `standalone` (player and DLL), Spin with an imported model, and a project made by File > New Project, runs each package from a folder away from the engine (headless digests equal the player's in the project) and in a window under Vulkan validation.
