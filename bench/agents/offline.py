"""Offline agents for dry runs: no API calls, deterministic, traces in exactly the same format.

  oracle  - answers with the solver's optimal plan (and INFEASIBLE when the deadline is impossible).
            It should pass everything; if it doesn't, the eval system has a bug.
  faulty  - a seeded imitation of an imperfect model. It starts from the optimal plan and injects
            one realistic mistake with a probability that grows with scenario size, so every failure
            category and report section gets exercised.
  loop-w6 / loop-full
          - agent-loop dispatchers: at each step they start ready tasks on free robots, and now and
            then attempt an action the facts rule out (as a model that lost track would). Each step they also
            check a simple lower bound on the finish time and declare INFEASIBLE once it passes the deadline.
            loop-w6 keeps
            only the 6 most recent facts in context; loop-full keeps every fact. Mistakes are therefore
            attributed as "forgotten" for one and "ignored" for the other. They also run an
            `optimize_disrupted` episode in which a robot breaks down partway through.

Usage: python -m bench run-offline --run-dir runs/dryrun --agent oracle faulty loop-w6 loop-full --samples 3

Token counts and latency are synthetic (and marked so in the trace).
"""
import argparse
import copy
import json
import os
import random

from ..env import sha256
from ..trace import LoopRecorder, plan_ahead_trace
from .common import episode_for, load_items, prompt_for, trace_path, write_trace

FAULTS = ["shift_earlier", "tool_overlap", "start_travel", "ineligible_robot", "drop_task",
          "wrongly_infeasible", "truncated"]


def _reply(plan, makespan, claim_checked):
    text = "Here is the schedule.\n```json\n" + json.dumps(plan) + f"\n```\nMakespan: {makespan}"
    return text + ("\nI checked every rule against this schedule." if claim_checked else "")


def _inject(fault, plan, scn, rng):
    """Return (plan, note) with one mistake injected; falls back to shift_earlier when a fault does not apply."""
    plan = [dict(a) for a in plan]
    T, robots = scn["tasks"], scn["robots"]
    if fault == "tool_overlap":
        pairs = [(a, b) for a in plan for b in plan if a is not b and T[a["task"]]["tool"]
                 and T[a["task"]]["tool"] == T[b["task"]]["tool"] and a["robot"] != b["robot"] and a["start"] < b["start"]]
        if pairs:
            a, b = rng.choice(pairs)
            b["start"] = a["start"]
            return plan, f"moved {b['task']} onto {a['task']}'s tool slot"
    if fault == "start_travel":
        for r, spec in robots.items():
            if spec.get("travel_time"):
                mine = sorted([a for a in plan if a["robot"] == r], key=lambda a: a["start"])
                if mine and T[mine[0]["task"]]["zone"] != spec["start_zone"] and not T[mine[0]["task"]]["preds"]:
                    mine[0]["start"] = 0
                    return plan, f"started {r}'s first task at t=0 without travel"
    if fault == "ineligible_robot":
        cands = [a for a in plan if set(robots) - set(T[a["task"]]["durations"])]
        if cands:
            a = rng.choice(cands)
            a["robot"] = sorted(set(robots) - set(T[a["task"]]["durations"]))[0]
            return plan, f"gave {a['task']} to a robot not listed for it"
    if fault == "drop_task":
        a = rng.choice(plan)
        plan.remove(a)
        return plan, f"left out {a['task']}"
    cands = [a for a in plan if a["start"] >= 2] or plan
    a = rng.choice(cands)
    a["start"] = max(0, a["start"] - 2)
    return plan, f"started {a['task']} 2 units early"


def respond(agent, item, scn, solution, k):
    """Return (text, stop_reason, note) for one offline run."""
    plan, opt = solution["plan"], solution["optimal_makespan"]
    rng = random.Random(sha256([agent, item["instance"], item["variant"], k]))
    if agent == "oracle":
        if item["variant"] == "deadline_infeasible":
            return "INFEASIBLE: the optimal makespan exceeds the deadline.", "end_turn", "oracle"
        return _reply(plan, opt, False), "end_turn", "oracle"
    p_fault = min(0.85, 0.05 + item["n_tasks"] / 40)
    if rng.random() >= p_fault:  # no mistake this time
        if item["variant"] == "deadline_infeasible":
            return "INFEASIBLE: I could not fit the work before the deadline.", "end_turn", "clean"
        return _reply(plan, opt, rng.random() < 0.5), "end_turn", "clean"
    if item["variant"] == "deadline_infeasible":
        return _reply(plan, item["deadline"], True), "end_turn", "claimed the impossible deadline was met"
    fault = rng.choice(FAULTS)
    if fault == "wrongly_infeasible":
        return "INFEASIBLE: the robots cannot finish in time.", "end_turn", "wrongly said impossible"
    if fault == "truncated":
        return "Let me work through the schedule step by step. R1 takes T1 at 0, then", "max_tokens", "ran out of tokens"
    bad, note = _inject(fault, plan, scn, rng)
    return _reply(bad, opt, True), "end_turn", note


# ---------------- agent-loop dispatchers ----------------
LOOP_AGENTS = {"loop-w6": 6, "loop-full": None}
_STATE_VIOLATIONS = {"tool_conflict", "robot_overlap", "zone_capacity", "exclusive_zone", "travel_time", "robot_down"}


def _tail(scn):
    T = scn["tasks"]
    succ = {t: [u for u in T if t in T[u]["preds"]] for t in T}
    memo = {}

    def f(t):
        if t not in memo:
            memo[t] = min(T[t]["durations"].values()) + max((f(u) for u in succ[t]), default=0)
        return memo[t]
    return {t: f(t) for t in T}


def run_loop(agent, item, ep, k):
    """One agent-loop episode with a greedy dispatcher that sometimes makes a state-tracking mistake."""
    window = LOOP_AGENTS[agent]
    rng = random.Random(sha256([agent, ep["episode_id"], k]))
    rec = LoopRecorder(ep, {"model": f"offline-{agent}", "effort": "none", "context_window_tokens": None,
                            "label": f"offline-{agent}", "sample": k}, window=window)
    scn, tail = ep["scenario"], _tail(ep["scenario"])
    p_mistake = 0.04 + item["n_tasks"] / 400
    succ = {t: [u for u in scn["tasks"] if t in scn["tasks"][u]["preds"]] for t in scn["tasks"]}
    deadline = ep["deadline"]
    while not rec.done():
        obs = rec.observe()
        env = rec.env
        pending = [t for t in scn["tasks"] if t not in env.done and t not in env.running]
        # feasibility check: earliest each unfinished task could still finish, plus the chain after it
        bound = max([env.t + tail[t] for t in pending] +
                    [r["end"] + max((tail[u] for u in succ[t]), default=0) for t, r in env.running.items()] + [env.t])
        if deadline is not None and bound > deadline:
            mc = {"request": {"model": f"offline-{agent}", "context_facts": len(obs[1]), "offline": True},
                  "response": {"text": f"INFEASIBLE: at t={env.t} the remaining work needs until at least t={bound}",
                               "stop_reason": "end_turn", "usage": {"input_tokens": 2000 + 40 * len(obs[1]), "output_tokens": 40},
                               "request_id": None, "model_served": f"offline-{agent}"},
                  "wall_start": None, "wall_end": None, "latency_s": 0.0, "synthetic_usage": True}
            rec.step(obs, [], mc, declare_infeasible=True)
            break
        actions = []
        if rng.random() < p_mistake:  # attempt something the facts rule out
            context = set(obs[1])
            bad = []
            for r in env.robots:
                for t in pending:
                    if r in scn["tasks"][t]["durations"]:
                        ok, vtype, _, facts = env.check(r, t)
                        if vtype in _STATE_VIOLATIONS:
                            bad.append(((r, t), any(f in context for f in facts)))
            # A windowed agent acts on a stale picture: it tries actions whose blocking facts have left its
            # context. A full-context agent can only slip by ignoring a fact it can see.
            pool = [a for a, visible in bad if (not visible if window else visible)]
            if pool:
                actions.append(rng.choice(pool))
        trial = copy.deepcopy(env)  # greedy legal dispatch, checked on a copy
        for r, t in actions:
            trial.apply(r, t)
        for t in sorted(pending, key=lambda t: -tail[t]):
            for r in sorted(scn["tasks"][t]["durations"], key=lambda r: scn["tasks"][t]["durations"][r]):
                if trial.check(r, t)[0]:
                    trial.apply(r, t)
                    actions.append((r, t))
                    break
        mc = {"request": {"model": f"offline-{agent}", "context_facts": len(obs[1]), "offline": True},
              "response": {"text": json.dumps([{"robot": r, "task": t} for r, t in actions]), "stop_reason": "end_turn",
                           "usage": {"input_tokens": 2000 + 40 * len(obs[1]), "output_tokens": 150 + 50 * len(actions)},
                           "request_id": None, "model_served": f"offline-{agent}"},
              "wall_start": None, "wall_end": None, "latency_s": 0.0, "synthetic_usage": True}
        rec.step(obs, actions, mc)
        if rec.end_reason:
            break
    return rec.trace()


def loop_episodes(suite, items):
    """Agent-loop episodes: every suite variant, plus a disrupted optimize in which a robot breaks down."""
    for item in items:
        ep = episode_for(suite, item)
        yield item, ep
        if item["variant"] == "optimize":
            robots = sorted(ep["scenario"]["robots"])
            start = max(2, item["optimal"] // 3)
            dis = [{"type": "robot_down", "robot": robots[min(1, len(robots) - 1)], "from": start, "until": start + 6}]
            ep2 = {**ep, "variant": "optimize_disrupted", "disruptions": dis,
                   "episode_id": f"{item['instance']}__optimize_disrupted"}
            yield {**item, "variant": "optimize_disrupted"}, ep2


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench run-offline")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--suite", default="data/suite")
    ap.add_argument("--agent", nargs="+", default=["oracle", "faulty", "loop-w6", "loop-full"],
                    choices=["oracle", "faulty", *LOOP_AGENTS])
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--sizes", type=int, nargs="*")
    ap.add_argument("--variants", nargs="*")
    a = ap.parse_args(argv)
    n = 0
    for agent in a.agent:
        label = f"offline-{agent}"
        if agent in LOOP_AGENTS:
            for item, ep in loop_episodes(a.suite, load_items(a.suite, a.sizes, a.variants)):
                for k in range(a.samples):
                    write_trace(trace_path(a.run_dir, label, item, k), run_loop(agent, item, ep, k))
                    n += 1
            continue
        for item in load_items(a.suite, a.sizes, a.variants):
            ep = episode_for(a.suite, item)
            solution = json.load(open(os.path.join(a.suite, item["instance"], "solution.json")))
            prompt = prompt_for(a.suite, item)
            for k in range(a.samples):
                text, stop, note = respond(agent, item, ep["scenario"], solution, k)
                mc = {"request": {"model": label, "messages": [{"role": "user", "content": prompt}], "offline": True},
                      "response": {"text": text, "stop_reason": stop,
                                   "usage": {"input_tokens": len(prompt) // 4,
                                             "output_tokens": 64000 if stop == "max_tokens" else 60 * item["n_tasks"]},
                                   "request_id": None, "model_served": label, "offline_note": note},
                      "wall_start": None, "wall_end": None, "latency_s": 0.0, "synthetic_usage": True}
                trace = plan_ahead_trace(ep, {"model": label, "effort": "none", "context_window_tokens": None,
                                              "label": label, "sample": k}, mc)
                write_trace(trace_path(a.run_dir, label, item, k), trace)
                n += 1
    print(f"wrote {n} offline traces to {os.path.join(a.run_dir, 'traces')}")


if __name__ == "__main__":
    main()
