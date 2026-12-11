#!/usr/bin/env python
"""Phase 25 Neutral UPA staged GEO_OPT input builder.

Each stage is an independent job with its own PROJECT, directory, input, output,
resources, WFN, restart and trajectory.  The next stage geometry is taken from
the **last frame** of the previous stage trajectory (never frame 0), and the
previous WFN is copied under the new PROJECT name only after its restart read was
verified.

A stage stops as soon as the four GEO_OPT criteria are satisfied; the four-stage
layout is a ceiling, not a requirement to run 200 steps.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import phase22_topology as topo
import phase23_force_compare as base
import phase24_build_upa_inputs as builder
import phase24_upa_geometry as p24geo
import phase25_fingerprint as fp
import phase25_upa_geometry as geo

ROOT = Path(__file__).resolve().parents[2]
PHASE = 25
OUTDIR = ROOT / "03_UPA分子研究/Phase25_UPA_QM/optimizers"
STAGES = ("s1", "s2", "s3", "s4")
STAGE_MAX_ITER = 50
UPA_ATOMS = 46
STALE = (".out", ".exit_code", ".resources", ".jobmeta.json", "-pos-1.xyz",
         "-1.restart", "-RESTART.wfn", "-RESTART.input.wfn", ".rss_samples",
         ".stderr")


class BuildError(Exception):
    pass


def sha(path: Path) -> str:
    return p24geo.sha(path)


def rel(path: Path) -> str:
    return p24geo.rel(path)


def _stale(directory: Path) -> list:
    if not directory.exists():
        return []
    return [p.name for p in sorted(directory.iterdir())
            if any(p.name.endswith(s) for s in STALE)]


def _stage_dir(label: str, stage: str, outdir: Path) -> Path:
    return Path(outdir) / "production" / f"{label}_{stage}"


def _read_screen(screen_qc: Path) -> dict:
    qc = json.loads(Path(screen_qc).read_text(encoding="utf-8"))
    if qc.get("kind") != "phase25_screen_qc" or qc.get("status") != "PASS":
        raise BuildError("screen QC is not a PASS")
    selected = qc.get("selected_candidate") or {}
    if not selected:
        raise BuildError("screen QC has no selected candidate")
    return selected


def _read_previous(previous_qc: Path) -> dict:
    qc = json.loads(Path(previous_qc).read_text(encoding="utf-8"))
    if qc.get("kind") != "phase25_wfn_restart_qc" or not qc.get("wfn_upa_verified"):
        raise BuildError("previous stage WFN was not verified")
    return qc


def build_stage(label: str, stage: str, *,
                screen_qc: Path | None = None,
                previous_qc: Path | None = None,
                fingerprint_path: Path | None = None,
                outdir: Path = OUTDIR,
                max_iter: int = STAGE_MAX_ITER) -> dict:
    if stage not in STAGES:
        raise BuildError(f"unknown stage {stage!r}")
    if (stage == "s1") == (previous_qc is not None):
        raise BuildError("s1 needs --screen-qc; later stages need --previous-qc")
    if stage == "s1":
        if screen_qc is None:
            raise BuildError("s1 needs --screen-qc")
        selected = _read_screen(screen_qc)
        source_final = ROOT / selected["final_xyz"]["path"]
        source_final_sha = selected["final_xyz"]["sha256"]
        source_wfn = ROOT / selected["wfn"]["path"]
        source_wfn_sha = selected["wfn"]["sha256"]
        source_job = selected.get("job_id", "")
        provenance = {"kind": "screen_qc", "path": rel(Path(screen_qc)),
                      "sha256": sha(Path(screen_qc)), "job_id": source_job}
        optimizer = selected.get("optimizer", "BFGS")
        trust = selected.get("trust_radius_A")
    else:
        previous = _read_previous(Path(previous_qc))
        source_final = ROOT / previous["stage_final_xyz"]["path"]
        source_final_sha = previous["stage_final_xyz"]["sha256"]
        source_wfn = ROOT / previous["output_wfn"]["path"]
        source_wfn_sha = previous["output_wfn"]["sha256"]
        provenance = {"kind": "previous_stage_qc",
                      "path": rel(Path(previous_qc)),
                      "sha256": sha(Path(previous_qc)),
                      "job_id": previous.get("stage_job_id", "")}
        optimizer = previous.get("optimizer", "BFGS")
        trust = previous.get("trust_radius_A")
    if not source_final.exists() or sha(source_final) != source_final_sha:
        raise BuildError("source final frame is missing or changed")
    if not source_wfn.exists() or sha(source_wfn) != source_wfn_sha:
        raise BuildError("source WFN is missing or changed")
    single = p24geo.read_single_frame(source_final)
    if single["n_frames"] != 1 or len(single["atoms"]) != UPA_ATOMS:
        raise BuildError("source final frame is not a 46-atom single frame")
    if [a[0] for a in single["atoms"]] != geo.reference_elements():
        raise BuildError("source final frame element order differs")
    if fingerprint_path is not None:
        fingerprint = fp.load(Path(fingerprint_path))
        if fingerprint.get("status") != "FROZEN":
            raise BuildError("target build fingerprint is not FROZEN")

    job = f"upa_neutral_c1_prod_{label}_{stage}"
    project = f"phase25_{job}"
    run_dir = _stage_dir(label, stage, outdir)
    stale = _stale(run_dir)
    if stale:
        raise BuildError(f"{rel(run_dir)} already has artefacts: {stale}")
    run_dir.mkdir(parents=True, exist_ok=True)
    header = (
        f"# Phase 25 Neutral UPA production stage {stage} ({label})\n"
        f"# Geometry: last frame of {provenance['kind']} job "
        f"{provenance['job_id']} ({rel(source_final)}, SHA-256 {source_final_sha})\n"
        f"# WFN: {rel(source_wfn)} (SHA-256 {source_wfn_sha})\n"
        f"# SCF_GUESS RESTART; MAX_ITER {max_iter}; four-criterion convergence.\n"
        "# This is a real continuation job, not a screening run.\n")
    trust_value = None
    if trust not in (None, "", "default"):
        try:
            trust_value = float(trust)
        except (TypeError, ValueError):
            trust_value = None
    text = builder.render_upa(project, single["atoms"], cutoff=_cutoff(outdir),
                              optimizer=optimizer, trust_radius=trust_value,
                              max_iter=max_iter, header=header,
                              restart_guess=True)
    inp = run_dir / f"{job}.inp"
    inp.write_text(text, encoding="utf-8", newline="\n")
    # Verify the rendered coordinates are exactly the source last frame.
    summary = base.read_input(inp)
    delta = p24geo.max_coord_delta(single["atoms"], summary["atoms"])
    if delta is None or delta > 1e-8:
        raise BuildError(f"rendered coordinates differ from the source frame: {delta}")
    # Place the source WFN under the new PROJECT name (input copy).
    wfn_copy = run_dir / f"{project}-RESTART.wfn"
    wfn_copy.write_bytes(source_wfn.read_bytes())
    if sha(wfn_copy) != source_wfn_sha:
        raise BuildError("copied WFN SHA does not match the source")
    row = {
        "label": label, "stage": stage, "job_id": job, "project": project,
        "optimizer": optimizer,
        "trust_radius_A": "" if trust_value is None else f"{trust_value:g}",
        "max_iter": max_iter, "cutoff_Ry": summary["cutoff_Ry"],
        "rel_cutoff_Ry": summary["rel_cutoff_Ry"], "n_atoms": UPA_ATOMS,
        "run_dir": rel(run_dir), "input": rel(inp), "input_sha256": sha(inp),
        "source_final_xyz": rel(source_final),
        "source_final_xyz_sha256": source_final_sha,
        "source_wfn": rel(source_wfn), "source_wfn_sha256": source_wfn_sha,
        "provenance": json.dumps(provenance),
        "status": "WAIT_RUN",
    }
    plan = Path(outdir) / "production_plan.csv"
    existing = []
    if plan.exists():
        with plan.open(encoding="utf-8-sig", newline="") as fh:
            existing = list(csv.DictReader(fh))
    existing = [r for r in existing
                if not (r.get("label") == label and r.get("stage") == stage)]
    existing.append(row)
    plan.parent.mkdir(parents=True, exist_ok=True)
    with plan.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(row))
        writer.writeheader()
        writer.writerows(existing)
    return {"row": row, "plan": plan, "plan_sha256": sha(plan),
            "input": inp, "run_dir": run_dir, "wfn": wfn_copy}


def _cutoff(outdir: Path) -> float:
    """Cutoff comes from the validated screening plan built before any stage."""
    plan = Path(outdir) / "screening_plan.csv"
    if not plan.exists():
        raise BuildError("screening plan missing; build the screen inputs first")
    with plan.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise BuildError("screening plan is empty")
    return float(rows[0]["cutoff_Ry"])


def finalize_stage(label: str, stage: str, *, outdir: Path = OUTDIR,
                   fingerprint_path: Path | None = None) -> dict:
    run_dir = _stage_dir(label, stage, outdir)
    job = f"upa_neutral_c1_prod_{label}_{stage}"
    inp = run_dir / f"{job}.inp"
    project = f"phase25_{job}"
    if not inp.exists():
        raise BuildError(f"input missing: {inp}")
    trajectory = run_dir / f"{project}-pos-1.xyz"
    final_xyz = run_dir / f"{project}_final_converged.xyz"
    frame = geo.extract_final_frame(trajectory, final_xyz)
    evidence = geo.build_evidence(inp, final_xyz,
                                  evidence_out=run_dir / "geometry_evidence.json",
                                  fingerprint_path=fingerprint_path,
                                  expected_cutoff=None)
    return {"final_frame": frame, "evidence": evidence,
            "evidence_path": run_dir / "geometry_evidence.json"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("stage")
    p.add_argument("--label", required=True, choices=("A", "B", "C", "D"))
    p.add_argument("--stage", required=True, choices=STAGES)
    p.add_argument("--screen-qc", default=None)
    p.add_argument("--previous-qc", default=None)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--max-iter", type=int, default=STAGE_MAX_ITER)
    p.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))

    p = sub.add_parser("finalize")
    p.add_argument("--label", required=True, choices=("A", "B", "C", "D"))
    p.add_argument("--stage", required=True, choices=STAGES)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))

    args = ap.parse_args(argv)
    try:
        if args.cmd == "stage":
            info = build_stage(
                args.label, args.stage,
                screen_qc=ROOT / args.screen_qc if args.screen_qc else None,
                previous_qc=ROOT / args.previous_qc if args.previous_qc else None,
                fingerprint_path=ROOT / args.fingerprint,
                outdir=ROOT / args.outdir, max_iter=args.max_iter)
            print(json.dumps({"input": rel(info["input"]),
                              "input_sha256": sha(info["input"]),
                              "run_dir": rel(info["run_dir"]),
                              "wfn": rel(info["wfn"]),
                              "plan_sha256": info["plan_sha256"]}, indent=2))
            return 0
        info = finalize_stage(args.label, args.stage,
                              outdir=ROOT / args.outdir,
                              fingerprint_path=ROOT / args.fingerprint)
        print(json.dumps({"converged": info["evidence"]["converged"],
                          "final_xyz": rel(info["final_frame"]["final_xyz"]["path"]),
                          "n_frames": info["final_frame"]["trajectory"]["n_frames"]},
                         indent=2))
        return 0
    except (BuildError, geo.GeometryError, p24geo.GeometryError) as exc:
        raise SystemExit(str(exc))


if __name__ == "__main__":
    sys.exit(main())
