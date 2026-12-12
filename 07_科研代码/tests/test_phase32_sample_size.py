"""SYNTHETIC_TEST_ONLY tests for the Phase 32 randomized-block model.

The CVs, effects and simulated data below are invented software-verification
inputs, not pilot estimates. The Monte-Carlo tests use fixed seeds so they are
reproducible; they verify arithmetic and design behaviour, not any laboratory
variance.
"""
from __future__ import annotations

import math
import random
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.sample_size import (  # noqa: E402
    ERROR_INTERACTION,
    ERROR_PAIRED,
    ERROR_POOLED,
    SampleSizeError,
    blocked_degrees_of_freedom,
    blocked_difference_se,
    sensitivity_table,
    student_t_cdf,
    student_t_ppf,
    units_for_blocked_effect,
    units_for_blocked_precision,
    units_for_effect,
    units_for_precision,
    variance_of_blocked_mean,
    variance_of_mean,
)


def _paired_p_value(diffs: list[float]) -> float:
    sd = statistics.stdev(diffs)
    if sd == 0:
        return 1.0
    t = statistics.fmean(diffs) / (sd / math.sqrt(len(diffs)))
    return 2.0 * (1.0 - student_t_cdf(abs(t), len(diffs) - 1))


def _pooled_p_value(rows: dict, blocks: int, units: int, groups: int) -> float:
    ss, df = 0.0, 0
    for g in range(groups):
        for b in range(blocks):
            values = rows[(g, b)]
            mean = statistics.fmean(values)
            ss += sum((v - mean) ** 2 for v in values)
            df += units - 1
    if df == 0 or ss == 0:
        return 1.0
    mean0 = statistics.fmean([v for b in range(blocks) for v in rows[(0, b)]])
    mean1 = statistics.fmean([v for b in range(blocks) for v in rows[(1, b)]])
    se = math.sqrt(2.0 * (ss / df) / (blocks * units))
    return 2.0 * (1.0 - student_t_cdf(abs((mean0 - mean1) / se), df))


def _simulate(blocks: int, units: int, groups: int, delta: float,
              interaction_sd: float, reps: int, seed: int) -> dict[str, float]:
    rng = random.Random(seed)
    paired = pooled = 0
    for _ in range(reps):
        block_effect = [rng.gauss(0.0, 0.10) for _ in range(blocks)]
        rows = {}
        for g in range(groups):
            mu = delta if g == 0 else 0.0
            for b in range(blocks):
                inter = rng.gauss(0.0, interaction_sd) if interaction_sd else 0.0
                rows[(g, b)] = [
                    mu + block_effect[b] + inter + rng.gauss(0.0, 0.10)
                    for _ in range(units)
                ]
        diffs = [
            statistics.fmean(rows[(0, b)]) - statistics.fmean(rows[(1, b)])
            for b in range(blocks)
        ]
        if _paired_p_value(diffs) < 0.05:
            paired += 1
        if units >= 2 and _pooled_p_value(rows, blocks, units, groups) < 0.05:
            pooled += 1
    return {"paired": paired / reps, "pooled": pooled / reps}


class StudentTReferenceTests(unittest.TestCase):
    def test_quantiles_match_published_table_values(self):
        cases = (
            (0.975, 1, 12.7062047),
            (0.975, 2, 4.3026527),
            (0.975, 12, 2.1788128),
            (0.975, 120, 1.9799304),
            (0.80, 2, 1.0606602),
            (0.80, 12, 0.8726093),
        )
        for p, df, expected in cases:
            with self.subTest(p=p, df=df):
                self.assertAlmostEqual(student_t_ppf(p, df), expected, places=4)

    def test_cdf_inverts_the_quantile(self):
        for p in (0.60, 0.80, 0.975):
            for df in (2, 5, 30):
                with self.subTest(p=p, df=df):
                    self.assertAlmostEqual(student_t_cdf(student_t_ppf(p, df), df), p, places=9)


class Phase31CompatibilityTests(unittest.TestCase):
    def test_independent_group_api_is_unchanged(self):
        self.assertEqual(units_for_effect(0.10, 0.0, 0.10)["n_units_per_group_per_batch"], 16)
        self.assertEqual(units_for_precision(0.10, 0.0, 0.05)["n_units_per_batch"], 16)
        self.assertEqual(len(sensitivity_table(0.10, 0.0, [0.05, 0.20])), 2)

    def test_independent_group_result_is_explicitly_labeled(self):
        result = units_for_effect(0.10, 0.02, 0.20, n_batches=1)
        self.assertEqual(result["design_type"], "INDEPENDENT_GROUPS")
        self.assertEqual(result["block_effect"], "NOT_APPLICABLE_TO_INDEPENDENT_GROUPS")
        self.assertEqual(result["batch_scope_warning"], "SINGLE_BATCH_NO_BETWEEN_BATCH_INFERENCE")

    def test_unreachable_between_batch_variance_is_named(self):
        with self.assertRaisesRegex(SampleSizeError, "unreachable"):
            units_for_effect(0.10, 0.30, 0.20, n_batches=1)


class BlockedModelArithmeticTests(unittest.TestCase):
    def test_detectable_difference_matches_hand_calculation(self):
        # B=3, U=1, CV=0.10, alpha=0.05, power=0.8, paired df=2.
        result = units_for_blocked_effect(0.10, 0.20, 3, 7, units_per_block=1)
        expected = (student_t_ppf(0.975, 2) + student_t_ppf(0.80, 2)) * math.sqrt(0.02 / 3)
        self.assertAlmostEqual(result["detectable_difference_fraction"], expected, places=12)
        self.assertAlmostEqual(expected, 0.4379126646544218, places=12)
        self.assertEqual(result["status"], "POWER_TARGET_NOT_MET")

    def test_block_effect_cancels_from_the_difference(self):
        blocked = blocked_difference_se(0.10, 0.0, 3, 1)
        independent = math.sqrt(2.0 * variance_of_mean(0.10, 0.10, 3, 1))
        self.assertAlmostEqual(blocked, math.sqrt(0.02 / 3), places=15)
        self.assertLess(blocked, independent)
        self.assertEqual(
            variance_of_blocked_mean(0.10, 0.10, 3, 1),
            variance_of_mean(0.10, 0.10, 3, 1),
        )
        one_unit = units_for_blocked_effect(0.10, 0.20, 6, 7, units_per_block=1)
        two_units = units_for_blocked_effect(0.10, 0.20, 6, 7, units_per_block=2)
        self.assertTrue(one_unit["variance_component_identifiability"].startswith("CONFOUNDED"))
        self.assertTrue(two_units["variance_component_identifiability"].startswith("SEPARABLE"))

    def test_small_block_t_correction_requires_more_units_than_normal(self):
        t_result = units_for_blocked_effect(0.10, 0.20, 6, 7)
        normal_result = units_for_blocked_effect(0.10, 0.20, 6, 7, distribution="normal")
        self.assertEqual(t_result["units_per_block_per_group"], 2)
        self.assertEqual(normal_result["units_per_block_per_group"], 1)
        self.assertGreater(
            t_result["critical_value_sum"], normal_result["critical_value_sum"]
        )

    def test_required_units_follow_the_block_count(self):
        three = units_for_blocked_effect(0.10, 0.20, 3, 7)
        eight = units_for_blocked_effect(0.10, 0.20, 8, 7)
        self.assertEqual(three["units_per_block_per_group"], 5)
        self.assertEqual(three["total_independent_units_per_group"], 15)
        self.assertEqual(eight["units_per_block_per_group"], 1)
        self.assertEqual(eight["total_independent_units_per_group"], 8)

    def test_three_error_terms_have_different_degrees_of_freedom(self):
        self.assertEqual(blocked_degrees_of_freedom(6, 7, 1, ERROR_PAIRED), 5)
        self.assertEqual(blocked_degrees_of_freedom(6, 7, 2, ERROR_POOLED), 42)
        self.assertEqual(blocked_degrees_of_freedom(6, 7, 1, ERROR_INTERACTION), 30)


class BlockedModelGuardTests(unittest.TestCase):
    def test_single_block_is_refused(self):
        with self.assertRaisesRegex(SampleSizeError, "at least 2 blocks"):
            units_for_blocked_effect(0.10, 0.20, 1, 7)

    def test_multiple_material_batches_are_refused(self):
        with self.assertRaisesRegex(SampleSizeError, "MATERIAL_BATCH_VARIANCE_NOT_MODELED"):
            units_for_blocked_effect(0.10, 0.20, 6, 7, n_material_batches=2)

    def test_pooled_error_requires_within_cell_replication(self):
        with self.assertRaisesRegex(SampleSizeError, "at least 2 units"):
            units_for_blocked_effect(
                0.10, 0.20, 6, 7, units_per_block=1, error_term=ERROR_POOLED
            )

    def test_interaction_error_requires_one_unit_per_cell(self):
        with self.assertRaisesRegex(SampleSizeError, "exactly one unit"):
            units_for_blocked_effect(
                0.10, 0.20, 6, 7, units_per_block=2, error_term=ERROR_INTERACTION
            )

    def test_interaction_variance_can_make_the_effect_unreachable(self):
        result = units_for_blocked_effect(0.10, 0.20, 3, 7, cv_interaction=0.05)
        self.assertIsNone(result["units_per_block_per_group"])
        self.assertEqual(result["status"], "UNREACHABLE_EFFECT_BELOW_DESIGN_RESOLUTION")
        self.assertGreater(result["detectable_at_max_units"], 0.20)

    def test_more_blocks_recover_resolution_under_interaction(self):
        four = units_for_blocked_effect(0.10, 0.20, 4, 7, cv_interaction=0.05)
        six = units_for_blocked_effect(0.10, 0.20, 6, 7, cv_interaction=0.05)
        eight = units_for_blocked_effect(0.10, 0.20, 8, 7, cv_interaction=0.05)
        self.assertEqual(four["units_per_block_per_group"], 5)
        self.assertEqual(six["units_per_block_per_group"], 2)
        self.assertEqual(eight["units_per_block_per_group"], 1)


class MultipleComparisonAndPrecisionTests(unittest.TestCase):
    def test_bonferroni_inflates_the_required_units(self):
        one = units_for_blocked_effect(0.10, 0.20, 3, 7)
        five = units_for_blocked_effect(0.10, 0.20, 3, 7, n_comparisons=5)
        self.assertEqual(one["units_per_block_per_group"], 5)
        self.assertEqual(five["units_per_block_per_group"], 21)
        self.assertEqual(five["alpha_adjusted"], 0.01)
        self.assertIn("BONFERRONI", five["multiple_comparison"])

    def test_precision_mode_targets_the_difference_half_width(self):
        result = units_for_blocked_precision(0.10, 0.10, 6, 7)
        self.assertEqual(result["units_per_block_per_group"], 3)
        self.assertEqual(result["df"], 5)
        self.assertAlmostEqual(result["half_width_fraction"], 0.08568606118787708, places=12)
        self.assertIsNone(result["power"])
        self.assertEqual(result["power_status"], "NOT_APPLICABLE_FOR_PRECISION")


class MonteCarloVerificationTests(unittest.TestCase):
    def test_group_mean_variance_matches_the_formula(self):
        rng = random.Random(20261212)
        blocks, units = 5, 3
        means = []
        for _ in range(20000):
            block_effect = [rng.gauss(0.0, 0.10) for _ in range(blocks)]
            means.append(statistics.fmean(
                block_effect[b] + rng.gauss(0.0, 0.10)
                for b in range(blocks) for _ in range(units)
            ))
        empirical = statistics.variance(means)
        formula = variance_of_mean(0.10, 0.10, blocks, units)
        self.assertLess(abs(empirical - formula) / formula, 0.05)

    def test_blocked_difference_variance_matches_the_formula(self):
        rng = random.Random(20261213)
        blocks, units = 5, 3
        diffs = []
        for _ in range(20000):
            block_effect = [rng.gauss(0.0, 0.10) for _ in range(blocks)]
            total = 0.0
            for b in range(blocks):
                group0 = [block_effect[b] + rng.gauss(0.0, 0.10) for _ in range(units)]
                group1 = [block_effect[b] + rng.gauss(0.0, 0.10) for _ in range(units)]
                total += statistics.fmean(group0) - statistics.fmean(group1)
            diffs.append(total / blocks)
        empirical = statistics.variance(diffs)
        formula = blocked_difference_se(0.10, 0.0, blocks, units) ** 2
        self.assertLess(abs(empirical - formula) / formula, 0.05)

    def test_simulated_power_at_the_threshold_is_near_target(self):
        # B=6, U=1, CV=0.10, delta=0.20 sits at the power threshold
        # (formula detectable 0.2015); U=2 is the formula's rounded-up answer.
        result = units_for_blocked_effect(0.10, 0.20, 6, 7)
        self.assertEqual(result["units_per_block_per_group"], 2)
        simulated = _simulate(
            blocks=6, units=1, groups=7, delta=0.20, interaction_sd=0.0,
            reps=3000, seed=20261214,
        )
        self.assertGreater(simulated["paired"], 0.74)
        self.assertLess(simulated["paired"], 0.86)

    def test_pooled_error_inflates_type_one_when_interaction_exists(self):
        simulated = _simulate(
            blocks=3, units=2, groups=7, delta=0.0, interaction_sd=0.05,
            reps=2000, seed=20261215,
        )
        self.assertLess(simulated["paired"], 0.07)
        self.assertGreater(simulated["pooled"], 0.08)


if __name__ == "__main__":
    unittest.main(verbosity=2)
