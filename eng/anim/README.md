# eng.anim

Skeletal animation: skeletons, clips, what a character plays and its crossfades. The renderer
animates the characters it draws [on the GPU](../render/README.md#skinned-meshes), from this
module's tables and a `Sample` a character. The sampler here gives the same poses on the CPU, for
code that needs a joint's place and for the tests that hold the GPU to it. Plain functions on
plain data. No GPU, no scene, no allocation while running.

```lane
var lib = anim.make(&arena, { .. });                         // tables for everything loaded
let model = anim.add_model(&lib, &source);                   // a file's skeleton, skins and clips
anim.add_clips(&lib, model, &walk_source);                   // another file's clips, fitted to it
var p = anim.Playback{ .. };
anim.play(&p, anim.clip_of(&lib, anim.find_clip(&lib, model, "Walk")), 0.0);
...
anim.advance(&p, dt);                                  // once per fixed step
anim.play(&p, run, 0.25);                                    // crossfade over a quarter of a second
...
render.pose(&r, &lib, model, skin, &p);                      // drawn: the GPU does the rest

anim.pose_models(&lib, model, plays, samples, work, joints);  // or here: joint transforms, in the model's space
let box = anim.palette(&lib, skin, joints, rows);            // 3x4 matrices to skin with, and where the mesh is
```

| File | |
|---|---|
| `types.lane` | the records, and `Source`: one file's, as views |
| `math.lane` | 3x4 matrices, packed quaternions |
| `library.lane` | `Library`: everything loaded, in shared tables; names |
| `playback.lane` | `Playback`: what a character plays |
| `mix.lane` | `Mix`: layers of clips by weight; its `Row`s, and `mixed_pose`, the GPU's and the CPU's |
| `space.lane` | `Space`: clips on a line or a plane, and the weights at a point between them |
| `parts.lane` | which part of the body a joint's name means, in the words of several tools |
| `fit.lane` | a clip for another skeleton: other proportions, names, axes, rest pose |
| `graph.lane` | `Graph`, `Machine`: a state machine, the character that is in it, `step`, `mix_of`, `pack_machine` |
| `told.lane` | `step_told`'s `Told`: the events a step passed, how far its clips carried the character |
| `graph_file.lane` | `read_graph`: the `.lanim` file |
| `goal.lane` | `Goal`, `apply_goals`: a finished pose bent so that a foot, a hand or a head gets somewhere, the GPU's and the CPU's |
| `limb.lane` | the `.lanim`'s `"ik"`: which goals, eased from frame to frame |
| `additive.lane` | clips to add (`additive`), and masks |
| `pose.lane` | `sample_of`; `pose_models`, `palette` (the CPU's) |
| `joint.lane` | `joint_job`, `pose_joints`: single joints on the CPU, a lane each, sampling only the joints above them |

## Data

A `Source` is views into a loaded [`.lasset`](../asset/README.md). `add_model` copies it into the
`Library`, whose tables are shared so one pass can sample characters playing different clips:

| Table | Element | |
|---|---|---|
| `joints` | `Joint`, 64 B | parent (always an earlier joint, or `NONE`), name, rest translation, rotation, scale |
| `skins` | `Skin`, 64 B | a range of `skin_joints`, and the matrix from the model's space back to the mesh's |
| `skin_joints` | `SkinJoint`, 80 B | inverse bind matrix, joint index, and a sphere around every vertex the joint moves (in the joint's space) |
| `clips` | `Clip`, 32 B | name, duration, frames, frames per second, first track; one track per joint |
| `tracks` | `Track`, 24 B | the first key and the key count of the rotation, translation and scale channels |
| `rotations` | `u32x2` | unit quaternions, snorm16 x 4, neighbours on the same side (no sign test when sampling) |
| `vectors` | `f32x3` | translations and scales |

- **Clips are resampled** to a fixed rate at import (30 per second; the rate is adjusted so the
  last frame falls on the clip's end). Sampling a joint is two loads and a blend, with no key
  search, whatever interpolation the source used. A step key becomes a ramp one frame long.
- **A channel has 0, 1 or `frames` keys.** 1: constant. 0: the clip does not animate it (it is
  constant and equal to the source skeleton's rest), so the *target's* rest is used. That is how a
  walk made for one character keeps another's bone lengths.
- **A mesh's space.** A skinned vertex is `to_mesh * model[joint] * inverse_bind * v`, blended by
  weight. `to_mesh` undoes the instance's own transform, so a skinned mesh is an ordinary object
  with an ordinary transform, and without animation it draws in its bind pose.

## Clips from other files

Mixamo's "without skin" files hold a skeleton and a clip and no mesh. `add_clips` fits a file's clips
to a model and adds them; `borrow_clip` does the same from one loaded model to another, the first
time it is asked for, so a clip file is loaded once and played by every character. A walk made for one
plays on another that is shorter in the leg, has other names for its bones, turns them about other
axes or rests with its arms down (`fit.lane`):

- **Which joint is which** (`parts.lane`): by name, ignoring any namespace (`mixamorig:Hips` matches
  `Hips`), then by the part of the body: `LeftForeArm`, `lowerarm_l`, `Bip01 L Forearm`, `forearm.L`
  and `J_Bip_L_LowerArm` are one. Spines and necks of different lengths go from bottom to top. A joint
  without a counterpart stays at rest. `find_joint` knows the same words, so one `.lanim`'s masks and
  limbs, and a gun on `RightHand`, serve all characters.
- **Turns.** A joint turns from its rest as its counterpart does from its own, in the model's space.
  Arms and legs are first laid the way the other's rest has them: an A-pose takes a T-pose's clip. A
  file whose rest is a pose of its clip is seen by that, and if its bones have this skeleton's
  axes its rotations are taken as they are.
- **Lengths** are this skeleton's. **The hips** go as far as the legs are long, so a clip that travels
  takes this character's strides.
- **Feet** come down where the other's do, by the same ratio: where the legs are not simply a scaled
  copy, hips and knees are bent to that. A foot that stands still in the clip stands still here.

What comes out is a clip like any other, so **playing it costs nothing more** (1,000 characters,
own / fitted clip: 0.033 / 0.035 ms for skeletons, 0.066 / 0.066 for skinning). Fitting takes about a
millisecond a clip, once: 1.0 ms for a one-second walk and 3.3 ms for a dance on 22 joints from
52. A state machine's clips are fitted when it is bound; one that a component or a game names, when
it is first shown. Keys are made only for what differs, 8 bytes a joint and frame: the same skeleton, and one
half the size, share all rotations. `fit_of(&lib, clip)` says how many joints matched, the size, and
whether knees were bent.

What it does not do: hands that touch something (each other, a gun, a table) turn as the clip's do
and miss by the difference in the arms, which is what the `"ik"`'s [hands](#limbs-feet-on-the-ground-a-hand-on-a-gun-a-look) are for;
characters of another size need their speeds divided by `Fit.scale` before a blend by speed, or
their feet slide (Parade does); bodies that are not a person's are matched by name only and scaled by
their extent; and bones named without meaning (`Bone.012`) match only a file that names them so.

## Playback

`Playback` is a small value (clip, time, the clip it fades from and its time, the fade, speed,
flags, both durations). It holds no pointers and steps without the library, so a game keeps it in
its own state: snapshots, replays and digests get it for free. Equal steps give equal bits: sampling uses
no transcendental functions, and Lane's floats are the same on every target.

A crossfade blends local transforms, not matrices: translation and scale linearly, rotation by
nlerp along the shorter arc. Both clips keep playing during it. Starting a third clip during a
fade fades from the one that was coming in.

## Mixes

A `Playback` is one clip and a fade. A character that plays more shows a `Mix`: layers, each an
average of clips by weight.

```lane
var m = anim.Mix{ .. };
anim.add_layer(&m, { .. });                                 // the body
anim.add_space(&m, &moves, clips, &w, phase, 1.0);          // idle, walk, run (below)
anim.add_layer(&m, { mask = arms, weight = k, .. });        // over it, only the arms
anim.add_part(&m, reload.id, seconds, 1.0);
anim.add_layer(&m, { base = aim_ahead.id, .. });            // added to both
anim.add_part(&m, aim_up.id, 0.0, up);
scene.set_mix(w, e, &m);                                    // or rows_of and pose_samples, here
```

- **A layer** goes over the ones before it, by its `weight` times its mask's for the joint. A
  layer's parts count by their share of its sum. Up to 8 layers and 48 parts.
- **An added layer** (`base`: a clip) adds what its clips change from the first frame of `base`: aiming
  up from aiming ahead, a hit, leaning. Its parts are not scaled up: two that add up to 0.3 add
  0.3 of the change. The change is worked out once a pair of clips (`additive`) and kept in the
  library as a clip, so blending it costs no more than any other. It is in each joint's own space: an
  aim added to a leaning spine leans too.
- **A mask** is a weight a joint (`add_mask`: joints with all below them; `scene.find_mask` by name).
- **A mix is not state.** It is made anew to show a character, from the few numbers a game keeps
  (a phase, a time, a weight), which is what is saved, replayed and sent.

**How it is sampled.** A mix becomes a 32-byte `Row` a clip, flat: a crossfade of two blends is one
layer with the products of the weights, not a tree. `mixed_pose` walks them for a joint, and the pose
kernel and the sampler here call the same function. A character with a `Playback` has no rows and
takes the path it always did. Costs: [samples/character](../render/README.md#skinned-meshes).

## Blend spaces

```lane
let (moves, ok) = anim.make_space(points[..]);     // up to 16: a clip, and its place
let w = anim.weights_at(&moves, f32x2(speed, 0.0));                    // each step
phase = anim.next_phase(phase, dt, anim.duration_at(&moves, clips, &w), true);
```

- **One dimension or two**: places on a line (speed), or on a plane (speed ahead and to the side). A
  plane is cut into Delaunay triangles when it is made, so at most three clips show, whatever the
  number of points, and the weights never jump. Outside, the nearest place on the edge counts.
- **In step.** One phase, 0 to 1, for all of it: each clip is at that fraction of itself, and the
  whole lasts what the weights make of the clips' durations. Walks and runs must put the same foot
  down at the same fraction. A `still` point (idle) does not count in that time, or a slow walk would
  be slower than its feet.

## State machines

What a character plays, decided by a file: states (a clip or a blend space), the transitions between
them with their conditions and fades, in up to four layers (the body, arms over it, an aim added to
both). The game sets named values and steps; it names no clip and no state.

```lane
// configure: the scene has loaded the file (scene.find_rig), or anim.read_graph
s.speed = anim.value_of(rig, "speed");                 // by name, once (NONE: there is none)
anim.begin(rig, &s.machine);
// step
anim.set(&s.machine, s.speed, speed);
anim.set_flag(&s.machine, s.grounded, on_ground);
anim.fire(&s.machine, s.jump);                         // a trigger: true for one step
anim.step(rig, &s.machine, dt);
// shown: `back` seconds before the last step, for frames between steps
anim.mix_of(rig, &s.machine, back, &mix);              // (scene.set_machine does this)
```

```json
{
  "version": 1,
  "values": {
    "speed": { "start": 0, "min": 0, "max": 4, "smooth": 0.1 },
    "grounded": true,
    "wave": "trigger"
  },
  "masks": { "arms": { "Spine1": 1 } },
  "layers": [
    { "name": "Body", "start": "Move",
      "states": {
        "Move": { "blend": "speed", "points": [
          { "clip": "idle", "at": 0, "still": true }, { "clip": "walk", "at": 1.45 }, { "clip": "run", "at": 3.2 } ] },
        "Fall": { "clip": "fall" }
      },
      "transitions": [
        { "from": "Move", "to": "Fall", "when": "!grounded", "fade": 0.2 },
        { "from": "Fall", "to": "Move", "when": "grounded", "fade": 0.1 }
      ] },
    { "name": "Arms", "mask": "arms", "start": "None",
      "states": { "None": {}, "Wave": { "clip": "wave", "loop": false } },
      "transitions": [
        { "from": "None", "to": "Wave", "when": "wave", "fade": 0.2 },
        { "from": "Wave", "to": "None", "when": "remaining < 0.3", "fade": 0.3 }
      ] }
  ]
}
```

- **The whole format** is at the top of [graph_file.lane](graph_file.lane); a file that uses all of it is
  [Parade's](../../samples/games/parade/assets/figure.lanim).
- **Conditions** compare values, and what the state is doing: `time` and `remaining` (seconds), `phase`
  (0 to 1), `done`; with `!`, `&&` and `||`. A layer's transitions are tried in the file's order, once
  a step, and the first that holds is taken. One without `when` is taken at once.
- **Fades** may be interrupted: up to four states of a layer show at a time, and the oldest goes when a
  fifth comes. `keep_phase` goes on in step with the state it leaves.
- **Errors** name the line, the column and the place: `42:33: layer "Body", transition 6: there is no
  state "Landd" (states: Move, Jump, Fall, Land)`. An unknown member is an error too. A clip or a bone
  that the character does not have is not: the file may be for several (`scene.machine_notes` says
  which are missing, and the editor shows it).
- **A `Machine` is state:** 468 bytes with no pointers, the same for the same values and steps. It can
  be copied, hashed and put back. `pack_machine` writes what a restored one needs, in 32-bit words
  (140 to 200 bytes for Parade's file), and `unpack_machine` refuses what does not fit the graph.
- **A reload** keeps where every machine is, though states and values have moved in the file, unless
  the layers changed: then it begins again.
- **Nothing is allocated** by `step` or `mix_of`. Sizes are fixed: 32 values, 4 layers, 64 states, 128
  transitions, 64 clips, 32 events at 128 places.
- **A ragdoll** goes over all layers: see [joints held from outside](#joints-held-from-outside).

### Events, and moving by the clip

The file also says what happens in a clip, and which states move the character:

```json
"Strike": { "clip": "strike", "loop": false, "root_motion": true }
...
"events": {
  "walk":   [ { "event": "step", "at": 0 }, { "event": "step", "at": 0.5 } ],
  "strike": [ { "event": "hit", "seconds": 0.36 } ]
}
```

`step_told` is `step` that says what happened in it:

```lane
var told = anim.Told{ .. };
anim.step_told(rig, &s.machine, dt, &told);
if (anim.count_of(&told, s.hit) > 0) { land_strike(s); }      // s.hit = anim.event_of(rig, "hit")
position += velocity * dt * (1.0 - told.driven) + rotate(facing, told.travel.move);
facing = facing * told.travel.turn;
```

- **Each event is told once,** by the step that passes it, whatever the step's length: through loops,
  backwards, and several times when a step is longer than the clip. `ago` says how long before the
  step's end. Sixteen fit in a step; `missed` counts the rest.
- **Who tells:** the state a layer is in, not the ones it is fading from, in a layer whose weight is
  not 0. Of a blend, the clip that shows most, so walk and run do not both put the same foot down.
- **`at` or `seconds`:** `at` goes with the clip whatever its length, 0 to 1. The end (1) of a clip that
  does not loop is told by the step that gets there.
- **`driven`** is how much of the motion is the clips', 0 to 1, following the fade in and out of a
  state with `root_motion`; the rest is the game's. The move goes through the game's own collision.
  Only a layer that is the whole pose, without a mask or `add`, can have such states.
- **It is no state.** A client that takes a step again is told the same again: a sound or a spark should
  be counted in the game's state and made when it is shown, as Parade's are.

### Limbs: feet on the ground, a hand on a gun, a look

After the layers, the pose can be bent to the world. The file names what (up to 8 limbs, taken in
its order, so a hand can hold what a turned chest moved):

```json
"ik": {
  "Feet": { "feet": ["LeftFoot", "RightFoot"], "hips": "Hips", "reach": 0.45, "weight": "grounded" },
  "Look": { "look": "Head", "with": { "Neck": 0.35 }, "limit": 75, "not_in": ["Reload"] },
  "Hold": { "hand": "LeftHand", "to": "Grip", "weight": "aim", "not_in": ["Reload"] }
}
```

- **Feet** stand on what is under them, up to `reach` metres up or down (0.5), the sole along the
  slope while the foot is near the ground. The hips sink so that the lower foot reaches.
  [`scene.set_seat`](../scene/README.md#animators) sits a standing character down on anything: the hips
  go to that height and the feet out before them.
- **A hand** goes to an entity named `to`: one of the character's own first (a grip on the gun that is
  on the other hand's bone), then one in the scene that no other character carries; or where the game
  says. `"turn": true` takes its rotation too.
- **A look** turns a head to an entity or a point, never more than `limit` degrees (70) from ahead. Something behind turns it to the nearer side at that height, not over the top.
  `with` gives other bones a share of the turn.
- **`weight`** is 0 to 1 or a value; **`not_in`** lists states in which the limb lets go. Weights and
  places are eased, so a limb never snaps.

Knees bend ahead and elbows down and back; the model faces +z. Games call
[`scene.settle_limbs`](../scene/README.md#animators), which finds the ground and the entities. It is how
a frame looks, not game state: nothing of it is packed or replayed.

**The GPU does the bending.** A limb becomes one or a few `Goal`s that go with the pose, and the pose
shader calls `apply_goals` on the finished joints. For 1,000 characters of 23 joints the goals add 0.015
to 0.05 ms there (1 to 6 each). On the CPU the same function takes 0.8 to 4.5 ms, and it would need
every joint posed (1.6 ms) and every palette made and sent (3.1 ms) for characters the GPU poses in
0.04 (`samples/character --goals`). The CPU works out only the ankles, for the rays, and joints a game asks for
(`bent_joint`); tests hold the two to the same answer. `render.bend_pose` takes goals of your own.

## Root motion

A clip that ends somewhere else than it starts moves the hips away from the character, and back
when it loops. `in_place(l, clip)` gives the clip without that: a second clip with the same keys but
for the hips', made the first time it is asked for. `clip_of` that one has what was taken out, its
`motion`: a key a frame, the way over the ground and the turn about y. `advance_moving` is `advance`
that also says how far the clips took the character in the step, through loops, backwards and in
fades; the character is moved by it:

```lane
let by = anim.advance_moving(&s.body, clips[..], dt);   // clips: the ClipRefs it may be playing
position += rotate(facing, by.move) * scale;
facing = facing * by.turn;
```

The joint it goes by is the first from the root that carries half the skeleton or more and ends more
than a twentieth of the skeleton's size, or 5 degrees, from where it starts. Turning is taken out
only of clips that turn: a sway of the hips stays in the pose. Heights always stay in it. A clip
that does not travel is its own `in_place` and moves nothing. The GPU knows nothing of this: it
plays one clip or the other.

## Joints held from outside

What is not a clip, such as a [ragdoll](../ragdoll/README.md), holds joints by rows ([held.lane](held.lane)):
a joint, the rotation it has in the model's space, by which weight, and for one that `moves` its place too. The
walk down the skeleton puts a row in when it gets to its joint, so what hangs below follows, and a joint with
no row above keeps its bone's length at every weight. The GPU does it in the same pass as the clips; `pose_held`
is the same on the CPU, and a test compares them. At most 48 rows a character.

- A row that adds (`moves = HELD_ADDED`) holds nothing: its turn and shift are changes in the joint's own space, over
  whatever the clips and layers make of it. For what is worked out as it happens and has no clip: lips from
  speech, a blink, a glance.
- `scene.set_held(w, e, rows)` gives an entity its rows until the next call; none lets it go.
- Limbs ([IK](#limbs-feet-on-the-ground-a-hand-on-a-gun-a-look)) come after the rows. A character whose topmost joint is moved has none: it is not
  standing where its feet would look for the ground.

## Many characters

The GPU takes a character a lane, whatever its rig. On the CPU `pose_models` samples characters that share a rig a gang at a time: a lane per character, the
joints in order. Every lane does the same work whatever its clip or time, so there is nothing to
branch on. One character gives the same bits as many (tested), but costs what
a gang does: a crowd of different rigs is several times slower than one of copies.

## Bounds

A blended vertex is a weighted average of where each of its joints would put it. Each of those
points is inside that joint's sphere, moved by the joint. So the box around the moved spheres of a
skin's joints contains every vertex, in every pose, with no per-vertex work. It is looser than a
tight box by about a limb's thickness.

## Not here

Morph targets. Ragdolls are [eng.ragdoll](../ragdoll/README.md)'s.
