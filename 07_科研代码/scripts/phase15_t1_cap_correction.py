#!/usr/bin/env python
"""Build a corrected T1 cap candidate (methyl H only) and document the defect.

The Phase 14 T1_cluster.xyz has six acetate methyl groups whose 18 H atoms were
generated with an inverted tetrahedral template (H-C-C ~54.7 deg, H-C-H ~90 deg,
H about 1.26 A from the carboxyl C).  This script leaves every heavy atom and
every Zr-O/C-O/formate coordinate untouched and only rebuilds the methyl H at a
proper tetrahedral angle (109.47 deg, C-H 1.09 A), scanning the methyl torsion
for the orientation with the fewest non-bonded contacts.

The result is a CANDIDATE, not an approved model.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "04_MOF_MCOF" / "Phase14_Zr6_DFT" / "T1_cluster.xyz"
OUT = ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet"

CUT = {tuple(sorted(k)): v for k, v in {
    ("Zr", "O"): 2.45, ("Zr", "Zr"): 3.90, ("C", "O"): 1.65,
    ("C", "C"): 1.75, ("C", "H"): 1.25, ("O", "H"): 1.15,
    ("H", "H"): 1.10, ("Zr", "C"): 2.90, ("Zr", "H"): 2.60,
}.items()}


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": [float(p[1]), float(p[2]), float(p[3])]})
    return atoms


def dist(a, b):
    return math.dist(a["xyz"], b["xyz"])


def neighbours(atoms, i):
    return [j for j in range(len(atoms))
            if j != i and tuple(sorted((atoms[i]["element"], atoms[j]["element"]))) in CUT
            and dist(atoms[i], atoms[j]) <= CUT[tuple(sorted((atoms[i]["element"], atoms[j]["element"])))]] 


def unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def main():
    atoms = read_xyz(SRC)
    src_sha = hashlib.sha256(SRC.read_bytes()).hexdigest()
    nbr = {i: neighbours(atoms, i) for i in range(len(atoms))}

    methyls = []
    for i, a in enumerate(atoms):
        if a["element"] != "C":
            continue
        hs = [k for k in nbr[i] if atoms[k]["element"] == "H"]
        cs = [k for k in nbr[i] if atoms[k]["element"] == "C"]
        if len(hs) == 3 and len(cs) == 1:
            methyls.append((i, cs[0], hs))
    if len(methyls) != 6:
        raise RuntimeError(f"expected 6 acetate methyls, found {len(methyls)}")

    corrected = {a["index"]: list(a["xyz"]) for a in atoms}
    scan_rows = []
    corrections = []

    for m, c, hs in methyls:
        o_list = [k for k in nbr[c] if atoms[k]["element"] == "O"]
        own = {m, c, *o_list, *hs}
        u = unit([atoms[c]["xyz"][t] - atoms[m]["xyz"][t] for t in range(3)])
        # reference perpendicular from the first carboxyl O
        ref = [atoms[o_list[0]]["xyz"][t] - atoms[c]["xyz"][t] for t in range(3)]
        e1 = unit([ref[t] - dot(ref, u) * u[t] for t in range(3)])
        e2 = unit(cross(u, e1))
        theta = math.radians(109.47)
        best = None
        for deg in range(0, 120, 5):
            phi = math.radians(deg)
            d = [math.cos(theta) * u[t] + math.sin(theta) * (math.cos(phi) * e1[t] + math.sin(phi) * e2[t])
                 for t in range(3)]
            new = []
            for k in range(3):
                phik = phi + k * 2.0 * math.pi / 3.0
                dk = [math.cos(theta) * u[t] + math.sin(theta) * (math.cos(phik) * e1[t] + math.sin(phik) * e2[t])
                      for t in range(3)]
                new.append([atoms[m]["xyz"][t] + 1.09 * dk[t] for t in range(3)])
            min_o = min_h = min_c = 99.0
            nclash = 0
            for pos in new:
                for k, b in enumerate(atoms):
                    if k in own:
                        continue
                    dd = math.dist(pos, b["xyz"])
                    if atoms[k]["element"] == "O":
                        min_o = min(min_o, dd)
                        if dd < 2.2:
                            nclash += 1
                    elif atoms[k]["element"] == "H":
                        min_h = min(min_h, dd)
                        if dd < 1.9:
                            nclash += 1
                    elif atoms[k]["element"] == "C":
                        min_c = min(min_c, dd)
                        if dd < 2.4:
                            nclash += 1
            scan_rows.append({"methyl_C": m, "carboxyl_C": c, "phi_deg": deg,
                              "min_H_O_A": round(min_o, 4), "min_H_H_A": round(min_h, 4),
                              "min_H_C_A": round(min_c, 4), "n_contacts_below_vdw_cut": nclash})
            score = (nclash, min_o, min_h)
            if best is None or score < best[0]:
                best = (score, deg, new)
        _, best_deg, best_h = best
        for h, pos in zip(hs, best_h):
            corrected[h] = pos
        corrections.append({"methyl_C": m, "carboxyl_C": c, "chosen_phi_deg": best_deg,
                             "H_indices": hs, "min_H_O_A": best[0][1] if False else min(
                                 r["min_H_O_A"] for r in scan_rows if r["methyl_C"] == m),
                             "best_n_contacts": best[0][0]})

    # write corrected XYZ
    out = OUT / "T1_v2_candidate.xyz"
    lines = [str(len(atoms)), "Phase15 T1 v2 candidate: v1 heavy atoms unchanged; acetate methyl H rebuilt at 109.47 deg (CANDIDATE, STRUCTURE_CHEMISTRY_REVIEW_PENDING)"]
    for a in atoms:
        x, y, z = corrected[a["index"]]
        lines.append(f"{a['element']:<2} {x:14.6f} {y:14.6f} {z:14.6f}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # validate geometry of v2
    def angle(i, j, k):
        a, b, c = corrected[i], corrected[j], corrected[k]
        v1 = [a[t] - b[t] for t in range(3)]
        v2 = [c[t] - b[t] for t in range(3)]
        co = sum(v1[t] * v2[t] for t in range(3)) / (math.dist(a, b) * math.dist(c, b))
        return math.degrees(math.acos(max(-1.0, min(1.0, co))))

    qc = []
    for m, c, hs in methyls:
        hcc = [angle(h, m, c) for h in hs]
        hch = [angle(hs[0], m, hs[1]), angle(hs[0], m, hs[2]), angle(hs[1], m, hs[2])]
        qc.append({"methyl_C": m, "H_C_C_deg": [round(x, 2) for x in hcc],
                   "H_C_H_deg": [round(x, 2) for x in hch],
                   "C_H_A": [round(math.dist(corrected[h], corrected[m]), 3) for h in hs],
                   "H_carboxyl_C_A": [round(math.dist(corrected[h], corrected[c]), 3) for h in hs]})

    # displacement v1 -> v2
    disp = [{"atom": a["index"], "element": a["element"],
             "displacement_A": round(math.dist(a["xyz"], corrected[a["index"]]), 4)}
            for a in atoms]
    heavy_disp = max(d["displacement_A"] for d in disp if d["element"] != "H")
    h_disp = max(d["displacement_A"] for d in disp if d["element"] == "H")

    summary = {
        "source_xyz": "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz",
        "source_xyz_sha256": src_sha,
        "candidate_xyz": "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz",
        "candidate_xyz_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        "heavy_atom_max_displacement_A": heavy_disp,
        "hydrogen_max_displacement_A": h_disp,
        "n_atoms": len(atoms),
        "methyl_corrections": corrections,
        "methyl_geometry_qc_v2": qc,
        "methyl_torsion_scan": scan_rows,
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "boundary": "v2 is a corrected candidate built only to remove the Phase 14 methyl-H template defect. It has no DFT optimisation, no frequency, no BSSE and no human sign-off.",
    }
    (OUT / "T1_v2_cap_correction.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("heavy_atom_max_displacement_A", "hydrogen_max_displacement_A",
                                             "methyl_geometry_qc_v2", "candidate_xyz_sha256")}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
