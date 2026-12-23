# Parade

A character steered by a [state machine](../../../eng/anim/README.md#state-machines), and a crowd with one each. The game ([src/parade.lane](src/parade.lane)) moves capsules and sets nine values, such as how fast one goes ahead and sideways, whether one stands on something, and that one jumped. [assets/figure.lanim](assets/figure.lanim) says what that looks like. No clip is named in the code.

WASD walks, the left mouse button runs, the right one aims (it then walks sideways and backwards, and the arms follow the camera up and down, and the left button then shoots, or strikes whoever is within 1.5 m), Space jumps, E waves, Q reloads, R restarts. Click for mouse look. The body's and the arms' states are at the bottom left.

- `scenes/parade.lscene`: a yard with stairs, two ramps (18 and 36 degrees) and curbs of 5 to 20 cm, and twelve others.
  A third of them are brutes: short legs, long arms, no clips of their own. Two stand guard at the edges of the
  platform (the Post component: put it on any entity).
- `scenes/crowd.lscene`: a thousand others. The crowd's Count and Reach are in the Inspector.

**To try the file:** open [Parade.lproject](Parade.lproject) in the editor, choose Player, and use the values in the Inspector's Animation section. Or change `figure.lanim` in a text editor: characters take it up when it is saved, and an error is shown with its line.

**Its three layers:** Body (moving, a blend of six clips by the speed ahead and to the side; Jump, Fall, Land, Strike), Arms (Aim, Reload, Wave, over the spine and arms only) and Look (the aim's height, added).

**The machine is game state.** A body is its place, its speed and an `anim.Machine`, so a replay reproduces every pose, and the tests put a body back from its packed machine and get the same bits again.

**What the file tells the game.** Feet that come down are `step` events and make the footsteps; a strike's `hit` event is when it lands on whoever is nearest ahead. The strike also carries the character 0.8 m, by its clip (`root_motion`), through the same `move_character` as walking. Both are counted in the body's state, so they are part of a replay, and heard when a frame shows them.

**Falling.** Whom a strike meets falls as a [ragdoll](../../../eng/ragdoll/README.md), and off the platform if that is
where they stood. They lie until they are still, then get up by the clip for the side they lie on. A shot takes
the arm, the leg or the upper body it hits along while its owner walks on; the third one fells. The player does not
fall, and walks through those who lie. In the game it is `knock_down`, `hurt` and `step_fallen`, and it is part of
the state, so a replay has the same falls.

**Limbs.** The file's `ik` puts feet on the stairs, ramps and curbs, turns the player's head where the camera looks (the others look at a player near them) and, while aiming, puts the left hand on the gun: the gun is on the RightHand bone, and its child `Grip` is where the hand goes. The aiming clip only brings the hand near. The Crowd's "Limbs within" is how far from the camera this is done.

**One file for two builds.** `assets/brute.glb` has a skeleton with other proportions, other names (`thigh_l`, not `LeftUpLeg`), bones that point along x and arms that hang at rest. Its animator names `figure.glb` as its clip file and the same `figure.lanim`, whose clips, masks, events and limbs all work on it: the engine [fits them](../../../eng/anim/README.md#clips-from-other-files). The game does one thing for it: a brute's speeds count by its size (0.68), so that its steps fit its strides. The Brutes' share is in the Inspector.

**Source and licence.** [tools/make_assets.py](tools/make_assets.py) generates the figure, the brute, the two sounds, its clips (with [make_character.py](../../../tools/assetc/make_character.py)), the yard and both scenes. Nothing comes from anyone else. They are part of LaneEngine and can go wherever it goes.

Build here with `lane build`, run `lane test src`, play `lane-out\parade\parade.exe` (`--scene scenes/crowd.lscene`: the crowd).
