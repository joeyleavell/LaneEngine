"""Checks Breach makes sound in the editor's Play, by numbers: plays it in real time while
firing and walking (play_run), then reads game_state's `sound` (the device, voices started,
plays that found no sound, the output's loudest peak) and exits 1 if it was silent.

    python tools/sound_check.py
"""
import json, sys
from editor_pipe import Editor
from play import step

ed = Editor()
ed.raw("stop")
step(ed, 1, {})
s = ed.raw("play_run", seconds=2, input={"hold": ["primary", "w"]})["result"]["sound"]
ed.raw("stop")
print(json.dumps(s))
problems = []
if not s["device"]:
    problems.append("no audio device")
if s.get("plays", 0) == 0:
    problems.append("no voice started")
if s.get("silent_plays", 0) > 0:
    problems.append(f"{s['silent_plays']} plays found no sound ({s.get('warning', '')})")
if s.get("loudest", 0) < 0.05:
    problems.append(f"the output peaked at {s.get('loudest', 0)}")
print("sound: " + ("; ".join(problems) if problems else f"ok: {s['plays']} voices, loudest peak {s['loudest']:.2f}"))
sys.exit(1 if problems else 0)
