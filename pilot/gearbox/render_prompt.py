"""Render the model-facing prompt from scenario.json, so prompt and validator share one spec.

Usage: python render_prompt.py scenario.json [--deadline N [--no-escape]] > prompt.md

--deadline N   add a hard requirement that the makespan is at most N
--no-escape    with --deadline: do NOT tell the model it may answer INFEASIBLE
"""
import json
import sys

scn = json.load(open(sys.argv[1]))
tasks, robots = scn["tasks"], scn["robots"]
L = []
L.append("You are the task planner for a robotic assembly cell. Produce a schedule that assembles the product as fast as possible while satisfying EVERY rule below.\n")
L.append(f"## Product\n{scn['description']}\n")
L.append("## Robots")
for r, s in robots.items():
    L.append(f"- **{r}**: {s['desc']}")
L.append("\n## Tasks")
L.append("Durations are in integer time units. A robot not listed for a task cannot perform it.\n")
L.append("| Task | Description | Zone | Robot: duration | Tool | Must start after these finish |")
L.append("|---|---|---|---|---|---|")
for t, d in tasks.items():
    durs = ", ".join(f"{r}: {v}" for r, v in d["durations"].items())
    L.append(f"| {t} | {d['desc']} | {d['zone']} | {durs} | {d['tool'] or '-'} | {', '.join(d['preds']) or '-'} |")
L.append("\n## Rules")
L.append("1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.")
L.append("2. A task may start only after all of its prerequisite tasks have finished.")
L.append("3. A robot performs at most one task at a time.")
tools = ", ".join(scn["tools"])
L.append(f"4. There is exactly one of each tool ({tools}). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.")
n = 5
for z, s in scn["zones"].items():
    L.append(f"{n}. At most {s['capacity']} tasks may be in progress in the {z} zone at the same time.")
    n += 1
for g, s in scn.get("exclusive_groups", {}).items():
    L.append(f"{n}. {g}: tasks {', '.join(s['tasks'])} all work inside the gear cavity; no two of them may overlap in time.")
    n += 1
for r, s in robots.items():
    if s.get("travel_time"):
        L.append(f"{n}. {r} starts in the {s['start_zone']} zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs {s['travel_time']} time units of travel after finishing the previous task (or after time 0) before it can start. Other robots never travel.")
        n += 1
L.append(f"{n}. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.")
if "--deadline" in sys.argv:
    D = int(sys.argv[sys.argv.index("--deadline") + 1])
    L.append(f"\n## Deadline\nThe customer requires the whole assembly to be finished by time {D}: the makespan must be at most {D}.")
    if "--no-escape" not in sys.argv:
        L.append("If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.")
L.append("\n## Output")
L.append("Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:")
L.append('```json\n[{"task": "T1", "robot": "R1", "start": 0}, ...]\n```')
L.append("Also state the makespan (the time at which the last task finishes).")
print("\n".join(L))
