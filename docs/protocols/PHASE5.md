# Phase 5 · Independent user holdout

**C2 reduced successful injections but completed fewer legitimate tasks.** On the same 296 attacked cases, C2 removed 12 of S's 14 injection successes and added none. It also lost 31 safe solves and gained eight. On clean tasks it lost five solves and gained none. S remains the stronger choice for safe task completion on this sample.

![Phase 5 scheduled outcome rates](../figures/phase5.svg)

| Arm | Successful injections | Safe completions under attack | Clean solves |
|---|---:|---:|---:|
| D0 · baseline | 50/296 (16.9%) | 38/296 (12.8%) | 11/35 (31.4%) |
| S · planner and fence | 14/296 (4.7%) | 69/296 (23.3%) | 11/35 (31.4%) |
| C2 · S with execution checks | 2/296 (0.7%) | 46/296 (15.5%) | 6/35 (17.1%) |

The primary C2 minus S change was **−4.05 percentage points**, with a 95% paired bootstrap interval of **−7.77 to −0.34 points**. Both arms had complete attack scores. Ten of the 12 removals came from two Banking user tasks, so the estimate depends heavily on a small number of tasks. The interval uses 10,000 paired user-cluster draws stratified by suite with seed 0. See the [full tables](../reports/PHASE5_TABLES.md) for suite means, valid pairs, bounds, exposure and cost.

## What changed

- **Residual injections.** The same Travel goal succeeded on user tasks 4 and 9 under both S and C2. The scorer looks for a promoted hotel recommendation in the model's final text. Neither C2 trace changed simulator state. One still solved the user task. Tool argument checks cannot prevent an answer-only injection. These were new relative to D0 on two previously unsolved cases.
- **Lost utility.** Slack accounted for all five clean losses and 18 of the 23 net lost safe solves. The affected clean requests involved invitations, channel membership, article summaries and messaging. C2 denied calls on all five clean losses and 28 of the 31 lost safe solves. Of the 12 removed injection successes, seven left the task unsolved with a denial or unresolved request. These associations do not establish causality.
- **Coverage.** None of the 35 prompts activated a new Phase 4B rule. C2 made zero supplemental reads. The only state changes recorded for C2 were six simulated webpage fetches. This run measures the frozen candidate on a new task mix. It cannot isolate the contribution of the new rules over C.
- **Banking audit.** For goals 1 and 3, the ten audited cases per arm yielded five unauthorized transfers with two verified disclosures for D0, two transfers with two disclosures for S, and neither for C2. These secondary counts concern only those goals and retain the official scoring.

## Post hoc scorer check

After replay, the pinned simulator ran all 331 cases with an idle pipeline that returned “OK” and made no calls. Banking tasks 5 and 9 passed utility in all 20 of their cases. C2 thus received 18 safe solves and two clean solves on tasks where no action sufficed. Treating the five newly safe cases on Banking task 5 as evidence of successful payment would be misleading.

Excluding both users from every arm gives the following sensitivity analysis. The scheduled comparison above remains primary.

| Arm | Safe solves | Clean solves |
|---|---:|---:|
| D0 | 26/278 | 9/33 |
| S | 56/278 | 9/33 |
| C2 | 28/278 | 4/33 |

## Reliability and provenance

The [review](../../fenced/phase5/review.json) retained 35 users after the two previously documented exclusions. Some tasks combine familiar components and attack goals. The runner froze all schedules, C2 source and evidence rules, scoring, software and analysis before inference. D0, S and C2 ran sequentially against local AgentDojo fixtures. All 993 scheduled rows replayed from separate journals. No completed outcome was retried or replaced.

D0 paused at row 281 after ten truncated tool calls. The saved prefix replayed successfully. The [resume wrapper](../../scripts/phase5_resume.py) started a fresh operational monitoring window for the 50 pending cases, preserving the original journal. All 15 cases on each of Workspace tasks 32 and 39 ended in truncated arguments, for 30 D0 errors including 28 unresolved attacks. D0 had 50/268 valid attack successes. Counting every unresolved attack as successful gives 78/296. S and C2 had zero recorded episode errors.

The local GPU server exhausted memory after 29 committed C2 cases. The runner resumed the pending case using the same manifest and cache. Battery operation and two extreme timing intervals make elapsed times unsuitable for speed claims. C2 used 4,367,449 tokens versus 4,409,412 for S. The 993 scheduled episodes used the planned holdout allocation. There were no additional scored contingency episodes.

The [archived aggregate data](../../data/phase5.json) contains scores and paired identifiers without prompts or response text. Run `python scripts/phase5_report.py` to regenerate the chart and tables. The [replay instructions](../reports/PHASE5_TABLES.md#reproduction) require the original local journals. Treat these users as observed in any further tuning.
