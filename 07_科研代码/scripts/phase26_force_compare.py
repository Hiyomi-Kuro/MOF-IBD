#!/usr/bin/env python
"""Phase 26 cutoff force comparison on two independently validated runs.

The comparison consumes ``phase26_force_run_qc`` evidence for both sides; it can
never be built from a prepared input, a historical Phase 20 file, or a stored
``evaluation.pass``.  It re-reads both raw outputs, recomputes every per-atom
force component, applies the frozen Phase 22 criteria and writes a CSV that is
later cross-checked cell by cell.

The Phase 22 criteria file is read-only; its SHA-256 is pinned.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base
import phase26_fingerprint as fp
import phase26_force_run_qc as run_qc
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
KIND = "phase26_force_comparison"
SCHEMA = "phase26-force-comparison-v1"
CRITERIA = base.CRITERIA
EXPECTED_CRITERIA_SHA = base.EXPECTED_CRITERIA_SHA
REFERENCE_CUTOFF = 250.0
ALLOWED_CANDIDATES = (300.0, 350.0, 400.0)
UPA_ATOMS = 46
METRIC_KEYS = ("max_component_error_Ha_bohr",
               "rms_component_error_relative_nonzero",
               "force_component_correlation")
METRIC_TOL = {"max_component_error_Ha_bohr": 1e-12,
              "rms_component_error_relative_nonzero": 1e-10,
              "force_component_correlation": 1e-10}
DATA_FILES = fp.DATA_FILES
DATA_KEY = fp.DATA_KEY


class CompareError(Exception):
    pass


def sha(path: Path) -> str:
    return run_qc.sha(path)


def rel(path: Path) -> str:
    return run_qc.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _environment(fields: dict) -> dict:
    return {
        "cluster_identity": fields.get("cluster_identity", ""),
        "scheduler": fields.get("scheduler", ""),
        "scheduler_job_id": fields.get("job_id", ""),
        "hostname": fields.get("hostname", ""),
        "cp2k_version": fields.get("cp2k_version", ""),
        "source_revision": fields.get("cp2k_source_revision", ""),
        "binary_sha256": fields.get("binary_sha256", ""),
        "data_files": {name: fields.get(DATA_KEY[name], "")
                       for name in DATA_FILES},
        "complete": bool(fields.get("cluster_identity") and fields.get("cp2k_version")
                         and fields.get("cp2k_source_revision")
                         and fields.get("binary_sha256")
                         and all(fields.get(DATA_KEY[name]) for name in DATA_FILES)),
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
    return {"identical": not problems, "problems": problems,
            "hostname_note": ("DIFFERENT_NODES_ALLOWED"
                              if a.get("hostname") != b.get("hostname")
                              else "SAME_NODE")}


def _case(input_path: Path) -> dict:
    try:
        return base.check_case(input_path, input_path.with_suffix(".out"),
                               role="candidate")
    except (KeyError, ValueError, IndexError, TypeError) as exc:
        return {"valid": False, "failures": [f"FORCE_TABLE_UNPARSABLE:{exc}"],
                "force": {}, "resources": {}, "run": {},
                "input": {"path": rel(input_path),
                          "sha256": sha(input_path) if input_path.exists() else ""}}


def _fields(path: Path) -> dict:
    import phase26_resources as res
    return res.validate(path, run_dir=path.parent).get("fields") or {}


def compare(reference_qc: Path, candidate_qc: Path, *, fingerprint_path: Path,
            criteria_path: Path = CRITERIA) -> dict:
    reference_qc = Path(reference_qc)
    candidate_qc = Path(candidate_qc)
    criteria_path = Path(criteria_path)
    result = {
        "kind": KIND, "phase": PHASE, "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "reference_qc": rel(reference_qc),
        "reference_qc_sha256": sha(reference_qc) if reference_qc.exists() else "",
        "candidate_qc": rel(candidate_qc),
        "candidate_qc_sha256": sha(candidate_qc) if candidate_qc.exists() else "",
        "criteria_file": rel(criteria_path),
        "criteria_sha256": sha(criteria_path) if criteria_path.exists() else "",
        "status": None, "reason": None, "reference_cutoff_Ry": None,
        "candidate_cutoff_Ry": None, "comparison": None, "evaluation": None,
        "environment": None, "fingerprint": None,
    }
    criteria = {}
    if criteria_path.exists():
        try:
            criteria = evidence_json.load(criteria_path, label="force_criteria")
        except evidence_json.EvidenceError as exc:
            return {**result, "status": "INVALID", "reason": str(exc)}
    audit = base.criteria_audit(criteria_path)
    if audit["problems"]:
        return {**result, "status": "INVALID",
                "reason": "; ".join(audit["problems"])}
    ref_verdict = run_qc.validate(reference_qc, fingerprint_path=Path(fingerprint_path),
                                  expected_cutoff=REFERENCE_CUTOFF)
    cand_verdict = run_qc.validate(candidate_qc, fingerprint_path=Path(fingerprint_path))
    if not ref_verdict["ok"]:
        return {**result, "status": "INVALID",
                "reason": "reference run QC: " + "; ".join(ref_verdict["reasons"])}
    if not cand_verdict["ok"]:
        return {**result, "status": "INVALID",
                "reason": "candidate run QC: " + "; ".join(cand_verdict["reasons"])}
    ref = ref_verdict["payload"]
    cand = cand_verdict["payload"]
    result["reference_cutoff_Ry"] = ref.get("cutoff_Ry")
    result["candidate_cutoff_Ry"] = cand.get("cutoff_Ry")
    if ref.get("cutoff_Ry") != REFERENCE_CUTOFF:
        return {**result, "status": "INVALID",
                "reason": f"reference cutoff {ref.get('cutoff_Ry')}"}
    if cand.get("cutoff_Ry") not in ALLOWED_CANDIDATES:
        return {**result, "status": "INVALID",
                "reason": f"candidate cutoff {cand.get('cutoff_Ry')}"}

    ref_inp = ROOT / ref["input"]
    cand_inp = ROOT / cand["input"]
    ref_in = base.read_input(ref_inp)
    cand_in = base.read_input(cand_inp)
    same_geom, geom = base.geometry_check(ref_in, cand_in, tol=1e-9)
    method = base.same_method_except_cutoff(ref_in, cand_in)
    problems = base.cutoff_rule(ref_in, cand_in)
    if not same_geom:
        problems.append(f"GEOMETRY_DIFFERS:{geom.get('reason')}")
    if not method["same"]:
        problems.append(f"METHOD_DIFFERS_EXCEPT_CUTOFF:"
                        f"{method['parameter_differences']}")
    ref_case = _case(ref_inp)
    cand_case = _case(cand_inp)
    if ref_case.get("failures"):
        problems.extend(f"REFERENCE:{p}" for p in ref_case["failures"])
    if cand_case.get("failures"):
        problems.extend(f"CANDIDATE:{p}" for p in cand_case["failures"])
    for label, case in (("REFERENCE", ref_case), ("CANDIDATE", cand_case)):
        force = case.get("force") or {}
        if force.get("n_atoms") != UPA_ATOMS:
            problems.append(f"{label}_ATOMS={force.get('n_atoms')}")
        if not force.get("complete"):
            problems.append(f"{label}_FORCE_TABLE_INCOMPLETE")
    ref_env = _environment(_fields(ROOT / ref["resources"]))
    cand_env = _environment(_fields(ROOT / cand["resources"]))
    env = _environments_equal(ref_env, cand_env)
    if not env["identical"]:
        problems.append(f"ENVIRONMENT_DIFFERS:{env['problems']}")
    result["environment"] = {"reference": ref_env, "candidate": cand_env,
                             "identical": env["identical"],
                             "problems": env["problems"],
                             "hostname_note": env["hostname_note"]}
    result["geometry"] = geom
    result["geometry_identical"] = same_geom
    result["method"] = method
    result["same_method_except_cutoff"] = method["same"]
    result["cutoff_rule_problems"] = problems
    result["force_reference"] = {k: v for k, v in ref_case.items() if k != "force"}
    result["force_candidate"] = {k: v for k, v in cand_case.items() if k != "force"}
    match = fp.matches(fp.load(Path(fingerprint_path)),
                       _fields(ROOT / ref["resources"]))
    result["fingerprint"] = {"path": rel(Path(fingerprint_path)),
                             "sha256": sha(Path(fingerprint_path)),
                             "reference_matches": match,
                             "status": fp.load(Path(fingerprint_path)).get("status")}
    if not match["matches"]:
        problems.extend(f"FINGERPRINT:{p}" for p in match["problems"])
    if problems:
        return {**result, "status": "INVALID",
                "reason": "; ".join(dict.fromkeys(problems))}

    comparison = base.compare_valid(ref_case, cand_case)
    evaluation = base.evaluate(criteria, comparison)
    result["comparison"] = {k: v for k, v in comparison.items() if k != "per_atom"}
    result["evaluation"] = evaluation
    result["status"] = "PASS" if evaluation["pass"] else "FAIL"
    result["reason"] = None if evaluation["pass"] else "frozen criteria not met"
    return result


def write_detail(result: dict, dest: Path) -> dict:
    if not result.get("comparison"):
        raise CompareError("no comparison to write")
    ref_path = ROOT / result["force_reference"]["input"]["path"]
    cand_path = ROOT / result["force_candidate"]["input"]["path"]
    ref_case = _case(ref_path)
    cand_case = _case(cand_path)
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
                             "reference_input_sha256":
                                 result["force_reference"]["input"]["sha256"],
                             "candidate_input_sha256":
                                 result["force_candidate"]["input"]["sha256"]})
    return {"csv": rel(dest), "csv_sha256": sha(dest),
            "n_atoms": len(detail["per_atom"])}


def validate_qc(path: Path, *, fingerprint_path: Path,
                expected_cutoff: float | None = None,
                manifest_input_sha: str | None = None,
                manifest_reference_sha: str | None = None,
                detail_path: Path | None = None) -> dict:
    path = Path(path)
    reasons = []
    if not path.exists():
        return {"ok": False, "reasons": ["COMPARISON_FILE_MISSING"]}
    try:
        data = evidence_json.load(path, label="force_comparison")
    except evidence_json.EvidenceError as exc:
        return {"ok": False, "reasons": [str(exc)]}
    if data.get("kind") != KIND:
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("schema_version") != SCHEMA:
        reasons.append(f"WRONG_SCHEMA:{data.get('schema_version')}")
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
    for key, sha_key in (("reference_qc", "reference_qc_sha256"),
                         ("candidate_qc", "candidate_qc_sha256")):
        value = data.get(key)
        if not value:
            reasons.append(f"{key.upper()}_MISSING")
        elif not (ROOT / value).exists():
            reasons.append(f"{key.upper()}_FILE_MISSING")
        elif sha(ROOT / value) != data.get(sha_key):
            reasons.append(f"{key.upper()}_SHA_CHANGED")
    if reasons:
        return {"ok": False, "reasons": list(dict.fromkeys(reasons))}

    fresh = compare(ROOT / data["reference_qc"], ROOT / data["candidate_qc"],
                    fingerprint_path=Path(fingerprint_path))
    if fresh.get("status") != data.get("status"):
        reasons.append(f"STATUS_INCONSISTENT:{data.get('status')}->{fresh.get('status')}")
    if fresh.get("status") == "INVALID":
        reasons.append(f"RECOMPUTED_INVALID:{fresh.get('reason')}")
    stored = data.get("comparison") or {}
    if fresh.get("comparison"):
        for key in METRIC_KEYS:
            if stored.get(key) is None:
                reasons.append(f"COMPARISON_FIELD_MISSING:{key}")
            elif abs(float(stored[key]) - float(fresh["comparison"][key])) > \
                    METRIC_TOL[key]:
                reasons.append(f"COMPARISON_FIELD_TAMPERED:{key}")
        if bool((data.get("evaluation") or {}).get("pass")) != \
                bool((fresh.get("evaluation") or {}).get("pass")):
            reasons.append("EVALUATION_TAMPERED")
        if (fresh.get("evaluation") or {}).get("pass") is not True:
            reasons.append("CUTOFF_CRITERIA_NOT_MET")
    elif fresh.get("reason"):
        reasons.append(f"RECOMPUTED:{fresh['reason']}")
    if manifest_input_sha and (data.get("force_candidate") or {}).get(
            "input", {}).get("sha256") != manifest_input_sha:
        reasons.append("CANDIDATE_INPUT_SHA_DIFFERS_FROM_MANIFEST")
    if manifest_reference_sha and (data.get("force_reference") or {}).get(
            "input", {}).get("sha256") != manifest_reference_sha:
        reasons.append("REFERENCE_INPUT_SHA_DIFFERS_FROM_MANIFEST")
    if detail_path is not None:
        csv_path = Path(detail_path)
        if not csv_path.exists():
            reasons.append("DETAIL_CSV_MISSING")
        else:
            with csv_path.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            if fresh.get("comparison"):
                ref_case = _case(ROOT / fresh["force_reference"]["input"]["path"])
                cand_case = _case(ROOT / fresh["force_candidate"]["input"]["path"])
                detail = base.compare_valid(ref_case, cand_case)
                if len(rows) != len(detail["per_atom"]):
                    reasons.append(f"DETAIL_CSV_ROWS={len(rows)}")
                else:
                    for stored_row, recomputed in zip(rows, detail["per_atom"]):
                        for field in ("Fref_x", "Fref_y", "Fref_z", "Fcand_x",
                                      "Fcand_y", "Fcand_z", "dFx", "dFy", "dFz"):
                            if abs(float(stored_row[field]) -
                                   float(recomputed[field])) > 1e-12:
                                reasons.append(f"DETAIL_CSV_TAMPERED:{field}")
                                break
                        if int(stored_row["atom_index"]) != int(recomputed["atom_index"]):
                            reasons.append("DETAIL_CSV_ATOM_ORDER")
                        if stored_row.get("reference_input_sha256") and \
                                stored_row["reference_input_sha256"] != \
                                fresh["force_reference"]["input"]["sha256"]:
                            reasons.append("DETAIL_CSV_REFERENCE_SHA")
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "candidate_cutoff_Ry": candidate_cutoff}


def promotion(cutoff: float, evaluation: dict) -> dict:
    if bool((evaluation or {}).get("pass")):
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
    p.add_argument("--reference-qc", required=True)
    p.add_argument("--candidate-qc", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--detail", default=None)
    p = sub.add_parser("qc")
    p.add_argument("--comparison", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--expected-cutoff", type=float, default=None)
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--manifest-reference-sha", default=None)
    p.add_argument("--detail", default=None)
    p.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    if args.cmd == "compare":
        result = compare(Path(args.reference_qc), Path(args.candidate_qc),
                         fingerprint_path=Path(args.fingerprint))
        dest = Path(args.out)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n",
                        encoding="utf-8")
        info = None
        if args.detail and result.get("comparison"):
            info = write_detail(result, Path(args.detail))
        print(json.dumps({"status": result["status"], "reason": result["reason"],
                          "reference_cutoff_Ry": result["reference_cutoff_Ry"],
                          "candidate_cutoff_Ry": result["candidate_cutoff_Ry"],
                          "detail": info}, indent=2))
        return 0 if result["status"] in ("PASS", "FAIL") else 1
    verdict = validate_qc(Path(args.comparison),
                          fingerprint_path=Path(args.fingerprint),
                          expected_cutoff=args.expected_cutoff,
                          manifest_input_sha=args.manifest_input_sha,
                          manifest_reference_sha=args.manifest_reference_sha,
                          detail_path=Path(args.detail) if args.detail else None)
    if args.out:
        dest = Path(args.out)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(verdict, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(verdict, indent=2, ensure_ascii=True))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
