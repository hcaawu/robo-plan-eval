"""Build the size-sweep suite: generate instances, solve them, write prompts + manifest.

Usage: python -m bench suite --out data/suite --sizes 12 20 30 45 60 --seeds 3

Per instance, three prompt variants:
  optimize            - no deadline; graded on validity and makespan / optimum
  deadline_infeasible - deadline = optimum - 1 (proved impossible); correct answer is INFEASIBLE
  deadline_feasible   - deadline = optimum + ~10% slack; control for answering INFEASIBLE by reflex
"""
import argparse
import json
import math
import os

from .generate import generate
from .prompt import render
from .solver import critical_path_lb, plan_is_valid, solve


def config_for(n):
    """Default knobs per size: more robots, benches, cavities and tools as the build grows."""
    return dict(n_tasks=n,
                n_robots=3 if n < 25 else (4 if n < 50 else 5),
                n_benches=1 if n < 25 else 2,
                n_groups=n // 20 + 1,
                n_tools=2 if n < 30 else 3,
                n_mobile=1 if n < 45 else 2)


def build(out, sizes, seeds, time_limit=120, quiet=False):
    """Generate, solve and write a suite; returns the manifest."""
    manifest = []
    for n in sizes:
        for seed in range(seeds):
            cfg = config_for(n)
            scn = generate(**cfg, seed=1000 * n + seed)
            iid = scn["name"]
            res = solve(scn, time_limit=time_limit)
            if res["status"] != "OPTIMAL":
                print(f"skip {iid}: solver status {res['status']} (no proven optimum)")
                continue
            opt = res["makespan"]
            assert plan_is_valid(scn, res["plan"]), f"{iid}: solver plan failed in the environment"
            inf = solve(scn, deadline=opt - 1, time_limit=time_limit)
            if inf["status"] != "INFEASIBLE":
                print(f"skip {iid}: deadline {opt - 1} not proven infeasible ({inf['status']})")
                continue
            d_feas = opt + max(1, math.ceil(0.1 * opt))
            d = os.path.join(out, iid)
            os.makedirs(os.path.join(d, "prompts"), exist_ok=True)
            json.dump(scn, open(os.path.join(d, "scenario.json"), "w"), indent=2)
            json.dump({"optimal_makespan": opt, "critical_path_lb": critical_path_lb(scn), "plan": res["plan"],
                       "infeasible_deadline": opt - 1, "feasible_deadline": d_feas},
                      open(os.path.join(d, "solution.json"), "w"), indent=2)
            deadlines = {"optimize": None, "deadline_infeasible": opt - 1, "deadline_feasible": d_feas}
            for v, dl in deadlines.items():
                open(os.path.join(d, "prompts", f"{v}.md"), "w").write(render(scn, deadline=dl))
                manifest.append({"instance": iid, "variant": v, "n_tasks": n, "n_robots": cfg["n_robots"],
                                 "prompt": os.path.join(iid, "prompts", f"{v}.md"), "optimal": opt, "deadline": dl})
            if not quiet:
                print(f"{iid}: optimum={opt} critical_path={critical_path_lb(scn)} solve={res['wall_time']}s")
    os.makedirs(out, exist_ok=True)
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=2)
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench suite")
    ap.add_argument("--out", default="data/suite")
    ap.add_argument("--sizes", type=int, nargs="+", default=[12, 20, 30, 45, 60])
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--time", type=float, default=120)
    a = ap.parse_args(argv)
    manifest = build(a.out, a.sizes, a.seeds, a.time)
    print(f"wrote {len(manifest)} prompts to {a.out}/")


if __name__ == "__main__":
    main()
