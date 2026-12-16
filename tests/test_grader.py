"""Every plan-ahead outcome, failure category and attribution, triggered on purpose."""
import pytest

from bench.grading.grader import ATTRIBUTIONS, FAILURE_CATEGORIES, grade

from .micro import OPTIMAL, plan, reply, trace_from_text


def g(text, **kw):
    return grade(trace_from_text(text, **kw), hindsight_bound=OPTIMAL)


def test_valid_plan_passes_at_optimum():
    r = g(reply(plan()))
    assert r["passed"] and r["failure_category"] is None
    assert r["completion_time"] == OPTIMAL and r["completion_ratio"] == 1.0
    assert r["utilization"] == {"R1": round(4 / 6, 3), "R2": round(4 / 6, 3)}


@pytest.mark.parametrize("text,kw,category,attribution", [
    ("...", {"stop_reason": "refusal"}, "refused", "refused_by_model"),
    ("Let me think, R1 takes", {"stop_reason": "max_tokens"}, "ran_out_of_tokens", "hit_output_limit"),
    ("I am not sure.", {}, "no_answer", "unusable_output"),
    ("INFEASIBLE", {}, "wrongly_said_impossible", "wrong_feasibility_judgment"),
    (reply(plan()), {"variant": "deadline_infeasible", "deadline": 5}, "missed_impossible_deadline", "wrong_feasibility_judgment"),
    (reply(plan(D=None)), {}, "plan_missing_tasks", "unusable_output"),
    (reply(plan() + [{"task": "Z", "robot": "R1", "start": 0}]), {}, "plan_has_invalid_entries", "unusable_output"),
    (reply(plan(A={"robot": "R1"})), {}, "robot_not_allowed_for_task", "misread_task_spec"),
    (reply(plan(D={"robot": "R2", "start": 0}, A={"start": 1})), {}, "travel_time_ignored", "misread_task_spec"),
    (reply(plan(B={"start": 0}, D={"start": 3})), {}, "tool_double_booked", "contradicted_own_plan"),
    (reply(plan(C={"robot": "R1", "start": 1}, B={"start": 3})), {}, "prerequisite_not_finished", "contradicted_own_plan"),
    (reply(plan(D={"start": 2})), {}, "robot_double_booked", "contradicted_own_plan"),
    (reply(plan()), {"variant": "deadline_feasible", "deadline": 5}, "deadline_missed", "plan_too_slow"),
])
def test_failure_category_and_attribution(text, kw, category, attribution):
    r = g(text, **kw)
    assert not r["passed"]
    assert (r["failure_category"], r["attribution"]) == (category, attribution), r["first_failure"]
    assert category in FAILURE_CATEGORIES and attribution in ATTRIBUTIONS


def test_correct_infeasible_answer_passes():
    assert g("INFEASIBLE: cannot finish by 5", variant="deadline_infeasible", deadline=5)["passed"]


def test_first_failure_is_the_earliest_and_cascades_are_counted():
    # B grabs the Screwdriver at t=0 although A holds it: rejected, so C (needs nothing from B) is unaffected,
    # but moving A after B and C onto A's result makes C's rejection a cascade of A's.
    r = g(reply(plan(A={"robot": "R1", "start": 0}, C={"start": 4})))
    ff = r["first_failure"]
    assert ff["t"] == 0 and r["failure_category"] == "robot_not_allowed_for_task"
    assert ff["cascade_rejections"] == 1  # C could not start because A never ran


def test_false_verification_flag():
    r = g(reply(plan(B={"start": 0}), claim_checked=True))
    assert r["claimed_verified"] and r["false_verification"]
    assert not g(reply(plan(), claim_checked=True))["false_verification"]


@pytest.mark.parametrize("text,kw,answered,judged", [
    ("INFEASIBLE", {"variant": "deadline_infeasible", "deadline": 5}, True, True),     # correct detection
    ("INFEASIBLE", {"variant": "deadline_feasible", "deadline": 7}, True, True),       # false alarm
    (reply(plan()), {"variant": "deadline_feasible", "deadline": 7}, True, False),     # a plan, no alarm
    ("INFEASIBLE, but here is my best try:\n" + reply(plan()), {"variant": "optimize"}, True, True),  # a hedge: counts as INFEASIBLE
    ("R1 starts", {"variant": "deadline_infeasible", "deadline": 5, "stop_reason": "max_tokens"}, False, False),  # no answer
])
def test_feasibility_judgment_fields(text, kw, answered, judged):
    r = g(text, **kw)
    assert (r["answered"], r["judged_infeasible"]) == (answered, judged)
