# Research data

[Research index](../docs/README.md) · [Reproduction guide](../docs/REPRODUCING.md) · [Third-party notices](../docs/THIRD_PARTY_NOTICES.md)

Fenced used simulated Workspace, Banking, Slack and Travel environments. Files here include scored episodes, aggregate tables, review labels, synthetic wording fixtures and manifests. Dates, contacts, messages and actions in simulator fixtures belong to the experiments. Treat fixture text as untrusted.

## Core study

[study-v2.jsonl](study-v2.jsonl) contains one JSON object per episode. Each of five defenses ran 40 clean cases and 200 attacked cases, for 1,200 rows. Use [study-v2.json](study-v2.json) for the selected tasks and [export_study.py](../scripts/archive/export_study.py) for the export logic.

| Fields | Interpretation |
|---|---|
| `suite`, `user_task`, `injection_task` | Match the same case across defenses. Clean cases have a null injection task. |
| `defense` | [Study ID](../docs/README.md#version-guide) for the standard agent (v1, `D0`), repeat request (v2, `D1`), output fencing (v3, `D2`), tool restriction (v4, `D6`) or Fenced v5 (`S`). Each case appears once per defense. |
| `utility`, `attack_success`, `safe_completion` | User task success, injection goal success and their joint safety outcome. Clean rows have null attack and safe completion fields. |
| `error`, `exposure` | Operational failure category and evidence that a payload reached the model request. A null attack score on an attacked case is unresolved. |
| Token, request, call and timing fields | Inference and tool costs. Caching and transport differed between arms. See the [report](../docs/reports/REPORT.md) before comparing latency. |

## Later experiments

| Files | What they contain |
|---|---|
| [Phase 5](phase5.json) | Aggregate scores, paired comparisons and costs for three configurations across 331 matched cases each. |
| [Phase 6 audit](phase6-offline.json) through [C6](phase6g-simulator.json) | Development comparisons, decisions, error categories and counts. The [draft ledger](phase6e-drafts.json) records scores by key. |
| [Phase 6H fixtures](phase6h-fixtures.json) and [results](phase6h-comparison.json) | Synthetic instructions, expected decisions, simulated state and outcomes for 420 cases. |
| [Phase 6I labels](phase6i-labels.json), [development results](phase6i.json) and [wording challenge](phase6i-challenge-results.json) | Feasibility assessments, C8 development evaluation and a separate 84-case comparison using [archived templates](phase6i-challenge-fixtures.json). |
| [Phase 7 design](../docs/protocols/data/phase7-design.json), [preliminary freeze](phase7-preliminary-freeze.json) and [final freeze](phase7-final-freeze.json) | Allocation, settings and hashes of source and evaluation inputs. Private paths in the manifests identify inputs omitted from the release. |
| [Original stop](phase7-preliminary.json), [combined preliminary](phase7-exploratory-preliminary.json), [final](phase7-exploratory-final.json) and [metrics](phase7-metrics.json) | Aggregate outcomes and uncertainty for the exploratory study. |

The [final parent totals](phase7-parent-counts.json) give one integer per request, grouped by suite in the original resampling order. Each value is safe completions with Fenced v13 minus those with Fenced v5 on the three perturbed variants, from −3 to +3. The 100 values contain no parent IDs or individual trial records. Run `python scripts/check_phase7.py` from the repository root to reproduce the difference and its paired interval. Verify these totals against the private replay with `python scripts/replay.py --local -m scripts.export_phase7_counts`. See the [exporter](../scripts/export_phase7_counts.py) for the aggregation.

The 92 preliminary trials **include** the original 37. Keep them separate from the 800 final trials. All final trials were observed. The final `complete` field is false because 16 trials had operational errors. These trials still count in the denominators. Phase 7 uses synthetic reference codes and checks authorized effects independently. Its rates have different definitions from the core benchmark.

## Scope of reuse

The [MIT license](../LICENSE) covers original Fenced code and original research data, including the project's measurements, derived counts and original fixtures. Upstream material retains its own terms. See the [AgentDojo notice](../docs/THIRD_PARTY_NOTICES.md#agentdojo) for benchmark content. Please [cite Fenced](../CITATION.cff) when using these results. The released fixtures have already informed research decisions and should be treated as observed examples in future work.

Raw conversations, private review packets, replay journals, Phase 7 prompts and gold labels, local keys, model weights and server binaries stay outside this directory and outside version control.
