#!/usr/bin/env python
"""Phase 25 UPA geometry evidence: trajectory -> independent single final frame.

Phase 24 fixed the extraction logic (trajectory parsing, single-frame write,
restart comparison).  Phase 25 reuses that parser but performs its **own**
validation by reopening every referenced file and recomputing the four GEO_OPT
criteria, the atom order, the last-frame identity and the build fingerprint.

A run only counts as converged when all of the following hold:

* exit code 0, ``PROGRAM ENDED``, no abort, positive SCF convergence evidence;
* the four CP2K convergence flags are ``YES`` and all four values are below the
  frozen limits (MAX_DR 3.0e-3, RMS_DR 1.5e-3, MAX_FORCE 4.5e-4,
  RMS_FORCE 3.0e-4);
* 46 atoms in the reference element order, finite coordinates;
* ``final_converged.xyz`` is an independent single frame whose coordinates equal
  the last trajectory frame within 1e-8 A;
* restart coordinates agree with the final frame;
* the run record matches the frozen target build fingerprint.

No frequency analysis means ``GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED``; it is
never described as a proven local minimum.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase24_upa_geometry as base
import phase25_fingerprint as fp

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
UPA_ATOMS = 46
REFERENCE_UPA = base.REFERENCE_UPA
REFERENCE_UPA_SHA = base.REFERENCE_UPA_SHA
LIMITS = base.LIMITS
CRITERIA_KEYS = ("max_dr", "rms_dr", "max_force", "rms_force")
FINAL_XYZ_TOLERANCE_A = base.FINAL_XYZ_TOLERANCE_A
RESTART_TOLERANCE_A = base.RESTART_TOLERANCE_A


class GeometryError(Exception):
    pass


def sha(path: Path) -> str:
    return base.sha(path)


def rel(path: Path) -> str:
    return base.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def reference_elements() -> list:
    _, atoms = base.topo.read_xyz(REFERENCE_UPA)
    return [a[0] for a in atoms]


def extract_final_frame(trajectory: Path, dest: Path,
                        *, expected_atoms: int = UPA_ATOMS) -> dict:
    traj = base.read_trajectory(trajectory)
    if traj["problems"]:
        raise GeometryError("; ".join(traj["problems"]))
    if traj["n_atoms"] != expected_atoms:
        raise GeometryError(f"trajectory has {traj['n_atoms']} atoms, expected "
                            f"{expected_atoms}")
    if traj["n_frames"] < 2:
        raise GeometryError("trajectory has fewer than two frames; a single "
                            "frame is not a trajectory")
    last = traj["frames"][-1]["atoms"]
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    base.write_single_frame(dest, last, f"Phase 25 final frame extracted from "
                                        f"{rel(trajectory)} (SHA-256 {traj['sha256']})")
    single = base.read_single_frame(dest)
    delta = base.max_coord_delta(last, single["atoms"])
    if delta is None or delta > FINAL_XYZ_TOLERANCE_A:
        raise GeometryError(f"extracted frame differs from the last frame by {delta} A")
    return {
        "kind": "phase25_final_frame",
        "phase": PHASE,
        "trajectory": {"path": rel(trajectory), "sha256": traj["sha256"],
                       "n_frames": traj["n_frames"],
                       "last_frame_index": traj["last_frame_index"]},
        "final_xyz": {"path": rel(dest), "sha256": single["sha256"],
                      "n_frames": single["n_frames"],
                      "n_atoms": len(single["atoms"])},
        "max_coord_delta_A": delta,
        "tolerance_A": FINAL_XYZ_TOLERANCE_A,
    }


def build_evidence(inp: Path, final_xyz: Path, *, evidence_out: Path | None = None,
                   fingerprint_path: Path | None = None,
                   expected_cutoff: float | None = None) -> dict:
    """Build evidence with the Phase 24 fixed extractor, then add Phase 25 fields."""
    inp = Path(inp)
    final_xyz = Path(final_xyz)
    evidence = base.build_evidence(inp, final_xyz)
    evidence["kind"] = "phase25_geometry_evidence"
    evidence["phase"] = PHASE
    evidence["generated_by"] = "phase25_upa_geometry.build_evidence"
    evidence["generated_utc"] = utc_now()
    evidence["reference_geometry"] = {"path": rel(REFERENCE_UPA),
                                      "sha256": sha(REFERENCE_UPA),
                                      "expected_sha256": REFERENCE_UPA_SHA}
    evidence["limits"] = dict(LIMITS)
    evidence["converged"] = bool(
        evidence.get("criteria_pass") and evidence.get("criteria_flags_pass")
        and evidence.get("n_atoms") == UPA_ATOMS
        and evidence.get("elements_match_reference")
        and evidence.get("coordinates_finite")
        and evidence.get("trajectory_last_frame_coordinates_equal_final_xyz")
        and (evidence.get("max_coord_delta_trajectory_vs_final_A") or 9) <=
        FINAL_XYZ_TOLERANCE_A)
    if fingerprint_path is not None:
        fingerprint = fp.load(Path(fingerprint_path))
        verdict = fp.matches(fingerprint, base.read_resources(inp.with_suffix(".resources")))
        evidence["fingerprint"] = {
            "path": rel(Path(fingerprint_path)),
            "sha256": sha(Path(fingerprint_path)),
            "status": fingerprint.get("status"),
            "matches": verdict,
            "expected_cutoff_Ry": expected_cutoff,
        }
    if evidence_out is not None:
        base.write_json(Path(evidence_out), evidence) if hasattr(base, "write_json") \
            else Path(evidence_out).write_text(
                json.dumps(evidence, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8")
    return evidence


def _check_file(label: str, path: Path | None, expected_sha: str,
                problems: list) -> Path | None:
    if not path:
        problems.append(f"{label}_PATH_MISSING")
        return None
    path = Path(path)
    if not path.exists():
        problems.append(f"{label}_MISSING")
        return None
    actual = sha(path)
    if expected_sha and actual != expected_sha:
        problems.append(f"{label}_SHA_MISMATCH")
    return path


def validate_evidence(path: Path, *, fingerprint_path: Path | None = None,
                      expected_cutoff: float | None = None,
                      expected_atoms: int = UPA_ATOMS) -> dict:
    path = Path(path)
    reasons = []
    out = {"ok": False, "reasons": reasons, "converged": False,
           "frequency_verified": False, "geometry": {}}
    if not path.exists():
        reasons.append("EVIDENCE_FILE_MISSING")
        return out
    try:
        ev = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        reasons.append(f"EVIDENCE_JSON_INVALID:{exc}")
        return out
    if ev.get("kind") not in ("phase25_geometry_evidence", "geometry_evidence"):
        reasons.append(f"WRONG_EVIDENCE_KIND:{ev.get('kind')}")
    inp = _check_file("INPUT", ev.get("input") and ROOT / ev["input"],
                      ev.get("input_sha256", ""), reasons)
    outp = _check_file("OUTPUT", ev.get("output") and ROOT / ev["output"],
                       ev.get("output_sha256", ""), reasons)
    res_path = _check_file("RESOURCES", ev.get("resources") and ROOT / ev["resources"],
                           ev.get("resources_sha256", ""), reasons)
    exit_path = _check_file("EXIT_CODE", ev.get("exit_code_path") and
                            ROOT / ev["exit_code_path"],
                            ev.get("exit_code_sha256", ""), reasons)
    traj_path = _check_file("TRAJECTORY",
                            (ev.get("trajectory") or {}).get("path") and
                            ROOT / ev["trajectory"]["path"],
                            (ev.get("trajectory") or {}).get("sha256", ""), reasons)
    final_path = _check_file("FINAL_XYZ",
                             (ev.get("final_xyz") or {}).get("path") and
                             ROOT / ev["final_xyz"]["path"],
                             (ev.get("final_xyz") or {}).get("sha256", ""), reasons)
    restart_path = _check_file("RESTART", (ev.get("restart") or {}).get("path") and
                               ROOT / ev["restart"]["path"],
                               (ev.get("restart") or {}).get("sha256", ""), reasons)
    wfn_path = _check_file("WFN", (ev.get("wfn") or {}).get("path") and
                           ROOT / ev["wfn"]["path"],
                           (ev.get("wfn") or {}).get("sha256", ""), reasons)

    if traj_path and final_path:
        traj = base.read_trajectory(traj_path)
        if traj["problems"]:
            reasons.extend(f"TRAJECTORY:{p}" for p in traj["problems"])
        if traj["n_frames"] < 2:
            reasons.append("TRAJECTORY_SINGLE_FRAME")
        if traj["n_atoms"] != expected_atoms:
            reasons.append(f"TRAJECTORY_ATOMS={traj['n_atoms']}")
        single = base.read_single_frame(final_path)
        if single["n_frames"] != 1:
            reasons.append(f"FINAL_XYZ_FRAMES={single['n_frames']}")
        if len(single["atoms"]) != expected_atoms:
            reasons.append(f"FINAL_XYZ_ATOMS={len(single['atoms'])}")
        last = traj["frames"][-1]["atoms"] if traj["frames"] else []
        delta = base.max_coord_delta(last, single["atoms"])
        out["geometry"] = {"max_delta_trajectory_vs_final_A": delta,
                           "n_frames": traj["n_frames"],
                           "n_atoms": len(single["atoms"])}
        if delta is None or delta > FINAL_XYZ_TOLERANCE_A:
            reasons.append(f"FINAL_XYZ_NOT_LAST_FRAME:{delta}")
        if [a[0] for a in single["atoms"]] != reference_elements():
            reasons.append("ELEMENT_ORDER_DIFFERS_FROM_REFERENCE")
        if not all(math.isfinite(v) for a in single["atoms"] for v in a[1:]):
            reasons.append("NON_FINITE_COORDINATE")
        if restart_path and single["atoms"]:
            r_atoms = base.restart_coords(restart_path)
            r_delta = base.max_coord_delta(r_atoms, single["atoms"])
            out["geometry"]["restart_delta_A"] = r_delta
            if r_delta is None or r_delta > RESTART_TOLERANCE_A:
                reasons.append(f"RESTART_COORD_DELTA={r_delta}")

    if inp and outp:
        out_text = outp.read_text(encoding="utf-8", errors="replace")
        record = base.collect.parse_out(outp)
        scf = base.scf_state(out_text)
        method = base.read_method(inp)
        out["geometry"]["cutoff_Ry"] = method.get("cutoff_Ry")
        if not scf["scf_positive_evidence"]:
            reasons.append("SCF_NO_POSITIVE_EVIDENCE")
        if scf["scf_not_converged_blocks"]:
            reasons.append("SCF_FAILURE")
        if "PROGRAM ENDED" not in out_text:
            reasons.append("PROGRAM_DID_NOT_END")
        if any(t in out_text for t in ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT")):
            reasons.append("ABORTED")
        exit_code = None
        if exit_path and exit_path.exists():
            try:
                exit_code = int(exit_path.read_text(encoding="utf-8").strip())
            except ValueError:
                exit_code = None
        out["exit_code"] = exit_code
        if exit_code != 0:
            reasons.append(f"EXIT_CODE={exit_code}")
        if not record.get("geo_opt_completed"):
            reasons.append("GEO_OPT_NOT_COMPLETED")
        criteria = record.get("geo_opt_criteria") or {}
        for key in CRITERIA_KEYS:
            item = criteria.get(key) or {}
            value = item.get("value")
            if value is None:
                reasons.append(f"CRITERION_MISSING:{key}")
                continue
            if value > LIMITS[key]:
                reasons.append(f"CRITERION_OVER_LIMIT:{key}={value}")
            if item.get("converged_flag") is not True:
                reasons.append(f"CRITERION_FLAG_NOT_YES:{key}")
        out["limits"] = dict(LIMITS)
        out["criteria"] = criteria
        if expected_cutoff is not None and method.get("cutoff_Ry") != expected_cutoff:
            reasons.append(f"CUTOFF_DIFFERS_FROM_EXPECTED:{method.get('cutoff_Ry')}")
        if method.get("charge") != "0" or method.get("multiplicity") != "1":
            reasons.append("NOT_NEUTRAL_UPA")
        if res_path:
            resources = base.read_resources(res_path)
            if fingerprint_path is not None:
                fingerprint = fp.load(Path(fingerprint_path))
                verdict = fp.matches(fingerprint, resources)
                out["fingerprint"] = {"path": rel(Path(fingerprint_path)),
                                      "sha256": sha(Path(fingerprint_path)),
                                      "matches": verdict}
                if not verdict["matches"]:
                    reasons.extend(f"FINGERPRINT:{p}" for p in verdict["problems"])
            if resources.get("input_sha256") and inp and \
                    resources["input_sha256"] != sha(inp):
                reasons.append("RESOURCE_INPUT_SHA_MISMATCH")
            if resources.get("trajectory_sha256") and traj_path and \
                    resources["trajectory_sha256"] != sha(traj_path):
                reasons.append("RESOURCE_TRAJECTORY_SHA_MISMATCH")
        freq = base.frequency_state(out_text)
        out["frequency_verified"] = bool(freq.get("frequency_verified"))
        out["frequency_status"] = freq.get("frequency_status")
        if not out["frequency_verified"]:
            out["frequency_status"] = "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED"
    if wfn_path and wfn_path.stat().st_size <= 0:
        reasons.append("WFN_EMPTY")
    out["converged"] = not reasons
    out["ok"] = not reasons
    out["reasons"] = list(dict.fromkeys(reasons))
    out["final_xyz"] = (ev.get("final_xyz") or {}).get("path")
    out["trajectory_n_frames"] = (ev.get("trajectory") or {}).get("n_frames")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("extract")
    p.add_argument("--trajectory", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("evidence")
    p.add_argument("--input", required=True)
    p.add_argument("--final-xyz", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--out", required=True)

    p = sub.add_parser("validate")
    p.add_argument("--evidence", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--expected-cutoff", type=float, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "extract":
        info = extract_final_frame(ROOT / args.trajectory, ROOT / args.out)
        print(json.dumps(info, indent=2))
        return 0
    if args.cmd == "evidence":
        ev = build_evidence(
            ROOT / args.input, ROOT / args.final_xyz,
            evidence_out=ROOT / args.out,
            fingerprint_path=ROOT / args.fingerprint if args.fingerprint else None)
        print(json.dumps({"converged": ev["converged"],
                          "final_xyz": ev["final_xyz"]["path"],
                          "n_frames": ev["trajectory"]["n_frames"]}, indent=2))
        return 0
    verdict = validate_evidence(
        ROOT / args.evidence,
        fingerprint_path=ROOT / args.fingerprint if args.fingerprint else None,
        expected_cutoff=args.expected_cutoff)
    print(json.dumps(verdict, indent=2, ensure_ascii=False))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
