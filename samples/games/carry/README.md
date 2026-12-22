# Carry the Day

A walk up a sea mountain at the end of the day, designed and built by an AI agent with LaneEngine's tools. The beacon at the top has been dark for years, and you are carrying a lantern up to it. **The sun is the clock, and it only moves when you do**: stand still and the evening waits. Every step, and every lamp you stop to light, spends some of the day.

![Crossing the gorge on sunleaves](docs/leaves.jpg)

| | |
|---|---|
| ![Dusk](docs/dusk.jpg) After sunset the lantern is all there is, and it burns down. | ![The last climb](docs/night.jpg) The last climb, by moonlight. |
| ![The beacon](docs/beacon.jpg) Every lamp you lit sends its light up. | |

## Playing

Open `Carry.lproject` in the editor and press Play. Or build and run its own executable: `lane request build` in this folder, then `lane-out\carry\carry.exe`. A walk takes about 5 minutes.

The sounds are baked from their recipes when the project opens in the editor. For the exe alone, or to package from a fresh checkout, bake them once first ([Making it again](#making-it-again)).

| Input | Does |
|---|---|
| W A S D, mouse | Walk, look |
| E | Give light to a lamp, or to the beacon |
| Hold left button | Raise the lantern: it shows more and burns faster |
| Q | Ring the bell. Lit lamps answer from where they are |
| Space | Jump |

- **The choice.** The straight way up, lighting nothing, gets you to the top with the sun still above the sea. Lighting all seven lamps means the last half is walked in the dark. The beacon's ending depends on which you did.
- **The lantern** fills in real sunlight and burns in shade and at night. The notch on its gauge is what a lamp costs. A lit lamp fills it again.
- **The short cut.** Sunleaves over the gorge open in light: the sun's, or a raised lantern's.
- **Losing** is mild. With no light left, the dark walks you back to the last lamp you lit.

## How it is made

| Part | Where | Engine system |
|---|---|---|
| The land | [land](land/land.lane) | One height function, shared by the game (walking, and marching to the sun to know if you stand in it) and the recipes that bake its meshes and map |
| Rules | [rules](src/rules.lane) | A fixed 120 Hz step, no drawing |
| Light | [look](src/look.lane) | Sun height drives the sun, sky, fog and exposure from tables. The one directional light becomes the moon at 8.2 degrees below the horizon |
| Presentation | [carry](src/carry.lane), [scatter](src/scatter.lane), [hud](src/hud.lane) | About 7,300 plants, trees and stones as render rows; fire, sparks and fireflies in three `.lfx` effects |
| Art | [assets/recipes](assets/recipes), [assets/shaders](assets/shaders) | `eng.procgen` meshes and textures; surface materials for ground, water, plants and glow |
| The walker | [tools/figure.py](tools/figure.py) | Mesh, skeleton and eight clips from the engine's Python generator (`tools/assetc/make_character.py`) |
| Sound | [sfx](assets/recipes/sfx.lane), [music](assets/recipes/music.lane) | `eng.synth`. Four stems in step: each comes in as more lamps are lit |

## Making it again

From this folder, with the engine's `editor`, `player` and `procbake` targets built:

```
python tools/stage.py                              # materials, bake recipes, scene requests
python tools/bake.py                               # every mesh, texture and sound, about 16 s
python tools/editor_pipe.py run .cache/stage.txt   # lays the scene out in an editor of its own and saves it
python tools/play.py 0123456 --leaves --raise --shots 90   # a bot walks it: which lamps, pictures in .cache/shots
python tools/editor_pipe.py quit
```

`lane test src` runs the rules' 8 tests in about 2 s. `..\..\..\lane-out\player\player.exe Carry.lproject --package OUT` makes a folder that runs by itself.

What the engine made easy and hard is in the [tooling log](TOOLING_LOG.md).
