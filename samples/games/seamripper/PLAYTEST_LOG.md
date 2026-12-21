# Playtest log

What felt wrong when the game was played, and what changed because of it. "Bot" is the game's own scripted player (`src/bot.lane`), run natively by `playtest.exe` for whole games and through the editor's tools for screenshots. **Nobody has held a mouse yet**: judgments that need a hand are marked *(needs the user)*.

## The grey room

Played by a bot with a hand's limits (`src/bot.lane`: turn speed, aim error, reaction time;
skill 0 to 1) in `playtest.exe`, five evenings at a time, and by me through `play_step` and
screenshots. Everything was a grey box (`tools/grey.py`).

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
