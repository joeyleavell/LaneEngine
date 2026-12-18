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
audio.set_group_volume(&a, audio.Group.music, 0.3);            // music, sfx, ui; set_master_volume
...
audio.update(&a);                                              // once a frame
```

`samples/audio` plays generated sounds (and any .wav named on its command line), with
sliders for the volumes, pan and pitch, a button that starts all 256 voices, a scope and
meters drawn with draw2d, and the mixer's cost and the device's underruns live.
`audio.exe --bench` times the mixer alone.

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

The cost does not depend on how many voices play: that is the fixed-work design. In the
sample, next to the renderer, the same blocks average 800–950 µs (caches shared with
drawing); the worst blocks and the p99 vary with what else the machine runs. About half
of the time is the four hardware gathers per voice per gang (two taps, left and right;
about 13 cycles each on Zen 3, bounds check included), and the rest is the position, wrap
and gain arithmetic, about 35 cycles per voice per 8 frames.

The sample with all 256 voices for 67 s (4000 frames): 6664 blocks, no underruns, no late
updates; under the Vulkan validation layer, no messages. `update` itself, with nothing to
mix, is a few microseconds (one `GetCurrentPadding`).

## Files

- `audio.lane`: the API, the command and ended rings, `update` and `mix_block`.
- `mixer.lane`: the voice table, the sound pool, the `mix_voices` and `limit` kernels, pan,
  pitch and the limiter's gain.
- `device.lane`: WASAPI (device enumerator, `IAudioClient`, `IAudioRenderClient`).
- `com.lane`: calling COM methods through the import-slot patch.
- `wav.lane`: RIFF/WAVE: PCM 8/16/24/32-bit, float32, mono or stereo, any rate,
  `WAVE_FORMAT_EXTENSIBLE`. Every offset is checked before it is read; truncated or
  inconsistent files are refused (`WavError`).
- `tests.lane`: `lane test eng/audio`.

## Limits

- 256 voices, 3 groups, stereo output; sounds are mono or stereo.
- Sounds are decoded whole into one pool (`max_samples` f32, 64 MB by default); there is
  no unloading yet (the pool is append-only, like an arena).
- When every voice is busy, `play` returns `NO_VOICE`; nothing is stolen.
- Voices pause while no device is open.

## Next

- A shorter device buffer (now `buffer_ms` 100) and latency, measured against underruns.
- Streaming: music and long ambiences decoded a block ahead into a ring per voice instead
  of the pool, so a sound need not fit in memory.
- OGG Vorbis and Opus decoding in Lane (in the asset baker, or streamed).
- 3D: distance attenuation, cone and Doppler as per-voice gain and pitch computed from
  listener and emitter positions each block (an SPMD pass over the voice table).
- Effects: per-group filters (biquads), a send to a reverb, ducking music under dialogue.
- Voice stealing by priority and audibility, and virtual voices that keep their cursor
  while silent.
