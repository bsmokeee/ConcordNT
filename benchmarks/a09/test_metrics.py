"""Synthetic-only tests: these are arithmetic assertions, never OS results."""
import math
import unittest

from metrics import analyze, frames, paired, quantile


def good(value):
    return {"status": "ok", "value": value}


def block(i, b, c):
    return {"block_id": str(i), "baseline": good(b), "candidate": good(c)}


def summarize(rows, relative):
    # Existing synthetic cases define their entire schedule here, not from real measurements.
    return paired(rows, relative, [row["block_id"] for row in rows])


class A09Test(unittest.TestCase):
    def test_quantile(self):
        self.assertEqual(quantile([40, 10, 20, 30], .25), 17.5)
        self.assertEqual(quantile([40, 10, 20, 30], .5), 25)

    def test_constant_frames(self):
        result = frames([10] * 100)
        self.assertEqual(result["fps"], 100)
        self.assertEqual(result["p99_ms"], 10)
        self.assertEqual(result["one_percent_low_fps"], 100)
        self.assertIsNone(result["p999_ms"])

    def test_tail_keeps_stutter(self):
        result = frames([10] * 99 + [110])
        self.assertAlmostEqual(result["fps"], 1000/11)
        self.assertAlmostEqual(result["p99_ms"], 11)
        self.assertAlmostEqual(result["one_percent_low_fps"], 1000/110)
        self.assertEqual(result["max_ms"], 110)

    def test_short_trace(self):
        result = frames([20, 30])
        self.assertEqual(result["fps"], 40)
        self.assertIsNone(result["p99_ms"])
        self.assertIsNone(result["one_percent_low_fps"])

    def test_invalid_frame(self):
        for seq in ([], [0], [-1], [math.nan], [math.inf], [True], ["1"]):
            with self.subTest(seq=seq), self.assertRaises(ValueError):
                frames(seq)

    def test_complete_pairs_signed_delta(self):
        result = summarize([block(i, 10+i, 8+i) for i in range(5)], True)
        self.assertEqual(result["complete_pairs"], 5)
        self.assertTrue(result["all_scheduled_complete"])
        self.assertEqual(result["candidate_minus_baseline"]["median"], -2)
        self.assertAlmostEqual(result["paired_relative_pct"]["median"], -200/12)
        self.assertIsNone(result["median_delta_bootstrap_95"])

    def test_deterministic_bootstrap(self):
        rows = [block(i, 10+i, 12+i) for i in range(10)]
        a = summarize(rows, True)
        b = summarize(rows, True)
        self.assertEqual(a, b)
        self.assertEqual(a["median_delta_bootstrap_95"]["low"], 2)
        self.assertEqual(a["median_delta_bootstrap_95"]["high"], 2)
        negative = summarize([block(i, 20, 18) for i in range(10)], True)
        self.assertEqual(negative["candidate_minus_baseline"]["median"], -2)
        self.assertEqual(negative["median_delta_bootstrap_95"]["low"], -2)
        self.assertEqual(negative["median_delta_bootstrap_95"]["high"], -2)

    def test_incomplete_with_ten_other_pairs(self):
        rows = [block(i, 10, 12) for i in range(10)]
        rows.append({"block_id": "failed", "baseline": good(10),
                     "candidate": {"status": "failed", "value": None, "reason": "synthetic crash"}})
        result = summarize(rows, True)
        self.assertEqual(result["scheduled_blocks"], 11)
        self.assertEqual(result["complete_pairs"], 10)
        self.assertEqual(result["status_counts"]["candidate"]["failed"], 1)
        self.assertFalse(result["all_scheduled_complete"])
        self.assertIsNone(result["median_delta_bootstrap_95"])
        self.assertEqual(result["incomplete_blocks"][0]["block_id"], "failed")

    def test_missing_or_unexpected_preregistered_block(self):
        rows = [block(i, 20, 18) for i in range(10)]
        schedule = [str(i) for i in range(10)] + ["failed-eleventh"]
        # Ten successful submitted pairs must not conceal the scheduled failed eleventh block.
        with self.assertRaisesRegex(ValueError, "missing=.*failed-eleventh"):
            paired(rows, True, schedule)
        with self.assertRaisesRegex(ValueError, "unexpected"):
            paired(rows, True, schedule[:9])
        for invalid in (None, [], ["0", "0"]):
            with self.subTest(schedule=invalid), self.assertRaises(ValueError):
                paired(rows, True, invalid)
        rows.append({"block_id": "failed-eleventh", "baseline": good(20),
                     "candidate": {"status": "failed", "value": None, "reason": "synthetic crash"}})
        result = paired(rows, True, schedule)
        self.assertEqual(result["scheduled_blocks"], 11)
        self.assertEqual(result["complete_pairs"], 10)
        self.assertFalse(result["all_scheduled_complete"])
        self.assertIsNone(result["median_delta_bootstrap_95"])

    def test_zero_baseline(self):
        result = summarize([block(0, 0, 3)], True)
        self.assertEqual(result["candidate_minus_baseline"]["median"], 3)
        self.assertEqual(result["paired_relative_pct"]["n"], 0)
        self.assertEqual(result["relative_zero_baseline_pairs"], 1)

    def test_signed_metric_no_relative_pct(self):
        self.assertEqual(summarize([block(0, -4, -1)], False)["candidate_minus_baseline"]["median"], 3)
        self.assertIsNone(summarize([block(0, -4, -1)], False)["paired_relative_pct"])
        with self.assertRaises(ValueError):
            summarize([block(0, -4, -1)], True)

    def test_reject_duplicate_and_malformed(self):
        with self.assertRaises(ValueError):
            paired([block(0, 1, 2), block(0, 2, 3)], False, ["0"])
        bad = {"block_id": "bad", "baseline": good(1),
               "candidate": {"status": "unsupported", "value": 0, "reason": "synthetic"}}
        with self.assertRaises(ValueError):
            summarize([bad], False)
        with self.assertRaises(ValueError):
            summarize([{"block_id": "bad", "baseline": good(1), "candidate": {"status": "failed", "value": None}}], False)

    def test_evidence_label_and_trace_gate(self):
        data = {"schema_version": 1, "evidence_kind": "synthetic", "metric_definition_id": "present_v1",
                "unit": "ms", "stream": "application_present", "run_id": "synthetic-1",
                "complete_trace": True, "intervals_ms": [10]*100}
        self.assertEqual(analyze("frames", data)["evidence_kind"], "synthetic")
        data["complete_trace"] = False
        with self.assertRaises(ValueError):
            analyze("frames", data)


if __name__ == "__main__":
    unittest.main()
