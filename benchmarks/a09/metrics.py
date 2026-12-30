"""Original offline A09 analysis helper. No system collection or performance claims."""
import argparse
import json
import math
import random
import statistics
import sys

STATUSES = {"ok", "failed", "invalid", "unsupported", "vendor_blocked", "not_run"}
SEED = 20261229
BOOTSTRAP_DRAWS = 10_000


def number(x, *, positive=False):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError("Expected a finite numeric value")
    if positive and x <= 0:
        raise ValueError("Intervals must be positive")
    return float(x)


def quantile(seq, q):
    if not seq or not 0 <= q <= 1:
        raise ValueError("Quantile requires data and 0 <= q <= 1")
    values = sorted(number(x) for x in seq)
    pos = (len(values) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return values[lo] + (pos - lo) * (values[hi] - values[lo])


def describe(seq):
    if not seq:
        return {"n": 0, "min": None, "p25": None, "median": None,
                "p75": None, "max": None}
    return {"n": len(seq), "min": min(seq), "p25": quantile(seq, .25),
            "median": quantile(seq, .5), "p75": quantile(seq, .75),
            "max": max(seq)}


def frames(intervals):
    if not isinstance(intervals, list) or not intervals:
        raise ValueError("No complete frame intervals")
    seq = sorted(number(x, positive=True) for x in intervals)
    n = len(seq)
    tail = math.ceil(.01 * n)
    return {"n": n, "interval_total_ms": math.fsum(seq),
            "fps": 1000 * n / math.fsum(seq),
            "p50_ms": quantile(seq, .50),
            "p95_ms": quantile(seq, .95) if n >= 20 else None,
            "p99_ms": quantile(seq, .99) if n >= 100 else None,
            "p999_ms": quantile(seq, .999) if n >= 1000 else None,
            "slow_tail_count": tail if n >= 100 else None,
            "one_percent_low_fps": 1000 * tail / math.fsum(seq[-tail:]) if n >= 100 else None,
            "max_ms": seq[-1]}


def outcome(row):
    if not isinstance(row, dict) or row.get("status") not in STATUSES:
        raise ValueError("Missing/invalid attempt status")
    if "value" not in row:
        raise ValueError("Explicit value or null required")
    if row["status"] == "ok":
        return number(row["value"])
    if row["value"] is not None or not isinstance(row.get("reason"), str) or not row["reason"].strip():
        raise ValueError("Non-ok attempts require null value and a reason")
    return None


def paired(blocks, relative, scheduled_block_ids):
    if not isinstance(blocks, list) or not blocks or not isinstance(relative, bool):
        raise ValueError("Nonempty blocks and explicit relative boolean required")
    if (not isinstance(scheduled_block_ids, list) or not scheduled_block_ids or
            any(not isinstance(bid, str) or not bid.strip() for bid in scheduled_block_ids) or
            len(set(scheduled_block_ids)) != len(scheduled_block_ids)):
        raise ValueError("Unique nonempty preregistered scheduled block IDs required")
    schedule = set(scheduled_block_ids)
    ids = set()
    baseline, candidate, delta, pct, incomplete = [], [], [], [], []
    counts = {side: {s: 0 for s in sorted(STATUSES)} for side in ("baseline", "candidate")}
    for row in blocks:
        if not isinstance(row, dict):
            raise ValueError("Each block must be an object")
        bid = row.get("block_id")
        if not isinstance(bid, str) or not bid.strip() or bid in ids:
            raise ValueError("Unique nonempty block IDs required")
        ids.add(bid)
        b, c = outcome(row.get("baseline")), outcome(row.get("candidate"))
        for side in counts:
            counts[side][row[side]["status"]] += 1
        if relative and any(x is not None and x < 0 for x in (b, c)):
            raise ValueError("Relative comparisons require nonnegative ratio-scale values")
        if b is None or c is None:
            incomplete.append({"block_id": bid, "baseline": row["baseline"],
                               "candidate": row["candidate"]})
            continue
        baseline.append(b)
        candidate.append(c)
        delta.append(number(c-b))
        if relative and b > 0:
            pct.append(number(100*(c-b)/b))
    if ids != schedule:
        raise ValueError(f"Submitted block IDs differ from preregistered plan: "
                         f"missing={sorted(schedule - ids)}, unexpected={sorted(ids - schedule)}")
    interval = None
    # Use signed candidate-minus-baseline deltas in the original unit.
    # Suppress the interval if any preregistered block is incomplete.
    if len(delta) >= 10 and not incomplete:
        rng = random.Random(SEED)
        draws = [statistics.median(rng.choices(delta, k=len(delta)))
                 for _ in range(BOOTSTRAP_DRAWS)]
        interval = {"low": quantile(draws, .025), "high": quantile(draws, .975),
                    "seed": SEED, "draws": BOOTSTRAP_DRAWS,
                    "note": "Exploratory percentile bootstrap of median signed paired difference in the original unit; assumes independent paired blocks"}
    return {"scheduled_blocks": len(scheduled_block_ids), "complete_pairs": len(delta),
            "minimum_five_complete": len(delta) >= 5,
            "all_scheduled_complete": not incomplete,
            "status_counts": counts, "incomplete_blocks": incomplete,
            "baseline_complete_pairs": describe(baseline),
            "candidate_complete_pairs": describe(candidate),
            "candidate_minus_baseline": describe(delta),
            "paired_relative_pct": describe(pct) if relative else None,
            "relative_zero_baseline_pairs": len(delta)-len(pct) if relative else None,
            "median_delta_bootstrap_95": interval,
            "note": "Descriptive complete-pair statistics only; reconcile plan and correctness independently; no compatibility or speed verdict"}


def required_text(obj, key):
    v = obj.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"Missing {key}")
    return v


def analyze(mode, data):
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("Expected schema_version 1 object")
    kind = data.get("evidence_kind")
    if kind not in {"synthetic", "measured"}:
        raise ValueError("Explicit evidence_kind is required")
    metadata = {"schema_version": 1, "evidence_kind": kind,
                "metric_definition_id": required_text(data, "metric_definition_id"),
                "python_version": sys.version.split()[0],
                "warning": "Evidence label is input metadata, not verified provenance"}
    if mode == "frames":
        if data.get("unit") != "ms" or data.get("stream") not in {
                "application_present", "displayed_change"}:
            raise ValueError("Specify ms and one explicit event stream")
        if data.get("complete_trace") is not True:
            raise ValueError("Incomplete/unverified traces cannot be summarized")
        metadata.update({"run_id": required_text(data, "run_id"), "stream": data["stream"]})
        result = frames(data.get("intervals_ms"))
    elif mode == "paired":
        metadata.update({"comparison_id": required_text(data, "comparison_id"),
                         "unit": required_text(data, "unit")})
        if data.get("direction") not in {"higher", "lower"}:
            raise ValueError("Explicit metric direction required")
        metadata["direction"] = data["direction"]
        result = paired(data.get("blocks"), data.get("relative"), data.get("scheduled_block_ids"))
    else:
        raise ValueError("Unknown mode")
    return {**metadata, "summary": result}


def invalid_constant(token):
    raise ValueError(f"Nonfinite JSON constant: {token}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("frames", "paired"))
    ap.add_argument("input_json")
    args = ap.parse_args()
    try:
        with open(args.input_json, encoding="utf-8") as source:
            data = json.load(source, parse_constant=invalid_constant)
        result = analyze(args.mode, data)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, TypeError, OSError, OverflowError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
