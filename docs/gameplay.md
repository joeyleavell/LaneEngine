# Gameplay runtime and Arena | running handoff

Update this document with each gameplay milestone. Record decisions, tests, limitations and the next useful change. Start here if resuming work.

## First playable slice landed

Single-player gameplay is compiled Lane. The game owns its state and explicit system order. Keep simulation independent of platform input, wall time, graphics and editor code. No per-entity callbacks or per-step heap allocation. Add to the engine when the game demonstrates reusable behavior.

- [eng/gameplay](../eng/gameplay/README.md) owns the fixed rate, arena-backed motion columns, integration and nearest-row reduction. Rows are temporary. Swap-remove between passes. An exact distance tie chooses the lowest row across SIMD widths.
- [games/arena/sim](../games/arena/sim/game.lane) owns the seed, player, enemies and projectiles. Each step spawns a wave when due, moves the player, steers and integrates enemies, fires, advances shots, resolves impacts and applies contact damage. Restart reuses memory. Scalar code controls the schedule and resolves conflicting hits in a defined order.
- [games/arena](../games/arena/README.md) feeds plain input to that step from eng.app or a repeatable patrol. The 3D view reads planar positions into renderer rows in an SPMD pass. It has no persistent entity IDs, interpolation or editor dependency. The editor also calls the shared simulation through its Arena adapter.
- Keep editor last in project.lane so the default startup target stays unchanged.

## Reproduce from the engine root

~~~powershell
$env:LANE = 'C:\Development\Lane-stages\bin\lane.exe'
& $env:LANE test --lanes 4,8,16,64 eng/gameplay
& $env:LANE test --lanes 4,8,16,64 games/arena/sim
& $env:LANE test --lanes 4,8,16,64 games/arena
& $env:LANE build --target arena
.\lane-out\arena\arena.exe --headless --ticks 3600 --seed 42
& $env:LANE explain eng/gameplay integrate
& $env:LANE explain eng/gameplay closest
& $env:LANE explain games/arena/sim pursue
& $env:LANE explain games/arena/level sprites
$env:VK_LAYER_PATH = "$env:VULKAN_SDK\Bin"
$env:VK_KHRONOS_VALIDATION_VALIDATE_SYNC = 'true'
.\lane-out\arena\arena.exe --validation --frames 360
~~~

Five distinct tests across the runtime and game cover masked tails, ties, capacity, swap removal, seeded restart, movement, contacts, immunity, death, shots and a two-wave patrol. The arena directory includes the sim tests. Native AVX2 seed 42 repeated at 3,600 ticks with wave 6, HP 3, 129 kills, 3 enemies and 0 shots. Seed 7 died at tick 4,141 with a 12,000 tick budget. Treat these as local observations, not cross-platform determinism guarantees.

Lane explain showed no gathers or scatters in the four passes. Visual Studio dumpbin /disasm on arena.obj showed packed YMM arithmetic including vsqrtps, vdivps and vmulps in the compiled simulation. The 360-frame Windows Vulkan run exited 0 without validation messages. Interactive controls still need human playtesting.

## Arena editor milestone

Open [games/arena/Arena.lproject](../games/arena/Arena.lproject) in a rebuilt editor. Read [component placement and controls](../games/arena/README.md#edit-and-play) before changing the scene. Opening the bare scene skips the project gameplay setting.

~~~powershell
& $env:LANE build --target editor
& $env:LANE test editor
& $env:LANE test games/arena/level
.\lane-out\editor\editor.exe games/arena/Arena.lproject --play --validation --frames 120
.\lane-out\arena\arena.exe --headless --scene games/arena/scenes/arena.lscene --seed 42 --ticks 3600
~~~

- [editor/arena.lane](../editor/arena.lane) uses the app clock at 120 Hz, latches restart, handles pause and single-step, and restores the previous camera and Game View on Stop via toggle_play. The scene snapshot protects unsaved edits. Each Play resets the separate game tables and seed. Other projects keep their preview.
- [games/arena/level](../games/arena/level/README.md) binds the live scene in editor Play and the saved scene in standalone and headless modes. All three call sim.step. Both graphical hosts share the SPMD draw pass and HUD. Headless skips graphics startup.
- The adapter is compiled into the editor. Arena now uses reflected components on roots. Names are display labels. The arena bounds and collision radii are still fixed. Imported file assets need the editor asset pipeline. Standalone rendering handles built-ins only.
- Verification on Windows: 24 editor tests, five Arena tests including the level test, and one runtime test passed at 4/8/16/64 lanes. Lane explain reported no gathers or scatters in pursue and sprites. The default patrol still produced 129 kills and 3 HP. Moving the player to (11,10) and the east spawn to (8,0) in a temporary scene yielded 124 kills and 4 HP on two runs. Editor Edit, Play and standalone exited 0 without Vulkan sync-validation messages. The final 75-frame editor Play smoke test reported 219 ticks and four kills. Keyboard and toolbar behavior was tested through the state functions, without a manual playthrough.

## Reflected gameplay components

- [Structs](../games/arena/sim/components.lane) define the six Arena component types. [Registration and binding](../games/arena/level/level.lane) happen before scene load and at Play respectively. The player also carries a Weapon. Each spawn has an explicit side and half-width. The default scene was converted. Follow [the migration guide](../games/arena/README.md#edit-and-play) for custom copies. Use the rebuilt editor when saving.
- [Scene storage](../eng/scene/components.lane) uses std.meta to reflect field names, numeric types, defaults, ranges and labels. Stable component keys and field names go into JSON. Current limits are 32 registered types and 12 attached f32 or bounded u32 fields per entity. Runtime tables are still dense. No schema lookup happens in sim.step.
- [Inspector](../editor/panel_components.lane) supports adding, editing and removing components, with coalesced drag history. Scene snapshots, duplication and undo of deletion preserve component data. Standalone and headless use the same loader. Disposable asset thumbnails intentionally skip gameplay.
- Tests cover renaming every root to the same string, save/load, unknown fields, defaults, slot reuse, restored handles and a real headless Inspector drag followed by Undo. The native renamed scene reproduced 129 kills and 3 HP at tick 3,600. Two runs with health 21 and fire interval 60 gave 60 kills and 2 HP. Interval zero failed to load. Lane explain still reports no gathers or scatters in integrate, closest, pursue and sprites.

Verified with lane test across 4, 8, 16 and 64 lanes. The editor passed 26 tests, scene 18, asset database 13, Arena 5, project 6 and gameplay 1. Run lane test eng/scene and lane test eng/assetdb when changing those modules. The latter took about five minutes.

## Next work

1. Add input recording and playback with periodic state comparisons. Keep the headless command suitable for automated tests. Profile individual passes with a separate stress scenario.
2. Arena caps enemies at 512 and shots at 32. Each shot scans all remaining enemies, O(shots × enemies). Before increasing caps, compare a spatial grid against this reference including simultaneous impacts, tie order and masked tails. Consider buffered hit events and deferred structural commits. Large swarm performance is unmeasured.
3. Add pickups and upgrades, validated data reload and more scenarios. Extend field types and version component schema changes as needed. Add mid-run snapshots of gameplay state, RNG and pending events for replay.
4. Check Lane DLL output and ABI support before native code reload. Keep state host-owned, swap only at a safe step boundary and retain the previous build on failure. Restart and replay when layouts are incompatible.

## Project switching regression

Direct startup missed a device loss when switching from Sample to Arena. The editor now submits the outgoing frame before replacing its asset database. Use the [editor switch check](../editor/README.md#project-switching-regression-check) after changes to project loading or GPU resource lifetime. The switch with Play ran 247 ticks and five kills in a 140-frame validation run.
