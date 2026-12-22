# Seam Ripper

A first-person shooter in a toy theatre, designed and built by an AI agent with LaneEngine's tools. The paper cast has turned on its seamstress. Your gun fires needles on red thread: they go through puppets and stick in the set. **There is no reload. You pull**, and every needle flies home along its thread and cuts whoever stands in between. A miss is a trap you have not sprung yet, and you aim the reload with your feet.

![Act two, The Cardboard Sea](docs/act2.jpg)

| | |
|---|---|
| ![The prologue](docs/title.jpg) The prologue: three dummies teach the shot and the pull. | ![The Paper Wood](docs/act1.jpg) Act one, The Paper Wood. |
| ![An interval](docs/interval.jpg) An interval: shoot one of three patches to sew it on. | ![La Marionetta](docs/boss.jpg) Act three: cut the marionette's five strings. |

## Playing

Open `SeamRipper.lproject` in the editor (File > Samples > Seamripper) and press Play, or run `lane-out\seamripper\seamripper.exe` after `lane request build` in this folder. An evening takes about 5 to 10 minutes.

The sounds are baked from their recipes when the project opens in the editor. For the exe alone, bake them once (see [Making it again](#making-it-again)); without them it plays silently.

| Input | Does |
|---|---|
| W A S D, mouse | Move, look |
| Left button | Shoot a needle (hold to keep shooting) |
| Right button or R | Pull every needle home. Shooting with an empty hand pulls too |
| E | Zip along the thread to your last needle |
| Space | Jump. A jump clears the marionette's rings |
| Left button or R, after a fall or the notices | Go on again |

- **The trick.** A needle and its pull kill a soldier: shoot *through* one, let the needle stick behind them, pull. Two or three in a row fall to one thread, and each cut in a pull is worth more than the last. Stitches under the crosshair count who a pull would cut now.
- **The cast.** Soldiers run at you, often three abreast: walk to the end of the row. Inkers keep away and throw ink on your glass. Buttoneers hide behind a button no needle passes; two needles stuck in it tear it off when pulled. Snips are scissors that fly at your threads; a cut needle lies on the stage until you walk over it or the snip dies.
- **The house.** Good pulls warm the audience: the meter multiplies the score up to four times, the band joins in, and a full house throws a rose that mends you. Getting hurt cools them.
- **Three acts** with an interval after each of the first two. Each offers three of nine patches (more needles, burning threads, harder cuts, ...), so two evenings are rarely the same.
- **Losing.** At no health the curtain falls and your understudy plays that act again, with the patches kept. Strings already cut stay cut.
- **Winning.** The notices give one to five stars for score, damage and understudies. Then the house calls an encore: the same show with a bigger, tougher cast.
- Left alone for a minute at the prologue, the game plays itself until you touch something.

## How it is made

| Part | Where | Engine system |
|---|---|---|
| Rules | [rules](src/rules.lane), [needle](src/needle.lane), [puppets](src/puppets.lane), [boss](src/boss.lane), [show](src/show.lane) | A fixed 120 Hz step. `eng.collision` for the player, the puppets and where needles stick; each act's scenery colliders are a layer of their own. Threads are segments tested against the puppets' capsules |
| The player who isn't there | [bot](src/bot.lane), [playtest](playtest/main.lane) | A bot with a hand's limits (turn speed, aim error, reaction time). It plays whole evenings in seconds for balance and is the game's attract mode |
| Presentation | [present](src/present.lane), [parts](src/parts.lane), [stitch](src/stitch.lane), [hud](src/hud.lane) | The cast, threads, scraps and audience are reserved render rows in the meshes of template entities. Puppets are jointed stiff parts posed in code. Titles are sewn a stitch at a time with `eng.draw2d` |
| Art | [assets/recipes](assets/recipes), [tools/stage.py](tools/stage.py) | `eng.procgen`: paper, boards and cloth textures; everything else is cut card (outlines extruded and layered by [cut.lane](assets/recipes/cut.lane)). No imported art |
| Sound | [sfx](assets/recipes/sfx.lane), [band](assets/recipes/band.lane), [sounds](src/sounds.lane) | `eng.synth`. Three tunes in two stems that play in step: the second (melody, brass, cymbals) swells with the applause. The marionette's tarantella winds up a notch with every string she loses |
| Scene | [scenes/theatre.lscene](scenes/theatre.lscene), [tools/layout.py](tools/layout.py) | Laid out through the editor's tool commands. Every act's scenery and lamps carry a `scenery` component; the game flies them in and out |

## Tests and measurements

`lane test src` in this folder: 13 tests at lane counts 4, 8, 16 and 64, about 25 s. They cover piercing, pulling and cutting, buttons, snips, the zip, scoring, patches, death and restart, the marionette through to the notices and the encore, attract mode, equal digests for equal inputs, and the shipped scene.

`lane test assets/recipes` (17 s) checks that no piece of scenery or of the cast has two colors in one plane, which flickers whatever the depth buffer. `python tools/coplanar.py` checks every mesh, and the pieces against each other where the scene puts them: run it after changing a recipe or the layout.

`lane-out\playtest\playtest.exe --runs 5 --skill 0.5` plays whole evenings of the shipped scene natively and returns 1 if one does not finish. `tools/shots.py` plays the shipped scene to a win and to a loss and a restart in the editor.

| Measured in its own exe | |
|---|---|
| GPU, 1280 x 720, Radeon RX 7900 XTX | 2.8 ms a frame (median) in act one, 5.1 ms over the busiest half-minute of act two |
| Frame rate over 19,000 frames | about 142 fps on a display that shows 144 |
| Vulkan validation with sync validation | 0 messages: the editor from prologue to notices, the exe in acts one and two |

Not measured: larger windows, other graphics cards.

## Making it again

```
python tools/stage.py                                   # materials, .lproc files, the scene's commands
../../../lane-out/procbake/procbake.exe . --build $(cat .cache/bakes.txt)     # LANE set; bakes meshes, textures, sounds
python tools/editor_pipe.py run .cache/stage.txt        # lays the scene out in an editor of its own
```

`tools/watch.py` films the bot in the editor as a contact sheet, `tools/shots.py` takes the pictures above, `tools/play.py feel` measures the recoil and `tools/sound_check.py` the mix.

What playing it changed is in [PLAYTEST_LOG.md](PLAYTEST_LOG.md); where the tools got in the way, in [TOOLING_LOG.md](TOOLING_LOG.md).

## Three concepts, one picked

1. **Low Tide.** You defend a lighthouse on a tidal flat, and the lamp is your only weapon: enemies are solid only while lit, and the water rises and falls to open and close the paths between rocks. It looks good, but a beam is a poor trigger. "Point the light at it" has no punch.
2. **Second Take.** You clear a vault, then clear it again beside a recording of your last run, and again beside two. A strong hook, but time-loop shooters are a genre now, a short game would be the same room three times, and it needs aim-perfect replays before it is any fun.
3. **Seam Ripper.** You are the seamstress of a toy theatre whose paper cast has turned on you. You fire needles that pass through puppets and stick in the set, each trailing red thread back to your gun. There is no reload: you *pull*, and every needle flies home along its thread and cuts whatever stands between it and you.

**Seam Ripper was picked.** It has the best single verb: reloading is the strongest attack and strafing is aiming. It also suits the engine: paper puppets are meant to be stiff, jointed pieces, so having no skeletal animation is the art style. And a bright, colourful stage is nothing like Breach's night yard.
