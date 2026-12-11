#!/usr/bin/env python
"""Phase 23 evidence gate for HPC job promotion.

Phase 22 let an operator turn any group ``READY`` with a free-text ``--reason``.
That is not a scientific precondition.  Phase 23 replaces it with evidence
files whose SHA-256 is bound into the promotion log, and with one explicit
required evidence kind per job group:

    smoke_test              READY, no evidence
    force_convergence       smoke_qc (target cluster, PASS)
    optimizer_screen        cutoff_force_qc (PASS, matching cutoff)
    optimizer_continuation  screen_qc (a selected, valid screen candidate)
    improper_C16            geometry_evidence (converged 46-atom GEO_OPT)
    improper_C17            c17_method_validation (method validated)

A local smoke run may be recorded, but its scope is ``LOCAL_REFERENCE_BUILD``
and it can never promote ``force_convergence``.  Only a target-cluster smoke
with a matching binary/data fingerprint and the same CP2K version as the local
2026.2 build may do that.

This module writes and validates evidence; it does not submit anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as fc

ROOT = Path(__file__).resolve().parents[2]

PHASE = 23
LOCAL_CP2K_VERSION = "2026.2"
ALLOW_46_ATOM_WITH_UNVERIFIED_BUILD = False
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")

GROUPS = [
    {"job_group": "smoke_test", "initial_status": "READY", "prerequisite": "NONE",
     "evidence_kind": None,
     "description": "6-atom water dimer ENERGY_FORCE at the candidate cutoff."},
    {"job_group": "force_convergence", "initial_status": "WAIT_SMOKE_QC",
     "prerequisite": "smoke_test", "evidence_kind": "smoke_qc",
     "description": "46-atom ENERGY_FORCE on the Phase 20 force250 geometry."},
    {"job_group": "optimizer_screen", "initial_status": "WAIT_FORCE_QC",
     "prerequisite": "force_convergence", "evidence_kind": "cutoff_force_qc",
     "description": "Four 20-step Neutral UPA optimizer candidates at the validated cutoff."},
    {"job_group": "optimizer_continuation", "initial_status": "WAIT_SCREEN_QC",
     "prerequisite": "optimizer_screen", "evidence_kind": "screen_qc",
     "description": "Staged continuation from the selected screen job."},
    {"job_group": "improper_C16", "initial_status": "WAIT_GEOMETRY",
     "prerequisite": "converged_upa_geometry", "evidence_kind": "geometry_evidence",
     "description": "Corrected C16 scan (24-26-25-46) on a converged geometry."},
    {"job_group": "improper_C17", "initial_status": "WAIT_METHOD_VALIDATION",
     "prerequisite": "c17_method_validation", "evidence_kind": "c17_method_validation",
     "description": "C17 ring-coupled method; no input until the method is validated."},
]
GROUP_BY_NAME = {g["job_group"]: g for g in GROUPS}
VALID_STATUS = {g["initial_status"] for g in GROUPS} | {"READY", "HELD"}

SMOKE_REQUIRED_RESOURCE = (
    "job_id", "hostname", "cp2k_version", "binary_sha256", "CP2K_DATA_DIR",
    "input_sha256", "output_sha256", "wall_seconds", "peak_rss_mb",
    "peak_rss_source", "allocated_cpus", "allocated_memory",
)


class GateError(Exception):
    """A promotion/gating rule was violated."""


def sha(path: Path) -> str:
    return fc.sha(path)


def rel(path: Path) -> str:
    return fc.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def group(name: str) -> dict:
    try:
        return GROUP_BY_NAME[name]
    except KeyError:
        raise GateError(f"unknown job group {name!r}; known {sorted(GROUP_BY_NAME)}")


def required_evidence(group_name: str):
    return group(group_name)["evidence_kind"]


def _load(path: Path) -> tuple:
    path = Path(path)
    if not path.exists():
        raise GateError(f"evidence file missing: {path}")
    return json.loads(path.read_text(encoding="utf-8")), sha(path)


def data_fingerprint(resources: dict) -> dict:
    out = {}
    for name in DATA_FILES:
        key = f"data_{name.replace('.', '_')}_sha256"
        out[name] = resources.get(key, "")
    return out


def _resource_problems(resources: dict, required) -> list:
    return [f"RESOURCE_FIELD_MISSING:{k}" for k in required if not resources.get(k)]


# --------------------------------------------------------------------------
# smoke
# --------------------------------------------------------------------------
def build_smoke_qc(inp: Path, out: Path, *, job_id: str, scope: str,
                   preflight: dict | None = None) -> dict:
    """Validate one real smoke run and return its QC record (never invented)."""
    inp, out = Path(inp), Path(out)
    resources_path = inp.with_suffix(".resources")
    exit_path = inp.with_suffix(".exit_code")
    resources = fc.read_resources(resources_path)
    case = fc.check_case(inp, out, role="candidate")
    failures = list(case["failures"])
    failures += _resource_problems(resources, SMOKE_REQUIRED_RESOURCE)
    if case.get("force", {}).get("n_atoms") != 6:
        failures.append(f"SMOKE_ATOM_COUNT={case.get('force', {}).get('n_atoms')}")
    version = resources.get("cp2k_version")
    version_matches = version == LOCAL_CP2K_VERSION
    if not version:
        failures.append("CP2K_VERSION_NOT_RECORDED")
    fingerprint = data_fingerprint(resources)
    if any(not v for v in fingerprint.values()):
        failures.append("DATA_FINGERPRINT_INCOMPLETE")
    if preflight:
        if preflight.get("binary_sha256") and \
                preflight["binary_sha256"] != resources.get("binary_sha256"):
            failures.append("BINARY_SHA_DIFFERS_FROM_PREFLIGHT")
        pdata = preflight.get("data_files") or {}
        for name, digest in fingerprint.items():
            if pdata.get(name) and digest and pdata[name] != digest:
                failures.append(f"DATA_SHA_DIFFERS_FROM_PREFLIGHT:{name}")
    return {
        "kind": "smoke_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "scope": scope,
        "job_id": job_id,
        "input": rel(inp), "input_sha256": sha(inp),
        "output": rel(out), "output_sha256": sha(out) if out.exists() else "",
        "resources": rel(resources_path),
        "resources_sha256": sha(resources_path) if resources_path.exists() else "",
        "exit_code": fc.read_exit(exit_path),
        "exit_code_file_sha256": sha(exit_path) if exit_path.exists() else "",
        "n_atoms": case.get("force", {}).get("n_atoms"),
        "force_table_complete": bool(case.get("force", {}).get("complete")),
        "scf_converged": bool(case.get("run", {}).get("scf_converged")),
        "scf_not_converged_blocks": case.get("run", {}).get("scf_not_converged_blocks"),
        "program_ended": bool(case.get("run", {}).get("program_ended")),
        "aborted": bool(case.get("run", {}).get("aborted")),
        "cp2k_version": version,
        "version_matches_local": version_matches,
        "binary_sha256": resources.get("binary_sha256", ""),
        "data_dir": resources.get("CP2K_DATA_DIR", ""),
        "data_fingerprint": fingerprint,
        "wall_seconds": resources.get("wall_seconds", ""),
        "peak_rss_mb": resources.get("peak_rss_mb", ""),
        "peak_rss_source": resources.get("peak_rss_source", ""),
        "allocated_cpus": resources.get("allocated_cpus", ""),
        "allocated_memory": resources.get("allocated_memory", ""),
        "hostname": resources.get("hostname", ""),
        "preflight_sha256": (sha(ROOT / preflight["path"])
                             if preflight and preflight.get("path") else ""),
        "status": "PASS" if not failures else "FAIL",
        "failures": failures,
        "note": ("A LOCAL_REFERENCE_BUILD smoke validates the input/runner on this "
                 "machine only; it never satisfies the target-cluster gate."),
    }


def validate_smoke_qc(path: Path, manifest_row: dict | None = None) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "smoke_qc":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "PASS":
        reasons.append("SMOKE_QC_NOT_PASS")
    if data.get("scope") != "TARGET_CLUSTER":
        reasons.append("SMOKE_QC_NOT_TARGET_CLUSTER")
    for key in ("exit_code", "program_ended", "scf_converged", "force_table_complete"):
        if not data.get(key) and not (key == "exit_code" and data.get(key) == 0):
            reasons.append(f"SMOKE_{key.upper()}_FAILED")
    if data.get("exit_code") != 0:
        reasons.append("SMOKE_EXIT_CODE_NOT_ZERO")
    if data.get("n_atoms") != 6:
        reasons.append("SMOKE_NOT_6_ATOMS")
    if not data.get("binary_sha256"):
        reasons.append("SMOKE_BINARY_SHA_MISSING")
    if not all((data.get("data_fingerprint") or {}).get(k) for k in DATA_FILES):
        reasons.append("SMOKE_DATA_FINGERPRINT_INCOMPLETE")
    if not data.get("input_sha256") or not data.get("output_sha256"):
        reasons.append("SMOKE_INPUT_OUTPUT_SHA_MISSING")
    if manifest_row is not None:
        if data.get("input_sha256") != manifest_row.get("input_sha256"):
            reasons.append("SMOKE_INPUT_SHA_DIFFERS_FROM_MANIFEST")
        if str(data.get("job_id")) != str(manifest_row.get("job_id")):
            reasons.append("SMOKE_JOB_ID_DIFFERS_FROM_MANIFEST")
    return {"ok": not reasons, "kind": "smoke_qc", "evidence_sha256": digest,
            "reasons": reasons, "evidence": data}


# --------------------------------------------------------------------------
# cutoff force QC
# --------------------------------------------------------------------------
def build_cutoff_force_qc(comparison_path: Path) -> dict:
    data, digest = _load(comparison_path)
    reasons = []
    if data.get("status") != "PASS":
        reasons.append(f"FORCE_COMPARISON_STATUS={data.get('status')}")
    if data.get("criteria_sha256") != fc.EXPECTED_CRITERIA_SHA:
        reasons.append("CRITERIA_SHA_NOT_FROZEN_PHASE22")
    if data.get("reference_cutoff_Ry") != fc.REFERENCE_CUTOFF:
        reasons.append("REFERENCE_CUTOFF_NOT_250")
    candidate_cutoff = data.get("candidate_cutoff_Ry")
    if candidate_cutoff not in fc.ALLOWED_CANDIDATES:
        reasons.append(f"CANDIDATE_CUTOFF_NOT_ALLOWED:{candidate_cutoff}")
    if not data.get("geometry_identical"):
        reasons.append("GEOMETRY_NOT_IDENTICAL")
    if not data.get("same_method_except_cutoff"):
        reasons.append("METHOD_DIFFERS_BEYOND_CUTOFF")
    cand = data.get("force_candidate") or {}
    if not cand.get("valid"):
        reasons.append("CANDIDATE_RUN_NOT_VALID")
    if cand.get("n_atoms") not in (46,):
        reasons.append(f"CANDIDATE_ATOMS={cand.get('n_atoms')}")
    comp = data.get("comparison") or {}
    evaluation = data.get("evaluation") or {}
    if not evaluation.get("pass"):
        reasons.append("FROZEN_CRITERIA_NOT_MET")
    for key in ("max_component_error_Ha_bohr", "rms_component_error_relative_nonzero",
                "force_component_correlation"):
        if comp.get(key) is None:
            reasons.append(f"COMPARISON_FIELD_MISSING:{key}")
    return {
        "kind": "cutoff_force_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "comparison": rel(comparison_path),
        "comparison_sha256": digest,
        "status": "PASS" if not reasons else "FAIL",
        "reasons": reasons,
        "reference_cutoff_Ry": data.get("reference_cutoff_Ry"),
        "candidate_cutoff_Ry": candidate_cutoff,
        "criteria_sha256": data.get("criteria_sha256"),
        "criteria_checks": evaluation.get("checks"),
        "geometry_identical": data.get("geometry_identical"),
        "same_method_except_cutoff": data.get("same_method_except_cutoff"),
        "reference_output_sha256": (data.get("force_reference") or {}).get("output_sha256"),
        "candidate_input_sha256": (data.get("force_candidate") or {}).get("input", {}).get("sha256"),
        "candidate_output_sha256": (data.get("force_candidate") or {}).get("output_sha256"),
        "n_atoms": cand.get("n_atoms"),
        "note": ("PASS here means cutoff force convergence at one geometry, not "
                 "basis-set convergence."),
    }


def validate_cutoff_force_qc(path: Path, expected_cutoff: float | None = None) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "cutoff_force_qc":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "PASS":
        reasons.extend(data.get("reasons") or ["CUTOFF_QC_NOT_PASS"])
    if data.get("criteria_sha256") != fc.EXPECTED_CRITERIA_SHA:
        reasons.append("CRITERIA_SHA_NOT_FROZEN_PHASE22")
    if expected_cutoff is not None and data.get("candidate_cutoff_Ry") != expected_cutoff:
        reasons.append(f"CUTOFF_QC_FOR_{data.get('candidate_cutoff_Ry')}_NOT_{expected_cutoff}")
    return {"ok": not reasons, "kind": "cutoff_force_qc", "evidence_sha256": digest,
            "reasons": reasons, "evidence": data}


# --------------------------------------------------------------------------
# screen / geometry / C17
# --------------------------------------------------------------------------
def build_screen_qc(analysis_path: Path) -> dict:
    data, digest = _load(analysis_path)
    reasons = []
    if data.get("status") != "SCREEN_COMPLETE":
        reasons.append(f"SCREEN_STATUS={data.get('status')}")
    selected = data.get("selected")
    if not selected:
        reasons.append("NO_SELECTED_CANDIDATE")
    cands = {c.get("label"): c for c in data.get("candidates", [])}
    chosen = cands.get(selected)
    if selected and chosen is None:
        reasons.append("SELECTED_CANDIDATE_NOT_IN_LIST")
    if chosen:
        if not chosen.get("output_valid"):
            reasons.append("SELECTED_OUTPUT_INVALID")
        if not chosen.get("wfn_nonempty"):
            reasons.append("SELECTED_WFN_MISSING_OR_EMPTY")
        if not chosen.get("restart_nonempty"):
            reasons.append("SELECTED_RESTART_MISSING_OR_EMPTY")
        if not chosen.get("trajectory_complete"):
            reasons.append("SELECTED_TRAJECTORY_INCOMPLETE")
        if chosen.get("scf_failures"):
            reasons.append("SELECTED_SCF_FAILURE")
    return {
        "kind": "screen_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "analysis": rel(analysis_path),
        "analysis_sha256": digest,
        "status": "PASS" if not reasons else "FAIL",
        "reasons": reasons,
        "selected_label": selected,
        "selected_job_id": (chosen or {}).get("job_id"),
        "selected_project": (chosen or {}).get("project"),
        "wfn_sha256": (chosen or {}).get("wfn", {}).get("sha256"),
        "last_frame_sha256": (chosen or {}).get("last_frame", {}).get("sha256"),
        "note": ("A 20-step MAX_ITER screen is a valid screening result, not a "
                 "converged structure."),
    }


def validate_screen_qc(path: Path) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "screen_qc":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "PASS":
        reasons.extend(data.get("reasons") or ["SCREEN_QC_NOT_PASS"])
    if not data.get("selected_label"):
        reasons.append("SCREEN_QC_WITHOUT_SELECTION")
    return {"ok": not reasons, "kind": "screen_qc", "evidence_sha256": digest,
            "reasons": reasons, "evidence": data}


def validate_geometry_evidence(path: Path) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "geometry_evidence":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "GEO_OPT_CONVERGED":
        reasons.append(f"GEOMETRY_STATUS={data.get('status')}")
    if data.get("exit_code") != 0:
        reasons.append("GEOMETRY_EXIT_CODE_NOT_ZERO")
    for key in ("program_ended", "scf_converged", "criteria_pass",
                "criteria_flags_pass", "geo_opt_completed"):
        if not data.get(key):
            reasons.append(f"GEOMETRY_{key.upper()}_FALSE")
    if data.get("n_atoms") != 46:
        reasons.append(f"GEOMETRY_ATOMS={data.get('n_atoms')}")
    for key in ("final_xyz_sha256", "output_sha256", "input_sha256"):
        if not data.get(key):
            reasons.append(f"GEOMETRY_{key.upper()}_MISSING")
    if data.get("last_frame_sha256") and data.get("final_xyz_sha256") and \
            data["last_frame_sha256"] != data["final_xyz_sha256"]:
        reasons.append("GEOMETRY_FINAL_XYZ_DIFFERS_FROM_LAST_FRAME")
    return {"ok": not reasons, "kind": "geometry_evidence", "evidence_sha256": digest,
            "reasons": reasons, "evidence": data}


def validate_c17_method(path: Path) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "c17_method_validation":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "METHOD_VALIDATED":
        reasons.append(f"C17_METHOD_STATUS={data.get('status')}")
    if data.get("tolerance_deg") is None:
        reasons.append("C17_TOLERANCE_NOT_DECLARED")
    if not data.get("ring_structure_ok"):
        reasons.append("C17_RING_STRUCTURE_NOT_OK")
    return {"ok": not reasons, "kind": "c17_method_validation", "evidence_sha256": digest,
            "reasons": reasons, "evidence": data}


VALIDATORS = {
    "smoke_qc": validate_smoke_qc,
    "cutoff_force_qc": validate_cutoff_force_qc,
    "screen_qc": validate_screen_qc,
    "geometry_evidence": validate_geometry_evidence,
    "c17_method_validation": validate_c17_method,
}


def validate_evidence(kind: str, path: Path, manifest_row: dict | None = None,
                      **context) -> dict:
    if kind not in VALIDATORS:
        raise GateError(f"unknown evidence kind {kind!r}")
    if kind == "smoke_qc":
        return validate_smoke_qc(path, manifest_row=manifest_row, **context)
    return VALIDATORS[kind](path, **context)


# --------------------------------------------------------------------------
# promotion (evidence + SHA only)
# --------------------------------------------------------------------------
def promote_rows(rows: list, group_name: str, evidence_path: Path, *,
                 manifest_row: dict | None = None, expected_kind: str | None = None,
                 now: str | None = None) -> dict:
    """Return updated manifest rows plus the promotion-log entry.

    Free text cannot promote a group.  The evidence file must validate, its
    SHA-256 is recorded, and the evidence must be bound to the job it belongs
    to in the manifest (smoke evidence -> smoke row, cutoff QC -> force row,
    screen QC -> screen row).  ``manifest_row`` is accepted for callers that
    already know the upstream row; otherwise it is resolved by job id / SHA.
    """
    spec = group(group_name)
    kind = spec["evidence_kind"]
    if kind is None:
        raise GateError(f"group {group_name} has no promotion evidence requirement "
                        "(it is READY by definition)")
    if expected_kind and expected_kind != kind:
        raise GateError(f"expected evidence {expected_kind!r}, group needs {kind!r}")
    verdict = validate_evidence(kind, Path(evidence_path))
    if not verdict["ok"]:
        raise GateError(f"evidence rejected for {group_name}: {verdict['reasons']}")

    prereq = spec["prerequisite"]
    if prereq in GROUP_BY_NAME:
        upstream = [r for r in rows if r["job_group"] == prereq]
        if not upstream:
            raise GateError(f"upstream group {prereq} has no manifest rows")
        if any(r.get("status") != "READY" for r in upstream):
            raise GateError(f"upstream group {prereq} is not READY; promotion refused")

    evidence = verdict["evidence"]
    binding = manifest_row
    if binding is None:
        if kind == "smoke_qc":
            binding = next((r for r in rows if r["job_id"] == evidence.get("job_id")), None)
            if binding is None:
                raise GateError("smoke evidence job is not registered in the manifest")
            if binding["job_group"] != "smoke_test":
                raise GateError("smoke evidence is bound to a non-smoke manifest row")
            if evidence.get("input_sha256") != binding["input_sha256"]:
                raise GateError("smoke evidence input SHA does not match the manifest")
        elif kind == "cutoff_force_qc":
            binding = next((r for r in rows if r["job_group"] == "force_convergence"
                            and r["input_sha256"] == evidence.get("candidate_input_sha256")),
                           None)
            if binding is None:
                raise GateError("cutoff QC is not bound to a force_convergence input")
        elif kind == "screen_qc":
            binding = next((r for r in rows if r["job_id"] == evidence.get("selected_job_id")),
                           None)
            if binding is None:
                raise GateError("screen QC selected job is not in the manifest")
        elif kind == "geometry_evidence":
            binding = next((r for r in rows
                            if r["input_sha256"] == evidence.get("input_sha256")), None)
    if binding is not None and evidence.get("input_sha256") and \
            kind not in ("smoke_qc",) and \
            evidence["input_sha256"] != binding.get("input_sha256"):
        raise GateError("evidence input SHA does not match the bound manifest row")

    updated = []
    promoted = []
    for row in rows:
        row = dict(row)
        if row.get("job_group") == group_name:
            if row.get("status") == "READY":
                raise GateError(f"{row.get('job_id')} is already READY")
            row["status"] = "READY"
            promoted.append(row["job_id"])
        updated.append(row)
    if not promoted:
        raise GateError(f"no jobs in group {group_name}")

    log = {
        "utc": now or utc_now(),
        "group": group_name,
        "jobs": promoted,
        "evidence_kind": kind,
        "evidence_path": rel(Path(evidence_path)),
        "evidence_sha256": verdict["evidence_sha256"],
        "expected_state": "READY",
        "previous_state": spec["initial_status"],
        "upstream_prerequisite": spec["prerequisite"],
        "job_id": (binding or {}).get("job_id"),
        "input_sha256": (binding or {}).get("input_sha256")
        or evidence.get("input_sha256"),
        "output_sha256": (evidence.get("output_sha256")
                          or (evidence.get("evidence") or {}).get("output_sha256")),
        "note": "reason text is not accepted as evidence",
    }
    return {"rows": updated, "log": log, "promoted": promoted}


def dependency_report(rows: list, promotions: list, qc_dir: Path | None = None) -> dict:
    """Independent view of the chain state (used by the verifier and reports)."""
    status = {g["job_group"]: set() for g in GROUPS}
    for row in rows:
        status.setdefault(row["job_group"], set()).add(row["status"])
    promoted_groups = {p.get("group") for p in promotions}
    problems = []
    for spec in GROUPS:
        name = spec["job_group"]
        states = status.get(name, set())
        if not states:
            continue
        if spec["initial_status"] == "READY":
            if states - {"READY", "HELD"}:
                problems.append(f"READY_GROUP_NOT_READY:{name}")
            continue
        if "READY" in states and name not in promoted_groups:
            problems.append(f"READY_WITHOUT_EVIDENCE:{name}")
        if "READY" in states and name in promoted_groups:
            entry = next(p for p in promotions if p.get("group") == name)
            ev = ROOT / entry.get("evidence_path", "")
            if not ev.exists():
                problems.append(f"PROMOTION_EVIDENCE_MISSING:{name}")
            elif sha(ev) != entry.get("evidence_sha256"):
                problems.append(f"PROMOTION_EVIDENCE_SHA_CHANGED:{name}")
            elif spec["evidence_kind"]:
                verdict = validate_evidence(spec["evidence_kind"], ev, manifest_row=None)
                if not verdict["ok"]:
                    problems.append(f"PROMOTION_EVIDENCE_INVALID:{name}:{verdict['reasons']}")
    return {"ok": not problems, "problems": problems,
            "status": {k: sorted(v) for k, v in status.items()}}


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("smoke-qc", help="validate a real smoke run and write QC JSON")
    p.add_argument("--input", required=True)
    p.add_argument("--job-id", required=True)
    p.add_argument("--scope", choices=("LOCAL_REFERENCE_BUILD", "TARGET_CLUSTER"),
                   required=True)
    p.add_argument("--preflight", default=None)
    p.add_argument("--out", required=True)

    p = sub.add_parser("force-qc", help="turn a PASS force comparison into QC evidence")
    p.add_argument("--comparison", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("screen-qc", help="turn a screen analysis into QC evidence")
    p.add_argument("--analysis", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("validate", help="validate one evidence file")
    p.add_argument("--kind", required=True, choices=sorted(VALIDATORS))
    p.add_argument("--path", required=True)

    args = ap.parse_args(argv)
    if args.cmd == "smoke-qc":
        inp = ROOT / args.input if not Path(args.input).is_absolute() else Path(args.input)
        preflight = None
        if args.preflight:
            p_path = ROOT / args.preflight
            preflight = json.loads(p_path.read_text(encoding="utf-8"))
            preflight["path"] = args.preflight
        qc = build_smoke_qc(inp, inp.with_suffix(".out"), job_id=args.job_id,
                            scope=args.scope, preflight=preflight)
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(json.dumps({k: qc[k] for k in ("status", "scope", "job_id",
                                             "output_sha256", "failures")}, indent=2))
        return 0 if qc["status"] == "PASS" else 1
    if args.cmd == "force-qc":
        qc = build_cutoff_force_qc(ROOT / args.comparison)
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(json.dumps({"status": qc["status"], "reasons": qc["reasons"],
                          "candidate_cutoff_Ry": qc["candidate_cutoff_Ry"]}, indent=2))
        return 0 if qc["status"] == "PASS" else 1
    if args.cmd == "screen-qc":
        qc = build_screen_qc(ROOT / args.analysis)
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(json.dumps({"status": qc["status"], "reasons": qc["reasons"],
                          "selected_label": qc["selected_label"]}, indent=2))
        return 0 if qc["status"] == "PASS" else 1
    verdict = validate_evidence(args.kind, ROOT / args.path)
    print(json.dumps({"ok": verdict["ok"], "kind": verdict["kind"],
                      "evidence_sha256": verdict["evidence_sha256"],
                      "reasons": verdict["reasons"]}, indent=2))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
