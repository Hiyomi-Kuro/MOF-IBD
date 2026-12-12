#!/usr/bin/env python
"""Phase 26 single force-run QC (independent 250 Ry and 300 Ry gates).

Phase 25 had no per-run QC: the cutoff comparison consumed outputs directly and
the promotion step only looked at ``status == "PASS"``.  A malformed 250 Ry run
could therefore be "compared" and a stored ``evaluation.pass`` could be trusted.

One run is valid only when **all** of these are re-derived from raw files:

* manifest input SHA, PROJECT, cutoff and REL_CUTOFF;
* 46 atoms, charge 0, multiplicity 1, RUN_TYPE ENERGY_FORCE, ``&FORCES ON``;
* exit 0, ``PROGRAM ENDED``, no abort, positive SCF convergence;
* a complete CP2K force table for every atom;
* a valid Phase 26 resource record with a scheduler job id and verified
  accounting SHA;
* the frozen target build fingerprint.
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
KIND = "phase26_force_run_qc"
SCHEMA = "phase26-force-run-qc-v1"
UPA_ATOMS = 46
ALLOWED_CUTOFFS = (250.0, 300.0, 350.0, 400.0)
METRICS_KEYS = ("n_atoms", "complete", "n_components", "max_norm")


class ForceQcError(Exception):
    pass


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def qc_run(input_path: Path, *, job_id: str, fingerprint_path: Path,
           expected_cutoff: float | None = None,
           manifest_input_sha: str | None = None,
           scheduler_job_id: str | None = None) -> dict:
    input_path = Path(input_path)
    run_dir = input_path.parent
    reasons = []
    payload = {
        "kind": KIND,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "job_id": job_id,
        "status": "FAIL",
        "cutoff_Ry": None,
        "reasons": reasons,
    }
    try:
        paths = artifacts.resolve(run_dir, input_path)
    except artifacts.ProjectError as exc:
        return {**payload, "reasons": [str(exc)]}
    payload.update({
        "project": paths["project"],
        "input": rel(Path(paths["input"])), "input_sha256": sha(Path(paths["input"])),
        "output": rel(Path(paths["output"])),
        "resources": rel(Path(paths["resources"])),
        "trajectory": rel(Path(paths["trajectory"])),
        "wfn": rel(Path(paths["wfn"])),
        "restart": rel(Path(paths["restart"])),
        "exit_code_path": rel(Path(paths["exit_code"])),
    })
    if manifest_input_sha and payload["input_sha256"] != manifest_input_sha:
        reasons.append("INPUT_SHA_DIFFERS_FROM_MANIFEST")
    if not Path(paths["output"]).exists():
        reasons.append("OUTPUT_MISSING")
        return payload
    payload["output_sha256"] = sha(Path(paths["output"]))
    summary = base.read_input(Path(paths["input"]))
    payload["cutoff_Ry"] = summary["cutoff_Ry"]
    payload["rel_cutoff_Ry"] = summary["rel_cutoff_Ry"]
    payload["n_atoms"] = summary["n_atoms"]
    payload["charge"] = summary["charge"]
    payload["multiplicity"] = summary["multiplicity"]
    if summary["n_atoms"] != UPA_ATOMS:
        reasons.append(f"ATOMS={summary['n_atoms']}")
    if summary["charge"] != "0":
        reasons.append(f"CHARGE={summary['charge']}")
    if summary["multiplicity"] != "1":
        reasons.append(f"MULTIPLICITY={summary['multiplicity']}")
    if str(summary.get("run_type", "")).upper() != "ENERGY_FORCE":
        reasons.append(f"RUN_TYPE={summary.get('run_type')}")
    if not summary.get("forces_print"):
        reasons.append("FORCES_PRINT_MISSING")
    if summary["cutoff_Ry"] not in ALLOWED_CUTOFFS:
        reasons.append(f"CUTOFF={summary['cutoff_Ry']}")
    if expected_cutoff is not None and summary["cutoff_Ry"] != expected_cutoff:
        reasons.append(f"CUTOFF_DIFFERS_FROM_EXPECTED:{summary['cutoff_Ry']}")
    if summary["rel_cutoff_Ry"] is None:
        reasons.append("REL_CUTOFF_NOT_UNIQUE")

    case = base.check_case(Path(paths["input"]), Path(paths["output"]),
                           role="candidate")
    reasons.extend(case["failures"])
    force = case.get("force") or {}
    payload["force"] = {key: force.get(key) for key in METRICS_KEYS}
    payload["force_table_complete"] = bool(force.get("complete"))
    if force.get("n_atoms") != UPA_ATOMS:
        reasons.append(f"FORCE_TABLE_ATOMS={force.get('n_atoms')}")
    if not force.get("complete"):
        reasons.append("FORCE_TABLE_INCOMPLETE")

    text = Path(paths["output"]).read_text(encoding="utf-8", errors="replace")
    scf = p24geo.scf_state(text)
    payload["scf"] = scf
    payload["program_ended"] = "PROGRAM ENDED" in text
    payload["aborted"] = any(t in text for t in
                             ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT"))
    if not payload["program_ended"]:
        reasons.append("PROGRAM_DID_NOT_END")
    if payload["aborted"]:
        reasons.append("ABORTED")
    if not scf["scf_positive_evidence"]:
        reasons.append("SCF_NO_POSITIVE_EVIDENCE")
    if scf["scf_not_converged_blocks"]:
        reasons.append("SCF_FAILURE")

    exit_code = None
    exit_path = Path(paths["exit_code"])
    if exit_path.exists():
        try:
            exit_code = int(exit_path.read_text(encoding="utf-8").strip())
        except ValueError:
            exit_code = None
    payload["exit_code"] = exit_code
    if exit_code != 0:
        reasons.append(f"EXIT_CODE={exit_code}")

    resources = res.validate(Path(paths["resources"]), run_dir=run_dir)
    payload["resources_status"] = resources["status"]
    payload["scheduler_accounting"] = resources.get("accounting") or {}
    reasons.extend(f"RESOURCES:{p}" for p in resources["problems"])
    fields = resources.get("fields") or {}
    if fields:
        payload["scheduler_job_id"] = fields.get("job_id")
        payload["cluster_identity"] = fields.get("cluster_identity")
        if fields.get("job_id") != (scheduler_job_id or job_id):
            reasons.append(f"SCHEDULER_JOB_ID_MISMATCH:{fields.get('job_id')}")
        payload["scheduler_job_id"] = fields.get("job_id")
        if fields.get("project") != paths["project"]:
            reasons.append("RESOURCE_PROJECT_MISMATCH")
        if fields.get("input_sha256") != payload["input_sha256"]:
            reasons.append("RESOURCE_INPUT_SHA_MISMATCH")
        if fields.get("output_sha256") != payload["output_sha256"]:
            reasons.append("RESOURCE_OUTPUT_SHA_MISMATCH")
        if fields.get("scheduler") not in ("slurm", "pbs"):
            reasons.append("SCHEDULER_JOB_NOT_BOUND")
        if not (resources.get("accounting") or {}).get("verified"):
            reasons.append("SCHEDULER_ACCOUNTING_NOT_VERIFIED")

    fingerprint = fp.load(Path(fingerprint_path))
    match = fp.matches(fingerprint, fields)
    payload["fingerprint"] = {"path": rel(Path(fingerprint_path)),
                              "sha256": sha(Path(fingerprint_path)),
                              "matches": match}
    if not match["matches"]:
        reasons.extend(f"FINGERPRINT:{p}" for p in match["problems"])

    payload["reasons"] = list(dict.fromkeys(reasons))
    payload["status"] = "PASS" if not reasons else "FAIL"
    return payload


def validate(path: Path, *, fingerprint_path: Path,
             expected_cutoff: float | None = None,
             manifest_input_sha: str | None = None) -> dict:
    path = Path(path)
    if not path.exists():
        return {"ok": False, "reasons": ["FORCE_RUN_QC_MISSING"], "payload": {}}
    try:
        data = evidence_json.load(path, label="force_run_qc")
    except evidence_json.EvidenceError as exc:
        return {"ok": False, "reasons": [str(exc)], "payload": {}}
    reasons = []
    if data.get("kind") != KIND:
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("schema_version") != SCHEMA:
        reasons.append(f"WRONG_SCHEMA:{data.get('schema_version')}")
    if data.get("status") != "PASS":
        reasons.append(f"STATUS={data.get('status')}")
    if not data.get("job_id"):
        reasons.append("JOB_ID_MISSING")
    input_path = data.get("input")
    if not input_path:
        reasons.append("INPUT_PATH_MISSING")
        return {"ok": False, "reasons": reasons, "payload": data}
    fresh = qc_run(ROOT / input_path, job_id=data["job_id"],
                   fingerprint_path=Path(fingerprint_path),
                   expected_cutoff=expected_cutoff,
                   manifest_input_sha=manifest_input_sha,
                   scheduler_job_id=data.get("scheduler_job_id"))
    for key in ("input_sha256", "output_sha256", "cutoff_Ry", "status",
                "exit_code"):
        if data.get(key) != fresh.get(key):
            reasons.append(f"{key.upper()}_CHANGED")
    if not fresh.get("force_table_complete"):
        reasons.append("FORCE_TABLE_INCOMPLETE")
    if not fresh.get("program_ended"):
        reasons.append("PROGRAM_DID_NOT_END")
    if fresh.get("exit_code") != 0:
        reasons.append("EXIT_CODE")
    if not (fresh.get("scheduler_accounting") or {}).get("verified"):
        reasons.append("SCHEDULER_ACCOUNTING_NOT_VERIFIED")
    if not reasons and fresh.get("status") != "PASS":
        reasons.extend(fresh.get("reasons") or ["FORCE_RUN_NOT_PASS"])
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "payload": fresh}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("qc")
    p.add_argument("--input", required=True)
    p.add_argument("--job-id", required=True)
    p.add_argument("--scheduler-job-id", default=None)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--expected-cutoff", type=float, default=None)
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--out", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--qc", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--expected-cutoff", type=float, default=None)
    args = ap.parse_args(argv)
    if args.cmd == "validate":
        verdict = validate(Path(args.qc), fingerprint_path=Path(args.fingerprint),
                           expected_cutoff=args.expected_cutoff)
        print(json.dumps({"ok": verdict["ok"], "reasons": verdict["reasons"]},
                         indent=2))
        return 0 if verdict["ok"] else 1
    payload = qc_run(Path(args.input), job_id=args.job_id,
                     fingerprint_path=Path(args.fingerprint),
                     expected_cutoff=args.expected_cutoff,
                     manifest_input_sha=args.manifest_input_sha,
                     scheduler_job_id=args.scheduler_job_id)
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                    encoding="utf-8")
    print(json.dumps({"status": payload["status"],
                      "cutoff_Ry": payload.get("cutoff_Ry"),
                      "reasons": payload["reasons"]}, indent=2))
    return 0 if payload["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
