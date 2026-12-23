# eng.synth: sounds and music from Lane code

Sound effects and songs are recipes: Lane code that writes samples, baked offline into
`.wav` files by the asset database (or `tools/procbake`), like texture and mesh
recipes ([eng.procgen](../procgen/README.md#sound-recipes)). No samples, no soundbanks, no
libraries: oscillators, noise, envelopes, filters, FM, distortion, delay and reverb, and
on top of them instruments, patterns and songs. A recipe gives the same bytes wherever it
runs. Agents cannot hear, so every bake also gives a picture and numbers to judge it by.

```lane
import eng.synth;

pub struct Shot { @range(0.3, 2.5) @label("Length") length: f32 = 1.1, @range(0.0, 2.0) @label("Punch") punch: f32 = 1.0 }

fn shot(s: *synth.Sound, p: *const Shot)
{
    synth.begin(s, p.length, 1);                          // seconds, channels
    var crack = synth.highpass(s, 2000.0, 0.8);
    var thump = synth.osc(s);
    for (i in 0..s.frames)
    {
        let t = synth.time(s, i);
        let n = synth.noise(s.seed, i);
        let c = synth.run(&crack, n) * synth.decay(t, 0.035);              // -60 dB at 35 ms
        let k = synth.sine(&thump, synth.sweep(t, 170.0, 42.0, 0.06)) * synth.decay(t, 0.3);
        synth.set(s, i, synth.drive(c * 2.4 + k * p.punch * 0.55, 1.8));
    }
    synth.normalize(s, -1.0);                             // peak at -1 dBFS
}
fn shot_sound(s: *synth.Sound, p: *const void) { shot(s, ptr_cast(Shot, p)); }

// in the recipe library's lane_procgen:
pg.sound(Shot, r, "gunshot", Shot{ .. }, shot_sound);
```

## The parts

| | |
|---|---|
| **Sound** (`sound.lane`) | `begin(s, seconds, channels)`, `time`, `frame_at`, `set`/`set2`/`add`/`add2`/`get`, `pan_gains` (constant power), `normalize(s, db)`, `scale`, `fade`, `trim(s, db)` (drop a silent tail), `make_loop(s, seconds)` (crossfade the end over the start: a seamless loop), `layer` and `mix` (render parts apart, mix them in), `fail(s, why)` (the bake reports it). `s.seed` is the `.lproc`'s seed, `s.arena` is the recipe's. |
| **Oscillators** (`osc.lane`) | `Osc` (a phase; frequency may change every sample): `sine`, `saw`, `square`, `pulse` (band-limited with PolyBLEP), `triangle`, `sine_pm` (phase modulation), `Fm` + `fm_run(hz, ratio, index)` (two-operator FM). `osc_at` starts at a phase. |
| **Noise** | `noise(seed, i)` (white, a hash: the same wherever it is computed), `Pink`/`pink_run`, `Brown`/`brown_run`, `stepped_noise(seed, t, hz)` (sample and hold); `Rng`, `rng`, `next`, `range`. |
| **Envelopes** | functions of time: `decay(t, seconds)` (to -60 dB at `seconds`), `hit(t, attack, seconds)`, `adsr(t, held, a, d, s, r)`, `ramp(t, t0, t1)`, `sweep(t, f0, f1, seconds)` (an even glide in pitch), `lfo(t, hz)`. |
| **Filters** (`filter.lane`) | `Biquad` (RBJ: `lowpass`, `highpass`, `bandpass`, `biquad(s, .notch/.peak/.lowshelf/.highshelf, hz, q, gain_db)`, `tune`, `run`), `Svf` (`svf_run(f, x, hz, q)`, stable when swept every sample; `.low`, `.band`, `.high`), `OnePole`, `DcBlock`. |
| **Effects** (`fx.lane`) | `drive`, `soft_clip`, `hard_clip`, `fold`, `crush`; `Delay` (`delay`, `tap`, `push`, `echo`); `Reverb` (Freeverb's tuning: 8 combs and 4 all-passes a channel; `reverb`, `reverb_run`, `add_reverb(s, room, damp, wet)`). |
| **Math** (`math.lane`) | `sin_turns`, `cos_turns`, `exp2`, `log2`, `exp`, `tanh`, `db_to_gain`, `gain_to_db`, `note_hz`, `hash`: made of + - * / floor only (see Determinism). |
| **Music** (`music.lane`) | below. |
| **Files and judging** | `wav_bytes` (16-bit PCM, a stamp chunk, a `smpl` loop), `sound_hash`, `from_wav`, `analyze`, `preview`, `append_stats` (`wav.lane`, `analyze.lane`, `preview.lane`). |

## Music

A song is ordinary Lane: instruments (presets of a synth voice, or your own function),
patterns written as text, placed on bars, rendered offline.

```lane
fn tense(s: *synth.Sound, p: *const Tense)
{
    var g = synth.song(s, p.bpm, 4);                           // beats a minute, beats a bar
    let bass = synth.instrument(&g, synth.bass(.saw));
    let kick = synth.instrument(&g, synth.kick());
    let riff = synth.pattern(&g, "E2 E2 E3 E2 E2 E2 F2 E2 | G2 . F2 - E2 . . .", 4);   // 4 steps a beat
    synth.play(&g, bass, &riff, 0.0, 4);                       // from bar 0, four times
    synth.play_text(&g, kick, "X . . . x . . x x . . . x . . .", 4, 0.0, 8);
    synth.play_chord(&g, pad, synth.note("E3"), .minor, 0.0, 8.0, 0.7);   // beat 0, 8 beats long
    synth.play_note(&g, bell, synth.degree(synth.note("E4"), .phrygian, 3), 6.0, 1.0, 0.8);
    synth.render(&g, 8.0, true);                               // 8 bars, a seamless loop
}
```

- **Pattern text**: a token a step, split by spaces (`|` is for reading). `C4`, `F#3`, `Bb2`
  are notes (A4 is 440 Hz, C4 MIDI 60); `C4+E4+G4` a chord; `-` holds the note before for
  another step; `.` is a rest; `x`, `X`, `o` are drum hits (normal, accent, soft) at the
  instrument's own note; `:0.6` after a token sets its velocity; `x*4` repeats a token. A
  pattern is as long as its steps, rounded up to whole beats. A token that is not one
  makes the bake fail with the reason. `transpose(g, p, semitones)` moves one.
- **Notes**: `note("C#4")`, `chord(root, .minor7, out)`, `degree(root, .dorian, d)`
  (scales: major, minor, harmonic, dorian, mixolydian, lydian, phrygian, pentatonic, blues, chromatic).
- **Instruments**: `bass(wave)`, `sub_bass`, `lead`, `pad`, `pluck`, `bell` (FM),
  `strings`, and drums `kick`, `snare`, `hat(open)`, `clap`, `tom` (pitched), `cymbal`,
  `rim`. Each is an `Instrument`: change its `patch` (two oscillators with unison spread,
  noise, FM, a resonant low-pass with its own envelope and key tracking, ADSR, vibrato, a
  pitch drop, drive) or `drum` fields, its `volume`, `pan` and `reverb` send, or give it a
  `custom` function that writes one note.
- **The song**: `bpm`, `beats_per_bar`, `swing` (every second step late), `reverb_room` and
  `reverb_damp` (the send's reverb), `peak_db` (the master's peak, -1 dBFS). `render(g,
  bars, loops)`: every note through its instrument into a scratch buffer, mixed in at its
  start (panned), the reverb send, then the end either wrapped onto the start (`loops`:
  releases and the reverb's tail continue into bar 1, so the loop has no seam, and the
  `.wav` gets a `smpl` loop) or kept as a ring-out and trimmed.

## Acoustic instruments

[eng.synth.acoustic](acoustic/README.md) has modelled strings, winds, drums and bells, played
from scores written as text by players in a hall or a tavern.

## Judging a sound without hearing it

`bake_asset` (and `procbake`) answer with numbers (`analyze`) and a picture (`preview`):

- **Numbers**: length, peak and RMS (dBFS), integrated loudness (LUFS, ITU-R BS.1770-4:
  K-weighting with the standard's own filter design, 400 ms blocks, the -70 LUFS and
  -10 LU gates), clipped samples, DC offset, onset (first sample within 20 dB of the
  peak), tail (last within 60 dB), spectral centroid (brightness), the share of energy
  under 250 Hz, 250 Hz–4 kHz and above, left-right correlation, and the jump from the
  last frame to the first (a loop's seam).
- **Picture** (1024 x 520): the waveform (min..max per column, the RMS lighter, clipped
  columns red, left over right), a spectrogram (2048-point FFT, Hann window, 30 Hz to
  20 kHz on a log axis, -90..0 dB from dark to yellow) and the loudness over time; faint
  lines mark tenths of a second, seconds or ten seconds. The reply describes the rows.

What to look for: a gunshot or impact starts at 0 (onset) and has energy above 250 Hz
(else it is a thud); a loop's seam is near 0; music sits around -14 LUFS with no clipped
samples; a spectrogram shows notes as horizontal lines, drums as vertical ones.

![The Pressure loop's picture](../../samples/sound/baked/pressure_preview.png)

## Determinism

Lane's `+ - * / sqrt floor` give the same bits in the interpreter and native code, but the
builtin transcendental functions need not. eng.synth uses only the exact operations: its
`sin_turns` (a quarter-turn reduction and a Taylor series, error under 3e-8), `exp2`,
`log2` and `tanh` are polynomials and ratios. Noise is a hash of the sample's index and the
seed. So a recipe bakes the same bytes on any machine, and a song is a function of its
code and its `.lproc`. `examples.lane` has two reference recipes (`demo_hit`: every
oscillator, noise, filter and effect; `demo_song`: patterns, drums, a chord, a scale,
swing, a loop) whose hashes `lane test eng/synth` checks at lane counts 4, 8, 16 and 64,
and `procbake --synth-check` checks in native code: the same constants.

## Measured

AMD Ryzen 9 5900X, the recipe library native (AVX2, one thread), `procbake` (the recipe's
time; the whole bake adds the `.wav`, 1–30 ms):

| Recipe | Length | Recipe |
|---|---:|---:|
| footstep | 0.13 s | 2.6–3.7 ms |
| plasma_bolt | 0.45 s | 6.3 ms |
| impact | 0.7 s | 10–14 ms |
| gunshot | 1.1 s | 12.5–14.6 ms |
| steam_hiss (stereo loop) | 3.0 s | 47 ms |
| machine_hum (loop) | 3.75 s | 49–66 ms |
| explosion (stereo, reverb) | 3.5 s | 77–92 ms |
| drift (song, 8 bars) | 22.9 s | 1.8–2.0 s |
| pressure (song, 8 bars) | 14.5 s | 3.2–3.4 s |

Songs cost about a tenth of real time to a quarter: each note is rendered alone (a pad
chord of three notes with unison 4 and two oscillators runs 24 band-limited oscillators
for 5 s). `demo_song` (1 s at 16 kHz) takes 63 ms natively; the tests run in the
interpreter in seconds.

## Files

- `math.lane`, `sound.lane`, `osc.lane`, `filter.lane`, `fx.lane`: synthesis.
- `music.lane`: notes, scales, chords, instruments, patterns, songs.
- `wav.lane`, `analyze.lane`, `preview.lane`: files, numbers, pictures.
- `examples.lane`: the reference recipes; `tests.lane`: `lane test eng/synth`.

## Limits and next

- Rendering is offline: a song is a `.wav` played by eng.audio (no live sequencing, no
  stems or layers that a game mixes up and down yet; bake variations with parameters, as
  `pressure`'s Intensity does).
- Notes render one after another on one thread; rendering them on several (they are
  independent, mixed in a fixed order) would make long songs several times faster.
- No sample playback inside recipes (a recipe cannot load a `.wav` to layer), no
  convolution reverb, no per-note glide.
- OGG Vorbis: see the [audio README](../audio/README.md#ogg-vorbis).
