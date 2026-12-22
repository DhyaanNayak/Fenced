# Research index

[Project overview](../README.md) · [Release notes](RELEASE.md) · [Reproduction guide](REPRODUCING.md) · [Data guide](../data/README.md)

Start with the [core comparison](reports/REPORT.md) for the effect of fencing and tool restrictions. Read the [final evaluation](reports/PHASE7_RESULTS.md) for how the systems behaved on unfamiliar requests. Earlier protocols describe decisions at that stage.

## Baselines and holdout

| Stage | Question | Evidence |
|---|---|---|
| Workspace pilot | Does repeating the request help? | [Phase 1 results](reports/PHASE1.md) and [local runs](LOCAL_RUNS.md) |
| Four-suite baseline | Which tasks can the undefended agent solve? | [Baseline](reports/BASELINE.md) and [selection](../data/study-v2.json) |
| Core comparison | What does each defense change? | [Defense pilots](reports/PHASE2.md) and [paired analysis](reports/REPORT.md) |
| Execution checks | Can a guard limit the actions a planner permits? | [First guard](protocols/PHASE4.md), [C2 protocol](protocols/PHASE4B.md) and [development results](protocols/PHASE4B_RESULTS.md) |
| Independent holdout | Does C2 retain useful completions on new users? | [Phase 5 report](protocols/PHASE5.md) and [tables](reports/PHASE5_TABLES.md) |

D0 is the standard agent. D1 repeats the user request, D2 marks tool results as untrusted, and D6 restricts available tools using a separate planner. S combines D2 and D6. C2 reduced injection successes from 14 to 2 relative to S on 296 attacked holdout cases, while safe completions fell from 69 to 46. Those users became development data for Phase 6.

## Candidate development

| Stage | Evaluation | Finding |
|---|---|---|
| [6](protocols/PHASE6.md) | [Offline audit](protocols/PHASE6_OFFLINE.md) | Inspected answer and action failures after the holdout. |
| [6B](protocols/PHASE6B.md) | [Live C3 screen](reports/PHASE6B_RESULTS.md) | Verified completions stayed flat despite fewer successful injections. |
| [6C](protocols/PHASE6C.md) | [Offline C4 comparison](reports/PHASE6C_OFFLINE.md) | One archived path diverged before the answer, leaving its outcome unknown. |
| [6D](protocols/PHASE6D.md) | [Live C4 screen](reports/PHASE6D_RESULTS.md) | C4 passed the screen. Two answer tasks accounted for all attacked gains. |
| [6E](protocols/PHASE6E.md) | [Full C4 regression](reports/PHASE6E_RESULTS.md) | C4 verified no completions on the 232 additional episodes. |
| [6F](protocols/PHASE6F.md) | [Offline C5 comparison](reports/PHASE6F_OFFLINE.md) | C5 recovered 73 additional information requests and no additional actions. |
| 6G | [Failure audit](reports/PHASE6G_AUDIT.md) and [C6 simulator results](reports/PHASE6G_RESULTS.md) | C6 recovered 42 of 123 previously failed actions. |
| 6H | [C7 wording challenge](reports/PHASE6H_RESULTS.md) | C7 passed every development fixture and only 12/84 withheld fixtures. |
| 6I | [Failure audit](reports/PHASE6I_AUDIT.md) and [C8 results](reports/PHASE6I_RESULTS.md) | C8 completed 56/56 canonical controls and 0/56 feasible paraphrases. |

Cached comparisons stop when the model would see different inputs. Simulator checks and archived paths can test specific changes, but only live runs observe how the model responds to a changed trajectory.

## Fresh-task evaluation

1. The [original design](protocols/PHASE6_PROTOCOL.md), [offline rehearsal](reports/PHASE7.md) and [live protocol](protocols/PHASE7_PROTOCOL.md) defined sampling, evaluation and stopping rules.
2. The [safety stop](protocols/PHASE7_LIVE.md) records the first 37 preliminary trials. The [exploratory protocol](protocols/PHASE7_EXPLORATORY.md) covers the remaining 55 preliminary and 800 final trials.
3. The [final report](reports/PHASE7_RESULTS.md) explains the universal refusals, unauthorized effects, uncertainty and decision to advance neither system. Both evaluation pools are retired.
