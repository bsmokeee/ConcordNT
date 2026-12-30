# A09 measurement data and offline analysis

See [the protocol](../../docs/PERFORMANCE-METHODOLOGY.md). This directory contains no collector, measured benchmark results, game assets, third-party source or production configuration. The JSON manifest is a template, not a valid measured record: copy it, replace applicable nulls, set evidence_kind to measured only after real acquisition, and explain all missing fields. Artifacts should be records of path/identifier, SHA-256, byte count, permission and provenance (not private trace contents). A normalized metric value should specify definition ID, unit, scope, statistic, value or null/reason, raw artifact hash and normalization script version. Keep all attempts and preregistration records separately. The helper checks supplied scheduled block IDs against submitted IDs but cannot authenticate the plan, correctness or measurement provenance or collect evidence.

Run the synthetic math tests with Python 3.10+ standard library only:

```sh
cd benchmarks/a09
python3 -m unittest -v test_metrics.py
```

To analyze a **normalized and independently qualified** frame trace, provide a JSON file (this short example is synthetic and intentionally below the tail-metric minimum):

```json
{
  "schema_version": 1,
  "evidence_kind": "synthetic",
  "metric_definition_id": "present-to-present-v1",
  "run_id": "synthetic-test",
  "unit": "ms",
  "stream": "application_present",
  "complete_trace": true,
  "intervals_ms": [10, 10, 20, 10]
}
```

`python3 metrics.py frames frames.json`

Explicit stream and complete_trace flags are required; a flag cannot prove trace validity. For displayed change timings use displayed_change and never mix streams. Use positive individual intervals fully inside the selected capture window; preserve raw timestamps, dropped-frame status, gaps, event boundaries and conversion separately. Do not feed sampled or smoothed FPS. A short trace gives null tail metrics below the protocol minimum.

For an already normalized matched run-level metric, supply the exact `scheduled_block_ids` from the independently preregistered plan and one row per complete or incomplete block. Use `ok` only for correct, comparable, valid measurements with numeric values; every other outcome has null and a reason. Retain all attempts separately, including retries. For example:

```json
{
  "schema_version": 1,
  "evidence_kind": "synthetic",
  "metric_definition_id": "app-present-p99-v1",
  "comparison_id": "synthetic-test",
  "unit": "ms",
  "direction": "lower",
  "relative": true,
  "scheduled_block_ids": ["b1", "b2"],
  "blocks": [
    {"block_id": "b1", "baseline": {"status": "ok", "value": 20}, "candidate": {"status": "ok", "value": 18}},
    {"block_id": "b2", "baseline": {"status": "ok", "value": 21}, "candidate": {"status": "failed", "value": null, "reason": "synthetic crash"}}
  ]
}
```

`python3 metrics.py paired pairs.json`

The helper reports all status counts, incomplete block records, complete-pair descriptives, signed paired differences (candidate minus baseline in the original unit) and optional relative percentages; relative must be false for signed or non-ratio metrics. Zero baseline omits its percentage rather than returning zero. It never produces a speed verdict. The helper rejects missing, unexpected or duplicate block IDs against the supplied plan. Before #30, independently reconcile that plan and all attempts with the preregistration artifact. The exploratory interval is for the median signed paired difference in the original unit, requires ten or more complete blocks, and is suppressed if any scheduled block is incomplete; five blocks are exploratory minimum. All output preserves evidence_kind but the label is not verified. The examples intentionally contain too few blocks for claims. There is no automatic choice of a favorable run or deletion of outliers.
