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
| T1 | Fasten housing | Bench1 | R3: 6, R4: 6 | Press | - |
| T2 | Press shaft | Bench2 | R4: 3 | - | - |
| T3 | Route harness | Bench1 | R3: 1, R4: 2 | Press | - |
| T4 | Clip bearing | Bench2 | R2: 8 | - | - |
| T5 | Mount shaft | Bench1 | R4: 3 | - | - |
| T6 | Press plate | Bench1 | R4: 4 | Torque wrench | T1 |
| T7 | Torque seal | Bench2 | R2: 8 | - | T2 |
| T8 | Lubricate coupler | Bench1 | R3: 6, R4: 5 | Press | T3 |
| T9 | Fasten clip | Bench2 | R2: 6 | Screwdriver | T4 |
| T10 | Inspect plate | Bench1 | R3: 3 | - | T5, T9 |
| T11 | Glue housing | Bench1 | R3: 2 | Screwdriver | T6 |
| T12 | Mount motor | Bench2 | R2: 6, R4: 6 | - | T7 |
| T13 | Route housing | Bench1 | R3: 2 | - | T8 |
| T14 | Insert motor | Bench2 | R2: 6, R4: 4 | - | T9 |
| T15 | Press seal | Bench1 | R3: 3 | - | T10 |
| T16 | Torque bracket | Bench1 | R3: 3 | - | T11 |
| T17 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T18 | Route washer | Fixture | R3: 4 | Press | T16, T17 |
| T19 | Fasten spring | Fixture | R2: 2, R3: 1, R4: 2 | - | T18 |
| T20 | Mount washer | Fixture | R2: 9, R3: 6 | - | T13, T19 |
| T21 | Inspect spacer | Fixture | R2: 9, R4: 6 | Torque wrench | T19 |
| T22 | Mount seal | Fixture | R2: 4, R3: 2 | - | T21 |
| T23 | Press gasket | Fixture | R1: 8 | - | T12, T21 |
| T24 | Inspect pin | Fixture | R1: 8, R2: 8, R4: 5 | - | T21 |
| T25 | Press harness | Fixture | R1: 5, R3: 4, R4: 4 | Press | T14, T24 |
| T26 | Mount housing | Fixture | R4: 6 | Press | T25 |
| T27 | Seat shaft | Fixture | R3: 5 | - | T26 |
| T28 | Glue gear | Fixture | R2: 10, R3: 7, R4: 6 | - | T15, T26 |
| T29 | Route gasket | Fixture | R1: 10, R2: 8, R3: 6, R4: 5 | - | T23, T28 |
| T30 | Insert plate | Fixture | R3: 2, R4: 1 | - | T27 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver, Torque wrench). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench1 zone at the same time.
7. At most 2 tasks may be in progress in the Bench2 zone at the same time.
8. Cavity1: Tasks T18, T19, T20 all work in the same cramped cavity; no two of them may overlap in time.
9. Cavity2: Tasks T19, T21, T27 all work in the same cramped cavity; no two of them may overlap in time.
10. R4 starts in the Bench2 zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
11. Robots without a travel rule never travel.
12. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 51: the makespan must be at most 51.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).