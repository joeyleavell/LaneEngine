"""A client of the editor's tools pipe (tools/mcp/README.md) for Seam Ripper's scripts: starts
an editor of its own with --pipe NAME when none answers there, so the user's is never touched.

    python tools/editor_pipe.py run FILE     # a file of requests (tools/stage.py's), waiting for assets
    python tools/editor_pipe.py quit         # end the editor these scripts started
"""
import base64, ctypes, json, msvcrt, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(SAMPLE, "..", "..", ".."))
PROJECT = os.path.join(SAMPLE, "SeamRipper.lproject")
PID = os.path.join(SAMPLE, ".cache", "tools_editor.pid")
SHOTS = os.path.join(SAMPLE, ".cache", "shots")


class Editor:
    def __init__(self, pipe="seamripper", args=()):
        exe = os.path.join(ROOT, "lane-out", "editor", "editor.exe")
        self.path = r"\\.\pipe\LaneEngine.Editor." + pipe
        self.next = 1
        self.proc = None
        self.f = self._connect()
        if self.f is None:
            os.makedirs(os.path.dirname(PID), exist_ok=True)
            log = open(os.path.join(SAMPLE, ".cache", "tools_editor.log"), "w")
            self.proc = subprocess.Popen([exe, PROJECT, "--pipe", pipe, *args], cwd=SAMPLE, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=log, creationflags=0x00000208)
            open(PID, "w").write(str(self.proc.pid))
            for _ in range(300):
                time.sleep(0.1)
                self.f = self._connect()
                if self.f:
                    break
        if self.f is None:
            raise SystemExit("no editor answered on " + self.path)
        # it answers before the scene is open, and builds the game as it opens
        for _ in range(300):
            r = self.raw("status").get("result", {})
            if (r.get("entities") or r.get("project_error")) and "Building" not in r.get("build", ""):
                break
            time.sleep(0.05)

    def _connect(self):
        try:
            return open(self.path, "r+b", buffering=0)
        except OSError:
            return None

    def raw(self, command, wait=40, **args):
        rid = "a%d" % self.next
        self.next += 1
        self.f.write((json.dumps({"id": rid, "command": command, "args": args}) + "\n").encode())
        line = b""
        t0 = time.time()
        while not line.endswith(b"\n"):
            # (a read of an empty pipe blocks: look first)
            n = ctypes.c_ulong(0)
            h = ctypes.c_void_p(msvcrt.get_osfhandle(self.f.fileno()))
            if not ctypes.windll.kernel32.PeekNamedPipe(h, None, 0, None, ctypes.byref(n), None):
                code = self.proc.poll() if self.proc else None
                raise SystemExit(f"the editor went away during {command} (exit code {code})")
            if n.value == 0:
                if time.time() - t0 > wait:
                    raise SystemExit(f"no answer to {command} in {wait} s")
                time.sleep(0.002)
                continue
            line += self.f.read(n.value)
        return json.loads(line)

    def call(self, command, **args):
        r = self.raw(command, **args)
        if not r["ok"]:
            raise RuntimeError(command + ": " + r["error"])
        return r.get("result"), r

    def wait_ready(self, paths, seconds=85):
        t0 = time.time()
        for p in paths:
            while True:
                r = self.raw("asset_status", path=p)
                state = r.get("result", {}).get("state", "") if r.get("ok") else ""
                if state == "ready":
                    break
                if state == "failed" or time.time() - t0 > seconds:
                    raise SystemExit(f"{p}: {r}")
                time.sleep(0.05)
        return time.time() - t0

    def run(self, reqs):
        bad = 0
        for r in reqs:
            reply = self.raw(r["command"], **r["args"])
            for _ in range(800):
                if reply["ok"] or "not converted yet" not in reply.get("error", ""):
                    break
                time.sleep(0.05)
                reply = self.raw(r["command"], **r["args"])
            if not reply["ok"]:
                bad += 1
                print(r["command"], r["args"].get("name", r["args"].get("entity", "")), reply["error"], file=sys.stderr)
        return bad

    # --- playing -----------------------------------------------------------
    def step(self, ticks, shot=None, width=1280, **inp):
        args = {"ticks": ticks, "input": inp}
        if shot:
            args.update(screenshot=True, max_width=width)
        _, r = self.call("play_step", **args)
        return self._state(r, shot)

    def _state(self, r, shot):
        if shot and r.get("image"):
            os.makedirs(SHOTS, exist_ok=True)
            open(os.path.join(SHOTS, shot + ".png"), "wb").write(base64.b64decode(r["image"]))
        res = r.get("result", {})
        return res.get("state", res).get("values", res.get("values", {}))


def quit_editor():
    try:
        pid = int(open(PID).read())
    except OSError:
        return
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
    if "editor.exe" in out:
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    os.remove(PID)


if __name__ == "__main__":
    if sys.argv[1] == "quit":
        quit_editor()
    elif sys.argv[1] == "run":
        reqs = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
        ed = Editor()
        models = sorted({r["args"]["mesh"] for r in reqs if r["args"].get("mesh", "").endswith(".glb")})
        t = ed.wait_ready(models)
        ed.raw("stop")
        old = ed.call("list_entities")[0]
        roots = [e["id"] for e in old.get("entities", []) if e.get("parent") in (None, -1, 0, "")]
        if roots:
            ed.call("delete_entities", entities=roots)
        bad = ed.run(reqs)
        print(f"waited {t:.1f} s for {len(models)} models; {len(reqs)} requests, {bad} failed")
        sys.exit(1 if bad else 0)
