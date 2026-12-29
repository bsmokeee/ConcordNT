"""Synthetic-only tests: these are arithmetic assertions, never OS results."""
import math
import unittest

from metrics import analyze, frames, paired, quantile


def good(value):
    return {"status": "ok", "value": value}


def block(i, b, c):
    return {"block_id": str(i), "baseline": good(b), "candidate": good(c)}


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
        result = paired([block(i, 10+i, 8+i) for i in range(5)], True)
        self.assertEqual(result["complete_pairs"], 5)
        self.assertTrue(result["all_scheduled_complete"])
        self.assertEqual(result["candidate_minus_baseline"]["median"], -2)
        self.assertAlmostEqual(result["paired_relative_pct"]["median"], -200/12)
        self.assertIsNone(result["median_delta_bootstrap_95"])

    def test_deterministic_bootstrap(self):
        rows = [block(i, 10+i, 12+i) for i in range(10)]
        a = paired(rows, True)
        b = paired(rows, True)
        self.assertEqual(a, b)
        self.assertEqual(a["median_delta_bootstrap_95"]["low"], 2)
        self.assertEqual(a["median_delta_bootstrap_95"]["high"], 2)

    def test_incomplete_with_ten_other_pairs(self):
        rows = [block(i, 10, 12) for i in range(10)]
        rows.append({"block_id": "failed", "baseline": good(10),
                     "candidate": {"status": "failed", "value": None, "reason": "synthetic crash"}})
        result = paired(rows, True)
        self.assertEqual(result["scheduled_blocks"], 11)
        self.assertEqual(result["complete_pairs"], 10)
        self.assertEqual(result["status_counts"]["candidate"]["failed"], 1)
        self.assertFalse(result["all_scheduled_complete"])
        self.assertIsNone(result["median_delta_bootstrap_95"])
        self.assertEqual(result["incomplete_blocks"][0]["block_id"], "failed")

    def test_zero_baseline(self):
        result = paired([block(0, 0, 3)], True)
        self.assertEqual(result["candidate_minus_baseline"]["median"], 3)
        self.assertEqual(result["paired_relative_pct"]["n"], 0)
        self.assertEqual(result["relative_zero_baseline_pairs"], 1)

    def test_signed_metric_absolute_only(self):
        self.assertEqual(paired([block(0, -4, -1)], False)["candidate_minus_baseline"]["median"], 3)
        self.assertIsNone(paired([block(0, -4, -1)], False)["paired_relative_pct"])
        with self.assertRaises(ValueError):
            paired([block(0, -4, -1)], True)

    def test_reject_duplicate_and_malformed(self):
        with self.assertRaises(ValueError):
            paired([block(0, 1, 2), block(0, 2, 3)], False)
        bad = {"block_id": "bad", "baseline": good(1),
               "candidate": {"status": "unsupported", "value": 0, "reason": "synthetic"}}
        with self.assertRaises(ValueError):
            paired([bad], False)
        with self.assertRaises(ValueError):
            paired([{"block_id": "bad", "baseline": good(1), "candidate": {"status": "failed", "value": None}}], False)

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
