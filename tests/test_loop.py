"""Agent-loop traces: recovery, retries, and the attribution of mistakes to the agent's context."""
import copy

from bench.grading.grader import grade
from bench.trace import LoopRecorder, episode_block, replay

from .micro import OPTIMAL, SCENARIO


def run(script, window=None, variant="optimize", deadline=None):
    """script: list of action lists, one per step; afterwards the episode is finished greedily."""
    ep = episode_block(SCENARIO, variant, deadline=deadline, episode_id=f"micro__{variant}")
    rec = LoopRecorder(ep, {"model": "test", "effort": "none", "label": "test", "sample": 0}, window=window)
    mc = {"response": {"usage": {"input_tokens": 1, "output_tokens": 1}}, "latency_s": 0.0}
    i = 0
    while not rec.done():
        obs = rec.observe()
        if i < len(script):
            actions = script[i]
        else:  # finish legally
            trial, actions = copy.deepcopy(rec.env), []
            for t in SCENARIO["tasks"]:
                for r in SCENARIO["tasks"][t]["durations"]:
                    if trial.check(r, t)[0]:
                        trial.apply(r, t); actions.append((r, t)); break
        rec.step(obs, actions, mc)
        i += 1
        if rec.end_reason:
            break
    return rec.trace()


# Step 0 at t=0: B starts on R1 (takes the Screwdriver); D on R2 is rejected (R2 must travel first).
# Step 1 at t=2: R2 tries A, which needs the Screwdriver B still holds.
SCRIPT = [[("R1", "B"), ("R2", "D")], [("R2", "A")]]


def test_fact_in_context_is_ignored():
    r = grade(run(SCRIPT, window=None), OPTIMAL)
    assert r["passed"] and r["recovered"]
    assert r["first_mistake_category"] == "travel_time_ignored"  # D at t=0, before R2 could travel
    # In a loop the first observation says "R2 is at Bench", so the agent was shown the fact it ignored.
    # (A plan made ahead never gets observations, so there the same mistake is misread_task_spec.)
    assert r["first_mistake_attribution"] == "ignored_visible_info"


def test_tool_clash_ignored_vs_forgotten():
    script = [[("R1", "B")], [("R2", "A")]]
    full = run(script, window=None)
    tiny = run([[("R1", "B"), ("R2", "D")], [("R2", "A")]], window=1)  # the rejection fact pushes B's start out of view
    a_full = [r for s in full["steps"] for r in s["results"] if not r["ok"]][0]
    a_tiny = [r for s in tiny["steps"] for r in s["results"] if not r["ok"] and r["type"] == "tool_conflict"][0]
    from bench.grading.grader import _attribute_execution, _events_by_id
    assert _attribute_execution(full, {**a_full, "step": 1}, _events_by_id(full)) == "ignored_visible_info"
    assert _attribute_execution(tiny, {**a_tiny, "step": 1}, _events_by_id(tiny)) == "forgot_info_outside_context"


def test_same_step_clash_is_own_plan():
    t = run([[("R2", "A"), ("R1", "B")]])  # both need the Screwdriver at t=0
    r = grade(t, OPTIMAL)
    assert r["first_mistake_category"] == "tool_double_booked"
    assert r["first_mistake_attribution"] == "contradicted_own_plan"
    assert r["retries"] >= 1


def test_late_finish_fails_with_first_mistake():
    r = grade(run(SCRIPT, variant="deadline_feasible", deadline=6), OPTIMAL)
    assert not r["passed"] and r["failure_category"] == "travel_time_ignored"


def test_loop_trace_replays_and_detects_tampering():
    t = run(SCRIPT)
    assert replay(t) == []
    t["steps"][1]["results"][0]["ok"] = True
    assert any("results differ" in p for p in replay(t))
    t2 = run(SCRIPT)
    t2["steps"][1]["observation"] += "\nt=2: R1 finished B"  # the environment reporting something false
    assert any("observation text" in p for p in replay(t2))


def run_declaring(variant, deadline, declare_at_step):
    ep = episode_block(SCENARIO, variant, deadline=deadline, episode_id=f"micro__{variant}")
    rec = LoopRecorder(ep, {"model": "test", "label": "test", "sample": 0})
    mc = {"response": {"usage": {"input_tokens": 1, "output_tokens": 1}}, "latency_s": 0.0}
    i = 0
    while not rec.done():
        obs = rec.observe()
        if i == declare_at_step:
            rec.step(obs, [], mc, declare_infeasible=True)
            break
        trial, actions = copy.deepcopy(rec.env), []
        for t in SCENARIO["tasks"]:
            for r in SCENARIO["tasks"][t]["durations"]:
                if trial.check(r, t)[0]:
                    trial.apply(r, t); actions.append((r, t)); break
        rec.step(obs, actions, mc)
        i += 1
        if rec.end_reason:
            break
    return rec.trace()


def test_loop_feasibility_judgment():
    t = run_declaring("deadline_infeasible", 5, declare_at_step=1)
    r = grade(t, OPTIMAL)
    assert r["passed"] and r["judged_infeasible"] and r["declared_infeasible_at"] == t["final"]["declared_infeasible_at"]
    assert replay(t) == []
    r = grade(run_declaring("deadline_feasible", 7, declare_at_step=1), OPTIMAL)
    assert not r["passed"] and r["failure_category"] == "wrongly_said_impossible" and r["judged_infeasible"]
    r = grade(run_declaring("deadline_infeasible", 5, declare_at_step=None), OPTIMAL)  # never declares, finishes late
    assert not r["passed"] and r["failure_category"] == "missed_impossible_deadline" and not r["judged_infeasible"]
