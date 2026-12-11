#!/usr/bin/env python
"""Phase 23 C17 method gate: acetamide convergence is not coordinate control."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase23_c17_method as c17  # noqa: E402
import phase23_hpc_gate as gate  # noqa: E402


def run(k, deviation, *, geo_pass=True, status="OK_GEO_OPT", exit_code=0):
    return {
        "k_kcal_mol_rad2": k, "status": status, "exit_code": exit_code,
        "restraint_active": True, "colvar_recognised": True,
        "final_deviation_deg": deviation,
        "final_restraint_energy_kcal": 0.2,
        "geo_opt_criteria": {"geo_opt_criteria_pass": geo_pass},
    }


class TestEvaluation(unittest.TestCase):
    def test_phase22_values_fail_one_degree_tolerance(self):
        runs = [run(10, -7.965021), run(20, -6.273572),
                run(50, 3.774412, geo_pass=False),
                run(200, None, geo_pass=False, status="SCF_NOT_CONVERGED")]
        result = c17.evaluate(runs, 1.0)
        self.assertEqual(result["n_pass"], 0)
        by_k = {r["k_kcal_mol_rad2"]: r for r in result["runs"]}
        self.assertTrue(by_k[10]["geo_opt_criteria_pass"])
        self.assertFalse(by_k[10]["within_tolerance"])
        self.assertFalse(by_k[50]["geo_opt_criteria_pass"])
        self.assertIsNone(by_k[200]["abs_deviation_deg"])

    def test_wide_tolerance_would_pass_geometrically(self):
        runs = [run(10, -0.5)]
        self.assertEqual(c17.evaluate(runs, 1.0)["n_pass"], 1)


class TestStatusFile(unittest.TestCase):
    def test_main_writes_pending_even_if_deviation_small(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            src = tmp / "restraint.json"
            src.write_text(json.dumps({
                "sign_convention": "CP2K_TORSION = -IUPAC_dihedral",
                "runs": [run(10, -0.2)],
            }), encoding="utf-8")
            out = tmp / "status.json"
            c17.main(["--restraint", str(src), "--out", str(out)])
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "QM_REFERENCE_PENDING_METHOD")
            self.assertFalse(data["ring_structure_ok"])
            self.assertFalse(data["method_validated"])
            self.assertFalse(data["c17_can_submit"])
            self.assertTrue(data["acetamide_is_not_upa"])
            self.assertEqual(data["tolerance_deg"], 1.0)
            self.assertNotIn("energies", data)
            self.assertNotIn("curve", data)

    def test_gate_rejects_pending_status(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            src = tmp / "restraint.json"
            src.write_text(json.dumps({"runs": [run(10, -0.2)]}), encoding="utf-8")
            out = tmp / "status.json"
            c17.main(["--restraint", str(src), "--out", str(out)])
            verdict = gate.validate_c17_method(out)
            self.assertFalse(verdict["ok"])
            self.assertTrue(any("C17_METHOD_STATUS" in r for r in verdict["reasons"]))
            self.assertTrue(any("RING_STRUCTURE" in r for r in verdict["reasons"]))

    def test_non_positive_tolerance_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                c17.main(["--tolerance-deg", "0"])

    def test_real_phase22_status_is_pending(self):
        path = ROOT / "03_UPA分子研究/Phase23_improper_QM/C17_method_status.json"
        self.assertTrue(path.exists())
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "QM_REFERENCE_PENDING_METHOD")
        self.assertEqual(data["c17_parameter_order"], "22/25/26/27")
        self.assertFalse(data["ring_structure_ok"])
        self.assertIn("RING_CLOSURE_REQUIRES_COLLECTIVE",
                      data["c17_scan_feasibility"])


if __name__ == "__main__":
    unittest.main()
