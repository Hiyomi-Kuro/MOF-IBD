#!/usr/bin/env python
"""Phase 24 C16 improper scan builder — single-frame geometry only.

Fixes the two Phase 23 C16 defects:

1. ``read_xyz_full`` read the *first* frame of whatever file it was given, so a
   multi-frame trajectory could be used as the "final" geometry.  Here the
   geometry must be a **single-frame** XYZ (``read_single_frame``) whose SHA and
   coordinate digest match a fully re-validated ``geometry_evidence`` record, and
   whose coordinates equal the trajectory's last frame to <= 1e-8 A.
2. ``ev.get("cutoff_Ry") not in (None, cutoff)`` let a missing cutoff pass.  Here
   the cutoff is read from the evidence, must be present, must equal the force
   QC cutoff and must equal ``--cutoff``.

Every scan point moves the terminal H19 only, preserves every bond length
(< 5e-6 A), leaves the ring heavy atoms bit-identical, keeps the atom order and
writes XYZ and CP2K coordinates that agree to 1e-9 A.  Severe non-bonded clashes
are marked ``HOLD`` instead of being silently written as usable points.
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
import phase24_force_compare as fc24
import phase24_upa_geometry as geo

ROOT = Path(__file__).resolve().parents[2]
FF = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral"
AUDIT_JSON = ROOT / "03_UPA分子研究/Phase22_UPA_improper分析.json"
AUDIT_CSV = ROOT / "03_UPA分子研究/Phase22_UPA_improper数据.csv"
OUTDIR = ROOT / "03_UPA分子研究/Phase24_improper_QM/C16_scan"
FORCE_QC_DEFAULT = (ROOT / "00_项目管理/Phase24_HPC_submission_bundle/qc/"
                    "cutoff_force_qc.json")
QUARTET = [24, 26, 25, 46]
MOVING_ATOMS = [46]
PRIMARY = (-15, -10, -5, 0, 5, 10, 15)
EXTENDED = (-30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30)
PLANAR = 180.0
MAX_BOND_DELTA = 5e-6
EXPECTED = {
    "mol2": "d7a8a8b1b07b789e9ebe8c4ffa499040dbf53eca86d35e260f3093ad240584dd",
    "frcmod": "f16622af0e449f4647fa65e5a5dda05ab8e88ca8f59c1d563422f2aadd77a71e",
    "prmtop": "750c220852649bcc91d013d88d0d4ebe104d49d1d73955460d20a1d5d73fffa7",
}


def sha(path: Path) -> str:
    return geo.sha(path)


def rel(path: Path) -> str:
    return geo.rel(path)


def write_xyz(path: Path, atoms, comment: str) -> None:
    geo.write_single_frame(path, atoms, comment)


def parse_input_coords(path: Path) -> list:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    i = text.index("&COORD") + len("&COORD")
    j = text.index("&END COORD", i)
    atoms = []
    for line in text[i:j].splitlines():
        p = line.split("#", 1)[0].split()
        if len(p) >= 4:
            atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return atoms


def graph_distances(adj: dict, n: int) -> list:
    out = []
    for start in range(1, n + 1):
        dist = {start: 0}
        queue = [start]
        while queue:
            cur = queue.pop(0)
            for nxt in adj[cur]:
                if nxt not in dist:
                    dist[nxt] = dist[cur] + 1
                    queue.append(nxt)
        out.append(dist)
    return out


def nonbonded_stats(atoms, adj, n) -> dict:
    dist = graph_distances(adj, n)
    worst, count, pairs = math.inf, 0, []
    for i in range(1, n + 1):
        for j in range(i + 1, n + 1):
            if dist[i - 1].get(j, 99) < 3:
                continue
            d = math.dist(atoms[i - 1][1:], atoms[j - 1][1:])
            worst = min(worst, d)
            if d < 2.0:
                count += 1
                pairs.append((i, j, round(d, 4)))
    return {"min_nonbonded_A": worst if worst != math.inf else None,
            "nonbonded_pairs_lt_2A": count, "close_pairs": pairs}


def angle(a, b, c) -> float:
    v1 = geom._sub(a, b)
    v2 = geom._sub(c, b)
    n1, n2 = geom._norm(v1), geom._norm(v2)
    if n1 < 1e-12 or n2 < 1e-12:
        return float("nan")
    cosine = max(-1.0, min(1.0, sum(x * y for x, y in zip(v1, v2)) / (n1 * n2)))
    return math.degrees(math.acos(cosine))


def verify_geometry(evidence_path: Path, geometry: Path, cutoff: float,
                    force_qc: Path) -> dict:
    """Re-validate the evidence and the single-frame geometry, then return them."""
    problems = []
    verdict = geo.validate_evidence(evidence_path, expected_cutoff=cutoff)
    if not verdict["ok"]:
        raise SystemExit("geometry evidence rejected: " + "; ".join(verdict["reasons"]))
    ev = verdict["evidence"]
    single = geo.read_single_frame(geometry)
    if single["problems"]:
        raise SystemExit("geometry rejected: " + "; ".join(single["problems"]))
    if single["n_frames"] != 1:
        problems.append(f"GEOMETRY_FRAMES={single['n_frames']}")
    if sha(geometry) != (ev.get("final_xyz") or {}).get("sha256"):
        problems.append("GEOMETRY_SHA_DIFFERS_FROM_EVIDENCE")
    if geo.coord_digest(single["atoms"]) != (ev.get("final_xyz") or {}).get("coord_sha256"):
        problems.append("GEOMETRY_COORDS_DIFFER_FROM_EVIDENCE")
    traj_path = ROOT / (ev.get("trajectory") or {}).get("path", "")
    if not traj_path.exists():
        problems.append("TRAJECTORY_MISSING")
    else:
        traj = geo.read_trajectory(traj_path)
        if not traj["frames"]:
            problems.append("TRAJECTORY_HAS_NO_FRAMES")
        else:
            delta = geo.max_coord_delta(traj["frames"][-1]["atoms"], single["atoms"])
            if delta is None or delta > geo.FINAL_XYZ_TOLERANCE_A:
                problems.append(f"GEOMETRY_NOT_LAST_FRAME:{delta}")
    evidence_cutoff = (ev.get("method") or {}).get("cutoff_Ry")
    if evidence_cutoff is None:
        problems.append("GEOMETRY_CUTOFF_MISSING")
    elif float(evidence_cutoff) != float(cutoff):
        problems.append(f"GEOMETRY_CUTOFF={evidence_cutoff}!={cutoff}")
    qc = fc24.validate_cutoff_qc(force_qc, expected_cutoff=cutoff)
    if not qc["ok"]:
        problems.append("FORCE_QC_NOT_BOUND:" + ",".join(qc["reasons"]))
    if len(single["atoms"]) != geo.UPA_ATOMS:
        problems.append(f"ATOM_COUNT={len(single['atoms'])}")
    ref = geo.reference_atoms()
    if [a[0] for a in single["atoms"]] != [a[0] for a in ref]:
        problems.append("ELEMENT_ORDER_DIFFERS")
    if problems:
        raise SystemExit("C16 geometry rejected: " + "; ".join(dict.fromkeys(problems)))
    return {"evidence": ev, "atoms": single["atoms"],
            "evidence_sha256": verdict["evidence_sha256"],
            "geometry_sha256": single["sha256"],
            "coord_sha256": geo.coord_digest(single["atoms"]),
            "cutoff_Ry": float(evidence_cutoff),
            "force_qc_sha256": qc["evidence_sha256"],
            "trajectory_last_frame_index": (ev.get("trajectory") or {}).get(
                "last_frame_index")}


def verify_topology() -> dict:
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    neutral = audit["states"]["neutral"]
    checks = {}
    for key, filename in (("mol2_sha256", "UPA_neutral_gaff2.mol2"),
                          ("frcmod_sha256", "UPA_neutral_gaff2.frcmod"),
                          ("topology_sha256", "UPA_neutral.prmtop")):
        actual = sha(FF / filename)
        checks[key] = {"expected": neutral[key], "actual": actual,
                       "match": neutral[key] == actual}
        if neutral[key] != actual:
            raise SystemExit(f"topology source changed: {filename}")
        if key == "mol2_sha256" and actual != EXPECTED["mol2"]:
            raise SystemExit("mol2 SHA differs from the Phase 22 audit constant")
    row = None
    with AUDIT_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["state"] == "neutral" and r["role"] == "C16":
                row = r
    if row is None:
        raise SystemExit("C16 row missing from the Phase 22 improper table")
    quartet = [int(x) for x in row["parameter_ordered_atom_indices"].split("/")]
    if quartet != QUARTET:
        raise SystemExit(f"C16 parameter order changed: {quartet}")
    if row["scan_feasibility"] != "RIGID_FRAGMENT_ROTATION":
        raise SystemExit(f"C16 is not rigidly scannable: {row['scan_feasibility']}")
    return {"row": row, "quartet": quartet, "audit_sha256": sha(AUDIT_JSON),
            "table_sha256": sha(AUDIT_CSV), "checks": checks}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--geometry", required=True, help="single-frame final XYZ")
    ap.add_argument("--geometry-evidence", required=True)
    ap.add_argument("--cutoff", type=float, required=True)
    ap.add_argument("--force-qc", default=str(FORCE_QC_DEFAULT.relative_to(ROOT)))
    ap.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))
    ap.add_argument("--extended", action="store_true")
    args = ap.parse_args(argv)

    if args.cutoff not in (300.0, 350.0, 400.0):
        raise SystemExit(f"cutoff {args.cutoff} is not an allowed candidate")
    qc = fc24.validate_cutoff_qc(ROOT / args.force_qc, expected_cutoff=args.cutoff)
    if not qc["ok"]:
        raise SystemExit("cutoff force QC rejected: " + "; ".join(qc["reasons"]))

    geometry = ROOT / args.geometry
    verified = verify_geometry(ROOT / args.geometry_evidence, geometry, args.cutoff,
                               ROOT / args.force_qc)
    if verified["cutoff_Ry"] != args.cutoff:
        raise SystemExit("evidence cutoff changed during validation")
    atoms = verified["atoms"]
    topology = verify_topology()
    quartet = topology["quartet"]
    _, bonds = topo.parse_mol2_graph(FF / "UPA_neutral_gaff2.mol2")

    points = [a[1:] for a in atoms]
    elements = [a[0] for a in atoms]
    n = len(atoms)
    adj = topo.adjacency(n, bonds)
    tvec = core.translation_to_center([(el, *p) for el, p in zip(elements, points)], 30.0)
    reference = core.shift([(el, *p) for el, p in zip(elements, points)], tvec)
    reference_nonbonded = nonbonded_stats(reference, adj, n)
    i, j, k, l = (q - 1 for q in quartet)
    start_torsion = geom.dihedral(points[i], points[j], points[k], points[l])
    ref_angles = {
        "C17-C16-H19": angle(points[j], points[k], points[l]),
        "C15-C16-H19": angle(points[i], points[k], points[l]),
        "C17-C16-C15": angle(points[j], points[k], points[i]),
    }
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    deviations = EXTENDED if args.extended else PRIMARY
    rows = []
    for dev in deviations:
        target = scan.target_torsion(float(dev), PLANAR)
        moved, meta = topo.set_improper_rigid(points, bonds, quartet, target)
        if sorted(meta["moving_atoms_1based"]) != MOVING_ATOMS:
            raise SystemExit(f"scan moved {meta['moving_atoms_1based']}, expected H19 only")
        moved = core.shift([(el, *p) for el, p in zip(elements, moved)], tvec)
        moved = [(el, round(x, 6), round(y, 6), round(z, 6)) for el, x, y, z in moved]
        # only the moving atom may differ; all ring heavy atoms stay bit-identical
        reference_rounded = [(el, round(x, 6), round(y, 6), round(z, 6))
                             for el, x, y, z in reference]
        changed = [idx + 1 for idx, (a, b) in enumerate(zip(reference_rounded, moved))
                   if a != b]
        if changed != MOVING_ATOMS:
            raise SystemExit(f"scan changed atoms {changed} instead of {MOVING_ATOMS}")
        printed_bond_delta = max(
            abs(math.dist(moved[a - 1][1:], moved[b - 1][1:])
                - math.dist(reference[a - 1][1:], reference[b - 1][1:]))
            for a, b in bonds)
        if printed_bond_delta > MAX_BOND_DELTA:
            raise SystemExit(f"bond length changed by {printed_bond_delta} A at {dev} deg")
        signed = scan.signed_deviation(meta["achieved_deg"], PLANAR)
        tag = scan.tag_for(float(dev))
        xyz_path = outdir / f"c16_{tag}.xyz"
        comment = (f"Phase24 C16 improper {quartet} requested={dev:g} "
                   f"achieved_torsion={meta['achieved_deg']:.6f} signed={signed:.6f} "
                   f"geometry_evidence={rel(ROOT / args.geometry_evidence)} "
                   f"frame={verified['trajectory_last_frame_index']}")
        write_xyz(xyz_path, moved, comment)
        header = (
            "# Phase 24 C16 improper scan on a single-frame converged geometry\n"
            f"# Improper: C15-C17-C16-H19 = atoms {quartet} (central C16, position 3)\n"
            "# GAFF2 pattern cc-cc-cd-ha, K=10.5 kcal/mol, phase=180 deg, pn=2\n"
            f"# Requested signed deviation {dev:g} deg; target torsion {target:.4f}; "
            f"achieved {meta['achieved_deg']:.4f}; signed {signed:.4f}\n"
            f"# Geometry: {rel(geometry)} (SHA-256 {verified['geometry_sha256']}; "
            f"coord digest {verified['coord_sha256']}; evidence "
            f"{rel(ROOT / args.geometry_evidence)} SHA-256 "
            f"{verified['evidence_sha256']})\n"
            f"# Moving atoms: {meta['moving_atoms_1based']} (terminal H19 only); "
            f"max bond-length change {meta['max_bond_length_delta_A']:.2e} A\n"
            f"# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF {args.cutoff:g} Ry, "
            "REL_CUTOFF 80 Ry, 30 A box, ANALYTIC, SMEAR OFF\n")
        text = core.render(project=f"phase24_c16_{tag}", atoms=moved, charge=0,
                           multiplicity=1, box=30.0, cutoff=args.cutoff,
                           rel_cutoff=80.0, basis_family="TZV2P", run_type="ENERGY",
                           psolver="ANALYTIC", header=header)
        inp = outdir / f"c16_{tag}.inp"
        core.write_input(inp, text)
        written = parse_input_coords(inp)
        max_delta = max(abs(a - b) for pa, pb in zip(written, moved)
                        for a, b in zip(pa[1:], pb[1:]))
        if max_delta > 1e-9:
            raise SystemExit(f"XYZ and CP2K coordinates differ by {max_delta} A")
        angles = {
            "C17-C16-H19": angle(moved[j][1:], moved[k][1:], moved[l][1:]),
            "C15-C16-H19": angle(moved[i][1:], moved[k][1:], moved[l][1:]),
            "C17-C16-C15": angle(moved[j][1:], moved[k][1:], moved[i][1:]),
        }
        nb = nonbonded_stats([(el, *p) for el, *p in moved], adj, n)
        clash = (nb["min_nonbonded_A"] is not None and nb["min_nonbonded_A"] < 1.5) or \
            nb["nonbonded_pairs_lt_2A"] > reference_nonbonded["nonbonded_pairs_lt_2A"]
        rows.append({
            "job_id": f"improper_C16_{tag}", "tag": tag,
            "requested_deviation_deg": dev, "planar_reference_deg": PLANAR,
            "start_torsion_deg": round(start_torsion, 6),
            "achieved_torsion_deg": round(meta["achieved_deg"], 6),
            "signed_deviation_deg": round(signed, 6),
            "quartet": "/".join(str(q) for q in quartet),
            "moving_atoms": ";".join(str(a) for a in meta["moving_atoms_1based"]),
            "changed_atoms": ";".join(str(a) for a in changed),
            "max_bond_length_delta_A": meta["max_bond_length_delta_A"],
            "max_bond_length_delta_printed_A": printed_bond_delta,
            "max_angle_change_deg": round(max(abs(angles[key] - ref_angles[key])
                                              for key in angles), 6),
            "min_nonbonded_A": nb["min_nonbonded_A"],
            "nonbonded_pairs_lt_2A": nb["nonbonded_pairs_lt_2A"],
            "reference_min_nonbonded_A": reference_nonbonded["min_nonbonded_A"],
            "clash": clash,
            "geometry": rel(geometry),
            "geometry_sha256": verified["geometry_sha256"],
            "geometry_coord_sha256": verified["coord_sha256"],
            "geometry_frame_index": verified["trajectory_last_frame_index"],
            "geometry_evidence": rel(ROOT / args.geometry_evidence),
            "geometry_evidence_sha256": verified["evidence_sha256"],
            "xyz": rel(xyz_path), "xyz_sha256": sha(xyz_path),
            "input": rel(inp), "input_sha256": sha(inp),
            "xyz_input_max_coord_delta_A": max_delta,
            "run_type": "ENERGY", "cutoff_Ry": args.cutoff, "charge": 0,
            "multiplicity": 1, "scan_mode": "RIGID_FRAGMENT_ROTATION",
            "status": "WAIT_HPC_SUBMISSION" if not clash else "HOLD_NONBONDED_CLASH",
            "note": "built on a converged single-frame geometry; not a QM result",
        })
    manifest = outdir / "c16_scan_manifest.json"
    csv_path = outdir / "c16_scan_manifest.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    payload = {
        "kind": "phase24_c16_scan_manifest", "phase": 24,
        "geometry": {"path": rel(geometry), "sha256": verified["geometry_sha256"],
                     "coord_sha256": verified["coord_sha256"],
                     "n_frames": 1,
                     "last_frame_index": verified["trajectory_last_frame_index"],
                     "evidence": rel(ROOT / args.geometry_evidence),
                     "evidence_sha256": verified["evidence_sha256"]},
        "cutoff_Ry": args.cutoff,
        "force_qc": {"path": rel(ROOT / args.force_qc),
                     "sha256": sha(ROOT / args.force_qc)},
        "topology": {"quartet": quartet, "audit_sha256": topology["audit_sha256"],
                     "table_sha256": topology["table_sha256"],
                     "checks": topology["checks"]},
        "moving_atoms": MOVING_ATOMS,
        "n_points": len(rows),
        "points": rows,
        "energy_curve": None,
        "status": ("INPUTS_READY_WAITING_FOR_HPC"
                   if all(r["status"] == "WAIT_HPC_SUBMISSION" for r in rows)
                   else "HOLD_NONBONDED_CLASH"),
        "note": ("No QM energy exists here. The fit and the QM/MM comparison are "
                 "produced only from real outputs."),
    }
    manifest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"status": payload["status"], "n_points": len(rows),
                      "max_bond_delta_A": max(r["max_bond_length_delta_A"] for r in rows),
                      "min_nonbonded_A": min(r["min_nonbonded_A"] for r in rows),
                      "clashes": sum(1 for r in rows if r["clash"]),
                      "outdir": rel(outdir)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
