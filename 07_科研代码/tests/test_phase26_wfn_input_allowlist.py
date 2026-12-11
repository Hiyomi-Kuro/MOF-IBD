"""Phase 26 WFN input allowlist and runner guards."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase26_job_manifest as manifest
import phase26_register_jobs as register
import phase26_scheduler as sched

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"


def copy_bundle(directory: Path) -> Path:
    dest = Path(directory) / "bundle"
    shutil.copytree(BUNDLE, dest,
                    ignore=shutil.ignore_patterns("runs", "jobs", "qc"))
    return dest


def add_screen_input(bundle: Path) -> tuple:
    run_dir = bundle / "runs/screen/A"
    run_dir.mkdir(parents=True)
    inp = p24fx.write_input(run_dir / "screen_A.inp", p24fx.atoms46(),
                            cutoff=300.0, run_type="GEO_OPT",
                            project="phase26_screen_A", max_iter=20)
    wfn = run_dir / "phase26_screen_A-RESTART.wfn"
    wfn.write_bytes(b"SYNTHETIC_TEST_ONLY declared input wfn\n")
    return inp, wfn


class WfnAllowlistTests(unittest.TestCase):
    def test_declared_wfn_is_registered_with_its_sha(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp, wfn = add_screen_input(bundle)
            info = register.register_input(bundle, {
                "job_id": "upa_neutral_c1_screen_A",
                "job_group": "optimizer_screen",
                "input": inp.relative_to(bundle).as_posix(),
                "run_dir": "runs/screen/A",
                "prerequisite": "force300",
                "evidence_kind": "cutoff_force_qc",
                "input_wfn": wfn.relative_to(bundle).as_posix(),
            })
            self.assertEqual(info["status"], "WAIT_FORCE_QC")
            rows = {r["job_id"]: r for r in manifest.load(bundle)}
            self.assertEqual(rows["upa_neutral_c1_screen_A"]["input_wfn_sha256"],
                             sched.sha256_file(wfn))

    def test_missing_declared_wfn_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp, wfn = add_screen_input(bundle)
            with self.assertRaises(register.RegisterError):
                register.register_input(bundle, {
                    "job_id": "upa_neutral_c1_screen_A",
                    "job_group": "optimizer_screen",
                    "input": inp.relative_to(bundle).as_posix(),
                    "run_dir": "runs/screen/A",
                    "prerequisite": "force300",
                    "input_wfn": "runs/screen/A/does-not-exist-RESTART.wfn",
                })

    def test_wrong_wfn_sha_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp, wfn = add_screen_input(bundle)
            with self.assertRaises(register.RegisterError):
                register.register_input(bundle, {
                    "job_id": "upa_neutral_c1_screen_A",
                    "job_group": "optimizer_screen",
                    "input": inp.relative_to(bundle).as_posix(),
                    "run_dir": "runs/screen/A",
                    "prerequisite": "force300",
                    "input_wfn": wfn.relative_to(bundle).as_posix(),
                    "input_wfn_sha256": "0" * 64,
                })

    def test_wfn_must_match_project_name(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp, wfn = add_screen_input(bundle)
            other = inp.parent / "wrong-RESTART.wfn"
            wfn.rename(other)
            with self.assertRaises(register.RegisterError):
                register.register_input(bundle, {
                    "job_id": "upa_neutral_c1_screen_A",
                    "job_group": "optimizer_screen",
                    "input": inp.relative_to(bundle).as_posix(),
                    "run_dir": "runs/screen/A",
                    "prerequisite": "force300",
                    "input_wfn": other.relative_to(bundle).as_posix(),
                })

    def test_undeclared_wfn_blocks_the_run_directory(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            run_dir = bundle / "runs/force250_reference"
            run_dir.mkdir(parents=True)
            (run_dir / "phase26_upa_neutral_c1_force250-RESTART.wfn").write_bytes(b"x")
            stale = sched.stale_artifacts(
                run_dir, "phase26_upa_neutral_c1_force250")
        self.assertIn("phase26_upa_neutral_c1_force250-RESTART.wfn", stale)

    def test_runner_refuses_restart_guess_without_allowlisted_wfn(self):
        text = (BUNDLE / "scripts/run_phase26_one.sh").read_text(encoding="utf-8")
        self.assertIn(
            "input requests SCF_GUESS RESTART without an allowlisted WFN", text)
        self.assertIn("declared input WFN is not $project-RESTART.wfn", text)
        self.assertIn("$project-RESTART.input.wfn", text)

    def test_all_phase26_shell_scripts_parse(self):
        import os
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for name in ("phase26_run_one.sh", "phase26_setup_env.sh",
                         "phase26_preflight.sh"):
                source = ROOT / "07_科研代码/scripts" / name
                target = Path(d) / name
                shutil.copyfile(source, target)
                argument = str(target)
                if os.name == "nt":
                    argument = ("/mnt/" + argument[0].lower() + "/" +
                                argument[3:].replace("\\", "/"))
                proc = subprocess.run(["bash", "-n", argument],
                                      capture_output=True, text=True,
                                      encoding="utf-8", errors="replace",
                                      timeout=120)
                self.assertEqual(proc.returncode, 0,
                                 f"{name}: {proc.stderr}")


if __name__ == "__main__":
    unittest.main()
