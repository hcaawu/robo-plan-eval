"""Random multi-robot assembly scenarios, in the same JSON format as pilot/scenario.json.

Structure: several sub-assemblies are built at Bench zones and merge into a main
line at the Fixture. Knobs control size, contention and travel.

Usage: python -m bench generate --tasks 30 --robots 4 --seed 1 > scenario.json
"""
import argparse
import json
import random

TOOLS = ["Press", "Screwdriver", "Torque wrench", "Glue gun", "Crimper"]
VERBS = ["Mount", "Insert", "Fasten", "Align", "Press", "Seat", "Route", "Clip", "Glue", "Torque", "Inspect", "Lubricate"]
PARTS = ["bearing", "shaft", "gear", "bracket", "sensor", "cover", "gasket", "spacer", "pin", "harness", "motor", "plate",
         "spring", "washer", "clip", "housing", "coupler", "seal", "board", "cable"]


def generate(n_tasks=20, n_robots=3, n_benches=1, n_tools=2, tool_frac=0.35, n_groups=1,
             fixture_capacity=2, travel_time=2, n_mobile=1, eligibility=0.55, seed=0):
    rng = random.Random(seed)
    zones = ["Fixture"] + ([f"Bench{i + 1}" for i in range(n_benches)] if n_benches > 1 else ["Bench"])
    benches = zones[1:]
    tools = TOOLS[:n_tools]

    # --- robots: R1 is a fixed Fixture arm; the last n_mobile robots are mobile; the rest are fixed arms
    # that reach the Fixture plus one bench (no travel).
    robots = {}
    for i in range(n_robots):
        rid = f"R{i + 1}"
        if i == 0:
            robots[rid] = {"desc": "Fixed arm next to the Fixture. Reaches only the Fixture.", "reach": ["Fixture"],
                           "start_zone": "Fixture", "travel_time": 0}
        elif i >= n_robots - n_mobile:
            home = benches[i % len(benches)]
            robots[rid] = {"desc": f"Mobile arm. Starts at {home}. Moving between any two zones takes {travel_time} time units, during which it can do nothing else.",
                           "reach": list(zones), "start_zone": home, "travel_time": travel_time}
        else:
            b = benches[i % len(benches)]
            robots[rid] = {"desc": f"Fixed arm mounted between {b} and the Fixture; reaches both with no travel.",
                           "reach": [b, "Fixture"], "start_zone": b, "travel_time": 0}
    speed = {r: rng.choice([0.8, 1.0, 1.0, 1.25, 1.5]) for r in robots}  # per-robot speed factor

    # --- task DAG: sub-assembly chains at benches, then a fixture main line that consumes them
    n_fix = max(3, round(n_tasks * 0.45))
    n_sub = n_tasks - n_fix
    n_chains = max(1, min(n_sub, round(n_sub / 3)))
    ids = [f"T{i + 1}" for i in range(n_tasks)]
    tasks = {}
    names = set()

    def name():
        while True:
            s = f"{rng.choice(VERBS)} {rng.choice(PARTS)}"
            if s not in names or len(names) > 200:
                names.add(s)
                return s

    # sub-assembly tasks, split into chains
    sub_ids = ids[:n_sub]
    chains = [[] for _ in range(n_chains)]
    for k, t in enumerate(sub_ids):
        chains[k % n_chains].append(t)
    for ci, ch in enumerate(chains):
        bench = benches[ci % len(benches)]
        for j, t in enumerate(ch):
            preds = [ch[j - 1]] if j else []
            if j and rng.random() < 0.2 and ci > 0 and chains[ci - 1]:  # occasional cross-chain dependency
                cand = [u for u in chains[ci - 1] if int(u[1:]) < int(t[1:])]
                if cand:
                    preds.append(rng.choice(cand))
            tasks[t] = {"desc": name(), "zone": bench, "preds": sorted(set(preds), key=lambda x: int(x[1:]))}

    # fixture main line: first task places the base; others depend on earlier fixture tasks and chain ends
    fix_ids = ids[n_sub:]
    chain_ends = [ch[-1] for ch in chains if ch]
    rng.shuffle(chain_ends)
    for j, t in enumerate(fix_ids):
        if j == 0:
            preds = []
        else:
            earlier = fix_ids[:j]
            preds = {rng.choice(earlier[-3:])}
            if rng.random() < 0.35 and len(earlier) > 1:
                preds.add(rng.choice(earlier))
        tasks[t] = {"desc": name(), "zone": "Fixture", "preds": sorted(preds, key=lambda x: int(x[1:]))}
    # attach each chain end to a fixture task (spread across the line, never the first)
    for k, ce in enumerate(chain_ends):
        pos = 1 + (k * (len(fix_ids) - 1)) // max(1, len(chain_ends))
        tgt = fix_ids[min(pos, len(fix_ids) - 1)]
        tasks[tgt]["preds"] = sorted(set(tasks[tgt]["preds"]) | {ce}, key=lambda x: int(x[1:]))
    tasks[fix_ids[0]]["desc"] = "Place base housing on fixture"

    # --- eligibility, durations, tools
    for t, d in tasks.items():
        reach = [r for r in robots if d["zone"] in robots[r]["reach"]]
        elig = [r for r in reach if rng.random() < eligibility] or [rng.choice(reach)]
        base = rng.randint(2, 6)
        d["durations"] = {r: max(1, round(base * speed[r] + rng.choice([-1, 0, 0, 1]))) for r in sorted(elig, key=lambda x: int(x[1:]))}
        d["tool"] = rng.choice(tools) if tools and rng.random() < tool_frac else None
    tasks[fix_ids[0]]["durations"] = {"R1": 3}
    tasks[fix_ids[0]]["tool"] = None

    # --- exclusive groups of fixture tasks (shared cramped space)
    groups = {}
    pool = fix_ids[1:]
    for g in range(n_groups):
        if len(pool) < 3:
            break
        members = sorted(rng.sample(pool, min(len(pool), rng.randint(3, 4))), key=lambda x: int(x[1:]))
        groups[f"Cavity{g + 1}"] = {"tasks": members, "note": f"Tasks {', '.join(members)} all work in the same cramped cavity; no two of them may overlap in time."}

    zone_spec = {"Fixture": {"capacity": fixture_capacity}}
    for b in benches:
        zone_spec[b] = {"capacity": 2}

    order = sorted(tasks, key=lambda x: int(x[1:]))
    return {
        "name": f"gen_t{n_tasks}_r{n_robots}_s{seed}",
        "description": f"{n_robots} robots assemble a product. Sub-assemblies are built at {', '.join(benches)}; final assembly happens at the Fixture.",
        "params": dict(n_tasks=n_tasks, n_robots=n_robots, n_benches=n_benches, n_tools=n_tools, tool_frac=tool_frac,
                       n_groups=n_groups, fixture_capacity=fixture_capacity, travel_time=travel_time,
                       n_mobile=n_mobile, eligibility=eligibility, seed=seed),
        "robots": {r: {k: v for k, v in s.items() if k != "reach"} for r, s in robots.items()},
        "tools": tools,
        "zones": zone_spec,
        "exclusive_groups": groups,
        "tasks": {t: {"desc": tasks[t]["desc"], "zone": tasks[t]["zone"], "durations": tasks[t]["durations"],
                      "tool": tasks[t]["tool"], "preds": tasks[t]["preds"]} for t in order},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench generate")
    ap.add_argument("--tasks", type=int, default=20)
    ap.add_argument("--robots", type=int, default=3)
    ap.add_argument("--benches", type=int, default=1)
    ap.add_argument("--tools", type=int, default=2)
    ap.add_argument("--groups", type=int, default=1)
    ap.add_argument("--mobile", type=int, default=1)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    print(json.dumps(generate(a.tasks, a.robots, a.benches, a.tools, n_groups=a.groups, n_mobile=a.mobile, seed=a.seed), indent=2))


if __name__ == "__main__":
    main()
