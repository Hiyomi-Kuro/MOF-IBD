"""Phase 26 submitter tests: argv-only, fail closed, quick-completion aware."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import phase26_hpc_submit as submit
import phase26_scheduler as sched


class FakeScheduler:
    """Deterministic scheduler used by the submitter tests (no network)."""

    def __init__(self, *, state="PENDING", disappear=False,
                 accounting="COMPLETED", fail_query=False, fail_submit=False):
        self.state = state
        self.disappear = disappear
        self.accounting = accounting
        self.fail_query = fail_query
        self.fail_submit = fail_submit
        self.submitted = 0
        self.clock = 0.0

    def run(self, argv, **kwargs):
        if kwargs.get("shell") is True:
            raise AssertionError("shell=True must never be used")
        command = Path(argv[0]).name
        if command == "sbatch":
            if self.fail_submit:
                return SimpleNamespace(returncode=1, stdout="",
                                       stderr="rejected")
            self.submitted += 1
            return SimpleNamespace(returncode=0, stdout=f"{1000 + self.submitted}\n",
                                   stderr="")
        if command == "squeue":
            if self.fail_query:
                return SimpleNamespace(returncode=1, stdout="", stderr="down")
            if self.disappear:
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            if self.state != "RUNNING" and self.submitted == 0:
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            return SimpleNamespace(
                returncode=0,
                stdout=f"1001|ph26_job|{self.state}\n", stderr="")
        if command == "sacct":
            if self.fail_query:
                return SimpleNamespace(returncode=1, stdout="", stderr="down")
            return SimpleNamespace(
                returncode=0,
                stdout=f"1001|{self.accounting}|0:0|1200M\n", stderr="")
        if command == "qstat":
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        raise AssertionError(argv)

    def sleep(self, seconds):
        self.clock += seconds

    def now(self):
        return self.clock


def plan():
    return [{"row": {"job_id": "smoke_water_dimer", "job_group": "smoke_test"},
             "argv": ["sbatch", "--parsable", "/tmp/x.slurm"],
             "script": "/tmp/x.slurm", "script_sha256": "a" * 64}]


class SchedulerStateTests(unittest.TestCase):
    def test_slurm_states_are_classified(self):
        self.assertEqual(sched.classify_slurm("PENDING"), "ACTIVE")
        self.assertEqual(sched.classify_slurm("RUNNING"), "ACTIVE")
        self.assertEqual(sched.classify_slurm("COMPLETING"), "ACTIVE")
        self.assertEqual(sched.classify_slurm("SUSPENDED"), "ACTIVE")
        self.assertEqual(sched.classify_slurm("REQUEUED"), "ACTIVE")
        self.assertEqual(sched.classify_slurm("COMPLETED"), "COMPLETED")
        for state in ("FAILED", "TIMEOUT", "OUT_OF_MEMORY", "PREEMPTED",
                      "CANCELLED", "NODE_FAIL"):
            self.assertEqual(sched.classify_slurm(state), "FINISHED")
        self.assertEqual(sched.classify_slurm("SOMETHING_NEW"), "UNKNOWN")

    def test_pbs_states_are_classified(self):
        self.assertEqual(sched.classify_pbs("R"), "ACTIVE")
        self.assertEqual(sched.classify_pbs("Q"), "ACTIVE")
        self.assertEqual(sched.classify_pbs("H"), "ACTIVE")
        self.assertEqual(sched.classify_pbs("C"), "COMPLETED")
        self.assertEqual(sched.classify_pbs("F"), "FINISHED")
        self.assertEqual(sched.classify_pbs("Z"), "UNKNOWN")

    def test_pbs_finished_is_not_active(self):
        jobs = [{"id": "1", "state": "C", "class": "COMPLETED"},
                {"id": "2", "state": "F", "class": "FINISHED"}]
        self.assertEqual(sched.active_count(jobs), 0)
        self.assertEqual(sched.active_count(
            jobs + [{"id": "3", "state": "R", "class": "ACTIVE"}]), 1)

    def test_pbs_accounting_parser(self):
        text = ("Job Id: 1234.server\n"
                "    job_state = C\n"
                "    Exit_status = 0\n"
                "    resources_used.mem = 1200000kb\n")
        parsed = sched.parse_qstat_accounting(text)
        self.assertEqual(parsed["job_state"], "C")
        self.assertEqual(parsed["class"], "COMPLETED")
        self.assertEqual(parsed["exit_status"], "0")

    def test_job_id_parsing(self):
        self.assertEqual(sched.parse_job_id("slurm", "12345;cluster\n"), "12345")
        self.assertEqual(sched.parse_job_id("pbs", "1234.server\n"), "1234.server")
        with self.assertRaises(sched.ScriptError):
            sched.parse_job_id("slurm", "not-a-number")
        with self.assertRaises(sched.ScriptError):
            sched.parse_job_id("pbs", "garbage output")

    def test_directive_paths_with_spaces_are_refused(self):
        row = {"phase_job": "p", "job_group": "g", "omp_threads": 1,
               "mem_request": "4G", "max_walltime": "01:00:00",
               "input_sha256": "a" * 64}
        with self.assertRaises(sched.ScriptError):
            sched.render_slurm_script(
                row, bundle=Path("/tmp/a b"),
                runner=Path("/tmp/a b/scripts/run_phase26_one.sh"),
                run_dir=Path("/tmp/a b/runs/x"),
                input_path=Path("/tmp/a b/inputs/x.inp"))


class FakePBS:
    """Minimal OpenPBS/PBS Pro simulator for the submitter."""

    def __init__(self, *, finish="C", unknown_state=False, query_fails=False):
        self.finish = finish
        self.unknown_state = unknown_state
        self.query_fails = query_fails
        self.submitted = 0
        self.clock = 0.0

    def run(self, argv, **kwargs):
        if kwargs.get("shell") is True:
            raise AssertionError("shell=True must never be used")
        command = Path(argv[0]).name
        if command == "qsub":
            self.submitted += 1
            return SimpleNamespace(returncode=0, stdout=f"{2000 + self.submitted}.server\n",
                                   stderr="")
        if command == "qstat" and "-x" in argv:
            if self.query_fails:
                return SimpleNamespace(returncode=1, stdout="", stderr="down")
            return SimpleNamespace(
                returncode=0,
                stdout=("Job Id: 2001.server\n    job_state = "
                        f"{self.finish}\n    Exit_status = 0\n"),
                stderr="")
        if command == "qstat":
            if self.query_fails:
                return SimpleNamespace(returncode=1, stdout="", stderr="down")
            if self.unknown_state:
                return SimpleNamespace(
                    returncode=0,
                    stdout="2001.server user queue job Z 01:00:00 R 1\n",
                    stderr="")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        raise AssertionError(argv)

    def sleep(self, seconds):
        self.clock += seconds

    def now(self):
        return self.clock


class SubmitFlowTests(unittest.TestCase):
    def test_quick_completion_is_resolved_from_accounting(self):
        fake = FakeScheduler(disappear=True, accounting="COMPLETED")
        result = submit.submit_plan(plan(), scheduler="slurm", maxc=1,
                                    poll_seconds=1, wait_timeout=10,
                                    visibility_timeout=10, user=None,
                                    run=fake.run, sleep=fake.sleep, now=fake.now)
        observation = result["submitted"][0]["observation"]
        self.assertEqual(observation["status"], "ACCOUNTING_VERIFIED")
        self.assertEqual(observation["class"], "COMPLETED")

    def test_disappeared_job_with_unknown_accounting_fails_closed(self):
        fake = FakeScheduler(disappear=True, accounting="WEIRD")
        with self.assertRaises(submit.SubmitError):
            submit.submit_plan(plan(), scheduler="slurm", maxc=1,
                               poll_seconds=1, wait_timeout=10,
                               visibility_timeout=10, user=None,
                               run=fake.run, sleep=fake.sleep, now=fake.now)

    def test_query_failure_fails_closed(self):
        fake = FakeScheduler(fail_query=True)
        with self.assertRaises(submit.SubmitError):
            submit.submit_plan(plan(), scheduler="slurm", maxc=1,
                               poll_seconds=1, wait_timeout=10,
                               visibility_timeout=10, user=None,
                               run=fake.run, sleep=fake.sleep, now=fake.now)

    def test_unknown_queued_state_fails_closed(self):
        fake = FakeScheduler(state="MYSTERY")
        with self.assertRaises(submit.SubmitError):
            submit.submit_plan(plan(), scheduler="slurm", maxc=1,
                               poll_seconds=1, wait_timeout=10,
                               visibility_timeout=10, user=None,
                               run=fake.run, sleep=fake.sleep, now=fake.now)

    def test_submit_failure_fails_closed(self):
        fake = FakeScheduler(fail_submit=True)
        with self.assertRaises(submit.SubmitError):
            submit.submit_plan(plan(), scheduler="slurm", maxc=1,
                               poll_seconds=1, wait_timeout=10,
                               visibility_timeout=10, user=None,
                               run=fake.run, sleep=fake.sleep, now=fake.now)

    def test_queue_full_wait_timeout(self):
        fake = FakeScheduler(state="RUNNING")
        with self.assertRaises(submit.SubmitError):
            submit.submit_plan(plan(), scheduler="slurm", maxc=1,
                               poll_seconds=6, wait_timeout=5,
                               visibility_timeout=10, user=None,
                               run=fake.run, sleep=fake.sleep, now=fake.now)

    def test_concurrency_guard_for_46_atoms(self):
        rows = [{"n_atoms": "46", "mem_request": "24G"},
                {"n_atoms": "46", "mem_request": "24G"}]
        limit, heavy = submit.concurrency_limit(rows, 2, allow_46=False,
                                                node_memory_gb=None)
        self.assertEqual(limit, 1)
        self.assertEqual(len(heavy), 2)
        with self.assertRaises(submit.SubmitError):
            submit.concurrency_limit(rows, 2, allow_46=True,
                                     node_memory_gb=None)
        with self.assertRaises(submit.SubmitError):
            submit.concurrency_limit(rows, 2, allow_46=True,
                                     node_memory_gb=32)

    def test_pbs_quick_completion_is_resolved_from_history(self):
        fake = FakePBS(finish="C")
        pbs_plan = [{"row": {"job_id": "smoke_water_dimer",
                            "job_group": "smoke_test"},
                     "argv": ["qsub", "-N", "ph26_smoke", "/tmp/x.pbs"],
                     "script": "/tmp/x.pbs", "script_sha256": "a" * 64}]
        result = submit.submit_plan(pbs_plan, scheduler="pbs", maxc=1,
                                    poll_seconds=1, wait_timeout=10,
                                    visibility_timeout=10, user=None,
                                    run=fake.run, sleep=fake.sleep, now=fake.now)
        observation = result["submitted"][0]["observation"]
        self.assertEqual(observation["status"], "ACCOUNTING_VERIFIED")
        self.assertEqual(observation["class"], "COMPLETED")

    def test_pbs_unknown_state_fails_closed(self):
        fake = FakePBS(unknown_state=True)
        pbs_plan = [{"row": {"job_id": "smoke_water_dimer",
                            "job_group": "smoke_test"},
                     "argv": ["qsub", "-N", "ph26_smoke", "/tmp/x.pbs"],
                     "script": "/tmp/x.pbs", "script_sha256": "a" * 64}]
        with self.assertRaises(submit.SubmitError):
            submit.submit_plan(pbs_plan, scheduler="pbs", maxc=1,
                               poll_seconds=1, wait_timeout=10,
                               visibility_timeout=10, user=None,
                               run=fake.run, sleep=fake.sleep, now=fake.now)

    def test_prepare_plan_uses_absolute_paths_and_dry_run(self):
        root = Path(__file__).resolve().parents[2]
        bundle = root / "00_项目管理/Phase26_HPC_submission_bundle"
        with tempfile.TemporaryDirectory() as d:
            import shutil
            dest = Path(d) / "bundle"
            shutil.copytree(bundle, dest,
                            ignore=shutil.ignore_patterns("runs", "jobs", "qc"))
            rows = submit.load_manifest(dest)
            smoke = [r for r in rows if r["job_id"] == "smoke_water_dimer"]
            built = submit.prepare_plan(dest, smoke, scheduler="slurm")
            script = Path(built[0]["script"]).read_text(encoding="utf-8")
            self.assertIn(str(dest.resolve()), script)
            self.assertIn("#SBATCH --chdir=", script)
            self.assertNotIn("--wrap", script)
            self.assertTrue(built[0]["argv"][0].endswith("sbatch"))


if __name__ == "__main__":
    unittest.main()
