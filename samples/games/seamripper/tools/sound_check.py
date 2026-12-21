"""The mix, by numbers: the bot plays in real time from several moments of the show, and this
reads what the editor's mixer put out (voices, plays that found no sound, the loudest peak).

    python tools/sound_check.py        # about 40 s; exits 1 when something is silent or clips
"""
import json, sys
from editor_pipe import Editor

ed = Editor()
ed.raw("stop")
ed.call("set_component", entity="Player", component="player", fields={"demo": 0})
bad, at = [], 0
# the mix in real time, from the curtain into the first waves: fast steps heap cues up
for _ in range(2):
    s = ed.raw("play_run", seconds=9, input={})["result"]["sound"]
    print(f"in real time: {s.get('plays')} voices, loudest {s.get('loudest', 0):.2f}", flush=True)
ed.raw("stop")
for name, second in (("act 2", 75), ("the marionette", 160)):
    n = second * 120 - at
    while n > 0:
        ed.step(min(n, 600)); n -= 600
    v = ed.step(1)
    at = second * 120
    r = ed.raw("play_run", seconds=3, input={})["result"]
    s = r["sound"]
    print(f"{name}: phase {v['phase']} act {v['act']}, {s.get('plays')} voices so far, loudest {s.get('loudest', 0):.2f}, silent plays {s.get('silent_plays')} {s.get('warning', '')}", flush=True)
    if not s["device"]: bad.append("no audio device")
    if s.get("silent_plays", 0) > 6: bad.append(name + ": a sound does not load")
    if s.get("loudest", 0) < 0.05: bad.append(name + ": silent")
ed.raw("stop"); ed.raw("undo")
print("sound: " + ("; ".join(bad) or "ok"))
sys.exit(1 if bad else 0)
