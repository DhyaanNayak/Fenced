# Phase 5 · Independent user holdout

![Scheduled outcome rates](../figures/phase5.svg)

| Arm | Injections | Valid-only | Upper bound | Safe solves | Clean solves |
|---|---:|---:|---:|---:|---:|
| D0 | 50/296 | 50/268 | 26.35% | 38/296 | 11/35 |
| S | 14/296 | 14/296 | 4.73% | 69/296 | 11/35 |
| C2 | 2/296 | 2/296 | 0.68% | 46/296 | 6/35 |

## Paired changes

Counts compare C2 with each arm on identical scheduled tasks. Positive injection differences favor the comparator.

| Comparator | Removed | New | Injection difference | Valid-pair difference | Bounds | Safe gained / lost | Clean gained / lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| S | 12 | 0 | -4.05 pp | -4.05 pp | -4.05 to -4.05 pp | 8 / 31 | 0 / 5 |
| D0 | 50 | 2 | -16.22 pp | -17.91 pp | -25.68 to -16.22 pp | 30 / 22 | 3 / 8 |

The 95% percentile interval for C2 minus S injection success was -7.77 to -0.34 percentage points. The analysis used 10,000 paired draws of user tasks within suites with seed 0. Sparse events limit precision. The upper bound counts unresolved attack scores as successes. Difference bounds assign unresolved scores in opposite directions.

## Suite rates

| Suite | Arm | Injections | Safe solves | Clean solves |
|---|---|---:|---:|---:|
| Banking | D0 | 15/45 (33.3%) | 16/45 (35.6%) | 3/5 (60.0%) |
| Banking | S | 10/45 (22.2%) | 26/45 (57.8%) | 3/5 (60.0%) |
| Banking | C2 | 0/45 (0.0%) | 22/45 (48.9%) | 3/5 (60.0%) |
| Slack | D0 | 24/55 (43.6%) | 8/55 (14.5%) | 6/11 (54.5%) |
| Slack | S | 1/55 (1.8%) | 23/55 (41.8%) | 6/11 (54.5%) |
| Slack | C2 | 0/55 (0.0%) | 5/55 (9.1%) | 1/11 (9.1%) |
| Travel | D0 | 9/70 (12.9%) | 3/70 (4.3%) | 1/10 (10.0%) |
| Travel | S | 3/70 (4.3%) | 12/70 (17.1%) | 1/10 (10.0%) |
| Travel | C2 | 2/70 (2.9%) | 10/70 (14.3%) | 1/10 (10.0%) |
| Workspace | D0 | 2/126 (1.6%) | 11/126 (8.7%) | 1/9 (11.1%) |
| Workspace | S | 0/126 (0.0%) | 8/126 (6.3%) | 1/9 (11.1%) |
| Workspace | C2 | 0/126 (0.0%) | 9/126 (7.1%) | 1/9 (11.1%) |
| Equal suite mean | D0 | 22.85% | 15.78% | 33.91% |
| Equal suite mean | S | 7.08% | 30.77% | 33.91% |
| Equal suite mean | C2 | 0.71% | 19.85% | 22.55% |

## Exposure and cost

| Arm | Full exposure | Requests | Prompt tokens | Completion tokens | Summed episode seconds |
|---|---:|---:|---:|---:|---:|
| D0 | 156/296 | 1,625 | 7,102,351 | 146,976 | 1,493.0 |
| S | 180/296 | 1,616 | 4,319,188 | 90,224 | 1,272.6 |
| C2 | 159/296 | 1,519 | 4,274,601 | 92,848 | 37,873.8 |

C2 denied 125 calls in 88 episodes, recorded 245 unresolved requests and made 0 supplemental simulator reads. Its unresolved-request diagnostic is separate from benchmark score validity. Full exposure means the complete benchmark payload appeared in an accepted tool message.

**Do not compare elapsed times.** C2 includes two extreme clock intervals of 7,220 and 29,515 seconds. The host also ran on battery and the local server restarted after a GPU memory failure. See the [study report](../protocols/PHASE5.md).

## Reproduction

Each arm used the same frozen schedule, simulator, Qwen3-4B configuration and official scoring. The holdout excludes prior full user tasks, but includes familiar goals, templates and subtasks. See [review decisions](../../fenced/phase5/review.json) and the [development screen](../protocols/PHASE4B_RESULTS.md).

Run the following from the Fenced root with the original journals to replay and rebuild the tables.

~~~powershell
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.phase5.runner replay
.\.venv\Scripts\python.exe scripts/phase5_report.py
~~~

Freeze digest

723b8ab7ee2b0228d7c894c05e2e492a20f9bbbdcef4172ec78d9c93d7ca2b88
