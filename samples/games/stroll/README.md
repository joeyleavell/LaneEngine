# Stroll

An animated character to walk about, the smallest use of [eng.anim](../../../eng/anim/README.md) from a game: WASD walks, the left mouse button runs, E waves, R restarts. Its step picks the clip and its speed (so the feet do not slide), [`anim.play`](../../../eng/anim/README.md#playback) crossfades, and the playback is part of the game's state, so replays reproduce every pose. The other three characters are the scene's [animators](../../../eng/scene/README.md#animators), playing with no code. The lantern in the walker's hand is an entity [on its RightHand bone](../../../eng/scene/README.md#bones).

The assets are laid out as Mixamo's downloads are: `assets/character.fbx` is a character with its skin, and `idle.fbx`, `walk.fbx` and `run.fbx` are animations without one, which the animator matches to the character by joint names. To try a Mixamo character, download one and its animations (FBX Binary, 30 fps, In Place for the animations), import them in the editor, and choose them in the Inspector's Animation section. Adobe's terms do not let you pass its raw files on, so keep them out of public repositories.

**Source and licence.** Nothing here comes from Mixamo or anyone else: [make_fbx.py](../../../tools/assetc/make_fbx.py) generates the four files from the figure and motions in [make_character.py](../../../tools/assetc/make_character.py). They are part of LaneEngine and can go wherever it goes.

Like the other samples it is a Lane project of its own ([src/stroll.lane](src/stroll.lane) is all its code). Build here with `lane build`, run `lane test src`, play `lane-out\stroll\stroll.exe`, or open [Stroll.lproject](Stroll.lproject) in the editor and press Play.
