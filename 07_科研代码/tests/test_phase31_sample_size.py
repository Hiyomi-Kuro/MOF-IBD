"""SYNTHETIC_TEST_ONLY arithmetic tests for the Phase 31 sample-size framework.

The CVs below are invented software-verification inputs, not pilot estimates.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.sample_size import (  # noqa: E402
    SampleSizeError,
    sensitivity_table,
    units_for_effect,
    units_for_precision,
)


class SampleSizeFrameworkTests(unittest.TestCase):
    def test_precision_based_n_matches_normal_approximation(self):
        result = units_for_precision(0.10, 0.0, 0.05, n_batches=1, confidence=0.95)
        # 1.95996 * 0.10 / sqrt(n) <= 0.05 -> n >= 15.37 -> 16
        self.assertEqual(result["n_units_per_batch"], 16)
        self.assertEqual(result["total_independent_units"], 16)
        self.assertEqual(result["status"], "CALCULATED_FROM_SUPPLIED_ASSUMPTIONS")

    def test_power_based_n_matches_two_group_normal_approximation(self):
        result = units_for_effect(0.10, 0.0, 0.10, alpha=0.05, power=0.8)
        # 2 * (1.95996 + 0.84162)^2 = 15.70 -> 16
        self.assertEqual(result["n_units_per_group_per_batch"], 16)
        self.assertIn("NOT_COUNTED_AS_N", result["technical_replicates"])

    def test_between_batch_variance_can_make_precision_unreachable(self):
        result = units_for_precision(0.10, 0.20, 0.05, n_batches=1)
        self.assertIsNone(result["n_units_per_batch"])
        self.assertEqual(result["status"], "UNREACHABLE_BETWEEN_BATCH_VARIANCE_EXCEEDS_TARGET")

    def test_more_batches_reduce_required_units(self):
        one = units_for_effect(0.10, 0.02, 0.20, n_batches=1)
        three = units_for_effect(0.10, 0.02, 0.20, n_batches=3)
        self.assertLess(three["n_units_per_group_per_batch"], one["n_units_per_group_per_batch"])

    def test_invalid_inputs_are_refused(self):
        for value in (0.0, -0.1, 1.0, 1.5):
            with self.assertRaises(SampleSizeError):
                units_for_effect(value, 0.05, 0.1)
        with self.assertRaises(SampleSizeError):
            units_for_effect(0.1, 0.05, 0.0)
        with self.assertRaises(SampleSizeError):
            units_for_precision(0.1, 0.05, 0.01, confidence=0.4)

    def test_sensitivity_table_marks_impossible_cases_instead_of_inventing_n(self):
        rows = sensitivity_table(0.10, 0.0, [0.05, 0.20])
        self.assertEqual(len(rows), 2)
        self.assertGreater(rows[0]["n_units_per_group_per_batch"], rows[1]["n_units_per_group_per_batch"])
        impossible = sensitivity_table(0.10, 0.0, [0.0001])
        self.assertIsNone(impossible[0]["n_units_per_group_per_batch"])
        self.assertTrue(impossible[0]["status"].startswith("REFUSED"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
