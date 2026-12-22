# Carry the Day: tooling log

An AI agent (Claude) designed and built this game in LaneEngine. What the engine and its tools made hard, slow or impossible, ranked by how much fixing it would help the next game.

## Fixed on the way

- **`play_step` did not run the game's `frame` hook.** Anything posed or lit there was frozen, so every stepped screenshot was black. Now each step is a frame.
- **Packages left out what scenes use.** A scene with a surface material's texture could not be packaged at all ("not a .glb"), `.lmat` files and their textures were not shipped, and neither was the material library of a game with its own executable.
- **The player ignored surface materials' textures.** The game's own exe drew the ground without its colour map, though the editor showed it.
- **The character generator meshed a fixed box**, which cut holes in anything wider than a body (a cloak). The box is an argument now.

## Gaps, ranked

Ranked again after looking back at foliage and water; the old place is in brackets. Terrain moves up because it is behind three complaints at once: the soft ground, the hand-written walking and slopes, and the hand-written scatter.

1. **No way to make a character in the engine.** No skinned mesh, skeleton or clip can come from a recipe. The walker is a Python script that writes a `.glb`, with poses typed as angles. Its shape is the weakest art here. (was 1)
2. **No terrain.** No heightfield mesh, collider, or ground material with layers. The land is a function the game samples by itself, with its own walking, slopes and sun rays. The baked mesh is 8 MB, and the ground still looks soft close to the camera. (was 3)
3. **Plants cannot move, and grass pays for shadows.** A surface material has no vertex stage, so nothing sways. Object rows have no shadow or distance control. Rows can be moved from the game, but only 4,096 a frame. Scattered plants are game code and invisible in the edit view. See [Foliage and water](#foliage-and-water). (new; takes in the old 7)
4. **Nobody can hear the game.** Tools report voices and peaks, not how a mix sounds. `play_step` also squeezes minutes of sound cues into seconds, so its loudest peak (0.95, the limiter) is not what a player gets. An offline render of a play session to `.wav`, in game time, would let an agent at least look at it. (was 2)
5. **One directional light, and an empty sky.** No moon, stars or clouds. The sun turns into the moon while neither is up, which costs a stretch of near-black night before the moon clears the ridge. The stars are a mesh. (was 4)
6. **One failed DLL keeps the whole project shut.** A compile error in a recipe stops the editor opening anything. `procbake --build` hides the compiler's message, and it only loads builds made through the coordinator. (was 5)
7. **Recipes are cut off from each other's data.** They cannot write vertex colours, and a constant table in a module cannot be read by a GPU recipe, so the land map is baked on the CPU and sampled by position. (was 6)
8. **No water surface.** The sea and tarn look good from a distance as an opaque material on a flat sheet, but have no depth, shore or motion. (new)
9. **Placing a scene is one request at a time.** The mountain takes 198, and a surface material has to be set on each part of a mesh by its own call. (was 8)
10. **`anim.play` keeps `looping` as the last clip left it.** After a clip that played once, every later walk froze at its last frame. The game sets it itself now; `play` taking it, or a `play_once` beside it, would close the trap. The bot missed it because `inspect` said nothing about the animation, and still pictures cannot show it. It gives the clip and its time now. (was 10)
11. **Text.** Fonts load by Windows path, one size each, ASCII only. (was 9)

## Foliage and water

Written after the game, from the code and from new measurements. Two corrections first. **Nothing in this game sways:** the first version of this log said "only near plants moving", and that was wrong. **Stop does not clean up:** `clear` in [carry.lane](src/carry.lane) hides only the first 4,032 rows of up to 22,000, so some grass stays in the edit view after Stop (not fixed yet).

### How the plants were built

| Part | Where | Size |
|---|---|---|
| Meshes: 5 tufts, 4 pines, 4 rocks | [nature.lane](assets/recipes/nature.lane) | Tufts 120 to 260 triangles, pines 236 to 344, rocks 1,400 |
| Scatter | [scatter.lane](src/scatter.lane) | 153 lines |
| Material | [plant.lane](assets/shaders/plant.lane) | 64 lines, about 20 of them the look |
| Drawing | `reserve` to `clear` in [carry.lane](src/carry.lane) | About 100 lines |

- **Scatter.** A fixed-seed dice throws 5,200 points over the ground and 26,000 along the trail, and keeps those that pass tests on slope, height, distance to the trail, the tarn, buildings and a noise for patches. About 7,300 stay: 6,400 tufts, 300 pines, 660 rocks. It runs when the scene loads, and pines and larger rocks become obstacles for walking.
- **Drawing.** Two object rows a thing (a mesh part each), copied from template entities in the scene and sent 3,000 rows a frame, so the plants take about 8 frames to arrive. After that they cost no updates.
- **Material.** Colour drifts with world position. Normals are bent toward straight up, or thin blades light like small walls. Blades are modelled on both sides. The game drives frost and, on the seed heads, a night glow, as 64 steps on the template materials.

**Worked around**
- No vertex colours from recipes, so no root-to-tip shade and no bend weight: a blade is one colour all along.
- An object row has no "casts no shadow" flag. Every tuft is drawn into the sun's shadows, and that is most of what grass costs (below). (Since added: `refs.no_shadow`. The tufts use it now, and contact shadows ground them.)
- Plants exist only in Play. The edit view shows a bare mountain, and nothing can be moved, painted or erased by hand. Every change of density was a constant and a new run.

**Wanted and not built**
- **Sway.** I never tried it. A surface material registers a fragment stage only, so there is nowhere to bend a vertex. Turning rows from the game shares 4,096 updates a frame: at two rows a tuft that is under 2,048 tufts of 6,400, moving stiffly. The meshes lean one way instead, as if the wind had been there.
- Grass that parts around the walker, and grass thick enough to be a meadow. The scatter stops 28 m from the trail, and the hills beyond are only painted.
- I set no draw distance or fade, and did not check which LODs the small meshes got.

### How the water was built

[water.lane](assets/shaders/water.lane) is 68 lines on two flat sheets from [made.lane](assets/recipes/made.lane): the sea, 5.2 km across with 2,048 triangles, and the tarn, a 34 m disc of 32. Three layers of moving noise tilt the normal. Waves smaller than a pixel turn into roughness, which is what makes the low sun a road on the sea and not glitter. Reflections are the engine's own (screen space, then sky) and needed no work. The tarn has an `ice` parameter that stills and whitens it over about 8 seconds; walking on the ice is a rule of the game.

**Worked around or given up**
- It is an opaque surface: no depth colour, no seeing the bottom, no refraction. The engine's transparent surfaces do not refract, write depth or receive local shadows, so I did not try them.
- The shore is a hard line, with no foam or wet sand. The water does not know how deep it is. I could have given it the land's height as a map and did not.
- The surface never moves up or down, and nothing floats: the boat is still.
- The tarn shows as thin slivers from the trail. That is my land's shape, not the engine.

### GPU cost

Player at High, 1280 x 720, Radeon RX 7900 XTX, fixed camera, median of 5 runs of 260 frames, with the part removed for comparison. Another session was using the machine and the GPU changed clocks between runs, so each run is scaled to a GTAO pass of 0.100 ms. Read them as relative costs, good to about 0.02 ms. "All" is the sum of the timed passes.

| View | Variant | G-buffer | Sun shadow maps | All |
|---|---|---|---|---|
| Grass by the second lamp | As shipped | 0.276 | 0.311 | 1.37 |
| | No tufts | 0.247 | 0.162 | 1.21 |
| | No pines | 0.267 | 0.271 | 1.34 |
| | No plants or rocks | 0.235 | 0.103 | 1.08 |
| Mostly sea | As shipped | 0.295 | 0.254 | 1.56 |
| | Flat water, no waves | 0.154 | 0.253 | 1.36 |

- Tufts cost 0.17 ms, and 0.15 of it is shadows of things a few centimetres wide.
- The wave noise costs 0.14 ms in the G-buffer with the sea filling about half the view. The shader also works out the ice's cells and clouds for the open sea, where they are multiplied by zero; I did not measure that share.
- Not measured: 1440p or 4K, other GPUs, night, denser grass, CPU time.

### What the engine should own

Smallest version of each that would have been enough here. Efforts are guesses.

1. **Bending in the vertex stage, with wind** (days). One built-in deformation is enough: a bend weight per vertex, a wind direction, strength and gust size in the scene, and a push from a few spheres. It has to run in the G-buffer, the shadow passes and the motion vectors alike, which is why a game cannot add it. The materials proposal already describes it as a geometry program.
2. **A "no shadow" bit, and a draw distance with a fade** (a day or two). `ObjectRefs` has 6 spare bits. By the table, no tuft shadows would give back nearly all that grass costs; keeping them near the camera only would look better.
3. **Vertex colours or one spare value a vertex from recipes** (a day or two). It carries the bend weight and the root-to-tip shade.
4. **Scatter as a scene component** (a week or more). A list of meshes, a density, limits on slope and height, a mask texture, a seed. It draws in the edit view, and gives the game back its placements, for obstacles.
5. **A water surface** (a week or more). A plane or disc with waves, deep and shallow colour by the depth of what is under it, a soft shore edge, and a `height(x, z, t)` a game can ask. Refraction can wait.

**What should stay in the game:** what grows where and why (kept off the trail, a kind to a patch, pines below 88 m); frost and glow following the sun; the ice and when it bears you; the sunleaves, which are a bridge with rules and not foliage; the palette.

### With those tools and a terrain system

- **Built differently.** Most of [land.lane](land/land.lane) (480 lines) and [ground.lane](assets/shaders/ground.lane) (111) would be a height map with a carved path and four ground layers. Those layers would have fixed the ground's softness up close, which I count as the game's worst picture. `scatter.lane` would shrink to a table of rules, and the 100 lines of row handling, with the bug in `clear`, would not exist.
- **Built as well.** Wind that rises as the sun goes, seen in the grass before it is heard. A meadow at the terraces, so that "the old furrows show" is something you see. Grass parting behind the walker. Shallows at the jetty, and Oren's boat moving on them.
- **Kept.** One height function shared by the rules and the picture. The terrain would need to answer height, slope and "can this point see the sun" on the CPU at 120 Hz, because the lantern depends on it. A terrain that lives only on the GPU would not have done.

## What worked well

- `play_step` with scripted input and `game_state`: a bot walks the whole game in about 30 s and says where the light ran out. Balance was tuned from its log.
- Rebuilding the game takes under a second, and all 64 bakes about 16 s.
- `eng.synth` and `eng.procgen` made every sound and every mesh but the walker.
- Recorded `play_step` requests run again through `--commands` with Vulkan validation on.
