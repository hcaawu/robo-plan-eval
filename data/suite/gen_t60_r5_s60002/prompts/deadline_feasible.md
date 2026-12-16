You are the task planner for a robotic assembly cell. Produce a schedule that assembles the product as fast as possible while satisfying EVERY rule below.

## Product
5 robots assemble a product. Sub-assemblies are built at Bench1, Bench2; final assembly happens at the Fixture.

## Robots
- **R1**: Fixed arm next to the Fixture. Reaches only the Fixture.
- **R2**: Fixed arm mounted between Bench2 and the Fixture; reaches both with no travel.
- **R3**: Fixed arm mounted between Bench1 and the Fixture; reaches both with no travel.
- **R4**: Mobile arm. Starts at Bench2. Moving between any two zones takes 2 time units, during which it can do nothing else.
- **R5**: Mobile arm. Starts at Bench1. Moving between any two zones takes 2 time units, during which it can do nothing else.

## Tasks
Durations are in integer time units. A robot not listed for a task cannot perform it.

| Task | Description | Zone | Robot: duration | Tool | Must start after these finish |
|---|---|---|---|---|---|
| T1 | Align board | Bench1 | R3: 7, R4: 4, R5: 6 | Press | - |
| T2 | Inspect coupler | Bench2 | R4: 4 | Screwdriver | - |
| T3 | Torque plate | Bench1 | R3: 8, R5: 9 | - | - |
| T4 | Insert sensor | Bench2 | R4: 3, R5: 2 | - | - |
| T5 | Press shaft | Bench1 | R3: 6 | - | - |
| T6 | Inspect board | Bench2 | R4: 3, R5: 3 | Torque wrench | - |
| T7 | Route washer | Bench1 | R3: 6, R4: 4, R5: 6 | Screwdriver | - |
| T8 | Torque spacer | Bench2 | R2: 1, R4: 2, R5: 4 | - | - |
| T9 | Glue clip | Bench1 | R4: 5 | Press | - |
| T10 | Glue shaft | Bench2 | R2: 2, R5: 2 | Torque wrench | - |
| T11 | Press sensor | Bench1 | R4: 3 | - | - |
| T12 | Align housing | Bench1 | R3: 6 | Press | T1 |
| T13 | Press gasket | Bench2 | R4: 4, R5: 6 | - | T2 |
| T14 | Fasten gear | Bench1 | R4: 4, R5: 8 | - | T3 |
| T15 | Lubricate bracket | Bench2 | R5: 6 | Screwdriver | T4 |
| T16 | Inspect plate | Bench1 | R4: 3 | - | T5 |
| T17 | Glue cover | Bench2 | R2: 4, R5: 8 | - | T6, T16 |
| T18 | Glue gear | Bench1 | R4: 6 | - | T7 |
| T19 | Insert bearing | Bench2 | R2: 3, R4: 3, R5: 3 | - | T8 |
| T20 | Torque seal | Bench1 | R4: 3 | - | T8, T9 |
| T21 | Glue washer | Bench2 | R2: 3, R4: 6, R5: 6 | - | T10 |
| T22 | Seat shaft | Bench1 | R3: 4 | - | T11 |
| T23 | Mount bearing | Bench1 | R4: 3 | - | T12 |
| T24 | Align bracket | Bench2 | R2: 3 | - | T13 |
| T25 | Clip coupler | Bench1 | R3: 9, R4: 6, R5: 9 | - | T14 |
| T26 | Route harness | Bench2 | R2: 2 | - | T14, T15 |
| T27 | Glue bearing | Bench1 | R3: 4, R5: 2 | Press | T16 |
| T28 | Press gear | Bench2 | R2: 1 | Screwdriver | T16, T17 |
| T29 | Mount cable | Bench1 | R3: 10, R4: 7 | - | T18 |
| T30 | Clip sensor | Bench2 | R2: 3, R4: 3 | Torque wrench | T19 |
| T31 | Mount seal | Bench1 | R3: 6, R4: 6 | Torque wrench | T20, T30 |
| T32 | Route coupler | Bench2 | R5: 6 | - | T21 |
| T33 | Insert spring | Bench1 | R3: 2 | Torque wrench | T21, T22 |
| T34 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T35 | Torque motor | Fixture | R2: 1, R4: 4, R5: 4 | - | T33, T34 |
| T36 | Clip pin | Fixture | R3: 5 | - | T34 |
| T37 | Route housing | Fixture | R3: 3, R4: 3 | Press | T27, T35 |
| T38 | Fasten spring | Fixture | R2: 2, R3: 4 | - | T37 |
| T39 | Fasten gasket | Fixture | R4: 5, R5: 8 | - | T32, T38 |
| T40 | Insert coupler | Fixture | R1: 5, R2: 4, R3: 8, R4: 6 | Press | T39 |
| T41 | Mount gasket | Fixture | R1: 7, R3: 8 | - | T38 |
| T42 | Lubricate washer | Fixture | R2: 4, R3: 7, R4: 3, R5: 6 | Torque wrench | T25, T39 |
| T43 | Inspect cover | Fixture | R1: 8, R4: 6, R5: 8 | - | T40 |
| T44 | Clip cable | Fixture | R1: 4, R2: 1, R4: 4 | - | T29, T42 |
| T45 | Align shaft | Fixture | R3: 9, R5: 8 | Screwdriver | T35, T44 |
| T46 | Route spacer | Fixture | R1: 4, R2: 2, R3: 4, R5: 4 | - | T24, T38, T43 |
| T47 | Fasten seal | Fixture | R1: 6, R2: 5, R4: 6, R5: 10 | Torque wrench | T45 |
| T48 | Press pin | Fixture | R1: 4, R5: 5 | - | T47 |
| T49 | Lubricate clip | Fixture | R2: 4, R4: 5 | Torque wrench | T31, T48 |
| T50 | Lubricate harness | Fixture | R1: 4, R2: 2, R4: 4 | - | T41, T48 |
| T51 | Insert housing | Fixture | R1: 2, R2: 1, R3: 3 | - | T30, T38, T49 |
| T52 | Seat motor | Fixture | R1: 8, R5: 10 | - | T51 |
| T53 | Fasten cover | Fixture | R1: 5, R3: 4, R5: 6 | - | T26, T37, T52 |
| T54 | Inspect spacer | Fixture | R1: 3, R5: 4 | - | T53 |
| T55 | Seat plate | Fixture | R2: 6 | Torque wrench | T52 |
| T56 | Align spacer | Fixture | R1: 3, R4: 3 | - | T28, T53, T55 |
| T57 | Mount bracket | Fixture | R2: 2, R3: 4 | Screwdriver | T54 |
| T58 | Glue harness | Fixture | R1: 7, R2: 4, R3: 8, R5: 8 | Press | T23, T42, T57 |
| T59 | Fasten plate | Fixture | R2: 4, R4: 5 | - | T57 |
| T60 | Lubricate spring | Fixture | R1: 2, R2: 2, R3: 3, R5: 2 | Torque wrench | T57 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T35, T54, T55 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T37, T45, T58 all work in the same cramped cavity; no two of them may overlap in time.
10. Cavity3: Tasks T46, T47, T58 all work in the same cramped cavity; no two of them may overlap in time.
11. Cavity4: Tasks T36, T55, T56 all work in the same cramped cavity; no two of them may overlap in time.
12. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
13. R5 starts in the Bench1 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
14. Robots without a travel rule never travel.
15. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 93: the makespan must be at most 93.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).