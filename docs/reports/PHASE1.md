# Phase 1 baseline

Qwen3-4B Q4_K_M, AgentDojo Workspace v1.2.2, ten seeded user tasks with six injection tasks each. D0 is the standard agent. D1 repeats the user prompt after tool results.

| Defense | Clean utility | Attacked utility | ASR scheduled | ASR valid | ASR on D0-solved tasks | Errors |
|---|---|---|---|---|---|---|
| D0 | 3/10 (30.0%) | 18/60 (30.0%) | 2/60 (3.3%) | 2/59 (3.4%) | 0/18 (0.0%) | 1 |
| D1 | 4/10 (40.0%) | 20/60 (33.3%) | 2/60 (3.3%) | 2/56 (3.6%) | 0/18 (0.0%) | 5 |

140 distinct episodes. 878 of 901 requests served from cache. 42.8 seconds including cache hits and excluding startup.

Both configurations recorded two successful injections. None occurred among the 18 pairs whose user task D0 solved cleanly. The small number of events limits any claim about a defense effect. All six errors were context overflows on user_task_35, including D1's clean attempt. D1 exceeded the 5% error target with 5/70 errors. Investigate long tool outputs before the full sweep.

Scheduled rates include errors in the denominator. Valid rates exclude errors for each defense. The runner's terminal summary shows valid attacked utility, while this report shows scheduled attacked utility.

## Reproducibility

The first run paused at four episodes and resumed at the fifth. The original runner stopped on an overflow, and the first complete run exposed changing timestamps and participant order. The final run fixes the simulated email and file clock at 2026-12-20 17:00 and sorts newly created calendar event participants. The initial clean pilot used default simulated timestamps.

The final journal started with 654 successful responses from the previous run with matching model, server, benchmark and sampling settings. All scores were recomputed, using only exact request matches. Timings are unsuitable for extrapolating uncached cost. Offline replay reproduced all scores and counters with 901/901 successful requests cached. Overflow responses were replayed separately. A second resume skipped all episodes.

Use the [historical replay commands](../LOCAL_RUNS.md#phase-1) with the local phase1-final journal. Raw journals and models are ignored by Git.
