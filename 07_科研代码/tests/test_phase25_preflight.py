"""Phase 25 preflight collector tests (stdout/stdlib only)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

import phase25_build_preflight as pf


def make_binary(directory: Path) -> Path:
    path = directory / "cp2k-fake.py"
    path.write_text("import sys\n"
                    "print('CP2K version 2026.2')\n"
                    "print('Source code revision abc123def')\n"
                    "print('CP2KFLAGS: -D__parallel -D__FFTW3')\n",
                    encoding="utf-8")
    return path


def make_data(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    for name in pf.DATA_FILES:
        (directory / name).write_text(f"{pf.__name__} {name}\n", encoding="utf-8")
    return directory


BASE_ENV = {
    "SLURM_JOB_ID": "424242",
    "SLURM_CLUSTER_NAME": "synthetic-cluster",
    "SLURM_JOB_ACCOUNT": "acct",
    "SLURM_JOB_PARTITION": "debug",
    "OMP_NUM_THREADS": "8",
}


class CollectorTests(unittest.TestCase):
    def test_job_bound_record_passes(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            info = pf.collect(binary=str(make_binary(d)),
                              data_dir=str(make_data(d / "data")),
                              environ=dict(BASE_ENV))
        self.assertEqual(info["status"], "PASS", info["reasons"])
        self.assertTrue(info["job_bound"])
        self.assertEqual(info["scheduler"], "slurm")
        self.assertEqual(info["scheduler_job_id"], "424242")
        self.assertEqual(info["cluster_identity"], "slurm:synthetic-cluster")
        self.assertEqual(info["cp2k_version"], "2026.2")
        self.assertEqual(info["source_revision"], "abc123def")
        self.assertTrue(all(info["data_files"].values()))
        self.assertEqual(info["evidence_level"], "SCHEDULER_JOB_BOUND_BUILD_RECORD")

    def test_login_node_is_unbound(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            info = pf.collect(binary=str(make_binary(d)),
                              data_dir=str(make_data(d / "data")), environ={})
        self.assertEqual(info["status"], "UNBOUND")
        self.assertEqual(info["scope"], "LOGIN_NODE")
        self.assertFalse(info["job_bound"])
        self.assertIn("NO_SCHEDULER_JOB", info["reasons"])

    def test_missing_data_file_is_unverified(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            data = make_data(d / "data")
            (data / "dftd3.dat").unlink()
            info = pf.collect(binary=str(make_binary(d)), data_dir=str(data),
                              environ=dict(BASE_ENV))
        self.assertEqual(info["status"], "TARGET_BUILD_UNVERIFIED")
        self.assertTrue(any("DATA_FILE_MISSING" in r for r in info["reasons"]))

    def test_pbs_identity_uses_server(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            env = {"PBS_JOBID": "999.server", "PBS_SERVER": "pbs.example.org",
                   "OMP_NUM_THREADS": "4"}
            info = pf.collect(binary=str(make_binary(d)),
                              data_dir=str(make_data(d / "data")), environ=env)
        self.assertEqual(info["scheduler"], "pbs")
        self.assertEqual(info["cluster_identity"], "pbs:pbs.example.org")

    def test_written_file_has_self_sha(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            dest = d / "preflight.json"
            old = os.environ.copy()
            try:
                os.environ.clear()
                os.environ.update(BASE_ENV)
                os.environ["CP2K_BIN"] = str(make_binary(d))
                os.environ["CP2K_DATA_DIR"] = str(make_data(d / "data"))
                code = pf.main(["--out", str(dest)])
            finally:
                os.environ.clear()
                os.environ.update(old)
            self.assertEqual(code, 0)
            text = dest.read_text(encoding="utf-8")
            self.assertIn("collector_sha256", text)
            self.assertIn('"status": "PASS"', text)


if __name__ == "__main__":
    unittest.main()
