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
| T1 | Route cover | Bench1 | R4: 6, R5: 8 | - | - |
| T2 | Press spacer | Bench2 | R4: 4 | - | - |
| T3 | Glue coupler | Bench1 | R4: 3 | - | - |
| T4 | Seat motor | Bench2 | R2: 5, R5: 6 | Torque wrench | - |
| T5 | Mount motor | Bench1 | R3: 4, R4: 3, R5: 5 | - | - |
| T6 | Clip bearing | Bench2 | R5: 5 | - | - |
| T7 | Route sensor | Bench1 | R5: 6 | Torque wrench | - |
| T8 | Glue gear | Bench2 | R2: 4 | - | - |
| T9 | Align spring | Bench1 | R5: 6 | Screwdriver | - |
| T10 | Fasten spring | Bench2 | R4: 4, R5: 3 | Press | - |
| T11 | Align board | Bench1 | R3: 5, R4: 5 | - | - |
| T12 | Route spacer | Bench1 | R3: 5 | - | T1 |
| T13 | Glue cable | Bench2 | R2: 6, R4: 5 | - | T1, T2 |
| T14 | Clip seal | Bench1 | R5: 5 | Torque wrench | T3, T13 |
| T15 | Press spring | Bench2 | R4: 5, R5: 8 | - | T4 |
| T16 | Lubricate washer | Bench1 | R3: 5, R5: 5 | - | T5 |
| T17 | Route motor | Bench2 | R2: 2, R5: 2 | - | T6, T16 |
| T18 | Torque board | Bench1 | R3: 5 | Press | T6, T7 |
| T19 | Inspect harness | Bench2 | R4: 2, R5: 4 | Press | T8 |
| T20 | Mount spacer | Bench1 | R3: 6, R5: 8 | - | T9 |
| T21 | Insert gasket | Bench2 | R2: 5, R5: 5 | - | T10 |
| T22 | Seat board | Bench1 | R4: 6 | - | T11 |
| T23 | Mount washer | Bench1 | R3: 3, R4: 2, R5: 3 | - | T12 |
| T24 | Torque spring | Bench2 | R5: 6 | - | T1, T13 |
| T25 | Lubricate pin | Bench1 | R3: 5, R5: 6 | - | T14 |
| T26 | Glue cover | Bench2 | R2: 5 | - | T14, T15 |
| T27 | Mount bracket | Bench1 | R3: 3, R4: 3, R5: 5 | - | T4, T16 |
| T28 | Route gear | Bench2 | R2: 3 | - | T5, T17 |
| T29 | Route board | Bench1 | R3: 3, R4: 2, R5: 5 | - | T18, T28 |
| T30 | Insert gear | Bench2 | R4: 1, R5: 2 | Screwdriver | T19 |
| T31 | Fasten shaft | Bench1 | R4: 4, R5: 5 | - | T20 |
| T32 | Inspect sensor | Bench2 | R4: 4 | - | T21, T31 |
| T33 | Fasten bearing | Bench1 | R5: 3 | - | T22 |
| T34 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T35 | Mount shaft | Fixture | R1: 9, R2: 7, R3: 6, R4: 7, R5: 8 | - | T33, T34 |
| T36 | Lubricate plate | Fixture | R2: 7, R4: 6, R5: 8 | - | T35 |
| T37 | Glue bearing | Fixture | R1: 6, R2: 4, R4: 3, R5: 5 | Screwdriver | T30, T34 |
| T38 | Insert clip | Fixture | R1: 6, R3: 4, R4: 4, R5: 6 | - | T35, T36 |
| T39 | Press board | Fixture | R1: 9, R2: 7, R3: 6, R4: 5, R5: 6 | - | T27, T36, T37 |
| T40 | Align seal | Fixture | R1: 5, R2: 3, R4: 5, R5: 4 | Press | T37 |
| T41 | Clip harness | Fixture | R2: 2 | - | T39 |
| T42 | Press gasket | Fixture | R1: 2, R2: 3, R3: 2, R4: 2, R5: 4 | - | T29, T40 |
| T43 | Torque bracket | Fixture | R1: 9 | Torque wrench | T41 |
| T44 | Glue board | Fixture | R4: 6, R5: 6 | - | T28, T43 |
| T45 | Align bracket | Fixture | R2: 3, R3: 3, R4: 3 | Screwdriver | T44 |
| T46 | Align sensor | Fixture | R1: 2, R2: 3, R5: 2 | Screwdriver | T25, T43 |
| T47 | Lubricate shaft | Fixture | R1: 3, R4: 1, R5: 2 | - | T44, T45 |
| T48 | Route cable | Fixture | R1: 6, R5: 6 | Screwdriver | T47 |
| T49 | Press pin | Fixture | R1: 10, R2: 7, R4: 6, R5: 8 | Screwdriver | T31, T46 |
| T50 | Lubricate housing | Fixture | R1: 2, R2: 2, R3: 2, R4: 2 | - | T47 |
| T51 | Clip spring | Fixture | R2: 1, R5: 2 | - | T24, T44, T48 |
| T52 | Lubricate cover | Fixture | R2: 4, R3: 4, R4: 5, R5: 6 | Screwdriver | T51 |
| T53 | Insert pin | Fixture | R4: 2 | - | T32, T51 |
| T54 | Fasten sensor | Fixture | R1: 7, R2: 4, R3: 4, R5: 6 | - | T51, T52 |
| T55 | Seat bracket | Fixture | R1: 6, R4: 3, R5: 5 | - | T53 |
| T56 | Fasten clip | Fixture | R2: 4, R3: 4, R4: 5, R5: 4 | Screwdriver | T23, T54 |
| T57 | Route shaft | Fixture | R1: 3, R3: 3, R4: 2, R5: 2 | - | T56 |
| T58 | Seat clip | Fixture | R1: 9, R2: 5, R3: 6, R4: 6 | - | T26, T55 |
| T59 | Route pin | Fixture | R1: 8 | - | T56 |
| T60 | Seat cable | Fixture | R1: 4, R2: 4, R3: 4, R4: 3 | - | T46, T57 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T37, T53, T55 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T39, T44, T53 all work in the same cramped cavity; no two of them may overlap in time.
10. Cavity3: Tasks T40, T41, T49, T58 all work in the same cramped cavity; no two of them may overlap in time.
11. Cavity4: Tasks T46, T48, T59, T60 all work in the same cramped cavity; no two of them may overlap in time.
12. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
13. R5 starts in the Bench1 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
14. Robots without a travel rule never travel.
15. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 91: the makespan must be at most 91.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).