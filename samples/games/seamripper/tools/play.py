"""Plays Seam Ripper through the editor's tools with a small hand: aims with
look_to_puppet at a human turn speed, so screenshots show real play.

    python tools/play.py feel      # one shot and one pull, tick by tick
"""
import sys
from editor_pipe import Editor


def aim(ed, v, ticks=12, extra=None, key="look_to_puppet", shot=None):
    """Turns the aim by v[key] over `ticks` ticks."""
    x, y = v.get(key, [0, 0])
    return ed.step(ticks, shot=shot, look=[x / ticks, y / ticks], **(extra or {}))


def fresh(ed):
    ed.raw("stop")
    return ed.step(2)


if __name__ == "__main__":
    ed = Editor()
    v = fresh(ed)
    if sys.argv[1] == "feel":
        v = ed.step(200)
        v = aim(ed, v)
        print("shot: tick, kick(yaw,pitch) back rise roll")
        v = ed.step(1, press=["primary"], hold=["primary"])
        for k in range(1, 40):
            if k in (1, 2, 4, 6, 9, 13, 18, 24, 30, 38):
                print(k, v["kick_deg"], v["gun_back_rise_roll"], "fov", round(v["fov_deg"], 2))
            v = ed.step(1)
        v = ed.step(1, press=["secondary"])
        print("pull: tick, coming, kick, back rise, fov")
        for k in range(1, 60):
            if k % 4 == 1: print(k, v["coming"], v["kick_deg"], v["gun_back_rise_roll"], round(v["fov_deg"], 2), "cuts", v["cuts"])
            v = ed.step(1)
