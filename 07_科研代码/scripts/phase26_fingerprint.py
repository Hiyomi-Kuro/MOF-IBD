#!/usr/bin/env python
"""Phase 26 target-build fingerprint (frozen only from a real smoke QC).

Phase 25 shipped a fingerprint template and a submitter that looked for it in a
different directory; a missing fingerprint could also be omitted from some
validation paths, which silently downgraded the evidence level.

Phase 26 makes the fingerprint:

* authoritative at exactly one path inside the bundle,
  ``Phase26_HPC_submission_bundle/target_build_fingerprint.json``;
* creatable **only** by :func:`freeze_from_smoke`, which reopens the smoke
  input, output, resources, exit code, preflight and scheduler accounting and
  recomputes every SHA;
* mandatory for every 46-atom QC (force run, screen, WFN restart, geometry).

Hostnames are still excluded: two compute nodes may differ.  The CP2K binary
and data SHAs may not.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase26_project_artifacts as artifacts
import phase26_resources as res
import phase28_evidence as evidence

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
SCHEMA = "phase26-fingerprint-v2"
KIND = "phase26_target_build_fingerprint"
DATA_FILES = res.DATA_FILES
DATA_KEY = res.DATA_KEY
REQUIRED_TARGET_FIELDS = ("cluster_identity", "scheduler", "cp2k_version",
                          "source_revision", "binary_sha256", "data_files")
SMOKE_REQUIRED = ("kind", "status", "job_id", "input", "output", "resources",
                  "exit_code", "input_sha256", "output_sha256",
                  "resources_sha256", "output_path", "n_atoms")


class FingerprintError(Exception):
    pass


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cluster_identity(environ: dict) -> str:
    explicit = (environ.get("PHASE26_CLUSTER_ID") or "").strip()
    if explicit:
        return explicit
    slurm = (environ.get("SLURM_CLUSTER_NAME") or "").strip()
    if slurm:
        return f"slurm:{slurm}"
    for key in ("PBS_SERVER", "PBS_O_HOST"):
        pbs = (environ.get(key) or "").strip()
        if pbs:
            return f"pbs:{pbs}"
    return ""


def scheduler_from_env(environ: dict) -> str:
    if (environ.get("SLURM_JOB_ID") or "").strip():
        return "slurm"
    if (environ.get("PBS_JOBID") or "").strip():
        return "pbs"
    return ""


def job_id_from_env(environ: dict) -> str:
    return ((environ.get("SLURM_JOB_ID") or "").strip()
            or (environ.get("PBS_JOBID") or "").strip())


def target_block(preflight: dict, resources: dict) -> dict:
    data_files = preflight.get("data_files") or {}
    return {
        "cluster_identity": preflight.get("cluster_identity", ""),
        "scheduler": preflight.get("scheduler", ""),
        "partition": preflight.get("partition", ""),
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
        "smoke_hostname": resources.get("hostname", ""),
    }


def fingerprint_problems(fingerprint: dict) -> list:
    problems = []
    target = (fingerprint or {}).get("target") or {}
    for key in REQUIRED_TARGET_FIELDS:
        if target.get(key) in (None, "", {}):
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
            target["smoke_job_id"] != target["smoke_preflight_job_id"]:
        problems.append("PREFLIGHT_NOT_BOUND_TO_SMOKE_JOB")
    return problems


def build(preflight: dict, resources: dict, *, smoke_qc_sha256: str = "",
          status: str | None = None, local_reference: dict | None = None) -> dict:
    target = target_block(preflight, resources)
    problems = fingerprint_problems({"target": target})
    payload = {
        "kind": KIND,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "status": status or ("FROZEN" if not problems else "INCOMPLETE"),
        "problems": problems,
        "target": target,
        "smoke_qc_sha256": smoke_qc_sha256,
        "local_reference": local_reference or {},
        "note": ("Frozen only from a PASS on-node smoke QC. Hostnames are "
                 "excluded; the binary and data SHAs are mandatory."),
    }
    return payload


def template() -> dict:
    return {
        "kind": KIND,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "status": "PENDING_TARGET_BUILD",
        "problems": ["NO_TARGET_CLUSTER_HPC_AVAILABLE"],
        "target": {},
        "smoke_qc_sha256": "",
        "local_reference": {
            "note": ("No target allocation is available. Freeze this file only "
                     "with phase26_fingerprint.py freeze on a PASS smoke QC."),
        },
        "note": "Do not hand-edit. A hand-written FROZEN file is rejected.",
    }


def freeze_from_smoke(smoke_qc_path: Path, preflight_path: Path,
                      resources_path: Path, out: Path) -> dict:
    """Reopen every smoke artefact and freeze the fingerprint."""
    smoke_qc_path = Path(smoke_qc_path)
    if not smoke_qc_path.exists():
        raise FingerprintError(f"smoke QC missing: {smoke_qc_path}")
    try:
        smoke = evidence.load(smoke_qc_path, label="smoke_qc")
    except evidence.EvidenceError as exc:
        raise FingerprintError(str(exc))
    if smoke.get("kind") != "phase26_smoke_qc":
        raise FingerprintError(f"wrong smoke QC kind: {smoke.get('kind')!r}")
    if smoke.get("status") != "PASS":
        raise FingerprintError("smoke QC is not a PASS")
    if smoke.get("scope") != "TARGET_CLUSTER":
        raise FingerprintError(f"smoke QC scope is {smoke.get('scope')!r}")
    for key in SMOKE_REQUIRED:
        if smoke.get(key) in (None, "", {}):
            raise FingerprintError(f"smoke QC field missing: {key}")

    # Reopen the smoke artefacts and recompute every SHA.
    run_dir = Path(smoke["output"]).parent
    paths = artifacts.resolve(run_dir, Path(smoke["input"]))
    for key, sha_key in (("input", "input_sha256"),
                         ("output", "output_sha256"),
                         ("resources", "resources_sha256")):
        path = Path(smoke[key])
        if Path(paths[key]).resolve() != path.resolve():
            raise FingerprintError(f"smoke {key} is not the artefact the runner "
                                   f"would have produced")
        if not path.exists():
            raise FingerprintError(f"smoke {key} missing")
        if sha(path) != smoke[sha_key]:
            raise FingerprintError(f"smoke {key} SHA changed")
    exit_code = Path(smoke["exit_code"])
    if not exit_code.exists():
        raise FingerprintError("smoke exit code missing")
    if int(exit_code.read_text(encoding="utf-8").strip()) != 0:
        raise FingerprintError("smoke exit code is not zero")

    try:
        preflight = evidence.load(preflight_path, label="preflight")
    except evidence.EvidenceError as exc:
        raise FingerprintError(str(exc))
    if preflight.get("kind") != "phase26_preflight":
        raise FingerprintError("wrong preflight kind")
    if preflight.get("status") != "PASS" or not preflight.get("job_bound"):
        raise FingerprintError("preflight is not a PASS bound to a scheduler job")
    for key in ("scheduler", "scheduler_job_id", "cluster_identity",
                "cp2k_version", "source_revision", "binary_sha256", "data_files"):
        if preflight.get(key) in (None, "", {}):
            raise FingerprintError(f"preflight field missing: {key}")

    resources = res.validate(Path(resources_path), run_dir=run_dir)
    if not resources["ok"]:
        raise FingerprintError("resources invalid: " + "; ".join(resources["problems"]))
    fields = resources["fields"]
    if fields.get("job_id") != str(preflight.get("scheduler_job_id")):
        raise FingerprintError("preflight and resources belong to different jobs")
    smoke_scheduler_id = smoke.get("scheduler_job_id") or smoke.get("job_id")
    if smoke_scheduler_id not in (None, "", fields.get("job_id")):
        raise FingerprintError("smoke QC scheduler job id differs from the "
                               "resources job id")
    if fields.get("input_sha256") != smoke["input_sha256"]:
        raise FingerprintError("resources input SHA differs from the smoke QC")
    if fields.get("output_sha256") != smoke["output_sha256"]:
        raise FingerprintError("resources output SHA differs from the smoke QC")
    if fields.get("cp2k_version") != preflight.get("cp2k_version"):
        raise FingerprintError("preflight/resources version differ")
    if fields.get("cp2k_source_revision") != preflight.get("source_revision"):
        raise FingerprintError("preflight/resources revision differ")
    if fields.get("binary_sha256") != preflight.get("binary_sha256"):
        raise FingerprintError("preflight/resources binary SHA differ")
    if fields.get("cluster_identity") != preflight.get("cluster_identity"):
        raise FingerprintError("preflight/resources cluster identity differ")
    for name in DATA_FILES:
        if fields.get(DATA_KEY[name]) != (preflight.get("data_files") or {}).get(name):
            raise FingerprintError(f"preflight/resources data SHA differ: {name}")
    if not (resources.get("accounting") or {}).get("verified"):
        raise FingerprintError("scheduler accounting was not verified")

    # The smoke output itself must still show a completed, converged job.
    case = base.check_case(Path(smoke["input"]), Path(smoke["output"]),
                           role="candidate")
    if case["failures"]:
        raise FingerprintError("smoke output invalid: " + "; ".join(case["failures"]))
    if (case.get("force") or {}).get("n_atoms") != 6:
        raise FingerprintError("smoke is not the 6-atom probe")

    preflight = dict(preflight)
    preflight["_sha256"] = sha(Path(preflight_path))
    payload = build(preflight, fields, smoke_qc_sha256=sha(smoke_qc_path),
                    status="FROZEN")
    if payload["problems"]:
        raise FingerprintError("fingerprint incomplete: "
                               + "; ".join(payload["problems"]))
    return write(payload, out)


def load(path: Path, *, require_frozen: bool = True) -> dict:
    path = Path(path)
    if not path.exists():
        raise FingerprintError(f"target build fingerprint missing: {path}")
    try:
        data = evidence.load(path, label="fingerprint")
    except evidence.EvidenceError as exc:
        raise FingerprintError(str(exc))
    if data.get("kind") != KIND:
        raise FingerprintError(f"wrong fingerprint kind: {data.get('kind')!r}")
    if data.get("schema_version") != SCHEMA:
        raise FingerprintError(f"wrong fingerprint schema: {data.get('schema_version')!r}")
    if require_frozen and data.get("status") != "FROZEN":
        raise FingerprintError(f"fingerprint status {data.get('status')!r} is not FROZEN")
    return data


def matches(fingerprint: dict, resources: dict) -> dict:
    problems = []
    if (fingerprint or {}).get("status") != "FROZEN":
        problems.append(f"FINGERPRINT_STATUS={(fingerprint or {}).get('status')}")
    problems.extend(fingerprint_problems(fingerprint))
    target = (fingerprint or {}).get("target") or {}
    run_identity = (resources or {}).get("cluster_identity", "")
    if not run_identity:
        problems.append("RUN_CLUSTER_IDENTITY_MISSING")
    elif target.get("cluster_identity") != run_identity:
        problems.append("CLUSTER_IDENTITY_MISMATCH")
    for env_key, res_key in (("cp2k_version", "cp2k_version"),
                             ("source_revision", "cp2k_source_revision"),
                             ("binary_sha256", "binary_sha256")):
        expected = target.get(env_key, "")
        actual = (resources or {}).get(res_key, "")
        if not actual:
            problems.append(f"RUN_{res_key.upper()}_MISSING")
        elif expected != actual:
            problems.append("BINARY_SHA_MISMATCH" if res_key == "binary_sha256"
                            else f"{res_key.upper()}_MISMATCH")
    data = target.get("data_files") or {}
    for name in DATA_FILES:
        actual = (resources or {}).get(DATA_KEY[name], "")
        if not actual:
            problems.append(f"RUN_DATA_SHA_MISSING:{name}")
        elif data.get(name) != actual:
            problems.append(f"DATA_SHA_MISMATCH:{name}")
    hostname_note = ("HOSTNAME_DIFFERS_ALLOWED"
                     if (resources or {}).get("hostname")
                     and target.get("smoke_hostname")
                     and resources["hostname"] != target["smoke_hostname"]
                     else "")
    return {"matches": not problems, "problems": problems,
            "hostname_note": hostname_note,
            "cluster_identity": target.get("cluster_identity", ""),
            "binary_sha256": target.get("binary_sha256", "")}


def flat(fingerprint: dict) -> dict:
    target = (fingerprint or {}).get("target") or {}
    return {"binary_sha256": target.get("binary_sha256", ""),
            "cp2k_version": target.get("cp2k_version", ""),
            "source_revision": target.get("source_revision", ""),
            "cluster_identity": target.get("cluster_identity", ""),
            **{name: (target.get("data_files") or {}).get(name, "")
               for name in DATA_FILES}}


def write(payload: dict, path: Path) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)
    return payload


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("template")
    p.add_argument("--out", required=True)
    p = sub.add_parser("freeze")
    p.add_argument("--smoke-qc", required=True)
    p.add_argument("--preflight", required=True)
    p.add_argument("--resources", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("show")
    p.add_argument("--path", required=True)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "template":
            write(template(), Path(args.out))
            print(json.dumps({"status": "PENDING_TARGET_BUILD"}, indent=2))
            return 0
        if args.cmd == "show":
            payload = load(Path(args.path), require_frozen=False)
            print(json.dumps(payload, indent=2, ensure_ascii=True))
            return 0
        payload = freeze_from_smoke(Path(args.smoke_qc), Path(args.preflight),
                                    Path(args.resources), Path(args.out))
    except (FingerprintError, base.CompareError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=True))
        return 1
    print(json.dumps({"status": payload["status"],
                      "smoke_job_id": payload["target"]["smoke_job_id"],
                      "binary_sha256": payload["target"]["binary_sha256"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
