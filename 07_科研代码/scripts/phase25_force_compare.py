#!/usr/bin/env python
"""Phase 25 cutoff force comparison built on a real 250 Ry **re-run**.

Phase 24 could compare against the historical Phase 20 250 Ry output, and its
CSV writer always re-read ``reference_input`` (the historical file) even when a
re-run had been supplied.  Both are fixed here:

* the reference must be ``force250_reference`` executed on the frozen target
  build; passing the Phase 20 path yields ``INVALID``;
* the per-atom CSV is written from ``force_reference.input.path`` - the exact
  file used in the comparison - and is cross-checked against the JSON;
* QC re-opens every raw file, recomputes the three frozen metrics, compares them
  with the stored JSON, verifies the CSV and the target fingerprint, and refuses
  a comparison whose two sides do not share the same build.

The Phase 22 criteria file is read-only; its SHA is pinned.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase25_fingerprint as fp

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
CRITERIA = base.CRITERIA
EXPECTED_CRITERIA_SHA = base.EXPECTED_CRITERIA_SHA
REFERENCE_CUTOFF = 250.0
ALLOWED_CANDIDATES = (300.0, 350.0, 400.0)
HISTORICAL_REFERENCE = (ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/"
                        "upa_neutral_c1_force250.inp")
UPA_ATOMS = 46
METRIC_KEYS = ("max_component_error_Ha_bohr",
               "rms_component_error_relative_nonzero",
               "force_component_correlation")
METRIC_TOL = {"max_component_error_Ha_bohr": 1e-12,
              "rms_component_error_relative_nonzero": 1e-10,
              "force_component_correlation": 1e-10}
DATA_FILES = fp.DATA_FILES


class CompareError(Exception):
    """Caller error; never a scientific verdict."""


def sha(path: Path) -> str:
    return base.sha(path)


def rel(path: Path) -> str:
    return base.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _environment(resources: dict) -> dict:
    return {
        "cluster_identity": resources.get("cluster_identity", ""),
        "scheduler": resources.get("scheduler", ""),
        "scheduler_job_id": resources.get("job_id", ""),
        "hostname": resources.get("hostname", ""),
        "cp2k_version": resources.get("cp2k_version", ""),
        "source_revision": resources.get("cp2k_source_revision", ""),
        "binary_sha256": resources.get("binary_sha256", ""),
        "data_dir": resources.get("CP2K_DATA_DIR", ""),
        "data_files": {name: resources.get(fp.DATA_KEY[name], "")
                       for name in DATA_FILES},
        "complete": bool(resources.get("cluster_identity")
                         and resources.get("cp2k_version")
                         and resources.get("cp2k_source_revision")
                         and resources.get("binary_sha256")
                         and all(resources.get(fp.DATA_KEY[name])
                                 for name in DATA_FILES)),
    }


def _environments_equal(a: dict, b: dict) -> dict:
    problems = []
    if not a.get("complete") or not b.get("complete"):
        problems.append("ENVIRONMENT_FINGERPRINT_INCOMPLETE")
    if a.get("cluster_identity") != b.get("cluster_identity"):
        problems.append("CLUSTER_IDENTITY_DIFFERS")
    for key in ("cp2k_version", "source_revision", "binary_sha256"):
        if a.get(key) != b.get(key):
            problems.append(f"ENVIRONMENT_DIFFERS:{key}")
    for name in DATA_FILES:
        if a["data_files"].get(name) != b["data_files"].get(name):
            problems.append(f"ENVIRONMENT_DIFFERS:data_{name}")
    # Hostnames are deliberately excluded.
    return {"identical": not problems, "problems": problems,
            "hostname_note": ("DIFFERENT_NODES_ALLOWED"
                              if a.get("hostname") != b.get("hostname")
                              else "SAME_NODE")}


def _check_case_full(inp: Path, *, role: str) -> dict:
    try:
        return base.check_case(inp, inp.with_suffix(".out"), role=role)
    except (KeyError, ValueError, IndexError, TypeError) as exc:
        return {"valid": False,
                "failures": [f"FORCE_TABLE_UNPARSABLE:{type(exc).__name__}:{exc}"],
                "force": {}, "resources": {}, "run": {},
                "input": {"path": rel(inp), "sha256": sha(inp) if Path(inp).exists() else ""}}


def compare(reference_rerun: Path, candidate: Path, *,
            fingerprint_path: Path | None = None,
            criteria_path: Path = CRITERIA,
            manifest_reference_sha: str | None = None,
            manifest_candidate_sha: str | None = None) -> dict:
    reference_rerun = Path(reference_rerun)
    candidate = Path(candidate)
    criteria_path = Path(criteria_path)
    audit = base.criteria_audit(criteria_path)
    result = {
        "kind": "phase25_force_comparison",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "reference_rerun": None,
        "reference_historical": {
            "path": rel(HISTORICAL_REFERENCE),
            "sha256": sha(HISTORICAL_REFERENCE) if HISTORICAL_REFERENCE.exists() else "",
            "note": "Provenance only; never used as the force reference.",
        },
        "reference_input": rel(reference_rerun),
        "reference_output": rel(reference_rerun.with_suffix(".out")),
        "candidate_input": rel(candidate),
        "criteria_file": rel(criteria_path),
        "criteria_sha256": sha(criteria_path) if criteria_path.exists() else "",
        "criteria_audit": {k: audit.get(k) for k in
                           ("sha_matches_phase23_audit_constant",
                            "thresholds_unchanged", "frozen_utc")},
        "reference_cutoff_Ry": None,
        "candidate_cutoff_Ry": None,
        "status": None,
        "reason": None,
        "comparison": None,
        "evaluation": None,
        "environment": None,
        "fingerprint": None,
    }
    if audit["problems"]:
        result["status"] = "INVALID"
        result["reason"] = "; ".join(audit["problems"])
        return result
    if reference_rerun.resolve() == HISTORICAL_REFERENCE.resolve():
        result["status"] = "INVALID"
        result["reason"] = ("HISTORICAL_REFERENCE_IS_NOT_A_RERUN: run "
                            "force250_reference on the frozen target build")
        return result
    if not reference_rerun.exists():
        result["status"] = "INVALID"
        result["reason"] = f"reference re-run input missing: {reference_rerun}"
        return result
    if not candidate.exists():
        result["status"] = "NOT_RUN"
        result["reason"] = "candidate input absent"
        return result
    if not candidate.with_suffix(".out").exists():
        result["status"] = "NOT_RUN"
        result["reason"] = "candidate output absent; the input is a prepared job"
        try:
            result["reference_cutoff_Ry"] = base.read_input(reference_rerun)["cutoff_Ry"]
            result["candidate_cutoff_Ry"] = base.read_input(candidate)["cutoff_Ry"]
        except base.CompareError:
            pass
        return result

    criteria = json.loads(criteria_path.read_text(encoding="utf-8"))
    ref_in = base.read_input(reference_rerun)
    cand_in = base.read_input(candidate)
    result["reference_cutoff_Ry"] = ref_in["cutoff_Ry"]
    result["candidate_cutoff_Ry"] = cand_in["cutoff_Ry"]

    same_geom, geom_detail = base.geometry_check(ref_in, cand_in, tol=1e-9)
    method = base.same_method_except_cutoff(ref_in, cand_in)
    cutoff_problems = base.cutoff_rule(ref_in, cand_in)
    if manifest_reference_sha and ref_in["sha256"] != manifest_reference_sha:
        cutoff_problems.append("REFERENCE_INPUT_SHA_DIFFERS_FROM_MANIFEST")
    if manifest_candidate_sha and cand_in["sha256"] != manifest_candidate_sha:
        cutoff_problems.append("CANDIDATE_INPUT_SHA_DIFFERS_FROM_MANIFEST")

    ref_case = _check_case_full(reference_rerun, role="candidate")
    cand_case = _check_case_full(candidate, role="candidate")
    ref_env = _environment(ref_case.get("resources") or {})
    cand_env = _environment(cand_case.get("resources") or {})
    env_verdict = _environments_equal(ref_env, cand_env)

    fingerprint_info = None
    if fingerprint_path is not None:
        fingerprint = fp.load(Path(fingerprint_path))
        ref_fp = fp.matches(fingerprint, ref_case.get("resources") or {})
        cand_fp = fp.matches(fingerprint, cand_case.get("resources") or {})
        fingerprint_info = {
            "path": rel(Path(fingerprint_path)),
            "sha256": sha(Path(fingerprint_path)),
            "status": fingerprint.get("status"),
            "reference_matches": ref_fp,
            "candidate_matches": cand_fp,
        }
        if not ref_fp["matches"]:
            cutoff_problems.extend(f"REFERENCE_FINGERPRINT:{p}"
                                   for p in ref_fp["problems"])
        if not cand_fp["matches"]:
            cutoff_problems.extend(f"CANDIDATE_FINGERPRINT:{p}"
                                   for p in cand_fp["problems"])
    else:
        cutoff_problems.append("TARGET_FINGERPRINT_NOT_SUPPLIED")

    result["geometry_identical"] = same_geom
    result["geometry"] = geom_detail
    result["same_method_except_cutoff"] = method["same"]
    result["method"] = method
    result["cutoff_rule_problems"] = cutoff_problems
    result["force_reference"] = {k: v for k, v in ref_case.items() if k != "force"}
    result["force_candidate"] = {k: v for k, v in cand_case.items() if k != "force"}
    result["reference_rerun"] = {
        "input": {"path": rel(reference_rerun), "sha256": sha(reference_rerun)},
        "output": {"path": rel(reference_rerun.with_suffix(".out")),
                   "sha256": sha(reference_rerun.with_suffix(".out"))},
        "resources": {"path": rel(reference_rerun.with_suffix(".resources")),
                      "sha256": sha(reference_rerun.with_suffix(".resources"))},
        "job_id": (ref_case.get("resources") or {}).get("job_id", ""),
        "cutoff_Ry": ref_in["cutoff_Ry"],
    }
    result["environment"] = {"reference": ref_env, "candidate": cand_env,
                             "identical": env_verdict["identical"],
                             "problems": env_verdict["problems"],
                             "hostname_note": env_verdict["hostname_note"]}
    result["fingerprint"] = fingerprint_info

    blocking = list(ref_case["failures"]) + list(cand_case["failures"]) + \
        list(cutoff_problems)
    if not same_geom:
        blocking.append(f"GEOMETRY_DIFFERS:{geom_detail.get('reason')}")
    if not method["same"]:
        blocking.append(f"METHOD_DIFFERS_EXCEPT_CUTOFF:"
                        f"{method['parameter_differences']}")
    if not env_verdict["identical"]:
        blocking.append(f"ENVIRONMENT_DIFFERS:{env_verdict['problems']}")
    if blocking:
        result["status"] = "INVALID"
        result["reason"] = "; ".join(dict.fromkeys(blocking))
        return result

    comparison = base.compare_valid(ref_case, cand_case)
    evaluation = base.evaluate(criteria, comparison)
    result["comparison"] = {k: v for k, v in comparison.items() if k != "per_atom"}
    result["evaluation"] = evaluation
    result["status"] = "PASS" if evaluation["pass"] else "FAIL"
    result["reason"] = None if evaluation["pass"] else "frozen criteria not met"
    return result


def write_detail(result: dict, dest: Path) -> dict:
    """Write the per-atom CSV from the **re-run** reference used in the JSON."""
    if not result.get("comparison"):
        raise CompareError("no comparison to write")
    rerun = (result.get("reference_rerun") or {}).get("input", {}).get("path")
    stored_ref = (result.get("force_reference") or {}).get("input", {}).get("path")
    if not rerun:
        raise CompareError("comparison JSON does not name the reference re-run")
    if stored_ref != rerun:
        raise CompareError(f"reference mismatch: rerun {rerun} != stored {stored_ref}")
    if Path(ROOT / rerun).resolve() == HISTORICAL_REFERENCE.resolve():
        raise CompareError("refusing to write a CSV from the historical reference")
    ref_path = ROOT / rerun
    cand_path = ROOT / result["force_candidate"]["input"]["path"]
    ref_case = _check_case_full(ref_path, role="candidate")
    cand_case = _check_case_full(cand_path, role="candidate")
    detail = base.compare_valid(ref_case, cand_case)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fields = ["atom_index", "element", "Fref_x", "Fref_y", "Fref_z",
              "Fcand_x", "Fcand_y", "Fcand_z", "dFx", "dFy", "dFz",
              "delta_norm", "Fref_norm", "Fcand_norm",
              "reference_cutoff_Ry", "candidate_cutoff_Ry",
              "reference_input_sha256", "candidate_input_sha256"]
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in detail["per_atom"]:
            writer.writerow({**row,
                             "reference_cutoff_Ry": result["reference_cutoff_Ry"],
                             "candidate_cutoff_Ry": result["candidate_cutoff_Ry"],
                             "reference_input_sha256": result["reference_rerun"]["input"]["sha256"],
                             "candidate_input_sha256": result["force_candidate"]["input"]["sha256"]})
    return {"csv": rel(dest), "csv_sha256": sha(dest),
            "n_atoms": len(detail["per_atom"]),
            "per_atom_sha256": _per_atom_sha(detail["per_atom"])}


def _per_atom_sha(per_atom: list) -> str:
    import hashlib
    payload = json.dumps(per_atom, sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()


def _csv_rows(path: Path) -> list:
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def validate_qc(path: Path, *, expected_cutoff: float | None = None,
                fingerprint_path: Path | None = None,
                manifest_cutoff: float | None = None,
                manifest_input_sha: str | None = None,
                manifest_reference_sha: str | None = None,
                detail_path: Path | None = None) -> dict:
    path = Path(path)
    reasons = []
    fingerprint_out = {}
    if not path.exists():
        return {"ok": False, "reasons": ["COMPARISON_FILE_MISSING"],
                "fingerprint": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"ok": False, "reasons": [f"COMPARISON_JSON_INVALID:{exc}"],
                "fingerprint": {}}
    if data.get("kind") != "phase25_force_comparison":
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("status") not in ("PASS", "FAIL"):
        reasons.append(f"COMPARISON_STATUS={data.get('status')}")
    if data.get("criteria_sha256") != EXPECTED_CRITERIA_SHA:
        reasons.append("CRITERIA_SHA_NOT_PHASE22_FROZEN")
    if data.get("reference_cutoff_Ry") != REFERENCE_CUTOFF:
        reasons.append(f"REFERENCE_CUTOFF={data.get('reference_cutoff_Ry')}")
    candidate_cutoff = data.get("candidate_cutoff_Ry")
    if candidate_cutoff not in ALLOWED_CANDIDATES:
        reasons.append(f"CANDIDATE_CUTOFF={candidate_cutoff}")
    if expected_cutoff is not None and candidate_cutoff != expected_cutoff:
        reasons.append(f"CANDIDATE_CUTOFF_DIFFERS_FROM_EXPECTED:{candidate_cutoff}")
    if manifest_cutoff is not None and candidate_cutoff != manifest_cutoff:
        reasons.append(f"CANDIDATE_CUTOFF_DIFFERS_FROM_MANIFEST:{candidate_cutoff}")

    rerun = (data.get("reference_rerun") or {}).get("input") or {}
    rerun_path = rerun.get("path")
    stored_ref = (data.get("force_reference") or {}).get("input", {}).get("path")
    if not rerun_path:
        reasons.append("REFERENCE_RERUN_NOT_RECORDED")
    elif Path(ROOT / rerun_path).resolve() == HISTORICAL_REFERENCE.resolve():
        reasons.append("HISTORICAL_REFERENCE_NOT_A_RERUN")
    elif stored_ref != rerun_path:
        reasons.append(f"REFERENCE_PATH_MISMATCH:{stored_ref}!={rerun_path}")
    if rerun.get("sha256") and rerun_path:
        if not (ROOT / rerun_path).exists():
            reasons.append("REFERENCE_RERUN_INPUT_MISSING")
        elif sha(ROOT / rerun_path) != rerun["sha256"]:
            reasons.append("REFERENCE_RERUN_INPUT_SHA_MISMATCH")
    for key, suffix in (("output", ".out"), ("resources", ".resources")):
        record = (data.get("reference_rerun") or {}).get(key) or {}
        record_path = record.get("path")
        if not record_path:
            reasons.append(f"REFERENCE_RERUN_{key.upper()}_NOT_RECORDED")
        elif not (ROOT / record_path).exists():
            reasons.append(f"REFERENCE_RERUN_{key.upper()}_MISSING")
        elif record.get("sha256") and sha(ROOT / record_path) != record["sha256"]:
            reasons.append(f"REFERENCE_RERUN_{key.upper()}_SHA_MISMATCH")
    if manifest_reference_sha and rerun.get("sha256") != manifest_reference_sha:
        reasons.append("REFERENCE_SHA_DIFFERS_FROM_MANIFEST")

    cand_path = (data.get("force_candidate") or {}).get("input", {}).get("path")
    if not cand_path:
        reasons.append("CANDIDATE_PATH_MISSING")
    else:
        cand_inp = ROOT / cand_path
        if not cand_inp.exists():
            reasons.append("CANDIDATE_INPUT_MISSING")
        elif sha(cand_inp) != (data.get("force_candidate") or {}).get("input", {}).get("sha256"):
            reasons.append("CANDIDATE_INPUT_SHA_MISMATCH")
        if manifest_input_sha and (data.get("force_candidate") or {}).get(
                "input", {}).get("sha256") != manifest_input_sha:
            reasons.append("CANDIDATE_INPUT_SHA_DIFFERS_FROM_MANIFEST")

    if reasons:
        return {"ok": False, "reasons": list(dict.fromkeys(reasons)),
                "fingerprint": fingerprint_out}
    if not rerun_path or not cand_path:
        return {"ok": False, "reasons": reasons or ["PATHS_MISSING"],
                "fingerprint": fingerprint_out}

    # Recompute from raw files, ignoring every stored numeric field.
    ref_path = ROOT / rerun_path
    cand_path_obj = ROOT / cand_path
    try:
        ref_in = base.read_input(ref_path)
        cand_in = base.read_input(cand_path_obj)
    except base.CompareError as exc:
        return {"ok": False, "reasons": [str(exc)], "fingerprint": {}}
    if ref_in["cutoff_Ry"] != REFERENCE_CUTOFF:
        reasons.append(f"REFERENCE_INPUT_CUTOFF={ref_in['cutoff_Ry']}")
    if cand_in["cutoff_Ry"] != candidate_cutoff:
        reasons.append(f"CANDIDATE_INPUT_CUTOFF={cand_in['cutoff_Ry']}")
    same_geom, geom = base.geometry_check(ref_in, cand_in, tol=1e-9)
    if not same_geom:
        reasons.append(f"GEOMETRY_DIFFERS:{geom.get('reason')}")
    method = base.same_method_except_cutoff(ref_in, cand_in)
    if not method["same"]:
        reasons.append(f"METHOD_DIFFERS:{method['parameter_differences']}")

    ref_case = _check_case_full(ref_path, role="candidate")
    cand_case = _check_case_full(cand_path_obj, role="candidate")
    for label, case in (("REFERENCE", ref_case), ("CANDIDATE", cand_case)):
        reasons.extend(f"{label}:{failure}" for failure in case["failures"])
        force = case.get("force") or {}
        if force.get("n_atoms") != UPA_ATOMS:
            reasons.append(f"{label}_ATOMS={force.get('n_atoms')}")
        if not force.get("complete"):
            reasons.append(f"{label}_FORCE_TABLE_INCOMPLETE")
    if not reasons:
        comparison = base.compare_valid(ref_case, cand_case)
        criteria = json.loads(CRITERIA.read_text(encoding="utf-8"))
        evaluation = base.evaluate(criteria, comparison)
        stored = data.get("comparison") or {}
        for key in METRIC_KEYS:
            if stored.get(key) is None:
                reasons.append(f"COMPARISON_FIELD_MISSING:{key}")
                continue
            if abs(float(stored[key]) - float(comparison[key])) > METRIC_TOL[key]:
                reasons.append(f"COMPARISON_FIELD_TAMPERED:{key}")
        stored_eval = data.get("evaluation") or {}
        if bool(stored_eval.get("pass")) != bool(evaluation["pass"]):
            reasons.append("EVALUATION_TAMPERED")
        if data.get("status") != ("PASS" if evaluation["pass"] else "FAIL"):
            reasons.append(f"STATUS_INCONSISTENT:{data.get('status')}")

        if fingerprint_path is not None:
            fingerprint = fp.load(Path(fingerprint_path))
            ref_fp = fp.matches(fingerprint, ref_case.get("resources") or {})
            cand_fp = fp.matches(fingerprint, cand_case.get("resources") or {})
            fingerprint_out = {
                "path": rel(Path(fingerprint_path)),
                "sha256": sha(Path(fingerprint_path)),
                "status": fingerprint.get("status"),
                "reference_matches": ref_fp, "candidate_matches": cand_fp,
            }
            if not ref_fp["matches"]:
                reasons.extend(f"REFERENCE_FINGERPRINT:{p}" for p in ref_fp["problems"])
            if not cand_fp["matches"]:
                reasons.extend(f"CANDIDATE_FINGERPRINT:{p}" for p in cand_fp["problems"])
        else:
            reasons.append("TARGET_FINGERPRINT_NOT_SUPPLIED")

        if detail_path is not None:
            csv_path = Path(detail_path)
            if not csv_path.exists():
                reasons.append("DETAIL_CSV_MISSING")
            else:
                rows = _csv_rows(csv_path)
                if len(rows) != len(comparison["per_atom"]):
                    reasons.append(f"DETAIL_CSV_ROWS={len(rows)}")
                else:
                    for stored_row, recomputed in zip(rows, comparison["per_atom"]):
                        for field in ("Fref_x", "Fref_y", "Fref_z", "Fcand_x",
                                      "Fcand_y", "Fcand_z", "dFx", "dFy", "dFz"):
                            if abs(float(stored_row[field]) - float(recomputed[field])) > 1e-12:
                                reasons.append(f"DETAIL_CSV_TAMPERED:{field}")
                                break
                        if int(stored_row["atom_index"]) != int(recomputed["atom_index"]):
                            reasons.append("DETAIL_CSV_ATOM_ORDER")
                        if stored_row.get("reference_input_sha256") and \
                                stored_row["reference_input_sha256"] != rerun["sha256"]:
                            reasons.append("DETAIL_CSV_REFERENCE_SHA")
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "fingerprint": fingerprint_out,
            "candidate_cutoff_Ry": candidate_cutoff}


def promotion(cutoff: float, evaluation: dict) -> dict:
    passed = bool((evaluation or {}).get("pass"))
    if passed:
        return {"next": "optimizer_screen", "cutoff": cutoff,
                "reason": "cutoff force QC passed"}
    if cutoff == 300.0:
        return {"next": "force_compare", "cutoff": 350.0,
                "reason": "300 Ry failed the frozen criteria"}
    if cutoff == 350.0:
        return {"next": "force_compare", "cutoff": 400.0,
                "reason": "350 Ry failed the frozen criteria"}
    return {"next": "method_reassessment", "cutoff": None,
            "reason": "400 Ry failed the frozen criteria"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("compare")
    p.add_argument("--reference-rerun", required=True)
    p.add_argument("--candidate", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--out", required=True)
    p.add_argument("--detail", default=None)

    p = sub.add_parser("qc")
    p.add_argument("--comparison", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--expected-cutoff", type=float, default=None)
    p.add_argument("--manifest-cutoff", type=float, default=None)
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--manifest-reference-sha", default=None)
    p.add_argument("--detail", default=None)
    p.add_argument("--out", default=None)

    args = ap.parse_args(argv)
    if args.cmd == "compare":
        result = compare(ROOT / args.reference_rerun, ROOT / args.candidate,
                         fingerprint_path=(ROOT / args.fingerprint
                                           if args.fingerprint else None))
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        if args.detail and result.get("comparison"):
            info = write_detail(result, ROOT / args.detail)
            print(json.dumps({"status": result["status"], "csv": info}, indent=2))
        else:
            print(json.dumps({"status": result["status"], "reason": result["reason"],
                              "reference_cutoff_Ry": result["reference_cutoff_Ry"],
                              "candidate_cutoff_Ry": result["candidate_cutoff_Ry"]},
                             indent=2))
        return 0 if result["status"] in ("PASS", "FAIL") else 1
    verdict = validate_qc(
        ROOT / args.comparison,
        expected_cutoff=args.expected_cutoff,
        fingerprint_path=ROOT / args.fingerprint if args.fingerprint else None,
        manifest_cutoff=args.manifest_cutoff,
        manifest_input_sha=args.manifest_input_sha,
        manifest_reference_sha=args.manifest_reference_sha,
        detail_path=ROOT / args.detail if args.detail else None)
    print(json.dumps(verdict, indent=2, ensure_ascii=False))
    if args.out:
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(verdict, indent=2) + "\n", encoding="utf-8")
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
