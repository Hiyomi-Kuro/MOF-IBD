#!/usr/bin/env python
"""Phase 24 HPC evidence gate: preflight-derived identity, per-job promotion.

Fixes the Phase 23 gate defects
-------------------------------
1. ``TARGET_CLUSTER`` was a free CLI value (``--scope TARGET_CLUSTER``).  Here the
   scope is derived from ``preflight.json`` plus the run record; no argument can
   declare it.
2. ``version_matches_local`` was recorded but never enforced for the 46-atom
   group.  Here a target build that differs from the local reference build needs
   an explicit ``phase24_reference_build_equivalence`` protocol before any
   46-atom promotion, and ``TARGET_BUILD_UNVERIFIED`` can never be promoted.
3. The cutoff QC trusted ``evaluation.pass``.  Here the whole comparison is
   recomputed from the raw CP2K artefacts by :mod:`phase24_force_compare`.
4. The screen QC trusted the analysis JSON.  Here the analysis is re-derived
   from the real screen outputs by :mod:`phase24_upa_screen_analyze`.
5. Geometry evidence was a stored JSON.  Here every referenced file is reopened
   and the coordinates are compared by :mod:`phase24_upa_geometry`.
6. Promotion was group-level, so an already-``READY`` row blocked a new candidate
   (300 Ry FAIL then 350 Ry).  Here promotion is per job and the log is
   append-only.

Nothing is submitted here.  ``READY`` is a permission, not a result.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase24_force_compare as fc24
import phase24_upa_geometry as geo

ROOT = Path(__file__).resolve().parents[2]
PHASE = 24

# The local reference build (Phase 23 smoke run, 2026-12-10).
LOCAL_REFERENCE = {
    "cp2k_version": "2026.2",
    "source_revision": "7bdc449",
    "binary_sha256": "a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4",
    "data_fingerprint": {
        "BASIS_MOLOPT": "686dd72e7601ee41d4a173e4c7c3946f1e750f03095090f44d3821c180a81a61",
        "BASIS_MOLOPT_UCL": "71789c403362b4072f47e7ebb8cbc89e215a3eda5d54059ead597cebf965e413",
        "GTH_POTENTIALS": "5a9bfbc3b37a55917ade4fb704b80546d210d843759b94e3915e74acfc3fafb2",
        "dftd3.dat": "4aa1e246a1661bb875590a67229cbc0747e9ad5e11ec1b8e47bce30db866dd1d",
    },
}
DATA_FILES = tuple(LOCAL_REFERENCE["data_fingerprint"])
ALLOW_46_ATOM_WITH_UNVERIFIED_BUILD = False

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

PREFLIGHT_REQUIRED = ("hostname", "cp2k_version", "source_revision", "binary_sha256",
                      "data_files", "scheduler", "cpu_count", "memory_mb")
SMOKE_REQUIRED_RESOURCE = (
    "job_id", "hostname", "cp2k_version", "binary_sha256", "CP2K_DATA_DIR",
    "input_sha256", "output_sha256", "wall_seconds", "peak_rss_mb",
    "peak_rss_source", "allocated_cpus", "allocated_memory", "scheduler",
    "cp2k_source_revision",
)


class GateError(Exception):
    """A promotion/gating rule was violated."""


def sha(path: Path) -> str:
    return base.sha(path)


def rel(path: Path) -> str:
    return base.rel(path)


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
    return {name: resources.get(f"data_{name.replace('.', '_')}_sha256", "")
            for name in DATA_FILES}


def build_matches_local(record: dict) -> dict:
    """Does this run's recorded build equal the documented local reference?"""
    fingerprint = data_fingerprint(record)
    checks = {
        "version": record.get("cp2k_version") == LOCAL_REFERENCE["cp2k_version"],
        "source_revision": (record.get("cp2k_source_revision")
                            or record.get("source_revision")) ==
        LOCAL_REFERENCE["source_revision"],
        "binary_sha256": record.get("binary_sha256") == LOCAL_REFERENCE["binary_sha256"],
        "data_fingerprint": fingerprint == LOCAL_REFERENCE["data_fingerprint"],
    }
    return {"matches": all(checks.values()), "checks": checks,
            "recorded_fingerprint": fingerprint,
            "local_fingerprint": LOCAL_REFERENCE["data_fingerprint"]}


# --------------------------------------------------------------------------
# preflight
# --------------------------------------------------------------------------
def load_preflight(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        raise GateError(f"preflight file missing: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if data.get("scope") != "TARGET_CLUSTER":
        problems.append("PREFLIGHT_SCOPE_NOT_TARGET_CLUSTER")
    if data.get("status") not in ("PASS", "TARGET_BUILD_UNVERIFIED"):
        problems.append(f"PREFLIGHT_STATUS={data.get('status')}")
    for key in PREFLIGHT_REQUIRED:
        if data.get(key) in (None, "", {}):
            problems.append(f"PREFLIGHT_FIELD_MISSING:{key}")
    if data.get("scheduler") not in ("slurm", "pbs"):
        problems.append(f"PREFLIGHT_SCHEDULER={data.get('scheduler')}")
    data_files = data.get("data_files") or {}
    for name in DATA_FILES:
        if not data_files.get(name):
            problems.append(f"PREFLIGHT_DATA_SHA_MISSING:{name}")
    return {"data": data, "sha256": sha(path), "path": rel(path),
            "problems": problems, "ok": not problems}


def resolve_scope(preflight: dict, resources: dict) -> dict:
    """Scope is established by evidence, never by an argument."""
    scheduler = (resources.get("scheduler") or "none").lower()
    job_id = str(resources.get("job_id") or "")
    reasons = []
    if not preflight.get("ok"):
        reasons.extend(preflight.get("problems") or ["PREFLIGHT_INVALID"])
        return {"scope": "UNVERIFIED", "reasons": reasons,
                "evidence_basis": "PREFLIGHT_REJECTED",
                "scheduler": scheduler, "scheduler_job_id": job_id}
    data = preflight["data"]
    if data.get("hostname") != resources.get("hostname"):
        reasons.append("PREFLIGHT_HOST_MISMATCH")
    if data.get("binary_sha256") != resources.get("binary_sha256"):
        reasons.append("PREFLIGHT_BINARY_SHA_MISMATCH")
    preflight_fp = data.get("data_files") or {}
    run_fp = data_fingerprint(resources)
    for name in DATA_FILES:
        if preflight_fp.get(name) and run_fp.get(name) and \
                preflight_fp[name] != run_fp[name]:
            reasons.append(f"PREFLIGHT_DATA_SHA_MISMATCH:{name}")
    if scheduler in ("slurm", "pbs") and job_id and job_id not in ("none", "UNKNOWN"):
        basis = "PREFLIGHT_PLUS_RUN_RECORD"
    elif scheduler in ("none", ""):
        basis = "NO_SCHEDULER"
        reasons.append("RUN_RECORD_HAS_NO_SCHEDULER")
    else:
        basis = "RUN_RECORD_SCHEDULER_INCOMPLETE"
        reasons.append("RUN_RECORD_JOB_ID_MISSING")
    scope = "TARGET_CLUSTER" if (basis == "PREFLIGHT_PLUS_RUN_RECORD"
                                 and not reasons) else "LOCAL_REFERENCE_BUILD"
    return {"scope": scope, "reasons": reasons, "evidence_basis": basis,
            "scheduler": scheduler, "scheduler_job_id": job_id}


# --------------------------------------------------------------------------
# smoke
# --------------------------------------------------------------------------
def build_smoke_qc(inp: Path, *, job_id: str, preflight_path: Path) -> dict:
    inp = Path(inp)
    out = inp.with_suffix(".out")
    resources_path = inp.with_suffix(".resources")
    exit_path = inp.with_suffix(".exit_code")
    if not preflight_path.exists():
        raise GateError(f"preflight file missing: {preflight_path}; scope cannot be derived")
    preflight = load_preflight(preflight_path)
    resources = geo.read_resources(resources_path)
    case = base.check_case(inp, out, role="candidate")
    failures = list(case["failures"])
    failures += [f"RESOURCE_FIELD_MISSING:{k}" for k in SMOKE_REQUIRED_RESOURCE
                 if not resources.get(k)]
    if case.get("force", {}).get("n_atoms") != 6:
        failures.append(f"SMOKE_ATOM_COUNT={case.get('force', {}).get('n_atoms')}")
    if not (case.get("force") or {}).get("complete"):
        failures.append("SMOKE_FORCE_TABLE_INCOMPLETE")
    scf = geo.scf_state(out.read_text(encoding="utf-8", errors="replace")
                        if out.exists() else "")
    if not scf["scf_positive_evidence"]:
        failures.append("SMOKE_SCF_NO_POSITIVE_EVIDENCE")
    scope = resolve_scope(preflight, resources)
    failures.extend(scope["reasons"])
    build = build_matches_local(resources)
    if not build["matches"]:
        failures.append("TARGET_BUILD_DIFFERS_FROM_LOCAL_REFERENCE")
    status = "PASS" if not failures and scope["scope"] == "TARGET_CLUSTER" else "FAIL"
    return {
        "kind": "smoke_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "job_id": job_id,
        "scope": scope["scope"],
        "scope_evidence_basis": scope["evidence_basis"],
        "scope_reasons": scope["reasons"],
        "scheduler": scope["scheduler"],
        "scheduler_job_id": scope["scheduler_job_id"],
        "input": rel(inp), "input_sha256": sha(inp),
        "output": rel(out), "output_sha256": sha(out) if out.exists() else "",
        "resources": rel(resources_path),
        "resources_sha256": sha(resources_path) if resources_path.exists() else "",
        "exit_code": base.read_exit(exit_path),
        "exit_code_file": rel(exit_path),
        "exit_code_file_sha256": sha(exit_path) if exit_path.exists() else "",
        "n_atoms": case.get("force", {}).get("n_atoms"),
        "force_table_complete": bool(case.get("force", {}).get("complete")),
        "scf_converged": scf["scf_converged"],
        "scf_converged_blocks": scf["scf_converged_blocks"],
        "scf_not_converged_blocks": scf["scf_not_converged_blocks"],
        "program_ended": bool(case.get("run", {}).get("program_ended")),
        "aborted": bool(case.get("run", {}).get("aborted")),
        "cp2k_version": resources.get("cp2k_version", ""),
        "source_revision": resources.get("cp2k_source_revision", ""),
        "binary_sha256": resources.get("binary_sha256", ""),
        "data_dir": resources.get("CP2K_DATA_DIR", ""),
        "data_fingerprint": data_fingerprint(resources),
        "build_matches_local": build,
        "wall_seconds": resources.get("wall_seconds", ""),
        "peak_rss_mb": resources.get("peak_rss_mb", ""),
        "peak_rss_source": resources.get("peak_rss_source", ""),
        "allocated_cpus": resources.get("allocated_cpus", ""),
        "allocated_memory": resources.get("allocated_memory", ""),
        "hostname": resources.get("hostname", ""),
        "preflight": preflight["path"],
        "preflight_sha256": preflight["sha256"],
        "status": status,
        "failures": list(dict.fromkeys(failures)),
        "note": ("Only a PASS smoke with scope TARGET_CLUSTER, derived from the "
                 "preflight file plus the scheduler run record, can promote a "
                 "46-atom job."),
    }


def validate_smoke_qc(path: Path, *, rebuild_protocol: Path | None = None) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "smoke_qc":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "PASS":
        reasons.append("SMOKE_QC_NOT_PASS")
    if data.get("scope") != "TARGET_CLUSTER":
        reasons.append("SMOKE_QC_NOT_TARGET_CLUSTER")
    if data.get("scope_evidence_basis") != "PREFLIGHT_PLUS_RUN_RECORD":
        reasons.append(f"SCOPE_BASIS={data.get('scope_evidence_basis')}")
    if not data.get("scheduler_job_id") or data["scheduler_job_id"] in ("none", "UNKNOWN"):
        reasons.append("SMOKE_SCHEDULER_JOB_ID_MISSING")
    if data.get("scheduler") not in ("slurm", "pbs"):
        reasons.append(f"SMOKE_SCHEDULER={data.get('scheduler')}")
    if data.get("exit_code") != 0:
        reasons.append("SMOKE_EXIT_CODE_NOT_ZERO")
    for key in ("program_ended", "scf_converged", "force_table_complete"):
        if not data.get(key):
            reasons.append(f"SMOKE_{key.upper()}_FAILED")
    if data.get("scf_converged_blocks", 0) < 1:
        reasons.append("SMOKE_NO_POSITIVE_SCF_EVIDENCE")
    if data.get("n_atoms") != 6:
        reasons.append("SMOKE_NOT_6_ATOMS")
    if not data.get("binary_sha256"):
        reasons.append("SMOKE_BINARY_SHA_MISSING")
    if not all((data.get("data_fingerprint") or {}).get(k) for k in DATA_FILES):
        reasons.append("SMOKE_DATA_FINGERPRINT_INCOMPLETE")
    if not data.get("input_sha256") or not data.get("output_sha256"):
        reasons.append("SMOKE_INPUT_OUTPUT_SHA_MISSING")

    # Reopen the real artefacts and recompute their SHAs.
    for label, key, sha_key in (("INPUT", "input", "input_sha256"),
                                ("OUTPUT", "output", "output_sha256"),
                                ("RESOURCES", "resources", "resources_sha256"),
                                ("EXIT_CODE_FILE", "exit_code_file",
                                 "exit_code_file_sha256")):
        value = data.get(key)
        if not value:
            reasons.append(f"SMOKE_{label}_PATH_MISSING")
            continue
        p = ROOT / value
        if not p.exists():
            reasons.append(f"SMOKE_{label}_FILE_MISSING")
        elif sha(p) != data.get(sha_key):
            reasons.append(f"SMOKE_{label}_SHA_MISMATCH")
    for key in ("preflight", "preflight_sha256"):
        if not data.get(key):
            reasons.append(f"SMOKE_{key.upper()}_MISSING")
    if data.get("preflight"):
        pf_path = ROOT / data["preflight"]
        if not pf_path.exists():
            reasons.append("SMOKE_PREFLIGHT_FILE_MISSING")
        elif sha(pf_path) != data.get("preflight_sha256"):
            reasons.append("SMOKE_PREFLIGHT_SHA_MISMATCH")

    build = data.get("build_matches_local") or {}
    promotion_grade = bool(build.get("matches"))
    if not promotion_grade:
        if rebuild_protocol is None:
            reasons.append("TARGET_BUILD_DIFFERS_FROM_LOCAL_REFERENCE")
        else:
            rebuild = validate_rebuild_protocol(rebuild_protocol)
            if not rebuild["ok"]:
                reasons.append("REBUILD_PROTOCOL_INVALID:" +
                               ",".join(rebuild["reasons"]))
    return {"ok": not reasons, "kind": "smoke_qc", "evidence_sha256": digest,
            "reasons": reasons, "evidence": data,
            "promotion_grade": promotion_grade}


# --------------------------------------------------------------------------
# reference-build equivalence (only path for a different target build)
# --------------------------------------------------------------------------
def validate_rebuild_protocol(path: Path) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "phase24_reference_build_equivalence":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "ESTABLISHED":
        reasons.append(f"REBUILD_STATUS={data.get('status')}")
    if data.get("criteria_sha256") != base.EXPECTED_CRITERIA_SHA:
        reasons.append("REBUILD_CRITERIA_SHA_NOT_FROZEN")
    if not data.get("approved_by"):
        reasons.append("REBUILD_APPROVER_MISSING")
    for key in ("reference_250_rerun_input", "reference_250_rerun_output"):
        value = data.get(key)
        if not value:
            reasons.append(f"REBUILD_{key.upper()}_MISSING")
        elif not (ROOT / value).exists():
            reasons.append(f"REBUILD_{key.upper()}_FILE_MISSING")
        elif data.get(f"{key}_sha256") and \
                sha(ROOT / value) != data[f"{key}_sha256"]:
            reasons.append(f"REBUILD_{key.upper()}_SHA_MISMATCH")
    fingerprint = data.get("target_data_fingerprint") or {}
    if any(not fingerprint.get(name) for name in DATA_FILES):
        reasons.append("REBUILD_TARGET_FINGERPRINT_INCOMPLETE")
    return {"ok": not reasons, "reasons": reasons, "evidence_sha256": digest,
            "evidence": data}


# --------------------------------------------------------------------------
# cutoff / screen / geometry / C17 evidence
# --------------------------------------------------------------------------
def validate_cutoff_force_qc(path: Path, *, expected_cutoff=None,
                             manifest_cutoff=None, manifest_input_sha=None) -> dict:
    verdict = fc24.validate_cutoff_qc(path, expected_cutoff=expected_cutoff,
                                     manifest_cutoff=manifest_cutoff,
                                     manifest_input_sha=manifest_input_sha)
    reasons = list(verdict["reasons"])
    data = verdict.get("evidence") or {}
    if data.get("kind") == "cutoff_force_qc" and data.get("status") != "PASS":
        reasons.append("CUTOFF_QC_STATUS_NOT_PASS")
    return {"ok": not reasons, "kind": "cutoff_force_qc",
            "evidence_sha256": verdict["evidence_sha256"],
            "reasons": list(dict.fromkeys(reasons)), "evidence": data,
            "candidate_cutoff_Ry": verdict.get("candidate_cutoff_Ry")}


def build_screen_qc(analysis_path: Path) -> dict:
    """Derive the screen QC record from the raw screen outputs (never from a JSON)."""
    import phase24_upa_screen_analyze as screen
    analysis_path = Path(analysis_path)
    fresh = screen.validate_analysis(analysis_path)
    reasons = list(fresh["reasons"])
    selected = fresh.get("selected")
    chosen = (fresh.get("candidates") or {}).get(selected) if selected else None
    if not selected:
        reasons.append("NO_SELECTED_CANDIDATE")
    if selected and chosen is None:
        reasons.append("SELECTED_CANDIDATE_MISSING")
    return {
        "kind": "screen_qc",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "analysis": rel(analysis_path),
        "analysis_sha256": fresh["evidence_sha256"],
        "status": "PASS" if not reasons else "FAIL",
        "reasons": list(dict.fromkeys(reasons)),
        "selected_label": selected,
        "selected_job_id": (chosen or {}).get("job_id"),
        "selected_project": (chosen or {}).get("project"),
        "selected_input_sha256": (chosen or {}).get("input_sha256"),
        "selected_output_sha256": (chosen or {}).get("output_sha256"),
        "wfn_sha256": (chosen or {}).get("wfn", {}).get("sha256"),
        "last_frame_sha256": (chosen or {}).get("trajectory", {}).get("sha256"),
        "last_frame_coord_sha256": (chosen or {}).get("trajectory", {})
        .get("last_frame_coord_sha256"),
        "cutoff_Ry": (chosen or {}).get("cutoff_Ry"),
        "note": ("A 20-step MAX_ITER screen is a valid screening result, not a "
                 "converged structure."),
    }


def validate_screen_qc(path: Path, manifest_rows: list | None = None) -> dict:
    data, digest = _load(path)
    reasons = []
    if data.get("kind") != "screen_qc":
        reasons.append("WRONG_EVIDENCE_KIND")
    if data.get("status") != "PASS":
        reasons.append("SCREEN_QC_STATUS_NOT_PASS")
    analysis_path = data.get("analysis")
    if not analysis_path or not (ROOT / analysis_path).exists():
        reasons.append("SCREEN_ANALYSIS_MISSING")
    else:
        import phase24_upa_screen_analyze as screen
        fresh = screen.validate_analysis(ROOT / analysis_path)
        reasons.extend(fresh["reasons"])
        if fresh["evidence_sha256"] != data.get("analysis_sha256"):
            reasons.append("SCREEN_ANALYSIS_SHA_CHANGED")
        selected = fresh.get("selected")
        if not selected:
            reasons.append("SCREEN_ANALYSIS_HAS_NO_SELECTED_CANDIDATE")
        if selected and data.get("selected_label") != selected:
            reasons.append("SCREEN_QC_SELECTED_LABEL_DIFFERS_FROM_ANALYSIS")
        chosen = (fresh.get("candidates") or {}).get(selected) if selected else None
        if selected and chosen is None:
            reasons.append("SCREEN_QC_SELECTED_CANDIDATE_MISSING")
        if chosen:
            if data.get("selected_job_id") != chosen.get("job_id"):
                reasons.append("SCREEN_QC_SELECTED_JOB_ID_DIFFERS_FROM_ANALYSIS")
            if not chosen.get("scf_positive_evidence"):
                reasons.append("SELECTED_SCREEN_NO_POSITIVE_SCF_EVIDENCE")
            if not chosen.get("wfn", {}).get("sha256"):
                reasons.append("SELECTED_SCREEN_WFN_SHA_MISSING")
            if data.get("wfn_sha256") and \
                    data["wfn_sha256"] != chosen["wfn"]["sha256"]:
                reasons.append("SCREEN_QC_WFN_SHA_DIFFERS_FROM_ANALYSIS")
            if manifest_rows is not None:
                row = next((r for r in manifest_rows
                            if r.get("job_id") == chosen.get("job_id")), None)
                if row is None:
                    reasons.append("SELECTED_SCREEN_JOB_NOT_IN_MANIFEST")
                else:
                    if row.get("input_sha256") != chosen.get("input_sha256"):
                        reasons.append("SELECTED_SCREEN_INPUT_SHA_DIFFERS_FROM_MANIFEST")
                    if row.get("status") != "READY":
                        reasons.append("SELECTED_SCREEN_JOB_NOT_READY")
    return {"ok": not reasons, "kind": "screen_qc", "evidence_sha256": digest,
            "reasons": reasons, "evidence": data}


def validate_geometry_evidence(path: Path, *, expected_cutoff=None) -> dict:
    verdict = geo.validate_evidence(path, expected_cutoff=expected_cutoff)
    return {"ok": verdict["ok"], "kind": "geometry_evidence",
            "evidence_sha256": verdict["evidence_sha256"],
            "reasons": verdict["reasons"], "evidence": verdict["evidence"]}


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
    if data.get("collective_coordinate") != "RING_COUPLED":
        reasons.append("C17_NOT_RING_COUPLED")
    return {"ok": not reasons, "kind": "c17_method_validation",
            "evidence_sha256": digest, "reasons": reasons, "evidence": data}


VALIDATORS = {
    "smoke_qc": validate_smoke_qc,
    "cutoff_force_qc": validate_cutoff_force_qc,
    "screen_qc": validate_screen_qc,
    "geometry_evidence": validate_geometry_evidence,
    "c17_method_validation": validate_c17_method,
}


def validate_evidence(kind: str, path: Path, **context) -> dict:
    if kind not in VALIDATORS:
        raise GateError(f"unknown evidence kind {kind!r}")
    return VALIDATORS[kind](path, **context)


# --------------------------------------------------------------------------
# per-job promotion
# --------------------------------------------------------------------------
def _binding_row(kind: str, evidence: dict, rows: list) -> dict:
    """The manifest row the evidence belongs to (not necessarily the promoted row)."""
    if kind == "smoke_qc":
        row = next((r for r in rows if r.get("job_id") == evidence.get("job_id")), None)
        if row is None:
            raise GateError("smoke evidence job is not registered in the manifest")
        return row
    if kind == "cutoff_force_qc":
        cut = evidence.get("candidate_cutoff_Ry")
        row = next((r for r in rows if r.get("job_group") == "force_convergence"
                    and r.get("cutoff_Ry") is not None
                    and float(r["cutoff_Ry"]) == float(cut)), None)
        if row is None:
            raise GateError("cutoff QC is not bound to a force_convergence row")
        return row
    if kind == "screen_qc":
        row = next((r for r in rows
                    if r.get("job_id") == evidence.get("selected_job_id")), None)
        if row is None:
            raise GateError("screen QC selected job is not in the manifest")
        return row
    if kind == "geometry_evidence":
        row = next((r for r in rows if r.get("job_group") == "improper_C16"), None)
        if row is None:
            raise GateError("no improper_C16 row exists in the manifest")
        return row
    raise GateError(f"cannot bind evidence kind {kind!r}")


def _upstream_ready(rows: list, prerequisite: str, binding: dict) -> None:
    if prerequisite in ("NONE", "converged_upa_geometry", "c17_method_validation"):
        return
    upstream = [r for r in rows if r.get("job_group") == prerequisite]
    if not upstream:
        raise GateError(f"upstream group {prerequisite} has no manifest rows")
    if prerequisite == "force_convergence":
        # The exact cutoff that passed the QC must be READY.
        cut = binding.get("cutoff_Ry")
        match = [r for r in upstream if str(r.get("cutoff_Ry")) == str(cut)]
        if not match:
            raise GateError(f"no {prerequisite} row for cutoff {cut}")
        if any(r.get("status") != "READY" for r in match):
            raise GateError(f"upstream {prerequisite}@{cut} Ry is not READY")
        return
    if prerequisite == "smoke_test":
        row = next((r for r in upstream if r.get("job_id") == binding.get("job_id")), None)
        if row is None or row.get("status") != "READY":
            raise GateError("bound smoke_test job is not READY")
        return
    if prerequisite == "optimizer_screen":
        row = next((r for r in upstream
                    if r.get("job_id") == binding.get("job_id")), None)
        if row is None or row.get("status") != "READY":
            raise GateError("selected optimizer_screen job is not READY")
        return
    raise GateError(f"unhandled prerequisite {prerequisite}")


def promote_job(rows: list, group_name: str, job_id: str, evidence_path: Path, *,
                rebuild_protocol: Path | None = None,
                manifest_cutoff: float | None = None,
                manifest_input_sha: str | None = None,
                now: str | None = None) -> dict:
    """Promote exactly one job.  Already READY jobs are never re-promoted."""
    spec = group(group_name)
    kind = spec["evidence_kind"]
    if kind is None:
        raise GateError(f"group {group_name} has no promotion evidence requirement")
    target = next((r for r in rows if r.get("job_id") == job_id), None)
    if target is None:
        raise GateError(f"job {job_id!r} is not in the manifest")
    if target.get("job_group") != group_name:
        raise GateError(f"job {job_id!r} belongs to {target.get('job_group')!r}, "
                        f"not {group_name!r}")
    if target.get("status") == "READY":
        raise GateError(f"{job_id} is already READY; promotion is not repeated")

    context = {}
    if kind == "smoke_qc":
        context["rebuild_protocol"] = rebuild_protocol
    binding = None
    if kind == "cutoff_force_qc":
        try:
            peek = json.loads(Path(evidence_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise GateError(f"cannot read cutoff evidence: {exc}")
        cut = peek.get("candidate_cutoff_Ry")
        binding = next((r for r in rows if r.get("job_group") == "force_convergence"
                        and r.get("cutoff_Ry") is not None
                        and float(r["cutoff_Ry"]) == float(cut or -1)), None)
        if binding is None:
            raise GateError("cutoff QC is not bound to a force_convergence row")
        context["manifest_cutoff"] = (float(target["cutoff_Ry"])
                                      if target.get("cutoff_Ry") is not None
                                      else manifest_cutoff)
        context["manifest_input_sha"] = binding.get("input_sha256") or manifest_input_sha
    if kind == "screen_qc":
        context["manifest_rows"] = rows
    verdict = validate_evidence(kind, Path(evidence_path), **context)
    if not verdict["ok"]:
        raise GateError(f"evidence rejected for {group_name}: {verdict['reasons']}")

    evidence = verdict["evidence"]
    binding = _binding_row(kind, evidence, rows)
    _upstream_ready(rows, spec["prerequisite"], binding)

    updated = []
    for row in rows:
        row = dict(row)
        if row.get("job_id") == job_id:
            row["status"] = "READY"
        updated.append(row)

    log = {
        "utc": now or utc_now(),
        "group": group_name,
        "job_id": job_id,
        "evidence_kind": kind,
        "evidence_path": rel(Path(evidence_path)),
        "evidence_sha256": verdict["evidence_sha256"],
        "expected_state": "READY",
        "previous_state": target.get("status"),
        "upstream_prerequisite": spec["prerequisite"],
        "upstream_job_id": binding.get("job_id"),
        "input_sha256": target.get("input_sha256"),
        "output_sha256": (evidence.get("output_sha256")
                          or (evidence.get("evidence") or {}).get("output_sha256")),
        "cutoff_Ry": target.get("cutoff_Ry"),
        "note": "one job only; reason text is not accepted as evidence",
    }
    return {"rows": updated, "log": log, "promoted": [job_id],
            "verdict": verdict}


def dependency_report(rows: list, promotions: list) -> dict:
    status = {g["job_group"]: set() for g in GROUPS}
    for row in rows:
        status.setdefault(row["job_group"], set()).add(row["status"])
    promoted = {(p.get("group"), p.get("job_id")) for p in promotions}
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
        for row in rows:
            if row.get("job_group") != name or row.get("status") != "READY":
                continue
            if (name, row.get("job_id")) not in promoted:
                problems.append(f"READY_WITHOUT_PROMOTION:{row.get('job_id')}")
                continue
            entry = next((p for p in promotions
                          if p.get("group") == name
                          and p.get("job_id") == row.get("job_id")), None)
            ev = ROOT / entry.get("evidence_path", "")
            if not ev.exists():
                problems.append(f"PROMOTION_EVIDENCE_MISSING:{row.get('job_id')}")
            elif sha(ev) != entry.get("evidence_sha256"):
                problems.append(f"PROMOTION_EVIDENCE_SHA_CHANGED:{row.get('job_id')}")
    return {"ok": not problems, "problems": problems,
            "status": {k: sorted(v) for k, v in status.items()}}


def validate_manifest(rows: list) -> list:
    problems = []
    ids, inputs, digests = set(), set(), set()
    for row in rows:
        jid = row.get("job_id", "")
        if not jid:
            problems.append("JOB_ID_MISSING")
            continue
        if jid in ids:
            problems.append(f"DUPLICATE_JOB_ID:{jid}")
        ids.add(jid)
        relp = row.get("input", "")
        if relp in inputs:
            problems.append(f"DUPLICATE_INPUT:{relp}")
        inputs.add(relp)
        if row.get("input_sha256") in digests:
            problems.append(f"DUPLICATE_INPUT_SHA:{jid}")
        digests.add(row.get("input_sha256"))
        if row.get("job_group") not in GROUP_BY_NAME:
            problems.append(f"UNKNOWN_GROUP:{jid}")
        if row.get("status") not in VALID_STATUS:
            problems.append(f"INVALID_STATUS:{jid}:{row.get('status')}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("smoke-qc", help="derive scope from preflight and validate a smoke run")
    p.add_argument("--input", required=True)
    p.add_argument("--job-id", required=True)
    p.add_argument("--preflight", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("force-qc", help="re-validate a comparison and write cutoff QC")
    p.add_argument("--comparison", required=True)
    p.add_argument("--manifest-cutoff", type=float, default=None)
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--out", required=True)

    p = sub.add_parser("screen-qc", help="re-validate a screen analysis and write screen QC")
    p.add_argument("--analysis", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("validate", help="validate one evidence file against raw artefacts")
    p.add_argument("--kind", required=True, choices=sorted(VALIDATORS))
    p.add_argument("--path", required=True)
    p.add_argument("--cutoff", type=float, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "smoke-qc":
        qc = build_smoke_qc(ROOT / args.input, job_id=args.job_id,
                            preflight_path=ROOT / args.preflight)
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(json.dumps({k: qc[k] for k in ("status", "scope", "scope_evidence_basis",
                                             "scheduler_job_id", "failures")}, indent=2))
        return 0 if qc["status"] == "PASS" else 1
    if args.cmd == "force-qc":
        verdict = validate_cutoff_force_qc(
            ROOT / args.comparison, manifest_cutoff=args.manifest_cutoff,
            manifest_input_sha=args.manifest_input_sha)
        payload = {"kind": "cutoff_force_qc", "phase": PHASE,
                   "generated_utc": utc_now(),
                   "comparison": rel(ROOT / args.comparison),
                   "comparison_sha256": verdict["evidence_sha256"],
                   "status": "PASS" if verdict["ok"] else "FAIL",
                   "reasons": verdict["reasons"],
                   "candidate_cutoff_Ry": verdict.get("candidate_cutoff_Ry")}
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(json.dumps({"status": payload["status"], "reasons": verdict["reasons"]},
                         indent=2))
        return 0 if verdict["ok"] else 1
    if args.cmd == "screen-qc":
        qc = build_screen_qc(ROOT / args.analysis)
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(json.dumps({"status": qc["status"], "reasons": qc["reasons"],
                          "selected_label": qc["selected_label"]}, indent=2))
        return 0 if qc["status"] == "PASS" else 1
    verdict = validate_evidence(args.kind, ROOT / args.path,
                                **({"expected_cutoff": args.cutoff}
                                   if args.kind == "geometry_evidence" else {}))
    print(json.dumps({"ok": verdict["ok"], "kind": verdict["kind"],
                      "evidence_sha256": verdict["evidence_sha256"],
                      "reasons": verdict["reasons"]}, indent=2))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
