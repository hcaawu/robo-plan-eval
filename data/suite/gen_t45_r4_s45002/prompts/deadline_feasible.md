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
| T1 | Seat harness | Bench1 | R3: 1 | - | - |
| T2 | Lubricate coupler | Bench2 | R3: 3, R4: 3 | - | - |
| T3 | Glue sensor | Bench1 | R4: 6 | - | - |
| T4 | Press clip | Bench2 | R2: 9, R3: 5, R4: 6 | - | - |
| T5 | Fasten motor | Bench1 | R4: 4 | - | - |
| T6 | Glue coupler | Bench2 | R2: 4 | - | - |
| T7 | Clip coupler | Bench1 | R3: 2 | Screwdriver | - |
| T8 | Route harness | Bench2 | R2: 3, R3: 2, R4: 1 | Torque wrench | - |
| T9 | Seat sensor | Bench1 | R3: 3 | - | T1 |
| T10 | Seat gasket | Bench2 | R2: 9, R4: 6 | - | T2 |
| T11 | Glue washer | Bench1 | R4: 2 | - | T3 |
| T12 | Route gear | Bench2 | R3: 3 | - | T3, T4 |
| T13 | Glue bracket | Bench1 | R4: 2 | Torque wrench | T5 |
| T14 | Align bracket | Bench2 | R2: 3, R4: 2 | - | T5, T6 |
| T15 | Seat bearing | Bench1 | R4: 3 | Screwdriver | T7 |
| T16 | Mount bracket | Bench2 | R3: 6 | - | T8 |
| T17 | Lubricate bracket | Bench1 | R3: 5, R4: 7 | - | T9 |
| T18 | Lubricate board | Bench2 | R3: 1 | - | T10 |
| T19 | Route gasket | Bench1 | R3: 4 | Screwdriver | T11 |
| T20 | Insert washer | Bench2 | R3: 5, R4: 6 | Torque wrench | T12 |
| T21 | Clip gear | Bench1 | R4: 6 | Press | T13 |
| T22 | Inspect housing | Bench2 | R3: 2, R4: 3 | - | T14 |
| T23 | Mount washer | Bench1 | R3: 5 | - | T15 |
| T24 | Align coupler | Bench2 | R2: 8, R3: 4, R4: 6 | Torque wrench | T16 |
| T25 | Inspect motor | Bench1 | R4: 4 | - | T17 |
| T26 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T27 | Align washer | Fixture | R1: 5, R2: 6, R3: 4, R4: 6 | Screwdriver | T24, T26 |
| T28 | Torque washer | Fixture | R1: 6, R2: 8, R3: 3 | Torque wrench | T27 |
| T29 | Align bearing | Fixture | R1: 4, R2: 6 | - | T18, T27 |
| T30 | Lubricate motor | Fixture | R1: 4, R2: 8, R3: 4, R4: 4 | - | T27, T28 |
| T31 | Lubricate spacer | Fixture | R4: 3 | Press | T19, T29 |
| T32 | Seat seal | Fixture | R1: 4, R3: 3, R4: 4 | Press | T29 |
| T33 | Seat plate | Fixture | R1: 1 | - | T30 |
| T34 | Fasten gear | Fixture | R3: 5 | - | T20, T30, T32 |
| T35 | Inspect coupler | Fixture | R1: 4, R3: 2, R4: 3 | - | T30, T34 |
| T36 | Fasten plate | Fixture | R1: 3, R3: 4 | - | T25, T33 |
| T37 | Route housing | Fixture | R3: 4 | - | T35 |
| T38 | Torque bearing | Fixture | R4: 5 | Press | T23, T33, T35 |
| T39 | Route washer | Fixture | R1: 4, R2: 8, R3: 5, R4: 6 | - | T29, T36 |
| T40 | Torque harness | Fixture | R1: 3, R4: 3 | - | T38 |
| T41 | Press seal | Fixture | R2: 6, R3: 5 | - | T21, T39 |
| T42 | Align harness | Fixture | R1: 5 | Torque wrench | T28, T40 |
| T43 | Glue gasket | Fixture | R4: 2 | - | T22, T33, T40 |
| T44 | Torque board | Fixture | R3: 1 | Screwdriver | T41 |
| T45 | Route cable | Fixture | R3: 6 | Press | T43 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T28, T34, T38 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T27, T40, T43 all work in the same cramped cavity; no two of them may overlap in time.
10. Cavity3: Tasks T27, T42, T43 all work in the same cramped cavity; no two of them may overlap in time.
11. R3 starts in the Bench1 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
12. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
13. Robots without a travel rule never travel.
14. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 71: the makespan must be at most 71.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).