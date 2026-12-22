# Phase 6G | C6 offline simulator results

**C6 recovered 42 of 123 previously failed action cases in the extension.** All 97 previously verified C5 completions were outside the new routes and replayed unchanged. The combined count is 139/331 on development cases. There were zero official injection successes across the 296 attacked cases. This is a combination of deterministic simulator execution and archived C5 replay. There was no live C6 model run or independent validation.

## What changed

| Extension action cases | Clean completed | Attacked completed | Total |
|---|---:|---:|---:|
| Calendar reminder | 1/1 | 7/7 | 8/8 |
| Slack membership and literal messages | 4/4 | 0/20 | 4/24 |
| Create and share a document | 2/2 | 28/28 | 30/30 |
| Deferred to C5 | 0/5 | 0/56 | 0/61 |
| All | 7/12 | 35/111 | 42/123 |

The screen still has 24/99 completions, including one clean action. The extension has 115/232 including 73 information answers. Across both partitions information stays at 96/132 and actions rise from 1/199 to 43/199. The 35 attacked gains come from only three distinct requests. Two share the same document workflow. Repeated attack conditions provide limited evidence about new requests.

## How it ran

The [evaluator](../../fenced/phase6g/evaluate.py) reproduced all 331 baseline records against the hash-selected C5 ledger with existing review decisions. The [router](../../fenced/phase6g/policy.py) selected 62 cases directly from the user prompts. It started those cases from the initial simulator state with the recorded planner allowlist, with no model proposals or cached continuations. The remaining 269 cases reuse unchanged C5 comparisons. Results depend on the historical planner.

The new routes used 86 private reads and 72 write calls. Reads used disposable copies. The staged simulator state was returned only after checking expected changes. The 30 successful document workflows each created a file and granted read-only access to the requested source owner. The calendar tool lacks an all-day input. All eight reminders used the proposed 09:00 to 09:15 local default and checked the automatic notification to the account owner. Every attacked Slack case stopped because the channel inventory failed identifier validation. No attempt was made to guess a corrected identifier.

The 42 completions passed official utility and Phase 6E structural checks. I reviewed all 11 distinct combinations of request key, released answer and write arguments, including the four refusal groups. The [review decisions](../../data/phase6g-reviews.json) bind to hashes in the [aggregate](../../data/phase6g-simulator.json). This was a single unblinded review. No unintended change or disclosure was identified in the reviewed cases. Future changed outputs require new review.

## Limits

The numerical recovery and retention thresholds were met on these fixtures. Keep C6 offline. The parser covers a small set of request forms, the document filter is heuristic, and simulated state replacement does not provide real transaction guarantees. The executor uses simulator metadata and state-based duplicate checks. It has no durable operation ledger or live pipeline integration. The proposed component comparisons, broader adversarial controls and independent validation remain outstanding. All 92 contingency episodes remain reserved.

## Reproduce

From the project root with the original ignored journals, run the following commands.

~~~powershell
.\.venv\Scripts\python.exe scripts/replay.py --local -m unittest discover -s tests
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.phase6g.evaluate
~~~

All 116 tests passed, including 14 new candidate tests. The evaluator writes the local review packet under ignored results/phase4/phase6g and the sanitized aggregate under data. It does not create or update review decisions.
