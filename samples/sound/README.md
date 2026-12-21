# samples/sound: sound effects, songs and 3D sound

An editor project (`Sound.lproject`) whose sounds are all made by Lane recipes
([eng.synth](../../eng/synth/README.md)), a scene with sound emitters, and a small game,
Soundwalk, that walks you among them.

```
lane-out\editor\editor.exe samples\sound\Sound.lproject     # bakes the recipes on open, then Play
cd samples\sound && lane build && lane-out\soundwalk\soundwalk.exe --sound-stats
lane-out\procbake\procbake.exe samples\sound assets\sounds\gunshot.lproc --build   # bake without the editor
```

The `.wav` files are not committed: the asset database bakes every `.lproc` when the
project opens (or `procbake` does), so they never go stale against their recipes.
`baked/` keeps the two songs as baked and every sound's picture, for reading without
building anything.

## The recipes (`assets/recipes`)

| Recipe (`.lproc`) | What | Parameters |
|---|---|---|
| `gunshot` | a highpassed crack, a bandpassed blast, a falling 170→42 Hz thump, the room | length, punch, brightness, tail, size |
| `plasma_bolt` | an FM zap falling in pitch through a resonant sweep, with fizz | pitch, length, buzz (FM index), fizz |
| `impact` | a burst, a thud and four inharmonic ringing modes (metal or stone) | weight, metal ring, length, ring pitch |
| `footstep` (`footstep_2`: another seed) | heel, toe, scuff; the seed varies its tone and timing | weight, grit, heel to toe |
| `steam_hiss` | two pink-noise bands with a wavering pressure, stereo, a seamless loop | pitch, flutter, loop length |
| `machine_hum` | mains hum and harmonics, a rotor's beat, bearing whine and rattle, a loop | mains Hz, rotor Hz, whine, rattle, loop length |
| `explosion` | crack, a falling boom, a rumble that darkens, debris crackle, reverb | length, size, debris, room |
| `pressure` (song) | a tense combat loop: E phrygian sixteenth bass, kick, claps, hats, a pad, a bell motif in the second half; 132 BPM, 8 bars | tempo, intensity (drops layers), swing, transpose |
| `drift` (song) | a calm exploration loop in D dorian: strings, sub bass, an arpeggio built from scale degrees in code, rim clicks; 84 BPM, 8 bars | tempo, brightness |

Both songs loop without a seam (their release and reverb tails wrap onto bar 1).

## The scene and the game

`scenes/yard.lscene`: a generator (the hum, 3D, silent past 20 m), a steam vent (the
hiss, 12 m), a drone flying circles at 14 m/s (the hum at 2.5x pitch, so it passes you
with Doppler), and the music (`drift`, not placed, the music group). They are the engine's
own sound emitters: the editor's Play and the player start them, move them with their
entities and stop them.

Soundwalk (`src/soundwalk.lane`) is first person: W/S walk (footsteps, alternating two
bakes), A/D turn, E fires (the gunshot at the muzzle and a plasma bolt that flies away at
40 m/s, its voice moved each step), Q sets off the explosion 25 m ahead, R restarts. The
listener is the camera. The game's sounds go through `game.Audio` (`bind_audio`,
`find_sound`, `play_sound`, `play_at`, `move_sound`); none of them touch its state, so its
replays and digests are the same with or without sound.
