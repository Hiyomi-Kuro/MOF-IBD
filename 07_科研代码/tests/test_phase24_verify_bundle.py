"""Phase 24 bundle verifier tests (independent verifier, per-job promotion)."""
from __future__ import annotations

import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import phase24_hpc_bundle as bundle_builder
import phase24_verify_bundle as verify


def _manifest(bundle: Path) -> list:
    with (bundle / "job_manifest.csv").open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _write_manifest(bundle: Path, rows: list) -> None:
    with (bundle / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=bundle_builder.FIELDS)
        w.writeheader()
        w.writerows(rows)


class BundleTests(unittest.TestCase):
    def _build(self, directory: Path) -> Path:
        dest = directory / "bundle"
        staging = directory / "staging"
        bundle_builder.build(dest, staging, 300.0)
        return dest

    def test_fresh_bundle_verifies(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            result = verify.verify(dest)
        self.assertTrue(result["ok"], result["problems"])
        self.assertEqual(result["n_inputs"], 2)
        self.assertEqual(result["groups"]["force_convergence"], 1)

    def test_per_job_run_dirs_and_projects_are_unique(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            rows = _manifest(dest)
        self.assertEqual(len({r["run_dir"] for r in rows}), len(rows))
        self.assertEqual(len({r["project"] for r in rows}), len(rows))

    def test_tampered_input_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            inp = dest / _manifest(dest)[1]["input"]
            inp.write_text(inp.read_text(encoding="utf-8") + "# tamper\n",
                           encoding="utf-8")
            result = verify.verify(dest)
        self.assertFalse(result["ok"])
        self.assertTrue(any("INPUT_SHA_MISMATCH" in p for p in result["problems"]))

    def test_orphan_input_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            (dest / "inputs" / "smoke_test" / "orphan.inp").write_text(
                "# orphan\n", encoding="utf-8")
            result = verify.verify(dest)
        self.assertFalse(result["ok"])
        self.assertIn("ORPHAN_INPUT:inputs/smoke_test/orphan.inp",
                      result["problems"])

    def test_ready_without_promotion_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            rows = _manifest(dest)
            rows[1]["status"] = "READY"
            _write_manifest(dest, rows)
            result = verify.verify(dest)
        self.assertFalse(result["ok"])
        self.assertIn("READY_WITHOUT_PROMOTION:force300", result["problems"])

    def test_promotion_with_missing_evidence_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            rows = _manifest(dest)
            rows[1]["status"] = "READY"
            _write_manifest(dest, rows)
            log = {"group": "force_convergence", "job_id": rows[1]["job_id"],
                   "evidence_kind": "smoke_qc",
                   "evidence_path": "qc/does_not_exist.json",
                   "evidence_sha256": "0" * 64, "expected_state": "READY",
                   "input_sha256": rows[1]["input_sha256"]}
            (dest / "promotion_log.jsonl").write_text(json.dumps(log) + "\n",
                                                      encoding="utf-8")
            result = verify.verify(dest)
        self.assertFalse(result["ok"])
        self.assertIn("PROMOTION_EVIDENCE_MISSING:force300", result["problems"])

    def test_duplicate_run_dir_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            rows = _manifest(dest)
            rows[1]["run_dir"] = rows[0]["run_dir"]
            _write_manifest(dest, rows)
            result = verify.verify(dest)
        self.assertFalse(result["ok"])
        self.assertTrue(any("DUPLICATE_RUN_DIR" in p for p in result["problems"]))

    def test_path_traversal_in_the_manifest_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            rows = _manifest(dest)
            rows[1]["run_dir"] = "../escape"
            _write_manifest(dest, rows)
            result = verify.verify(dest)
        self.assertFalse(result["ok"])
        self.assertTrue(any("PATH_TRAVERSAL" in p for p in result["problems"]))

    def test_duplicate_project_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            rows = _manifest(dest)
            rows[1]["project"] = rows[0]["project"]
            _write_manifest(dest, rows)
            result = verify.verify(dest)
        self.assertFalse(result["ok"])
        self.assertTrue(any("DUPLICATE_PROJECT" in p for p in result["problems"]))

    def test_submitter_has_no_shell_and_polls_the_queue(self):
        import re
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            text = (dest / "scripts/submit_phase24.py").read_text(encoding="utf-8")
        code = re.sub(r'""".*?"""', "", text, flags=re.S)
        self.assertIn("shell=False", code)
        self.assertNotIn("shell=True", code)
        self.assertNotIn("--wrap", code)
        self.assertIn("squeue", code)
        self.assertIn("qstat", code)

    def test_runner_records_all_memory_scopes_and_stderr(self):
        with tempfile.TemporaryDirectory() as d:
            dest = self._build(Path(d))
            text = (dest / "scripts/run_phase24_one.sh").read_text(encoding="utf-8")
        for token in ("SLURM_SACCT_MAXRSS", "CGROUP_MEMORY_PEAK",
                      "PROCESS_TREE_SUM_VMHWM", "launcher_rss_mb",
                      "LAUNCHER_ONLY_NOT_JOB_LEVEL", ".stderr",
                      "refusing to reuse", "wfn_restart_fell_back_to_atomic"):
            self.assertIn(token, text)

    def test_add_force_candidate_requires_a_fail(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            dest = self._build(directory)
            not_fail = directory / "comparison.json"
            not_fail.write_text(json.dumps({"status": "NOT_RUN",
                                            "candidate_cutoff_Ry": 300.0}),
                                encoding="utf-8")
            with self.assertRaises(SystemExit):
                bundle_builder.add_force_candidate(350.0, not_fail, dest)

    def test_promotion_is_per_job_not_per_group(self):
        source = Path(bundle_builder.__file__).read_text(encoding="utf-8")
        self.assertIn("--job-id", source)
        self.assertIn("promote_job", source)
        self.assertIn("os.replace", source)


if __name__ == "__main__":
    unittest.main()
