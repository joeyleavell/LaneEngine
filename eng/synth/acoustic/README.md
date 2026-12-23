# eng.synth.acoustic: players in a room

Acoustic instruments modelled from how they work, played by people who breathe and lean on
each other, in a room with walls. Music is text; a piece is rendered offline into a stereo
sound like any other `eng.synth` recipe. No recordings are used.

```lane
import eng.synth;
import eng.synth.acoustic;

var e = acoustic.ensemble(arena, 48000.0, 3, 94.0, acoustic.HALL, 71);   // 3 beats a bar, 94 a minute, a seed
acoustic.key(&e, "D", .dorian);                                         // for ornaments
let harp = acoustic.player(&e, acoustic.harp(), f32x3(5.6, 1.1, 11.6), 0.0);      // where it sits (m), dB
let fiddle = acoustic.player(&e, acoustic.fiddle(), f32x3(7.0, 1.6, 12.0), -2.0);
e.parts[fiddle].leads = true;                                           // the band breathes with this one
var bar = acoustic.write(&e, harp, "mp D3 A3 D4 F A F | C3 G3 C4 E G E |", 0.5, 0.0);   // units of half a beat, from bar 0
acoustic.write(&e, fiddle, "mf < (D5*3 C) (B4 A) | f {B4}C5*4 A4*2, |", 0.5, 0.0);
let s = acoustic.perform(&e, 2.0, false, 4);                            // 2 bars, not a loop, 4 threads
```

## Writing music

| | |
|---|---|
| `D5 F#4 Bb3` | a note, one unit long; without its octave, the one nearest the note before |
| `D3+A+F4`, `&` after it | a chord, rolled upwards |
| `*3 *1.5 /2` | its length in units |
| `-` `.` | hold the note before; silence (`-*2`, `.*4`) |
| `( )` | a slur: one bow, one breath |
| `ppp` .. `fff`, `<` `>` | loudness, and a change until the next one |
| `,` | the end of a phrase: a breath, and the band leans on it |
| `\|` | a bar line. It is checked: a miscounted bar fails the piece and says where |
| `'` `_` `^` `!` | short, full length, accent, strong accent |
| `~` `%` `:0.7` | an ornament (a turn or roll in the key), no vibrato, that share of the loudness |
| `{E5+F}D` | quick notes leaned on before a note |

Drums and feet use `beat(e, part, text, unit, bar, times)`: `x X o` a stroke, a strong and a
soft one, `d` deep in the middle, `r` the rim, `u` the stick's upstroke, `m` muffled, `.`
silence. `tempo(e, bar, bpm)` sets points the tempo moves through; `group` and `lilt` give a
dance its uneven beats (`group = 3, lilt = 0.11` for a jig in eighths). A note out of an
instrument's range fails the piece.

## The instruments

`guitar lute harp cittern dulcimer plucked_bass`, `fiddle viola cello bass`, `low_whistle
wooden_flute`, `melodeon`, `frame_drum hand_drum low_drum`, `hand_bell chime`, `boots`. Each is an
`Instrument` whose fields can be changed; `level` makes a mezzo-forte line of each about as
loud as the others'.

- **Plucked and struck strings** (`plucked.lane`): every partial of a stiff string in its two
  directions, with the place and softness of the touch, courses of two or three strings, a
  hand that stops them, the other strings ringing along.
- **Bowed strings** (`bowed.lane`): waves on a string and the stick and slip of hair on it, at
  four times the sample rate. Attacks, changes of bow and the brightening of a louder stroke
  come out of the physics. An ear keeps it in tune.
- **Winds** (`wind.lane`): the tube's modes blown by an unsteady jet, with chiff and breath.
- **A squeezebox** (`reed.lane`): free reeds that let the wind through in puffs, two to a note and a
  few cents apart, that grow into their swing and share one pair of bellows. It plays chords.
- **Skins and bells** (`struck.lane`): a skin's modes woken by where and how hard it is struck,
  the stick's noise, the shell; a bell's split partials.
- **Bodies** (`body.lane`): wooden resonances written as text, fitted to the average spectrum
  of free recordings.
- **Rooms** (`room.lane`): `HALL` and `TAVERN`, or your own `RoomKind`. First reflections are
  worked out from where each player sits; the tail after them is shared.
- **Players** (`line.lane`, `ensemble.lane`): the first beat of a bar a shade fuller, phrases
  that rise and let go, players a few milliseconds apart in ways that wander, vibrato that
  arrives late. `players = 4` on a part makes a section of four different players.

`perform` evens a piece to `e.lufs` (-18 by default) and holds peaks under -1 dB. For stems,
give parts a `stem`, choose with `e.stems` (a bit each) and pass the full piece's `e.gain` as
`fixed_gain`, so the stems add up to it.

Since nobody listens while it renders: after `perform`, `e.parts[k].rough` says for how long and
where a bowed part did not speak (choked or split into its octave). `e.even` (0.25) is how much
quiet stretches come up and loud ones down over several seconds; `e.warmth` and `e.air` tilt the
whole. `e.parts[k].shift` moves what is written next by semitones.

The bytes depend only on the text and the seed, not on the number of threads. Unlike the rest
of `eng.synth` they are not promised to be the same on every build of the compiler.

## What to know

- A low string under a very soft bow may not start in a real player's hands either: soft notes
  on the cello's and bass's lowest strings are played with a firmer stroke and turned down.
- One 45-second piece with five players takes about 6 s on four threads of a Ryzen 9 5900X.
- `lane test eng/synth/acoustic` takes about a minute.
