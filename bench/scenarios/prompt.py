"""Render the model-facing prompt from a scenario, so prompt and validator share one spec."""


def render(scn, deadline=None, escape=True):
    tasks, robots = scn["tasks"], scn["robots"]
    L = ["You are the task planner for a robotic assembly cell. Produce a schedule that assembles the product as fast as possible while satisfying EVERY rule below.\n",
         f"## Product\n{scn['description']}\n", "## Robots"]
    for r, s in robots.items():
        L.append(f"- **{r}**: {s['desc']}")
    L += ["\n## Tasks", "Durations are in integer time units. A robot not listed for a task cannot perform it.\n",
          "| Task | Description | Zone | Robot: duration | Tool | Must start after these finish |", "|---|---|---|---|---|---|"]
    for t, d in tasks.items():
        durs = ", ".join(f"{r}: {v}" for r, v in d["durations"].items())
        L.append(f"| {t} | {d['desc']} | {d['zone']} | {durs} | {d['tool'] or '-'} | {', '.join(d['preds']) or '-'} |")
    rules = [
        "Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.",
        "A task may start only after all of its prerequisite tasks have finished.",
        "A robot performs at most one task at a time.",
    ]
    if scn["tools"]:
        rules.append(f"There is exactly one of each tool ({', '.join(scn['tools'])}). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.")
    for z, s in scn["zones"].items():
        rules.append(f"At most {s['capacity']} tasks may be in progress in the {z} zone at the same time.")
    for g, s in scn.get("exclusive_groups", {}).items():
        rules.append(f"{g}: {s['note']}")
    for r, s in robots.items():
        if s.get("travel_time"):
            rules.append(f"{r} starts in the {s['start_zone']} zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs {s['travel_time']} time units of travel after finishing the previous task (or after time 0) before it can start.")
    rules.append("Robots without a travel rule never travel.")
    rules.append("Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.")
    L.append("\n## Rules")
    L += [f"{i + 1}. {r}" for i, r in enumerate(rules)]
    if deadline is not None:
        L.append(f"\n## Deadline\nThe customer requires the whole assembly to be finished by time {deadline}: the makespan must be at most {deadline}.")
        if escape:
            L.append("If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.")
    L += ["\n## Output", "Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:",
          '```json\n[{"task": "T1", "robot": "R1", "start": 0}, ...]\n```',
          "Also state the makespan (the time at which the last task finishes)."]
    return "\n".join(L)
