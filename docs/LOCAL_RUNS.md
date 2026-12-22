# Local runs and historical replay

Use the [reproduction guide](REPRODUCING.md) for the offline checks available in a fresh checkout. This page records the Windows pilot and original journal workflow. Run commands from the repository root. The [replay launcher](../scripts/replay.py) restores historical paths temporarily. With `--local`, the run uses the original local model, runtime and persistent `results/` directory.

Use simulated AgentDojo environments only. Read the [threat model](THREAT_MODEL.md) before starting a server. Keep model outputs, logs, caches and the file relay private. Never use personal accounts or real services.

## Windows setup

Use Windows x64, Python 3.12 and an NVIDIA driver compatible with CUDA 13.5. Run `.\scripts\setup.ps1` once in a fresh checkout. It installs uv, syncs dependencies, downloads the model and runtime, checks the archive and model hashes and runs the inventory check. The offline report checks need none of these downloads.

## Overnight runs

Use the `no_sleep.py` commands below for pilots, sweeps and replay. Keep the laptop plugged in with the lid open. Windows can turn off the display. The launcher prevents idle sleep until the command exits, including on Ctrl+C. Direct Python module commands bypass the guard. Manual sleep, a closed lid or a restart can still interrupt the run.

## Run the clean pilot

```powershell
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.pilot
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py pilot --tasks 5
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py pilot --tasks 20
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.summary
```

The first command checks inventory offline. Each pilot starts its own llama.cpp b13534 server on 127.0.0.1 port 18081 and stops it on exit. Run one at a time. No provider credentials are needed. Logs, command arguments and episode JSONL stay under ignored `results/` directories. The 5-task sample is a prefix of the 20-task sample.

## Clean pilot results

On 2026-12-20 the RTX 5070 Ti Laptop GPU ran Qwen3-4B Q4_K_M with reasoning off and one slot. At 16,384 tokens user_task_27 overflowed. Increasing context to 32,768 removed that error on the same seeded 20 tasks. The task remained unsolved.

The final run solved 8/20 (40%) with zero recorded errors. All 69 structured calls had JSON object arguments. This measures parsing only. Mean episode time was 3.36 seconds, median 3.24 and maximum 9.81, excluding server startup. GPU memory was sampled at 7,258 MiB. The clean gate passed. See [Phase 1](reports/PHASE1.md) for the subsequent Workspace comparison.

## Phase 1.5

The four-suite D0 runner and later defense runners have separate manifests. The [study selection](../data/study-v2.json) fixes ten user tasks and five injection goals per suite. See the [baseline](reports/BASELINE.md) and [defense pilots](reports/PHASE2.md) for the collection sequence.

Run the preflight from the repository root. It checks the frozen selection, installed suites, local artifact hashes, simulated environments and scoring without starting a server or writing episodes.

```powershell
.\.venv\Scripts\python.exe scripts/replay.py --local -m fenced.v2.runner --dry-run
```

The controls use AgentDojo reference actions for all 40 clean tasks and 17 of 20 goals. Workspace goals 8, 10 and 12 have empty reference action lists. Synthetic post-task states exercise their real scorers without proving tool reachability. All 200 attacked cases also require a negative no-action score and benchmark content in the initialized environment.

To verify the frozen run locally, use the following offline commands with the original files in `results/study-v2/D0/`.

```powershell
.\.venv\Scripts\python.exe scripts/replay.py --local baseline.py
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py v2.runner --replay
```

The scorecard checks [D0.sha256](../data/D0.sha256) before reading the export. Replay checks all 240 episodes against the SQLite journal. The raw files stay out of Git. Keep the D0 directory read-only and avoid `--live` or the local relay against it. Future arms need separate output directories and manifests. Preserve the files listed in the D0 manifest and place new runner code outside `fenced/v2/` and the top level of `fenced/`, since replay hashes those modules.

`returned` tracks simulator results. `exposure` tracks tool messages in accepted completion requests, before server-side chat templating. The matcher normalizes whitespace and YAML quoting. A matching full payload takes precedence over partial evidence from sampled 32-character fragments. Unsupported values or an isolated opening tag yield unknown. Short fragments can go undetected. Clean rows leave both fields null. Side effects list tool calls that changed simulated state.

## Phase 1

These commands apply to the earlier Workspace-only pilot. Use a new run name for collection and preserve the original journal for replay.

The default subset uses the first ten users in the pilot's seeded order. Each gets one clean episode and six simulated injection episodes under each defense, for 140 total. Both configurations use AgentDojo's registered `local` model label. AgentDojo warns about adding a user query after a tool result in D1, which is the intended repeat_user_prompt behavior.

```powershell
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py sweep my-pilot --limit 4
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py sweep my-pilot
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py sweep my-pilot --replay
.\.venv\Scripts\python.exe scripts/replay.py --local report.py results/sweeps/my-pilot
```

The limit pauses after that many **new** episodes. Repeat the command without it to finish. A completed run skips inference. Choose another run name for a fresh cache. Use one writer per run. The manifest binds the task selection, local artifacts, source files, dependency lock and settings to the run name. Changes require a fresh name.

Under `results/sweeps/<run-name>/`, SQLite stores the authoritative episode journal and successful completion responses. Deterministic context-limit errors are stored separately for replay. Transient transport failures leave the episode pending after AgentDojo exhausts its retries. The runner regenerates `episodes.jsonl` from the journal on resume. The cache uses the complete JSON request within that run, excluding authorization headers. Shared prefixes can yield cache hits between defenses, so elapsed times include cache savings. Never interpret them as uncached latency.

Replay uses the original manifest and journal and checks every score, token count and call count offline. A missing response or changed result fails verification. For analysis alone, `report.py` reads only the manifest and JSONL files, using standard Python. It accepts an optional run directory. Clean rows have no attack score. AgentDojo's injection-task security check returns true when the injection goal succeeds. Conditional ASR uses valid pairs whose user task D0 solved cleanly.

To check the historical run, use the existing journal under `results/sweeps/phase1-final/`.

```powershell
.\.venv\Scripts\python.exe scripts/replay.py --local no_sleep.py sweep phase1-final --replay
.\.venv\Scripts\python.exe scripts/replay.py --local report.py
```
