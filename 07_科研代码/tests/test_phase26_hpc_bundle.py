"""Phase 26 bundle tests: self-contained verification and static invariants."""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import phase26_scheduler as sched
import phase26_verify_bundle as verify

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"


def copy_bundle(directory: Path) -> Path:
    dest = Path(directory) / "bundle"
    shutil.copytree(SOURCE, dest,
                    ignore=shutil.ignore_patterns("runs", "jobs", "qc"))
    return dest


class BundleTests(unittest.TestCase):
    def test_real_bundle_verifies(self):
        result = verify.verify(SOURCE)
        self.assertTrue(result["ok"], result["problems"])
        self.assertEqual(result["n_jobs"], 3)
        self.assertIn("force250_reference", result["jobs"])
        self.assertIn("optimizer_screen", result["declared_groups"])
        self.assertTrue(result["criteria"]["matches_phase22"])
        self.assertTrue(result["generated_script_sha256"])

    def test_bundled_verifier_runs_without_the_repo(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            proc = subprocess.run(
                [sys.executable, "scripts/phase26_verify_bundle.py",
                 "--bundle", "."],
                cwd=bundle, capture_output=True, text=True, encoding="utf-8",
                env={"PATH": "", "PYTHONPATH": "", "PYTHONDONTWRITEBYTECODE": "1",
                     "PYTHONUTF8": "1"})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["ok"], payload["problems"])

    def test_missing_verifier_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "scripts/phase26_verify_bundle.py").unlink()
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("phase26_verify_bundle.py" in p
                            for p in result["problems"]))

    def test_tampered_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            target = bundle / "inputs/force_convergence/upa_neutral_c1_force300.inp"
            target.write_text(target.read_text(encoding="utf-8") + "\n# tamper\n",
                              encoding="utf-8")
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("SHA_MISMATCH" in p for p in result["problems"]))

    def test_unlisted_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "scripts/extra_module.py").write_text("x = 1\n",
                                                           encoding="utf-8")
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertIn("UNLISTED_FILE:scripts/extra_module.py", result["problems"])

    def test_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            manifest = bundle / "job_manifest.csv"
            with manifest.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            rows[0]["run_dir"] = "../escape"
            with manifest.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("RUN_DIR_UNSAFE" in p for p in result["problems"]))

    def test_duplicate_project_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            manifest = bundle / "job_manifest.csv"
            with manifest.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            rows[1]["project"] = rows[0]["project"]
            with manifest.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("DUPLICATE_PROJECT" in p or
                            "PROJECT_DIFFERS_FROM_INPUT" in p
                            for p in result["problems"]))

    def test_submitter_imports_only_shipped_modules(self):
        result = verify.verify(SOURCE)
        imports = result["imports"]["submit_phase26.py"]
        self.assertIn("phase26_verify_bundle", imports)
        self.assertIn("phase26_scheduler", imports)
        self.assertNotIn("phase25_verify_bundle", imports)

    def test_runner_has_no_phase25_resource_bug(self):
        text = (SOURCE / "scripts/run_phase26_one.sh").read_text(encoding="utf-8")
        self.assertNotIn('scheduler_accounting_sha256=$accounting_sha"  echo', text)
        emit_lines = [line for line in text.splitlines() if line.startswith("emit ")]
        keys = [line.split()[1] for line in emit_lines]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn("OMP_NUM_THREADS", keys)
        self.assertIn("scheduler_accounting_sha256", keys)


if __name__ == "__main__":
    unittest.main()
