#!/usr/bin/env python
"""Phase 26 UPA geometry evidence from a PROJECT-resolved trajectory.

A stage counts as *converged* only when all four CP2K criteria are below the
frozen limits **and** every flag is ``YES``, the job completed normally, the
input is neutral 46-atom UPA, the independent final XYZ equals the last
trajectory frame within 1e-8 A, the restart coordinates agree, and the frozen
target build fingerprint matches.

Without a frequency analysis the status is
``GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED``; a stationary point is never claimed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase21_collect_cp2k as collect
import phase23_force_compare as base
import phase24_upa_geometry as p24geo
import phase26_final_frame as frame
import phase26_fingerprint as fp
import phase26_project_artifacts as artifacts
import phase26_resources as res
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
KIND = "phase26_geometry_evidence"
SCHEMA = "phase26-geometry-evidence-v1"
UPA_ATOMS = 46
LIMITS = p24geo.LIMITS
CRITERIA_KEYS = p24geo.CRITERIA_KEYS
FINAL_XYZ_TOLERANCE_A = frame.TOLERANCE_A
RESTART_TOLERANCE_A = p24geo.RESTART_TOLERANCE_A


class GeometryError(Exception):
    pass


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def reference_elements() -> list:
    _, atoms = p24geo.topo.read_xyz(p24geo.REFERENCE_UPA)
    return [a[0] for a in atoms]


def build_evidence(input_path: Path, final_xyz: Path, *,
                   fingerprint_path: Path, expected_cutoff: float | None = None,
                   out: Path | None = None) -> dict:
    input_path = Path(input_path)
    run_dir = input_path.parent
    paths = artifacts.resolve(run_dir, input_path)
    final_xyz = Path(final_xyz)
    reasons = []
    summary = base.read_input(input_path)
    if summary["n_atoms"] != UPA_ATOMS:
        reasons.append(f"ATOMS={summary['n_atoms']}")
    if summary["elements"] != reference_elements():
        reasons.append("ELEMENT_ORDER_DIFFERS")
    if summary["charge"] != "0" or summary["multiplicity"] != "1":
        reasons.append("NOT_NEUTRAL_UPA")
    if not summary.get("run_type", "").upper().startswith("GEO_OPT"):
        reasons.append(f"RUN_TYPE={summary.get('run_type')}")
    if expected_cutoff is not None and summary["cutoff_Ry"] != expected_cutoff:
        reasons.append(f"CUTOFF_DIFFERS:{summary['cutoff_Ry']}")

    output = Path(paths["output"])
    if not output.exists():
        raise GeometryError("stage output missing")
    text = output.read_text(encoding="utf-8", errors="replace")
    record = collect.parse_out(output)
    scf = p24geo.scf_state(text)
    if "PROGRAM ENDED" not in text:
        reasons.append("PROGRAM_DID_NOT_END")
    if any(t in text for t in ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT")):
        reasons.append("ABORTED")
    if record.get("has_input_error"):
        reasons.append("CP2K_INPUT_ERROR")
    if not scf["scf_positive_evidence"]:
        reasons.append("SCF_NO_POSITIVE_EVIDENCE")
    if scf["scf_not_converged_blocks"]:
        reasons.append("SCF_FAILURE")
    exit_code = None
    if Path(paths["exit_code"]).exists():
        try:
            exit_code = int(Path(paths["exit_code"]).read_text(
                encoding="utf-8").strip())
        except ValueError:
            exit_code = None
    if exit_code != 0:
        reasons.append(f"EXIT_CODE={exit_code}")

    trajectory = Path(paths["trajectory"])
    if not trajectory.exists():
        raise GeometryError("trajectory missing")
    traj = frame.read_trajectory(trajectory)
    reasons.extend(traj["problems"])
    if traj["n_frames"] < 2:
        reasons.append("TRAJECTORY_SINGLE_FRAME")
    if traj["n_atoms"] != UPA_ATOMS:
        reasons.append(f"TRAJECTORY_ATOMS={traj['n_atoms']}")
    if not final_xyz.exists():
        raise GeometryError("final XYZ missing")
    single = frame.read_single_frame(final_xyz)
    if len(single["atoms"]) != UPA_ATOMS:
        reasons.append("FINAL_XYZ_ATOMS")
    if [a[0] for a in single["atoms"]] != reference_elements():
        reasons.append("FINAL_XYZ_ELEMENT_ORDER")
    if not all(math.isfinite(v) for a in single["atoms"] for v in a[1:]):
        reasons.append("NON_FINITE_COORDINATE")
    last = traj["frames"][-1]["atoms"] if traj["frames"] else []
    delta = frame.max_delta(last, single["atoms"])
    if delta is None or delta > FINAL_XYZ_TOLERANCE_A:
        reasons.append(f"FINAL_XYZ_NOT_LAST_FRAME:{delta}")
    restart_delta = None
    if Path(paths["restart"]).exists():
        restart_delta = p24geo.max_coord_delta(
            p24geo.restart_coords(Path(paths["restart"])), single["atoms"])
        if restart_delta is None or restart_delta > RESTART_TOLERANCE_A:
            reasons.append(f"RESTART_COORD_DELTA={restart_delta}")

    criteria = record.get("geo_opt_criteria") or {}
    criteria_problems = []
    for key in CRITERIA_KEYS:
        item = criteria.get(key) or {}
        value = item.get("value")
        if value is None:
            criteria_problems.append(f"CRITERION_MISSING:{key}")
        elif value > LIMITS[key]:
            criteria_problems.append(f"CRITERION_OVER_LIMIT:{key}={value}")
        if item.get("converged_flag") is not True:
            criteria_problems.append(f"CRITERION_FLAG_NOT_YES:{key}")
    resources = res.validate(Path(paths["resources"]), run_dir=run_dir)
    reasons.extend(f"RESOURCES:{p}" for p in resources["problems"])
    fields = resources.get("fields") or {}
    if fields.get("input_sha256") and fields["input_sha256"] != sha(input_path):
        reasons.append("RESOURCE_INPUT_SHA_MISMATCH")
    if fields.get("output_sha256") and fields["output_sha256"] != sha(output):
        reasons.append("RESOURCE_OUTPUT_SHA_MISMATCH")
    if fields.get("trajectory_sha256") and \
            fields["trajectory_sha256"] != sha(trajectory):
        reasons.append("RESOURCE_TRAJECTORY_SHA_MISMATCH")
    if fields.get("final_xyz_sha256") and \
            fields["final_xyz_sha256"] != sha(final_xyz):
        reasons.append("RESOURCE_FINAL_XYZ_SHA_MISMATCH")
    if not (resources.get("accounting") or {}).get("verified"):
        reasons.append("SCHEDULER_ACCOUNTING_NOT_VERIFIED")

    match = fp.matches(fp.load(Path(fingerprint_path)), fields)
    if not match["matches"]:
        reasons.extend(f"FINGERPRINT:{p}" for p in match["problems"])
    frequency = p24geo.frequency_state(text)
    converged = bool(not reasons and not criteria_problems and
                     record.get("geo_opt_completed") and
                     not record.get("geo_opt_hit_max_iter"))
    payload = {
        "kind": KIND,
        "phase": PHASE,
        "schema_version": SCHEMA,
        "generated_utc": utc_now(),
        "job_id": fields.get("job_id", ""),
        "project": paths["project"],
        "input": rel(input_path), "input_sha256": sha(input_path),
        "output": rel(output), "output_sha256": sha(output),
        "resources": rel(Path(paths["resources"])),
        "resources_sha256": sha(Path(paths["resources"])),
        "exit_code_path": rel(Path(paths["exit_code"])),
        "exit_code_sha256": sha(Path(paths["exit_code"])),
        "exit_code": exit_code,
        "trajectory": {"path": rel(trajectory), "sha256": sha(trajectory),
                       "n_frames": traj["n_frames"],
                       "last_frame_index": traj["last_frame_index"]},
        "final_xyz": {"path": rel(final_xyz), "sha256": sha(final_xyz),
                      "n_frames": 1, "n_atoms": len(single["atoms"])},
        "restart": {"path": rel(Path(paths["restart"])),
                    "sha256": sha(Path(paths["restart"]))
                    if Path(paths["restart"]).exists() else ""},
        "wfn": {"path": rel(Path(paths["wfn"])),
                "sha256": sha(Path(paths["wfn"]))
                if Path(paths["wfn"]).exists() else ""},
        "n_atoms": len(single["atoms"]),
        "elements_match_reference": [a[0] for a in single["atoms"]] ==
        reference_elements(),
        "coordinates_finite": all(math.isfinite(v) for a in single["atoms"]
                                  for v in a[1:]),
        "max_coord_delta_trajectory_vs_final_A": delta,
        "tolerance_A": FINAL_XYZ_TOLERANCE_A,
        "restart_delta_A": restart_delta,
        "cutoff_Ry": summary["cutoff_Ry"],
        "rel_cutoff_Ry": summary["rel_cutoff_Ry"],
        "criteria": criteria,
        "criteria_problems": criteria_problems,
        "limits": dict(LIMITS),
        "geo_opt_completed": bool(record.get("geo_opt_completed")),
        "geo_opt_hit_max_iter": bool(record.get("geo_opt_hit_max_iter")),
        "scf": scf,
        "frequency_status": frequency.get("frequency_status"),
        "frequency_verified": bool(frequency.get("frequency_verified")),
        "converged": converged,
        "evidence_valid": not reasons,
        "fingerprint": {"path": rel(Path(fingerprint_path)),
                        "sha256": sha(Path(fingerprint_path)),
                        "matches": match},
        "reasons": list(dict.fromkeys(reasons)),
        "note": ("No frequency analysis: a converged GEO_OPT is not a proven "
                 "local minimum."),
    }
    if converged and not payload["frequency_verified"]:
        payload["frequency_status"] = "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED"
    if out is not None:
        dest = Path(out)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n",
                        encoding="utf-8")
    return payload


def validate(path: Path, *, fingerprint_path: Path,
             expected_cutoff: float | None = None) -> dict:
    path = Path(path)
    if not path.exists():
        return {"ok": False, "converged": False, "reasons": ["EVIDENCE_MISSING"]}
    try:
        data = evidence_json.load(path, label="geometry_evidence")
    except evidence_json.EvidenceError as exc:
        return {"ok": False, "converged": False, "reasons": [str(exc)]}
    reasons = []
    if data.get("kind") != KIND:
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("schema_version") != SCHEMA:
        reasons.append(f"WRONG_SCHEMA:{data.get('schema_version')}")
    if fp.load(Path(fingerprint_path)).get("status") != "FROZEN":
        reasons.append("FINGERPRINT_NOT_FROZEN")
    if data.get("n_atoms") != UPA_ATOMS:
        reasons.append(f"ATOMS={data.get('n_atoms')}")
    if not data.get("elements_match_reference"):
        reasons.append("ELEMENT_ORDER")
    if not data.get("coordinates_finite"):
        reasons.append("NON_FINITE_COORDINATE")
    for key, sha_key in (("input", "input_sha256"),
                         ("output", "output_sha256"),
                         ("resources", "resources_sha256"),
                         ("exit_code_path", "exit_code_sha256")):
        value = data.get(key)
        if not value:
            reasons.append(f"{key.upper()}_NOT_RECORDED")
            continue
        target = ROOT / value
        if not target.exists():
            reasons.append(f"{key.upper()}_MISSING")
        elif sha(target) != data.get(sha_key):
            reasons.append(f"{key.upper()}_SHA_CHANGED")
    if reasons:
        return {"ok": False, "converged": False,
                "reasons": list(dict.fromkeys(reasons))}
    fresh = build_evidence(ROOT / data["input"], ROOT / data["final_xyz"]["path"],
                           fingerprint_path=Path(fingerprint_path),
                           expected_cutoff=expected_cutoff)
    if not fresh.get("evidence_valid"):
        reasons.extend(fresh.get("reasons") or ["EVIDENCE_INVALID"])
    for key in ("output_sha256", "trajectory", "final_xyz"):
        if data.get(key) != fresh.get(key):
            reasons.append(f"{key.upper()}_CHANGED")
    if data.get("converged") != fresh.get("converged"):
        reasons.append("CONVERGED_FLAG_CHANGED")
    return {"ok": not reasons, "converged": bool(fresh.get("converged")),
            "reasons": list(dict.fromkeys(reasons)),
            "frequency_verified": bool(fresh.get("frequency_verified")),
            "frequency_status": fresh.get("frequency_status"),
            "final_xyz": fresh.get("final_xyz"),
            "job_id": fresh.get("job_id")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--input", required=True)
    p.add_argument("--final-xyz", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--expected-cutoff", type=float, default=None)
    p.add_argument("--out", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--evidence", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--expected-cutoff", type=float, default=None)
    args = ap.parse_args(argv)
    if args.cmd == "build":
        payload = build_evidence(Path(args.input), Path(args.final_xyz),
                                 fingerprint_path=Path(args.fingerprint),
                                 expected_cutoff=args.expected_cutoff,
                                 out=Path(args.out))
        print(json.dumps({"converged": payload["converged"],
                          "evidence_valid": payload["evidence_valid"],
                          "frequency_status": payload["frequency_status"],
                          "reasons": payload["reasons"]}, indent=2))
        return 0 if payload["evidence_valid"] else 1
    verdict = validate(Path(args.evidence), fingerprint_path=Path(args.fingerprint),
                       expected_cutoff=args.expected_cutoff)
    print(json.dumps(verdict, indent=2, ensure_ascii=True))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
