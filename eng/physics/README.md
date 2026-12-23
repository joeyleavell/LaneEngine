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
one relaxing), so the second table compares what came out. Ryzen 9 5900X, 12 cores, 24 threads;
each number is the best of two runs, and Jolt's of 12 and 24 threads.

Milliseconds a step: median (95th percentile), and how many threads.

| scenario | bodies | eng.physics, 1 thread | Jolt, 1 thread | Jolt / ours | eng.physics, threads | Jolt, threads | Jolt / ours |
|---|---:|---:|---:|---:|---:|---:|---:|
| pile_5k | 5000 | 10.26 (12.29) | 32.02 (42.56) | 3.12x | 2.89 (3.21), 12 | 10.34 (11.58), 24 | 3.58x |
| pile_20k | 20000 | 53.88 (61.44) | 216.33 (266.56) | 4.01x | 11.37 (13.24), 12 | 47.26 (55.49), 24 | 4.16x |
| stacks_4k | 4000 | 2.27 (2.43) | 6.81 (7.41) | 3.00x | 0.84 (0.91), 12 | 1.30 (1.43), 24 | 1.55x |
| wall_2k | 2000 | 3.32 (3.42) | 10.18 (12.31) | 3.07x | 0.95 (1.22), 12 | 4.27 (4.69), 12 | 4.49x |
| pyramid_2870 | 2870 | 11.63 (12.70) | 27.79 (31.48) | 2.39x | 2.97 (3.68), 12 | 9.48 (11.45), 24 | 3.19x |
| sponza_drop_3k | 3000 | 12.08 (15.94) | 29.61 (42.46) | 2.45x | 2.88 (3.49), 12 | 6.98 (9.34), 24 | 2.42x |
| sleeping_20k | 20000 | 0.13 (0.52) | 0.33 (0.50) | 2.54x | 0.13 (0.51), 12 | 0.23 (0.30), 24 | 1.79x |
| pile_1k | 1000 | 1.84 (2.12) | 4.09 (6.44) | 2.23x | 0.85 (1.01), 12 | 2.21 (2.46), 24 | 2.60x |

Where the bodies were left (one checker for both; ours / Jolt):

| scenario | mean depth, mm | most, mm | points over 20 mm | through the floor | moved sideways, mean m | most, m | energy at the end, J | awake at the end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pile_5k | 1.65 / 21.70 | 18 / 59 | 0.0% / 79.8% | 0 / 0 | 0.561 / 0.521 | 4.17 / 3.42 | 39.6 / 367 | 5000 / 5000 |
| pile_20k | 1.50 / 25.68 | 45 / 151 | 0.0% / 83.7% | 0 / 0 | 0.557 / 0.520 | 8.15 / 4.22 | 1.94e+03 / 985 | 20000 / 20000 |
| stacks_4k | 0.70 / 1.34 | 1 / 8 | 0.0% / 0.0% | 0 / 0 | 0.000 / 0.004 | 0.00 / 0.07 | 1.16e-10 / 1.05e+03 | 4000 / 4000 |
| wall_2k | 1.01 / 2.96 | 7 / 20 | 0.0% / 0.0% | 0 / 0 | 0.073 / 0.418 | 2.32 / 1.98 | 1.5e+03 / 7.12e+04 | 2000 / 2000 |
| pyramid_2870 | 0.25 / 0.46 | 2 / 3 | 0.0% / 0.0% | 0 / 0 | 0.002 / 0.001 | 0.02 / 0.00 | 0.00594 / 1e-05 | 2870 / 2870 |
| sponza_drop_3k | 3.44 / 29.74 | 236 / 312 | 2.9% / 79.0% | 0 / 0 | 4.856 / 2.325 | 51.80 / 34.91 | 2.59e+07 / 6.18e+06 | 3000 / 3000 |
| sleeping_20k | 1.35 / 9.95 | 5 / 22 | 0.0% / 21.4% | 0 / 0 | 0.042 / 0.042 | 13.75 / 17.11 | 1.35e+04 / 1.2e+04 | 126 / 118 |
| pile_1k | 1.45 / 18.73 | 10 / 56 | 0.0% / 66.4% | 0 / 0 | 0.568 / 0.520 | 3.25 / 2.06 | 7.18 / 16.5 | 1000 / 1000 |

- **Not equal terms:** Jolt's cross-platform determinism is off (its default, and faster); ours
  is always on. Jolt was compiled by MSVC, as its Windows builds usually are; Clang may do better.
- **Where Jolt is better:** a pyramid of 2,870 boxes creeps 2 mm on average here and under 1 mm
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
- No rolling friction: a ball on a flat floor is stopped only by its damping.

## What comes next fits here

**Ragdolls and vehicles.** Ragdolls are capsules, point joints with limits and hinges (the benchmark
has 300 of them); what is missing is making one from a character's skeleton and handing the pose
over. Vehicles are casts and `add_force`, or joints with motors.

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
limits, motors, heavy loads), hulls, and the same
bits at every lane count, after `restore`, and whatever a crowded body does to the others.
