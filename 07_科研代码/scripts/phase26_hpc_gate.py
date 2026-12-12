#!/usr/bin/env python
"""Phase 26 smoke QC: the only gate allowed to freeze a fingerprint.

A smoke record passes only when the run and its on-node preflight belong to the
same scheduler job, share the same CP2K binary/version/revision and the four
data SHAs, the 6-atom force table is complete, the SCF converged, the program
ended and the scheduler accounting SHA verifies.

The QC does not require an existing fingerprint (it is what creates one), but
it does require a job-bound preflight and a verified accounting record.  A
login-node preflight can never reach ``TARGET_CLUSTER``.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase24_upa_geometry as p24geo
import phase26_fingerprint as fp
import phase26_project_artifacts as artifacts
import phase26_resources as res
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
KIND = "phase26_smoke_qc"
SCHEMA = "phase26-smoke-qc-v1"


class GateError(Exception):
    pass


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_preflight(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        return {"ok": False, "problems": ["PREFLIGHT_MISSING"], "data": {},
                "sha256": "", "path": rel(path)}
    try:
        data = evidence_json.load(path, label="preflight")
    except evidence_json.EvidenceError as exc:
        return {"ok": False, "problems": [str(exc)], "data": {},
                "sha256": "", "path": rel(path)}
    problems = []
    if data.get("kind") != "phase26_preflight":
        problems.append(f"PREFLIGHT_KIND={data.get('kind')!r}")
    if data.get("status") != "PASS":
        problems.append(f"PREFLIGHT_STATUS={data.get('status')!r}")
    if not data.get("job_bound"):
        problems.append("PREFLIGHT_NOT_JOB_BOUND")
    if data.get("scheduler") not in ("slurm", "pbs"):
        problems.append(f"PREFLIGHT_SCHEDULER={data.get('scheduler')!r}")
    for key in ("scheduler_job_id", "cluster_identity", "cp2k_version",
                "source_revision", "binary_sha256", "data_files"):
        if data.get(key) in (None, "", {}):
            problems.append(f"PREFLIGHT_FIELD_MISSING:{key}")
    for name in fp.DATA_FILES:
        if not (data.get("data_files") or {}).get(name):
            problems.append(f"PREFLIGHT_DATA_SHA_MISSING:{name}")
    return {"ok": not problems, "problems": problems, "data": data,
            "sha256": sha(path), "path": rel(path)}


def build(input_path: Path, *, job_id: str, preflight_path: Path) -> dict:
    input_path = Path(input_path)
    run_dir = input_path.parent
    paths = artifacts.resolve(run_dir, input_path)
    problems = []
    preflight = _load_preflight(Path(preflight_path))
    problems.extend(preflight["problems"])
    resources = res.validate(Path(paths["resources"]), run_dir=run_dir)
    problems.extend(resources["problems"])
    fields = resources.get("fields") or {}
    output = Path(paths["output"])
    if not output.exists():
        return {"kind": KIND, "phase": PHASE, "schema_version": SCHEMA,
                "generated_utc": utc_now(), "job_id": job_id, "status": "FAIL",
                "reasons": problems + ["OUTPUT_MISSING"], "scope": "UNVERIFIED"}
    text = output.read_text(encoding="utf-8", errors="replace")
    case = base.check_case(input_path, output, role="candidate")
    problems.extend(case["failures"])
    force = case.get("force") or {}
    scf = p24geo.scf_state(text)
    if force.get("n_atoms") != 6:
        problems.append(f"SMOKE_ATOMS={force.get('n_atoms')}")
    if not force.get("complete"):
        problems.append("SMOKE_FORCE_TABLE_INCOMPLETE")
    if not scf["scf_positive_evidence"]:
        problems.append("SMOKE_SCF_NO_POSITIVE_EVIDENCE")
    if "PROGRAM ENDED" not in text:
        problems.append("SMOKE_PROGRAM_DID_NOT_END")
    exit_code = None
    if Path(paths["exit_code"]).exists():
        try:
            exit_code = int(Path(paths["exit_code"]).read_text(
                encoding="utf-8").strip())
        except ValueError:
            exit_code = None
    if exit_code != 0:
        problems.append(f"SMOKE_EXIT_CODE={exit_code}")

    data = preflight["data"]
    if data:
        if data.get("scheduler_job_id") != fields.get("job_id"):
            problems.append("PREFLIGHT_JOB_ID_MISMATCH")
        if data.get("cluster_identity") != fields.get("cluster_identity"):
            problems.append("PREFLIGHT_CLUSTER_IDENTITY_MISMATCH")
        if data.get("binary_sha256") != fields.get("binary_sha256"):
            problems.append("PREFLIGHT_BINARY_SHA_MISMATCH")
        if data.get("cp2k_version") != fields.get("cp2k_version"):
            problems.append("PREFLIGHT_VERSION_MISMATCH")
        if data.get("source_revision") != fields.get("cp2k_source_revision"):
            problems.append("PREFLIGHT_REVISION_MISMATCH")
        for name in fp.DATA_FILES:
            if (data.get("data_files") or {}).get(name) != \
                    fields.get(fp.DATA_KEY[name]):
                problems.append(f"PREFLIGHT_DATA_SHA_MISMATCH:{name}")
    if not preflight["sha256"] or fields.get("preflight_sha256") != preflight["sha256"]:
        problems.append("RUN_PREFLIGHT_SHA_NOT_RECORDED")
    if fields.get("input_sha256") != sha(input_path):
        problems.append("RESOURCE_INPUT_SHA_MISMATCH")
    if fields.get("output_sha256") != sha(output):
        problems.append("RESOURCE_OUTPUT_SHA_MISMATCH")
    accounting = resources.get("accounting") or {}
    if not accounting.get("verified"):
        problems.append("SCHEDULER_ACCOUNTING_NOT_VERIFIED")
    if fields.get("scheduler") not in ("slurm", "pbs") or not fields.get("job_id"):
        problems.append("SCHEDULER_JOB_NOT_BOUND")

    scope = "TARGET_CLUSTER" if not problems else "UNVERIFIED"
    payload = {
        "kind": KIND,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "job_id": job_id,
        "status": "PASS" if not problems else "FAIL",
        "reasons": list(dict.fromkeys(problems)),
        "scope": scope,
        "scheduler": fields.get("scheduler", ""),
        "scheduler_job_id": fields.get("job_id", ""),
        "cluster_identity": fields.get("cluster_identity", ""),
        "hostname": fields.get("hostname", ""),
        "preflight": preflight["path"],
        "preflight_sha256": preflight["sha256"],
        "preflight_job_id": data.get("scheduler_job_id", ""),
        "input": rel(input_path), "input_sha256": sha(input_path),
        "output": rel(output), "output_sha256": sha(output),
        "output_path": rel(output),
        "resources": rel(Path(paths["resources"])),
        "resources_sha256": sha(Path(paths["resources"])),
        "exit_code": rel(Path(paths["exit_code"])),
        "exit_code_value": exit_code,
        "n_atoms": force.get("n_atoms"),
        "force_table_complete": bool(force.get("complete")),
        "program_ended": "PROGRAM ENDED" in text,
        "scf": scf,
        "cp2k_version": fields.get("cp2k_version", ""),
        "source_revision": fields.get("cp2k_source_revision", ""),
        "binary_sha256": fields.get("binary_sha256", ""),
        "data_fingerprint": {name: fields.get(fp.DATA_KEY[name], "")
                             for name in fp.DATA_FILES},
        "scheduler_accounting": accounting,
        "wall_seconds": fields.get("wall_seconds", ""),
        "peak_rss_mb": fields.get("peak_rss_mb", ""),
        "peak_rss_source": fields.get("peak_rss_source", ""),
        "allocated_cpus": fields.get("allocated_cpus", ""),
        "allocated_memory": fields.get("allocated_memory", ""),
    }
    return payload


def validate(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        return {"ok": False, "reasons": ["SMOKE_QC_MISSING"]}
    try:
        data = evidence_json.load(path, label="smoke_qc")
    except evidence_json.EvidenceError as exc:
        return {"ok": False, "reasons": [str(exc)]}
    reasons = []
    if data.get("kind") != KIND:
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("schema_version") != SCHEMA:
        reasons.append(f"WRONG_SCHEMA:{data.get('schema_version')}")
    if data.get("status") != "PASS":
        reasons.append(f"STATUS={data.get('status')}")
    if data.get("scope") != "TARGET_CLUSTER":
        reasons.append(f"SCOPE={data.get('scope')}")
    if not data.get("input") or not data.get("preflight"):
        return {"ok": False, "reasons": reasons + ["PATHS_MISSING"]}
    fresh = build(ROOT / data["input"], job_id=data.get("job_id", ""),
                  preflight_path=ROOT / data["preflight"])
    for key in ("input_sha256", "output_sha256", "resources_sha256",
                "preflight_sha256", "status", "scope"):
        if data.get(key) != fresh.get(key):
            reasons.append(f"{key.upper()}_CHANGED")
    if not (fresh.get("scheduler_accounting") or {}).get("verified"):
        reasons.append("SCHEDULER_ACCOUNTING_NOT_VERIFIED")
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "payload": fresh}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("smoke-qc")
    p.add_argument("--input", required=True)
    p.add_argument("--job-id", required=True)
    p.add_argument("--preflight", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--qc", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "validate":
        verdict = validate(Path(args.qc))
        print(json.dumps({"ok": verdict["ok"], "reasons": verdict["reasons"]},
                         indent=2))
        return 0 if verdict["ok"] else 1
    payload = build(Path(args.input), job_id=args.job_id,
                    preflight_path=Path(args.preflight))
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                    encoding="utf-8")
    print(json.dumps({"status": payload["status"], "scope": payload["scope"],
                      "reasons": payload["reasons"]}, indent=2))
    return 0 if payload["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
