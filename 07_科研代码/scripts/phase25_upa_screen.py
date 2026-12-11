#!/usr/bin/env python
"""Phase 25 Neutral UPA optimizer screen (input builder + frozen-rule analyser).

The four candidates and the selection rule are unchanged from Phase 24
(``phase24-screen-rule-v1``, SHA-256 ``869bd053...2c6f9c``).  Inputs are only
built when a Phase 25 cutoff force QC passes on the frozen target build.

Phase 25 adds a stricter acceptance layer: a winner is only selected when at
least two candidates are valid *and* the score margin is at least 0.02.  It never
uses the lowest total energy and never forces a winner.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import timezone, datetime
from pathlib import Path

import phase22_topology as topo
import phase24_build_upa_inputs as builder
import phase24_upa_geometry as p24geo
import phase24_upa_screen_analyze as rule
import phase25_fingerprint as fp
import phase25_force_compare as fc

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
OUTDIR = ROOT / "03_UPA分子研究/Phase25_UPA_QM/optimizers"
PLAN = OUTDIR / "screening_plan.csv"
ANALYSIS = ROOT / "03_UPA分子研究/Phase25_UPA_QM/optimizer_screen_analysis.json"
CSV_OUT = ROOT / "03_UPA分子研究/Phase25_UPA_QM/optimizer_screen_analysis.csv"
GEOMETRY = p24geo.REFERENCE_UPA
GEOMETRY_SHA = p24geo.REFERENCE_UPA_SHA
UPA_ATOMS = 46
SCREEN = (("A", "BFGS", None), ("B", "BFGS", 0.10),
          ("C", "BFGS", 0.05), ("D", "LBFGS", None))
STAGES = ("s1", "s2", "s3", "s4")
SELECTION_RULE = rule.SELECTION_RULE
SELECTION_RULE_SHA = rule.SELECTION_RULE_SHA
EXPECTED_RULE_SHA = "869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c"
STALE = (".out", ".exit_code", ".resources", ".jobmeta.json", "-pos-1.xyz",
         "-1.restart", "-RESTART.wfn", ".rss_samples", ".stderr")
if SELECTION_RULE_SHA != EXPECTED_RULE_SHA:
    raise RuntimeError("the frozen screen rule changed: "
                       f"{SELECTION_RULE_SHA} != {EXPECTED_RULE_SHA}")


class ScreenError(Exception):
    pass


def sha(path: Path) -> str:
    return p24geo.sha(path)


def rel(path: Path) -> str:
    return p24geo.rel(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def flat_fingerprint(fingerprint: dict) -> dict:
    target = (fingerprint or {}).get("target") or {}
    return {"binary_sha256": target.get("binary_sha256", ""),
            "cp2k_version": target.get("cp2k_version", ""),
            "source_revision": target.get("source_revision", ""),
            "cluster_identity": target.get("cluster_identity", ""),
            **(target.get("data_files") or {})}


def _stale(directory: Path) -> list:
    if not directory.exists():
        return []
    return [p.name for p in sorted(directory.iterdir())
            if any(p.name.endswith(s) for s in STALE)]


def build_inputs(cutoff: float, force_qc: Path, *, outdir: Path = OUTDIR,
                 fingerprint_path: Path | None = None,
                 manifest_input_sha: str | None = None) -> dict:
    if cutoff not in fc.ALLOWED_CANDIDATES:
        raise ScreenError(f"cutoff {cutoff} is not a validated candidate")
    verdict = fc.validate_qc(
        Path(force_qc), expected_cutoff=cutoff,
        fingerprint_path=Path(fingerprint_path) if fingerprint_path else None,
        manifest_cutoff=cutoff, manifest_input_sha=manifest_input_sha,
        detail_path=None)
    if not verdict["ok"]:
        raise ScreenError(f"cutoff force QC rejected: {verdict['reasons']}")
    if sha(GEOMETRY) != GEOMETRY_SHA:
        raise ScreenError("reference geometry SHA changed")
    _, atoms = topo.read_xyz(GEOMETRY)
    if len(atoms) != UPA_ATOMS:
        raise ScreenError(f"reference geometry has {len(atoms)} atoms")
    outdir = Path(outdir)
    rows = []
    texts = {}
    for label, optimizer, trust in SCREEN:
        job = f"upa_neutral_c1_screen_{label}"
        project = f"phase25_{job}"
        run_dir = outdir / "screen" / label
        stale = _stale(run_dir)
        if stale:
            raise ScreenError(f"{rel(run_dir)} already has artefacts: {stale}")
        run_dir.mkdir(parents=True, exist_ok=True)
        header = (
            f"# Phase 25 Neutral UPA optimizer screen {label}\n"
            f"# Geometry: {rel(GEOMETRY)} (SHA-256 {GEOMETRY_SHA}; Phase 20 8-step "
            "pre-optimisation, NOT a converged structure)\n"
            f"# Cutoff force QC: {rel(force_qc)} (SHA-256 {sha(force_qc)})\n"
            f"# Optimizer {optimizer}"
            + (f", TRUST_RADIUS {trust:g} A" if trust is not None else "") + "\n"
            f"# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF {cutoff:g} Ry, "
            "REL_CUTOFF 80 Ry, 30 A box, ANALYTIC, SMEAR OFF\n"
            "# 20-step screen only; no production continuation is implied.\n")
        text = builder.render_upa(project, atoms, cutoff=cutoff,
                                  optimizer=optimizer, trust_radius=trust,
                                  max_iter=20, header=header)
        inp = run_dir / f"{job}.inp"
        inp.write_text(text, encoding="utf-8", newline="\n")
        rows.append({
            "job_id": job, "label": label, "optimizer": optimizer,
            "trust_radius_A": "" if trust is None else f"{trust:g}",
            "max_iter": 20, "cutoff_Ry": cutoff, "rel_cutoff_Ry": 80,
            "box_A": 30, "charge": 0, "multiplicity": 1, "n_atoms": UPA_ATOMS,
            "geometry": rel(GEOMETRY), "geometry_sha256": GEOMETRY_SHA,
            "project": project, "run_dir": rel(run_dir), "input": rel(inp),
            "input_sha256": sha(inp), "write_wfn": True,
            "scf_guess": "ATOMIC", "status": "WAIT_SCREEN_RUN",
        })
        texts[label] = builder.normalised_without_optimizer(text)
    baseline = texts["A"]
    for label, text in texts.items():
        if text != baseline:
            raise ScreenError(f"screen {label} differs beyond optimizer/project")
    outdir.mkdir(parents=True, exist_ok=True)
    plan = outdir / "screening_plan.csv"
    with plan.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return {"plan": plan, "rows": rows, "cutoff_Ry": cutoff,
            "plan_sha256": sha(plan), "rule_sha256": SELECTION_RULE_SHA}


def analyze_plan(plan_path: Path = PLAN, *,
                 fingerprint_path: Path | None = None) -> dict:
    plan_path = Path(plan_path)
    fingerprint = None
    if fingerprint_path is not None:
        fingerprint = flat_fingerprint(fp.load(Path(fingerprint_path)))
    analysis = rule.analyze_plan(plan_path, root=ROOT,
                                target_fingerprint=fingerprint)
    analysis["kind"] = "phase25_screen_analysis"
    analysis["phase"] = PHASE
    analysis["generated_utc"] = utc_now()
    analysis["selection_rule"] = SELECTION_RULE
    analysis["selection_rule_sha256"] = SELECTION_RULE_SHA
    analysis["fingerprint"] = ({"path": rel(Path(fingerprint_path)),
                                "sha256": sha(Path(fingerprint_path)),
                                "flat": fingerprint}
                               if fingerprint_path else None)
    candidates = analysis.get("candidates") or []
    for candidate in candidates:
        candidate["n_atoms"] = (candidate.get("last_frame_xyz") or {}).get("n_atoms")
        candidate["valid"] = bool(candidate.get("output_valid"))
        if candidate.get("input"):
            candidate["output"] = str(Path(candidate["input"]).with_suffix(".out"))
    valid = [c for c in candidates if c.get("valid")]
    selected_label = analysis.get("selected")
    selected_candidate = None
    if selected_label:
        if len(valid) < 2:
            analysis["selected"] = None
            analysis["no_winner_reason"] = ("SECOND_PLACE_UNAVAILABLE: a score "
                                            "margin of 0.02 cannot be shown with "
                                            "fewer than two valid candidates")
        else:
            selected_candidate = next((c for c in valid
                                       if c.get("label") == selected_label), None)
            if selected_candidate is None:
                analysis["selected"] = None
                analysis["no_winner_reason"] = "SELECTED_CANDIDATE_NOT_VALID"
    analysis["selected_candidate"] = selected_candidate
    analysis["selected_job_id"] = (selected_candidate or {}).get("job_id")
    analysis["n_valid"] = len(valid)
    return analysis


def validate_analysis(path: Path, *, fingerprint_path: Path | None = None) -> dict:
    path = Path(path)
    reasons = []
    if not path.exists():
        return {"ok": False, "reasons": ["ANALYSIS_FILE_MISSING"],
                "selected": None, "selected_job_id": None,
                "selection_rule_sha256": SELECTION_RULE_SHA, "candidates": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"ok": False, "reasons": [f"ANALYSIS_JSON_INVALID:{exc}"],
                "selected": None, "selected_job_id": None,
                "selection_rule_sha256": SELECTION_RULE_SHA, "candidates": []}
    if data.get("kind") != "phase25_screen_analysis":
        reasons.append(f"WRONG_EVIDENCE_KIND:{data.get('kind')}")
    if data.get("selection_rule_sha256") != EXPECTED_RULE_SHA:
        reasons.append("SELECTION_RULE_SHA_CHANGED")
    if data.get("selection_rule") != SELECTION_RULE:
        reasons.append("SELECTION_RULE_DICTIONARY_CHANGED")
    selected = data.get("selected")
    selected_candidate = data.get("selected_candidate") or {}
    if selected:
        if (data.get("selected_job_id") != selected_candidate.get("job_id")):
            reasons.append("SELECTED_JOB_ID_INCONSISTENT")
        if not selected_candidate.get("valid"):
            reasons.append("SELECTED_CANDIDATE_NOT_VALID")
        metrics = selected_candidate.get("metrics") or {}
        rf = metrics.get("max_force_relative_reduction")
        if rf is None or rf < SELECTION_RULE["minimum_max_force_reduction"]:
            reasons.append(f"SELECTED_MAX_FORCE_REDUCTION={rf}")
        scores = sorted([c.get("score") or 0 for c in data.get("candidates") or []
                         if c.get("valid")], reverse=True)
        if len(scores) < 2:
            reasons.append("SECOND_PLACE_UNAVAILABLE")
        elif scores[0] - scores[1] < \
                SELECTION_RULE["minimum_score_margin_over_second"]:
            reasons.append("SCORE_MARGIN_BELOW_RULE")
        # The selected candidate must still match the files on disk.
        for key, sha_key in (("input", "input_sha256"), ("output", "output_sha256")):
            value = selected_candidate.get(key)
            expected = selected_candidate.get(sha_key)
            if not value:
                reasons.append(f"SELECTED_{key.upper()}_MISSING")
            elif not (ROOT / value).exists():
                reasons.append(f"SELECTED_{key.upper()}_FILE_MISSING")
            elif expected and sha(ROOT / value) != expected:
                reasons.append(f"SELECTED_{key.upper()}_SHA_MISMATCH")
        if (selected_candidate.get("n_atoms") or 0) != UPA_ATOMS:
            reasons.append("SELECTED_ATOMS_NOT_46")
    else:
        if data.get("status") not in ("WAIT_SCREEN_INPUT", "WAIT_SCREEN_OUTPUT",
                                      "SCREEN_FAILED", "SCREEN_COMPLETE"):
            reasons.append(f"SCREEN_STATUS={data.get('status')}")
    if fingerprint_path is not None:
        fingerprint = fp.load(Path(fingerprint_path))
        if data.get("fingerprint") is None:
            reasons.append("FINGERPRINT_NOT_RECORDED")
        elif data["fingerprint"].get("sha256") != sha(Path(fingerprint_path)):
            reasons.append("FINGERPRINT_SHA_CHANGED")
        elif data["fingerprint"].get("flat") != flat_fingerprint(fingerprint):
            reasons.append("FINGERPRINT_CONTENT_CHANGED")
    # Independent re-analysis when the plan is still available.
    plan = data.get("plan")
    if plan and (ROOT / plan).exists():
        rerun = analyze_plan(ROOT / plan,
                             fingerprint_path=Path(fingerprint_path)
                             if fingerprint_path else None)
        if rerun.get("selected_job_id") != data.get("selected_job_id"):
            reasons.append("REANALYSIS_SELECTED_DIFFERS")
        stored_scores = {c.get("label"): c.get("score")
                         for c in data.get("candidates") or []}
        for candidate in rerun.get("candidates") or []:
            if abs(float(stored_scores.get(candidate.get("label")) or 0) -
                   float(candidate.get("score") or 0)) > 1e-9:
                reasons.append(f"REANALYSIS_SCORE_DIFFERS:{candidate.get('label')}")
        if rerun.get("selection_rule_sha256") != EXPECTED_RULE_SHA:
            reasons.append("REANALYSIS_RULE_CHANGED")
    return {"ok": not reasons, "reasons": list(dict.fromkeys(reasons)),
            "selected": data.get("selected"),
            "selected_job_id": data.get("selected_job_id"),
            "selection_rule_sha256": data.get("selection_rule_sha256"),
            "candidates": data.get("candidates") or [],
            "n_valid": data.get("n_valid")}


def write_csv(analysis: dict, dest: Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fields = ["label", "job_id", "optimizer", "trust_radius_A", "valid",
              "score", "max_force_first", "max_force_last",
              "max_force_relative_reduction", "rms_force_relative_reduction",
              "max_dr_relative_reduction", "energy_oscillation_fraction",
              "n_frames", "steps_completed", "reasons"]
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for candidate in analysis.get("candidates") or []:
            metrics = candidate.get("metrics") or {}
            writer.writerow({
                "label": candidate.get("label"), "job_id": candidate.get("job_id"),
                "optimizer": candidate.get("optimizer"),
                "trust_radius_A": candidate.get("trust_radius_A") or "",
                "valid": candidate.get("valid"), "score": candidate.get("score"),
                **{key: metrics.get(key) for key in fields
                   if key in metrics},
                "n_frames": candidate.get("n_frames"),
                "steps_completed": candidate.get("steps_completed"),
                "reasons": "; ".join(candidate.get("reasons") or []),
            })
    return dest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("build")
    p.add_argument("--cutoff", type=float, required=True)
    p.add_argument("--force-qc", required=True)
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))

    p = sub.add_parser("analyze")
    p.add_argument("--plan", default=str(PLAN.relative_to(ROOT)))
    p.add_argument("--fingerprint", default=None)
    p.add_argument("--out", default=str(ANALYSIS.relative_to(ROOT)))
    p.add_argument("--csv", default=str(CSV_OUT.relative_to(ROOT)))

    p = sub.add_parser("validate")
    p.add_argument("--analysis", default=str(ANALYSIS.relative_to(ROOT)))
    p.add_argument("--fingerprint", default=None)

    args = ap.parse_args(argv)
    if args.cmd == "build":
        info = build_inputs(args.cutoff, ROOT / args.force_qc,
                            outdir=ROOT / args.outdir,
                            fingerprint_path=ROOT / args.fingerprint
                            if args.fingerprint else None,
                            manifest_input_sha=args.manifest_input_sha)
        print(json.dumps({"plan": rel(info["plan"]),
                          "plan_sha256": info["plan_sha256"],
                          "n_inputs": len(info["rows"])}, indent=2))
        return 0
    if args.cmd == "analyze":
        analysis = analyze_plan(ROOT / args.plan,
                                fingerprint_path=ROOT / args.fingerprint
                                if args.fingerprint else None)
        dest = ROOT / args.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(analysis, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        write_csv(analysis, ROOT / args.csv)
        print(json.dumps({"status": analysis.get("status"),
                          "selected": analysis.get("selected"),
                          "selected_job_id": analysis.get("selected_job_id"),
                          "n_valid": analysis.get("n_valid")}, indent=2))
        return 0
    verdict = validate_analysis(ROOT / args.analysis,
                                fingerprint_path=ROOT / args.fingerprint
                                if args.fingerprint else None)
    print(json.dumps(verdict, indent=2, ensure_ascii=False))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
