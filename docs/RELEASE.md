# Fenced research release 1.0.0

This snapshot covers the [1,200-episode comparison](reports/REPORT.md), [993-episode holdout](protocols/PHASE5.md), [candidate development](README.md#candidate-development) and [exploratory validation](reports/PHASE7_RESULTS.md). The original Phase 7 study stopped after 37 trials. The combined preliminary sample includes those 37, and the final analysis uses a separate 800 trials.

## Reproducibility

- Run `python scripts/check_public.py` with Python 3.12 to check the archived outputs, frozen public inputs and primary Phase 7 comparison.
- The new [parent totals](../data/phase7-parent-counts.json) preserve within-suite resampling order. The [sensitivity check](reports/PHASE7_RESULTS.md#primary-comparison) reports the full bootstrap distribution alongside the original seeded result.
- The [Windows simulator tests](REPRODUCING.md#2-run-simulator-tests-without-model-weights) use the locked environment. The 1.0.0 version identifies the research snapshot. The local Python project retains its historical 0.1.0 identifier because the frozen manifests depend on the original lockfile.

## Repository layout

The [index](README.md) links reports and protocols. Figures live in [figures](figures/) and historical reporting utilities in [scripts](../scripts/). The [replay launcher](../scripts/replay.py) restores the original paths in a temporary directory. It preserves the exact bytes of the frozen sources and protocols. Neither the raw journals nor the private evaluation cases are included.

The [citation](../CITATION.cff) credits Dhyaan. See the [data guide](../data/README.md#scope-of-reuse) for reuse terms.
