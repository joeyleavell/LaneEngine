"""Two players in one editor, on a bad connection, then a third in a window of its own.

    python tools/two_players.py [OUT]

Both fight wave 1 with what their own screen shows, 80 ms from the server with 5% of the
packets lost; prints what each and the server see, and saves each one's view (and the
teammate in it) to OUT (default lane-out/two_players). Then the game's own program joins the
Play over 127.0.0.1. Closes the editor and the window it started.
"""
import base64, json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from editor_pipe import Editor, SAMPLE

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SAMPLE, "lane-out", "two_players")
os.makedirs(out, exist_ok=True)


def picture(ed, name, **args):
    r = ed.raw("screenshot", max_width=960, **args)
    data = r.get("image") or r.get("result", {}).get("image")
    if isinstance(data, dict):
        data = data.get("data")
    if data:
        with open(os.path.join(out, name), "wb") as f:
            f.write(base64.b64decode(data))
    else:
        print("no picture:", str(r)[:200])


def children(pid):
    q = f"(Get-CimInstance Win32_Process -Filter 'ParentProcessId={pid}').ProcessId"
    t = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True)
    return [int(x) for x in t.stdout.split()]


ed = Editor(pipe="breach-two")
bad = []
try:
    ed.call("set_players", count=2, connection="poor")
    ed.call("play")
    ed.call("play_step", ticks=60)
    # side by side, then the fight: each turns to its nearest drone and fires in bursts
    ed.call("play_step", player=2, ticks=60, input={"hold": ["w"]})
    done = 0
    while done < 60 * 120:
        spans = {}
        for p in (1, 2):
            v = ed.call("game_state", player=p)[0]["values"]
            to = v.get("look_to_drone")
            seen = to is not None
            hold = ["secondary"] + (["primary"] if seen and max(map(abs, to)) < 60 else [])
            spans[p] = {"hold": hold, "look": [x / 6 for x in to] if seen else [0, 0]}
        ed.call("play_step", player=1, ticks=6, input=spans[1], others=[{"player": 2, **spans[2]}])
        done += 6
        server = ed.call("game_state", player=0)[0]
        if server["values"].get("wave", 0) >= 2:
            break
    state = ed.call("game_state", player=0)[0]
    print(state["summary"], "after", state["seconds"], "s")
    for q in state["seats"]:
        print(" ", json.dumps(q))
    if "wave 2" not in state["summary"]:
        bad.append("wave 1 was not finished")
    # each looks at the other
    for p in (1, 2):
        a = {k: ed.call("game_state", player=k)[0]["values"] for k in (1, 2)}
        print(f"  player {p} at", a[p]["feet"], "sees", a[p].get("players"))
    picture(ed, "player1.png", player=1)
    picture(ed, "player2.png", player=2)
    # a window of its own
    ed.call("set_players", connection="perfect", window=True)
    for _ in range(80):
        time.sleep(0.1)
        ed.call("play_step", ticks=1)
        seats = ed.call("game_state")[0]["seats"]
        if any(not q["here"] for q in seats):
            break
    else:
        bad.append("no window joined")
    ed.call("play_run", seconds=3)
    r = ed.call("play_step", ticks=1)[0]
    print("with the window:", [q for q in r["seats"] if not q["here"]])
    ed.call("stop")
finally:
    kids = children(ed.proc.pid) if ed.proc else []
    ed.close()
    for k in kids:
        subprocess.run(["taskkill", "/PID", str(k), "/F"], capture_output=True)
print("two players:", "; ".join(bad) or "ok")
sys.exit(1 if bad else 0)
