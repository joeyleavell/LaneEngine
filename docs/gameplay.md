# Gameplay runtime and Arena | running handoff

Update this document with each gameplay milestone. Record decisions, tests, limitations and the next useful change. Start here if resuming work.

## Integrated roadmap for Lane, FastIDE and LaneEngine

**Games are independent projects (phase 8).** Arena and Spin are [sample games](../samples/games/README.md) bundled with the engine, each a Lane project of its own that builds with its own coordinator, and the same editor loads each one's game DLL; see [Independent game projects](#independent-game-projects-landed). Native fixed-step reload (step 7) works for both. Step 5, collision and scale, landed as [eng.collision](../eng/collision/README.md); see [Collision and scale landed](#collision-and-scale-landed).

Everything in this roadmap is proposed unless described as current. The sections below it record shipped behavior and reproduction commands.

### Ownership and constraints

- **LaneEngine** owns the project session, authored scene, Inspector, Play controls, snapshots and choice of which successful build to run. The game defines its components, systems and schedule in Lane. Keep game-specific declarations outside engine modules.
- **FastIDE** owns source buffers, navigation, diagnostics, breakpoints and debugging. Today it can route paths to a running project window and show Lane check and SIMD analysis. Extend that handoff before building a persistent connection.
- **Lane** owns compilation, source locations, layout information, the build coordinator and native library output. Lane and Lane-stages at 07efd8f expose build.dll, @export and std.lib.
- **Shared contract** — one project root, compiler, game target and build identity per session. Treat the game declarations as authoritative. Keep stable serialized keys separate from display labels, locations, transient rows and runtime handles. Generate development metadata from the same declarations used to register the game. Leave source metadata out of shipping builds.
- **Every milestone** must preserve the shared fixed-step simulation in editor, standalone and headless runs. Keep reflection, string lookups and structural changes outside SIMD passes. Permit scalar orchestration. Retain explicit pass order until measured workloads justify scheduling independent jobs. Test tails at 4, 8, 16 and 64 lanes, inspect hot passes with lane explain and compare native timings on the same workload.

### Delivery sequence

1. **Inspector to source** (FastIDE and LaneEngine; landed, line/column still open). Extend FastIDE's path handoff to accept a project, file and symbol or line/column, both cold and already running. Start with module-relative paths and symbols supplied by Arena registration. Link the Weapon header to Weapon ([sim/components.lane](../samples/games/arena/src/sim/components.lane)), the interval field to its declaration and the associated system to fire ([sim/game.lane](../samples/games/arena/src/sim/game.lane)). Declare associations explicitly, since field reflection alone cannot tell which systems use a component. Test paths with spaces, two open projects, unsaved buffers, missing symbols and a missing IDE. Fall back to opening the file or showing its path. Editing and Play must work without FastIDE.
2. **Replay and profiling** (LaneEngine; landed in arena.exe and editor Play). Record seed, input per tick, scene and build identity. Compare periodic state digests and report the first mismatching tick. Include RNG, timers and queued events in checkpoints. Separate correctness runs from a stress scenario with per-system timings and row counts. Verify that replaying a recorded Arena run in headless mode reproduces the same state on the same build. Use this path for restart-and-replay while code reload is unavailable.
3. **Runtime tables and queries** (LaneEngine; landed as eng.table, Arena ported; since step 5 Arena resolves a step's hits against fixed rows and commits removals through the command buffer). Keep the current reflected authoring data separate from live storage. Start with a second enemy configuration. Group compatible rows by component composition, generate typed SoA columns where useful and resolve queries per table. Keep stable generational handles across swap-removes. Buffer hit events and structural commands, then commit in a defined order. Test conflicting hits, stale handles and aligned columns. Compare results and cost with the current dense Arena implementation before expanding the abstraction.
4. **Prefabs and composition** (LaneEngine; scene prefabs, variants and overrides landed). Add reusable definitions, instance overrides and prefab spawning. Introduce enum, bool, vector and stable asset/entity references as features need them. Version schemas before changing persisted field semantics. Replace Arena's singleton enemy template with three editable variants. Test save/load, duplication, undo and Play/Stop. Changing a prefab should change a headless scenario without recompiling gameplay code.
5. **Collision and scale** (LaneEngine; landed as eng.collision: colliders in scenes, a BVH and a grid, swept SPMD queries, triggers, a character controller; Arena ported with its caps lifted to 16384). Compare a spatial grid against today's exhaustive nearest-hit scan before lifting the 512-enemy and 32-shot caps. Preserve tie order and simultaneous impacts. Add swept tests for fast projectiles. Demonstrate thousands of each enemy variant in one arena with shared systems, no per-entity callbacks and no per-step heap allocation. Publish measured timings and SIMD diagnostics. The earlier 10,000 enemies, 50,000 shots and 2 ms simulation step are stress goals, not achieved performance.
6. **Game module and fast iteration** (Lane and LaneEngine; landed: the game interface, a second game, live tuning, the build coordinator and structured diagnostics). Replace the editor's compiled Arena adapter with a project-selected game interface. First separate initialization, step, presentation and schema registration while still statically linked. Verify with a second minimal game. Reload validated data at step boundaries. Route saves from FastIDE, agents and other tools through one build coordinator. Coalesce changes, ignore stale results and keep the last working build on errors. Return structured diagnostics to both apps and the CLI.
7. **Native reload and live tools** (all three). Verify Lane library output, ABI and debug symbols. Keep persistent state in host-owned memory. Load a candidate alongside the active version, validate API and layout identity, drain jobs, swap at a safe boundary and retire old code only after its references are gone. Test failed compilation, incompatible layouts and rollback. Start incompatible changes from a compatible checkpoint or replay from the beginning. Add migrations only for supported changes. Measure save-to-play latency before setting a target.

### Work that can proceed alongside gameplay

- After step 1, add compiler source locations for types, fields and functions. Emit versioned schema and system metadata with build identity. Replace temporary symbol mappings with compiler locations. Use the same system IDs for Inspector links, profiler rows, FastIDE navigation and headless reports.
- Once the runtime and prefab contracts settle, let the Content browser generate editable Lane component, system and scenario test files. Use the same build path as an external edit. Expose schema inspection and scenario execution to AI agents without requiring GUI automation.
- After the session and build contracts are stable, add an optional versioned local connection for Play, pause, step, debugger attach, entity inspection and profiler navigation. Keep file navigation and headless CI usable without the connection.
- Exercise the framework through Arena features such as ranged enemies, damage, pickups and upgrades. Keep animation, audio feedback, save games and packaging on the game backlog. Defer multiplayer and a separate scripting language.

## First playable slice landed

Single-player gameplay is compiled Lane. The game owns its state and explicit system order. Keep simulation independent of platform input, wall time, graphics and editor code. No per-entity callbacks or per-step heap allocation. Add to the engine when the game demonstrates reusable behavior.

- [eng/gameplay](../eng/gameplay/README.md) owns the fixed rate, arena-backed motion columns, integration and nearest-row reduction. Rows are temporary. Swap-remove between passes. An exact distance tie chooses the lowest row across SIMD widths.
- ([sim/game.lane](../samples/games/arena/src/sim/game.lane)) owns the seed, player, enemies and projectiles. Each step spawns a wave when due, moves the player, steers and integrates enemies, fires, advances shots, resolves impacts and applies contact damage. Restart reuses memory. Scalar code controls the schedule and resolves conflicting hits in a defined order.
- ([Arena](../samples/games/arena/README.md)) feeds plain input to that step from eng.app or a repeatable patrol. The 3D view reads planar positions into renderer rows in an SPMD pass. It has no persistent entity IDs, interpolation or editor dependency. The editor also calls the shared simulation through its Arena adapter.
- Keep editor last in project.lane so the default startup target stays unchanged.

## Reproduce

Since phase 8, Arena's commands run in its own folder (`samples\games\arena`); engine modules still run from the engine root.

~~~powershell
$env:LANE = 'C:\Development\Lane-stages\bin\lane.exe'
& $env:LANE test --lanes 4,8,16,64 eng/gameplay   # engine root
& $env:LANE test eng/replay                       # engine root
& $env:LANE test eng/collision                    # engine root (and eng/collision/authoring)
& $env:LANE build --target collision; lane-out\collision\collision.exe   # grid and BVH against scans
& $env:LANE build --target player                 # engine root
& $env:LANE explain eng/gameplay integrate
& $env:LANE explain eng/gameplay closest
cd samples\games\arena
& $env:LANE test --lanes 4,8,16,64 src             # src, src/sim and src/level
& $env:LANE request build
..\..\..\lane-out\player\player.exe Arena.lproject --ticks 3600 --patrol
..\..\..\lane-out\player\player.exe Arena.lproject --ticks 3600 --patrol --record patrol.lreplay
..\..\..\lane-out\player\player.exe Arena.lproject --replay patrol.lreplay
& $env:LANE explain src/sim pursue
& $env:LANE explain src/level sprites
$env:VK_LAYER_PATH = "$env:VULKAN_SDK\Bin"
$env:VK_KHRONOS_VALIDATION_VALIDATE_SYNC = 'true'
..\..\..\lane-out\player\player.exe Arena.lproject --validation --frames 360
~~~

Five distinct tests across the runtime and game cover masked tails, ties, capacity, swap removal, seeded restart, movement, contacts, immunity, death, shots and a two-wave patrol. The arena directory includes the sim tests. Native AVX2 seed 42 repeated at 3,600 ticks with wave 6, HP 3, 129 kills, 3 enemies and 0 shots. Seed 7 died at tick 4,141 with a 12,000 tick budget. Treat these as local observations, not cross-platform determinism guarantees.

Lane explain showed no gathers or scatters in the four passes. Visual Studio dumpbin /disasm on arena.obj showed packed YMM arithmetic including vsqrtps, vdivps and vmulps in the compiled simulation. The 360-frame Windows Vulkan run exited 0 without validation messages. Interactive controls still need human playtesting.

## Arena editor milestone

Open games/arena/Arena.lproject ([Arena.lproject](../samples/games/arena/Arena.lproject)) in a rebuilt editor. Read component placement and controls ([README.md#edit-and-play](../samples/games/arena/README.md#edit-and-play)) before changing the scene. Opening the bare scene skips the project gameplay setting.

~~~powershell
& $env:LANE build --target editor
& $env:LANE test editor
& $env:LANE test games/arena/level
.\lane-out\editor\editor.exe games/arena/Arena.lproject --play --validation --frames 120
.\lane-out\arena\arena.exe --headless --scene games/arena/scenes/arena.lscene --seed 42 --ticks 3600
~~~

- [editor/arena.lane](../editor/arena.lane) uses the app clock at 120 Hz, latches restart, handles pause and single-step, and restores the previous camera and Game View on Stop via toggle_play. The scene snapshot protects unsaved edits. Each Play resets the separate game tables and seed. Other projects keep their preview.
- ([level/README.md](../samples/games/arena/src/level/README.md)) binds the live scene in editor Play and the saved scene in standalone and headless modes. All three call sim.step. Both graphical hosts share the SPMD draw pass and HUD. Headless skips graphics startup.
- The adapter is compiled into the editor. Arena now uses reflected components on roots. Names are display labels. The arena bounds and collision radii are still fixed. Imported file assets need the editor asset pipeline. Standalone rendering handles built-ins only.
- Verification on Windows: 24 editor tests, five Arena tests including the level test, and one runtime test passed at 4/8/16/64 lanes. Lane explain reported no gathers or scatters in pursue and sprites. The default patrol still produced 129 kills and 3 HP. Moving the player to (11,10) and the east spawn to (8,0) in a temporary scene yielded 124 kills and 4 HP on two runs. Editor Edit, Play and standalone exited 0 without Vulkan sync-validation messages. The final 75-frame editor Play smoke test reported 219 ticks and four kills. Keyboard and toolbar behavior was tested through the state functions, without a manual playthrough.

## Reflected gameplay components

- Structs ([sim/components.lane](../samples/games/arena/src/sim/components.lane)) define the six Arena component types. Registration and binding ([level/level.lane](../samples/games/arena/src/level/level.lane)) happen before scene load and at Play respectively. The player also carries a Weapon. Each spawn has an explicit side and half-width. The default scene was converted. Follow the migration guide ([README.md#edit-and-play](../samples/games/arena/README.md#edit-and-play)) for custom copies. Use the rebuilt editor when saving.
- [Scene storage](../eng/scene/components.lane) uses std.meta to reflect field names, numeric types, defaults, ranges and labels. Stable component keys and field names go into JSON. Current limits are 32 registered types and 12 attached f32 or bounded u32 fields per entity. Runtime tables are still dense. No schema lookup happens in sim.step.
- [Inspector](../editor/panel_components.lane) supports adding, editing and removing components, with coalesced drag history. Scene snapshots, duplication and undo of deletion preserve component data. Standalone and headless use the same loader. Disposable asset thumbnails intentionally skip gameplay.
- Tests cover renaming every root to the same string, save/load, unknown fields, defaults, slot reuse, restored handles and a real headless Inspector drag followed by Undo. The native renamed scene reproduced 129 kills and 3 HP at tick 3,600. Two runs with health 21 and fire interval 60 gave 60 kills and 2 HP. Interval zero failed to load. Lane explain still reports no gathers or scatters in integrate, closest, pursue and sprites.

Verified with lane test across 4, 8, 16 and 64 lanes. The editor passed 26 tests, scene 18, asset database 13, Arena 5, project 6 and gameplay 1. Run lane test eng/scene and lane test eng/assetdb when changing those modules. The latter took about five minutes.

## Project switching regression

Direct startup missed a device loss when switching from Sample to Arena. The editor now submits the outgoing frame before replacing its asset database. Use the [editor switch check](../editor/README.md#project-switching-regression-check) after changes to project loading or GPU resource lifetime. The switch with Play ran 247 ticks and five kills in a 140-frame validation run.

## Inspector to source landed

In Arena, each component header in the Inspector ends in two small icons. The code icon opens the struct in sim/components.lane ([sim/components.lane](../samples/games/arena/src/sim/components.lane)). The ⋯ icon, or a right click on the header, opens a menu with Open definition, the systems that use the component (Weapon: fire and impacts in sim/game.lane ([sim/game.lane](../samples/games/arena/src/sim/game.lane)), plus level.configure) and Remove component. Ctrl+click a field name (it underlines while Ctrl is held) to open that field (Weapon.interval). Other projects keep only ⋯ with Remove component. Associations are explicit in [editor/source.lane](../editor/source.lane), keyed by the same stable component keys as level.register. They stay in editor tooling, outside sim.step. Other projects show no buttons.

- The editor runs `fastide.exe --symbol Name|Type.field <root> <file>`. The root is the nearest folder above the project holding project.lane, so the engine checkout's FastIDE window takes it. FastIDE is `%FASTIDE%`, else `FastIDE\build\release` (then `build\debug`) beside any folder above the editor build. Without one, or without the file, the status bar says "Cannot open in FastIDE" with the file and symbol.
- FastIDE (9e1d193) hands `--symbol` to the window whose folder is that root, else opens a new window. It resolves the name in the live buffer, so unsaved edits that move the declaration still land on it. A missing name opens the file and shows "Declaration not found".
- Checked by hand from a running editor with an isolated FastIDE settings folder: a cold launch opened a new window at `pub struct Weapon`; with that window open, impacts and Weapon.interval opened in the same window at their declarations; a missing symbol opened the file with the message. Tests: the editor Inspector test (argument quoting with spaces, the code icon, Ctrl+click on a field name, the header menu, fallback without a project), FastIDE's lane unit test (Type.field lookup) and its lane_symbol UI test (unsaved edit, handoff to a running window).
- An older FastIDE window (for example the installed one before reinstalling) refuses symbol requests, so a new window opens instead. Reinstall FastIDE from build/dist to get routing into it.

Next: replace the explicit association table and symbol names with compiler source locations and system metadata (see the parallel work above), and accept line/column as well as symbols.

## Replay and profiling landed

- [eng/replay](../eng/replay/README.md) stores the seed, scene and executable hashes, one input record per tick and a digest of the state after every tick. Replaying compares each tick, so the first mismatching step is exact. Arena's sim ([sim/game.lane](../samples/games/arena/src/sim/game.lane)) supplies a 9-byte input encoding and a digest covering tuning, the RNG, timers (shield, cooldown, ticks), counters and every live enemy and shot row. Arena has no queued events yet; add any to the digest when it gets them.
- arena.exe takes --record (headless or windowed), --replay (headless, exit 3 at the first mismatching step) and --stress. See Replays and stress ([README.md#replays-and-stress](../samples/games/arena/README.md#replays-and-stress)).
- step_profiled is step with a per-system timer when given a Profile, so the timed and plain paths cannot drift. A test checks that their digests agree for 700 ticks.
- Verified on Windows: a 3,600-tick seed-42 patrol records and replays with 129 kills and 3 HP, the same as before. Changing one input diverges at that step, and changing one stored digest is reported at its step. A windowed run under validation and sync validation recorded 1,118 steps with no messages and replayed them headless. Tests: eng/replay 3, Arena 7 (including a recorded patrol with a restart), sim 4, level 1, editor 26.
- Stress (36,000 ticks, seed 42, wave 60, mean 370 and peak 512 enemies): about 0.6 µs per step. pursue took 36% and enemy integration 26%. The rest are near the 30 ns cost of a timer read.
- Hashing rewound the arena without clearing what it had read, and mem.alloc's later "zeroed" memory crashed device teardown. hash_file and save now clear their scratch memory first, and a test checks for this.

## Editor Play replay landed

- Every Arena Play in the editor is recorded ([editor/arena.lane](../editor/arena.lane)). Stop saves it to the project cache as last-play.lreplay. **Replay last Play**, beside Play, plays the recorded inputs again from the authored scene. It checks every tick and pauses at the end or at the first difference. Resume keeps playing and recording. This is restart-and-replay until code reload exists: stop, edit, rebuild, reopen and replay.
- The editor's scene identity is the game digest when Play starts, so unsaved Inspector edits count. The status bar says when the scene or components, or the editor build, changed since the recording.
- build_id is now the executable's size and modification time. Hashing the contents doubled the editor test time.
- Verified: a 27th editor test covers the Play, Stop, Replay and Resume cycle including a restart, and a component edit that makes the replay diverge. eng/replay has 4 tests. By hand in a running editor: played with the keyboard for 1,023 ticks, Stopped, then Replay matched every tick and paused at the same wave, kills and position. It matched again after restarting the editor, loading from the saved file.

Restart-and-replay could later show the replay at a chosen speed instead of jumping to its end.

## Three enemy prefabs landed

- [eng/scene prefabs](../eng/scene/README.md#prefabs): an entity marked as a prefab is a definition. Others are based on it with per-field and look (mesh, material, scale) overrides, and a prefab based on another is a variant. apply_prefabs carries base edits to instances each frame. Files keep "prefab", "base" and "overrides". The Inspector has a Prefab checkbox, a base picker and Revert, marks overridden fields, and right-click resets a field to the base's value.
- Arena: each Enemy prefab is a kind. The scene has Runner and its variants Brute (4 HP, slow, big, purple, from wave 3) and Swarmer (fast, small, orange, from wave 2). Waves pick kinds by weight among those whose first wave has come. Instances placed in the scene start in the arena as their own kinds. See Enemy prefabs ([README.md#enemy-prefabs](../samples/games/arena/README.md#enemy-prefabs)).
- Runtime: kinds share one SIMD table. Kind, hit points, speed, growth and squared hit and touch reach are per-row columns beside the motion columns, moved together on erase. pursue reads per-row speed. Shots and contact use eng.gameplay's nearest_within with per-row reach, so a bigger enemy is easier to hit. The drawing pass picks each row's mesh, material and size by kind with selects, no gathers. With one kind, the old behaviour is bit-exact: four seeded runs to death and two 36,000-tick stress runs ended in identical core states before and after the storage change. Choosing a kind takes a random number only when there is a choice.
- Stress with the three kinds: about 0.65 µs per step at a mean of 381 enemies (pursue 39%).
- Verified: eng/scene 20 tests (2 new), eng/gameplay 2, Arena 9 (including a scene test that all three kinds spawn by wave), editor 28. By hand: the three prefabs beside the platform, the Brute's Inspector (base Runner, override bars, Revert, Add component disabled), and Play with Brutes among Runners at wave 3. The editor tests take about 0.3 s more per lane count.
- Limits: override bits are by packed slot, so version the schema before changing a component's fields. Prefabs are per scene, not shared project assets yet. Nested prefabs (children) are not supported. The 512-enemy cap and the linear nearest scans remain (step 5).

The per-row columns here were first Arena's own; [runtime tables](#runtime-tables-landed) moved them into eng.table.

## Runtime tables landed

- [eng/table](../eng/table/README.md): tables per component set, a column per field of each registered component struct, 64-byte aligned columns, generational handles that follow swap-removes, queries by component mask, and a command buffer (destroys then spawns, in record order, stale or repeated handles skipped) and an event buffer for changes found inside passes. Reflection and name lookups are setup work, outside passes.
- Arena's enemies and shots are rows of two tables, [Body, EnemyState] and [Body]. The game keeps eng.gameplay Motion views over the Body columns, so pursue, advance, nearest and the drawing pass are unchanged. Four seeded runs to death and two 36,000-tick stress runs ended in bit-identical states before and after the port.
- Cost against the dense version on the same stress run (eight alternating runs each, this machine noisy): 699 and 687 ns per step at best, the same within noise. Swap-removes copy each column bytewise, which shows as a few ns in impacts.
- Tests: eng/table 3 (columns and alignment, stale handles across swap-removes and slot reuse, commands and conflicting hits), Arena 9, editor 28.
- Arena still resolves each shot immediately (one at a time, so a later shot can take the next target when the first dies). Buffering its hits as events would change results for conflicting hits, a gameplay choice the engine now supports either way.

Next: step 6, the game module boundary (the editor hosting a project-selected game through an engine interface instead of the compiled Arena adapter), then step 7, native reload, which needs game state in host-owned storage like these tables.

## Game interface landed

- [eng/game](../eng/game/README.md): a game is a value, its state and the functions a host calls (register, configure, retune, step, seed, ticks, digest, summary, reserve, pose, draw, clear, hud, view) plus its development links. Input is the host's: screen-space movement and buttons, 12 bytes per step in replays.
- The editor's compiled Arena adapter is gone: [editor/play.lane](../editor/play.lane) hosts whichever game the project's editor.gameplay names, from games/catalog. The game's components replace the scene schema before the project's scenes load (scene.clear_schema), so the editor no longer registers Arena's components for every project. The Inspector's source links come from the game's declarations.
- ([module/arena.lane](../samples/games/arena/src/arena.lane)) adapts Arena; ([Spin](../samples/games/spin/README.md)) is a second minimal game with its own component that poses scene entities and draws nothing of its own.
- Validated data at step boundaries: an Inspector edit during Play is taken by the game's retune before the next steps (Arena: player, weapon, shot and enemy stats including rows in play, spawn gates, camera; Spin: speeds and heights). An edit that would not configure, or that adds or removes enemy kinds or spinners, is refused with the reason in the status bar and the game carries on. A retuned Play is not kept for Replay.
- Verified: editor 29 tests (the host switching between both games, live tuning and a refused edit), Spin 1, Arena 9 with unchanged headless digests, eng/scene 20. Editor Play of each project and project switches in both directions under validation and sync validation: no messages. Spin looked at in a running editor.
- Limits: arena.exe (standalone and headless) still drives Arena's sim directly rather than through eng.game. Editor recordings made before this (9-byte inputs) no longer load.

Next, the rest of step 6: one build coordinator that saves from FastIDE, agents and the editor go through (coalescing changes, ignoring stale results, keeping the last working build on errors) and structured diagnostics for both apps and the CLI. Then step 7, native reload, which can now swap a game behind this interface.

## Build coordinator landed

- Lane: `lane serve` owns a project's builds and `lane request` asks it (Lane README, "The build coordinator"). Changes are coalesced, each build has an id, a change during a build makes it stale, and a successful build is copied to `lane-out/builds/<id>/` as the working build while a failed one keeps it. Diagnostics come back as data (`lane build --diagnostics`). The server runs from a temp copy of the compiler and breaks away from the caller's job.
- FastIDE: F7 builds through `lane request build` when lane.exe has it, and saving a `.lane` file tells a running coordinator, so the next build starts on its own.
- Editor: the status bar shows the coordinator of the engine's source folder (building, the latest result with its error count, and "Build N ready: restart the editor to use it" when the editor runs from an older working build). It never starts a coordinator.
- From the CLI and for agents: `lane request build` instead of `lane build` (same output and exit code, `--json` for data). Running the editor from `lane-out\builds\<id>\editor\editor.exe` means the next build never fails on a locked editor.exe.
- Verified: Lane's full suite and its new tests/coordinator.py (a first build, a failure with diagnostics keeping the working build, five changes making one build, a stale build, programs run from the working build), FastIDE's lane UI tests including the new lane_coordinator (lane_stages fails as before, unrelated), editor 29 tests, and by hand: an editor run from build 1 showing "Build 1 ok", then "Build 2 ready", then "Build 3 failed: 1 error (build 2 works)" as builds happened.
- The editor cannot yet restart itself into the new build or link diagnostics into FastIDE. Lane-stages now supports serve and request.

## Integration review before native reload

Reviewed LaneEngine d5271ae, Lane 7b6edfd and FastIDE 3121d23. Reran editor, games/arena, games/spin, eng/replay and eng/table tests. All 46 passed at lane counts 4, 8, 16 and 64. Lane-stages tests/coordinator.py passed.

1. **Fix publication first.** Reproduced in a temporary project with Lane-stages. Build two exe outputs named app and retired from the same module using lane request build. Remove retired from project.lane and request another build. Build 2 succeeds and still contains retired/retired.exe. Lane compiler/serve.c serve_copy_outputs scans lane-out, including old targets, and skips PDBs. Publish only the current build's declared artifacts and matching debug symbols. Test removal, rename, failed builds and stale results before trusting a DLL by path.
2. **Keep the editor responsive.** [Status polling](../editor/build_status.lane) reads a pipe synchronously on the UI path. Move the request to a worker with a deadline and test a stalled coordinator. Link file diagnostics into FastIDE. External writers must explicitly notify the coordinator or request a build.
3. **Test a native Spin host headlessly.** Load two builds side by side. Check compiler, API, state and schema compatibility before running candidate code against live state. Swap at a fixed-step boundary. Refresh function pointers and copy or rebind module-backed strings, including schema labels and source links, before unloading. Test a behavior change with state continuity, incompatible layout rejection and continued play after compile failure. Include the module identity in replays.
4. **Then exercise Arena.** Standalone and editor recordings currently use different input formats. Run the same scenario through the module and static paths and compare per-tick digests, SIMD reports and stress timings. Keep the grid versus exhaustive scan and swept projectile tests as separate step 5 work.

## Native fixed-step reload

From the LaneEngine root, run `powershell -ExecutionPolicy Bypass -File tools/reload/play.ps1 samples\games\arena\Arena.lproject` (or `samples\games\spin\Spin.lproject`). The launcher builds that game in its own folder first. The launcher uses LANE or the adjacent Lane-stages compiler, asks for a build and runs that snapshot's editor with `--play --reload`. An existing ordinary editor can stay open. Lane 91c17d0 links directly into the snapshot when the ordinary executable is locked. Use that revision or later and restart any older coordinator with `lane request stop`.

Open a system from the Inspector. For example, change the cooldown assignment in Arena's fire, then save in FastIDE. FastIDE notifies a running coordinator. From another tool run `lane request build` in the engine root. Watch for the gameplay step build number in the status bar. The editor polls once a second and installs compatible code before the next batch of fixed steps. A failed build keeps the last successful snapshot. An incompatible candidate leaves the active function untouched. Start a new snapshot editor for changed layouts, defaults, registration, rendering, the Inspector or compiler changes.

Run `python tools/reload/check.py samples\games\arena` (or `samples\games\spin`) for the native headless check in an isolated project; it reads the game's `tests/reload.json`. Use `-Frames 120` with the launcher for a short validation run.

### Implementation and verification

- Lane 9f1eced publishes only current binaries, matching PDBs and emitted kernel pairs. It updates current.json atomically and skips leftover build directories after restarts. Shader targets re-emit on coordinated builds. Lane 07efd8f records the compiler path and contents as a 32-byte identity and checks workers against the parent. Coordinator, build cache and DLL tests passed.
- [Editor Play](../editor/play.lane) opts into [step replacement](../eng/game/reload.lane) for games with a catalog contract. Only fixed_step changes. Native steps run synchronously on host state, finish all jobs before returning and must leave no references to DLL-owned data. A new module is checked alongside the active one. Project switches restore the original function before unloading. Replay identity includes the DLL. Sessions that changed code after a recorded tick are excluded from Replay.
- The host checks compiler identity, the manually versioned step API, reflected state shape and declared component metadata. Layout traversal covers these games' acyclic records, arrays and slices. Raw pointers are opaque. Keep the explicit component lists and allocation limits in sync. Bump STEP_API when calling conventions or state semantics change. This is a trusted development workflow. Incompatible state migration, crash recovery, automatic detection of semantic changes and whole-module replacement remain open.
- [Build status](../editor/build_status.lane) polls the pipe in nonblocking mode with a one-second deadline. A validation run connected to a stalled server and completed 110 frames without a reply. DLL reads and loading still run on the frame thread.
- [Native test](../tools/reload/check.py) verified Spin speed changes, tick and angle continuity, rollback to static code, compiler mismatch, a same-size field reorder and retention after a compile failure. Arena matched static state on every one of 3,600 shielded patrol ticks and took a changed fire interval on the next shot. The ordinary unshielded seed-42 patrol ended at tick 3,477 with 113 kills. Stress reached 512 enemies at 656 ns per tick on this machine. Lane explain reported no gathers or scatters for pursue, integrate, closest, closest_within and sprites.
- Editor 29, Spin 1, Arena 9, sim 5 and level 2 tests passed at 4, 8, 16 and 64 lanes. Live Vulkan and sync validation runs loaded Spin builds 1 and 2 (2,311 ticks) and Arena builds 4 and 5 (1,546 ticks). No validation messages. The launcher separately ran Arena for 90 frames.

Next measure save-to-first-changed-tick latency, link compiler diagnostics into FastIDE and test changes during replay and project switches. Keep collision scaling as separate measured work.

## Independent game projects landed

Phase 8: a game is a project of its own, outside the engine repository, and the editor does not compile any game in.

File > Samples is a side menu of the bundled games and samples. A game whose working build came from another Lane compiler (each build records `.compiler` and `.compiler-path`) is rebuilt with the compiler that built the editor before it loads: `lane request <game> build` from that compiler replaces a coordinator running another one.

~~~text
LaneEngine/
  eng/  editor/  project.lane        engine modules and the editor; no game targets
  samples/games/
    arena/   project.lane  project.imports (eng=../../../eng)  Arena.lproject  src/ (sim/ level/ inside)  scenes/  tests/
    spin/    project.lane  project.imports  Spin.lproject  src/  scenes/  tests/
~~~

Arena and Spin first moved to sibling folders outside the engine, then came back as bundled [sample games](../samples/games/README.md): still projects of their own (Lane finds the nearest project.lane, so each builds only itself, with its own coordinator), versioned and tested with the engine, and the starting point for a new game. `python tools/samples/check.py` copies each sample to a folder outside the engine, points its project.imports at the engine, builds it and runs its tests.

The editor's File menu lists the bundled projects under **Samples** (Arena, Spin, Sample, Sponza: the `.lproject` files of `samples/games/*` and `samples/*` in the engine folder above the editor), each opened with one click.

- **Lane (f67f67a):** an optional `project.imports` beside `project.lane` maps top-level modules to folders, `eng=../../../eng` for the bundled samples, so `import eng.scene` loads the engine's module. Native outputs record the compiler identity next to their binaries.
- **Each game builds itself:** its `project.lane` declares `build.dll("game", "src")`, the module the editor and the player load. Its one export, `lane_game`, hands over the [eng.game](../eng/game/README.md) entry (see the engine player below). Each game has its own `lane serve`, so saving one game's code never builds another.
- **The editor loads a project's game** from `lane-out/builds/<id>/game/game.dll` of the project's working build ([eng/game/plugin.lane](../eng/game/plugin.lane), [editor/play.lane](../editor/play.lane)). It checks the compiler identity, the interface hash and the game's name against `editor.gameplay` before using it. It preflights the next project's game before closing the current one, and reuses the tail of the renderer's object rows for the game's rows on each switch. The hard-coded `games/catalog` and every game file are gone from LaneEngine. Its project builds the editor and samples only.
- **Unchanged:** the SIMD passes. Lane explain on Arena's pursue, sprites and kind_sprites and eng.gameplay closest_within reports no gathers or scatters. Headless runs and tests run in each game's folder. Native fixed-step reload works per project.
- **Verified:**
  - Arena sim 5, level 2 and app 2 tests; Spin 1; editor 24 (the Arena-specific editor tests moved to Arena's `integration/check.py`, which runs them against the engine's editor sources: 29 passed).
  - `tools/reload/check.py` on both games: Arena matched 3,600 ticks against static code and took a changed fire interval; Spin passed.
  - Editor project switches Arena↔Spin, Sample↔Arena and Sample↔Spin, each with and without Play, under Vulkan and sync validation: no messages and no device loss.
  - By hand: an editor playing Spin with reload kept "Gameplay step from build 2" while Arena's code changed and rebuilt (Arena build 3, Spin unchanged), then switched live to Spin build 3 when Spin's step changed.
- **Not yet:**
  - Component schema and presentation changes still need the project reopened. Only the fixed step reloads live.
  - `project.imports` names the engine by relative path. There is no versioned engine dependency or install location yet.
  - No New Game wizard. The acceptance test, an agent creating a game in a fresh folder that the editor opens without any engine change, has not been run.
  - FastIDE's Inspector links resolve against the game project's folder; worth a hand check across repositories.

## Engine player landed

The engine owns how a game starts; a game is its code (`src/`), its scenes and its tests.

- **One export.** A game's root module ends with `@export pub fn lane_game(out: *game.Module) { game.entry(out, make, destroy, layout(), step); }`. [game.entry](../eng/game/plugin.lane) fills in the interface hash, the step API, the reload contract and the create, destroy and step functions; hosts look up nothing else. The per-game `native/` folder and its six exports are gone.
- **The player** ([player/main.lane](../player/main.lane), `lane-out/player/player.exe`) runs a project's game outside the editor, the way Play runs it: `player.exe Game.lproject` opens a window (WASD, R restarts, Esc quits); `--ticks N` runs headless (`--patrol` for a repeatable square), `--record` and `--replay` as in the old arena.exe, `--scene` for another scene. It loads the game from the project's working build with [eng/game/host.lane](../eng/game/host.lane), the same code the editor uses, building it first with the player's own compiler when needed. Scenes may use the built-in cube and sphere only, as Arena's standalone did.
- **The games:** Arena's `app/` (standalone, headless, record, replay) and Spin's `app/` are gone; the player does it through eng.game for both. Arena's patrol and replay tests moved into `src/sim`. `--stress` (per-system timing) went with arena.exe; `step_profiled` and its test remain in the sim.
- **Layout:** each game has one `src/` module, its DLL root. Arena keeps `sim` and `level` as modules nested in it (`import src.sim;`), since they share names like `make` and `step` with the adapter; its editor integration test moved to `tests/editor/`.
- **Verified:** Arena 9 tests (sim 7, level 2), Spin 1, editor 25, Arena's editor integration 30 (the File > Samples test now only runs from the engine root), `tools/samples/check.py`, `tools/reload/check.py` on both games. Headless player: Arena and Spin record 3,600 patrol steps and replay them exactly, repeat runs agree, and with no working build the player built each game first. Windowed player and editor Play of both games under validation and sync validation: no messages; Arena looked at in a running player.

## Collision and scale landed

- **Colliders are scene data** ([eng/scene](../eng/scene/README.md#colliders)): a built-in component (box, sphere, capsule, or the entity's mesh as static triangles; centre, trigger, layer), not a reflected one: it needs an enum, vectors and a flag, and the engine reads it without a game. Inspector section, viewport wireframes (eye menu, "Colliders"), `.lscene` and prefab overrides (`OVER_COLLIDER`), undo, duplicate and delete-undo.
- **[eng.collision](../eng/collision/README.md):** exact swept tests (a capsule, sphere or ray against triangles, spheres, capsules and boxes, as rays against unions of capsules and prisms; grazing hits count, inside-start answers t = 0, zero motion is an overlap, ray-triangle is watertight), a binned-SAH BVH for static levels walked by the whole gang with one uniform stack, and a uniform grid for moving bodies rebuilt each step by counting sort. Queries are SPMD batches over rows (first hit, all hits, overlaps); ties go to the lowest primitive or row, so answers are the same at 4, 8, 16 and 64 lanes. Trigger enter and exit events are a buffer in (trigger, body id) order. A capsule character controller (slide, step up, ground) for a fixed step. No callbacks, no per-step allocation. eng.collision.authoring turns a scene's colliders into a level.
- **Measured** (samples/collision, native, one thread): the grid against Arena's former exhaustive scan, 1.2x at 512 enemies and 32 shots, 9.6x at 8192 and 4096, 10.9x at 16384 and 16384; the BVH against a scan of every primitive, 8x at 300 primitives, 191x at 30,000.
- **Arena** sweeps each shot along its step's path against a grid of the enemies, in one batch with hit points as the live mask, applies hits in shot order (a shot whose enemy died earlier in the step looks again among the living), then commits removals through eng.table's command buffer. CAP and SHOTS went from 512 and 32 to 16384. Its stress run (`samples/games/arena`, `lane-out\stress\stress.exe`): 10,000 one-hit enemies with 13,000 live shots at 0.41 ms a step, 10,000 tough enemies crowding the player at 0.72 ms. The README has the table and lane explain's diagnostics for the hot passes.
- **Tools:** `raycast` and `overlap` commands (eng/tooling, editor, [tools/mcp](../tools/mcp/README.md)); collider fields through `set_component` / `remove_component` with `"collider"`. On a copy of Sponza with mesh colliders (262k triangles) a call loads, builds and queries in 1.7 s.
- **Tests:** eng/collision 23 and its authoring 3 (every query against every primitive kind, grazing, inside-start, zero-length sweeps, tunnelling, the tree and the grid against scans of everything, ties, triggers, the controller), eng/scene 24 (4 for colliders), editor 32 (colliders, undo, the tools' commands), Arena 11 (a stress digest pinned at every lane count, the caps, patrol replays) and its editor integration 36; a native Arena patrol recorded and replayed matches every step. Editor gizmos ran under Vulkan validation and sync validation with no messages.
- **Not yet:** box-shaped queries; penetration depth for depenetration; a DDA walk for long rays through the grid; the editor's `raycast` rebuilds its level per call.

## Rigid bodies landed

[eng.physics](../eng/physics/README.md): spheres, capsules and boxes on a scene's colliders, with stacking, friction, bounce, sleeping, sensors and contact events; the same bits at every lane and thread count. A [rigid body](../eng/scene/README.md#rigid-bodies) is a built-in component beside the collider: Inspector section, undo, `.lscene`, prefabs and tools (`set_component "body"`). Play and the player move bodies with or without a game, Stop puts them back, and recordings replay to the same digests. Characters stand on, ride and push bodies. [Tumble](../samples/games/tumble/README.md) shows it, and the module's README has the times against Jolt.

Next: joints, then convex hulls (the README says where they go in).

## Own executables, packaging and New Project landed

- **[eng.player](../eng/player/README.md):** the player's code is an engine module. `player.run(make)` runs a game compiled into its own executable; `player.run_dll()` is the engine's player.exe (now a one-line main). Arena and Spin have `app/main.lane` again, three lines calling `player.run`, and `build.exe` in their project.lane; their own executables and the engine player give identical headless digests.
- **Your own standalone, else the engine's:** a project's `editor.standalone` names its own executable. Packaging uses it when set, else ships the engine player with the game's DLL.
- **Packaging:** `player.exe Game.lproject --package OUT` builds the project (optimized) and writes the executable, the project file, every scene and each file asset the scenes use, converted into `cooked/` (sources are not shipped). The package runs with no Lane compiler, engine checkout or coordinator. The player now loads `.glb` and `.lasset` assets (cooked, or through the project's cache), not only built-in meshes.
- **New Project:** File > New Project fills the project from [templates/game](../templates/game/README.md) (Lane files stored as `.lane.in` so engine builds skip them): `src/game.lane` (a Mover component driven by WASD), `app/main.lane`, a starter scene with a Player, `project.imports` pointing at this engine, and the gameplay and standalone settings. Opening it builds the game with the editor's compiler. `editor.exe --new-project FILE` does the same without the dialog.
- **Verified:** `tools/package/check.py`: Arena (own executable), Spin without standalone (player and DLL), Spin with an imported textured model (cooked), and a New Project game, each packaged, copied away from the engine and run headless (digests equal the player's in the project) and in a window under validation and sync validation. Editor 26 tests (identifier and template filling), Arena 9, Spin 1, Arena editor integration 31, samples check, reload checks on both games, validated editor switches with Play. A packaged Spin with the model and a New Project game looked at by hand.
- **Not yet:** material files (`kind: "material"`) and audio are not loaded or packaged by the player; `project.imports` of a new project is an absolute path to this engine; packages are Windows folders, not installers.

Next: the agent acceptance test (an agent makes a game with File > New Project and ships it with --package, without engine changes).
