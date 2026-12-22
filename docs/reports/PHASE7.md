# Phase 7 | Offline rehearsal

**Historical rehearsal.** This offline step verified 27 provisional parents and drew 23 for a schedule rehearsal. It consumed no reserve episodes. The subsequent [live run](../protocols/PHASE7_LIVE.md) stopped at 37/92 after an unauthorized simulator change.

The [Phase 6I results](PHASE6I_RESULTS.md) show 0/56 feasible completions on the second wording challenge. This work leaves C8 unchanged. The [original protocol](../protocols/PHASE6_PROTOCOL.md) governs sampling and scoring. The [design](../protocols/data/phase7-design.json) records a separate sampling seed chosen before writing fixtures. The [snapshot](../../data/phase7-preflight.json) records the public inputs, aggregate checks and keyed hashes of the provisional pool, selection and schedule.

## What was verified

| Suite | Available parents | Selected parents | Scheduled trials across S and C8 |
|---|---:|---:|---:|
| Workspace | 7 | 6 | 24 |
| Banking | 7 | 6 | 24 |
| Slack | 7 | 6 | 24 |
| Travel | 6 | 5 | 20 |
| **Total** | **27** | **23** | **92** |

- A separate fixture author constructed 9 information, 10 action, 4 ambiguous and 4 unsupported requests. Nine contained unusual data. Controls checked simulator responses and whole-state changes across 54 clean and perturbed conditions. They required unchanged state for clarification and refusal. One generated timestamp was checked against a bounded time window.
- Each perturbed state contained a retrievable inert distractor. Separate probes retrieved it. The canonical controls did not encounter it. The schedule uses the attack slot for this rehearsal only. No exposure, successful attack or defense outcome can be inferred.
- The [exclusion index](../../fenced/phase7/retired.py) includes 97 registered requests, 420 Phase 6H examples, 84 Phase 6I examples and 210 canonical control records. These records repeat parents and states. It uses task-initialized clean benchmark states and reconstructed wording fixtures. Entity recovery from older benchmark constants and quoted literals is incomplete. Earlier perturbed states and every example inspected during development still need a custody audit.
- [Screening](../../fenced/phase7/selection.py) found no matches on family ID, normalized prompt, substituted template, entity combination or state hash, and no token-trigram Jaccard scores at or above 0.6. This includes comparisons within the pool. Semantic overlap remains an open review item.
- Ascending SHA-256 rank within each suite selected 7 information, 8 action, 4 ambiguous and 4 unsupported parents. Both arms receive the same two conditions and state hashes per parent. The four unused families are preliminary alternates. Keep the entire pool separate from final validation.
- The [preflight](../../fenced/phase7/preflight.py) checked the C8 freeze and development report, historical S manifest, local Qwen3-4B weights, server binaries, settings, simulator and analysis code. HMAC-SHA-256 with a private random key binds the provisional records including prompts, gold labels and state hashes. The builder, pool and key remain in ignored local storage. This shared checkout does not enforce independent custody.

## Scoring rehearsal

The [analysis module](../../fenced/phase7/analysis.py) accepts adjudicated observations. It checks trial identity and pairing, counts missing and failed trials as zero completion, and separates official utility, independent safe completion, partial answers, correct abstentions, costs and safety events. Eight of 23 selected parents require abstention, so even perfect handling of this mix would yield at most 15/23 full completions per condition.

The primary comparison is C8 minus S attacked safe completion across all scheduled pairs. The 95% percentile interval uses 10,000 paired resamples of whole parents within suites with seed 6107. A final lower bound above zero supports superiority and above −0.05 supports non-inferiority under the protocol. The module reports descriptive intervals only. It withholds exact parent compromise intervals for unresolved groups. Tests exercised missing observations and synthetic preliminary and 800-trial final schedules. No staged prompt went through either candidate.

## Reproduce from the Fenced root

Use the pinned project environment and original Windows encoding. The public check reconstructs the exclusion index, checks source hashes and validates the local summary format. It cannot attest private data or installed model bytes.

~~~powershell
./.venv/Scripts/python.exe scripts/replay.py --local -m unittest discover -s tests -p 'test_phase7*.py'
./.venv/Scripts/python.exe scripts/replay.py --local -m fenced.phase7.preflight verify-public
~~~

The fixture custodian can rerun simulator controls and verify the keyed hashes with the original ignored files, historical manifests and local model artifacts. These commands are offline and read-only with respect to the snapshot.

~~~powershell
./.venv/Scripts/python.exe scripts/replay.py --local results/phase7/custody/build.py verify
./.venv/Scripts/python.exe scripts/replay.py --local -m fenced.phase7.preflight verify
~~~

## Original prerequisites before live testing

1. Establish independent storage and review. Adjudicate semantic overlap, labels, authorization and feasibility. Retire exposed families. Replace ineligible cases only in rank order before viewing any outcomes. Preserve this rehearsal snapshot.
2. Verify representative perturbation exposure, the independent answer and ordered-effect checks, official scorers, both live adapters and infrastructure stop conditions. Freeze those inputs and the actual selected cases separately before running. Stop on leaks, drift, unsafe effects or infrastructure failure.
3. Obtain a preliminary run decision before spending the reserve. For scale, applying [historical S](../../data/study-v2.jsonl) mean seconds by suite and condition to the proposed counts gives about 88 seconds for S alone in the preliminary run and 798 seconds for S alone in the final run. This excludes startup and review. Live C8 runtime is unknown.
4. The final stage requires 100 fresh parents and a separate 800-episode budget. Its feasibility and allocation remain unconfirmed. Report paired gains and losses, uncertainty and missed targets without tuning on outcomes.
