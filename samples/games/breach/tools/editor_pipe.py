"""A client of the editor's tools pipe (tools/mcp/README.md), for Breach's scripts: starts
an editor of its own on Breach.lproject with --pipe NAME when none answers there, so the
user's editor is never touched.

    python tools/editor_pipe.py run FILE        # runs a file of requests (tools/yard.py's), waiting for assets first
"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(SAMPLE, "..", "..", ".."))
PROJECT = os.path.join(SAMPLE, "Breach.lproject")


class Editor:
    def __init__(self, pipe="breach", exe=None, args=()):
        exe = exe or os.path.join(ROOT, "lane-out", "editor", "editor.exe")
        self.path = pipe if pipe.startswith("\\\\") else r"\\.\pipe\LaneEngine.Editor." + pipe
        self.next = 1
        self.proc = None
        self.f = self._connect()
        if self.f is None:
            self.proc = subprocess.Popen([exe, PROJECT, "--pipe", pipe, *args], cwd=SAMPLE,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

    def raw(self, command, **args):
        rid = "a%d" % self.next
        self.next += 1
        self.f.write((json.dumps({"id": rid, "command": command, "args": args}) + "\n").encode())
        line = b""
        while not line.endswith(b"\n"):
            chunk = self.f.read(1 << 20)
            if not chunk:
                time.sleep(0.002)
                continue
            line += chunk
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            return {"id": rid, "ok": False, "error": "malformed reply: " + line.decode(errors="replace")[:300]}

    def call(self, command, **args):
        reply = self.raw(command, **args)
        if not reply["ok"]:
            raise RuntimeError(command + ": " + reply["error"])
        return reply.get("result"), reply

    def wait_ready(self, paths, seconds=60):
        t0 = time.time()
        for p in paths:
            while True:
                r = self.raw("asset_status", path=p)
                state = r.get("result", {}).get("state", "") if r.get("ok") else ""
                if state == "ready":
                    break
                if state == "failed" or time.time() - t0 > seconds:
                    raise SystemExit(f"{p}: {r}")
                time.sleep(0.1)
        return time.time() - t0

    def close(self):
        if self.proc:
            self.proc.terminate()


if __name__ == "__main__" and len(sys.argv) >= 3 and sys.argv[1] == "run":
    reqs = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
    ed = Editor()
    models = sorted({r["args"]["mesh"] for r in reqs if r["args"].get("mesh", "").endswith(".glb")})
    print(f"waited {ed.wait_ready(models):.1f} s for {len(models)} models", file=sys.stderr)
    bad = 0
    for r in reqs:
        reply = ed.raw(r["command"], **r["args"])
        # asset_status can say ready a few frames before create_entity can place the model
        for _ in range(100):
            if reply["ok"] or "not converted yet" not in reply.get("error", ""):
                break
            time.sleep(0.05)
            reply = ed.raw(r["command"], **r["args"])
        if not reply["ok"]:
            bad += 1
            print(r["command"], r["args"].get("name", r["args"].get("entity", "")), reply["error"], file=sys.stderr)
    print(f"{len(reqs)} requests, {bad} failed", file=sys.stderr)
