"""Phase 33 tests: exact noncentral-t verification of the RCBD power label.

SYNTHETIC_TEST_ONLY. These tests protect the Phase 33 finding that the
``(t_alpha + t_power) * SE`` bracket is an approximation: at B=3 paired
(df=2) it labels U=5 as meeting 80% power while exact power is about 0.780.
They do not supply a laboratory CV or an approved sample size.
"""
from __future__ import annotations

import math
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.sample_size import (  # noqa: E402
    ERROR_INTERACTION,
    ERROR_PAIRED,
    SampleSizeError,
    blocked_difference_se,
    exact_power_two_sided,
    units_for_blocked_effect,
    units_for_blocked_precision,
    variance_of_blocked_mean,
)


class ExactPowerMathTests(unittest.TestCase):
    def test_null_power_equals_alpha(self):
        for df in (1, 2, 5, 12, 30):
            with self.subTest(df=df):
                self.assertAlmostEqual(exact_power_two_sided(0.0, df, 0.05), 0.05, places=6)

    def test_known_small_df_values(self):
        # Independent Simpson integration of the same mixture (Phase 33 audit).
        cases = (
            (0.20 / math.sqrt(0.02 / 15.0), 2, 0.7799264112847227),
            (0.20 / math.sqrt(0.02 / 18.0), 2, 0.8357381198253867),
            (0.20 / math.sqrt(0.02 / 6.0), 5, 0.7891461634908940),
        )
        for delta, df, expected in cases:
            with self.subTest(df=df, delta=delta):
                self.assertAlmostEqual(exact_power_two_sided(delta, df, 0.05), expected, places=6)

    def test_power_increases_with_effect(self):
        powers = [exact_power_two_sided(d, 2, 0.05) for d in (0.0, 1.0, 2.0, 4.0)]
        self.assertEqual(powers, sorted(powers))

    def test_invalid_inputs_are_refused(self):
        with self.assertRaises(SampleSizeError):
            exact_power_two_sided(1.0, 0, 0.05)
        with self.assertRaises(SampleSizeError):
            exact_power_two_sided(-1.0, 2, 0.05)
        with self.assertRaises(SampleSizeError):
            exact_power_two_sided(1.0, 2, 1.5)


class BlockedResultCertificationTests(unittest.TestCase):
    def test_b3_u5_is_flagged_as_approximation_only(self):
        result = units_for_blocked_effect(0.10, 0.20, 3, 7)
        self.assertEqual(result["units_per_block_per_group"], 5)
        self.assertEqual(result["status"], "POWER_TARGET_MET")
        self.assertFalse(result["power_target_certified"])
        self.assertEqual(result["status_exact"], "POWER_TARGET_NOT_MET_EXACT")
        self.assertLess(result["exact_power_at_target"], 0.80)
        self.assertGreater(result["exact_power_at_target"], 0.77)

    def test_b6_u2_is_certified(self):
        result = units_for_blocked_effect(0.10, 0.20, 6, 7)
        self.assertEqual(result["units_per_block_per_group"], 2)
        self.assertTrue(result["power_target_certified"])
        self.assertEqual(result["status_exact"], "POWER_TARGET_MET_EXACT")

    def test_normal_mode_is_never_certified_as_exact(self):
        result = units_for_blocked_effect(0.10, 0.20, 6, 7, distribution="normal")
        self.assertEqual(result["power_method"], "NORMAL_APPROXIMATION_NOT_EXACT")
        self.assertIsNone(result["exact_power_at_target"])
        self.assertFalse(result["power_target_certified"])

    def test_precision_mode_has_no_power_certification(self):
        result = units_for_blocked_precision(0.10, 0.10, 6, 7)
        self.assertEqual(result["power_method"], "NOT_APPLICABLE_FOR_PRECISION")
        self.assertIsNone(result["exact_power_at_target"])
        self.assertIsNone(result["power_target_certified"])

    def test_fixed_design_reports_exact_power(self):
        result = units_for_blocked_effect(0.10, 0.20, 3, 7, units_per_block=5)
        self.assertFalse(result["power_target_certified"])
        self.assertEqual(result["detectable_difference_method"], "T_QUANTILE_SUM_APPROXIMATION")
        self.assertIn("approximation", result["approximation_warning"])

    def test_interaction_error_reports_exact_power(self):
        result = units_for_blocked_effect(
            0.10, 0.20, 6, 7, units_per_block=1, error_term=ERROR_INTERACTION
        )
        self.assertEqual(result["df"], 30)
        self.assertIsNotNone(result["exact_power_at_target"])
        self.assertIn("status_exact", result)

    def test_pooled_error_with_interaction_is_flagged_not_certified(self):
        result = units_for_blocked_effect(
            0.10, 0.20, 6, 7, units_per_block=2,
            cv_interaction=0.05, error_term="POOLED_WITHIN_CELL",
        )
        self.assertIsNotNone(result["assumption_violation"])
        self.assertIn("Type I error is inflated", result["assumption_violation"])
        self.assertFalse(result["power_target_certified"])
        self.assertEqual(
            result["status_exact"], "ASSUMPTION_VIOLATION_POOLED_ERROR_WITH_INTERACTION"
        )

    def test_non_integer_design_inputs_are_refused(self):
        with self.assertRaises(SampleSizeError):
            units_for_blocked_effect(0.10, 0.20, 3.5, 7)
        with self.assertRaises(SampleSizeError):
            units_for_blocked_effect(0.10, 0.20, 3, 7, units_per_block=2.5)


class U1IdentifiabilityTests(unittest.TestCase):
    def test_unit_and_interaction_terms_add_at_u1(self):
        # At one unit per cell the two components are not separately identifiable;
        # only their sum enters the contrast variance.
        a = blocked_difference_se(0.10, 0.0, 5, 1)
        b = blocked_difference_se(0.0, 0.10, 5, 1)
        both = blocked_difference_se(0.10, 0.10, 5, 1)
        self.assertAlmostEqual(both ** 2, a ** 2 + b ** 2, places=15)
        result = units_for_blocked_effect(0.10, 0.20, 6, 7, units_per_block=1)
        self.assertTrue(result["variance_component_identifiability"].startswith("CONFOUNDED_AT_U1"))

    def test_single_mean_variance_includes_interaction(self):
        # A single mean retains the block-by-group interaction; a difference
        # retains it twice and cancels the block main effect.
        base = variance_of_blocked_mean(0.10, 0.10, 3, 2)
        with_interaction = variance_of_blocked_mean(0.10, 0.10, 3, 2, cv_interaction=0.05)
        self.assertAlmostEqual(with_interaction - base, 0.05 ** 2 / 3.0, places=15)
        with self.assertRaises(SampleSizeError):
            variance_of_blocked_mean(-0.10, 0.10, 3, 2)


class CliSurfaceTests(unittest.TestCase):
    def test_cli_prints_exact_certification_warning(self):
        script = ROOT / "07_科研代码" / "scripts" / "upa_sample_size.py"
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            [
                sys.executable, str(script),
                "--design", "randomized-block",
                "--n-blocks", "3", "--n-groups", "7",
                "--cv-within", "0.10", "--effect", "0.20",
                "--error-term", "paired",
            ],
            capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("power_target_certified: False", proc.stdout)
        self.assertIn("POWER_TARGET_NOT_MET_EXACT", proc.stdout)
        self.assertIn("不得据此冻结 n", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
