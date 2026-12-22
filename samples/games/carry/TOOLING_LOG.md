# Carry the Day: tooling log

An AI agent (Claude) designed and built this game in LaneEngine. What the engine and its tools made hard, slow or impossible, ranked by how much fixing it would help the next game.

## Fixed on the way

- **`play_step` did not run the game's `frame` hook.** Anything posed or lit there was frozen, so every stepped screenshot was black. Now each step is a frame.
- **Packages left out what scenes use.** A scene with a surface material's texture could not be packaged at all ("not a .glb"), `.lmat` files and their textures were not shipped, and neither was the material library of a game with its own executable.
- **The player ignored surface materials' textures.** The game's own exe drew the ground without its colour map, though the editor showed it.
- **The character generator meshed a fixed box**, which cut holes in anything wider than a body (a cloak). The box is an argument now.

## Gaps, ranked

1. **No way to make a character in the engine.** No skinned mesh, skeleton or clip can come from a recipe. The walker is a Python script that writes a `.glb`, with poses typed as angles. Its shape is the weakest art here.
2. **Nobody can hear the game.** Tools report voices and peaks, not how a mix sounds. `play_step` also squeezes minutes of sound cues into seconds, so its loudest peak (0.95, the limiter) is not what a player gets. An offline render of a play session to `.wav`, in game time, would let an agent at least look at it.
3. **No terrain.** No heightfield mesh, collider, or ground material with layers. The land is a function the game samples by itself, with its own walking, slopes and sun rays. The baked mesh is 8 MB, and the ground still looks soft close to the camera.
4. **One directional light, and an empty sky.** No moon, stars or clouds. The sun turns into the moon while neither is up, which costs a stretch of near-black night before the moon clears the ridge. The stars are a mesh.
5. **One failed DLL keeps the whole project shut.** A compile error in a recipe stops the editor opening anything. `procbake --build` hides the compiler's message, and it only loads builds made through the coordinator.
6. **Recipes are cut off from each other's data.** They cannot write vertex colours, and a constant table in a module cannot be read by a GPU recipe, so the land map is baked on the CPU and sampled by position.
7. **4,096 row updates a frame.** Enough here with only near plants moving, but it shapes what can sway.
8. **Placing a scene is one request at a time.** The mountain takes 198, and a surface material has to be set on each part of a mesh by its own call.
9. **Text.** Fonts load by Windows path, one size each, ASCII only.
10. **`anim.play` keeps `looping` as the last clip left it.** After a clip that played once, every later walk froze at its last frame. The game sets it itself now; `play` taking it, or a `play_once` beside it, would close the trap. The bot missed it because `inspect` said nothing about the animation, and still pictures cannot show it. It gives the clip and its time now.

## What worked well

- `play_step` with scripted input and `game_state`: a bot walks the whole game in about 30 s and says where the light ran out. Balance was tuned from its log.
- Rebuilding the game takes under a second, and all 64 bakes about 16 s.
- `eng.synth` and `eng.procgen` made every sound and every mesh but the walker.
- Recorded `play_step` requests run again through `--commands` with Vulkan validation on.
