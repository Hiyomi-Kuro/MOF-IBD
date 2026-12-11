"""Phase 26 preflight tests: fail closed, job bound, runner cannot ignore it."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase26_build_preflight as preflight
import phase26_fixtures as fx
import phase26_hpc_gate as gate
import phase26_verify_bundle as verify

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"


def fake_env(root: Path, **overrides) -> dict:
    data = root / "data"
    data.mkdir(parents=True, exist_ok=True)
    for name in preflight.DATA_FILES:
        (data / name).write_text(f"SYNTHETIC {name}\n", encoding="utf-8")
    binary = root / "cp2k.psmp"
    binary.write_text("#!/bin/sh\n"
                      "echo 'CP2K version 2026.2'\n"
                      "echo 'Source code revision 7bdc449'\n"
                      "echo 'CP2KFLAGS=-D__parallel'\n", encoding="utf-8")
    env = {
        "SLURM_JOB_ID": "12345", "SLURM_CLUSTER_NAME": "synthetic",
        "SLURM_CPUS_PER_TASK": "8", "SLURM_MEM_PER_NODE": "24000",
        "SLURM_JOB_TIME_LIMIT": "48:00:00", "SLURM_JOB_ACCOUNT": "test",
        "SLURM_JOB_PARTITION": "debug",
        "CP2K_BIN": str(binary), "CP2K_DATA_DIR": str(data),
        "OMP_NUM_THREADS": "8", "PHASE26_ALLOCATED_CPUS": "8",
        "PHASE26_ALLOCATED_MEMORY": "24G", "PHASE26_WALLTIME": "48:00:00",
    }
    env.update(overrides)
    return env


def run_version(argv, **kwargs):
    class Proc:
        returncode = 0
        stdout = ("CP2K version 2026.2\nSource code revision 7bdc449\n"
                  "CP2KFLAGS=-D__parallel\n")
        stderr = ""
    if "--version" in argv:
        return Proc()
    raise AssertionError(argv)


class PreflightTests(unittest.TestCase):
    def test_complete_environment_passes_and_is_job_bound(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            payload = preflight.collect(fake_env(root), workdir=root,
                                        run=run_version)
        self.assertEqual(payload["status"], "PASS", payload["reasons"])
        self.assertTrue(payload["job_bound"])
        self.assertEqual(payload["scope"], "TARGET_CLUSTER")
        self.assertEqual(payload["cluster_identity"], "slurm:synthetic")
        self.assertEqual(len(payload["binary_sha256"]), 64)
        self.assertEqual(set(payload["data_files"]),
                         set(preflight.DATA_FILES))

    def test_missing_job_id_fails_and_is_not_bound(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            env = fake_env(root)
            env.pop("SLURM_JOB_ID")
            payload = preflight.collect(env, workdir=root, run=run_version)
        self.assertEqual(payload["status"], "FAIL")
        self.assertFalse(payload["job_bound"])
        self.assertIn("SCHEDULER_NOT_DETECTED", payload["reasons"])
        self.assertIn("SCHEDULER_JOB_ID_MISSING", payload["reasons"])

    def test_missing_data_file_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            env = fake_env(root)
            (Path(env["CP2K_DATA_DIR"]) / "dftd3.dat").unlink()
            payload = preflight.collect(env, workdir=root, run=run_version)
        self.assertEqual(payload["status"], "FAIL")
        self.assertIn("DATA_FILE_MISSING:dftd3.dat", payload["reasons"])

    def test_missing_allocation_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            env = fake_env(root)
            for key in ("SLURM_CPUS_PER_TASK", "PHASE26_ALLOCATED_CPUS",
                        "SLURM_MEM_PER_NODE", "PHASE26_ALLOCATED_MEMORY",
                        "SLURM_JOB_TIME_LIMIT", "PHASE26_WALLTIME",
                        "SLURM_JOB_ACCOUNT"):
                env.pop(key, None)
            payload = preflight.collect(env, workdir=root, run=run_version)
        self.assertEqual(payload["status"], "FAIL")
        for reason in ("ALLOCATED_CPUS_MISSING", "ALLOCATED_MEMORY_MISSING",
                       "WALLTIME_MISSING", "ALLOCATION_ACCOUNT_MISSING"):
            self.assertIn(reason, payload["reasons"])

    def test_runner_has_no_fail_open_preflight(self):
        problems = verify.runner_audit(BUNDLE)
        self.assertEqual(problems, [], problems)
        text = (BUNDLE / "scripts/run_phase26_one.sh").read_text(encoding="utf-8")
        block = text.split("phase26_build_preflight.py", 1)[1].split("preflight_sha=", 1)[0]
        self.assertNotIn("|| true", block)
        self.assertIn("PREFLIGHT_FAILED", text)
        self.assertIn("RESOURCE_EVIDENCE_INVALID", text)

    def test_operational_failure_is_not_scientific(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            smoke = fx.smoke_run(root)
            payload = gate.build(smoke["input"], job_id="smoke_water_dimer",
                                 preflight_path=root / "absent.json")
        self.assertEqual(payload["status"], "FAIL")
        self.assertIn("PREFLIGHT_MISSING", payload["reasons"])
        self.assertEqual(payload["scope"], "UNVERIFIED")

    def test_unbound_preflight_cannot_pass_smoke(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            smoke = fx.smoke_run(root)
            fx.preflight(smoke["preflight"], job_bound=False, status="FAIL")
            from phase26_fixtures import resources
            from phase26_project_artifacts import artifact_paths
            paths = smoke["paths"]
            resources(Path(paths["resources"]), run_dir=smoke["dir"],
                      project=smoke["project"], inp=smoke["input"],
                      out=smoke["output"], preflight_path=smoke["preflight"])
            payload = gate.build(smoke["input"], job_id="smoke_water_dimer",
                                 preflight_path=smoke["preflight"])
        self.assertEqual(payload["status"], "FAIL")
        self.assertIn("PREFLIGHT_NOT_JOB_BOUND", payload["reasons"])


if __name__ == "__main__":
    unittest.main()
