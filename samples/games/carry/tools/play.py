"""Plays Carry the Day through the editor's play tools and says how it went: walks the trail,
lights the lamps asked for, takes the leaves over the gorge if they (or the lantern) allow, and
lights the beacon.

    python tools/play.py 0123456            # which lamps to light ("" or none for none)
        [--leaves] [--raise] [--shots every_metres] [--name run] [--pipe carry] [--stop metres] [--no-end]
"""
import argparse, math, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from editor_pipe import Editor, SAMPLE

LAMPS = [(6.4, 66.5), (11.2, 13.6), (67.0, -44.8), (122.6, 44.0), (147.4, 123.6), (287.2, 27.4), (320.4, -88.4)]


def trail():
    out = subprocess.run([os.path.join(SAMPLE, "lane-out", "survey", "survey.exe"), "trail"], capture_output=True, text=True).stdout
    rows = [[float(v) for v in l.split()] for l in out.splitlines() if l[:1].isdigit()]
    return [(r[0], r[1], r[3]) for r in rows]


class Bot:
    def __init__(self, a):
        self.a, self.ed, self.n, self.ticks, self.log = a, Editor(a.pipe), 0, 0, []
        self.ed.raw("stop")
        self.ed.call("play")
        self.v = self.step(200)

    def step(self, ticks, shot=None, **inp):
        self.ticks += ticks
        self.v = self.ed.step(ticks, shot and f"{self.a.name}_{shot}", **inp)
        return self.v

    def shot(self, label):
        self.step(1, f"{self.n:02d}_{label}")
        self.n += 1

    def steer(self, x, z, ticks=16, hold=()):
        """A few ticks toward (x, z), the camera coming round as a hand on the mouse would."""
        v = self.v
        px, _, pz = v["player"]
        want = math.atan2(x - px, z - pz)
        turn = (want - v["yaw"] + math.pi) % (2 * math.pi) - math.pi
        dyaw = max(-0.05, min(0.05, turn * 0.12)) if abs(turn) > 0.03 else 0
        d = want - v["yaw"]
        return self.step(ticks, move=[-math.sin(d), -math.cos(d)], look=[-dyaw / 0.0026 / ticks * 2, 0], hold=list(hold))

    def go(self, x, z, near=1.2, limit=1500, hold=()):
        t, best = 0, 1e9
        while t < limit:
            v = self.steer(x, z, hold=hold)
            t += 16
            d = math.hypot(v["player"][0] - x, v["player"][2] - z)
            if d < near: return True
            if v["phase"] != "walk": return False
        print(f"  stuck {d:.1f} m from ({x:.0f}, {z:.0f}) at {v['player']}")
        return False

    def light(self, k):
        self.go(*LAMPS[k], near=2.3)
        self.step(2, press=["use"])
        if self.v["phase"] == "give":
            self.step(120)
            self.shot(f"give{k}")
            self.step(230)
        self.say(f"lamp {k}")

    def say(self, what):
        v = self.v
        print(f"{self.ticks / 120:6.1f} s  {what:12s} along {v['along']:6.0f}  sun {v['sun']:6.1f}  lantern {v['lantern']:.2f}  "
              f"lit {v['lit']}  falls {v['falls']}  {v['phase']}  {v['line'][:60]}", flush=True)
        if what in ("the top", "the end"):
            print("         sound", {k: x for k, x in self.ed.call("game_state")[0]["sound"].items() if k in ("voices", "peak", "loudest", "silent_plays")})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("lamps", nargs="?", default="")
    p.add_argument("--leaves", action="store_true"); p.add_argument("--raise", dest="up", action="store_true")
    p.add_argument("--shots", type=float, default=0); p.add_argument("--name", default="run"); p.add_argument("--pipe", default="carry")
    p.add_argument("--stop", type=float, default=2000); p.add_argument("--no-end", action="store_true")
    a = p.parse_args()
    t0 = time.time()
    b = Bot(a)
    if a.shots: b.shot("title")
    b.step(3, move=[0, -1])
    way = trail()
    lamps = [int(c) for c in a.lamps if c.isdigit()]
    todo = {k: min(way, key=lambda r: math.hypot(r[1] - LAMPS[k][0], r[2] - LAMPS[k][1]))[0] for k in lamps}
    if 0 in todo: b.light(0); del todo[0]
    next_shot, i, falls = a.shots, 1, 0
    while i < len(way) and way[i][0] < a.stop:
        s, x, z = way[i]
        b.go(x, z, limit=900)
        if b.v["phase"] == "dark" or b.v["falls"] > falls:
            falls = b.v["falls"]
            while b.v["phase"] == "dark": b.step(20)
            b.say("the dark")
            if falls > 2: break
            i = min(range(len(way)), key=lambda j: math.hypot(way[j][1] - b.v["player"][0], way[j][2] - b.v["player"][2])) + 1
            continue
        for k in [k for k, at in sorted(todo.items()) if s >= at - 1 and s < at + 60]:
            b.light(k); del todo[k]
        if a.leaves and 250 < s < 470:
            b.shot("leaves_before") if a.shots else None
            for q in ((126, 52), (131, 61), (133.4, 69.5)): b.go(*q, near=0.8)
            hold = ["primary"] if a.up else []
            b.step(60, hold=hold)
            for k in range(1, 8):
                b.go(133.6 + 8 * k / 7, 71.5 + 24 * k / 7, near=0.6, hold=hold)
                if k == 3 and a.shots: b.step(1, "leaves", hold=hold)
            b.go(143.6, 103, near=1); b.go(147, 116, near=1.5)
            b.say("leaves")
            i = next(j for j, r in enumerate(way) if r[0] > 478)
            for k in [k for k in todo if k == 4]:
                b.light(k); del todo[k]
            continue
        if a.shots and s >= next_shot:
            b.shot(f"{int(s)}m"); b.say("shot"); next_shot += a.shots
        i += 1
    b.say("the top")
    if a.stop > 1100 and not a.no_end:
        b.go(402, -3.5, near=1.0)
        b.step(2, press=["use"])
        for k in range(60):
            if a.shots and k % 4 == 1: b.shot(f"end{k}")
            b.step(120)
            if b.v["phase"] == "done": break
        b.step(300); b.say("the end")
        if a.shots: b.shot("done")
    print(f"played {b.ticks / 120:.0f} s in {time.time() - t0:.0f} s")


main()
