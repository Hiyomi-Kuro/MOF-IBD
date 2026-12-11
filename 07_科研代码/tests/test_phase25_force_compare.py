"""Phase 25 cutoff force comparison tests (re-run reference, raw re-validation)."""
from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

import phase25_fixtures as fx
import phase25_force_compare as fc


class CompareTests(unittest.TestCase):
    def test_same_build_rerun_vs_300_passes(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
        result = scene["result"]
        self.assertEqual(result["status"], "PASS", result["reason"])
        self.assertTrue(result["geometry_identical"])
        self.assertTrue(result["same_method_except_cutoff"])
        self.assertEqual(result["reference_rerun"]["input"]["path"],
                         result["force_reference"]["input"]["path"])
        self.assertEqual(result["reference_cutoff_Ry"], 250.0)
        self.assertEqual(result["candidate_cutoff_Ry"], 300.0)

    def test_historical_reference_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            result = fc.compare(fc.HISTORICAL_REFERENCE, scene["candidate"],
                                fingerprint_path=scene["fingerprint"])
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("HISTORICAL_REFERENCE_IS_NOT_A_RERUN", result["reason"])

    def test_rel_cutoff_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            text = scene["candidate"].read_text(encoding="utf-8")
            text = re.sub(r"REL_CUTOFF\s+\S+", "REL_CUTOFF 60", text, count=1)
            scene["candidate"].write_text(text, encoding="utf-8")
            result = fc.compare(scene["reference"], scene["candidate"],
                                fingerprint_path=scene["fingerprint"])
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("METHOD_DIFFERS", result["reason"])

    def test_reference_cutoff_must_be_250(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d), ref_cutoff=300.0)
        self.assertEqual(scene["result"]["status"], "INVALID")
        self.assertIn("REFERENCE_CUTOFF", scene["result"]["reason"])

    def test_geometry_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            text = scene["candidate"].read_text(encoding="utf-8")
            text = re.sub(r"(C\s+)(\d+\.\d+)", lambda m: m.group(1) +
                          f"{float(m.group(2)) + 0.01:.6f}", text, count=1)
            scene["candidate"].write_text(text, encoding="utf-8")
            result = fc.compare(scene["reference"], scene["candidate"],
                                fingerprint_path=scene["fingerprint"])
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("GEOMETRY_DIFFERS", result["reason"])

    def test_binary_fingerprint_difference_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            payload = fx.fingerprint(target={"binary_sha256": "2" * 64})
            fp_path = fx.write_json(Path(d) / "fp2.json", payload)
            result = fc.compare(scene["reference"], scene["candidate"],
                                fingerprint_path=fp_path)
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("REFERENCE_FINGERPRINT", result["reason"])

    def test_data_fingerprint_difference_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d), env_equal=False)
        self.assertEqual(scene["result"]["status"], "INVALID")
        self.assertIn("CANDIDATE_FINGERPRINT", scene["result"]["reason"])

    def test_missing_fingerprint_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            result = fc.compare(scene["reference"], scene["candidate"])
        self.assertEqual(result["status"], "INVALID")
        self.assertIn("TARGET_FINGERPRINT_NOT_SUPPLIED", result["reason"])

    def test_missing_candidate_output_is_not_run(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d), missing_candidate_output=True)
        self.assertEqual(scene["result"]["status"], "NOT_RUN")

    def test_failing_metrics_is_fail_not_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d), scale=1.5)
        self.assertEqual(scene["result"]["status"], "FAIL")


class DetailAndQcTests(unittest.TestCase):
    def test_csv_uses_the_rerun_reference(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            rows = fc._csv_rows(scene["detail"])
            self.assertTrue(rows)
            expected = fc.sha(scene["reference"])
            self.assertTrue(all(r["reference_input_sha256"] == expected
                                for r in rows))
            self.assertEqual(rows[0]["reference_input_sha256"],
                             scene["result"]["reference_rerun"]["input"]["sha256"])

    def test_qc_passes_for_a_good_pair(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            verdict = fc.validate_qc(scene["comparison"],
                                     fingerprint_path=scene["fingerprint"],
                                     expected_cutoff=300.0,
                                     detail_path=scene["detail"])
        self.assertTrue(verdict["ok"], verdict["reasons"])

    def test_qc_rejects_historical_reference_pointer(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            data = json.loads(scene["comparison"].read_text(encoding="utf-8"))
            data["reference_rerun"]["input"]["path"] = fc.rel(fc.HISTORICAL_REFERENCE)
            scene["comparison"].write_text(json.dumps(data), encoding="utf-8")
            verdict = fc.validate_qc(scene["comparison"],
                                     fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])
        self.assertIn("HISTORICAL_REFERENCE_NOT_A_RERUN", verdict["reasons"])

    def test_qc_rejects_tampered_metric(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            data = json.loads(scene["comparison"].read_text(encoding="utf-8"))
            data["comparison"]["max_component_error_Ha_bohr"] = 0.0
            scene["comparison"].write_text(json.dumps(data), encoding="utf-8")
            verdict = fc.validate_qc(scene["comparison"],
                                     fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])
        self.assertIn("COMPARISON_FIELD_TAMPERED:max_component_error_Ha_bohr",
                      verdict["reasons"])

    def test_qc_rejects_tampered_csv(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            text = scene["detail"].read_text(encoding="utf-8-sig")
            text = text.replace(",Fref_x", ",Fref_x", 1)
            lines = text.splitlines()
            cells = lines[1].split(",")
            cells[2] = "999.0"
            lines[1] = ",".join(cells)
            scene["detail"].write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
            verdict = fc.validate_qc(scene["comparison"],
                                     fingerprint_path=scene["fingerprint"],
                                     detail_path=scene["detail"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("DETAIL_CSV_TAMPERED" in r for r in verdict["reasons"]))

    def test_qc_rejects_missing_force_table(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            text = scene["candidate_output"].read_text(encoding="utf-8")
            text = "\n".join(line for line in text.splitlines()
                             if not line.startswith(" FORCES|"))
            scene["candidate_output"].write_text(text, encoding="utf-8")
            verdict = fc.validate_qc(scene["comparison"],
                                     fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("FORCE" in r for r in verdict["reasons"]))

    def test_qc_rejects_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            scene["candidate"].with_suffix(".exit_code").write_text(
                "2\n", encoding="utf-8")
            verdict = fc.validate_qc(scene["comparison"],
                                     fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("EXIT" in r for r in verdict["reasons"]))

    def test_qc_rejects_manifest_cutoff_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d))
            verdict = fc.validate_qc(scene["comparison"],
                                     fingerprint_path=scene["fingerprint"],
                                     manifest_cutoff=350.0)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("DIFFERS_FROM_MANIFEST" in r for r in verdict["reasons"]))

    def test_criteria_sha_is_unchanged(self):
        self.assertEqual(fc.sha(fc.CRITERIA), fc.EXPECTED_CRITERIA_SHA)


class PromotionTests(unittest.TestCase):
    def test_300_fail_promotes_350(self):
        info = fc.promotion(300.0, {"pass": False})
        self.assertEqual(info["next"], "force_compare")
        self.assertEqual(info["cutoff"], 350.0)

    def test_400_fail_requires_method_reassessment(self):
        info = fc.promotion(400.0, {"pass": False})
        self.assertEqual(info["next"], "method_reassessment")
        self.assertIsNone(info["cutoff"])

    def test_pass_enters_screen(self):
        info = fc.promotion(300.0, {"pass": True})
        self.assertEqual(info["next"], "optimizer_screen")


if __name__ == "__main__":
    unittest.main()
