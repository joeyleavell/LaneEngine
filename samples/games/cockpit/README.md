# Cockpit

A jet to fly from its cockpit, in a headset or on a monitor: the player tilts with it, and the cockpit stands still around them. It flies up a valley of a 16 x 16 km mountain land with about 800,000 trees and rocks. It starts on a runway south of the valley; hitting the ground starts it again. Trees don't stop it.

Open `Cockpit.lproject` in the editor once: it bakes the land's materials, trees and rocks (290 MB) and the sounds from the `.lproc` files. Then build and fly, here in this folder:

```
lane build --target cockpit
lane-out\cockpit\cockpit.exe Cockpit.lproject --vr
```

- **In a headset:** sit, look straight ahead and press both sticks to take the seat. Close your right hand (grip) at the stick to hold it, then move the hand: sideways rolls, back pulls. The left hand holds the throttle on the left console the same way: forward is more, and it stays where you let go. The left thumbstick is the rudder and steers the nose wheel, A is the brakes. The gear's handle is on the left wall before the throttle: close the left hand on it and move it up or down; X and Y move the throttle too. An empty hand flips the panels' switches: push one over with the fingertip, or point at it and pull the trigger; hold the trigger on a knob and turn your hand.
- **On a monitor** (without `--vr`): A and D roll, W and S push and pull, E and Q more and less throttle, the left and right arrows the rudder and the nose wheel, the down and up arrows the gear, Space the brakes, the right mouse button drops a bomb, Shift locks the next target, the mouse presses the screens' buttons and flips the panels' switches (a knob turns while you hold and move it), holding its left button anywhere else and moving it looks around, Tab brings the view back ahead or down to the screens and up again, R starts again. The keys 1, 2 and 3 start on the runway, on the way down to it, and in the valley.

## How it flies

[src/flight.lane](src/flight.lane) knows nothing of the game: a rigid body, with the forces and moments of a light single-engined fighter.

- **Wing:** lift grows with the angle of attack until the flow leaves it (20 to 35 degrees); past that it is a flat plate, mostly drag. Lift costs drag, and so does nearing the speed of sound.
- **Engine:** takes seconds to follow the lever, weakens in thin air, and lights its afterburner over 85% throttle.
- **Fuel** ([src/fuel.lane](src/fuel.lane)): 3000 kg when full, about half an hour at full power without the afterburner and ten minutes with it. The jet gets lighter as it burns, and the engine goes out when it is gone. Standing on the runway or its apron for three seconds starts filling the tank, 50 seconds from empty, as it hangs the bombs on again; an engine that went out has to be started then. How full each start is stands in its `Start` component.
- **Flight computer:** the stick asks for G and for a rate of roll, within the most G, least G and angle of attack of the `Jet` component. Let go, the jet keeps its path. It turns the jet with surfaces that are only as strong as the air over them, so a jet that is too slow does not answer: its nose falls until it is fast enough.

Mass, fuel and how fast it burns, thrust, limits and rate of roll are the `Jet` component's. Wind and hovering are not there yet.

## The switches

[src/switches.lane](src/switches.lane). All of them move; these do something:

| Switch | What it does |
|---|---|
| MASTER ARM | Safe, no bomb falls, and the HUD says `SAFE` beside their number. The runway and approach starts have it safe, the valley armed |
| FUEL, PUMP | Off, the engine goes out |
| IGN, APU, CRANK | The engine lights by itself while it turns fast enough and IGN is on: in the air the wind turns it, on the ground switch the APU on and press CRANK |
| BATT, GEN 1, GEN 2 | The HUD, screens, radar and warnings need the battery, or a generator while the engine runs |
| RADAR, ALT | The radar, and the height over the ground on the HUD |
| SCREENS | The knob dims the screens |
| WARN, DIM | Silences the warning that sounds, until its cause is gone; dims the HUD |

A red guard opens first; closed again, it puts its switch back. A start sets all switches as they were at first and leaves the knobs. Where the switches are comes from the scene: entities under the jet named after their kind and label (`Toggle PUMP`), which `tools/make_cockpit.py` places from `tools/panels.py`.

## The sounds

[src/sounds.lane](src/sounds.lane) plays them from the jet's state, frame by frame; the recipes that make them are in [assets/recipes/sfx.lane](assets/recipes/sfx.lane), baked from `assets/sounds/*.lproc`. How loud each loop is stands in `mix`.

- **Always there:** the engine's roar and whine, which follow its power, the afterburner, the air over the canopy, which grows with speed and with the gear out, the shaking near the stall, the wheels on the ground.
- **Once:** the gear's pump and locks, tires at touchdown, a bomb let go and where it hits, a radar lock, the switches and buttons, fuel under a fifth, a crash. The gear's pump also runs, softer, while the tank is filled.
- **Warnings**, the most pressing one at a time: rising whoops when the path meets the land within 3.5 seconds (not with the gear down), a fast warble from 20 degrees angle of attack, two slow notes when sinking low and slow with the wheels up.

## The radio and the music

[src/radio.lane](src/radio.lane) says when who speaks. `M`, or `RDO` on the `WAR` screen, is your call, about what it can only be about then: on the runway a clearance to take off, on a mission the bearing to its target and the nearest enemy jet in turn, near the field a clearance to land, else the way home. Unasked come the tower (off the ground, gear down on the way in, a wave-off with the gear up, a crash), Overlord (a mission's orders, its end, posts won and lost, an enemy jet within 14 km, little fuel) and, in a scenario, the other jet. One line sounds at a time, the music steps back for it, and without power the radio is dead.

The lines are in [voices/lines.txt](voices/lines.txt). [tools/make_voices.py](tools/make_voices.py) has them said on this PC by invented voices, puts them on the air ([tools/radio.py](tools/radio.py): a narrow band, pressed flat, noise, the key's clicks) and packs them into `assets/voice`. **They are for private use:** the voice model, Higgs Audio v3, is licensed for research and non-commercial use only. A game that is sold needs them made anew with another.

The score is one piece in four layers that play in step ([tools/score](tools/score/main.lane) writes it: `lane build --target score`, then `lane-out\score\score.exe assets\music`, half a minute). [src/music.lane](src/music.lane) brings them up and down: calm on the ground, the drive in the air, drums and brass near the front, an enemy jet or the target, the horns' tune after a takeoff, in battle and when a mission is done. `MUS` on the `ENG` screen turns it off and on.

## The HUD

[src/glass.lane](src/glass.lane): a glass on the dash whose picture is infinitely far away (`render.surface`), so the horizon line lies on the horizon and the circle with wings, the flight path marker, on the spot the jet flies to, wherever the head is. The small cross is the nose. Rungs are 5 degrees apart, dashed under the horizon. The marker is crossed out when the path is outside the glass.

Left: speed (indicated, knots), `M` Mach, `G`, `A` angle of attack, `T` throttle in percent, with `AB` when the afterburner burns. Right: height over the sea and, up to 1500 m, `R` over the ground, both in feet; `F` the fuel in pounds, with `LOW` under a fifth and `FILL` while it is filled up.

## Gear and runway

[src/gear.lane](src/gear.lane): three wheels on springs, with grip, rolling drag and brakes on the main ones. The flaps go out with the gear: more lift and a good deal of drag, so that 160 knots are enough. On its wheels the stick only lifts the nose. The gear takes two seconds, does not come up under a jet that stands, and breaks (a crash) at more than 7 m/s down. `GEAR` on the HUD means down; `NO GEAR` blinks when the jet is low, slow and sinking without it.

- **Take off:** full throttle, pull at about 130 knots, gear up.
- **Land:** gear down, about 160 knots, the flight path marker on the two white blocks. The four lights left of the runway show two white and two red on the right path; more white is too high, more red too low. Pull a little over the start of the runway, throttle back, then the brakes. Standing still on the paving for three seconds hangs the bombs on again.

The runway, 1342 m long, lies on land that was levelled with the editor's terrain tools. Its model, the lights and the places to start from (entities with a Start component, in the order of the keys) come from `tools/make_scene.py`; `src/gear.lane` has the same sizes.

## Bombs and targets

[src/bombs.lane](src/bombs.lane): six unguided 227 kg bombs under the wings. Pull the trigger while your hand holds the stick; each pull drops one. They weigh on the jet until they are gone.

The HUD draws a line down from the flight path marker to a circle on the spot where the next bomb would hit the ground. With only the line in sight the spot is under the glass: dive, and it comes up. The mark is the bomb's own fall run ahead, so it is right for the way the jet moves now. It looks at the ground only, so a tree in the way takes the bomb first. `B` on the HUD is what is left, and `S` the seconds until the last one hits.

Four sites stand along the road up the valley: trucks, fuel tanks and a store, a radar, a hangar. Once the radar has found them they are the blue squares on `MAP`, with how many are left. Any entity with a Target component is one ("Destroyed within" is how near a bomb has to hit). R brings bombs and targets back; a crash brings back the bombs only.

## The war

`lane-out\cockpit\cockpit.exe Cockpit.lproject --scene scenes\wide.lscene --vr` flies in it: [src/war.lane](src/war.lane), on the 65 x 65 km land ([The land](#the-land) says what its first start takes). Two sides hold a road of 33 km that follows a river down from the airfield, round a bend and south along a wide valley between high mountains. Seven posts stand along it, each a yard with a store, fuel tanks, and a radar or a hangar. Smoke stands over the front, and a strip without trees along the road shows it from the air. The road up to the front is ours, from there on it is theirs.

- **Strength**, 0 to 100 each, is what the two sides have at the front. Fighting uses it up, and the more so the stronger the other is. The stronger side pushes, at most 8 m/s, slowly within 400 m of a post. A post that the front goes past changes hands.
- **Convoys** of five lorries bring 13 strength from the second post behind each side's front, at 14 m/s. When three lorries of one are gone, the rest turn back. A post with buildings gone sends the next one later.
- **Guns**, four of each side, stand 900 m behind the front and move with it. One of theirs that is hit costs them 6 strength, as a building does, and another comes after five minutes.

The left screen starts on `WAR`: the road with the front, both sides' strength (ours is green) and three missions. `SEL` goes from one to the next, `TAKE` takes it, or gives it up. A diamond on the HUD and a ring on the map show where it is, with the kilometers under it.

- **Stop convoy:** three lorries, before it gets to the front.
- **Bomb post:** two buildings of the nearest of their posts.
- **Bomb guns:** two of the guns.

Then land: standing on the paving for two seconds counts it, and brings us 5 strength. The war goes on whether the jet flies or not. R, the number keys and a crash bring back the jet only, and what was destroyed stays so; when the front has reached either end, R begins another war, and `NEW` on the `WAR` screen, pressed twice, does at any time.

The war is saved every 15 seconds ([src/kept.lane](src/kept.lane)) in `Saved Games\Cockpit\war.txt`, and the next start goes on from there: the front, strengths, convoys, guns, the mission and what was destroyed. The jet begins at its start. The editor neither reads nor writes it, and a war laid out anew starts afresh.

Two pairs of their jets ([src/planes.lane](src/planes.lane)) patrol to and fro across the road, 4.5 and 9 km behind their side of the front, and move with it. They only fly: nobody shoots yet, nothing hits them, and they do not mind you. `tools/raider.py` is their model.

The War component of the scene has where the front starts, both strengths and how often convoys leave. [tools/lay_war.py](tools/lay_war.py) laid out the road, the posts and the airfield; it wants the land's heights, so run it only to lay them out anew or after changing the land's shape, and `tools/make_scene.py` after it.

## Two players

Two can fly, a jet each, in the paint they picked ([The liveries](#the-liveries)). The `DUO` page is behind the `WAR` button: press it twice.

- `HOST` opens your game to other PCs, then `LINK` puts the link for your friend on the clipboard. Over the internet your router has to pass UDP port 27960 on to your PC. `PC` opens it on this PC only.
- `JOIN` takes the link your friend sent from the clipboard. `LEAVE` goes back to your own game.
- `SEL` picks a scenario, `FLY` begins it for both, `END` stops it. After one is over, `FLY` begins it again with the places changed, and `SEL` goes back to the list.

To try it with two windows on one PC, press `PC` in the first and start the second with `--join 127.0.0.1:27960 --name Bob`. `--server` runs a game nobody sits in.

| Scenario | What to do | Alone |
| --- | --- | --- |
| Fingertip, Trail, Spread, Follow me | Keep your place beside or behind the leader; the score is the share of the time you were in it | a robot leads |
| Join up | Get to the leader's wing from 5 km away and stay 5 seconds | a robot leads |
| Dual takeoff | Roll and lift off together and stay close to 1000 ft | a robot flies beside you |
| Pair landing | Touch down side by side at one time | |
| Best landing | Soft, in the middle, at the marks | yes |
| Valley race, Low race | 14 gates over the road; a missed one costs 5 seconds | against the clock |
| Bomb contest | Six bombs each on one mark | yes |
| Pair strike | Hit five of the enemy's targets together: what one's radar finds, both see | yes |
| Hide and seek | One hides behind the mountains, the other has to hold a radar lock for 4 seconds | a robot hides |
| Tag | Keep the other before your nose, within 1 km, for 10 seconds in all | a robot flees |

The races and the pair strike are only in the scene with the war. The HUD says how it goes under everything else, and a diamond marks what to fly to. In a formation it says which way your place is, in meters: `R5 UP2 FWD12`.

How it works ([src/wing.lane](src/wing.lane), [src/duo.lane](src/duo.lane)): each PC flies its own jet and sends where it is, 24 bytes a step, so flying never waits for the network. The server passes that on and has the war, the hits and the scenarios. The other jet is shown where it must be by now, from its speed and its turn. The two cannot collide.

The host's war is the one both fly in, and the one that is saved. For tools: `--command "fly FINGERTIP"`, `--command "page 0 5"`, `--command "paint KITES"`.

## The radar

[src/radar.lane](src/radar.lane): a beam sweeps 60 degrees to each side in a second and a half and finds the targets within its range that no land hides (trees do not hide them). The green picture is what the land sends back, painted as the beam goes by; behind a hill it stays black. A target that is not seen again leaves the page after five seconds.

The B button on the right controller, Shift, or `LCK` on the page locks the nearest target; each press goes on to the next one farther away, and after the last there is no lock. The locked one has a box on the HUD, or a line from the nose toward it while it is off the glass, with its distance in kilometers (`L`), and a ring on `RDR` and `MAP`. A lock is lost after two seconds without sight of the target.

Jets are red arrowheads that point the way they fly. `AIR` leaves only them on the page and to lock; a locked one's height and how fast you close on it stand in the page's lower corners.

## The screens

[src/screens.lane](src/screens.lane): three on the dash, each with five buttons over it and five under it. The upper ones choose its page, the lower ones belong to the page. Press them with a finger, or point at one with an empty hand and pull the trigger; the name of the button you are at lights up.

- `ATT`: attitude, heading, speed, height and climb.
- `MAP`: the land from above, the way the jet points up. `RNG` steps through 2, 4, 8, 16 and 32 km to the outer ring. `TER` paints land as high as the jet red, and land less than 150 m under it amber.
- `RDR`: what the radar sees, ahead is up. `RNG` steps through 4, 8 and 16 km, `LCK` locks the next target, `AIR` leaves only the jets.
- `ENG`: throttle and engine (the mark is where the afterburner lights), G with the most and least so far (`CLR` clears them), the fuel, how fast it burns and how many minutes that leaves. `PNT` opens the jet's paint.
- `WAR`: the front and the missions ([The war](#the-war)). Pressed again it is `DUO`: a second player and the scenarios ([Two players](#two-players)).

The map's picture is made once, from the land as it is when the game starts. The screens are redrawn in turn, one a frame.

## The liveries

`PNT` on the `ENG` page shows the jet's paint: a picture, its name and its squadron. `PREV` and `NEXT` step through the twelve and paint the jet at once, `BACK` goes back to `ENG`. The one picked is kept in `Saved Games\Cockpit\jet.txt` and is there at the next start; the editor neither reads nor writes it. Two players see each other's. Until a player has picked one, the host has `GRANITE` and the second player, or a robot, `DUNE` (`HARBOR` if the other has that).

[src/liveries.lane](src/liveries.lane): a livery is a number, from 0. `dress(c, w, root, livery)` puts one on any jet of the scene, from `pose`; each jet has its own. The squadrons and marks are made up, and new ones should be too.

They are painted by [tools/make_liveries.py](tools/make_liveries.py) (Blender again, about two minutes for all) into `assets/liveries`, one picture of 2048 x 2048 each. [tools/schemes.py](tools/schemes.py) has the schemes, each a function of where a point is on the jet in metres, so a stripe or an edge of camouflage goes on from the wing to the hull. [tools/paint.py](tools/paint.py) lays the model's painted parts out on the picture when `make_cockpit.py` runs, whatever their shape. After a change to the jet's outside, run all three:

```
python tools\make_cockpit.py
python tools\make_liveries.py
python tools\make_scene.py
```

For a new one: a line at the end of `tools/livery_names.py`, its function in `schemes.py`, and its name and the count in `src/liveries.lane`. `make_liveries.py --draft DIR NAME` paints only that one, with a large picture of it from four sides. All of them are loaded at the start (about 6 MB each on the graphics card), so that changing one does not make the picture wait.

## How the seat works

[src/cockpit.lane](src/cockpit.lane): `game.sit` each step remembers how the player sits, `game.seat_room` gives `View.room` for the jet as it is drawn between two steps, and the same with the jet at rest gives the hands in the cockpit's own space, where flying does not move them.

The hands close when you squeeze the grip. A hand that holds the stick or the throttle is drawn on it, wherever your own is.

## The model

The jet, its cockpit and the hands (`assets/jet.glb`) are a script, [tools/make_cockpit.py](tools/make_cockpit.py), that runs Blender without a window (`BLENDER` says where it is). [tools/panels.py](tools/panels.py) has what is on each switch panel, and draws the labels. [tools/make_scene.py](tools/make_scene.py) makes the other meshes and the scene, with an entity for each part of the model. After a change, here:

```
python tools\make_cockpit.py
python tools\make_scene.py
```

The second overwrites changes made to the scene in the editor. The places of the stick, the throttle, the gear's handle and the screens' buttons are also in `src/`, as the top of the script says. There is no glass in the canopy of your own jet; the others' have it (`Bubble`). From outside it is much like an F/A-18.

## The land

[Alps.lterrain](Alps.lterrain): the "Alpine peaks" landscape over 16 x 16 tiles with a sample every 4 m, with the ground and trees of the "Alpine forest" place. Trees stand further apart and are larger than in a land to walk in, so that one land holds them all (at most a million plants). The first start shapes the land, which takes about half a minute; later ones read it from `.cache`. It is loaded whole, and past its edge is only haze.

[Wide Alps.lterrain](Wide%20Alps.lterrain) is of the same kind over 64 x 64 tiles, 65 x 65 km, with higher mountains, gullies in their steep faces (the "Crags" slider), a layered rock on them and slabs of it that stand out (the plants "outcrops", which face downhill), of which only the part around the jet is in memory ([Large lands](../../../eng/terrain/README.md#large-lands)). Its first start takes about 3 minutes and 1.4 GB in `.cache`, later ones seconds. The war's road, yards and runway are its `ways`. Around the asphalt they mow the grass; the rough field beyond has weeds and scrub (the plants `field_weeds` and `field_scrub`, from `assets/plants`) and no trees.

Agents fly it without a headset: `play_step`'s `headset` and `eye` ([tools/mcp](../../../tools/mcp/README.md#playing-the-game)). From the resting eyes the stick's grip is at `[0, -0.53, -0.36]`, and the throttle's at `[-0.33, -0.53, -0.10 - 0.22 * throttle]`.
