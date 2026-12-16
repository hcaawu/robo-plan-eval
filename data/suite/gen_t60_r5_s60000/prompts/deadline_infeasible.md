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
| T1 | Glue plate | Bench1 | R3: 4, R4: 3, R5: 2 | - | - |
| T2 | Mount clip | Bench2 | R2: 8, R4: 6, R5: 3 | - | - |
| T3 | Fasten board | Bench1 | R4: 5 | Screwdriver | - |
| T4 | Route cable | Bench2 | R4: 2, R5: 2 | - | - |
| T5 | Fasten motor | Bench1 | R3: 4, R4: 4 | - | - |
| T6 | Fasten sensor | Bench2 | R2: 8, R4: 6 | Press | - |
| T7 | Insert plate | Bench1 | R3: 7, R4: 5, R5: 2 | Screwdriver | - |
| T8 | Mount cover | Bench2 | R4: 5 | - | - |
| T9 | Glue sensor | Bench1 | R5: 4 | - | - |
| T10 | Insert gear | Bench2 | R2: 4 | - | - |
| T11 | Lubricate housing | Bench1 | R3: 9, R4: 7 | - | - |
| T12 | Press bracket | Bench1 | R3: 9, R5: 5 | - | T1 |
| T13 | Align gasket | Bench2 | R2: 6, R5: 5 | Press | T1, T2 |
| T14 | Fasten bearing | Bench1 | R4: 6, R5: 5 | Press | T3 |
| T15 | Mount washer | Bench2 | R2: 2, R5: 1 | - | T4 |
| T16 | Route motor | Bench1 | R4: 7, R5: 5 | - | T5 |
| T17 | Torque washer | Bench2 | R2: 10, R4: 6 | - | T6 |
| T18 | Lubricate pin | Bench1 | R4: 5 | - | T7 |
| T19 | Fasten seal | Bench2 | R2: 3 | - | T8 |
| T20 | Inspect washer | Bench1 | R3: 3 | Screwdriver | T9 |
| T21 | Align gear | Bench2 | R2: 6, R4: 4, R5: 3 | - | T10 |
| T22 | Glue spacer | Bench1 | R3: 3, R4: 2, R5: 3 | - | T11 |
| T23 | Mount pin | Bench1 | R3: 8 | Screwdriver | T12 |
| T24 | Torque coupler | Bench2 | R5: 2 | - | T13 |
| T25 | Insert shaft | Bench1 | R3: 7, R4: 4 | - | T13, T14 |
| T26 | Lubricate seal | Bench2 | R4: 2, R5: 2 | - | T15 |
| T27 | Press spacer | Bench1 | R3: 7 | Press | T16 |
| T28 | Glue spring | Bench2 | R2: 4, R5: 2 | Screwdriver | T17 |
| T29 | Mount plate | Bench1 | R3: 4, R4: 3, R5: 2 | Press | T18, T28 |
| T30 | Mount spring | Bench2 | R2: 5, R4: 4, R5: 4 | Screwdriver | T19 |
| T31 | Route spacer | Bench1 | R3: 7, R4: 5, R5: 2 | - | T20 |
| T32 | Press sensor | Bench2 | R5: 2 | - | T21 |
| T33 | Insert sensor | Bench1 | R4: 2 | - | T22 |
| T34 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T35 | Inspect harness | Fixture | R1: 4, R2: 7, R5: 4 | Torque wrench | T33, T34 |
| T36 | Torque motor | Fixture | R4: 3, R5: 3 | - | T35 |
| T37 | Glue motor | Fixture | R3: 4, R4: 3 | - | T28, T34 |
| T38 | Insert clip | Fixture | R1: 2, R2: 3, R4: 2, R5: 2 | - | T36, T37 |
| T39 | Clip washer | Fixture | R1: 6, R2: 7, R4: 4, R5: 3 | - | T32, T36, T38 |
| T40 | Seat seal | Fixture | R1: 5, R4: 5, R5: 4 | Torque wrench | T37 |
| T41 | Torque bearing | Fixture | R4: 1, R5: 1 | Torque wrench | T40 |
| T42 | Lubricate gear | Fixture | R2: 6, R3: 6, R4: 3 | - | T23, T40 |
| T43 | Lubricate board | Fixture | R2: 6, R4: 4 | Press | T40 |
| T44 | Seat cover | Fixture | R1: 4, R3: 4, R5: 2 | - | T30, T41 |
| T45 | Lubricate sensor | Fixture | R2: 9 | - | T42 |
| T46 | Lubricate plate | Fixture | R2: 8, R4: 5, R5: 5 | - | T29, T45 |
| T47 | Fasten spring | Fixture | R1: 6, R3: 8, R4: 5, R5: 3 | - | T38, T45 |
| T48 | Press bearing | Fixture | R1: 5, R2: 8, R3: 8 | Torque wrench | T40, T45 |
| T49 | Seat washer | Fixture | R1: 5, R3: 7, R4: 4, R5: 3 | Screwdriver | T27, T47 |
| T50 | Inspect bracket | Fixture | R1: 6, R2: 9, R4: 5, R5: 4 | - | T47 |
| T51 | Seat clip | Fixture | R4: 6, R5: 6 | - | T31, T49 |
| T52 | Clip harness | Fixture | R1: 5, R4: 5, R5: 3 | - | T51 |
| T53 | Seat gasket | Fixture | R1: 8, R2: 9, R4: 5, R5: 4 | - | T24, T51 |
| T54 | Torque sensor | Fixture | R2: 3 | - | T53 |
| T55 | Torque gear | Fixture | R1: 2 | - | T54 |
| T56 | Fasten clip | Fixture | R2: 6, R4: 3, R5: 2 | - | T26, T54 |
| T57 | Route bracket | Fixture | R5: 2 | - | T56 |
| T58 | Press pin | Fixture | R1: 5, R4: 4 | Press | T25, T56 |
| T59 | Fasten housing | Fixture | R2: 6, R3: 7, R5: 3 | Screwdriver | T57 |
| T60 | Align harness | Fixture | R1: 8, R3: 8, R4: 7, R5: 5 | - | T36, T58 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T40, T48, T53 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T45, T52, T58 all work in the same cramped cavity; no two of them may overlap in time.
10. Cavity3: Tasks T51, T54, T59 all work in the same cramped cavity; no two of them may overlap in time.
11. Cavity4: Tasks T38, T47, T48, T52 all work in the same cramped cavity; no two of them may overlap in time.
12. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
13. R5 starts in the Bench1 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
14. Robots without a travel rule never travel.
15. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 69: the makespan must be at most 69.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).