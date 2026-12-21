# Building Breach: feedback on the tools, Lane and LaneEngine

Breach was built in one session by an AI agent (Claude), from an empty folder to a playable first-person shooter with tests, through the compiler, the editor's tool pipe and the play tools. These notes were kept as the work went, not reconstructed afterwards. Timings are wall clock on the user's machine (Windows, release compiler `Lane-stages\bin\lane.exe`).

Summary: the inner loop is excellent. Compiling, testing and playing through tools are all fast, and determinism makes tool-driven play reliable. The friction was nearly all in LaneEngine's coverage of first-person games: the camera, the player executable, input, rendering anything that isn't a static mesh. The editor's tooling also had sharp edges: async assets, presentation reload, hidden entities.

## 1. Tooling

### What was smooth

- **Build speed.** The game DLL builds in 0.15 to 0.35 s and the whole project (game, recipes, exe) in about 0.35 s. `lane build --target editor` took 0.9 s wall (0.22 s of it the editor's own module). I never waited on a compile. `lane check` on the game is 0.07 to 0.12 s for 190 files and 68k lines including the engine.
- **`lane test`.** The first version of the gun tests (8 tests × 4 lane counts) ran in 3.4 s. With a test that loads the shipped scene and plays two waves, it takes 16 s. Running every test at four lane counts costs nothing noticeable and is reassuring. On their first run the tests caught four real bugs:
  1. 690 rpm came out as 654 rpm, because the cooldown was quantized to whole 120 Hz steps.
  2. Bloom was decaying between shots of a burst.
  3. A shot fired on the same tick a reload ended.
  4. The regen test was being hit by drones.
- **`tools/samples/check.py`** caught nothing, which is the point: the sample builds outside the engine (6.5 s for Breach; all five samples in 2 min 46 s, 112 s of that Prism's tests).
- **The play tools are the standout.** `play_step` with scripted input plus `game_state` turned playing into a loop I could write. 45 s of game took 8.8 s of wall time in 4-tick chunks. Determinism held: two runs of the same script gave identical kills, shots and scores. Exposing `look_to_drone` (the mouse pixels that would put the aim on the nearest target) through `inspect` made aiming trivial. With `values` in every step's reply I could measure the gun's feel tick by tick (tools/feel.py) instead of eyeballing it. Screenshots with the HUD came back in the same call.
- **procbake** baked 16 meshes, a texture and 16 sounds in 5.4 s. For each sound it prints numbers (LUFS, peak, centroid, energy bands), which is how I noticed the wave alarm at -3 LUFS, far louder than everything else, without hearing it.
- **Error messages** from the compiler were consistently precise: file, line and column, and usually a fix (`use bitcast(i32, x)`, `declare it 'spmd fn' to call it per lane`).

### What was friction, and what wasted time

- **Native reload only reloads the fixed step.** The editor's `build_game` reported `"state": "ok"` after I changed `pose`, `draw` and `hud`, but Play kept running the old presentation code. I spent a round of identical screenshots finding this. The status string says "Build 6 ready (reopen project for full changes)", but nothing in `build_game`'s reply says so. Restarting my editor after every presentation change became routine, about ten times.
- **The editor does not rebuild a stale game when it opens a project.** It only builds when there is no working build or the compiler changed. Opening it after editing `src/` loads the old DLL. `lane build --target game` writes `lane-out/game/`, but the editor loads `lane-out/builds/<n>/` from `lane request build`, so my plain builds never reached it. Twice my new `inspect` values were missing ("KeyError: 'rows_drawn'") for this reason.
- **`--commands` runs before assets are converted.** My first headless scene build (154 commands) failed 130 of them with "That model is not converted yet". Running it again didn't help: the asset database loads its cache in the background and the first frames run commands at once. I wrote a pipe client that polls `asset_status` for every model first (tools/editor_pipe.py). A `wait_assets` command, or making `--commands` wait for the database, would remove this trap.
- **Bug, fixed:** `set_light` replied with two JSON objects back to back (the light, then the entity), so a strict JSON parser failed. My first client hung on it.
- **`save_scene` with a relative path** wrote `breach.lscene` into the project root, not into `scenes/` as the tool's description says. The stray file even made it into my first commit.
- **"No room for that component on this entity".** The 12-number limit on reflected components is per entity, not per component (eng.scene's README says "Reflected components hold up to 12 numbers per entity", which I read as per component). Player (9 numbers) and Gun (10) could not share an entity, so the rifle's tuning lives on three child entities. The error doesn't say what the limit is or how close you are.
- **Model instances keep their mesh on a child.** `create_entity` with a `.glb` makes the named entity plus an `inst_0` child that holds the mesh, so a template entity's own `mesh` is empty. `get_entity`'s `parts` shows this, but only once you know to look.
- **Hidden entities get no GPU mesh or material ids.** The game draws drones, bolts and sparks as rows with the mesh and material of template entities. With the templates hidden, nothing was drawn and nothing was reported. I found it by counting found styles through `inspect`: 0 hidden, 8 visible. Prism's README suggests a hidden template works. The templates now sit visible under the floor.
- **The baked assets' stamp is per library build, not per recipe or source.** Changing one mesh recipe changed the code hash of every baked `.glb` (17 files churned in git for a muzzle-flash tweak). In the verticality pass the editor's own rebuild of an unchanged library re-stamped all 22 again: same recipe, same source hash, same mesh bytes, new `code` (`35b6cd20...` to `8f988f38...`). Every editor session dirties every baked model.
- **Starting the editor from a script:** my Python `Popen` inherited stdout, so `python ... | tail` waited for the editor to exit. My bug, but worth a line in tools/mcp's README ("start it detached").
- **The debugger.** I never needed it. Nothing crashed: no trap in the interpreter, the native DLL, the editor or the exe in the whole session. Everything that went wrong was a logic or tooling issue, which tests, `inspect` values and screenshots found faster than stepping would have.

## 2. The Lane language for gameplay code

### What felt good

- Plain structs of numbers and free functions are a very good fit for gun feel. `gun.lane` is 280 lines of `step_gun(g, r, p, *GunState, GunInput, dt) -> GunEvents`, testable without the engine.
- Vector types (`f32x3`, swizzles, `dot`, `cross`, `select` on vectors) make movement and recoil code short.
- `spmd fn` + `foreach` over eng.table columns is natural for swarms. Steering, bolt-vs-capsule, ray-vs-spheres (with `reduce_min`) and row writing were each a page, and the same code is the scalar fallback.
- f-strings into `str.Builder` for the HUD; `@range`/`@label` on component fields giving the Inspector sliders for free; struct literals with `..` defaults.
- Determinism by construction (no fast-math, fixed reduction order) made the replay-digest test pass the first time.

### What fought me

- **No dereference for pointers to scalars.** `fn rand(s: *u32)` cannot read or write `*s`. The engine's own code uses `slice(s, 1)[0]`. I wrapped the state in `struct Rng { state: u32 }`. Repro:
  ```lane
  fn bump(p: *u32) { p.* += 1; }   // no syntax for this; `slice(p, 1)[0] += 1` works
  ```
- **The `fn` / `spmd fn` split forces duplicates.** `eng.render.data.pack_quat` is a scalar `fn`, so a `foreach` writing render rows cannot call it ("'pack_quat' is a scalar fn, so its arguments must be uniform"). I copied it as an `spmd fn`, and wrote `quat_between` twice (spmd for rows, fn for the HUD). pack.lane's header says the engine does the same ("the pairs are written twice and tested against each other"). Being able to call an `spmd fn` with uniform arguments from `fn` code and get a uniform result (or an `inline`/generic-uniformity function kind) would remove most of this.
- **Sign changes need `bitcast` even for small values.** `i32(w.width / 2)` with a `u32` is refused (L0201, "the sign differs; use bitcast(i32, x)"). This is correct but noisy in window and UI code.
- **No shadowing between locals and functions.** In the recipe registry, `let drone_trim = "assets/materials/drone_trim.lmat";` followed by `pg.built_mesh(..., drone_trim, ...)` fails with "expected fn(*Mesh, *const void), found []const u8" at the call, not at the `let`. A note at the call saying "local `drone_trim` hides function `drone_trim`" would have saved a minute.
- **Missing math:** no `atan2` (I wrote a polynomial one for headings), no `fract`. `tan` exists, though the engine's camera.lane comment still says "no tan() in Lane yet".
- **`pg.params(T, p)` returns a value, not a pointer.** I guessed wrong once; the error was clear.

No compiler bugs and no refusals of valid code, so there is no repro to file.

## 3. LaneEngine as a game environment

### What was missing or awkward

- **First-person camera and viewmodel.** This was the biggest gap.
  - `game.View` is eye, fov and target. It has no roll (shake and lean are pitch and yaw only) and no near plane (fixed at 0.1 in `app.view_of`).
  - There is no viewmodel pass: no separate FOV or depth range for the weapon, and nothing to stop it clipping into walls. I pose scene entities in front of the eye every frame and scale them about the eye by tan(hip/2)/tan(fov/2), so the rifle doesn't grow when the view zooms.
  - The camera moves at the 120 Hz step rate, because `pose` and `view` get no interpolation alpha even though eng.app has `alpha`.
- **Mouse look did not exist.** There was no mouse lock or relative mode anywhere. The editor's Play derived look from the cursor's movement over the viewport, so the cursor ran off the viewport. The standalone player passed no look and no mouse buttons to the game at all. I added `window.lock_mouse` with relative motion, `View.mouse_look`, and lock-on-click / Escape-to-release in the editor and the player.
- **eng.player was not at parity with Play.** Beyond mouse look:
  - It skipped every `.lmat` ("material files are not supported yet"), so every sample with baked materials (Breach, Prism, Lantern) was grey in its own exe. I added `.lmat` loading with textures; surface-material instances still fall back to Standard.
  - It had no way to take a screenshot. I added `--screenshot` so an agent can see it.
  - The editor and the player each have their own input mapping code, so this drift will happen again. A shared "host input" module would prevent it.
- **Input is a fixed button set.** RESTART is hardwired to R, so an FPS's reload has to reuse the button named RESTART. There is no Shift, Ctrl, mouse wheel or number keys, so sprint, crouch and weapon switching are out. eng.app already has named actions; games should be able to declare their own.
- **Rendering anything dynamic is manual:**
  - Uniform scale only, in transforms and render rows. Tracers, decals and walls need baked meshes of the right proportions; a cube can't be stretched into a streak or a wall.
  - No particles, no decals, no transparency (opaque only). Sparks are rows of tiny emissive boxes and bullet holes are flat dark meshes that are hard to see on dark surfaces. A real muzzle flash, smoke or a red dot's glass can't be drawn.
  - Rows need hand-built `ObjectRefs` from a template's mesh and material ids. I wrote the same `refs_of` as Prism and Arena, plus the "mesh is on a child" and "hidden has no ids" fixes. `scene.row_refs(world, entity)` would make this one line.
- **HUD:** one font at one size (19 px), so ammo and score can't be big. The `draw2d` shapes (lines, circles, round rects) were enough for a crosshair, markers and bars.
- **Audio** was easy: `bind_audio`, `find_sound`, `play_sound` with spatial params. Layering three bakes for a shot is just three calls. Sounds are presentation and never touch state, which kept replays exact.
- **Collision** was the best-fitting API. `authoring.add_scene` gives the level from box colliders, `move_character` gives a solid walk with steps, `raycast` handles hitscan, and `nearest_batch` with table columns moves 32 drones and 128 bolts with sphere sweeps in one call each. The batch Queries/Hits column layout matches eng.table's directly. The one thing missing is a ray against a set of moving spheres without building a grid; I wrote a 20-line SPMD pass.
- **eng.table** did its job (three tables, columns into passes). `table.destroy(entity_at(row))` plus a `recount` after every spawn or destroy is boilerplate a `remove_row(table, row)` would save.
- **Docs that helped:** eng.game's README (the Game contract and sound), tools/mcp's "Playing the game", eng.collision's README, eng.procgen's mesh recipe table, and samples/sound's recipes.
- **Docs that misled:**
  - The 12-number limit reads as per component.
  - Prism suggests hidden templates work.
  - The `save_scene` description says relative paths go to `scenes/`.
  - The comment that Lane has no `tan`.

### Verticality: the balcony, stairs, ramp, ledges and drops

A second pass gave the yard a balcony 3.2 m up, with stairs, a ramp, jump-up ledges and open edges, and made the drones use the height. Tests on the balcony's shapes built in code (`stage` in src/tests.lane) and tool-driven walks found these:

- **Stairs down are a ski jump with a box per step.** `move_character` climbs 13 steps of 0.246 m without leaving the ground. Walking down at 6.2 m/s, though, the capsule rides the top step's edge. The edge's normal is steeper than `slope`, so the controller reports not grounded and stops settling, and the player sails down the flight: airborne from z -11.8 to -6.9, landing 3 m below. It settles only a step's worth (0.35 m), and only while grounded. A "stick to ground" probe in the game (`move_character` straight down 0.45 m) didn't help, because it lands on the same edge. The fix that works is the one most games use: the steps are visual and the collider is the slope. A built-in snap-to-ground for walking down, one that treats a step edge under the capsule as ground when there is walkable ground within `step` below it, would make real step colliders usable.
- **My own velocity feedback slowed every climb.** I took the next step's velocity from the distance the controller actually moved, so every step or slope that cost some ground fed back, and the player crawled up stairs at 2 to 4 m/s. Keeping the walk's velocity unless `Move.blocked` gives a steady 5.4 m/s up stairs and ramps. The controller's README could say that `feet` delta is not a velocity to feed back.
- **A sweep that starts in contact hits at t = 0, and my drone slide stopped dead there.** A drone that touched the top of a barrier froze in place for the rest of the wave (in the flat yard too; the balcony fight exposed it: a bot shot at it 301 times through the deck). Sliding the rest of the motion along the contact plane, and moving freely when a sweep starts inside something, fixed it. A `collision.slide_sphere`, the character controller's slide for spheres without the walking rules, would save every game writing this.
- **Drones orbiting the player get pinned when the player is against a wall.** On the balcony, half of each drone's orbit is behind the north wall or under the deck. They now circle a point of open air in front of the player and are kept out from under the deck. This is game logic, but an "open air" query (the nearest point not inside the level, or a coarse occupancy grid) would help any flying AI.
- **The ramp worked first time** both ways, grounded every tick, using a rotated box collider on a turned child entity. So did jumping onto 0.8 m blocks and the 3.2 m drop, whose landing cue and dip settled as expected.
- **Authoring slopes is arithmetic.** A sloped box collider needs its centre pushed down along the turned normal by half its thickness, a child entity for the rotation (a collider takes its entity's rotation), and the same numbers again in the test's level. The editor has no "box from these corners" or "slope between two points".
- **`asset_status` says ready a few frames before `create_entity` can place the model.** 10 of 197 scene commands failed with "not converted yet" after the poll. The runner now retries that error.
- **Timing scripted walks in ticks is easy to get wrong** (100 ticks at 6.2 m/s is 5.2 m, not 10). I chased a "stuck at the stairs" bug that was my arithmetic. A `play_step` option to run until a value condition (`until: {"feet.y": ">= 3.1"}`) would make scripted routes robust.

### After the user played it: flicker, judder and the mouse

The user played the pushed build on a 165 Hz display and found moving "extremely glitchy", "like flickering", and the pointer not following the mouse. My tool-driven play had seen none of it: `play_step` runs whole ticks on a paused clock, so every frame I looked at held exactly the steps I asked for. The play tools had a blind spot over the very thing a player sees first.

Measured, then fixed:

- **The flicker: the editor drew the camera from before its frame's steps and the scene from after them.** `game_frame` read the game's view (`game_camera`), then ran the steps the clock owed, then called `pose`. At 165 Hz over 120 Hz a frame holds a step or none, so on every frame that stepped, the viewmodel (posed from the new state) sat up to a step's travel away from a camera still at the old one, and on the frames that didn't step they agreed. Replayed in a test with that frame pattern, the rifle jumped up to 51 mm against the view from one frame to the next. The editor now reads the view after `pose`.
- **The judder: nothing drew between steps.** eng.game had no way to tell a game where a frame falls between steps (eng.app computed `alpha`, and nothing used it), so 27% of frames repeated the last one: the camera's travel varied 62% from frame to frame, and mouse look only landed on frames that stepped. eng.game now has `Game.frame(Frame)`, called once a frame before `pose`, with `alpha`, the mouse movement since the last step, the frame's time and whether the host has the mouse. Breach keeps its last step's camera and viewmodel, draws between them, turns the view by the look at once, and draws rows back along their velocity. On real 165 Hz frames, measured by its own 240-frame log through `inspect`: the camera's speed stays within 0.3 to 1.5% of the steps' on 95% of frames, turning is exact, and the rifle moves at most 1.4 mm in view. That was in the editor (walking, circle-strafing, into a wall, jumping); `breach.exe` gave the same at 160 Hz.
- **A buzz along walls: my velocity feedback again.** After a blocked step I took the move as the velocity, acceleration crept it back into the wall's skin without touching, and the controller pushed it out: 5 mm in and out every three steps. The walk now keeps the velocity the input asks for and lets the controller slide the whole of it each step. A test checks that a wall slide holds within 1 mm and a corner holds within 0.5 mm.
- **The pointer:**
  - **The cause.** The lock only engaged on a click, nothing on screen said so, and until then both hosts turned the view from the visible pointer's travel, so the pointer wandered across the screen and stopped at its edge. The lock itself hid the pointer with `ShowCursor` alone and read motion from warping it back to the middle, so pointer acceleration applied.
  - **The fix.** Raw mouse input (WM_INPUT) while locked, a null pointer over the window, look only while locked, a "Click to aim" prompt (`Frame.mouse_locked`), `breach.exe` taking the mouse when focused, and the click that takes the mouse not firing.
  - **Not verified with a real mouse.** My `SendInput` check ran while the user was moving their mouse and couldn't engage the lock, so I stopped driving their mouse.
- **The tools now see frames.** `play_run` takes an input (held through the run, look in pixels each frame), so an agent can walk and turn in real time at the display's own rate. `breach.exe --walk --frames N` walks and prints `inspect` at exit. With the game logging its own frames, smoothness is a number an agent can check.
- **Still open:** `breach.exe` has one 60 to 70 ms frame about 1.8 s in (always near step 215), with no sounds baked and nothing in the game happening then. I didn't find it.
- **Measurement pitfalls I hit:** timing frames from after the vsync wait instead of the clock's own reading (9% "jitter" that wasn't there), a scripted walk that ran into a barrier, and a standard deviation swamped by that one hitch. Percentiles against the median, of the camera's speed over the steps' own, are the measure that held.

### No sound in the editor's Play

The user could not hear Breach in the editor; `breach.exe` played fine. Measured, not by ear:

- **The cause.** The editor hands a game its audio when it loads the game's DLL, while the project is still opening. Breach looks its 16 sounds up right then, in `bind_audio`, as eng.game's README suggests. The editor resolves a path through its asset database, which answers only for records already marked ready, and at that moment none were. So all 16 lookups returned `NO_SOUND`, the game kept those handles for good, and every play was dropped with no voice, no count and no message.
- **The measurement.** A new `sound` object in the editor's `game_state` showed `device: true, finds: 16, unresolved: 16, plays: 0, peak: 0` after a second of firing in real time. `breach.exe --sound-stats` showed 19 voices in a 4 s walk, peak 0.30, all 16 found: the player reads the files from disk, so the exe was audible all along.
- **The fix, in the engine:**
  - A lookup that cannot load yet now returns a deferred sound that the host looks up again each time it plays, so it starts playing once the file is loaded.
  - The editor's resolver also loads the `.wav` from disk when the database hasn't got it yet, as the player does.
  - A cold editor now finds all 16 when it binds the game: 93 voices in 2 s of firing, no silent plays, loudest peak 0.96.
- **Silence is now loud:**
  - The host counts lookups, unresolved lookups, plays of no sound and the loudest peak, and tells each failure once through `Resolver.warn`. The editor shows it in the status bar and log; the player prints it, and `--sound-stats` now prints those numbers too.
  - A Play with no audio device says so.
  - `game.play_sound` used to drop `NO_SOUND` before the host saw it, so even a counter there would have read zero. It now passes it through to be counted.
  - `tools/sound_check.py` plays the game in real time and exits 1 when it was silent.
- **Two pitfalls while measuring:**
  - The mixer's `peak` is the last block's, so a report at the end of a run reads 0. The host now keeps the loudest peak since Play began.
  - The editor's tests depend on the working folder: run from a sample's folder, two fail.
- **Compiler refusal (x86 backend):** a struct literal that zero-fills a two-dimensional array field fails with L0701, "not supported by the x86 backend yet: a make of this type (make [128][160]u8)"; the interpreter accepts it. Repro:
  ```lane
  struct Paths { path: [4][8]u8, count: u32 }
  pub fn main() -> i32 { let p = Paths{ count = 1, .. }; return i32(p.count); }   // lane build: L0701
  ```
  Worked around with one flat buffer.

### Mist the gun lights

The user asked for some noisy fog that the gun's light shines through. The engine had all of it:
- `set_fog` added a box volume with noise, wind, erosion and turbulence the first time;
- the froxel fog scatters every point light in the cluster, so the muzzle light (a scene light the game drives for 50 ms) lit the mist on the first try.

What was awkward:
- **Short-lived lights trail.** The fog's history (0.875 by default) smears a 50 ms flash over many frames. The scene sets 0.6. A per-light "transient" flag that bypassed history in its froxels would be better than lowering history everywhere.
- **Emissive is not light.** Drone eyes and bolts are emissive rows and light nothing, fog included. Making them scatter meant 24 light rows of the game's own (`render.add_light` / `set_light` each frame).
- **A trap, now fixed.** `render.add_light` in a game's `reserve` crashed the editor with an access violation. `reserve` runs before the first frame, and lights are written into the frame's upload slot, which didn't exist yet. `set_light` now refuses (false) before the first frame; Breach makes its rows in its first `draw`. Games have object rows in `reserve` but no light rows there: a `reserve_lights` would make it symmetric.
- **Measuring the cost.** The engine's GPU profiler is an editor overlay that tool screenshots leave out. `eng.player --gpu-stats` now prints the median GPU time of a frame and of each pass. Per-pass medians agree between runs to a few microseconds, but whole-frame medians of identical runs swung from 2.2 to 5.2 ms (the GPU's clocks), so compare passes, not frames: fog 0.14 ms, the mist 0.003 ms of it.

### "Click to play", and models re-baked on every open

The user, on a build from before the mouse fixes, thought aiming was broken: nothing said a click was needed first ("thats kinda weird").
- **What had already changed (`325d716`).** The exe took the mouse when focused, and Breach drew "Click to aim" when its host had no mouse.
- **The gap.** The prompt was the game's, so every other first-person game would have had to draw its own.
- **What changed now.** The hosts draw the prompt themselves (`game.draw_mouse_prompt`): the editor over its viewport until a click takes the mouse, and again after Escape; the player after Escape or while not in front. The player also takes the mouse again when its window comes back to the front, even after an Escape.
- **Verified:**
  - a non-scripted Play screenshot shows the prompt over the editor's viewport;
  - `breach.exe --frames 240` reports that it held the mouse for 176 of 240 frames with no click (every frame after its window came to the front).
- **Not verified:** Alt+Tab and Escape with a real keyboard and mouse.

The user's checkout also couldn't fast-forward, because opening Breach in the editor had rewritten its 17 committed `.glb` files.
- **The cause.** A baked model's stamp was a hash of the recipe library's DLL bytes. Those bytes are the same for the same source, compiler and folder, but the editor's coordinator builds into `lane-out/builds/N` and the DLL holds its debug file's path. So every new build number, and any other compiler (the user's editor uses `C:\Development\Lane\bin\lane.exe`), re-stamped and rewrote every model, unchanged.
- **The fix.** Built mesh recipes are now stamped with a hash of what they build from their defaults, computed once per library load (Breach's 22 in a few milliseconds). Four library builds gave byte-identical models; a real edit to the crate re-stamped only `crate.glb`.
- **Still open.** SDF recipes keep the library hash. Committing bakes at all is a choice to revisit: textures and meshes are deterministic, so they could be baked on open like the `.wav` files.

### The mist and the flash were too weak to see

The user, on the mist build: "the fog and/or spotlight for the gun is super weak, cant see any effect". They were right, and my own evidence had misled me:
- **My screenshots overstated it.** The screenshots in the README came from `play_step`, which holds the clock while the editor keeps drawing, so the fog's temporal history converged on a flash that, in real play, lasts 50 ms.
- **On real frames it was barely there.** With the player's new `--hold primary --captures` and [tools/glow.py](tools/glow.py), the mist added 4 points of brightness (of 255) to the air ahead, and a shot lifted it 12 to 15 points over the same shot without mist, smeared over several frames.

Fixed:
- **In the engine's fog.** Injection blended each froxel with its history at a fixed weight, so a short bright light never reached its level and then trailed. It now drops the history in proportion when a cell's light changes by more than about a factor of two (extinction still blends). A shot peaks at +100 to +117 and is back to +6 to +18 before the next; the lamps' steady glow keeps its smoothing at the default history.
- **In the game.** The mist is four times denser, with eroded, drifting billows. The muzzle light is 16 at 13 m a metre ahead of the muzzle, and lives 75 ms with a fast falloff, interpolated between steps.

The lesson for the tools: anything temporal (history, TAA, flashes) must be judged on real frames. `play_step` screenshots can't show it, and they made a weak effect look fine to me. The player's `--hold` and `--captures` exist now for this.

### "I still can't see the flashlight beam"

There was no flashlight. The gun's light was the muzzle flash's point light, which glows round the barrel for 75 ms a shot and never makes a beam. The user expected a weapon light, so the rifle now has one: a shadowed spot under the barrel, Q to switch it.

Its first try left almost nothing in the air (+3 points of brightness ahead; it lit the barrier and little else). The reason is the fog's phase function. A beam pointing away is seen only by light scattered back toward the viewer, and the scene's anisotropy of 0.5 (strongly forward) makes that about 4 to 5 times weaker than isotropic fog. Measured on real frames: anisotropy 0.1 with the light at 60 gave +18, and at 150 gave +28 but bloomed near the gun. The scene is now at 0.1 with the light at 80: +19 standing still, and a burst still peaks at +95 to +125.

For the engine:
- Anisotropy is one number for all the fog. Per-volume or per-light scattering (a light that "shows its beam") would let lamps keep forward halos while weapon lights read from behind.
- The inverse-square falloff puts most of a beam's glow right at the gun. Real weapon lights look like shafts because they are seen from the side, or because games cheat the falloff in fog. A per-light fog intensity or falloff multiplier is the knob that's missing.

## 4. The top 10 improvements, ranked

1. **Hosts should present between steps by default, and the play tools should see real frames.** Breach shipped flickering on any display not at a multiple of 120 Hz, because nothing interpolated, the editor read the camera a frame early, and every tool test ran on whole ticks. `Game.frame` and `play_run` input now exist; a default interpolation of the game's `View` and posed entities would make every game smooth without each writing its own.
2. **Character controller: snap to ground when walking down, and a sphere slide for flyers.** Real step colliders sail off at speed, and every flying AI has to write its own slide (mine froze drones for a whole wave until a balcony exposed it).
3. **A first-person camera path:** view roll, a configurable near plane, interpolated `pose`/`view` (pass `alpha`), and a viewmodel pass with its own FOV and depth range. Every FPS needs this, and the workaround here (scaling the rifle about the eye) only goes so far.
4. **Reload the whole game DLL, or say plainly that only the step reloaded.** Presentation is where feel gets tuned, and a silent "ok" on a reload that changed nothing costs the most time.
5. **Rebuild a stale game when the editor opens a project, and make `lane build` and the editor agree on which build is current.** Opening the editor should never run yesterday's code.
6. **Make `--commands` (and every tool) wait for the asset database, or add `wait_assets`.** Headless scene building failed 85% of its commands for this reason.
7. **One input layer shared by the editor and the player, with game-declared actions** (reload, sprint, crouch, wheel). It prevents player/editor drift like the missing mouse look and gives games keys beyond the fixed six.
8. **Particles, decals and transparency in the renderer.** Sparks, holes, smoke, glass and soft flashes are the vocabulary of a shooter; rows of opaque boxes are a stand-in.
9. **`scene.row_refs(world, entity)`** that resolves a model's child mesh and binds hidden templates. Every sample reimplements it, and two of its failure modes are silent.
10. **Lift the per-entity cap on reflected components, or report it clearly** ("Gun needs 10 numbers; this entity has 9 of 12"). Tuning a weapon wants one entity with all its knobs.

Also worth doing, below the cut: hosts that resolve a game's sounds lazily by design (the editor's silent Play), letting `fn` code call `spmd fn`s with uniform arguments and a pointer dereference in Lane, `atan2` and `fract` in Lane, more than one HUD font size, `table.remove_row`, a stamp per recipe for baked assets, and a `play_step` that runs until a condition.

## What I changed in the engine along the way

All committed separately, with the samples' checks passing:
- `eng.platform.window`: `lock_mouse` and `Window.motion` (relative mouse while locked).
- `eng.game`: `View.mouse_look`.
- `eng.app`: mouse motion from the window's relative motion while locked.
- `eng.player`: mouse look and buttons; mouse lock (click to take, Escape to give back, then quit); `.lmat` materials with textures; `--screenshot F`.
- `editor`: Play takes the mouse on a click when the game asks for mouse look, and the first Escape gives it back. `set_light` replies with one JSON object.
- For a mist you can see: the fog's history drops when a cell's light changes sharply; the player's `--hold` and `--captures`.
- For the prompt and the bakes: `game.draw_mouse_prompt`, drawn by the editor and the player; the player taking the mouse back when it comes to the front; built mesh recipes stamped by what they build.
- For the mist: `render.set_light` refuses before the first frame instead of crashing, and the player's `--gpu-stats`.
- For sound: deferred lookups and their counts and warnings in eng.game's sound host, the editor's resolver falling back to the file, `game_state`'s `sound`, and the player's `--sound-stats` numbers.
- Later, for smoothness and the mouse: `Game.frame` and `Frame` in eng.game. The editor calls it after a frame's steps and reads the camera after `pose`; the player passes `alpha` and the pending look. Raw mouse input and a null pointer while locked; look only while locked; the player taking the mouse on focus; the taking click not a shot. `play_run` takes an input, and the player has `--walk`.

Not verified by hand: the mouse lock itself (it needs a real mouse; the tools' scripted look bypasses it), and the sounds' quality (judged from procbake's numbers and pictures, not by ear).
