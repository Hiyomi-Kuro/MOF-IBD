#!/usr/bin/env python
"""Phase 26 on-node preflight (fail closed, job bound).

The Phase 25 runner called the preflight collector with ``|| true`` and then ran
CP2K anyway.  A missing cluster identity, job id, binary SHA or data file could
therefore appear only after the fact, inside a run that had already produced a
"scientific" output.

Phase 26 preflight is a hard gate:

* it is executed **inside** the scheduler job (never on a login node);
* it must resolve the scheduler, the scheduler job id, the cluster identity, the
  CP2K binary/version/revision, the four data files, the allocation and the
  thread count;
* any missing field returns ``status=FAIL`` and a non-zero exit code, and the
  runner refuses to start CP2K;
* the record is written atomically and is later hashed by the runner.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PHASE = 28
SCHEMA = "phase26-preflight-v1"
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")
VERSION_RE = re.compile(r"CP2K version\s+(\S+)")
REVISION_RE = re.compile(r"Source code revision\s+(\S+)")
FLAGS_RE = re.compile(r"CP2KFLAGS=(.*)")


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def scheduler(environ: dict) -> str:
    if (environ.get("SLURM_JOB_ID") or "").strip():
        return "slurm"
    if (environ.get("PBS_JOBID") or "").strip():
        return "pbs"
    return ""


def job_id(environ: dict, sched: str) -> str:
    return ((environ.get("SLURM_JOB_ID") or "").strip() if sched == "slurm"
            else (environ.get("PBS_JOBID") or "").strip())


def cluster_identity(environ: dict, sched: str) -> str:
    explicit = (environ.get("PHASE28_CLUSTER_ID")
                or environ.get("PHASE26_CLUSTER_ID") or "").strip()
    if explicit:
        return explicit
    if sched == "slurm":
        name = (environ.get("SLURM_CLUSTER_NAME") or "").strip()
        return f"slurm:{name}" if name else ""
    if sched == "pbs":
        for key in ("PBS_SERVER", "PBS_O_HOST"):
            name = (environ.get(key) or "").strip()
            if name:
                return f"pbs:{name}"
    return ""


def _first(environ: dict, keys, default="") -> str:
    for key in keys:
        value = (environ.get(key) or "").strip()
        if value:
            return value
    return default


def resolve_binary(environ: dict) -> str:
    candidate = _first(environ, ("CP2K_BIN", "PHASE28_CP2K_BIN",
                                 "PHASE26_CP2K_BIN"))
    if candidate:
        path = Path(candidate)
        if path.exists():
            return str(path.resolve())
        found = shutil.which(candidate)
        return str(Path(found).resolve()) if found else ""
    for name in ("cp2k.psmp", "cp2k.popt", "cp2k.ssmp", "cp2k.sopt", "cp2k"):
        found = shutil.which(name)
        if found:
            return str(Path(found).resolve())
    return ""


def binary_metadata(binary: str, run=subprocess.run) -> dict:
    out = {"cp2k_version": "", "source_revision": "", "cp2kflags": ""}
    if not binary:
        return out
    try:
        proc = run([binary, "--version"], capture_output=True, text=True,
                   timeout=120, shell=False, check=False)
    except (OSError, subprocess.SubprocessError):
        return out
    text = (proc.stdout or "") + "\n" + (proc.stderr or "")
    match = VERSION_RE.search(text)
    if match:
        out["cp2k_version"] = match.group(1)
    match = REVISION_RE.search(text)
    if match:
        out["source_revision"] = match.group(1)
    for line in text.splitlines():
        match = FLAGS_RE.search(line)
        if match:
            out["cp2kflags"] = match.group(1).strip()
            break
    return out


def collect(environ: dict | None = None, *, workdir: Path | None = None,
            run=None) -> dict:
    environ = dict(os.environ if environ is None else environ)
    runner = run or subprocess.run
    sched = scheduler(environ)
    job = job_id(environ, sched)
    identity = cluster_identity(environ, sched)
    reasons = []
    if not sched:
        reasons.append("SCHEDULER_NOT_DETECTED")
    if not job:
        reasons.append("SCHEDULER_JOB_ID_MISSING")
    if not identity:
        reasons.append("CLUSTER_IDENTITY_MISSING")

    binary = resolve_binary(environ)
    if not binary:
        reasons.append("CP2K_BINARY_NOT_FOUND")
    meta = binary_metadata(binary, runner)
    for key in ("cp2k_version", "source_revision"):
        if not meta[key]:
            reasons.append(f"{key.upper()}_MISSING")
    binary_sha = sha_file(Path(binary)) if binary else ""

    data_dir = _first(environ, ("CP2K_DATA_DIR", "PHASE28_CP2K_DATA_DIR",
                                "PHASE26_CP2K_DATA_DIR"))
    data_files = {}
    for name in DATA_FILES:
        path = Path(data_dir) / name if data_dir else None
        if path is None or not path.exists():
            reasons.append(f"DATA_FILE_MISSING:{name}")
            data_files[name] = ""
        else:
            data_files[name] = sha_file(path)

    threads = _first(environ, ("OMP_NUM_THREADS", "PHASE28_OMP_THREADS",
                               "PHASE26_OMP_THREADS"))
    try:
        threads_int = int(threads)
        if threads_int <= 0:
            raise ValueError
    except ValueError:
        reasons.append("OMP_NUM_THREADS_INVALID")

    cpus = _first(environ, ("SLURM_CPUS_PER_TASK", "NCPUS",
                            "PHASE28_ALLOCATED_CPUS",
                            "PHASE26_ALLOCATED_CPUS"))
    try:
        if int(cpus) <= 0:
            raise ValueError
    except ValueError:
        reasons.append("ALLOCATED_CPUS_MISSING")

    memory = _first(environ, ("SLURM_MEM_PER_NODE",
                              "PHASE28_ALLOCATED_MEMORY",
                              "PHASE26_ALLOCATED_MEMORY"))
    if not memory:
        reasons.append("ALLOCATED_MEMORY_MISSING")
    walltime = _first(environ, ("SLURM_JOB_TIME_LIMIT",
                               "PHASE28_WALLTIME", "PHASE26_WALLTIME"))
    if not walltime:
        reasons.append("WALLTIME_MISSING")
    account = _first(environ, ("SLURM_JOB_ACCOUNT", "PBS_ACCOUNT",
                               "PHASE28_ACCOUNT", "PHASE26_ACCOUNT"))
    if not account:
        reasons.append("ALLOCATION_ACCOUNT_MISSING")
    partition = _first(environ, ("SLURM_JOB_PARTITION", "PBS_QUEUE",
                                 "PHASE28_PARTITION",
                                 "PHASE26_PARTITION"))

    workdir = Path(workdir) if workdir else Path.cwd()
    if not workdir.exists() or not workdir.is_dir():
        reasons.append("WORKDIR_MISSING")
    elif not os.access(workdir, os.W_OK):
        reasons.append("WORKDIR_NOT_WRITABLE")

    payload = {
        "kind": "phase26_preflight",
        "bundle_phase": 28,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "hostname": socket.gethostname(),
        "workdir": str(workdir),
        "scheduler": sched,
        "scheduler_job_id": job,
        "cluster_identity": identity,
        "account": account,
        "partition": partition,
        "allocated_cpus": cpus,
        "allocated_memory": memory,
        "walltime": walltime,
        "omp_threads": threads,
        "cpu_count": os.cpu_count(),
        "binary_path": binary,
        "binary_sha256": binary_sha,
        **meta,
        "data_dir": data_dir,
        "data_files": data_files,
        "job_bound": bool(sched and job and identity),
        "trust": "SCHEDULER_JOB_BOUND" if (sched and job and identity)
        else "UNBOUND_LOCAL_RECORD",
        "status": "PASS" if not reasons else "FAIL",
        "scope": "TARGET_CLUSTER" if not reasons else "UNVERIFIED",
        "reasons": list(dict.fromkeys(reasons)),
        "evidence_level": ("SCHEDULER_JOB_BOUND_BUILD_RECORD" if not reasons
                           else "INCOMPLETE_PREFLIGHT"),
    }
    payload["collector_sha256"] = sha_file(Path(__file__).resolve())
    return payload


def write(payload: dict, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--workdir", default=None)
    args = ap.parse_args(argv)
    payload = collect(workdir=Path(args.workdir) if args.workdir else None)
    write(payload, Path(args.out))
    print(json.dumps({"status": payload["status"], "scope": payload["scope"],
                      "job_bound": payload["job_bound"],
                      "reasons": payload["reasons"]}, indent=2,
                     ensure_ascii=True))
    return 0 if payload["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
