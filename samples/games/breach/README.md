# Breach

A small, fast arena shooter at night. Hold a walled yard against waves of drones that circle, climb and dive, charge their eye, and fire bolts at you. A balcony runs along the yard's north wall, 3.2 m up: take the stairs, the ramp or a stack of ledges to it, fight from above, and drop off its edge when it gets hot. The rifle is the centrepiece: hip fire and a red dot sight, layered recoil, spread that blooms, sway, bob, a landing dip, a muzzle flash that lights the yard, tracers, sparks, bullet holes, hit markers and a reload with real timing. It was built by an AI agent in one session as a test of LaneEngine and Lane for making games; [FEEDBACK.md](FEEDBACK.md) is what it found.

| | |
|---|---|
| ![Hip fire](docs/hip_fire.jpg) Hip fire at a crate: tracer, sparks, the muzzle flash lighting it, the crosshair opened by bloom. | ![Red dot](docs/red_dot.jpg) Down the sights: the dot drawn at infinity over a drone, seen only through the glass. |
| ![Aimed fire](docs/aimed_fire.jpg) Aimed fire: the flash, its light on the rifle, a hit marker. | ![Reload](docs/reload.jpg) An empty reload: the rifle cants, the magazine drops out of frame. |
| ![Hurt](docs/hurt.jpg) Hit by a bolt: the red edge, and a mark toward where it came from. | ![Dead](docs/dead.jpg) Taken down. R or a click plays again. |

## The yard

![The yard](docs/yard.jpg)

| | |
|---|---|
| ![Stairs](docs/stairs.jpg) Up the stairs to the balcony. | ![Balcony](docs/balcony.jpg) The yard from the balcony, a drone below. |
| ![From above](docs/from_above.jpg) A kill below the balcony; a bolt comes up at you. | ![Drop](docs/drop.jpg) Off the edge: a 3.2 m drop. |

- **The balcony:** a 24 m deck 3.2 m up along the north wall, on columns, with room to fight underneath it. Rails flank the stairs' head; the rest of its edge is open to drop from (no fall damage; the landing dips the view 5 cm).
- **Ways up:** stairs in the middle (13 steps; they collide as their slope, see below), a 20-degree ramp at the east end, and at the west end stacks of one, two and three 0.8 m blocks against the deck: ledges a jump (5.6 m/s, 0.92 m high) climbs and a walk does not.
- **Drones** hold a height relative to the player's feet, from 2.5 m below to 4.5 m above, and pick a new one after every shot. On the ground they come from above; on the balcony they come from both sides of it. Measured by `tools/fight.py --balcony` (the bot fighting from the balcony): the nearest drone was below the player's feet 32 to 41% of the time, from 2.2 m under to 4.8 m over. They circle a point of open air in front of the player, kept off the walls and out from under the deck, so the balcony never pins them where they cannot be shot.

![The standalone game](docs/player.jpg)

*Its own executable, `breach.exe --frames 300 --screenshot docs/player.png`.*

## Playing

Open `Breach.lproject` in the editor (File > Samples > Breach), press Play, and click the viewport where it says "Click to play" (Escape gives the mouse back; a second Escape stops Play). Or run `lane-out\breach\breach.exe` after `lane request build` in this folder: it takes the mouse when its window comes to the front, no click needed (Escape or Alt+Tab lets go, a click or coming back takes it again, Escape with the mouse free quits).

| Input | Does |
|---|---|
| Mouse | Aim |
| W A S D | Move (slower down the sights) |
| Space | Jump |
| Left button | Fire (full auto) |
| Right button (held) | Aim down the sights |
| R or E | Reload; when dead, play again |
| Q | Flashlight on or off |

Waves get bigger (3, 5, 7, ... drones, at most 8 at once) and the drones tougher and quicker to fire. Health comes back after 4 s without a hit. Score: 100 a drone (+10 a wave), 250 a wave cleared.

## The rifle, measured

These numbers come from the running game through the editor's tools ([tools/feel.py](tools/feel.py), one tick at a time with `play_step` and `game_state`), not from the code:

| | |
|---|---|
| ADS | right button held: 0.01, 0.19, 0.48, 0.78, 0.97, 1.0 at 8, 33, 58, 83, 108, 133 ms (smoothstep over 120 ms). FOV 68.8 to 51.6 degrees; look sensitivity scaled by the ratio of the half-angle tangents (0.71) so the aim crosses the screen at the same rate; walking 0.6x. |
| Rate | 690 rounds a minute: 12 shots in 0.958 s (the cooldown keeps what each step overshoots, so it is exact at 120 Hz). |
| Camera recoil | a 12-shot burst climbs 8.4 degrees; a second after letting go 1.9 of them are left (78% recovered). Each shot climbs 0.6 degrees, 6% more each shot up to the eighth, and drifts right then left by a fixed pattern plus a little noise: learnable. 20% of each kick moves the aim for good; the rest follows a target on a 38/s spring that starts recovering 80 ms after the last shot. |
| Viewmodel kick | the rifle snaps back 3.9 cm and rises 3.9 degrees on its own critically damped spring (24/s), apart from the camera. |
| Spread | the first shot after 0.3 s of rest is tight (0.28 degrees at the hip, 0.01 aimed); full auto blooms 0.3 degrees a shot to 4.4 at the hip, 0.95 aimed; moving adds up to 1.6 (0.4 aimed), the air 3.0. It settles in about a second. |
| Reload | from 1 round: the magazine is in at 1.18 s, done at 1.91 s, 31 rounds (30 + the chambered one). From empty: in at 1.55 s, done at 2.50 s, 30 rounds. A trigger pull on an empty magazine clicks and starts it. |
| Movement | full speed (6.2 m/s) in 0.09 s; walk bob 4.4 cm of head travel; a jump peaks at 0.92 m; a landing from a jump dips the view about 2.5 cm, from the balcony 5 cm, settling in under 0.4 s; stairs and the ramp climb at about 5.4 m/s along the ground and are walked down without leaving them; a 96-pixel flick leaves the rifle 5.8 degrees behind the mouse, back within 0.27 s. |

The red dot is drawn by the HUD at the screen position of the aim direction a kilometre out, and only while that point lies inside the projected glass of the sight, so the dot holds on target while the rifle sways, bobs and kicks around it (a parallax-free sight).

The engine draws the viewmodel with the scene's FOV (it has no viewmodel pass), so the rifle is scaled about the eye by tan(hip/2)/tan(fov/2): projected, that is the same as drawing it at the hip FOV, so it does not grow as the view zooms.

## Mist

![Before](docs/mist_before.jpg)
*Before: the mist as first shipped, idle and at the brightest frame of a burst, captured at real time. The mist barely shows, and a shot barely lights it.*

![After](docs/mist_after.jpg)
*After: the same frames now. The mist's noise drifts across the yard, and each shot lights the air around and ahead of the gun, gone again before the next.*

A low bank of noisy fog lies over the yard (the **Mist** entity: an eng.scene fog volume, a box 32 x 4.4 x 32 m with drifting Perlin-Worley noise, density 0.2, eroded to billows, its edge fading over 35% of the box), over the thin global fog the scene had. The engine's froxel fog scatters every point light in the cluster:
- the **muzzle light**: a scene light, 16 at 13 m, a metre ahead of the muzzle, that the game holds for 75 ms a shot, falling off fast;
- 24 light rows the game owns for the **bolts** (violet) and the **drones' eyes** (dim red, flaring as they charge).

- the **flashlight**: a spot light under the barrel (80, 30 m, a 16-degree cone, shadowed), on from the start; Q switches it.

![Flashlight](docs/flashlight.jpg)
*Standing still in the mist at real time, the flashlight off and on: its beam leaves the barrel and widens into the mist, and lights the barrier ahead.*

A beam that points away from you shows only by light the mist scatters back toward you. Fog that scatters mostly forward (the anisotropy the scene had, 0.5) sends little back, so the scene's fog is now nearly isotropic (0.1). The flashlight adds about 19 points of brightness to the air ahead (49 to 68), and a burst still peaks 95 to 125 points over standing.

An emissive material on its own lights neither the yard nor the fog.

Measured on real frames (`breach.exe --frames 62 --captures 60 DIR --hold primary` against `--hold none`, compared by [tools/glow.py](tools/glow.py): the mean brightness, 0-255, of the air in front of the gun, firing minus idle at the same frame):

| | A shot's peak, mist | Between shots, mist | A shot's peak, no mist | The mist's noise (spread in the box, idle) |
|---|---|---|---|---|
| As first shipped | +12 to +15 over the no-mist peak, smeared over several frames | | +7 to +10 | 32 |
| Now | +100 to +117 | +6 to +18 | +31 to +44 (surfaces lit) | 28, in billows that drift |

Two things made the difference:
- **The mist.** It is four times denser, with more contrast in its noise.
- **The engine's fog history.** It kept 60% of each cell's last value, so a 50 ms flash reached a fraction of its light before it was gone, then trailed. A cell whose light changes sharply now drops its history in proportion, so a flash shows at once and leaves no trail, while the steady glow of the lamps stays smooth. The scene is back at the default history (0.875).

The cost, measured with `breach.exe --walk --frames 600 --gpu-stats` at 2560 x 1440 on an RX 7900 XTX: the fog passes take 0.134 ms a frame (inject 0.093, integrate 0.033, apply 0.008); without the mist, 0.130 ms. The history test costs nothing measurable. The flashlight adds about 0.025 ms (fog injection 0.093 to 0.101 ms; local shadows 0.060 to 0.076 ms, for its shadowed beam).

## Smooth at any frame rate

The game steps at 120 Hz; a 165 Hz display shows a step in some frames and none in others (66 of 240 frames hold none). Each frame the host tells the game where it falls between the last two steps and how far the mouse moved since the last one (eng.game's `Frame`). The game draws the camera, the rifle, the drones, bolts, sparks and tracers between their last two steps, and turns the view by the mouse at once, every frame. [tools/smooth.py](tools/smooth.py) measures it on real frames from the game's own log of its last 240 frames:

| Run (2 s each) | Frame rate | Camera speed vs the steps' (p95 off) | Turn per frame (p95 off) | Rifle's jump in view |
|---|---|---|---|---|
| Editor: walking while turning | 165 Hz | 0.3% | 0 | 1.3 mm |
| Editor: circle-strafing round cover | 165 Hz | 1.5% | 0 | 1.4 mm |
| Editor: pushing into a wall | 165 Hz | 0.4% | 0 | 1.4 mm |
| Editor: jumping | 165 Hz | 0.6% | 0 | 1.3 mm |
| breach.exe `--walk` | 160 Hz | 0.3% | | 1.4 mm |

Before, the frames that held no step stood still, and the editor drew the camera from before its frame's steps but the rifle from after them. The test "a 165 Hz display over 120 Hz steps" replays that frame pattern: the camera's travel varied 62% from frame to frame and the rifle jumped up to 51 mm against the view (the flicker); now it is 0.2% and 1.2 mm, the rifle's walk bob. The same test fails if either comes back.

**The mouse.** `breach.exe` takes the mouse as soon as its window is in front, with no click: the pointer is hidden, confined and held at the window's middle, and look comes from raw mouse input (WM_INPUT: no pointer acceleration, no screen edge). Escape gives it back, and so does Alt+Tab; coming back to the window, or a click after Escape, takes it again, and that click does not fire. In the editor's Play a click in the viewport takes it, since the editor's panels are still in use. Whenever a host doesn't have the mouse it draws "Click to play" over the view (eng.game's `draw_mouse_prompt`, in the hosts, so every first-person game gets it), and the view does not turn until it has the mouse.

## Several players

![A teammate](docs/teammate.jpg)

*A teammate firing, in a test with scripted players.*

Up to 8 play against the drones together, in one run with one score. They can be on one PC or on several.

- **In the editor:** the Players menu in the tool row: how many, who is shown, how bad their connection is, and Open Another Window. While others play, each has a Kick button there; New Join Link makes the links you gave out before stop working.
- **Without it:** `breach.exe --server`, then `breach.exe --join 127.0.0.1:27960` in as many windows as you like. For other PCs, [`--listen network` and the link it prints](../../../eng/player/README.md).

**On a bad connection** you move, jump, reload and fire at once: your client steps your own body and rifle itself, and the server's answers correct it. The rest is the server's, so it shows a round trip later: hit markers, kills, damage to you. Drones and teammates are shown about 40 ms in the past plus half the ping, and shots count where a drone is when the server gets them, so lead a moving drone a little more than you would alone.

- **Down:** a player whose health is gone is back at the start after 5 seconds, as long as someone stands. With everyone down the run is over, and anyone's R or trigger starts it again. Alone, that is the game as it always was.
- **Drones** each go after one player, the nearest when they come in, and look again after every shot or when their player goes down.
- **No friendly fire.** Shots and players pass through each other.

The game is an [eng.game networked game](../../../eng/game/README.md#more-than-one-player): it is made once as a server that only steps, and once for each player, who sees only what packets bring. Alone, both are in one process with the packets in memory, within the step.

| | |
|---|---|
| A command, each step | 8 bytes: move, where the player looks (not how the mouse moved), buttons. The client turns its view at once; the server adds the recoil that stays (`Man.kept`) |
| The player's own part | 158 bytes: their body and rifle exactly as the server has them |
| The state | Alone at most 248 bytes, own part included. The fullest yard there can be (8 players, 32 drones, 32 bolts, 24 shots) is 1,143 of 1,160, so it always fits one packet |
| Events | Shots carry a running number and go out for 100 ms, so a lost packet loses none. Clicks, steps, landings and hurts are counts |
| Made by each client | Sparks, tracers, bullet holes, flashes, markers, sounds. A bolt that is gone with a wall in its way burst there |

## How it is made

| Part | Where | Engine |
|---|---|---|
| The rifle | [src/gun.lane](src/gun.lane) | Plain numbers a fixed step advances: `step_gun` (fire, reload, ADS, recoil springs, bloom), `spread`, `kick_of`, `scatter_dir`. Its tuning is three components (Gun, Recoil, Spread), live-tunable in Play. |
| Rules | [src/rules.lane](src/rules.lane) | The components, `read` from the scene (colliders into an `eng.collision` level with `authoring.add_scene`), and the server's fixed step `advance` for every player: `step_man` (one body on `move_character` and its rifle), hitscan (`collision.raycast` against the level, a ray-sphere SIMD pass against the drones), waves, who the drones are after, health, going down and coming back. |
| Packets | [src/packets.lane](src/packets.lane) | One function for each packet, writing and reading (`eng.net`): `command_fields`, `own_fields`, `state_fields`. |
| What a player sees | [src/view.lane](src/view.lane) | `control` turns the keys and the mouse into a command and the view at once. `after_state` compares a new state with the last and makes what follows: flashes, tracers, sparks, holes, markers, sound cues. `present_*` put the camera, the rifle and the others where the frame falls between the last two states. |
| Drones, bolts, sparks | [src/swarm.lane](src/swarm.lane) | Rows of three `eng.table` tables. SPMD passes steer the drones (keep range and height, circle, keep apart), move them with a `collision.nearest_batch` sphere sweep and slide, fly bolts (a capsule test against the player, a batch sweep against the level) and sparks (gravity, floor bounce), and write the render rows. |
| Presentation | [src/breach.lane](src/breach.lane) | What hosts call. `pose`: the viewmodel in front of the eye, the magazine in a reload, the flash and its light. `draw`: rows for drones (body, trim, an eye that glows hot while charging), bolts, sparks, tracers (a 4 m streak running at 320 m/s from the muzzle) bullet holes and the other players (a body, arms and rifle that follow their aim, and strips that glow blue). `hud`: crosshair from the spread's cone, red dot, hit and kill markers, health, ammo, wave, the damage edge. `inspect`: what tools see, including `look_to_drone`, the mouse pixels that would put the aim on the nearest drone. Sounds via `game.Audio`. |
| Art | [assets/recipes](assets/recipes) | `eng.procgen` built meshes (the yard's floor, walls, pillars, barriers, crates, a container, lamps; the rifle, magazine, muzzle flash; the drone, its trim and eye; a teammate; bolt, spark, tracer, bullet hole) and a `concrete` texture recipe. |
| Sound | [assets/recipes/sfx.lane](assets/recipes/sfx.lane) (measured by `tools/sound_check.py`: about 93 voices in 2 s of firing, loudest peak 0.96) | `eng.synth` recipes. A shot is three played together: `shot_punch` (crack, blast and a falling thump), `shot_mech` (the action's clicks and steel rings) and `shot_tail` (the yard's slap and two echoes, stereo). Also the dry fire, magazine out and in, the bolt, a dry hit tick unlike anything else, a kill chime, impacts, the drones' zap, hurt, footsteps, landing, the wave alarm and death. |
| Level | [scenes/breach.lscene](scenes/breach.lscene) | Made through the editor's tool commands: [tools/yard.py](tools/yard.py) prints them, [tools/editor_pipe.py](tools/editor_pipe.py) runs them on an editor of its own (`--pipe breach`). |

Conventions the scene follows:
- The balcony, stairs, ramp, rails and blocks are under the **Upper** entity, their box colliders on them or on children (the stairs' and the ramp's slopes are turned children).
- The stairs collide as their slope, as most games' stairs do. With a box a step, eng.collision's character climbs them, but walking down at speed it rides each step's edge, whose normal is too steep to stand on, and leaves the stairs like a ski jump: from the top it landed 3 m down the flight ([FEEDBACK.md](FEEDBACK.md)).
- One entity has the **Player** component (where the player starts and faces). **Gun**, **Recoil** and **Spread** sit on entities of their own (under it): an entity holds at most 12 numbers of components.
- **Spawn** entities are where drones come in; **Waves** tunes them.
- The **Viewmodel** entity is posed by the game; its children are found by name: `Magazine`, `Flash`, `Muzzle light` (its intensity is the flash's peak), `Lens` (the sight's centre).
- **Style** entities (kind 0 drone, 1 eye, 2 eye charging, 3 bolt, 4 spark, 5 tracer, 6 bullet hole, 7 drone trim, 8 a teammate, 9 their arms and rifle, 10 what glows on them) are templates the game draws its rows with. They sit out of sight under the floor: a hidden entity gets no GPU mesh.

## Tests

`lane test src` in this folder: 26 tests at lane counts 4, 8, 16 and 64, about two minutes; `--lanes 8` runs one of them. Every Play in them goes through real packets.

- The rifle: ADS eases in over 120 ms and narrows FOV, sensitivity and speed; the rate is exact and recoil climbs then recovers to its kept part; the first shot is tight, sustained fire and movement bloom it, aiming tightens it; a reload is faster with a round chambered, the magazine goes in part way and nothing fires meanwhile.
- The camera's frame and `atan2` agree.
- A yard built in code: a perfect aim clears a wave and the next is bigger; bolts hurt, health comes back after a while, death ends the run and R restarts it; the same inputs give the same digests.
- The ways up, on the balcony's shapes built in code: up the stairs and back down without leaving the ground a single step; up the ramp and down without bouncing off it; a 0.8 m block stops a walk and a jump climbs it, block by block to the balcony; a drop off the edge lands with a cue and a dip that settles, and no damage; drones come over and under a player on the balcony.
- Smoothness: frames of a 165 Hz display over 120 Hz steps give even camera travel and turn and hold the rifle still in view (and the old way fails both); in the steps themselves, standing does not move the feet, sliding along a wall never bounces off it, and a corner holds the player still.
- Several players: a second comes in beside the first, is seen and heard shooting, scores for the team and leaves; no friendly fire; one down comes back after 5 s, both down ends the run and either starts it again; a drone keeps its player until they go down.
- Packets: every shot shows once with six of seven states lost; the fullest yard fits one packet and arrives; 400 packets of random bytes leave everything in range, and so do nonsense commands from every player.
- A bad line: two scripted players, 80 ms away with 5% of packets lost, finish wave 1 together, aiming with what their own screens show.
- Ahead of the server: a scripted player walks, turns, jumps and fires alone, on a poor line and on a terrible one. On all three, moving and firing show in the same step, every shot and footstep is heard once, and at rest both ends have the player in the same place.
- The shipped scene: it configures with every template found, the start is clear, a perfect aim clears two waves, and the posed viewmodel sits in front of the eye.

## Tools

Scripts in [tools](tools) play the game through the editor's pipe, on an editor of their own:
- `fight.py [SECONDS] [--die] [--balcony]`: an agent's game: aims with `look_to_drone`, aims down the sights, fires in bursts, reloads, and screenshots the moments that matter; it reports where the drones were over or under the player. `--die` stops fighting after wave 1 to check death and restart; `--balcony` walks up the stairs and fights from there. 45 s of play takes about 9 s.
- `two_players.py [OUT]`: two players in one editor on a poor connection finish wave 1, then `breach.exe` joins from its own window. Prints each one's ping, loss and delay, and saves both views. About 20 s.
- `feel.py`: the measurements above.
- `smooth.py`: the frame-rate measurements, in the editor (`play_run` with input) and in `breach.exe --walk`. `smooth.py poor` measures the editor on that connection.
- `breach.exe --hold KEYS --frames N --captures K DIR`: real-time frames with a scripted input (here `primary` to fire, `none` to stand), each of the last K saved; `glow.py DIR ...` measures them.
- `breach.exe --gpu-stats`: the player's median GPU time a frame and a pass when it closes (with `--walk --frames N` for a repeatable run; `--scene` for a variant).
- `sound_check.py`: plays in real time in an editor and reads `game_state`'s `sound` (voices started, plays that found no sound, the loudest peak); exits 1 when the game was silent.
- `cursor_check.py`: starts `breach.exe`, clicks, moves the mouse with SendInput and presses Escape, printing Windows' view of the pointer (shown, where, confined). It takes the mouse for a few seconds.
- `yard.py`: the level's commands.

## Build, test, play

```text
lane request build
lane test src
..\..\..\lane-out\editor\editor.exe Breach.lproject
lane-out\breach\breach.exe
```

The `.wav` files are not committed: they are baked from their `.lproc` recipes when the project opens in the editor, or by `procbake` given their names (it bakes the files it is given; it does not expand wildcards):

```powershell
..\..\..\lane-out\procbake\procbake.exe . --build (Get-ChildItem assets\sounds\*.lproc | ForEach-Object { "assets\sounds\" + $_.Name })
```
