"""A tiny scenario whose answers can be worked out by hand, plus helpers to build traces from it.

  R1: fixed arm at the Fixture.   R2: mobile arm, starts at the Bench, 2 units to change zone.
  A  Bench    R2:2       Screwdriver
  B  Fixture  R1:3       Screwdriver
  C  Fixture  R1:2 R2:2  needs A
  D  Fixture  R1:1 R2:1

Optimal makespan 6: A on R2 [0,2); D on R1 [0,1); B on R1 [2,5) once the Screwdriver is free;
R2 travels to the Fixture (arrives at 4) and does C [4,6).
"""
import json

from bench.trace import episode_block, plan_ahead_trace

SCENARIO = {
    "name": "micro", "description": "Two robots build a tiny assembly.",
    "robots": {"R1": {"desc": "Fixed arm at the Fixture.", "start_zone": "Fixture", "travel_time": 0},
               "R2": {"desc": "Mobile arm.", "start_zone": "Bench", "travel_time": 2}},
    "tools": ["Screwdriver"],
    "zones": {"Fixture": {"capacity": 2}, "Bench": {"capacity": 2}},
    "exclusive_groups": {},
    "tasks": {
        "A": {"desc": "a", "zone": "Bench", "durations": {"R2": 2}, "tool": "Screwdriver", "preds": []},
        "B": {"desc": "b", "zone": "Fixture", "durations": {"R1": 3}, "tool": "Screwdriver", "preds": []},
        "C": {"desc": "c", "zone": "Fixture", "durations": {"R1": 2, "R2": 2}, "tool": None, "preds": ["A"]},
        "D": {"desc": "d", "zone": "Fixture", "durations": {"R1": 1, "R2": 1}, "tool": None, "preds": []},
    },
}
OPTIMAL = 6
VALID_PLAN = [{"task": "A", "robot": "R2", "start": 0}, {"task": "D", "robot": "R1", "start": 0},
              {"task": "B", "robot": "R1", "start": 2}, {"task": "C", "robot": "R2", "start": 4}]


def plan(**changes):
    """VALID_PLAN with some tasks changed, e.g. plan(B={"start": 0})."""
    out = []
    for a in VALID_PLAN:
        if a["task"] in changes and changes[a["task"]] is None:
            continue
        out.append({**a, **changes.get(a["task"], {})})
    return out


def reply(p, claim_checked=False):
    return "```json\n" + json.dumps(p) + "\n```" + ("\nI checked every rule." if claim_checked else "")


def trace_from_text(text, variant="optimize", deadline=None, stop_reason="end_turn"):
    ep = episode_block(SCENARIO, variant, deadline=deadline, episode_id=f"micro__{variant}")
    mc = {"request": {"model": "test"}, "response": {"text": text, "stop_reason": stop_reason,
                                                     "usage": {"input_tokens": 10, "output_tokens": 20}},
          "latency_s": 0.0}
    return plan_ahead_trace(ep, {"model": "test", "effort": "none", "label": "test", "sample": 0}, mc)
