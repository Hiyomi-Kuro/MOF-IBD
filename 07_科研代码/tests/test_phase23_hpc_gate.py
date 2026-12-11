#!/usr/bin/env python
"""Phase 23 gate tests: evidence, SHA binding, no free-text promotion."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase23_force_compare as fc  # noqa: E402
import phase23_hpc_gate as gate  # noqa: E402


def smoke_qc(path: Path, **overrides) -> Path:
    data = {
        "kind": "smoke_qc", "phase": 23, "scope": "TARGET_CLUSTER",
        "job_id": "smoke_water_dimer", "status": "PASS", "failures": [],
        "exit_code": 0, "program_ended": True, "scf_converged": True,
        "force_table_complete": True, "n_atoms": 6,
        "input_sha256": "a" * 64, "output_sha256": "b" * 64,
        "binary_sha256": "c" * 64, "cp2k_version": "2026.2",
        "data_fingerprint": {name: "d" * 64 for name in gate.DATA_FILES},
    }
    data.update(overrides)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def cutoff_qc(path: Path, **overrides) -> Path:
    data = {
        "kind": "cutoff_force_qc", "phase": 23, "status": "PASS", "reasons": [],
        "criteria_sha256": fc.EXPECTED_CRITERIA_SHA,
        "reference_cutoff_Ry": 250.0, "candidate_cutoff_Ry": 300.0,
        "candidate_input_sha256": "e" * 64, "candidate_output_sha256": "f" * 64,
        "geometry_identical": True, "same_method_except_cutoff": True,
        "n_atoms": 46,
    }
    data.update(overrides)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def screen_qc(path: Path, **overrides) -> Path:
    data = {"kind": "screen_qc", "phase": 23, "status": "PASS", "reasons": [],
            "selected_label": "B", "selected_job_id": "upa_neutral_c1_screen_B"}
    data.update(overrides)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def geometry_evidence(path: Path, **overrides) -> Path:
    data = {
        "kind": "geometry_evidence", "phase": 23, "status": "GEO_OPT_CONVERGED",
        "exit_code": 0, "program_ended": True, "scf_converged": True,
        "criteria_pass": True, "criteria_flags_pass": True,
        "geo_opt_completed": True, "n_atoms": 46,
        "input_sha256": "1" * 64, "output_sha256": "2" * 64,
        "final_xyz_sha256": "3" * 64, "last_frame_sha256": "3" * 64,
    }
    data.update(overrides)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def c17_status(path: Path, **overrides) -> Path:
    data = {"kind": "c17_method_validation", "status": "METHOD_VALIDATED",
            "tolerance_deg": 1.0, "ring_structure_ok": True}
    data.update(overrides)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def manifest_rows():
    return [
        {"job_id": "smoke_water_dimer", "job_group": "smoke_test",
         "input_sha256": "a" * 64, "status": "READY"},
        {"job_id": "force300", "job_group": "force_convergence",
         "input_sha256": "e" * 64, "status": "WAIT_SMOKE_QC"},
        {"job_id": "upa_neutral_c1_screen_A", "job_group": "optimizer_screen",
         "input_sha256": "9" * 64, "status": "WAIT_FORCE_QC"},
        {"job_id": "upa_neutral_c1_screen_B", "job_group": "optimizer_screen",
         "input_sha256": "8" * 64, "status": "WAIT_FORCE_QC"},
        {"job_id": "c16_devp00", "job_group": "improper_C16",
         "input_sha256": "1" * 64, "status": "WAIT_GEOMETRY"},
        {"job_id": "c17_method", "job_group": "improper_C17",
         "input_sha256": "", "status": "WAIT_METHOD_VALIDATION"},
    ]


class TestSmokeEvidence(unittest.TestCase):
    def test_target_smoke_passes(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json")
            verdict = gate.validate_smoke_qc(qc)
            self.assertTrue(verdict["ok"], verdict["reasons"])
            self.assertEqual(verdict["evidence_sha256"], gate.sha(qc))

    def test_local_smoke_never_promotes(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json", scope="LOCAL_REFERENCE_BUILD")
            verdict = gate.validate_smoke_qc(qc)
            self.assertFalse(verdict["ok"])
            self.assertIn("SMOKE_QC_NOT_TARGET_CLUSTER", verdict["reasons"])

    def test_bad_exit_code_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json", exit_code=1)
            self.assertIn("SMOKE_EXIT_CODE_NOT_ZERO",
                          gate.validate_smoke_qc(qc)["reasons"])

    def test_incomplete_fingerprint_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json", data_fingerprint={"BASIS_MOLOPT": "x"})
            self.assertIn("SMOKE_DATA_FINGERPRINT_INCOMPLETE",
                          gate.validate_smoke_qc(qc)["reasons"])

    def test_job_binding_enforced(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json", input_sha256="z" * 64)
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "force_convergence", qc)


class TestForceQcBuilder(unittest.TestCase):
    def test_synthetic_pass_comparison_becomes_qc(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "comparison.json"
            path.write_text(json.dumps({
                "status": "PASS",
                "criteria_sha256": fc.EXPECTED_CRITERIA_SHA,
                "reference_cutoff_Ry": 250.0, "candidate_cutoff_Ry": 300.0,
                "geometry_identical": True, "same_method_except_cutoff": True,
                "force_candidate": {"valid": True, "n_atoms": 46,
                                    "input": {"sha256": "e" * 64},
                                    "output_sha256": "f" * 64},
                "comparison": {"max_component_error_Ha_bohr": 1e-5,
                               "rms_component_error_relative_nonzero": 0.01,
                               "force_component_correlation": 0.9999},
                "evaluation": {"pass": True, "checks": {}},
            }), encoding="utf-8")
            qc = gate.build_cutoff_force_qc(path)
            self.assertEqual(qc["status"], "PASS", qc["reasons"])
            self.assertEqual(qc["candidate_cutoff_Ry"], 300.0)
            self.assertEqual(qc["candidate_input_sha256"], "e" * 64)

    def test_non_pass_comparison_is_fail(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "comparison.json"
            path.write_text(json.dumps({
                "status": "NOT_RUN", "criteria_sha256": fc.EXPECTED_CRITERIA_SHA,
                "reference_cutoff_Ry": 250.0, "candidate_cutoff_Ry": 300.0,
                "geometry_identical": True, "same_method_except_cutoff": True,
                "force_candidate": {"valid": False, "n_atoms": None},
                "comparison": {}, "evaluation": {"pass": False},
            }), encoding="utf-8")
            qc = gate.build_cutoff_force_qc(path)
            self.assertEqual(qc["status"], "FAIL")


class TestPromotion(unittest.TestCase):
    def test_no_evidence_file(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "force_convergence",
                                  Path(d) / "missing.json")

    def test_local_smoke_cannot_promote(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json", scope="LOCAL_REFERENCE_BUILD")
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "force_convergence", qc)

    def test_target_smoke_promotes_and_logs_sha(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json")
            result = gate.promote_rows(manifest_rows(), "force_convergence", qc)
            force = [r for r in result["rows"] if r["job_group"] == "force_convergence"][0]
            self.assertEqual(force["status"], "READY")
            self.assertEqual(result["log"]["evidence_sha256"], gate.sha(qc))
            self.assertEqual(result["log"]["evidence_kind"], "smoke_qc")
            self.assertEqual(result["log"]["job_id"], "smoke_water_dimer")

    def test_force_qc_cutoff_binding(self):
        with tempfile.TemporaryDirectory() as d:
            qc = cutoff_qc(Path(d) / "f.json", candidate_input_sha256="0" * 64)
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "optimizer_screen", qc)

    def test_force_qc_fail_status_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            qc = cutoff_qc(Path(d) / "f.json", status="FAIL",
                           reasons=["FROZEN_CRITERIA_NOT_MET"])
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "optimizer_screen", qc)

    def test_force_qc_passes_with_matching_input(self):
        with tempfile.TemporaryDirectory() as d:
            qc = cutoff_qc(Path(d) / "f.json")
            rows = manifest_rows()
            rows[1]["status"] = "READY"          # force group already promoted
            result = gate.promote_rows(rows, "optimizer_screen", qc)
            promoted = [r["job_id"] for r in result["rows"]
                        if r["job_group"] == "optimizer_screen"]
            self.assertEqual(len(promoted), 2)

    def test_force_qc_rejected_when_upstream_not_ready(self):
        with tempfile.TemporaryDirectory() as d:
            qc = cutoff_qc(Path(d) / "f.json")
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "optimizer_screen", qc)

    def test_screen_qc_requires_selection(self):
        with tempfile.TemporaryDirectory() as d:
            qc = screen_qc(Path(d) / "s.json", selected_label=None,
                           selected_job_id=None)
            self.assertIn("SCREEN_QC_WITHOUT_SELECTION",
                          gate.validate_screen_qc(qc)["reasons"])

    def test_screen_qc_promotes_continuation(self):
        with tempfile.TemporaryDirectory() as d:
            qc = screen_qc(Path(d) / "s.json")
            rows = manifest_rows()
            for row in rows:
                if row["job_group"] == "optimizer_screen":
                    row["status"] = "READY"
            rows.append({"job_id": "upa_neutral_c1_prod_B_s1",
                         "job_group": "optimizer_continuation",
                         "input_sha256": "7" * 64, "status": "WAIT_SCREEN_QC"})
            result = gate.promote_rows(rows, "optimizer_continuation", qc)
            self.assertEqual(result["promoted"], ["upa_neutral_c1_prod_B_s1"])

    def test_geometry_evidence_must_be_converged(self):
        with tempfile.TemporaryDirectory() as d:
            ev = geometry_evidence(Path(d) / "g.json",
                                   status="GEO_OPT_NOT_CONVERGED",
                                   criteria_pass=False)
            self.assertIn("GEOMETRY_STATUS=GEO_OPT_NOT_CONVERGED",
                          gate.validate_geometry_evidence(ev)["reasons"])
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "improper_C16", ev)

    def test_geometry_evidence_promotes_c16(self):
        with tempfile.TemporaryDirectory() as d:
            ev = geometry_evidence(Path(d) / "g.json", input_sha256="1" * 64)
            result = gate.promote_rows(manifest_rows(), "improper_C16", ev)
            self.assertEqual(result["promoted"], ["c16_devp00"])

    def test_c17_pending_cannot_promote(self):
        with tempfile.TemporaryDirectory() as d:
            st = c17_status(Path(d) / "c17.json",
                            status="QM_REFERENCE_PENDING_METHOD",
                            ring_structure_ok=False)
            with self.assertRaises(gate.GateError):
                gate.promote_rows(manifest_rows(), "improper_C17", st)

    def test_already_ready_is_not_promoted_twice(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json")
            rows = manifest_rows()
            rows[1]["status"] = "READY"
            with self.assertRaises(gate.GateError):
                gate.promote_rows(rows, "force_convergence", qc)


class TestChainReport(unittest.TestCase):
    def test_ready_without_evidence_detected(self):
        rows = manifest_rows()
        rows[1]["status"] = "READY"
        report = gate.dependency_report(rows, [])
        self.assertFalse(report["ok"])
        self.assertTrue(any("READY_WITHOUT_EVIDENCE" in p for p in report["problems"]))

    def test_tampered_evidence_detected(self):
        with tempfile.TemporaryDirectory() as d:
            qc = smoke_qc(Path(d) / "qc.json")
            result = gate.promote_rows(manifest_rows(), "force_convergence", qc)
            qc.write_text(qc.read_text(encoding="utf-8").replace("TARGET_CLUSTER",
                                                                 "LOCAL_REFERENCE_BUILD"),
                          encoding="utf-8")
            report = gate.dependency_report(result["rows"], [result["log"]])
            self.assertFalse(report["ok"])
            self.assertTrue(any("PROMOTION_EVIDENCE_SHA_CHANGED" in p
                                for p in report["problems"]))


if __name__ == "__main__":
    unittest.main()
