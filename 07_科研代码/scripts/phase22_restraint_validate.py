#!/usr/bin/env python
"""Phase 22 restrained GEO_OPT validation on the 9-atom acetamide model.

Phase 21 validated K=50 (30 steps, final deviation -3.77 deg, restraint energy
0.217 kcal/mol) and found K=200 failed the first SCF.  Phase 22 extends the
series to K=10 and K=20 **on the same model, geometry and method**, and checks:

* the COLVAR torsion is recognised and the restraint is active;
* the actual torsion moves towards the target;
* the four GEO_OPT criteria are parsed from the real output;
* SCF converges at every step;
* bond lengths stay physical (no ring, but no broken amide);
* the artificial restraint energy is reported separately from the QM energy.

K=200 is never used for UPA.  A restrained scan is still not a relaxed
potential-energy surface.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase19_geometry as geom
import phase21_collect_cp2k as collector
import phase22_topology as topo

ROOT = Path(__file__).resolve().parents[2]
ACETAMIDE = ROOT / "03_UPA分子研究/Phase19_improper_QM/acetamide_model/acetamide_start.xyz"
OUTDIR = ROOT / "04_MOF_MCOF/Phase22_restraint"
PHASE21 = ROOT / "04_MOF_MCOF/Phase21_restraint"
KS = (10, 20)
TARGET_DEG = -168.0
QUARTET = (1, 4, 2, 3)   # 1-based, CP2K COLVAR order used in Phase 21


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def render(k: float) -> str:
    _, atoms = core.read_xyz(ACETAMIDE)
    header = (
        "# Phase 22 torsion restraint validation - 9-atom acetamide model.\n"
        f"# Harmonic restraint K={k:g} kcal/mol/rad^2, target {TARGET_DEG:g} deg.\n"
        "# Same geometry, method and 30-step budget as the Phase 21 K=50 run.\n"
        "# The restrained total is not a free energy; the restraint energy is artificial.\n")
    text = core.render(project=f"phase22_restraint_k{int(k):03d}", atoms=atoms, charge=0,
                       multiplicity=1, box=20.0, cutoff=250.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="GEO_OPT", psolver="ANALYTIC",
                       header=header, geo_max_iter=30, geo_max_force=4.5e-4,
                       geo_max_dr=3.0e-3, optimizer="BFGS")
    block = ["  &GEO_OPT", "    OPTIMIZER BFGS", "    MAX_ITER 30",
             "    MAX_FORCE 0.00045", "    MAX_DR 0.003",
             "    RMS_FORCE 0.0003", "    RMS_DR 0.0015", "  &END GEO_OPT"]
    start = text.index("  &GEO_OPT")
    end = text.index("  &END GEO_OPT") + len("  &END GEO_OPT")
    text = text[:start] + "\n".join(block) + text[end:]
    colvar = ("    &COLVAR\n      &TORSION\n        ATOMS 1 4 2 3\n"
              "      &END TORSION\n    &END COLVAR\n")
    text = text.replace("  &END SUBSYS", colvar + "  &END SUBSYS")
    constraint = (
        "  &CONSTRAINT\n"
        "    &COLLECTIVE\n"
        "      COLVAR 1\n"
        "      INTERMOLECULAR TRUE\n"
        f"      TARGET [deg] {TARGET_DEG:.4f}\n"
        "      &RESTRAINT\n"
        f"        K [kcalmol] {k:g}\n"
        "      &END RESTRAINT\n"
        "    &END COLLECTIVE\n"
        "  &END CONSTRAINT\n")
    text = text.replace("&END MOTION", constraint + "&END MOTION")
    return text


def build() -> int:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in KS:
        path = OUTDIR / f"restraint_acetamide_k{int(k):03d}.inp"
        if path.exists():
            raise SystemExit(f"refusing to overwrite {path}")
        core.write_input(path, render(float(k)))
        rows.append({"k_kcal_mol_rad2": k, "target_deg": TARGET_DEG,
                     "input": path.relative_to(ROOT).as_posix(),
                     "input_sha256": sha(path),
                     "status": "NOT_RUN"})
    with (OUTDIR / "restraint_plan.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({"inputs": rows}, indent=2))
    return 0


def parse_frames(path: Path) -> list:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    frames, i = [], 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        n = int(lines[i].split()[0])
        atoms = [tuple(line.split()[1:4]) for line in lines[i + 2:i + 2 + n]]
        frames.append([tuple(float(x) for x in a) for a in atoms])
        i += 2 + n
    return frames


def analyse_one(k: int, inp: Path) -> dict:
    base = inp.with_suffix("")
    out = inp.with_suffix(".out")
    project_match = re.search(r"^\s*PROJECT\s+(\S+)", inp.read_text(encoding="utf-8"), re.M)
    project = project_match.group(1) if project_match else base.name
    rec = collector.parse_out(out) if out.exists() else None
    exit_code = (int(inp.with_suffix(".exit_code").read_text().strip())
                 if inp.with_suffix(".exit_code").exists() else None)
    resources = {}
    if inp.with_suffix(".resources").exists():
        for line in inp.with_suffix(".resources").read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                resources[key.strip()] = value.strip()
    frames = parse_frames(inp.parent / f"{project}-pos-1.xyz")
    torsions = []
    for frame in frames:
        if len(frame) < 4:
            continue
        iupac = geom.dihedral(frame[0], frame[3], frame[1], frame[2])
        cp2k = -iupac  # Phase 21 empirical convention: CP2K_TORSION = -IUPAC
        dev = ((cp2k - TARGET_DEG + 180.0) % 360.0) - 180.0
        torsions.append({"iupac_torsion_deg": iupac, "cp2k_torsion_deg": cp2k,
                         "deviation_from_target_deg": dev,
                         "restraint_energy_kcal": k * math.radians(dev) ** 2})
    text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
    restraint_active = ("RESTRAINT| Active restraint" in text)
    colvar_ok = ("COLVARS| TORSION" in text)
    start_atoms = topo.read_xyz(ACETAMIDE)[1]
    bond_checks = []
    if frames:
        last = frames[-1]
        # acetamide model bonds: C1-C2, C2=O3, C2-N4, C1-H5/6/7, N4-H8/9
        for a, b in ((1, 2), (2, 3), (2, 4), (1, 5), (1, 6), (1, 7), (4, 8), (4, 9)):
            d0 = math.dist(start_atoms[a - 1][1:], start_atoms[b - 1][1:])
            d1 = math.dist(last[a - 1], last[b - 1])
            bond_checks.append({"bond": f"{a}-{b}", "start_A": round(d0, 4),
                                "final_A": round(d1, 4),
                                "relative_change": round((d1 - d0) / d0, 4)})
    last = torsions[-1] if torsions else None
    criteria = None
    if rec:
        criteria = {key: rec.get(key) for key in
                    ("geo_opt_max_dr", "geo_opt_rms_dr", "geo_opt_max_force",
                     "geo_opt_rms_force", "geo_opt_criteria_pass",
                     "geo_opt_completed", "geo_opt_converged")}
    status = collector.classify(rec, exit_code)[0] if rec else "NOT_RUN"
    return {
        "k_kcal_mol_rad2": k,
        "input": inp.relative_to(ROOT).as_posix(),
        "input_sha256": sha(inp),
        "output_exists": out.exists(),
        "output_sha256": sha(out) if out.exists() else None,
        "exit_code": exit_code,
        "status": status,
        "restraint_active": restraint_active,
        "colvar_recognised": colvar_ok,
        "n_frames": len(frames),
        "target_deg": TARGET_DEG,
        "final_iupac_torsion_deg": round(last["iupac_torsion_deg"], 6) if last else None,
        "final_torsion_deg": round(last["cp2k_torsion_deg"], 6) if last else None,
        "final_deviation_deg": round(last["deviation_from_target_deg"], 6) if last else None,
        "final_restraint_energy_kcal": round(last["restraint_energy_kcal"], 6) if last else None,
        "min_abs_deviation_deg": round(min(abs(t["deviation_from_target_deg"])
                                           for t in torsions), 6) if torsions else None,
        "torsions": torsions,
        "geo_opt_criteria": criteria,
        "bond_checks": bond_checks,
        "max_bond_relative_change": (max(abs(b["relative_change"]) for b in bond_checks)
                                     if bond_checks else None),
        "wall_seconds": resources.get("wall_seconds"),
        "peak_rss_mb": resources.get("peak_rss_mb"),
        "peak_rss_source": resources.get("peak_rss_source"),
        "note": ("total energy includes the artificial restraint; the unconstrained QM "
                 "energy is not reconstructed"),
    }


def analyse() -> int:
    runs = []
    for k in KS:
        inp = OUTDIR / f"restraint_acetamide_k{int(k):03d}.inp"
        if inp.exists():
            runs.append(analyse_one(k, inp))
    # Frozen Phase 21 K=50 reference, re-analysed read-only for this table.
    k50 = PHASE21 / "restraint_acetamide_k050.inp"
    if k50.exists():
        runs.append(analyse_one(50, k50))
    dest = OUTDIR / "restraint_validation.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "phase": 22,
        "model": "9-atom acetamide (NOT UPA)",
        "sign_convention": "CP2K_TORSION = -IUPAC_dihedral (empirical, Phase 21)",
        "target_deg": TARGET_DEG,
        "ks": [r["k_kcal_mol_rad2"] for r in runs],
        "runs": runs,
        "status": "PARTIAL",
        "conclusion": ("K=10 and K=20 must be judged from their own outputs; K=50 is the "
                       "frozen Phase 21 reference. A validated K does not by itself justify "
                       "a UPA restrained scan."),
    }
    dest.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (OUTDIR / "restraint_validation.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        fields = ["k_kcal_mol_rad2", "status", "restraint_active", "colvar_recognised",
                  "n_frames", "final_torsion_deg", "final_deviation_deg",
                  "final_restraint_energy_kcal", "min_abs_deviation_deg",
                  "max_bond_relative_change", "wall_seconds", "peak_rss_mb",
                  "peak_rss_source", "exit_code", "input_sha256", "output_sha256"]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in runs:
            w.writerow({k: r.get(k) for k in fields})
    print(json.dumps([{k: r.get(k) for k in ("k_kcal_mol_rad2", "status", "n_frames",
                                              "final_deviation_deg",
                                              "final_restraint_energy_kcal",
                                              "max_bond_relative_change")}
                       for r in runs], indent=2))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("build", "analyse"))
    args = ap.parse_args(argv)
    return build() if args.command == "build" else analyse()


if __name__ == "__main__":
    sys.exit(main())
