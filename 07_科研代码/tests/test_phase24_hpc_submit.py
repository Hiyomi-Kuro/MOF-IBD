"""Phase 24 submitter tests: argv only, no traversal, real concurrency."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

import phase24_hpc_submit as submit
import phase24_upa_geometry as geo

RUNNER = "scripts/run_phase24_one.sh"


def _bundle(directory: Path) -> Path:
    bundle = Path(directory) / "bundle"
    (bundle / "scripts").mkdir(parents=True, exist_ok=True)
    (bundle / "scripts" / "run_phase24_one.sh").write_text("#!/usr/bin/env bash\n",
                                                          encoding="utf-8")
    return bundle


def _row(bundle: Path, *, job_id="force300", n_atoms=46, run_dir="runs/force300"):
    inp = bundle / "inputs" / "force_convergence" / f"{job_id}.inp"
    inp.parent.mkdir(parents=True, exist_ok=True)
    inp.write_text("# SYNTHETIC_TEST_ONLY\n", encoding="utf-8")
    (bundle / run_dir).mkdir(parents=True, exist_ok=True)
    return {
        "job_id": job_id, "job_group": "force_convergence",
        "project": f"phase24_{job_id}", "run_dir": run_dir,
        "input": inp.relative_to(bundle).as_posix(),
        "input_sha256": geo.sha(inp), "n_atoms": str(n_atoms),
        "omp_threads": "8", "mem_request": "64G", "max_walltime": "48:00:00",
        "status": "READY",
    }


class PathSafetyTests(unittest.TestCase):
    def test_traversal_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            for bad in ("../escape.inp", "inputs/../../escape.inp"):
                with self.assertRaises(submit.SubmitError):
                    submit.safe_relative(bundle, bad)
            # a "./" prefix is harmless and must not be rejected as traversal
            submit.safe_relative(bundle, "./inputs/x.inp")

    def test_absolute_path_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            absolute = str((Path(d) / "evil.inp").resolve())
            with self.assertRaises(submit.SubmitError):
                submit.safe_relative(bundle, absolute)

    def test_symlink_escape_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            outside = Path(d) / "outside"
            outside.mkdir()
            link = bundle / "link"
            try:
                os.symlink(outside, link, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks not permitted on this platform")
            with self.assertRaises(submit.SubmitError):
                submit.safe_relative(bundle, "link/payload.inp")

    def test_normal_relative_path_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            path = submit.safe_relative(bundle, "inputs/force_convergence/x.inp")
        self.assertTrue(str(path).endswith("x.inp"))


class ManifestValidationTests(unittest.TestCase):
    def test_shell_injection_in_job_id_is_refused(self):
        row = {"job_id": "force300; rm -rf /", "job_group": "force_convergence",
               "input": "inputs/x.inp", "input_sha256": "1" * 64,
               "omp_threads": "8", "mem_request": "64G",
               "max_walltime": "48:00:00", "status": "READY", "n_atoms": "46",
               "project": "phase24_x"}
        problems = submit.validate_row(row)
        self.assertTrue(any("JOB_ID_INVALID" in p for p in problems))

    def test_invalid_resources_are_refused(self):
        row = {"job_id": "force300", "job_group": "force_convergence",
               "input": "inputs/x.inp", "input_sha256": "1" * 64,
               "omp_threads": "eight", "mem_request": "64GB",
               "max_walltime": "48h", "status": "READY", "n_atoms": "46",
               "project": "phase24_x"}
        problems = submit.validate_row(row)
        self.assertIn("OMP_THREADS_NOT_INTEGER", problems)
        self.assertTrue(any("MEM_REQUEST_INVALID" in p for p in problems))
        self.assertTrue(any("MAX_WALLTIME_INVALID" in p for p in problems))


class PlanTests(unittest.TestCase):
    def test_slurm_plan_uses_a_script_not_wrap(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            row = _row(bundle)
            plan = submit.prepare_plan(bundle, [row], scheduler="slurm")
            argv = plan[0]["argv"]
            script = Path(plan[0]["script"]).read_text(encoding="utf-8")
        self.assertEqual(argv[0], "sbatch")
        self.assertIn("--parsable", argv)
        self.assertFalse(any("--wrap" in a for a in argv))
        self.assertIn("#SBATCH --mem=64G", script)
        self.assertIn("#SBATCH --cpus-per-task=8", script)
        self.assertIn("runs/force300", script)

    def test_argv_contains_no_shell_metacharacters(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            plan = submit.prepare_plan(bundle, [_row(bundle)], scheduler="slurm")
        for token in plan[0]["argv"]:
            for bad in (";", "&&", "|", "$(", "`"):
                self.assertNotIn(bad, token)

    def test_pbs_plan_uses_validated_env_fields(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            plan = submit.prepare_plan(bundle, [_row(bundle)], scheduler="pbs")
            argv = plan[0]["argv"]
        self.assertEqual(argv[0], "qsub")
        joined = " ".join(argv)
        self.assertIn("PHASE24_JOB_ID=force300", joined)
        self.assertIn("nodes=1:ppn=8", joined)
        self.assertNotIn(";", joined)

    def test_existing_runtime_artifact_blocks_the_plan(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = _bundle(Path(d))
            row = _row(bundle)
            (bundle / row["run_dir"] / "force300.out").write_text("stale",
                                                                 encoding="utf-8")
            with self.assertRaises(submit.SubmitError) as ctx:
                submit.prepare_plan(bundle, [row], scheduler="slurm")
        self.assertIn("refusing to reuse", str(ctx.exception))

    def test_all_seven_runtime_artifacts_are_checked(self):
        suffixes = (".out", ".exit_code", ".resources", ".jobmeta.json",
                    "-pos-1.xyz", "-1.restart", "-RESTART.wfn", ".rss_samples")
        for suffix in suffixes:
            with tempfile.TemporaryDirectory() as d:
                bundle = _bundle(Path(d))
                row = _row(bundle)
                (bundle / row["run_dir"] / f"force300{suffix}").write_text(
                    "x", encoding="utf-8")
                with self.assertRaises(submit.SubmitError):
                    submit.prepare_plan(bundle, [row], scheduler="slurm")


class ConcurrencyTests(unittest.TestCase):
    def test_46_atom_concurrency_is_forced_to_one(self):
        rows = [{"n_atoms": "46", "mem_request": "64G"}] * 4
        limit, heavy = submit.concurrency_limit(rows, 4, allow_46=False,
                                                node_memory_gb=None)
        self.assertEqual(limit, 1)
        self.assertEqual(len(heavy), 4)

    def test_46_atom_concurrency_needs_a_memory_proof(self):
        rows = [{"n_atoms": "46", "mem_request": "64G"}] * 2
        with self.assertRaises(submit.SubmitError):
            submit.concurrency_limit(rows, 2, allow_46=True, node_memory_gb=None)
        with self.assertRaises(submit.SubmitError):
            submit.concurrency_limit(rows, 2, allow_46=True, node_memory_gb=64)
        limit, _ = submit.concurrency_limit(rows, 2, allow_46=True,
                                            node_memory_gb=256)
        self.assertEqual(limit, 2)

    def test_six_atom_jobs_keep_the_requested_limit(self):
        rows = [{"n_atoms": "6", "mem_request": "64G"}] * 2
        limit, heavy = submit.concurrency_limit(rows, 2, allow_46=False,
                                                node_memory_gb=None)
        self.assertEqual(limit, 2)
        self.assertEqual(heavy, [])

    def test_unqueryable_scheduler_fails_closed(self):
        class Proc:
            returncode = 1
            stdout = ""
            stderr = "squeue: command not found"

        def fake_run(argv, **kwargs):
            return Proc()

        with self.assertRaises(submit.SubmitError):
            submit.query_scheduler("slurm", user="tester", run=fake_run)

    def test_queue_parsers(self):
        slurm = "100|ph24_force300|RUNNING\n101|ph24_smoke|PENDING\n"
        jobs = submit.parse_squeue(slurm)
        self.assertEqual(len(jobs), 2)
        self.assertEqual(submit.active_count(jobs), 2)
        pbs = ("123.srv ph24_force300 user 00:00:01 R workq\n"
               "124.srv ph24_smoke user 00:00:01 Q workq\n")
        jobs = submit.parse_qstat(pbs)
        self.assertEqual(len(jobs), 2)
        self.assertEqual(submit.active_count(jobs), 2)

    def test_submit_waits_until_the_queue_has_room(self):
        calls = {"queue": 0, "submitted": []}
        sleeps = []

        class QueueProc:
            returncode = 0
            stderr = ""

            def __init__(self, out):
                self.stdout = out

        def fake_run(argv, **kwargs):
            self.assertFalse(kwargs.get("shell", True))
            if argv[0] == "squeue":
                calls["queue"] += 1
                if calls["queue"] <= 2:
                    return QueueProc("100|ph24_other|RUNNING\n")
                return QueueProc("")
            calls["submitted"].append(argv)
            return QueueProc("999;cluster\n")

        plan = [{"row": {"job_id": "force300"}, "argv": ["sbatch", "x.slurm"]}]
        result = submit.submit_plan(plan, scheduler="slurm", maxc=1,
                                    poll_seconds=0.01, wait_timeout=60,
                                    user="tester", run=fake_run,
                                    sleep=lambda s: sleeps.append(s))
        self.assertEqual(len(calls["submitted"]), 1)
        self.assertEqual(len(sleeps), 2)
        self.assertEqual(result["submitted"][0]["job_id"], "force300")

    def test_wait_timeout_is_enforced(self):
        class Proc:
            returncode = 0
            stdout = "100|ph24_other|RUNNING\n"
            stderr = ""

        with self.assertRaises(submit.SubmitError):
            submit.submit_plan([{"row": {"job_id": "x"}, "argv": ["sbatch", "x"]}],
                               scheduler="slurm", maxc=1, poll_seconds=0.01,
                               wait_timeout=0, user="tester",
                               run=lambda argv, **kw: Proc(),
                               sleep=lambda s: None)


if __name__ == "__main__":
    unittest.main()
