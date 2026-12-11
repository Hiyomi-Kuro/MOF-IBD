#!/usr/bin/env python
"""Phase 25 HPC submitter: absolute paths, argv only, dry-run by default.

Fixes carried over from the Phase 24 audit (D01-D20):

* the independent verifier is **inside this bundle** and is imported from the
  submitter's own directory;
* run directories are created before the script is rendered, and the rendered
  script carries absolute ``--chdir`` / ``--output`` / runner / input paths;
* every shell argument is ``shlex.quote``-d; manifest text is never concatenated
  into a command; ``--wrap`` is never used;
* PBS values for ``-v`` are scalar-only (no commas or whitespace); absolute paths
  live in the generated script instead;
* run directories are checked for **project-prefixed** artefacts, not a generic
  suffix list;
* a PBS ``C`` state is not treated as active;
* a scheduler query failure is a hard error, and a submitted job must become
  visible in the queue (or the submitter fails closed);
* 46-atom jobs default to ``max_concurrent = 1``.

``--submit`` is the explicit remote-compute authorisation.  Before any remote
job is submitted the bundle is verified with the bundled verifier.  For groups
after ``smoke_test`` a frozen ``target_build_fingerprint.json`` is required.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import phase25_scheduler as sched

PHASE = 25
_SELF_SCRIPTS = Path(__file__).resolve().parent
_SELF_BUNDLE = _SELF_SCRIPTS.parent
DEFAULT_BUNDLE = (_SELF_BUNDLE if (_SELF_BUNDLE / "job_manifest.csv").exists()
                  else Path(__file__).resolve().parents[2] /
                  "00_项目管理/Phase25_HPC_submission_bundle")
VALID_STATUS = {"READY", "WAIT_SMOKE_QC", "WAIT_FORCE_QC", "WAIT_SCREEN_QC",
                "WAIT_GEOMETRY", "HELD"}
RUNNING_STATES = {"RUNNING", "PENDING", "CONFIGURING", "COMPLETING",
                  "SUSPENDED", "R", "Q", "H", "CF", "PD", "S", "ST", "RQ"}
# Never active: PBS ``C`` (completed), Slurm ``CD``/``CA``/``F``.
FINISHED_STATES = {"C", "CD", "CA", "F", "TO", "BF", "NF", "OOM"}


class SubmitError(Exception):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------
# manifest + plan
# --------------------------------------------------------------------------
def load_manifest(bundle: Path) -> list:
    path = Path(bundle) / "job_manifest.csv"
    if not path.exists():
        raise SubmitError(f"manifest missing: {path}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def validate_row(row: dict) -> list:
    problems = []
    if not sched.JOB_ID_RE.match(row.get("job_id", "")):
        problems.append(f"JOB_ID_INVALID:{row.get('job_id')}")
    if not sched.GROUP_RE.match(row.get("job_group", "")):
        problems.append(f"JOB_GROUP_INVALID:{row.get('job_group')}")
    if not row.get("input", "").endswith(".inp"):
        problems.append(f"INPUT_NOT_INP:{row.get('input')}")
    if not sched.SHA_RE.match(row.get("input_sha256", "")):
        problems.append("INPUT_SHA_INVALID")
    if not sched.MEM_RE.match(row.get("mem_request", "")):
        problems.append(f"MEM_REQUEST_INVALID:{row.get('mem_request')}")
    if not sched.WALL_RE.match(row.get("max_walltime", "")):
        problems.append(f"MAX_WALLTIME_INVALID:{row.get('max_walltime')}")
    if row.get("status") not in VALID_STATUS:
        problems.append(f"STATUS_INVALID:{row.get('status')}")
    try:
        if int(row.get("n_atoms", "")) <= 0:
            problems.append("N_ATOMS_INVALID")
        if int(row.get("omp_threads", "")) <= 0:
            problems.append("OMP_THREADS_INVALID")
    except ValueError:
        problems.append("INTEGER_FIELD_INVALID")
    if not row.get("project"):
        problems.append("PROJECT_MISSING")
    return problems


def select_jobs(rows: list, groups: list, known_groups=None) -> list:
    wanted = set(groups)
    known = set(known_groups) if known_groups is not None else {
        r.get("job_group") for r in rows}
    unknown = wanted - known
    if unknown:
        raise SubmitError(f"unknown group(s): {sorted(unknown)}")
    selected = [r for r in rows if r.get("job_group") in wanted]
    not_ready = [r["job_id"] for r in selected if r.get("status") != "READY"]
    if not_ready:
        raise SubmitError(f"group(s) contain non-READY jobs: {not_ready}")
    return selected


def safe_relative(bundle: Path, relpath: str) -> Path:
    if not relpath:
        raise SubmitError("empty relative path")
    pure = Path(relpath)
    if pure.is_absolute() or relpath.startswith(("/", "\\")):
        raise SubmitError(f"absolute path refused: {relpath}")
    if any(part in ("..", ".") for part in pure.parts):
        raise SubmitError(f"path traversal refused: {relpath}")
    candidate = Path(bundle) / pure
    try:
        candidate.resolve().relative_to(Path(bundle).resolve())
    except ValueError:
        raise SubmitError(f"path escapes the bundle: {relpath}")
    if candidate.is_symlink():
        raise SubmitError(f"symlink path refused: {relpath}")
    return candidate


def prepare_plan(bundle: Path, rows: list, *, scheduler: str) -> list:
    bundle = Path(bundle).resolve()
    jobs_dir = bundle / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    runner = bundle / sched.RUNNER_REL
    if not runner.exists():
        raise SubmitError(f"runner missing from the bundle: {runner}")
    plan = []
    for row in rows:
        run_dir = safe_relative(bundle, row["run_dir"])
        input_path = safe_relative(bundle, row["input"])
        if not input_path.exists():
            raise SubmitError(f"{row['job_id']}: input missing: {input_path}")
        if sched.sha256_file(input_path) != row["input_sha256"]:
            raise SubmitError(f"{row['job_id']}: input SHA changed")
        if not str(run_dir.resolve()).startswith(str(bundle)):
            raise SubmitError(f"{row['job_id']}: run_dir escapes the bundle")
        stale = sched.stale_artifacts(run_dir, row["project"])
        if stale:
            raise SubmitError(f"{row['job_id']}: refusing to reuse {stale}")
        run_dir.mkdir(parents=True, exist_ok=True)
        enriched = dict(row, phase_job=f"ph25_{row['job_id']}")
        suffix = ".slurm" if scheduler == "slurm" else ".pbs"
        script_path = jobs_dir / f"{row['job_id']}{suffix}"
        enriched["_script_path"] = str(script_path)
        if scheduler == "slurm":
            script = sched.render_slurm_script(
                enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                input_path=input_path)
            argv = sched.slurm_argv(script_path)
        else:
            script = sched.render_pbs_script(
                enriched, bundle=bundle, runner=runner, run_dir=run_dir,
                input_path=input_path)
            argv = sched.pbs_argv(enriched, script_path, run_dir)
        script_path.write_text(script, encoding="utf-8", newline="\n")
        try:
            os.chmod(script_path, 0o755)
        except OSError:
            pass
        problems = sched.script_self_check(
            script, bundle=bundle, runner=runner, input_path=input_path,
            run_dir=run_dir)
        if problems:
            raise SubmitError(f"{row['job_id']}: generated script invalid: {problems}")
        digest = sched.sha256_file(script_path)
        (jobs_dir / f"{row['job_id']}.script.sha256").write_text(
            digest + "\n", encoding="utf-8")
        plan.append({"row": row, "argv": argv, "script": str(script_path),
                     "script_sha256": digest, "run_dir": str(run_dir),
                     "input": str(input_path)})
    return plan


# --------------------------------------------------------------------------
# scheduler state
# --------------------------------------------------------------------------
def parse_squeue(text: str) -> list:
    jobs = []
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3 and parts[0]:
            jobs.append({"id": parts[0], "name": parts[1], "state": parts[2]})
    return jobs


def parse_qstat(text: str) -> list:
    jobs = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 5 and re.match(r"^\d+", parts[0]):
            jobs.append({"id": parts[0].split(".")[0].split("[")[0],
                         "name": parts[1], "state": parts[4]})
    return jobs


def query_scheduler(scheduler: str, *, user: str | None = None,
                    run=subprocess.run) -> list:
    if scheduler == "slurm":
        argv = ["squeue", "--noheader", "--format=%i|%j|%T"]
        if user:
            argv += ["-u", user]
        command = "squeue"
    elif scheduler == "pbs":
        argv = ["qstat"]
        if user:
            argv += ["-u", user]
        command = "qstat"
    else:
        raise SubmitError(f"unknown scheduler {scheduler!r}")
    try:
        proc = run(argv, capture_output=True, text=True, timeout=60,
                   shell=False, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SubmitError(f"{command} unavailable: {exc}")
    if proc.returncode != 0:
        raise SubmitError(f"{command} failed with {proc.returncode}: "
                          f"{(proc.stderr or '').strip()}")
    return parse_squeue(proc.stdout) if scheduler == "slurm" else \
        parse_qstat(proc.stdout)


def active_count(jobs: list) -> int:
    count = 0
    for job in jobs:
        state = (job.get("state") or "").upper()
        if state in FINISHED_STATES:
            continue
        if state in RUNNING_STATES:
            count += 1
    return count


def concurrency_limit(rows: list, requested: int, *, allow_46: bool,
                      node_memory_gb: float | None) -> tuple:
    if requested <= 0:
        raise SubmitError("--max-concurrent must be positive")
    heavy = [r for r in rows if int(r.get("n_atoms", 0)) >= 46]
    limit = requested
    if heavy and requested > 1:
        if not allow_46:
            limit = 1
        else:
            if node_memory_gb is None:
                raise SubmitError("--allow-concurrent-46-atom needs --node-memory-gb")
            need_mb = 0
            for row in heavy:
                value = row["mem_request"].upper()
                need_mb += int(value[:-1]) * (1024 if value.endswith("G") else 1)
            if need_mb > node_memory_gb * 1024:
                raise SubmitError(
                    f"{len(heavy)} x 46-atom jobs need {need_mb} MB > "
                    f"{node_memory_gb * 1024:.0f} MB")
            limit = requested
    return limit, heavy


# --------------------------------------------------------------------------
# submission
# --------------------------------------------------------------------------
def _call(run, argv, *, timeout=120):
    try:
        return run(argv, capture_output=True, text=True, timeout=timeout,
                   shell=False, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SubmitError(f"scheduler call failed: {' '.join(argv)}: {exc}")


def wait_for_visible(scheduler: str, job_id: str, *, run=subprocess.run,
                     sleep=time.sleep, now=time.monotonic,
                     timeout: float = 180.0, interval: float = 5.0) -> bool:
    start = now()
    base_id = job_id.split(".")[0].split("[")[0]
    while True:
        jobs = query_scheduler(scheduler, run=run)
        if any(j["id"].split(".")[0].split("[")[0] == base_id for j in jobs):
            return True
        if now() - start > timeout:
            raise SubmitError(f"job {job_id} did not appear in the queue within "
                              f"{timeout:.0f}s")
        sleep(interval)


def submit_plan(plan: list, *, scheduler: str, maxc: int, poll_seconds: float,
                wait_timeout: float, visibility_timeout: float,
                user: str | None, run=subprocess.run, sleep=time.sleep,
                now=time.monotonic, journal: Path | None = None) -> dict:
    submitted, log = [], []
    start = now()
    for item in plan:
        while True:
            jobs = query_scheduler(scheduler, user=user, run=run)
            if active_count(jobs) < maxc:
                break
            if now() - start > wait_timeout:
                raise SubmitError("wait timeout reached while the queue is full")
            sleep(poll_seconds)
        proc = _call(run, item["argv"])
        if proc.returncode != 0:
            raise SubmitError(f"scheduler rejected {item['row']['job_id']}: "
                              f"{(proc.stderr or proc.stdout or '').strip()}")
        scheduler_id = sched.parse_job_id(scheduler, proc.stdout)
        wait_for_visible(scheduler, scheduler_id, run=run, sleep=sleep, now=now,
                         timeout=visibility_timeout)
        record = {"utc": utc_now(), "phase": PHASE,
                  "job_id": item["row"]["job_id"],
                  "job_group": item["row"]["job_group"],
                  "scheduler": scheduler, "scheduler_job_id": scheduler_id,
                  "script": item["script"],
                  "script_sha256": item["script_sha256"],
                  "argv": item["argv"]}
        submitted.append(record)
        log.append(record)
        if journal is not None:
            journal.parent.mkdir(parents=True, exist_ok=True)
            with journal.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"submitted": submitted, "log": log}


# --------------------------------------------------------------------------
# submission guards
# --------------------------------------------------------------------------
def verify_bundle(bundle: Path) -> dict:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import phase25_verify_bundle as verify
    return verify.verify(bundle)


def check_fingerprint(bundle: Path, selected: list) -> dict:
    """Groups after smoke require a frozen target fingerprint."""
    path = Path(bundle) / "target_build_fingerprint.json"
    if not path.exists():
        raise SubmitError(f"target build fingerprint missing: {path}; finish the "
                          "smoke job and freeze the fingerprint first")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("status") != "FROZEN":
        raise SubmitError(f"fingerprint status {data.get('status')!r} is not FROZEN")
    if not any(r.get("job_group") == "smoke_test" for r in selected):
        target = data.get("target") or {}
        if not target.get("smoke_job_id"):
            raise SubmitError("fingerprint is not bound to a smoke job id")
    return data


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", default=str(DEFAULT_BUNDLE))
    ap.add_argument("--group", action="append", default=[])
    ap.add_argument("--scheduler", choices=("slurm", "pbs"), default="slurm")
    ap.add_argument("--max-concurrent", type=int, default=1)
    ap.add_argument("--allow-concurrent-46-atom", action="store_true")
    ap.add_argument("--node-memory-gb", type=float, default=None)
    ap.add_argument("--poll-seconds", type=float, default=60.0)
    ap.add_argument("--wait-timeout", type=float, default=48 * 3600.0)
    ap.add_argument("--visibility-timeout", type=float, default=300.0)
    ap.add_argument("--user", default=os.environ.get("USER")
                    or os.environ.get("USERNAME"))
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)

    bundle = Path(args.bundle)
    if not bundle.is_absolute():
        bundle = (Path.cwd() / bundle).resolve()
    if not args.group:
        raise SystemExit("at least one --group is required")

    rows = load_manifest(bundle)
    problems = {r.get("job_id"): validate_row(r) for r in rows}
    bad = {k: v for k, v in problems.items() if v}
    if bad:
        raise SystemExit(f"invalid manifest rows: {bad}")
    groups_path = bundle / "groups.csv"
    known = None
    if groups_path.exists():
        with groups_path.open(encoding="utf-8-sig", newline="") as fh:
            known = [r["job_group"] for r in csv.DictReader(fh)]
    try:
        selected = select_jobs(rows, args.group, known)
        if not selected:
            print(f"no READY jobs in requested group(s): {args.group}")
            return 0
        limit, heavy = concurrency_limit(
            selected, args.max_concurrent,
            allow_46=args.allow_concurrent_46_atom,
            node_memory_gb=args.node_memory_gb)
    except SubmitError as exc:
        raise SystemExit(str(exc))

    if args.submit:
        result = verify_bundle(bundle)
        if not result["ok"]:
            raise SystemExit(f"bundle verification failed: {result['problems']}")
        if any(r.get("job_group") != "smoke_test" for r in selected):
            try:
                check_fingerprint(bundle, selected)
            except SubmitError as exc:
                raise SystemExit(str(exc))

    try:
        plan = prepare_plan(bundle, selected, scheduler=args.scheduler)
    except SubmitError as exc:
        raise SystemExit(str(exc))

    if not args.submit:
        for item in plan:
            print(f"[dry-run] script {item['script']} "
                  f"(sha256 {item['script_sha256']})")
            print(f"[dry-run] {' '.join(shlex.quote(a) for a in item['argv'])}")
        print(f"[dry-run] {len(plan)} job(s) would be submitted "
              f"(max_concurrent={limit}, heavy={len(heavy)}); no scheduler was called")
        if args.json:
            Path(args.json).write_text(json.dumps({
                "dry_run": True, "max_concurrent": limit,
                "plan": [{"job_id": i["row"]["job_id"], "argv": i["argv"],
                          "script": i["script"],
                          "script_sha256": i["script_sha256"]} for i in plan],
            }, indent=2) + "\n", encoding="utf-8")
        return 0

    try:
        query_scheduler(args.scheduler, user=args.user)
    except SubmitError as exc:
        raise SystemExit(f"cannot verify concurrency (fail closed): {exc}")
    journal = bundle / "jobs" / "submissions.jsonl"
    try:
        result = submit_plan(
            plan, scheduler=args.scheduler, maxc=limit,
            poll_seconds=args.poll_seconds, wait_timeout=args.wait_timeout,
            visibility_timeout=args.visibility_timeout, user=args.user,
            journal=journal)
    except SubmitError as exc:
        raise SystemExit(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2) + "\n",
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
