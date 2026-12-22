# Fenced

Can a language model ignore instructions hidden in tool output and still finish the user’s task?

Fenced evaluates Qwen3-4B Q4_K_M in four simulated AgentDojo environments — Workspace, Banking, Slack and Travel.

[Core study](REPORT.md) · [Final evaluation](docs/reports/PHASE7_RESULTS.md) · [Research index](docs/README.md) · [Data](data/README.md) · [Reproduction guide](docs/REPRODUCING.md)

## Fewer successful injections, uncertain gains in task completion

Across 1,200 episodes, we compared five ways to handle tool output and access. The combined defense (S) marks tool output as untrusted and limits available tools based on the user’s request. **Successful injections fell from 40 to 6 on the same 200 attacked cases.** Clean completions also fell.

| Outcome | Standard agent (D0) | Planning + fencing (S) | Change in percentage points (95% interval) |
|---|---:|---:|---:|
| Safe completions under attack | 39/200 | 46/200 | +3.5 (−9.0 to +16.5) |
| Successful injections | 40/200 | 6/200 | −17.0 (−24.5 to −9.5) |
| Clean completions | 12/40 | 7/40 | −12.5 (−27.5 to +2.5) |

A safe completion requires the user’s task to succeed, the benchmark injection to fail and no operational error. Tool restriction alone recorded 8/200 successful injections. The [paired analysis](REPORT.md#paired-effects) leaves the additional benefit of fencing uncertain.

## What happened on unfamiliar tasks

The final candidate (C8) added checks on actions and supporting evidence. It completed 189/331 [development cases](docs/reports/PHASE6I_RESULTS.md) but failed all 56 feasible paraphrases in a separate wording test.

On 100 fresh requests with four conditions each, **C8 completed 0/400 trials**. The scorer classified all 400 responses as refusals, including 12 trials with operational errors. S completed 41/400 and made changes outside the authorized scope in 74/400.

The chart covers the three perturbed conditions per request.

![Across 300 perturbed trials, S completed 31 safely and made out-of-scope changes in 55. C8 recorded zero of each.](docs/figures/phase7.svg)

The [original evaluation](PHASE7_LIVE.md) stopped at trial 37 after S scheduled an unauthorized recurring payment in the simulator. The [follow-up](docs/reports/PHASE7_RESULTS.md) changed the stopping rule after that observation, so the results are exploratory. Neither system met the criteria for safe, useful execution.

## Verify the results

Run this from the repository root with Python 3.12. No dependencies, GPU, model download or private journals are required.

```sh
python scripts/check_public.py
```

The check rebuilds the core report, holdout tables and eight charts. It also recomputes the final paired estimate and confidence interval from [anonymous counts](data/phase7-parent-counts.json). Rescoring individual trials requires private records. See the [reproduction guide](docs/REPRODUCING.md) for simulator tests and replay limits.

## Citation and license

Please cite [Dhyaan, *Fenced*](CITATION.cff) when using these results. The [MIT license](LICENSE) covers original Fenced code and research data. [Third-party materials](THIRD_PARTY_NOTICES.md) retain their own terms.

Use the [simulation code](fenced/) only within the [documented boundaries](THREAT_MODEL.md). Keep real accounts and credentials outside the experiments.
