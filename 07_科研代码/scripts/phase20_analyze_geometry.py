#!/usr/bin/env python
"""Phase 20 geometry analysis for the bounded UPA pre-optimisation.

Reads two XYZ frames (start / final), the GAFF2 mol2 connectivity, and reports:

* maximum and RMS atomic displacement;
* every bond-length change above a threshold, plus out-of-range bonds;
* the amide improper (N1-N2-C5-O1) before/after;
* planarity (RMS distance from the best-fit plane) of the three rings;
* pyramidalisation of N9 (atom 18) and N17 (atom 21).

It makes no claim about whether the geometry is a minimum: a non-converged
optimisation is reported as such by the collector, not by this script.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import phase19_geometry as geom

ROOT = Path(__file__).resolve().parents[2]

R5 = [16, 17, 18, 19, 27]          # imidazole-type ring (contains N9 = atom 18)
R6 = [19, 20, 21, 22, 26, 27]      # fused six-membered ring (contains N17 = atom 21)
P5 = [3, 4, 5, 14, 15]             # pyrrolidine ring
AMIDE = [5, 8, 6, 7]               # N1, N2, C5, O1  (central C5)

COVALENT = {
    ("C", "C"): 1.60, ("C", "N"): 1.50, ("C", "O"): 1.45, ("C", "H"): 1.20,
    ("C", "F"): 1.50, ("N", "H"): 1.15, ("N", "N"): 1.50, ("O", "H"): 1.10,
}


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], (float(p[1]), float(p[2]), float(p[3]))))
    return atoms


def last_frame(path: Path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    frames, i = [], 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        try:
            n = int(lines[i].split()[0])
        except ValueError:
            i += 1
            continue
        atoms = []
        for line in lines[i + 2:i + 2 + n]:
            p = line.split()
            atoms.append((p[0], (float(p[1]), float(p[2]), float(p[3]))))
        frames.append(atoms)
        i += 2 + n
    return frames[-1]


def mol2_bonds(path: Path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = lines.index("@<TRIPOS>BOND") + 1
    bonds = []
    for line in lines[start:]:
        if line.startswith("@<TRIPOS>"):
            break
        p = line.split()
        if len(p) >= 4:
            bonds.append((int(p[1]) - 1, int(p[2]) - 1))
    return bonds


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def plane_rms(points):
    """RMS distance from the best-fit plane (via the smallest singular value)."""
    import numpy as np
    arr = np.array(points, dtype=float)
    centred = arr - arr.mean(axis=0)
    _, _, vh = np.linalg.svd(centred)
    normal = vh[-1]
    return float(abs(centred @ normal).mean()), float((centred @ normal).std())


def angle(a, b, c):
    """Angle a-b-c in degrees."""
    import numpy as np
    u = np.array(a, dtype=float) - np.array(b, dtype=float)
    v = np.array(c, dtype=float) - np.array(b, dtype=float)
    cos = float(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v)))
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def out_of_plane(point, ring_points):
    """Signed distance of ``point`` from the best-fit plane of ``ring_points``."""
    import numpy as np
    arr = np.array(ring_points, dtype=float)
    centred = arr - arr.mean(axis=0)
    _, _, vh = np.linalg.svd(centred)
    normal = vh[-1]
    return float(np.dot(np.array(point, dtype=float) - arr.mean(axis=0), normal))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", required=True)
    ap.add_argument("--final", required=True)
    ap.add_argument("--mol2", required=True)
    ap.add_argument("--json", required=True)
    ap.add_argument("--bond-threshold", type=float, default=0.02)
    args = ap.parse_args(argv)

    start = read_xyz(ROOT / args.start)
    final = last_frame(ROOT / args.final)
    if len(start) != len(final):
        raise SystemExit(f"atom count mismatch {len(start)} vs {len(final)}")
    for i, (a, b) in enumerate(zip(start, final), 1):
        if a[0] != b[0]:
            raise SystemExit(f"atom {i}: element {a[0]} vs {b[0]}")

    disp = [dist(a[1], b[1]) for a, b in zip(start, final)]
    bonds = mol2_bonds(ROOT / args.mol2)
    bond_rows = []
    flagged = []
    for i, j in bonds:
        d0 = dist(start[i][1], start[j][1])
        d1 = dist(final[i][1], final[j][1])
        key = tuple(sorted((start[i][0], start[j][0])))
        limit = COVALENT.get(key, 1.80)
        row = {"atoms": [i + 1, j + 1],
               "elements": [start[i][0], start[j][0]],
               "start_A": round(d0, 4), "final_A": round(d1, 4),
               "delta_A": round(d1 - d0, 4)}
        bond_rows.append(row)
        if abs(d1 - d0) >= args.bond_threshold or d1 > limit * 1.15 or d1 < 0.85:
            flagged.append(row)

    def ring_metrics(frame, ring):
        pts = [frame[i - 1][1] for i in ring]
        mean_abs, sd = plane_rms(pts)
        return {"ring_1based": ring, "mean_abs_dev_A": round(mean_abs, 5),
                "sd_A": round(sd, 5)}

    def improper(frame, quartet):
        pts = [frame[i - 1][1] for i in quartet]
        ang = geom.dihedral(*pts)
        return {"atoms_1based": quartet, "dihedral_deg": round(ang, 4),
                "deviation_from_180_deg": round(geom.improper_deviation(ang), 4)}

    rec = {
        "start": args.start,
        "final": args.final,
        "mol2": args.mol2,
        "n_atoms": len(start),
        "max_displacement_A": round(max(disp), 5),
        "rms_displacement_A": round(math.sqrt(sum(d * d for d in disp) / len(disp)), 5),
        "mean_displacement_A": round(sum(disp) / len(disp), 5),
        "largest_displacements": sorted(
            [{"atom": i + 1, "element": start[i][0], "disp_A": round(disp[i], 5)}
             for i in range(len(disp))], key=lambda r: -r["disp_A"])[:8],
        "amide_improper": {"start": improper(start, AMIDE),
                           "final": improper(final, AMIDE)},
        "ring_planarity": {"R5_imidazole": ring_metrics(final, R5),
                           "R6_fused": ring_metrics(final, R6),
                           "P5_pyrrolidine": ring_metrics(final, P5)},
        "n9_atom18_local": {
            "ring": "R5_imidazole",
            "c_n_c_angle_deg": round(angle(final[16][1], final[17][1], final[18][1]), 3),
            "out_of_plane_A": round(out_of_plane(final[17][1],
                                                [final[i - 1][1] for i in R5]), 5),
            "neighbour_bonds_A": [round(dist(final[17][1], final[16][1]), 4),
                                  round(dist(final[17][1], final[18][1]), 4)],
        },
        "n17_atom21_local": {
            "ring": "R6_fused",
            "c_n_c_angle_deg": round(angle(final[19][1], final[20][1], final[21][1]), 3),
            "out_of_plane_A": round(out_of_plane(final[20][1],
                                                [final[i - 1][1] for i in R6]), 5),
            "neighbour_bonds_A": [round(dist(final[20][1], final[19][1]), 4),
                                  round(dist(final[20][1], final[21][1]), 4)],
        },
        "flagged_bonds": flagged,
        "n_bonds": len(bonds),
        "note": ("A non-converged optimisation keeps this geometry PREOPT_ONLY; "
                 "planarity and bond metrics describe the last saved frame only."),
    }
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rec, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
