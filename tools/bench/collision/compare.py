"""Compares the two harnesses' results on the shared scenarios.

    python compare.py results/lane.json results/jolt.json [results/table.md]

First the answers: the same nearest hit (hit or miss, and distance or fraction
within a tolerance; for rays against bodies the same body), the same overlap
sets, and for characters how far apart their final positions are (two
different controllers: they are not expected to match). Then a Markdown
table of each scenario's median and 95th percentile frame time, one thread
and many.
"""
import json
import math
import sys

KIND = {1: "rays vs Sponza", 2: "rays vs moving bodies", 3: "broad-phase update", 4: "sweeps vs Sponza", 5: "overlaps", 6: "characters"}
RAY_TOL = 1e-3      # distance, absolute, plus RAY_REL of the distance
RAY_REL = 1e-4
SWEEP_TOL = 2e-3    # fraction of a 4-unit motion: 8 mm


def frames(rec):
    p = rec["phases"]
    ns = rec["ns"]
    return [sum(ns[i * p:(i + 1) * p]) for i in range(len(ns) // p)]


def phase(rec, k):
    p = rec["phases"]
    return rec["ns"][k::p]


def pct(v, q):
    v = sorted(v)
    if not v:
        return 0.0
    i = min(len(v) - 1, int(math.ceil(q * len(v))) - 1)
    return v[max(i, 0)]


def ms(x):
    return x / 1e6


def compare_hits(a, b, kind):
    n = len(a)
    miss = dist = body = 0
    worst = 0.0
    for (ta, ia), (tb, ib) in zip(a, b):
        ha, hb = ia >= 0, ib >= 0
        if ha != hb:
            miss += 1
            continue
        if not ha:
            continue
        d = abs(ta - tb)
        tol = SWEEP_TOL if kind == 4 else RAY_TOL + RAY_REL * abs(ta)
        if d > tol:
            dist += 1
        worst = max(worst, d)
        if kind == 2 and ia != ib and d <= tol:
            body += 1
    return n, miss, dist, body, worst


def compare_sets(a, b):
    diff = 0
    only_a = only_b = 0
    for x, y in zip(a, b):
        sx, sy = set(x), set(y)
        if sx != sy:
            diff += 1
            only_a += len(sx - sy)
            only_b += len(sy - sx)
    return len(a), diff, only_a, only_b


def compare_feet(a, b):
    d = [math.dist(p, q) for p, q in zip(a, b)]
    fell_a = sum(1 for p in a if p[1] < -0.1)
    fell_b = sum(1 for p in b if p[1] < -0.1)
    return len(d), sum(d) / max(len(d), 1), pct(d, 0.95), max(d) if d else 0.0, fell_a, fell_b


def main():
    lane = json.load(open(sys.argv[1]))
    jolt = json.load(open(sys.argv[2]))
    out_path = sys.argv[3] if len(sys.argv) > 3 else None
    by_name = {s["name"]: s for s in jolt["scenarios"]}
    lines = []
    lines.append(f"Engines: {lane['engine']} and {jolt['engine']}; {lane['threads']} and {jolt['threads']} threads.")
    lines.append(f"Static Sponza setup: eng.collision BVH {ms(lane['sponza_build_ns']):.1f} ms, Jolt MeshShape {ms(jolt['sponza_build_ns']):.1f} ms.")
    lines.append("")
    lines.append("### Agreement")
    lines.append("")
    lines.append("| scenario | answers | disagree | detail |")
    lines.append("|---|---:|---:|---|")
    for s in lane["scenarios"]:
        j = by_name.get(s["name"])
        if not j:
            continue
        k = s["kind"]
        if k in (1, 2, 4):
            n, miss, dist, body, worst = compare_hits(s["answers"], j["answers"], k)
            what = "fraction" if k == 4 else "distance"
            detail = f"{miss} hit/miss, {dist} {what} beyond tolerance, largest {what} gap {worst:.2g}"
            if k == 2:
                detail += f", {body} other body at the same distance"
            lines.append(f"| {s['name']} | {n} | {miss + dist} | {detail} |")
        elif k == 5:
            n, diff, oa, ob = compare_sets(s["answers"], j["answers"])
            lines.append(f"| {s['name']} | {n} | {diff} | sets differ: {oa} bodies only eng.collision found, {ob} only Jolt |")
        elif k == 6:
            n, mean, p95, worst, fa, fb = compare_feet(s["answers"], j["answers"])
            lines.append(f"| {s['name']} | {n} | n/a | final feet apart: mean {mean:.2f} m, p95 {p95:.2f} m, most {worst:.2f} m; fell through the floor: {fa} and {fb} |")
    lines.append("")
    lines.append("### Time per frame (ms): median / p95")
    lines.append("")
    lt, jt = lane["threads"], jolt["threads"]
    lines.append(f"| scenario | what a frame is | eng.collision 1 thread | Jolt 1 thread | Jolt faster | eng.collision {lt} threads | Jolt {jt} threads | Jolt faster |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for s in lane["scenarios"]:
        j = by_name.get(s["name"])
        if not j:
            continue
        row = [s["name"], frame_label(s)]
        for key in ("one", "many"):
            a, b = frames(s[key]), frames(j[key])
            ma, mb = pct(a, 0.5), pct(b, 0.5)
            row.append(f"{ms(ma):.3f} / {ms(pct(a, 0.95)):.3f}")
            row.append(f"{ms(mb):.3f} / {ms(pct(b, 0.95)):.3f}")
            row.append(f"{ma / mb:.2f}x" if mb > 0 else "")
        lines.append("| " + " | ".join(row) + " |")
    # Moving rays: the update and the rays apart.
    lines.append("")
    lines.append("Rays against moving bodies, the two phases apart (median ms, one thread / many):")
    lines.append("")
    lines.append("| scenario | eng.collision update | Jolt update | eng.collision rays | Jolt rays |")
    lines.append("|---|---:|---:|---:|---:|")
    for s in lane["scenarios"]:
        j = by_name.get(s["name"])
        if not j or s["kind"] != 2:
            continue
        cells = [s["name"]]
        for p in (0, 1):
            for e in (s, j):
                cells.append(f"{ms(pct(phase(e['one'], p), 0.5)):.3f} / {ms(pct(phase(e['many'], p), 0.5)):.3f}")
        lines.append("| " + " | ".join([cells[0], cells[1], cells[2], cells[3], cells[4]]) + " |")
    text = "\n".join(lines) + "\n"
    print(text)
    if out_path:
        open(out_path, "w", encoding="utf-8", newline="\n").write(text)


def frame_label(s):
    n = s["n"]
    k = s["kind"]
    q = len(s["answers"])
    if k == 1:
        return f"{q} rays"
    if k == 2:
        return f"move {n} bodies, {q} rays"
    if k == 3:
        return f"move {n} bodies, update"
    if k == 4:
        return f"{q // 2} sphere + {q - q // 2} capsule sweeps"
    if k == 5:
        return f"{q} overlaps among {n} bodies"
    if k == 6:
        return f"{q} characters, one step"
    return ""


if __name__ == "__main__":
    main()
