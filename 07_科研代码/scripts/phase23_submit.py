#!/usr/bin/env python
"""Phase 23 HPC submitter: manifest values, READY only, dry-run by default.

The Phase 22 shell submitter hard-coded ``8`` CPUs, ``64G`` and ``48:00:00``
while the manifest carried its own resource columns; ``awk -F,`` was used to
slice the CSV.  Phase 23 reads the manifest with :mod:`csv`, validates every
resource field, and passes **the manifest values** to the scheduler.  A manifest
that says ``omp_threads=8`` can no longer be submitted with 16.

Safety rules:

* no argument, or no ``--submit``: print the exact commands, call nothing;
* ``--submit`` additionally requires ``preflight.json`` and a passing
  ``phase23_verify_bundle`` result;
* only rows with ``status == READY`` are eligible;
* an existing ``.out`` for the job aborts the whole plan (no overwrite);
* ``--max-concurrent`` must be a positive integer and defaults to 1.

This file is canonical in ``07_科研代码/scripts/`` and is copied verbatim into
the bundle by ``phase23_hpc_bundle.py`` so the cluster uses the tested code.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# When this file is copied into ``<bundle>/scripts/`` it must find its own
# bundle, not the project directory of the machine that built it.
_SELF_BUNDLE = Path(__file__).resolve().parent.parent
DEFAULT_BUNDLE = (_SELF_BUNDLE if (_SELF_BUNDLE / "job_manifest.csv").exists()
                  else ROOT / "00_项目管理/Phase23_HPC_submission_bundle")

MEM_RE = re.compile(r"^\d+[MG]$")
WALL_RE = re.compile(r"^\d{1,3}:\d{2}:\d{2}$")
GROUP_RE = re.compile(r"^[A-Za-z0-9_]+$")


class SubmitError(Exception):
    pass


def load_manifest(bundle: Path) -> list:
    path = Path(bundle) / "job_manifest.csv"
    if not path.exists():
        raise SubmitError(f"manifest missing: {path}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def validate_row(row: dict) -> list:
    problems = []
    if not row.get("job_id"):
        problems.append("JOB_ID_MISSING")
    if not GROUP_RE.match(row.get("job_group", "")):
        problems.append(f"JOB_GROUP_INVALID:{row.get('job_group')}")
    if not row.get("input", "").endswith(".inp"):
        problems.append(f"INPUT_NOT_INP:{row.get('input')}")
    if not re.match(r"^[0-9a-f]{64}$", row.get("input_sha256", "")):
        problems.append("INPUT_SHA_INVALID")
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
    if row.get("status") not in {
            "READY", "WAIT_SMOKE_QC", "WAIT_FORCE_QC", "WAIT_SCREEN_QC",
            "WAIT_GEOMETRY", "WAIT_METHOD_VALIDATION", "HELD"}:
        problems.append(f"STATUS_INVALID:{row.get('status')}")
    return problems


def select_rows(rows: list, groups: list, known_groups=None) -> list:
    wanted = set(groups)
    known = set(known_groups) if known_groups is not None else {
        r.get("job_group") for r in rows}
    unknown = wanted - known
    if unknown:
        raise SubmitError(f"unknown group(s): {sorted(unknown)}")
    return [r for r in rows if r.get("job_group") in wanted and r.get("status") == "READY"]


def render_command(row: dict, scheduler: str, bundle: Path, runner: Path) -> str:
    inp = (Path(bundle) / row["input"]).as_posix()
    name = f"phase23_{row['job_id']}"
    if scheduler == "slurm":
        return (f"sbatch --job-name={name} --nodes=1 --ntasks=1 "
                f"--cpus-per-task={row['omp_threads']} --mem={row['mem_request']} "
                f"--time={row['max_walltime']} --output=phase23_%x_%j.log "
                f"--export=ALL --wrap=\"bash {runner.as_posix()} {row['job_id']} "
                f"{inp} {row['input_sha256']} {row['omp_threads']}\"")
    if scheduler == "pbs":
        return (f"qsub -N {name} -l nodes=1:ppn={row['omp_threads']} "
                f"-l mem={row['mem_request']} -l walltime={row['max_walltime']} "
                f"-v PHASE23_JOB_ID={row['job_id']},PHASE23_INPUT={inp},"
                f"PHASE23_SHA={row['input_sha256']},PHASE23_OMP={row['omp_threads']},"
                f"PHASE23_RUNNER={runner.as_posix()} "
                f"{(Path(bundle) / 'scripts' / 'submit_one_pbs.pbs').as_posix()}")
    raise SubmitError(f"unknown scheduler {scheduler!r}")


def plan(bundle: Path, groups: list, *, scheduler: str = "slurm",
         runner: Path | None = None, submit: bool = False) -> dict:
    bundle = Path(bundle)
    rows = load_manifest(bundle)
    problems = {r.get("job_id"): validate_row(r) for r in rows}
    bad = {k: v for k, v in problems.items() if v}
    if bad:
        raise SubmitError(f"invalid manifest rows: {bad}")
    known = None
    groups_path = bundle / "groups.csv"
    if groups_path.exists():
        with groups_path.open(encoding="utf-8-sig", newline="") as fh:
            known = [r["job_group"] for r in csv.DictReader(fh)]
    selected = select_rows(rows, groups, known)
    runner = runner or (bundle / "scripts" / "run_phase23_one.sh")
    existing = [r["job_id"] for r in selected
                if (bundle / r["input"]).with_suffix(".out").exists()]
    if existing:
        raise SubmitError(f"refusing to overwrite existing output for {existing}")
    commands = [render_command(r, scheduler, bundle, runner) for r in selected]
    return {"jobs": selected, "commands": commands, "submit": submit,
            "scheduler": scheduler, "groups": groups}


def run_command(command: str) -> int:
    completed = subprocess.run(command, shell=True)
    return int(completed.returncode)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bundle", default=str(DEFAULT_BUNDLE))
    ap.add_argument("--group", action="append", default=[])
    ap.add_argument("--scheduler", choices=("slurm", "pbs"), default="slurm")
    ap.add_argument("--max-concurrent", default="1")
    ap.add_argument("--submit", action="store_true")
    args = ap.parse_args(argv)

    bundle = Path(args.bundle)
    if not bundle.is_absolute():
        bundle = Path.cwd() / bundle
    if not args.group:
        raise SystemExit("at least one --group is required")
    try:
        maxc = int(args.max_concurrent)
    except ValueError:
        raise SystemExit("--max-concurrent must be an integer")
    if maxc <= 0:
        raise SystemExit("--max-concurrent must be a positive integer")

    if args.submit:
        preflight = bundle / "preflight.json"
        if not preflight.exists():
            raise SystemExit("run preflight_phase23.sh first (preflight.json missing)")
        pf = json.loads(preflight.read_text(encoding="utf-8"))
        if pf.get("status") not in ("PASS", "TARGET_BUILD_UNVERIFIED"):
            raise SystemExit(f"preflight status {pf.get('status')!r} does not allow submission")
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import phase23_verify_bundle as verify
        result = verify.verify(bundle)
        if not result["ok"]:
            raise SystemExit(f"bundle verification failed: {result['problems']}")

    try:
        result = plan(bundle, args.group, scheduler=args.scheduler, submit=args.submit)
    except SubmitError as exc:
        raise SystemExit(str(exc))

    if not result["jobs"]:
        print(f"no READY jobs in requested group(s): {args.group}")
        return 0
    if not args.submit:
        for cmd in result["commands"]:
            print(f"[dry-run] {cmd}")
        print(f"[dry-run] {len(result['commands'])} job(s) would be submitted "
              f"(max_concurrent={maxc}); no scheduler was called")
        return 0

    running = 0
    for job, cmd in zip(result["jobs"], result["commands"]):
        while running >= maxc:
            print(f"waiting: {running} job(s) running (max {maxc}); "
                  "the scheduler queue is not polled by this script")
            break
        print(f"[submit] {cmd}")
        code = run_command(cmd)
        if code != 0:
            raise SystemExit(f"scheduler rejected {job['job_id']} with exit {code}")
        running += 1
    print(f"[submit] {len(result['commands'])} job(s) submitted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
