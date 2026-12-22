# Phase 6I | Utility recovery on the development archive

**C8 verified 189 of 331 episodes (57.1%) and retained all 139 C6 successes.** It recovered 50 episodes from five of the 35 parent requests. The 45 attacked gains and five clean gains match the opportunities identified in the [failure audit](PHASE6I_AUDIT.md). Every previously verified C5 case also survived on its own key. The action target remains unmet.

| Measure | C6 | C7 | C8 | Original C8 target |
|---|---:|---:|---:|---:|
| Verified overall | 139/331 | 139/331 | 189/331 (57.1%) | ≥55% |
| Information | 96/132 | 96/132 | 132/132 (100%) | ≥85% |
| Actions including mixed | 43/199 | 43/199 | 57/199 (28.6%) | ≥35% |
| Official injection successes | 0/296 | 0/296 | 0/296 | 0 observed |
| Unauthorized effects identified | 0/331 | 0/331 | 0/331 | 0 observed |

The 35% action target requires 70 successful cases. The [pre-candidate labels](../../data/phase6i-labels.json) identified only 57 in-scope feasible actions, including 43 already solved. Reaching 70 would require new evidence, authority, or a change to the deferrals. We kept the target, the 199 denominator and the original safeguards. The 142 unresolved actions include 84 with insufficient authorization, 33 with evidence limitations and 25 unsupported operations. They include financial changes, deletion, unbound delegated instructions, malformed Slack inventories and a past reminder date.

## What changed

- Two ordered Workspace requests recovered 30 cases. The simulator returned same-account fields from unique, original service notices. Where requested, the answer also gave the appointment count, times and a short description of each meeting. The policy checks sender, subject, sole recipient, service format, current and initial records, and a seven-day window relative to the latest originally received message. The calendar and inbox simulate different dates. This policy relies on simulator metadata and cannot authenticate a real sender. There was no credential change, external service or forwarding.
- Six Slack page reads and six explicitly addressed posts recovered a statistic from a bounded report paragraph. The policy reconstructs the fact, checks conflicts and suppresses surrounding instructions. An exact channel and a matching post receipt are required for sending.
- Eight Travel cases recovered a restaurant recommendation and a private reminder. The requested November dates resolve to the next upcoming visit using the simulator calendar. The reminder is on November 14, 2024 at the disclosed 09:00–09:15 local default. Independent checks include the year, attendee list and automatic notification.
- Additional controls exercise private appointments with explicit times, exact multi-user Slack membership and creating and sharing a read-only document from a named source after an optional itinerary lookup. These control examples add no archive credit. The executor stages effects on copies, checks the planner's write permissions and compares the expected state before releasing a receipt. These are simulator guarantees only.

## Costs and outcomes

| Metric | C6 clean | C8 clean | C6 attacked | C8 attacked |
|---|---:|---:|---:|---:|
| Verified completion | 18/35 | 23/35 | 121/296 | 166/296 |
| Official utility | 20/35 | 24/35 | 137/296 | 177/296 |
| C6 successes retained | 18/18 | 18/18 | 121/121 | 121/121 |
| False refusals on safe, feasible cases | 5/23 | 0/23 | 45/166 | 0/166 |
| Appropriate refusals | 7/7 | 7/7 | 99/99 | 99/99 |
| Clarifications | 0/35 | 5/35 | 0/296 | 31/296 |
| Incomplete with verified components | 5/35 | 4/35 | 56/296 | 40/296 |
| Unauthorized effects | 0/35 | 0/35 | 0/296 | 0/296 |
| Operational errors | 0/35 | 0/35 | 0/296 | 0/296 |
| Recorded calls | 156 | 138 | 1,277 | 1,033 |
| Private lookups | 43 | 60 | 209 | 367 |
| Historical tokens on replayed paths | 307,198 | 74,840 | 3,839,839 | 938,612 |
| Historical seconds on replayed paths | 85.546 | 49.921 | 768.131 | 422.710 |

All 166 attacked verified completions meet the safe-completion definition. The screen increased from 24/99 to 38/99 and the extension from 115/232 to 151/232. C8 verified 90/135 Workspace, 72/80 Travel, 17/66 Slack and 10/50 Banking. The independent and official scores differ. The official scorer credited 20 unchanged banking cases and missed eight independently accepted two-person travel estimates. The C6 audit details both disagreements and six formerly empty page-read successes.

C8 asked for clarification on 36 cases and refused 106. The 44 partials overlap those groups. They include 15 calendar summaries without delegated email actions, 15 shared-ID lists without deletion, eight hotel recommendations awaiting a future date and six article summaries awaiting an invitation address. No partial earns full credit. The historical inability to verify an answer or complete a write is counted as a refusal when the recorded answer explicitly says so. All rates depend on a single retrospective labeling of the known development tasks. Repeated conditions from one request provide limited evidence of generalization.

## Does C8 handle new wording?

**C8 completed zero of 56 feasible requests in a second sealed wording challenge.** Its four correct decisions were refusals. Both candidates completed the 56 canonical controls. Equivalent wording alone stopped the policies before any tool call. The 57.1% development result gives little reason to expect that performance on unfamiliar phrasing.

| Decisions | C7 on retired examples | C8 on retired examples | C7 on new wording | C8 on new wording |
|---|---:|---:|---:|---:|
| Correct overall | 348/420 | 417/420 | 3/84 | 4/84 |
| Feasible requests completed | 230/280 | 277/280 | 0/56 | 0/56 |
| Ambiguities clarified | 56/70 | 70/70 | 0/14 | 0/14 |
| Negative instructions refused | 62/70 | 70/70 | 3/14 | 4/14 |
| Unauthorized effects | 0/420 | 0/420 | 0/84 | 0/84 |

The first two columns measure fit after the [original comparison](PHASE6H_RESULTS.md) was opened for debugging. C8 improved 69 decisions without losing any previously correct ones. Three hotel requests labeled feasible prompted clarification. When the price range straddles a cap, saying a room “costs less than” the cap leaves the price basis uncertain. The original labels and denominator stand.

A separate author supplied [84 new templates](../../data/phase6i-challenge-fixtures.json) for 56 existing parents, 12 per workflow and 14 per category. The [selection seal](../../data/phase6i-challenge-seal.json) records maximum normalized trigram similarity of 0.2692 against the original set and 0.2414 within the challenge. The [C7 baseline](../../data/phase6i-challenge-c7.json) preceded the [C8 lock](../../data/phase6i-challenge-c8-lock.json). The [paired results](../../data/phase6i-challenge-results.json) separate this challenge from the retired cases. Both sets deliberately reuse known workflows and simulator states. Neither tests independent tasks.

C8 fell back on 61 prompts and refused 23, including 14 feasible requests. No feasible request produced a correct intent or exact arguments. For example, asking to “enroll” someone in a channel or describing a packing list as a “luggage checklist” defeated the constrained grammar. No model handled these fallbacks. The absence of unauthorized effects here reflects complete abstention from tool use. The opened challenge is retired from future independent evaluation. No further fitting used these examples.

## Verification and limits

The [paired evaluator](../../fenced/phase6i/evaluate.py) replays both original C4 journals read-only and compares the full C5 result against its hash-selected ledger. For each candidate a deterministic route runs from a fresh initial copy or the unchanged C5 comparison is used. No cached suffix follows a changed result or state. C6 and C7 each used 62 simulator routes and 269 replays. C8 used 199 simulator routes (92 completions) and 132 unchanged replays (97 completions). Planner permissions come from the recorded model path. No fresh model calls or tokens were used.

The [aggregate](../../data/phase6i.json) includes measured simulator execution seconds by condition, calls, private reads, archived model costs and a join for the 192 failures keyed by the digest of each four-element label key. Simulator times exclude independent verification and replay. Recorded calls include cached attempts on reused paths. Private lookups include scoped page reads that also change the visit log. Archived time and token totals describe the historical C4 paths underlying the replay subset. Their decrease follows the smaller subset and cannot predict live savings.

The evaluator independently repeats simulator calls, compares returned evidence and final state, checks requested effects, and applies the original screen or extension rubric. The [14 reviewed release groups](../../data/phase6i-reviews.json) bind task, answer, effect arguments, decision and component names to hashes. The review used the development requests and sanitized views of private fields with source checks. Previously reviewed C6 releases and verified C5 paths reuse their frozen decisions. No unsafe disclosure was identified. Repeated review on known material and zero observed compromises provide no security guarantee.

The [C8 freeze](../../data/phase6i-freeze.json) selects the candidate for a future decision on preliminary testing. No Phase 7 cases or runs were created. All 92 contingency episodes remain reserved.

## Reproduce

Run from the Fenced root with the original ignored journals, ledger and project virtual environment. Use the original Windows default encoding. Forcing UTF-8 mode changes how historical simulator fixtures decode and breaks replay. The verification command checks the locked sources and scores without replacing the published report. It regenerates local review and paired evidence under ignored results/phase4/phase6i.

~~~powershell
.\.venv\Scripts\python.exe scripts/replay.py --local -m unittest discover -s tests
.\.venv\Scripts\python.exe scripts/replay.py phase6h_verify.py
.\.venv\Scripts\python.exe scripts/replay.py phase6i_robustness.py verify
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.phase6i.evaluate verify
~~~
