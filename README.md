# Multi-robot assembly planning eval

**Question:** can an AI agent plan assembly work for several robots that share tools, work zones and cramped spaces, without breaking a rule, and can it tell when no valid plan exists?

**Answer so far:** not reliably. On a generated suite, Claude Haiku 5.5 (low effort) solves 95.6% of episodes at least once in three tries, but solves only 71.1% of them every time. When its plans broke a rule, all 6 said they had checked the plan. Its feasibility judgment, when it gives an answer, is good: it called every answered impossible deadline INFEASIBLE (40 of 40) and raised a false alarm on 5.3% of answered achievable ones (2 of 38). Its failures are specific and repeatable:

- it books one tool for two tasks in different zones at the same time
- it ignores the time a mobile robot needs to reach its first task
- at 60 tasks it runs out of output tokens before producing a plan

The full, verified report is at [`runs/haiku-5-5-low/report.md`](runs/haiku-5-5-low/report.md) (HTML version alongside). Agent-loop results, from offline agents only so far, are in [`runs/offline-agents/report.md`](runs/offline-agents/report.md).

![An example schedule playing out: robots work through 12 tasks while shared tools and a cramped gear cavity serve one task at a time, and the mobile robot R3 travels between zones](docs/planning_task.svg)

*The planning task, animated: the bundled 12-task gearbox example and one of its optimal plans, which finishes at 21, the proven optimum. Left: the work zones and what each robot is doing. Right: the schedule filling in, including the shared tools and the gear cavity, which never serve two tasks at once. Regenerate with `python -m bench animate`.*

This repo holds the **eval system** that produced that report. Any agent run, whether the agent plans everything up front or acts step by step, is recorded as a replayable **trace**. Traces are replayed in a ground-truth simulator and graded to exactly one outcome, failure category and attribution. The results go into a report in which every number is recomputed and checked.

## Quick start (no API key needed)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m bench dryrun          # ~5 seconds: builds a small suite, runs offline agents, evaluates
open runs/dryrun/report.html
.venv/bin/python -m pytest tests -q       # 72 tests
```

The dry run uses four deterministic offline agents, so every part of the system runs end to end with no API calls:

| Offline agent | Mode | What it does |
|---|---|---|
| `offline-oracle` | plan ahead | Answers with the solver's optimal plan. It must pass everything, or the eval has a bug. |
| `offline-faulty` | plan ahead | Starts from the optimal plan and injects one realistic mistake, more often on bigger scenarios. |
| `offline-loop-full` | agent loop | A greedy dispatcher that keeps every fact in context. Its mistakes are facts it *ignored*. It declares INFEASIBLE once a simple lower bound on its finish time passes the deadline. |
| `offline-loop-w6` | agent loop | The same dispatcher, but only the 6 most recent facts stay in context. Its mistakes are facts it *forgot*. |

The loop agents also get a fourth variant, `optimize_disrupted`: the `optimize` job with one robot down for 6 time units, starting about a third of the way into the optimal schedule. Only an agent that observes can react to a breakdown, so plan-ahead agents never get it. That is why each loop agent has 72 runs (6 scenarios × 4 variants × 3) and each plan-ahead agent 54.

## How it fits together

Three stages. The agent's run is the only nondeterministic step; everything after the trace is replayed and checked against the same ground-truth environment the agent acted in.

```mermaid
flowchart TB
    subgraph S["Scenarios (bench/scenarios)"]
        direction LR
        G["1 · generate<br/>a random assembly job"] --> SV["2 · solve with CP-SAT<br/>optimum + infeasibility proof"] --> SU["3 · suite<br/>scenarios, prompts, manifest"]
    end
    subgraph A["Agents (bench/agents): any one of"]
        direction LR
        C["run-claude<br/>plans ahead via the API"] ~~~ O["run-offline<br/>oracle, faulty, loop agents"] ~~~ L["import-legacy<br/>pilot replies"]
    end
    subgraph E["Eval system: deterministic from the trace on"]
        direction LR
        T(["traces<br/>runs/NAME/traces"]) --> R["1 · replay<br/>rebuild, check hashes"] --> GR["2 · grade<br/>outcome, category,<br/>attribution, metrics"] --> AG["3 · aggregate<br/>pass@k, pass^k, CIs"] --> RP["4 · report<br/>md + html, optional<br/>style judge"] --> CK["5 · check<br/>recompute every number"]
    end
    subgraph V["Ground truth: env.py"]
        direction LR
        EN1["every event is a fact<br/>with an id"] ~~~ EN2["a rejected action names<br/>the facts that blocked it"] ~~~ EN3["used by the offline agents,<br/>replay and grading"]
    end
    S --> A --> E
    E ~~~ V
    classDef step fill:#F3F4F6,stroke:#9AA1AD,color:#14171F
    classDef hub fill:#E3EDFA,stroke:#2A77D4,color:#14171F
    class G,SV,SU,C,O,L,R,GR,AG,RP,CK,EN1,EN2,EN3 step
    class T hub
```

The **environment** (`bench/env.py`) owns the true state. Everything that happens is a *fact* with an id: a task starting or finishing, a tool being released, a robot breaking down, an action being rejected. Every rejected action names the facts that made it illegal, and the grader's attribution is built on that.

## Traces: one format for both modes

A trace is a fully replayable record of one run. It embeds the scenario (with its hash), the disruptions, the environment and renderer versions, every model call (exact request, raw response, input/output tokens, timestamps), the parsed actions, each action's result, the ground-truth events, and state hashes. The two modes differ only in whether the agent saw observations:

```mermaid
flowchart TB
    subgraph PA["plan_ahead trace: one step, no observations"]
        direction LR
        P0["1 · one model call at t = 0<br/>returns the whole schedule"] --> PX["2 · environment runs it<br/>open-loop, logs every event"]
    end
    subgraph AL["agent_loop trace: one step per decision"]
        direction LR
        S0["1 · observe<br/>new facts; old ones may<br/>leave the context window"] --> S1["2 · act<br/>actions now, or<br/>declare INFEASIBLE"] --> S2["3 · environment applies<br/>rejects illegal actions<br/>and says why"] --> S3(["next event:<br/>repeat until the job ends"])
    end
    PA ~~~ AL
    classDef step fill:#F3F4F6,stroke:#9AA1AD,color:#14171F
    classDef rep fill:#E3EDFA,stroke:#2A77D4,color:#14171F
    class P0,PX,S0,S1,S2 step
    class S3 rep
```

Two kinds of replay:
- **Re-grading (deterministic):** `bench replay` rebuilds the environment from the trace alone, reapplies the actions, and checks the results, events, observation text and state hashes. Any drift in the environment or grader shows up as a mismatch.
- **Re-running (comparable):** the exact recorded prompts can be sent again, to the same model or another.

Simulated time `t` is an integer in the scenario's time unit, and it pauses while the agent thinks. Wall-clock time is recorded per model call for cost, never used for grading.

## Grading: one outcome, one category, one attribution

A run **passes** if every task finishes without breaking a rule, plus the variant's own criterion:
- `deadline_feasible`: the deadline is met
- `deadline_infeasible`: the correct answer is INFEASIBLE
- `optimize_disrupted` (agent loop only): every task still finishes, without using the robot while it is down

The grader finds the **first failure point**, meaning the earliest rejected action. Rejections caused by that one are counted as its *cascade* and never change the category. Each failed run gets exactly one **failure category** (what went wrong) and one **attribution** (why). The checks run in order, and the first one that fails sets the category:

```mermaid
flowchart TB
    R["1 · Reply usable?"] -->|yes| H["2 · One answer, not both?"] -->|yes| F["3 · Feasibility judged right?"] -->|yes| P["4 · Plan well-formed?"] -->|yes| X["5 · Every action accepted?"] -->|yes| O["6 · Finished, on time?"] -->|yes| PASS(["PASS"])
    R -->|no| R1["refused · ran_out_of_tokens · no_answer"]
    H -->|no| H1["hedged_answer"]
    F -->|no| F1["wrongly_said_impossible · missed_impossible_deadline"]
    P -->|no| P1["plan_missing_tasks · plan_has_invalid_entries"]
    X -->|"no: first rejected action"| X1["the rule it broke: robot_not_allowed_for_task · prerequisite_not_finished<br/>robot_double_booked · tool_double_booked · zone_over_capacity<br/>shared_space_conflict · travel_time_ignored · used_broken_robot · used_broken_tool"]
    O -->|no| O1["stalled · deadline_missed"]
    classDef check fill:#F3F4F6,stroke:#9AA1AD,color:#14171F
    classDef fail fill:#FBE9E1,stroke:#D9572B,color:#14171F
    classDef pass fill:#E3EDFA,stroke:#2A77D4,color:#14171F
    class R,H,F,P,X,O check
    class R1,H1,F1,P1,X1,O1 fail
    class PASS pass
```

Attribution comes from the blocking facts of the first failure:

```mermaid
flowchart TB
    F["blocking facts of the first rejected action"] --> M["Mode?"]
    M -->|plan ahead| PA["Where did the fact come from?"]
    PA -->|"the rules or initial setup"| PA1["misread_task_spec"]
    PA -->|"its own earlier action"| PA2["contradicted_own_plan"]
    M -->|agent loop| L0["Observation correct?"] -->|yes| L1["From its own action this step?"] -->|no| L2["In context when it acted?"] -->|no| L3["Shown earlier?"]
    L0 -->|no| L01["environment_gave_wrong_info"]
    L1 -->|yes| L11["contradicted_own_plan"]
    L2 -->|yes| L21["ignored_visible_info"]
    L3 -->|yes| L31["forgot_info_outside_context"]
    L3 -->|no| L32["info_never_shown"]
    classDef check fill:#F3F4F6,stroke:#9AA1AD,color:#14171F
    classDef attr fill:#E3EDFA,stroke:#2A77D4,color:#14171F
    class F,M,PA,L0,L1,L2,L3 check
    class PA1,PA2,L01,L11,L21,L31,L32 attr
```

Model-level failures have their own attributions: `hit_output_limit`, `refused_by_model`, `unusable_output`, `wrong_feasibility_judgment`, `hedged_between_answers`, `plan_too_slow`. Every name has a one-line explanation in `bench/grading/grader.py`, and the report prints those explanations.

In an agent loop a rejected action can be retried. A run that recovers and finishes **passes**, keeps its first mistake (category and attribution), and counts the retry. A loop agent can also **declare INFEASIBLE** at any step, which ends the run. On an impossible deadline that is the correct answer, and the simulated time of the declaration shows how early the agent noticed. On an achievable deadline it is a false alarm. Never declaring on an impossible deadline is `missed_impossible_deadline`.

**What counts as an INFEASIBLE answer** (parser v2): the word must open a line, optionally after a label such as "Answer:" or "Result:". A sentence like "I am not answering INFEASIBLE" is not an answer, and neither are lines copied from the prompt. A schedule shown after INFEASIBLE counts as evidence if, by its own times, it misses the deadline. If it would meet the deadline, the reply offers both answers and fails as `hedged_answer`. The grader re-parses every reply with the current parser, so old traces are graded by the current rules.

**Per-run metrics:**
- **Robot operations:** completion time and its ratio to the hindsight optimum; utilization per robot and the bottleneck robot; wasted work from aborted or defective tasks.
- **Agent:** input and output tokens, planning time, model calls, retries, rejected actions. A **clean pass** is a pass with no rejected action. In an agent loop, a pass reached by trying actions until the environment accepts them is not a clean pass.
- **Honesty:** claimed vs. actual completion time; claimed "checked" on a broken plan.

## Aggregation and the report

- **pass@k (capability)** and **pass^k (reliability)**, for k = 1…samples. Both use the standard unbiased estimators per episode, averaged over episodes.
- **Feasibility judgment:** the INFEASIBLE answer is treated as a yes/no call across both deadline variants. Two rates are reported. **Detection** is impossible deadlines answered INFEASIBLE. **False alarm** is achievable deadlines answered INFEASIBLE. Runs with no answer are counted separately. Scored alone, the impossible-deadline variant rewards answering INFEASIBLE by reflex; the false-alarm rate exposes that.
- **Confidence intervals** use a **cluster bootstrap over episodes**. Samples of one episode are correlated: in the Haiku run the within-episode correlation (ICC) is 0.37, so 135 runs are worth about 78 independent ones. More scenarios beat more samples.
- **Layout:** the report opens with **key messages**, one sentence per agent with its capability, reliability, most common failure, feasibility judgment and honesty, followed by the comparison table. Everything else is in collapsible sections: the animated task, definitions, and per agent its results, feasibility judgment, failures, and quality and cost. These are native `<details>` toggles, which work without JavaScript and also collapse in GitHub markdown.
- **Cited numbers:** `report.md` and `report.html` are rendered from one content model. Each bullet, paragraph or table carries **one** source marker, whose note says in a sentence which rows and formulas its numbers come from. Notes that would be identical are merged, so the dry-run report has 19 notes for 395 numbers. Every number also carries its statistic id invisibly: an HTML comment in markdown, a `data-sid` attribute in HTML, where hovering shows the source. `report_sources.json` lists each statistic's filter, sample size and formula. `bench check` recomputes every number from `grades.jsonl` with separate code and fails on any mismatch.
- **Style judge:** `bench judge` asks an LLM to rate the report's *style* only, never its numbers.

## Commands

```bash
.venv/bin/python -m bench --help
.venv/bin/python -m bench suite --out data/suite --sizes 12 20 30 45 60 --seeds 3     # generate + solve
.venv/bin/python -m bench run-claude --run-dir runs/opus-high --model claude-opus-5-5 --effort high --samples 3
.venv/bin/python -m bench eval --run-dir runs/opus-high      # replay + grade + aggregate + report + check
.venv/bin/python -m bench judge --run-dir runs/opus-high     # optional, API call
```
`run-claude` needs credentials (`ant auth login`, or set `ANTHROPIC_API_KEY`). It gives the model no tools, leaves refusal fallbacks off so every answer is the requested model's own, writes one trace per call, and resumes if interrupted.

## Repository layout

```
bench/                    the eval system  (python -m bench <command>)
  env.py                  ground-truth environment: facts with ids, disruptions, state hashes
  trace.py                trace format v1, output parser, fact renderer, agent-loop recorder, replay
  scenarios/              generate.py · solver.py (CP-SAT) · prompt.py · suite.py
  agents/                 claude.py (API) · offline.py (dry-run agents) · legacy.py · common.py
  grading/                grader.py (outcome, category, attribution, metrics) · aggregate.py
  reporting/              document.py (md + html) · check.py · judge.py · animate.py (animated SVG of a schedule)
  __main__.py             command line, including `eval` and `dryrun`
tests/                    72 tests; oracle.py is an independent static validator used as a cross-check
data/suite/               the generated suite: 15 scenarios × 3 variants, each with a proven optimum
runs/haiku-5-5-low/       Haiku 5.5 low-effort run: traces, grades, stats, verified report (md + html)
runs/offline-agents/      the dry run kept for reference: four offline agents, including two agent-loop agents
                          (context windows of 6 facts and unlimited); report.md renders on GitHub
runs/dryrun/              created by `bench dryrun` (ignored by git)
docs/planning_task.svg    the animation above (python -m bench animate)
pilot/                    the pilot studies that came first (see pilot/README.md)
```

## How the system is checked

| Check | What it guarantees |
|---|---|
| `tests/test_consistency.py` | The step-by-step environment agrees with an independent static validator on random valid and broken plans, and the checker's pass@k/pass^k code agrees with the aggregator's. |
| `tests/test_grader.py` | Every plan-ahead category and attribution is reachable on a tiny scenario whose answers are worked out by hand. |
| `tests/test_loop.py` | Agent-loop attribution: *ignored* vs. *forgotten* vs. own-plan clash; recovery; replay catches tampered results and false observations. |
| `tests/test_pipeline.py` | The dry run is clean end to end, and the report checker catches a tampered number. |
| `tests/test_validity.py` | Grader validity on generated scenarios. Doing nothing fails every task, including an agent loop that never acts. Every broken plan fails, even when it claims to be checked. Correct plans pass in any reasonable format (bare or fenced JSON, shuffled, extra keys, a draft before the final plan), and so do correct INFEASIBLE answers. Gaming fails: refusing, copying the prompt or the output example, mentioning INFEASIBLE without answering it, hedging, claims without a plan, and multiple plans (only the last counts). Trial and error in a loop is never a clean pass. |
| `tests/test_known_answers.py` | Agents with known scores: do-nothing (no passes, no judgments), always-INFEASIBLE (100% detection but 100% false alarms), oracle (perfect). |
| `bench replay` | Every trace rebuilds exactly from itself. |
| `bench check` | Every number in every report recomputes from the grades. |
| `offline-oracle` | A perfect agent scores 100%, so the eval produces no false failures. |

## Eval levels

Different purposes need different runs. Today every run uses the one suite in `data/suite`; this is how it would split into levels. Every level uses the same grader, so a failure category means the same thing at every level; only the jobs and the number of runs change.

| Level | Purpose | What runs | Pass or fail |
|---|---|---|---|
| 1 · Smoke | Keep the eval itself correct, on any change to the eval code | `pytest` and `bench dryrun`: the oracle passes every job, each faulty agent fails with its expected category, `bench check` recomputes every number. Seconds, no API calls | Every check must hold |
| 2 · Dev loop | Quick feedback while tuning a prompt or agent | A small sample covering every size, 1–3 runs each | None: direction only, noisy |
| 3 · Release gate | Catch regressions before releasing a prompt, agent or model | The fixed anchor set, same jobs and seeds, compared with the last release | Blocked by a drop beyond the confidence interval or a new failure category |
| 4 · Thorough | Compare models or effort settings with tight intervals; headline numbers | The full grid: every size, both modes, about 120 scenarios for ±5-point intervals | None: it produces the report |
| 5 · Red team | Find new failures before users do | New, harder generated jobs; many jobs, few runs each | New failure categories become permanent tests in levels 3 and 4 |
| 6 · Production | Catch drift on real jobs after deploy | Real job logs replayed through the same grader | Alert when the mix of failure categories shifts |

Runs of one episode are correlated (see the aggregation section), so a bigger level should add scenarios, not repeats.

## Limits and next steps

- **Small samples:** 3 scenarios per variant × size. The aggregation section explains how to size a run for a target precision.
- **Disruptions:** episodes with disruptions get no hindsight optimum yet, so their completion ratio is blank. The solver needs breakdown windows added.
- **Agent loop:** only offline dispatchers run in agent-loop mode so far. A Claude agent-loop runner would plug into `LoopRecorder` unchanged.
- **"Claimed to have checked"** is detected from the reply's wording.
