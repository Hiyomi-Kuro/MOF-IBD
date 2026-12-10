#!/usr/bin/env python
"""Build the corrected C16 improper QM scan on the Amber parameter order.

The Phase 21 fused-ring scan used the centre-first order (19, 18, 20, 27) and a
0 deg planar reference, then rotated the ring atom N6 alone.  The real Amber
improper for C16 is

    C15 - C17 - C16 - H19      (atoms 24-26-25-46, central C16 at position 3)

with GAFF2 parameter ``cc-cc-cd-ha``, K=10.5, phase=180 deg, pn=2.  H19 is a
terminal atom, so a rigid rotation about the C17-C16 axis changes only the
improper and preserves every bond length.  This module refuses to build the
scan if that topology check fails.

The production scan must run on the **converged** Neutral UPA geometry.  Until
that geometry exists the inputs are written against the Phase 20 8-step
pre-optimisation structure and marked ``WAIT_GEOMETRY``; they are not
submittable.  ``--geometry`` + ``--geometry-status CONVERGED`` rebuilds them.

C17 (22-25-26-27) and C12 (20-27-19-18) both rotate a ring bond and are
therefore **not** built here (``QM_REFERENCE_PENDING_METHOD``).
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
import phase19_geometry as geom
import phase21_improper_scan as scan
import phase22_topology as topo

ROOT = Path(__file__).resolve().parents[2]
FF = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral"
AUDIT_JSON = ROOT / "03_UPA分子研究/Phase22_UPA_improper分析.json"
DEFAULT_GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"
OUTDIR = ROOT / "03_UPA分子研究/Phase22_improper_QM/C16_scan"
METHOD_JSON = ROOT / "03_UPA分子研究/Phase22_improper_QM/C17_method_options.json"
DEVIATIONS = (-30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30)
PRIMARY = (-15, -10, -5, 0, 5, 10, 15)


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_key_row(role: str) -> dict:
    data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    rows = []
    # The flat CSV is the deliverable; the JSON holds the key answers.  Re-read
    # the CSV so the builder follows the audited data, not a duplicated copy.
    for row in csv.DictReader((ROOT / "03_UPA分子研究/Phase22_UPA_improper数据.csv").open(
            encoding="utf-8-sig", newline="")):
        if row["state"] == "neutral" and row["role"] == role:
            rows.append(row)
    if len(rows) != 1:
        raise SystemExit(f"expected exactly one neutral {role} improper, got {len(rows)}")
    return rows[0]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--geometry", default=str(DEFAULT_GEOM.relative_to(ROOT)))
    ap.add_argument("--geometry-status", default="NOT_CONVERGED_PRECURSOR",
                    choices=("NOT_CONVERGED_PRECURSOR", "CONVERGED"))
    ap.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))
    args = ap.parse_args(argv)

    row = load_key_row("C16")
    quartet = [int(x) for x in row["parameter_ordered_atom_indices"].split("/")]
    if quartet != [24, 26, 25, 46]:
        raise SystemExit(f"C16 parameter order changed: {quartet}; audit must be re-reviewed")
    if row["scan_feasibility"] != "RIGID_FRAGMENT_ROTATION":
        raise SystemExit(f"C16 is not rigidly scannable: {row['scan_feasibility']}")

    geom_path = ROOT / args.geometry
    geom_rel = Path(args.geometry).as_posix()
    _, atoms = topo.read_xyz(geom_path)
    mol2_atoms, bonds = topo.parse_mol2_graph(FF / "UPA_neutral_gaff2.mol2")
    if [a[0] for a in atoms] != [a["name"][0] for a in mol2_atoms]:
        raise SystemExit("geometry element sequence does not match the neutral mol2 atom order")

    points = [a[1:] for a in atoms]
    elements = [a[0] for a in atoms]
    tvec = core.translation_to_center([(el, *p) for el, p in zip(elements, points)], 30.0)
    i, j, k, l = (q - 1 for q in quartet)
    start = geom.dihedral(points[i], points[j], points[k], points[l])
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    planarity = "CONVERGED_GEOMETRY" if args.geometry_status == "CONVERGED" else "WAIT_GEOMETRY"
    rows = []
    for dev in DEVIATIONS:
        target = scan.target_torsion(float(dev), 180.0)
        moved, meta = topo.set_improper_rigid(points, bonds, quartet, target)
        moved = core.shift([(el, *p) for el, p in zip(elements, moved)], tvec)
        signed = scan.signed_deviation(meta["achieved_deg"], 180.0)
        tag = scan.tag_for(float(dev))
        xyz_path = outdir / f"c16_{tag}.xyz"
        comment = (f"Phase22 C16 improper {quartet} requested={dev:g} "
                   f"achieved_torsion={meta['achieved_deg']:.6f} signed={signed:.6f} "
                   f"geometry={args.geometry_status}")
        topo.write_xyz(xyz_path, moved, comment)
        header = (
            "# Phase 22 corrected C16 improper scan (Amber parameter order)\n"
            f"# Improper: C15-C17-C16-H19 = atoms {quartet} (central C16, position 3)\n"
            f"# GAFF2 pattern cc-cc-cd-ha, K=10.5 kcal/mol, phase=180 deg, pn=2\n"
            f"# Requested signed deviation {dev:g} deg; target torsion {target:.4f} deg; "
            f"achieved {meta['achieved_deg']:.4f} deg; signed {signed:.4f} deg\n"
            f"# Geometry: {geom_rel} (SHA-256 {sha(geom_path)}; status {args.geometry_status})\n"
            f"# Moving atoms: {meta['moving_atoms_1based']} (terminal H19 only); "
            f"max bond-length change {meta['max_bond_length_delta_A']:.2e} A\n"
            "# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF 300 Ry, REL_CUTOFF 80 Ry, "
            "30 A box, ANALYTIC, SMEAR OFF\n")
        text = core.render(project=f"phase22_c16_{tag}", atoms=moved, charge=0,
                           multiplicity=1, box=30.0, cutoff=300.0, rel_cutoff=80.0,
                           basis_family="TZV2P", run_type="ENERGY", psolver="ANALYTIC",
                           header=header)
        inp = outdir / f"c16_{tag}.inp"
        inp_sha = core.write_input(inp, text)
        rows.append({
            "job_id": f"improper_C16_{tag}",
            "tag": tag,
            "requested_deviation_deg": dev,
            "planar_reference_deg": 180.0,
            "start_torsion_deg": round(start, 6),
            "target_torsion_deg": round(target, 6),
            "achieved_torsion_deg": round(meta["achieved_deg"], 6),
            "signed_deviation_deg": round(signed, 6),
            "quartet": "/".join(str(q) for q in quartet),
            "moving_atoms": ";".join(str(a) for a in meta["moving_atoms_1based"]),
            "max_bond_length_delta_A": meta["max_bond_length_delta_A"],
            "geometry": geom_rel,
            "geometry_sha256": sha(geom_path),
            "geometry_status": args.geometry_status,
            "xyz": xyz_path.relative_to(ROOT).as_posix(),
            "xyz_sha256": sha(xyz_path),
            "input": inp.relative_to(ROOT).as_posix(),
            "input_sha256": inp_sha,
            "run_type": "ENERGY",
            "cutoff_Ry": 300,
            "charge": 0,
            "multiplicity": 1,
            "scan_mode": "RIGID_FRAGMENT_ROTATION",
            "status": planarity,
        })
    with (outdir / "c16_scan_manifest.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    c17 = load_key_row("C17")
    method = {
        "phase": 22,
        "c17": {
            "parameter_order": c17["parameter_ordered_atom_indices"],
            "names": c17["parameter_ordered_names"],
            "frcmod_pattern": c17["frcmod_pattern"],
            "scan_feasibility": c17["scan_feasibility"],
            "reason": "k-l bond C17-N6 is a ring bond; rotating N6 alone breaks the fused ring",
            "status": "QM_REFERENCE_PENDING_METHOD",
            "candidate_methods": [
                "correct ring-fusion collective coordinate (two coupled torsions)",
                "CP2K restrained GEO_OPT on the full molecule (validated K, not K=200)",
                "QM Hessian of the converged Neutral UPA and out-of-plane eigenvector projection",
                "local QM model that preserves atom types and connectivity",
            ],
            "not_allowed": [
                "rigid rotation of N6 or C14 alone",
                "13 fabricated QM points from a broken geometry",
                "mixing rigid-scan and relaxed-scan energies",
            ],
        },
        "c12_fused": {
            "parameter_order": load_key_row("FUSED_C12")["parameter_ordered_atom_indices"],
            "scan_feasibility": load_key_row("FUSED_C12")["scan_feasibility"],
            "status": "INVALID_GEOMETRY_PENDING_REBUILD",
        },
        "c16": {
            "parameter_order": row["parameter_ordered_atom_indices"],
            "geometry_status": args.geometry_status,
            "status": planarity,
        },
        "geometry": {"path": geom_rel, "sha256": sha(geom_path),
                     "status": args.geometry_status},
        "n_points": len(rows),
        "primary_points": list(PRIMARY),
    }
    METHOD_JSON.parent.mkdir(parents=True, exist_ok=True)
    METHOD_JSON.write_text(json.dumps(method, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(json.dumps({"status": planarity, "n_points": len(rows),
                      "outdir": str(outdir.relative_to(ROOT)),
                      "start_torsion_deg": start,
                      "max_bond_delta": max(r["max_bond_length_delta_A"] for r in rows)},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
