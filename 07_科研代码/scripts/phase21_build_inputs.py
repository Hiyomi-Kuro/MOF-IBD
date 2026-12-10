#!/usr/bin/env python
"""Build every formal Phase 21 CP2K input without running anything.

Objects
-------
* ``Phase21_UPA_QM/optimizer_validation`` - 9-atom acetamide, 2-3 geometry
  steps, one optimizer changed at a time (syntax/behaviour check only);
* ``Phase21_UPA_QM/restart_validation`` - water dimer WFN write + reuse;
* ``Phase21_UPA_QM/optimizers`` - 46-atom UPA candidates at 300 Ry for HPC;
* ``Phase21_UPA_QM/forces`` - 300 Ry ENERGY_FORCE on the Phase 20 geometry;
* ``Phase21_UPA_QM/improper_anchors`` - signed -30/-5/0/+30 deg, 300 Ry;
* ``Phase21_improper_QM/fused_ring_scan`` - 13-point rigid scan of a fused
  aromatic improper (input only, NOT_RUN);
* ``Phase21_restraint`` - correct COLVAR/TORSION + RESTRAINT on acetamide.

Existing files are never overwritten: a differing input is reported and left
alone.  All inputs are ordinary text files with relative references.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import phase19_cp2k_inputs as core
import phase19_geometry as geom
import phase21_improper_scan as scan

ROOT = Path(__file__).resolve().parents[2]
UPA_LAST = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"
UPA_FORCE_GEOM = ROOT / "03_UPA分子研究/Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-pos-1.xyz"
ACETAMIDE = ROOT / "03_UPA分子研究/Phase19_improper_QM/acetamide_model/acetamide_start.xyz"
WATER_DIMER = [
    ("O", 10.0, 10.0, 10.0), ("H", 10.757, 10.586, 10.0), ("H", 9.243, 10.586, 10.0),
    ("O", 10.0, 10.0, 12.9), ("H", 10.757, 10.586, 12.9), ("H", 9.243, 10.586, 12.9),
]
SCAN_GEOM = ROOT / "03_UPA分子研究/Phase19_improper_QM/scan/scan_neutral_dev00.xyz"

MANIFEST = []


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_if_new(path: Path, text: str, kind: str, source: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if path.exists():
        old = sha(path)
        if old != text_sha:
            print(f"KEEP existing (content differs): {path.relative_to(ROOT)}")
        status = "EXISTING"
    else:
        path.write_text(text, encoding="utf-8", newline="\n")
        status = "WRITTEN"
    MANIFEST.append({
        "kind": kind,
        "input": path.relative_to(ROOT).as_posix(),
        "input_sha256": sha(path),
        "source": source,
        "status": status,
    })


def inject_geo_opt(text: str, *, optimizer: str, max_iter: int, trust_radius=None,
                   write_wfn: bool = True, restart_guess: bool = False) -> str:
    block = [
        "  &GEO_OPT",
        f"    OPTIMIZER {optimizer}",
        f"    MAX_ITER {max_iter}",
        "    MAX_FORCE 0.00045",
        "    MAX_DR 0.003",
        "    RMS_FORCE 0.0003",
        "    RMS_DR 0.0015",
    ]
    if trust_radius is not None:
        block += ["    &BFGS", f"      TRUST_RADIUS {trust_radius:g}", "    &END BFGS"]
    block += ["  &END GEO_OPT"]
    new_geo = "\n".join(block)
    start = text.index("  &GEO_OPT")
    end = text.index("  &END GEO_OPT") + len("  &END GEO_OPT")
    text = text[:start] + new_geo + text[end:]
    if write_wfn:
        # CP2K 2026.2 crashes in write_mo_set_to_restart when the WFN restart is
        # requested at every SCF step (&EACH QS_SCF 1).  The default schedule
        # (&RESTART ON without &EACH) writes the WFN at the end and is stable.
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
        text = text.replace("SCF_GUESS ATOMIC", "SCF_GUESS RESTART")
    return text


def render_upa(name: str, *, optimizer: str, trust_radius=None, max_iter: int,
               project: str) -> str:
    _, atoms = core.read_xyz(UPA_LAST)
    header = (
        "# Phase 21 UPA neutral c1 - optimizer candidate\n"
        f"# Candidate: {name}\n"
        f"# Geometry: {UPA_LAST.relative_to(ROOT).as_posix()} "
        f"(SHA-256 {sha(UPA_LAST)})\n"
        "# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF 300 Ry, REL_CUTOFF 80 Ry, "
        "30 A box, ANALYTIC, SMEAR OFF\n"
        "# Scope: HPC production candidate. A local run is refused when the resource "
        "gate is not met.\n")
    text = core.render(project=project, atoms=atoms, charge=0, multiplicity=1,
                       box=30.0, cutoff=300.0, rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="GEO_OPT", psolver="ANALYTIC", header=header,
                       geo_max_iter=max_iter, geo_max_force=4.5e-4,
                       geo_max_dr=3.0e-3, optimizer=optimizer)
    return inject_geo_opt(text, optimizer=optimizer, max_iter=max_iter,
                          trust_radius=trust_radius, write_wfn=True)


def render_small_acetamide(name: str, optimizer: str, trust_radius=None) -> str:
    _, atoms = core.read_xyz(ACETAMIDE)
    header = (
        "# Phase 21 optimizer syntax/behaviour check - 9-atom acetamide model\n"
        f"# Candidate {name}. NOT UPA. Bounded MAX_ITER 2-3; never a production geometry.\n"
        "# Same geometry/method/SCF as every other candidate; only the optimizer or "
        "TRUST_RADIUS differs.\n")
    text = core.render(project=f"phase21_optval_{name}", atoms=atoms, charge=0,
                       multiplicity=1, box=20.0, cutoff=250.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="GEO_OPT", psolver="ANALYTIC",
                       header=header, geo_max_iter=3, geo_max_force=4.5e-4,
                       geo_max_dr=3.0e-3, optimizer=optimizer)
    return inject_geo_opt(text, optimizer=optimizer, max_iter=3,
                          trust_radius=trust_radius, write_wfn=True)


def render_water_energy(project: str) -> str:
    header = ("# Phase 21 WFN write test - water dimer, ENERGY only.\n"
              "# Purpose: produce <PROJECT>-RESTART.wfn for the restart-reuse test.\n")
    text = core.render(project=project, atoms=WATER_DIMER, charge=0, multiplicity=1,
                       box=20.0, cutoff=250.0, rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="ENERGY", psolver="ANALYTIC", header=header)
    return text.replace(
        "      &PRINT\n        &RESTART OFF\n        &END RESTART\n      &END PRINT",
        "      &PRINT\n        &RESTART ON\n        &END RESTART\n      &END PRINT")


def render_water_geoopt(project: str) -> str:
    header = ("# Phase 21 WFN reuse test - water dimer, GEO_OPT from SCF_GUESS RESTART.\n"
              f"# Expects {project}-RESTART.wfn copied from the ENERGY run.\n")
    text = core.render(project=project, atoms=WATER_DIMER, charge=0, multiplicity=1,
                       box=20.0, cutoff=250.0, rel_cutoff=80.0, basis_family="TZV2P",
                       run_type="GEO_OPT", psolver="ANALYTIC", header=header,
                       geo_max_iter=2, geo_max_force=4.5e-4, geo_max_dr=3.0e-3)
    return inject_geo_opt(text, optimizer="BFGS", max_iter=2, write_wfn=True,
                          restart_guess=True)


def render_force300() -> str:
    _, atoms = core.read_xyz(UPA_FORCE_GEOM)
    header = ("# Phase 21 300 Ry ENERGY_FORCE - same geometry as Phase 20 force250.\n"
              f"# Geometry: {UPA_FORCE_GEOM.relative_to(ROOT).as_posix()}\n"
              f"# Geometry SHA-256: {sha(UPA_FORCE_GEOM)}\n"
              "# Purpose: per-atom 250 vs 300 Ry force comparison. NOT_RUN locally when "
              "the resource gate fails.\n")
    return core.render(project="phase21_upa_neutral_c1_force300", atoms=atoms, charge=0,
                       multiplicity=1, box=30.0, cutoff=300.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="ENERGY_FORCE",
                       psolver="ANALYTIC", header=header)


def render_anchor(dev: float) -> tuple:
    _, atoms = core.read_xyz(SCAN_GEOM)
    points = [a[1:] for a in atoms]
    elements = [a[0] for a in atoms]
    quartet = (5, 8, 6, 7)
    i, j, k, l = (q - 1 for q in quartet)
    tvec = core.translation_to_center([(el, *p) for el, p in zip(elements, points)], 30.0)
    target = scan.target_torsion(dev, 180.0)
    moved = geom.set_dihedral(points, i, j, k, l, target)
    achieved = geom.dihedral(moved[i], moved[j], moved[k], moved[l])
    moved = core.shift([(el, *p) for el, p in zip(elements, moved)], tvec)
    signed = scan.signed_deviation(achieved, 180.0)
    tag = scan.tag_for(dev)
    xyz_path = ROOT / "03_UPA分子研究/Phase21_UPA_QM/improper_anchors" / f"anchor_{tag}.xyz"
    xyz_path.parent.mkdir(parents=True, exist_ok=True)
    xyz_text = (f"{len(moved)}\nPhase21 300Ry improper anchor requested={dev:g} "
                f"achieved={achieved:.6f} signed={signed:.6f}\n"
                + "\n".join(f"{el:<2} {x:14.6f} {y:14.6f} {z:14.6f}"
                            for el, x, y, z in moved) + "\n")
    write_if_new(xyz_path, xyz_text, "anchor_xyz", source=str(UPA_LAST.relative_to(ROOT)))
    header = (
        "# Phase 21 300 Ry improper anchor\n"
        f"# Requested signed deviation {dev:g} deg; target torsion {target:.4f} deg; "
        f"achieved {achieved:.4f} deg; signed {signed:.4f} deg\n"
        f"# Geometry derived from {SCAN_GEOM.relative_to(ROOT).as_posix()} by rotating "
        "only the out-of-plane atom (rigid).\n"
        "# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF 300 Ry, REL_CUTOFF 80 Ry, "
        "30 A box, ANALYTIC, SMEAR OFF\n")
    text = core.render(project=f"phase21_anchor_{tag}", atoms=moved, charge=0,
                       multiplicity=1, box=30.0, cutoff=300.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="ENERGY", psolver="ANALYTIC",
                       header=header)
    return tag, dev, target, achieved, signed, xyz_path, text


def render_fused(dev: float) -> tuple:
    _, atoms = core.read_xyz(SCAN_GEOM)
    points = [a[1:] for a in atoms]
    elements = [a[0] for a in atoms]
    quartet = (19, 18, 20, 27)   # C12-N3-C13-N6, central C13 (cc, fused 5/6)
    i, j, k, l = (q - 1 for q in quartet)
    tvec = core.translation_to_center([(el, *p) for el, p in zip(elements, points)], 30.0)
    target = scan.target_torsion(dev, 0.0)
    moved = geom.set_dihedral(points, i, j, k, l, target)
    achieved = geom.dihedral(moved[i], moved[j], moved[k], moved[l])
    moved = core.shift([(el, *p) for el, p in zip(elements, moved)], tvec)
    signed = scan.signed_deviation(achieved, 0.0)
    tag = scan.tag_for(dev)
    xyz_path = ROOT / "03_UPA分子研究/Phase21_improper_QM/fused_ring_scan" / f"fused_{tag}.xyz"
    xyz_path.parent.mkdir(parents=True, exist_ok=True)
    xyz_text = (f"{len(moved)}\nPhase21 fused-ring improper requested={dev:g} "
                f"achieved={achieved:.6f} signed={signed:.6f}\n"
                + "\n".join(f"{el:<2} {x:14.6f} {y:14.6f} {z:14.6f}"
                            for el, x, y, z in moved) + "\n")
    write_if_new(xyz_path, xyz_text, "fused_xyz", source=str(SCAN_GEOM.relative_to(ROOT)))
    header = (
        "# Phase 21 fused-ring improper rigid scan (input only; NOT_RUN locally)\n"
        f"# Quartet 19-18-20-27 (C12-N3-C13-N6), central C13 type cc, 5/6-fused ring\n"
        f"# Requested signed deviation {dev:g} deg; target {target:.4f} deg; "
        f"achieved {achieved:.4f} deg; signed {signed:.4f} deg\n"
        f"# Geometry: {SCAN_GEOM.relative_to(ROOT).as_posix()} (MMFF start, not QM optimised)\n"
        "# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF 300 Ry, REL_CUTOFF 80 Ry, "
        "30 A box, ANALYTIC, SMEAR OFF\n")
    text = core.render(project=f"phase21_fused_{tag}", atoms=moved, charge=0,
                       multiplicity=1, box=30.0, cutoff=300.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="ENERGY", psolver="ANALYTIC",
                       header=header)
    return tag, dev, target, achieved, signed, xyz_path, text


def render_restraint(k: float) -> str:
    _, atoms = core.read_xyz(ACETAMIDE)
    header = (
        "# Phase 21 torsion restraint validation - 9-atom acetamide model.\n"
        f"# Harmonic restraint K={k:g} kcal/mol/rad^2, target -168 deg.\n"
        "# Correct CP2K structure: FORCE_EVAL/SUBSYS/COLVAR/TORSION, then "
        "MOTION/CONSTRAINT/COLLECTIVE with COLVAR 1 and RESTRAINT.\n"
        "# QM total energy and the artificial restraint energy must be reported "
        "separately; the restrained total is not a free energy.\n")
    text = core.render(project=f"phase21_restraint_k{int(k):03d}", atoms=atoms, charge=0,
                       multiplicity=1, box=20.0, cutoff=250.0, rel_cutoff=80.0,
                       basis_family="TZV2P", run_type="GEO_OPT", psolver="ANALYTIC",
                       header=header, geo_max_iter=30, geo_max_force=4.5e-4,
                       geo_max_dr=3.0e-3, optimizer="BFGS")
    text = inject_geo_opt(text, optimizer="BFGS", max_iter=30, write_wfn=False)
    colvar = ("    &COLVAR\n      &TORSION\n        ATOMS 1 4 2 3\n"
              "      &END TORSION\n    &END COLVAR\n")
    text = text.replace("  &END SUBSYS", colvar + "  &END SUBSYS")
    constraint = (
        "  &CONSTRAINT\n"
        "    &COLLECTIVE\n"
        "      COLVAR 1\n"
        "      INTERMOLECULAR TRUE\n"
        "      TARGET [deg] -168.0000\n"
        "      &RESTRAINT\n"
        f"        K [kcalmol] {k:g}\n"
        "      &END RESTRAINT\n"
        "    &END COLLECTIVE\n"
        "  &END CONSTRAINT\n")
    text = text.replace("&END MOTION", constraint + "&END MOTION")
    return text


def main() -> int:
    MANIFEST.clear()
    # 1. small optimizer validation
    for name, opt, tr in (
            ("bfgs_default", "BFGS", None),
            ("bfgs_tr010", "BFGS", 0.10),
            ("lbfgs", "LBFGS", None),
            ("cg", "CG", None)):
        p = ROOT / "03_UPA分子研究/Phase21_UPA_QM/optimizer_validation" / f"acetamide_{name}.inp"
        write_if_new(p, render_small_acetamide(name, opt, tr), "small_optimizer",
                     source=str(ACETAMIDE.relative_to(ROOT)))

    # 2. WFN restart validation
    p1 = ROOT / "03_UPA分子研究/Phase21_UPA_QM/restart_validation/run1_energy/water_dimer_wfn_energy.inp"
    write_if_new(p1, render_water_energy("phase21_wfn_restart"), "wfn_write")
    p2 = ROOT / "03_UPA分子研究/Phase21_UPA_QM/restart_validation/run2_geoopt/water_dimer_wfn_geoopt.inp"
    write_if_new(p2, render_water_geoopt("phase21_wfn_geoopt"), "wfn_reuse")

    # 3. full UPA optimizer candidates (300 Ry, HPC)
    for name, opt, tr, mit in (
            ("upa_bfgs_default", "BFGS", None, 20),
            ("upa_bfgs_tr010", "BFGS", 0.10, 20),
            ("upa_bfgs_tr005", "BFGS", 0.05, 20),
            ("upa_lbfgs", "LBFGS", None, 20),
            ("upa_cg", "CG", None, 20),
            ("upa_bfgs_tr010_production", "BFGS", 0.10, 200)):
        p = ROOT / "03_UPA分子研究/Phase21_UPA_QM/optimizers" / f"{name}.inp"
        write_if_new(p, render_upa(name, optimizer=opt, trust_radius=tr,
                                   max_iter=mit, project=f"phase21_{name}"),
                     "upa_optimizer", source=str(UPA_LAST.relative_to(ROOT)))

    # 4. 300 Ry force
    p = ROOT / "03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp"
    write_if_new(p, render_force300(), "force300", source=str(UPA_LAST.relative_to(ROOT)))

    # 5. 300 Ry improper anchors
    anchor_rows = []
    for dev in (-30.0, -5.0, 0.0, 30.0):
        tag, dv, target, achieved, signed, xyz_path, text = render_anchor(dev)
        p = ROOT / "03_UPA分子研究/Phase21_UPA_QM/improper_anchors" / f"anchor_{tag}.inp"
        write_if_new(p, text, "improper_anchor", source=str(xyz_path.relative_to(ROOT)))
        anchor_rows.append({"tag": tag, "requested": dv, "target": target,
                            "achieved": achieved, "signed": signed,
                            "xyz": xyz_path.relative_to(ROOT).as_posix(),
                            "xyz_sha256": sha(xyz_path),
                            "input": p.relative_to(ROOT).as_posix(),
                            "input_sha256": sha(p)})
    (ROOT / "03_UPA分子研究/Phase21_UPA_QM/improper_anchors/anchor_manifest.csv").write_text(
        "tag,requested,target,achieved,signed,xyz,xyz_sha256,input,input_sha256\n"
        + "\n".join(",".join(str(r[k]) for k in
                            ("tag", "requested", "target", "achieved", "signed",
                             "xyz", "xyz_sha256", "input", "input_sha256"))
                    for r in anchor_rows) + "\n", encoding="utf-8")

    # 6. fused-ring rigid scan (300 Ry, NOT_RUN locally)
    fused_rows = []
    for dev in (-30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30):
        tag, dv, target, achieved, signed, xyz_path, text = render_fused(float(dev))
        p = ROOT / "03_UPA分子研究/Phase21_improper_QM/fused_ring_scan" / f"fused_{tag}.inp"
        write_if_new(p, text, "fused_scan", source=str(xyz_path.relative_to(ROOT)))
        fused_rows.append({"tag": tag, "requested": dv, "target": target,
                           "achieved": achieved, "signed": signed,
                           "xyz": xyz_path.relative_to(ROOT).as_posix(),
                           "xyz_sha256": sha(xyz_path),
                           "input": p.relative_to(ROOT).as_posix(),
                           "input_sha256": sha(p)})
    (ROOT / "03_UPA分子研究/Phase21_improper_QM/fused_ring_scan/fused_manifest.csv").write_text(
        "tag,requested,target,achieved,signed,xyz,xyz_sha256,input,input_sha256\n"
        + "\n".join(",".join(str(r[k]) for k in
                            ("tag", "requested", "target", "achieved", "signed",
                             "xyz", "xyz_sha256", "input", "input_sha256"))
                    for r in fused_rows) + "\n", encoding="utf-8")

    # 7. restraint validation
    for k in (50.0, 200.0):
        p = ROOT / "04_MOF_MCOF/Phase21_restraint" / f"restraint_acetamide_k{int(k):03d}.inp"
        write_if_new(p, render_restraint(k), "torsion_restraint",
                     source=str(ACETAMIDE.relative_to(ROOT)))

    dest = ROOT / "03_UPA分子研究/Phase21_UPA_QM/input_manifest_phase21.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as fh:
        fh.write("kind,input,input_sha256,source,status\n")
        for r in MANIFEST:
            fh.write(",".join(str(r[k]) for k in
                              ("kind", "input", "input_sha256", "source", "status")) + "\n")
    print(f"wrote {len(MANIFEST)} inputs; manifest -> {dest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
