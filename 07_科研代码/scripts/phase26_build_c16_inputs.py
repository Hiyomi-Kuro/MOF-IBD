#!/usr/bin/env python
"""Phase 26 C16 improper scan builder (converged geometry + cutoff QC only).

The corrected topology is ``24-26-25-46`` (C15-C17-C16-H19, central C16,
position 3), GAFF2 K=10.5 kcal/mol, phase 180 deg, periodicity 2.  Seven points
(-15..+15 deg, step 5) move **only H19**.  Every bond length must stay within
5e-6 A and the heavier atoms must be bit-identical.

Gates:

* a Phase 26 geometry evidence that re-validates, is converged and whose final
  XYZ is the geometry used;
* a Phase 26 cutoff force QC that passes on the frozen build;
* a FROZEN target build fingerprint.

No QM energy is produced here.  C17 is not touched and remains
``QM_REFERENCE_PENDING_METHOD``.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import phase19_cp2k_inputs as core
import phase19_geometry as geom
import phase21_improper_scan as scan
import phase22_topology as topo
import phase24_build_c16_inputs as p24c16
import phase24_upa_geometry as p24geo
import phase26_final_frame as frame
import phase26_force_compare as force_compare
import phase26_upa_geometry as geometry
import phase28_evidence as evidence_json

ROOT = Path(__file__).resolve().parents[2]
PHASE = 26
FF = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral"
OUTDIR = ROOT / "03_UPA分子研究/Phase26_improper_QM/C16_scan"
QUARTET = [24, 26, 25, 46]
MOVING_ATOMS = [46]
PRIMARY = (-15, -10, -5, 0, 5, 10, 15)
PLANAR = 180.0
MAX_BOND_DELTA = 5e-6
UPA_ATOMS = 46


class BuildError(Exception):
    pass


def sha(path: Path) -> str:
    return p24geo.sha(path)


def rel(path: Path) -> str:
    return p24geo.rel(path)


def verify_gates(*, evidence_path: Path, geometry_path: Path, cutoff: float,
                 force_qc: Path, fingerprint_path: Path) -> dict:
    verdict = geometry.validate(evidence_path, fingerprint_path=fingerprint_path,
                                expected_cutoff=cutoff)
    if not verdict["ok"]:
        raise BuildError("geometry evidence rejected: " + "; ".join(verdict["reasons"]))
    if not verdict.get("converged"):
        raise BuildError("geometry is not converged; C16 inputs stay blocked")
    evidence = evidence_json.load(evidence_path, label="geometry_evidence")
    recorded = evidence.get("final_xyz") or {}
    geometry_path = Path(geometry_path)
    if geometry_path.resolve() != (ROOT / recorded.get("path", "")).resolve():
        raise BuildError("geometry is not the evidence final XYZ")
    if sha(geometry_path) != recorded.get("sha256"):
        raise BuildError("geometry SHA differs from the evidence")
    single = frame.read_single_frame(geometry_path)
    if len(single["atoms"]) != UPA_ATOMS:
        raise BuildError("geometry is not a 46-atom single frame")
    force = force_compare.validate_qc(force_qc, fingerprint_path=fingerprint_path,
                                      expected_cutoff=cutoff)
    if not force["ok"]:
        raise BuildError("cutoff force QC rejected: " + "; ".join(force["reasons"]))
    return {"atoms": single["atoms"], "geometry_sha256": sha(geometry_path),
            "evidence_sha256": sha(evidence_path),
            "job_id": evidence.get("job_id", ""),
            "trajectory_last_frame_index":
                (evidence.get("trajectory") or {}).get("last_frame_index")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--geometry", required=True)
    ap.add_argument("--geometry-evidence", required=True)
    ap.add_argument("--cutoff", type=float, required=True)
    ap.add_argument("--force-qc", required=True)
    ap.add_argument("--fingerprint", required=True)
    ap.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))
    args = ap.parse_args(argv)
    if args.cutoff not in (300.0, 350.0, 400.0):
        raise SystemExit(f"cutoff {args.cutoff} is not an allowed candidate")
    try:
        verified = verify_gates(
            evidence_path=ROOT / args.geometry_evidence,
            geometry_path=ROOT / args.geometry, cutoff=args.cutoff,
            force_qc=ROOT / args.force_qc,
            fingerprint_path=ROOT / args.fingerprint)
        topology = p24c16.verify_topology()
        if topology["quartet"] != QUARTET:
            raise BuildError("C16 parameter order changed")
        atoms = verified["atoms"]
        _, bonds = topo.parse_mol2_graph(FF / "UPA_neutral_gaff2.mol2")
        points = [a[1:] for a in atoms]
        elements = [a[0] for a in atoms]
        n = len(atoms)
        adj = topo.adjacency(n, bonds)
        tvec = core.translation_to_center(
            [(el, *p) for el, p in zip(elements, points)], 30.0)
        reference = core.shift([(el, *p) for el, p in zip(elements, points)], tvec)
        reference_nonbonded = p24c16.nonbonded_stats(reference, adj, n)
        i, j, k, l = (q - 1 for q in QUARTET)
        start_torsion = geom.dihedral(points[i], points[j], points[k], points[l])
        ref_angles = {
            "C17-C16-H19": p24c16.angle(points[j], points[k], points[l]),
            "C15-C16-H19": p24c16.angle(points[i], points[k], points[l]),
            "C17-C16-C15": p24c16.angle(points[j], points[k], points[i]),
        }
        outdir = ROOT / args.outdir
        outdir.mkdir(parents=True, exist_ok=True)
        rows = []
        for dev in PRIMARY:
            target = scan.target_torsion(float(dev), PLANAR)
            moved, meta = topo.set_improper_rigid(points, bonds, QUARTET, target)
            if sorted(meta["moving_atoms_1based"]) != MOVING_ATOMS:
                raise BuildError(f"scan moved {meta['moving_atoms_1based']}, "
                                 "expected H19 only")
            moved = core.shift([(el, *p) for el, p in zip(elements, moved)], tvec)
            moved = [(el, round(x, 6), round(y, 6), round(z, 6))
                     for el, x, y, z in moved]
            reference_rounded = [(el, round(x, 6), round(y, 6), round(z, 6))
                                 for el, x, y, z in reference]
            changed = [idx + 1 for idx, (a, b) in
                       enumerate(zip(reference_rounded, moved)) if a != b]
            if changed != MOVING_ATOMS:
                raise BuildError(f"scan changed atoms {changed} instead of H19")
            printed_bond_delta = max(
                abs(math.dist(moved[a - 1][1:], moved[b - 1][1:]) -
                    math.dist(reference[a - 1][1:], reference[b - 1][1:]))
                for a, b in bonds)
            if printed_bond_delta > MAX_BOND_DELTA:
                raise BuildError(f"bond length changed by {printed_bond_delta} A "
                                 f"at {dev} deg")
            signed = scan.signed_deviation(meta["achieved_deg"], PLANAR)
            tag = scan.tag_for(float(dev))
            xyz_path = outdir / f"c16_{tag}.xyz"
            p24geo.write_single_frame(
                xyz_path, moved,
                f"Phase26 C16 improper {QUARTET} requested={dev:g} "
                f"achieved_torsion={meta['achieved_deg']:.6f} "
                f"signed={signed:.6f} evidence="
                f"{rel(ROOT / args.geometry_evidence)}")
            header = (
                "# Phase 26 C16 improper scan on a converged single frame\n"
                f"# Improper: C15-C17-C16-H19 = atoms {QUARTET} (central C16, position 3)\n"
                "# GAFF2 cc-cc-cd-ha, K=10.5 kcal/mol, phase=180 deg, pn=2\n"
                f"# Requested signed {dev:g} deg; target {target:.4f}; achieved "
                f"{meta['achieved_deg']:.4f}; signed {signed:.4f}\n"
                f"# Moving atoms: {meta['moving_atoms_1based']} (H19 only); max bond "
                f"change {meta['max_bond_length_delta_A']:.2e} A\n"
                f"# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF {args.cutoff:g} Ry, "
                "REL_CUTOFF 80 Ry, 30 A box, ANALYTIC, SMEAR OFF\n")
            text = core.render(project=f"phase26_c16_{tag}", atoms=moved, charge=0,
                               multiplicity=1, box=30.0, cutoff=args.cutoff,
                               rel_cutoff=80.0, basis_family="TZV2P",
                               run_type="ENERGY", psolver="ANALYTIC", header=header)
            inp = outdir / f"c16_{tag}.inp"
            core.write_input(inp, text)
            written = p24c16.parse_input_coords(inp)
            max_delta = max(abs(a - b) for pa, pb in zip(written, moved)
                            for a, b in zip(pa[1:], pb[1:]))
            if max_delta > 1e-9:
                raise BuildError(f"XYZ and CP2K coordinates differ by {max_delta} A")
            angles = {
                "C17-C16-H19": p24c16.angle(moved[j][1:], moved[k][1:], moved[l][1:]),
                "C15-C16-H19": p24c16.angle(moved[i][1:], moved[k][1:], moved[l][1:]),
                "C17-C16-C15": p24c16.angle(moved[j][1:], moved[k][1:], moved[i][1:]),
            }
            nb = p24c16.nonbonded_stats([(el, *p) for el, *p in moved], adj, n)
            clash = ((nb["min_nonbonded_A"] is not None and
                      nb["min_nonbonded_A"] < 1.5) or
                     nb["nonbonded_pairs_lt_2A"] >
                     reference_nonbonded["nonbonded_pairs_lt_2A"])
            rows.append({
                "job_id": f"improper_C16_{tag}", "tag": tag,
                "requested_deviation_deg": dev, "planar_reference_deg": PLANAR,
                "start_torsion_deg": round(start_torsion, 6),
                "achieved_torsion_deg": round(meta["achieved_deg"], 6),
                "signed_deviation_deg": round(signed, 6),
                "quartet": "/".join(str(q) for q in QUARTET),
                "moving_atoms": ";".join(str(a) for a in meta["moving_atoms_1based"]),
                "changed_atoms": ";".join(str(a) for a in changed),
                "max_bond_length_delta_A": meta["max_bond_length_delta_A"],
                "max_bond_length_delta_printed_A": printed_bond_delta,
                "max_angle_change_deg": round(max(abs(angles[key] - ref_angles[key])
                                                  for key in angles), 6),
                "min_nonbonded_A": nb["min_nonbonded_A"],
                "nonbonded_pairs_lt_2A": nb["nonbonded_pairs_lt_2A"],
                "clash": clash,
                "geometry": rel(ROOT / args.geometry),
                "geometry_sha256": verified["geometry_sha256"],
                "geometry_evidence": rel(ROOT / args.geometry_evidence),
                "geometry_evidence_sha256": verified["evidence_sha256"],
                "source_job_id": verified["job_id"],
                "xyz": rel(xyz_path), "xyz_sha256": sha(xyz_path),
                "input": rel(inp), "input_sha256": sha(inp),
                "xyz_input_max_coord_delta_A": max_delta,
                "run_type": "ENERGY", "cutoff_Ry": args.cutoff, "charge": 0,
                "multiplicity": 1, "scan_mode": "RIGID_FRAGMENT_ROTATION",
                "status": "WAIT_HPC_SUBMISSION" if not clash else "HOLD_NONBONDED_CLASH",
                "note": "built on a converged single-frame geometry; not a QM result",
            })
        manifest_path = outdir / "c16_scan_manifest.json"
        csv_path = outdir / "c16_scan_manifest.csv"
        with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        payload = {
            "kind": "phase26_c16_scan_manifest", "phase": PHASE,
            "geometry": {"path": rel(ROOT / args.geometry),
                         "sha256": verified["geometry_sha256"],
                         "n_frames": 1,
                         "last_frame_index": verified["trajectory_last_frame_index"]},
            "topology": topology, "n_points": len(rows),
            "n_hold": sum(1 for r in rows if r["status"].startswith("HOLD")),
            "rows": rows,
            "note": "No QM or MM energy is present; only geometry inputs.",
        }
        manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True)
                                 + "\n", encoding="utf-8")
        print(json.dumps({"manifest": rel(manifest_path),
                          "manifest_sha256": sha(manifest_path),
                          "n_points": len(rows),
                          "n_hold": payload["n_hold"]}, indent=2))
        return 0
    except (BuildError, geometry.GeometryError, force_compare.CompareError,
            p24geo.GeometryError, frame.FrameError) as exc:
        raise SystemExit(str(exc))


if __name__ == "__main__":
    sys.exit(main())
