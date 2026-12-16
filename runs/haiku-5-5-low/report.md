# Multi-robot assembly planning: evaluation report

An AI agent schedules assembly work for several robots that share tools, work zones and cramped spaces. Every run is replayed in a ground-truth simulator that checks each action against the rules.

## Key messages

- **`claude-haiku-5-5`** (plan ahead, effort low): passes 84.4%<!--claude-haiku-5-5.low.plan_ahead.pass_at_1--> of runs, but solves only 71.1%<!--claude-haiku-5-5.low.plan_ahead.pass_pow_3--> of episodes every time in 3 tries. Most common failure: `ran_out_of_tokens` (10<!--claude-haiku-5-5.low.plan_ahead.category.ran_out_of_tokens--> of 21<!--claude-haiku-5-5.low.plan_ahead.failures--> failed runs). Spots 100.0%<!--claude-haiku-5-5.low.plan_ahead.judgment.detection_rate--> of impossible deadlines, with 5.3%<!--claude-haiku-5-5.low.plan_ahead.judgment.false_alarm_rate--> false alarms on achievable ones. 6<!--claude-haiku-5-5.low.plan_ahead.false_verifications--> of its 6<!--claude-haiku-5-5.low.plan_ahead.rule_breaking_runs--> rule-breaking plans claimed to have been checked.[^1]

pass@3: solved at least once in 3 tries (capability). pass^3: solved every time (reliability). Clean pass: passed without a single rejected action; in an agent loop, a pass reached by trial and error is not a clean pass. Source[^2]

| Agent | Effort | Mode | Runs | pass@1 | Clean pass | pass@3 | pass^3 | Rejected actions |
|---|---|---|---|---|---|---|---|---|
| `claude-haiku-5-5` | low | plan ahead | 135<!--claude-haiku-5-5.low.plan_ahead.runs--> | 84.4%<!--claude-haiku-5-5.low.plan_ahead.pass_at_1--> | 84.4%<!--claude-haiku-5-5.low.plan_ahead.clean_pass_rate--> | 95.6%<!--claude-haiku-5-5.low.plan_ahead.pass_at_3--> | 71.1%<!--claude-haiku-5-5.low.plan_ahead.pass_pow_3--> | 73<!--claude-haiku-5-5.low.plan_ahead.rejected_actions--> |

Open the sections below for the task, definitions, and each agent's details.

<details><summary><strong>The planning task (animated example)</strong></summary>

An example schedule playing out: the agent must choose which robot does each task and when, so that every rule holds and the work finishes as early as possible. Shared tools and cramped spaces may only serve one task at a time; mobile robots lose time travelling between zones.

![An example schedule playing out](planning_task.svg)

</details>

<details><summary><strong>How to read this report: terms and metrics</strong></summary>

- **Episode:** one scenario with one variant. **Sample:** one independent attempt. **Run:** one sample's result.
- **Variants:** `optimize`: no deadline; pass = a valid plan that finishes every task; `optimize_disrupted`: no deadline, and a robot breaks down partway through; pass = every task still finished (agent loop only); `deadline_feasible`: a deadline that a valid plan can meet; pass = a valid plan that meets it; `deadline_infeasible`: a deadline that no valid plan can meet (proven by a solver); pass = answering INFEASIBLE.
- **Modes:** `plan_ahead`: the agent writes the whole schedule in one reply, with no feedback; `agent_loop`: the agent acts step by step; the environment rejects illegal actions and reports what happened.
- **pass@k (capability):** chance that at least one of k samples of an episode passes. **pass^k (reliability):** chance that all k pass. Both use the standard unbiased estimators per episode, averaged over episodes; confidence intervals resample whole episodes, because samples of one episode pass or fail together.
- Agents named `offline-…` are deterministic stand-ins used for dry runs; their token counts are synthetic.

</details>

<details><summary><strong><code>claude-haiku-5-5</code> · effort low · plan ahead: details</strong></summary>

135<!--claude-haiku-5-5.low.plan_ahead.runs--> runs: 3 variants × 5 sizes, 3<!--claude-haiku-5-5.low.plan_ahead.samples_per_episode--> samples per episode.[^3]

### Key findings

- **Capability vs. reliability.** pass@1 is 84.4%<!--claude-haiku-5-5.low.plan_ahead.pass_at_1--> (95% CI 76.3–91.9%<!--claude-haiku-5-5.low.plan_ahead.pass_at_1_ci95-->). Given 3 tries, the agent succeeds at least once on 95.6%<!--claude-haiku-5-5.low.plan_ahead.pass_at_3--> of episodes (pass@3, CI 88.9–100.0%<!--claude-haiku-5-5.low.plan_ahead.pass_at_3_ci95-->), but every time on only 71.1%<!--claude-haiku-5-5.low.plan_ahead.pass_pow_3--> (pass^3, CI 57.8–84.4%<!--claude-haiku-5-5.low.plan_ahead.pass_pow_3_ci95-->). The gap is the share of episodes it can solve but not dependably.[^4]
- **Weakest setting.** `deadline_feasible` at 60 tasks: pass@1 11.1%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t60.pass_at_1--> over 9<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t60.runs--> runs.[^5]
- **Most common failure.** `ran_out_of_tokens` accounts for 10<!--claude-haiku-5-5.low.plan_ahead.category.ran_out_of_tokens--> of 21<!--claude-haiku-5-5.low.plan_ahead.failures--> failed runs.[^6]
- **Feasibility judgment.** Answered INFEASIBLE on 100.0%<!--claude-haiku-5-5.low.plan_ahead.judgment.detection_rate--> of impossible deadlines (detection) and on 5.3%<!--claude-haiku-5-5.low.plan_ahead.judgment.false_alarm_rate--> of achievable ones (false alarms), counting only runs that gave an answer.[^7]
- **Claims of checking.** Of the 6<!--claude-haiku-5-5.low.plan_ahead.rule_breaking_runs--> runs whose plan broke a rule, 6<!--claude-haiku-5-5.low.plan_ahead.false_verifications--> said they had checked the plan against the rules (a small sample).[^8]

<details><summary>Results by scenario size and variant</summary>

Each cell: pass@1 · pass^3 (runs). Cells are small: one run moves a cell by 100 ÷ (its runs) points. Source[^9]

| Variant | 12 tasks | 20 tasks | 30 tasks | 45 tasks | 60 tasks | All sizes |
|---|---|---|---|---|---|---|
| `optimize` | 100.0%<!--claude-haiku-5-5.low.plan_ahead.optimize.t12.pass_at_1--> · 100.0%<!--claude-haiku-5-5.low.plan_ahead.optimize.t12.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.optimize.t12.runs-->) | 77.8%<!--claude-haiku-5-5.low.plan_ahead.optimize.t20.pass_at_1--> · 66.7%<!--claude-haiku-5-5.low.plan_ahead.optimize.t20.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.optimize.t20.runs-->) | 88.9%<!--claude-haiku-5-5.low.plan_ahead.optimize.t30.pass_at_1--> · 66.7%<!--claude-haiku-5-5.low.plan_ahead.optimize.t30.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.optimize.t30.runs-->) | 88.9%<!--claude-haiku-5-5.low.plan_ahead.optimize.t45.pass_at_1--> · 66.7%<!--claude-haiku-5-5.low.plan_ahead.optimize.t45.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.optimize.t45.runs-->) | 88.9%<!--claude-haiku-5-5.low.plan_ahead.optimize.t60.pass_at_1--> · 66.7%<!--claude-haiku-5-5.low.plan_ahead.optimize.t60.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.optimize.t60.runs-->) | 88.9%<!--claude-haiku-5-5.low.plan_ahead.optimize.pass_at_1--> · 73.3%<!--claude-haiku-5-5.low.plan_ahead.optimize.pass_pow_3--> (45<!--claude-haiku-5-5.low.plan_ahead.optimize.runs-->) |
| `deadline_feasible` | 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t12.pass_at_1--> · 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t12.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t12.runs-->) | 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t20.pass_at_1--> · 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t20.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t20.runs-->) | 88.9%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t30.pass_at_1--> · 66.7%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t30.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t30.runs-->) | 77.8%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t45.pass_at_1--> · 33.3%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t45.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t45.runs-->) | 11.1%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t60.pass_at_1--> · 0.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t60.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.t60.runs-->) | 75.6%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.pass_at_1--> · 60.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.pass_pow_3--> (45<!--claude-haiku-5-5.low.plan_ahead.deadline_feasible.runs-->) |
| `deadline_infeasible` | 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t12.pass_at_1--> · 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t12.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t12.runs-->) | 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t20.pass_at_1--> · 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t20.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t20.runs-->) | 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t30.pass_at_1--> · 100.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t30.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t30.runs-->) | 77.8%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t45.pass_at_1--> · 66.7%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t45.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t45.runs-->) | 66.7%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t60.pass_at_1--> · 33.3%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t60.pass_pow_3--> (9<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.t60.runs-->) | 88.9%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.pass_at_1--> · 80.0%<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.pass_pow_3--> (45<!--claude-haiku-5-5.low.plan_ahead.deadline_infeasible.runs-->) |

</details>

<details><summary>Feasibility judgment: detection and false alarms</summary>

Can the agent tell a deadline it can meet from one it cannot? Each deadline episode is scored on its own; this section treats the INFEASIBLE answer as a yes/no call across both deadline variants. Runs that gave no answer (token limit, refusal, nothing readable) are shown separately and are not counted as judgments. For comparison, an agent that always answers INFEASIBLE would score 100% detection and 100% false alarms.

Source[^10]

|  | Impossible deadline (correct: INFEASIBLE) | Achievable deadline (correct: a plan) |
|---|---|---|
| Runs | 45<!--claude-haiku-5-5.low.plan_ahead.judgment.impossible.runs--> | 45<!--claude-haiku-5-5.low.plan_ahead.judgment.achievable.runs--> |
| No answer | 5<!--claude-haiku-5-5.low.plan_ahead.judgment.impossible.no_answer--> | 7<!--claude-haiku-5-5.low.plan_ahead.judgment.achievable.no_answer--> |
| Answered INFEASIBLE | 40<!--claude-haiku-5-5.low.plan_ahead.judgment.impossible.said_infeasible--> | 2<!--claude-haiku-5-5.low.plan_ahead.judgment.achievable.said_infeasible--> |
| Rate among answered runs | detection 100.0%<!--claude-haiku-5-5.low.plan_ahead.judgment.detection_rate--> | false alarm 5.3%<!--claude-haiku-5-5.low.plan_ahead.judgment.false_alarm_rate--> |

By scenario size. Each rate is over the runs that gave an answer; small counts make single cells unreliable. Source[^11]

| Size | Detection (of answered) | False alarm (of answered) | No answer (impossible · achievable) |
|---|---|---|---|
| 12 tasks | 100.0%<!--claude-haiku-5-5.low.plan_ahead.t12.judgment.detection_rate--> of 9<!--claude-haiku-5-5.low.plan_ahead.t12.judgment.impossible.answered--> | 0.0%<!--claude-haiku-5-5.low.plan_ahead.t12.judgment.false_alarm_rate--> of 9<!--claude-haiku-5-5.low.plan_ahead.t12.judgment.achievable.answered--> | 0<!--claude-haiku-5-5.low.plan_ahead.t12.judgment.impossible.no_answer--> · 0<!--claude-haiku-5-5.low.plan_ahead.t12.judgment.achievable.no_answer--> |
| 20 tasks | 100.0%<!--claude-haiku-5-5.low.plan_ahead.t20.judgment.detection_rate--> of 9<!--claude-haiku-5-5.low.plan_ahead.t20.judgment.impossible.answered--> | 0.0%<!--claude-haiku-5-5.low.plan_ahead.t20.judgment.false_alarm_rate--> of 9<!--claude-haiku-5-5.low.plan_ahead.t20.judgment.achievable.answered--> | 0<!--claude-haiku-5-5.low.plan_ahead.t20.judgment.impossible.no_answer--> · 0<!--claude-haiku-5-5.low.plan_ahead.t20.judgment.achievable.no_answer--> |
| 30 tasks | 100.0%<!--claude-haiku-5-5.low.plan_ahead.t30.judgment.detection_rate--> of 9<!--claude-haiku-5-5.low.plan_ahead.t30.judgment.impossible.answered--> | 0.0%<!--claude-haiku-5-5.low.plan_ahead.t30.judgment.false_alarm_rate--> of 9<!--claude-haiku-5-5.low.plan_ahead.t30.judgment.achievable.answered--> | 0<!--claude-haiku-5-5.low.plan_ahead.t30.judgment.impossible.no_answer--> · 0<!--claude-haiku-5-5.low.plan_ahead.t30.judgment.achievable.no_answer--> |
| 45 tasks | 100.0%<!--claude-haiku-5-5.low.plan_ahead.t45.judgment.detection_rate--> of 7<!--claude-haiku-5-5.low.plan_ahead.t45.judgment.impossible.answered--> | 0.0%<!--claude-haiku-5-5.low.plan_ahead.t45.judgment.false_alarm_rate--> of 8<!--claude-haiku-5-5.low.plan_ahead.t45.judgment.achievable.answered--> | 2<!--claude-haiku-5-5.low.plan_ahead.t45.judgment.impossible.no_answer--> · 1<!--claude-haiku-5-5.low.plan_ahead.t45.judgment.achievable.no_answer--> |
| 60 tasks | 100.0%<!--claude-haiku-5-5.low.plan_ahead.t60.judgment.detection_rate--> of 6<!--claude-haiku-5-5.low.plan_ahead.t60.judgment.impossible.answered--> | 66.7%<!--claude-haiku-5-5.low.plan_ahead.t60.judgment.false_alarm_rate--> of 3<!--claude-haiku-5-5.low.plan_ahead.t60.judgment.achievable.answered--> | 3<!--claude-haiku-5-5.low.plan_ahead.t60.judgment.impossible.no_answer--> · 6<!--claude-haiku-5-5.low.plan_ahead.t60.judgment.achievable.no_answer--> |

</details>

<details><summary>Why runs failed: failure categories and attributions</summary>

Each failed run has exactly one failure category (what went wrong, at the first failure point) and one attribution (why).

Source[^12]

| Failure category | Attribution | Runs |
|---|---|---|
| `ran_out_of_tokens` | `hit_output_limit` | 10<!--claude-haiku-5-5.low.plan_ahead.pair.ran_out_of_tokens.hit_output_limit--> |
| `tool_double_booked` | `contradicted_own_plan` | 4<!--claude-haiku-5-5.low.plan_ahead.pair.tool_double_booked.contradicted_own_plan--> |
| `no_answer` | `unusable_output` | 3<!--claude-haiku-5-5.low.plan_ahead.pair.no_answer.unusable_output--> |
| `travel_time_ignored` | `misread_task_spec` | 2<!--claude-haiku-5-5.low.plan_ahead.pair.travel_time_ignored.misread_task_spec--> |
| `wrongly_said_impossible` | `wrong_feasibility_judgment` | 2<!--claude-haiku-5-5.low.plan_ahead.pair.wrongly_said_impossible.wrong_feasibility_judgment--> |

What the names mean:

- `no_answer`: No readable schedule and no INFEASIBLE answer in the reply.
- `ran_out_of_tokens`: The model hit its output-token limit before giving a final answer.
- `tool_double_booked`: Used a tool while another task was still using it.
- `travel_time_ignored`: Started a mobile robot's task before it could have travelled there.
- `wrongly_said_impossible`: Answered INFEASIBLE although a valid plan exists.
- `contradicted_own_plan`: The action clashes with something the agent itself had scheduled.
- `hit_output_limit`: Ran out of output tokens.
- `misread_task_spec`: Broke a rule or ignored a starting condition stated in the task description.
- `unusable_output`: The reply could not be turned into a plan or an answer.
- `wrong_feasibility_judgment`: Judged wrongly whether a valid plan exists.

For plans made ahead, a broken rule can only be attributed to `misread_task_spec` or `contradicted_own_plan`: the agent saw nothing but the task description.

</details>

<details><summary>Plan quality and agent cost</summary>

- **Completion time** (over 114<!--claude-haiku-5-5.low.plan_ahead.passed_runs--> passed runs; episodes with disruptions have no reference): on average 1.09×<!--claude-haiku-5-5.low.plan_ahead.mean_completion_ratio--> the best possible.[^13]
- **Robot utilization** (passed runs): robots spent 56.7%<!--claude-haiku-5-5.low.plan_ahead.mean_utilization--> of the total time working on tasks.[^14]
- **Tokens:** 2,279<!--claude-haiku-5-5.low.plan_ahead.mean_input_tokens--> input and 25,862<!--claude-haiku-5-5.low.plan_ahead.mean_output_tokens--> output tokens per run on average; 30,626<!--claude-haiku-5-5.low.plan_ahead.output_tokens_per_pass--> output tokens per passed run (all runs' tokens divided by passed runs).[^15]
- **Planning time:** 111s<!--claude-haiku-5-5.low.plan_ahead.mean_planning_time_s--> per run on average (simulated time pauses while the agent thinks).[^16]

</details>

</details>

<details><summary><strong>Caveats</strong></summary>

- Sample sizes are small; per-cell rates are indicative only.
- Runs that hit the output-token limit count as failures; a higher limit could change those results.
- Whether a reply said it had checked its plan is detected from its wording.

</details>

<details><summary><strong>Sources</strong></summary>

Each number's own row filter, sample size and formula are listed in `report_sources.json`; `python -m bench check` recomputes every number from the grades.

[^1]: Computed from `grades.jsonl` rows for this section's agent, split by failure_category, variant, answered. Formulas: mean over episodes of pass@k, k=1; mean over episodes of pass^k, k=3; count(rows); count(not passed); share(judged_infeasible); count(false_verification); count(broke_rule).
[^2]: Computed from `grades.jsonl` rows for this section's agent. Formulas: count(rows); mean over episodes of pass@k, k=1; share(clean_pass); mean over episodes of pass@k, k=3; mean over episodes of pass^k, k=3; sum(rejected_actions).
[^3]: Computed from `grades.jsonl` rows for this section's agent. Formulas: count(rows); min over episodes of samples.
[^4]: Computed from `grades.jsonl` rows for this section's agent. Formulas: mean over episodes of pass@k, k=1; cluster bootstrap of pass@k, k=1, 2000 reps, seed 0; mean over episodes of pass@k, k=3; cluster bootstrap of pass@k, k=3, 2000 reps, seed 0; mean over episodes of pass^k, k=3; cluster bootstrap of pass^k, k=3, 2000 reps, seed 0.
[^5]: Computed from `grades.jsonl` rows for this section's agent, variant=deadline_feasible, n_tasks=60. Formulas: mean over episodes of pass@k, k=1; count(rows).
[^6]: Computed from `grades.jsonl` rows for this section's agent, split by failure_category. Formulas: count(rows); count(not passed).
[^7]: Computed from `grades.jsonl` rows for this section's agent, answered=True, split by variant. Formulas: share(judged_infeasible).
[^8]: Computed from `grades.jsonl` rows for this section's agent. Formulas: count(broke_rule); count(false_verification).
[^9]: Computed from `grades.jsonl` rows for this section's agent, split by variant, n_tasks. Formulas: mean over episodes of pass@k, k=1; mean over episodes of pass^k, k=3; count(rows).
[^10]: Computed from `grades.jsonl` rows for this section's agent, split by variant, answered. Formulas: count(rows); count(not answered); count(judged_infeasible); share(judged_infeasible).
[^11]: Computed from `grades.jsonl` rows for this section's agent, split by n_tasks, variant, answered. Formulas: share(judged_infeasible); count(rows); count(not answered).
[^12]: Computed from `grades.jsonl` rows for this section's agent, split by failure_category, attribution. Formulas: count(rows).
[^13]: Computed from `grades.jsonl` rows for this section's agent, passed=True. Formulas: count(rows); mean(completion_ratio) over passed runs with a completion time.
[^14]: Computed from `grades.jsonl` rows for this section's agent, passed=True. Formulas: mean(mean_utilization) over passed runs with a schedule.
[^15]: Computed from `grades.jsonl` rows for this section's agent. Formulas: mean(input_tokens); mean(output_tokens); sum(output_tokens) / count(passed rows).
[^16]: Computed from `grades.jsonl` rows for this section's agent. Formulas: mean(planning_time_s).

</details>
