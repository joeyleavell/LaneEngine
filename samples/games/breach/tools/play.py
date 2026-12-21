"""Small helpers for playing Breach through the editor's tools pipe (tools/mcp/README.md:
play_step, game_state, screenshots with the HUD). Used from a Python prompt or the
scripts in this folder; screenshots go to OUT (default .cache/shots).

    python tools/play.py shot NAME [TICKS] [INPUT_JSON]   # step, then save a screenshot
    python tools/play.py state                            # print game_state's values
    python tools/play.py stop
"""
import base64, json, os, sys
from editor_pipe import Editor, SAMPLE

OUT = os.path.join(SAMPLE, ".cache", "shots")


def save(reply, name, out=OUT):
    os.makedirs(out, exist_ok=True)
    img = reply.get("image")
    if not img:
        return None
    path = os.path.join(out, name + ".png")
    with open(path, "wb") as f:
        f.write(base64.b64decode(img))
    return path


def step(ed, ticks, inp=None, shot=None, width=960, out=OUT):
    args = {"ticks": ticks, "input": inp or {}}
    if shot:
        args["screenshot"] = True
        args["max_width"] = width
    r = ed.raw("play_step", **args)
    if not r.get("ok"):
        raise RuntimeError(r.get("error"))
    if shot:
        save(r, shot, out)
    res = r.get("result", {})
    return res.get("state", res).get("values", res.get("values", {})) if isinstance(res, dict) else {}


def values(ed):
    r = ed.raw("game_state")
    return r["result"]["values"]


if __name__ == "__main__":
    ed = Editor()
    what = sys.argv[1] if len(sys.argv) > 1 else "state"
    if what == "shot":
        ticks = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        inp = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
        print(json.dumps(step(ed, ticks, inp, shot=sys.argv[2]), indent=1))
    elif what == "state":
        print(json.dumps(values(ed), indent=1))
    elif what == "stop":
        print(ed.raw("stop"))
