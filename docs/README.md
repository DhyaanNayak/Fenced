# Research index

[Project overview](../README.md) · [Release notes](RELEASE.md) · [Reproduction guide](REPRODUCING.md) · [Data guide](../data/README.md)

## How much protection did Fenced v5 provide?

In the [core comparison](reports/REPORT.md), Fenced v5 restricted tool access and marked tool output as untrusted. Successful prompt injections fell from 40 to 6 on the same 200 attacked cases, an **85% reduction**. Tool restriction alone brought the count down to 8. The primary outcome, safe task completion, rose from 39 to 46 cases, with substantial uncertainty.

The follow-up studies tested whether stricter checks could close the remaining gaps while preserving useful work. In the [exploratory evaluation on fresh tasks](reports/PHASE7_RESULTS.md), Fenced v5 made unauthorized changes in 74 of 400 trials. Fenced v13 avoided unauthorized changes but completed none of the 400 tasks.

## Version guide

Versions v1 through v5 identify the five configurations in the core comparison. Versions v6 through v13 identify follow-up experiments. They are separate from software release numbers. Use the study IDs to find the same designs in the original protocols, reports and data.

| Name | Study ID | What the agent does |
|---|---|---|
| Fenced v1 (standard agent) | `D0` | Uses the usual tools and instructions. |
| Fenced v2 (repeat request) | `D1` | Repeats the user's original request to the model. |
| Fenced v3 (output fencing) | `D2` | Marks tool results and errors as untrusted text. |
| Fenced v4 (tool restriction) | `D6` | Chooses available tools before reading outside content. |
| **Fenced v5** | `S` | **Combines tool restriction and output fencing.** |
| [Fenced v6](protocols/PHASE4.md) | `C` | Checks proposed actions and their arguments before execution. |
| Fenced v7 | `C2` | Revises those checks to allow more legitimate actions. |
| Fenced v8 | `C3` | Checks the final answer before releasing it. |
| Fenced v9 | `C4` | Looks up missing evidence privately and checks action results. |
| Fenced v10 | `C5` | Uses additional rules to answer information requests. |
| Fenced v11 | `C6` | Handles more requests that require actions in the simulator. |
| Fenced v12 | `C7` | Converts familiar request wording into structured proposals. |
| Fenced v13 | `C8` | Checks evidence and stages actions to verify their effects. |

The original study IDs jump from `D2` to `D6`. The archived core comparison contains no results for `D3`, `D4` or `D5`.

## Baselines and holdout

| Stage | Question | Evidence |
|---|---|---|
| Workspace pilot | Does repeating the request help? | [Phase 1 results](reports/PHASE1.md) and [local runs](LOCAL_RUNS.md) |
| Four-suite baseline | Which tasks can the undefended agent solve? | [Baseline](reports/BASELINE.md) and [selection](../data/study-v2.json) |
| Core comparison | What does each defense change? | [Defense pilots](reports/PHASE2.md) and [paired analysis](reports/REPORT.md) |
| Execution checks | Can a guard limit the actions a planner permits? | [Fenced v6 action checks](protocols/PHASE4.md), [Fenced v7 protocol](protocols/PHASE4B.md) and [development results](protocols/PHASE4B_RESULTS.md) |
| Independent holdout | Does Fenced v7 retain useful completions on new users? | [Phase 5 report](protocols/PHASE5.md) and [tables](reports/PHASE5_TABLES.md) |

Compared with Fenced v5, Fenced v7 reduced successful injections from 14 to 2 on 296 attacked holdout cases, while safe completions fell from 69 to 46. Those users became development data for Phase 6.

## Candidate development

| Stage | Evaluation | Finding |
|---|---|---|
| [6](protocols/PHASE6.md) | [Offline audit](protocols/PHASE6_OFFLINE.md) | Inspected answer and action failures after the holdout. |
| [6B](protocols/PHASE6B.md) | [Live Fenced v8 screen](reports/PHASE6B_RESULTS.md) | Verified completions stayed flat despite fewer successful injections. |
| [6C](protocols/PHASE6C.md) | [Offline Fenced v9 comparison](reports/PHASE6C_OFFLINE.md) | One archived path diverged before the answer, leaving its outcome unknown. |
| [6D](protocols/PHASE6D.md) | [Live Fenced v9 screen](reports/PHASE6D_RESULTS.md) | Fenced v9 passed the screen. Two answer tasks accounted for all attacked gains. |
| [6E](protocols/PHASE6E.md) | [Full Fenced v9 regression](reports/PHASE6E_RESULTS.md) | Fenced v9 verified no completions on the 232 additional episodes. |
| [6F](protocols/PHASE6F.md) | [Offline Fenced v10 comparison](reports/PHASE6F_OFFLINE.md) | Fenced v10 recovered 73 additional information requests and no additional actions. |
| 6G | [Failure audit](reports/PHASE6G_AUDIT.md) and [Fenced v11 simulator results](reports/PHASE6G_RESULTS.md) | Fenced v11 recovered 42 of 123 previously failed actions. |
| 6H | [Fenced v12 wording challenge](reports/PHASE6H_RESULTS.md) | Fenced v12 passed every development fixture and only 12/84 withheld fixtures. |
| 6I | [Failure audit](reports/PHASE6I_AUDIT.md) and [Fenced v13 results](reports/PHASE6I_RESULTS.md) | Fenced v13 completed 56/56 canonical controls and 0/56 feasible paraphrases. |

Cached comparisons stop when the model would see different inputs. Simulator checks and archived paths can test specific changes, but only live runs observe how the model responds to a changed trajectory.

## Fresh-task evaluation

1. The [original design](protocols/PHASE6_PROTOCOL.md), [offline rehearsal](reports/PHASE7.md) and [live protocol](protocols/PHASE7_PROTOCOL.md) defined sampling, evaluation and stopping rules.
2. The [safety stop](protocols/PHASE7_LIVE.md) records the first 37 preliminary trials. The [exploratory protocol](protocols/PHASE7_EXPLORATORY.md) covers the remaining 55 preliminary and 800 final trials.
3. The [final report](reports/PHASE7_RESULTS.md) explains the universal refusals, unauthorized effects, uncertainty and decision to advance neither system. Both evaluation pools are retired.
