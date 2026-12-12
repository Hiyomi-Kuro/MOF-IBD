"""Phase 28 dry-run purity tests (F28-01).

The published bundle must be byte-identical before and after a dry-run, and a
dry-run must never reach the scheduler.  No remote job is submitted here.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "00_项目管理/Phase28_HPC_submission_bundle"


def copy_bundle(directory: Path) -> Path:
    dest = Path(directory) / "bundle"
    shutil.copytree(SOURCE, dest,
                    ignore=shutil.ignore_patterns("runs", "jobs", "qc",
                                                  "__pycache__"))
    return dest


def snapshot(root: Path) -> dict:
    files, dirs = {}, []
    for path in sorted(Path(root).rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_dir():
            dirs.append(rel)
        else:
            files[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"files": files, "dirs": dirs}


def load_submitter(bundle: Path):
    scripts = str((bundle / "scripts").resolve())
    sys.path.insert(0, scripts)
    try:
        spec = importlib.util.spec_from_file_location(
            "phase28_submit_under_test", bundle / "scripts/submit_phase28.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)
    return module


class DryRunPurityTests(unittest.TestCase):
    def _run(self, module, argv) -> tuple:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = module.main(argv)
        return code, out.getvalue()

    def test_dry_run_leaves_the_bundle_byte_identical(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            before = snapshot(bundle)
            module = load_submitter(bundle)
            code, text = self._run(module, ["--bundle", str(bundle),
                                            "--group", "smoke_test"])
            after = snapshot(bundle)
        self.assertEqual(code, 0)
        self.assertIn("no scheduler was called", text)
        self.assertEqual(before, after)
        self.assertFalse((bundle / "jobs").exists())
        self.assertFalse((bundle / "runs").exists())

    def test_dry_run_never_reaches_the_scheduler(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            module = load_submitter(bundle)

            def boom(*args, **kwargs):
                raise AssertionError("scheduler path called during dry-run")

            module.query_scheduler = boom
            module.submit_plan = boom
            original_run = module.subprocess.run
            module.subprocess.run = boom
            try:
                code, _ = self._run(module, ["--bundle", str(bundle),
                                             "--group", "smoke_test"])
            finally:
                module.subprocess.run = original_run
        self.assertEqual(code, 0)

    def test_dry_run_does_not_touch_manifest_sums_or_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            watched = ["job_manifest.csv", "SHA256SUMS.csv",
                       "target_build_fingerprint.json", "groups.csv"]
            before = {name: hashlib.sha256((bundle / name).read_bytes()).hexdigest()
                      for name in watched}
            module = load_submitter(bundle)
            self._run(module, ["--bundle", str(bundle), "--group", "smoke_test"])
            after = {name: hashlib.sha256((bundle / name).read_bytes()).hexdigest()
                     for name in watched}
        self.assertEqual(before, after)

    def test_dry_run_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            module = load_submitter(bundle)
            first = module.prepare_plan(bundle,
                                        module.load_manifest(bundle)[:1],
                                        scheduler="slurm")
            second = module.prepare_plan(bundle,
                                         module.load_manifest(bundle)[:1],
                                         scheduler="slurm")
        self.assertEqual(first[0]["script_sha256"], second[0]["script_sha256"])
        self.assertEqual(first[0]["argv"], second[0]["argv"])

    def test_emit_plan_writes_only_outside_the_bundle(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            outdir = Path(d) / "dry_run"
            before = snapshot(bundle)
            module = load_submitter(bundle)
            code, text = self._run(module, ["--bundle", str(bundle),
                                            "--group", "smoke_test",
                                            "--emit-plan", str(outdir)])
            after = snapshot(bundle)
            emitted = list(outdir.glob("*.slurm"))
            payload = outdir / "smoke_water_dimer.slurm"
            digest = hashlib.sha256(payload.read_bytes()).hexdigest()
        self.assertEqual(code, 0)
        self.assertEqual(before, after)
        self.assertEqual(len(emitted), 1)
        self.assertIn(digest, text)

    def test_emit_plan_inside_the_bundle_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            module = load_submitter(bundle)
            with self.assertRaises(SystemExit) as ctx:
                self._run(module, ["--bundle", str(bundle),
                                   "--group", "smoke_test",
                                   "--emit-plan", str(bundle / "plan")])
        self.assertIn("outside the published bundle", str(ctx.exception))

    def test_emit_plan_cannot_be_combined_with_submit(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            module = load_submitter(bundle)
            with self.assertRaises(SystemExit):
                self._run(module, ["--bundle", str(bundle), "--submit",
                                   "--group", "smoke_test",
                                   "--emit-plan", str(Path(d) / "plan")])

    def test_submit_from_a_dirty_bundle_is_refused_before_writing(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            (bundle / "runs" / "old").mkdir(parents=True)
            module = load_submitter(bundle)
            with self.assertRaises(SystemExit) as ctx:
                self._run(module, ["--bundle", str(bundle), "--submit",
                                   "--group", "smoke_test"])
            self.assertFalse((bundle / "jobs").exists())
        self.assertIn("RUNTIME_ARTIFACT", str(ctx.exception))

    def test_non_ready_group_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            module = load_submitter(bundle)
            with self.assertRaises(SystemExit) as ctx:
                self._run(module, ["--bundle", str(bundle),
                                   "--group", "force_reference"])
        self.assertIn("non-READY", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
