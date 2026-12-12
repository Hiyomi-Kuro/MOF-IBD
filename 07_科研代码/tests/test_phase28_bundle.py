"""Phase 28 bundle tests: independent verification and static invariants.

The bundle ships only prepared inputs.  Every assertion here is structural; no
file is a QM result.
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import phase28_verify_bundle as verify

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "00_项目管理/Phase28_HPC_submission_bundle"
PHASE26 = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"


def copy_bundle(directory: Path) -> Path:
    dest = Path(directory) / "bundle"
    shutil.copytree(SOURCE, dest,
                    ignore=shutil.ignore_patterns("runs", "jobs", "qc",
                                                  "__pycache__"))
    return dest


def rewrite_manifest(bundle: Path, mutate) -> None:
    path = bundle / "job_manifest.csv"
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames)
        rows = list(reader)
    mutate(rows)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


class Phase28BundleTests(unittest.TestCase):
    def test_real_bundle_verifies(self):
        result = verify.verify(SOURCE)
        self.assertTrue(result["ok"], result["problems"])
        self.assertEqual(result["n_jobs"], 3)
        self.assertEqual(result["n_files"], 20)
        self.assertEqual(result["runtime_artifacts_tolerated"], [])
        self.assertTrue(result["strict_publication_state"])
        self.assertIn("force250_reference", result["jobs"])
        self.assertIn("optimizer_screen", result["declared_groups"])
        self.assertTrue(result["criteria"]["matches_phase22"])
        self.assertEqual(len(result["generated_script_sha256"]), 6)

    def test_inputs_are_byte_identical_to_phase26(self):
        with (PHASE26 / "job_manifest.csv").open(encoding="utf-8-sig",
                                                 newline="") as fh:
            frozen = {row["job_id"]: row for row in csv.DictReader(fh)}
        pairs = {
            "smoke_water_dimer": "inputs/smoke_test/smoke_water_dimer_energy_force.inp",
            "force250_reference": "inputs/force_reference/upa_neutral_c1_force250.inp",
            "force300": "inputs/force_convergence/upa_neutral_c1_force300.inp",
        }
        import hashlib

        for job, relpath in pairs.items():
            new = SOURCE / relpath
            old = PHASE26 / relpath
            self.assertEqual(new.read_bytes(), old.read_bytes())
            self.assertEqual(hashlib.sha256(new.read_bytes()).hexdigest(),
                             frozen[job]["input_sha256"])

    def test_bundled_verifier_runs_without_the_repo(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            proc = subprocess.run(
                [sys.executable, "scripts/phase28_verify_bundle.py",
                 "--bundle", "."],
                cwd=bundle, capture_output=True, text=True, encoding="utf-8",
                env={"PATH": "", "PYTHONPATH": "",
                     "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["ok"], payload["problems"])
            self.assertEqual(payload["runtime_artifacts_tolerated"], [])
            self.assertFalse((bundle / "scripts" / "__pycache__").exists())

    def test_missing_verifier_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "scripts/phase28_verify_bundle.py").unlink()
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("phase28_verify_bundle.py" in p
                            for p in result["problems"]))

    def test_tampered_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            target = (bundle /
                      "inputs/force_convergence/upa_neutral_c1_force300.inp")
            target.write_text(target.read_text(encoding="utf-8") + "\n# tamper\n",
                              encoding="utf-8")
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("SHA_MISMATCH" in p for p in result["problems"]))
        self.assertTrue(any("INPUT_SHA_MISMATCH" in p
                            for p in result["problems"]))

    def test_unlisted_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "scripts/extra_module.py").write_text("x = 1\n",
                                                           encoding="utf-8")
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertIn("UNLISTED_FILE:scripts/extra_module.py",
                      result["problems"])

    def test_runtime_artifacts_break_strict_publication_state(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "runs" / "force300").mkdir(parents=True)
            (bundle / "runs" / "force300" / "x.out").write_text("x",
                                                                encoding="utf-8")
            strict = verify.verify(bundle)
            tolerated = verify.verify(bundle, allow_runtime=True)
        self.assertFalse(strict["ok"])
        self.assertTrue(any(p.startswith("RUNTIME_ARTIFACT:runs/")
                            for p in strict["problems"]))
        self.assertTrue(tolerated["ok"], tolerated["problems"])
        self.assertIn("runs/force300/x.out",
                      tolerated["runtime_artifacts_tolerated"])

    def test_pycache_is_a_runtime_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "scripts" / "__pycache__").mkdir(parents=True)
            (bundle / "scripts" / "__pycache__" / "x.pyc").write_bytes(b"x")
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("__pycache__" in p for p in result["problems"]))

    def test_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            rewrite_manifest(bundle, lambda rows: rows[0].update(
                {"run_dir": "../escape"}))
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("RUN_DIR_UNSAFE" in p for p in result["problems"]))

    def test_duplicate_project_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))

            def mutate(rows):
                rows[1]["project"] = rows[0]["project"]

            rewrite_manifest(bundle, mutate)
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertTrue(any("DUPLICATE_PROJECT" in p or
                            "PROJECT_DIFFERS_FROM_INPUT" in p
                            for p in result["problems"]))

    def test_non_dissimilar_force_pair_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            target = (bundle /
                      "inputs/force_convergence/upa_neutral_c1_force300.inp")
            text = target.read_text(encoding="utf-8")
            target.write_text(text.replace("&XC", "&XC_FUNCTIONAL", 1),
                              encoding="utf-8")
            with (bundle / "job_manifest.csv").open(
                    encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            import hashlib
            sha = hashlib.sha256(target.read_bytes()).hexdigest()
            with (bundle / "job_manifest.csv").open(
                    "w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
                writer.writeheader()
                for row in rows:
                    if row["job_id"] == "force300":
                        row["input_sha256"] = sha
                    writer.writerow(row)
            sums = bundle / "SHA256SUMS.csv"
            with sums.open(encoding="utf-8-sig", newline="") as fh:
                sum_rows = list(csv.DictReader(fh))
            with sums.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=["relative_path",
                                                        "sha256", "bytes"])
                writer.writeheader()
                for row in sum_rows:
                    if row["relative_path"] == rows[2]["input"]:
                        row["sha256"] = sha
                        row["bytes"] = str(target.stat().st_size)
                    writer.writerow(row)
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertIn("FORCE_PAIR_DIFFERS_BEYOND_CUTOFF", result["problems"])

    def test_criteria_pointer_must_be_phase22(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            pointer = bundle / "force_criteria_pointer.json"
            payload = json.loads(pointer.read_text(encoding="utf-8"))
            payload["sha256"] = "0" * 64
            pointer.write_text(json.dumps(payload), encoding="utf-8")
            sums = bundle / "SHA256SUMS.csv"
            with sums.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            import hashlib
            with sums.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=["relative_path",
                                                        "sha256", "bytes"])
                writer.writeheader()
                for row in rows:
                    if row["relative_path"] == "force_criteria_pointer.json":
                        row["sha256"] = hashlib.sha256(
                            pointer.read_bytes()).hexdigest()
                        row["bytes"] = str(pointer.stat().st_size)
                    writer.writerow(row)
            result = verify.verify(bundle)
        self.assertFalse(result["ok"])
        self.assertIn("FORCE_CRITERIA_POINTER_NOT_PHASE22_FROZEN",
                      result["problems"])

    def test_bom_pointer_is_rejected_not_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            pointer = bundle / "force_criteria_pointer.json"
            pointer.write_bytes(b"\xef\xbb\xbf" + pointer.read_bytes())
            result = verify.verify(bundle)
        self.assertIn("SHA_MISMATCH:force_criteria_pointer.json",
                      result["problems"])

    def test_runner_has_unique_resource_keys(self):
        text = (SOURCE / "scripts/run_phase28_one.sh").read_text(
            encoding="utf-8")
        emit_lines = [line for line in text.splitlines()
                      if line.startswith("emit ")]
        keys = [line.split()[1] for line in emit_lines]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn("OMP_NUM_THREADS", keys)
        self.assertIn("scheduler_accounting_sha256", keys)
        self.assertIn("phase28_job_id", keys)
        self.assertNotIn('scheduler_accounting_sha256=$accounting_sha"  echo',
                         text)


if __name__ == "__main__":
    unittest.main()
