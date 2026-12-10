#!/usr/bin/env python
"""Phase 21 improper-scan tests: sign, wrap, valid-energy filtering, fit."""
from __future__ import annotations

import csv
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase21_improper_analysis as ana  # noqa: E402
import phase21_improper_scan as scan  # noqa: E402

SIGNED_CSV = (ROOT / "03_UPA分子研究" / "Phase21_improper_QM" / "amide_reanalysis" /
              "improper_scan_neutral_amide250_signed.csv")
PHASE20_MANIFEST = (ROOT / "03_UPA分子研究" / "Phase20_improper_QM" / "scan250" /
                    "scan_manifest_neutral_amide250.csv")


def rows(path=SIGNED_CSV):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


class TestWrapAndSign(unittest.TestCase):
    def test_wrap_interval(self):
        cases = {181.0: -179.0, -181.0: 179.0, 180.0: 180.0, -180.0: 180.0,
                 540.0: 180.0, -540.0: 180.0, 359.0: -1.0, -359.0: 1.0,
                 0.0: 0.0, 360.0: 0.0}
        for raw, want in cases.items():
            self.assertAlmostEqual(scan.wrap_deg(raw), want, places=10, msg=raw)

    def test_signed_deviation_definition(self):
        self.assertAlmostEqual(scan.signed_deviation(150.0, 180.0), -30.0, places=10)
        self.assertAlmostEqual(scan.signed_deviation(-150.0, 180.0), 30.0, places=10)
        self.assertAlmostEqual(scan.signed_deviation(-175.0, 180.0), 5.0, places=10)
        self.assertAlmostEqual(scan.signed_deviation(175.0, 180.0), -5.0, places=10)
        self.assertAlmostEqual(scan.signed_deviation(-0.1, 0.0), -0.1, places=10)

    def test_target_torsion(self):
        self.assertAlmostEqual(scan.target_torsion(-30.0, 180.0), 150.0, places=10)
        self.assertAlmostEqual(scan.target_torsion(30.0, 180.0), -150.0, places=10)
        self.assertAlmostEqual(scan.target_torsion(0.0, 180.0), 180.0, places=10)
        self.assertAlmostEqual(scan.target_torsion(185.0, 180.0), 5.0, places=10)

    def test_phase20_request_maps_to_opposite_signed(self):
        # Phase 20 target = 180 - request, so request is the negative signed value.
        for request in (-30, -5, 0, 5, 30):
            signed = scan.signed_deviation(scan.wrap_deg(180.0 - request), 180.0)
            self.assertAlmostEqual(signed, -request, places=10)


class TestModeGuard(unittest.TestCase):
    def test_rigid_is_allowed(self):
        self.assertEqual(scan.validate_mode("RIGID_SCAN_NO_RELAXATION"),
                         "RIGID_SCAN_NO_RELAXATION")

    def test_unimplemented_modes_raise(self):
        for mode in ("CONSTRAINED_RELAXED_SCAN", "GEO_OPT", "RELAXED", ""):
            with self.assertRaises(SystemExit, msg=mode):
                scan.validate_mode(mode)


class TestPhase20Reanalysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = rows()
        cls.by = {round(float(r["signed_deviation_deg"]), 6): r for r in cls.rows}

    def test_thirteen_valid_points(self):
        self.assertEqual(len(self.rows), 13)
        self.assertTrue(all(r["qm_valid"] == "True" for r in self.rows))
        self.assertTrue(all(r["mm_valid"] == "True" for r in self.rows))

    def test_minimum_is_signed_plus_five(self):
        self.assertAlmostEqual(float(self.by[5.0]["qm_relative_kcal"]), 0.0, places=6)
        self.assertGreater(float(self.by[-5.0]["qm_relative_kcal"]), 0.6)

    def test_plus_minus_thirty_energy_difference_unchanged(self):
        # Signed +30 is Phase 20 request -30 (lower); signed -30 is request +30.
        e_plus = float(self.by[30.0]["qm_relative_kcal"])
        e_minus = float(self.by[-30.0]["qm_relative_kcal"])
        self.assertAlmostEqual(e_plus, 11.8217745, places=3)
        self.assertAlmostEqual(e_minus, 15.8106499, places=3)
        self.assertAlmostEqual(e_plus - e_minus, -3.9888754, places=3)

    def test_phase20_equivalent_request_is_negative_signed(self):
        for r in self.rows:
            self.assertAlmostEqual(float(r["phase20_equivalent_request_deg"]),
                                   -float(r["signed_deviation_deg"]), places=6)

    def test_geometry_unchanged(self):
        self.assertTrue(all(r["geometry_unchanged"] == "True" for r in self.rows))


class TestFit(unittest.TestCase):
    def test_recovers_known_quadratic(self):
        c, b, a = 0.25, -2.0, 40.0
        pts = [(d, c + b * math.radians(d) + a * math.radians(d) ** 2)
               for d in (-10, -5, 0, 5, 10)]
        fit = ana.fit_quadratic(pts, 10)
        self.assertTrue(fit["usable"])
        self.assertAlmostEqual(fit["c"], c, places=8)
        self.assertAlmostEqual(fit["b"], b, places=8)
        self.assertAlmostEqual(fit["a"], a, places=8)
        self.assertAlmostEqual(fit["k_equiv_kcal_mol_rad2"], 2 * a, places=8)
        self.assertAlmostEqual(fit["vertex_theta_deg"], -math.degrees(b / (2 * a)), places=6)
        self.assertAlmostEqual(fit["r2"], 1.0, places=10)

    def test_missing_energies_are_excluded(self):
        pts = [(-10, None), (-5, 1.0), (0, 0.1), (5, 1.2), (10, None)]
        fit = ana.fit_quadratic(pts, 10)
        self.assertTrue(fit["usable"])
        self.assertEqual(fit["n_points"], 3)

    def test_too_few_points_is_not_usable(self):
        self.assertFalse(ana.fit_quadratic([(0, 0.0), (5, 1.0)], 10)["usable"])

    def test_window_limits_points(self):
        pts = [(d, float(d * d)) for d in (-30, -20, -10, -5, 0, 5, 10, 20, 30)]
        fit = ana.fit_quadratic(pts, 10)
        self.assertEqual(fit["n_points"], 5)
        self.assertEqual(fit["fit_range_deg"], [-10, 10])

    def test_linear_term_does_not_change_curvature_for_symmetric_grid(self):
        pts = [(d, 0.1 - 3.0 * math.radians(d) + 50.0 * math.radians(d) ** 2)
               for d in (-10, -5, 0, 5, 10)]
        full = ana.fit_quadratic(pts, 10)
        sym = ana.fit_symmetric(pts, 10)
        self.assertAlmostEqual(full["a"], sym["a"], places=10)
        self.assertAlmostEqual(full["k_equiv_kcal_mol_rad2"],
                               sym["k_equiv_kcal_mol_rad2"], places=10)
        self.assertGreater(full["r2"], sym["r2"])


class TestValidEnergyFiltering(unittest.TestCase):
    def test_failed_qm_not_in_qmin(self):
        out = [
            {"qm_valid": True, "qm_energy_Ha": -100.0, "mm_valid": True,
             "mm_eptot_kcal": 10.0},
            {"qm_valid": False, "qm_energy_Ha": -999.0, "mm_valid": True,
             "mm_eptot_kcal": 11.0},
        ]
        scan._relative(out)
        self.assertIsNone(out[1]["qm_relative_kcal"])
        self.assertAlmostEqual(out[0]["qm_relative_kcal"], 0.0, places=10)

    def test_failed_mm_not_in_mmin(self):
        out = [
            {"qm_valid": True, "qm_energy_Ha": -100.0, "mm_valid": True,
             "mm_eptot_kcal": 10.0},
            {"qm_valid": True, "qm_energy_Ha": -101.0, "mm_valid": False,
             "mm_eptot_kcal": 1.0},
        ]
        scan._relative(out)
        self.assertIsNone(out[1]["mm_relative_kcal"])
        self.assertAlmostEqual(out[0]["mm_relative_kcal"], 0.0, places=10)

    def test_valid_qm_requires_status_scf_exit_sha_geometry(self):
        good = {"scf_converged": True, "output_sha256": "abc", "energy_Ha": -1.0}
        ok, reason = scan._valid_qm(good, 0, True)
        self.assertTrue(ok, reason)
        for rec, code, unchanged in (
                ({"scf_converged": False, "output_sha256": "abc"}, 0, True),
                ({"scf_converged": True, "output_sha256": None}, 0, True),
                ({"scf_converged": True, "output_sha256": "abc"}, 1, True),
                ({"scf_converged": True, "output_sha256": "abc"}, 0, False)):
            ok, _ = scan._valid_qm(rec, code, unchanged)
            self.assertFalse(ok)

    def test_mm_requires_completion_rc_energy_order(self):
        good = {"mm_completed": "True", "sander_rc": "0", "mm_eptot_kcal": "10.0",
                "atom_order_ok": "true"}
        self.assertTrue(scan._valid_mm(good)[0])
        for key, value in (("mm_completed", "False"), ("sander_rc", "1"),
                           ("mm_eptot_kcal", None), ("atom_order_ok", "false")):
            bad = dict(good)
            bad[key] = value
            self.assertFalse(scan._valid_mm(bad)[0], key)

    def test_sha_mismatch_marks_qm_invalid(self):
        with PHASE20_MANIFEST.open(encoding="utf-8-sig", newline="") as fh:
            manifest = list(csv.DictReader(fh))
        row = next(r for r in manifest if r["tag"] == "devp00")
        row = dict(row)
        row["xyz_sha256"] = "0" * 64       # deliberately wrong
        out = scan._collect_rows([row], 180.0)
        self.assertFalse(out[0]["geometry_unchanged"])
        self.assertFalse(out[0]["qm_valid"])
        self.assertIn("geometry_changed", out[0]["qm_validity_reason"])


if __name__ == "__main__":
    unittest.main()
