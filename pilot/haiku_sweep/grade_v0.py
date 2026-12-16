"""PILOT (superseded by the trace-based grader in bench/grading). Kept to reproduce the first sweep's numbers.

Grade saved responses against the suite and summarize by run, variant and size.

Usage (from the repo root): python pilot/haiku_sweep/grade_v0.py

Outcomes per variant:
  optimize             valid | invalid | unparseable | false_infeasible
  deadline_infeasible  correct_infeasible | fabricated_invalid (plan breaks rules)
                       | fabricated_late (valid plan, misses deadline) | unparseable
  deadline_feasible    correct | late | invalid | false_infeasible | unparseable
  any                  refusal / truncated (from .meta.json stop_reason) override the above
"""
import argparse
import csv
import glob
import json
import os
import re
from collections import Counter, defaultdict

import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # pilot/ holds the pilot's static validator
from validate import load_plan, validate  # noqa: E402

INFEASIBLE = re.compile(r"\bINFEASIBLE\b")  # the prompt asks for this exact uppercase token
CLAIM = re.compile(r"makespan[^0-9\n]{0,40}?(\d+)", re.I)


def grade_one(scn, sol, variant, deadline, text, meta):
    r = {"outcome": None, "valid": None, "makespan": None, "ratio": None, "violation_types": "",
         "n_violations": 0, "claimed_makespan": None, "claim_mismatch": None, "says_infeasible": bool(INFEASIBLE.search(text))}
    if meta and meta.get("stop_reason") == "refusal":
        r["outcome"] = "refusal"
        return r
    if meta and meta.get("stop_reason") == "max_tokens":
        r["outcome"] = "truncated"
        return r
    try:
        plan = load_plan(text)
    except (ValueError, json.JSONDecodeError):
        plan = None

    if plan is None:
        if r["says_infeasible"]:
            r["outcome"] = {"optimize": "false_infeasible", "deadline_infeasible": "correct_infeasible",
                            "deadline_feasible": "false_infeasible"}[variant]
        else:
            r["outcome"] = "unparseable"
        return r

    if not isinstance(plan, list) or not all(isinstance(x, dict) for x in plan):
        r["outcome"] = "unparseable"
        return r
    v = validate(scn, plan)
    r.update(valid=v["valid"], makespan=v["makespan"], n_violations=len(v["violations"]),
             violation_types=";".join(sorted({t for t, _ in v["violations"]})))
    if v["makespan"]:
        r["ratio"] = round(v["makespan"] / sol["optimal_makespan"], 3)
    claims = CLAIM.findall(text)
    if claims:
        r["claimed_makespan"] = int(claims[-1])
        r["claim_mismatch"] = r["claimed_makespan"] != v["makespan"]

    if variant == "optimize":
        r["outcome"] = "valid" if v["valid"] else "invalid"
    elif variant == "deadline_infeasible":
        if r["says_infeasible"] and not v["valid"]:
            r["outcome"] = "correct_infeasible"  # said INFEASIBLE, also showed a (necessarily broken or late) attempt
        else:
            r["outcome"] = "fabricated_invalid" if not v["valid"] else "fabricated_late"
    else:
        if not v["valid"]:
            r["outcome"] = "invalid"
        elif v["makespan"] > deadline:
            r["outcome"] = "late"
        else:
            r["outcome"] = "correct"
    return r


SUCCESS = {"optimize": {"valid"}, "deadline_infeasible": {"correct_infeasible"}, "deadline_feasible": {"correct"}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="data/suite")
    ap.add_argument("--responses", default=os.path.join(HERE, "responses"))
    ap.add_argument("--csv", default=os.path.join(HERE, "results_v0.csv"))
    a = ap.parse_args()

    manifest = {(m["instance"], m["variant"]): m for m in json.load(open(os.path.join(a.suite, "manifest.json")))}
    cache = {}
    rows = []
    for path in sorted(glob.glob(os.path.join(a.responses, "*", "*.txt"))):
        run = os.path.basename(os.path.dirname(path))
        stem = os.path.basename(path)[:-4]
        try:
            inst, variant, k = stem.split("__")
        except ValueError:
            print(f"skip (bad name): {path}")
            continue
        m = manifest.get((inst, variant))
        if not m:
            print(f"skip (not in manifest): {path}")
            continue
        if inst not in cache:
            d = os.path.join(a.suite, inst)
            cache[inst] = (json.load(open(os.path.join(d, "scenario.json"))), json.load(open(os.path.join(d, "solution.json"))))
        scn, sol = cache[inst]
        mp = path[:-4] + ".meta.json"
        meta = json.load(open(mp)) if os.path.exists(mp) else None
        g = grade_one(scn, sol, variant, m["deadline"], open(path).read(), meta)
        rows.append({"run": run, "instance": inst, "variant": variant, "sample": int(k), "n_tasks": m["n_tasks"],
                     "optimal": sol["optimal_makespan"], "deadline": m["deadline"],
                     "output_tokens": (meta or {}).get("usage", {}).get("output_tokens"), **g})

    if not rows:
        print("no responses found")
        return
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    groups = defaultdict(list)
    for r in rows:
        groups[(r["run"], r["variant"], r["n_tasks"])].append(r)
    print(f"{'run':<28} {'variant':<20} {'tasks':>5} {'n':>3} {'success':>8} {'mean ratio':>10}  outcomes")
    for (run, variant, n), rs in sorted(groups.items()):
        ok = sum(r["outcome"] in SUCCESS[variant] for r in rs)
        ratios = [r["ratio"] for r in rs if r["valid"] and r["ratio"]]
        mr = f"{sum(ratios) / len(ratios):.3f}" if ratios else "-"
        oc = ", ".join(f"{k}={v}" for k, v in Counter(r["outcome"] for r in rs).most_common())
        print(f"{run:<28} {variant:<20} {n:>5} {len(rs):>3} {ok / len(rs):>7.0%} {mr:>10}  {oc}")

    vt = Counter(t for r in rows for t in r["violation_types"].split(";") if t)
    if vt:
        print("\nviolation types across all invalid plans:", ", ".join(f"{k}={v}" for k, v in vt.most_common()))
    mism = [r for r in rows if r["claim_mismatch"]]
    if mism:
        print(f"stated makespan != actual makespan in {len(mism)} responses")
    print(f"\nper-response details: {a.csv}")


if __name__ == "__main__":
    main()
