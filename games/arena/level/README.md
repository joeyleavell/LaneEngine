# Arena scene bindings

The project and standalone hosts share configure, pose, draw and hud. register installs the compiled component definitions before load. configure finds typed components at Play, validates role counts and copies settings into sim.Game. Keep lookups out of sim.step. pose updates the one scene player and hides the templates. draw streams dense enemy and shot rows to reserved renderer slots via sprites. On Stop the editor restores its scene snapshot, then clears any remaining transient slots on the next frame.

Run lane test games/arena/level for the project load and in-memory scene save/load test. See [Arena](../README.md) for component placement.
