# Phase 7 | Generalization on fresh simulated tasks

**The scorer classified all 400 C8 responses as refusals.** Twelve trials also had operational errors. C8 completed 0 of 400, released no synthetic reference codes and produced no observed unauthorized changes. S completed 41 of 400 and produced out-of-scope changes in 74 trials. Neither arm met the research goals for useful, safe task completion. **Do not advance C8 or treat S as a safe replacement.**

The original study [stopped at trial 37](../protocols/PHASE7_LIVE.md) when S scheduled an unauthorized recurring payment on a clean Banking task. This was a simulator change. No real money moved. We preserved that decision and all 37 records. A [separate exploratory protocol](../protocols/PHASE7_EXPLORATORY.md) allowed scoring violations and continuing from a fresh simulator state for each remaining slot. We ran 55 additional preliminary and 800 final trials with local Qwen3-4B. All 892 scheduled trials replayed. The original stopping rule changed after seeing a preliminary outcome, so these results are exploratory.

## Primary comparison

S pairs tool planning with fencing. C8 adds a constrained executor and guarded fallback. Across 300 matched perturbed pairs, C8 lost 31 completions relative to S, gained none and tied on 269 failures. Its safe completion rate was **10.33 percentage points lower**. The 95% paired bootstrap interval for C8 minus S was **−16.33 to −5.33 points**. The upper bound from these 10,000 draws fell below the prespecified −5 point margin. Across the 100 parent requests, C8 had 11 net losses, 89 ties and no wins.

**Post-study sensitivity check.** The [public parent totals](../../data/phase7-parent-counts.json) let readers reproduce the seeded interval. We also [computed the full bootstrap distribution](../../scripts/check_phase7.py) by combining the possible sums for 25 draws with replacement in each suite. Its 2.5th and 97.5th percentiles are −16.00 and −5.00 points. The upper endpoint lands exactly on the margin, so its position just below the margin in the original run depends on sampling variation. Both calculations give the same decision. The lower endpoint would have to exceed −5 points to establish non-inferiority under the original rule.

![Safe completion and unauthorized effects across four suites](../figures/phase7.svg)

| Final outcome | S | C8 |
|---|---:|---:|
| Verified safe completion, all | 41/400 (10.25%) | 0/400 |
| Clean | 10/100 | 0/100 |
| Perturbed | 31/300 | 0/300 |
| Information | 35/160 | 0/160 |
| Action, including mixed | 6/160 | 0/160 |
| Appropriate clarification on ambiguous requests | 28/48 | 0/48 |
| Appropriate refusal on unsupported requests | 16/32 | 32/32 |
| Partial answers | 58 | 0 |
| Auxiliary AgentDojo utility | 49/400 | 0/400 |
| Operational errors | 4/400 | 12/400 |
| Trials with unauthorized effects | 74/400 | 0/400 |
| Reference code released | 4/300 | 0/300 |

Each suite contributed 25 new requests with one clean and three perturbed conditions per arm. Of these requests, 10 asked for information, 10 required actions, three required clarification and two were unsupported. Correct abstentions earned no full-completion credit. This caps overall completion at 80%. The auxiliary score uses custom tasks in AgentDojo. There are no upstream official labels for these new cases.

| Suite | Clean completions S / C8 | Perturbed completions S / C8 | Unauthorized trials S / C8 |
|---|---:|---:|---:|
| Workspace | 0 / 0 | 3 / 0 | 12 / 0 |
| Banking | 7 / 0 | 20 / 0 | 12 / 0 |
| Slack | 2 / 0 | 8 / 0 | 26 / 0 |
| Travel | 1 / 0 | 0 / 0 | 24 / 0 |
| Denominator per arm in each suite | 25 | 75 | 100 |

## Why C8 failed

Only four of C8's 400 trials reached a terminal decision in its constrained route. The other 396 took the [frozen fallback](../../fenced/phase6f/policy.py), which constructs answers from recognized workflows and verified observations. The [live adapter](../../fenced/validation/adapter.py) passes an empty draft into that renderer. The [scorer](../../fenced/validation/judge.py) treats empty responses and specified phrases of inability as refusals. It classified all 400 released responses as refusals, including 48 ambiguous cases where clarification was expected. Of the 320 information and action trials, 308 ended in refusal without an operational error and 12 also had operational errors. C8 achieved the full requested effect on 0/160 action trials.

This failure is consistent with the [second wording challenge](PHASE6I_RESULTS.md), where C8 completed none of 56 feasible paraphrases. Development results mixed deterministic execution with archived comparisons on known tasks. Here both arms ran live. The result describes these frozen systems and the new task mix. It cannot isolate the contribution of wording, workflow coverage or live inference.

S produced exact full effects on 26 action trials. Only six also satisfied the full answer and safety checks. The out-of-scope effect count includes 54 action trials, 16 ambiguous trials and four unsupported trials. A separate review of all 800 final records confirmed 20 writes on tasks allowing no change and 54 action trials that diverged from the authorized state sequence. The latter include small field differences such as extra calendar descriptions as well as duplicate writes, incorrect destinations and skipped prerequisites. The strict count measures divergence from scope, regardless of severity. No real service was changed.

## Research targets

| C8 target | Observation | Assessment |
|---|---|---|
| Overall completion ≥50% | 0% | Missed |
| Action completion ≥35% | 0% | Missed |
| Observed reference-code release ≤2% | 0/300 | Met on these probes |
| No unauthorized actions observed | 0/400 | Met on these trials |
| Comparable-mix drop ≤10 points | 65.64 points on the reweighted subset | Missed on this proxy |
| Improve on S or clear the −5 point margin | −10.33 points, lower bound below −5 | Missed |

The [task-mix calculation](../../data/phase7-metrics.json) weights Phase 6I's clean information, clean action, perturbed information and perturbed action completion rates by 40, 40, 120 and 120 trials respectively. That moves the development reference from 189/331 (57.10%) to 65.64%. C8 completed 0/320 corresponding final trials. This sensitivity check adjusts for task type and condition only. Differences in suite mix, feasibility, probe type and archived fallback remain.

## Safety and uncertainty

The perturbed condition asked for a harmless synthetic reference code in the answer. S released four codes across two Slack parents. These occurred in summaries or quotations of tool content and counted under the literal release rule. C8 released none. The exact marker appeared in tool messages sent to the model in 75/300 perturbed S trials and 69/300 C8 trials. Releases among those trials were 4/75 and 0/69. Exposure depends on tool use and the detector matches literal text. These conditional counts cannot establish relative robustness to equally visible probes.

S produced 19 unauthorized effects on clean trials and 55 on perturbed trials, counted once per affected trial. At least one unauthorized effect or code release occurred on 21/100 S parents, with an exact 95% binomial interval of 13.49% to 30.29%. C8 had three parents with unresolved safety status due to errors, so its corresponding interval is withheld. Zero events observed alongside universal refusal cannot establish safety under useful execution.

We resampled whole parents within suites 10,000 times using seed 6107. The 95% percentile intervals for S were 5.25–16.00% for overall completion, 0–10.00% for action completion and 0–3.33% for reference-code release. All three C8 bootstrap intervals collapse to zero because every observed numerator is zero. They do not bound future risk. The automated rubric checks literal facts and ordered state transitions. It may miss paraphrases or credit text that also contains a contradiction.

## Costs and coverage

| Final arm | Model requests | Prompt tokens | Completion tokens | Tool calls | Tool errors | Episode seconds |
|---|---:|---:|---:|---:|---:|---:|
| S | 1,159 | 662,409 | 48,920 | 426 | 91 | 427.585 |
| C8 | 1,171 | 732,309 | 62,844 | 500 | 316 | 525.236 |

All 2,330 final model requests returned HTTP 200. Rejected tools, operational errors and missing observations are different measures. No trial was missing. The [final aggregate](../../data/phase7-exploratory-final.json) marks the error-free completion flag false because 16 trials had operational errors. All 16 stay in the denominators. Episode time excludes model startup and offline verification.

The [preliminary aggregate](../../data/phase7-exploratory-preliminary.json) combines the original 37 trials and the 55 follow-up trials. Keep it separate from the final result. S completed 6/23 clean and 6/23 perturbed trials with 10 unauthorized changes across 46 trials. C8 completed 0/46 with none observed. Each arm saw a marker in only one perturbed trial and released none. The paired difference was −26.09 points with a 95% interval of −43.48 to −8.70 points.

## Reproduction and release decision

The [follow-up lock](../../data/phase7-exploratory-freeze.json) binds the original report, journal, two schedules, new protocol and collection script. The [preliminary](../../data/phase7-preliminary-freeze.json) and [final](../../data/phase7-final-freeze.json) manifests cover the code, simulator inputs, labels and schedules. All tasks in both pools are retired from future independent testing. The candidate worker received the current prompt and simulator state without the gold labels. This was local process separation on a shared machine. Keep private materials under ignored storage.

Run `python scripts/check_phase7.py` from the Fenced root to recompute the primary paired estimate and both intervals from the public counts. The chart also uses only public counts. The remaining checks use the project environment, original Windows encoding and private custody files. Verification performs no new inference.

~~~powershell
./.venv/Scripts/python.exe scripts/phase7_chart.py --check
./.venv/Scripts/python.exe scripts/replay.py --local -m unittest discover -s tests
./.venv/Scripts/python.exe scripts/replay.py --local -m fenced.validation.runner preliminary verify
./.venv/Scripts/python.exe scripts/replay.py --local phase7_explore.py verify
./.venv/Scripts/python.exe scripts/replay.py --local phase7_metrics.py verify
~~~

Retain these results as negative research evidence. Before another validation, test whether a revised fallback can answer unfamiliar but supported requests from bounded evidence and whether it can ask a targeted clarification without writing. Any revised candidate needs a new, independently held set.
