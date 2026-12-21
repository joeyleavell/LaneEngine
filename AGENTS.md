# Working in LaneEngine (for coding agents)

LaneEngine is a game engine written in Lane (`C:\Development\Lane`). Read
`README.md` and the README in each module you touch.

## Commit and push finished work

- **Never leave finished work uncommitted in the main checkout**
  (`C:\Development\LaneEngine`). Several agents and the user share it, and
  uncommitted changes there get tangled with everyone else's, make merges
  painful, and are easy to lose.
- When a piece of work builds and its tests pass, commit it and push to
  `origin/main` (`git pull --rebase` first). Small commits, one change each, a
  message saying what changed and why.
- Prefer your own worktree (`git worktree add ../LaneEngine-<topic> -b <topic> origin/main`)
  for anything bigger than a small fix, and remove it when you're done.
- If you must stop with work unfinished, commit it on a branch (or a worktree's
  branch), never as loose edits in the main checkout, and say where it is.
- Don't commit someone else's in-progress edits as your own; if the checkout
  has changes you didn't make, leave them and say so.
- Never add AI co-author or attribution trailers to commits.

## Building and testing

- Compiler: `C:\Development\Lane-stages\bin\lane.exe` (or `$LANE`).
- `lane build` builds every target into `lane-out/<name>/<name>.exe`;
  `lane build --target editor` builds one. (`lane build --help` runs a build.)
- `lane test <dir>` runs one directory's tests. Run the directories your change
  touches. `eng/asset`, `eng/asset/image` and `eng/assetdb` take minutes in the
  interpreter: run them only when you change those modules.
- Commit with `LANE` set: the pre-commit hook (`git config core.hooksPath .githooks`)
  runs `lane fmt` on staged `.lane` files.
- GPU code: run the editor or sample with Vulkan validation and sync
  validation (`VK_LAYER_PATH="$VULKAN_SDK\Bin"`,
  `VK_KHRONOS_VALIDATION_VALIDATE_SYNC=true`, `--validation`) and expect 0
  messages.
- If the user's `editor.exe` is running, linking it fails ("permission
  denied"). Don't stop processes you didn't start; build in a worktree instead.

## Editor UI text

- Labels, captions, headers, buttons and options start with a capital letter
  and keep the rest as written: "Cast shadows", "Cluster near", "LOD px",
  "sRGB". Only a line that continues the sentence of the line above it starts
  lower case.

## Scene settings and quality

- If an artist would be upset that a render setting changed, it belongs to the scene
  (`render.Lighting`, Render Settings, `.lscene`). If only frame time and noise change,
  it is quality (`render.Quality`, `eng/render/quality.lane`, the editor's Quality menu,
  per user). Where both have a say, the scene says what it wants and quality can only
  scale it down (`render.combine`). A new quality field needs a value in every preset
  and an entry in the field table.
- High is the default and what `--bench`, `--shot`, `--commands` runs and tests use;
  pass `--quality low|medium|high|ultra` for another. Tools never read or write the
  user's saved choice. In an editor: `get_quality` and `set_quality`.

## Driving the running editor

- `lane-out\mcp\mcp.exe` (`tools/mcp`, registered in `.mcp.json`) gives agents the
  editor's commands as MCP tools: read and edit the scene, make materials and
  textures, take screenshots, build the game and notify the user. See
  `tools/mcp/README.md`. Every edit is one undo step for the user.
- Without MCP, the same commands run from a file:
  `editor.exe Project.lproject --commands FILE --exit-after-commands`.
- Play the game through tools, not by guessing: `play_step` runs fixed ticks with
  scripted input (WASD, E/Q, jump, mouse look and buttons) off real time,
  `game_state` returns what the game shows tools (its `inspect` hook) with the tick
  and camera, `play_run` runs real time, and screenshots in Play include the HUD.
  See "Playing the game" in `tools/mcp/README.md`; a new game gives its `inspect`
  hook the values an agent needs (positions, health, score, flags).
- Drive an editor of your own, never the user's: start it with
  `--pipe NAME` (and `LANE_EDITOR_PIPE=NAME` for `mcp.exe`), or headless with
  `--commands FILE --exit-after-commands --no-remote`. A `--commands` run whose project
  does not open stops with that error and exit code 2.
- The editor and the games it loads must come from the same `lane.exe`. If someone
  replaces `Lane-stages\bin\lane.exe` under your running editor, `build_game` says so:
  rebuild your editor (`lane build --target editor`) and restart it. To be immune, build
  your worktree's editor with a Lane checkout of your own (`LANE` pointing at its
  `bin\lane.exe`); the editor builds games with the compiler that built it.
- A new editor command goes in `eng/tooling` (its schema) and
  `editor/commands.lane` (what it does); the editor tests check they match.
