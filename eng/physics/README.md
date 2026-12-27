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

## Vehicles

```lane
let wheels: [4]physics.WheelDesc = [
    { at = f32x3(-0.8, -0.3, -1.3), steer = 1.0, .. },              // from the chassis' centre, as it stands
    { at = f32x3(0.8, -0.3, -1.3), steer = 1.0, .. },
    { at = f32x3(-0.8, -0.3, 1.3), drive = 1.0, handbrake = 1.0, axle = 1, .. },
    { at = f32x3(0.8, -0.3, 1.3), drive = 1.0, handbrake = 1.0, axle = 1, .. },
];
var car = physics.make_vehicle(&w, chassis, { bounce = 1.9, .. }, wheels[..]);
physics.drive_vehicle(&w, &level, &car, { go = 1.0, steer = -0.3, .. }, dt);    // before step
```

A vehicle ([vehicle.lane](vehicle.lane)) is one body on up to 8 wheels, which are rays and not bodies. It drives on the
level, terrain and other bodies, which feel its weight and its push. x is right, -z ahead.

- **In a scene** ([stage/vehicle.lane](stage/vehicle.lane)): `stage.make_ride` takes the chassis' entity and its wheels'
  (children, placed as it stands), `stage.drive` steps it, `stage.pose_ride` turns, steers and springs the wheels.
  [Joyride](../../samples/games/joyride/README.md) is a game with three.
- **Springs** are a frequency (`bounce`) and a damping (`damping`), so the same numbers suit any weight. `travel` ends in
  a hard stop, and `anti_roll` ties the wheels of an `axle`.
- **Tyres** hold `grip` times their load, `slide` of that once they slide, and share it between ahead and
  sideways: a handbrake or too much throttle lets the tail go. They are solved together with the chassis, so it
  stands still on a slope and falls asleep there. The ground's friction counts: 0.5 is a road, 0.05 is ice.
- **Engine:** a torque curve, an automatic gearbox, wheelspin and a partly locked differential. `go` -1 brakes, and
  once it stands goes back.
- **What to read:** `speed`, `rpm`, `gear`, `on_ground`, `in_air`, and each wheel's `slip` (over 1 it slides),
  `force`, `point` and `owner`, for sounds, smoke and marks.
- **State:** a `Vehicle` is plain data. Copy it beside `save` to go back.
- **Not there:** tracks, trailers as such (a `point` joint between two chassis may do; not tried), tyres with a width, a
  clutch or gears by hand. A wheel is lifted by a kerb but not held back by it.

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

Measured in the night of 23 December 2026, each scenario alone while the rest of the PC used less
than 20% of the processor. Each number is the best median of two runs, and Jolt's on many threads
of one run with 12 and one with 24. The worst steps, one step each, are the least certain.
**One thread varies between sessions:** the same code took 4.6 ms for `ragdolls_3300` and 2.2 for
`stacks_4k` at noon, and 6.5 to 8.1 and 3.1 to 3.7 that night; on many threads the two agreed within 0.2 ms.

Milliseconds a step: median (95th percentile, worst), and how many threads.

| scenario | bodies | eng.physics, 1 thread | Jolt, 1 thread | Jolt / ours | eng.physics, threads | Jolt, threads | Jolt / ours |
|---|---:|---:|---:|---:|---:|---:|---:|
| pile_1k | 1000 | 2.21 (2.44, 3.98) | 3.84 (6.60, 7.51) | 1.74x | 0.70 (0.86, 1.47), 12 | 1.75 (2.10, 3.20), 12 | 2.50x |
| pile_5k | 5000 | 8.46 (9.57, 14.73) | 24.97 (37.95, 50.23) | 2.95x | 2.16 (2.33, 2.53), 12 | 7.06 (10.42, 11.55), 12 | 3.27x |
| pile_20k | 20000 | 52.18 (76.16, 98.81) | 211.11 (308.68, 395.73) | 4.05x | 10.65 (16.39, 59.76), 12 | 44.09 (52.70, 65.42), 24 | 4.14x |
| stacks_4k | 4000 | 3.54 (3.56, 7.12) | 7.27 (7.66, 10.42) | 2.05x | 0.63 (0.66, 3.15), 12 | 1.17 (1.31, 2.43), 24 | 1.86x |
| wall_2k | 2000 | 2.93 (2.96, 5.08) | 7.59 (9.55, 10.36) | 2.59x | 0.85 (1.01, 3.19), 12 | 3.61 (4.08, 5.18), 12 | 4.25x |
| pyramid_2870 | 2870 | 9.84 (14.22, 18.67) | 21.05 (28.92, 31.30) | 2.14x | 2.47 (2.69, 7.96), 12 | 6.06 (8.90, 9.56), 12 | 2.45x |
| sponza_drop_3k | 3000 | 11.46 (19.58, 20.82) | 27.50 (44.36, 53.46) | 2.40x | 2.06 (2.63, 3.26), 12 | 6.23 (8.38, 8.78), 24 | 3.02x |
| terrain_3k | 3000 | 7.73 (12.65, 14.68) | 10.43 (18.00, 21.01) | 1.35x | 1.83 (2.10, 2.21), 12 | 3.03 (4.01, 4.91), 24 | 1.66x |
| sleeping_20k | 20000 | 0.08 (0.13, 2.51) | 0.28 (0.42, 0.55) | 3.33x | 0.09 (0.13, 1.80), 12 | 0.18 (0.22, 0.52), 12 | 2.11x |
| chains_4k | 4000 | 1.73 (2.00, 2.63) | 3.67 (3.80, 4.08) | 2.12x | 0.67 (0.77, 2.01), 12 | 0.94 (1.09, 1.21), 12 | 1.39x |
| bridges_2k | 2000 | 1.14 (1.23, 1.64) | 3.91 (5.10, 5.61) | 3.44x | 0.57 (0.62, 1.56), 12 | 0.72 (0.79, 0.89), 24 | 1.25x |
| people_1600 | 1600 | 1.74 (1.79, 2.18) | 4.45 (5.43, 6.00) | 2.56x | 0.71 (0.79, 1.94), 12 | 1.18 (1.29, 1.55), 24 | 1.66x |
| driven_1600 | 1600 | 1.45 (1.55, 1.90) | 4.70 (5.42, 6.01) | 3.25x | 0.63 (0.71, 2.03), 12 | 1.32 (1.43, 1.55), 24 | 2.08x |
| ragdolls_3300 | 3300 | 7.27 (8.34, 9.32) | 15.41 (18.27, 21.75) | 2.12x | 1.40 (1.68, 2.38), 12 | 4.39 (4.87, 5.19), 24 | 3.14x |
| hulls_3k | 3000 | 18.39 (28.47, 31.04) | 16.19 (38.81, 62.96) | 0.88x | 2.76 (3.00, 3.23), 12 | 4.88 (7.71, 8.76), 12 | 1.76x |
| sponza_hulls | 1500 | 21.81 (34.96, 39.30) | 16.70 (46.74, 59.20) | 0.77x | 2.95 (3.40, 4.15), 12 | 4.29 (6.69, 7.88), 12 | 1.45x |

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
| terrain_3k | 0.73 / 6.83 | 36 / 52 | 0.0% / 6.8% | 0 / 3 | 7.707 / 6.176 | 38.31 / 35.16 | 4.14e+05 / 7.75e+05 | 3000 / 3000 |
| sleeping_20k | 1.35 / 10.02 | 5 / 22 | 0.0% / 21.4% | 0 / 0 | 0.042 / 0.041 | 13.75 / 17.11 | 1.35e+04 / 1.2e+04 | 126 / 117 |
| chains_4k | 0.00 / 0.00 | 0 / 0 | 0.0% / 0.0% | 0 / 0 | 0.613 / 0.712 | 2.16 / 1.10 | 1.14e+05 / 1.37e+05 | 4000 / 4000 |
| bridges_2k | 1.42 / 15.64 | 47 / 122 | 0.3% / 39.0% | 0 / 0 | 1.478 / 1.549 | 14.69 / 14.84 | 9.83e+05 / 6.16e+05 | 2000 / 2000 |
| people_1600 | 0.66 / 11.93 | 7 / 40 | 0.0% / 22.4% | 0 / 0 | 0.513 / 0.323 | 2.62 / 2.01 | 0.134 / 0.0442 | 1600 / 1600 |
| driven_1600 | 1.03 / 10.71 | 43 / 43 | 0.3% / 19.5% | 0 / 0 | 0.500 / 0.343 | 2.67 / 2.25 | 81.1 / 0.762 | 1600 / 1600 |
| ragdolls_3300 | 0.59 / 15.21 | 39 / 73 | 0.1% / 41.8% | 0 / 0 | 0.714 / 0.514 | 3.30 / 2.63 | 16.4 / 17.6 | 3300 / 3300 |
| hulls_3k | 1.19 / 14.11 | 13 / 63 | 0.0% / 29.0% | 0 / 0 | 0.565 / 0.551 | 4.04 / 2.57 | 0.691 / 0.858 | 3000 / 3000 |
| sponza_hulls | 1.43 / 15.35 | 34 / 79 | 0.0% / 40.0% | 0 / 0 | 1.111 / 0.986 | 9.43 / 6.50 | 2.92e+03 / 23.8 | 1500 / 1500 |

Joints (ours / Jolt):

| scenario | mean gap, mm | most, mm |
|---|---:|---:|
| chains_4k | 2.00 / 24.52 | 5.2 / 30.1 |
| bridges_2k | 3.38 / 39.21 | 7.4 / 49.5 |
| people_1600 | 0.26 / 0.27 | 3.5 / 28.0 |
| driven_1600 | 0.88 / 0.16 | 21.8 / 11.8 |
| ragdolls_3300 | 0.45 / 1.53 | 22.7 / 117.4 |

- **Not equal terms:** Jolt's cross-platform determinism is off (its default, and faster); ours
  is always on. Jolt was compiled by MSVC, as its Windows builds usually are; Clang may do better.
- **Terrain** (`terrain_3k`) is 3,000 bodies rolling over hills; Jolt's side is its height field.
- **Jolt is faster with hulls on one thread**, by the median: 1.14 times in a pile and 1.31 times in
  Sponza (`sponza_hulls`; 1.44 times at noon). Sponza misses the aim of at most 1.25 times. Jolt's
  slow steps are slower than ours (95th percentile 47 ms against 35 in Sponza), and on all threads
  ours is faster in both.
- **Our worst step on all threads is slower than Jolt's** in `stacks_4k` (3.2 ms against 2.4),
  `sleeping_20k` (1.8 and 0.5), `chains_4k` (2.0 and 1.2), `bridges_2k` (1.6 and 0.9), `people_1600`
  (1.9 and 1.6) and `driven_1600` (2.0 and 1.6). In the rest it is faster. On one thread only
  `sleeping_20k` is (2.5 and 0.6).
- **Where Jolt is better besides:** a pyramid of 2,870 boxes creeps 2 mm on average here and under 1 mm
  there. In two of the three piles the farthest body rolls farther here.
  Driven joints are looser: 0.9 mm apart on average against 0.2 (`driven_1600`).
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
