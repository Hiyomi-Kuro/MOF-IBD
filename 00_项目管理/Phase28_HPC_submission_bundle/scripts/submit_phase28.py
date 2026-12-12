#!/usr/bin/env python
"""Phase 28 HPC submitter: argv only, dry-run by default, fail closed.

Differences from the Phase 26/27 submitter (defect F27-01):

* **dry-run is side-effect free.**  Nothing is created inside the bundle: no
  ``jobs/``, no ``runs/``, no ``.script.sha256``, no manifest / SHA256SUMS /
  fingerprint write.  The rendered script text exists only in memory unless the
  caller explicitly asks for it with ``--emit-plan DIR`` (a directory outside the
  bundle, e.g. ``.tmp/runs/<date>/phase28/dry_run``).
* the plan is deterministic: the same manifest and the same absolute bundle path
  produce the same script SHA-256 on every dry-run, so a dry-run can never
  change what a later ``--submit`` would do;
* every real submission first creates the run directory and writes the script,
  then re-hashes the file and refuses if the on-disk SHA differs from the plan;
* all Phase 26 safety rules are inherited: argv-only, ``shell=False``, absolute
  paths, no whitespace in directive paths, PBS ``-v`` scalars only, fail closed on
  unknown scheduler states, 46-atom jobs default to one concurrent job.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import csv
import json
import os
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import phase28_scheduler as sched

PHASE = 28
_SELF_SCRIPTS = Path(__file__).resolve().parent
_SELF_BUNDLE = _SELF_SCRIPTS.parent
DEFAULT_BUNDLE = (_SELF_BUNDLE if (_SELF_BUNDLE / "job_manifest.csv").exists()
                  else Path(__file__).resolve().parents[2] /
                  "00_项目管理/Phase28_HPC_submission_bundle")
VALID_STATUS = {"READY", "WAIT_SMOKE_QC", "WAIT_FORCE_QC", "WAIT_SCREEN_QC",
                "WAIT_GEOMETRY", "WAIT_RUN", "RUNNING", "COMPLETED", "FAILED",
                "HELD"}
RUNTIME_DIRS = ("jobs", "runs", "qc")


class SubmitError(Exception):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def select_jobs(rows: list, groups: list, known=None) -> list:
    wanted = set(groups)
    known_groups = set(known) if known is not None else {r.get("job_group") for r in rows}
    unknown = wanted - known_groups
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


def _render(row: dict, *, bundle: Path, runner: Path, run_dir: Path,
            input_path: Path, scheduler: str) -> str:
    enriched = dict(row, phase_job=f"ph28_{row['job_id']}")
    if scheduler == "slurm":
        return sched.render_slurm_script(
            enriched, bundle=bundle, runner=runner, run_dir=run_dir,
            input_path=input_path)
    return sched.render_pbs_script(
        enriched, bundle=bundle, runner=runner, run_dir=run_dir,
        input_path=input_path)


def prepare_plan(bundle: Path, rows: list, *, scheduler: str,
                 script_dir: Path | None = None,
                 create_run_dirs: bool = False,
                 emit: bool = False) -> list:
    """Build the plan.  Files are written only when ``emit``/submit is set."""
    bundle = Path(bundle).resolve()
    if " " in str(bundle):
        raise SubmitError("bundle path contains a space; scheduler directive "
                          "paths cannot be quoted")
    runner = bundle / sched.RUNNER_REL
    if not runner.exists():
        raise SubmitError(f"runner missing from the bundle: {runner}")
    if emit and script_dir is None:
        raise SubmitError("emit requires an explicit script directory")
    if emit and Path(script_dir).resolve().is_relative_to(bundle):
        raise SubmitError("rendered dry-run scripts must live outside the "
                          "published bundle")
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
        allowed = []
        if row.get("input_wfn"):
            allowed = [Path(row["input_wfn"]).name]
        stale = [name for name in stale if name not in allowed]
        if stale:
            raise SubmitError(f"{row['job_id']}: refusing to reuse {stale}")
        script = _render(row, bundle=bundle, runner=runner, run_dir=run_dir,
                         input_path=input_path, scheduler=scheduler)
        problems = sched.script_self_check(
            script, bundle=bundle, runner=runner, input_path=input_path,
            run_dir=run_dir, require_run_dir=create_run_dirs)
        if problems:
            raise SubmitError(f"{row['job_id']}: generated script invalid: "
                              f"{problems}")
        suffix = ".slurm" if scheduler == "slurm" else ".pbs"
        name = f"{row['job_id']}{suffix}"
        plan_script = bundle / "jobs" / name
        emit_target = (Path(script_dir) / name) if emit else None
        digest = sched.sha256_text(script)
        if emit or create_run_dirs:
            target = emit_target if emit else plan_script
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(script, encoding="utf-8", newline="\n")
            try:
                os.chmod(target, 0o755)
            except OSError:
                pass
            if sched.sha256_file(target) != digest:
                raise SubmitError(f"{row['job_id']}: on-disk script SHA differs "
                                  "from the rendered plan")
        enriched = dict(row, phase_job=f"ph28_{row['job_id']}")
        argv = (sched.slurm_argv(plan_script) if scheduler == "slurm"
                else sched.pbs_argv(enriched, plan_script, run_dir))
        if create_run_dirs:
            run_dir.mkdir(parents=True, exist_ok=True)
        plan.append({"row": row, "argv": argv, "script": str(plan_script),
                     "script_sha256": digest, "run_dir": str(run_dir),
                     "input": str(input_path),
                     "rendered": str(emit_target) if emit_target else "",
                     "written": bool(emit or create_run_dirs)})
    return plan


def query_scheduler(scheduler: str, *, user: str | None = None,
                    run=subprocess.run) -> list:
    argv = sched.query_argv(scheduler, user=user)
    try:
        proc = run(argv, capture_output=True, text=True, timeout=60,
                   shell=False, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SubmitError(f"{argv[0]} unavailable: {exc}")
    if proc.returncode != 0:
        raise SubmitError(f"{argv[0]} failed with {proc.returncode}: "
                          f"{(proc.stderr or '').strip()}")
    return sched.states_from(proc.stdout, scheduler)


def query_accounting(scheduler: str, job_id: str, *, run=subprocess.run) -> dict:
    argv = sched.accounting_argv(scheduler, job_id)
    try:
        proc = run(argv, capture_output=True, text=True, timeout=60,
                   shell=False, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SubmitError(f"accounting query failed: {exc}")
    if proc.returncode != 0:
        raise SubmitError(f"accounting query failed with {proc.returncode}")
    if scheduler == "slurm":
        states = sched.parse_sacct(proc.stdout)
        if not states:
            raise SubmitError("accounting returned no record")
        classes = {s["class"] for s in states}
        if "COMPLETED" in classes:
            verdict = "COMPLETED"
        elif classes & {"FINISHED"}:
            verdict = "FINISHED"
        else:
            verdict = "UNKNOWN"
        return {"state": states[0]["state"], "class": verdict,
                "raw": "\n".join(s["raw"] for s in states)}
    parsed = sched.parse_qstat_accounting(proc.stdout)
    if not parsed["job_state"]:
        raise SubmitError("accounting returned no job_state")
    return {"state": parsed["job_state"], "class": parsed["class"],
            "raw": proc.stdout}


def observe_job(scheduler: str, job_id: str, *, run=subprocess.run) -> dict:
    """Decide submitted/accepted/visible/completed/accounting_verified."""
    jobs = query_scheduler(scheduler, run=run)
    unknown = sched.unknown_jobs(jobs)
    if unknown:
        raise SubmitError(f"unknown scheduler state(s): "
                          f"{[u.get('state') for u in unknown]}")
    base_id = job_id.split(".")[0].split("[")[0]
    for job in jobs:
        if job["id"].split(".")[0].split("[")[0] == base_id:
            return {"status": "VISIBLE", "state": job.get("state"),
                    "class": job.get("class")}
    accounting = query_accounting(scheduler, job_id, run=run)
    if accounting["class"] == "UNKNOWN":
        raise SubmitError(f"job {job_id} left the queue and accounting is "
                          f"UNKNOWN ({accounting['state']!r})")
    return {"status": "ACCOUNTING_VERIFIED", **accounting}


def wait_for_acceptance(scheduler: str, job_id: str, *, run=subprocess.run,
                        sleep=time.sleep, now=time.monotonic,
                        timeout: float = 300.0, interval: float = 5.0) -> dict:
    start = now()
    last = None
    while True:
        try:
            return observe_job(scheduler, job_id, run=run)
        except SubmitError as exc:
            last = exc
            if now() - start > timeout:
                raise SubmitError(f"job {job_id} could not be resolved within "
                                  f"{timeout:.0f}s: {last}")
            sleep(interval)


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
                raise SubmitError(f"{len(heavy)} x 46-atom jobs need {need_mb} MB "
                                  f"> {node_memory_gb * 1024:.0f} MB")
            limit = requested
    return limit, heavy


def _call(run, argv, *, timeout=120):
    try:
        return run(argv, capture_output=True, text=True, timeout=timeout,
                   shell=False, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SubmitError(f"scheduler call failed: {' '.join(argv)}: {exc}")


def submit_plan(plan: list, *, scheduler: str, maxc: int, poll_seconds: float,
                wait_timeout: float, visibility_timeout: float,
                user: str | None, run=subprocess.run, sleep=time.sleep,
                now=time.monotonic, journal: Path | None = None) -> dict:
    submitted = []
    start = now()
    for item in plan:
        while True:
            jobs = query_scheduler(scheduler, user=user, run=run)
            unknown = sched.unknown_jobs(jobs)
            if unknown:
                raise SubmitError(f"unknown scheduler state(s): "
                                  f"{[u.get('state') for u in unknown]}")
            if sched.active_count(jobs) < maxc:
                break
            if now() - start > wait_timeout:
                raise SubmitError("wait timeout reached while the queue is full")
            sleep(poll_seconds)
        proc = _call(run, item["argv"])
        if proc.returncode != 0:
            raise SubmitError(f"scheduler rejected {item['row']['job_id']}: "
                              f"{(proc.stderr or proc.stdout or '').strip()}")
        scheduler_id = sched.parse_job_id(scheduler, proc.stdout)
        observation = wait_for_acceptance(
            scheduler, scheduler_id, run=run, sleep=sleep, now=now,
            timeout=visibility_timeout)
        record = {"utc": utc_now(), "phase": PHASE,
                  "job_id": item["row"]["job_id"],
                  "job_group": item["row"]["job_group"],
                  "scheduler": scheduler, "scheduler_job_id": scheduler_id,
                  "script": item["script"],
                  "script_sha256": item["script_sha256"],
                  "argv": item["argv"], "observation": observation}
        submitted.append(record)
        if journal is not None:
            journal.parent.mkdir(parents=True, exist_ok=True)
            with journal.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=True) + "\n")
    return {"submitted": submitted}


def verify_bundle(bundle: Path) -> dict:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import phase28_verify_bundle as verify
    return verify.verify(bundle)


def check_fingerprint(bundle: Path, selected: list) -> dict:
    path = Path(bundle) / "target_build_fingerprint.json"
    if not path.exists():
        raise SubmitError(f"target build fingerprint missing: {path}")
    import phase28_evidence as evidence
    try:
        data = evidence.load(path, label="fingerprint")
    except evidence.EvidenceError as exc:
        raise SubmitError(str(exc))
    if data.get("status") != "FROZEN":
        raise SubmitError(f"fingerprint status {data.get('status')!r} is not FROZEN")
    if not any(r.get("job_group") == "smoke_test" for r in selected):
        target = data.get("target") or {}
        if not target.get("smoke_job_id"):
            raise SubmitError("fingerprint is not bound to a smoke job id")
    return data


def bundle_dry_run_clean(bundle: Path) -> list:
    """Present runtime dirs mean this bundle already ran; never trust it."""
    return [name for name in RUNTIME_DIRS if (Path(bundle) / name).exists()]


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
    ap.add_argument("--emit-plan", default=None,
                    help="write rendered scripts to this directory (must be "
                         "outside the bundle); never implies submission")
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)

    bundle = Path(args.bundle)
    if not bundle.is_absolute():
        bundle = (Path.cwd() / bundle).resolve()
    if not args.group:
        raise SystemExit("at least one --group is required")

    rows = load_manifest(bundle)
    bad = {r.get("job_id"): validate_row(r) for r in rows}
    bad = {k: v for k, v in bad.items() if v}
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
        dirty = bundle_dry_run_clean(bundle)
        if dirty:
            raise SystemExit(f"refusing to submit from a bundle that already "
                             f"contains runtime state: {dirty}")
        if any(r.get("job_group") != "smoke_test" for r in selected):
            try:
                check_fingerprint(bundle, selected)
            except SubmitError as exc:
                raise SystemExit(str(exc))

    if args.emit_plan and args.submit:
        raise SystemExit("--emit-plan is a dry-run option; it cannot be "
                         "combined with --submit")
    try:
        plan = prepare_plan(
            bundle, selected, scheduler=args.scheduler,
            script_dir=Path(args.emit_plan) if args.emit_plan else None,
            create_run_dirs=args.submit, emit=bool(args.emit_plan))
        if args.submit:
            query_scheduler(args.scheduler, user=args.user)
    except SubmitError as exc:
        raise SystemExit(str(exc))

    if not args.submit:
        for item in plan:
            print(f"[dry-run] script {item['script']} "
                  f"(sha256 {item['script_sha256']}, "
                  f"rendered={item['rendered'] or 'in-memory only'})")
            print(f"[dry-run] {' '.join(shlex.quote(a) for a in item['argv'])}")
        print(f"[dry-run] {len(plan)} job(s) would be submitted "
              f"(max_concurrent={limit}, heavy={len(heavy)}); "
              f"no scheduler was called and the bundle was not modified")
        if args.json:
            Path(args.json).write_text(json.dumps({
                "dry_run": True, "max_concurrent": limit,
                "bundle": str(bundle),
                "plan": [{"job_id": i["row"]["job_id"], "argv": i["argv"],
                          "script": i["script"],
                          "script_sha256": i["script_sha256"],
                          "written": i["written"]} for i in plan],
            }, indent=2) + "\n", encoding="utf-8")
        return 0

    journal = bundle / "jobs" / "submissions.jsonl"
    try:
        result = submit_plan(
            plan, scheduler=args.scheduler, maxc=limit,
            poll_seconds=args.poll_seconds, wait_timeout=args.wait_timeout,
            visibility_timeout=args.visibility_timeout, user=args.user,
            journal=journal)
    except SubmitError as exc:
        raise SystemExit(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=True))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2) + "\n",
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
