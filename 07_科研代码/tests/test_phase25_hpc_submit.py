"""Phase 25 submitter tests with fake Slurm/PBS schedulers."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import phase25_hpc_submit as submit
import phase25_scheduler as sched

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "00_项目管理/Phase25_HPC_submission_bundle"


def copy_bundle(directory: Path, name: str = "bundle") -> Path:
    dest = Path(directory) / name

    def ignore(_dir, names):
        return [n for n in names if n in ("runs", "jobs", "__pycache__", "qc")]

    shutil.copytree(SOURCE, dest, ignore=ignore)
    return dest


def rows(bundle: Path) -> list:
    return submit.load_manifest(bundle)


def row_by_id(bundle: Path, job_id: str) -> dict:
    return next(r for r in rows(bundle) if r["job_id"] == job_id)


class FakeScheduler:
    def __init__(self, *, query_rc: int = 0, submit_rc: int = 0,
                 visible: bool = True, slurm_id: str = "777;cluster",
                 pbs_id: str = "888.server"):
        self.query_rc = query_rc
        self.submit_rc = submit_rc
        self.visible = visible
        self.slurm_id = slurm_id
        self.pbs_id = pbs_id
        self.queue = []
        self.calls = []

    def __call__(self, argv, capture_output=True, text=True, timeout=60,
                shell=False, check=False):
        self.calls.append(list(argv))
        cmd = Path(argv[0]).name
        if cmd == "squeue":
            if self.query_rc:
                return subprocess.CompletedProcess(argv, self.query_rc, "",
                                                   "squeue failed")
            text = "\n".join(f"{j['id']}|{j['name']}|{j['state']}"
                             for j in self.queue)
            return subprocess.CompletedProcess(argv, 0, text, "")
        if cmd == "qstat":
            if self.query_rc:
                return subprocess.CompletedProcess(argv, self.query_rc, "",
                                                   "qstat failed")
            text = "\n".join(f"{j['id']} {j['name']} user 00:00:00 R"
                             for j in self.queue)
            return subprocess.CompletedProcess(argv, 0, text, "")
        if cmd == "sbatch":
            if self.submit_rc:
                return subprocess.CompletedProcess(argv, self.submit_rc, "",
                                                   "sbatch rejected")
            if self.visible:
                self.queue.append({"id": self.slurm_id.split(";")[0],
                                   "name": "job", "state": "PENDING"})
            return subprocess.CompletedProcess(argv, 0, self.slurm_id + "\n", "")
        if cmd == "qsub":
            if self.submit_rc:
                return subprocess.CompletedProcess(argv, self.submit_rc, "",
                                                   "qsub rejected")
            if self.visible:
                self.queue.append({"id": self.pbs_id, "name": "job",
                                   "state": "R"})
            return subprocess.CompletedProcess(argv, 0, self.pbs_id + "\n", "")
        return subprocess.CompletedProcess(argv, 1, "", "unexpected command")


class PlanTests(unittest.TestCase):
    def test_dry_run_calls_no_scheduler_and_creates_run_dir(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            code = submit.main(["--bundle", str(bundle), "--group", "smoke_test"])
            self.assertEqual(code, 0)
            self.assertTrue((bundle / "runs/smoke_water_dimer").is_dir())
            self.assertTrue((bundle / "jobs/smoke_water_dimer.slurm").exists())

    def test_slurm_script_uses_absolute_paths_and_no_wrap(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="slurm")
            script = Path(plan[0]["script"]).read_text(encoding="utf-8")
            run_dir = str((bundle / "runs/smoke_water_dimer").resolve())
            self.assertIn(f"--chdir={run_dir}", script)
            self.assertIn(f"--output={run_dir}/slurm-%j.log", script)
            self.assertIn(str((bundle / "scripts/run_phase25_one.sh").resolve()),
                          script)
            self.assertNotIn("--wrap", script)
            for key in ("PHASE25_JOB_ID", "PHASE25_JOB_GROUP",
                        "PHASE25_SCHEDULER", "PHASE25_RUN_DIR", "PHASE25_INPUT",
                        "PHASE25_INPUT_SHA", "PHASE25_OMP_THREADS"):
                self.assertIn(key, script)

    def test_path_with_spaces_is_quoted(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d), name="bundle with spaces")
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="slurm")
            script = Path(plan[0]["script"]).read_text(encoding="utf-8")
            self.assertIn("'", script)
            self.assertIn("bundle with spaces", script)

    def test_manifest_traversal_is_refused(self):
        row = dict(row_by_id(SOURCE, "smoke_water_dimer"), run_dir="../escape")
        with self.assertRaises(submit.SubmitError):
            submit.safe_relative(SOURCE, row["run_dir"])

    def test_stale_project_artefact_blocks_resubmission(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            run_dir = bundle / "runs/force250_reference"
            run_dir.mkdir(parents=True)
            (run_dir / "phase25_upa_neutral_c1_force250.out").write_text(
                "old", encoding="utf-8")
            row = row_by_id(bundle, "force250_reference")
            with self.assertRaises(submit.SubmitError) as ctx:
                submit.prepare_plan(bundle, [row], scheduler="slurm")
            self.assertIn("refusing to reuse", str(ctx.exception))

    def test_46_atom_jobs_default_to_one_and_require_memory_proof(self):
        row = row_by_id(SOURCE, "force300")
        limit, heavy = submit.concurrency_limit([row], 2, allow_46=False,
                                                node_memory_gb=None)
        self.assertEqual(limit, 1)
        self.assertEqual(len(heavy), 1)
        with self.assertRaises(submit.SubmitError):
            submit.concurrency_limit([row], 2, allow_46=True,
                                     node_memory_gb=None)
        with self.assertRaises(submit.SubmitError):
            submit.concurrency_limit([row], 2, allow_46=True,
                                     node_memory_gb=8)


class StateTests(unittest.TestCase):
    def test_pbs_completed_is_not_active(self):
        jobs = [{"id": "1", "name": "a", "state": "C"},
                {"id": "2", "name": "b", "state": "R"}]
        self.assertEqual(submit.active_count(jobs), 1)

    def test_query_failure_is_fail_closed(self):
        fake = FakeScheduler(query_rc=1)
        with self.assertRaises(submit.SubmitError):
            submit.query_scheduler("slurm", run=fake)

    def test_pbs_v_rejects_comma(self):
        with self.assertRaises(sched.ScriptError):
            sched.pbs_variables({"job_id": "a,b", "job_group": "g",
                                 "input_sha256": "0" * 64, "omp_threads": 8})


class SubmissionTests(unittest.TestCase):
    def test_submission_timeout_is_an_error(self):
        def timeout_run(argv, **kwargs):
            raise subprocess.TimeoutExpired(argv, 1)

        with self.assertRaises(submit.SubmitError):
            submit._call(timeout_run, ["sbatch", "x"])

    def test_queue_full_waits_then_times_out(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="slurm")

            class AlwaysBusy(FakeScheduler):
                def __call__(self, argv, **kwargs):
                    if Path(argv[0]).name == "squeue":
                        return subprocess.CompletedProcess(
                            argv, 0, "999|other|RUNNING\n", "")
                    return super().__call__(argv, **kwargs)

            clock = [0.0]
            with self.assertRaises(submit.SubmitError):
                submit.submit_plan(
                    plan, scheduler="slurm", maxc=1, poll_seconds=1,
                    wait_timeout=2, visibility_timeout=5, user=None,
                    run=AlwaysBusy(),
                    sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                    now=lambda: clock[0])

    def test_pbs_script_checks_workdir_but_uses_absolute_run_dir(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="pbs")
            script = Path(plan[0]["script"]).read_text(encoding="utf-8")
            self.assertIn("PBS_O_WORKDIR", script)
            self.assertIn(str((bundle.resolve() / "runs/smoke_water_dimer")),
                          script)
            self.assertIn("-d", " ".join(plan[0]["argv"]))

    def test_runner_labels_process_tree_memory_as_an_upper_bound(self):
        text = (SOURCE / "scripts/run_phase25_one.sh").read_text(encoding="utf-8")
        self.assertIn("PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND", text)
        self.assertIn("peak_rss_upper_bound_mb", text)
        self.assertIn("final_xyz_sha256", text)
        self.assertNotIn("echo \"final_xyz_sha256=$(file_sha \"${project}-pos-1.xyz\")\"",
                         text)

    def test_slurm_submission_records_real_job_id(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="slurm")
            fake = FakeScheduler(slurm_id="777;cluster")
            clock = [0.0]
            result = submit.submit_plan(
                plan, scheduler="slurm", maxc=1, poll_seconds=1,
                wait_timeout=10, visibility_timeout=10, user=None,
                run=fake, sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                now=lambda: clock[0],
                journal=bundle / "jobs/submissions.jsonl")
            self.assertEqual(result["submitted"][0]["scheduler_job_id"], "777")
            self.assertTrue((bundle / "jobs/submissions.jsonl").exists())
            record = json.loads((bundle / "jobs/submissions.jsonl").read_text(
                encoding="utf-8").splitlines()[0])
            self.assertEqual(record["script_sha256"],
                             plan[0]["script_sha256"])

    def test_job_not_visible_after_submit_fails(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="slurm")
            fake = FakeScheduler(visible=False)
            clock = [0.0]
            with self.assertRaises(submit.SubmitError):
                submit.submit_plan(
                    plan, scheduler="slurm", maxc=1, poll_seconds=1,
                    wait_timeout=10, visibility_timeout=5, user=None,
                    run=fake,
                    sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                    now=lambda: clock[0])

    def test_pbs_submission(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="pbs")
            fake = FakeScheduler(pbs_id="888.server")
            clock = [0.0]
            result = submit.submit_plan(
                plan, scheduler="pbs", maxc=1, poll_seconds=1,
                wait_timeout=10, visibility_timeout=10, user=None,
                run=fake, sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                now=lambda: clock[0])
            self.assertEqual(result["submitted"][0]["scheduler_job_id"],
                             "888.server")

    def test_submit_rejected_by_scheduler_fails(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            plan = submit.prepare_plan(bundle, [row_by_id(bundle, "smoke_water_dimer")],
                                       scheduler="slurm")
            fake = FakeScheduler(submit_rc=1)
            clock = [0.0]
            with self.assertRaises(submit.SubmitError):
                submit.submit_plan(
                    plan, scheduler="slurm", maxc=1, poll_seconds=1,
                    wait_timeout=10, visibility_timeout=10, user=None,
                    run=fake,
                    sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                    now=lambda: clock[0])

    def test_formal_submit_branch_verifies_bundle_first(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            with mock.patch.object(submit, "query_scheduler", return_value=[]), \
                    mock.patch.object(submit, "submit_plan",
                                      return_value={"submitted": []}):
                code = submit.main(["--bundle", str(bundle),
                                    "--group", "smoke_test", "--submit"])
            self.assertEqual(code, 0)

    def test_formal_submit_refuses_missing_fingerprint_for_46_atoms(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            # Promote force250 to READY so the group is selectable.
            import csv
            manifest = bundle / "job_manifest.csv"
            with manifest.open(encoding="utf-8-sig", newline="") as fh:
                data = list(csv.DictReader(fh))
            for row in data:
                if row["job_id"] == "force250_reference":
                    row["status"] = "READY"
            with manifest.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(data[0]))
                writer.writeheader()
                writer.writerows(data)
            with mock.patch.object(submit, "verify_bundle",
                                   return_value={"ok": True}):
                with self.assertRaises(SystemExit):
                    submit.main(["--bundle", str(bundle),
                                 "--group", "force_reference", "--submit"])


if __name__ == "__main__":
    unittest.main()
