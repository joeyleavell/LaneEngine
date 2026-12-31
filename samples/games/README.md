# Sample games

Games bundled with LaneEngine. Each folder is a Lane project of its own, outside the engine's build: its `project.lane` builds `game.dll` from `src/`, which the editor and the engine's player load from the project's working build, and its own executable from `app/main.lane` (three lines: [eng.player](../../eng/player/README.md) with the game compiled in). Package one with `lane-out\player\player.exe Game.lproject --package OUT`. `project.imports` maps `eng` to the engine's modules, the only thing a sample may import besides `std` and its own modules (not `editor`, not another sample).

| Sample | Shows |
|---|---|
| [arena](arena/README.md) | Reflected components, prefabs and variants, eng.table rows in SIMD passes, replays, native reload |
| [spin](spin/README.md) | The smallest game behind eng.game: one component, posing scene entities |
| [stroll](stroll/README.md) | An animated character to walk about: a Mixamo-style FBX character and clips, crossfades from game code, animators that play by themselves |
| [parade](parade/README.md) | A character steered by a state machine in a text file: walking, running, jumping, stairs and ramps, aiming over the legs; and a crowd of a thousand with one each |
| [throng](throng/README.md) | A crowd at home in a level: people who find their way through doors, up stairs and ramps, over gaps and off ledges, round each other, carts, crates and the player (eng.nav), each with a state machine |
| [tumble](tumble/README.md) | Rigid bodies: stacks, a wall and a pile to knock over, a character that pushes crates and rides a lift, balls to throw |
| [joyride](joyride/README.md) | Vehicles: a coupe, a buggy and a six-wheeled truck on a course with a jump, a loop, ice, a seesaw and a bridge |
| [cockpit](cockpit/README.md) | A seat that pitches and rolls, for a headset: the player tilts with the jet and holds its stick in their hand |
| [discgolf](discgolf/README.md) | Disc golf for one to eight: 18 holes in an oak wood and a practice range, joined from the game's own menu. Discs that fly by lift, drag and spin, a basket whose chains catch, a land made, mown and dug by a tool from a list of holes and eng.procgen.places, eng.synth sounds |
| [breach](breach/README.md) | Breach: an AI-built first-person shooter. A rifle with layered recoil, ADS and a red dot, drones and bolts as eng.table rows in SIMD passes and eng.collision batch sweeps, eng.synth sounds, mouse look, built for up to 8 players (a server and clients through packets), and agent play scripts that measure its feel |
| [prism](prism/README.md) | Prism Relay: an AI-built light puzzle on eng.collision raycasts, eng.procgen art and custom surface, volume and post materials |
| [seamripper](seamripper/README.md) | Seam Ripper: an AI-built first-person shooter in a paper toy theatre, where the reload is the best attack. Three acts and a boss, jointed cut-card puppets as render rows, eng.procgen art, eng.synth sounds and a two-stem band that follows the play, a bot that plays whole evenings natively |
| [carry](carry/README.md) | Carry the Day: an AI-built walk up a sea mountain where the sun only moves when you do. A light and sky driven from one number, a procedural land and 7,300 plants as render rows, surface materials, particles, eng.synth music in stems, and a bot that walks the whole game through the play tools |

To start a game of your own, use the editor's File > New Project: it fills the new project from [templates/game](../../templates/game/README.md) (a playable starter with one component). Or copy a sample's folder anywhere and set its `project.imports` to the engine's `eng` folder (an absolute path, or relative to the copy). `python tools/samples/check.py` does exactly that for every sample in a temporary folder outside the engine, then builds it and runs its tests, so a sample that leans on anything but `eng` fails there.

In a sample's folder: `lane request build` (its own build coordinator), `lane test <dir>` for its tests, then open its `.lproject` in the editor. Engine changes that alter the game interface make the editor refuse an older game build: rebuild the sample.
