#!/usr/bin/env python
"""Phase 26 Neutral UPA optimizer-screen analyser (PROJECT-aware).

Phase 25 reused the Phase 24 analyser, which derives every path from the input
stem and therefore cannot find ``<PROJECT>-pos-1.xyz`` when ``PROJECT`` differs
from the input basename.  It also accepted a run record without checking the
scheduler job identity or the resource record integrity.

Phase 26 analyses each candidate independently:

* resolve every artefact through :mod:`phase26_project_artifacts`;
* validate the resource record (:mod:`phase26_resources`), including job id,
  cluster identity, preflight SHA and scheduler accounting;
* require exit 0, ``PROGRAM ENDED``, positive SCF convergence, a finished
  GEO_OPT and a trajectory with at least two frames;
* extract an independent single final frame and record its own SHA;
* check WFN/restart/trajectory SHAs against the run record;
* check the frozen target build fingerprint when supplied.

The selection rule is the frozen ``phase24-screen-rule-v1``; its SHA is pinned.
A winner requires at least two valid candidates and the 0.02 score margin.  No
winner is ever forced.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import phase21_collect_cp2k as collect
import phase24_upa_geometry as p24geo
import phase24_upa_screen_analyze as rule
import phase26_fingerprint as fp
import phase26_project_artifacts as artifacts
import phase26_resources as res
import phase26_final_frame as frame
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
KIND_ANALYSIS = "phase26_screen_analysis"
UPA_ATOMS = 46
SELECTION_RULE = rule.SELECTION_RULE
SELECTION_RULE_SHA = rule.SELECTION_RULE_SHA
EXPECTED_RULE_SHA = "869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c"
if SELECTION_RULE_SHA != EXPECTED_RULE_SHA:
    raise RuntimeError(f"frozen screen rule changed: {SELECTION_RULE_SHA}")
CRITERIA_KEYS = p24geo.CRITERIA_KEYS
LIMITS = p24geo.LIMITS


class ScreenError(Exception):
    pass


def sha(path: Path) -> str:
    return artifacts.sha(path)


def rel(path: Path) -> str:
    return artifacts.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rooted(value) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def reference_elements() -> list:
    _, atoms = p24geo.topo.read_xyz(p24geo.REFERENCE_UPA)
    return [a[0] for a in atoms]


def _read_plan(plan_path: Path) -> list:
    with Path(plan_path).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def analyze_candidate(row: dict, *, target_fingerprint: dict | None = None,
                      write_final: bool = False) -> dict:
    run_dir = _rooted(row["run_dir"])
    planned_input = _rooted(row["input"])
    base = {
        "label": row.get("label"), "job_id": row.get("job_id"),
        "optimizer": row.get("optimizer"),
        "trust_radius_A": row.get("trust_radius_A") or None,
        "max_iter": row.get("max_iter"),
        "cutoff_Ry": row.get("cutoff_Ry"),
        "n_atoms": None,
        "status": "INVALID",
        "reasons": [],
    }
    reasons = []
    try:
        paths = artifacts.resolve_from_run_dir(run_dir)
    except artifacts.ProjectError as exc:
        base["reasons"] = [str(exc)]
        return base
    project = paths["project"]
    base["project"] = project
    base["run_dir"] = rel(run_dir)
    base["input"] = rel(Path(paths["input"]))
    base["output"] = rel(Path(paths["output"]))
    base["resources"] = rel(Path(paths["resources"]))
    base["trajectory"] = rel(Path(paths["trajectory"]))
    base["restart"] = rel(Path(paths["restart"]))
    base["wfn"] = rel(Path(paths["wfn"]))
    base["final_xyz"] = rel(Path(paths["final_xyz"]))
    base["input_sha256"] = sha(Path(paths["input"])) if Path(paths["input"]).exists() else ""
    if row.get("project") and row["project"] != project:
        reasons.append(f"PROJECT_DIFFERS_FROM_PLAN:{row['project']}!={project}")
    if row.get("input_sha256") and base["input_sha256"] != row["input_sha256"]:
        reasons.append("SCREEN_INPUT_SHA_CHANGED")
    if planned_input.exists() and Path(paths["input"]).exists() and \
            sha(planned_input) != sha(Path(paths["input"])):
        reasons.append("RUN_INPUT_DIFFERS_FROM_PLANNED_INPUT")

    output = Path(paths["output"])
    if not output.exists():
        base["reasons"] = reasons + ["OUTPUT_MISSING"]
        return base
    base["output_sha256"] = sha(output)
    base["resources_sha256"] = sha(Path(paths["resources"])) \
        if Path(paths["resources"]).exists() else ""
    resources = res.validate(Path(paths["resources"]), run_dir=run_dir)
    if not resources["ok"]:
        reasons.extend(resources["problems"])
    fields = resources["fields"]
    if not fields:
        reasons.append("RESOURCES_MISSING")
    else:
        if fields.get("project") != project:
            reasons.append("RESOURCE_PROJECT_MISMATCH")
        if not fields.get("job_id"):
            reasons.append("RESOURCE_JOB_ID_MISSING")
        if not fields.get("cluster_identity"):
            reasons.append("RESOURCE_CLUSTER_IDENTITY_MISSING")
        if fields.get("scheduler") not in ("slurm", "pbs"):
            reasons.append("RESOURCE_SCHEDULER_INVALID")
        if fields.get("input_sha256") and fields["input_sha256"] != base["input_sha256"]:
            reasons.append("RESOURCE_INPUT_SHA_MISMATCH")
        if fields.get("output_sha256") and fields["output_sha256"] != base["output_sha256"]:
            reasons.append("RESOURCE_OUTPUT_SHA_MISMATCH")
        if not (resources.get("accounting") or {}).get("verified"):
            reasons.append("SCHEDULER_ACCOUNTING_NOT_VERIFIED")
        preflight = fields.get("preflight_path", "")
        if not preflight or preflight == "NONE" or not Path(preflight).exists():
            reasons.append("PREFLIGHT_MISSING")
        elif sha(Path(preflight)) != fields.get("preflight_sha256"):
            reasons.append("PREFLIGHT_SHA_MISMATCH")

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
        reasons.append("SCF_NO_POSITIVE_CONVERGENCE_EVIDENCE")
    if scf["scf_not_converged_blocks"]:
        reasons.append("SCF_FAILURE")
    if not (record.get("geo_opt_completed") or record.get("geo_opt_hit_max_iter")):
        reasons.append("GEO_OPT_NOT_FINISHED")
    exit_code = None
    exit_path = Path(paths["exit_code"])
    if exit_path.exists():
        try:
            exit_code = int(exit_path.read_text(encoding="utf-8").strip())
        except ValueError:
            exit_code = None
    if exit_code != 0:
        reasons.append(f"EXIT_CODE={exit_code}")

    trajectory = Path(paths["trajectory"])
    traj = frame.read_trajectory(trajectory) if trajectory.exists() else {
        "frames": [], "problems": ["TRAJECTORY_MISSING"], "n_frames": 0}
    reasons.extend(traj["problems"])
    steps = record.get("geo_opt_steps_completed") or 0
    if traj["frames"] and len(traj["frames"]) < steps:
        reasons.append(f"TRAJECTORY_FRAMES={len(traj['frames'])}<STEPS={steps}")
    last = traj["frames"][-1]["atoms"] if traj["frames"] else []
    if traj["n_frames"] < 2:
        reasons.append("TRAJECTORY_SINGLE_FRAME")
    if len(last) != UPA_ATOMS:
        reasons.append(f"LAST_FRAME_ATOMS={len(last)}")
    elif [a[0] for a in last] != reference_elements():
        reasons.append("LAST_FRAME_ELEMENT_ORDER_DIFFERS")
    if last and not all(math.isfinite(v) for a in last for v in a[1:]):
        reasons.append("NON_FINITE_COORDINATE")

    for name in ("wfn", "restart", "trajectory"):
        path = Path(paths[name])
        if not path.exists():
            reasons.append(f"MISSING_{name.upper()}")
            continue
        key = "output_wfn_sha256" if name == "wfn" else f"{name}_sha256"
        recorded = fields.get(key, "")
        if not recorded or recorded in ("NONE", "RSS_UNAVAILABLE"):
            reasons.append(f"{name.upper()}_SHA_NOT_RECORDED")
        elif recorded != sha(path):
            reasons.append(f"{name.upper()}_SHA_MISMATCH")
    for name in ("wfn", "restart", "trajectory"):
        path = Path(paths[name])
        if path.exists() and path.stat().st_size <= 0:
            reasons.append(f"{name.upper()}_EMPTY")

    final_info = {}
    final_path = Path(paths["final_xyz"])
    if last:
        if write_final or not final_path.exists():
            try:
                final_info = frame.extract(trajectory, final_path)
            except frame.FrameError as exc:
                reasons.append(f"FINAL_XYZ_EXTRACTION_FAILED:{exc}")
        if final_path.exists():
            try:
                single = frame.read_single_frame(final_path)
            except frame.FrameError as exc:
                reasons.append(f"FINAL_XYZ_INVALID:{exc}")
                single = None
            if single:
                delta = frame.max_delta(last, single["atoms"])
                final_info = {"final_xyz": {"path": rel(final_path),
                                            "sha256": sha(final_path),
                                            "n_atoms": len(single["atoms"])},
                              "max_delta_A": delta}
                if delta is None or delta > frame.TOLERANCE_A:
                    reasons.append(f"FINAL_XYZ_NOT_LAST_FRAME:{delta}")
                if len(single["atoms"]) != UPA_ATOMS:
                    reasons.append("FINAL_XYZ_ATOMS")
                if [a[0] for a in single["atoms"]] != reference_elements():
                    reasons.append("FINAL_XYZ_ELEMENT_ORDER")

    if target_fingerprint is not None:
        verdict = fp.matches(target_fingerprint, fields)
        if not verdict["matches"]:
            reasons.extend(f"FINGERPRINT:{p}" for p in verdict["problems"])

    blocks = collect.parse_opt_blocks(text)
    series = {
        "energy_Ha": [b.get("energy_Ha") for b in blocks],
        "max_force": [b.get("max_force") for b in blocks],
        "rms_force": [b.get("rms_force") for b in blocks],
        "max_dr": [b.get("max_dr") for b in blocks],
        "rms_dr": [b.get("rms_dr") for b in blocks],
        "trust_radius": [b.get("trust_radius") for b in blocks],
        "step_size": [b.get("step_size") for b in blocks],
    }
    metrics = rule.metrics(series)
    criteria = record.get("geo_opt_criteria") or {}
    for key in CRITERIA_KEYS:
        item = criteria.get(key) or {}
        if item.get("value") is not None and item["value"] > LIMITS[key]:
            metrics.setdefault("criteria_over_limit", []).append(key)

    base.update({
        "n_atoms": len(last) or None,
        "steps_completed": steps,
        "n_frames": traj["n_frames"],
        "status": "VALID" if not reasons else "INVALID",
        "reasons": list(dict.fromkeys(reasons)),
        "exit_code": exit_code,
        "scheduler_job_id": fields.get("job_id", ""),
        "cluster_identity": fields.get("cluster_identity", ""),
        "program_ended": "PROGRAM ENDED" in text,
        "scf_positive_evidence": scf["scf_positive_evidence"],
        "scf_failures": scf["scf_not_converged_blocks"],
        "geo_opt_completed": bool(record.get("geo_opt_completed")),
        "geo_opt_hit_max_iter": bool(record.get("geo_opt_hit_max_iter")),
        "criteria": criteria,
        "criteria_pass": bool(record.get("geo_opt_criteria_pass")),
        "criteria_flags_pass": bool(record.get("geo_opt_criteria_flags_pass")),
        "wfn_sha256": fields.get("output_wfn_sha256", ""),
        "restart_sha256": fields.get("restart_sha256", ""),
        "trajectory_sha256": fields.get("trajectory_sha256", ""),
        "final_xyz_sha256": (final_info.get("final_xyz") or {}).get("sha256", ""),
        "final_xyz_max_delta_A": final_info.get("max_delta_A"),
        "last_frame_coord_sha256": p24geo.coord_digest(last) if last else "",
        "resources_status": resources["status"],
        "metrics": metrics,
        "series": series,
        "wall_seconds": fields.get("wall_seconds"),
        "peak_rss_mb": fields.get("peak_rss_mb"),
        "peak_rss_source": fields.get("peak_rss_source"),
    })
    # Canonical object form for every referenced file (path + SHA + metadata).
    base["wfn"] = {"path": rel(Path(paths["wfn"])),
                   "sha256": base["wfn_sha256"],
                   "bytes": Path(paths["wfn"]).stat().st_size
                   if Path(paths["wfn"]).exists() else 0}
    base["restart"] = {"path": rel(Path(paths["restart"])),
                       "sha256": base["restart_sha256"],
                       "bytes": Path(paths["restart"]).stat().st_size
                       if Path(paths["restart"]).exists() else 0}
    base["trajectory"] = {"path": rel(Path(paths["trajectory"])),
                          "sha256": fields.get("trajectory_sha256", ""),
                          "n_frames": traj["n_frames"],
                          "last_frame_index": traj.get("last_frame_index")}
    base["final_xyz"] = {"path": rel(final_path),
                         "sha256": base["final_xyz_sha256"],
                         "n_atoms": len(last) or None}
    return base
    return base


def analyze_plan(plan_path: Path, *, target_fingerprint: dict | None = None,
                 write_final: bool = False) -> dict:
    plan_path = Path(plan_path)
    if not plan_path.exists():
        return {"kind": KIND_ANALYSIS, "phase": PHASE, "plan": rel(plan_path),
                "plan_sha256": "", "status": "WAIT_SCREEN_INPUT",
                "selected": None, "selected_job_id": None,
                "selected_candidate": None, "candidates": [],
                "selection_rule": SELECTION_RULE,
                "selection_rule_sha256": SELECTION_RULE_SHA,
                "no_winner_reason": "screening plan missing"}
    rows = _read_plan(plan_path)
    candidates = [analyze_candidate(row, target_fingerprint=target_fingerprint,
                                    write_final=write_final) for row in rows]
    walls = []
    for candidate in candidates:
        try:
            walls.append(float(candidate.get("wall_seconds") or 0))
        except (TypeError, ValueError):
            pass
    wall_max = max(walls) if walls else 0.0
    for candidate in candidates:
        candidate["score"] = (rule.score(candidate, wall_max)
                              if candidate["status"] == "VALID" else 0.0)
    valid = sorted([c for c in candidates if c["status"] == "VALID"],
                   key=lambda c: c["score"], reverse=True)
    selected = None
    reason = None
    if not any(Path(_rooted(c["output"])).exists() for c in candidates
               if c.get("output")):
        status = "WAIT_SCREEN_OUTPUT"
        reason = "no screen output exists"
    elif not valid:
        status = "SCREEN_FAILED"
        reason = "no candidate produced a VALID screen output"
    else:
        status = "SCREEN_COMPLETE"
        best = valid[0]
        if len(valid) < 2:
            reason = ("SECOND_PLACE_UNAVAILABLE: at least two valid candidates "
                      "are required")
        else:
            margin = best["score"] - valid[1]["score"]
            rf = (best.get("metrics") or {}).get("max_force_relative_reduction") or 0.0
            if rf < SELECTION_RULE["minimum_max_force_reduction"]:
                reason = f"MAX_FORCE_REDUCTION={rf}<rule"
            elif margin < SELECTION_RULE["minimum_score_margin_over_second"]:
                reason = f"SCORE_MARGIN={margin}<rule"
            else:
                selected = best["label"]
    selected_candidate = next((c for c in valid if c["label"] == selected), None)
    return {
        "kind": KIND_ANALYSIS,
        "phase": PHASE,
        "generated_utc": utc_now(),
        "plan": rel(plan_path),
        "plan_sha256": sha(plan_path),
        "status": status,
        "selected": selected,
        "selected_job_id": (selected_candidate or {}).get("job_id"),
        "selected_candidate": selected_candidate,
        "no_winner_reason": reason,
        "n_valid": len(valid),
        "selection_rule": SELECTION_RULE,
        "selection_rule_sha256": SELECTION_RULE_SHA,
        "candidates": candidates,
    }


def _value_path(value):
    if isinstance(value, dict):
        return value.get("path")
    return value


def validate_analysis(path: Path, *, fingerprint_path: Path | None = None) -> dict:
    path = Path(path)
    reasons = []
    if not path.exists():
        return {"ok": False, "reasons": ["ANALYSIS_FILE_MISSING"],
                "selected": None, "selected_job_id": None,
                "selected_candidate": None, "candidates": []}
    try:
        data = evidence_json.load(path, label="screen_analysis")
    except evidence_json.EvidenceError as exc:
        return {"ok": False, "reasons": [str(exc)],
                "selected": None, "selected_job_id": None,
                "selected_candidate": None, "candidates": []}
    if data.get("kind") != KIND_ANALYSIS:
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("phase") != PHASE:
        reasons.append(f"WRONG_PHASE:{data.get('phase')}")
    if data.get("selection_rule_sha256") != EXPECTED_RULE_SHA:
        reasons.append("SELECTION_RULE_SHA_CHANGED")

    fingerprint_flat = None
    if fingerprint_path is not None:
        fingerprint = fp.load(Path(fingerprint_path))
        fingerprint_flat = fp.flat(fingerprint)
        recorded = data.get("fingerprint") or {}
        if not recorded:
            reasons.append("FINGERPRINT_NOT_RECORDED")
        elif recorded.get("sha256") != sha(Path(fingerprint_path)):
            reasons.append("FINGERPRINT_SHA_CHANGED")
        elif recorded.get("flat") != fingerprint_flat:
            reasons.append("FINGERPRINT_CONTENT_CHANGED")
    else:
        reasons.append("FINGERPRINT_REQUIRED")

    plan = data.get("plan")
    if not plan or not _rooted(plan).exists():
        reasons.append("SCREEN_PLAN_MISSING")
    else:
        fresh = analyze_plan(_rooted(plan),
                             target_fingerprint=fp.load(Path(fingerprint_path)))
        if fresh["selected_job_id"] != data.get("selected_job_id"):
            reasons.append("REANALYSIS_SELECTED_DIFFERS")
        stored = {c.get("label"): c for c in data.get("candidates") or []}
        for candidate in fresh["candidates"]:
            old = stored.get(candidate.get("label"))
            if old is None:
                reasons.append(f"CANDIDATE_MISSING_FROM_STORED:{candidate['label']}")
                continue
            if old.get("input_sha256") != candidate["input_sha256"]:
                reasons.append(f"INPUT_SHA_CHANGED:{candidate['label']}")
            if old.get("output_sha256") != candidate.get("output_sha256"):
                reasons.append(f"OUTPUT_SHA_CHANGED:{candidate['label']}")
            if old.get("status") != candidate["status"]:
                reasons.append(f"STATUS_CHANGED:{candidate['label']}")
            if abs(float(old.get("score") or 0) -
                   float(candidate.get("score") or 0)) > 1e-9:
                reasons.append(f"SCORE_CHANGED:{candidate['label']}")
            if old.get("final_xyz_sha256") != candidate.get("final_xyz_sha256"):
                reasons.append(f"FINAL_XYZ_SHA_CHANGED:{candidate['label']}")

    selected_candidate = data.get("selected_candidate") or {}
    selected = data.get("selected")
    if selected:
        if not selected_candidate:
            reasons.append("SELECTED_CANDIDATE_MISSING")
        else:
            if data.get("selected_job_id") != selected_candidate.get("job_id"):
                reasons.append("SELECTED_JOB_ID_INCONSISTENT")
            if selected_candidate.get("status") != "VALID":
                reasons.append("SELECTED_CANDIDATE_NOT_VALID")
            if selected_candidate.get("n_atoms") != UPA_ATOMS:
                reasons.append(f"SELECTED_ATOMS={selected_candidate.get('n_atoms')}")
            for key, sha_key in (("input", "input_sha256"),
                                 ("output", "output_sha256"),
                                 ("resources", "resources_sha256"),
                                 ("trajectory", "trajectory_sha256"),
                                 ("wfn", "wfn_sha256"),
                                 ("restart", "restart_sha256"),
                                 ("final_xyz", "final_xyz_sha256")):
                raw = selected_candidate.get(key)
                value = _value_path(raw)
                expected = selected_candidate.get(sha_key)
                if not value or not expected:
                    reasons.append(f"SELECTED_{key.upper()}_NOT_RECORDED")
                    continue
                target = _rooted(value)
                if not target.exists():
                    reasons.append(f"SELECTED_{key.upper()}_MISSING")
                elif sha(target) != expected:
                    reasons.append(f"SELECTED_{key.upper()}_SHA_MISMATCH")
            if (selected_candidate.get("wfn") or {}).get("bytes", 0) <= 0:
                reasons.append("SELECTED_WFN_EMPTY")
            if (selected_candidate.get("restart") or {}).get("bytes", 0) <= 0:
                reasons.append("SELECTED_RESTART_EMPTY")
    else:
        if selected_candidate not in (None, {}):
            reasons.append("UNSELECTED_CANDIDATE_RECORDED")
        if data.get("status") not in ("WAIT_SCREEN_INPUT", "WAIT_SCREEN_OUTPUT",
                                      "SCREEN_FAILED", "SCREEN_COMPLETE"):
            reasons.append(f"SCREEN_STATUS={data.get('status')}")
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "status": data.get("status"),
            "selected": selected,
            "selected_job_id": data.get("selected_job_id"),
            "selected_candidate": selected_candidate or None,
            "selection_rule_sha256": data.get("selection_rule_sha256"),
            "analysis_sha256": sha(path),
            "candidates": data.get("candidates") or []}


def write_csv(analysis: dict, dest: Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fields = ["label", "job_id", "project", "optimizer", "trust_radius_A",
              "status", "score", "n_atoms", "steps_completed", "n_frames",
              "max_force_relative_reduction", "rms_force_relative_reduction",
              "max_dr_relative_reduction", "energy_oscillation_fraction",
              "scheduler_job_id", "wall_seconds", "peak_rss_mb", "reasons"]
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for candidate in analysis.get("candidates") or []:
            metrics = candidate.get("metrics") or {}
            writer.writerow({
                "label": candidate.get("label"),
                "job_id": candidate.get("job_id"),
                "project": candidate.get("project"),
                "optimizer": candidate.get("optimizer"),
                "trust_radius_A": candidate.get("trust_radius_A") or "",
                "status": candidate.get("status"),
                "score": candidate.get("score"),
                "n_atoms": candidate.get("n_atoms"),
                "steps_completed": candidate.get("steps_completed"),
                "n_frames": candidate.get("n_frames"),
                "max_force_relative_reduction":
                    metrics.get("max_force_relative_reduction"),
                "rms_force_relative_reduction":
                    metrics.get("rms_force_relative_reduction"),
                "max_dr_relative_reduction":
                    metrics.get("max_dr_relative_reduction"),
                "energy_oscillation_fraction":
                    metrics.get("energy_oscillation_fraction"),
                "scheduler_job_id": candidate.get("scheduler_job_id"),
                "wall_seconds": candidate.get("wall_seconds"),
                "peak_rss_mb": candidate.get("peak_rss_mb"),
                "reasons": "; ".join(candidate.get("reasons") or []),
            })
    return dest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("analyze")
    p.add_argument("--plan", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--csv", default=None)
    p.add_argument("--write-final", action="store_true")
    p = sub.add_parser("validate")
    p.add_argument("--analysis", required=True)
    p.add_argument("--fingerprint", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "analyze":
        fingerprint = fp.load(Path(args.fingerprint))
        analysis = analyze_plan(_rooted(args.plan),
                                target_fingerprint=fingerprint,
                                write_final=args.write_final)
        analysis["fingerprint"] = {"path": rel(_rooted(args.fingerprint)),
                                   "sha256": sha(_rooted(args.fingerprint)),
                                   "flat": fp.flat(fingerprint)}
        dest = _rooted(args.out)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(analysis, indent=2, ensure_ascii=True) + "\n",
                        encoding="utf-8")
        if args.csv:
            write_csv(analysis, _rooted(args.csv))
        print(json.dumps({"status": analysis["status"],
                          "selected": analysis["selected"],
                          "selected_job_id": analysis["selected_job_id"],
                          "n_valid": analysis["n_valid"],
                          "reason": analysis["no_winner_reason"]}, indent=2))
        return 0
    verdict = validate_analysis(_rooted(args.analysis),
                                fingerprint_path=_rooted(args.fingerprint))
    print(json.dumps(verdict, indent=2, ensure_ascii=True))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
