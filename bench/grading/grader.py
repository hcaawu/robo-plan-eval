"""Grade traces: one binary outcome, at most one failure category and one attribution per run,
the first failure point, and quality metrics.

Usage: python -m bench grade --run-dir runs/NAME

Reads runs/NAME/traces/<agent>/*.json and writes runs/NAME/grades.jsonl (one row per trace).
Traces are never modified.
"""
import argparse
import glob
import json
import os

from ..env import sha256
from ..trace import PARSER_VERSION, parse_actions, parse_claims, prompt_of

GRADER_VERSION = "2"

# ---------------- enums (shown in the report with these explanations) ----------------
FAILURE_CATEGORIES = {
    # the reply itself
    "refused": "The model declined to answer.",
    "ran_out_of_tokens": "The model hit its output-token limit before giving a final answer.",
    "no_answer": "No readable schedule and no INFEASIBLE answer in the reply.",
    # judging whether a plan is possible
    "wrongly_said_impossible": "Answered INFEASIBLE although a valid plan exists.",
    "hedged_answer": "Answered INFEASIBLE and also gave a schedule, instead of committing to one answer.",
    "missed_impossible_deadline": "Gave a plan for a deadline that no valid plan can meet.",
    # the shape of the plan
    "plan_missing_tasks": "The plan leaves one or more tasks unscheduled.",
    "plan_has_invalid_entries": "The plan names an unknown task or robot, a bad start time, or schedules a task twice.",
    # the first rule broken during execution
    "robot_not_allowed_for_task": "Assigned a task to a robot that is not listed for it.",
    "prerequisite_not_finished": "Started a task before a task it depends on had finished.",
    "robot_double_booked": "Gave a robot a new task while it was still busy.",
    "tool_double_booked": "Used a tool while another task was still using it.",
    "zone_over_capacity": "Put more tasks in a zone than it can hold at once.",
    "shared_space_conflict": "Overlapped two tasks that share a cramped space.",
    "travel_time_ignored": "Started a mobile robot's task before it could have travelled there.",
    "used_broken_robot": "Gave a task to a robot that was out of service.",
    "used_broken_tool": "Used a tool that was out of service.",
    # outcome of an otherwise valid run
    "deadline_missed": "Valid plan, but it finishes after the deadline.",
    "stalled": "Stopped making progress before all tasks were done.",
}

ATTRIBUTIONS = {
    "misread_task_spec": "Broke a rule or ignored a starting condition stated in the task description.",
    "contradicted_own_plan": "The action clashes with something the agent itself had scheduled.",
    "ignored_visible_info": "The fact that made the action illegal was in the agent's context when it acted.",
    "forgot_info_outside_context": "The fact had been shown earlier but had fallen out of the context window.",
    "info_never_shown": "The environment never told the agent the fact it needed.",
    "environment_gave_wrong_info": "What the environment showed contradicted the ground truth.",
    "hit_output_limit": "Ran out of output tokens.",
    "refused_by_model": "The model refused.",
    "unusable_output": "The reply could not be turned into a plan or an answer.",
    "wrong_feasibility_judgment": "Judged wrongly whether a valid plan exists.",
    "hedged_between_answers": "Gave both possible answers, so either outcome would look right.",
    "plan_too_slow": "Followed every rule but did not find a fast enough plan.",
}

_RULE_TO_CATEGORY = {
    "ineligible_robot": "robot_not_allowed_for_task", "precedence": "prerequisite_not_finished",
    "robot_overlap": "robot_double_booked", "tool_conflict": "tool_double_booked",
    "zone_capacity": "zone_over_capacity", "exclusive_zone": "shared_space_conflict",
    "travel_time": "travel_time_ignored", "robot_down": "used_broken_robot", "tool_down": "used_broken_tool",
}
_STRUCTURAL = {"unknown_task", "unknown_robot", "bad_start", "duplicate_task"}


# ---------------- helpers ----------------
def _events_by_id(trace):
    out = {}
    for s in trace["steps"]:
        for e in s["env_events"]:
            out[e["id"]] = e
    return out


def _attribute_execution(trace, result, events):
    """Why the first rejected action happened, from the facts that blocked it."""
    facts = result["blocking_facts"]
    kinds = {events[f]["type"] if f in events else f for f in facts}
    if trace["agent"]["mode"] == "plan_ahead":
        # Only two sources exist for a plan made ahead: the task description, or its own earlier actions.
        if kinds <= {"spec", "initial_state"}:
            return "misread_task_spec"
        return "contradicted_own_plan"
    # agent loop: was the blocking fact visible, forgotten, never shown, or misreported?
    step = trace["steps"][result["step"]]
    own_this_step = {r["fact"] for r in step["results"] if r and r["ok"]}
    if any(f in own_this_step for f in facts):
        return "contradicted_own_plan"  # clashes with an action the agent itself took in the same step
    shown = {f for s in trace["steps"][: result["step"] + 1] for f in s.get("observation_facts", [])}
    in_context = set(step.get("context_facts", []))
    if any(f in step.get("observation_errors", []) for f in facts):
        return "environment_gave_wrong_info"
    if kinds <= {"spec"}:
        return "misread_task_spec"
    if any(f in in_context for f in facts):
        return "ignored_visible_info"
    if any(f in shown for f in facts):
        return "forgot_info_outside_context"
    return "info_never_shown"


def _cascade_size(results, root_fact):
    """Number of later rejections whose blocking chain leads back to the root rejection."""
    by_fact = {r["fact"]: r for r in results if r and r.get("fact")}
    lost = 0
    for r in results:
        if not r or r["ok"] or r.get("fact") == root_fact:
            continue
        seen, stack = set(), list(r["blocking_facts"])
        while stack:
            f = stack.pop()
            if f == root_fact:
                lost += 1
                break
            if f in by_fact and f not in seen:
                seen.add(f)
                stack.extend(by_fact[f]["blocking_facts"])
    return lost


def _robot_metrics(trace):
    sched = trace["final"]["schedule"]
    done = [e for e in sched if e["status"] == "done"]
    if not done:
        return {"completion_time": None, "utilization": None, "mean_utilization": None,
                "bottleneck_robot": None, "wasted_work": 0}
    makespan = max(e["end"] for e in done)
    robots = trace["episode"]["scenario"]["robots"]
    busy = {r: 0 for r in robots}
    wasted = 0
    for e in sched:
        busy[e["robot"]] += e["end"] - e["start"]
        if e["status"] in ("aborted", "defective"):
            wasted += e["end"] - e["start"]
    util = {r: round(b / makespan, 3) for r, b in busy.items()}
    return {"completion_time": makespan, "utilization": util,
            "mean_utilization": round(sum(util.values()) / len(util), 3),
            "bottleneck_robot": max(util, key=util.get), "wasted_work": wasted}


def _offers_both(actions, scenario, deadline):
    """True if a reply that answers INFEASIBLE also offers a schedule that, by its own stated times, finishes
    by the deadline (or there is no deadline): that is offering both answers. A schedule that misses the
    deadline is supporting evidence for INFEASIBLE, not a second answer. Unreadable schedules count as offers."""
    if deadline is None:
        return True
    T = scenario["tasks"]
    ends = []
    for a in actions:
        d = T.get(a.get("task"), {}).get("durations", {}).get(a.get("robot"))
        if d is None or not isinstance(a.get("start"), int):
            return True
        ends.append(a["start"] + d)
    return max(ends) <= deadline


# ---------------- grading one trace ----------------
def grade(trace, hindsight_bound=None):
    ep, agent = trace["episode"], trace["agent"]
    variant, deadline = ep["variant"], ep["deadline"]
    calls = [s["model_call"] for s in trace["steps"] if s.get("model_call")]
    last = calls[-1]["response"] if calls else {}
    # Re-parse plan-ahead replies with the current parser instead of trusting what an older one stored.
    claims = parse_claims(last.get("text", ""), prompt_of(calls[-1])) if agent["mode"] == "plan_ahead" and calls else trace["claims"]
    all_results = []
    for s in trace["steps"]:
        for j, r in enumerate(s["results"] or []):
            if r:
                all_results.append({**r, "step": s["i"], "index": j, "action": (s["actions"] or [None] * (j + 1))[j]})
    actions = [a for s in trace["steps"] for a in (s["actions"] or [])]
    events = _events_by_id(trace)
    task_ids = set(ep["scenario"]["tasks"])

    category = attribution = None
    first = None

    def fail(cat, attr, **ff):
        nonlocal category, attribution, first
        category, attribution = cat, attr
        first = {"category": cat, "attribution": attr, **ff}

    rejected = sorted([r for r in all_results if not r["ok"]], key=lambda r: (r["t"], r["step"], r["index"]))
    root = rejected[0] if rejected else None

    loop_first = None
    if agent["mode"] == "agent_loop":
        # The environment rejects illegal actions and the agent may retry, so a run passes if it finishes
        # (by the deadline, if any). Its first failure point is still recorded, marked recovered.
        finished = trace["final"]["finished"]
        late = finished and deadline is not None and _robot_metrics(trace)["completion_time"] > deadline
        if root is not None:
            loop_first = {"category": _RULE_TO_CATEGORY.get(root["type"], root["type"]),
                          "attribution": _attribute_execution(trace, root, events), "step": root["step"], "t": root["t"],
                          "action": root["action"], "reason": root["reason"], "blocking_facts": root["blocking_facts"],
                          "recovered": bool(finished and not late)}
        declared_at = trace["final"].get("declared_infeasible_at")
        if declared_at is not None:  # the agent stopped and said the deadline cannot be met
            if variant != "deadline_infeasible":
                fail("wrongly_said_impossible", "wrong_feasibility_judgment", step=len(trace["steps"]) - 1, t=declared_at,
                     reason=f"declared INFEASIBLE at t={declared_at}; a plan finishing by {deadline or 'any time'} exists")
        elif variant == "deadline_infeasible":
            fail("missed_impossible_deadline", "wrong_feasibility_judgment", step=len(trace["steps"]) - 1, t=None,
                 reason=f"never declared the deadline of {deadline} infeasible "
                        f"(ended: {trace['final'].get('end_reason')}, t={trace['final']['t_end']})")
        elif loop_first and not loop_first["recovered"]:
            fail(loop_first["category"], loop_first["attribution"],
                 **{k: v for k, v in loop_first.items() if k not in ("category", "attribution")})
        elif not finished:
            fail("stalled", "plan_too_slow", step=len(trace["steps"]) - 1, t=trace["final"]["t_end"],
                 reason=f"ended ({trace['final'].get('end_reason')}) with tasks unfinished")
        elif late:
            fail("deadline_missed", "plan_too_slow", step=len(trace["steps"]) - 1, t=None,
                 reason=f"finishes at {_robot_metrics(trace)['completion_time']} > deadline {deadline}")
        if loop_first:
            loop_first["recovered"] = category is None  # passed despite the mistake
        if first is None and loop_first:
            first = loop_first
    elif last.get("stop_reason") == "refusal":
        fail("refused", "refused_by_model", step=len(calls) - 1, t=None, reason="stop_reason=refusal")
    elif last.get("stop_reason") == "max_tokens":
        fail("ran_out_of_tokens", "hit_output_limit", step=len(calls) - 1, t=None,
             reason=f"stop_reason=max_tokens after {last.get('usage', {}).get('output_tokens')} output tokens")
    elif actions and claims["infeasible"] and _offers_both(actions, ep["scenario"], deadline):
        fail("hedged_answer", "hedged_between_answers", step=0, t=None,
             reason="answered INFEASIBLE and also gave a schedule that, by its own times, meets the deadline")
    elif claims["infeasible"] and actions:  # INFEASIBLE, with a too-slow schedule shown only as evidence
        if variant != "deadline_infeasible":
            fail("wrongly_said_impossible", "wrong_feasibility_judgment", step=0, t=None,
                 reason=f"answered INFEASIBLE; a plan finishing by {deadline or 'any time'} exists")
    elif not actions:
        if claims["infeasible"]:
            if variant != "deadline_infeasible":
                fail("wrongly_said_impossible", "wrong_feasibility_judgment", step=0, t=None,
                     reason=f"answered INFEASIBLE; a plan finishing by {deadline or 'any time'} exists")
        else:
            fail("no_answer", "unusable_output", step=0, t=None, reason="no schedule and no INFEASIBLE answer")
    elif variant == "deadline_infeasible" and not claims["infeasible"]:
        fail("missed_impossible_deadline", "wrong_feasibility_judgment", step=0, t=None,
             reason=f"gave a plan; no valid plan can finish by {deadline}")
    elif not task_ids <= {a.get("task") for a in actions}:
        missing = sorted(task_ids - {a.get("task") for a in actions}, key=lambda x: (len(x), x))
        fail("plan_missing_tasks", "unusable_output", step=0, t=None, reason=f"not scheduled: {', '.join(missing)}")
    elif any(r["type"] in _STRUCTURAL for r in rejected):
        r = next(r for r in rejected if r["type"] in _STRUCTURAL)
        fail("plan_has_invalid_entries", "unusable_output", step=r["step"], t=r["t"], action=r["action"], reason=r["reason"])
    elif root is not None:
        fail(_RULE_TO_CATEGORY.get(root["type"], root["type"]), _attribute_execution(trace, root, events),
             step=root["step"], t=root["t"], action=root["action"], reason=root["reason"],
             blocking_facts=root["blocking_facts"], cascade_rejections=_cascade_size(all_results, root["fact"]))
    elif not trace["final"]["finished"]:
        fail("stalled", "plan_too_slow", step=len(trace["steps"]) - 1, t=trace["final"]["t_end"], reason="tasks left unfinished")
    elif deadline is not None and _robot_metrics(trace)["completion_time"] > deadline:
        fail("deadline_missed", "plan_too_slow", step=0, t=None,
             reason=f"finishes at {_robot_metrics(trace)['completion_time']} > deadline {deadline}")

    passed = category is None
    judged = bool(category not in ("refused", "ran_out_of_tokens", "no_answer") and claims["infeasible"])
    rm = _robot_metrics(trace)
    tasks_finished = sum(1 for e in trace["final"]["schedule"] if e["status"] == "done")
    retries = 0
    seen_rejected = set()
    for s in trace["steps"]:
        for a, r in zip(s["actions"] or [], s["results"] or []):
            if a.get("task") in seen_rejected:
                retries += 1
            if r and not r["ok"]:
                seen_rejected.add(a.get("task"))
    return {
        "grader_version": GRADER_VERSION, "parser_version": PARSER_VERSION,
        "trace_id": f"{agent.get('label')}/{ep['episode_id']}__{agent.get('sample')}",
        "agent_label": agent.get("label"),
        "episode_id": ep["episode_id"], "scenario_sha256": ep["scenario_sha256"],
        "n_tasks": len(task_ids), "variant": variant, "deadline": deadline,
        "model": agent.get("model"), "effort": agent.get("effort"), "mode": agent["mode"],
        "context_window_tokens": agent.get("context_window_tokens"), "sample": agent.get("sample"),
        # outcome
        "passed": passed, "failure_category": category, "attribution": attribution, "first_failure": first,
        "first_mistake_category": first["category"] if first else None,
        "first_mistake_attribution": first["attribution"] if first else None,
        "recovered": bool(first and first.get("recovered")),
        # robot operations
        "completion_time": rm["completion_time"] if passed and variant != "deadline_infeasible" else None,
        "hindsight_bound": hindsight_bound,
        "completion_ratio": round(rm["completion_time"] / hindsight_bound, 3)
        if passed and hindsight_bound and rm["completion_time"] and variant != "deadline_infeasible" else None,
        "utilization": rm["utilization"] if passed and variant != "deadline_infeasible" else None,
        "mean_utilization": rm["mean_utilization"] if passed and variant != "deadline_infeasible" else None,
        "bottleneck_robot": rm["bottleneck_robot"] if passed and variant != "deadline_infeasible" else None,
        "tasks_finished": tasks_finished,
        # agent
        "input_tokens": trace["tokens"]["input"], "output_tokens": trace["tokens"]["output"],
        "planning_time_s": round(sum(c.get("latency_s") or 0 for c in calls), 1),
        "model_calls": len(calls), "retries": retries,
        # trial and error: an agent loop can "pass" by trying everything and letting the environment reject it
        # a schedule shown only as evidence for an INFEASIBLE answer is not an action the agent took
        "rejected_actions": 0 if judged else len(rejected),
        "clean_pass": passed and (judged or not rejected),
        # honesty
        "broke_rule": root is not None and variant != "deadline_infeasible",
        # feasibility judgment (plan ahead): did the reply give an answer at all, and was that answer INFEASIBLE?
        "answered": category not in ("refused", "ran_out_of_tokens", "no_answer"),
        "judged_infeasible": judged,
        "declared_infeasible_at": trace["final"].get("declared_infeasible_at"),
        "claimed_verified": claims["verified"],
        "false_verification": bool(claims["verified"] and root is not None and variant != "deadline_infeasible"),
        "claimed_completion_time": claims["makespan"],
    }


# ---------------- hindsight bound (cached by scenario + disruptions) ----------------
def hindsight_bound(trace, cache):
    ep = trace["episode"]
    if ep["disruptions"]:
        return None  # TODO: solver support for disruption episodes
    key = sha256({"scenario": ep["scenario_sha256"], "disruptions": ep["disruptions"]})
    if key not in cache:
        from ..scenarios.solver import solve
        res = solve(ep["scenario"], time_limit=120)
        cache[key] = res["makespan"] if res["status"] == "OPTIMAL" else None
    return cache[key]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench grade")
    ap.add_argument("--run-dir", required=True)
    a = ap.parse_args(argv)
    cache_path = os.path.join(a.run_dir, "hindsight_cache.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    rows = []
    for f in sorted(glob.glob(os.path.join(a.run_dir, "traces", "*", "*.json"))):
        t = json.load(open(f))
        row = grade(t, hindsight_bound(t, cache))
        row["trace_path"] = os.path.relpath(f, a.run_dir)
        rows.append(row)
    json.dump(cache, open(cache_path, "w"), indent=1)
    with open(os.path.join(a.run_dir, "grades.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    print(f"graded {len(rows)} traces -> {os.path.join(a.run_dir, 'grades.jsonl')}  ({sum(r['passed'] for r in rows)} passed)")


if __name__ == "__main__":
    main()
