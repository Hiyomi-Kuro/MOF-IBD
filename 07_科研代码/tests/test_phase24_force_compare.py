"""Phase 24 cutoff force comparison tests (raw-file re-validation)."""
from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as fx
import phase24_force_compare as fc24


class ComparisonTests(unittest.TestCase):
    def test_same_build_250_vs_300_passes(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
        result = force["result"]
        self.assertEqual(result["status"], "PASS", result["reason"])
        self.assertTrue(result["geometry_identical"])
        self.assertTrue(result["same_method_except_cutoff"])
        self.assertTrue(result["environment"]["identical"])
        self.assertTrue(result["evaluation"]["pass"])
        self.assertEqual(result["reference_cutoff_Ry"], 250.0)
        self.assertEqual(result["candidate_cutoff_Ry"], 300.0)

    def test_historical_reference_without_a_rerun_is_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            data = json.loads(force["comparison"].read_text(encoding="utf-8"))
            data["reference_input"] = ("03_UPA分子研究/Phase20_UPA_QM/forces/"
                                       "upa_neutral_c1_force250.inp")
            data["reference_rerun"] = None
            force["comparison"].write_text(json.dumps(data), encoding="utf-8")
            verdict = fc24.validate_cutoff_qc(force["comparison"])
        self.assertFalse(verdict["ok"])
        self.assertIn("HISTORICAL_REFERENCE_NEEDS_RERUN", verdict["reasons"])

    def test_rel_cutoff_change_is_not_a_cutoff_only_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            text = force["candidate"].read_text(encoding="utf-8")
            text = re.sub(r"REL_CUTOFF\s+\S+", "REL_CUTOFF 60", text, count=1)
            force["candidate"].write_text(text, encoding="utf-8")
            result = fc24.compare(force["reference"], force["candidate"],
                                  reference_rerun=force["rerun"])
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("METHOD_DIFFERS", result["reason"])

    def test_geometry_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            text = force["candidate"].read_text(encoding="utf-8")
            text = re.sub(r"(H\s+)(\d+\.\d+)", lambda m: m.group(1) +
                          f"{float(m.group(2)) + 0.01:.6f}", text, count=1)
            force["candidate"].write_text(text, encoding="utf-8")
            result = fc24.compare(force["reference"], force["candidate"],
                                  reference_rerun=force["rerun"])
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("GEOMETRY_DIFFERS", result["reason"])

    def test_missing_candidate_output_is_not_run(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            force["candidate_output"].unlink()
            result = fc24.compare(force["reference"], force["candidate"],
                                  reference_rerun=force["rerun"])
        self.assertEqual(result["status"], "NOT_RUN")

    def test_failing_criteria_is_fail_not_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force", forces_scale=1.5)
        self.assertEqual(force["result"]["status"], "FAIL")


class RevalidationTests(unittest.TestCase):
    def test_good_comparison_validates(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            verdict = fc24.validate_cutoff_qc(force["comparison"])
        self.assertTrue(verdict["ok"], verdict["reasons"])

    def test_tampered_aggregate_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            data = json.loads(force["comparison"].read_text(encoding="utf-8"))
            data["comparison"]["max_component_error_Ha_bohr"] = 0.0
            force["comparison"].write_text(json.dumps(data), encoding="utf-8")
            verdict = fc24.validate_cutoff_qc(force["comparison"])
        self.assertFalse(verdict["ok"])
        self.assertIn("COMPARISON_FIELD_TAMPERED:max_component_error_Ha_bohr",
                      verdict["reasons"])

    def test_manifest_cutoff_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            verdict = fc24.validate_cutoff_qc(force["comparison"],
                                              manifest_cutoff=350.0)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("DIFFERS_FROM_MANIFEST" in r for r in verdict["reasons"]))

    def test_manifest_input_sha_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            verdict = fc24.validate_cutoff_qc(force["comparison"],
                                              manifest_input_sha="0" * 64)
        self.assertFalse(verdict["ok"])
        self.assertIn("CANDIDATE_INPUT_SHA_DIFFERS_FROM_MANIFEST", verdict["reasons"])

    def test_qc_wrapper_must_match_its_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            qc = json.loads(force["qc"].read_text(encoding="utf-8"))
            qc["candidate_cutoff_Ry"] = 350.0
            force["qc"].write_text(json.dumps(qc), encoding="utf-8")
            verdict = fc24.validate_cutoff_qc(force["qc"])
        self.assertFalse(verdict["ok"])
        self.assertIn("QC_CUTOFF_DIFFERS_FROM_COMPARISON", verdict["reasons"])

    def test_real_phase23_not_run_comparison_is_not_promotable(self):
        real = (fc24.ROOT / "03_UPA分子研究/Phase23_UPA_QM/forces/"
                "force_cutoff_comparison.json")
        if not real.exists():
            self.skipTest("Phase 23 comparison absent")
        verdict = fc24.validate_cutoff_qc(real)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("WRONG_EVIDENCE_KIND" in r or "NOT_RUN" in r
                            for r in verdict["reasons"]))

    def test_criteria_sha_is_reported_not_rewritten(self):
        import phase24_force_compare as mod
        before = mod.sha(mod.CRITERIA)
        audit = mod.base.criteria_audit(mod.CRITERIA,
                                        mod.base.REFERENCE_INP.with_suffix(".out"))
        after = mod.sha(mod.CRITERIA)
        self.assertEqual(before, after)
        self.assertEqual(mod.EXPECTED_CRITERIA_SHA, before)
        self.assertTrue(audit["sha_matches_phase23_audit_constant"])
        self.assertTrue(audit["thresholds_unchanged"])


if __name__ == "__main__":
    unittest.main()
