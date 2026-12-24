# eng.audio

Sounds, voices and a mixer, played through WASAPI. No libraries: COM is called from Lane,
WAV files are read in Lane, and the mixer is a Lane kernel.

```lane
let (made, ok) = audio.create(&arena, audio.Desc{ .. });       // ok: the default device opened
var a = made;
defer audio.destroy(&a);
let (boom, _) = audio.load_wav(&a, &scratch, "boom.wav");      // or add_wav(bytes), add_sound(samples, channels, rate)
let v = audio.play(&a, boom, audio.PlayParams{ pan = -0.5, pitch = 1.2, .. });
audio.set_volume(&a, v, 0.5);                                  // set_pan, set_pitch, stop(&a, v, fade_seconds)
audio.set_group_volume(&a, audio.Group.music, 0.3);            // music, sfx, ui, voice; set_master_volume
let hum = audio.play(&a, motor, { spatial = true, position = p, radius = 30.0, looping = true, .. });
audio.set_position(&a, hum, p, velocity);                      // a 3D voice moves (velocity: Doppler)
audio.set_listener(&a, { position = eye, forward = look, up = f32x3(0.0, 1.0, 0.0), velocity = v });
...
audio.update(&a);                                              // once a frame
```

`samples/audio` plays generated sounds (and any .wav named on its command line), with
sliders for the volumes, pan and pitch, a button that starts all 256 voices, a scope and
meters drawn with draw2d, and the mixer's cost and the device's underruns live.
`audio.exe --bench` times the mixer alone (`--3d`: every voice in 3D and moving).

## Music

Long pieces are not sounds of the pool: they stay small in memory and are decoded as they play.

```lane
let (tavern, ok) = audio.load_music(&a, &arena, "tavern.lmus");
audio.play_music(&a, tavern, { fade_in = 1.0, layers = 1, .. });     // only its first layer
audio.set_layer(&a, 1, 1.0, 2.0, .bar);                              // the second joins at the next bar
audio.play_music(&a, night, { when = .bar, fade_out = 2.0, .. });    // now, beat, bar or end
audio.play_music(&a, rest, { when = .end, .. });                     // after what plays; its tail rings on
audio.sting(&a, found, .beat, 1.0, 0.5);                             // over the music, held at half
audio.duck_music(&a, 0.4, 0.3);                                      // while somebody speaks; 1.0 after
let now = audio.music_state(&a);                                     // track, bar, beat, seconds, waiting
```

- **Files** (`codec.lane`, `.lmus`): `encode_music` takes up to four stereo layers of one length,
  the frame each bar starts at, the beats in a bar and named marks, and writes about 1 MB a
  minute a layer (some 140 kbit/s; `quality` moves it by dB). It is an MDCT codec: packets of
  1024 samples as mid and side, rounded in steps a masking model allows in each of 28 bands,
  less where an attack would let the noise be heard before it, coded with rANS against tables
  counted from the file. A packet needs no other to be read. Every offset is checked when the
  file is opened, and a damaged packet is noise, never a read outside the file.
- **The player** (`music.lane`) runs on the mixer thread, in the mixer's clock. Three tracks
  can sound at once, and a sting; what plays last sets the time for changes, which happen
  on the exact output frame. Layers are always in step; a silent one is not decoded and joins
  where the others are. A loop goes round without a seam whatever its length, since the file
  was written with its end running into its start.
- **Volumes**: the music group's and the master's, then the fades (a crossfade holds its
  loudness), then the ducks: the game's and the sting's multiply.
- `from` starts at a bar; `mark_at` and `bar_at` find the bar of a named place, for a cutscene.
- The file's bytes and its tables (some 120 KB) stay in memory for each track: 64 tracks at most,
  never unloaded.

### Speech

A line that is spoken is an `.lmus` file of its own (mono sound on both sides costs next to
nothing more; 24 kHz is enough for a voice):

```lane
let (line, e) = audio.load_speech(&a, "one.lmus");
audio.speak(&a, line, 1.0, 0.08);                  // a line that still sounds fades in 80 ms
audio.stop_speech(&a, 0.15);
let said = audio.music_state(&a).speech_seconds;   // into `speech`, 0 when nobody speaks
```

Lines are read when they are needed onto four shelves that are used again and again, so a game
may have any number of them; `track_file` gives a line's marks (where a phrase starts, to show
its text in time) until its shelf is used again. One line sounds at a time, on two streams of the
player, so that one can be cut short without a click. `Group.voice` is its volume, and that of
sounds of the pool that are speech; nothing ducks it, and it ducks nothing: the game says when.

### Beds

A bed is what a place sounds like all the time: wind, the sea, a full room. It is an `.lmus` file too
(a loop of a minute or two takes 1 to 2 MB, where the pool of sounds would need 40), and one call says
how loud it is from now on:

```lane
audio.set_bed(&a, sea, 0.4, 3.0, 0.0);    // comes in over 3 seconds, from its first bar
audio.set_bed(&a, sea, 0.2, 0.5, 0.0);    // sounds already: down to 0.2 in half a second
audio.set_bed(&a, sea, 0.0, 3.0, 0.0);    // goes; { id = 0 }: every bed goes
```

It may be called every frame (a gust in the wind): a bed that is coming in keeps its pace. `BEDS` (3)
sound at once, so two can cross over with a third that goes; a fourth takes the place of the softest.
A crossfade holds its loudness. Beds belong to `Group.sfx`, do not touch the music's time, and nothing
ducks them: the game gives the volume. `music_state` tells which sound (`bed`) and how loud
(`bed_level`).

## Design

- **Voices are a table.** 256 rows, one column per property (sound, generation, group,
  loop flag, pitch, volume, pan, fade level and rate, the gains reached, the 32.32 cursor
  and step, the sound's base, length and channels). No voice objects.
- **Fixed work.** Every block mixes every row. A row that is not playing points at the
  silent sound 0 with zero gains, so it costs exactly what a playing one costs; nothing
  branches on which voices are live, how many there are or what they play. A block of
  256 playing voices and a block of silence cost the same.
- **The kernel** (`mix_voices`, `mixer.lane`) runs one lane per output frame, and each
  lane sums every voice in voice order:
  - the position at frame f is `pos + f * step` in 32.32 fixed point, done in 32-bit
    pieces (AVX2 has no 64-bit multiply);
  - linear interpolation, or 4-point Catmull-Rom with `Desc{ cubic = true }`;
  - looping wraps with one f32 multiply and a correction, so a loop shorter than a block
    is fine; one-shots read zero past their ends (every sound has a zero frame on each
    side in the pool, so a gather never leaves it and nothing is checked per lane);
  - each voice's gains (volume x group x master x fade x pan) ramp linearly across the
    block from where the last block ended, so changes never click (zipper-free);
  - sums in f32.
- **Deterministic.** Each frame is computed alone from the block's inputs, in a fixed
  order, so the result does not depend on the lane count, the target or how the dispatch
  is split. The tests check the kernel bit for bit against a scalar copy at lane counts
  4, 8, 16 and 64, and `lane test --native` checks the AVX2 code against the interpreter.
- **Pan law.** Constant power for mono sources: left = cos, right = sin of
  (pan + 1) * pi / 4 (-3 dB each in the middle). Stereo sources are balanced: both
  channels at full gain in the middle, the far side fading out by the same curve.
- **Any sample rate.** Sounds keep their own rate; the step is
  `pitch * sound_rate / output_rate`, so resampling is part of the pitch.
- **The limiter.** The block's peak (`reduce_max`, order-free) sets a gain that keeps it
  under 0.95: down at once (a 64-frame ramp), back up with a 200 ms time constant. Then
  a soft clip, the identity up to 0.95, bends what is left towards 1 without reaching it,
  with a continuous slope. Quiet output passes through bit for bit.
- **Commands, not shared state.** `play`, `stop`, `set_*` write a 40-byte command into a
  single-producer, single-consumer ring (1024 entries) and return at once; a full ring
  refuses (and counts `commands_dropped`) rather than blocking. `play` hands out a
  `Voice{ index, generation }` from the game's own view of which voices are free; the
  mixer reports voices that ended (a one-shot's end, a finished fade-out) through a
  second ring, and the game frees them. A stale handle is refused on both sides.
- **The device.** WASAPI shared mode, event-driven (`AUDCLNT_STREAMFLAGS_EVENTCALLBACK`),
  float32 stereo at the default device's own rate; `AUTOCONVERTPCM` lets the audio engine
  map that onto its mix format (more channels, another sample type). `update` reads the
  padding, mixes whole 10 ms blocks until the device is `latency_ms` (40) ahead, and writes
  them with `GetBuffer`/`ReleaseBuffer`.
- **Lost and changed devices.** Any failed call (`AUDCLNT_E_DEVICE_INVALIDATED` when a
  device is unplugged) closes the device and `update` opens the default one again (then
  twice a second until one opens). Once a second `update` asks for the default endpoint's
  id and moves to a new default device. Voices are paused (not mixed) while there is no
  device. These paths have not been tried with a real unplug or a change of default device
  yet, only read through.

## 3D

A voice played with `spatial = true` sits in the world; `pan` is ignored and the listener
(`set_listener`: position, forward, up, velocity; usually the game camera) decides three
numbers per voice, computed before every block by `spatialize` (`spatial.lane`), a kernel
with one lane per row of the voice table:

| | |
|---|---|
| **gain** | 1 up to `near`, then `near / (near + rolloff (d - near))` (inverse distance; `rolloff = 0` keeps 1), times a smoothstep over the last quarter of `radius` to exactly 0 at `radius`; times the cone; times a dip of up to 25 % (-2.5 dB) straight behind the listener |
| **pan** | the sine of the direction's angle off the listener's forward axis (the dot with its right vector), fading to the middle as the emitter comes within `near`, so passing through the listener never flips sides |
| **shift** | Doppler: `(c - v_listener . u) / (c - v_emitter . u)`, `u` from the emitter to the listener, `c` = 343 m/s, both speeds scaled by `doppler` (0: off) and held under c/2; the factor is clamped to 0.5..2 |
| **cone** | `facing` (zero: none), full angles `cone_inner` (full gain) and `cone_outer` (`cone_gain` beyond), linear in the cosine between them |

`prepare_block` folds them into the voice's gains (`level x fade x gain`, panned with the same
constant-power law) and its step (`pitch x shift`), so they ramp across the block like any
other volume change: moving voices never click. A 3D voice's first block starts at its place
(not from the middle). The pass is fixed work like the mixer: every row is computed, and a
voice that is not spatial keeps gain 1, its own pan and shift 1 through selects, so a
non-spatial mix is bit for bit what it was. It uses only `+ - * / sqrt min max`, each lane
reads only its own row and the uniform listener, so it is bit-exact at every lane count;
`tests.lane` checks it against a scalar copy at lane counts 4, 8, 16 and 64 and natively.

`play` sends a 3D voice's place, position, velocity, facing and cone with its start as one
batch (`push_all`: every slot written, then the head moves once), so the mixer never mixes a
block of it at the origin; `set_listener` is one batch too. NaN and infinities from a game
become 0. Stereo sounds work in 3D (balanced, as with `pan`), but mono sounds are what 3D
emitters should use. There is no HRTF, no distance filtering (air absorption) and no
occlusion: a gain and a pan per voice.

### Calling COM from Lane

A COM method is an address in the object's vtable; `com.lane` reads it as an
`extern "C" fn` value (seven `u64`s: `this` and up to six integer or pointer
arguments, which the Win64 convention makes harmless when the method takes
fewer) and calls it. This works in executables and under `lane run` alike.

### The mixer thread

The first `update` starts the mixer on a thread of its own (`cpu.spawn`), so
the `Audio` must stay where it is from then on. The thread waits on the
WASAPI event (once a device period, about 10 ms), applies the commands, mixes
until the device is `latency_ms` (20) ahead, and goes back to waiting; with no
device it looks again every 5 ms. The command and ended rings publish with
`cpu.atomic_store(.release)` and read with `atomic_load(.acquire)`, so a
command is complete before the mixer sees its head. `update` on the game
thread only frees ended voices. `destroy` tells the thread to stop and joins
it. A game loop that stalls (a window drag, a long load) no longer starves the
device.

`Desc{ thread = false }` keeps the old way: `update` mixes on the game thread,
40 ms ahead (the default `latency_ms` then), so a frame of 17 ms has slack.
Without a device (tests, `--bench`) there is no thread either.

## Measured

AMD Ryzen 9 5900X (Zen 3), 48 kHz, 10 ms blocks of 480 frames, 256 voices playing
(looping mono and stereo sounds at pitches 0.5 to 2.5, so every voice resamples):

| `audio.exe --bench` | per 10 ms block, median | p99 | of one core |
|---|---|---|---|
| linear interpolation | ≈ 500 µs | ≈ 600 µs | ≈ 5 % |
| cubic (Catmull-Rom) | ≈ 830 µs | ≈ 1.0–1.5 ms | ≈ 8 % |

With 3D (`audio.exe --bench --3d`: all 256 voices spatial, every voice and the listener moved
before every block, 257 commands a block) the median block is the same within run-to-run noise
(740–890 µs on a busy machine that measured 750–820 µs without); the 3D pass alone is
2.5–2.7 µs a block (≈ 0.3 % of the mix).

The cost does not depend on how many voices play: that is the fixed-work design. In the
sample, next to the renderer, the same blocks average 800–950 µs (caches shared with
drawing); the worst blocks and the p99 vary with what else the machine runs. About half
of the time is the four hardware gathers per voice per gang (two taps, left and right;
about 13 cycles each on Zen 3, bounds check included), and the rest is the position, wrap
and gain arithmetic, about 35 cycles per voice per 8 frames.

The sample with all 256 voices for 67 s (4000 frames): 6664 blocks, no underruns, no late
updates; under the Vulkan validation layer, no messages. `update` itself, with nothing to
mix, is a few microseconds (one `GetCurrentPadding`).

Music (48 kHz stereo files, a minute of each through the mixer's own calls, Release, on a machine
other work shared): one layer takes 29 µs a 10 ms block (0.3 % of a core), two 47 µs, three
128-148 µs (1.3-1.5 %). Each layer decodes a packet (21 ms) at a time, so the time comes in lumps:
in a minute of three layers 1-2 % of the blocks took over 0.5 ms, and the worst 3 to 13 ms.

## Files

- `audio.lane`: the API, the command and ended rings, `update` and `mix_block`.
- `spatial.lane`: 3D: the listener, the per-voice emitter columns and the `spatialize` kernel.
- `mixer.lane`: the voice table, the sound pool, the `mix_voices` and `limit` kernels, pan,
  pitch and the limiter's gain.
- `device.lane`: WASAPI (device enumerator, `IAudioClient`, `IAudioRenderClient`).
- `com.lane`: calling COM methods through the import-slot patch.
- `wav.lane`: RIFF/WAVE: PCM 8/16/24/32-bit, float32, mono or stereo, any rate,
  `WAVE_FORMAT_EXTENSIBLE`. Every offset is checked before it is read; truncated or
  inconsistent files are refused (`WavError`).
- `codec.lane`, `music.lane`: music files and the player (see Music).
- `tests.lane`, `tests_music.lane`: `lane test eng/audio` (about three minutes; `--lanes 8`: one).

## OGG Vorbis

Evaluated for the audio milestone, not written. What it would take, in Lane, with no
libraries:

- **A decoder** (to load `.ogg`): Ogg pages and CRC, the three Vorbis headers, codebook
  unpacking (Huffman trees and lattice/tessellated VQ), floor type 1, residue types 0–2,
  channel coupling, the inverse MDCT and windowed overlap-add. stb_vorbis does it in about
  5,000 lines of C, a third of them for seeking and push-mode APIs we would not need: about
  2,000–2,500 lines of Lane, a few days of work. The hard part is testing: it needs
  reference files from another encoder, and there is none here without downloading one.
- **An encoder** (to bake `.ogg`): everything above in reverse, plus the part that makes
  Vorbis good: a psychoacoustic model, floor fitting, residue quantisation against tuned
  codebooks and bitrate management. libvorbis is about 20,000 lines; a minimal encoder with
  fixed codebooks and a crude floor would be 1,500–2,500 lines and sound worse than a
  reference encoder at the same size. Weeks to make it good.
- **What it buys**: size. A minute of 48 kHz stereo is 11.5 MB as 16-bit WAV, about 1 MB as
  Vorbis. An FPS with a few loops of music and a hundred effects is tens of MB of WAV:
  acceptable today. The mixer decodes every sound whole into its pool, so Vorbis would not
  save memory until streaming exists.

So it was not reasonable then. Music has a codec of its own since (`codec.lane`, about a tenth
of the WAV); a Vorbis decoder would only be for reading other people's files.

## Limits

- 256 voices, 3 groups, stereo output; sounds are mono or stereo.
- Sounds are decoded whole into one pool (`max_samples` f32, 64 MB by default; one that does
  not fit is refused, and `room_problem` says by how much); there is
  no unloading yet (the pool is append-only, like an arena).
- When every voice is busy, `play` returns `NO_VOICE`; nothing is stolen.
- Voices pause while no device is open.

## Next

- A shorter device buffer (now `buffer_ms` 100) and latency, measured against underruns.
- Long ambiences as voices in the world: the music's files, one ring per voice.
- 3D: distance filtering (a one-pole low-pass per voice), occlusion, HRTF.
- Effects: per-group filters (biquads), a send to a reverb.
- Voice stealing by priority and audibility, and virtual voices that keep their cursor
  while silent.
