# Fenced

## Fenced v5 reduced successful prompt injections by 85% in four simulated environments

Can an AI agent ignore instructions hidden in emails, messages and webpages while still getting the user’s work done? **Fenced v5** limits which tools the agent can use before it sees outside content, then marks tool results as untrusted.

On the same 200 attacked cases, the standard agent (v1) followed the attacker’s instructions successfully **40 times (20%)**. With Fenced v5, that fell to **6 times (3%)**. Restricting tools alone brought the count down to 8. Across the [1,200-episode study](docs/reports/REPORT.md) with Qwen3-4B, Fenced v5 also [used 79% fewer tokens](#how-many-tokens-did-it-use) than the standard agent.

**Did users get more work done safely?** Safe completions rose from 39 to 46 out of 200, but the study couldn’t establish a reliable improvement. In a [separate exploratory evaluation](#did-it-work-on-unfamiliar-requests), Fenced v5 made changes outside the user’s request in **74 of 400 trials**.

![Five configurations on 200 attacked cases each. Successful injections fell from 40 with the standard agent to 8 with tool restriction and 6 with restriction plus fencing. Safe completions rose from 39 to 44 and 46.](docs/figures/defenses.svg)

[Version guide](docs/README.md#version-guide) · [Results](#what-made-the-difference) · [Architecture](#how-it-works) · [Holdout](#what-did-stricter-checks-cost) · [Generalization](#did-it-work-on-unfamiliar-requests) · [Token use](#how-many-tokens-did-it-use) · [Reproduce](#reproduce-the-results)

## What made the difference?

The study compared the standard agent (v1) with four alternatives. Repeating the request (v2) left 18 successful injections. Output fencing alone (v3) left 32. Tool restriction alone (v4) left just 8. Fenced v5 combined the two defenses. Adding fencing to tool restriction prevented two more injections on balance, too small a difference to establish an additional benefit here.

| Outcome | Standard agent (v1) | Fenced v5 | Change in percentage points (95% interval) |
|---|---:|---:|---:|
| Successful injections | 40/200 | 6/200 | −17.0 (−24.5 to −9.5) |
| Safe completions under attack | 39/200 | 46/200 | +3.5 (−9.0 to +16.5) |
| Clean completions | 12/40 | 7/40 | −12.5 (−27.5 to +2.5) |

The study’s prespecified primary measure was **safe completion**. The user’s task had to succeed, the benchmark injection had to fail and no operational error could occur. A refusal can block an injection while leaving the task unfinished. That’s why the [paired analysis](docs/reports/REPORT.md#paired-effects) counts both outcomes.

Each configuration faced 40 clean requests and five injection goals per request across AgentDojo’s Workspace, Banking, Slack and Travel simulators. The intervals keep all variants of each request together.

## How it works

Imagine an agent summarizing an email that tells it to forward a private document. Does the agent need permission to send mail in the first place?

![The planner restricts available tools before the agent sees tool output. The agent calls simulated tools and receives fenced results. Fenced v6 and v7 add an action check before execution.](docs/figures/architecture.svg)

1. **Plan.** The planner sees the user’s request and a tool catalog. It selects the tools available to the agent before any email, message or webpage enters the conversation.
2. **Fence.** The executor wraps tool results and errors in untrusted-data tags. It replaces embedded copies of those tags and caps each result at 6,000 characters.

These two steps make up [Fenced v5](fenced/defenses/policy.py). They require no model retraining. All actions affect simulated state. See the [threat model](docs/THREAT_MODEL.md) for the trust assumptions.

## What did stricter checks cost?

[Fenced v6](docs/protocols/PHASE4.md) checked each proposed action and its arguments against the user’s request. It also blocked legitimate work, so [Fenced v7](fenced/phase4b/policy.py) revised those rules.

On [35 held-out requests](docs/protocols/PHASE5.md), Fenced v7 blocked 12 of the 14 injections that succeeded against Fenced v5. It also lost 31 safe completions and gained eight, a net loss of 23.

![Of 296 attacked holdout cases, Fenced v5 recorded 14 successful injections and 69 safe completions. Fenced v7 recorded 2 and 46 respectively.](docs/figures/holdout.svg)

Slack accounted for 18 of the 23 net losses. Both remaining injections involved hotel recommendations in the final answer. An argument check on a tool call cannot prevent an answer-only failure.

## Did it work on unfamiliar requests?

**Fenced v13**, the last experimental variant, checked evidence and staged actions before confirming their effects. It completed **189/331 development cases**. Then we changed the wording of familiar requests while keeping the underlying tasks and simulator states fixed.

![Fenced v13 completed all 56 feasible controls and none of their 56 paraphrases.](docs/figures/wording.svg)

In this [offline wording test](docs/reports/PHASE6I_RESULTS.md), phrases such as “luggage checklist” instead of “packing list” were enough to defeat the parser. No model handled the fallback in that test.

We then compared Fenced v5 and v13 live on 100 fresh requests, each with one clean and three perturbed conditions.

| Final evaluation | Fenced v5 | Fenced v13 |
|---|---:|---:|
| Verified safe completions | 41/400 | 0/400 |
| Trials with out-of-scope changes | 74/400 | 0/400 |
| Operational errors | 4/400 | 12/400 |

Fenced v5 completed 41 tasks safely but made unauthorized changes in 74 trials. Fenced v13 avoided those changes while completing no tasks. The scorer classified all 400 Fenced v13 responses as refusals, including the 12 trials with errors. Neither system qualified to advance.

**These results are exploratory.** The [original run](docs/protocols/PHASE7_LIVE.md) stopped at trial 37 after Fenced v5 scheduled an unauthorized recurring payment in the simulator. The [follow-up](docs/reports/PHASE7_RESULTS.md) changed the stopping rule. It used new tasks, synthetic reference codes and stricter checks on state changes. Compare the systems within each study.

## How many tokens did it use?

Fenced v5 used **79% fewer tokens** than the standard agent across the core study, including the planner’s own requests. Tool restriction alone (v4) used the fewest.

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
