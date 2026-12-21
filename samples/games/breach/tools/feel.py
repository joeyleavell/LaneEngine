"""Measures Breach's rifle in the running game, through the editor's tools only: one tick
at a time with play_step, reading game_state. Prints the numbers the README quotes and
writes them as CSV to .cache/feel/*.csv.

    python tools/feel.py

1. ADS: right mouse held from the hip, 16 ticks: how far down the sights, the FOV.
2. Recoil: the trigger held for 12 shots (hip, then aimed), then let go for 1 s: the
   camera kick, the aim, the viewmodel's kick, spread.
3. Reload: from 1 round (chambered) and from empty: ticks until the magazine is in.
"""
import csv, os
from editor_pipe import Editor, SAMPLE
from play import step

OUT = os.path.join(SAMPLE, ".cache", "feel")
os.makedirs(OUT, exist_ok=True)
ed = Editor()
ed.raw("stop")
v = step(ed, 1, {})


def write(name, rows):
    with open(os.path.join(OUT, name + ".csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(rows[0].keys())
        for r in rows:
            w.writerow(r.values())


# 1. ADS
rows = []
for t in range(16):
    v = step(ed, 1, {"hold": ["secondary"]})
    rows.append({"tick": t + 1, "ms": round((t + 1) * 1000 / 120, 1), "ads": v["ads"], "fov_deg": v["fov_deg"]})
write("ads", rows)
print("ADS: " + "  ".join(f"{r['ms']}ms {r['ads']:.2f}" for r in rows[::3]) + f"  -> fov {rows[-1]['fov_deg']:.1f} deg")
v = step(ed, 20, {})


# 2. recoil: look at the sky over the wall so nothing is hit, then fire
def burst(aim, name):
    global v
    hold = ["secondary"] if aim else []
    v = step(ed, 30, {"hold": hold})
    p0 = v["pitch_deg"]
    rows = []
    t = 0
    start_shots = v["shots"]
    while v["shots"] - start_shots < 12:
        v = step(ed, 1, {"hold": hold + ["primary"]})
        t += 1
        rows.append({"tick": t, "firing": 1, "shots": v["shots"] - start_shots, "kick_up_deg": v["kick_deg"][1],
                     "kick_side_deg": v["kick_deg"][0], "aim_pitch_deg": v["pitch_deg"] - p0,
                     "gun_back_m": v["gun_spring"][0], "gun_rise_deg": v["gun_spring"][1],
                     "spread_deg": v["spread_deg"]})
    for k in range(120):
        v = step(ed, 1, {"hold": hold})
        t += 1
        rows.append({"tick": t, "firing": 0, "shots": v["shots"] - start_shots, "kick_up_deg": v["kick_deg"][1],
                     "kick_side_deg": v["kick_deg"][0], "aim_pitch_deg": v["pitch_deg"] - p0,
                     "gun_back_m": v["gun_spring"][0], "gun_rise_deg": v["gun_spring"][1],
                     "spread_deg": v["spread_deg"]})
    write(name, rows)
    fire = [r for r in rows if r["firing"]]
    peak = max(r["kick_up_deg"] + r["aim_pitch_deg"] for r in rows)
    end = rows[-1]["kick_up_deg"] + rows[-1]["aim_pitch_deg"]
    at = {k: rows[len(fire) + k - 1] for k in (12, 24, 60)}
    print(f"{name}: 12 shots in {len(fire)} ticks ({len(fire) / 120:.3f} s); climb peaks at {peak:.2f} deg, "
          f"{end:.2f} deg kept a second after letting go ({100 * (1 - end / peak):.0f}% recovered); "
          f"kick left after 0.1/0.2/0.5 s: {at[12]['kick_up_deg']:.2f}/{at[24]['kick_up_deg']:.2f}/{at[60]['kick_up_deg']:.2f} deg; "
          f"spread first {fire[0]['spread_deg']:.2f} -> {max(r['spread_deg'] for r in fire):.2f} deg, "
          f"{rows[-1]['spread_deg']:.2f} after 1 s; gun kick peak {max(r['gun_back_m'] for r in rows) * 100:.1f} cm, "
          f"{max(r['gun_rise_deg'] for r in rows):.1f} deg")
    # take the climb back out (a player pulls down)
    v = step(ed, 1, {"look": [0, -(v["pitch_deg"] - p0) * 0.017453 / 0.0022]})


v = step(ed, 1, {"look": [0, -150]})   # up at the sky
burst(False, "recoil_hip")
burst(True, "recoil_aimed")


# 3. reload
def reload_from(rounds_left, name):
    global v
    while v["rounds"] > rounds_left:
        v = step(ed, 1, {"hold": ["primary"]})
    v = step(ed, 30, {})
    v = step(ed, 1, {"press": ["r"]})
    t = 1
    swap = None
    before = v["rounds"]
    while v["reloading"]:
        v = step(ed, 1, {})
        t += 1
        if swap is None and v["rounds"] != before:
            swap = t
    print(f"{name}: from {rounds_left} round(s): magazine in at {swap / 120:.2f} s, done at {t / 120:.2f} s, {v['rounds']} rounds")


reload_from(1, "tactical")
reload_from(0, "empty")
ed.raw("stop")


# 4. movement: walking (bob), a jump and its landing dip, a mouse flick (sway)
ed.raw("stop")
v = step(ed, 1, {})
rows = []
for t in range(90):
    v = step(ed, 1, {"hold": ["w"]})
    rows.append({"tick": t + 1, "speed": v["speed"], "bob": v["bob"], "eye_y": v["eye"][1]})
eyes = [r["eye_y"] for r in rows[45:]]
print(f"walk: {rows[-1]['speed']:.2f} m/s after {len(rows) / 120:.2f} s (reached {next(r['tick'] for r in rows if r['speed'] > 6.0) / 120:.2f} s), "
      f"head bob {100 * (max(eyes) - min(eyes)):.1f} cm peak to peak")
v = step(ed, 30, {})
v = step(ed, 1, {"press": ["jump"]})
trace = []
for t in range(200):
    v = step(ed, 1, {})
    trace.append((v["feet"][1], v["dip_m"], v["grounded"]))
apex = max(f for f, d, g in trace)
land = next(i for i, (f, d, g) in enumerate(trace) if g and i > 5)
dip = min(d for f, d, g in trace)
print(f"jump: apex {apex:.2f} m, lands after {land / 120:.2f} s, landing dip {100 * dip:.1f} cm, "
      f"back within 1 mm after {(next(i for i in range(land + 1, len(trace)) if abs(trace[i][1]) < 0.001) - land) / 120:.2f} s")
write("movement", [{"tick": i, "feet_y": f, "dip": d, "grounded": g} for i, (f, d, g) in enumerate(trace)])
sw = []
for t in range(40):
    v = step(ed, 1, {"look": [12, 0] if t < 8 else [0, 0]})
    sw.append(v["sway_deg"][0])
print(f"sway: a flick of 96 px pushes the gun {min(sw):.1f} deg behind the mouse, "
      f"back to {sw[-1]:.2f} deg {32 / 120:.2f} s after it stops (overshoot {max(sw):.2f} deg)")
ed.raw("stop")
