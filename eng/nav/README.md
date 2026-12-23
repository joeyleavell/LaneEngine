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
   `collision.Level` is one; anything else with triangles (terrain) needs one function.
2. `voxel.lane`: the triangles, eight at a time, into the height spans of each cell, sorted and
   joined into solid columns: their tops with enough room above are floors.
3. `field.lane`: which floors join (a step), how far each is from a wall or a ledge, the kind of
   ground.
4. `carve.lane`: areas and obstacles, then regions of joined floors.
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

- [authoring](authoring/authoring.lane): `mesh_of(&arena, w, models, { .. }, pool)` is the
  scene's mesh. `Keeper` ([keeper.lane](authoring/keeper.lane)) keeps one up to date while the
  scene is edited: 0.2 s after the last change, on threads of its own, only the changed tiles.
- [stage](stage/stage.lane) is for games: the mesh, and the scene's rigid bodies as obstacles
  where they rest.

```lane
nav_stage.build(&s.nav, w, { models = o.models, .. });      // configure
nav_stage.follow_bodies(&s.nav, &s.stage, w);
nav_stage.step(&s.nav, &s.stage);                           // step, after stage.step
```

In the editor the eye menu has **Navigation** (N) and **Test a Path**: click two places. Tools
have `navmesh` and `find_path` ("can the player reach this?").

## What it costs

[tools/bench/nav](../../tools/bench/nav/README.md) on Sponza (262,267 triangles, 30 x 18 m, 0.1 m
cells: 60 tiles, 362 polygons), Ryzen 9 5900X, release build:

| | One thread | 24 threads |
|---|---|---|
| The whole mesh | 101-114 ms | 14 ms |
| 1,000 paths (11 m, 11 polygons on average) | 2.7 ms | 0.30 ms |
| Half a metre of the level changed: 2 tiles | 12-13 ms | |
| An obstacle moved: 4 tiles, 0.25 ms each | 1.0 ms, 1.7 at most | |
| 1,000 nearest points | 0.17 ms | |
| 1,000 rays along the ground | 0.5 ms | |

A tile takes 1.7 ms on average; Sponza's heaviest, with 20,000 triangles of plants and curtains in 4.4 m,
takes 6 to 7. Larger tiles build the whole faster and one of them slower, and paths over them are
shorter lists: `Settings.tile`.

## What it does not do

- One mesh is for one size of agent. Two that differ much (a person and a truck) need two.
- Polygons follow whole cells: along a wall that is not on an axis the mesh is up to 5 cm further
  from it than needed, and gaps within a cell or two of the agent's width may be closed.
- Drops and jumps are looked for straight out from ledges, one about every metre of ledge. Where one
  matters, place a link.
- Slabs of the level that move (lifts, bridges) are not walked on by the mesh: put links at their
  stops and `set_open` them.
