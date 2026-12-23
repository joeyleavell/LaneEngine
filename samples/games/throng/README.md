# Throng

A crowd at home in a level nobody prepared for it. Eighty people go from place to place through sliding doors, up stairs and a ramp, over a gap and off a ledge, round each other, a cart, crates and you. The ways come from the level's colliders ([eng.nav](../../../eng/nav/README.md)); the scene says only what a door is.

WASD walks, the left mouse button runs, Space jumps, E locks or unlocks the door nearest to you (people on their way find another), Q calls everyone to you and lets them go again, R restarts. Click for mouse look.

- `scenes/throng.lscene`: 80 people. Count and "Share who hurry" are on Someone, in the Inspector.
- `scenes/thousand.lscene`: the same level with a thousand: more than its three doors can take, so a third of them queue.

**What the game does** ([src/throng.lane](src/throng.lane)): `send` picks who goes where next, `step_doors` slides a door up for whoever comes, `animate` gives each state machine the speed ahead and aside and whether its feet are on the ground. Paths, avoiding, jumps and drops are the engine's.

**Its parts in the scene:** Place (where people go, how long they stay), Door (a kinematic slab whose entity is also a Nav area of kind door), Cart (a kinematic body on a line), People (on the agent that is copied) and Player.

**See what they mean to do:** in the editor press N (Navigation) and Play. Green walks, blue has arrived, purple jumps or drops, yellow got as near as it can; the thick line is the velocity, the thin one the way.

**As a benchmark:** `lane-out\throng\throng.exe --scene scenes/thousand.lscene --ticks 7200` runs a minute without a window as fast as it can and prints how many visits were made and how many people are held up. What the crowd alone costs: [tools/bench/nav](../../../tools/bench/nav/README.md).

**Source and licence.** [tools/make_scene.py](tools/make_scene.py) makes the level and both scenes; the figure and its state machine are [Parade](../parade/README.md)'s, generated too. Nothing comes from anyone else.

Build here with `lane build`, run `lane test --lanes 8 src` (without `--lanes`: at four lane counts, some minutes), play `lane-out\throng\throng.exe`.
