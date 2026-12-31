# Disc golf

A course of 18 holes in an oak wood, par 64 and 2.6 km, with a practice range, and one of 18 holes on sea cliffs, par 65 and 2.6 km, with seven discs that fly as real ones do, for one player or up to eight.

After a fresh clone, make what is not in the repository (trees, materials, sounds), here in this folder:

```
lane build
lane-out\course\course.exe bake
lane-out\discgolf\discgolf.exe DiscGolf.lproject
```

or open `DiscGolf.lproject` in the editor and press Play.

## Playing

| | |
|---|---|
| Throw | Hold the left mouse button and pull the mouse back: how far is how hard, a finger's width a toss at one's feet. Pushing it ahead again takes power off, and letting the button go throws. Pushed all the way ahead, letting go only puts the arm down |
| Putt | Within 22 m of the basket with Pebble in the hand. Aim at the chains, hold the left mouse button, pull back, and let the button go. The farther back, the harder: the ring climbs from the ground before the basket up to the chains and over them. It is where the disc will come to at the basket, as large as the disc and green when that is in the chains; it sways, more from farther away and the longer the arm is held back, so a long putt is let go of at the right moment, and the mouse to the sides still moves it. Pushed all the way ahead, letting go only puts the arm down. Gusts are not in it. Any other disc is thrown as always |
| A, D | Tilt the disc: hyzer and anhyzer |
| W, S | Nose down and up |
| Q | Flat again |
| E | Backhand or forehand: the disc spins the other way, and everything it does is mirrored |
| 1 to 8, Up, Down | Another disc: the seven everyone has, in the season those of the bag |
| Shift (held) | Before a throw: fly along the hole. While another throws: stay where you stand |
| Tab (held) | The card; in the season the whole leaderboard |
| Left, Right | The hole before and after: any hole can be played alone |
| Right mouse button | Look closer |
| Space | The guide on and off: how the throw leaves the hand as hard as the arm is drawn (at full power before that), colored by its height from red at the ground over yellow, green and blue. On the course it ends after 24 m (`TOLD` in [src/guide.lane](src/guide.lane)); how far a throw goes and where it bends to is learned on the range, where all of it is drawn, with a ring where the disc comes to rest. Gusts and leaves are not in it |
| M | Opens and closes the map of the whole course: the land from above with every hole, where everyone is, and the holes played in the colors of the card. A click or Escape closes it too. On a controller Back |
| Backspace | The range, and back to the course; the card is kept. On a controller it is in the menu |
| R | This hole again |
| Escape | The menu: go on with a round, a new one, the range, another course, others, feet or meters, quit |

On a controller the right stick is the mouse and the right trigger its left button.

The round, the best at each hole, the best round (each course has its own) and the longest throws on the range are kept in `Saved Games\DiscGolf\scores.txt`. The season has a file of its own beside it. In the editor there is no menu and nothing is kept.

After 15 throws at a hole the disc is picked up. These cost one throw each, and a card says so:

- *Out of bounds*: a disc that comes to rest past the red and white stakes beside the hole. One plays on from a step inside of where it went out. Only where it ends counts, not where it flies.
- *Water*: from where it crossed the pond's shore.
- *Over the edge*, on the sea cliffs: the cliff's face and all that lies at its foot are out of bounds too, inside the stakes or not. From the last safe ground it flew over, also when the sea took it.
- *Brambles*: patches of thorns beside some fairways, that also stop a disc. From beside them.
- *Mandos*: on holes 3, 6, 8 and 13 in the wood, and 11 and 18 on the cliffs, a tree with a sign has to be passed on the side its arrow points to. From the drop zone before it, and a basket hit after missing it does not count. A disc that comes back over the line is good again.
- *Off the land*: again from the same place.

Both maps show the stakes, the brambles and the mandos.

The stream is not a pond: play it as it lies. A disc that stays on a footbridge, or under one, is played from the bridge's nearer end, for nothing. Where a disc lies against a tree one stands a step or a few aside, no nearer to the basket, for nothing. What the chains hold is in. Every hole has its own share of the wind, less in the woods and more on the ridges (`Tee`, Wind).

## Time and weather

Escape, Time and weather. The first player chooses, at any time, and it is the same for all; what was chosen last is there again the next time (a `sky` line in `scores.txt`).

- **Time of day**: morning, midday, late afternoon (the course as it is by itself), dusk or night. **Clock** lets it go by, an hour every five minutes.
- **Night**: the moon and the stars, and light where one needs it. Discs glow in their own colors and shine on the grass about them, the hole's basket has a ring of light, the stakes and mandos glow, two small lamps stand at the tee, and a throw leaves a trail of light. It begins at dusk.
- **Weather**: clear, breezy, fog, rain, storm, or changing: another one every two or three minutes.
- **Time of year**, in the woods: summer, early autumn or autumn, with colored crowns and leaves in the wind. Grass keeps its color.

What it does to a throw:

| | Wind (woods, cliffs) | |
|---|---|---|
| Breezy | x 1.7, x 1.35 | |
| Fog | x 0.35, x 0.4 | A basket 100 m away is hidden; its marker over the picture stays |
| Rain | x 1.25, x 1.15 | Wet: a disc slides about 40% farther on its belly and hops less. About one harder throw in six slips: 1 to 4 degrees off the line and 3 to 12% slower. Tosses and putts do not slip |
| Storm | x 2.4, x 1.7 | Wet, one in four slips, and the wind goes slowly round, up to 50 degrees to each side |

The wind's dial, the guide and the computer's players know the wind as it is now and the wet ground; nobody knows of a slip before it happens. After rain that ends by itself it takes about two minutes to dry.

## Computer opponents

Escape, Computer opponents: four who play the round with you, any of them at once. Moss is safe and steady, Juniper throws all out, Reed bends discs around things and Flint has a short arm but putts well. The camera is with them for their turn (Shift stays with oneself). A click while they are at it hurries them. Who played last is there again the next time; on a round one goes on with, their card starts anew. They think with the guide's flight and then their hand shakes a little: how much, and all else that tells them apart, is in `style_of` ([src/rivals.lane](src/rivals.lane)).

## The season

Escape, Tournament season, for one who plays alone: eight events against 23 rivals, points for every place, and a champion. The next season begins after the last event, with rivals whose hands shake less.

| Event | Course | |
|---|---|---|
| First Leaves | Oak Wood | Holes 1 to 9 |
| Oak Wood Open | Oak Wood | A whole round |
| Edge of the World | Sea Cliffs | All its holes |
| The Long Way Home | Oak Wood | Holes 10 to 18 |
| Midsummer Classic | Oak Wood | Two rounds; the best twelve and ties play the second. Half as many points again |
| Gale Day | Sea Cliffs | 1.8 times the wind |
| The Old Oak | Oak Wood | Two rounds, a cut, 1.4 times the wind. Half as many points again |
| The Last Eight | Oak Wood | Match play, hole against hole, three rounds. The player is always one of the eight |

- *The group.* None to three rivals, as one likes, really throw beside the player. All the others are scored by dice, hole by hole as the player goes on: from par, length, wind, their style and their day. The dice come from a seed that is kept, so quitting and coming back changes nothing, and they are set by how those who really threw did, so both kinds play about alike.
- *The leaderboard.* A short one while playing, with the top, the player's place and who moves up or down; the whole one between the holes and with Tab. A tie for the first place is played off on the last hole.
- *Discs.* Eight more to win (below), by places and feats. A bag of at most eight, one of them a putter, is packed before a round.
- *Wear.* A disc slowly gets less stable with throws, and more so with trunks it meets; the numbers, the guide and the flight are all those of the worn disc. A fully worn one took 372 throws. Every event one finishes lets one worn disc be taken new.
- *Leaving.* What was played is kept after every hole, and it goes on there; a hole that was left before its end is played anew. An event on the other course starts the program again and goes on by itself.

All of it is in `Saved Games\DiscGolf\season.txt`. A file from a newer game, or one that cannot be read to its end, is never written over: then a season can be played, but it is not kept, and the first screen says so. `scores.txt` only gets the best at each hole from a season's round.

## With others

Escape, Play with others:

- **Let friends join from other PCs** opens the game to the network, then **Copy the join link** and send it. Windows may ask whether to allow it. From the internet the link needs your public address in place of the one it has, and the router has to send UDP port 27960 to this PC ([more](../../../eng/player/README.md#several-players)).
- **Let others on this PC join** is for trying it out with a second window.
- **Join a friend** takes the link from the clipboard. Everyone needs the same build of the game.
- **Throws** is in turns, or all at once. In turns the best of the hole before begins at the tee, and then the one farthest from the basket throws; the camera goes with them. One who has not thrown for 45 seconds holds nobody up.

The first player decides on the hole, the range, a new round, the time and the weather. Leaving a friend's game brings back your own as it was.

`discgolf.exe DiscGolf.lproject --server` is a server that nobody plays on, and `--join LINK --name Ann` joins from the command line.

## The courses

Escape, Course: the other one. The game closes and starts again there, as a program has one scene; a round begun alone is kept and goes on when one is back. While others may join it stays where it is, and who joins a game on another course goes there by itself.

### Oak Wood

| Hole | Par | Meters | |
|---|---|---|---|
| 1 First Light | 3 | 85 | Down a meadow |
| 2 The Nave | 3 | 75 | Between two rows of birches |
| 3 Left Elbow | 4 | 184 | Over a rise and left |
| 4 Heron Corner | 3 | 95 | Across the lake, or around it to the right |
| 5 The Pulpit | 3 | 70 | Up to a basket on a mound |
| 6 Twice Over | 5 | 288 | Over the stream and back |
| 7 Long Drop | 3 | 110 | Off the hill, in the wind |
| 8 Right Turn | 4 | 162 | A dogleg in the woods |
| 9 Halfway House | 3 | 90 | Down to the range |
| 10 The Commons | 4 | 202 | Wide open, uphill, all wind |
| 11 Birch Lottery | 3 | 65 | Pick a gap |
| 12 The Island | 3 | 100 | Water all around |
| 13 Old Wood | 5 | 303 | A long S |
| 14 Marbles | 3 | 80 | A basket among boulders |
| 15 Two Roads | 4 | 190 | Straight and tight, or right and wide |
| 16 The Edge | 3 | 119 | Off the high top |
| 17 Last Bank | 3 | 85 | Water behind the basket |
| 18 Homeward | 5 | 295 | Down and home |

### Sea Cliffs

Once around an island, 45 to 70 m over the sea, with few trees and a strong wind from the southwest: behind one along the south coast (4 to 7), across along the east (8 to 10), and against one over the top and the north (11 to 14). Only the 13th and the 15th have no way around the drop.

| Hole | Par | Meters | |
|---|---|---|---|
| 1 First Breath | 3 | 109 | Along the edge, and toward it |
| 2 Cut the Corner | 4 | 195 | Around the cove, or straight across it |
| 3 Land's End | 3 | 103 | 21 m down the headland |
| 4 The Long Stair | 4 | 160 | 24 m up out of the bowl, the sea on the right |
| 5 The Shelf | 3 | 68 | Down to a ledge under the edge: high and soft |
| 6 Rope and Plank | 4 | 172 | Over a gully with a rope bridge, and up to the top |
| 7 Three Walls | 3 | 115 | Three stone walls to skip over, the edge on the right |
| 8 Over the Brow | 4 | 171 | Up to a crest that hides the basket, and down behind it |
| 9 The Bite | 3 | 98 | 41 m of nothing, or around it on the left |
| 10 The Long Watch | 5 | 303 | Inland behind the gorse, or straight on along the edge |
| 11 Into the Teeth | 4 | 172 | Uphill against the wind, to the left of the pine |
| 12 Chapel Door | 3 | 91 | Through the ruined chapel, or around it |
| 13 Gannet's Drop | 3 | 78 | 40 m straight down to a shelf over the sea |
| 14 Bent Pines | 4 | 175 | A lane of pines, out of the wind |
| 15 The Stack | 3 | 81 | To a rock in the sea: the 43 m over the water are for everyone |
| 16 The Wind Behind | 4 | 185 | 20 m up with the wind behind, over an old wall |
| 17 Into Thin Air | 3 | 105 | Off the high top, into the wind |
| 18 Home Light | 5 | 247 | Left of the pine, around the corner and home to the lighthouse |

A lighthouse stands on the headland by the first tee and the last basket, a ruined chapel on the 12th, a rope bridge over the gully on the 6th, and old stone walls on the 7th, 12th and 16th. All of it is solid; a disc on the rope bridge is played as one on a footbridge is.

## The discs

| Disc | Speed / glide / turn / fade | |
|---|---|---|
| Pebble | 2 / 3 / 0 / 1 | Putter: straight, slow, soft in the chains |
| Badger | 4 / 2 / 0 / 3 | Approach: short, and always left at the end |
| Heron | 5 / 5 / -1 / 1 | Midrange: holds the line it is given |
| Willow | 7 / 5 / -3 / 1 | Understable fairway driver: turns over to the right |
| Rowan | 7 / 5 / 0 / 2 | Stable fairway driver: straight, then a little left |
| Comet | 12 / 5 / -1 / 3 | Distance driver: out to the right at full power, and hard back |
| Boar | 12 / 3 / 0 / 4 | Overstable driver: for the wind and hard left bends |

And these are won in the season:

| Disc | Speed / glide / turn / fade | | Won by |
|---|---|---|---|
| Thistle | 3 / 3 / 0 / 2 | A putter that the wind cannot move | Finishing an event |
| Moth | 3 / 6 / -1 / 0 | Floats, and hardly fades | Five holes in a row, none over par |
| Otter | 5 / 5 / -4 / 0 | Bends right and stays there | Four birdies in one round |
| Anvil | 5 / 3 / 0 / 5 | Dives left, whatever you do | A place among the first three |
| Swift | 9 / 6 / -2 / 1 | Glides a long way for its speed | Making the cut |
| Petrel | 10 / 4 / 0 / 4 | Goes under the gale | The first eight on Gale Day |
| Kestrel | 13 / 6 / -1 / 2 | Farther than Comet, if thrown flat | Winning an event |
| Falcon | 14 / 4 / -1 / 3 | The fastest of all, for a full arm | Winning the season, or an ace |

The numbers are the `Disc` component's: change them in the Inspector in Play and throw again.

## How it works

- [src/flight.lane](src/flight.lane): a disc is a spinning wing. Air lifts it, drags it and tips its nose; the spin turns that tip a quarter turn on, into a lean to one side. Turn, fade and the S-curve come out of that, nothing steers. `wing_of` is where a disc's four numbers become coefficients.
- [src/chains.lane](src/chains.lane): the basket's 20 strands, each a row of weights on a line that goes slack but does not stretch, 960 steps a second while a disc is near. The disc is a flat round body that meets each strand at its rim; nothing pulls it in. A putt in the middle stays because the chains are heavier than it is, one at the edge falls out. `NODE_MASS`, `LINKS_RUB` and `GRIP` are what to tune. A throw has chains of its own, on the server; the ones drawn follow the discs as shown.
- [src/basket.lane](src/basket.lane): the pole, the tray and the band, which a disc bounces off.
- [src/play.lane](src/play.lane): the round as the server has it: players, turns, the throw, the ground (skips, slides, rollers), trunks. The wind in a step comes from the scene's wind and the clock alone; the gusts one sees in the grass are not the same ones.
- [src/hand.lane](src/hand.lane): a player's own aim and arm, worked out on their PC, so a slow line never makes aiming slow. [src/packets.lane](src/packets.lane): what goes between the two.
- [src/view.lane](src/view.lane): the camera, the discs, the others, the flight over the hole. [src/around.lane](src/around.lane): wind, birds and the disc's whirr.
- [src/guide.lane](src/guide.lane): the guide, worked out with the throw's own steps, and its colors.
- [src/menu.lane](src/menu.lane) and [src/save.lane](src/save.lane): the menu, and what is kept.
- [src/discgolf.lane](src/discgolf.lane): what the scene has, and what tools see.
- What a disc comes down in matters (`turf_of` in [src/play.lane](src/play.lane)): it skips and slides on mown ground, is caught in knee-high meadow, and moss, the floor of the wood and the longer edge of the fairway are between. Grass also takes speed from a disc that comes in low through it.
- Leaves (`brush_leaves`) drag on a disc, and twigs take a good part of its speed now and then. Where they are comes from the trees' own crowns (`collision.leaves_at`).
- [src/course.lane](src/course.lane): a hole's way over its corners, where one looks along it, and the ponds.
- [src/bounds.lane](src/bounds.lane): the stakes, the brambles and the mandos. [src/penalty.lane](src/penalty.lane): what is shown of them.
- [src/built.lane](src/built.lane): signs, benches, fences and footbridges, which are solid (`Block`, `Bridge`).
- [src/hud.lane](src/hud.lane): what is written over the picture, with the hole's map and the card.
- [src/putt.lane](src/putt.lane): putting.
- [src/rivals.lane](src/rivals.lane): the computer's players.
- [src/golfer.lane](src/golfer.lane): the players as one sees them. The round puts a player from lie to lie; here that becomes somebody who walks there, stands aside for the one who throws, lines up, throws, watches the disc, picks it up and minds how it went (`Mind`, by `Temper`). Each PC works it out for itself, nothing of it is sent, and it never holds a throw up: who is late runs, or is there already if nobody looks. Which motion follows which is the state machine [assets/golfers/golfer.lanim](assets/golfers/golfer.lanim), edited by hand or in the editor.
- [src/season.lane](src/season.lane): the season. Everything in it is in its `Book`, on the player's PC; the server is only told who plays the next hole in what wind. What comes next follows from the book alone (`proceed`). [src/season_events.lane](src/season_events.lane) is the calendar and the points, [src/season_field.lane](src/season_field.lane) the 19 more rivals and the dice, [src/season_board.lane](src/season_board.lane) who leads, [src/season_discs.lane](src/season_discs.lane) the bag and wear, [src/season_save.lane](src/season_save.lane) the file, [src/season_screens.lane](src/season_screens.lane) the screens.
- [src/units.lane](src/units.lane): distances and speeds as they are written, in feet and mph or in meters and m/s. The menu's Distances turns it (a `units` line in `scores.txt`); feet if nothing was chosen. The signs in the scene have both.
- [src/wood.lane](src/wood.lane): the carved wood that the menu, the card and the season's screens are made of. [tools/carve.py](tools/carve.py) paints it (`assets/timber/Board.png`).
- [src/sky.lane](src/sky.lane): the time of day, the weather and the time of year. The server has what was chosen and when; the wind (`sky_wind`, `sky_veer`), the wet (`wet_now`, `sky_turf`) and a slip (`sky_release`) come from that and the step's number, so they are the same on every PC and in a replay.
- [src/sky_light.lane](src/sky_light.lane): what is seen of it. Everything goes out from the light the scene has (`make_scene.py`), which is what clear late afternoons look like. The sun's way is `sun_at`, the exposure `ev_at`, and what each weather adds stands in `show_sky`, a number for each of the five.
- [src/sky_night.lane](src/sky_night.lane): what glows (`glows`, by the material's name) and how much light it gives (`draw_sky`), the trail, rain, rings on ponds and fireflies ([assets/effects](assets/effects)). [tools/night.py](tools/night.py) makes the stars and the lamps. [src/sky_sound.lane](src/sky_sound.lane): rain, thunder, crickets and an owl.
- [src/course_map.lane](src/course_map.lane): the map of the whole course.
- [src/fireworks.lane](src/fireworks.lane): rockets beyond the basket and sparks beside it, for an eagle (7), an ace or three under par (18), whoever threw it, and for beating one's best round (14). Each PC lights its own. `--command "fireworks 18"` shows them.
- [src/courses.lane](src/courses.lane): the courses and the way from one to the other (`Wish.scene` in [eng/game/lobby.lane](../../../eng/game/lobby.lane)); one is in the menu when it is `ready`. A scene's `Course` component says which it is.
- [src/places.lane](src/places.lane): what a course does its own way: ground, air, what a disc bounces off, what moves. Each has a file, `src/at_canyon.lane` and so on, with `tools/course/site_canyon.lane` for its land, `tools/canyon_holes.txt` for its holes and `tools/at_canyon.py` for what stands on it.
- [assets/recipes/sfx.lane](assets/recipes/sfx.lane): the sounds.

For tools, `--command` (and the editor's `game_command`) takes `hole 1`, `disc 4`, `aim -3 2` (degrees to the right and up) `throw 80 10` (percent of power, degrees of hyzer), `wait 5` (seconds), `pick 2` (a line of the menu) and `season 0` (the season's first screen; other numbers press its buttons, see [src/season_screens.lane](src/season_screens.lane)). Each waits for the one before, and a throw for one's turn. At once: `time 5` (1 morning to 5 night), `clock 1` (the hours go by), `weather 4` (1 clear, 2 breezy, 3 fog, 4 rain, 5 storm, 6 changing) and `autumn 3` (1 summer to 3 autumn).

## The land

[tools/holes.txt](tools/holes.txt) is the course: every hole's tee, corners and basket, its width, wind, name and bounds, and the ponds, mandos, brambles, fences, footbridges, mounds, trees and boulders. After a change to it:

```
lane-out\course\course.exe land
python tools/make_scene.py
```

The first takes a few seconds: it makes the engine's "Oak wood", 1024 m a side, levels and mows the holes, lets clover, tired grass, worn paths and a longer edge into what is mown (`vary`), digs the ponds, and writes `Course.lterrain`, its tiles and `scenes/light.lscene`, and it paints the picture the maps are drawn on (`maps/course.png`; `course picture` paints only that). The second writes the models and `scenes/course.lscene`, and sets the light and the air: a low late sun, haze with sunbeams, mist in the hollows and light bounced off the ground (`env.update` in [tools/make_scene.py](tools/make_scene.py); it runs in a second, then start the game again). It also builds the wooden tees, signs, benches, fences and bridges and paints the signs with each hole's map ([tools/timber.py](tools/timber.py), into `assets/timber`; it needs Pillow and the font Rockwell Bold). Both write over what was changed by hand in those files.

The sea cliffs are made the same way from [tools/cliffs_holes.txt](tools/cliffs_holes.txt), into files whose names begin with `cliffs`:

```
lane-out\course\course.exe land cliffs
python tools/make_scene.py cliffs
```

What grows there, the cliffs' shape, and the sea around it are in [tools/course/sites.lane](tools/course/sites.lane) (`dress_cliffs`, `sink_edges`, `pour_sea`, and `stack` and `gully`, which its holes ask for); the lighthouse, the chapel, the rope bridge and the walls are in [tools/landmarks.py](tools/landmarks.py); `course make cliffs` also bakes plants and materials that are new.

The golfers, eight for the seats and Moss, Juniper, Reed and Flint, are made too:

```
python tools/golfers.py bodies
python tools/make_scene.py
python tools/make_scene.py cliffs
```

[tools/golfer_bodies.py](tools/golfer_bodies.py) makes the bodies and their clothes (`LOOKS` says who wears what), [tools/golfer_moves.py](tools/golfer_moves.py) the motions, each from a few poses set by hand. Without `bodies` only the motions are written (`assets/golfers/moves.glb`), and then the scenes can stay as they are.

In a course's holes file `thing NAME x,z yaw` and `span NAME x,z x,z ...` ask for something built there: `put` in `tools/at_*.py` gets them, with the ground's heights, in `spots`.

## Not there yet

- Golfers' fingers do not move, and nobody shows a caddie's cart, an umbrella or rain clothes. A golfer walks around trees one at a time, not by a planned way.
- The menu's own keys are the mouse, the arrows and E; a name can only be typed on a keyboard.
