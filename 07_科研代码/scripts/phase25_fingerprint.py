#!/usr/bin/env python
"""Phase 25 target-build fingerprint helpers.

Phase 24 compared the *login-node hostname* recorded in ``preflight.json`` with
the *compute-node hostname* recorded by the run.  On Slurm and PBS those are
routinely different machines, so a perfectly valid target run was rejected (and
a login-node preflight could be mistaken for on-node evidence).

Phase 25 replaces hostname equality with a **build fingerprint**:

* cluster identity (scheduler name + cluster/server name),
* CP2K version / source revision / cp2kflags,
* CP2K binary SHA-256,
* the four CP2K data files' SHA-256.

Two nodes may have different hostnames; they must share the fingerprint.  The
local build is recorded separately as a reference and is *never* required to
match the target.  A fingerprint is only usable while its ``status`` is
``FROZEN`` and it is bound to a completed smoke job.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

PHASE = 25
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")
REQUIRED_TARGET_FIELDS = ("cluster_identity", "scheduler", "cp2k_version",
                          "source_revision", "binary_sha256", "data_files")
DATA_KEY = {name: f"data_{name.replace('.', '_')}_sha256" for name in DATA_FILES}
# Short aliases used by ``preflight.json``.
PREFlight_DATA_KEY = DATA_KEY


class FingerprintError(Exception):
    """Caller error; never a scientific verdict."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _env_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def cluster_identity(environ: dict) -> str:
    """Stable cluster name, deliberately independent of the node hostname."""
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


def scheduler_from_env(environ: dict) -> str:
    if (environ.get("SLURM_JOB_ID") or "").strip():
        return "slurm"
    if (environ.get("PBS_JOBID") or "").strip():
        return "pbs"
    return ""


def scheduler_job_id(environ: dict) -> str:
    return ((environ.get("SLURM_JOB_ID") or "").strip()
            or (environ.get("PBS_JOBID") or "").strip())


def resources_cluster_identity(resources: dict) -> str:
    """Cluster identity written by the Phase 25 runner (never the hostname)."""
    value = (resources.get("cluster_identity") or "").strip()
    if value:
        return value
    scheduler = (resources.get("scheduler") or "").strip()
    # Old/hand-written records may only carry the scheduler; that is not an
    # identity and must be rejected rather than silently accepted.
    return "" if scheduler in ("", "none", "UNKNOWN") else ""


def target_block(preflight: dict, resources: dict) -> dict:
    """Build the ``target`` block from an on-node preflight + run record."""
    data_files = preflight.get("data_files") or {}
    return {
        "cluster_identity": preflight.get("cluster_identity", ""),
        "scheduler": preflight.get("scheduler", ""),
        "partition": preflight.get("partition") or preflight.get("queue") or "",
        "account": preflight.get("account", ""),
        "cp2k_version": preflight.get("cp2k_version", ""),
        "source_revision": preflight.get("source_revision", ""),
        "cp2kflags": preflight.get("cp2kflags", ""),
        "binary_path": preflight.get("binary_path", ""),
        "binary_sha256": preflight.get("binary_sha256", ""),
        "data_dir": preflight.get("data_dir", ""),
        "data_files": {name: data_files.get(name, "") for name in DATA_FILES},
        "smoke_job_id": str(resources.get("job_id") or ""),
        "smoke_preflight_job_id": str(preflight.get("scheduler_job_id") or ""),
        "preflight_sha256": preflight.get("_sha256", ""),
    }


def build(preflight: dict, resources: dict, *, smoke_qc_sha256: str = "",
          local_reference: dict | None = None, status: str | None = None) -> dict:
    target = target_block(preflight, resources)
    problems = fingerprint_problems({"target": target})
    status = status or ("FROZEN" if not problems else "INCOMPLETE")
    return {
        "kind": "phase25_target_build_fingerprint",
        "phase": PHASE,
        "schema_version": "phase25-fingerprint-v1",
        "generated_utc": utc_now(),
        "status": status,
        "problems": problems,
        "target": target,
        "smoke_qc_sha256": smoke_qc_sha256,
        "local_reference": local_reference or {},
        "note": ("Hostnames are deliberately excluded. Two compute nodes with "
                 "different hostnames may share this fingerprint; a different "
                 "binary/data fingerprint may not."),
    }


def fingerprint_problems(fingerprint: dict) -> list:
    problems = []
    target = fingerprint.get("target") or {}
    for key in REQUIRED_TARGET_FIELDS:
        value = target.get(key)
        if value in (None, "", {}):
            problems.append(f"TARGET_FIELD_MISSING:{key}")
    data = target.get("data_files") or {}
    for name in DATA_FILES:
        if not data.get(name):
            problems.append(f"TARGET_DATA_SHA_MISSING:{name}")
    if target.get("scheduler") not in ("slurm", "pbs"):
        problems.append(f"TARGET_SCHEDULER={target.get('scheduler')!r}")
    if not target.get("smoke_job_id"):
        problems.append("SMOKE_JOB_ID_MISSING")
    if target.get("smoke_preflight_job_id") and \
            target.get("smoke_job_id") != target.get("smoke_preflight_job_id"):
        problems.append("PREFLIGHT_NOT_BOUND_TO_SMOKE_JOB")
    return problems


def load(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        raise FingerprintError(f"target build fingerprint missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def matches(fingerprint: dict, resources: dict) -> dict:
    """Compare one run record against the frozen target fingerprint."""
    problems = []
    if (fingerprint or {}).get("status") != "FROZEN":
        problems.append(f"FINGERPRINT_STATUS={(fingerprint or {}).get('status')}")
    problems.extend(fingerprint_problems(fingerprint))
    target = (fingerprint or {}).get("target") or {}
    if not resources_cluster_identity(resources):
        problems.append("RUN_CLUSTER_IDENTITY_MISSING")
    elif target.get("cluster_identity") != resources_cluster_identity(resources):
        problems.append("CLUSTER_IDENTITY_MISMATCH")
    for env_key, res_key in (("cp2k_version", "cp2k_version"),
                             ("source_revision", "cp2k_source_revision"),
                             ("binary_sha256", "binary_sha256")):
        expected = (target or {}).get(env_key, "")
        actual = (resources or {}).get(res_key, "")
        if not actual:
            problems.append(f"RUN_{res_key.upper()}_MISSING")
        elif expected != actual:
            label = "BINARY_SHA_MISMATCH" if res_key == "binary_sha256" \
                else f"{res_key.upper()}_MISMATCH"
            problems.append(label)
    target_data = (target or {}).get("data_files") or {}
    for name in DATA_FILES:
        actual = (resources or {}).get(DATA_KEY[name], "")
        if not actual:
            problems.append(f"RUN_DATA_SHA_MISSING:{name}")
        elif target_data.get(name) != actual:
            problems.append(f"DATA_SHA_MISMATCH:{name}")
    # A differing hostname is explicitly *not* a problem.
    hostname_note = ("HOSTNAME_DIFFERS_ALLOWED"
                     if (resources or {}).get("hostname") and
                     target.get("smoke_hostname") and
                     resources.get("hostname") != target.get("smoke_hostname")
                     else "")
    return {"matches": not problems, "problems": problems,
            "hostname_note": hostname_note,
            "cluster_identity": target.get("cluster_identity", ""),
            "binary_sha256": target.get("binary_sha256", "")}


def write(fingerprint: dict, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(fingerprint, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return path
