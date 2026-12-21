"""Plays Breach through the editor's tools only, the way an agent would: each few ticks it
reads game_state, turns the aim toward the drone nearest it (`look_to_drone`, mouse
pixels) at a capped speed, aims down sights when close, fires in bursts when on target,
reloads when low, and takes screenshots (with the HUD) on the way. Prints a timeline.

    python tools/fight.py [SECONDS] [--die] [--out DIR]

--die stands still and never shoots after the first wave, to check death and restart.
"""
import json, math, os, sys
from editor_pipe import Editor, SAMPLE
from play import step, values

args = sys.argv[1:]
seconds = float(args[0]) if args and not args[0].startswith("--") else 60.0
die = "--die" in args
out = os.path.join(SAMPLE, ".cache", "fight")
if "--out" in args:
    out = args[args.index("--out") + 1]
os.makedirs(out, exist_ok=True)

ed = Editor()
ed.raw("stop")
v = step(ed, 1, {})
CHUNK = 4             # ticks between looks at the state
MAX_PX = 22.0         # the fastest the "hand" turns, pixels a tick
shots_taken = {}
log = []
tick = 1
burst = 0


def shot(name, inp, ticks=1):
    global v, tick
    if name in shots_taken:
        return
    shots_taken[name] = True
    v = step(ed, ticks, inp, shot=name, out=out)
    tick += ticks


while tick < seconds * 120:
    inp = {"hold": []}
    look = v.get("look_to_drone")
    if v["phase"] == "dead":
        shot("dead", {}, 1)
        if die:
            v = step(ed, 150, {})
            v = step(ed, 1, {"press": ["restart"]})
            tick += 151
            log.append((tick, "restarted", v["health"], v["wave"], v["score"]))
            shot("restarted", {}, 1)
            break
    if look and not (die and v["wave"] >= 2):
        lx, ly = look
        n = max(abs(lx), abs(ly)) / MAX_PX
        k = min(1.0, 1.0 / max(n, 1e-6)) if n > 1 else 1.0
        per = [lx * k / CHUNK if n > 1 else lx / CHUNK, ly * k / CHUNK if n > 1 else ly / CHUNK]
        inp["look"] = per
        close = abs(lx) < 120 and abs(ly) < 120
        if close and v["drone_distance"] > 7:
            inp["hold"].append("secondary")
        on = abs(lx) < 10 and abs(ly) < 10
        if on and v["rounds"] > 0 and not v["reloading"]:
            inp["hold"].append("primary")
            burst += CHUNK
        else:
            burst = 0
        if burst > 60:        # let go after half a second: let the recoil recover
            inp["hold"] = [h for h in inp["hold"] if h != "primary"]
            if burst > 75:
                burst = 0
    if v["rounds"] < 6 and not v["reloading"] and (not look or v["rounds"] == 0):
        inp["press"] = ["r"]
    # pictures of what matters, once each
    if look and "secondary" in inp["hold"] and v["ads"] > 0.99 and abs(look[0]) < 10 and "aimed" not in shots_taken:
        shot("aimed", {"hold": ["secondary"]})
    if "secondary" in inp["hold"] and v["ads"] > 0.99 and "primary" in inp["hold"]:
        shot("ads_fire", inp)
    elif "primary" in inp["hold"] and v["ads"] < 0.01 and v.get("drone_distance", 0) > 0:
        shot("hip_fire", inp)
    if v["reloading"] and 0.3 < v["reload_left"] < 1.2:
        shot("reload", inp)
    if v["kills"] >= 1 and "first_kill" not in shots_taken and v["wave"] >= 1:
        shot("first_kill", {}, 1)
    if v.get("drone_charging") and v.get("drone_distance", 99) < 12:
        shot("charging", inp)
    if v["health"] < 60 and v["phase"] == "playing":
        shot("hurt", inp)
    v = step(ed, CHUNK, inp)
    tick += CHUNK
    if tick % 240 < CHUNK:
        log.append((tick, v["phase"], round(v["health"]), v["wave"], v["kills"], v["shots"], v["hits"], v["score"]))

for row in log:
    print(row)
print(json.dumps({k: v[k] for k in ["phase", "health", "wave", "kills", "shots", "hits", "score", "rounds"]}))
print("shots:", sorted(shots_taken))
