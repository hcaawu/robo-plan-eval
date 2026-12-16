"""CP-SAT reference solver: optimal makespan, or proof that a deadline is infeasible.

Usage: python -m bench solve scenario.json [--deadline N] [--time 60]
"""
import argparse
import json

from ortools.sat.python import cp_model

from ..env import Env, run_plan


def solve(scn, deadline=None, time_limit=60.0, workers=8):
    tasks, robots = scn["tasks"], scn["robots"]
    T = list(tasks)
    horizon = sum(max(d["durations"].values()) for d in tasks.values()) + \
        2 * len(T) * max([r.get("travel_time", 0) for r in robots.values()] + [0])
    m = cp_model.CpModel()

    start = {t: m.NewIntVar(0, horizon, f"s_{t}") for t in T}
    end = {t: m.NewIntVar(0, horizon, f"e_{t}") for t in T}
    dur = {t: m.NewIntVar(min(d["durations"].values()), max(d["durations"].values()), f"d_{t}") for t, d in tasks.items()}
    task_iv = {t: m.NewIntervalVar(start[t], dur[t], end[t], f"iv_{t}") for t in T}

    pres, opt_iv = {}, {}  # (task, robot) -> bool / optional interval
    for t, d in tasks.items():
        lits = []
        for r, dr in d["durations"].items():
            p = m.NewBoolVar(f"p_{t}_{r}")
            pres[t, r] = p
            opt_iv[t, r] = m.NewOptionalIntervalVar(start[t], dr, end[t], p, f"oiv_{t}_{r}")
            m.Add(dur[t] == dr).OnlyEnforceIf(p)
            lits.append(p)
        m.AddExactlyOne(lits)

    for t, d in tasks.items():
        for p in d["preds"]:
            m.Add(start[t] >= end[p])

    for r in robots:  # each robot does one task at a time
        m.AddNoOverlap([iv for (t, rr), iv in opt_iv.items() if rr == r])
    for tool in scn["tools"]:
        m.AddNoOverlap([task_iv[t] for t in T if tasks[t]["tool"] == tool])
    for g in scn.get("exclusive_groups", {}).values():
        m.AddNoOverlap([task_iv[t] for t in g["tasks"]])
    for z, spec in scn["zones"].items():
        ivs = [task_iv[t] for t in T if tasks[t]["zone"] == z]
        if ivs:
            m.AddCumulative(ivs, [1] * len(ivs), spec["capacity"])

    # travel (uniform travel time, so pairwise gaps between different-zone tasks == consecutive gaps)
    for r, spec in robots.items():
        tt = spec.get("travel_time", 0)
        if not tt:
            continue
        mine = [t for t in T if r in tasks[t]["durations"]]
        for t in mine:
            if tasks[t]["zone"] != spec["start_zone"]:
                m.Add(start[t] >= tt).OnlyEnforceIf(pres[t, r])
        for i, a in enumerate(mine):
            for b in mine[i + 1:]:
                if tasks[a]["zone"] == tasks[b]["zone"]:
                    continue
                a_first = m.NewBoolVar(f"o_{r}_{a}_{b}")
                both = [pres[a, r], pres[b, r]]
                m.Add(start[b] >= end[a] + tt).OnlyEnforceIf(both + [a_first])
                m.Add(start[a] >= end[b] + tt).OnlyEnforceIf(both + [a_first.Not()])

    ms = m.NewIntVar(0, horizon, "makespan")
    m.AddMaxEquality(ms, list(end.values()))
    if deadline is not None:
        m.Add(ms <= deadline)
    m.Minimize(ms)

    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = time_limit
    s.parameters.num_workers = workers
    st = s.Solve(m)
    status = s.StatusName(st)
    out = {"status": status, "wall_time": round(s.WallTime(), 2)}
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        plan = []
        for t in T:
            r = next(r for r in tasks[t]["durations"] if s.Value(pres[t, r]))
            plan.append({"task": t, "robot": r, "start": s.Value(start[t])})
        plan.sort(key=lambda x: (x["start"], int(x["task"][1:])))
        out.update(makespan=int(s.ObjectiveValue()), lower_bound=int(s.BestObjectiveBound()), plan=plan)
    return out


def critical_path_lb(scn):
    tasks = scn["tasks"]
    memo = {}

    def fin(t):
        if t not in memo:
            memo[t] = min(tasks[t]["durations"].values()) + max((fin(p) for p in tasks[t]["preds"]), default=0)
        return memo[t]
    return max(fin(t) for t in tasks)


def plan_is_valid(scn, plan):
    env = Env(scn)
    results, _ = run_plan(env, plan)
    return all(r["ok"] for r in results) and env.finished()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench solve")
    ap.add_argument("scenario")
    ap.add_argument("--deadline", type=int)
    ap.add_argument("--time", type=float, default=60)
    a = ap.parse_args(argv)
    scn = json.load(open(a.scenario))
    res = solve(scn, a.deadline, a.time)
    print(f"status={res['status']}  makespan={res.get('makespan')}  bound={res.get('lower_bound')}  "
          f"critical_path_lb={critical_path_lb(scn)}  time={res['wall_time']}s")
    if "plan" in res:
        print(f"environment replay: valid={plan_is_valid(scn, res['plan'])}")


if __name__ == "__main__":
    main()
