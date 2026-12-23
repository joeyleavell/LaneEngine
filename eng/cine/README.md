# eng.cine

Cutscenes: cameras on splines, cuts and blends, and what happens when. A camera is a pure function of time, so a cutscene looks the same at every frame rate, can be scrubbed to any second, and can be skipped.

```lane
var why = str.builder(&arena, 256);
if (!cine.read_cine(&scratch, text, c, &why)) { ... }      // c: *cine.Cine, from a .lcine file
let camera = cine.camera_at(c, seconds, stands);           // where, which way, fov, focus, f-stop, exposure
let n = cine.cues_in(c, before, seconds, cues[..]);        // what begins between two moments
if (cine.cut_between(c, before, seconds)) { cuts += 1; }   // View.cuts: the renderer's history goes
```

It only computes: it draws nothing and moves nobody. A game turns `Camera` into its `game.View` and acts on the cues itself ([eng.game](../game/README.md#menus-controllers-and-cutscenes)).

## Files

A `.lcine` is JSON; [file.lane](file.lane) starts with every member. A shot has a rail (`points`, and `looks` or something to `look` at), its length, and curves for the rest:

```json
{ "version": 1, "shots": [
    { "name": "Down to the bridge", "seconds": 8, "points": [[0, 40, 90], [12, 31, 60], [20, 12, 22]], "look": "Tower", "ease": [0, 2.5], "fov": 38 },
    { "name": "Her face", "seconds": 3, "blend": 1.5, "points": [[1, 1.6, 2]], "in": "Maud", "look": "Maud/Head", "focus": "Maud/Head", "f_stop": 2, "shake": [0.15, 0.005, 1],
      "cues": [ { "at": 0.4, "do": "say", "who": "maud", "what": "He was fifty-three yesterday." } ] }
] }
```

- **What is wrong is said with its place:** `12:21: shot "Her face": "poinst" is not a member`.
- **Names** (`in`, `look`, `focus`) are the file's own list, `Cine.names`. Each frame the game says where each stands now (`Stand`: a place and a turn), so shots follow what moves. What a name means is the game's choice.
- **Cues** are words: `at`, `do`, `who`, `what`, `value`, `seconds`. To skip a cutscene, take all that are left (`cues_in(c, now, cine.ALL, ...)`) and do them at once.

## How it moves

- **Even speed.** The rail is a centripetal Catmull-Rom spline measured along its length: equal times are equal distances, over the points too. Points may be as far apart as you like. `ease` gives seconds to speed up and slow down; `go` replaces both with a curve.
- **Curves** pass through their keys and never overshoot them.
- **Framing.** `frame` puts what is looked at anywhere in the picture ([0.5, 0.2]: half way to the right edge, a little up).
- **Blends** ([camera.lane](camera.lane)). `begin_blend` takes the last two cameras of what was shown and the next two of what comes. The difference in place, turn and lens then dies away, starting with the speed it had: nothing jumps in position, direction or speed. The same call goes from a game's own camera into a cutscene and back.
- **A hand.** `hold(camera, { degrees = 0.15, metres = 0.005, .. }, seconds)` is smooth noise, the same at every frame rate.

The tests measure these: speed within 0.6 % of even at 60, 75, 144 and 165 frames a second, no kink at the points, and no jump at either end of a blend.

## In the editor

Window > Cutscene puts a bar at the foot of the viewport: pick a `.lcine` of the project, drag the time, play it, or let go of the camera (the camera button) and see every shot's rail and what the camera sees from outside. The file is read again when it changes, so a shot is tuned while it stands still; a mistake in it is told with its place and the last good version stays. A name is taken for an entity (`Maud`) or its bone (`Maud/Head`); names the scene lacks are listed. Only the camera is shown: words, music and light moods are the game's.

Tools do the same with `preview_cutscene` and then `screenshot`.
