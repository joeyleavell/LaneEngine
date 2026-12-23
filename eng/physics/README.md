# eng.physics

Rigid bodies: spheres, capsules, boxes and convex hulls that fall, stack, slide, roll, sleep and bounce, on
top of an [eng.collision](../collision/README.md) level. One fixed step, no allocation after
`make`, and the same bits at every lane count and thread count.

```lane
var w = physics.make(&arena, { bodies = 4096, gravity = physics.EARTH, .. });
physics.bind_level(&w, &arena, &level);              // its triangles and shapes are the ground
let crate = physics.add_body(&w, {
    shape = physics.box(f32x3(0.5)), position = at, density = 600.0, friction = 0.6, .. });
physics.push(&w, crate, impulse, point);             // kg m/s, at once
physics.step(&w, 1.0 / 60.0);
let es = physics.events(&w);                         // what began and stopped touching
let h = physics.cast(&w, eye, dir * 50.0, collision.ray_shape(), mask, physics.NO_BODY);
```

A game with a scene does not start here but at [the scene's bodies](#scenes-and-games).

| | |
|---|---|
| Kinds (`Motion`) | `dynamic`; `kinematic`: goes where `move_to` or its velocity takes it and pushes; `fixed` |
| Shapes | `sphere(r)`, `capsule(half, r)` along Y, `box(half)`, `hull(w, k)`: see [Hulls](#hulls). The level adds triangles |
| Mass | from `density` and the shape, or `mass` in kg |
| Material | `friction` (a pair uses the geometric mean), `restitution` (the larger) |
| Moving them | `push`, `push_centre`, `twist` (impulses); `add_force`, `add_torque` (one step long); `set_velocity`, `set_spin`, `place`, `move_to`, `wake` |
| Layers | `layers` is what a body is, `mask` what it touches; both must want the other |
| Sensors | `sensor = true`: events, no push |
| Joints | `add_joint` with `point`, `hinge`, `rod` or `rope`: see [Joints](#joints) |
| Events | `events(w)`: `begin` with point, normal and speed; `end`. In a fixed order, valid until the next step |
| Queries | `cast` (a ray or a moving shape, the first body), `overlap` (all bodies in a shape). The level's own queries are eng.collision's |
| Characters | [character.lane](character.lane): `walk` is eng.collision's controller among bodies too: it stands on them, rides them, pushes them with at most `strength` newtons and weighs on them |
| State | `save`, `restore` (goes on bit for bit), `digest` |

A handle (`Body`) is a slot and a generation: one of a removed body is refused.

## Scenes and games

An entity with a collider and a [rigid body](../scene/README.md#rigid-bodies) is a body; with a
collider alone it is the level. [stage/stage.lane](stage/stage.lane) goes between the two:

```lane
stage.build(&s.stage, w, game.physics_options(s.support));   // configure: the level and the bodies
stage.step(&s.stage, gameplay.DT);                           // step
stage.pose(&s.stage, w, s.alpha);                            // pose: between the last two steps
let crate = stage.body_of(&s.stage, entity);                 // for push, velocities, events
let hinge = stage.joint_of(&s.stage, door_hinge);            // for its motor, limits, angle, force
```

`s.stage.world` is the `World`, and a body's or hit's `owner` its entity's slot. `move_entity`
takes a kinematic entity along, `place_entity` puts one somewhere, and `mark` and `go_back`
start over without the scene. A game's order in a step:
kinematic bodies, characters (`walk`), pushes, `stage.step`, events.
`game.Support` ([eng/game/support.lane](../game/support.lane)) is what the host lends: worker
threads and the models that mesh colliders need.

**Characters that fall.** An entity with a [Ragdoll](../scene/README.md#ragdolls) has a doll in the stage
([stage/doll.lane](stage/doll.lane), on [eng.ragdoll](../ragdoll/README.md)):

```lane
let d = stage.doll_of(&s.stage, entity);
stage.figure_of(&s.stage, d, rig, &machine, dt, was_at, was_turned, &before);   // its pose a step ago
stage.figure_of(&s.stage, d, rig, &machine, 0.0, at, turned, &now);             // and now
stage.let_fall(&s.stage, d, &before, &now, dt);
stage.hit_doll(&s.stage, d, &now, impulse, point);                              // kg m/s
let l = stage.lying(&s.stage, d);                                               // later: where, which way up
stage.get_up(&s.stage, d, feet, facing, 0.45);                                  // fades into the clips
```

`stage.flinch` lets only an arm, a leg or the upper body go; while it lasts the game calls `stage.follow`
each step. Characters a game copies get a doll each with `add_doll` and `bind_doll`, for which
`Options.characters` leaves room (and `falling`: how many can be down at once). `stage.pose` draws them all.

A project without a game needs none of it: its bodies move in Play and in the player by
themselves ([eng/game/bodies.lane](../game/bodies.lane)).
[Tumble](../../samples/games/tumble/README.md) is a game with all of it.

## Hulls

```lane
var h: collision.Hull = undefined;
let ok = collision.make_hull(points, &h);           // false: they are flat, or too few
let k = physics.add_hull(&w, &h);                   // once a form, for any number of bodies
let rock = physics.add_body(&w, {
    shape = physics.hull(&w, k), position = at, .. });  // where its centre of mass goes
```

- **A body's place is its hull's centre of mass**, along its principal axes: `h.centre` and
  `h.turn` say where that is among the points. The stage does this for entities.
- At most 32 corners, 64 faces and 96 edges; of a model with more, what sticks out most.
  `Desc.hulls` is how many forms there is room for.
- In a scene, a collider's shape `hull` is made of its entity's meshes and those under it; copies
  of a model at one size share a form. Without a body it is the level's, as triangles.
- `save` does not hold the forms: `restore` needs a world with the same ones added.
- [hulls.lane](hulls.lane): a pair is one at a time, with the lanes along its faces, edges and
  points. Pairs far apart are put aside 8 at a time by the axis that parted them before.

## Terrain

A level's [terrain](../terrain/README.md) (`collision.set_ground`; a scene's own by itself) is
ground for bodies of every shape, holes included. Nothing is built or kept for it: the triangles
under a body are read from the heights, and an edge between two sticks out or not by the cell
across it, so a box slides over flat land without catching.

- **Sculpting it wakes what is on it.** Each step looks at the terrain's revisions and wakes the
  bodies on a tile (256 x 256 samples) that changed. A game that digs often says where with
  `ground_changed(w, lo, hi)` instead: only bodies there wake.
- **It pushes up, never down**, when a crowd presses a body so far in that its centre is behind a
  triangle: which side is out is not guessed, as it has to be for a mesh. Only a centre deeper than
  half the body's inner radius counts as under the ground, as in a cave.
- One friction for all of it (`ground_friction`), whatever its layers look like.

## Water

Bodies float, drift and sink in [eng.water](../water/README.md)'s lakes and rivers
([float.lane](float.lane)). A scene's own water works by itself; without a scene:

```lane
physics.bind_water(&w, &rivers);                     // bodies wake when it is built again
let part = physics.in_water(&w, crate);              // 0 to 1, as of its last step: for a splash
```

- **Lift** is the weight of the water displaced, at the middle of what is under the surface: a crate lies as
  deep as its `density` says, turns over when it is top-heavy, and a raft goes down under a load.
  Boxes, hulls and spheres are cut by the surface exactly, capsules within a few percent.
- **Drag** is against the speed through the water, by the sides the body shows: a river takes
  a log along, and a long one goes ahead easier than sideways. Half of the displaced water moves with
  the body, so light things do not shoot out.
- `BodyDesc.lift` and `water_drag` are factors on the two (1). `lift = 0`: it sinks.
- **Large bodies** (more than 0.75 m from centre to corner) ask for the water at five places and
  take the plane and the eddy through them; smaller ones ask at their centre.
- It works in any density: a cube of half the water's floats on an edge, as real ones do.
- **What it costs**, 4,000 bodies afloat and awake on a lake, all apart, on a PC 17% busy with
  other programs (`collision_bench float`; 23 December 2026):

| | water, a body, 1 thread | whole step, 1 thread | whole step, 12 threads |
|---|---:|---:|---:|
| Boxes | 280 ns | 1.4 ms | 0.3 to 0.4 ms |
| Spheres | 145 ns | 0.8 ms | 0.2 ms |
| Capsules | 170 ns | 1.0 ms | 0.3 ms |

## Joints

```lane
var d = physics.hinge(door, frame, at, f32x3(0.0, 1.0, 0.0));   // frame: NO_BODY is the world
d.low = -1.7;                                                   // radians from this pose
d.high = 1.7;
let j = physics.add_joint(&w, d);
physics.set_motor(&w, j, 2.0, 50.0);                            // rad/s, at most 50 N m
if (physics.joint_force(&w, j) > 5000.0) { physics.remove_joint(&w, j); }   // it breaks
```

| | |
|---|---|
| `point` | A point of one stays on a point of the other. `swing` limits how far the axle leans, `low` and `high` the twist about it: a ragdoll's shoulder |
| `hinge` | And they turn about the axle only, within `low` and `high`, with a motor. A motor of speed 0 is a brake |
| `rod`, `rope` | Two points keep their distance, or get no farther apart |
| Read | `joint_position` (the angle, or the distance), `joint_force` (newtons) |

- **A point joint can hold a pose:** `drive(w, j, to, rate, torque)` turns one body to a rotation in the
  other with at most that torque; `rate` 0 brakes only. The limits count from the pose the bodies are
  in, or from the one `JointDesc.turned` names.
- **Bodies of one `group`** (a character's parts) leave alone those named in `avoid`, by bit.
- **No push is faster than bodies go:** `push`, `twist` and the like stop at 500 m/s and 47 rad/s, which is as fast
  as a step's joints can follow.
- The two bodies leave each other alone unless `collide` is set. One that is removed takes its joints
  with it, and touching one wakes what hangs on it.
- A joint takes a colour from the contacts' colouring and is solved in blocks of 8 of its kind ahead
  of its colour's contacts, so joints run on the same threads and give the same bits
  ([joints.lane](joints.lane), [joint_solve.lane](joint_solve.lane)).
- Heavy things on light chains hold: 500 to 1 is tested. A joint under a load it cannot carry
  gives, up to centimetres, and comes back.
- `Desc.joints` is the room for them; `stats.joints_lost` counts those that found none.

## How a step goes

| Stage | What | File |
|---|---|---|
| pairs | Each body has a box fattened by a margin and its motion. One that left its box looks for new pairs in a hash grid; the rest keep theirs | [contacts.lane](contacts.lane), [grid.lane](grid.lane) |
| narrow | Every near pair's manifold: a normal, up to 4 points and their depths. One kernel for each two kinds of shape, a gang at a time | [manifold.lane](manifold.lane) |
| ground | The level's triangles near each body, met 8 at a time and merged into at most 4 patches a body. An edge inside a flat floor does not catch | [ground.lane](ground.lane), [level.lane](level.lane) |
| water | Lift, drag and carried water of each body that is in some, once a step | [float.lane](float.lane) |
| solve | 4 substeps (`substeps`; 2 are enough at 120 Hz): gravity, contacts, positions, contacts again without the push out of depth | [solve.lane](solve.lane) |
| finish | New poses. A body that went more than half its own half width sweeps a ball against the level and what is fixed, and stops there | [bodies.lane](bodies.lane) |
| sleep | Every 8 steps: a group of touching bodies that has been still for half a second leaves every list until something touches it | [sleep.lane](sleep.lane) |

- **The solver** is small substeps with soft contacts, after Erin Catto's
  [Solver2D](https://box2d.org/posts/2024/02/solver2d/), warm started. Two things are different.
  Contacts are rigid within 5 mm and springs only when deeper, so stacks do not sink and sway.
  And before its points one after another, a face takes its load evenly over all of them:
  without that, solving a box's corners in turn twists a tall stack.
- **Lanes.** Contacts are coloured so that no two of one colour share a moving body, and packed
  8 to a block. A block is one set of AVX2 instructions.
- **Threads** take blocks of a colour, and chunks of bodies or pairs, from a counter
  ([jobs.lane](jobs.lane)). Under 256 awake bodies a step stays on one thread.
- **Deterministic by construction**: no two threads write what a third reads within a stage,
  sums over lanes are in a fixed order, and whatever finds things in parallel (pairs, events,
  colours) is sorted before it is used. Tests compare digests at lane counts 4, 8, 16 and 64;
  the interpreter, development, `--opt` and `--release` builds agree, and so do 1 and 12 threads.
- **Threads have to be given**: `use_pool(w, pool, threads)`, one a physical core. With two on a
  core the median is about the same and one step in twenty takes 15 to 30 ms, because Windows
  takes a worker away in the middle of a colour and the rest wait.

## Against Jolt Physics

[tools/bench/collision](../../tools/bench/collision/README.md#dynamics) runs one scenario file
through both: Jolt 5.7.0, Release, AVX2, as its own `PerformanceTest` sets it up, and eng.physics
built with `--release`. The same bodies, step (1/60 s) and gravity. Solver work is not the same
thing in both (Jolt: 10 velocity and 2 position iterations; here: 4 substeps of one iteration and
one relaxing), so the second table compares what came out. Ryzen 9 5900X, 12 cores, 24 threads.

**Measured on a busy machine** (22 December 2026): other programs took 10 to 20% of the processor
during every run shown, for both engines alike. Each number is the best median of three runs, and
Jolt's of 12 and 24 threads. To be measured again when it is quiet; the worst steps, one step
each, are the least certain.

Milliseconds a step: median (95th percentile, worst), and how many threads.

| scenario | bodies | eng.physics, 1 thread | Jolt, 1 thread | Jolt / ours | eng.physics, threads | Jolt, threads | Jolt / ours |
|---|---:|---:|---:|---:|---:|---:|---:|
| pile_1k | 1000 | 1.57 (1.64, 1.77) | 3.44 (4.83, 5.14) | 2.19x | 0.72 (0.79, 1.42), 12 | 1.96 (2.13, 2.40), 12 | 2.71x |
| pile_5k | 5000 | 9.18 (10.67, 11.45) | 25.77 (35.14, 41.53) | 2.81x | 2.32 (2.97, 4.89), 12 | 9.26 (10.12, 13.08), 24 | 3.99x |
| pile_20k | 20000 | 49.83 (60.68, 69.94) | 196.76 (252.60, 361.02) | 3.95x | 9.18 (11.42, 15.90), 12 | 43.25 (53.66, 72.82), 24 | 4.71x |
| stacks_4k | 4000 | 2.14 (2.25, 4.61) | 5.44 (6.35, 8.05) | 2.54x | 0.62 (0.67, 4.20), 12 | 1.19 (1.35, 2.38), 24 | 1.91x |
| wall_2k | 2000 | 3.00 (3.13, 6.58) | 7.74 (9.37, 10.80) | 2.58x | 0.87 (1.04, 5.50), 12 | 3.48 (3.88, 5.15), 24 | 4.02x |
| pyramid_2870 | 2870 | 10.26 (11.02, 17.08) | 21.76 (23.12, 30.11) | 2.12x | 2.71 (3.06, 8.84), 12 | 7.21 (7.81, 10.30), 24 | 2.67x |
| sponza_drop_3k | 3000 | 9.81 (13.53, 18.20) | 26.13 (36.11, 39.43) | 2.66x | 2.26 (2.67, 3.83), 12 | 6.08 (8.78, 10.30), 24 | 2.69x |
| sleeping_20k | 20000 | 0.09 (0.12, 2.78) | 0.28 (0.42, 0.45) | 3.26x | 0.09 (0.12, 1.88), 12 | 0.20 (0.26, 0.43), 12 | 2.28x |
| chains_4k | 4000 | 1.66 (1.93, 2.28) | 3.69 (3.84, 4.99) | 2.23x | 0.68 (0.79, 1.98), 12 | 0.97 (1.09, 1.18), 12 | 1.42x |
| bridges_2k | 2000 | 1.14 (1.22, 1.43) | 3.91 (4.11, 5.04) | 3.44x | 0.58 (0.66, 1.56), 12 | 0.70 (0.75, 0.85), 24 | 1.20x |
| ragdolls_3300 | 3300 | 4.29 (4.59, 4.95) | 11.38 (13.48, 15.90) | 2.65x | 1.43 (1.86, 3.23), 12 | 4.28 (4.82, 5.41), 24 | 3.00x |
| hulls_3k | 3000 | 19.09 (21.80, 32.19) | 15.97 (35.66, 45.12) | 0.84x | 3.02 (3.31, 3.81), 12 | 5.32 (6.68, 8.00), 24 | 1.76x |
| sponza_hulls | 1500 | 23.39 (25.58, 31.32) | 15.18 (42.65, 52.63) | 0.65x | 3.24 (3.81, 4.84), 12 | 4.40 (5.89, 6.89), 24 | 1.36x |

Where the bodies were left (one checker for both; ours / Jolt):

| scenario | mean depth, mm | most, mm | points over 20 mm | through the floor | moved sideways, mean m | most, m | energy at the end, J | awake at the end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pile_1k | 1.45 / 18.79 | 10 / 57 | 0.0% / 66.2% | 0 / 0 | 0.568 / 0.528 | 3.25 / 2.40 | 7.18 / 83.3 | 1000 / 1000 |
| pile_5k | 1.65 / 21.73 | 18 / 78 | 0.0% / 79.7% | 0 / 0 | 0.561 / 0.528 | 4.17 / 5.45 | 39.6 / 24.7 | 5000 / 5000 |
| pile_20k | 1.50 / 25.77 | 45 / 150 | 0.0% / 83.6% | 0 / 0 | 0.557 / 0.522 | 8.15 / 5.89 | 1.94e+03 / 1.31e+03 | 20000 / 20000 |
| stacks_4k | 0.70 / 1.32 | 1 / 10 | 0.0% / 0.0% | 0 / 0 | 0.000 / 0.005 | 0.00 / 0.10 | 1.16e-10 / 1.03e+03 | 4000 / 4000 |
| wall_2k | 1.01 / 2.94 | 7 / 20 | 0.0% / 0.0% | 0 / 0 | 0.073 / 0.358 | 2.32 / 2.33 | 1.5e+03 / 5.48e+04 | 2000 / 2000 |
| pyramid_2870 | 0.25 / 0.46 | 2 / 3 | 0.0% / 0.0% | 0 / 0 | 0.002 / 0.001 | 0.02 / 0.00 | 0.00594 / 1.24e-05 | 2870 / 2870 |
| sponza_drop_3k | 3.44 / 28.58 | 236 / 240 | 2.9% / 78.4% | 0 / 0 | 4.856 / 2.553 | 51.80 / 37.96 | 2.59e+07 / 8.22e+06 | 3000 / 3000 |
| sleeping_20k | 1.35 / 10.02 | 5 / 22 | 0.0% / 21.4% | 0 / 0 | 0.042 / 0.041 | 13.75 / 17.11 | 1.35e+04 / 1.2e+04 | 126 / 117 |
| chains_4k | 0.00 / 0.00 | 0 / 0 | 0.0% / 0.0% | 0 / 0 | 0.613 / 0.712 | 2.16 / 1.10 | 1.14e+05 / 1.37e+05 | 4000 / 4000 |
| bridges_2k | 1.42 / 15.64 | 47 / 122 | 0.3% / 39.0% | 0 / 0 | 1.478 / 1.549 | 14.69 / 14.84 | 9.83e+05 / 6.16e+05 | 2000 / 2000 |
| ragdolls_3300 | 0.59 / 15.21 | 39 / 73 | 0.1% / 41.8% | 0 / 0 | 0.714 / 0.514 | 3.30 / 2.63 | 16.4 / 17.6 | 3300 / 3300 |
| hulls_3k | 1.19 / 14.11 | 13 / 63 | 0.0% / 29.0% | 0 / 0 | 0.565 / 0.551 | 4.04 / 2.57 | 0.691 / 0.858 | 3000 / 3000 |
| sponza_hulls | 1.43 / 15.35 | 34 / 79 | 0.0% / 40.0% | 0 / 0 | 1.111 / 0.986 | 9.43 / 6.50 | 2.92e+03 / 23.8 | 1500 / 1500 |

Joints (ours / Jolt):

| scenario | mean gap, mm | most, mm |
|---|---:|---:|
| chains_4k | 2.00 / 24.52 | 5.2 / 30.1 |
| bridges_2k | 3.38 / 39.21 | 7.4 / 49.5 |
| ragdolls_3300 | 0.45 / 1.53 | 22.7 / 117.4 |

- **Not equal terms:** Jolt's cross-platform determinism is off (its default, and faster); ours
  is always on. Jolt was compiled by MSVC, as its Windows builds usually are; Clang may do better.
- **Terrain** (`terrain_3k`, 3,000 bodies rolling over hills; Jolt's side is its height field) is
  not in the table: every run so far had other programs on more than half the processor. Best medians then: ours 14.9 ms
  on one thread and 2.7 on 12, Jolt's 17.1 and 3.8. Mean depth 0.7 mm against 6.8; 0 bodies
  through the ground against 3.
- **Jolt is faster with hulls on one thread:** 1.2 times in a pile, 1.5 times in Sponza
  (`sponza_hulls`), by the median. That misses the aim of at most 1.25 times. Its slow steps are slower than ours
  (95th percentile 43 ms against 26 in Sponza), and on all threads ours is faster in both.
- **Our worst step on all threads is slower than Jolt's** in `stacks_4k` (4.2 ms against 2.4), `wall_2k`
  (5.5 and 5.2), `sleeping_20k` (1.9 and 0.4), `chains_4k` and `bridges_2k` (under 1 ms more). In the rest it is faster.
- **Where Jolt is better besides:** a pyramid of 2,870 boxes creeps 2 mm on average here and under 1 mm
  there. In piles the farthest body rolls farther here.
- **`sponza_drop_3k` is not settled by either.** A 140 m column falls into Sponza at up to 50 m/s,
  0.8 m a step, and part of it spills out of the building; the energy at the end is of bodies
  still falling outside. With 1, 2, 4 and 8 steps a frame (`--fine N` on both) 291, 400, 467 and
  549 spill here, and 95, 461, 618 and 631 with Jolt: a coarse step loses some, more so in Jolt.
- **Where Jolt is worse:** resting depth in piles is 19 to 26 mm there and under 2 mm here, partly
  by Jolt's choice of a 20 mm slop.
- A development build (plain `lane build`) takes about 3 to 4 times as long as `--release`,
  and `--opt` about 2 to 3 times.

## Limits

- Fast bodies are swept against what stands still, not against each other: two small bodies
  meeting at 100 m/s can pass through.
- A spinning long body can swing its end through a thin wall in one step: the sweep is a ball.
- At most 1024 level triangles touched by one body and 4 surfaces at once; more are dropped,
  the shallowest first. `stats.dropped` counts pairs lost to full tables (`Desc.contacts`,
  `Desc.triangles`).
- No compound bodies or moving meshes. One shape a body: a hull fills the hollows of its
  model. Its centre of mass is that of its shape, as if solid throughout.
- Queries (`cast`, `overlap`) test hulls one by one, not in lanes.
- A body more than about 45 m across finds only the first 4096 triangles of 1 m terrain under it.
- Water: a hull is solid, so an open boat is a closed one of a lower density. No lift from speed, no
  waves made, no splash. A body does not shield another from the current. One that rests against
  something in a river sleeps there. On water with a swell what floats never sleeps, so it costs its
  step; what lies on the bed does. A ship's [dry hull](../water/README.md) is not known here: cargo in
  its hold floats as if in the lake.
- Characters (`walk`) do not swim: they walk on the bed.
- No rolling friction: a ball on a flat floor is stopped only by its damping.

## What comes next fits here

**Vehicles** are casts and `add_force`, or joints with motors.

**Networking.** The server steps the world and is right; a client steps only what it touches
([the design](../../docs/networking/DESIGN.md)).
- Sent for a body: position, rotation, velocities and whether it sleeps. In `eng.net`'s ranges
  about 20 bytes awake, and one bit asleep. A sleeping body does not change, so a resting level
  costs almost nothing.
- Shown as other things are, between two states. What a player pushes is stepped at once in a
  client's own small world: that body, what it touches, and the level, with the rest `kinematic`
  at the poses the server sent.
- When the answer comes, that small world goes back to it and takes its commands again.
  `restore` followed by the same steps gives the same bits, so nothing jumps unless the server
  knew something the client did not. `save` holds the contacts and their impulses too; without
  them a resting stack settles anew after each correction. It is 0.4 to 0.8 KB a body, so it is
  for going back within a process, not for the wire.

## Tests

`lane test eng/physics`: falling, stacks, rolling and friction angles, bounce, fast bodies,
inner edges, sleeping and waking, events, sensors and layers, queries, characters, joints (chains, doors,
limits, motors, heavy loads), hulls, terrain (rest, slides, holes, digging, crushing), water
(what is under the surface, depth afloat, loads, bobbing, a river), and the same
bits at every lane count, after `restore`, and whatever a crowded body does to the others.
