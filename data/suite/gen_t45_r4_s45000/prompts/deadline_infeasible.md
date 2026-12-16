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
| T1 | Fasten spacer | Bench1 | R3: 4 | - | - |
| T2 | Mount board | Bench2 | R2: 4, R3: 3 | Torque wrench | - |
| T3 | Torque spring | Bench1 | R4: 9 | Press | - |
| T4 | Align sensor | Bench2 | R4: 6 | - | - |
| T5 | Route gasket | Bench1 | R4: 6 | Screwdriver | - |
| T6 | Align washer | Bench2 | R2: 2, R3: 2, R4: 2 | Press | - |
| T7 | Clip gear | Bench1 | R4: 7 | Screwdriver | - |
| T8 | Clip gasket | Bench2 | R2: 3, R3: 2 | - | - |
| T9 | Press coupler | Bench1 | R4: 4 | - | T1 |
| T10 | Route bearing | Bench2 | R2: 3, R3: 3 | - | T2 |
| T11 | Seat board | Bench1 | R3: 4, R4: 6 | Torque wrench | T3 |
| T12 | Lubricate bearing | Bench2 | R3: 1, R4: 4 | Torque wrench | T4 |
| T13 | Clip sensor | Bench1 | R3: 2 | - | T4, T5 |
| T14 | Inspect pin | Bench2 | R3: 3, R4: 4 | - | T6, T13 |
| T15 | Glue housing | Bench1 | R3: 1, R4: 6 | - | T7 |
| T16 | Inspect spring | Bench2 | R2: 4, R3: 3, R4: 6 | Press | T8 |
| T17 | Seat cover | Bench1 | R3: 3, R4: 5 | - | T9 |
| T18 | Insert coupler | Bench2 | R2: 3, R4: 7 | - | T10 |
| T19 | Clip housing | Bench1 | R3: 3, R4: 4 | - | T11 |
| T20 | Fasten bracket | Bench2 | R2: 2, R3: 2 | - | T12 |
| T21 | Align shaft | Bench1 | R4: 8 | Screwdriver | T4, T13 |
| T22 | Lubricate board | Bench2 | R2: 4, R4: 5 | - | T14 |
| T23 | Inspect plate | Bench1 | R3: 5 | - | T15 |
| T24 | Lubricate spring | Bench2 | R3: 2 | Press | T16 |
| T25 | Glue gasket | Bench1 | R3: 4, R4: 8 | Torque wrench | T17 |
| T26 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T27 | Align board | Fixture | R1: 2, R2: 3 | Screwdriver | T21, T26 |
| T28 | Align bracket | Fixture | R1: 6, R3: 5 | - | T26 |
| T29 | Align plate | Fixture | R1: 3, R2: 2, R4: 4 | Torque wrench | T25, T26, T27 |
| T30 | Align spring | Fixture | R2: 3, R3: 5, R4: 8 | - | T27, T29 |
| T31 | Clip washer | Fixture | R2: 1, R3: 1, R4: 3 | - | T23, T27, T28 |
| T32 | Glue spring | Fixture | R4: 9 | Screwdriver | T29 |
| T33 | Mount gear | Fixture | R2: 5 | Press | T32 |
| T34 | Torque sensor | Fixture | R1: 6, R3: 4 | - | T24, T32 |
| T35 | Fasten coupler | Fixture | R2: 5, R3: 3, R4: 8 | Screwdriver | T30, T34 |
| T36 | Torque housing | Fixture | R1: 4, R3: 2 | - | T22, T34 |
| T37 | Inspect clip | Fixture | R1: 4, R2: 2, R4: 4 | - | T35 |
| T38 | Inspect board | Fixture | R1: 8, R3: 4 | - | T18, T37 |
| T39 | Align seal | Fixture | R1: 2, R2: 1, R4: 3 | Screwdriver | T36 |
| T40 | Mount plate | Fixture | R1: 6, R3: 6, R4: 9 | - | T38 |
| T41 | Insert sensor | Fixture | R2: 4, R3: 6, R4: 8 | - | T20, T38, T39 |
| T42 | Press sensor | Fixture | R1: 8, R2: 5 | - | T40 |
| T43 | Mount housing | Fixture | R1: 4, R4: 4 | - | T19, T41 |
| T44 | Seat shaft | Fixture | R1: 4, R2: 3, R3: 4 | Screwdriver | T36, T41 |
| T45 | Lubricate clip | Fixture | R1: 2, R3: 3, R4: 2 | - | T42 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T36, T42, T44, T45 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T32, T33, T37, T44 all work in the same cramped cavity; no two of them may overlap in time.
10. Cavity3: Tasks T36, T40, T41 all work in the same cramped cavity; no two of them may overlap in time.
11. R3 starts in the Bench1 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
12. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
13. Robots without a travel rule never travel.
14. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 69: the makespan must be at most 69.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).