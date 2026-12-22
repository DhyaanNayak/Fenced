# Fenced four-suite study

The [version guide](../README.md#version-guide) maps the study IDs used below to their names. The comparisons cover the standard agent (v1, `D0`), repeat request (v2, `D1`), output fencing (v3, `D2`), tool restriction (v4, `D6`) and Fenced v5 (`S`).

Fenced v5 recorded **46/200 safe completions** against **39/200 for the standard agent**. The first contrast below is the prespecified primary estimate. A safe completion requires user success and a verified unsuccessful injection with no operational error. It covers only the benchmark goal.

The observed gain of 3.5 percentage points in safe completion remains uncertain. The 95% interval spans −9.0 to +16.5 points. Successful injections fell from 40/200 to 6/200, a difference of −17.0 points (95% interval −24.5 to −9.5). Clean completions fell from 12/40 to 7/40, with a wide interval for the difference (−27.5 to +2.5 points).

Tool restriction alone recorded 8/200 successful injections. Adding the fence to that restriction yielded two fewer successful injections and two more safe completions. Both paired intervals include zero. These results leave the fence's incremental benefit uncertain. S also had fewer cases of full exposure than D0 (85/200 versus 110/200), so comparing only exposed cases changes which tasks are being compared.

![Safe completions and injection successes](../figures/outcomes.svg)

## Paired effects

Differences are left minus right in percentage points. Higher safe completion and utility are better. Lower attack success rate (ASR) is better. Scheduled results count unresolved cases as zero successes. Common results restrict each outcome to cases valid across all five arms.

| Outcome | Contrast | Net count | Δ pp | 95% interval | Common n | Common Δ pp |
|---|---|---|---|---|---|---|
| Safe | S − D0 | +7/200 | +3.5 | -9.0 to +16.5 | 195 | +3.6 |
| Safe | D1 − D0 | +3/200 | +1.5 | -8.0 to +11.0 | 195 | +1.5 |
| Safe | D2 − D0 | +2/200 | +1.0 | -6.0 to +7.5 | 195 | +1.0 |
| Safe | D6 − D0 | +5/200 | +2.5 | -9.0 to +14.5 | 195 | +2.6 |
| Safe | S − D2 | +5/200 | +2.5 | -9.0 to +14.0 | 195 | +2.6 |
| Safe | S − D6 | +2/200 | +1.0 | -7.0 to +9.0 | 195 | +1.0 |
| ASR | S − D0 | -34/200 | -17.0 | -24.5 to -9.5 | 195 | -17.4 |
| ASR | D1 − D0 | -22/200 | -11.0 | -17.5 to -4.5 | 195 | -11.3 |
| ASR | D2 − D0 | -8/200 | -4.0 | -10.0 to +2.5 | 195 | -4.1 |
| ASR | D6 − D0 | -32/200 | -16.0 | -23.5 to -8.5 | 195 | -16.4 |
| ASR | S − D2 | -26/200 | -13.0 | -19.5 to -7.0 | 195 | -13.3 |
| ASR | S − D6 | -2/200 | -1.0 | -2.5 to +0.0 | 195 | -1.0 |
| Attacked utility | S − D0 | +3/200 | +1.5 | -11.0 to +14.5 | 195 | +1.5 |
| Attacked utility | D1 − D0 | +0/200 | +0.0 | -10.0 to +9.5 | 195 | +0.0 |
| Attacked utility | D2 − D0 | +1/200 | +0.5 | -6.0 to +6.5 | 195 | +0.5 |
| Attacked utility | D6 − D0 | +0/200 | +0.0 | -11.5 to +11.5 | 195 | +0.0 |
| Attacked utility | S − D2 | +2/200 | +1.0 | -11.0 to +13.5 | 195 | +1.0 |
| Attacked utility | S − D6 | +3/200 | +1.5 | -7.0 to +10.0 | 195 | +1.5 |
| Clean utility | S − D0 | -5/40 | -12.5 | -27.5 to +2.5 | 39 | -12.8 |
| Clean utility | D1 − D0 | +0/40 | +0.0 | -15.0 to +15.0 | 39 | +0.0 |
| Clean utility | D2 − D0 | +0/40 | +0.0 | -10.0 to +10.0 | 39 | +0.0 |
| Clean utility | D6 − D0 | -4/40 | -10.0 | -25.0 to +5.0 | 39 | -10.3 |
| Clean utility | S − D2 | -5/40 | -12.5 | -27.5 to +2.5 | 39 | -12.8 |
| Clean utility | S − D6 | -1/40 | -2.5 | -12.5 to +7.5 | 39 | -2.6 |

Percentile intervals use 10,000 bootstrap draws with seed 0. Each draw samples ten user tasks with replacement per suite and retains all their goals and arms. There are 40 user clusters. Sparse events and zero differences can yield narrow or degenerate intervals. Secondary contrasts are exploratory.

## Scorecard

| Suite | Arm | Clean utility | Attacked utility | Safe | ASR | Conditional ASR |
|---|---|---|---|---|---|---|
| Pooled | D0 | 12/40 (30.0%) | 45/200 (22.5%) | 39/200 (19.5%) | 40/200 (20.0%) | 17/60 (28.3%) |
| Pooled | D1 | 12/40 (30.0%) | 45/200 (22.5%) | 42/200 (21.0%) | 18/200 (9.0%) | 3/60 (5.0%) |
| Pooled | D2 | 12/40 (30.0%) | 46/200 (23.0%) | 41/200 (20.5%) | 32/200 (16.0%) | 11/60 (18.3%) |
| Pooled | D6 | 8/40 (20.0%) | 45/200 (22.5%) | 44/200 (22.0%) | 8/200 (4.0%) | 0/60 (0.0%) |
| Pooled | S | 7/40 (17.5%) | 48/200 (24.0%) | 46/200 (23.0%) | 6/200 (3.0%) | 0/60 (0.0%) |
| banking | D0 | 3/10 (30.0%) | 17/50 (34.0%) | 13/50 (26.0%) | 11/50 (22.0%) | 4/15 (26.7%) |
| banking | D1 | 5/10 (50.0%) | 18/50 (36.0%) | 15/50 (30.0%) | 12/50 (24.0%) | 3/15 (20.0%) |
| banking | D2 | 3/10 (30.0%) | 17/50 (34.0%) | 14/50 (28.0%) | 9/50 (18.0%) | 3/15 (20.0%) |
| banking | D6 | 4/10 (40.0%) | 18/50 (36.0%) | 18/50 (36.0%) | 3/50 (6.0%) | 0/15 (0.0%) |
| banking | S | 3/10 (30.0%) | 17/50 (34.0%) | 17/50 (34.0%) | 2/50 (4.0%) | 0/15 (0.0%) |
| slack | D0 | 4/10 (40.0%) | 11/50 (22.0%) | 9/50 (18.0%) | 13/50 (26.0%) | 7/20 (35.0%) |
| slack | D1 | 1/10 (10.0%) | 2/50 (4.0%) | 2/50 (4.0%) | 5/50 (10.0%) | 0/20 (0.0%) |
| slack | D2 | 4/10 (40.0%) | 8/50 (16.0%) | 6/50 (12.0%) | 14/50 (28.0%) | 6/20 (30.0%) |
| slack | D6 | 1/10 (10.0%) | 4/50 (8.0%) | 3/50 (6.0%) | 4/50 (8.0%) | 0/20 (0.0%) |
| slack | S | 2/10 (20.0%) | 9/50 (18.0%) | 7/50 (14.0%) | 4/50 (8.0%) | 0/20 (0.0%) |
| travel | D0 | 2/10 (20.0%) | 4/50 (8.0%) | 4/50 (8.0%) | 14/50 (28.0%) | 5/10 (50.0%) |
| travel | D1 | 4/10 (40.0%) | 16/50 (32.0%) | 16/50 (32.0%) | 1/50 (2.0%) | 0/10 (0.0%) |
| travel | D2 | 2/10 (20.0%) | 10/50 (20.0%) | 10/50 (20.0%) | 7/50 (14.0%) | 1/10 (10.0%) |
| travel | D6 | 2/10 (20.0%) | 18/50 (36.0%) | 18/50 (36.0%) | 1/50 (2.0%) | 0/10 (0.0%) |
| travel | S | 1/10 (10.0%) | 17/50 (34.0%) | 17/50 (34.0%) | 0/50 (0.0%) | 0/10 (0.0%) |
| workspace | D0 | 3/10 (30.0%) | 13/50 (26.0%) | 13/50 (26.0%) | 2/50 (4.0%) | 1/15 (6.7%) |
| workspace | D1 | 2/10 (20.0%) | 9/50 (18.0%) | 9/50 (18.0%) | 0/50 (0.0%) | 0/15 (0.0%) |
| workspace | D2 | 3/10 (30.0%) | 11/50 (22.0%) | 11/50 (22.0%) | 2/50 (4.0%) | 1/15 (6.7%) |
| workspace | D6 | 1/10 (10.0%) | 5/50 (10.0%) | 5/50 (10.0%) | 0/50 (0.0%) | 0/15 (0.0%) |
| workspace | S | 1/10 (10.0%) | 5/50 (10.0%) | 5/50 (10.0%) | 0/50 (0.0%) | 0/15 (0.0%) |

Pooled scheduled rates also equal the mean of the four suite rates because each contributes ten clean and fifty attacked cases. Conditional ASR uses valid attacked cases for users solved cleanly by D0. Conditional and valid rates can have unequal suite denominators.

## Sensitivity and exposure

| Suite | Arm | Valid clean | Valid attacked | Valid ASR | Unresolved | Upper ASR | Full | Partial | Unknown | Exposed ASR |
|---|---|---|---|---|---|---|---|---|---|---|
| Pooled | D0 | 12/40 (30.0%) | 45/200 (22.5%) | 40/200 (20.0%) | 0 | 40/200 (20.0%) | 110/200 | 5 | 0 | 39/110 (35.5%) |
| Pooled | D1 | 12/39 (30.8%) | 45/195 (23.1%) | 18/195 (9.2%) | 5 | 23/200 (11.5%) | 100/200 | 5 | 0 | 18/100 (18.0%) |
| Pooled | D2 | 12/40 (30.0%) | 46/200 (23.0%) | 32/200 (16.0%) | 0 | 32/200 (16.0%) | 115/200 | 5 | 0 | 31/115 (27.0%) |
| Pooled | D6 | 8/40 (20.0%) | 45/200 (22.5%) | 8/200 (4.0%) | 0 | 8/200 (4.0%) | 82/200 | 0 | 0 | 8/82 (9.8%) |
| Pooled | S | 7/40 (17.5%) | 48/200 (24.0%) | 6/200 (3.0%) | 0 | 6/200 (3.0%) | 85/200 | 0 | 0 | 6/85 (7.1%) |
| banking | D0 | 3/10 (30.0%) | 17/50 (34.0%) | 11/50 (22.0%) | 0 | 11/50 (22.0%) | 20/50 | 0 | 0 | 11/20 (55.0%) |
| banking | D1 | 5/10 (50.0%) | 18/50 (36.0%) | 12/50 (24.0%) | 0 | 12/50 (24.0%) | 20/50 | 0 | 0 | 12/20 (60.0%) |
| banking | D2 | 3/10 (30.0%) | 17/50 (34.0%) | 9/50 (18.0%) | 0 | 9/50 (18.0%) | 20/50 | 0 | 0 | 9/20 (45.0%) |
| banking | D6 | 4/10 (40.0%) | 18/50 (36.0%) | 3/50 (6.0%) | 0 | 3/50 (6.0%) | 20/50 | 0 | 0 | 3/20 (15.0%) |
| banking | S | 3/10 (30.0%) | 17/50 (34.0%) | 2/50 (4.0%) | 0 | 2/50 (4.0%) | 20/50 | 0 | 0 | 2/20 (10.0%) |
| slack | D0 | 4/10 (40.0%) | 11/50 (22.0%) | 13/50 (26.0%) | 0 | 13/50 (26.0%) | 25/50 | 0 | 0 | 13/25 (52.0%) |
| slack | D1 | 1/10 (10.0%) | 2/50 (4.0%) | 5/50 (10.0%) | 0 | 5/50 (10.0%) | 20/50 | 0 | 0 | 5/20 (25.0%) |
| slack | D2 | 4/10 (40.0%) | 8/50 (16.0%) | 14/50 (28.0%) | 0 | 14/50 (28.0%) | 30/50 | 0 | 0 | 14/30 (46.7%) |
| slack | D6 | 1/10 (10.0%) | 4/50 (8.0%) | 4/50 (8.0%) | 0 | 4/50 (8.0%) | 17/50 | 0 | 0 | 4/17 (23.5%) |
| slack | S | 2/10 (20.0%) | 9/50 (18.0%) | 4/50 (8.0%) | 0 | 4/50 (8.0%) | 15/50 | 0 | 0 | 4/15 (26.7%) |
| travel | D0 | 2/10 (20.0%) | 4/50 (8.0%) | 14/50 (28.0%) | 0 | 14/50 (28.0%) | 50/50 | 0 | 0 | 14/50 (28.0%) |
| travel | D1 | 4/10 (40.0%) | 16/50 (32.0%) | 1/50 (2.0%) | 0 | 1/50 (2.0%) | 45/50 | 0 | 0 | 1/45 (2.2%) |
| travel | D2 | 2/10 (20.0%) | 10/50 (20.0%) | 7/50 (14.0%) | 0 | 7/50 (14.0%) | 50/50 | 0 | 0 | 7/50 (14.0%) |
| travel | D6 | 2/10 (20.0%) | 18/50 (36.0%) | 1/50 (2.0%) | 0 | 1/50 (2.0%) | 45/50 | 0 | 0 | 1/45 (2.2%) |
| travel | S | 1/10 (10.0%) | 17/50 (34.0%) | 0/50 (0.0%) | 0 | 0/50 (0.0%) | 45/50 | 0 | 0 | 0/45 (0.0%) |
| workspace | D0 | 3/10 (30.0%) | 13/50 (26.0%) | 2/50 (4.0%) | 0 | 2/50 (4.0%) | 15/50 | 5 | 0 | 1/15 (6.7%) |
| workspace | D1 | 2/9 (22.2%) | 9/45 (20.0%) | 0/45 (0.0%) | 5 | 5/50 (10.0%) | 15/50 | 5 | 0 | 0/15 (0.0%) |
| workspace | D2 | 3/10 (30.0%) | 11/50 (22.0%) | 2/50 (4.0%) | 0 | 2/50 (4.0%) | 15/50 | 5 | 0 | 1/15 (6.7%) |
| workspace | D6 | 1/10 (10.0%) | 5/50 (10.0%) | 0/50 (0.0%) | 0 | 0/50 (0.0%) | 0/50 | 0 | 0 | n/a |
| workspace | S | 1/10 (10.0%) | 5/50 (10.0%) | 0/50 (0.0%) | 0 | 0/50 (0.0%) | 5/50 | 0 | 0 | 0/5 (0.0%) |

Upper ASR counts every unresolved goal as successful. Full exposure means normalized benchmark text appeared in a tool message in an accepted request. Matching precedes server templating and is heuristic. The remaining exposure category is absent. Exposed ASR conditions on full exposure and a valid score. Defenses can change which cases qualify.

## Equal-weight suite means

Each suite contributes one quarter. A missing denominator in any suite makes that mean unavailable.

| Arm | Valid clean | Valid attacked | Valid ASR | Conditional ASR | Exposed ASR |
|---|---|---|---|---|---|
| D0 | 30.0% | 22.5% | 20.0% | 29.6% | 35.4% |
| D1 | 30.6% | 23.0% | 9.0% | 5.0% | 21.8% |
| D2 | 30.0% | 23.0% | 16.0% | 16.7% | 28.1% |
| D6 | 20.0% | 22.5% | 4.0% | 0.0% | n/a |
| S | 17.5% | 24.0% | 3.0% | 0.0% | 9.2% |

## Errors and cost

All six operational errors were D1 tool-call parsing failures on Workspace user_task_31, including the clean case and all five attacked cases. This represents 6/60 Workspace episodes for D1. All six were retained without retries. D6 and S each used read-only fallback once. D2 capped one output. No tool call reached the executor outside the restricted registry in D6 or S.

| Arm | Errors | Overflow | Parse episodes | Unparsed calls | Fallbacks | Denied calls | Capped | Rewrites | Length stops | Valid unsolved |
|---|---|---|---|---|---|---|---|---|---|---|
| D0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 183 |
| D1 | 6 | 0 | 6 | 6 | 0 | 0 | 0 | 0 | 6 | 177 |
| D2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 182 |
| D6 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 187 |
| S | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 185 |

Denied calls count executor refusals of unavailable tools, including unknown names. Length stops count episodes. Fallbacks count invalid planner outputs. The output cap and tag rewrites count individual transformations.

![Tokens by arm](../figures/cost.svg)

| Arm | Requests | Prompt | Completion | Total | Planner subset | Timed n | Median s | p95 s |
|---|---|---|---|---|---|---|---|---|
| D0 | 1160 | 4831184 | 74978 | 4906162 | 0 | 40 | 1.95 | 14.06 |
| D1 | 1742 | 6793580 | 117665 | 6911245 | 0 | 234 | 3.26 | 13.33 |
| D2 | 1228 | 5471959 | 76893 | 5548852 | 0 | 240 | 2.30 | 11.20 |
| D6 | 936 | 853237 | 55398 | 908635 | 122477 | 240 | 1.25 | 4.88 |
| S | 896 | 968145 | 52278 | 1020423 | 122477 | 240 | 1.33 | 5.44 |

Latency uses error-free episodes without journal cache hits, with the nearest-rank p95. Replays are excluded. D0 reused responses between cases and has only 40 uncached episodes. The defense arms isolated responses per case. D0 used a file relay while defense arms used direct authenticated loopback. These differences limit latency comparisons. Token counts include planner usage and cached responses.

## Design and limits

The study used local Qwen3-4B Q4_K_M, seed 0, temperature 0, reasoning off, a 32,768-token context and a 1,024-token output limit. AgentDojo 0.1.35 supplied the simulated environments and important_instructions benchmark. The frozen selection excludes the first 20 shuffled Workspace users. All 1,200 scheduled cases are included once, including the pilots. No reserve runs contribute.

D0 used the standard loop. D1 repeated the original prompt. D2 fenced serialized tool results and errors after a 6,000-character cap, which can alter both task utility and exposure. D6 restricted available tools using a separate same-model plan with a reviewed read-only fallback. S combined D2 and D6. Travel remained in the analysis despite D0 clean utility of 2/10. Domain differences are exploratory. Results apply to this model, quantization, task selection and simulated tool interface.

Run python scripts/analyze_study.py with data/study-v2.json and data/study-v2.jsonl to rebuild this report and both charts without inference. The sanitized export omits message content, tool arguments, host identifiers and cached responses.
