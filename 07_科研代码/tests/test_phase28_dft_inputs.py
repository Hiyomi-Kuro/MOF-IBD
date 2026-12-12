"""Phase 28 DFT input pairing and frozen-method tests.

The bundle contains prepared inputs only; no CP2K output exists.  These tests
assert the structure and the frozen constants, never a scientific result.
"""
from __future__ import annotations

import csv
import hashlib
import unittest
from pathlib import Path

import phase26_force_compare as fc
import phase26_force_run_qc as fq
import phase28_verify_bundle as verify

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase28_HPC_submission_bundle"
PHASE26 = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"


def rows() -> list:
    with (BUNDLE / "job_manifest.csv").open(encoding="utf-8-sig",
                                            newline="") as fh:
        return list(csv.DictReader(fh))


class FrozenDFTMethodTests(unittest.TestCase):
    def test_criteria_sha_is_the_phase22_freeze(self):
        self.assertEqual(
            fc.EXPECTED_CRITERIA_SHA,
            "cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac")
        self.assertEqual(verify.CRITERIA_SHA, fc.EXPECTED_CRITERIA_SHA)

    def test_cutoff_ladder_is_frozen(self):
        self.assertEqual(fc.REFERENCE_CUTOFF, 250.0)
        self.assertEqual(fc.ALLOWED_CANDIDATES, (300.0, 350.0, 400.0))
        self.assertEqual(fq.ALLOWED_CUTOFFS, (250.0, 300.0, 350.0, 400.0))
        self.assertEqual(fc.promotion(300.0, {"pass": False})["cutoff"], 350.0)
        self.assertEqual(fc.promotion(350.0, {"pass": False})["cutoff"], 400.0)
        self.assertEqual(fc.promotion(400.0, {"pass": False})["next"],
                         "method_reassessment")

    def test_manifest_has_46_atom_pair_and_6_atom_smoke(self):
        by_job = {row["job_id"]: row for row in rows()}
        self.assertEqual(by_job["smoke_water_dimer"]["n_atoms"], "6")
        for job in ("force250_reference", "force300"):
            row = by_job[job]
            self.assertEqual(row["n_atoms"], "46")
            self.assertEqual(row["charge"], "0")
            self.assertEqual(row["multiplicity"], "1")
            self.assertEqual(row["rel_cutoff_Ry"], "80")
            self.assertEqual(row["box_A"], "30")
            self.assertEqual(row["psolver"], "ANALYTIC")
            self.assertEqual(row["mem_request"], "24G")
            self.assertEqual(row["max_walltime"], "48:00:00")
            self.assertEqual(row["omp_threads"], "8")
        self.assertEqual(by_job["force250_reference"]["cutoff_Ry"], "250")
        self.assertEqual(by_job["force300"]["cutoff_Ry"], "300")

    def test_force_pair_shares_geometry_and_differs_only_by_cutoff(self):
        problems = verify.input_pair_audit(BUNDLE, rows())
        self.assertEqual(problems, [])

    def test_inputs_are_the_frozen_phase26_inputs(self):
        by_job = {row["job_id"]: row for row in rows()}
        for job in ("smoke_water_dimer", "force250_reference", "force300"):
            path = BUNDLE / by_job[job]["input"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                             by_job[job]["input_sha256"])
            fresh = hashlib.sha256(path.read_bytes()).hexdigest()
            frozen = hashlib.sha256((PHASE26 / by_job[job]["input"]).read_bytes())
            self.assertEqual(fresh, frozen.hexdigest())

    def test_force_print_block_is_present(self):
        for relpath in ("inputs/force_reference/upa_neutral_c1_force250.inp",
                        "inputs/force_convergence/upa_neutral_c1_force300.inp"):
            text = (BUNDLE / relpath).read_text(encoding="utf-8")
            self.assertIn("&FORCES", text)
            self.assertIn("ON", text)

    def test_no_wfn_restart_is_declared_for_the_force_runs(self):
        for row in rows():
            self.assertEqual(row.get("input_wfn"), "")
            text = (BUNDLE / row["input"]).read_text(encoding="utf-8")
            self.assertNotIn("SCF_GUESS RESTART", text)
            self.assertNotIn("SCF_GUESS   RESTART", text)

    def test_screen_rule_is_frozen(self):
        import phase24_upa_screen_analyze as rule
        self.assertEqual(rule.SELECTION_RULE["version"], "phase24-screen-rule-v1")
        self.assertEqual(
            rule.SELECTION_RULE_SHA,
            "869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c")
        self.assertEqual(rule.SELECTION_RULE["minimum_score_margin_over_second"],
                         0.02)
        self.assertEqual(rule.SELECTION_RULE["minimum_max_force_reduction"], 0.05)
        self.assertTrue(rule.SELECTION_RULE["total_energy_is_not_a_criterion"])

    def test_no_real_run_evidence_is_registered(self):
        statuses = {row["job_id"]: row["status"] for row in rows()}
        self.assertEqual(statuses["smoke_water_dimer"], "READY")
        self.assertEqual(statuses["force250_reference"], "WAIT_SMOKE_QC")
        self.assertEqual(statuses["force300"], "WAIT_FORCE_QC")
        for name in ("target_build_fingerprint.json",
                     "reasoning", "smoke_qc.json", "comparison.json"):
            path = BUNDLE / name
            if path.name == "target_build_fingerprint.json":
                import json
                payload = json.loads(path.read_text(encoding="utf-8-sig"))
                self.assertEqual(payload["status"], "PENDING_TARGET_BUILD")


if __name__ == "__main__":
    unittest.main()
