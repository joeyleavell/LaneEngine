# Disc golf

A practice range and the first hole (par 3, 85 m, downhill) of a course in an oak wood, with four discs that fly as real ones do. The other seventeen holes are to come.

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
| 1 to 4, Tab | Another disc |
| Right mouse button | Look closer |
| Space | The guide line on and off: a straight throw in still air, as hard as the arm is drawn |
| M | The range or hole 1 |
| R | Start over |

On a controller the right stick is the mouse and the right trigger its left button.

## The discs

| Disc | Speed / glide / turn / fade | |
|---|---|---|
| Pebble | 2 / 3 / 0 / 1 | Putter: straight, slow, soft in the chains |
| Heron | 5 / 5 / -1 / 1 | Midrange: holds the line it is given |
| Willow | 7 / 5 / -3 / 1 | Understable fairway driver: turns over to the right |
| Comet | 12 / 5 / -1 / 3 | Distance driver: out to the right, and hard back |

The numbers are the `Disc` component's: change them in the Inspector in Play and throw again.

## How it works

- [src/flight.lane](src/flight.lane): a disc is a spinning wing. Air lifts it, drags it and tips its nose; the spin turns that tip a quarter turn on, into a lean to one side. Turn, fade and the S-curve come out of that, nothing steers. `wing_of` is where a disc's four numbers become coefficients.
- [src/basket.lane](src/basket.lane): chains slow a disc, most at the pole, and pull it in. A hard putt at the edge goes through; one that hits the tray, band or pole bounces off.
- [src/discgolf.lane](src/discgolf.lane): the throw, the ground (skips, slides, rollers), trunks, the round and the camera. The wind in a step comes from the scene's wind and the clock alone, so replays hold; the gusts one sees in the grass are not the same ones.
- [src/hud.lane](src/hud.lane): what is written over the picture.
- [assets/recipes/sfx.lane](assets/recipes/sfx.lane): the sounds.

For tools, `--command` (and the editor's `game_command`) takes `hole 1`, `disc 4`, `aim -3 2` (degrees to the right and up) and `throw 80 10` (percent of power, degrees of hyzer).

## The land

[tools/course](tools/course/main.lane) makes it: the engine's "Oak wood", 1024 m a side, with strips graded and mown for the range and the hole (`STRIPS`). `course find` looks for places that suit a hole, `course make` writes `Course.lterrain`, its tiles and `scenes/light.lscene`, and then `python tools/make_scene.py` writes the models and `scenes/course.lscene`. Both write over what was changed by hand in those files.

## Not there yet

- Leaves do not stop a disc, only trunks do.
- The wind blows the same among the trees as in the open.
- Nothing is out of bounds, and a round is one hole long.
