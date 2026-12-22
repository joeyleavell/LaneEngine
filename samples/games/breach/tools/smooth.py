"""Measures how smooth Breach looks at the display's own frame rate, in the editor and in
its own executable: the camera's per-frame speed against the steps', the turn per frame,
the rifle's jump in view, frames that held no step. The game logs its last 240 frames
(breach.lane's FrameLog) and shows them through inspect.

    python tools/smooth.py            # the editor (an editor of its own, --pipe breach), then the exe
    python tools/smooth.py poor       # the editor alone, on that connection (good, poor, terrible)

The editor part walks, circle-strafes, pushes into a wall and jumps with play_run (real
time, look each frame). The exe part runs lane-out/breach/breach.exe --walk --frames 360
(strafing right along the start row). Each prints the p95 of how far a frame strays from
the run's median: under 0.01 is smooth.
"""
import json, os, subprocess, sys
from editor_pipe import Editor, SAMPLE
from play import step

KEYS = ["frame_hz", "frames_without_step", "frame_hitches", "frame_speed_vs_steps_p95_off", "frame_turn_p95_off", "frame_rifle_jump_mm"]


def show(name, vals):
    print(f"{name:14} " + "  ".join(f"{k.replace('frame_', '')} {vals[k]}" for k in KEYS))


ed = Editor()
ed.raw("stop")
line = sys.argv[1] if len(sys.argv) > 1 else "perfect"
ed.call("set_players", count=1, connection=line)
step(ed, 1, {})
step(ed, 30, {"hold": ["a"]})
if line != "perfect":
    step(ed, 240, {})   # the line finds its timing
for name, inp in [("walk+turn", {"hold": ["w"], "look": [2, 0]}), ("circle-strafe", {"hold": ["d"], "look": [3, 0]}),
                  ("into a wall", {"hold": ["w", "d"]}), ("jumping", {"hold": ["s", "space"]})]:
    show("editor " + name, ed.raw("play_run", seconds=2, input=inp)["result"]["values"])
ed.raw("stop")
ed.close()
if line != "perfect":
    sys.exit(0)

exe = os.path.join(SAMPLE, "lane-out", "breach", "breach.exe")
out = subprocess.run([exe, "--walk", "--frames", "360"], cwd=os.path.dirname(exe), capture_output=True, text=True).stdout
show("exe walk", json.loads(out.strip().splitlines()[-1]))
