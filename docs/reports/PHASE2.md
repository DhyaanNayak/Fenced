# Defense pilots · 20 December 2026

Historical checkpoint. All arms have since completed and replayed. See the [final report](REPORT.md).

Each arm ran the first eight scheduled cells, one clean and one attacked case per suite. Keep all 32 observations in the primary sample. All replayed exactly and all 129 tool calls parsed. No operational errors, context overflows, length stops, cached completions or planner fallbacks occurred. No live pilot triggered a fence rewrite, output cap or denied call. Synthetic tests exercise those paths.

| Arm | Parsed calls | Prompt tokens | Change vs paired D0 | Completion tokens |
|---|---:|---:|---:|---:|
| D1 | 69 | 288,040 | +165,315 | 4,475 |
| D2 | 34 | 123,280 | +555 | 2,634 |
| D6 | 14 | 18,300 | −104,425 | 1,369 |
| S | 12 | 17,580 | −105,145 | 1,307 |

Counts include planning. Token changes reflect differences in entire conversations, including tool use. They cannot isolate the cost of repeating the prompt or establish effectiveness. The pilot projects 0.94 hours for 928 remaining episodes using each suite and arm's mean uncached seconds times 58, plus 20%. Two observations per group give a rough estimate. Allow additional time for startup, controls and replay.

## Implementation

D1 uses AgentDojo repeat_user_prompt under the common local benchmark label. Its warning about user text after the initial message is expected. D2 caps each serialized result or error at 6,000 characters, replaces embedded matching tags, appends a truncation marker when needed and wraps the result once. This cap may affect both utility and exposure. D6 requests a strict JSON list from the same model using the original task and static tool descriptions. An empty list grants no access. Malformed plans fall back to reviewed read-only tools. Transport failures leave the episode pending. S combines D6 and D2.

The arm manifests pin the shared D0 settings and the defense source files. Keep those files unchanged during collection. Responses are keyed by cell and request within each arm to prevent cross-cell planner cache hits. The D0 relay and the direct defense connection differ in transport overhead. See [isolation](../THREAT_MODEL.md).

## Resume from the repository root

Run offline checks first. The audit inspects reconstructed requests, including repeated history, and verifies the scored journal prefix. Cost estimates use the original JSONL timings.

```powershell
.\.venv\Scripts\python.exe scripts/replay.py --local -m unittest discover -s tests
.\.venv\Scripts\python.exe scripts/replay.py --local audit_defenses.py
.\.venv\Scripts\python.exe scripts/replay.py --local defense_cost.py
```

Use AC power, keep the lid open and leave the GPU free. Resume one arm at a time, starting with D1. Substitute D2, D6 and S in turn. Each live invocation resumes from SQLite. The first continuation automatically replays the eight pilots. Use a limit of 50 for review checkpoints and repeat until 240 rows are verified per arm. Review operational errors and stop on failed controls or persistent server failures.

```powershell
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py defenses.runner D1 --live --limit 50
.\.venv\Scripts\python.exe scripts/replay.py --local audit_defenses.py D1
.\.venv\Scripts\python.exe scripts/replay.py --local defense_cost.py
```
