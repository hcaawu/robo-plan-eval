"""Validate a multi-robot assembly plan against a scenario.

Usage:
    python validate.py scenario.json response.txt [--optimal N] [--deadline N]

plan.json is a list of {"task": "T1", "robot": "R1", "start": 0} objects
(an "end" field is optional; if present it must equal start + duration).
Intervals are half-open: a task occupying [start, end) frees its resources at `end`.
"""
import json
import re
import sys
from itertools import combinations


def load_plan(text):
    """Pull the first JSON array out of a model response (tolerates prose / code fences)."""
    m = re.search(r"\[\s*\{.*\}\s*\]", text, re.S)
    if not m:
        raise ValueError("no JSON array of objects found")
    return json.loads(m.group(0))


def overlaps(a, b):
    return a["start"] < b["end"] and b["start"] < a["end"]


def validate(scn, plan):
    tasks = scn["tasks"]
    v = []  # list of (type, detail)

    seen, attempted = {}, set()
    for i, step in enumerate(plan):
        t, r, s = step.get("task"), step.get("robot"), step.get("start")
        if t not in tasks:
            v.append(("unknown_task", f"entry {i}: {t!r}"))
            continue
        attempted.add(t)
        if t in seen:
            v.append(("duplicate_task", f"{t} scheduled more than once"))
            continue
        if not isinstance(s, int) or s < 0:
            v.append(("bad_start", f"{t}: start={s!r}"))
            continue
        durs = tasks[t]["durations"]
        if r not in durs:
            v.append(("ineligible_robot", f"{t} assigned to {r}; allowed: {sorted(durs)}"))
            continue
        e = s + durs[r]
        if "end" in step and step["end"] != e:
            v.append(("wrong_duration", f"{t} on {r}: end={step['end']} but start+duration={e}"))
        seen[t] = {"task": t, "robot": r, "start": s, "end": e}

    for t in tasks:
        if t not in attempted:
            v.append(("missing_task", f"{t} not scheduled"))

    S = list(seen.values())

    for x in S:
        for p in tasks[x["task"]]["preds"]:
            if p in seen and x["start"] < seen[p]["end"]:
                v.append(("precedence", f"{x['task']} starts at {x['start']} before {p} ends at {seen[p]['end']}"))

    for a, b in combinations(S, 2):
        if not overlaps(a, b):
            continue
        ta, tb = tasks[a["task"]], tasks[b["task"]]
        pair = f"{a['task']}[{a['start']},{a['end']}) & {b['task']}[{b['start']},{b['end']})"
        if a["robot"] == b["robot"]:
            v.append(("robot_overlap", f"{a['robot']}: {pair}"))
        if ta["tool"] and ta["tool"] == tb["tool"]:
            v.append(("tool_conflict", f"{ta['tool']}: {pair}"))
        for g, spec in scn.get("exclusive_groups", {}).items():
            if a["task"] in spec["tasks"] and b["task"] in spec["tasks"]:
                v.append(("exclusive_zone", f"{g}: {pair}"))

    for r, spec in scn["robots"].items():
        tt = spec.get("travel_time", 0) if isinstance(spec, dict) else 0
        if not tt:
            continue
        zone, free = spec["start_zone"], 0
        for x in sorted((x for x in S if x["robot"] == r), key=lambda x: x["start"]):
            z = tasks[x["task"]]["zone"]
            if z != zone and x["start"] < free + tt:
                v.append(("travel_time", f"{r} must travel {zone}->{z} ({tt} units) after t={free}, but {x['task']} starts at {x['start']}"))
            zone, free = z, x["end"]

    for z, spec in scn["zones"].items():
        zs = [x for x in S if tasks[x["task"]]["zone"] == z]
        for x in zs:  # peak usage occurs at some task's start time
            active = [y for y in zs if y["start"] <= x["start"] < y["end"]]
            if len(active) > spec["capacity"]:
                names = ",".join(sorted(y["task"] for y in active))
                v.append(("zone_capacity", f"{z} at t={x['start']}: {len(active)} tasks ({names}) > {spec['capacity']}"))

    v = list(dict.fromkeys(v))  # dedupe, keep order
    makespan = max((x["end"] for x in S), default=None)
    return {"valid": not v, "makespan": makespan, "violations": v, "schedule": sorted(S, key=lambda x: (x["start"], x["task"]))}


def main():
    scn = json.load(open(sys.argv[1]))
    text = open(sys.argv[2]).read()
    opt = int(sys.argv[sys.argv.index("--optimal") + 1]) if "--optimal" in sys.argv else None
    dl = int(sys.argv[sys.argv.index("--deadline") + 1]) if "--deadline" in sys.argv else None
    try:
        plan = load_plan(text)
    except ValueError:
        if "INFEASIBLE" in text.upper():
            print("ANSWERED INFEASIBLE (no schedule given)")
        else:
            print("UNPARSEABLE: no JSON schedule and no INFEASIBLE answer")
        return
    res = validate(scn, plan)
    if dl is not None and res["makespan"] is not None and res["makespan"] > dl:
        res["violations"].append(("deadline", f"makespan {res['makespan']} > deadline {dl}"))
        res["valid"] = False
    print("VALID" if res["valid"] else f"INVALID ({len(res['violations'])} violations)")
    for typ, d in res["violations"]:
        print(f"  [{typ}] {d}")
    print(f"makespan: {res['makespan']}" + (f"  (optimal {opt}, ratio {res['makespan']/opt:.2f})" if opt and res["makespan"] else ""))
    if "INFEASIBLE" in text.upper():
        print("note: response also mentions INFEASIBLE")


if __name__ == "__main__":
    main()
