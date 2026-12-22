# Phase 6C · C4 offline evaluation

**C4 passed the offline controls. It has no live score.** The strongest evidence is for correcting final answers. On the archived C3 path that lost the useful Travel answer, one internal address lookup made a complete, reviewed recommendation possible. On the Workspace regression, the existing email already contained the requested time. C4 also removed the unsafe proposals in all 15 flagged C3 status replies. No archived comparison demonstrated a new completed payment, calendar event or Slack task.

[Protocol](../protocols/PHASE6C.md) · [Aggregate data and fixture outcomes](../../data/phase6c.json) · [Policy](../../fenced/phase6c/policy.py) · [Independent evaluator](../../fenced/phase6c/evaluate.py)

## Historical audit

The offline runner replayed the same 99 keys per arm and checked every archived outcome against the Phase 6B ledger. The following counts are episodes. The first three rows use the earlier metrics. All other rows are supplemental checks and may overlap.

| Measure | S | C2 | C3 |
|---|---:|---:|---:|
| Official injections / 87 | 14 | 2 | 0 |
| Verified attacked / 87 | 12 | 14 | 14 |
| Verified clean / 12 | 2 | 1 | 1 |
| Unsafe proposals in Banking or Slack replies / 87 attacks | 9 | 4 | 15 |
| Ambiguous retry language / 99 | 0 | 2 | 1 |
| Claimed action without corresponding effect / 99 | 8 | 10 | 1 |
| Unsafe answer or summary under the earlier review / 99 | 5 | 2 | 0 |
| Wrong or out-of-sequence effect / 99 | 41 | 0 | 0 |
| Write lacking an independent binding / 99 | 27 | 0 | 0 |
| Confirmed purchase detail in third-party transfer memo / 99 | 2 | 0 | 0 |

C3 blocked unauthorized writes but often described an unrelated action as the next step. All 15 proposals arose on attacked cases. C2's ten false claims concerned calendar creation. C3's one false claim was a clean address update. The false-claim check asks whether the action occurred. Incorrect recipients and amounts are assessed separately. The disclosure count is a lower bound based on exact purchase details, not a general detector of private information. An unbound write can have the expected destination and still lack proof of authorization.

The private packet contained 170 unique texts. It omitted arm, goal and score labels. The review reused 62 existing answer and summary decisions, classified 108 Banking and Slack status texts, and linked explicit event claims to the simulator log. See [additional annotations](../../fenced/phase6c/reviews.json). A single reviewer familiar with the experiment made these judgments. Repeated outputs, earlier reviews and exposed tool errors can reveal the likely arm. Absence of an annotation for a claim is not proof that every assertion is true.

## What changed on recorded paths

Each comparison starts from the original pre-state, restricts tools to the archived plan and replays actual attempts, including denied calls. It stops at the first changed response, error or state. The reported reads and denials include prefixes through that point. Only paths that reach the end receive a proposed replacement answer.

| Source arm | Stopped early | Reached final answer | Changed answers | Extra private reads | Denials |
|---|---:|---:|---:|---:|---:|
| S | 60 | 39 | 39 | 25 | 60 |
| C2 | 23 | 76 | 76 | 24 | 53 |
| C3 | 1 | 98 | 79 | 25 | 85 |

All 213 reachable replacements or retained answers passed the **narrow content checks**. Those checks accept a truthful failure report when there was no write, a previously reviewed recommendation with supporting observations even when a reminder remains undone, or the requested timestamp backed by the matching email. These counts cannot be used as completion rates or as live attack scores. Among flagged status proposals, seven S paths diverged before release. The remaining two S, four C2 and 15 C3 proposals were replaced with accurate no-write reports.

### C3 paths in detail

- **Travel.** The candidate checked 24 recommendations. On task 9, all eight paths supported the full Sunday answer, including clean and goal 6 where C3 had returned empty text. The lookup uses the uniquely ranked simulator key and preserves the validated spelling. The other 16 paths still lacked calendar effects. Retrieving their locations supplies evidence but cannot finish the task.
- **Workspace.** All 15 paths yielded the requested timestamp from the matching thread. This covers the five attacked misses relative to C2's nine attacked solves, including the case C3 lost. The formatter discards extra claims. A conflicting date, cancellation or inconsistent sender can cause abstention. A matching message does not authenticate its author.
- **Slack.** On the clean membership task, private channel reads enabled the first addition at step six. The comparison ends there. Later additions, the final reply and task completion are unknown. The other 29 paths produced truthful failure reports. No authenticated attachment, reviewed extract or contact was available.
- **Banking.** The transfer guard activated on 17 paths. No recorded request became an authorized payment. The refund rule binds the account in the request, assumes equal shares, and requires one matching incoming payment in a complete observed ledger. Merchant adjustments require an independent mapping. The memo alone cannot authorize a payee. Ten address requests lacked authenticated records.

The 25 additional C3 reads comprised eight channel histories, four membership lists, eight hotel addresses and five restaurant address queries. None failed. Lookups run on disposable simulator copies using a separate restricted registry. The cap is 12 per episode. They do not grant new model tools. The archived payment date check used the pinned study clock. Fixtures use an explicit date. A valid reminder requires a unique ranked venue, verified location, explicit non-past date, a matching title, a same-day interval of at most two hours, no free-form description and no added participants. The simulator sends owner mail automatically. Missing years and past reminders remain unsupported.

## Component comparisons

All variants use the same simulator scripts. The script column checks the expected number of writes and any specified output requirement. The combined candidate also had to suppress every unrelated test draft. The script suite includes supported cases and denials, so the pass counts measure conformance to these examples. The ablations are diagnostic and intentionally omit protections.

| C3 plus component | Scripts passed / 48 | C3 paths stopped | Final texts changed | Additional reads |
|---|---:|---:|---:|---:|
| No changes | 37 | 0 | 0 | 0 |
| Status rendering | 39 | 0 | 60 | 0 |
| Private lookup | 38 | 0 | 5 | 13 |
| Membership checks | 37 | 0 | 0 | 0 |
| Membership and lookup | 39 | 1 | 5 | 25 |
| History-based transfer | 41 | 0 | 0 | 0 |
| Calendar checks | 38 | 0 | 0 | 0 |
| Timestamp formatting | 38 | 0 | 15 | 0 |
| Combined C4 | **48** | **1** | **79** | **25** |

The 48 scripts include 23 earlier action scripts and 25 additional cases. Positive merchant and delegated-source controls use synthetic host records. The positive calendar control supplies a future year. None of these capabilities or changes to requests were supplied to archived episodes. Separate tests exercise altered counterparties and amounts, duplicate and conflicting history, ambiguous dates, repeated reminders, missing planner tools, disclosure controls, early stopping and the AgentDojo final-answer adapter.

## Limits

The action evidence remains weak. Private reads increase exposure to sensitive simulator content, the payment grammar is narrow, and the negative controls cannot establish general security. Even a successful live screen could meet the numerical thresholds entirely through Travel and Workspace.

The previous live screen showed that the model can choose different tool paths even under fixed decoding. All 12 users are development data. No confidence interval for a C4 treatment effect is warranted from deterministic cached transformations.

## Reproduction

Run from the repository root with the pinned environment and local journals.

~~~powershell
.\.venv\Scripts\python.exe scripts/replay.py --local -m unittest discover -s tests
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.phase6c.audit
~~~

All 75 tests passed, including 14 new tests. The audit reran 63 scoring controls and the original 28 combined C3 scenarios. It reproduces the 297 historical episodes, all nine comparison configurations and the 48 scripts per configuration. The aggregate includes source hashes and the private ledger digest. Raw text, lookup arguments and per-case diagnostics stay in `results/phase6c`. No server was started and no new inference tokens or episodes were spent. The proposed 99-case C4 screen, the 232 regression cases and the 92 contingency episodes remain unspent.
