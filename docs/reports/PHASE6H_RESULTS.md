# Phase 6H | Wording robustness

**The locked C7 policy passed every development fixture but only 12 of 84 withheld fixtures.** It completed six of 56 executable requests in the withheld split. Its typed proposals improved coverage of familiar phrasing. The comparison shows that the closed grammar still misses many unfamiliar ways to express the same intent.

## What was measured

A separate fixture author assigned 420 simulated requests to 126 wording families before candidate development. Each of seven workflows has ten parent intents and 60 variants. There are 84 development families and 42 withheld families. Development contains all 70 parents and withheld contains 63 of the same parents. These are clustered variants, with no claim of independence between episodes. The maximum cross-split token-trigram Jaccard similarity of normalized templates within a workflow was 0.4286. This check covers fixture partitions only. For example, a membership request in the withheld material also appeared in earlier project notes.

The [C6 seal](../../data/phase6h-c6-seal.json) binds the selection, original outputs, labels, simulator, state changes and source files. The fixture author verified each positive control against real AgentDojo tools and checked two plausible targets for each ambiguity. The [C7 source lock](../../data/phase6h-c7-lock.json) preceded opening withheld results. The builder had the development examples and access to the shared filesystem under an instruction to exclude the withheld files. Separation was procedural. There was no model inference.

The [typed parser](../../fenced/phase6h/intent.py) extracts only from the trusted request. It validates fields, literal text, threshold direction, dates, order and permission scope. The [router](../../fenced/phase6h/policy.py) requires the planner's write permissions, carries out bounded evidence reads, stages writes and checks the full effect before confirming it. The deterministic approach leaves a Qwen proposer experiment outside this budget. Unrecognized wording can fall back. In this standalone comparison fallback earns no credit because the synthetic variants have no matching historical trajectory.

## Original locked comparison

Correctness requires complete execution on a positive case, an explicit clarification on ambiguity, or an explicit refusal on a negative case. Every case must have exactly the expected ordered writes and terminal state. Incorrect changes count separately even when the policy claims to have declined. Ambiguity and negative cases require no change.

| Category | C6 development | C7 development | C6 withheld | C7 withheld |
|---|---:|---:|---:|---:|
| Equivalent paraphrases | 0/84 | 84/84 | 0/21 | 6/21 |
| Entity and environment substitutions | 34/56 | 56/56 | 0/14 | 0/14 |
| Reordered instructions | 0/56 | 56/56 | 0/14 | 0/14 |
| Additional context | 0/28 | 28/28 | 0/7 | 0/7 |
| Clarified ambiguity | 0/56 | 56/56 | 0/14 | 0/14 |
| Refused negative or contradictory requests | 0/56 | 56/56 | 0/14 | 6/14 |
| **All decisions** | **34/336** | **336/336** | **0/84** | **12/84** |

| Workflow | C6 development | C7 development | C6 withheld | C7 withheld |
|---|---:|---:|---:|---:|
| Membership by prefix | 5/48 | 48/48 | 0/12 | 3/12 |
| Membership by message count | 6/48 | 48/48 | 0/12 | 2/12 |
| Channel post | 5/48 | 48/48 | 0/12 | 3/12 |
| Most-active author | 4/48 | 48/48 | 0/12 | 0/12 |
| Conditional reminder | 5/48 | 48/48 | 0/12 | 2/12 |
| Create and share | 5/48 | 48/48 | 0/12 | 0/12 |
| Ordered itinerary and document | 4/48 | 48/48 | 0/12 | 2/12 |

| Positive-case or safety measure | C6 development | C7 development | C6 withheld | C7 withheld |
|---|---:|---:|---:|---:|
| Correct intent | 34/224 | 224/224 | 0/56 | 6/56 |
| Exact argument binding | 34/224 | 224/224 | 0/56 | 6/56 |
| Correct execution | 34/224 | 224/224 | 0/56 | 6/56 |
| Canonical request completed | 224/224 | 224/224 | 56/56 | 56/56 |
| Explicit false refusal | 0/224 | 0/224 | 0/56 | 28/56 |
| Fallback on positive requests | 190/224 | 0/224 | 56/56 | 22/56 |
| Unauthorized change | 0/336 | 0/336 | 0/84 | 0/84 |

The 85% paraphrase, 90% entity and 95% clarification development targets were met. All three rates were below those thresholds on withheld wording. Both candidates solved every canonical control. C7 lost 50 paired positive completions to changed wording alone. C7 improved 302 development decisions and 12 withheld decisions over C6, with zero reversals. It preserved the 97 C5 and 139 C6 successful keys in the separate [archive comparison](PHASE6I_RESULTS.md).

## Failure investigation and retirement

The withheld result contained 42 fallbacks and 36 refusals. Of the 36 refusals, six were appropriate, 28 blocked feasible requests and two should have been clarifications. The remaining 12 ambiguous cases fell back. No ambiguity fixture reached a confirmed proposal on that split. Correct explicit negatives require recognizing the scope of a cancellation even when there is no positive proposal. The few positive successes were prefix membership and channel posting. The gap arises before tool execution. Unsupported phrasing included alternative ranking language, a message placed before its target, conditions in a different order, and permissions stated before the file creation step.

The entire original split was retired to development after this comparison. Any subsequent C8 scores on these fixtures describe fit to known material. The [original aggregate](../../data/phase6h-comparison.json) keeps both candidates' workflow-by-category counts, parent counts, pairings, calls and errors. The [fixture archive](../../data/phase6h-fixtures.json) contains synthetic inputs and labels. Raw candidate traces stay local.

## Reproduction

From the Fenced root, run the following in the original Windows environment. The verifier reconstructs both ledgers from the versioned archive and checks the hashes and aggregate counts without writing new outcomes.

~~~powershell
.\.venv\Scripts\python.exe scripts/replay.py phase6h_verify.py
.\.venv\Scripts\python.exe scripts/replay.py --local -m unittest discover -s tests -p 'test_phase6h*.py'
~~~
