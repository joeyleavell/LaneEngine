# eng.nav

Where characters can walk, and the way there: a navmesh made from a level's collision
geometry, paths over it, and links for what is not walked (drops, jumps, ladders).

A scene needs nothing for it. Whatever has a visible [collider](../scene/README.md#colliders)
that stands still is ground or wall; see [Scenes and games](#scenes-and-games).

```lane
var n = nav.build(&arena, sources, { .. }, [], [], pool);       // sources: where the triangles are
var search = nav.make_search(&arena, &n);                       // one for each thread that searches
let from = nav.locate(&n, feet, 1.0);                           // the nearest place to stand, within 1 m
let to = nav.locate(&n, goal, 1.0);
let p = nav.find_path(&n, &search, from, to, nav.ANY, bends[..]);
if (p.found && !p.partial) { ... }                              // bends[0..p.count]: its corners
```

| | |
|---|---|
| Who walks | `Agent{ radius, height, step, slope, drop, jump }`: 0.35 m, 1.8 m, 0.3 m, 45 degrees, 2.5 m, 1.6 m. One mesh is for one size; smaller agents may use it |
| `find_path` | the shortest way by cost (A*, then its corners pulled tight). `partial`: the goal cannot be reached, and the path ends as near to it as one can get |
| `find_paths` | many at once on a pool, a `Search` for each thread; the same answers at every thread count |
| `locate` | the nearest point of the mesh, `poly == NONE` when there is none within reach |
| `ray` | along the surface: how far one can go straight |
| `move_along` | a step over the surface that slides along its edges |
| `random_spot` | a random place that can be reached, evenly by area; its seed is yours |
| `area_from`, `flood_from` | how much can be reached from a place |
| `point_at` | what a line of sight meets: a click in a view |
| `Filter` | costs and refusals for one query: kinds of ground, whether it may jump, drop or climb |
| Areas | `Area`: a turned box whose ground is `road`, `slow`, `danger`, `door` or `blocked`, with a cost. `set_open` shuts and opens one, at once and for nothing |
| Links | `Jump`: from a point to a point, one way or both; `drop`, `jump` or `ladder`. Drops and short gaps are found by themselves (`Agent.drop`, `.jump`; 0: none) |
| Obstacles | `add_obstacle` with a turned box or a cylinder, `move_obstacle`, `remove_obstacle`, `follow` (out of the mesh while it moves, in it where it rests), then `update`: only the tiles it touches, from their kept floors |
| State | `save`, `restore`: the obstacles and what is open, for a game that goes back in time. `digest` |

## How it is made

Square tiles of 32 x 32 cells on a grid fixed in the world; a cell is a third of the agent's
radius (0.1 m), larger in very large levels. A tile is a function of the triangles near it
alone, so tiles are made on any thread and in any order, and `build_from` takes those where
nothing changed from an older mesh.

1. `source.lane`: a `Source` hands over the triangles in a box, a batch at a time. A
   `collision.Level` is one; [eng.terrain](../terrain/README.md)'s heights and its trees' trunks
   (`land_source`) are another; anything else with triangles needs one function.
2. `voxel.lane`: the triangles, eight at a time, into the height spans of each cell, sorted and
   joined into solid columns: their tops with enough room above are floors.
3. `field.lane`: which floors join (a step), how far each is from a wall or a ledge, the kind of
   ground.
4. `carve.lane`: areas and obstacles, then regions of joined floors. An obstacle that moves starts
   here: a tile keeps its floors and which of them join (2 bytes a floor), and is left alone when
   the obstacles take the same floors of it as before.
5. `contour.lane`, `poly.lane`: the regions' outlines straightened, then cut into convex
   polygons of at most 8 corners.
6. `tile.lane`, `jump.lane`: joined to the tiles around, drops and jumps found.

Heights are whole centimetres and the rest is whole cells, so the mesh is the same bit for bit
at every lane count and thread count.

## Scenes and games

Two components of the scene ([scene.Nav](../scene/README.md#navigation)) say what geometry cannot:
**Nav area** and **Nav link**; a third, **Nav agent**, is someone who walks, and the mesh is made for the
widest and tallest of them. What moves is not ground: a collider with a rigid body that is not
fixed, or under an animator or an agent.

### Large worlds

Without anything else a mesh takes the terrain around what stands in the scene, up to 1,024 m a side. For a
world wider than that, give entities a **Nav region**: a box, `half` around the entity, of any height. With any
region in the scene the mesh is in the regions and nowhere else, and costs what they cover, not what lies
between them.

- One around each place where agents walk.
- One along each road between two places: long, narrow and turned with the entity, overlapping both. Then
  paths lead from one place to the other. A road that bends takes a region for each straight part.
- The tools' `navmesh` says `terrain_left_out` when a scene needs regions and has none.

In code they are `Settings.regions`. All regions share one cell size, chosen from what they cover together.

- [authoring](authoring/authoring.lane): `mesh_of(&arena, w, models, { .. }, pool)` is the
  scene's mesh. `Keeper` ([keeper.lane](authoring/keeper.lane)) keeps one up to date while the
  scene is edited: 0.2 s after the last change, on threads of its own, only the changed tiles.
- [stage](stage/stage.lane) is for games: the mesh, the scene's agents as a [crowd](#crowds) on it,
  and its rigid bodies in their way: one goes round them while they move, and where they rest
  they are obstacles in the mesh.

```lane
nav_stage.build(&s.nav, w, game.nav_options(s.support, 0));   // configure: the mesh and the agents
nav_stage.follow_bodies(&s.nav, &s.stage, w);                 // if the scene has moving bodies
crowd.go_to(&s.nav.crowd, nav_stage.agent_of(&s.nav, e), at);
nav_stage.step(&s.nav, &s.stage, dt);                         // step, after stage.step (or null)
nav_stage.pose(&s.nav, w, alpha);                             // pose: the agents' entities
```

`mark` and `go_back` are for a restart, `state_size`, `save` and `restore` for going back in time.
A door is an area of kind `door` (`nav.set_open`); a body on the same entity is not an obstacle.
A stage without agents does nothing in a step; a game that only asks for paths and wants bodies
in the mesh sets `Options.always`.

**With a character controller** (`Options.guided`): the crowd says how fast each would go
(`Row.want`) and `nav_stage.guide(&s.nav, &level, null, dt)`, after `step`, moves them with
`collision.move_character` and tells the crowd where they got. A game with a controller of its own
calls `crowd.moved` instead. Without it an agent moves over the mesh by itself, which costs less.

**With an animation state machine:** `crowd.motion_of` is the speed ahead and to the right, what a
blend of walk cycles goes by, and `crowd.in_air` says when it jumps, drops or climbs.

In the editor the eye menu has **Navigation** (N) and **Test a Path**: click two places. Tools
have `navmesh` and `find_path` ("can the player reach this?"). In Play a game shows its own mesh,
with what is in the way now, and what everyone means to do, by its `overlay` hook:
[draw](draw/draw.lane)'s `draw_mesh` and `draw_crowd` (a ring in the colour of what it does, its
velocity, its way).

## Crowds

[crowd](crowd/crowd.lane): many who walk, each its own way, round each other and what moves.

```lane
var c = crowd.make(&arena, &n, { agents = 1000, .. });
let who = crowd.add(&c, { at = feet, speed = 3.0, .. });
crowd.go_to(&c, who, goal);        // as often as you like; a goal that moves a little costs nothing
crowd.add_mover(&c, { at = feet, velocity = v, radius = 0.35, height = 1.8 });   // the player
crowd.step(&c, dt, pool);
```

- **A way** is searched when one is needed, at most `Settings.paths` in a step; the rest wait their
  turn (`waiting`). `doing` tells `arrived` from `short` (it cannot be reached; this is as near as
  one gets).
- **Round each other:** everyone sees the ten nearest who come close within 1.4 s and takes the
  velocity nearest to the one it wants that hits none of them (half-planes, as in ORCA); of two who meet
  each does a part, less the more `priority` it has. Where there is no such velocity it slows down.
- **Doors:** who comes the other way is passed on the right. When one of two has been held up for a moment
  they squeeze by, shoulder first, so two crowds that meet in a door go on. Who goes to the same place
  queues instead.
- **Places:** up to 24 who go to one place, or after somebody (`Row.near` metres from them), get a
  spot each round it. More than that stop beside those who stand there already.
- **Order:** each reads how the others stood when the step began and writes only itself, so the
  outcome is the same bits at every thread and lane count. A row is plain data; the state is the rows.

- **Networked games:** the server has the crowd and steps it. Clients need only what they draw: where
  each is, which way it looks and what `motion_of` and `in_air` say, a few bytes each.

**Many to one place** (`Settings.share`, 24 or more waiting for a way to the same goal) share one
search backwards from the goal ([goal.lane](goal.lane)) and read their ways from it.

## Behaviour

[mind](mind/mind.lane) has what games write anew for everyone who acts by themselves. Decisions stay plain Lane:
a switch over an enum of the game's own (`mind.think`, `mind.now`, `mind.after`).

| | |
|---|---|
| `sees` | in front, near enough, and nothing of the level between |
| `notice` | how sure one is: seen for a moment is not noticed, out of sight is not forgotten; where it was last |
| `make_noise`, `hear` | the clearest noise, half as loud behind a wall |
| `patrol` | a round of places, a while at each |
| `chase` | after somebody, to `keep` metres; several stand round them |
| `flee` | to where it is best to get away from somebody, not past them |
| `take_cover`, `cover_from` | the nearest place where the level hides one from an eye |

[Lantern Run](../../samples/games/lantern/README.md)'s shades are chase, flee and home in ten lines.

## What it costs

[tools/bench/nav](../../tools/bench/nav/README.md) on Sponza (262,267 triangles, 30 x 18 m, 0.1 m
cells: 60 tiles, 362 polygons), Ryzen 9 5900X, release build:

| | One thread | 24 threads |
|---|---|---|
| The whole mesh | 101-114 ms | 14 ms |
| 1,000 paths (11 m, 11 polygons on average) | 2.7 ms | 0.30 ms |
| Half a metre of the level changed: 2 tiles | 12-13 ms | |
| An obstacle moved: 3 tiles, 0.1 ms each | 0.3-0.5 ms, 0.8 at most | |
| 1,000 nearest points | 0.17 ms | |
| 1,000 rays along the ground | 0.5 ms | |

A step of a crowd of 1,000, paths and all, on average over a run (a town of rooms and doors,
160 x 120 m, 5,498 polygons):

| | One thread | 24 threads |
|---|---|---|
| Each its own way | 1.4-1.7 ms | 0.34-0.52 ms |
| All to one place | 1.2-1.3 ms | 0.29-0.56 ms |
| The same without shared fields | 1.2-1.7 ms | |
| Packed in Sponza, 7 a m2, nearly all held up | 2.8-3.7 ms | 0.38-1.0 ms |

Single steps take up to 5 ms on one thread, and up to 22 on all when other programs want the cores too.
Shared fields save up to a quarter here: paths are asked for a few at a time either way. Without agents a stage's
step returns at once.

A tile takes 1.7 ms on average; Sponza's heaviest, with 20,000 triangles of plants and curtains in 4.4 m,
takes 6 to 7. Larger tiles build the whole faster and one of them slower, and paths over them are
shorter lists: `Settings.tile`.

## What it does not do

- Agents do not push bodies, and do not come to rest in a tidy disc: a hundred at one place stand up to 10 m from it.
- Through a door 1.2 m wide go about 2 a second, one behind the other. Two crowds of 60 against each
  other get about 0.8 a second through it and 1.6 through 1.8 m, up to 0.4 m into each other. More
  people than the doors can take still queue.
- Without regions (above), only what is within 128 m (`Settings.land`) of what stands or walks in the scene,
  and at most 1,024 m a side, is in the mesh of a terrain. The more ground a mesh covers, the coarser its
  cells, up to an agent's radius: one cell size for all its regions.
- The mesh does not follow the player: what no region covers has no floor for agents.
- One mesh is for one size of agent. Two that differ much (a person and a truck) need two.
- Polygons follow whole cells: along a wall that is not on an axis the mesh is up to 5 cm further
  from it than needed, and gaps within a cell or two of the agent's width may be closed.
- Drops and jumps are looked for straight out from ledges, one about every metre of ledge. Where one
  matters, place a link.
- Slabs of the level that move (lifts, bridges) are not walked on by the mesh: put links at their
  stops and `set_open` them.
