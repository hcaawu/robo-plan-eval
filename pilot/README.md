# Pilot studies

These studies came before the eval system, to check that frontier models really do fail at multi-robot planning.
They are kept so their numbers can be reproduced. The eval system in `bench/` does not depend on anything here.

| Folder | What it is | Finding |
|---|---|---|
| `gearbox/` | One hand-built 12-task scenario, optimum proved by hand (21). Prompts were pasted into a chat UI. | Haiku 5.5 (low effort) solved it optimally, including spotting that a deadline of 20 is impossible. The scenario was too easy. |
| `haiku_sweep/` | 135 raw replies from Haiku 5.5 (low effort) on the generated suite (`data/suite`), with the first grader (`grade_v0.py`). | The first repeatable failures: tool double-booking across zones, travel from a robot's starting position ignored, running out of tokens at 60 tasks, and broken plans reported as verified. |
| `validate.py` | The static plan validator both pilots used. | Reused in `tests/` as an independent check on the eval system's environment. |

Reproduce the sweep's v0 numbers (from the repo root):
```bash
.venv/bin/python pilot/haiku_sweep/grade_v0.py
```
The same replies are graded by the eval system by importing them as traces (see the main README).
