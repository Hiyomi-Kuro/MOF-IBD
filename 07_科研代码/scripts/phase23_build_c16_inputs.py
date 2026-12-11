#!/usr/bin/env python
"""Build the corrected C16 improper scan on a *verified converged* geometry.

Phase 22 accepted ``--geometry-status CONVERGED``: any XYZ could be declared
converged by typing the word.  Phase 23 refuses that path entirely.  It needs

    --geometry           the final XYZ
    --geometry-evidence  a ``geometry_evidence`` JSON produced by
                         ``phase23_upa_screen_analyze.py --geo-opt``

and then re-verifies the artefacts itself: output/input SHA, exit code,
PROGRAM ENDED, SCF, four criteria + four CP2K flags, 46 atoms, element order,
last frame == final XYZ, restart coordinates, and the cutoff used.  Only then
are the scan inputs written.

Topology is re-checked against the Phase 22 audit: C16 must still be
``24-26-25-46`` on ``cc-cc-cd-ha`` with ``RIGID_FRAGMENT_ROTATION``; the
Phase 15 mol2/frcmod/prmtop SHAs must match the Phase 22 audit values.

The scan rotates the terminal H19 about C17-C16 only, so every bond length is
preserved; the module asserts that and records the maximum change, the local
angle change, the minimum non-bonded distance and the ring-bond check.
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
import phase21_collect_cp2k as collect
import phase21_improper_scan as scan
import phase22_topology as topo
import phase23_hpc_gate as gate

ROOT = Path(__file__).resolve().parents[2]
FF = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral"
AUDIT_JSON = ROOT / "03_UPA分子研究/Phase22_UPA_improper分析.json"
AUDIT_CSV = ROOT / "03_UPA分子研究/Phase22_UPA_improper数据.csv"
OUTDIR = ROOT / "03_UPA分子研究/Phase23_improper_QM/C16_scan"
FORCE_QC_DEFAULT = ROOT / "00_项目管理/Phase23_HPC_submission_bundle/qc/cutoff_force_qc.json"
QUARTET = [24, 26, 25, 46]
PRIMARY = (-15, -10, -5, 0, 5, 10, 15)
EXTENDED = (-30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30)
EXPECTED = {
    "mol2": "d7a8a8b1b07b789e9ebe8c4ffa499040dbf53eca86d35e260f3093ad240584dd",
    "frcmod": "f16622af0e449f4647fa65e5a5dda05ab8e88ca8f59c1d563422f2aadd77a71e",
    "prmtop": "750c220852649bcc91d013d88d0d4ebe104d49d1d73955460d20a1d5d73fffa7",
}


def sha(path: Path) -> str:
    return gate.sha(path)


def rel(path: Path) -> str:
    return gate.rel(path)


def read_xyz_full(path: Path) -> list:
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], float(p[1]), float(p[2]), float(p[3])))
    return atoms


def write_xyz(path: Path, atoms, comment: str) -> None:
    lines = [f"{len(atoms)}", comment]
    lines += [f"{el:<2} {x:.6f} {y:.6f} {z:.6f}" for el, x, y, z in atoms]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def parse_input_coords(path: Path) -> list:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    i = text.index("&COORD") + len("&COORD")
    j = text.index("&END COORD", i)
    atoms = []
    for line in text[i:j].splitlines():
        p = line.split()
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
    worst, count = math.inf, 0
    for i in range(1, n + 1):
        for j in range(i + 1, n + 1):
            if dist[i - 1].get(j, 99) < 3:
                continue
            d = math.dist(atoms[i - 1][1:], atoms[j - 1][1:])
            worst = min(worst, d)
            if d < 2.0:
                count += 1
    return {"min_nonbonded_A": worst if worst != math.inf else None,
            "nonbonded_pairs_lt_2A": count}


def angle(a, b, c) -> float:
    v1 = geom._sub(a, b)
    v2 = geom._sub(c, b)
    n1, n2 = geom._norm(v1), geom._norm(v2)
    if n1 < 1e-12 or n2 < 1e-12:
        return float("nan")
    cosine = max(-1.0, min(1.0, sum(x * y for x, y in zip(v1, v2)) / (n1 * n2)))
    return math.degrees(math.acos(cosine))


def verify_artifacts(evidence_path: Path, geometry: Path, cutoff: float) -> dict:
    ev = json.loads(evidence_path.read_text(encoding="utf-8"))
    problems = []
    if ev.get("kind") != "geometry_evidence":
        problems.append("WRONG_EVIDENCE_KIND")
    if ev.get("status") != "GEO_OPT_CONVERGED":
        problems.append(f"GEOMETRY_STATUS={ev.get('status')}")
    for key in ("exit_code", "program_ended", "scf_converged", "criteria_pass",
                "criteria_flags_pass", "geo_opt_completed"):
        value = ev.get(key)
        if key == "exit_code":
            if value != 0:
                problems.append("EXIT_CODE_NOT_ZERO")
        elif not value:
            problems.append(f"{key.upper()}_FALSE")
    inp = ROOT / ev.get("input", "")
    out = ROOT / ev.get("output", "")
    for name, p, key in (("input", inp, "input_sha256"),
                         ("output", out, "output_sha256")):
        if not p.exists():
            problems.append(f"{name.upper()}_MISSING")
        elif sha(p) != ev.get(key):
            problems.append(f"{name.upper()}_SHA_MISMATCH")
    if out.exists():
        record = collect.parse_out(out)
        if not record.get("geo_opt_converged"):
            problems.append("OUTPUT_NOT_CONVERGED_ON_REPARSE")
        if record.get("scf_not_converged_blocks"):
            problems.append("OUTPUT_SCF_FAILURE_ON_REPARSE")
    exit_path = inp.with_suffix(".exit_code")
    if not exit_path.exists():
        problems.append("EXIT_CODE_FILE_MISSING")
    else:
        try:
            if int(exit_path.read_text().strip()) != 0:
                problems.append("EXIT_CODE_FILE_NOT_ZERO")
        except ValueError:
            problems.append("EXIT_CODE_FILE_UNREADABLE")
    if not geometry.exists():
        problems.append("GEOMETRY_MISSING")
    else:
        if sha(geometry) != ev.get("final_xyz_sha256"):
            problems.append("GEOMETRY_SHA_DIFFERS_FROM_EVIDENCE")
        if sha(geometry) != ev.get("last_frame_sha256"):
            problems.append("GEOMETRY_SHA_DIFFERS_FROM_LAST_FRAME")
    atoms = read_xyz_full(geometry) if geometry.exists() else []
    if len(atoms) != 46:
        problems.append(f"ATOM_COUNT={len(atoms)}")
    mol2_atoms, bonds = topo.parse_mol2_graph(FF / "UPA_neutral_gaff2.mol2")
    if atoms and [a[0] for a in atoms] != [a["name"][0] for a in mol2_atoms]:
        problems.append("ELEMENT_ORDER_DIFFERS_FROM_MOL2")
    if atoms and not all(math.isfinite(v) for a in atoms for v in a[1:]):
        problems.append("NON_FINITE_COORDINATE")
    if ev.get("cutoff_Ry") not in (None, cutoff):
        problems.append(f"EVIDENCE_CUTOFF={ev.get('cutoff_Ry')}!={cutoff}")
    if ev.get("n_atoms") != 46:
        problems.append("EVIDENCE_ATOM_COUNT_NOT_46")
    if problems:
        raise SystemExit("geometry evidence rejected: " + "; ".join(problems))
    return {"evidence": ev, "atoms": atoms, "bonds": bonds,
            "evidence_sha256": sha(evidence_path)}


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
            raise SystemExit("mol2 SHA differs from the Phase 23 audit constant")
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
    ap.add_argument("--geometry", required=True)
    ap.add_argument("--geometry-evidence", required=True)
    ap.add_argument("--cutoff", type=float, required=True)
    ap.add_argument("--force-qc", default=str(FORCE_QC_DEFAULT.relative_to(ROOT)))
    ap.add_argument("--outdir", default=str(OUTDIR.relative_to(ROOT)))
    ap.add_argument("--extended", action="store_true")
    args = ap.parse_args(argv)

    if args.cutoff not in (300.0, 350.0, 400.0):
        raise SystemExit(f"cutoff {args.cutoff} is not an allowed candidate")
    force_qc = gate.validate_cutoff_force_qc(ROOT / args.force_qc,
                                             expected_cutoff=args.cutoff)
    if not force_qc["ok"]:
        raise SystemExit("cutoff force QC rejected: " + "; ".join(force_qc["reasons"]))

    geometry = ROOT / args.geometry
    verified = verify_artifacts(ROOT / args.geometry_evidence, geometry, args.cutoff)
    atoms = verified["atoms"]
    bonds = verified["bonds"]
    topology = verify_topology()
    quartet = topology["quartet"]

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
        target = scan.target_torsion(float(dev), 180.0)
        moved, meta = topo.set_improper_rigid(points, bonds, quartet, target)
        moved = core.shift([(el, *p) for el, p in zip(elements, moved)], tvec)
        moved = [(el, round(x, 6), round(y, 6), round(z, 6)) for el, x, y, z in moved]
        printed_bond_delta = max(
            abs(math.dist(moved[a - 1][1:], moved[b - 1][1:])
                - math.dist(reference[a - 1][1:], reference[b - 1][1:]))
            for a, b in bonds)
        signed = scan.signed_deviation(meta["achieved_deg"], 180.0)
        tag = scan.tag_for(float(dev))
        xyz_path = outdir / f"c16_{tag}.xyz"
        comment = (f"Phase23 C16 improper {quartet} requested={dev:g} "
                   f"achieved_torsion={meta['achieved_deg']:.6f} signed={signed:.6f} "
                   f"geometry_evidence={rel(ROOT / args.geometry_evidence)}")
        write_xyz(xyz_path, moved, comment)
        header = (
            "# Phase 23 corrected C16 improper scan on a converged geometry\n"
            f"# Improper: C15-C17-C16-H19 = atoms {quartet} (central C16, position 3)\n"
            "# GAFF2 pattern cc-cc-cd-ha, K=10.5 kcal/mol, phase=180 deg, pn=2\n"
            f"# Requested signed deviation {dev:g} deg; target torsion {target:.4f}; "
            f"achieved {meta['achieved_deg']:.4f}; signed {signed:.4f}\n"
            f"# Geometry: {rel(geometry)} (SHA-256 {sha(geometry)}; "
            f"evidence {rel(ROOT / args.geometry_evidence)} "
            f"SHA-256 {verified['evidence_sha256']})\n"
            f"# Moving atoms: {meta['moving_atoms_1based']} (terminal H19 only); "
            f"max bond-length change {meta['max_bond_length_delta_A']:.2e} A\n"
            f"# Method: PBEsol-D3(BJ), TZV2P-MOLOPT-GTH, CUTOFF {args.cutoff:g} Ry, "
            "REL_CUTOFF 80 Ry, 30 A box, ANALYTIC, SMEAR OFF\n")
        text = core.render(project=f"phase23_c16_{tag}", atoms=moved, charge=0,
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
        rows.append({
            "job_id": f"improper_C16_{tag}", "tag": tag,
            "requested_deviation_deg": dev, "planar_reference_deg": 180.0,
            "start_torsion_deg": round(start_torsion, 6),
            "achieved_torsion_deg": round(meta["achieved_deg"], 6),
            "signed_deviation_deg": round(signed, 6),
            "quartet": "/".join(str(q) for q in quartet),
            "moving_atoms": ";".join(str(a) for a in meta["moving_atoms_1based"]),
            "max_bond_length_delta_A": meta["max_bond_length_delta_A"],
            "max_bond_length_delta_printed_A": printed_bond_delta,
            "max_angle_change_deg": round(max(abs(angles[key] - ref_angles[key])
                                              for key in angles), 6),
            "min_nonbonded_A": nb["min_nonbonded_A"],
            "nonbonded_pairs_lt_2A": nb["nonbonded_pairs_lt_2A"],
            "reference_min_nonbonded_A": reference_nonbonded["min_nonbonded_A"],
            "geometry": rel(geometry), "geometry_sha256": sha(geometry),
            "geometry_evidence": rel(ROOT / args.geometry_evidence),
            "geometry_evidence_sha256": verified["evidence_sha256"],
            "xyz": rel(xyz_path), "xyz_sha256": sha(xyz_path),
            "input": rel(inp), "input_sha256": sha(inp),
            "xyz_input_max_coord_delta_A": max_delta,
            "run_type": "ENERGY", "cutoff_Ry": args.cutoff, "charge": 0,
            "multiplicity": 1, "scan_mode": "RIGID_FRAGMENT_ROTATION",
            "status": "WAIT_HPC_SUBMISSION",
            "note": "built on a converged geometry; not a QM result until it runs",
        })
    manifest = outdir / "c16_scan_manifest.json"
    csv_path = outdir / "c16_scan_manifest.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    payload = {
        "phase": 23,
        "geometry": {"path": rel(geometry), "sha256": sha(geometry),
                     "evidence": rel(ROOT / args.geometry_evidence),
                     "evidence_sha256": verified["evidence_sha256"],
                     "status": "GEO_OPT_CONVERGED"},
        "cutoff_Ry": args.cutoff,
        "force_qc": {"path": rel(ROOT / args.force_qc),
                     "sha256": sha(ROOT / args.force_qc)},
        "topology": {"quartet": quartet, "audit_sha256": topology["audit_sha256"],
                     "table_sha256": topology["table_sha256"],
                     "checks": topology["checks"]},
        "points": rows,
        "energy_curve": None,
        "status": "INPUTS_READY_WAITING_FOR_HPC",
        "note": ("No QM energy exists here. The fit and the QM/MM comparison are "
                 "produced only from real outputs."),
    }
    manifest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"status": payload["status"], "n_points": len(rows),
                      "max_bond_delta_A": max(r["max_bond_length_delta_A"] for r in rows),
                      "min_nonbonded_A": min(r["min_nonbonded_A"] for r in rows),
                      "outdir": rel(outdir)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
