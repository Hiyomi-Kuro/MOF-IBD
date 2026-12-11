#!/usr/bin/env python
"""Phase 25 on-node preflight collector (self-contained, stdlib only).

Run this **inside the scheduler job** (the Phase 25 runner calls it before CP2K
starts).  It records what the compute node actually is:

* scheduler + job id + cluster identity + account/partition/queue,
* CP2K binary path/SHA/version/source revision/cp2kflags,
* the four CP2K data-file SHA-256 values,
* allocated CPUs/memory and OMP threads,
* the working directory and hostname.

It does not decide whether a job may run.  ``status`` is ``PASS`` only when the
record is *job-bound* (a real scheduler job id exists) and every build field is
present.  A login-node invocation produces ``UNBOUND``; Phase 25 never compares
login-node hostnames with compute-node hostnames.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PHASE = 25
SCHEMA = "phase25-preflight-v1"
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def self_sha() -> str:
    try:
        return sha256_file(Path(__file__).resolve())
    except OSError:
        return ""


def cluster_identity(environ: dict) -> str:
    explicit = (environ.get("PHASE25_CLUSTER_ID") or "").strip()
    if explicit:
        return explicit
    slurm = (environ.get("SLURM_CLUSTER_NAME") or "").strip()
    if slurm:
        return f"slurm:{slurm}"
    pbs = (environ.get("PBS_SERVER") or "").strip()
    if pbs:
        return f"pbs:{pbs}"
    pbs_host = (environ.get("PBS_O_HOST") or "").strip()
    if pbs_host:
        return f"pbs:{pbs_host}"
    return ""


def scheduler(environ: dict) -> str:
    if (environ.get("SLURM_JOB_ID") or "").strip():
        return "slurm"
    if (environ.get("PBS_JOBID") or "").strip():
        return "pbs"
    return ""


def job_id(environ: dict) -> str:
    return ((environ.get("SLURM_JOB_ID") or "").strip()
            or (environ.get("PBS_JOBID") or "").strip())


def _read_meminfo_mb() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return None


def _cgroup_limit_mb() -> int | None:
    for candidate in ("/sys/fs/cgroup/memory.max",
                      "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            raw = Path(candidate).read_text().strip()
        except OSError:
            continue
        if raw in ("max", ""):
            return None
        if raw.isdigit():
            value = int(raw)
            # cgroup v1 reports a huge sentinel when unlimited.
            if value < (1 << 50):
                return value // (1024 * 1024)
    return None


def _cp2k_version(binary: str) -> dict:
    info = {"version_output": []}
    command = [sys.executable, binary, "--version"] if binary.endswith(".py") \
        else [binary, "--version"]
    try:
        proc = subprocess.run(command, capture_output=True, text=True,
                              timeout=180, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"error": str(exc)}
    lines = (proc.stdout + proc.stderr).splitlines()
    info["version_output"] = lines[:8]
    for line in lines:
        low = line.lower()
        if "cp2k version" in low:
            info["cp2k_version"] = line.split()[-1]
        elif "source code revision" in low:
            info["source_revision"] = line.split()[-1]
        elif low.strip().startswith("cp2kflags"):
            info["cp2kflags"] = line.split(":", 1)[-1].strip()
    return info


def collect(*, binary: str | None = None, data_dir: str | None = None,
            environ: dict | None = None) -> dict:
    environ = dict(os.environ if environ is None else environ)
    binary = binary or environ.get("CP2K_BIN") or "cp2k.psmp"
    data_dir = data_dir if data_dir is not None else environ.get("CP2K_DATA_DIR", "")
    resolved = shutil.which(binary)
    if not resolved and Path(binary).exists():
        resolved = str(Path(binary).resolve())
    info = {
        "kind": "phase25_preflight",
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "collector_sha256": self_sha(),
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "workdir": os.getcwd(),
        "scheduler": scheduler(environ),
        "scheduler_job_id": job_id(environ),
        "job_name": (environ.get("SLURM_JOB_NAME")
                     or environ.get("PBS_JOBNAME") or ""),
        "cluster_identity": cluster_identity(environ),
        "account": (environ.get("SLURM_JOB_ACCOUNT")
                    or environ.get("PBS_ACCOUNT") or ""),
        "partition": (environ.get("SLURM_JOB_PARTITION")
                      or environ.get("SLURM_PARTITION") or ""),
        "queue": environ.get("PBS_QUEUE", ""),
        "allocated_cpus": (environ.get("SLURM_CPUS_ON_NODE")
                           or environ.get("SLURM_CPUS_PER_TASK")
                           or environ.get("NCPUS") or ""),
        "allocated_memory": (environ.get("SLURM_MEM_PER_NODE")
                             or environ.get("PBS_MEM") or ""),
        "omp_threads": environ.get("OMP_NUM_THREADS", ""),
        "cpu_count": os.cpu_count(),
        "physical_memory_mb": _read_meminfo_mb(),
        "cgroup_memory_limit_mb": _cgroup_limit_mb(),
        "binary_path": resolved or "",
        "data_dir": data_dir,
        "data_files": {},
        "reasons": [],
    }
    if not resolved:
        info["reasons"].append("CP2K_BINARY_NOT_FOUND")
    else:
        info["binary_sha256"] = sha256_file(Path(resolved))
        info.update(_cp2k_version(resolved))
        if not info.get("cp2k_version"):
            info["reasons"].append("CP2K_VERSION_NOT_PARSED")
        if not info.get("source_revision"):
            info["reasons"].append("CP2K_SOURCE_REVISION_NOT_PARSED")
    for name in DATA_FILES:
        candidate = Path(data_dir) / name if data_dir else Path(name)
        if candidate.exists():
            info["data_files"][name] = sha256_file(candidate)
        else:
            info["data_files"][name] = ""
            info["reasons"].append(f"DATA_FILE_MISSING:{name}")
    if not info["scheduler"]:
        info["reasons"].append("NO_SCHEDULER_JOB")
    if not info["cluster_identity"]:
        info["reasons"].append("CLUSTER_IDENTITY_MISSING")
    if not info["scheduler_job_id"]:
        info["reasons"].append("SCHEDULER_JOB_ID_MISSING")
    info["job_bound"] = bool(info["scheduler"] and info["scheduler_job_id"])
    if not info["job_bound"]:
        info["trust"] = "UNBOUND_LOGIN_NODE"
        info["status"] = "UNBOUND"
        info["scope"] = "LOGIN_NODE"
    elif info["reasons"]:
        info["trust"] = "SCHEDULER_RECORDED"
        info["status"] = "TARGET_BUILD_UNVERIFIED"
        info["scope"] = "TARGET_CLUSTER"
    else:
        info["trust"] = "SCHEDULER_RECORDED"
        info["status"] = "PASS"
        info["scope"] = "TARGET_CLUSTER"
    info["evidence_level"] = ("SCHEDULER_JOB_BOUND_BUILD_RECORD"
                              if info["job_bound"] else "UNBOUND_LOCAL_RECORD")
    return info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--binary", default=None)
    ap.add_argument("--data-dir", default=None)
    args = ap.parse_args(argv)
    info = collect(binary=args.binary, data_dir=args.data_dir)
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(json.dumps({"status": info["status"], "scope": info["scope"],
                      "job_bound": info["job_bound"],
                      "reasons": info["reasons"], "out": str(dest)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
