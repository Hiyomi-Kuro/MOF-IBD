"""Phase 25 bundle tests: self-contained verification, SHA, input pairing."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import phase25_scheduler as sched
import phase25_verify_bundle as verify

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "00_项目管理/Phase25_HPC_submission_bundle"


def copy_bundle(directory: Path) -> Path:
    dest = Path(directory) / "bundle"

    def ignore(_dir, names):
        return [n for n in names if n in ("runs", "jobs", "__pycache__", "qc")]

    shutil.copytree(SOURCE, dest, ignore=ignore)
    return dest


class BundleVerificationTests(unittest.TestCase):
    def test_real_bundle_verifies(self):
        result = verify.verify(SOURCE)
        self.assertTrue(result["ok"], result["problems"])
        self.assertEqual(result["n_jobs"], 3)
        self.assertIn("force250_reference", result["jobs"])
        self.assertTrue(result["input_pair"]["identical_except_cutoff"])
        self.assertTrue(result["generated_script_sha256"])
        for row in result["scripts"].values():
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$")

    def test_bundled_verifier_runs_without_the_repo(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            proc = subprocess.run(
                [sys.executable, "scripts/phase25_verify_bundle.py",
                 "--bundle", "."],
                cwd=bundle, capture_output=True, text=True,
                env={"PATH": "", "PYTHONPATH": "", "PYTHONDONTWRITEBYTECODE": "1"})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["ok"], payload["problems"])

    def test_missing_verifier_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "scripts/phase25_verify_bundle.py").unlink()
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("phase25_verify_bundle.py" in p
                            for p in result["problems"]))

    def test_tampered_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            target = bundle / "inputs/force_convergence/upa_neutral_c1_force300.inp"
            target.write_text(target.read_text(encoding="utf-8") + "\n# tamper\n",
                              encoding="utf-8")
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("SHA_MISMATCH" in p or "INPUT_SHA_MISMATCH" in p
                            for p in result["problems"]))

    def test_input_pair_must_differ_only_in_cutoff(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            target = bundle / "inputs/force_convergence/upa_neutral_c1_force300.inp"
            text = target.read_text(encoding="utf-8")
            text = text.replace("REL_CUTOFF 80", "REL_CUTOFF 60", 1)
            target.write_text(text, encoding="utf-8")
            # Update the manifest SHA so only the method audit can fail.
            import csv
            manifest = bundle / "job_manifest.csv"
            with manifest.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            for row in rows:
                if row["job_id"] == "force300":
                    row["input_sha256"] = sched.sha256_file(target)
                    row["source_sha256"] = row["input_sha256"]
            with manifest.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertIn("METHOD_DIFFERS_BEYOND_CUTOFF", result["problems"])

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
            import csv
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

    def test_submitter_imports_only_local_modules(self):
        result = verify.verify(SOURCE)
        imports = result["imports"]["submit_phase25.py"]
        self.assertIn("phase25_verify_bundle", imports)
        self.assertIn("phase25_scheduler", imports)
        self.assertNotIn("phase24_verify_bundle", imports)


if __name__ == "__main__":
    unittest.main()
