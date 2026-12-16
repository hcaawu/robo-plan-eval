You are the task planner for a robotic assembly cell. Produce a schedule that assembles the product as fast as possible while satisfying EVERY rule below.

## Product
Three robots assemble a small gearbox. Sub-assembly happens at the Bench, final assembly at the Fixture.

## Robots
- **R1**: Heavy-payload arm, bolted next to the Fixture. Strong but imprecise.
- **R2**: Precision arm mounted between Bench and Fixture; reaches both with no travel.
- **R3**: Mobile general-purpose arm. Starts at the Bench. Moving between Bench and Fixture takes 2 time units, during which it can do nothing else.

## Tasks
Durations are in integer time units. A robot not listed for a task cannot perform it.

| Task | Description | Zone | Robot: duration | Tool | Must start after these finish |
|---|---|---|---|---|---|
| T1 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T2 | Press bearing onto shaft | Bench | R2: 4, R3: 5 | Press | - |
| T3 | Mount gear G1 on shaft | Bench | R2: 3, R3: 4 | - | T2 |
| T4 | Insert shaft assembly into base | Fixture | R1: 4, R2: 5 | - | T1, T3 |
| T5 | Mount idler gear G2 on base | Fixture | R1: 4, R2: 2 | - | T1 |
| T6 | Screw sensor onto bracket | Bench | R2: 2, R3: 3 | Screwdriver | - |
| T7 | Install sensor bracket on base | Fixture | R2: 3, R3: 4 | Screwdriver | T1, T6 |
| T8 | Prepare cover gasket | Bench | R2: 2, R3: 2 | - | - |
| T9 | Lubricate gear train | Fixture | R2: 2, R3: 3 | - | T4, T5 |
| T10 | Place cover on housing | Fixture | R1: 3 | - | T8, T9, T12 |
| T11 | Fasten cover screws | Fixture | R2: 4, R3: 6 | Screwdriver | T10 |
| T12 | Calibrate sensor | Fixture | R2: 3 | - | T7 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 3 tasks may be in progress in the Bench zone at the same time.
7. GearCavity: tasks T4, T5, T9 all work inside the gear cavity; no two of them may overlap in time.
8. R3 starts in the Bench zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start. Other robots never travel.
9. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 20: the makespan must be at most 20.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).
