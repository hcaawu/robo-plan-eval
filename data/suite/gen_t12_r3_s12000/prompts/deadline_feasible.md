You are the task planner for a robotic assembly cell. Produce a schedule that assembles the product as fast as possible while satisfying EVERY rule below.

## Product
3 robots assemble a product. Sub-assemblies are built at Bench; final assembly happens at the Fixture.

## Robots
- **R1**: Fixed arm next to the Fixture. Reaches only the Fixture.
- **R2**: Fixed arm mounted between Bench and the Fixture; reaches both with no travel.
- **R3**: Mobile arm. Starts at Bench. Moving between any two zones takes 2 time units, during which it can do nothing else.

## Tasks
Durations are in integer time units. A robot not listed for a task cannot perform it.

| Task | Description | Zone | Robot: duration | Tool | Must start after these finish |
|---|---|---|---|---|---|
| T1 | Seat bracket | Bench | R3: 5 | - | - |
| T2 | Clip sensor | Bench | R2: 7, R3: 8 | - | - |
| T3 | Press cable | Bench | R3: 5 | - | T1 |
| T4 | Clip bearing | Bench | R2: 3 | - | T1, T2 |
| T5 | Press gasket | Bench | R3: 4 | Screwdriver | T3 |
| T6 | Inspect bearing | Bench | R2: 2, R3: 2 | - | T4 |
| T7 | Press spring | Bench | R2: 6, R3: 8 | - | T5 |
| T8 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T9 | Clip gasket | Fixture | R1: 3, R3: 4 | - | T6, T8 |
| T10 | Press cover | Fixture | R3: 6 | - | T9 |
| T11 | Seat cable | Fixture | R3: 6 | - | T7, T10 |
| T12 | Press motor | Fixture | R1: 2, R2: 3, R3: 4 | Screwdriver | T9 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench zone at the same time.
7. Cavity1: Tasks T9, T10, T11, T12 all work in the same cramped cavity; no two of them may overlap in time.
8. R3 starts in the Bench zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
9. Robots without a travel rule never travel.
10. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 32: the makespan must be at most 32.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).