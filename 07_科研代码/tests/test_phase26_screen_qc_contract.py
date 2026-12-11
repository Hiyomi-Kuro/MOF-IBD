"""Phase 26 screen QC contract tests."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase26_fixtures as fx
import phase26_screen_qc as screen_qc


class ScreenQcContractTests(unittest.TestCase):
    def test_pass_has_full_selected_candidate_object(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scene(Path(d))
            qc = scene["qc"]
        self.assertEqual(qc["status"], "PASS", qc["reasons"])
        self.assertEqual(qc["selection_status"], "SELECTED")
        self.assertEqual(qc["kind"], "phase26_screen_qc")
        self.assertEqual(qc["schema_version"], "phase26-screen-qc-v1")
        selected = qc["selected_candidate"]
        self.assertIsInstance(selected, dict)
        for key in ("job_id", "label", "status", "optimizer", "n_atoms",
                    "input", "output", "resources", "trajectory", "final_xyz",
                    "restart", "wfn", "input_sha256", "output_sha256",
                    "resources_sha256", "trajectory_sha256", "final_xyz_sha256",
                    "restart_sha256", "wfn_sha256"):
            self.assertIn(key, selected)
        self.assertEqual(selected["status"], "VALID")
        self.assertEqual(selected["n_atoms"], 46)
        self.assertEqual(selected["job_id"], qc["selected_job_id"])
        self.assertTrue(selected["wfn"]["path"].endswith("-RESTART.wfn"))
        self.assertTrue(selected["final_xyz"]["path"].endswith("-final.xyz"))

    def test_candidate_status_vocabulary_is_valid_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scene(Path(d))
            statuses = {c["status"] for c in scene["qc"]["candidates"]}
        self.assertTrue(statuses <= {"VALID", "INVALID"})
        self.assertNotIn("SCREEN_CANDIDATE_VALID", statuses)

    def test_no_winner_is_not_forced(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scene(Path(d), reductions={
                "A": 0.01, "B": 0.01, "C": 0.01, "D": 0.01})
            qc = scene["qc"]
        self.assertEqual(qc["selection_status"], "NO_WINNER")
        self.assertIsNone(qc["selected_candidate"])
        self.assertIsNone(qc["selected"])
        self.assertEqual(qc["status"], "FAIL")

    def test_validate_rejects_tampered_analysis_sha(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scene(Path(d))
            stored = json.loads(scene["qc_path"].read_text(encoding="utf-8"))
            stored["analysis_sha256"] = "0" * 64
            scene["qc_path"].write_text(json.dumps(stored), encoding="utf-8")
            verdict = screen_qc.validate(scene["qc_path"],
                                         fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])
        self.assertIn("ANALYSIS_SHA_CHANGED", verdict["reasons"])

    def test_validate_requires_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scene(Path(d))
            with self.assertRaises(TypeError):
                screen_qc.validate(scene["qc_path"])  # keyword-only contract

    def test_load_validated_refuses_a_fail(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scene(Path(d), reductions={
                "A": 0.01, "B": 0.01, "C": 0.01, "D": 0.01})
            with self.assertRaises(screen_qc.ScreenQcError):
                screen_qc.load_validated(scene["qc_path"],
                                         fingerprint_path=scene["fingerprint"])

    def test_changed_candidate_output_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scene(Path(d))
            run = scene["runs"][0]
            run["output"].write_text(
                run["output"].read_text(encoding="utf-8") + "\n# tamper\n",
                encoding="utf-8")
            verdict = screen_qc.validate(scene["qc_path"],
                                         fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("STATUS_CHANGED" in r or "OUTPUT_SHA_CHANGED" in r
                            or "SELECTED_OUTPUT_SHA_MISMATCH" in r
                            for r in verdict["reasons"]),
                        verdict["reasons"])


if __name__ == "__main__":
    unittest.main()
