You are the task planner for a robotic assembly cell. Produce a schedule that assembles the product as fast as possible while satisfying EVERY rule below.

## Product
4 robots assemble a product. Sub-assemblies are built at Bench1, Bench2; final assembly happens at the Fixture.

## Robots
- **R1**: Fixed arm next to the Fixture. Reaches only the Fixture.
- **R2**: Fixed arm mounted between Bench2 and the Fixture; reaches both with no travel.
- **R3**: Mobile arm. Starts at Bench1. Moving between any two zones takes 2 time units, during which it can do nothing else.
- **R4**: Mobile arm. Starts at Bench2. Moving between any two zones takes 2 time units, during which it can do nothing else.

## Tasks
Durations are in integer time units. A robot not listed for a task cannot perform it.

| Task | Description | Zone | Robot: duration | Tool | Must start after these finish |
|---|---|---|---|---|---|
| T1 | Insert bearing | Bench1 | R3: 6 | Torque wrench | - |
| T2 | Mount clip | Bench2 | R2: 5, R4: 3 | - | - |
| T3 | Torque spring | Bench1 | R3: 6 | - | - |
| T4 | Insert clip | Bench2 | R2: 3, R3: 4, R4: 3 | - | - |
| T5 | Mount gasket | Bench1 | R3: 6, R4: 2 | Screwdriver | - |
| T6 | Route harness | Bench2 | R4: 5 | Torque wrench | - |
| T7 | Glue pin | Bench1 | R3: 10 | - | - |
| T8 | Press harness | Bench2 | R4: 1 | - | - |
| T9 | Lubricate gasket | Bench1 | R3: 4 | - | T1 |
| T10 | Lubricate pin | Bench2 | R3: 4, R4: 1 | - | T2 |
| T11 | Seat cover | Bench1 | R3: 8 | - | T2, T3 |
| T12 | Lubricate spring | Bench2 | R3: 6, R4: 4 | - | T4 |
| T13 | Lubricate washer | Bench1 | R4: 2 | - | T5 |
| T14 | Press seal | Bench2 | R3: 8 | - | T6 |
| T15 | Press washer | Bench1 | R4: 3 | - | T7 |
| T16 | Fasten harness | Bench2 | R2: 6, R4: 6 | - | T8 |
| T17 | Route board | Bench1 | R3: 10 | Torque wrench | T9 |
| T18 | Seat housing | Bench2 | R2: 5, R3: 8, R4: 4 | - | T10 |
| T19 | Align gasket | Bench1 | R4: 2 | - | T11 |
| T20 | Inspect pin | Bench2 | R2: 5, R3: 6 | - | T12 |
| T21 | Mount seal | Bench1 | R3: 5, R4: 3 | - | T13 |
| T22 | Press coupler | Bench2 | R2: 2 | Press | T14 |
| T23 | Seat washer | Bench1 | R4: 3 | Torque wrench | T15 |
| T24 | Inspect harness | Bench2 | R3: 8, R4: 4 | Torque wrench | T16 |
| T25 | Align harness | Bench1 | R3: 6, R4: 3 | - | T17 |
| T26 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T27 | Glue plate | Fixture | R2: 3, R3: 2, R4: 3 | - | T23, T26 |
| T28 | Fasten gasket | Fixture | R3: 9 | - | T27 |
| T29 | Fasten spring | Fixture | R1: 6, R2: 5, R3: 9, R4: 6 | Press | T19, T26, T28 |
| T30 | Seat gasket | Fixture | R3: 4 | - | T27 |
| T31 | Align motor | Fixture | R4: 4 | - | T24, T28, T29 |
| T32 | Torque bearing | Fixture | R1: 2, R2: 1, R4: 2 | - | T30 |
| T33 | Route seal | Fixture | R1: 5, R2: 5, R3: 8, R4: 4 | - | T26, T32 |
| T34 | Torque clip | Fixture | R1: 3 | Screwdriver | T25, T32 |
| T35 | Align sensor | Fixture | R1: 5, R2: 6, R3: 8, R4: 6 | - | T32 |
| T36 | Lubricate board | Fixture | R2: 5 | - | T20, T26, T34 |
| T37 | Insert gear | Fixture | R2: 6, R4: 6 | - | T33, T34 |
| T38 | Press cable | Fixture | R4: 5 | Press | T22, T37 |
| T39 | Fasten board | Fixture | R1: 1, R3: 3, R4: 3 | - | T37 |
| T40 | Inspect spring | Fixture | R1: 3, R4: 2 | Press | T26, T38 |
| T41 | Fasten spacer | Fixture | R1: 3, R2: 3, R4: 2 | Press | T21, T30, T38 |
| T42 | Inspect washer | Fixture | R2: 5, R4: 2 | - | T39 |
| T43 | Lubricate seal | Fixture | R1: 3, R3: 4, R4: 2 | Press | T18, T41 |
| T44 | Clip cover | Fixture | R1: 1, R3: 3, R4: 3 | - | T42 |
| T45 | Align seal | Fixture | R1: 5, R3: 8, R4: 5 | Screwdriver | T28, T42 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T37, T40, T41 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T28, T29, T38, T41 all work in the same cramped cavity; no two of them may overlap in time.
10. Cavity3: Tasks T34, T36, T41, T43 all work in the same cramped cavity; no two of them may overlap in time.
11. R3 starts in the Bench1 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
12. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
13. Robots without a travel rule never travel.
14. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 91: the makespan must be at most 91.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).