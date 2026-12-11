#!/usr/bin/env python
"""Phase 24 cutoff force comparison with raw-file re-validation.

Phase 23's ``build_cutoff_force_qc`` trusted the stored comparison JSON: it read
``evaluation.pass`` and copied the numbers.  A stale or hand-edited comparison
could therefore promote the 46-atom group.

Phase 24 recomputes everything from the raw CP2K artefacts:

* the frozen Phase 22 criteria file (SHA pinned, thresholds re-read);
* the 250 Ry reference input / output / resources;
* the candidate input / output / resources / exit code;
* the per-atom force tables and all three frozen metrics.

Then it compares the recomputed numbers with the stored JSON.  Any mismatch is
``INVALID``; a passing comparison is only promotable when the two runs can be
shown to share the same CP2K binary and data fingerprint.  The historical Phase
20 250 Ry record does not contain those SHAs, so by default the verdict is
``INVALID_REFERENCE_ENVIRONMENT_UNVERIFIED`` and a Phase 24 250 Ry re-run under
the same build is required.  The Phase 22 criteria file is never written.

Usage
-----
    python phase24_force_compare.py compare --candidate <inp>
    python phase24_force_compare.py qc --comparison <json> [--manifest-cutoff 300]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase23_force_compare as base

ROOT = Path(__file__).resolve().parents[2]
PHASE = 24
REFERENCE_INP = base.REFERENCE_INP
CRITERIA = base.CRITERIA
EXPECTED_CRITERIA_SHA = base.EXPECTED_CRITERIA_SHA
EXPECTED_THRESHOLDS = base.EXPECTED_THRESHOLDS
ALLOWED_CANDIDATES = base.ALLOWED_CANDIDATES
REFERENCE_CUTOFF = base.REFERENCE_CUTOFF
OUTDIR = ROOT / "03_UPA分子研究/Phase24_UPA_QM/forces"
DATA_FILES = ("BASIS_MOLOPT", "BASIS_MOLOPT_UCL", "GTH_POTENTIALS", "dftd3.dat")
ENV_FIELDS = ("cp2k_version", "cp2k_source_revision", "binary_sha256",
              "CP2K_DATA_DIR")

HISTORICAL_REFERENCE = (ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/"
                        "upa_neutral_c1_force250.inp")
METRIC_KEYS = ("max_component_error_Ha_bohr",
               "rms_component_error_relative_nonzero",
               "force_component_correlation")
METRIC_TOL = {"max_component_error_Ha_bohr": 1e-12,
              "rms_component_error_relative_nonzero": 1e-10,
              "force_component_correlation": 1e-10}


class CompareError(Exception):
    """Caller error, never a scientific verdict."""


def sha(path: Path) -> str:
    return base.sha(path)


def rel(path: Path) -> str:
    return base.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fingerprint(resources: dict) -> dict:
    return {name: resources.get(f"data_{name.replace('.', '_')}_sha256", "")
            for name in DATA_FILES}


def environment(resources: dict) -> dict:
    return {
        "cp2k_version": resources.get("cp2k_version", ""),
        "cp2k_source_revision": resources.get("cp2k_source_revision", ""),
        "binary_sha256": resources.get("binary_sha256", ""),
        "data_fingerprint": fingerprint(resources),
        "data_dir": resources.get("CP2K_DATA_DIR", ""),
        "hostname": resources.get("hostname", ""),
        "scheduler": resources.get("scheduler", ""),
        "scheduler_job_id": resources.get("job_id", ""),
        "complete": bool(resources.get("cp2k_version")
                         and resources.get("binary_sha256")
                         and all(fingerprint(resources).values())),
    }


def environment_identical(a: dict, b: dict) -> dict:
    problems = []
    if not a.get("complete") or not b.get("complete"):
        problems.append("FINGERPRINT_INCOMPLETE")
    for key in ("cp2k_version", "cp2k_source_revision", "binary_sha256"):
        if a.get(key) and b.get(key) and a[key] != b[key]:
            problems.append(f"DIFFERS:{key}")
    if a.get("data_fingerprint") and b.get("data_fingerprint"):
        for name in DATA_FILES:
            left = (a["data_fingerprint"] or {}).get(name, "")
            right = (b["data_fingerprint"] or {}).get(name, "")
            if left and right and left != right:
                problems.append(f"DIFFERS:data_{name}")
    return {"identical": not problems, "problems": problems}


def rank_environment(resources: dict) -> dict:
    """Environment of one run, with the historical gaps named explicitly."""
    env = environment(resources)
    missing = [k for k in ENV_FIELDS if not resources.get(k)]
    if any(not v for v in env["data_fingerprint"].values()):
        missing.append("data_fingerprint")
    env["missing_fields"] = missing
    env["historical_gap"] = bool(missing)
    return env


# --------------------------------------------------------------------------
# comparison
# --------------------------------------------------------------------------
def compare(reference: Path = REFERENCE_INP, candidate: Path | None = None,
            criteria_path: Path = CRITERIA,
            reference_rerun: Path | None = None) -> dict:
    reference = Path(reference)
    criteria_path = Path(criteria_path)
    # The frozen criteria record the *historical* Phase 20 reference output SHA.
    # A declared Phase 24 250 Ry re-run has a different output by construction, so
    # that particular comparison only applies to the historical file.
    is_historical = reference.resolve() == HISTORICAL_REFERENCE.resolve()
    audit = base.criteria_audit(
        criteria_path, reference.with_suffix(".out") if is_historical else None)
    result = {
        "kind": "phase24_force_comparison",
        "phase": PHASE,
        "generated_utc": utc_now(),
        "reference_input": rel(reference),
        "reference_is_historical_phase20": is_historical,
        "reference_output": rel(reference.with_suffix(".out")),
        "criteria_file": rel(criteria_path),
        "criteria_sha256": sha(criteria_path) if criteria_path.exists() else "",
        "criteria_audit": {k: audit.get(k) for k in
                           ("sha_matches_phase23_audit_constant",
                            "thresholds_unchanged", "frozen_utc")},
        "reference_cutoff_Ry": None,
        "candidate_cutoff_Ry": None,
        "reference_rerun": rel(reference_rerun) if reference_rerun else None,
        "status": None,
        "reason": None,
        "comparison": None,
        "evaluation": None,
        "environment": None,
    }
    if audit["problems"]:
        result["status"] = "INVALID"
        result["reason"] = "; ".join(audit["problems"])
        return result
    if candidate is None or not Path(candidate).exists():
        result["status"] = "NOT_RUN"
        result["reason"] = "candidate input absent"
        return result
    candidate = Path(candidate)
    if not candidate.with_suffix(".out").exists():
        result["status"] = "NOT_RUN"
        result["reason"] = ("candidate output absent; the input is a prepared job, "
                            "not a precision check")
        try:
            result["reference_cutoff_Ry"] = base.read_input(reference)["cutoff_Ry"]
            result["candidate_cutoff_Ry"] = base.read_input(candidate)["cutoff_Ry"]
        except base.CompareError:
            pass
        return result

    criteria = json.loads(criteria_path.read_text(encoding="utf-8"))
    ref_in = base.read_input(reference)
    cand_in = base.read_input(candidate)
    result["reference_cutoff_Ry"] = ref_in["cutoff_Ry"]
    result["candidate_cutoff_Ry"] = cand_in["cutoff_Ry"]

    same_geom, geom_detail = base.geometry_check(ref_in, cand_in)
    method = base.same_method_except_cutoff(ref_in, cand_in)
    cutoff_problems = base.cutoff_rule(ref_in, cand_in)

    ref_case = base.check_case(reference, reference.with_suffix(".out"),
                               role="reference", criteria=criteria)
    cand_case = base.check_case(candidate, candidate.with_suffix(".out"),
                                role="candidate")
    ref_env = rank_environment(ref_case.get("resources") or {})
    cand_env = rank_environment(cand_case.get("resources") or {})
    if reference_rerun is not None:
        rerun = Path(reference_rerun)
        if not rerun.exists():
            cutoff_problems.append("REFERENCE_RERUN_INPUT_MISSING")
        else:
            rerun_case = base.check_case(rerun, rerun.with_suffix(".out"),
                                         role="candidate")
            ref_env = rank_environment(rerun_case.get("resources") or {})
            ref_case = rerun_case
            result["reference_rerun"] = rel(rerun)
    env_verdict = environment_identical(ref_env, cand_env)

    result["geometry_identical"] = same_geom
    result["geometry"] = geom_detail
    result["same_method_except_cutoff"] = method["same"]
    result["method"] = method
    result["cutoff_rule_problems"] = cutoff_problems
    result["force_reference"] = {k: v for k, v in ref_case.items() if k != "force"}
    result["force_candidate"] = {k: v for k, v in cand_case.items() if k != "force"}
    result["environment"] = {"reference": ref_env, "candidate": cand_env,
                             "identical": env_verdict["identical"],
                             "problems": env_verdict["problems"],
                             "note": ("A historical run without binary/data SHAs cannot "
                                      "prove that a cutoff difference alone caused a "
                                      "force difference; re-run the reference on the "
                                      "same build under the Phase 24 protocol.")}

    blocking = list(ref_case["failures"]) + list(cand_case["failures"]) + \
        list(cutoff_problems)
    if not same_geom:
        blocking.append(f"GEOMETRY_DIFFERS:{geom_detail.get('reason')}")
    if not method["same"]:
        blocking.append(f"METHOD_DIFFERS_EXCEPT_CUTOFF:{method['parameter_differences']}")
    if not ref_env["complete"] or not cand_env["complete"]:
        blocking.append("ENVIRONMENT_FINGERPRINT_INCOMPLETE")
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


def write_detail(result: dict, dest: Path) -> None:
    """Per-atom force table, recomputed through the same code path as the JSON."""
    if not result.get("comparison"):
        return
    import csv
    ref_path = ROOT / result["reference_input"]
    cand_in = ROOT / result["force_candidate"]["input"]["path"]
    ref_case = base.check_case(ref_path, ref_path.with_suffix(".out"), role="reference")
    cand_case = base.check_case(cand_in, cand_in.with_suffix(".out"), role="candidate")
    detail = base.compare_valid(ref_case, cand_case)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fields = ["atom_index", "element", "Fref_x", "Fref_y", "Fref_z",
              "Fcand_x", "Fcand_y", "Fcand_z", "dFx", "dFy", "dFz",
              "delta_norm", "Fref_norm", "Fcand_norm",
              "reference_cutoff_Ry", "candidate_cutoff_Ry"]
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for row in detail["per_atom"]:
            w.writerow({**row,
                        "reference_cutoff_Ry": result["reference_cutoff_Ry"],
                        "candidate_cutoff_Ry": result["candidate_cutoff_Ry"]})


# --------------------------------------------------------------------------
# QC re-validation (the gate uses this; it never trusts evaluation.pass)
# --------------------------------------------------------------------------
def recompute(data: dict) -> dict:
    """Rebuild the aggregate comparison from the raw files named in ``data``."""
    ref = data.get("force_reference") or {}
    cand = data.get("force_candidate") or {}
    ref_in = ref.get("input", {}).get("path")
    cand_in = cand.get("input", {}).get("path")
    if not ref_in or not cand_in:
        raise CompareError("comparison JSON does not name both inputs")
    ref_path = ROOT / ref_in
    cand_path = ROOT / cand_in
    ref_case = base.check_case(ref_path, ref_path.with_suffix(".out"), role="reference")
    cand_case = base.check_case(cand_path, cand_path.with_suffix(".out"), role="candidate")
    if not ref_case["valid"] or not cand_case["valid"]:
        return {"valid": False,
                "failures": [f"REFERENCE:{ref_case['failures']}",
                             f"CANDIDATE:{cand_case['failures']}"]}
    comparison = base.compare_valid(ref_case, cand_case)
    criteria = json.loads(CRITERIA.read_text(encoding="utf-8"))
    evaluation = base.evaluate(criteria, comparison)
    return {"valid": True, "comparison": comparison, "evaluation": evaluation,
            "reference_resources": ref_case.get("resources") or {},
            "candidate_resources": cand_case.get("resources") or {},
            "reference_case": ref_case, "candidate_case": cand_case}


def validate_cutoff_qc(path: Path, *, expected_cutoff: float | None = None,
                       manifest_cutoff: float | None = None,
                       manifest_input_sha: str | None = None) -> dict:
    """Re-derive a cutoff verdict.  A wrapper QC is only a pointer + a digest."""
    path = Path(path)
    if not path.exists():
        return {"ok": False, "reasons": ["CUTOFF_QC_FILE_MISSING"],
                "evidence_sha256": "", "evidence": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    kind = data.get("kind")
    if kind not in ("cutoff_force_qc", "phase24_force_comparison"):
        return {"ok": False, "reasons": ["WRONG_EVIDENCE_KIND"],
                "evidence_sha256": sha(path), "evidence": data}

    if kind == "cutoff_force_qc":
        reasons = []
        if data.get("status") != "PASS":
            reasons.append(f"QC_STATUS={data.get('status')}")
        comp_ref = data.get("comparison")
        candidate_cutoff = data.get("candidate_cutoff_Ry")
        inner = {}
        if not comp_ref:
            reasons.append("QC_COMPARISON_PATH_MISSING")
        else:
            comp_path = ROOT / comp_ref
            if not comp_path.exists():
                reasons.append("QC_COMPARISON_FILE_MISSING")
            elif data.get("comparison_sha256") and \
                    sha(comp_path) != data["comparison_sha256"]:
                reasons.append("QC_COMPARISON_SHA_MISMATCH")
            else:
                inner = validate_cutoff_qc(comp_path, expected_cutoff=expected_cutoff,
                                           manifest_cutoff=manifest_cutoff,
                                           manifest_input_sha=manifest_input_sha)
                if not inner["ok"]:
                    reasons.extend(f"INNER:{r}" for r in inner["reasons"])
                inner_cutoff = inner.get("candidate_cutoff_Ry")
                if inner_cutoff is not None:
                    if candidate_cutoff not in (None, inner_cutoff):
                        reasons.append("QC_CUTOFF_DIFFERS_FROM_COMPARISON")
                    candidate_cutoff = inner_cutoff
        return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
                "evidence_sha256": sha(path), "evidence": data,
                "candidate_cutoff_Ry": candidate_cutoff}

    reasons = []
    if data.get("status") != "PASS":
        reasons.append(f"COMPARISON_STATUS={data.get('status')}")
    if data.get("criteria_sha256") != EXPECTED_CRITERIA_SHA:
        reasons.append("CRITERIA_SHA_NOT_FROZEN_PHASE22")
    if data.get("reference_cutoff_Ry") != REFERENCE_CUTOFF:
        reasons.append("REFERENCE_CUTOFF_NOT_250")
    candidate_cutoff = data.get("candidate_cutoff_Ry")
    if candidate_cutoff not in ALLOWED_CANDIDATES:
        reasons.append(f"CANDIDATE_CUTOFF_NOT_ALLOWED:{candidate_cutoff}")
    if expected_cutoff is not None and candidate_cutoff != expected_cutoff:
        reasons.append(f"QC_FOR_{candidate_cutoff}_NOT_{expected_cutoff}")
    if manifest_cutoff is not None and candidate_cutoff != manifest_cutoff:
        reasons.append(f"QC_CUTOFF_{candidate_cutoff}_DIFFERS_FROM_MANIFEST_{manifest_cutoff}")

    try:
        recomputed = recompute(data)
    except CompareError as exc:
        return {"ok": False, "reasons": [f"RECOMPUTE_FAILED:{exc}"],
                "evidence_sha256": sha(path), "evidence": data,
                "candidate_cutoff_Ry": candidate_cutoff}
    if not recomputed["valid"]:
        reasons.extend(recomputed["failures"])
    else:
        stored = data.get("comparison") or {}
        fresh = {k: v for k, v in recomputed["comparison"].items()
                 if k != "per_atom"}
        for key in METRIC_KEYS:
            if stored.get(key) is None or fresh.get(key) is None:
                reasons.append(f"COMPARISON_FIELD_MISSING:{key}")
                continue
            if abs(stored[key] - fresh[key]) > METRIC_TOL[key]:
                reasons.append(f"COMPARISON_FIELD_TAMPERED:{key}")
        if not recomputed["evaluation"]["pass"]:
            reasons.append("FROZEN_CRITERIA_NOT_MET_ON_RECOMPUTE")
        ref_env = rank_environment(recomputed["reference_resources"])
        cand_env = rank_environment(recomputed["candidate_resources"])
        env = environment_identical(ref_env, cand_env)
        if not ref_env["complete"] or not cand_env["complete"]:
            reasons.append("REFERENCE_ENVIRONMENT_FINGERPRINT_INCOMPLETE")
        if not env["identical"]:
            reasons.append(f"ENVIRONMENT_DIFFERS:{env['problems']}")
        tried = ROOT / data.get("reference_input", "")
        if tried.resolve() == HISTORICAL_REFERENCE.resolve() and \
                not data.get("reference_rerun"):
            reasons.append("HISTORICAL_REFERENCE_NEEDS_RERUN")
        for name, value in (("reference_input", data.get("reference_input")),
                            ("criteria_file", data.get("criteria_file"))):
            if not value or not (ROOT / value).exists():
                reasons.append(f"{name.upper()}_MISSING")
        cand_case = recomputed["candidate_case"]
        if cand_case.get("n_atoms") != 46:
            reasons.append(f"CANDIDATE_ATOMS={cand_case.get('n_atoms')}")
        if cand_case.get("exit_code") != 0:
            reasons.append(f"CANDIDATE_EXIT_CODE={cand_case.get('exit_code')}")
        if not (cand_case.get("force") or {}).get("complete"):
            reasons.append("CANDIDATE_FORCE_TABLE_INCOMPLETE")
        if not (cand_case.get("run") or {}).get("program_ended"):
            reasons.append("CANDIDATE_PROGRAM_DID_NOT_END")
        if not (cand_case.get("run") or {}).get("scf_converged"):
            reasons.append("CANDIDATE_SCF_NOT_CONVERGED")
        cand_in_sha = (cand_case.get("input") or {}).get("sha256")
        if manifest_input_sha and cand_in_sha and cand_in_sha != manifest_input_sha:
            reasons.append("CANDIDATE_INPUT_SHA_DIFFERS_FROM_MANIFEST")
        if not cand_env.get("scheduler_job_id") or \
                cand_env["scheduler_job_id"] in ("none", "UNKNOWN"):
            reasons.append("CANDIDATE_SCHEDULER_JOB_ID_MISSING")

    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "evidence_sha256": sha(path), "evidence": data,
            "candidate_cutoff_Ry": candidate_cutoff}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("compare", help="run the cutoff comparison from raw files")
    p.add_argument("--reference", default=str(REFERENCE_INP.relative_to(ROOT)))
    p.add_argument("--candidate", required=True)
    p.add_argument("--reference-rerun", default=None)
    p.add_argument("--criteria", default=str(CRITERIA.relative_to(ROOT)))
    p.add_argument("--json", default=str((OUTDIR / "force_cutoff_comparison.json")
                                         .relative_to(ROOT)))
    p.add_argument("--csv", default=str((OUTDIR / "force_cutoff_per_atom.csv")
                                        .relative_to(ROOT)))

    p = sub.add_parser("qc", help="re-validate a comparison JSON from raw files")
    p.add_argument("--comparison", required=True)
    p.add_argument("--manifest-cutoff", type=float, default=None)
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--out", default=None)

    args = ap.parse_args(argv)
    if args.cmd == "compare":
        result = compare(ROOT / args.reference, ROOT / args.candidate,
                         ROOT / args.criteria,
                         ROOT / args.reference_rerun if args.reference_rerun else None)
        dest = ROOT / args.json
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        if result["status"] == "PASS":
            write_detail(result, ROOT / args.csv)
        print(json.dumps({"status": result["status"], "reason": result["reason"],
                          "reference_cutoff_Ry": result["reference_cutoff_Ry"],
                          "candidate_cutoff_Ry": result["candidate_cutoff_Ry"]},
                         indent=2))
        return 0 if result["status"] in ("PASS", "FAIL", "NOT_RUN") else 1
    verdict = validate_cutoff_qc(ROOT / args.comparison,
                                 manifest_cutoff=args.manifest_cutoff,
                                 manifest_input_sha=args.manifest_input_sha)
    if args.out:
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = {"kind": "cutoff_force_qc", "phase": PHASE,
                   "generated_utc": utc_now(),
                   "comparison": rel(ROOT / args.comparison),
                   "comparison_sha256": verdict["evidence_sha256"],
                   "status": "PASS" if verdict["ok"] else "FAIL",
                   "reasons": verdict["reasons"],
                   "candidate_cutoff_Ry": verdict.get("candidate_cutoff_Ry"),
                   "criteria_sha256": (verdict.get("evidence") or {})
                   .get("criteria_sha256")}
        dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"ok": verdict["ok"], "reasons": verdict["reasons"],
                      "evidence_sha256": verdict["evidence_sha256"]}, indent=2))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
