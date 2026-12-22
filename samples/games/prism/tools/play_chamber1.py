"""Plays Prism Relay's first chamber to solved through the editor's tools only, the way
an agent would: read game_state, walk with play_step, try the mirror until the door
opens, walk through, and take screenshots (with the HUD) on the way.

    python play_chamber1.py [OUT_DIR] [--pipe NAME] [--editor EDITOR_EXE]

It talks to an editor on the tools pipe NAME (tooling.pipe_path; default "agent"),
starting EDITOR_EXE (default: this checkout's lane-out/editor/editor.exe) on Prism's
project with --pipe NAME when none answers, so the user's own editor is never touched.
Nothing is saved: Play is stopped at the end and the scene is as it was.
"""
import base64, json, math, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
PROJECT = os.path.join(HERE, "..", "Prism.lproject")


class Editor:
    def __init__(self, pipe, exe):
        self.path = pipe if pipe.startswith("\\\\") else r"\\.\pipe\LaneEngine.Editor." + pipe
        self.next = 1
        self.proc = None
        self.f = self._connect()
        if self.f is None:
            self.proc = subprocess.Popen([exe, os.path.abspath(PROJECT), "--pipe", pipe])
            for _ in range(600):
                time.sleep(0.1)
                self.f = self._connect()
                if self.f:
                    break
        if self.f is None:
            raise SystemExit("no editor answered on " + self.path)

    def _connect(self):
        try:
            return open(self.path, "r+b", buffering=0)
        except OSError:
            return None

    def call(self, command, **args):
        rid = "a%d" % self.next
        self.next += 1
        self.f.write((json.dumps({"id": rid, "command": command, "args": args}) + "\n").encode())
        line = b""
        while not line.endswith(b"\n"):
            chunk = self.f.read(1 << 16)
            if not chunk:   # the pipe is closed: the editor is gone, not slow
                raise RuntimeError("%s: the editor went away%s" % (command, " (exit code %s)" % self.proc.wait(5) if self.proc else ""))
            line += chunk
        reply = json.loads(line)
        assert reply["id"] == rid, reply["id"]
        if not reply["ok"]:
            raise RuntimeError(command + ": " + reply["error"])
        return reply

    def close(self):
        if self.proc:
            self.proc.terminate()


def main():
    args = sys.argv[1:]
    out = "chamber1"
    pipe = "agent"
    exe = os.path.join(ROOT, "lane-out", "editor", "editor.exe")
    while args:
        a = args.pop(0)
        if a == "--pipe":
            pipe = args.pop(0)
        elif a == "--editor":
            exe = args.pop(0)
        else:
            out = a
    os.makedirs(out, exist_ok=True)
    ed = Editor(pipe, exe)
    shots = []

    def shot(name, reply):
        path = os.path.join(out, name + ".png")
        with open(path, "wb") as f:
            f.write(base64.b64decode(reply["image"]))
        shots.append(path)
        st = reply["result"]["state"]
        print("  screenshot %s at tick %d: %s" % (path, st["tick"], st["summary"]))
        return st

    def step(**kw):
        return ed.call("play_step", **kw)["result"]

    status = ed.call("status")["result"]
    print("editor:", status["project"], "game", status["game"])
    if status["playing"]:
        ed.call("stop")
    # Play, one tick, and a look.
    st = shot("1-start", ed.call("play_step", ticks=1, screenshot=True, max_width=960))
    v = st["values"]
    print("player at", v["player"], "| relays lit", v["receivers_lit"], "| doors open", v["doors_open"])

    # The chamber's mirror: the one between the player and the first door.
    door = v["door_0"]
    mirrors = [k for k in range(32) if ("mirror_%d" % k) in v and v["mirror_%d" % k][2] > door[2]]
    assert mirrors, "no mirror in the first chamber"
    k = mirrors[0]
    target = v["mirror_%d" % k]
    print("mirror %d at %s, angle %d" % (k, target, v["mirror_%d_angle" % k]))

    def walk_to(x, z, until=None, limit=1200):
        """Walks in spans of 12 ticks toward (x, z) until within 0.3 m or `until`."""
        ticks = 0
        while ticks < limit:
            s = ed.call("game_state")["result"]["values"]
            if until and until(s):
                return s
            px, _, pz = s["player"]
            dx, dz = x - px, z - pz
            d = math.hypot(dx, dz)
            if d < 0.3:
                return s
            step(ticks=12, input={"move": [dx / d, dz / d]})
            ticks += 12
        raise RuntimeError("could not reach (%g, %g)" % (x, z))

    v = walk_to(target[0], target[2], until=lambda s: s["at_hand"] == "mirror" and s.get("at_hand_index") == k)
    print("at the mirror: player", v["player"], "| at hand", v["at_hand"], v.get("at_hand_index"))
    shot("2-at-mirror", ed.call("play_step", ticks=1, screenshot=True, max_width=960))

    # Turn it (E) until the first door opens; at most a full turn.
    for turn in range(8):
        v = step(input={"press": ["use"]})["values"]
        v = step(ticks=30)["values"]   # the beam settles, a door starts to open
        print("turn %d: angle %d, relays lit %d, door 0 open %s"
              % (turn + 1, v["mirror_%d_angle" % k], v["receivers_lit"], v["door_0_open"]))
        if v["door_0_open"]:
            break
    assert v["door_0_open"], "the door did not open"
    step(ticks=150)   # the slab sinks
    shot("3-door-open", ed.call("play_step", ticks=1, screenshot=True, max_width=960))

    # Through the door into the next chamber.
    walk_to(0.0, v["player"][2] if v["player"][2] < 4.0 else 4.0)
    walk_to(0.0, door[2] + 1.8)
    walk_to(0.0, door[2] - 2.2)
    v = step(ticks=120)["values"]   # the camera eases to the new room
    st = shot("4-chamber-2", ed.call("play_step", ticks=1, screenshot=True, max_width=960))
    print("solved: room %d, doors open %d, relays lit %d, player %s"
          % (st["values"]["room"], st["values"]["doors_open"], st["values"]["receivers_lit"], st["values"]["player"]))
    assert st["values"]["room"] == 1 and st["values"]["doors_open"] >= 1
    ed.call("stop")
    ed.close()
    print("screenshots:", ", ".join(shots))


if __name__ == "__main__":
    main()
