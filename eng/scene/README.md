# eng.scene

The authoring layer over [`eng.world`](../world/README.md): names, ordered
children, hierarchical visibility, mesh/material/asset records, Play-in-Editor
snapshots and `.lscene` JSON persistence, shared by games and the editor so
shipped builds never depend on editor code.

```lane
var w = scene.create(&arena, { .. });
scene.bind_render(&w, &r, &scratch);   // reserves the render rows (load time)
let (aid, _) = scene.mount_asset(&w, &r, "level.glb", &loaded.asset);
let (root, _) = scene.spawn_asset_instances(&w, &loaded.asset, aid, "Level", scene.IDENTITY_TRANSFORM);
...
scene.set_position(&w, root, f32x3(0.0, 1.0, 0.0));
scene.sync_render(&w, &r);   // world.update, material edits, world.sync
```

## What is the world's, and what is the scene's

`scene.World` holds an `eng.world` World, `w.core`. The scene's `Entity` is
`world.Entity` (a 20-bit slot and a 12-bit generation, `NO_ENTITY` is
`world.NONE`) and its `Transform` is `world.Transform`.

| `eng.world` (`w.core`) | `eng.scene` (side tables by slot, `e.index`) |
|---|---|
| handles, generations, the free list | names (`NAME_CAP` bytes each, editable in place with `name_buf`) |
| the hierarchy: parent, depth, rows in depth order | children in the order they were added, and the roots in theirs (`first_root`, `first_child_of`, `next_sibling_of`, `next_in_tree`): the hierarchy panel and saved files keep that order |
| local, world and previous world transforms; `update` | `visible` as authored and `world_visible` (hiding an entity hides its subtree), pushed into the render rows' visible bit |
| render rows: `attach_mesh`, `set_visible`, `bind`, `sync` | the mesh and material record each entity draws with (`mesh[s]`, `material[s]`, `has_mesh`), and `unbound`: entities whose records have no GPU ids yet |
| `world.Snapshot` | asset, mesh and material records, material uploads and edits (`render.set_material`), `.lscene` I/O, scene snapshots (a world snapshot plus the side tables) |

- **Transforms.** `get_transform`/`set_transform`/`set_position`/`set_rotation`/`set_scale`
  are `world.local_of`/`world.set_local`; `world_transform` is `world.world_of` (as of the last
  `update_transforms`, which is `world.update`). `set_parent` keeps the local transform
  (`world.set_parent` without `keep_world`) and refuses cycles and hierarchies deeper than
  `world.MAX_DEPTH` (16).
- **Render rows.** `set_mesh` attaches a render row (`world.attach_mesh`) as soon as the mesh's
  `gpu_mesh` and the material's `gpu_material` exist; until then the entity is `unbound` and
  `sync_render` tries again each frame (a loaded `.lscene` binds this way once its assets are
  mounted and its materials uploaded). `sync_render` then runs `world.update`, pushes dirty
  materials and runs `world.sync(&w.core, r, 1.0)`: the editor draws the latest transforms, no
  interpolation. `bind_render` (`world.bind`) must run once first; it reserves one row per
  entity the scene can hold.
- **Casting shadows.** `set_casts_shadows(w, e, false)` keeps an entity out of the sun's and the
  local lights' shadow maps (`casts_shadows` reads it; on by default). It still receives shadows
  and still casts the sun's contact shadows, which come from the depth buffer. For grass and
  small things in large numbers. A file has `"casts_shadows": false` only when it is off; a
  prefab instance can override it. Rows a game makes itself: `world.set_casts_shadows`, or
  `no_shadow = 1` in the object's `refs`.
- **Visibility.** `set_visible` sets the authored flag and recomputes `world_visible` down the
  subtree as far as it changes; `set_parent` does the same for the moved subtree.
- **Quaternions.** `quat_mul`, `quat_rotate`, `quat_conjugate` and `quat_normalize` are
  `eng.world`'s; `quat_from_euler`/`quat_to_euler` (YXZ) are the scene's.
- **Play-in-Editor snapshots.** `alloc_snapshot` allocates once; `capture_snapshot` and
  `restore_snapshot` copy a `world.Snapshot` (every column, the slot and generation tables, the
  free list, level bounds) and the side tables and materials, with no allocation. A restore
  brings back the same handles (the editor's undo history and selection keep theirs), writes
  every restored render row again and clears the rows of entities made during Play.

## Lights and the environment

```lane
let (lamp, _) = scene.spawn(&w, "Lamp");
scene.set_position(&w, lamp, f32x3(0.0, 2.0, 0.0));
scene.set_light(&w, lamp, scene.default_light(.point));      // .spot, .directional
scene.set_rotation(&w, lamp, scene.light_rotation_toward(dir)); // spots and suns shine along local -Y
...
scene.sync_render(&w, &r);         // light rows (and the sun's choice) with the rest
scene.apply_environment(&w, &r);   // render.set_sun + render.set_lighting
```

- **The component** (`light.lane`): `Light{ kind, color (linear), intensity, unit, range, inner, outer,
  shadows, flicker }` by slot (`has_light`, `lights`). `set_light` clamps it (`clamp_light`) and marks it
  dirty; `clear_light` takes it off; destroying the entity takes it too. The entity's world
  transform places it: point and spot lights sit at its position, spots and directional lights
  shine along its local -Y (down at the identity rotation; `light_direction`,
  `light_rotation_toward`).
- **Units.** `intensity` is in `unit` for point and spot lights: `.candela` (code's default) or
  `.lumen`, spread over the sphere or over the cone of a spot's outer angle (`light_candela`,
  `light_in_unit`). A directional light's is lux. `new_light(kind, exposure)` is one that shows
  at an exposure; `daylight_environment()` a sun of 128,000 lux above an atmosphere
  (`sky_mode`), at EV 15. A file's light without
  a `"unit"` is in candela, and an old `"exposure"` multiplier is read as compensation.
- **Sync.** `sync_render` gives each point and spot light a renderer light row
  (`render.add_light`, or a row the scene freed earlier: `light_free`), and rewrites it when
  the light was edited, its world position or rotation changed, or it was shown or hidden (a
  hidden light's row is dark). Rows of lights that are gone or became directional are hidden
  and freed. Unchanged lights cost a compare of their world transform. `SyncStats.lights_updated`
  counts the rows written.
- **The sun.** A directional light takes no row. The visible one is the sun
  (`active_sun`); with two or more, the first in hierarchy order (the hierarchy panel's and
  the file's order) is the sun and the others light nothing (`sun_count` says how many there
  are). With none, the environment's own sun is used. Its `shadows` flag gates the
  environment's.
- **The environment** (`Environment`): the sun to use when no directional light is visible
  (`sun_toward`, `sun_color`, `sun_intensity`) and a `render.Lighting` (sky, ambient,
  exposure, the camera's lens, volumetric fog, screen-space global illumination and reflections, shadows, cascades, clusters). `apply_environment` pushes it; it is not
  part of `sync_render`, so a host that frames its own lighting (eng.assetdb's thumbnails) keeps
  it. `clear` (and so every load) resets it to `default_environment()`, the renderer's defaults.
- **Terrain.** `Environment.terrain` names a `.lterrain` file (`"terrain"` in a file, left out when
  there is none). The scene only names it: `eng.terrain.mount` loads it, puts its ground in
  `World.ground`, where colliders and picking find it, and shows it. See
  [eng.terrain](../terrain/README.md).
- **Focus.** `Environment.focus` is an entity the camera keeps in focus: `apply_environment`
  gives the renderer the middle of its mesh's bounds (or its position). With none, or one that
  is gone, `lighting.focus_distance` holds. Files save it by the entity's row (`"focus"`).
- **Flicker.** A point or spot light with `flicker` over 0 burns like a fire: `intensity` is the
  brightest it gets, 0.3 suits a torch, and each light goes its own way (`flicker_at`). It follows
  `render.scene_seconds`, so it stands still when the game does. Directional lights do not flicker.
- **Limits.** The renderer shadows only the sun: point and spot lights keep and save their
  `shadows` flag but cast no shadow yet.
- **Snapshots** copy the lights and the environment; a restore writes every restored light again.

Fog fields are optional. Missing `fog_density` defaults to zero (off).
`fog_albedo` uses normalized sRGB channels like `ambient`. See
[Volumetric fog](../render/README.md#volumetric-fog) for units and filtering.

`clouds` is the name of a whole sky (`"fair"`, `"storm"`...) or a list of up to four layers,
`{"kind": "cumulus", "coverage": 0.4, ...}`, whose missing members are what the kind usually has;
files without it have none. A layer's `material` names a cloud material of the project's library,
with its parameters as a fog volume's. See [Clouds](../render/README.md#clouds).

`mist` and `mist_amount`, `mist_level`, `mist_softness`, `mist_color`, `mist_patches`,
`mist_patch_size`, `mist_drift`, `mist_pooling`, `mist_grade` and `mist_base` are the mist that lies
in valleys out to the horizon; files without them have none. `mist_clear` thins it near the camera.
`mist_edge`, `mist_edge_width`, `mist_edge_height`, `mist_edge_amount` and `mist_edge_open` (a list
of `"west"`, `"east"`, `"north"`, `"south"`) are the bank that hides the terrain's border. See
[Mist](../render/README.md#mist).

A game can keep places from sight under the same bank (`hidden.lane`), with the scene's mist on:

```text
scene.hide_all_land(w);                          // nothing is found yet
scene.show_land(w, at.xz, 40.0 * t, 80.0);       // each tick: it rolls back round a place
let saved = scene.hidden_land(w);                // the game's own bytes, for its save
scene.set_hidden_land(w, saved);
```

`hide_land` and `show_land` only ever add to what they do, so the same circle again changes nothing.
No scene file has any of it, and `scene.clear` opens everything.

## Local fog volumes

An entity can have a `fog` object alongside a mesh or light. `"far": true` shows it at any
distance, with the scene's mist on. The scene holds up
to 32 volumes, including hidden ones. Use `set_fog`, `fog_of`, `has_fog_of` and
`clear_fog`. A new component starts from `default_fog(.box)` or
`default_fog(.sphere)`. After updating transforms, call `apply_environment` as
for global fog. The volume inherits world position, rotation, uniform scale and
visibility. Play snapshots include all volume settings.

```json
{
  "name": "Low mist", "parent": -1, "position": [0, 0.1, 0],
  "fog": {
    "shape": "box", "half": [11, 1.45, 2.5], "density": 0.28,
    "edge": 0.55, "subtract": false, "albedo": [0.52, 0.75, 1],
    "emission": [0, 0, 0], "strength": 1, "period": 6,
    "wind": [0.45, 0.04, 0.13], "erosion": 0.15, "turbulence": 0.35
  }
}
```

A sphere uses `radius` in place of the box's `half` dimensions. Both use local
units. `edge` is a fraction of each half dimension. Local albedo and emission
are linear RGB. Density and emission are per world unit. Noise repeats every
`period` world units and `wind` is world units per second. A missing `strength`
defaults to zero. A subtractive shape removes density and ignores its color.

## Colliders

```lane
var c = scene.default_collider(.capsule);   // .box, .sphere, .capsule, .mesh, .hull
c.radius = 0.4;
scene.set_collider(&w, e, c);               // clamped; clear_collider takes it off
let p = scene.place_collider(&w, e);        // where it is in the world (centre, half, a..b, radius)
```

- **The component** (`collider.lane`): `Collider{ shape, center, half, radius, height, trigger,
  layer, unseen }` by slot (`has_collider`, `colliders`), one per entity, like a light. `center` is in
  the entity's space; the entity's world transform places it and its uniform scale scales it.
  A capsule stands along local Y, `height` between its sphere centres. `.mesh` uses the
  entity's own mesh as static triangles. `.hull` is the convex hull of its mesh and of those
  under it that have no collider or body of their own, so it goes on the root of a model put in
  a scene; it can move. A trigger reports what enters and leaves and blocks
  nothing; `layer` (0..30) is the bit queries mask by. `unseen` keeps the entity's mesh from being
  drawn: a model brings a plain shape as a mesh of its own, and only the shape is run against.
- **Why built in, not reflected.** Reflected components hold up to 12 numbers per entity,
  with no enums, vectors or bools, and only the game that registers them knows them. A
  collider needs a shape enum, vectors and a flag, and the engine itself must read it: the
  editor draws it, `eng.collision.authoring` builds a level from it, and tools query it
  without a game loaded. So it is a built-in component with its own storage, Inspector
  section, gizmos and undo, as lights are. Games read colliders through `eng.collision`, never
  through the scene inside their fixed step.
- **Prefabs.** An instance takes its prefab's collider (or lack of one) until it changes it;
  the change is one override bit for the whole collider, `OVER_COLLIDER`. Snapshots, undo
  and duplicates copy it.
- **Files.** `"collider": { "shape": "box", "center": [0, 0.5, 0], "half": [2, 0.5, 1],
  "trigger": false, "layer": 0 }`; `radius` for spheres and capsules, `height` for
  capsules, `"unseen": true` only when it is. An unknown shape or a layer above 30 is `bad_schema`. Files without colliders load
  as before (still version 1).

## Navigation

The navmesh is made from the colliders ([eng.nav](../nav/README.md)); a scene needs no component
for it. `scene.Nav` (`nav.lane`) says what geometry cannot, one per entity:

- **Agent**: someone who walks. `radius`, `height`, `speed`, `acceleration`, `priority` (who gives
  way: the lower). The mesh is made for the widest and tallest. Its colliders and those under it
  are not ground.
- **Link**: a way that is not walked, from the entity to `to` in its space: `way` 0 drop, 1 jump,
  2 ladder; `both` ways or one; `cost`; `open`.
- **Area**: a box of half size `half` around the entity, turned with it, whose `ground` is 0 ground,
  1 road, 2 slow, 3 danger, 4 door, 5 blocked; `cost` a metre and `open`.

`set_nav` (clamped), `clear_nav`, `nav_of`, `has_nav_of`; every field by a row of one table
(`nav_field`), which the Inspector, the files and the tools share. In files: `"nav": { "kind": "link",
"way": "jump", "to": [0, 0, 3], ... }`. Prefab override: `OVER_NAV`, the whole component.

## Rigid bodies

```lane
var b = scene.default_body();               // dynamic, 1000 kg/m3, friction 0.5, no bounce
b.mass = 20.0;
scene.set_body(&w, e, b);                   // clamped; clear_body takes it off
```

- **The component** (`body.lane`): `RigidBody{ kind, mass, density, friction, restitution,
  gravity, linear_damping, angular_damping, asleep }`, one per entity, built in for the reasons a
  collider is. Its shape is the entity's collider. A collider without a body is the level.
- **Kinds.** `dynamic` is moved by gravity, pushes and what it touches; `kinematic` by the game,
  pushing what is in its way; `fixed` stands still, like the level, with a friction and bounce of
  its own. `mass` 0 takes the mass from `density` and the collider's size.
- **What cannot move:** a model's mesh collider (it can be `fixed`; its hull moves) and a body without a
  collider. The Inspector's Rigid body section says which.
- **Dry hulls** (`dry_hull.lane`): where a ship keeps the water out. A box in the entity's space, `center` and `half` (to the
  middle of its planks), `bow` and `stern` (0 to 1: how much narrower it is at +z and -z), in the file as
  `"dry_hull": { "center": [0, 0, 0], "half": [1.4, 0.6, 4], "bow": 0.9, "stern": 0.25 }`. It goes with the entity; `sync_render` hands
  those that show to the renderer ([eng.water](../water/README.md#ships)). `fitted_dry_hull` starts one from a box collider or the mesh.
- **Water.** In a terrain's lakes and rivers bodies [float or sink](../physics/README.md#water) by
  their density: 1000 kg/m3, the default, is water's own, so it hangs in it. Wood is about 600.
- **The scene only stores it.** [eng.physics.stage](../physics/README.md#scenes-and-games) makes
  the bodies when Play starts and writes their places back; Stop restores the scene.
- **Files.** `"body": { "kind": "dynamic", "density": 600, "friction": 0.6 }`; missing fields have
  their defaults, `mass` is written when it is set. Prefab overrides, snapshots, undo and
  duplicates treat it as they do a collider.

## Joints

```lane
var j = scene.default_joint(.hinge);        // .point, .hinge, .distance
scene.aim_joint(&j, "Frame");               // the other entity, by name; none: the world
j.low = -100.0;
j.high = 100.0;
scene.set_joint(&w, hinge, j);              // clamped; clear_joint takes it off
```

- **The component** (`joint.lane`) goes on an entity of its own under a rigid body, as `Hinge` under
  `Door`: it joins the body it is on or under (`body_above`) to the one its `to` names. The entity's
  place is where the two meet and its Y axis the axle, so the gizmos set a joint up. A body can
  have any number.
- **Kinds.** `point`: the two share the point; `swing` is how far the axle may lean, `low` and
  `high` how far they twist. `hinge`: they turn about the axle only, from `low` to `high`, with a motor
  (`speed`, and `torque`, the most it uses). `distance`: the joint's place stays between `low` and `high`
  metres from the entity `to` names; -1 is the distance they are placed at, and `low` 0 makes a rope.
  Angles are in degrees from the placed pose; -180 to 180 is free.
- **`to` is a name**, looked for beside the joint first and then farther up, so a copy of a whole
  door hangs on its own frame. What it names needs no body: a frame that is only a collider holds still
  and the door passes through it. A model's mesh holds too, but the two touch.
- **The two bodies do not touch each other** unless `collide` is set. `joint_problem` says why a joint
  does nothing, as the Inspector does.
- **Files.** `"joint": { "kind": "hinge", "to": "Frame", "low": -100, "high": 100 }`. Prefab
  overrides, snapshots, undo and duplicates treat it as they do a body.

## Hair

Strands of hair, grown and moved on the GPU ([eng.hair](../hair/README.md)): `scene.set_hair(&w, e, h)`, or Add Hair in
the Inspector. `h.style` is an asset record of kind `.hair` (`scene.add_hair_asset(&w, "assets/hair/hero.hair.glb")`), `h.lock` how wide its
locks are and `h.look` its colors and shape (start from `scene.default_hair()` and `scene.color_hair`).

- **Where.** The entity is where the style's file has its origin. For a character put it on the head's bone;
  `scene.fit_to_bone(&w, hero, "Head")` is the local transform that has a style made around the character where it was made.
- **What it keeps out of.** The head, and of a character its chest and arms, as its skeleton has them; for a head
  without one, the capsule and sphere colliders on its parent and beside it.
- **Its stand-in.** A mesh on the same entity is drawn where strands are not: Quality has hair off, the style
  does not read, or 16 heads of hair are nearer.
- **Files.** `"hair": { "style": 7, "root": [...], "tip": [...], "curl": 6 }`: only what differs from a new one, lengths in the units the
  Inspector shows. Prefab overrides, snapshots, undo and duplicates have it as a whole.
- **Fur** (`h.fur`, from `scene.default_fur()`; Add Fur in the Inspector) grows from the entity's own mesh, skinned or not, and needs no style.
  `h.coat` is its length, `h.density`, `h.lift` and `h.way` what the [guide](../hair/README.md#fur) says; `h.map` and `h.color` are asset records of kind `.texture`
  (`scene.add_coat_picture(&w, "assets/fox_coat.png")`). Without a `color` it has the material's. The 16 nearest bodies have fur, the
  others their mesh as it is. `scene.light_fur(&w, e, color, strength)` gives its edges light, 0 for none; call it as often as you like (`h.edge`,
  `h.edge_color`; Edge light in the Inspector). In a file: `"hair": { "fur": true, "coat_map": 3, "coat": 40, ... }`.
- `eng.hair.stage` reads the styles and draws them, in the editor and in games.

## Decals

Pictures projected onto what is there: dirt, cracks, signs (Add > Decal, the Inspector's Decal section, `scene.set_decal(&w, e, d)`).
The picture is upright in the entity's x and y, is seen from its +z side and goes through its box along z: turn it -90 degrees about x
to lay it on the ground.

- **Material.** Any Standard Surface one. Its color map's alpha is the picture's shape; its color, roughness, metalness and normal map
  go over the surface's own. A decal does not glow.
- **Angle**: how far a surface may be turned from the picture and still show it, so that a sign on a wall does not smear over its edges.
- **Where not.** It lies on all that is solid in its box, characters too, but not on glass, grass, plants or eyes. The path tracer,
  voxel light and what is reflected from off the screen do not have it.
- Of two on one place, the later entity's is on top. `render.MAX_DECALS` at once, of which 256 in view are drawn.
- **Prefabs.** A part's decal and its fog volume are one override: with either changed, both are the scene's own.
- **Files.** `"decal": { "material": 3, "size": [1, 1, 0.5], "opacity": 1, "angle": 75 }`.

## Cloth

Flags, banners and clothes that move ([eng.cloth](../cloth/README.md)): `scene.set_cloth(&w, e, c)`, or the Inspector's
Cloth section. Start from `scene.default_cloth()` for a flag or `scene.default_clothes()` for a cloak. It moves the entity's own mesh.

- **Clothes** (`c.hold = .body`) need a skinned mesh under an entity with an animator; the Inspector says so if it has none.
- **Files.** `"cloth": { "held_at": "top", "wall": true, "weight": 350 }`: only what differs from a new one, in the units the Inspector
  shows. Prefab overrides, snapshots, undo and duplicates have it as a whole.
- `eng.cloth.stage` makes the nets and moves them, in the editor and in games.

## Ragdolls

A character that can fall as rigid bodies: `scene.set_ragdoll(&w, e, scene.Ragdoll{ .. })` on the entity
its animator is on, or Add component, Ragdoll. The bodies are made from its skeleton
([eng.ragdoll](../ragdoll/README.md)), so there is nothing to place.

- **Fields:** `limp` (falls when Play starts; false: when the game says so), `mass`, `thickness`,
  `looseness`, `strength` (these three times a person's), `stiffness` (how much of its strength brakes the
  joints of one that is limp) and `friction`.
- It needs a skeleton like a person's. The Inspector says when it finds none, and the eye menu's
  Colliders draws the parts.
- **Files.** `"ragdoll": { "limp": false, "mass": 110 }`. Prefab overrides, snapshots, undo and duplicates
  treat it as they do a body.

## Sound emitters

```lane
var s = scene.default_sound();                                   // loop, autoplay, 3D, radius 30
s.sound = scene.add_sound_asset(&w, "assets/sounds/hum.wav");    // an asset record of kind .sound
s.radius = 12.0;
scene.set_sound(&w, e, s);                                       // clamped; clear_sound takes it off
```

- **The component** (`sound.lane`): `SoundEmitter{ sound, volume, pitch, looping, autoplay,
  spatial, near, radius, group }` by slot (`has_sound`, `sounds`), one per entity, built in
  like a collider (it names an asset and has flags and an enum, and hosts and tools read it
  with no game loaded). `sound` is an asset record of kind `.sound` (a `.wav`; `NONE` when
  none is chosen; `set_sound` refuses records of other kinds). `spatial` places it at the
  entity (3D: full volume up to `near` metres, silent from `radius`); otherwise it is heard
  everywhere, like music. `group` is `music`, `sfx` or `ui` (eng.audio's groups).
- **Who plays it.** The scene only stores emitters. Hosts play them: eng.game's `SoundHost`
  in the editor's Play and the player starts `autoplay` ones with Play, moves them with their
  entities and stops them with Stop; games start the others with `game.play_emitter`.
- **Prefabs** follow their base's emitter with one override bit, `OVER_SOUND`. Snapshots,
  undo, duplicates and delete-undo carry it.
- **Files.** `"sound": { "asset": 2, "volume": 1, "pitch": 1, "loop": true, "autoplay": true,
  "spatial": true, "near": 1, "radius": 30, "group": "sfx" }` (no `asset` when none is
  chosen) and `{ "kind": "sound", "path": "assets/sounds/hum.wav" }` in `assets`. An asset
  that is not a sound, or an unknown group, is `bad_schema`. Packages ship every `.wav` of
  the project as it is.

## Particle emitters

```lane
var s = scene.default_emitter();                                      // autoplay, size 1, white
s.effect = scene.add_effect_asset(&w, "assets/effects/torch.lfx");    // an asset record of kind .effect
s.tint = f32x3(0.4, 0.6, 1.0);
scene.set_emitter(&w, e, s);                                          // clamped; clear_emitter takes it off
```

- **The component** (`emitter.lane`): `Emitter{ effect, autoplay, size, seed, tint, strength }` by slot
  (`has_emitter`, `emitters`), one per entity. `effect` is an asset record of kind `.effect` (a
  `.lfx`, [eng.particles](../particles/README.md)). `size` multiplies the entity's own scale, and
  `seed` 0 is another each start. `strength` is how much of the effect there is, live: 0 out, 1 all
  of it, up to 2 a flare; a file has it only when it is not 1.
- **Who runs it.** The scene only stores emitters. eng.game's `ParticleHost` runs them, in the
  editor (while editing too) and in the player: `autoplay` ones start with Play and follow their
  entities, a hidden entity's stops, and games start the others with `game.start_particles`.
- **Prefabs** follow their base's emitter with one override bit, `OVER_EMITTER`. Snapshots, undo,
  duplicates and delete-undo carry it.
- **Files.** `"particles": { "asset": 2, "autoplay": true, "size": 1, "seed": 0,
  "tint": [1, 1, 1] }` (no `asset` when none is chosen) and `{ "kind": "effect", "path":
  "assets/effects/torch.lfx" }` in `assets`. An asset that is not an effect is `bad_schema`.

## Animators

```lane
var a = scene.default_animator();                                  // the first clip, looping, autoplay
scene.set_clip_name(&a, "walk");
a.files[0] = scene.add_clip_file(&w, "assets/anims/walk.fbx");     // another file's clips
a.file_count = 1;
scene.set_animator(&w, character, a);
```

- **The component** (`animator.lane`): `Animator{ clip, files, speed, looping, autoplay,
  root_motion }`. It
  moves the skinned meshes of its entity and everything under it, down to the next animator.
  Spawning a model with a skeleton and meshes gives its root one.
- **Its clips** are its model's own and those of `files` (up to 16 model files),
  [fitted](../anim/README.md#clips-from-other-files) to its skeleton: Mixamo's "without skin"
  downloads, a file an animation, or another character's. `file_fit(w, e, i)` says how well. A clip without a name of its own
  (`mixamo.com`, `Take 001`) goes by its file's: `walk.fbx` is `walk`. `clip_count` and
  `clip_label` list them; `find_clip(w, e, name)` gives a game an `anim.ClipRef` to play.
- **Who plays it.** Until a game says otherwise, the component: hosts call `advance_animators`
  each fixed step (Play, the player, the editor's preview). A game that wants more keeps an
  `anim.Playback` of its own and gives it to `set_playback` in `pose`
  ([eng.game](../game/README.md#animation)); from then on the component leaves the entity alone,
  until `restart_animators` (Play, Stop).
  One that blends clips gives `set_mix` an [`anim.Mix`](../anim/README.md#mixes) the same way, its
  clips by `find_clip`'s numbers and its masks from `find_mask(w, e, bones)`; what is on its bones
  follows.
- **State machines** (`machine.lane`). An animator with a `machine` (a `.lanim`,
  `add_machine_asset(w, path)`) plays what [that file](../anim/README.md#state-machines) says,
  instead of `clip`. Hosts read the file (`load_machine(w, id, text, &why)`, again when it changes:
  characters go on where they were). Until a game says otherwise the component steps it, with the
  values it starts with. A game keeps an `anim.Machine` of its own: `find_rig(w, e)` in `configure`
  (null: no machine, or its file or model is not loaded), and `set_machine(w, e, &m, back)` in
  `pose`. `machine_notes` says which clips and bones it names that the character does not have.
  A component that runs its machine moves the entity in Play by states with `"root_motion": true`
  (the animator's own `root_motion` is for `clip`), and `last_event` says which event it passed last.
- **Limbs** (`limb.lane`). A machine's [`"ik"`](../anim/README.md#limbs-feet-on-the-ground-a-hand-on-a-gun-a-look)
  puts feet on the ground, hands on things and turns heads. A game calls it last in `pose`, when
  its characters are where they are drawn:

  ~~~lane
  scene.set_limb_target(w, e, s.look, point);   // s.look = anim.limb_of(rig, "Look"); or name an entity in the file
  let work = scene.LimbWork{ level = &s.level, dt = f.seconds, eye = eye, far = 30.0, .. };
  scene.settle_limbs(w, &work);
  ~~~

  `scene.set_seat(w, e, height, weight)` sits a character that stands down on a chair, a bench or a
  crate of any height; the game eases `weight` from 0 to 1 and back, and what the clip does above the
  hips goes on.
  `far` leaves distant characters to their clips: feet cost about 5 us each on the CPU, two ankles
  and four rays. Bones that a game asks for, and things on them, are where the limbs take them.
  Characters that no game drives get theirs from the host (`authoring.stand`), on the scene's colliders
  as they were when Play began.
- **Root motion.** With `root_motion` on, a clip that goes somewhere (a walk not made "in place", a
  turn) is shown in place, and `advance_animators` moves the entity by what was taken out, so its
  feet land where the clip has them and a loop goes on from where it got to
  ([eng.anim](../anim/README.md#root-motion)). Heights stay in the pose. Clips that end where they
  began are not changed. `preview_animators`, the editor's preview, leaves entities where they are;
  Stop brings them back. Nothing collides: an entity goes where its clip takes it. A game that
  plays the clips itself moves the entity itself ([eng.game](../game/README.md#animation)).
- **Idle faces** (`face.lane`). With `idle_face` on, the eyes look about in quick jumps and the lids blink and follow
  them, over any clip or none. The skeleton needs the joints: `Eye.L`, `LidUpper.L.1` to `.4`, `LidLower.L` and the
  same with `.R` (`samples/hair/make_face_rig.py` makes them for a head). Eyeballs are entities on the eye bones.
  With `Head`, `Neck` and `Chest` it also turns its head and breathes; with `Jaw`, `LipUpper`, `LipLower`,
  `LipCorner.L`, `Cheek.L`, `BrowIn.L` and `BrowOut.L` the mouth and brows move by a millimeter or two.
  `watches_viewer`: it looks at whoever is before it; `lively` 0 to 2; `blinks` a minute. Hosts call
  `step_faces(w, eye, dt)` each frame; the editor does while editing too. A ragdoll's joints are left alone. Lashes and brows
  come along if their hair has `on_skin`. In files: `"idle_face": true, "watches_viewer": true, "lively": 1, "blinks": 14`.
  `smile`, `frown`, `surprise` and `sad`, 0 to 1 each, are what the face shows meanwhile. They mix, and the face goes
  there by itself in a third of a second or so: a game sets them with `set_expression` when something happens. They
  need the joints of the mouth and brows, and crease the skin as those do. Lips open on nothing: a head needs teeth
  of its own for more than a slightly open mouth.
- **Drawing.** `sync_render` tells the renderer what the animators that changed and can be seen
  play; the GPU animates them ([skinned meshes](../render/README.md#skinned-meshes)). A
  paused or hidden character costs nothing. Each skinned entity has its own skinned vertices, and
  the meshes drawn for it are the file's own with an animator taken off (the bind pose).
- **Loading.** `mount_asset` takes a file's skeleton and clips along. `load_animation` takes only
  those, with no renderer: tests, headless runs, and files that only have clips.
  `animation_needs(w, ai)` says which records the animators need.
- **Prefabs** follow their base's animator with one override bit, `OVER_ANIMATOR`. Snapshots,
  undo, duplicates and delete-undo carry it.
- **Files.** `"animator": { "clip": "walk", "files": [2], "speed": 1, "loop": true, "autoplay":
  true }`, and `"root_motion": true` when it is on; `files` are records of kind `file` in `assets`, so packages ship them converted.
  `"machine": 3` is a record of kind `machine` (`{ "kind": "machine", "path": "assets/hero.lanim" }`).
  Scenes without animators load as before (still version 1).

## Bones

```lane
scene.set_parent(&w, sword, character);                  // the character, or anything under it
scene.set_bone(&w, sword, scene.make_bone("RightHand")); // now it follows the hand
let (hand, ok) = scene.bone_transform(&w, character, "RightHand");   // or only ask where it is
let (ends, ok2) = scene.bone_reach(&w, character, eye, ahead);       // the nearest and farthest bone along a view
```

- **An entity on a bone** (`bone.lane`) follows that joint of the nearest animator above it, and so
  does what is under it: meshes, lights, anything. Its local transform is where it sits on the
  bone, and nothing but its owner writes it. `frame_of` is what that transform is relative to.
- **Names** ignore namespaces (`mixamorig:RightHand` is `RightHand`), and find the same bone under
  another tool's name (`hand_r`). A name the character does not have is kept, and the entity follows its parent. `bone_count` and `bone_label` list a
  character's; `character_above` says whose bones an entity can take.
- **Scale** is the parent's, whatever units the skeleton is in; a clip that scales the bone scales
  what is on it by as much.
- **Who places it.** The GPU, which animates the character, also places what is only drawn: an
  entity with nothing but meshes on it and under it. One with a light, sound, collider, fog or particles, or
  with a character or another bone under it, is placed by the CPU, which samples its joint and
  those above it whenever the pose changes. The scene picks, and picks again when that changes.
- **Asking.** `world_transform`, `world_bounds` and `frame_of` are right for both, as of the last
  `update_transforms`. For what the GPU places they sample the joint in the call (about half a
  microsecond), so ask once and keep the answer. `eng.world`'s `world_of` does not know the bone.
- **Cost** of 1,000 characters each holding something (23 joints, a rig each;
  `samples/character --stress`): 0.04 ms of CPU and 0.004 ms of GPU when it is only drawn, about
  0.75 ms of CPU when the CPU places it, before what its light or collider costs. Characters with
  nothing on them cost nothing.
- **Files:** `"bone": "RightHand"` on the entity. Where something sits is its own, like its position,
  so prefabs do not pass it on; snapshots, undo and duplicates carry it.

## `.lscene` format

Human-readable JSON (`SCENE_VERSION = 1`) parsed with `eng.asset.json` and
written with `std.str.Builder`:

```json
{
  "version": 1,
  "environment": {
    "sun_toward": [0.37, 0.74, 0.56], "sun_color": [1.0, 0.97, 0.92], "sun_intensity": 2.7,
    "sky": [0.463, 0.51, 0.584], "ambient": [1, 1, 1], "ambient_intensity": 1.0,
    "wind": 4, "wind_from": 250, "wind_gusts": 0.6,
    "season_center": [0, 0], "season_radius": 0, "season_soft": 4, "season_inside": 0, "season_outside": 0, "wetness": 0,
    "exposure_mode": "manual", "ev100": -0.263034, "exposure_compensation": 0.0,
    "f_stop": 2.8, "shutter": 0.0166667, "iso": 100, "sensor_height": 24, "focus_distance": 10,
    "autofocus": false, "autofocus_speed": 6,
    "depth_of_field": false, "max_blur": 0.04, "aperture_blades": 0,
    "sky_mode": "atmosphere", "air_rayleigh": 1.0, "air_mie": 1.0, "air_ozone": 1.0,
    "air_anisotropy": 0.8, "air_distance": 1.0, "sea_level": 0.0, "sun_size": 0.53,
    "ground_color": [0.584, 0.584, 0.584], "sun_through_air": true,
    "diffuse_gi": "none", "specular_gi": "none",
    "fog_density": 0.022, "fog_height": 0, "fog_falloff": 0.1, "fog_distance": 64,
    "fog_albedo": [0.917647, 0.917647, 0.917647], "fog_anisotropy": 0.35,
    "shadows": true, "shadow_distance": 120, "split_lambda": 0.75, "shadow_back": 200,
    "contact_shadows": false, "contact_length": 0.3, "contact_thickness": 0.05, "voxel_size": 0.2,
    "rough_diffuse": true, "skin_shading": true,
    "cluster_near": 0.5, "cluster_far": 500
  },
  "assets": [{ "kind": "file", "path": "samples/model/data/cases.glb", "bounds": [0, 0, 0, 1] }],
  "materials": [{ "name": "Mat", "base_color": [0.8, 0.8, 0.8, 1.0], "roughness": 0.5, "metallic": 0.0 }],
  "meshes": [{ "asset": 0, "asset_mesh": 0, "bounds": [0, 0, 0, 1] }],
  "entities": [
    {
      "name": "Root",
      "parent": -1,
      "visible": true,
      "position": [0, 0, 0],
      "rotation": [0, 0, 0, 1],
      "scale": 1.0,
      "mesh": 0,
      "material": 0
    },
    {
      "name": "Lamp",
      "parent": 0,
      "visible": true,
      "position": [0, 2, 0],
      "rotation": [0, 0, 0, 1],
      "scale": 1.0,
      "light": { "kind": "spot", "color": [1, 1, 1], "intensity": 10, "range": 8, "inner": 0.35, "outer": 0.6, "shadows": true }
    }
  ]
}
```

`environment` and `light` are optional (files from before lights load with the defaults and
no lights; the version is still 1). Quality settings (`render.Quality`: anti-aliasing,
shadow resolution, stochastic lights and so on) are not the scene's: older files' keys are
ignored, and `dropped_settings(&w)` names those that were not at their default. `sky` and `ambient` are sRGB in 0..1 (stored as RGBA8:
they round trip exactly); light colors are linear. `range` is written for point and spot
lights, `inner`/`outer` (radians) for spots; `kind` is `point`, `spot` or `directional` (an
unknown kind loads as a point light).

**Emission.** `set_material_emission(w, id, color, intensity)` makes a material give off light;
the file then has `"emissive": [r, g, b], "emissive_intensity": n` (linear, left out when never
set, and a model's material keeps the model's emission until it is). `set_material_fuzz(w, id, color,
weight, roughness)` lays fine fibers over one, as on cloth: `"fuzz": { "weight", "color", "roughness" }`. `copy_material` copies one
with its maps and surface, `material_users` counts the entities drawing with one, and
`set_material_asset` hands one to a `.lmat` or back.

**Material files.** A material may come from a `.lmat` file: an asset of kind
`"material"` (`{ "kind": "material", "path": "assets/materials/gold.lmat" }`) and a
material with `"asset": k` naming it (its constants are kept as a fallback). The scene
never uploads such a material or writes its row: whoever owns the shared row (the editor,
through `eng.assetdb.material_row`) hands it in with `set_material_row`, so every entity
using the file draws with the same row. `add_file_material`, `material_file`. In a project,
file paths are written relative to the project's folder (`eng.project.relativize_scene`);
absolute paths still load.

**Model materials.** `mount_asset` makes one material per material of the model, holding
the row's bindless maps, sampler and alpha cutoff (`render.asset_material_row`), so an edit
written with `pack_material` keeps the model's textures and its alpha test. Each names where it came from (`model`, the
asset record, and `model_material`), and the file keeps it:
`{ "name": "mat_3", "base_color": [...], ..., "model": 0, "model_material": 3 }`. A loaded
scene's materials have no maps until the model is mounted again.

**Mounting a loaded scene, and hot reload.** `remount_asset(w, r, asset, mounted)` uploads a
file asset and points its mesh records at its meshes and its model materials at its rows,
maps and sampler, then rebinds its entities: hosts call it for each file asset after
`load_file`, and again when a model was converted again. A loaded scene's model materials
keep the constants the file saved (written by the next `sync_render`); `mount_asset`'s own
take the new file's when the count is unchanged.

Entities are written depth first (parents before children, children and roots in
their order), and `parent` is the parent's position in the `entities` array (`-1`
for roots), so handles never reach a file and a load rebuilds the same order.
Files saved before the move to `eng.world` list entities in slot order, with
parents sometimes after their children; they load the same (entities are made
first, then parented).

## Files

- `scene.lane`: `World`, `Entity`, side tables, ordered hierarchy, visibility, meshes, materials, assets, snapshots.
- `transform.lane`: quaternion wrappers, YXZ Euler conversion, transform access, world/scene bounds.
- `sync.lane`: `pack_material`, `object_of`, `bind_render`, `mount_asset`, `spawn_asset_instances`, `sync_render`.
- `collider.lane`: `Collider`, `set_collider`/`clear_collider`/`collider_of`, `place_collider`.
- `body.lane`: `RigidBody`, `set_body`/`clear_body`/`body_of`.
- `machine.lane`: `add_machine_asset`, `load_machine`, `find_rig`, `set_machine`, `machine_notes`.
- `limb.lane`: `settle_limbs`, `set_limb_target`, `clear_limb_target`, `set_seat`, `limb_shown`.
- `emitter.lane`: `Emitter`, `set_emitter`/`clear_emitter`/`emitter_of`, `add_effect_asset`, `effect_path`.
- `sound.lane`: `SoundEmitter`, `set_sound`/`clear_sound`/`sound_of`, `add_sound_asset`, `sound_path`.
- `light.lane`: `Light`, `Environment`, `set_light`/`clear_light`/`light_of`, `active_sun`, the light sync, `apply_environment`.
- `io.lane`: `.lscene` JSON `write_json` / `read_json` and `save_file` / `load_file`.
- `tests.lane`, `tests_lights.lane`, `tests_models.lane`: `lane test eng/scene` and `lane test --native eng/scene` (the light sync test makes a headless lit renderer and reads a frame back; the model tests convert `samples/model/data/textures.glb` and save and load its materials, and cut an alpha-tested block out of a frame and its shadow).

## Reflected gameplay components

Register game structs on the world before loading a scene. See Arena definitions ([sim/components.lane](../../samples/games/arena/src/sim/components.lane)) and registration ([level/level.lane](../../samples/games/arena/level/level.lane)). Each component has a stable serialized key and an Inspector title. Each field has a Lane name, a default, a required @label and an inclusive @range. The registry reflects these once. It supports up to 32 component types and 12 attached numeric fields per entity. Storage is a presence mask and compact f32 values. Integer fields are u32 with ranges up to 16,777,216 for exact storage. A scene with a component or field the program does not have, or a value out of range, is refused with the entity, component and field. `carry_components` moves an open world's values to a newly registered schema, by component key and field name (the editor's game reload).

~~~json
"components": {
  "player": { "health": 5, "speed": 8 },
  "weapon": { "interval": 18 }
}
~~~

Missing fields use the registered defaults. Unknown, duplicate, out-of-range and mistyped fields are rejected before replacing the world. Ordinary scenes without components remain valid. load_preview is for disposable thumbnail worlds only and skips gameplay data.

Use component_id and has_component, add_component, remove_component and set_field for authoring. Field indices are relative to a component. Read a typed struct with component(T, world, entity, out) when assembling game state. Removing or adding components can move packed values. Keep component indices and field offsets out of serialized data and out of simulation loops.

## Prefabs

prefab.lane. set_prefab marks an entity as a definition others can be based on. set_base(w, e, base) bases e on a prefab: e takes its components (mask and values) and its look (mesh, material, scale) with no overrides, and NO_ENTITY unlinks it. A prefab based on another is a variant; cycles are refused (derives_from). Edit instances with the ordinary setters and call apply_prefabs once per frame and after loading: it copies each base into its instances where they do not override it, bases before instances, and notes new overrides. An override is any change to an instance's value (Components.over: bit i for values[i], then OVER_MESH, OVER_MATERIAL, OVER_SCALE, OVER_COLLIDER); setting it back to the base's value ends it. revert drops every override. field_overridden and base_value serve the Inspector. Components follow the base: an instance cannot add or remove them.

apply_prefabs tells an edit from a base change by what each instance last copied, World.seen, kept outside Components so snapshots and undo entries stay small. Put a whole Components back with set_components (undo, duplicate), which resyncs it; restore_snapshot and read_json resync too.

In a file, a prefab has "prefab": true, and an instance has "base": the base's index in `entities` and "overrides": the bits above. Its components hold its values as last saved. A base that is not a prefab, out of range or in a cycle is bad_ref. Override bits are by packed slot, so changing a component's fields needs a schema version first.

## Prefab files

prefab_file.lane. A `.lprefab` is a scene file with one root whose entities each have a `"part"` number, theirs for good; the root's `"last_part"` is the highest ever given. A placed one is ordinary entities with their own values, so a game needs neither the file nor this code. Each has `Components.link`: the asset record (kind `prefab`), its part and, as OVER_* bits, what is its own.

- `write_prefab` / `read_prefab`: a subtree to text and back. `spawn_prefab` places one, `link_prefab` makes the entities it was written from an instance.
- `follow_prefab` brings an instance in line with its file, but for its own values: changed values, new parts, parts that are gone. Parts deleted from an instance stay deleted. The root's position, rotation and name are always its own.
- `note_overrides` works out what is an instance's own, against the file it last followed. Run it before the file is read again and before a scene is saved.
- In a scene file: `"link": { "prefab": 2, "part": 3, "overrides": 16384 }`.
- Limits: a scene that was not opened and saved since its prefab changed has the old values in a game. Placed prefabs inside a new prefab become plain parts of it. A different set of components is an instance's own as a whole.

