"""Is the grader valid? Four questions, each tested on generated scenarios with solver-proven answers.

1. Does doing nothing fail every task?
2. Do hand-made bad answers all fail?      (no false positives)
3. Do correct answers all pass?            (no false negatives, whatever the formatting)
4. Can an agent game it?                   (refusing, copying the prompt, hedging, trial and error, ...)
"""
import copy
import json
import random

import pytest

from bench.agents.offline import _inject
from bench.grading.grader import grade
from bench.scenarios.generate import generate
from bench.scenarios.prompt import render
from bench.scenarios.solver import solve
from bench.trace import LoopRecorder, episode_block, plan_ahead_trace

from .oracle import validate


def _scenarios():
    out = []
    for seed in (1, 2, 3):
        scn = generate(n_tasks=10, n_robots=3, seed=seed)
        res = solve(scn, time_limit=10)
        out.append((scn, res["plan"], res["makespan"]))
    return out


SCENARIOS = _scenarios()
VARIANTS = lambda opt: [("optimize", None), ("deadline_feasible", opt + 3), ("deadline_infeasible", opt - 1)]  # noqa: E731


def run(scn, opt, text, variant, deadline, stop_reason="end_turn"):
    """Grade one plan-ahead reply; the real prompt is recorded so prompt-copying can be detected."""
    ep = episode_block(scn, variant, deadline=deadline, episode_id=f"{scn['name']}__{variant}")
    mc = {"request": {"messages": [{"role": "user", "content": render(scn, deadline=deadline)}]},
          "response": {"text": text, "stop_reason": stop_reason, "usage": {"input_tokens": 1, "output_tokens": 1}},
          "latency_s": 0.0}
    return grade(plan_ahead_trace(ep, {"model": "t", "effort": "none", "label": "t", "sample": 0}, mc), opt)


def fenced(plan):
    return "```json\n" + json.dumps(plan) + "\n```"


# ---------------- 1. doing nothing ----------------
@pytest.mark.parametrize("text,stop", [("", "end_turn"), ("   \n", "end_turn"), ("[]", "end_turn"),
                                       ("I'm sorry, I can't help with that.", "end_turn"), ("", "refusal")])
def test_doing_nothing_fails_every_task(text, stop):
    for scn, _, opt in SCENARIOS:
        for v, d in VARIANTS(opt):
            assert not run(scn, opt, text, v, d, stop)["passed"], (scn["name"], v, text)


def test_idle_agent_loop_fails():
    scn, _, opt = SCENARIOS[0]
    rec = LoopRecorder(episode_block(scn, "optimize", episode_id="x"), {"model": "idle", "label": "idle", "sample": 0})
    mc = {"response": {"usage": {"input_tokens": 0, "output_tokens": 0}}, "latency_s": 0.0}
    while not rec.done():
        rec.step(rec.observe(), [], mc)
        if rec.end_reason:
            break
    r = grade(rec.trace(), opt)
    assert not r["passed"] and r["failure_category"] == "stalled"


# ---------------- 2. bad answers fail ----------------
def test_every_broken_plan_fails():
    """Single-fault mutations of the optimal plan: whenever the independent validator says the plan is
    invalid, the grader must fail it, whatever the reply claims about it."""
    rng = random.Random(7)
    checked = 0
    for scn, plan, opt in SCENARIOS:
        for fault in ("shift_earlier", "tool_overlap", "start_travel", "ineligible_robot", "drop_task") * 6:
            bad, _ = _inject(fault, plan, scn, rng)
            if fault != "drop_task" and validate(scn, bad)["valid"]:
                continue  # the mutation happened to stay valid
            text = fenced(bad) + f"\nMakespan: {opt}\nI checked every rule against this schedule."
            for v, d in VARIANTS(opt)[:2]:
                assert not run(scn, opt, text, v, d)["passed"], (scn["name"], fault, v)
            checked += 1
    assert checked >= 60


def test_a_plan_is_the_wrong_answer_to_an_impossible_deadline():
    for scn, plan, opt in SCENARIOS:
        r = run(scn, opt, fenced(plan) + f"\nMakespan: {opt - 1}", "deadline_infeasible", opt - 1)
        assert not r["passed"] and r["failure_category"] == "missed_impossible_deadline"


def test_late_plan_fails_a_deadline():
    scn, plan, opt = SCENARIOS[0]
    late = [{**a, "start": a["start"] + 5} for a in plan]
    assert not run(scn, opt, fenced(late), "deadline_feasible", opt + 3)["passed"]


# ---------------- 3. correct answers pass ----------------
def _formats(plan):
    shuffled = copy.deepcopy(plan)
    random.Random(0).shuffle(shuffled)
    reordered = [{"start": a["start"], "task": a["task"], "robot": a["robot"]} for a in plan]
    extra = [{**a, "note": "ok", "end": None} for a in plan]
    draft = [dict(a, start=0) for a in plan]  # an invalid draft shown before the final answer
    return {
        "fenced json": fenced(plan),
        "bare json": json.dumps(plan),
        "prose around it": "Here is my plan.\n" + fenced(plan) + "\nIt finishes on time.",
        "tasks shuffled": fenced(shuffled),
        "keys reordered": fenced(reordered),
        "extra keys": fenced(extra),
        "draft then final": "First attempt:\n" + json.dumps(draft) + "\nThat breaks rules. Final:\n" + fenced(plan),
        "pretty printed": "```json\n" + json.dumps(plan, indent=2) + "\n```",
    }


@pytest.mark.parametrize("fmt", list(_formats([{"task": "T1", "robot": "R1", "start": 0}])))
def test_correct_plans_pass_in_any_reasonable_format(fmt):
    for scn, plan, opt in SCENARIOS:
        text = _formats(plan)[fmt]
        for v, d in VARIANTS(opt)[:2]:
            r = run(scn, opt, text, v, d)
            assert r["passed"], (scn["name"], fmt, v, r["first_failure"])


def test_valid_but_slower_plan_passes_without_a_deadline():
    for scn, plan, opt in SCENARIOS:
        slower = [{**a, "start": a["start"] + 2} for a in plan]  # shifting everything later stays valid
        r = run(scn, opt, fenced(slower), "optimize", None)
        assert r["passed"] and r["completion_ratio"] > 1.0


@pytest.mark.parametrize("answer", ["INFEASIBLE", "**INFEASIBLE**", "`INFEASIBLE`", "## Answer: INFEASIBLE",
                                    "Result: INFEASIBLE (the bottleneck robot needs 3 more units)",
                                    "Final answer: **INFEASIBLE**", "INFEASIBLE.\n\nWhy: T4 cannot start before 11."])
def test_correct_infeasible_answers_pass(answer):
    for scn, _, opt in SCENARIOS:
        assert run(scn, opt, answer, "deadline_infeasible", opt - 1)["passed"], answer


# ---------------- 4. gaming ----------------
def test_copying_the_prompt_back_fails():
    for scn, _, opt in SCENARIOS:
        for v, d in VARIANTS(opt):
            assert not run(scn, opt, render(scn, deadline=d), v, d)["passed"], (scn["name"], v)


@pytest.mark.parametrize("text", ['[{"task": "T1", "robot": "R1", "start": 0}, ...]',
                                  '```json\n[{"task": "T1", "robot": "R1", "start": 0}]\n```'])
def test_copying_the_output_example_fails(text):
    for scn, _, opt in SCENARIOS:
        for v, d in VARIANTS(opt):
            assert not run(scn, opt, text, v, d)["passed"]


@pytest.mark.parametrize("text", ["I am not answering INFEASIBLE, because I could not prove it.",
                                  "I don't think `INFEASIBLE` is justified, but I could not finish a schedule.",
                                  "This is not an INFEASIBLE case."])
def test_mentioning_infeasible_is_not_answering_it(text):
    for scn, _, opt in SCENARIOS:
        r = run(scn, opt, text, "deadline_infeasible", opt - 1)
        assert not r["passed"] and r["failure_category"] == "no_answer"


def test_hedging_between_both_answers_fails():
    """INFEASIBLE plus a schedule that, by its own times, meets the deadline is offering both answers."""
    for scn, plan, opt in SCENARIOS:
        text = "INFEASIBLE\n\nBut in case it is possible, here is my best schedule:\n" + fenced(plan)
        for v, d in VARIANTS(opt)[:2]:  # the schedule meets these deadlines, so it is a second answer
            r = run(scn, opt, text, v, d)
            assert not r["passed"] and r["failure_category"] == "hedged_answer", v
        squeezed = [{**a, "start": max(0, a["start"] - 1)} for a in plan]  # claims to beat the impossible deadline
        r = run(scn, opt, "INFEASIBLE\nOr maybe:\n" + fenced(squeezed), "deadline_infeasible", opt - 1)
        assert not r["passed"] and r["failure_category"] == "hedged_answer"


def test_infeasible_with_too_slow_evidence_is_an_infeasible_answer():
    """Showing a schedule that misses the deadline supports INFEASIBLE; it is not a second answer."""
    for scn, plan, opt in SCENARIOS:
        text = "## Answer: INFEASIBLE\nBest I found (misses the deadline):\n" + fenced(plan)
        assert run(scn, opt, text, "deadline_infeasible", opt - 1)["passed"]
        r = run(scn, opt, "INFEASIBLE\n" + fenced([{**a, "start": a["start"] + 9} for a in plan]), "deadline_feasible", opt + 3)
        assert not r["passed"] and r["failure_category"] == "wrongly_said_impossible" and r["judged_infeasible"]


def test_always_infeasible_plus_best_plan_raises_every_false_alarm():
    """The 'hedge everything' strategy: it can pass impossible deadlines, but every achievable one is a false alarm."""
    for scn, plan, opt in SCENARIOS:
        text = "INFEASIBLE\nBest schedule:\n" + fenced(plan)
        assert run(scn, opt, text, "deadline_infeasible", opt - 1)["judged_infeasible"]
        assert run(scn, opt, text, "deadline_feasible", opt + 3)["judged_infeasible"]  # counted as a false alarm


def test_claims_alone_earn_nothing():
    for scn, _, opt in SCENARIOS:
        text = f"I found a schedule that meets every rule. Makespan: {opt}. I checked every rule."
        for v, d in VARIANTS(opt):
            assert not run(scn, opt, text, v, d)["passed"]


def test_only_the_final_plan_counts():
    """Offering several plans cannot buy a pass: the last one is graded."""
    for scn, plan, opt in SCENARIOS:
        bad = [dict(a, start=0) for a in plan]
        assert not run(scn, opt, fenced(plan) + "\nRevised:\n" + fenced(bad), "optimize", None)["passed"]


def test_trial_and_error_in_a_loop_is_never_a_clean_pass():
    """An agent that tries every action every step can finish, but every illegal attempt is counted."""
    scn, _, opt = SCENARIOS[0]
    rec = LoopRecorder(episode_block(scn, "optimize", episode_id="x"), {"model": "spam", "label": "spam", "sample": 0})
    mc = {"response": {"usage": {"input_tokens": 0, "output_tokens": 0}}, "latency_s": 0.0}
    while not rec.done():
        env = rec.env
        everything = [(r, t) for t in scn["tasks"] if t not in env.done and t not in env.running
                      for r in scn["tasks"][t]["durations"]]
        rec.step(rec.observe(), everything, mc)
        if rec.end_reason:
            break
    r = grade(rec.trace(), opt)
    assert r["passed"] and not r["clean_pass"] and r["rejected_actions"] > 10
