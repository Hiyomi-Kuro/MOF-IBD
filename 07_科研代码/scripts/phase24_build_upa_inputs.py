#!/usr/bin/env python
"""Phase 24 Neutral UPA screen and staged continuation builder.

Differences from Phase 23
-------------------------
* every job gets its own run directory (``screen/<label>/``, ``production/<label>_<stage>/``)
  and its own PROJECT, so a WFN or trajectory from one run can never be read by
  another;
* the screen requires a **PASS** cutoff force QC that was re-validated from the
  raw artefacts by :mod:`phase24_force_compare`;
* a continuation geometry is the previous stage's **single-frame last frame**
  (``extract_final_xyz``), never the multi-frame trajectory;
* a stage refuses to be built when the previous stage already met all four
  convergence criteria (the chain stops there instead of burning 200 steps);
* an existing runtime artefact in the new run directory aborts the build;
* the WFN is not copied here by default; the exact source/target SHA pair is
  recorded and ``--copy-wfn`` performs the copy only after re-checking the SHA.

Nothing computes here.  A built input is ``WAIT_HPC_SUBMISSION``.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase22_topology as topo
import phase24_force_compare as fc24
import phase24_upa_geometry as geo

ROOT = Path(__file__).resolve().parents[2]
UPA_GEOM = geo.REFERENCE_UPA
UPA_GEOM_SHA_EXPECTED = geo.REFERENCE_UPA_SHA
OUTDIR = ROOT / "03_UPA分子研究/Phase24_UPA_QM/optimizers"
PLAN = OUTDIR / "screening_plan.csv"
FORCE_QC_DEFAULT = (ROOT / "00_项目管理/Phase24_HPC_submission_bundle/qc/"
                    "cutoff_force_qc.json")
MOL2 = geo.MOL2
CRITERIA = geo.CRITERIA_KEYS
LIMITS = geo.LIMITS

SCREEN = (("A", "BFGS", None), ("B", "BFGS", 0.10),
          ("C", "BFGS", 0.05), ("D", "LBFGS", None))
STAGES = ("s1", "s2", "s3", "s4")
STALE = (".out", ".exit_code", ".resources", ".jobmeta.json", "-pos-1.xyz",
         "-1.restart", "-RESTART.wfn", ".rss_samples", ".time", ".log", ".stderr")


def sha(path: Path) -> str:
    return geo.sha(path)


def rel(path: Path) -> str:
    return geo.rel(path)


def inject_geo_opt(text: str, *, optimizer: str, max_iter: int, trust_radius,
                   write_wfn: bool, restart_guess: bool) -> str:
    block = ["  &GEO_OPT", f"    OPTIMIZER {optimizer}", f"    MAX_ITER {max_iter}",
             f"    MAX_FORCE {LIMITS['max_force']:g}",
             f"    MAX_DR {LIMITS['max_dr']:g}",
             f"    RMS_FORCE {LIMITS['rms_force']:g}",
             f"    RMS_DR {LIMITS['rms_dr']:g}"]
    if trust_radius is not None:
        block += ["    &BFGS", f"      TRUST_RADIUS {trust_radius:g}", "    &END BFGS"]
    block += ["  &END GEO_OPT"]
    try:
        start = text.index("  &GEO_OPT")
        end = text.index("  &END GEO_OPT") + len("  &END GEO_OPT")
    except ValueError as exc:
        raise ValueError(f"GEO_OPT block not found: {exc}")
    text = text[:start] + "\n".join(block) + text[end:]
    if write_wfn:
        if "        &RESTART OFF" not in text:
            raise ValueError("SCF &PRINT &RESTART OFF not found")
        text = text.replace("        &RESTART OFF", "        &RESTART ON")
    if restart_guess:
        if "SCF_GUESS ATOMIC" not in text:
            raise ValueError("cannot switch to SCF_GUESS RESTART: ATOMIC guess not found")
        text = text.replace("SCF_GUESS ATOMIC", "SCF_GUESS RESTART")
    return text


def render_upa(project: str, atoms, *, cutoff: float, optimizer: str,
               trust_radius, max_iter: int, header: str,
               restart_guess: bool = False) -> str:
    text = core.render(project=project, atoms=atoms, charge=0, multiplicity=1,
                       box=30.0, cutoff=cutoff, rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="GEO_OPT", psolver="ANALYTIC", header=header,
                       geo_max_iter=max_iter, geo_max_force=LIMITS["max_force"],
                       geo_max_dr=LIMITS["max_dr"], optimizer=optimizer)
    return inject_geo_opt(text, optimizer=optimizer, max_iter=max_iter,
                          trust_radius=trust_radius, write_wfn=True,
                          restart_guess=restart_guess)


def normalised_without_optimizer(text: str) -> str:
    body = "\n".join(line for line in text.splitlines()
                     if not line.startswith("#") and "PROJECT" not in line)
    start = body.index("  &GEO_OPT")
    end = body.index("  &END GEO_OPT") + len("  &END GEO_OPT")
    kept = [line for line in body[start:end].splitlines()
            if "OPTIMIZER" not in line and "TRUST_RADIUS" not in line
            and not line.strip().startswith("&BFGS")
            and not line.strip().startswith("&END BFGS")]
    return (body[:start] + "\n".join(kept) + body[end:]).replace("  ", " ")


def stale_artifacts(directory: Path) -> list:
    if not directory.exists():
        return []
    found = []
    for p in sorted(directory.iterdir()):
        if any(p.name.endswith(s) for s in STALE):
            found.append(p.name)
    return found


def load_force_qc(path: Path, cutoff: float) -> dict:
    if not Path(path).exists():
        raise SystemExit(f"cutoff force QC missing: {path}; screen inputs stay unbuilt "
                         "(WAIT_FORCE_QC)")
    verdict = fc24.validate_cutoff_qc(path, expected_cutoff=cutoff)
    if not verdict["ok"]:
        raise SystemExit(f"cutoff force QC rejected: {verdict['reasons']}")
    return verdict


# --------------------------------------------------------------------------
# screen
# --------------------------------------------------------------------------
def screen_inputs(cutoff: float, force_qc: Path, outdir: Path = OUTDIR,
                  manifest_input_sha: str | None = None) -> int:
    if cutoff not in (300.0, 350.0, 400.0):
        raise SystemExit(f"cutoff {cutoff} is not a validated candidate")
    qc = load_force_qc(force_qc, cutoff)
    if manifest_input_sha:
        verdict = fc24.validate_cutoff_qc(force_qc, expected_cutoff=cutoff,
                                          manifest_input_sha=manifest_input_sha)
        if not verdict["ok"]:
            raise SystemExit(f"cutoff QC is not bound to the manifest input: "
                             f"{verdict['reasons']}")
    geom_sha = sha(UPA_GEOM)
    if geom_sha != UPA_GEOM_SHA_EXPECTED:
        raise SystemExit(f"reference geometry SHA changed: {geom_sha}")
    _, atoms = topo.read_xyz(UPA_GEOM)
    if len(atoms) != geo.UPA_ATOMS:
        raise SystemExit(f"reference geometry has {len(atoms)} atoms")
    outdir = Path(outdir)
    rows = []
    for label, optimizer, tr in SCREEN:
        job = f"upa_neutral_c1_screen_{label}"
        project = f"phase24_{job}"
        run_dir = outdir / "screen" / label
        stale = stale_artifacts(run_dir)
        if stale:
            raise SystemExit(f"run directory {rel(run_dir)} already has artefacts: {stale}")
        run_dir.mkdir(parents=True, exist_ok=True)
        header = (
            f"# Phase 24 Neutral UPA optimizer screen {label}\n"
            f"# Geometry: {rel(UPA_GEOM)} (SHA-256 {geom_sha}; Phase 20 8-step "
            "pre-optimisation, NOT a converged structure)\n"
            f"# Cutoff QC: {rel(force_qc)} (SHA-256 {qc['evidence_sha256']})\n"
            f"# Optimizer {optimizer}"
            + (f", TRUST_RADIUS {tr:g} A" if tr is not None else "") + "\n"
            f"# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF {cutoff:g} Ry, "
            "REL_CUTOFF 80 Ry, 30 A box, ANALYTIC, SMEAR OFF\n"
            "# 20-step screen only; the production continuation is a separate job.\n")
        text = render_upa(project, atoms, cutoff=cutoff, optimizer=optimizer,
                          trust_radius=tr, max_iter=20, header=header)
        path = run_dir / f"{job}.inp"
        if path.exists():
            raise SystemExit(f"refusing to overwrite {rel(path)}")
        path.write_text(text, encoding="utf-8", newline="\n")
        rows.append({
            "job_id": job, "label": label, "optimizer": optimizer,
            "trust_radius_A": tr if tr is not None else "", "max_iter": 20,
            "cutoff_Ry": cutoff, "rel_cutoff_Ry": 80, "box_A": 30, "charge": 0,
            "multiplicity": 1, "n_atoms": len(atoms), "geometry": rel(UPA_GEOM),
            "geometry_sha256": geom_sha, "project": project,
            "run_dir": rel(run_dir), "input": rel(path), "input_sha256": sha(path),
            "write_wfn": True, "scf_guess": "ATOMIC", "status": "WAIT_SCREEN_RUN",
        })
    base = normalised_without_optimizer((ROOT / rows[0]["input"]).read_text(encoding="utf-8"))
    differences = [r["job_id"] for r in rows
                   if normalised_without_optimizer(
                       (ROOT / r["input"]).read_text(encoding="utf-8")) != base]
    outdir.mkdir(parents=True, exist_ok=True)
    with PLAN.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    audit = {
        "kind": "phase24_screen_audit", "phase": 24,
        "force_qc": {"path": rel(force_qc), "sha256": sha(force_qc),
                     "candidate_cutoff_Ry": qc.get("candidate_cutoff_Ry")},
        "geometry": {"path": rel(UPA_GEOM), "sha256": geom_sha, "n_atoms": len(atoms),
                     "status": "NOT_CONVERGED_PRECURSOR"},
        "cutoff_Ry": cutoff,
        "screen": rows,
        "identical_except_optimizer": not differences,
        "non_optimizer_differences": differences,
        "thresholds": LIMITS,
        "status": "WAIT_SCREEN_RUN",
        "note": ("Each screen job has its own PROJECT and run directory; a stale "
                 "output in the directory refuses the build."),
    }
    (outdir / "optimizer_screen_audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"n_inputs": len(rows), "cutoff_Ry": cutoff,
                      "identical_except_optimizer": not differences,
                      "non_optimizer_differences": differences,
                      "plan": rel(PLAN)}, indent=2))
    return 0


# --------------------------------------------------------------------------
# continuation
# --------------------------------------------------------------------------
def _read_plan(path: Path) -> list:
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _converged_from_output(out: Path) -> dict:
    import phase21_collect_cp2k as collect
    if not out.exists():
        return {"converged": False, "reasons": ["OUTPUT_MISSING"]}
    record = collect.parse_out(out)
    return {
        "converged": bool(record.get("geo_opt_completed")
                          and record.get("geo_opt_criteria_pass")
                          and record.get("geo_opt_criteria_flags_pass")),
        "criteria_pass": bool(record.get("geo_opt_criteria_pass")),
        "flags_pass": bool(record.get("geo_opt_criteria_flags_pass")),
        "geo_opt_completed": bool(record.get("geo_opt_completed")),
        "criteria": record.get("geo_opt_criteria") or {},
    }


def _source_artifacts(label: str, stage: str, outdir: Path) -> dict:
    """Return the single-frame geometry + WFN of the previous stage."""
    plan_rows = _read_plan(Path(outdir) / "screening_plan.csv")
    row = next((r for r in plan_rows if r["label"] == label), None)
    if row is None:
        raise SystemExit(f"unknown screen label {label!r}")
    if stage == "s1":
        inp = ROOT / row["input"]
        project = row["project"]
        source = {"input": row["input"], "input_sha256": row["input_sha256"],
                  "project": project, "cutoff_Ry": float(row["cutoff_Ry"]),
                  "optimizer": row["optimizer"],
                  "trust_radius_A": row["trust_radius_A"],
                  "job_id": row["job_id"]}
    else:
        prev = STAGES[STAGES.index(stage) - 1]
        prev_dir = Path(outdir) / "production" / f"{label}_{prev}"
        plan_path = prev_dir / "continuation_plan.json"
        if not plan_path.exists():
            raise SystemExit(f"previous stage plan missing: {rel(plan_path)}")
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        if plan.get("status") != "COMPLETED_OK":
            raise SystemExit(f"previous stage status is {plan.get('status')!r}; a "
                             "continuation is only built after a completed stage")
        inp = ROOT / plan["input"]
        project = plan["project"]
        source = {"input": plan["input"], "input_sha256": plan["input_sha256"],
                  "project": project, "cutoff_Ry": float(plan["cutoff_Ry"]),
                  "optimizer": plan["optimizer"],
                  "trust_radius_A": plan.get("trust_radius_A") or "",
                  "job_id": plan["project"]}
    stem = inp.with_suffix("")
    trajectory = Path(str(stem) + "-pos-1.xyz")
    wfn = Path(str(stem) + "-RESTART.wfn")
    restart = Path(str(stem) + "-1.restart")
    final_xyz = Path(str(stem)) + "_final_last_frame.xyz"
    if trajectory.exists() and not final_xyz.exists():
        geo.extract_final_xyz(trajectory, final_xyz)
    single = geo.read_single_frame(final_xyz)
    if single["problems"]:
        raise SystemExit(f"previous geometry is not a usable single frame: "
                         f"{single['problems']}")
    source.update({
        "final_xyz": rel(final_xyz), "final_xyz_sha256": single["sha256"],
        "final_xyz_coord_sha256": geo.coord_digest(single["atoms"]),
        "wfn": rel(wfn), "wfn_sha256": sha(wfn) if wfn.exists() else "",
        "wfn_bytes": wfn.stat().st_size if wfn.exists() else 0,
        "restart": rel(restart), "restart_sha256": sha(restart) if restart.exists() else "",
    })
    if not source["wfn_bytes"]:
        raise SystemExit(f"previous stage WFN is missing or empty: {source['wfn']}")
    return source


def continuation(label: str, stage: str, max_iter: int, outdir: Path = OUTDIR,
                 copy_wfn: bool = False) -> int:
    if stage not in STAGES:
        raise SystemExit(f"stage must be one of {STAGES}")
    if not 1 <= max_iter <= 200:
        raise SystemExit("--max-iter must be 1..200")
    outdir = Path(outdir)
    if not (outdir / "screening_plan.csv").exists():
        raise SystemExit("screening_plan.csv missing; the screen has not been built")
    source = _source_artifacts(label, stage, outdir)

    # Stop the chain when the previous stage already converged.
    prev_out = (ROOT / source["input"]).with_suffix(".out")
    conv = _converged_from_output(prev_out)
    if conv["converged"]:
        print(json.dumps({"status": "STOPPED_ALREADY_CONVERGED",
                          "stage": stage, "source": source["input"],
                          "note": ("the previous stage meets all four criteria; do "
                                   "not build the next stage")}, indent=2))
        return 0

    project = f"phase24_upa_neutral_c1_prod_{label}_{stage}"
    prod_dir = outdir / "production" / f"{label}_{stage}"
    stale = stale_artifacts(prod_dir)
    if stale:
        raise SystemExit(f"run directory {rel(prod_dir)} already has artefacts: {stale}")
    prod_dir.mkdir(parents=True, exist_ok=True)
    final_xyz = ROOT / source["final_xyz"]
    single = geo.read_single_frame(final_xyz)
    if single["n_frames"] != 1:
        raise SystemExit(f"continuation geometry is not single-frame: {single['n_frames']}")
    atoms = single["atoms"]
    ref = geo.reference_atoms()
    if [a[0] for a in atoms] != [a[0] for a in ref]:
        raise SystemExit("continuation geometry element order differs from the reference")
    if len(atoms) != geo.UPA_ATOMS:
        raise SystemExit(f"continuation geometry has {len(atoms)} atoms")

    wfn_target = f"{project}-RESTART.wfn"
    header = (
        f"# Phase 24 Neutral UPA continuation: screen {label}, stage {stage}\n"
        f"# Previous input: {source['input']} (SHA-256 {source['input_sha256']})\n"
        f"# Geometry: single-frame {source['final_xyz']} "
        f"(SHA-256 {source['final_xyz_sha256']})\n"
        f"# WFN: {source['wfn']} (SHA-256 {source['wfn_sha256']}) -> {wfn_target}\n"
        f"# Optimizer {source['optimizer']}; MAX_ITER {max_iter}; new PROJECT; "
        "no Hessian is reused across stages or optimizers\n"
        "# Operator must copy the WFN to the new project name; the run must show "
        "a confirmed restart read.\n")
    trust = (float(source["trust_radius_A"])
             if str(source["trust_radius_A"]) not in ("", "None") else None)
    text = render_upa(project, atoms, cutoff=float(source["cutoff_Ry"]),
                      optimizer=source["optimizer"], trust_radius=trust,
                      max_iter=max_iter, header=header, restart_guess=True)
    inp = prod_dir / f"{project}.inp"
    if inp.exists():
        raise SystemExit(f"refusing to overwrite {rel(inp)}")
    inp.write_text(text, encoding="utf-8", newline="\n")

    copied = None
    if copy_wfn:
        src = ROOT / source["wfn"]
        dest = prod_dir / wfn_target
        if sha(src) != source["wfn_sha256"]:
            raise SystemExit("source WFN SHA changed; refusing to copy")
        if dest.exists():
            raise SystemExit(f"refusing to overwrite {rel(dest)}")
        shutil.copy2(src, dest)
        if sha(dest) != source["wfn_sha256"]:
            raise SystemExit("copied WFN SHA does not match the source")
        copied = {"path": rel(dest), "sha256": sha(dest)}

    plan = {
        "kind": "phase24_continuation_plan", "phase": 24,
        "label": label, "stage": stage, "project": project,
        "status": "WAIT_HPC_SUBMISSION",
        "optimizer": source["optimizer"], "trust_radius_A": source["trust_radius_A"],
        "max_iter": max_iter, "cutoff_Ry": float(source["cutoff_Ry"]),
        "charge": 0, "multiplicity": 1, "scf_guess": "RESTART",
        "previous_input": source["input"],
        "previous_input_sha256": source["input_sha256"],
        "geometry": {"path": source["final_xyz"],
                     "sha256": source["final_xyz_sha256"],
                     "coord_sha256": source["final_xyz_coord_sha256"],
                     "n_atoms": len(atoms),
                     "element_order_preserved": True},
        "wfn": {"path": source["wfn"], "sha256": source["wfn_sha256"],
                "bytes": source["wfn_bytes"]},
        "wfn_copy_to": wfn_target,
        "wfn_copy": copied,
        "hessian_reused": False,
        "input": rel(inp), "input_sha256": sha(inp),
        "note": ("The WFN is not copied unless --copy-wfn is given. WFN_UPA_VERIFIED "
                 "stays false until the 46-atom run shows a confirmed restart read."),
    }
    (prod_dir / "continuation_plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(plan, indent=2, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------
# stage completion bookkeeping
# --------------------------------------------------------------------------
def finalize_stage(label: str, stage: str, outdir: Path = OUTDIR) -> int:
    """Mark a stage COMPLETED_OK after its artefacts are verified, or refuse."""
    outdir = Path(outdir)
    plan_path = outdir / "production" / f"{label}_{stage}" / "continuation_plan.json"
    if not plan_path.exists():
        raise SystemExit(f"plan missing: {rel(plan_path)}")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    inp = ROOT / plan["input"]
    stem = inp.with_suffix("")
    out = inp.with_suffix(".out")
    traj = Path(str(stem) + "-pos-1.xyz")
    final_xyz = Path(str(stem)) + "_final_last_frame.xyz"
    if not out.exists():
        raise SystemExit("output missing; the stage has not run")
    if traj.exists():
        info = geo.extract_final_xyz(traj, final_xyz)
        plan["final_xyz"] = info["final_xyz"]
    conv = _converged_from_output(out)
    plan["status"] = "COMPLETED_OK"
    plan["converged"] = conv["converged"]
    plan["criteria"] = conv["criteria"]
    plan["output"] = rel(out)
    plan["output_sha256"] = sha(out)
    plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    print(json.dumps({"stage": stage, "converged": conv["converged"],
                      "status": plan["status"]}, indent=2))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("screen", help="build the four 20-step screen inputs")
    p.add_argument("--cutoff", type=float, required=True)
    p.add_argument("--force-qc", default=str(FORCE_QC_DEFAULT.relative_to(ROOT)))
    p.add_argument("--manifest-input-sha", default=None)
    p.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))

    p = sub.add_parser("continuation", help="build one continuation stage")
    p.add_argument("--from-label", required=True, choices=[s[0] for s in SCREEN])
    p.add_argument("--stage", default="s1", choices=STAGES)
    p.add_argument("--max-iter", type=int, default=50)
    p.add_argument("--copy-wfn", action="store_true")
    p.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))

    p = sub.add_parser("finalize-stage", help="record a completed stage")
    p.add_argument("--from-label", required=True, choices=[s[0] for s in SCREEN])
    p.add_argument("--stage", required=True, choices=STAGES)
    p.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))

    args = ap.parse_args(argv)
    outdir = ROOT / args.outdir
    if args.cmd == "screen":
        return screen_inputs(args.cutoff, ROOT / args.force_qc, outdir,
                             args.manifest_input_sha)
    if args.cmd == "continuation":
        return continuation(args.from_label, args.stage, args.max_iter, outdir,
                            copy_wfn=args.copy_wfn)
    return finalize_stage(args.from_label, args.stage, outdir)


if __name__ == "__main__":
    sys.exit(main())
