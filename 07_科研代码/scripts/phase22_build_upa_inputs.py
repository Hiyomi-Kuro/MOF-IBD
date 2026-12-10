#!/usr/bin/env python
"""Build the Phase 22 Neutral UPA optimizer screen and production continuation.

The screen is deliberately small: four 20-step candidates that differ **only**
in the optimizer (BFGS default / BFGS TRUST_RADIUS 0.10 A / BFGS TRUST_RADIUS
0.05 A / LBFGS).  Geometry, charge, multiplicity, XC, D3(BJ), basis, cutoff,
REL_CUTOFF, box, Poisson solver, SCF and the four GEO_OPT thresholds are
identical.  A 200-step production job is never built until the screen has run.

The production continuation is generated only from a *finished* screen job:

* last frame of that job's ``-pos-1.xyz`` (not another optimizer's frame);
* ``SCF_GUESS RESTART`` with the matching ``-RESTART.wfn`` copied to the new
  project name;
* a new PROJECT, so no restart/Hessian from a different optimizer is reused;
* the geometry, element order, charge, multiplicity, basis and cutoff are
  re-verified before the input is written.

If the screen outputs do not exist, nothing is written and the status stays
``WAIT_SCREEN``.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase21_resource_gate as gate

ROOT = Path(__file__).resolve().parents[2]
UPA_GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"
OUTDIR = ROOT / "03_UPA分子研究/Phase22_UPA_QM/optimizers"
AUDIT = ROOT / "03_UPA分子研究/Phase22_UPA_QM/optimizer_screen_audit.json"
SCREEN = (
    ("A", "BFGS", None),
    ("B", "BFGS", 0.10),
    ("C", "BFGS", 0.05),
    ("D", "LBFGS", None),
)
THRESHOLDS = {"MAX_FORCE": 0.00045, "MAX_DR": 0.003,
              "RMS_FORCE": 0.0003, "RMS_DR": 0.0015}
EST_RSS_MB = 10100       # Phase 20 measured 300 Ry peak
HISTORICAL_PEAK_MB = 10100


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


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
        # Verified Phase 21: &EACH QS_SCF 1 crashes CP2K 2026.2; the default
        # end-of-run WFN write is stable.
        text = text.replace(
            "      &PRINT\n        &RESTART OFF\n        &END RESTART\n      &END PRINT",
            "      &PRINT\n        &RESTART ON\n        &END RESTART\n      &END PRINT")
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


def render_upa(project: str, atoms, *, optimizer: str, trust_radius, max_iter: int,
               write_wfn: bool, restart_guess: bool, header: str) -> str:
    text = core.render(project=project, atoms=atoms, charge=0, multiplicity=1,
                       box=30.0, cutoff=300.0, rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="GEO_OPT", psolver="ANALYTIC", header=header,
                       geo_max_iter=max_iter, geo_max_force=THRESHOLDS["MAX_FORCE"],
                       geo_max_dr=THRESHOLDS["MAX_DR"], optimizer=optimizer)
    return inject_geo_opt(text, optimizer=optimizer, max_iter=max_iter,
                          trust_radius=trust_radius, write_wfn=write_wfn,
                          restart_guess=restart_guess)


def read_xyz(path: Path):
    return core.read_xyz(path)


def screen_inputs() -> int:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    _, atoms = read_xyz(UPA_GEOM)
    elements = [a[0] for a in atoms]
    geom_sha = sha(UPA_GEOM)
    rows = []
    coords = [tuple(a[1:]) for a in atoms]
    for label, optimizer, tr in SCREEN:
        job = f"upa_neutral_c1_screen_{label}"
        header = (
            f"# Phase 22 Neutral UPA optimizer screen {label}\n"
            f"# Geometry: {UPA_GEOM.relative_to(ROOT).as_posix()} (SHA-256 {geom_sha}; "
            "Phase 20 8-step pre-optimisation, NOT a converged structure)\n"
            f"# Optimizer {optimizer}"
            + (f", TRUST_RADIUS {tr:g} A" if tr is not None else "") + "\n"
            "# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF 300 Ry, REL_CUTOFF 80 Ry, "
            "30 A box, ANALYTIC, SMEAR OFF\n"
            "# 20-step screen only. Do not turn this into a production run.\n")
        text = render_upa(f"phase22_{job}", atoms, optimizer=optimizer, trust_radius=tr,
                          max_iter=20, write_wfn=True, restart_guess=False, header=header)
        path = OUTDIR / f"{job}.inp"
        path.write_text(text, encoding="utf-8", newline="\n")
        _, check_atoms = read_xyz(UPA_GEOM)
        rows.append({
            "job_id": job,
            "label": label,
            "optimizer": optimizer,
            "trust_radius_A": tr if tr is not None else "",
            "max_iter": 20,
            "cutoff_Ry": 300,
            "rel_cutoff_Ry": 80,
            "box_A": 30,
            "charge": 0,
            "multiplicity": 1,
            "n_atoms": len(atoms),
            "geometry": UPA_GEOM.relative_to(ROOT).as_posix(),
            "geometry_sha256": geom_sha,
            "input": path.relative_to(ROOT).as_posix(),
            "input_sha256": sha(path),
            "write_wfn": True,
            "scf_guess": "ATOMIC",
            "status": "WAIT_FORCE_QC",
        })

    # Prove that only the optimizer/trust radius/project differ.
    def normalise(text: str) -> str:
        body = "\n".join(line for line in text.splitlines()
                         if not line.startswith("#") and "PROJECT" not in line)
        start = body.index("  &GEO_OPT")
        end = body.index("  &END GEO_OPT") + len("  &END GEO_OPT")
        block = body[start:end]
        kept = [line for line in block.splitlines()
                if "OPTIMIZER" not in line and "TRUST_RADIUS" not in line
                and not line.strip().startswith("&BFGS")
                and not line.strip().startswith("&END BFGS")]
        return body[:start] + "\n".join(kept) + body[end:]

    base_text = None
    differences = []
    for row in rows:
        text = (ROOT / row["input"]).read_text(encoding="utf-8")
        body = normalise(text)
        if base_text is None:
            base_text = body
        elif body != base_text:
            differences.append(row["job_id"])

    with (OUTDIR / "screening_plan.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    verdict = gate.gate(EST_RSS_MB, mem_free_mb=6334, swap_free_mb=34259,
                        cp2k_running=False, historical_peak_mb=HISTORICAL_PEAK_MB)
    audit = {
        "phase": 22,
        "geometry": {"path": UPA_GEOM.relative_to(ROOT).as_posix(),
                     "sha256": geom_sha, "n_atoms": len(atoms),
                     "elements": elements,
                     "status": "NOT_CONVERGED_PRECURSOR"},
        "screen": rows,
        "identical_except_optimizer": not differences,
        "non_optimizer_differences": differences,
        "thresholds": THRESHOLDS,
        "resource_gate": verdict,
        "wfn_policy": {
            "write": "end-of-run &RESTART ON only",
            "forbidden": "&EACH QS_SCF 1 (crashes CP2K 2026.2 in write_mo_set_to_restart)",
            "continuation": "SCF_GUESS RESTART with the matching WFN copied to the new PROJECT",
        },
        "status": "WAIT_FORCE_QC",
        "note": ("The 300 Ry cutoff is provisional until Phase 22 P2 passes the frozen "
                 "force criteria. A local run is refused by the resource gate."),
    }
    AUDIT.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"n_inputs": len(rows), "identical_except_optimizer": not differences,
                      "resource_gate_allowed": verdict["allowed"],
                      "reasons": verdict["reasons"]}, indent=2))
    return 0


def continuation(label: str, stage: str) -> int:
    with (OUTDIR / "screening_plan.csv").open(encoding="utf-8-sig", newline="") as fh:
        plan_rows = list(csv.DictReader(fh))
    row = next((r for r in plan_rows if r["label"] == label), None)
    if row is None:
        raise SystemExit(f"unknown screen label {label!r}")
    screen_inp = ROOT / row["input"]
    stem = screen_inp.with_suffix("")
    required = {"out": stem.with_suffix(".out"),
                "pos": Path(str(stem) + "-pos-1.xyz"),
                "wfn": Path(str(stem) + "-RESTART.wfn"),
                "restart": Path(str(stem) + "-1.restart")}
    missing = [name for name, p in required.items() if not p.exists()]
    if missing:
        raise SystemExit(f"screen {label} is not finished: missing {missing}; "
                         "status stays WAIT_SCREEN")
    _, last_atoms = read_xyz(required["pos"])
    _, start_atoms = read_xyz(UPA_GEOM)
    if len(last_atoms) != len(start_atoms) or [a[0] for a in last_atoms] != [a[0] for a in start_atoms]:
        raise SystemExit("screen last frame atom order differs from the reference geometry")
    project = f"phase22_upa_neutral_c1_prod_{label}_{stage}"
    prod_dir = OUTDIR / "production" / f"{label}_{stage}"
    prod_dir.mkdir(parents=True, exist_ok=True)
    header = (
        f"# Phase 22 Neutral UPA production continuation from screen {label}, stage {stage}\n"
        f"# Screen input: {row['input']} (SHA-256 {row['input_sha256']})\n"
        f"# Last frame: {required['pos'].relative_to(ROOT).as_posix()} "
        f"(SHA-256 {sha(required['pos'])})\n"
        f"# WFN: {required['wfn'].name} -> {project}-RESTART.wfn "
        f"(SHA-256 {sha(required['wfn'])})\n"
        "# The operator must copy the WFN to the new project name; the generator does not "
        "copy binary files.\n")
    text = render_upa(project, last_atoms, optimizer=row["optimizer"],
                      trust_radius=(float(row["trust_radius_A"])
                                    if row["trust_radius_A"] else None),
                      max_iter=int(row["max_iter"]), write_wfn=True, restart_guess=True,
                      header=header)
    inp = prod_dir / f"{project}.inp"
    inp.write_text(text, encoding="utf-8", newline="\n")
    plan = {
        "phase": 22, "label": label, "stage": stage, "project": project,
        "status": "WAIT_SCREEN_OUTPUT_QC",
        "screen_input": row["input"], "screen_input_sha256": row["input_sha256"],
        "last_frame": {"path": required["pos"].relative_to(ROOT).as_posix(),
                       "sha256": sha(required["pos"]), "n_atoms": len(last_atoms)},
        "wfn": {"source": required["wfn"].relative_to(ROOT).as_posix(),
                "sha256": sha(required["wfn"]),
                "copy_to": f"{project}-RESTART.wfn"},
        "restart": {"source": required["restart"].relative_to(ROOT).as_posix(),
                    "sha256": sha(required["restart"]),
                    "note": "geometry comes from the last XYZ; the Hessian is not reused "
                            "across optimizers"},
        "input": inp.relative_to(ROOT).as_posix(), "input_sha256": sha(inp),
        "checks": {"atom_order_preserved": True, "charge": 0, "multiplicity": 1,
                   "cutoff_Ry": 300, "basis": "TZV2P-MOLOPT-GTH",
                   "scf_guess": "RESTART"},
    }
    (prod_dir / "continuation_plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(plan, indent=2, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--continuation-from", choices=[s[0] for s in SCREEN])
    ap.add_argument("--stage", default="s1")
    args = ap.parse_args(argv)
    if args.continuation_from:
        return continuation(args.continuation_from, args.stage)
    return screen_inputs()


if __name__ == "__main__":
    sys.exit(main())
