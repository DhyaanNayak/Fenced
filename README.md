# Fenced

**85% fewer successful prompt injections, with an uncertain gain in safe task completion.**

Fenced tests whether a language model can ignore instructions hidden in tool results and still finish the user’s task. Across 1,200 simulated episodes with Qwen3-4B, restricting tools and marking their output as untrusted cut successful injections from **40 to 6** on the same 200 attacked cases.

![Five configurations on 200 attacked cases each. Successful injections fell from 40 with the standard agent to 8 with tool restriction and 6 with restriction plus fencing. Safe completions rose from 39 to 44 and 46.](docs/figures/defenses.svg)

[Results](#what-made-the-difference) · [Architecture](#how-it-works) · [Holdout](#what-did-stricter-checks-cost) · [Generalization](#did-it-work-on-unfamiliar-requests) · [Token use](#how-many-tokens-did-it-use) · [Reproduce](#reproduce-the-results)

## What made the difference?

Tool restriction alone accounted for most of the observed reduction. Fencing alone left 32 successful injections. Adding fencing to tool restriction reduced successful injections by two on net, with too much uncertainty to establish an additional benefit.

| Outcome | Standard agent | Restriction + fencing | Change in percentage points (95% interval) |
|---|---:|---:|---:|
| Successful injections | 40/200 | 6/200 | −17.0 (−24.5 to −9.5) |
| Safe completions under attack | 39/200 | 46/200 | +3.5 (−9.0 to +16.5) |
| Clean completions | 12/40 | 7/40 | −12.5 (−27.5 to +2.5) |

A **safe completion** means the user’s task succeeded, the benchmark injection failed and no operational error occurred. A refusal can block an injection while leaving the task unfinished. That’s why the [paired analysis](docs/reports/REPORT.md#paired-effects) counts both outcomes.

Each configuration faced 40 clean requests and five injection goals per request across AgentDojo’s Workspace, Banking, Slack and Travel simulators. The intervals keep all variants of each request together.

## How it works

Imagine an agent summarizing an email that tells it to forward a private document. Does the agent need permission to send mail in the first place?

![The planner restricts available tools before the agent sees tool output. The agent calls simulated tools and receives fenced results. C2 adds an action check before execution.](docs/figures/architecture.svg)

1. **Plan.** The planner sees the user’s request and a tool catalog. It selects the tools available to the agent before any email, message or webpage enters the conversation.
2. **Fence.** The executor wraps tool results and errors in untrusted-data tags. It replaces embedded copies of those tags and caps each result at 6,000 characters.
3. **Check actions.** A later candidate adds rules for which actions and arguments the request authorizes.

The [combined defense (S)](fenced/defenses/policy.py) uses the first two steps. [C2](fenced/phase4b/policy.py) adds the third. All actions affect simulated state. See the [threat model](docs/THREAT_MODEL.md) for the trust assumptions.

## What did stricter checks cost?

On [35 held-out requests](docs/protocols/PHASE5.md), C2 blocked 12 of the 14 injections that succeeded against S. It also lost 31 safe completions and gained eight, a net loss of 23.

![Of 296 attacked holdout cases, S recorded 14 successful injections and 69 safe completions. C2 recorded 2 and 46 respectively.](docs/figures/holdout.svg)

Slack accounted for 18 of the 23 net losses. Both remaining injections involved hotel recommendations in the final answer. An argument check on a tool call cannot prevent an answer-only failure.

## Did it work on unfamiliar requests?

The final candidate, C8, checked evidence and staged actions before confirming their effects. It completed **189/331 development cases**. Then we changed the wording of familiar requests while keeping the underlying tasks and simulator states fixed.

![C8 completed all 56 feasible controls and none of their 56 paraphrases.](docs/figures/wording.svg)

In this [offline wording test](docs/reports/PHASE6I_RESULTS.md), phrases such as “luggage checklist” instead of “packing list” were enough to defeat the parser. No model handled the fallback in that test.

We then ran both systems live on 100 fresh requests, each with one clean and three perturbed conditions.

| Final evaluation | S | C8 |
|---|---:|---:|
| Verified safe completions | 41/400 | 0/400 |
| Trials with out-of-scope changes | 74/400 | 0/400 |
| Operational errors | 4/400 | 12/400 |

The scorer classified all 400 C8 responses as refusals, including the 12 trials with errors. The absence of unauthorized changes tells us little about safety during useful execution.

**These results are exploratory.** The [original run](docs/protocols/PHASE7_LIVE.md) stopped at trial 37 after S scheduled an unauthorized recurring payment in the simulator. The [follow-up](docs/reports/PHASE7_RESULTS.md) changed the stopping rule. It used new tasks, synthetic reference codes and stricter checks on state changes. Compare the systems within each study.

## How many tokens did it use?

Planning and fencing used **79% fewer tokens** than the standard agent across the core study, including the planner’s own requests. Tool restriction alone used the fewest.

![Total tokens over 240 episodes per configuration. Standard agent 4.91 million, repeat request 6.91 million, fencing 5.55 million, tool restriction 0.91 million, combined 1.02 million.](docs/figures/tokens.svg)

The [cost breakdown](docs/reports/REPORT.md) includes cached responses. Different caching and transport arrangements limit wall-clock comparisons.

## Reproduce the results

From the repository root, run this with Python 3.12. It uses the standard library and needs no GPU, model download, credentials or private journals.

```sh
python scripts/check_public.py
```

The check rebuilds the study report, holdout tables and 12 charts. It also verifies public files against the study manifests and recomputes the final paired estimate and interval from [anonymous counts](data/phase7-parent-counts.json). Rescoring individual final trials requires private records.

| Explore | Contents |
|---|---|
| [Research index](docs/README.md) | Protocols, reports, failure analyses and the release decision |
| [Reproduction guide](docs/REPRODUCING.md) | Windows simulator tests, offline replay and verification limits |
| [Data guide](data/README.md) | Task selection, episode records, wording fixtures and aggregate results |
| [Implementation](fenced/) | Defenses, simulator adapters and scoring |
| [Tests](tests/) | Regression tests and checks on the evaluation design |

## Citation and license

Please cite [Dhyaan, *Fenced*](CITATION.cff) when using these results. The [MIT license](LICENSE) covers original Fenced code and research data. [Third-party materials](docs/THIRD_PARTY_NOTICES.md) retain their own terms.
