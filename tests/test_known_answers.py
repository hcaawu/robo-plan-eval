"""Agents whose correct scores are known in advance. If any of these change, the eval is wrong."""
import json

from bench.grading import aggregate
from bench.grading.grader import grade

from .micro import OPTIMAL, VALID_PLAN, reply, trace_from_text

EPISODES = [("optimize", None), ("deadline_feasible", 7), ("deadline_infeasible", 5)]
AGENTS = {
    "empty": lambda v: "",
    "always_infeasible": lambda v: "INFEASIBLE",
    "oracle": lambda v: "INFEASIBLE" if v == "deadline_infeasible" else reply(VALID_PLAN),
}


def stats_for(tmp_path, agent):
    run = tmp_path / agent
    run.mkdir()
    rows = []
    for v, d in EPISODES:
        for k in range(3):
            t = trace_from_text(AGENTS[agent](v), variant=v, deadline=d)
            t["agent"].update(model=agent, sample=k)
            rows.append(grade(t, OPTIMAL))
    (run / "grades.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    aggregate.main(["--run-dir", str(run)])
    S = json.loads((run / "stats.json").read_text())["stats"]
    return lambda key: S[f"{agent}.none.plan_ahead.{key}"]["value"]


def test_doing_nothing_fails_everything(tmp_path):
    s = stats_for(tmp_path, "empty")
    assert s("pass_at_1") == 0 and s("judgment.detection_rate") is None  # no answers, so no judgments at all
    assert s("judgment.impossible.no_answer") == 3 and s("judgment.achievable.no_answer") == 3


def test_reflex_infeasible_is_exposed_by_false_alarms(tmp_path):
    s = stats_for(tmp_path, "always_infeasible")
    assert s("deadline_infeasible.pass_at_1") == 1.0          # scored alone, the reflex looks perfect...
    assert s("judgment.detection_rate") == 1.0 and s("judgment.false_alarm_rate") == 1.0  # ...but every alarm is raised


def test_oracle_is_perfect(tmp_path):
    s = stats_for(tmp_path, "oracle")
    assert s("pass_at_1") == 1.0 and s("judgment.detection_rate") == 1.0 and s("judgment.false_alarm_rate") == 0.0
