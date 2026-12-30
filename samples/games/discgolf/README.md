# Disc golf

A course of 18 holes in an oak wood, par 64 and 2.6 km, and a practice range, with seven discs that fly as real ones do. It starts on hole 1.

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
| Throw | Hold the left mouse button, pull the mouse back (how far is how hard), and flick it ahead. A flick to the side goes off line. Letting the button go instead puts the arm down |
| A, D | Tilt the disc: hyzer and anhyzer |
| W, S | Nose down and up |
| Q | Flat again |
| E | Backhand or forehand: the disc spins the other way, and everything it does is mirrored |
| 1 to 7, Up, Down | Another disc |
| Tab (held) | The card |
| Left, Right | The hole before and after: any hole can be played alone |
| Right mouse button | Look closer |
| Space | The guide line on and off: a straight throw in still air, as hard as the arm is drawn |
| M | The range, and back to the course; the card is kept |
| R | This hole again |

On a controller the right stick is the mouse and the right trigger its left button.

A disc in a pond, or off the land, costs one throw; from a pond one plays on where it crossed the shore. The stream is not a pond: play it as it lies. Every hole has its own share of the wind, less in the woods and more on the ridges (`Tee`, Wind).

## The course

| Hole | Par | Meters | |
|---|---|---|---|
| 1 First Light | 3 | 85 | Down a meadow |
| 2 The Nave | 3 | 75 | A tunnel of oaks |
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

## The discs

| Disc | Speed / glide / turn / fade | |
|---|---|---|
| Pebble | 2 / 3 / 0 / 1 | Putter: straight, slow, soft in the chains |
| Badger | 4 / 2 / 0 / 3 | Approach: short, and always left at the end |
| Heron | 5 / 5 / -1 / 1 | Midrange: holds the line it is given |
| Willow | 7 / 5 / -3 / 1 | Understable fairway driver: turns over to the right |
| Rowan | 7 / 5 / 0 / 2 | Stable fairway driver: straight, then a little left |
| Comet | 12 / 5 / -1 / 3 | Distance driver: out to the right, and hard back |
| Boar | 12 / 3 / 0 / 4 | Overstable driver: for the wind and hard left bends |

The numbers are the `Disc` component's: change them in the Inspector in Play and throw again.

## How it works

- [src/flight.lane](src/flight.lane): a disc is a spinning wing. Air lifts it, drags it and tips its nose; the spin turns that tip a quarter turn on, into a lean to one side. Turn, fade and the S-curve come out of that, nothing steers. `wing_of` is where a disc's four numbers become coefficients.
- [src/basket.lane](src/basket.lane): chains slow a disc, most at the pole, and pull it in. A hard putt at the edge goes through; one that hits the tray, band or pole bounces off.
- [src/discgolf.lane](src/discgolf.lane): the throw, the ground (skips, slides, rollers), trunks, the round and the camera. The wind in a step comes from the scene's wind and the clock alone, so replays hold; the gusts one sees in the grass are not the same ones.
- Leaves (`brush_leaves`) drag on a disc, and twigs take a good part of its speed now and then. Where they are comes from the trees' own crowns (`collision.leaves_at`).
- [src/course.lane](src/course.lane): a hole's way over its corners, where one looks along it, and the ponds.
- [src/hud.lane](src/hud.lane): what is written over the picture, with the hole's map and the card.
- [assets/recipes/sfx.lane](assets/recipes/sfx.lane): the sounds.

For tools, `--command` (and the editor's `game_command`) takes `hole 1`, `disc 4`, `aim -3 2` (degrees to the right and up) and `throw 80 10` (percent of power, degrees of hyzer).

## The land

[tools/holes.txt](tools/holes.txt) is the course: every hole's tee, corners and basket, its width, wind and name, and the ponds, mounds, trees and boulders. After a change to it:

```
lane-out\course\course.exe land
python tools/make_scene.py
```

The first takes a few seconds: it makes the engine's "Oak wood", 1024 m a side, levels and mows the holes, digs the ponds, and writes `Course.lterrain`, its tiles and `scenes/light.lscene`. The second writes the models and `scenes/course.lscene`. Both write over what was changed by hand in those files.

## Not there yet

- There is no out of bounds beside the holes.
- A round is not saved when the game is closed.
