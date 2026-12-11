#!/usr/bin/env python
"""Phase 24 Neutral UPA optimizer-screen analyser.

Stricter than Phase 23 in four places:

1. a candidate is only valid with **positive** SCF convergence evidence
   (``SCF run converged``), not merely the absence of a failure line;
2. the last trajectory frame is extracted to its own single-frame XYZ
   (:mod:`phase24_upa_geometry`) and its coordinate digest is recorded, so a
   continuation can never read frame 0 by accident;
3. the WFN / restart / trajectory SHAs must agree with the run record written by
   the runner, and the CP2K binary / data fingerprint must agree with the target
   cluster QC when one is supplied;
4. the selection rule is frozen in this file and its SHA is written into the
   analysis, so it cannot be tuned after seeing the numbers.

The rule itself is unchanged from Phase 23: a >=5% MAX_FORCE reduction and a
>=0.02 score margin, never the lowest total energy.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import phase21_collect_cp2k as collect
import phase22_topology as topo
import phase24_upa_geometry as geo

ROOT = Path(__file__).resolve().parents[2]
PHASE = 24
OUTDIR = ROOT / "03_UPA分子研究/Phase24_UPA_QM/optimizers"
PLAN = OUTDIR / "screening_plan.csv"
ANALYSIS = ROOT / "03_UPA分子研究/Phase24_UPA_QM/optimizer_screen_analysis.json"
CSV_OUT = ROOT / "03_UPA分子研究/Phase24_UPA_QM/optimizer_screen_analysis.csv"
UPA_ATOMS = 46

# Pre-declared before any result exists.  Its SHA is written into the analysis.
SELECTION_RULE = {
    "version": "phase24-screen-rule-v1",
    "weights": {"max_force_reduction": 0.35, "rms_force_reduction": 0.20,
                "max_dr_reduction": 0.15, "energy_stability": 0.10,
                "scf_stability": 0.10, "geometry_sanity": 0.05,
                "resource_efficiency": 0.05},
    "minimum_max_force_reduction": 0.05,
    "minimum_score_margin_over_second": 0.02,
    "total_energy_is_not_a_criterion": True,
    "require_positive_scf_evidence": True,
    "require_last_frame_separation": True,
}
SELECTION_RULE_SHA = hashlib.sha256(
    json.dumps(SELECTION_RULE, sort_keys=True).encode()).hexdigest()


def sha(path: Path) -> str:
    return geo.sha(path)


def rel(path: Path) -> str:
    return geo.rel(path)


def _oscillation(energies) -> float:
    if len(energies) < 3:
        return 0.0
    ups = sum(1 for a, b in zip(energies, energies[1:]) if b - a > 1e-6)
    return ups / (len(energies) - 1)


def _first_last(values):
    vals = [v for v in values if v is not None]
    return (vals[0], vals[-1]) if vals else (None, None)


def metrics(series: dict) -> dict:
    out = {}
    for key in ("max_force", "rms_force", "max_dr", "rms_dr"):
        first, last = _first_last(series.get(key) or [])
        out[f"{key}_first"] = first
        out[f"{key}_last"] = last
        out[f"{key}_relative_reduction"] = (
            (first - last) / first if first and first > 0 and last is not None else None)
    energies = [e for e in series.get("energy_Ha") or [] if e is not None]
    out["energy_first_Ha"] = energies[0] if energies else None
    out["energy_last_Ha"] = energies[-1] if energies else None
    out["energy_range_Ha"] = (max(energies) - min(energies)) if energies else None
    out["energy_oscillation_fraction"] = _oscillation(energies)
    trusts = [t for t in series.get("trust_radius") or [] if t is not None]
    out["trust_radius_max_A"] = max(trusts) if trusts else None
    out["trust_radius_final_A"] = trusts[-1] if trusts else None
    return out


def score(candidate: dict, wall_max: float) -> float:
    m = candidate.get("metrics") or {}
    rf = m.get("max_force_relative_reduction")
    rr = m.get("rms_force_relative_reduction")
    rd = m.get("max_dr_relative_reduction")
    if rf is None or rr is None or rd is None:
        return 0.0
    weights = SELECTION_RULE["weights"]
    osc = m.get("energy_oscillation_fraction") or 0.0
    scf = 0.0 if candidate.get("scf_failures") else 1.0
    bond = m.get("bond_max_delta_A")
    geom = 1.0 if bond is not None and bond <= 0.2 else 0.0
    try:
        wall = float(candidate.get("wall_seconds") or 0.0)
    except (TypeError, ValueError):
        wall = 0.0
    res = 1.0 - (wall / wall_max) if wall_max > 0 else 0.5
    return round(
        weights["max_force_reduction"] * max(0.0, min(1.0, rf))
        + weights["rms_force_reduction"] * max(0.0, min(1.0, rr))
        + weights["max_dr_reduction"] * max(0.0, min(1.0, rd))
        + weights["energy_stability"] * (1.0 - min(1.0, osc))
        + weights["scf_stability"] * scf
        + weights["geometry_sanity"] * geom
        + weights["resource_efficiency"] * max(0.0, min(1.0, res)), 6)


def analyze_candidate(row: dict, *, root: Path = ROOT,
                      target_fingerprint: dict | None = None,
                      write_final: bool = True) -> dict:
    inp = Path(root) / row["input"]
    stem = inp.with_suffix("")
    out = inp.with_suffix(".out")
    resources_path = inp.with_suffix(".resources")
    exit_path = inp.with_suffix(".exit_code")
    trajectory = Path(str(stem) + "-pos-1.xyz")
    wfn = Path(str(stem) + "-RESTART.wfn")
    restart = Path(str(stem) + "-1.restart")
    final_xyz = Path(str(stem) + "_final_last_frame.xyz")

    base = {
        "label": row["label"], "job_id": row["job_id"],
        "project": f"phase24_{row['job_id']}",
        "optimizer": row["optimizer"],
        "trust_radius_A": row.get("trust_radius_A") or None,
        "max_iter": int(row["max_iter"]), "cutoff_Ry": row["cutoff_Ry"],
        "input": rel(inp), "input_sha256": row["input_sha256"],
        "output_present": out.exists(),
        "status": "WAIT_SCREEN_OUTPUT",
        "reasons": [], "output_valid": False,
        "scf_positive_evidence": False, "scf_failures": 0,
        "series": {}, "metrics": {},
    }
    if not out.exists():
        base["reasons"] = ["OUTPUT_MISSING"]
        return base

    text_out = out.read_text(encoding="utf-8", errors="replace")
    record = collect.parse_out(out)
    scf = geo.scf_state(text_out)
    res = geo.read_resources(resources_path)
    exit_code = None
    if exit_path.exists():
        try:
            exit_code = int(exit_path.read_text(encoding="utf-8").strip())
        except ValueError:
            exit_code = None

    reasons = []
    if sha(inp) != row["input_sha256"]:
        reasons.append("SCREEN_INPUT_SHA_CHANGED")
    if exit_code != 0:
        reasons.append(f"EXIT_CODE={exit_code}")
    if "PROGRAM ENDED" not in text_out:
        reasons.append("PROGRAM_DID_NOT_END")
    if any(t in text_out for t in ("[ABORT]", "SIGSEGV", "SEGFAULT", "MPI_ABORT")):
        reasons.append("ABORTED")
    if record.get("has_input_error"):
        reasons.append("CP2K_INPUT_ERROR")
    if not scf["scf_positive_evidence"]:
        reasons.append("SCF_NO_POSITIVE_CONVERGENCE_EVIDENCE")
    if scf["scf_not_converged_blocks"]:
        reasons.append("SCF_FAILURE")
    if not (record.get("geo_opt_completed") or record.get("geo_opt_hit_max_iter")):
        reasons.append("GEO_OPT_NOT_FINISHED")

    # provenance: the run record must agree with the artefacts on disk
    out_sha = sha(out)
    if not res.get("output_sha256"):
        reasons.append("OUTPUT_SHA_NOT_RECORDED")
    elif res["output_sha256"] != out_sha:
        reasons.append("OUTPUT_SHA_MISMATCH")
    if res.get("input_sha256") and res["input_sha256"] != row["input_sha256"]:
        reasons.append("RESOURCE_INPUT_SHA_MISMATCH")
    for name, path in (("wfn", wfn), ("restart", restart), ("trajectory", trajectory)):
        if not path.exists():
            reasons.append(f"MISSING_{name.upper()}")
            continue
        recorded = res.get(f"{name}_sha256", "")
        actual = sha(path)
        if not recorded or recorded in ("NONE", "RSS_UNAVAILABLE"):
            reasons.append(f"{name.upper()}_SHA_NOT_RECORDED")
        elif recorded != actual:
            reasons.append(f"{name.upper()}_SHA_MISMATCH")
    if wfn.exists() and wfn.stat().st_size <= 0:
        reasons.append("WFN_EMPTY")
    if restart.exists() and restart.stat().st_size <= 0:
        reasons.append("RESTART_EMPTY")
    if target_fingerprint:
        for name in geo.DATA_FILES:
            recorded = res.get(f"data_{name.replace('.', '_')}_sha256", "")
            if target_fingerprint.get(name) and recorded != target_fingerprint[name]:
                reasons.append(f"DATA_FINGERPRINT_DIFFERS:{name}")
        if target_fingerprint.get("binary_sha256") and \
                res.get("binary_sha256") != target_fingerprint["binary_sha256"]:
            reasons.append("BINARY_SHA_DIFFERS_FROM_TARGET")

    traj = geo.read_trajectory(trajectory) if trajectory.exists() else {
        "frames": [], "problems": ["TRAJECTORY_MISSING"], "n_frames": 0}
    reasons.extend(traj["problems"])
    steps = record.get("geo_opt_steps_completed") or 0
    base["steps_completed"] = steps
    base["n_frames"] = traj["n_frames"]
    if traj["frames"] and len(traj["frames"]) < steps:
        reasons.append(f"TRAJECTORY_FRAMES={len(traj['frames'])}<STEPS={steps}")
    last = traj["frames"][-1]["atoms"] if traj["frames"] else []
    if len(last) != UPA_ATOMS:
        reasons.append(f"LAST_FRAME_ATOMS={len(last)}")
    else:
        try:
            ref = geo.reference_atoms()
            if [a[0] for a in last] != [a[0] for a in ref]:
                reasons.append("LAST_FRAME_ELEMENT_ORDER_DIFFERS")
        except geo.GeometryError as exc:
            reasons.append(f"REFERENCE_GEOMETRY_UNAVAILABLE:{exc}")
    if last and not all(math.isfinite(v) for a in last for v in a[1:]):
        reasons.append("NON_FINITE_COORDINATE")
    if restart.exists() and last:
        delta = geo.max_coord_delta(geo.restart_coords(restart), last)
        if delta is None or delta > geo.RESTART_TOLERANCE_A:
            reasons.append(f"RESTART_COORD_DELTA={delta}")
    bond = {}
    if last:
        try:
            _, bonds = topo.parse_mol2_graph(geo.MOL2)
            ref = geo.reference_atoms()
            bond = geo.bond_check(last, ref, bonds)
            if bond.get("max_delta_A") is not None and bond["max_delta_A"] > geo.BOND_SANITY_A:
                reasons.append(f"BOND_LENGTH_CHANGED:{bond['max_delta_A']:.3f}A")
        except geo.GeometryError:
            pass

    final_info = {}
    if traj["frames"] and write_final:
        try:
            final_info = geo.extract_final_xyz(trajectory, Path(final_xyz))
        except geo.GeometryError as exc:
            reasons.append(f"FINAL_XYZ_EXTRACTION_FAILED:{exc}")

    blocks = collect.parse_opt_blocks(text_out)
    series = {
        "energy_Ha": [b.get("energy_Ha") for b in blocks],
        "max_force": [b.get("max_force") for b in blocks],
        "rms_force": [b.get("rms_force") for b in blocks],
        "max_dr": [b.get("max_dr") for b in blocks],
        "rms_dr": [b.get("rms_dr") for b in blocks],
        "trust_radius": [b.get("trust_radius") for b in blocks],
        "step_size": [b.get("step_size") for b in blocks],
    }
    base.update({
        "output_sha256": out_sha,
        "exit_code": exit_code,
        "program_ended": "PROGRAM ENDED" in text_out,
        "scf_positive_evidence": scf["scf_positive_evidence"],
        "scf_converged_blocks": scf["scf_converged_blocks"],
        "scf_failures": scf["scf_not_converged_blocks"],
        "geo_opt_completed": bool(record.get("geo_opt_completed")),
        "geo_opt_hit_max_iter": bool(record.get("geo_opt_hit_max_iter")),
        "criteria": record.get("geo_opt_criteria") or {},
        "criteria_pass": bool(record.get("geo_opt_criteria_pass")),
        "criteria_flags_pass": bool(record.get("geo_opt_criteria_flags_pass")),
        "trajectory": {
            "path": rel(trajectory), "sha256": sha(trajectory) if trajectory.exists() else "",
            "n_frames": traj["n_frames"],
            "last_frame_index": traj.get("last_frame_index"),
            "last_frame_coord_sha256": (final_info.get("final_xyz", {})
                                        .get("coord_sha256")
                                        or (geo.coord_digest(last) if last else "")),
            "truncated": traj.get("truncated", False),
        },
        "last_frame_xyz": ({**final_info["final_xyz"], "n_frames": 1}
                           if final_info.get("final_xyz") else None),
        "wfn": {"path": rel(wfn), "sha256": sha(wfn) if wfn.exists() else "",
                "bytes": wfn.stat().st_size if wfn.exists() else 0},
        "restart": {"path": rel(restart), "sha256": sha(restart) if restart.exists() else "",
                    "bytes": restart.stat().st_size if restart.exists() else 0},
        "resources_sha256": sha(resources_path) if resources_path.exists() else "",
        "bond_check": bond,
        "series": series,
        "metrics": metrics(series),
        "wall_seconds": res.get("wall_seconds"),
        "peak_rss_mb": res.get("peak_rss_mb"),
        "peak_rss_source": res.get("peak_rss_source"),
        "series_equilibrium_energy_Ha": (
            (metrics(series)["energy_last_Ha"]) if blocks else None),
    })
    base["metrics"]["bond_max_delta_A"] = bond.get("max_delta_A")
    base["metrics"]["scf_failures"] = scf["scf_not_converged_blocks"]
    base["output_valid"] = not reasons
    base["reasons"] = list(dict.fromkeys(reasons))
    base["status"] = ("SCREEN_CANDIDATE_VALID" if not reasons
                      else "SCREEN_CANDIDATE_INVALID")
    return base


def analyze_plan(plan_path: Path = PLAN, root: Path = ROOT,
                 target_fingerprint: dict | None = None) -> dict:
    plan_path = Path(plan_path)
    if not plan_path.exists():
        return {"kind": "phase24_screen_analysis", "phase": PHASE,
                "plan": rel(plan_path), "plan_sha256": "",
                "status": "WAIT_SCREEN_INPUT", "selected": None,
                "no_winner_reason": ("no screening plan exists; the cutoff force QC "
                                     "must PASS before screen inputs are built"),
                "selection_rule": SELECTION_RULE,
                "selection_rule_sha256": SELECTION_RULE_SHA,
                "candidates": []}
    with plan_path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    candidates = [analyze_candidate(r, root=root,
                                    target_fingerprint=target_fingerprint)
                  for r in rows]
    walls = []
    for c in candidates:
        try:
            walls.append(float(c.get("wall_seconds") or 0))
        except (TypeError, ValueError):
            pass
    wall_max = max(walls) if walls else 0.0
    for c in candidates:
        c["score"] = score(c, wall_max) if c.get("output_valid") else 0.0
    valid = sorted([c for c in candidates if c.get("output_valid")],
                   key=lambda c: c["score"], reverse=True)
    selected, reason = None, None
    if not any(c.get("output_present") for c in candidates):
        status = "WAIT_SCREEN_OUTPUT"
        reason = "no screen output exists"
    elif not valid:
        status = "SCREEN_FAILED"
        reason = "no candidate produced a valid screen output"
    else:
        status = "SCREEN_COMPLETE"
        best = valid[0]
        second = valid[1]["score"] if len(valid) > 1 else None
        rf = (best.get("metrics") or {}).get("max_force_relative_reduction") or 0.0
        margin_ok = second is None or (best["score"] - second) >= \
            SELECTION_RULE["minimum_score_margin_over_second"]
        if rf >= SELECTION_RULE["minimum_max_force_reduction"] and margin_ok:
            selected = best["label"]
        else:
            reason = ("no candidate shows both the minimum MAX_FORCE reduction and "
                      "the minimum score margin; no winner is forced")
    return {
        "kind": "phase24_screen_analysis", "phase": PHASE,
        "plan": rel(plan_path), "plan_sha256": sha(plan_path),
        "status": status, "selected": selected, "no_winner_reason": reason,
        "selection_rule": SELECTION_RULE,
        "selection_rule_sha256": SELECTION_RULE_SHA,
        "candidates": candidates,
    }


def validate_analysis(path: Path, root: Path = ROOT) -> dict:
    """Recompute the analysis from the raw screen outputs; never trust the JSON."""
    path = Path(path)
    if not path.exists():
        return {"ok": False, "reasons": ["ANALYSIS_MISSING"], "selected": None,
                "candidates": {}, "evidence_sha256": ""}
    stored = json.loads(path.read_text(encoding="utf-8"))
    reasons = []
    if stored.get("kind") != "phase24_screen_analysis":
        reasons.append("WRONG_ANALYSIS_KIND")
    if stored.get("selection_rule_sha256") != SELECTION_RULE_SHA:
        reasons.append("SELECTION_RULE_SHA_CHANGED")
    plan = stored.get("plan")
    if not plan or not (root / plan).exists():
        reasons.append("SCREEN_PLAN_MISSING")
        return {"ok": False, "reasons": reasons, "selected": None,
                "candidates": {}, "evidence_sha256": sha(path)}
    fresh = analyze_plan(root / plan, root=root)
    if fresh["selected"] != stored.get("selected"):
        reasons.append(f"SELECTED_CHANGED:{stored.get('selected')}->{fresh['selected']}")
    by_label = {c["label"]: c for c in fresh["candidates"]}
    for label, cand in by_label.items():
        old = next((c for c in stored.get("candidates", [])
                    if c.get("label") == label), None)
        if old is None:
            reasons.append(f"CANDIDATE_MISSING_FROM_STORED:{label}")
            continue
        if old.get("input_sha256") != cand.get("input_sha256"):
            reasons.append(f"INPUT_SHA_CHANGED:{label}")
        if old.get("output_valid") != cand.get("output_valid"):
            reasons.append(f"VALIDITY_CHANGED:{label}")
        if old.get("output_sha256") != cand.get("output_sha256"):
            reasons.append(f"OUTPUT_SHA_CHANGED:{label}")
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "selected": fresh["selected"], "candidates": by_label,
            "status": fresh["status"],
            "evidence_sha256": sha(path)}


def write_csv(report: dict, dest: Path) -> None:
    fields = ["label", "job_id", "optimizer", "trust_radius_A", "status", "score",
              "output_valid", "scf_positive_evidence", "steps_completed", "n_frames",
              "wfn_sha256", "trajectory_sha256", "last_frame_coord_sha256",
              "max_force_first", "max_force_last", "max_force_relative_reduction",
              "rms_force_relative_reduction", "max_dr_relative_reduction",
              "energy_oscillation_fraction", "trust_radius_max_A",
              "bond_max_delta_A", "wall_seconds", "peak_rss_mb", "reasons"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for c in report["candidates"]:
            m = c.get("metrics") or {}
            row = {k: c.get(k) for k in fields}
            row["wfn_sha256"] = (c.get("wfn") or {}).get("sha256")
            row["trajectory_sha256"] = (c.get("trajectory") or {}).get("sha256")
            row["last_frame_coord_sha256"] = (c.get("trajectory") or {}).get(
                "last_frame_coord_sha256")
            for key in ("max_force_first", "max_force_last",
                        "max_force_relative_reduction", "rms_force_relative_reduction",
                        "max_dr_relative_reduction", "energy_oscillation_fraction",
                        "trust_radius_max_A", "bond_max_delta_A"):
                row[key] = m.get(key)
            row["reasons"] = ";".join(c.get("reasons") or [])
            w.writerow(row)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", default=str(PLAN.relative_to(ROOT)))
    ap.add_argument("--json", default=str(ANALYSIS.relative_to(ROOT)))
    ap.add_argument("--csv", default=str(CSV_OUT.relative_to(ROOT)))
    ap.add_argument("--target-qc", default=None,
                    help="smoke/cutoff QC JSON whose binary/data fingerprint is required")
    args = ap.parse_args(argv)
    fingerprint = None
    if args.target_qc:
        qc = json.loads((ROOT / args.target_qc).read_text(encoding="utf-8"))
        fingerprint = {"binary_sha256": qc.get("binary_sha256"),
                       **(qc.get("data_fingerprint") or {})}
    report = analyze_plan(ROOT / args.plan, target_fingerprint=fingerprint)
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n",
                    encoding="utf-8")
    if (ROOT / args.plan).exists():
        write_csv(report, ROOT / args.csv)
    print(json.dumps({"status": report["status"], "selected": report["selected"],
                      "no_winner_reason": report["no_winner_reason"],
                      "candidates": len(report["candidates"]),
                      "selection_rule_sha256": SELECTION_RULE_SHA}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
