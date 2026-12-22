"""The dynamics benchmark's tables, from both engines' results.

python compare_dynamics.py lane.json jolt.json lane_check.txt jolt_check.txt table.md

The check files are what `collision_bench check dynamics.bin poses.bin` prints
for each engine's final poses: one measure for both.
"""
import json
import re
import sys


def ms(ns, q):
    v = sorted(ns)
    return v[min(len(v) - 1, int(len(v) * q))] / 1.0e6


def checks(path):
    out = {}
    for line in open(path):
        name, rest = line.split(":", 1)
        out[name] = [float(x) for x in re.findall(r"[-+]?\d+\.?\d*(?:e[-+]?\d+)?", rest)]
    return out


def main():
    lane, jolt = (json.load(open(p)) for p in sys.argv[1:3])
    quality = [checks(p) for p in sys.argv[3:5]]
    by_name = {s["name"]: s for s in jolt["scenarios"]}
    t = lane["threads"], jolt["threads"]
    o = [
        f"Milliseconds a step: median (95th percentile). {t[0]} and {t[1]} threads.",
        "",
        f"| scenario | bodies | eng.physics, 1 thread | Jolt, 1 thread | Jolt / ours | eng.physics, {t[0]} threads | Jolt, {t[1]} threads | Jolt / ours |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in lane["scenarios"]:
        j = by_name[s["name"]]
        row = f"| {s['name']} | {s['n']} "
        for k in ("one", "many"):
            a, b = ms(s[k]["ns"], 0.5), ms(j[k]["ns"], 0.5)
            row += f"| {a:.2f} ({ms(s[k]['ns'], 0.95):.2f}) | {b:.2f} ({ms(j[k]['ns'], 0.95):.2f}) | {b / a:.2f}x "
        o.append(row + "|")
    o += [
        "",
        "Where the bodies were left (one checker for both; ours / Jolt):",
        "",
        "| scenario | mean depth, mm | most, mm | points over 20 mm | through the floor | moved sideways, mean m | most, m | energy at the end, J | awake at the end |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in lane["scenarios"]:
        n = s["name"]
        j = by_name[n]
        # mean depth, most, deep, of points, (20 mm), through, off, mean, most
        a, b = (q[n] for q in quality)
        cell = lambda k, f: f"{a[k]:{f}} / {b[k]:{f}}"
        o.append(
            f"| {n} | {cell(0, '.2f')} | {cell(1, '.0f')} | {a[2] / max(a[3], 1):.1%} / {b[2] / max(b[3], 1):.1%} "
            f"| {cell(5, '.0f')} | {cell(7, '.3f')} | {cell(8, '.2f')} "
            f"| {s['one']['energy'][-1]:.3g} / {j['one']['energy'][-1]:.3g} | {s['one']['awake'][-1]} / {j['one']['awake'][-1]} |"
        )
    text = "\n".join(o) + "\n"
    open(sys.argv[5], "w", encoding="utf-8", newline="\n").write(text)
    print(text)


main()
