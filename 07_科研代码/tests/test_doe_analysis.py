from __future__ import annotations

import unittest

from mof_ibd.doe_analysis import (
    DoeInputError,
    expected_randomized_matrix,
    fit_quadratic,
    validate_doe_rows,
)


class DoeAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        actual_levels = {
            "A_coded": {-1: 0.1, 0: 0.3, 1: 0.5},
            "B_coded": {-1: 10.0, 0: 30.0, 1: 50.0},
            "C_coded": {-1: 1.0, 0: 3.0, 1: 5.0},
        }
        column_for = {"A_coded": "upa_mof_ratio_g_g", "B_coded": "ethanol_vol_pct", "C_coded": "contact_time_h"}
        for run, (standard, point) in enumerate(expected_randomized_matrix(), start=1):
            row = {
                "run_order": str(run), "standard_order": str(standard), "block": "主DOE",
                "A_coded": str(point[0]), "B_coded": str(point[1]), "C_coded": str(point[2]),
                "complete_upa_loading_mg_g": "", "ee_percent": "",
                "complete_upa_mass_recovery_percent": "", "loading_intact_upa_percent": "",
            }
            for factor, code in zip(("A_coded", "B_coded", "C_coded"), point):
                row[column_for[factor]] = str(actual_levels[factor][code])
            self.rows.append(row)

    def test_source_seed_reproduces_registered_15_run_randomization(self):
        self.assertEqual([standard for standard, _ in expected_randomized_matrix()], [11, 10, 14, 9, 15, 5, 8, 4, 3, 7, 6, 1, 13, 12, 2])
        summary = validate_doe_rows(self.rows)
        self.assertEqual(summary["status"], "DESIGN_VALID")
        self.assertEqual(summary["center_points"], 3)

    def test_refuses_quadratic_fit_when_response_is_missing(self):
        with self.assertRaisesRegex(DoeInputError, "refusing regression: response .* is missing"):
            fit_quadratic(self.rows, "complete_upa_loading_mg_g")

    def test_recovers_known_synthetic_full_quadratic_coefficients(self):
        expected = [2.0, 3.0, -2.0, 0.5, 1.2, -0.8, 0.4, 0.7, 0.9, -0.6]
        for row in self.rows:
            a, b, c = (int(row[key]) for key in ("A_coded", "B_coded", "C_coded"))
            terms = [1.0, a, b, c, a*b, a*c, b*c, a*a, b*b, c*c]
            row["complete_upa_loading_mg_g"] = str(sum(x*y for x, y in zip(expected, terms)))
        result = fit_quadratic(self.rows, "complete_upa_loading_mg_g")
        self.assertAlmostEqual(result["r_squared"], 1.0, places=12)
        for key, value in zip(("intercept", "A", "B", "C", "AB", "AC", "BC", "A2", "B2", "C2"), expected):
            self.assertAlmostEqual(result["coefficients"][key], value, places=10)

    def test_rejects_factor_code_actual_value_mismatch(self):
        self.rows[0]["upa_mof_ratio_g_g"] = "0.5"
        with self.assertRaisesRegex(DoeInputError, "requires"):
            validate_doe_rows(self.rows)

    def test_rejects_duplicate_or_missing_run_order(self):
        self.rows[0]["run_order"] = self.rows[1]["run_order"]
        with self.assertRaisesRegex(DoeInputError, "unique permutation"):
            validate_doe_rows(self.rows)


if __name__ == "__main__":
    unittest.main()
