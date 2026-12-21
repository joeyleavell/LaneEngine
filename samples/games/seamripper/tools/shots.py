"""Pictures of the moments that matter, with the bot playing: python tools/shots.py [--validation] [NAME...]
into .cache/shots: title, act1, act2, interval, boss, swing, notices, dead."""
import math, sys
from editor_pipe import Editor

want = sys.argv[1:]
ed = Editor(args=["--validation"] if "--validation" in want else [])
want = [w for w in want if w != "--validation"]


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


def aim(x, y, z):
    """Turns the player to a point, by the camera the tools report."""
    for _ in range(12):
        view = ed.call("game_state")[0]["view"]
        e, g = view["eye"], view["target"]
        turn = lambda dx, dz: math.atan2(dx, -dz)
        up = lambda dx, dy, dz: math.atan2(dy, math.hypot(dx, dz))
        dy = turn(x - e[0], z - e[2]) - turn(g[0] - e[0], g[2] - e[2])
        dp = up(x - e[0], y - e[1], z - e[2]) - up(g[0] - e[0], g[1] - e[1], g[2] - e[2])
        if abs(dy) + abs(dp) < 0.004:
            break
        ed.step(1, look=[dy * 300, -dp * 300])


act = lambda n, w: lambda v: v["phase"] == "act" and v["act"] == n and v["wave"] == w
show("title", lambda v: True, 150, demo=60)
show("act1", lambda v: act(1, 4)(v) and v["on_stage"] >= 6 and v["crossing"] >= 1)
show("act2", lambda v: act(2, 4)(v) and v["on_stage"] >= 8 and v["crossing"] >= 1)
show("interval", lambda v: v["phase"] == "interval", 325)
show("boss", lambda v: v["phase"] == "act" and v["act"] == 3, 840)
show("boss2", lambda v: v["phase"] == "act" and v["act"] == 3, 2400)
show("notices", lambda v: v["phase"] == "won", 540)
if not want or "dead" in want:   # the bot is too good: shoot the prologue's dummies, then stand still
    ed.raw("stop")
    ed.call("set_component", entity="Player", component="player", fields={"demo": 600})
    ed.step(120)
    for i in (0, 1, 2) * 4:
        aim(-1.4 + 1.4 * i, 1.3, 1.5 - 2.4 * i)
        for _ in range(2):
            ed.step(6, press=["primary"]); ed.step(24)
        v = ed.step(60, press=["secondary"])
        if v["cut_kills"] >= 3:
            break
    t = 0
    while v["phase"] != "dead" and t < 90 * 120:
        v = ed.step(60); t += 60
    v = ed.step(270, shot="dead")
    print("dead", v["phase"], "act", v["act"], "after", t // 120, "s still", flush=True)
    v = ed.step(60, press=["restart"])
    print("restart:", v["phase"], "act", v["act"], "wave", v["wave"], "health", v["health"])
    ed.raw("stop"); ed.raw("undo")
