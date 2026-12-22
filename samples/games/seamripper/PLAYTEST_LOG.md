# Playtest log

What felt wrong when the game was played, and what changed because of it. "Bot" is the game's own scripted player (`src/bot.lane`), run natively by `playtest.exe` for whole games and through the editor's tools for screenshots. **Nobody has held a mouse yet**: judgments that need a hand are marked *(needs the user)*.

## The grey room

Played by a bot with a hand's limits (`src/bot.lane`: turn speed, aim error, reaction time;
skill 0 to 1) in `playtest.exe`, five evenings at a time, and by me through `play_step` and
screenshots. Everything was a grey box.

| What felt wrong | What I changed |
|---|---|
| Recoil arrived late: the view peaked 75 ms after the shot, so shots felt soft | The kick jumps to its peak in 25 ms and comes down slowly; one spring cannot do both |
| The hook underpaid. A soldier took four body shots, or a shot and two cuts, so a plain shooter's habits (shoot, reload by pulling) worked as well: 1.3 cuts a pull, a third of the kills by thread, 226 s an evening and no damage worth the name | A needle through a puppet and its pull is exactly a kill (26 + 55 against 76); three needles do it by hand. Nearly twice the cast, more at once |
| Nobody stood in line, so there was nothing to line up | Soldiers often come down as a chorus line of three, side by side: walk to the end of the row |
| Half the kills are now by thread, and a bot that never pulls on purpose takes 20-40% longer | kept |
| Ovation sat at x4 from the second wave on: a meter that is always full says nothing | Gains halved, drains sooner; x4 and the rose (3-4 an evening, from 8) now follow a run of good pulls |
| Threads leaving the gun were as thick as a finger on screen | Thin at the muzzle, full thickness 5 m out |
| The marionette on her knees alone stamped every 1.9 s: a player who misses jumps died in 15 s, fifty times in a row | Stamps further apart, 13 damage from 15, and strings already cut stay cut after a death |

Evenings after this: skill 0 (slow, shaky): 300-435 s, some deaths; 0.5: 265-304 s; 1.0: about 250 s.
A person reads, looks around and misses more than the bot, so I expect 6 to 9 minutes.

## The theatre

The same bot on the finished stage, watched as contact sheets (`tools/watch.py`), single pictures (`tools/shots.py`) and whole evenings in numbers.

| What felt wrong | What I changed |
|---|---|
| The stage looked milky and dark at once: fog over everything, puppets grey against grey | Brighter lamps with less fog, fill light on the stage, a darker house. The cast now reads against the scenery in every act |
| You could walk off into the wings and be shot at from there | The wings are solid, and masking curtains hide them |
| The house above the lamps was a black hole | It has a ceiling, a chandelier and boxes |
| Ink on the glass looked like a flat black shape, and hid too much | Redrawn as splats of several sizes that run and dry, thickest away from the crosshair |
| In an interval a patch's card could hang half off the screen | Cards stay inside the picture |
| Three stars went to a careless evening, so four and five meant little | 45,000 and 60,000 points, and five stars also need under 100 damage taken |
| The parade tune was silent: its second stem never loaded, and nothing complained | Smaller stems, and the band starts again until both parts sound |
| The mix sat at its ceiling in busy fights | Effects down to 0.82 |
| A second evening was not quite the first: a jump, a zip or the gun's sway carried over | Everything a player had is cleared, and a test compares two evenings |
| The string bars and their names lay over the marionette's face and could not be read | They are a card of their own, at the bottom |
| When she slammed, her hand left her arm behind | The arm stretches to it |
| *The user, on the tree and backstage:* a ton of z-fighting | Sheets of two colors lay in one plane: the tree's crown and its turned copy, the sea rocks' snow, and in the editor the three acts' backdrops. All moved apart, and a test looks for it. Still pictures had hidden it from me |
| A click in the last fight's rush could skip the notices | They stay five seconds before a click goes on |

The bot now finishes in 240-305 s at skill 0.5, about half its kills by thread, with 3 to 5 stars. The slowest, shakiest bot takes 300-390 s and sometimes loses an act.

## What still needs the user

Scripted play measures when things happen. It cannot say how they feel.

- **The mouse in the hand**: sensitivity, how the recoil climbs, whether the pull lands as hard as it looks.
- **Sound and music by ear**: I judged them by waveform, spectrum and peak level, never by listening. Balance, harshness and whether the tunes hold up for ten minutes are open.
- **Difficulty for a person**: a bot does not panic or get lost. My guess is 6 to 9 minutes with a death or two.
- **Whether the pull is understood** from the prologue's three dummies alone.
- **Comfort**: camera kick, the ink and the freeze on a big cut.
