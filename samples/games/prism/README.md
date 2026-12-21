# Prism Relay

A short light-puzzle game in a ruined temple, and the second game an AI agent built with LaneEngine's tools. Walk the pilgrim through five chambers. In each, turn mirrors and crystals so the beam from a sun-lamp reaches the relays. When every relay in a chamber glows, its door sinks into the floor. Reach the altar in the sanctum to win.

![The temple](docs/overview.jpg)

| | |
|---|---|
| ![Chamber 1](docs/chamber1.jpg) Chamber 1 as it starts: the mirror sends the light back. | ![Chamber 3](docs/chamber3.jpg) Chamber 3 solved: the red crystal splits the beam and tints it. |
| ![Chamber 4](docs/chamber4.jpg) Chamber 4: two lamps, a fixed blue crystal. | ![Chamber 5](docs/chamber5.jpg) Chamber 5: the green crystal feeds two relays. |

![The sanctum](docs/sanctum.jpg)

## Playing

Open `Prism.lproject` in the editor (File › Samples › Prism) and press Play, or run `lane-out\prism\prism.exe` after `lane request build` in this folder.

| Key | Does |
|---|---|
| W A S D | Walk |
| E | Turn the mirror or crystal at hand clockwise (a mirror an eighth, a crystal a quarter) |
| Q | Turn it back |
| R | Restart |

- **Mirrors** reflect from both faces. Edge-on, they stop the beam.
- **Crystals** pass the beam on and also send it out of their facet (the point on the gem). Both beams take the crystal's color: white light becomes red, green or blue, and light of another color dies in the crystal.
- **Relays** light only for a beam of their own color.
- **Doors** open once all their chamber's relays are lit, and stay open.

The chambers get harder: one mirror, two mirrors round a corner, a red splitter, two lamps with a blue filter, then a green splitter that feeds two relays. The HUD shows the chamber, how many relays are lit and how many doors are open. The temple's colors warm up as you go.

## How it is made

| Part | Where | Engine system |
|---|---|---|
| Rules: pieces, beam, doors, win | [src/rules.lane](src/rules.lane) | `eng.collision`: the beam is a chain of `raycast`s through one level. Walls and floors come from the scene's box colliders (`authoring.add_scene`). The game adds mirrors (boxes it turns with `set_box` + `refit`), crystals and relays (spheres), stands and doors. The pilgrim walks with `move_character`. |
| Presentation | [src/prism.lane](src/prism.lane) | The beam is drawn as 0.5 m pieces in reserved render rows (as Arena draws its shots), in the mesh and material of a hidden *Beam style* entity per color. Each frame the game drives material parameters: the crystals' and relays' `glow`, the beam's `intensity`, the shafts' `brightness` and the grade's `exposure`/`saturation`. |
| Material library | [assets/shaders](assets/shaders) | Surface: `crystal` (dark glass, animated veins, rim glow) and `beam` (pulses along the light). Volume: `light_shaft` (dusty, glowing columns). Post process: `temple_grade` (exposure, contrast, saturation, tint, vignette). |
| Art | [assets/recipes](assets/recipes) | `eng.procgen` texture recipes (sandstone, flagstones, aged brass, silvered glass, quartz, linen) and built mesh recipes (chambers with ruined walls, columns, rubble, the mirror stand, pedestals, gems, the sun-lamp, door slabs, the altar, the beam piece, the pilgrim). There is one `.lproc` per asset in `assets/materials` and `assets/meshes`. |
| Level | [scenes/temple.lscene](scenes/temple.lscene) | Made through the editor's tool commands. [tools/layout](tools/layout/main.lane) is a Lane program that wrote the first 240 commands (`lane run tools/layout`); the scene file is the level since then. |

Six chambers sit 12.6 m apart along -z. Each piece is a child of its chamber's *Room* entity, on a 2 m grid. The camera frames the chamber the pilgrim is in through `game.View.target`.

## Tests

Run `lane test src` in this folder: 12 tests, each at lane counts 4, 8, 16 and 64, about 140 s in the interpreter.

- **A level built in code.** Reflection by every angle. A beam lights its relay only when the mirror is turned to it, and only in its color. A closed door stops the pilgrim; the lit relay opens it; then the altar wins. E and Q turn only what is in reach and not fixed. A crystal splits and filters. The same inputs give the same digests.
- **The shipped scene** (`tests_temple.lane` loads `scenes/temple.lscene`):
  - As authored, nothing is lit and no door opens.
  - Each chamber's solution lights all its relays, opens its door, and lights nothing in later chambers.
  - Half of chamber 5's solution is not enough.
  - With every chamber solved, a scripted walk goes from the start through the five doors to the altar and wins.

What the AI-built process found is in [TOOLING_LOG.md](TOOLING_LOG.md).
