#!/usr/bin/env python
"""Phase 23 bundle/submitter tests.

The bundle is built into a temporary directory; nothing here touches the real
Phase 23 bundle or the Phase 22 bundle.
"""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase23_force_compare as fc  # noqa: E402
import phase23_hpc_bundle as bundle  # noqa: E402
import phase23_hpc_gate as gate  # noqa: E402
import phase23_submit as submit  # noqa: E402
import phase23_verify_bundle as verify  # noqa: E402


def build_temp(tmp: Path) -> Path:
    dest = tmp / "bundle"
    bundle.build(dest, tmp / "stage", 300.0)
    return dest


def read_manifest(dest: Path) -> list:
    with (dest / "job_manifest.csv").open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


class TestBuild(unittest.TestCase):
    def test_build_and_verify(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            result = verify.verify(dest)
            self.assertTrue(result["ok"], result["problems"])
            self.assertEqual(result["n_inputs"], 2)
            rows = read_manifest(dest)
            by_group = {r["job_group"]: r for r in rows}
            self.assertEqual(by_group["smoke_test"]["status"], "READY")
            self.assertEqual(by_group["force_convergence"]["status"], "WAIT_SMOKE_QC")
            self.assertEqual(by_group["force_convergence"]["prerequisite"], "smoke_test")

    def test_force_input_is_cutoff_only(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            row = [r for r in read_manifest(dest)
                   if r["job_group"] == "force_convergence"][0]
            a = fc.read_input(fc.REFERENCE_INP)
            b = fc.read_input(dest / row["input"])
            self.assertTrue(fc.geometry_check(a, b)[0])
            self.assertTrue(fc.same_method_except_cutoff(a, b)["same"])
            self.assertEqual(b["cutoff_Ry"], 300.0)
            self.assertTrue(b["forces_print"])

    def test_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            build_temp(tmp)
            with self.assertRaises(SystemExit):
                bundle.build(tmp / "bundle", tmp / "stage2", 300.0)

    def test_verify_detects_changed_input(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            target = dest / "inputs/smoke_test/smoke_water_dimer_energy_force.inp"
            target.write_text(target.read_text(encoding="utf-8") + "\n# changed\n",
                              encoding="utf-8")
            result = verify.verify(dest)
            self.assertFalse(result["ok"])
            self.assertTrue(any("SHA" in p for p in result["problems"]))

    def test_verify_detects_orphan(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            (dest / "inputs/smoke_test/orphan.inp").write_text("x", encoding="utf-8")
            result = verify.verify(dest)
            self.assertFalse(result["ok"])
            self.assertTrue(any("ORPHAN_INPUT" in p for p in result["problems"]))

    def test_verify_detects_ready_without_promotion(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            rows = read_manifest(dest)
            for row in rows:
                if row["job_group"] == "force_convergence":
                    row["status"] = "READY"
            with (dest / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            bundle.write_sha_sums(dest)
            result = verify.verify(dest)
            self.assertFalse(result["ok"])
            self.assertTrue(any("READY_WITHOUT_PROMOTION" in p for p in result["problems"]))

    def test_promotion_with_target_smoke_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            row = [r for r in read_manifest(dest) if r["job_group"] == "smoke_test"][0]
            qc = Path(d) / "smoke_qc.json"
            qc.write_text(json.dumps({
                "kind": "smoke_qc", "phase": 23, "scope": "TARGET_CLUSTER",
                "status": "PASS", "failures": [], "job_id": row["job_id"],
                "input_sha256": row["input_sha256"], "output_sha256": "b" * 64,
                "exit_code": 0, "program_ended": True, "scf_converged": True,
                "force_table_complete": True, "n_atoms": 6,
                "binary_sha256": "c" * 64, "cp2k_version": "2026.2",
                "data_fingerprint": {k: "d" * 64 for k in gate.DATA_FILES},
            }), encoding="utf-8")
            bundle.promote("force_convergence", qc, dest)
            rows = read_manifest(dest)
            self.assertEqual([r["status"] for r in rows
                              if r["job_group"] == "force_convergence"], ["READY"])
            log = (dest / "promotion_log.jsonl").read_text(encoding="utf-8").strip()
            entry = json.loads(log)
            self.assertEqual(entry["evidence_sha256"], gate.sha(qc))
            self.assertTrue(verify.verify(dest)["ok"])

    def test_add_force_candidate_requires_fail(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            prior = Path(d) / "prior.json"
            prior.write_text(json.dumps({"status": "PASS", "candidate_cutoff_Ry": 300.0}),
                             encoding="utf-8")
            with self.assertRaises(SystemExit):
                bundle.add_force_candidate(350.0, prior, dest)

    def test_add_force_candidate_after_fail(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            prior = Path(d) / "prior.json"
            prior.write_text(json.dumps({"status": "FAIL", "candidate_cutoff_Ry": 300.0}),
                             encoding="utf-8")
            bundle.add_force_candidate(350.0, prior, dest)
            rows = [r for r in read_manifest(dest)
                    if r["job_group"] == "force_convergence"]
            self.assertEqual(len(rows), 2)
            self.assertEqual({int(r["cutoff_Ry"]) for r in rows}, {300, 350})
            self.assertTrue(verify.verify(dest)["ok"])


class TestSubmitter(unittest.TestCase):
    def test_only_ready_rows_selected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            rows = submit.load_manifest(dest)
            selected = submit.select_rows(rows, ["smoke_test", "force_convergence"])
            self.assertEqual([r["job_id"] for r in selected], ["smoke_water_dimer"])
            self.assertEqual(submit.select_rows(rows, ["force_convergence"]), [])

    def test_command_uses_manifest_values(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            row = [r for r in submit.load_manifest(dest)
                   if r["job_group"] == "smoke_test"][0]
            cmd = submit.render_command(row, "slurm", dest,
                                        dest / "scripts" / "run_phase23_one.sh")
            self.assertIn("--cpus-per-task=8", cmd)
            self.assertIn("--mem=64G", cmd)
            self.assertIn("--time=48:00:00", cmd)
            self.assertIn(row["input_sha256"], cmd)
            self.assertNotIn("*", cmd)

    def test_invalid_resources_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            rows = submit.load_manifest(dest)
            bad = dict(rows[0])
            bad["omp_threads"] = "eight"
            self.assertIn("OMP_THREADS_NOT_INTEGER", submit.validate_row(bad))
            bad["omp_threads"] = "0"
            self.assertIn("OMP_THREADS_NOT_POSITIVE", submit.validate_row(bad))
            bad = dict(rows[0])
            bad["mem_request"] = "64GB"
            self.assertIn("MEM_REQUEST_INVALID:64GB", submit.validate_row(bad))
            bad["max_walltime"] = "48h"
            self.assertIn("MAX_WALLTIME_INVALID:48h", submit.validate_row(bad))

    def test_max_concurrent_must_be_positive(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            with self.assertRaises(SystemExit):
                submit.main(["--bundle", str(dest), "--group", "smoke_test",
                             "--max-concurrent", "0"])
            with self.assertRaises(SystemExit):
                submit.main(["--bundle", str(dest), "--group", "smoke_test",
                             "--max-concurrent", "many"])

    def test_dry_run_never_calls_scheduler(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            with mock.patch.object(submit, "run_command",
                                   side_effect=AssertionError("scheduler called")):
                rc = submit.main(["--bundle", str(dest), "--group", "smoke_test"])
            self.assertEqual(rc, 0)

    def test_submit_without_preflight_refused(self):
        with tempfile.TemporaryDirectory() as d:
            dest = build_temp(Path(d))
            with self.assertRaises(SystemExit):
                submit.main(["--bundle", str(dest), "--group", "smoke_test", "--submit"])


if __name__ == "__main__":
    unittest.main()
