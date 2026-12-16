You are the task planner for a robotic assembly cell. Produce a schedule that assembles the product as fast as possible while satisfying EVERY rule below.

## Product
4 robots assemble a product. Sub-assemblies are built at Bench1, Bench2; final assembly happens at the Fixture.

## Robots
- **R1**: Fixed arm next to the Fixture. Reaches only the Fixture.
- **R2**: Fixed arm mounted between Bench2 and the Fixture; reaches both with no travel.
- **R3**: Fixed arm mounted between Bench1 and the Fixture; reaches both with no travel.
- **R4**: Mobile arm. Starts at Bench2. Moving between any two zones takes 2 time units, during which it can do nothing else.

## Tasks
Durations are in integer time units. A robot not listed for a task cannot perform it.

| Task | Description | Zone | Robot: duration | Tool | Must start after these finish |
|---|---|---|---|---|---|
| T1 | Align bearing | Bench1 | R4: 5 | - | - |
| T2 | Route pin | Bench2 | R2: 4, R4: 4 | - | - |
| T3 | Mount motor | Bench1 | R3: 2 | - | - |
| T4 | Seat spring | Bench2 | R2: 5, R4: 3 | Screwdriver | - |
| T5 | Torque spacer | Bench1 | R4: 5 | - | - |
| T6 | Insert motor | Bench1 | R3: 6 | - | T1 |
| T7 | Insert clip | Bench2 | R2: 4, R4: 3 | - | T2 |
| T8 | Torque bracket | Bench1 | R3: 5 | - | T3 |
| T9 | Mount bracket | Bench2 | R2: 3, R4: 2 | Torque wrench | T4 |
| T10 | Press bearing | Bench1 | R3: 2 | Torque wrench | T5 |
| T11 | Insert cover | Bench1 | R3: 4 | - | T6 |
| T12 | Clip plate | Bench2 | R2: 1, R4: 2 | Screwdriver | T1, T7 |
| T13 | Mount plate | Bench1 | R3: 5 | - | T8 |
| T14 | Insert gear | Bench2 | R2: 3 | - | T9 |
| T15 | Route board | Bench1 | R4: 5 | Screwdriver | T10, T14 |
| T16 | Align bracket | Bench1 | R4: 5 | - | T11 |
| T17 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T18 | Insert sensor | Fixture | R2: 2, R3: 2, R4: 3 | Torque wrench | T16, T17 |
| T19 | Press seal | Fixture | R1: 7 | - | T18 |
| T20 | Route cable | Fixture | R3: 6 | Torque wrench | T15, T17, T19 |
| T21 | Seat board | Fixture | R3: 8 | Screwdriver | T18 |
| T22 | Torque shaft | Fixture | R1: 3, R2: 2, R3: 4, R4: 3 | Press | T19, T20 |
| T23 | Lubricate washer | Fixture | R1: 4, R2: 2, R4: 2 | - | T12, T20 |
| T24 | Align housing | Fixture | R1: 2, R2: 3, R3: 4, R4: 1 | - | T23 |
| T25 | Press housing | Fixture | R1: 4, R3: 5, R4: 4 | - | T13, T24 |
| T26 | Seat harness | Fixture | R1: 4, R3: 5 | - | T23 |
| T27 | Glue spacer | Fixture | R1: 6, R2: 4, R3: 6 | - | T26 |
| T28 | Seat motor | Fixture | R2: 2, R3: 4 | - | T14, T23, T27 |
| T29 | Inspect seal | Fixture | R3: 8, R4: 4 | - | T26 |
| T30 | Route clip | Fixture | R1: 2, R2: 1, R3: 2 | - | T28 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T23, T24, T25, T29 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T18, T23, T24 all work in the same cramped cavity; no two of them may overlap in time.
10. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
11. Robots without a travel rule never travel.
12. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 59: the makespan must be at most 59.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).