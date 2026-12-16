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
| T1 | Torque housing | Bench | R2: 2, R3: 2 | - | - |
| T2 | Press plate | Bench | R2: 5, R3: 8 | Press | - |
| T3 | Clip board | Bench | R3: 8 | - | - |
| T4 | Insert coupler | Bench | R3: 2 | - | - |
| T5 | Glue housing | Bench | R2: 6 | Press | T1 |
| T6 | Lubricate spring | Bench | R2: 5 | Press | T2 |
| T7 | Press gasket | Bench | R2: 4, R3: 5 | - | T3 |
| T8 | Inspect housing | Bench | R3: 4 | - | T4 |
| T9 | Seat board | Bench | R2: 5 | - | T5 |
| T10 | Inspect plate | Bench | R2: 4 | Press | T6 |
| T11 | Inspect gasket | Bench | R2: 2 | - | T7 |
| T12 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T13 | Align gasket | Fixture | R1: 2, R2: 2, R3: 4 | - | T8, T12 |
| T14 | Lubricate motor | Fixture | R2: 7 | Screwdriver | T12 |
| T15 | Press harness | Fixture | R1: 4 | Screwdriver | T10, T13, T14 |
| T16 | Align spring | Fixture | R2: 4 | Screwdriver | T13, T14 |
| T17 | Seat cover | Fixture | R1: 3 | Press | T11, T14 |
| T18 | Inspect coupler | Fixture | R2: 4 | - | T17 |
| T19 | Fasten sensor | Fixture | R2: 5, R3: 6 | - | T9, T16, T17 |
| T20 | Lubricate spacer | Fixture | R1: 5, R3: 6 | - | T13, T17 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench zone at the same time.
7. Cavity1: Tasks T16, T18, T20 all work in the same cramped cavity; no two of them may overlap in time.
8. Cavity2: Tasks T13, T16, T18, T20 all work in the same cramped cavity; no two of them may overlap in time.
9. R3 starts in the Bench zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
10. Robots without a travel rule never travel.
11. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 46: the makespan must be at most 46.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).