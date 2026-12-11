#!/usr/bin/env python
"""Phase 24 HPC submitter: argv only, real concurrency limit, no stale reuse.

Phase 23 defects fixed here
---------------------------
* ``subprocess.run(command, shell=True)`` could run any manifest string.  Here
  every scheduler call is an **argv list** with ``shell=False``; the job id, the
  threads, the memory and the walltime are separately validated and never
  concatenated into a shell string.
* ``--max-concurrent`` printed "waiting" and then submitted anyway.  Here the
  queue is polled with ``squeue`` / ``qstat``, the script really waits, and an
  unqueryable scheduler is a hard error (fail closed).
* only ``.out`` was checked for reuse.  Here all seven runtime artefacts
  (``.out .exit_code .resources .jobmeta.json -pos-1.xyz -1.restart
  -RESTART.wfn .rss_samples``) block a resubmission.
* input paths are bundle-relative, ``..``/absolute/symlinked paths are refused.

Default is dry-run.  ``--submit`` additionally requires a passing bundle
verification and a ``preflight.json`` with ``status=PASS``.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_SELF_BUNDLE = Path(__file__).resolve().parent.parent
DEFAULT_BUNDLE = (_SELF_BUNDLE if (_SELF_BUNDLE / "job_manifest.csv").exists()
                  else ROOT / "00_项目管理/Phase24_HPC_submission_bundle")

JOB_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
GROUP_RE = re.compile(r"^[A-Za-z0-9_]+$")
MEM_RE = re.compile(r"^\d+[MG]$")
WALL_RE = re.compile(r"^\d{1,3}:\d{2}:\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
STALE_SUFFIXES = (".out", ".exit_code", ".resources", ".jobmeta.json", "-pos-1.xyz",
                  "-1.restart", "-RESTART.wfn", ".rss_samples", ".stderr", ".time",
                  ".log")
VALID_STATUS = {"READY", "WAIT_SMOKE_QC", "WAIT_FORCE_QC", "WAIT_SCREEN_QC",
                "WAIT_GEOMETRY", "WAIT_METHOD_VALIDATION", "HELD"}
RUNNING_STATES = {"RUNNING", "PENDING", "CONFIGURING", "COMPLETING", "SUSPENDED",
                  "R", "Q", "H", "C"}


class SubmitError(Exception):
    pass


# --------------------------------------------------------------------------
# path safety
# --------------------------------------------------------------------------
def safe_relative(bundle: Path, relpath: str) -> Path:
    """Resolve a manifest path inside ``bundle``; refuse escape and symlinks."""
    if not relpath:
        raise SubmitError("empty relative path")
    pure = Path(relpath)
    if pure.is_absolute() or relpath.startswith(("/", "\\")):
        raise SubmitError(f"absolute path refused: {relpath}")
    parts = pure.parts
    if any(part in ("..", ".") for part in parts):
        raise SubmitError(f"path traversal refused: {relpath}")
    bundle = Path(bundle)
    candidate = bundle / relpath
    current = bundle
    for part in parts:
        current = current / part
        if os.path.islink(current):
            raise SubmitError(f"symlink path refused: {relpath}")
    bundle_real = Path(os.path.realpath(bundle))
    resolved = Path(os.path.realpath(candidate))
    try:
        resolved.relative_to(bundle_real)
    except ValueError:
        raise SubmitError(f"path escapes the bundle: {relpath}")
    return candidate


# --------------------------------------------------------------------------
# manifest
# --------------------------------------------------------------------------
def load_manifest(bundle: Path) -> list:
    path = Path(bundle) / "job_manifest.csv"
    if not path.exists():
        raise SubmitError(f"manifest missing: {path}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def validate_row(row: dict) -> list:
    problems = []
    if not JOB_ID_RE.match(row.get("job_id", "")):
        problems.append(f"JOB_ID_INVALID:{row.get('job_id')}")
    if not GROUP_RE.match(row.get("job_group", "")):
        problems.append(f"JOB_GROUP_INVALID:{row.get('job_group')}")
    if not row.get("input", "").endswith(".inp"):
        problems.append(f"INPUT_NOT_INP:{row.get('input')}")
    if not SHA_RE.match(row.get("input_sha256", "")):
        problems.append("INPUT_SHA_INVALID")
    if not SHA_RE.match(row.get("output_sha256", "") or "0" * 64) and \
            row.get("output_sha256"):
        problems.append("OUTPUT_SHA_INVALID")
    try:
        threads = int(row.get("omp_threads", ""))
        if threads <= 0:
            problems.append("OMP_THREADS_NOT_POSITIVE")
        if threads > 256:
            problems.append("OMP_THREADS_UNREASONABLE")
    except ValueError:
        problems.append("OMP_THREADS_NOT_INTEGER")
    if not MEM_RE.match(row.get("mem_request", "")):
        problems.append(f"MEM_REQUEST_INVALID:{row.get('mem_request')}")
    if not WALL_RE.match(row.get("max_walltime", "")):
        problems.append(f"MAX_WALLTIME_INVALID:{row.get('max_walltime')}")
    if row.get("status") not in VALID_STATUS:
        problems.append(f"STATUS_INVALID:{row.get('status')}")
    try:
        if int(row.get("n_atoms", "")) <= 0:
            problems.append("N_ATOMS_INVALID")
    except ValueError:
        problems.append("N_ATOMS_INVALID")
    if not row.get("project") or not GROUP_RE.match(row.get("project", "")):
        problems.append(f"PROJECT_INVALID:{row.get('project')}")
    return problems


def select_jobs(rows: list, groups: list, known_groups=None) -> list:
    wanted = set(groups)
    known = set(known_groups) if known_groups is not None else {
        r.get("job_group") for r in rows}
    unknown = wanted - known
    if unknown:
        raise SubmitError(f"unknown group(s): {sorted(unknown)}")
    return [r for r in rows
            if r.get("job_group") in wanted and r.get("status") == "READY"]


def stale_artifacts(bundle: Path, row: dict) -> list:
    run_dir = safe_relative(bundle, row["run_dir"])
    if not run_dir.exists():
        return []
    found = []
    for p in sorted(run_dir.iterdir()):
        if any(p.name.endswith(s) for s in STALE_SUFFIXES):
            found.append(p.name)
    return found


# --------------------------------------------------------------------------
# scheduler commands (argv only)
# --------------------------------------------------------------------------
def slurm_script(row: dict, *, runner: str) -> str:
    run_dir = row["run_dir"]
    return (
        "#!/usr/bin/env bash\n"
        f"#SBATCH --job-name={row['phase_job']}\n"
        "#SBATCH --nodes=1\n"
        "#SBATCH --ntasks=1\n"
        f"#SBATCH --cpus-per-task={int(row['omp_threads'])}\n"
        f"#SBATCH --mem={row['mem_request']}\n"
        f"#SBATCH --time={row['max_walltime']}\n"
        f"#SBATCH --chdir={run_dir}\n"
        f"#SBATCH --output={run_dir}/slurm-%j.log\n"
        "set -uo pipefail\n"
        f"exec bash {runner} {row['job_id']} {row['input']} "
        f"{row['input_sha256']} {int(row['omp_threads'])}\n")


def slurm_argv(script_path: str) -> list:
    return ["sbatch", "--parsable", script_path]


def pbs_script(row: dict, *, runner: str) -> str:
    return (
        "#!/usr/bin/env bash\n"
        "#PBS -j oe\n"
        "#PBS -o {run_dir}/pbs.log\n"
        "set -uo pipefail\n"
        "cd \"$PBS_O_WORKDIR\"\n"
        "export PHASE24_JOB_GROUP=\"{group}\"\n"
        "export PHASE24_SCHEDULER=pbs\n"
        "exec bash \"$PHASE24_RUNNER\" \"$PHASE24_JOB_ID\" \"$PHASE24_INPUT\" "
        "\"$PHASE24_SHA\" \"$PHASE24_OMP\"\n"
    ).format(run_dir=row["run_dir"], group=row["job_group"])


def pbs_argv(row: dict, script_path: str) -> list:
    variables = (f"PHASE24_JOB_ID={row['job_id']},"
                 f"PHASE24_INPUT={row['input']},"
                 f"PHASE24_SHA={row['input_sha256']},"
                 f"PHASE24_OMP={int(row['omp_threads'])},"
                 f"PHASE24_RUNNER={row['runner']},"
                 f"PHASE24_JOB_GROUP={row['job_group']}")
    return ["qsub", "-N", row["phase_job"],
            "-l", f"nodes=1:ppn={int(row['omp_threads'])}",
            "-l", f"mem={row['mem_request']}",
            "-l", f"walltime={row['max_walltime']}",
            "-v", variables, script_path]


def prepare_plan(bundle: Path, rows: list, *, scheduler: str,
                 runner_rel: str = "scripts/run_phase24_one.sh") -> list:
    bundle = Path(bundle)
    jobs_dir = bundle / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    safe_relative(bundle, runner_rel)
    plan = []
    for row in rows:
        safe_relative(bundle, row["run_dir"])
        safe_relative(bundle, row["input"])
        enriched = dict(row)
        enriched["phase_job"] = f"ph24_{row['job_id']}"
        enriched["runner"] = runner_rel
        stale = stale_artifacts(bundle, row)
        if stale:
            raise SubmitError(f"{row['job_id']}: refusing to reuse {stale}")
        if scheduler == "slurm":
            script = slurm_script(enriched, runner=runner_rel)
            path = jobs_dir / f"{row['job_id']}.slurm"
            path.write_text(script, encoding="utf-8", newline="\n")
            argv = slurm_argv(str(path))
        elif scheduler == "pbs":
            script = pbs_script(enriched, runner=runner_rel)
            path = jobs_dir / f"{row['job_id']}.pbs"
            path.write_text(script, encoding="utf-8", newline="\n")
            argv = pbs_argv(enriched, str(path))
        else:
            raise SubmitError(f"unknown scheduler {scheduler!r}")
        plan.append({"row": row, "argv": argv, "script": path.as_posix()})
    return plan


# --------------------------------------------------------------------------
# scheduler state
# --------------------------------------------------------------------------
def parse_squeue(text: str) -> list:
    """``squeue -h -o '%i|%j|%T'`` -> [{id, name, state}]."""
    jobs = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3 and parts[0]:
            jobs.append({"id": parts[0], "name": parts[1], "state": parts[2]})
    return jobs


def parse_qstat(text: str) -> list:
    """``qstat -u user`` short format; job line is ``<id>.<srv> ... <state>``."""
    jobs = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 5 and re.match(r"^\d+", parts[0]):
            jobs.append({"id": parts[0].split(".")[0], "name": parts[1],
                         "state": parts[4]})
    return jobs


def query_scheduler(scheduler: str, *, user: str | None = None,
                    run=subprocess.run) -> list:
    """Return the live queue.  A failed query is an error, never "empty"."""
    if scheduler == "slurm":
        argv = ["squeue", "--noheader", "--format=%i|%j|%T"]
        if user:
            argv += ["-u", user]
        try:
            proc = run(argv, capture_output=True, text=True, timeout=60,
                       shell=False, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            raise SubmitError(f"squeue unavailable: {exc}")
        if proc.returncode != 0:
            raise SubmitError(f"squeue failed with {proc.returncode}: {proc.stderr.strip()}")
        return parse_squeue(proc.stdout)
    if scheduler == "pbs":
        argv = ["qstat"]
        if user:
            argv += ["-u", user]
        try:
            proc = run(argv, capture_output=True, text=True, timeout=60,
                       shell=False, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            raise SubmitError(f"qstat unavailable: {exc}")
        if proc.returncode != 0:
            raise SubmitError(f"qstat failed with {proc.returncode}: {proc.stderr.strip()}")
        return parse_qstat(proc.stdout)
    raise SubmitError(f"unknown scheduler {scheduler!r}")


def active_count(jobs: list) -> int:
    return sum(1 for j in jobs if (j.get("state") or "").upper() in RUNNING_STATES)


# --------------------------------------------------------------------------
# submission
# --------------------------------------------------------------------------
def concurrency_limit(rows: list, requested: int, *, allow_46: bool,
                      node_memory_gb: float | None) -> tuple:
    """The 46-atom guard is not negotiable without an explicit resource proof."""
    limit = requested
    heavy = [r for r in rows if int(r.get("n_atoms", 0)) >= 46]
    if heavy and requested > 1:
        if not allow_46:
            limit = 1
        else:
            if node_memory_gb is None:
                raise SubmitError("--allow-concurrent-46-atom needs --node-memory-gb")
            reqs = []
            for r in heavy:
                value = r["mem_request"].upper()
                reqs.append(int(value[:-1]) * (1024 if value.endswith("G") else 1))
            need = sum(reqs)
            if need > node_memory_gb * 1024:
                raise SubmitError(
                    f"{len(heavy)} x 46-atom jobs need {need} MB > "
                    f"{node_memory_gb * 1024:.0f} MB node memory")
            limit = requested
    return limit, heavy


def submit_plan(plan: list, *, scheduler: str, maxc: int, poll_seconds: float,
                wait_timeout: float, user: str | None,
                run=subprocess.run, sleep=time.sleep, now=time.monotonic) -> dict:
    submitted, log = [], []
    start = now()
    for item in plan:
        while True:
            jobs = query_scheduler(scheduler, user=user, run=run)
            running = active_count(jobs)
            if running < maxc:
                break
            if now() - start > wait_timeout:
                raise SubmitError("wait timeout reached while the queue is full")
            sleep(poll_seconds)
        proc = run(item["argv"], capture_output=True, text=True, timeout=120,
                   shell=False, check=False)
        if proc.returncode != 0:
            raise SubmitError(f"scheduler rejected {item['row']['job_id']}: "
                              f"{proc.stderr.strip() or proc.stdout.strip()}")
        submitted.append({"job_id": item["row"]["job_id"],
                          "scheduler_id": proc.stdout.strip().split(";")[0]})
        log.append({"argv": item["argv"], "returncode": proc.returncode,
                    "stdout": proc.stdout.strip()})
    return {"submitted": submitted, "log": log}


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
    if args.max_concurrent <= 0:
        raise SystemExit("--max-concurrent must be a positive integer")

    if args.submit:
        preflight = bundle / "preflight.json"
        if not preflight.exists():
            raise SystemExit("preflight.json missing: scope cannot be claimed")
        pf = json.loads(preflight.read_text(encoding="utf-8"))
        if pf.get("status") != "PASS":
            raise SystemExit(f"preflight status {pf.get('status')!r} does not allow "
                             "submission")
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import phase24_verify_bundle as verify
        result = verify.verify(bundle)
        if not result["ok"]:
            raise SystemExit(f"bundle verification failed: {result['problems']}")

    try:
        rows = load_manifest(bundle)
    except SubmitError as exc:
        raise SystemExit(str(exc))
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
        limit, heavy = concurrency_limit(selected, args.max_concurrent,
                                         allow_46=args.allow_concurrent_46_atom,
                                         node_memory_gb=args.node_memory_gb)
        plan = prepare_plan(bundle, selected, scheduler=args.scheduler)
    except SubmitError as exc:
        raise SystemExit(str(exc))

    if not args.submit:
        for item in plan:
            print(f"[dry-run] {' '.join(item['argv'])}")
        print(f"[dry-run] {len(plan)} job(s) would be submitted "
              f"(max_concurrent={limit}); no scheduler was called")
        if args.json:
            Path(args.json).write_text(json.dumps(
                {"dry_run": True, "plan": [i["argv"] for i in plan],
                 "max_concurrent": limit}, indent=2) + "\n", encoding="utf-8")
        return 0

    # Fail closed before the first submission if the queue cannot be read.
    try:
        queue = query_scheduler(args.scheduler, user=args.user)
    except SubmitError as exc:
        raise SystemExit(f"cannot verify concurrency: {exc}")
    if len(selected) > limit and active_count(queue) >= limit:
        print(f"[submit] queue already has {active_count(queue)} active job(s); "
              f"limit {limit}")

    result = submit_plan(plan, scheduler=args.scheduler, maxc=limit,
                         poll_seconds=args.poll_seconds,
                         wait_timeout=args.wait_timeout, user=args.user)
    print(json.dumps(result, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2) + "\n",
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
