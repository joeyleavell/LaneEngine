# Arena

Survive on the tiled platform. Move the cyan player with WASD. Shots automatically target the nearest red enemy. Each hit kills one enemy. Contact costs one of five HP and triggers one second of immunity. Waves arrive every five seconds. R restarts with the same seed and Escape exits.

From the engine root, build with lane build --target arena and run lane-out\arena\arena.exe. Add --seed N to change spawns. The graphical host supports --frames N and --validation.

Run lane-out\arena\arena.exe --headless --ticks 3600 --seed 42 for a fixed square patrol without creating a window or renderer. It prints one JSON object and exits at the tick budget or death. Death is a valid result. A missing or invalid unsigned seed or tick argument returns 2. Run lane test games/arena for the patrol and mechanics tests.

See [the running handoff](../../docs/gameplay.md) for architectural constraints and next steps.
