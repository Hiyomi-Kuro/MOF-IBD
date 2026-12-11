#!/usr/bin/env python
"""Build the Phase 23 Neutral UPA optimizer screen and staged continuations.

Phase 22 fixed the cutoff at 300 Ry before any cutoff QC existed, and its
continuation only asked whether four files exist; it also reused the screen's
``max_iter`` (20) for production.  Phase 23:

* requires a **PASS** cutoff force QC and builds the screen at exactly that
  cutoff;
* keeps the four candidates identical except the optimizer / BFGS trust radius;
* validates the screen artefacts rigorously before a continuation is written
  (input/output/resource SHA, exit code, normal termination, SCF, trajectory,
  WFN, restart, final coordinates, atom order, bond lengths);
* supports explicit stages ``s1..s4`` with ``--max-iter`` each and a new
  PROJECT per stage; the geometry always comes from the previous stage's own
  last frame, and no Hessian is reused across stages/optimizers;
* never copies the binary WFN - it records the exact copy the operator must do.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase22_topology as topo
import phase23_hpc_gate as gate
import phase23_upa_screen_analyze as analyze

ROOT = Path(__file__).resolve().parents[2]
UPA_GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"
UPA_GEOM_SHA_EXPECTED = "8d2865671f7e042e5491964c1a25c2e2e72f681ec1910942906b51841fb1c492"
OUTDIR = ROOT / "03_UPA分子研究/Phase23_UPA_QM/optimizers"
AUDIT = OUTDIR / "optimizer_screen_audit.json"
PLAN = OUTDIR / "screening_plan.csv"
FORCE_QC_DEFAULT = ROOT / "00_项目管理/Phase23_HPC_submission_bundle/qc/cutoff_force_qc.json"
MOL2 = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2"

SCREEN = (("A", "BFGS", None), ("B", "BFGS", 0.10),
          ("C", "BFGS", 0.05), ("D", "LBFGS", None))
THRESHOLDS = {"MAX_FORCE": 0.00045, "MAX_DR": 0.003,
              "RMS_FORCE": 0.0003, "RMS_DR": 0.0015}
STAGES = ("s1", "s2", "s3", "s4")


def sha(path: Path) -> str:
    return gate.sha(path)


def rel(path: Path) -> str:
    return gate.rel(path)


def inject_geo_opt(text: str, *, optimizer: str, max_iter: int, trust_radius,
                   write_wfn: bool, restart_guess: bool) -> str:
    block = ["  &GEO_OPT", f"    OPTIMIZER {optimizer}", f"    MAX_ITER {max_iter}",
             f"    MAX_FORCE {THRESHOLDS['MAX_FORCE']:g}",
             f"    MAX_DR {THRESHOLDS['MAX_DR']:g}",
             f"    RMS_FORCE {THRESHOLDS['RMS_FORCE']:g}",
             f"    RMS_DR {THRESHOLDS['RMS_DR']:g}"]
    if trust_radius is not None:
        block += ["    &BFGS", f"      TRUST_RADIUS {trust_radius:g}", "    &END BFGS"]
    block += ["  &END GEO_OPT"]
    start = text.index("  &GEO_OPT")
    end = text.index("  &END GEO_OPT") + len("  &END GEO_OPT")
    text = text[:start] + "\n".join(block) + text[end:]
    if write_wfn:
        # Phase 21 verified on CP2K 2026.2 that &EACH QS_SCF 1 crashes in
        # write_mo_set_to_restart; end-of-run &RESTART ON is stable.
        if "        &RESTART OFF" not in text:
            raise ValueError("SCF &PRINT &RESTART OFF not found")
        text = text.replace("        &RESTART OFF", "        &RESTART ON")
        text = text.replace(
            "  &PRINT\n    &TRAJECTORY\n      &EACH\n        GEO_OPT 1\n      &END EACH\n"
            "    &END TRAJECTORY\n  &END PRINT",
            "  &PRINT\n    &TRAJECTORY\n      &EACH\n        GEO_OPT 1\n      &END EACH\n"
            "    &END TRAJECTORY\n    &RESTART ON\n      &EACH\n        GEO_OPT 1\n"
            "      &END EACH\n    &END RESTART\n  &END PRINT")
    if restart_guess:
        if "SCF_GUESS ATOMIC" not in text:
            raise ValueError("cannot switch to SCF_GUESS RESTART: ATOMIC guess not found")
        text = text.replace("SCF_GUESS ATOMIC", "SCF_GUESS RESTART")
    return text


def render_upa(project: str, atoms, *, cutoff: float, optimizer: str, trust_radius,
               max_iter: int, write_wfn: bool, restart_guess: bool, header: str) -> str:
    text = core.render(project=project, atoms=atoms, charge=0, multiplicity=1,
                       box=30.0, cutoff=cutoff, rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="GEO_OPT", psolver="ANALYTIC", header=header,
                       geo_max_iter=max_iter, geo_max_force=THRESHOLDS["MAX_FORCE"],
                       geo_max_dr=THRESHOLDS["MAX_DR"], optimizer=optimizer)
    return inject_geo_opt(text, optimizer=optimizer, max_iter=max_iter,
                          trust_radius=trust_radius, write_wfn=write_wfn,
                          restart_guess=restart_guess)


def load_force_qc(path: Path, cutoff: float) -> dict:
    if not Path(path).exists():
        raise SystemExit(f"cutoff force QC missing: {path}; screen inputs stay unbuilt "
                         "(status WAIT_FORCE_QC)")
    verdict = gate.validate_cutoff_force_qc(path, expected_cutoff=cutoff)
    if not verdict["ok"]:
        raise SystemExit(f"cutoff force QC rejected: {verdict['reasons']}")
    return verdict


def _normalised_without_optimizer(text: str) -> str:
    body = "\n".join(line for line in text.splitlines()
                     if not line.startswith("#") and "PROJECT" not in line)
    start = body.index("  &GEO_OPT")
    end = body.index("  &END GEO_OPT") + len("  &END GEO_OPT")
    kept = [line for line in body[start:end].splitlines()
            if "OPTIMIZER" not in line and "TRUST_RADIUS" not in line
            and not line.strip().startswith("&BFGS")
            and not line.strip().startswith("&END BFGS")]
    return (body[:start] + "\n".join(kept) + body[end:]).replace("  ", " ")


def screen_inputs(cutoff: float, force_qc: Path, outdir: Path = OUTDIR) -> int:
    if cutoff not in (300.0, 350.0, 400.0):
        raise SystemExit(f"cutoff {cutoff} is not a validated candidate")
    qc = load_force_qc(force_qc, cutoff)
    geom_sha = sha(UPA_GEOM)
    if geom_sha != UPA_GEOM_SHA_EXPECTED:
        raise SystemExit(f"reference geometry SHA changed: {geom_sha}")
    _, atoms = topo.read_xyz(UPA_GEOM)
    if len(atoms) != 46:
        raise SystemExit(f"reference geometry has {len(atoms)} atoms")
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for label, optimizer, tr in SCREEN:
        job = f"upa_neutral_c1_screen_{label}"
        header = (
            f"# Phase 23 Neutral UPA optimizer screen {label}\n"
            f"# Geometry: {rel(UPA_GEOM)} (SHA-256 {geom_sha}; Phase 20 8-step "
            "pre-optimisation, NOT a converged structure)\n"
            f"# Cutoff QC: {qc['evidence'].get('comparison', '')} "
            f"(SHA-256 {qc['evidence_sha256']})\n"
            f"# Optimizer {optimizer}"
            + (f", TRUST_RADIUS {tr:g} A" if tr is not None else "") + "\n"
            f"# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF {cutoff:g} Ry, "
            "REL_CUTOFF 80 Ry, 30 A box, ANALYTIC, SMEAR OFF\n"
            "# 20-step screen only; the 200-step production job is not built here.\n")
        text = render_upa(f"phase23_{job}", atoms, cutoff=cutoff, optimizer=optimizer,
                          trust_radius=tr, max_iter=20, write_wfn=True,
                          restart_guess=False, header=header)
        path = outdir / f"{job}.inp"
        path.write_text(text, encoding="utf-8", newline="\n")
        rows.append({
            "job_id": job, "label": label, "optimizer": optimizer,
            "trust_radius_A": tr if tr is not None else "", "max_iter": 20,
            "cutoff_Ry": cutoff, "rel_cutoff_Ry": 80, "box_A": 30, "charge": 0,
            "multiplicity": 1, "n_atoms": len(atoms), "geometry": rel(UPA_GEOM),
            "geometry_sha256": geom_sha, "input": rel(path),
            "input_sha256": sha(path), "write_wfn": True, "scf_guess": "ATOMIC",
            "status": "WAIT_SCREEN_RUN",
        })
    base = _normalised_without_optimizer((ROOT / rows[0]["input"]).read_text(encoding="utf-8"))
    differences = [r["job_id"] for r in rows
                   if _normalised_without_optimizer(
                       (ROOT / r["input"]).read_text(encoding="utf-8")) != base]
    with (outdir / "screening_plan.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    audit = {
        "phase": 23,
        "force_qc": {"path": rel(force_qc), "sha256": sha(force_qc),
                     "candidate_cutoff_Ry": qc["evidence"].get("candidate_cutoff_Ry"),
                     "criteria_sha256": qc["evidence"].get("criteria_sha256")},
        "geometry": {"path": rel(UPA_GEOM), "sha256": geom_sha, "n_atoms": len(atoms),
                     "status": "NOT_CONVERGED_PRECURSOR"},
        "cutoff_Ry": cutoff,
        "screen": rows,
        "identical_except_optimizer": not differences,
        "non_optimizer_differences": differences,
        "thresholds": THRESHOLDS,
        "status": "WAIT_SCREEN_RUN",
        "note": ("inputs may be submitted only through a bundle group promoted by "
                 "the cutoff force QC"),
    }
    (outdir / "optimizer_screen_audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"n_inputs": len(rows), "cutoff_Ry": cutoff,
                      "identical_except_optimizer": not differences,
                      "non_optimizer_differences": differences}, indent=2))
    return 0


def _resources(path: Path) -> dict:
    return analyze.read_resources(path)


def _exit_code(inp: Path):
    path = inp.with_suffix(".exit_code")
    if not path.exists():
        return None
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except ValueError:
        return None


def validate_screen_artifacts(row: dict) -> dict:
    """Rigorous existence + provenance + structure checks before continuation."""
    inp = Path(row["input"])
    if not inp.is_absolute():
        inp = ROOT / inp
    stem = inp.with_suffix("")
    out = inp.with_suffix(".out")
    pos = Path(str(stem) + "-pos-1.xyz")
    wfn = Path(str(stem) + "-RESTART.wfn")
    restart = Path(str(stem) + "-1.restart")
    res_path = inp.with_suffix(".resources")
    reasons = []
    for name, p in (("output", out), ("trajectory", pos), ("wfn", wfn),
                    ("restart", restart), ("resources", res_path)):
        if not p.exists():
            reasons.append(f"MISSING_{name.upper()}")
    if reasons:
        return {"ok": False, "reasons": reasons}
    res = _resources(res_path)
    if sha(inp) != row["input_sha256"]:
        reasons.append("SCREEN_INPUT_SHA_CHANGED")
    if res.get("input_sha256") != row["input_sha256"]:
        reasons.append("RESOURCE_INPUT_SHA_MISMATCH")
    out_sha = sha(out)
    if res.get("output_sha256") != out_sha:
        reasons.append("OUTPUT_SHA_MISMATCH")
    exit_code = _exit_code(inp)
    if exit_code != 0:
        reasons.append(f"EXIT_CODE={exit_code}")
    record = analyze.collect.parse_out(out)
    flags = analyze.output_flags(out, record)
    if not flags["program_ended"]:
        reasons.append("PROGRAM_DID_NOT_END")
    if flags["aborted"]:
        reasons.append("ABORTED")
    if flags["scf_not_converged"]:
        reasons.append("SCF_NOT_CONVERGED")
    if flags["has_input_error"]:
        reasons.append("CP2K_INPUT_ERROR")
    if not (record.get("geo_opt_completed") or record.get("geo_opt_hit_max_iter")):
        reasons.append("GEO_OPT_NOT_FINISHED")
    if wfn.stat().st_size <= 0:
        reasons.append("WFN_EMPTY")
    if restart.stat().st_size <= 0:
        reasons.append("RESTART_EMPTY")
    frames = analyze.read_frames(pos)
    if not frames:
        reasons.append("TRAJECTORY_EMPTY")
    steps = record.get("geo_opt_steps_completed") or 0
    if frames and len(frames) < steps:
        reasons.append(f"TRAJECTORY_FRAMES={len(frames)}<STEPS={steps}")
    last = frames[-1]["atoms"] if frames else []
    _, reference = topo.read_xyz(UPA_GEOM)
    if len(last) != 46:
        reasons.append(f"LAST_FRAME_ATOMS={len(last)}")
    elif [a[0] for a in last] != [a[0] for a in reference]:
        reasons.append("LAST_FRAME_ELEMENT_ORDER_DIFFERS")
    if last and not all(math.isfinite(v) for a in last for v in a[1:]):
        reasons.append("NON_FINITE_COORDINATE")
    r_atoms = analyze.restart_coords(restart)
    coord_delta = analyze.max_coord_delta(r_atoms, last)
    if coord_delta is None or coord_delta > 1e-3:
        reasons.append(f"RESTART_COORD_DELTA={coord_delta}")
    _, bonds = topo.parse_mol2_graph(MOL2)
    bond = analyze.bond_deviation(last, reference, bonds) if last else {"max_delta_A": None}
    if bond.get("max_delta_A") is not None and bond["max_delta_A"] > 0.35:
        reasons.append(f"BOND_LENGTH_CHANGED:{bond['max_delta_A']:.3f}A")
    return {
        "ok": not reasons, "reasons": reasons,
        "input": row["input"], "input_sha256": row["input_sha256"],
        "output": rel(out), "output_sha256": out_sha,
        "resources": rel(res_path), "resources_sha256": sha(res_path),
        "exit_code": exit_code, "steps_completed": steps,
        "geo_opt_completed": bool(record.get("geo_opt_completed")),
        "geo_opt_hit_max_iter": bool(record.get("geo_opt_hit_max_iter")),
        "trajectory": {"path": rel(pos), "sha256": sha(pos), "n_frames": len(frames)},
        "last_frame": {"path": rel(pos), "sha256": sha(pos), "n_atoms": len(last),
                       "coord_sha256": hashlib.sha256(
                           json.dumps([[round(v, 8) for v in a[1:]] for a in last])
                           .encode()).hexdigest()},
        "wfn": {"path": rel(wfn), "sha256": sha(wfn), "bytes": wfn.stat().st_size},
        "restart": {"path": rel(restart), "sha256": sha(restart),
                    "bytes": restart.stat().st_size,
                    "coord_max_delta_vs_last_frame_A": coord_delta},
        "bond_check": bond,
        "note": ("MAX_ITER screening is a valid screen result, not a converged structure"),
    }


def _previous_artifacts(label: str, stage: str, outdir: Path = OUTDIR) -> tuple:
    """Return (input_row_like, artifacts) for the geometry source of this stage."""
    if stage == "s1":
        with (Path(outdir) / "screening_plan.csv").open(
                encoding="utf-8-sig", newline="") as fh:
            row = next((r for r in csv.DictReader(fh) if r["label"] == label), None)
        if row is None:
            raise SystemExit(f"unknown screen label {label!r}")
        return row, validate_screen_artifacts(row)
    prev = STAGES[STAGES.index(stage) - 1]
    plan_path = Path(outdir) / "production" / f"{label}_{prev}" / "continuation_plan.json"
    if not plan_path.exists():
        raise SystemExit(f"previous stage plan missing: {plan_path}")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    row = {"input": plan["input"], "input_sha256": plan["input_sha256"]}
    prev_art = validate_screen_artifacts(row)
    return row, prev_art


def continuation(label: str, stage: str, max_iter: int, outdir: Path = OUTDIR) -> int:
    if stage not in STAGES:
        raise SystemExit(f"stage must be one of {STAGES}")
    if not 1 <= max_iter <= 200:
        raise SystemExit("--max-iter must be 1..200")
    outdir = Path(outdir)
    with (outdir / "screening_plan.csv").open(encoding="utf-8-sig", newline="") as fh:
        screen = next((r for r in csv.DictReader(fh) if r["label"] == label), None)
    if screen is None:
        raise SystemExit(f"unknown screen label {label!r}")
    source_row, art = _previous_artifacts(label, stage, outdir)
    if not art["ok"]:
        raise SystemExit(f"previous stage is not usable ({art['reasons']}); status stays "
                         "WAIT_SCREEN_QC")
    frames = analyze.read_frames(ROOT / art["last_frame"]["path"])
    last_atoms = frames[-1]["atoms"]
    _, reference = topo.read_xyz(UPA_GEOM)
    if [a[0] for a in last_atoms] != [a[0] for a in reference]:
        raise SystemExit("last frame element order differs from the reference")
    project = f"phase23_upa_neutral_c1_prod_{label}_{stage}"
    prod_dir = outdir / "production" / f"{label}_{stage}"
    prod_dir.mkdir(parents=True, exist_ok=True)
    wfn_target = f"{project}-RESTART.wfn"
    header = (
        f"# Phase 23 Neutral UPA continuation: screen {label}, stage {stage}\n"
        f"# Previous input: {source_row['input']} (SHA-256 {source_row['input_sha256']})\n"
        f"# Geometry: last frame {art['last_frame']['path']} "
        f"(SHA-256 {art['last_frame']['sha256']})\n"
        f"# WFN: {art['wfn']['path']} (SHA-256 {art['wfn']['sha256']}) -> {wfn_target}\n"
        f"# Optimizer {screen['optimizer']}; MAX_ITER {max_iter}; new PROJECT; "
        "no Hessian is reused across stages or optimizers\n"
        "# Operator must copy the WFN to the new project name before submission.\n")
    text = render_upa(project, last_atoms, cutoff=float(screen["cutoff_Ry"]),
                      optimizer=screen["optimizer"],
                      trust_radius=(float(screen["trust_radius_A"])
                                    if screen["trust_radius_A"] else None),
                      max_iter=max_iter, write_wfn=True, restart_guess=True, header=header)
    inp = prod_dir / f"{project}.inp"
    inp.write_text(text, encoding="utf-8", newline="\n")
    plan = {
        "phase": 23, "label": label, "stage": stage, "project": project,
        "status": "WAIT_WFN_COPY_AND_RUN",
        "screen_input": screen["input"], "screen_input_sha256": screen["input_sha256"],
        "previous_stage_input": source_row["input"],
        "previous_stage_input_sha256": source_row["input_sha256"],
        "last_frame": art["last_frame"], "wfn": art["wfn"],
        "wfn_copy_to": wfn_target,
        "restart": art["restart"],
        "geometry_checks": {
            "n_atoms": len(last_atoms),
            "element_order_preserved": True,
            "finite_coordinates": True,
            "bond_max_delta_A": art["bond_check"].get("max_delta_A"),
            "restart_coord_delta_A": art["restart"].get(
                "coord_max_delta_vs_last_frame_A"),
        },
        "input": rel(inp), "input_sha256": sha(inp),
        "max_iter": max_iter, "cutoff_Ry": float(screen["cutoff_Ry"]),
        "charge": 0, "multiplicity": 1, "scf_guess": "RESTART",
        "hessian_reused": False,
        "note": ("The WFN is not copied by this generator. Until the operator copies it "
                 "to wfn_copy_to and the run reads it, WFN_UPA_VERIFIED stays false."),
    }
    (prod_dir / "continuation_plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(plan, indent=2, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cutoff", type=float, default=None)
    ap.add_argument("--force-qc", default=str(FORCE_QC_DEFAULT.relative_to(ROOT)))
    ap.add_argument("--continuation-from", choices=[s[0] for s in SCREEN])
    ap.add_argument("--stage", default="s1", choices=STAGES)
    ap.add_argument("--max-iter", type=int, default=50)
    ap.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))
    args = ap.parse_args(argv)
    outdir = ROOT / args.outdir
    if args.continuation_from:
        return continuation(args.continuation_from, args.stage, args.max_iter, outdir)
    if args.cutoff is None:
        raise SystemExit("--cutoff is required to build screen inputs")
    return screen_inputs(args.cutoff, ROOT / args.force_qc, outdir)


if __name__ == "__main__":
    sys.exit(main())
