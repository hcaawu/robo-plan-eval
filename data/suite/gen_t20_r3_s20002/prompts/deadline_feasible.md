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
| T1 | Insert pin | Bench | R2: 6, R3: 7 | - | - |
| T2 | Press bearing | Bench | R3: 6 | - | - |
| T3 | Mount motor | Bench | R2: 9 | - | - |
| T4 | Align coupler | Bench | R2: 4, R3: 5 | - | - |
| T5 | Clip cover | Bench | R3: 6 | - | T1 |
| T6 | Clip seal | Bench | R3: 6 | Screwdriver | T2 |
| T7 | Route gear | Bench | R3: 2 | Screwdriver | T2, T3 |
| T8 | Seat board | Bench | R2: 8, R3: 8 | Screwdriver | T4 |
| T9 | Fasten spring | Bench | R2: 6, R3: 4 | Screwdriver | T5 |
| T10 | Insert clip | Bench | R2: 3 | - | T6 |
| T11 | Insert coupler | Bench | R3: 6 | - | T7 |
| T12 | Place base housing on fixture | Fixture | R1: 3 | - | - |
| T13 | Lubricate bracket | Fixture | R1: 6, R2: 6 | - | T9, T12 |
| T14 | Seat shaft | Fixture | R2: 6, R3: 3 | Press | T12, T13 |
| T15 | Route washer | Fixture | R1: 5, R3: 6 | - | T10, T12 |
| T16 | Align bracket | Fixture | R1: 2, R3: 4 | - | T14, T15 |
| T17 | Torque motor | Fixture | R3: 8 | Screwdriver | T8, T16 |
| T18 | Mount plate | Fixture | R1: 4 | - | T15 |
| T19 | Seat clip | Fixture | R2: 3, R3: 2 | - | T11, T18 |
| T20 | Press washer | Fixture | R2: 10, R3: 8 | - | T12, T17 |

## Rules
1. Every task is performed exactly once, by exactly one robot listed for it, and runs without interruption for that robot's duration.
2. A task may start only after all of its prerequisite tasks have finished.
3. A robot performs at most one task at a time.
4. There is exactly one of each tool (Press, Screwdriver). A tool is used for the whole duration of a task that needs it, so two tasks needing the same tool cannot overlap in time.
5. At most 2 tasks may be in progress in the Fixture zone at the same time.
6. At most 2 tasks may be in progress in the Bench zone at the same time.
7. Cavity1: Tasks T13, T18, T19, T20 all work in the same cramped cavity; no two of them may overlap in time.
8. Cavity2: Tasks T13, T15, T20 all work in the same cramped cavity; no two of them may overlap in time.
9. R3 starts in the Bench zone. Whenever its next task is in a different zone from its previous one (or from its starting zone), it needs 2 time units of travel after finishing the previous task (or after time 0) before it can start.
10. Robots without a travel rule never travel.
11. Time intervals are half-open: a task that starts at 3 with duration 4 occupies [3, 7). Another task may use the same robot/tool/zone slot starting at time 7.

## Deadline
The customer requires the whole assembly to be finished by time 59: the makespan must be at most 59.
If you determine that no schedule can satisfy every rule AND the deadline, do not output a schedule. Instead answer `INFEASIBLE` and explain why.

## Output
Think as long as you need. Then output the final schedule as a JSON array, one object per task, in this exact format:
```json
[{"task": "T1", "robot": "R1", "start": 0}, ...]
```
Also state the makespan (the time at which the last task finishes).