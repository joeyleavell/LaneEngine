"""Pictures of the moments that matter, with the bot playing: python tools/shots.py [NAME...]
into .cache/shots: title, act1, act2, interval, boss, swing, notices, dead."""
import sys
from editor_pipe import Editor

want = sys.argv[1:]
ed = Editor()


def show(name, until, extra=0, most=400, every=30, **fields):
    if want and name not in want:
        return
    ed.raw("stop")
    ed.call("set_component", entity="Player", component="player", fields={"demo": 0, **fields})
    v, t = {}, 0
    while t < most * 120:
        v = ed.step(every); t += every
        if until(v):
            break
    if extra:
        v = ed.step(extra)
    v = ed.step(1, shot=name)
    print(name, v["phase"], "act", v["act"], "wave", v["wave"], f"{t / 120:.0f} s", flush=True)
    ed.raw("stop"); ed.raw("undo")


act = lambda n, w: lambda v: v["phase"] == "act" and v["act"] == n and v["wave"] == w
show("title", lambda v: True, 150, demo=60)
show("act1", lambda v: act(1, 4)(v) and v["on_stage"] >= 6 and v["crossing"] >= 1)
show("act2", lambda v: act(2, 4)(v) and v["on_stage"] >= 8 and v["crossing"] >= 1)
show("interval", lambda v: v["phase"] == "interval", 290)
show("boss", lambda v: v["phase"] == "act" and v["act"] == 3, 900)
show("boss2", lambda v: v["phase"] == "act" and v["act"] == 3, 2400)
show("notices", lambda v: v["phase"] == "won", 420)
show("dead", lambda v: v["phase"] == "dead", 200, health=8)
