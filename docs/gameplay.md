# Gameplay runtime and Arena | running handoff

Update this document with each gameplay milestone. Record decisions, tests, limitations and the next useful change. Start here if resuming work.

## First playable slice landed

Single-player gameplay is compiled Lane. The game owns its state and explicit system order. Keep simulation independent of platform input, wall time, graphics and editor code. No per-entity callbacks or per-step heap allocation. Add to the engine when the game demonstrates reusable behavior.

- [eng/gameplay](../eng/gameplay/README.md) owns the fixed rate, arena-backed motion columns, integration and nearest-row reduction. Rows are temporary. Swap-remove between passes. An exact distance tie chooses the lowest row across SIMD widths.
- [games/arena/sim](../games/arena/sim/game.lane) owns the seed, player, enemies and projectiles. Each step spawns a wave when due, moves the player, steers and integrates enemies, fires, advances shots, resolves impacts and applies contact damage. Restart reuses memory. Scalar code controls the schedule and resolves conflicting hits in a defined order.
- [games/arena](../games/arena/README.md) feeds plain input to that step from eng.app or a repeatable patrol. The 3D view reads planar positions into renderer rows in an SPMD pass. It has no persistent entity IDs, interpolation or editor dependency. The editor Play loop is still separate.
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
& $env:LANE explain games/arena sprites
$env:VK_LAYER_PATH = "$env:VULKAN_SDK\Bin"
$env:VK_KHRONOS_VALIDATION_VALIDATE_SYNC = 'true'
.\lane-out\arena\arena.exe --validation --frames 360
~~~

Five distinct tests across the runtime and game cover masked tails, ties, capacity, swap removal, seeded restart, movement, contacts, immunity, death, shots and a two-wave patrol. The arena directory includes the sim tests. Native AVX2 seed 42 repeated at 3,600 ticks with wave 6, HP 3, 129 kills, 3 enemies and 0 shots. Seed 7 died at tick 4,141 with a 12,000 tick budget. Treat these as local observations, not cross-platform determinism guarantees.

Lane explain showed no gathers or scatters in the four passes. Visual Studio dumpbin /disasm on arena.obj showed packed YMM arithmetic including vsqrtps, vdivps and vmulps in the compiled simulation. The 360-frame Windows Vulkan run exited 0 without validation messages. Interactive controls still need human playtesting.

## Next work

1. Add input recording and playback with periodic state comparisons. Keep the headless command suitable for automated tests. Profile individual passes with a separate stress scenario.
2. Arena caps enemies at 512 and shots at 32. Each shot scans all remaining enemies, O(shots × enemies). Before increasing caps, compare a spatial grid against this reference including simultaneous impacts, tie order and masked tails. Consider buffered hit events and deferred structural commits. Large swarm performance is unmeasured.
3. Add pickups and upgrades, reflected gameplay definitions, validated data reload and scenario coverage. Integrate scene authoring and editor Play with snapshots covering game state, RNG and pending events.
4. Check Lane DLL output and ABI support before native code reload. Keep state host-owned, swap only at a safe step boundary and retain the previous build on failure. Restart and replay when layouts are incompatible.
