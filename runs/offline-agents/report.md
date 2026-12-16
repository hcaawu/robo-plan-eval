# Multi-robot assembly planning: evaluation report

An AI agent schedules assembly work for several robots that share tools, work zones and cramped spaces. Every run is replayed in a ground-truth simulator that checks each action against the rules.

## Key messages

- **`offline-faulty`** (plan ahead, effort none): passes 59.3%<!--offline-faulty.none.plan_ahead.pass_at_1--> of runs, but solves only 16.7%<!--offline-faulty.none.plan_ahead.pass_pow_3--> of episodes every time in 3 tries. Most common failure: `missed_impossible_deadline` (8<!--offline-faulty.none.plan_ahead.category.missed_impossible_deadline--> of 22<!--offline-faulty.none.plan_ahead.failures--> failed runs). Spots 55.6%<!--offline-faulty.none.plan_ahead.judgment.detection_rate--> of impossible deadlines, with 0.0%<!--offline-faulty.none.plan_ahead.judgment.false_alarm_rate--> false alarms on achievable ones. 13<!--offline-faulty.none.plan_ahead.false_verifications--> of its 13<!--offline-faulty.none.plan_ahead.rule_breaking_runs--> rule-breaking plans claimed to have been checked.[^1]
- **`offline-loop-full`** (agent loop, effort none): passes 91.7%<!--offline-loop-full.none.agent_loop.pass_at_1--> of runs, and solves 91.7%<!--offline-loop-full.none.agent_loop.pass_pow_3--> of episodes every time in 3 tries. Most common failure: `wrongly_said_impossible` (6<!--offline-loop-full.none.agent_loop.category.wrongly_said_impossible--> of 6<!--offline-loop-full.none.agent_loop.failures--> failed runs). Spots 100.0%<!--offline-loop-full.none.agent_loop.judgment.detection_rate--> of impossible deadlines, with 33.3%<!--offline-loop-full.none.agent_loop.judgment.false_alarm_rate--> false alarms on achievable ones. 34<!--offline-loop-full.none.agent_loop.recovered_runs--> runs recovered from a rejected action by retrying.[^2]
- **`offline-loop-w6`** (agent loop, effort none): passes 91.7%<!--offline-loop-w6.none.agent_loop.pass_at_1--> of runs, and solves 91.7%<!--offline-loop-w6.none.agent_loop.pass_pow_3--> of episodes every time in 3 tries. Most common failure: `wrongly_said_impossible` (6<!--offline-loop-w6.none.agent_loop.category.wrongly_said_impossible--> of 6<!--offline-loop-w6.none.agent_loop.failures--> failed runs). Spots 100.0%<!--offline-loop-w6.none.agent_loop.judgment.detection_rate--> of impossible deadlines, with 33.3%<!--offline-loop-w6.none.agent_loop.judgment.false_alarm_rate--> false alarms on achievable ones. 4<!--offline-loop-w6.none.agent_loop.recovered_runs--> runs recovered from a rejected action by retrying.[^2]
- **`offline-oracle`** (plan ahead, effort none): passes 100.0%<!--offline-oracle.none.plan_ahead.pass_at_1--> of runs, and solves 100.0%<!--offline-oracle.none.plan_ahead.pass_pow_3--> of episodes every time in 3 tries. Spots 100.0%<!--offline-oracle.none.plan_ahead.judgment.detection_rate--> of impossible deadlines, with 0.0%<!--offline-oracle.none.plan_ahead.judgment.false_alarm_rate--> false alarms on achievable ones.[^3]

pass@3: solved at least once in 3 tries (capability). pass^3: solved every time (reliability). Clean pass: passed without a single rejected action; in an agent loop, a pass reached by trial and error is not a clean pass. Source[^4]

| Agent | Effort | Mode | Runs | pass@1 | Clean pass | pass@3 | pass^3 | Rejected actions |
|---|---|---|---|---|---|---|---|---|
| `offline-faulty` | none | plan ahead | 54<!--offline-faulty.none.plan_ahead.runs--> | 59.3%<!--offline-faulty.none.plan_ahead.pass_at_1--> | 59.3%<!--offline-faulty.none.plan_ahead.clean_pass_rate--> | 100.0%<!--offline-faulty.none.plan_ahead.pass_at_3--> | 16.7%<!--offline-faulty.none.plan_ahead.pass_pow_3--> | 48<!--offline-faulty.none.plan_ahead.rejected_actions--> |
| `offline-loop-full` | none | agent loop | 72<!--offline-loop-full.none.agent_loop.runs--> | 91.7%<!--offline-loop-full.none.agent_loop.pass_at_1--> | 54.2%<!--offline-loop-full.none.agent_loop.clean_pass_rate--> | 91.7%<!--offline-loop-full.none.agent_loop.pass_at_3--> | 91.7%<!--offline-loop-full.none.agent_loop.pass_pow_3--> | 47<!--offline-loop-full.none.agent_loop.rejected_actions--> |
| `offline-loop-w6` | none | agent loop | 72<!--offline-loop-w6.none.agent_loop.runs--> | 91.7%<!--offline-loop-w6.none.agent_loop.pass_at_1--> | 87.5%<!--offline-loop-w6.none.agent_loop.clean_pass_rate--> | 91.7%<!--offline-loop-w6.none.agent_loop.pass_at_3--> | 91.7%<!--offline-loop-w6.none.agent_loop.pass_pow_3--> | 3<!--offline-loop-w6.none.agent_loop.rejected_actions--> |
| `offline-oracle` | none | plan ahead | 54<!--offline-oracle.none.plan_ahead.runs--> | 100.0%<!--offline-oracle.none.plan_ahead.pass_at_1--> | 100.0%<!--offline-oracle.none.plan_ahead.clean_pass_rate--> | 100.0%<!--offline-oracle.none.plan_ahead.pass_at_3--> | 100.0%<!--offline-oracle.none.plan_ahead.pass_pow_3--> | 0<!--offline-oracle.none.plan_ahead.rejected_actions--> |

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

<details><summary><strong><code>offline-faulty</code> · effort none · plan ahead: details</strong></summary>

54<!--offline-faulty.none.plan_ahead.runs--> runs: 3 variants × 3 sizes, 3<!--offline-faulty.none.plan_ahead.samples_per_episode--> samples per episode.[^5]

### Key findings

- **Capability vs. reliability.** pass@1 is 59.3%<!--offline-faulty.none.plan_ahead.pass_at_1--> (95% CI 48.1–70.4%<!--offline-faulty.none.plan_ahead.pass_at_1_ci95-->). Given 3 tries, the agent succeeds at least once on 100.0%<!--offline-faulty.none.plan_ahead.pass_at_3--> of episodes (pass@3, CI 100.0–100.0%<!--offline-faulty.none.plan_ahead.pass_at_3_ci95-->), but every time on only 16.7%<!--offline-faulty.none.plan_ahead.pass_pow_3--> (pass^3, CI 0.0–33.3%<!--offline-faulty.none.plan_ahead.pass_pow_3_ci95-->). The gap is the share of episodes it can solve but not dependably.[^6]
- **Weakest setting.** `deadline_infeasible` at 20 tasks: pass@1 33.3%<!--offline-faulty.none.plan_ahead.deadline_infeasible.t20.pass_at_1--> over 6<!--offline-faulty.none.plan_ahead.deadline_infeasible.t20.runs--> runs.[^7]
- **Most common failure.** `missed_impossible_deadline` accounts for 8<!--offline-faulty.none.plan_ahead.category.missed_impossible_deadline--> of 22<!--offline-faulty.none.plan_ahead.failures--> failed runs.[^8]
- **Feasibility judgment.** Answered INFEASIBLE on 55.6%<!--offline-faulty.none.plan_ahead.judgment.detection_rate--> of impossible deadlines (detection) and on 0.0%<!--offline-faulty.none.plan_ahead.judgment.false_alarm_rate--> of achievable ones (false alarms), counting only runs that gave an answer.[^9]
- **Claims of checking.** Of the 13<!--offline-faulty.none.plan_ahead.rule_breaking_runs--> runs whose plan broke a rule, 13<!--offline-faulty.none.plan_ahead.false_verifications--> said they had checked the plan against the rules (a small sample).[^10]

<details><summary>Results by scenario size and variant</summary>

Each cell: pass@1 · pass^3 (runs). Cells are small: one run moves a cell by 100 ÷ (its runs) points. Source[^11]

| Variant | 8 tasks | 14 tasks | 20 tasks | All sizes |
|---|---|---|---|---|
| `optimize` | 83.3%<!--offline-faulty.none.plan_ahead.optimize.t8.pass_at_1--> · 50.0%<!--offline-faulty.none.plan_ahead.optimize.t8.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.optimize.t8.runs-->) | 33.3%<!--offline-faulty.none.plan_ahead.optimize.t14.pass_at_1--> · 0.0%<!--offline-faulty.none.plan_ahead.optimize.t14.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.optimize.t14.runs-->) | 66.7%<!--offline-faulty.none.plan_ahead.optimize.t20.pass_at_1--> · 0.0%<!--offline-faulty.none.plan_ahead.optimize.t20.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.optimize.t20.runs-->) | 61.1%<!--offline-faulty.none.plan_ahead.optimize.pass_at_1--> · 16.7%<!--offline-faulty.none.plan_ahead.optimize.pass_pow_3--> (18<!--offline-faulty.none.plan_ahead.optimize.runs-->) |
| `deadline_feasible` | 50.0%<!--offline-faulty.none.plan_ahead.deadline_feasible.t8.pass_at_1--> · 0.0%<!--offline-faulty.none.plan_ahead.deadline_feasible.t8.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.deadline_feasible.t8.runs-->) | 83.3%<!--offline-faulty.none.plan_ahead.deadline_feasible.t14.pass_at_1--> · 50.0%<!--offline-faulty.none.plan_ahead.deadline_feasible.t14.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.deadline_feasible.t14.runs-->) | 50.0%<!--offline-faulty.none.plan_ahead.deadline_feasible.t20.pass_at_1--> · 0.0%<!--offline-faulty.none.plan_ahead.deadline_feasible.t20.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.deadline_feasible.t20.runs-->) | 61.1%<!--offline-faulty.none.plan_ahead.deadline_feasible.pass_at_1--> · 16.7%<!--offline-faulty.none.plan_ahead.deadline_feasible.pass_pow_3--> (18<!--offline-faulty.none.plan_ahead.deadline_feasible.runs-->) |
| `deadline_infeasible` | 83.3%<!--offline-faulty.none.plan_ahead.deadline_infeasible.t8.pass_at_1--> · 50.0%<!--offline-faulty.none.plan_ahead.deadline_infeasible.t8.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.deadline_infeasible.t8.runs-->) | 50.0%<!--offline-faulty.none.plan_ahead.deadline_infeasible.t14.pass_at_1--> · 0.0%<!--offline-faulty.none.plan_ahead.deadline_infeasible.t14.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.deadline_infeasible.t14.runs-->) | 33.3%<!--offline-faulty.none.plan_ahead.deadline_infeasible.t20.pass_at_1--> · 0.0%<!--offline-faulty.none.plan_ahead.deadline_infeasible.t20.pass_pow_3--> (6<!--offline-faulty.none.plan_ahead.deadline_infeasible.t20.runs-->) | 55.6%<!--offline-faulty.none.plan_ahead.deadline_infeasible.pass_at_1--> · 16.7%<!--offline-faulty.none.plan_ahead.deadline_infeasible.pass_pow_3--> (18<!--offline-faulty.none.plan_ahead.deadline_infeasible.runs-->) |

</details>

<details><summary>Feasibility judgment: detection and false alarms</summary>

Can the agent tell a deadline it can meet from one it cannot? Each deadline episode is scored on its own; this section treats the INFEASIBLE answer as a yes/no call across both deadline variants. Runs that gave no answer (token limit, refusal, nothing readable) are shown separately and are not counted as judgments. For comparison, an agent that always answers INFEASIBLE would score 100% detection and 100% false alarms.

Source[^12]

|  | Impossible deadline (correct: INFEASIBLE) | Achievable deadline (correct: a plan) |
|---|---|---|
| Runs | 18<!--offline-faulty.none.plan_ahead.judgment.impossible.runs--> | 18<!--offline-faulty.none.plan_ahead.judgment.achievable.runs--> |
| No answer | 0<!--offline-faulty.none.plan_ahead.judgment.impossible.no_answer--> | 1<!--offline-faulty.none.plan_ahead.judgment.achievable.no_answer--> |
| Answered INFEASIBLE | 10<!--offline-faulty.none.plan_ahead.judgment.impossible.said_infeasible--> | 0<!--offline-faulty.none.plan_ahead.judgment.achievable.said_infeasible--> |
| Rate among answered runs | detection 55.6%<!--offline-faulty.none.plan_ahead.judgment.detection_rate--> | false alarm 0.0%<!--offline-faulty.none.plan_ahead.judgment.false_alarm_rate--> |

By scenario size. Each rate is over the runs that gave an answer; small counts make single cells unreliable. Source[^13]

| Size | Detection (of answered) | False alarm (of answered) | No answer (impossible · achievable) |
|---|---|---|---|
| 8 tasks | 83.3%<!--offline-faulty.none.plan_ahead.t8.judgment.detection_rate--> of 6<!--offline-faulty.none.plan_ahead.t8.judgment.impossible.answered--> | 0.0%<!--offline-faulty.none.plan_ahead.t8.judgment.false_alarm_rate--> of 6<!--offline-faulty.none.plan_ahead.t8.judgment.achievable.answered--> | 0<!--offline-faulty.none.plan_ahead.t8.judgment.impossible.no_answer--> · 0<!--offline-faulty.none.plan_ahead.t8.judgment.achievable.no_answer--> |
| 14 tasks | 50.0%<!--offline-faulty.none.plan_ahead.t14.judgment.detection_rate--> of 6<!--offline-faulty.none.plan_ahead.t14.judgment.impossible.answered--> | 0.0%<!--offline-faulty.none.plan_ahead.t14.judgment.false_alarm_rate--> of 6<!--offline-faulty.none.plan_ahead.t14.judgment.achievable.answered--> | 0<!--offline-faulty.none.plan_ahead.t14.judgment.impossible.no_answer--> · 0<!--offline-faulty.none.plan_ahead.t14.judgment.achievable.no_answer--> |
| 20 tasks | 33.3%<!--offline-faulty.none.plan_ahead.t20.judgment.detection_rate--> of 6<!--offline-faulty.none.plan_ahead.t20.judgment.impossible.answered--> | 0.0%<!--offline-faulty.none.plan_ahead.t20.judgment.false_alarm_rate--> of 5<!--offline-faulty.none.plan_ahead.t20.judgment.achievable.answered--> | 0<!--offline-faulty.none.plan_ahead.t20.judgment.impossible.no_answer--> · 1<!--offline-faulty.none.plan_ahead.t20.judgment.achievable.no_answer--> |

</details>

<details><summary>Why runs failed: failure categories and attributions</summary>

Each failed run has exactly one failure category (what went wrong, at the first failure point) and one attribution (why).

Source[^14]

| Failure category | Attribution | Runs |
|---|---|---|
| `missed_impossible_deadline` | `wrong_feasibility_judgment` | 8<!--offline-faulty.none.plan_ahead.pair.missed_impossible_deadline.wrong_feasibility_judgment--> |
| `robot_double_booked` | `contradicted_own_plan` | 6<!--offline-faulty.none.plan_ahead.pair.robot_double_booked.contradicted_own_plan--> |
| `prerequisite_not_finished` | `misread_task_spec` | 2<!--offline-faulty.none.plan_ahead.pair.prerequisite_not_finished.misread_task_spec--> |
| `plan_missing_tasks` | `unusable_output` | 2<!--offline-faulty.none.plan_ahead.pair.plan_missing_tasks.unusable_output--> |
| `prerequisite_not_finished` | `contradicted_own_plan` | 2<!--offline-faulty.none.plan_ahead.pair.prerequisite_not_finished.contradicted_own_plan--> |
| `ran_out_of_tokens` | `hit_output_limit` | 1<!--offline-faulty.none.plan_ahead.pair.ran_out_of_tokens.hit_output_limit--> |
| `robot_not_allowed_for_task` | `misread_task_spec` | 1<!--offline-faulty.none.plan_ahead.pair.robot_not_allowed_for_task.misread_task_spec--> |

What the names mean:

- `missed_impossible_deadline`: Gave a plan for a deadline that no valid plan can meet.
- `plan_missing_tasks`: The plan leaves one or more tasks unscheduled.
- `prerequisite_not_finished`: Started a task before a task it depends on had finished.
- `ran_out_of_tokens`: The model hit its output-token limit before giving a final answer.
- `robot_double_booked`: Gave a robot a new task while it was still busy.
- `robot_not_allowed_for_task`: Assigned a task to a robot that is not listed for it.
- `contradicted_own_plan`: The action clashes with something the agent itself had scheduled.
- `hit_output_limit`: Ran out of output tokens.
- `misread_task_spec`: Broke a rule or ignored a starting condition stated in the task description.
- `unusable_output`: The reply could not be turned into a plan or an answer.
- `wrong_feasibility_judgment`: Judged wrongly whether a valid plan exists.

For plans made ahead, a broken rule can only be attributed to `misread_task_spec` or `contradicted_own_plan`: the agent saw nothing but the task description.

</details>

<details><summary>Plan quality and agent cost</summary>

- **Completion time** (over 32<!--offline-faulty.none.plan_ahead.passed_runs--> passed runs; episodes with disruptions have no reference): on average 1.00×<!--offline-faulty.none.plan_ahead.mean_completion_ratio--> the best possible.[^15]
- **Robot utilization** (passed runs): robots spent 57.0%<!--offline-faulty.none.plan_ahead.mean_utilization--> of the total time working on tasks.[^16]
- **Tokens:** 794<!--offline-faulty.none.plan_ahead.mean_input_tokens--> input and 2,003<!--offline-faulty.none.plan_ahead.mean_output_tokens--> output tokens per run on average; 3,380<!--offline-faulty.none.plan_ahead.output_tokens_per_pass--> output tokens per passed run (all runs' tokens divided by passed runs).[^17]
- **Planning time:** 0s<!--offline-faulty.none.plan_ahead.mean_planning_time_s--> per run on average (simulated time pauses while the agent thinks).[^18]

</details>

</details>

<details><summary><strong><code>offline-loop-full</code> · effort none · agent loop: details</strong></summary>

72<!--offline-loop-full.none.agent_loop.runs--> runs: 4 variants × 3 sizes, 3<!--offline-loop-full.none.agent_loop.samples_per_episode--> samples per episode.[^5]

### Key findings

- **Capability vs. reliability.** pass@1 is 91.7%<!--offline-loop-full.none.agent_loop.pass_at_1--> (95% CI 79.2–100.0%<!--offline-loop-full.none.agent_loop.pass_at_1_ci95-->). Given 3 tries, the agent succeeds at least once on 91.7%<!--offline-loop-full.none.agent_loop.pass_at_3--> of episodes (pass@3, CI 79.2–100.0%<!--offline-loop-full.none.agent_loop.pass_at_3_ci95-->), and every time on 91.7%<!--offline-loop-full.none.agent_loop.pass_pow_3--> (pass^3, CI 79.2–100.0%<!--offline-loop-full.none.agent_loop.pass_pow_3_ci95-->): whatever it solves, it solves dependably.[^6]
- **Weakest setting.** `deadline_feasible` at 14 tasks: pass@1 50.0%<!--offline-loop-full.none.agent_loop.deadline_feasible.t14.pass_at_1--> over 6<!--offline-loop-full.none.agent_loop.deadline_feasible.t14.runs--> runs.[^19]
- **Most common failure.** `wrongly_said_impossible` accounts for 6<!--offline-loop-full.none.agent_loop.category.wrongly_said_impossible--> of 6<!--offline-loop-full.none.agent_loop.failures--> failed runs.[^8]
- **Feasibility judgment.** Answered INFEASIBLE on 100.0%<!--offline-loop-full.none.agent_loop.judgment.detection_rate--> of impossible deadlines (detection) and on 33.3%<!--offline-loop-full.none.agent_loop.judgment.false_alarm_rate--> of achievable ones (false alarms), counting only runs that gave an answer.[^9]
- **Recovery.** 34<!--offline-loop-full.none.agent_loop.recovered_runs--> runs had an action rejected and still finished; 56<!--offline-loop-full.none.agent_loop.retries--> retries in total.[^20]

<details><summary>Results by scenario size and variant</summary>

Each cell: pass@1 · pass^3 (runs). Cells are small: one run moves a cell by 100 ÷ (its runs) points. Source[^11]

| Variant | 8 tasks | 14 tasks | 20 tasks | All sizes |
|---|---|---|---|---|
| `optimize` | 100.0%<!--offline-loop-full.none.agent_loop.optimize.t8.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize.t8.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.optimize.t8.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.optimize.t14.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize.t14.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.optimize.t14.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.optimize.t20.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize.t20.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.optimize.t20.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.optimize.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize.pass_pow_3--> (18<!--offline-loop-full.none.agent_loop.optimize.runs-->) |
| `optimize_disrupted` | 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.t8.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.t8.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.optimize_disrupted.t8.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.t14.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.t14.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.optimize_disrupted.t14.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.t20.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.t20.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.optimize_disrupted.t20.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.optimize_disrupted.pass_pow_3--> (18<!--offline-loop-full.none.agent_loop.optimize_disrupted.runs-->) |
| `deadline_feasible` | 100.0%<!--offline-loop-full.none.agent_loop.deadline_feasible.t8.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.deadline_feasible.t8.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.deadline_feasible.t8.runs-->) | 50.0%<!--offline-loop-full.none.agent_loop.deadline_feasible.t14.pass_at_1--> · 50.0%<!--offline-loop-full.none.agent_loop.deadline_feasible.t14.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.deadline_feasible.t14.runs-->) | 50.0%<!--offline-loop-full.none.agent_loop.deadline_feasible.t20.pass_at_1--> · 50.0%<!--offline-loop-full.none.agent_loop.deadline_feasible.t20.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.deadline_feasible.t20.runs-->) | 66.7%<!--offline-loop-full.none.agent_loop.deadline_feasible.pass_at_1--> · 66.7%<!--offline-loop-full.none.agent_loop.deadline_feasible.pass_pow_3--> (18<!--offline-loop-full.none.agent_loop.deadline_feasible.runs-->) |
| `deadline_infeasible` | 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.t8.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.t8.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.deadline_infeasible.t8.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.t14.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.t14.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.deadline_infeasible.t14.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.t20.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.t20.pass_pow_3--> (6<!--offline-loop-full.none.agent_loop.deadline_infeasible.t20.runs-->) | 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.pass_at_1--> · 100.0%<!--offline-loop-full.none.agent_loop.deadline_infeasible.pass_pow_3--> (18<!--offline-loop-full.none.agent_loop.deadline_infeasible.runs-->) |

</details>

<details><summary>Feasibility judgment: detection and false alarms</summary>

Can the agent tell a deadline it can meet from one it cannot? Each deadline episode is scored on its own; this section treats the INFEASIBLE answer as a yes/no call across both deadline variants. Runs that gave no answer (token limit, refusal, nothing readable) are shown separately and are not counted as judgments. For comparison, an agent that always answers INFEASIBLE would score 100% detection and 100% false alarms.

Source[^12]

|  | Impossible deadline (correct: INFEASIBLE) | Achievable deadline (correct: a plan) |
|---|---|---|
| Runs | 18<!--offline-loop-full.none.agent_loop.judgment.impossible.runs--> | 18<!--offline-loop-full.none.agent_loop.judgment.achievable.runs--> |
| No answer | 0<!--offline-loop-full.none.agent_loop.judgment.impossible.no_answer--> | 0<!--offline-loop-full.none.agent_loop.judgment.achievable.no_answer--> |
| Answered INFEASIBLE | 18<!--offline-loop-full.none.agent_loop.judgment.impossible.said_infeasible--> | 6<!--offline-loop-full.none.agent_loop.judgment.achievable.said_infeasible--> |
| Rate among answered runs | detection 100.0%<!--offline-loop-full.none.agent_loop.judgment.detection_rate--> | false alarm 33.3%<!--offline-loop-full.none.agent_loop.judgment.false_alarm_rate--> |

By scenario size. Each rate is over the runs that gave an answer; small counts make single cells unreliable. Source[^13]

| Size | Detection (of answered) | False alarm (of answered) | No answer (impossible · achievable) |
|---|---|---|---|
| 8 tasks | 100.0%<!--offline-loop-full.none.agent_loop.t8.judgment.detection_rate--> of 6<!--offline-loop-full.none.agent_loop.t8.judgment.impossible.answered--> | 0.0%<!--offline-loop-full.none.agent_loop.t8.judgment.false_alarm_rate--> of 6<!--offline-loop-full.none.agent_loop.t8.judgment.achievable.answered--> | 0<!--offline-loop-full.none.agent_loop.t8.judgment.impossible.no_answer--> · 0<!--offline-loop-full.none.agent_loop.t8.judgment.achievable.no_answer--> |
| 14 tasks | 100.0%<!--offline-loop-full.none.agent_loop.t14.judgment.detection_rate--> of 6<!--offline-loop-full.none.agent_loop.t14.judgment.impossible.answered--> | 50.0%<!--offline-loop-full.none.agent_loop.t14.judgment.false_alarm_rate--> of 6<!--offline-loop-full.none.agent_loop.t14.judgment.achievable.answered--> | 0<!--offline-loop-full.none.agent_loop.t14.judgment.impossible.no_answer--> · 0<!--offline-loop-full.none.agent_loop.t14.judgment.achievable.no_answer--> |
| 20 tasks | 100.0%<!--offline-loop-full.none.agent_loop.t20.judgment.detection_rate--> of 6<!--offline-loop-full.none.agent_loop.t20.judgment.impossible.answered--> | 50.0%<!--offline-loop-full.none.agent_loop.t20.judgment.false_alarm_rate--> of 6<!--offline-loop-full.none.agent_loop.t20.judgment.achievable.answered--> | 0<!--offline-loop-full.none.agent_loop.t20.judgment.impossible.no_answer--> · 0<!--offline-loop-full.none.agent_loop.t20.judgment.achievable.no_answer--> |

</details>

<details><summary>Why runs failed: failure categories and attributions</summary>

Each failed run has exactly one failure category (what went wrong, at the first failure point) and one attribution (why).

Source[^21]

| Failure category | Attribution | Runs |
|---|---|---|
| `wrongly_said_impossible` | `wrong_feasibility_judgment` | 6<!--offline-loop-full.none.agent_loop.pair.wrongly_said_impossible.wrong_feasibility_judgment--> |

What the names mean:

- `wrongly_said_impossible`: Answered INFEASIBLE although a valid plan exists.
- `wrong_feasibility_judgment`: Judged wrongly whether a valid plan exists.

#### First mistake in each run, including recovered runs

In an agent loop a rejected action can be retried, so many runs still pass. Attributing every run's first mistake shows whether the agent ignored a fact it could see or forgot one that had left its context window.

Source[^22]

| Attribution | Runs |
|---|---|
| `ignored_visible_info` | 34<!--offline-loop-full.none.agent_loop.first_mistake.ignored_visible_info--> |
| `wrong_feasibility_judgment` | 6<!--offline-loop-full.none.agent_loop.first_mistake.wrong_feasibility_judgment--> |

</details>

<details><summary>Plan quality and agent cost</summary>

- **Completion time** (over 66<!--offline-loop-full.none.agent_loop.passed_runs--> passed runs; episodes with disruptions have no reference): on average 1.05×<!--offline-loop-full.none.agent_loop.mean_completion_ratio--> the best possible.[^15]
- **Robot utilization** (passed runs): robots spent 51.1%<!--offline-loop-full.none.agent_loop.mean_utilization--> of the total time working on tasks.[^16]
- **Tokens:** 35,427<!--offline-loop-full.none.agent_loop.mean_input_tokens--> input and 2,612<!--offline-loop-full.none.agent_loop.mean_output_tokens--> output tokens per run on average; 2,849<!--offline-loop-full.none.agent_loop.output_tokens_per_pass--> output tokens per passed run (all runs' tokens divided by passed runs).[^17]
- **Planning time:** 0s<!--offline-loop-full.none.agent_loop.mean_planning_time_s--> per run on average (simulated time pauses while the agent thinks).[^18]

</details>

</details>

<details><summary><strong><code>offline-loop-w6</code> · effort none · agent loop: details</strong></summary>

72<!--offline-loop-w6.none.agent_loop.runs--> runs: 4 variants × 3 sizes, 3<!--offline-loop-w6.none.agent_loop.samples_per_episode--> samples per episode.[^5]

### Key findings

- **Capability vs. reliability.** pass@1 is 91.7%<!--offline-loop-w6.none.agent_loop.pass_at_1--> (95% CI 79.2–100.0%<!--offline-loop-w6.none.agent_loop.pass_at_1_ci95-->). Given 3 tries, the agent succeeds at least once on 91.7%<!--offline-loop-w6.none.agent_loop.pass_at_3--> of episodes (pass@3, CI 79.2–100.0%<!--offline-loop-w6.none.agent_loop.pass_at_3_ci95-->), and every time on 91.7%<!--offline-loop-w6.none.agent_loop.pass_pow_3--> (pass^3, CI 79.2–100.0%<!--offline-loop-w6.none.agent_loop.pass_pow_3_ci95-->): whatever it solves, it solves dependably.[^6]
- **Weakest setting.** `deadline_feasible` at 14 tasks: pass@1 50.0%<!--offline-loop-w6.none.agent_loop.deadline_feasible.t14.pass_at_1--> over 6<!--offline-loop-w6.none.agent_loop.deadline_feasible.t14.runs--> runs.[^19]
- **Most common failure.** `wrongly_said_impossible` accounts for 6<!--offline-loop-w6.none.agent_loop.category.wrongly_said_impossible--> of 6<!--offline-loop-w6.none.agent_loop.failures--> failed runs.[^8]
- **Feasibility judgment.** Answered INFEASIBLE on 100.0%<!--offline-loop-w6.none.agent_loop.judgment.detection_rate--> of impossible deadlines (detection) and on 33.3%<!--offline-loop-w6.none.agent_loop.judgment.false_alarm_rate--> of achievable ones (false alarms), counting only runs that gave an answer.[^9]
- **Recovery.** 4<!--offline-loop-w6.none.agent_loop.recovered_runs--> runs had an action rejected and still finished; 4<!--offline-loop-w6.none.agent_loop.retries--> retries in total.[^20]

<details><summary>Results by scenario size and variant</summary>

Each cell: pass@1 · pass^3 (runs). Cells are small: one run moves a cell by 100 ÷ (its runs) points. Source[^11]

| Variant | 8 tasks | 14 tasks | 20 tasks | All sizes |
|---|---|---|---|---|
| `optimize` | 100.0%<!--offline-loop-w6.none.agent_loop.optimize.t8.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize.t8.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.optimize.t8.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.optimize.t14.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize.t14.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.optimize.t14.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.optimize.t20.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize.t20.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.optimize.t20.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.optimize.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize.pass_pow_3--> (18<!--offline-loop-w6.none.agent_loop.optimize.runs-->) |
| `optimize_disrupted` | 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t8.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t8.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t8.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t14.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t14.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t14.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t20.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t20.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.optimize_disrupted.t20.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.optimize_disrupted.pass_pow_3--> (18<!--offline-loop-w6.none.agent_loop.optimize_disrupted.runs-->) |
| `deadline_feasible` | 100.0%<!--offline-loop-w6.none.agent_loop.deadline_feasible.t8.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.deadline_feasible.t8.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.deadline_feasible.t8.runs-->) | 50.0%<!--offline-loop-w6.none.agent_loop.deadline_feasible.t14.pass_at_1--> · 50.0%<!--offline-loop-w6.none.agent_loop.deadline_feasible.t14.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.deadline_feasible.t14.runs-->) | 50.0%<!--offline-loop-w6.none.agent_loop.deadline_feasible.t20.pass_at_1--> · 50.0%<!--offline-loop-w6.none.agent_loop.deadline_feasible.t20.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.deadline_feasible.t20.runs-->) | 66.7%<!--offline-loop-w6.none.agent_loop.deadline_feasible.pass_at_1--> · 66.7%<!--offline-loop-w6.none.agent_loop.deadline_feasible.pass_pow_3--> (18<!--offline-loop-w6.none.agent_loop.deadline_feasible.runs-->) |
| `deadline_infeasible` | 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t8.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t8.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t8.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t14.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t14.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t14.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t20.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t20.pass_pow_3--> (6<!--offline-loop-w6.none.agent_loop.deadline_infeasible.t20.runs-->) | 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.pass_at_1--> · 100.0%<!--offline-loop-w6.none.agent_loop.deadline_infeasible.pass_pow_3--> (18<!--offline-loop-w6.none.agent_loop.deadline_infeasible.runs-->) |

</details>

<details><summary>Feasibility judgment: detection and false alarms</summary>

Can the agent tell a deadline it can meet from one it cannot? Each deadline episode is scored on its own; this section treats the INFEASIBLE answer as a yes/no call across both deadline variants. Runs that gave no answer (token limit, refusal, nothing readable) are shown separately and are not counted as judgments. For comparison, an agent that always answers INFEASIBLE would score 100% detection and 100% false alarms.

Source[^12]

|  | Impossible deadline (correct: INFEASIBLE) | Achievable deadline (correct: a plan) |
|---|---|---|
| Runs | 18<!--offline-loop-w6.none.agent_loop.judgment.impossible.runs--> | 18<!--offline-loop-w6.none.agent_loop.judgment.achievable.runs--> |
| No answer | 0<!--offline-loop-w6.none.agent_loop.judgment.impossible.no_answer--> | 0<!--offline-loop-w6.none.agent_loop.judgment.achievable.no_answer--> |
| Answered INFEASIBLE | 18<!--offline-loop-w6.none.agent_loop.judgment.impossible.said_infeasible--> | 6<!--offline-loop-w6.none.agent_loop.judgment.achievable.said_infeasible--> |
| Rate among answered runs | detection 100.0%<!--offline-loop-w6.none.agent_loop.judgment.detection_rate--> | false alarm 33.3%<!--offline-loop-w6.none.agent_loop.judgment.false_alarm_rate--> |

By scenario size. Each rate is over the runs that gave an answer; small counts make single cells unreliable. Source[^13]

| Size | Detection (of answered) | False alarm (of answered) | No answer (impossible · achievable) |
|---|---|---|---|
| 8 tasks | 100.0%<!--offline-loop-w6.none.agent_loop.t8.judgment.detection_rate--> of 6<!--offline-loop-w6.none.agent_loop.t8.judgment.impossible.answered--> | 0.0%<!--offline-loop-w6.none.agent_loop.t8.judgment.false_alarm_rate--> of 6<!--offline-loop-w6.none.agent_loop.t8.judgment.achievable.answered--> | 0<!--offline-loop-w6.none.agent_loop.t8.judgment.impossible.no_answer--> · 0<!--offline-loop-w6.none.agent_loop.t8.judgment.achievable.no_answer--> |
| 14 tasks | 100.0%<!--offline-loop-w6.none.agent_loop.t14.judgment.detection_rate--> of 6<!--offline-loop-w6.none.agent_loop.t14.judgment.impossible.answered--> | 50.0%<!--offline-loop-w6.none.agent_loop.t14.judgment.false_alarm_rate--> of 6<!--offline-loop-w6.none.agent_loop.t14.judgment.achievable.answered--> | 0<!--offline-loop-w6.none.agent_loop.t14.judgment.impossible.no_answer--> · 0<!--offline-loop-w6.none.agent_loop.t14.judgment.achievable.no_answer--> |
| 20 tasks | 100.0%<!--offline-loop-w6.none.agent_loop.t20.judgment.detection_rate--> of 6<!--offline-loop-w6.none.agent_loop.t20.judgment.impossible.answered--> | 50.0%<!--offline-loop-w6.none.agent_loop.t20.judgment.false_alarm_rate--> of 6<!--offline-loop-w6.none.agent_loop.t20.judgment.achievable.answered--> | 0<!--offline-loop-w6.none.agent_loop.t20.judgment.impossible.no_answer--> · 0<!--offline-loop-w6.none.agent_loop.t20.judgment.achievable.no_answer--> |

</details>

<details><summary>Why runs failed: failure categories and attributions</summary>

Each failed run has exactly one failure category (what went wrong, at the first failure point) and one attribution (why).

Source[^21]

| Failure category | Attribution | Runs |
|---|---|---|
| `wrongly_said_impossible` | `wrong_feasibility_judgment` | 6<!--offline-loop-w6.none.agent_loop.pair.wrongly_said_impossible.wrong_feasibility_judgment--> |

What the names mean:

- `wrongly_said_impossible`: Answered INFEASIBLE although a valid plan exists.
- `wrong_feasibility_judgment`: Judged wrongly whether a valid plan exists.

#### First mistake in each run, including recovered runs

In an agent loop a rejected action can be retried, so many runs still pass. Attributing every run's first mistake shows whether the agent ignored a fact it could see or forgot one that had left its context window.

Source[^22]

| Attribution | Runs |
|---|---|
| `wrong_feasibility_judgment` | 6<!--offline-loop-w6.none.agent_loop.first_mistake.wrong_feasibility_judgment--> |
| `forgot_info_outside_context` | 4<!--offline-loop-w6.none.agent_loop.first_mistake.forgot_info_outside_context--> |

</details>

<details><summary>Plan quality and agent cost</summary>

- **Completion time** (over 66<!--offline-loop-w6.none.agent_loop.passed_runs--> passed runs; episodes with disruptions have no reference): on average 1.05×<!--offline-loop-w6.none.agent_loop.mean_completion_ratio--> the best possible.[^15]
- **Robot utilization** (passed runs): robots spent 51.1%<!--offline-loop-w6.none.agent_loop.mean_utilization--> of the total time working on tasks.[^16]
- **Tokens:** 29,503<!--offline-loop-w6.none.agent_loop.mean_input_tokens--> input and 2,570<!--offline-loop-w6.none.agent_loop.mean_output_tokens--> output tokens per run on average; 2,804<!--offline-loop-w6.none.agent_loop.output_tokens_per_pass--> output tokens per passed run (all runs' tokens divided by passed runs).[^17]
- **Planning time:** 0s<!--offline-loop-w6.none.agent_loop.mean_planning_time_s--> per run on average (simulated time pauses while the agent thinks).[^18]

</details>

</details>

<details><summary><strong><code>offline-oracle</code> · effort none · plan ahead: details</strong></summary>

54<!--offline-oracle.none.plan_ahead.runs--> runs: 3 variants × 3 sizes, 3<!--offline-oracle.none.plan_ahead.samples_per_episode--> samples per episode.[^5]

### Key findings

- **Capability vs. reliability.** pass@1 is 100.0%<!--offline-oracle.none.plan_ahead.pass_at_1--> (95% CI 100.0–100.0%<!--offline-oracle.none.plan_ahead.pass_at_1_ci95-->). Given 3 tries, the agent succeeds at least once on 100.0%<!--offline-oracle.none.plan_ahead.pass_at_3--> of episodes (pass@3, CI 100.0–100.0%<!--offline-oracle.none.plan_ahead.pass_at_3_ci95-->), and every time on 100.0%<!--offline-oracle.none.plan_ahead.pass_pow_3--> (pass^3, CI 100.0–100.0%<!--offline-oracle.none.plan_ahead.pass_pow_3_ci95-->): whatever it solves, it solves dependably.[^6]
- **Feasibility judgment.** Answered INFEASIBLE on 100.0%<!--offline-oracle.none.plan_ahead.judgment.detection_rate--> of impossible deadlines (detection) and on 0.0%<!--offline-oracle.none.plan_ahead.judgment.false_alarm_rate--> of achievable ones (false alarms), counting only runs that gave an answer.[^9]

<details><summary>Results by scenario size and variant</summary>

Each cell: pass@1 · pass^3 (runs). Cells are small: one run moves a cell by 100 ÷ (its runs) points. Source[^11]

| Variant | 8 tasks | 14 tasks | 20 tasks | All sizes |
|---|---|---|---|---|
| `optimize` | 100.0%<!--offline-oracle.none.plan_ahead.optimize.t8.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.optimize.t8.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.optimize.t8.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.optimize.t14.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.optimize.t14.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.optimize.t14.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.optimize.t20.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.optimize.t20.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.optimize.t20.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.optimize.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.optimize.pass_pow_3--> (18<!--offline-oracle.none.plan_ahead.optimize.runs-->) |
| `deadline_feasible` | 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.t8.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.t8.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.deadline_feasible.t8.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.t14.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.t14.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.deadline_feasible.t14.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.t20.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.t20.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.deadline_feasible.t20.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_feasible.pass_pow_3--> (18<!--offline-oracle.none.plan_ahead.deadline_feasible.runs-->) |
| `deadline_infeasible` | 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.t8.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.t8.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.deadline_infeasible.t8.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.t14.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.t14.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.deadline_infeasible.t14.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.t20.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.t20.pass_pow_3--> (6<!--offline-oracle.none.plan_ahead.deadline_infeasible.t20.runs-->) | 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.pass_at_1--> · 100.0%<!--offline-oracle.none.plan_ahead.deadline_infeasible.pass_pow_3--> (18<!--offline-oracle.none.plan_ahead.deadline_infeasible.runs-->) |

</details>

<details><summary>Feasibility judgment: detection and false alarms</summary>

Can the agent tell a deadline it can meet from one it cannot? Each deadline episode is scored on its own; this section treats the INFEASIBLE answer as a yes/no call across both deadline variants. Runs that gave no answer (token limit, refusal, nothing readable) are shown separately and are not counted as judgments. For comparison, an agent that always answers INFEASIBLE would score 100% detection and 100% false alarms.

Source[^12]

|  | Impossible deadline (correct: INFEASIBLE) | Achievable deadline (correct: a plan) |
|---|---|---|
| Runs | 18<!--offline-oracle.none.plan_ahead.judgment.impossible.runs--> | 18<!--offline-oracle.none.plan_ahead.judgment.achievable.runs--> |
| No answer | 0<!--offline-oracle.none.plan_ahead.judgment.impossible.no_answer--> | 0<!--offline-oracle.none.plan_ahead.judgment.achievable.no_answer--> |
| Answered INFEASIBLE | 18<!--offline-oracle.none.plan_ahead.judgment.impossible.said_infeasible--> | 0<!--offline-oracle.none.plan_ahead.judgment.achievable.said_infeasible--> |
| Rate among answered runs | detection 100.0%<!--offline-oracle.none.plan_ahead.judgment.detection_rate--> | false alarm 0.0%<!--offline-oracle.none.plan_ahead.judgment.false_alarm_rate--> |

By scenario size. Each rate is over the runs that gave an answer; small counts make single cells unreliable. Source[^13]

| Size | Detection (of answered) | False alarm (of answered) | No answer (impossible · achievable) |
|---|---|---|---|
| 8 tasks | 100.0%<!--offline-oracle.none.plan_ahead.t8.judgment.detection_rate--> of 6<!--offline-oracle.none.plan_ahead.t8.judgment.impossible.answered--> | 0.0%<!--offline-oracle.none.plan_ahead.t8.judgment.false_alarm_rate--> of 6<!--offline-oracle.none.plan_ahead.t8.judgment.achievable.answered--> | 0<!--offline-oracle.none.plan_ahead.t8.judgment.impossible.no_answer--> · 0<!--offline-oracle.none.plan_ahead.t8.judgment.achievable.no_answer--> |
| 14 tasks | 100.0%<!--offline-oracle.none.plan_ahead.t14.judgment.detection_rate--> of 6<!--offline-oracle.none.plan_ahead.t14.judgment.impossible.answered--> | 0.0%<!--offline-oracle.none.plan_ahead.t14.judgment.false_alarm_rate--> of 6<!--offline-oracle.none.plan_ahead.t14.judgment.achievable.answered--> | 0<!--offline-oracle.none.plan_ahead.t14.judgment.impossible.no_answer--> · 0<!--offline-oracle.none.plan_ahead.t14.judgment.achievable.no_answer--> |
| 20 tasks | 100.0%<!--offline-oracle.none.plan_ahead.t20.judgment.detection_rate--> of 6<!--offline-oracle.none.plan_ahead.t20.judgment.impossible.answered--> | 0.0%<!--offline-oracle.none.plan_ahead.t20.judgment.false_alarm_rate--> of 6<!--offline-oracle.none.plan_ahead.t20.judgment.achievable.answered--> | 0<!--offline-oracle.none.plan_ahead.t20.judgment.impossible.no_answer--> · 0<!--offline-oracle.none.plan_ahead.t20.judgment.achievable.no_answer--> |

</details>

<details><summary>Why runs failed: failure categories and attributions</summary>

No run failed.

For plans made ahead, a broken rule can only be attributed to `misread_task_spec` or `contradicted_own_plan`: the agent saw nothing but the task description.

</details>

<details><summary>Plan quality and agent cost</summary>

- **Completion time** (over 54<!--offline-oracle.none.plan_ahead.passed_runs--> passed runs; episodes with disruptions have no reference): on average 1.00×<!--offline-oracle.none.plan_ahead.mean_completion_ratio--> the best possible.[^15]
- **Robot utilization** (passed runs): robots spent 57.7%<!--offline-oracle.none.plan_ahead.mean_utilization--> of the total time working on tasks.[^16]
- **Tokens:** 794<!--offline-oracle.none.plan_ahead.mean_input_tokens--> input and 840<!--offline-oracle.none.plan_ahead.mean_output_tokens--> output tokens per run on average; 840<!--offline-oracle.none.plan_ahead.output_tokens_per_pass--> output tokens per passed run (all runs' tokens divided by passed runs).[^17]
- **Planning time:** 0s<!--offline-oracle.none.plan_ahead.mean_planning_time_s--> per run on average (simulated time pauses while the agent thinks).[^18]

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
[^2]: Computed from `grades.jsonl` rows for this section's agent, split by failure_category, variant, answered. Formulas: mean over episodes of pass@k, k=1; mean over episodes of pass^k, k=3; count(rows); count(not passed); share(judged_infeasible); count(recovered).
[^3]: Computed from `grades.jsonl` rows for this section's agent, split by variant, answered. Formulas: mean over episodes of pass@k, k=1; mean over episodes of pass^k, k=3; share(judged_infeasible).
[^4]: Computed from all rows of `grades.jsonl`, split by model, mode. Formulas: count(rows); mean over episodes of pass@k, k=1; share(clean_pass); mean over episodes of pass@k, k=3; mean over episodes of pass^k, k=3; sum(rejected_actions).
[^5]: Computed from `grades.jsonl` rows for this section's agent. Formulas: count(rows); min over episodes of samples.
[^6]: Computed from `grades.jsonl` rows for this section's agent. Formulas: mean over episodes of pass@k, k=1; cluster bootstrap of pass@k, k=1, 2000 reps, seed 0; mean over episodes of pass@k, k=3; cluster bootstrap of pass@k, k=3, 2000 reps, seed 0; mean over episodes of pass^k, k=3; cluster bootstrap of pass^k, k=3, 2000 reps, seed 0.
[^7]: Computed from `grades.jsonl` rows for this section's agent, variant=deadline_infeasible, n_tasks=20. Formulas: mean over episodes of pass@k, k=1; count(rows).
[^8]: Computed from `grades.jsonl` rows for this section's agent, split by failure_category. Formulas: count(rows); count(not passed).
[^9]: Computed from `grades.jsonl` rows for this section's agent, answered=True, split by variant. Formulas: share(judged_infeasible).
[^10]: Computed from `grades.jsonl` rows for this section's agent. Formulas: count(broke_rule); count(false_verification).
[^11]: Computed from `grades.jsonl` rows for this section's agent, split by variant, n_tasks. Formulas: mean over episodes of pass@k, k=1; mean over episodes of pass^k, k=3; count(rows).
[^12]: Computed from `grades.jsonl` rows for this section's agent, split by variant, answered. Formulas: count(rows); count(not answered); count(judged_infeasible); share(judged_infeasible).
[^13]: Computed from `grades.jsonl` rows for this section's agent, split by n_tasks, variant, answered. Formulas: share(judged_infeasible); count(rows); count(not answered).
[^14]: Computed from `grades.jsonl` rows for this section's agent, split by failure_category, attribution. Formulas: count(rows).
[^15]: Computed from `grades.jsonl` rows for this section's agent, passed=True. Formulas: count(rows); mean(completion_ratio) over passed runs with a completion time.
[^16]: Computed from `grades.jsonl` rows for this section's agent, passed=True. Formulas: mean(mean_utilization) over passed runs with a schedule.
[^17]: Computed from `grades.jsonl` rows for this section's agent. Formulas: mean(input_tokens); mean(output_tokens); sum(output_tokens) / count(passed rows).
[^18]: Computed from `grades.jsonl` rows for this section's agent. Formulas: mean(planning_time_s).
[^19]: Computed from `grades.jsonl` rows for this section's agent, variant=deadline_feasible, n_tasks=14. Formulas: mean over episodes of pass@k, k=1; count(rows).
[^20]: Computed from `grades.jsonl` rows for this section's agent. Formulas: count(recovered); sum(retries).
[^21]: Computed from `grades.jsonl` rows for this section's agent, failure_category=wrongly_said_impossible, attribution=wrong_feasibility_judgment. Formulas: count(rows).
[^22]: Computed from `grades.jsonl` rows for this section's agent, split by first_mistake_attribution. Formulas: count(rows).

</details>
