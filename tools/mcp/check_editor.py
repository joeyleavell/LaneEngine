"""Checks that the editor always answers a tool, and says what is wrong: runs an editor of its
own (--pipe) on a copy of samples/games/spin whose game is told to fail in every way it can.

    lane build --target editor
    python tools/mcp/check_editor.py [--keep]

Needs a GPU and a window. About a minute. The copy is in lane-out/check (removed unless --keep,
which also leaves the last editor open for a few seconds: it shows why its project did not open).
"""
import ctypes, json, msvcrt, os, shutil, struct, subprocess, sys, time, wave

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
WORK = os.path.join(ROOT, "lane-out", "check")
PIPE = "check%d" % os.getpid()
k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
failed = []


def check(name, ok, got=""):
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok else "\n      got: " + str(got)[:900]), flush=True)
    if not ok:
        failed.append(name)


class Editor:
    def __init__(self, project, *args):
        exe = os.path.join(ROOT, "lane-out", "editor", "editor.exe")
        self.log = open(os.path.join(WORK, "editor.log"), "a")
        self.proc = subprocess.Popen([exe, project, "--pipe", PIPE, *args], cwd=WORK, stdin=subprocess.DEVNULL,
                                     env=dict(os.environ, APPDATA=os.path.join(WORK, "appdata")),   # not the user's recent projects
                                     stdout=self.log, stderr=self.log)
        self.next, self.f = 0, None
        self.connect()

    def connect(self, seconds=60):
        t0 = time.time()
        while True:
            try:
                self.f = open(r"\\.\pipe\LaneEngine.Editor." + PIPE, "r+b", buffering=0)
                self.buf = b""
                return
            except OSError:
                if self.proc.poll() is not None or time.time() - t0 > seconds:
                    raise SystemExit("no editor on the pipe (exit code %s)" % self.proc.poll())
                time.sleep(0.05)

    def send(self, command, extra=None, **args):
        self.next += 1
        self.f.write((json.dumps(dict({"id": self.next, "command": command, "args": args}, **(extra or {}))) + "\n").encode())

    def read(self, wait):
        """The next line; fails instead of waiting for ever."""
        t0 = time.time()
        h = ctypes.c_void_p(msvcrt.get_osfhandle(self.f.fileno()))
        while b"\n" not in self.buf:
            n = ctypes.c_ulong(0)
            if not k32.PeekNamedPipe(h, None, 0, None, ctypes.byref(n), None):
                return {"ok": False, "error": "THE EDITOR WENT AWAY, exit code %s" % self.proc.poll()}
            if n.value:
                self.buf += self.f.read(n.value)
            elif time.time() - t0 > wait:
                return {"ok": False, "error": "NO ANSWER in %d s" % wait}
            else:
                time.sleep(0.002)
        line, self.buf = self.buf.split(b"\n", 1)
        return json.loads(line)

    def call(self, command, limit=30, **args):
        self.send(command, **args)
        return self.read(limit)

    def window(self):
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
        def each(h, _):
            pid = ctypes.c_ulong(0)
            u32.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(pid))
            if pid.value == self.proc.pid and u32.IsWindowVisible(ctypes.c_void_p(h)):
                found.append(h)
            return 1
        u32.EnumWindows(each, None)
        return ctypes.c_void_p(found[0])

    def close(self):
        if self.f:
            self.f.close()
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait()
        self.log.close()


def edit(path, *pairs):
    text = open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    for a, b in pairs:
        if a not in text:
            raise SystemExit("%s has no %r" % (path, a))
        text = text.replace(a, b)
    open(path, "w", encoding="utf-8", newline="").write(text)


def says(reply, *parts):
    text = json.dumps(reply)
    return all(p in text for p in parts)


# The copy's game fails on purpose: a button for each way.
FAILURES = [
    ("    error: []const u8,\n}", "    error: []const u8,\n    trap: u32,\n    frames: u32,\n    sounds: *const game.Audio,\n    lost: audio.Sound,\n    big: audio.Sound,\n}"),
    ("import eng.render;\n", "import eng.audio;\nimport eng.render;\nimport eng.render.data;\n"),
    ("        reserve = reserve,\n", "        reserve = reserve,\n        bind_audio = bind_audio,\n        frame = frame,\n"),
    ("pub fn state_of(", """fn bind_audio(p: *void, a: *const game.Audio)
{
    let s = me(p);
    s.sounds = a;
    s.lost = game.find_sound(a, "assets/nowhere.wav");
    s.big = game.find_sound(a, "assets/big.wav");
}

fn frame(p: *void, f: game.Frame) { me(p).frames += u32(u1(f.seconds > 0.0)); }

fn past(s: *const Spin, k: u32) -> f32 { return s.angle[k + 64]; }

pub fn state_of("""),
    ("    let s = ptr_cast(Spin, p);\n    game.put_int(v,", "    let s = ptr_cast(Spin, p);\n    if (s.trap == 2) { game.put_number(v, \"past\", past(s, 3)); }\n    game.put_int(v, \"frames\", i64(s.frames));\n    game.put_int(v,"),
    ("    reset(s);\n    return \"\";", "    s.trap = 0;\n    expect(s.spinner[0].bob != 4.5);\n    reset(s);\n    return \"\";"),
    ("    s.boost = clamp(", """    if ((i.held & game.USE) != 0) { s.boost = past(s, 7); }
    if ((i.held & game.USE_BACK) != 0) { expect(s.ticks < 30); }
    if ((i.buttons & game.JUMP) != 0) { s.trap = 1; }
    if ((i.buttons & game.SECONDARY) != 0) { s.trap = 2; }
    if ((i.buttons & game.PRIMARY) != 0)
    {
        s.trap = 3;
        game.play_sound(s.sounds, s.lost, { .. });
        game.play_sound(s.sounds, s.big, { .. });
    }
    s.boost = clamp("""),
    ("fn draw(p: *void, r: *render.Renderer, w: *const scene.World) {}", """fn draw(p: *void, r: *render.Renderer, w: *const scene.World)
{
    if (me(p).trap != 3) { return; }
    let rows = render.reserve_updates(r, 5000);
    for (i in 0..len(rows)) { rows[i] = { index = data.MAX_OBJECTS - 1, object = { .. }, .. }; }
}"""),
    ("{\n    draw2d.text(\n", "{\n    if (me(p).trap == 1) { draw2d.push_clip(b, 0.0, 0.0, past(me(p), 1), 9.0); }\n    draw2d.text(\n"),
]


def play_errors(e):
    r = e.call("play_step", ticks=5)
    check("a good step answers", r["ok"] and r["result"]["tick"] == 5, r)
    check("each step is a frame to the game", r["ok"] and r["result"]["values"].get("frames") == 5, r)
    t0 = time.time()
    r = e.call("play_step", ticks=5, input={"hold": ["use"]})
    check("play_step: an index out of range is answered with its text and place",
          not r["ok"] and says(r, "spin.lane:", "index 71 is out of range for length 64", "5 ticks") and time.time() - t0 < 2, r)
    r = e.call("status")
    check("the editor goes on, out of Play, and status keeps the error", r["ok"] and not r["result"]["playing"] and says(r, "last_error", "index 71"), r)
    r = e.call("play_step", ticks=5)
    check("Play starts again after it", r["ok"] and r["result"]["tick"] == 5, r)
    r = e.call("play_run", seconds=5, input={"hold": ["use_back"]})
    check("play_run: a failed expect is answered at once", not r["ok"] and says(r, "expect(s.ticks < 30) failed", "spin.lane:"), r)
    r = e.call("play_step", ticks=1, input={"press": ["jump"]}, screenshot=True)
    check("a screenshot is answered when the HUD fails", not r["ok"] and says(r, "the HUD", "index 65"), r)
    r = e.call("play_step", ticks=1, input={"press": ["secondary"]})
    check("an error in inspect is answered", not r["ok"] and says(r, "index 67"), r)
    r = e.call("screenshot")
    check("a screenshot works after all that", r["ok"] and len(r["image"]) > 1000, r)
    e.send("play_run", seconds=20)
    e.f.close()
    e.connect()
    r = e.call("stop", 5)
    check("a tool that hung up does not block the next one", r["ok"], r)
    r = e.call("set_component", entity="Slow", component="spinner", fields={"bob": 4.5})
    r = e.call("play")
    check("an error in configure is answered", not r["ok"] and says(r, "expect(s.spinner[0].bob != 4.5) failed"), r)
    e.call("undo")


def limits(e, project):
    r = e.call("play_step", ticks=1, input={"press": ["primary"]}, screenshot=True)
    check("the game's plays without a sound are listed", says(r, '"not_loaded": ["assets/nowhere.wav"'), r)
    r = e.call("get_log", count=60)
    check("a missing sound file is said to be missing", says(r, "No sound for assets/nowhere.wav: there is no such file"), r)
    check("a sound that does not fit says the pool is full", says(r, "No sound for assets/big.wav: the sound pool is full: it needs 17000002 samples"), r)
    check("more row updates than fit are reported", says(r, "object row updates asked for in a frame, 4096 fit"), r)
    e.call("stop")
    r = e.call("play_sound", sound="assets/nowhere.wav")
    check("play_sound: no such file", not r["ok"] and says(r, "there is no such file"), r)
    r = e.call("play_sound", sound="assets/big.wav")
    check("play_sound: the pool is full", not r["ok"] and says(r, "the sound pool is full"), r)
    scene = json.load(open(os.path.join(project, "scenes", "spin.lscene")))
    many = dict(scene, materials=[scene["materials"][0]] * 9000)
    json.dump(many, open(os.path.join(project, "scenes", "many.lscene"), "w"))
    r = e.call("open_scene", path="scenes/many.lscene", discard=True)
    check("a scene over a limit says which, its value and the limit", not r["ok"] and says(r, "9000 materials", "holds at most"), r)
    r = e.call("save_scene")
    check("the starter scene does not overwrite the one that did not load", not r["ok"], r)
    scene["entities"][1]["components"] = {"spinner": {"sped": 1}}
    json.dump(scene, open(os.path.join(project, "scenes", "stale.lscene"), "w"))
    r = e.call("open_scene", path="scenes/stale.lscene", discard=True)
    check("a stale scene names the entity, component and field", not r["ok"] and says(r, "Entity Slow: component spinner, field sped"), r)
    r = e.call("open_scene", path="scenes/spin.lscene", discard=True)
    check("the good scene opens", r["ok"], r)
    r = e.call("set_component", entity="Slow", component="spinner", fields={"bob": 50})
    check("a value out of range is refused, with the range", not r["ok"] and says(r, "bob of spinner takes a number from 0"), r)


def png(path, seed, side=2048):
    import random, zlib
    rows = random.Random(seed).randbytes(side * 3 + 1)
    raw = b"".join(b"\0" + rows[1 + i % 64:] + rows[1:1 + i % 64] for i in range(side))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 1)) + chunk(b"IEND", b""))


def waits(e, project):
    for i in range(8):
        png(os.path.join(project, "assets", "noise%d.png" % i), i)
    e.call("rescan_assets")
    r = {}
    for _ in range(200):
        r = e.call("list_assets", state="pending")
        if r["ok"] and r["result"]["pending"] > 4:
            break
        time.sleep(0.01)
    check("list_assets shows what is pending, by name and state", says(r, "pending_names", "noise", "(queued)", "more"), r)
    r = e.call("screenshot", wait=0)
    check("a screenshot that gives up waiting names what is missing", r["ok"] and says(r["result"], "warning", "Still missing", "noise"), r.get("result", r))
    e.send("screenshot", {"progress": True})
    lines = [e.read(120)]
    while "progress" in lines[-1]:
        lines.append(e.read(120))
    check("a long wait reports progress, then answers", lines[-1]["ok"] and "warning" not in lines[-1]["result"] and (len(lines) == 1 or says(lines[0], "Waiting for", "noise")), lines[0])
    print("      (%d progress lines)" % (len(lines) - 1))


def rebuild(e, project):
    src = os.path.join(project, "src", "spin.lane")
    r = e.call("build_game", 120)
    check("a build of what is loaded says so", r["ok"] and r["result"]["editor"]["game_loaded"] and says(r, "up to date"), r)
    edit(src, ('@label("Bob height") bob: f32 = 0.0,', '@label("Phase") phase: f32 = 0.25,\n    @range(0.0, 1.0) @label("Lift") lift: f32 = 0.0,'),
         (".bob", ".lift"))
    r = e.call("build_game", 120)
    check("a build with new components loads them and says what happened",
          r["ok"] and says(r, '"game_loaded": true', '"components_changed": true', '"scene_unsaved": true', "3 field values dropped", "6 new fields"), r)
    r = e.call("get_entity", entity="Fast")
    check("the scene's components follow by name", says(r, '"speed": 3', '"phase": 0.25', '"lift": 0'), r)
    r = e.call("play_step", ticks=3)
    check("the new game plays", r["ok"] and r["result"]["tick"] == 3, r)
    edit(src, ("i64(s.ticks)", "i64(s.ticks) + 1000"))
    r = e.call("build_game", 120)
    check("a build during Play says it loads at Stop", r["ok"] and says(r, "loads_when_play_stops"), r)
    e.call("stop")
    time.sleep(0.5)
    r = e.call("play_step", ticks=3)
    check("and it does", r["ok"] and r["result"]["values"]["ticks"] == 1003, r)
    e.call("stop")
    r = e.call("save_scene")
    check("the scene saves without a warning", r["ok"] and "warning" not in r["result"], r)
    r = e.call("open_scene", path="scenes/spin.lscene")
    check("and opens again with the new game", r["ok"], r)
    # built outside the editor: the same components, then others
    edit(src, ("i64(s.ticks) + 1000", "i64(s.ticks) + 2000"))
    build(project)
    r = e.call("status")
    check("a newer build with the same components is not outdated", "game_outdated" not in r["result"], r)
    text = open(src).read()
    edit(src, ("@range(0.0, 1.0) @label(\"Lift\")", "@range(0.0, 3.0) @label(\"Lift\")"))
    build(project)
    r = e.call("status")
    check("one with others is", says(r, "game_outdated", "is newer"), r)
    r = e.call("save_scene")
    check("saving with other components than the project's game warns", r["ok"] and says(r, "warning", "is newer"), r)
    open(src, "w").write(text)
    edit(src, ("    let d = Spinner{ .. };\n", "    let d = Spinner{ .. };\n    if (d.speed == 1.0) { return false; }\n"))
    r = e.call("build_game", 120)
    check("a game that cannot load is refused with the reason",
          r["ok"] and says(r, '"game_loaded": false', '"needs_reopen": true', "could not register its components"), r)
    r = e.call("get_entity", entity="Fast")
    check("the components stay as they were", says(r, '"speed": 3', '"phase": 0.25'), r)
    r = e.call("play_step", ticks=3)
    check("and the game before it still plays", r["ok"], r)
    e.call("stop")
    r = e.call("save_scene")
    check("saving with a game that did not load, of the same components, does not warn", r["ok"] and "warning" not in r["result"], r)


def minimized(e):
    hwnd = e.window()
    u32.ShowWindow(hwnd, 6)
    time.sleep(0.3)
    r = e.call("status", 5)
    check("a minimized editor answers", not r["ok"] and says(r, "minimized"), r)
    u32.ShowWindow(hwnd, 4)
    time.sleep(0.3)
    r = e.call("status", 5)
    check("and works again when restored", r["ok"], r)


class Mcp:
    """mcp.exe as an agent's client drives it, on this check's own pipe."""

    def __init__(self):
        exe = os.path.join(ROOT, "lane-out", "mcp", "mcp.exe")
        env = dict(os.environ, LANE_EDITOR_PIPE=PIPE, APPDATA=os.path.join(WORK, "appdata"))
        self.proc = subprocess.Popen([exe], env=env, cwd=WORK, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.next = 0

    def start(self, tool, progress=False, **args):
        self.next += 1
        params = {"name": tool, "arguments": args}
        if progress:
            params["_meta"] = {"progressToken": "t%d" % self.next}
        self.proc.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.next, "method": "tools/call", "params": params}) + "\n").encode())
        self.proc.stdin.flush()

    def finish(self):
        """(is it an error, its text, the progress messages before it)"""
        told = []
        while True:
            line = self.proc.stdout.readline()
            if not line:
                return True, "MCP.EXE WENT AWAY", told
            j = json.loads(line)
            if j.get("method") == "notifications/progress":
                told.append(j["params"]["message"])
                continue
            r = j["result"]
            return r.get("isError", False), r["content"][0]["text"], told

    def call(self, tool, progress=False, **args):
        self.start(tool, progress, **args)
        return self.finish()

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(10)


def pipe_owner():
    """The process that serves this check's pipe."""
    for _ in range(100):
        try:
            f = open(r"\\.\pipe\LaneEngine.Editor." + PIPE, "r+b", buffering=0)
        except OSError:
            time.sleep(0.05)   # still letting go of the client before
            continue
        with f:
            n = ctypes.c_ulong(0)
            k32.GetNamedPipeServerProcessId(ctypes.c_void_p(msvcrt.get_osfhandle(f.fileno())), ctypes.byref(n))
            return n.value
    raise SystemExit("no editor on the pipe")


def stop_owner():
    """Ends the editor on this check's pipe (started here, through mcp.exe)."""
    os.kill(pipe_owner(), 9)
    time.sleep(0.5)   # its pipe and files go with it


def mcp_with_editor(e):
    """An editor whose pipe another client holds, then one that ends mid-command."""
    m = Mcp()
    bad, text, _ = m.call("status")
    check("mcp: an editor that serves another tool says so", bad and "serving another tool" in text, text)
    e.f.close()
    bad, text, _ = m.call("start_editor", project="Other.lproject")
    check("mcp: start_editor says what is open already", not bad and "already running" in text and "Spin.lproject" in text, text)
    bad, text, told = m.call("play_run", progress=True, seconds=5)
    check("mcp: progress is passed on", not bad and len(told) >= 1, (text, told))
    m.start("play_run", seconds=20)
    time.sleep(1)
    e.proc.kill()
    t0 = time.time()
    bad, text, _ = m.finish()
    check("mcp: an editor that ends mid-command is reported", bad and "exited (code 1) while it ran play_run" in text and time.time() - t0 < 6, text)
    bad, text, _ = m.call("status")
    check("mcp: no editor says so", bad and "is not running" in text, text)
    m.close()


def mcp_bad_project(project):
    m = Mcp()
    bad, text, _ = m.call("start_editor", project=os.path.join(project, "Spin.lproject"))
    check("mcp: start_editor says why the project did not open", bad and "did not open" in text and "expected u32" in text, text)
    m.close()
    stop_owner()


def switched(good, bad):
    """Another project that does not open: the message, and the first one stays open."""
    e = Editor(good, "--switch-project", bad)
    try:
        for _ in range(100):
            r = e.call("status")
            if r["result"].get("project_error"):
                break
            time.sleep(0.05)
        check("a project that does not open leaves the last one open", r["result"]["game"] == "spin" and says(r, "expected u32", "good"), r)
        r = e.call("play_step", ticks=2)
        check("and it still plays", r["ok"], r)
    finally:
        e.close()


def other_compiler(good):
    """An editor whose own compiler is not the one that built the game."""
    mark = os.path.join(ROOT, "lane-out", "editor", ".compiler")
    was = open(mark, "rb").read()
    open(mark, "wb").write(bytes(255 - b for b in was))
    try:
        e = Editor(good)
        try:
            r = e.call("status")
            check("another compiler's game: the whole reason", says(r, "project_error", "different Lane compiler", "--target editor"), r)
        finally:
            e.close()
    finally:
        open(mark, "wb").write(was)


def build(project):
    lane = open(os.path.join(ROOT, "lane-out", "editor", ".compiler-path")).read().strip()
    subprocess.run([lane, "request", project, "build"], capture_output=True, check=True)


def stop_builds(project):
    """Ends the build coordinator the editor started for the copy."""
    lane = open(os.path.join(ROOT, "lane-out", "editor", ".compiler-path")).read().strip()
    subprocess.run([lane, "request", project, "stop"], capture_output=True)


def copy_spin(project):
    shutil.copytree(os.path.join(ROOT, "samples", "games", "spin"), project, ignore=shutil.ignore_patterns("lane-out", ".cache"))
    open(os.path.join(project, "project.imports"), "w").write("eng=" + os.path.join(ROOT, "eng").replace("\\", "/") + "\n")


def main():
    project = os.path.join(WORK, "spin")
    for p in (project, os.path.join(WORK, "good")):
        if os.path.isdir(p):
            stop_builds(p)   # a run cut short left its coordinator
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(os.path.join(WORK, "appdata", "LaneEngine"))
    copy_spin(project)
    edit(os.path.join(project, "src", "spin.lane"), *FAILURES)
    edit(os.path.join(project, "Spin.lproject"), ('["scenes"]', '["scenes", "assets"]'))
    os.makedirs(os.path.join(project, "assets"))
    with wave.open(os.path.join(project, "assets", "big.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(1), w.setframerate(48000)
        w.writeframes(b"\x80" * 17000000)
    e = Editor(os.path.join(project, "Spin.lproject"))
    try:
        r = e.call("status")
        check("the project opens", r["ok"] and r["result"]["game"] == "spin", r)
        if failed:
            return 1
        play_errors(e)
        limits(e, project)
        waits(e, project)
        minimized(e)
        rebuild(e, project)
        mcp_with_editor(e)
    finally:
        e.close()
    # a build of another compiler: the project cannot open, and every failure points at why
    builds = os.path.join(project, "lane-out", "builds")
    edit(os.path.join(project, "src", "spin.lane"), ("    if (d.speed == 1.0) { return false; }\n", "    let broken: u32 = 1.5;\n"))
    stop_builds(project)
    shutil.rmtree(builds)
    e = Editor(os.path.join(project, "Spin.lproject"))
    try:
        r = e.call("status")
        check("status says in full why the project did not open", says(r, "project_error", "Spin.lproject", "spin.lane:", "expected u32"), r)
        r = e.call("list_assets")
        check("a command that fails for it says so", not r["ok"] and says(r, "The project did not open", "expected u32"), r)
        if "--keep" in sys.argv:
            time.sleep(8)   # the editor shows the message
    finally:
        e.close()
    mcp_bad_project(project)
    good = os.path.join(WORK, "good")
    copy_spin(good)
    switched(os.path.join(good, "Spin.lproject"), os.path.join(project, "Spin.lproject"))
    other_compiler(os.path.join(good, "Spin.lproject"))
    stop_builds(good)
    stop_builds(project)
    if "--keep" not in sys.argv:
        shutil.rmtree(WORK, ignore_errors=True)
    print("%d failed" % len(failed) if failed else "all passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
