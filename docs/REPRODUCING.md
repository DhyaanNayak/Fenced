# Reproducing the results

Run commands from the repository root. Choose the check that matches the evidence available to you.

## 1. Rebuild reports from public files

Python 3.12 and the standard library are sufficient. This check runs offline, writes to a temporary directory and leaves the repository unchanged.

```sh
python scripts/check_public.py
```

| Evidence | What the check does | What it cannot establish |
|---|---|---|
| [Core study](../REPORT.md) | Checks the 1,200 episode keys and safe completion flags, recomputes the paired analysis and compares the report and two charts. | Whether each original model response deserved its recorded score. |
| [Phase 5](../PHASE5.md) and [Phase 6](README.md#candidate-development) | Renders the holdout tables and five charts from archived counts. | Whether the original traces support every review decision. |
| [Phase 7](reports/PHASE7_RESULTS.md) | Recomputes the primary paired difference and interval from [parent totals](../data/phase7-parent-counts.json), checks the final chart, public manifests and trial totals. | Independent rescoring, verification of private files or reconstruction of other intervals from individual trials. |

To inspect the final comparison alone, run `python scripts/check_phase7.py`. It reproduces the original 10,000 draws and calculates the percentiles of the full bootstrap distribution. The [final report](reports/PHASE7_RESULTS.md#primary-comparison) explains why the endpoints differ slightly.

To regenerate individual outputs in place, run `python analyze_study.py`, `python phase5_report.py` or `python phase7_chart.py`. To check just the final chart without writing it, run `python phase7_chart.py --check`.

## 2. Run simulator tests without model weights

Use Windows x64 with Python 3.12 for the simulator checks. Some validation modules import Windows-specific libraries. The original simulator used the Windows default text encoding. Forcing UTF-8 mode for these tests can change fixture decoding.

In a fresh checkout, install the dependencies pinned in [uv.lock](../uv.lock). Installation can require network access. The tests run locally without a model server.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install uv==0.14.0
.\.venv\Scripts\uv.exe sync --locked --inexact
.\.venv\Scripts\python.exe -m scripts.public_tests
.\.venv\Scripts\python.exe phase6h_verify.py
.\.venv\Scripts\python.exe phase6i_robustness.py verify
```

The [public test entry point](../scripts/public_tests.py) excludes the three Phase 6D, 6E and 6F test modules whose setup reads private journals. In a checkout without those archives, the Phase 6G audit also skips one test. The last two commands verify 420 simulator fixtures and the separate 84-case wording challenge against archived results. They use no new inference.

## 3. Historical replay and local inference

The [Windows run guide](LOCAL_RUNS.md) covers the optional model download, pilots and baseline replay. Review the [threat model](../THREAT_MODEL.md) first. The original SQLite journals, response caches, raw outputs and Phase 7 evaluation materials are private. Installing the model cannot recreate those files.

With the original local archives and environment, these commands run the full test suite and verify the Phase 7 records offline.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m fenced.validation.runner preliminary verify
.\.venv\Scripts\python.exe phase7_explore.py verify
.\.venv\Scripts\python.exe phase7_metrics.py verify
.\.venv\Scripts\python.exe -m scripts.export_phase7_counts
```

The [original safety stop](../PHASE7_LIVE.md) and [follow-up](../PHASE7_EXPLORATORY.md) have separate records. Both task pools are retired. Preserve the paths and line endings in [.gitattributes](../.gitattributes) because the manifests bind exact bytes. Keep new study outputs separate from the historical journals.
