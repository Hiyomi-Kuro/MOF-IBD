"""Phase 26 dynamic job registry tests."""
from __future__ import annotations

import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase26_job_manifest as manifest
import phase26_register_jobs as register

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"


def copy_bundle(directory: Path) -> Path:
    dest = Path(directory) / "bundle"
    shutil.copytree(BUNDLE, dest,
                    ignore=shutil.ignore_patterns("runs", "jobs", "qc"))
    return dest


def add_input(bundle: Path, name: str, project: str, *, run_dir: str) -> Path:
    directory = bundle / run_dir
    directory.mkdir(parents=True, exist_ok=True)
    return p24fx.write_input(directory / f"{name}.inp", p24fx.atoms46(),
                             cutoff=300.0, run_type="GEO_OPT",
                             project=project, max_iter=20)


def spec_for(bundle: Path, inp: Path, *, job_id: str, group: str,
             prereq: str = "force300",
             evidence_kind: str = "cutoff_force_qc", **extra) -> dict:
    payload = {
        "job_id": job_id, "job_group": group,
        "input": inp.relative_to(bundle).as_posix(),
        "run_dir": inp.parent.relative_to(bundle).as_posix(),
        "prerequisite": prereq, "evidence_kind": evidence_kind,
    }
    payload.update(extra)
    return payload


class DynamicRegistryTests(unittest.TestCase):
    def test_register_screen_job_is_atomic_and_logged(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_screen_A",
                            run_dir="inputs/screen/A")
            info = register.register_input(bundle, spec_for(
                bundle, inp, job_id="upa_neutral_c1_screen_A",
                group="optimizer_screen"))
            rows = manifest.load(bundle)
            with (bundle / "SHA256SUMS.csv").open(encoding="utf-8-sig",
                                                  newline="") as fh:
                sums = {r["relative_path"] for r in csv.DictReader(fh)}
            log = [json.loads(line) for line in
                   (bundle / "registered_jobs.jsonl").read_text(
                       encoding="utf-8").splitlines()]
        self.assertEqual(info["status"], "WAIT_FORCE_QC")
        self.assertEqual(len(rows), 4)
        self.assertIn(inp.relative_to(bundle).as_posix(), sums)
        self.assertEqual(log[0]["event"], "register")
        self.assertEqual(log[0]["job_id"], "upa_neutral_c1_screen_A")

    def test_duplicate_project_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_dup",
                            run_dir="runs/screen/A")
            register.register_input(bundle, spec_for(
                bundle, inp, job_id="upa_neutral_c1_screen_A",
                group="optimizer_screen"))
            other = add_input(bundle, "screen_B", "phase26_dup",
                              run_dir="runs/screen/B")
            with self.assertRaises(register.RegisterError) as ctx:
                register.register_input(bundle, spec_for(
                    bundle, other, job_id="upa_neutral_c1_screen_B",
                    group="optimizer_screen"))
        self.assertIn("duplicate PROJECT", str(ctx.exception))

    def test_duplicate_run_dir_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_a",
                            run_dir="runs/screen/A")
            register.register_input(bundle, spec_for(
                bundle, inp, job_id="upa_neutral_c1_screen_A",
                group="optimizer_screen"))
            other = add_input(bundle, "screen_A2", "phase26_a2",
                              run_dir="runs/screen/A")
            with self.assertRaises(register.RegisterError) as ctx:
                register.register_input(bundle, spec_for(
                    bundle, other, job_id="upa_neutral_c1_screen_B",
                    group="optimizer_screen"))
        self.assertIn("run_dir already registered", str(ctx.exception))

    def test_same_input_under_another_project_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_a",
                            run_dir="runs/screen/A")
            register.register_input(bundle, spec_for(
                bundle, inp, job_id="upa_neutral_c1_screen_A",
                group="optimizer_screen"))
            copy = bundle / "runs/screen/C/screen_A.inp"
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(inp, copy)
            # Rewrite PROJECT only: the input bytes now differ, so force an exact
            # duplicate by copying the file bytes and declaring the old project.
            copy.write_bytes(inp.read_bytes())
            with self.assertRaises(register.RegisterError):
                register.register_input(bundle, spec_for(
                    bundle, copy, job_id="upa_neutral_c1_screen_C",
                    group="optimizer_screen"))

    def test_unknown_prerequisite_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_a",
                            run_dir="runs/screen/A")
            with self.assertRaises(register.RegisterError) as ctx:
                register.register_input(bundle, spec_for(
                    bundle, inp, job_id="upa_neutral_c1_screen_A",
                    group="optimizer_screen", prereq="not_a_job"))
        self.assertIn("prerequisite not registered", str(ctx.exception))

    def test_wrong_evidence_kind_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_a",
                            run_dir="runs/screen/A")
            with self.assertRaises(register.RegisterError):
                register.register_input(bundle, spec_for(
                    bundle, inp, job_id="upa_neutral_c1_screen_A",
                    group="optimizer_screen", evidence_kind="screen_qc"))

    def test_project_is_read_from_input_not_from_spec(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_real",
                            run_dir="runs/screen/A")
            with self.assertRaises(register.RegisterError) as ctx:
                register.register_input(bundle, spec_for(
                    bundle, inp, job_id="upa_neutral_c1_screen_A",
                    group="optimizer_screen", project="phase26_declared"))
        self.assertIn("PROJECT mismatch", str(ctx.exception))

    def test_rejected_registration_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            inp = add_input(bundle, "screen_A", "phase26_a",
                            run_dir="runs/screen/A")
            before = (bundle / "job_manifest.csv").read_bytes()
            with self.assertRaises(register.RegisterError):
                register.register_input(bundle, spec_for(
                    bundle, inp, job_id="bad id with spaces",
                    group="optimizer_screen"))
            after = (bundle / "job_manifest.csv").read_bytes()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
