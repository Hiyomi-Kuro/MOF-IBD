#!/usr/bin/env python
"""Phase 16 independent audit of the T1 Zr6 cluster methyl-H geometry.

Motivation
----------
The Phase 15 cap-correction script (`phase15_t1_cap_correction.py`) selected the
methyl torsion with

    score = (nclash, min_o, min_h)
    if best is None or score < best[0]:

i.e. among orientations with equal clash counts it kept the one with the
*smallest* minimum H...O / H...H distance.  That is the opposite of the stated
goal.  It also scored only H...O, H...C and H...H contacts (never H...Zr) and
did not exclude 1-2/1-3 contacts explicitly.

This script is an independent re-implementation.  It:

  * keeps the Phase 14 T1 heavy-atom coordinates fixed;
  * rebuilds all 18 acetate-methyl H at 109.47 deg / C-H 1.09 A;
  * scans all 24 torsions (0-115 deg, 5 deg step) for each of the 6 methyls;
  * scores by (number of severe non-bonded clashes, then *maximise* the minimum
    normalised non-bonded clearance);
  * includes H...O, H...C, H...H, H...Zr and other contacts, excluding 1-2/1-3;
  * reports every scan row, the worst contact of every candidate, per-atom
    displacements v1->v2, v1->v3, v2->v3 and the H-C-C / H-C-H / C-H geometry.

Outputs go to `04_MOF_MCOF/Phase16_T1_review_packet/`.

Nothing here is an approval: the model stays STRUCTURE_CHEMISTRY_REVIEW_PENDING.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC_V1 = ROOT / "04_MOF_MCOF" / "Phase14_Zr6_DFT" / "T1_cluster.xyz"
SRC_V2 = ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet" / "T1_v2_candidate.xyz"
OUT = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet"

# Covalent cutoffs used ONLY to recover connectivity (A).  Values follow the
# Phase 14/15 build convention and standard single-bond length windows.
COVALENT = {tuple(sorted(k)): v for k, v in {
    ("Zr", "O"): 2.45, ("Zr", "Zr"): 3.90, ("Zr", "C"): 2.90, ("Zr", "H"): 2.60,
    ("C", "O"): 1.65, ("C", "C"): 1.75, ("C", "H"): 1.25, ("O", "H"): 1.15,
    ("H", "H"): 1.10, ("C", "N"): 1.70, ("N", "O"): 1.60, ("N", "H"): 1.20,
    ("F", "C"): 1.60, ("F", "H"): 1.20,
}.items()}

# van der Waals radii (A).  H/C/O: Bondi 1964; N/F: Bondi/Alvarez; Zr: Alvarez
# 2008 transition-metal value.  Only used for a normalised overlap ratio.
VDW = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zr": 1.75}

# Legacy raw-distance flags (Phase 15 convention), kept for comparability.
LEGACY = {tuple(sorted(k)): v for k, v in {
          ("H", "O"): 2.20, ("H", "C"): 2.40, ("H", "H"): 1.90, ("H", "Zr"): 2.60,
          ("H", "N"): 2.30, ("H", "F"): 2.30,
}.items()}

SEVERE_RATIO = 0.75   # d < 0.75 * (r_i + r_j) -> severe overlap
MODERATE_RATIO = 0.85
# A short H...O/N contact is not a steric clash if it is a real H-bond.
HBOND_MAX_H_A = 2.60
HBOND_MIN_ANGLE = 120.0


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": np.array([float(p[1]), float(p[2]), float(p[3])], dtype=float)})
    return atoms, lines[1] if len(lines) > 1 else ""


def key_pair(a: str, b: str):
    return tuple(sorted((a, b)))


def cutoff(a: str, b: str):
    return COVALENT.get(key_pair(a, b))


def connectivity(atoms):
    nbr = [set() for _ in atoms]
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            c = cutoff(atoms[i]["element"], atoms[j]["element"])
            if c is None:
                continue
            if np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]) <= c:
                nbr[i].add(j)
                nbr[j].add(i)
    return nbr


def positions(atoms):
    return np.array([a["xyz"] for a in atoms], dtype=float)


def find_methyls(atoms, nbr):
    methyls = []
    for i, a in enumerate(atoms):
        if a["element"] != "C":
            continue
        hs = sorted(k for k in nbr[i] if atoms[k]["element"] == "H")
        cs = sorted(k for k in nbr[i] if atoms[k]["element"] == "C")
        if len(hs) == 3 and len(cs) == 1:
            methyls.append((i, cs[0], hs))
    return methyls


def tetrahedral_h(center, axis_ref, phi_deg, bond=1.09, theta_deg=109.47):
    """Place three H on a tetrahedron around `center`, H-C-C = theta."""
    u = axis_ref - center
    u = u / np.linalg.norm(u)
    # arbitrary perpendicular
    trial = np.array([1.0, 0.0, 0.0])
    if abs(np.dot(trial, u)) > 0.9:
        trial = np.array([0.0, 1.0, 0.0])
    e1 = trial - np.dot(trial, u) * u
    e1 = e1 / np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    e2 = e2 / np.linalg.norm(e2)
    th = math.radians(theta_deg)
    out = []
    for k in range(3):
        ph = math.radians(phi_deg + k * 120.0)
        d = math.cos(th) * u + math.sin(th) * (math.cos(ph) * e1 + math.sin(ph) * e2)
        out.append(center + bond * d)
    return out


def hbond_like(atoms, hidx, aidx):
    """True if H...O/N is plausibly a hydrogen bond, not a steric clash."""
    if atoms[hidx]["element"] != "H":
        return False
    acc = atoms[aidx]["element"]
    if acc not in ("O", "N"):
        return False
    # find the heavy atom bonded to H
    donors = [k for k in range(len(atoms))
              if k != hidx and atoms[k]["element"] in ("O", "N")
              and np.linalg.norm(atoms[k]["xyz"] - atoms[hidx]["xyz"]) <= 1.15]
    if not donors:
        return False
    d = donors[0]
    v1 = atoms[d]["xyz"] - atoms[hidx]["xyz"]
    v2 = atoms[aidx]["xyz"] - atoms[hidx]["xyz"]
    cosang = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    ang = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))
    dist = np.linalg.norm(atoms[hidx]["xyz"] - atoms[aidx]["xyz"])
    return ang >= HBOND_MIN_ANGLE and dist <= HBOND_MAX_H_A


def assess_candidate(atoms, new_h, methyl_c, exclusion):
    """Return contact metrics for a candidate methyl-H set."""
    worst = None  # (ratio, dist, pair)
    min_raw = {}
    n_severe = n_moderate = n_legacy = 0
    severe_pairs = []
    for hidx, pos in new_h:
        for k, b in enumerate(atoms):
            if k in exclusion:
                continue
            d = float(np.linalg.norm(pos - b["xyz"]))
            pair = key_pair("H", b["element"])
            rs = VDW["H"] + VDW[b["element"]]
            ratio = d / rs
            is_hb = hbond_like(atoms, hidx, k) if b["element"] in ("O", "N") else False
            leg = LEGACY.get(pair)
            if leg is not None and d < leg:
                n_legacy += 1
            if ratio < SEVERE_RATIO and not is_hb:
                n_severe += 1
                severe_pairs.append((hidx, k, atoms[k]["element"], round(d, 3), round(ratio, 3)))
            if ratio < MODERATE_RATIO and not is_hb:
                n_moderate += 1
            if worst is None or ratio < worst[0]:
                worst = (ratio, d, hidx, k, b["element"], is_hb)
            el = b["element"]
            if el not in min_raw or d < min_raw[el]:
                min_raw[el] = d
    return {
        "n_severe": n_severe,
        "n_moderate": n_moderate,
        "n_legacy_flags": n_legacy,
        "min_ratio": round(worst[0], 4),
        "worst_pair": {"h_atom": worst[2], "partner_atom": worst[3],
                       "partner_element": worst[4], "distance_A": round(worst[1], 4),
                       "ratio": round(worst[0], 4), "hbond_like": worst[5]},
        "min_raw_by_element": {k: round(v, 4) for k, v in sorted(min_raw.items())},
        "severe_pairs": severe_pairs,
    }


def angle(a, b, c):
    v1 = a - b
    v2 = c - b
    cosang = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    return math.degrees(math.acos(max(-1.0, min(1.0, cosang))))


def methyl_geometry(atoms, methyl_c, carboxyl_c, hs):
    hcc = [round(angle(atoms[h]["xyz"], atoms[methyl_c]["xyz"], atoms[carboxyl_c]["xyz"]), 2) for h in hs]
    hch = [round(angle(atoms[hs[i]]["xyz"], atoms[methyl_c]["xyz"], atoms[hs[j]]["xyz"]), 2)
           for i in range(3) for j in range(i + 1, 3)]
    ch = [round(float(np.linalg.norm(atoms[h]["xyz"] - atoms[methyl_c]["xyz"])), 3) for h in hs]
    h_to_carboxyl_c = [round(float(np.linalg.norm(atoms[h]["xyz"] - atoms[carboxyl_c]["xyz"])), 3) for h in hs]
    return {"H_C_C_deg": hcc, "H_C_H_deg": hch, "C_H_A": ch, "H_carboxyl_C_A": h_to_carboxyl_c}


def nonbonded_cluster_audit(atoms, nbr):
    """Audit every 1-4+ pair in the whole cluster for severe overlap."""
    rows = []
    n_severe = 0
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            if j in nbr[i]:
                continue
            if any(k in nbr[j] for k in nbr[i]):  # 1-3
                continue
            d = float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]))
            rs = VDW.get(atoms[i]["element"], 1.7) + VDW.get(atoms[j]["element"], 1.7)
            ratio = d / rs
            is_hb = False
            if atoms[i]["element"] == "H":
                is_hb = hbond_like(atoms, i, j)
            elif atoms[j]["element"] == "H":
                is_hb = hbond_like(atoms, j, i)
            if ratio < MODERATE_RATIO:
                row = {"atom_i": i, "elem_i": atoms[i]["element"],
                       "atom_j": j, "elem_j": atoms[j]["element"],
                       "distance_A": round(d, 4), "vdw_sum_A": round(rs, 3),
                       "ratio": round(ratio, 4), "hbond_like": is_hb,
                       "severe": bool(ratio < SEVERE_RATIO and not is_hb)}
                rows.append(row)
                if row["severe"]:
                    n_severe += 1
    rows.sort(key=lambda r: r["ratio"])
    return rows, n_severe


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    atoms_v1, _ = read_xyz(SRC_V1)
    atoms_v2, _ = read_xyz(SRC_V2)
    if len(atoms_v1) != 84 or len(atoms_v2) != 84:
        raise RuntimeError("T1 must have 84 atoms")
    if [a["element"] for a in atoms_v1] != [a["element"] for a in atoms_v2]:
        raise RuntimeError("v1/v2 element order mismatch")

    nbr = connectivity(atoms_v1)
    methyls = find_methyls(atoms_v1, nbr)
    if len(methyls) != 6:
        raise RuntimeError(f"expected 6 acetate methyls, found {len(methyls)}")

    # rebuild coordinates on a copy of v1 (heavy atoms fixed)
    coords_v3 = np.array([a["xyz"] for a in atoms_v1], dtype=float)
    scan_rows = []
    chosen = []
    for m, c, hs in methyls:
        o_list = sorted(k for k in nbr[c] if atoms_v1[k]["element"] == "O")
        exclusion = {m, c, *o_list, *hs}
        best = None
        for deg in range(0, 120, 5):
            new = tetrahedral_h(coords_v3[m], coords_v3[c], deg)
            cand = [(hs[0], new[0]), (hs[1], new[1]), (hs[2], new[2])]
            metrics = assess_candidate(atoms_v1, cand, m, exclusion)
            score = (metrics["n_severe"], -metrics["min_ratio"],
                     -min(metrics["min_raw_by_element"].values()))
            row = {"methyl_C": m, "carboxyl_C": c, "phi_deg": deg,
                   "n_severe": metrics["n_severe"], "n_moderate": metrics["n_moderate"],
                   "n_legacy_flags": metrics["n_legacy_flags"],
                   "min_ratio": metrics["min_ratio"],
                   "min_H_O_A": metrics["min_raw_by_element"].get("O"),
                   "min_H_C_A": metrics["min_raw_by_element"].get("C"),
                   "min_H_H_A": metrics["min_raw_by_element"].get("H"),
                   "min_H_Zr_A": metrics["min_raw_by_element"].get("Zr"),
                   "worst_partner_atom": metrics["worst_pair"]["partner_atom"],
                   "worst_partner_element": metrics["worst_pair"]["partner_element"],
                   "worst_distance_A": metrics["worst_pair"]["distance_A"],
                   "worst_ratio": metrics["worst_pair"]["ratio"],
                   "worst_hbond_like": metrics["worst_pair"]["hbond_like"],
                   "severe_pairs": metrics["severe_pairs"]}
            scan_rows.append(row)
            if best is None or score < best[0]:
                best = (score, deg, cand, metrics)
        _, best_deg, best_h, best_metrics = best
        for hidx, pos in best_h:
            coords_v3[hidx] = pos
        chosen.append({"methyl_C": m, "carboxyl_C": c, "chosen_phi_deg": best_deg,
                       "H_indices": hs, "min_ratio": best_metrics["min_ratio"],
                       "n_severe": best_metrics["n_severe"],
                       "min_H_O_A": best_metrics["min_raw_by_element"].get("O"),
                       "min_H_C_A": best_metrics["min_raw_by_element"].get("C"),
                       "min_H_H_A": best_metrics["min_raw_by_element"].get("H"),
                       "min_H_Zr_A": best_metrics["min_raw_by_element"].get("Zr")})

    # build v3 atom list
    atoms_v3 = []
    for a, xyz in zip(atoms_v1, coords_v3):
        atoms_v3.append({"index": a["index"], "element": a["element"], "xyz": xyz})

    def write_xyz(path, atoms, comment):
        lines = [str(len(atoms)), comment]
        for a in atoms:
            x, y, z = a["xyz"]
            lines.append(f"{a['element']:<2} {x:14.6f} {y:14.6f} {z:14.6f}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_xyz(OUT / "T1_v3_candidate.xyz", atoms_v3,
              "Phase16 T1 v3 candidate: v1 heavy atoms unchanged; methyl H rebuilt at 109.47 deg with corrected clearance-maximising torsion (CANDIDATE, STRUCTURE_CHEMISTRY_REVIEW_PENDING)")

    # geometry QC for v1, v2, v3
    def qc(atoms):
        out = {}
        for m, c, hs in methyls:
            out[m] = methyl_geometry(atoms, m, c, hs)
        return out

    qc_v1, qc_v2, qc_v3 = qc(atoms_v1), qc(atoms_v2), qc(atoms_v3)

    # displacements
    def disp(a, b):
        rows = []
        for i, (x, y) in enumerate(zip(a, b)):
            rows.append({"atom": i, "element": atoms_v1[i]["element"],
                         "dx": round(float(y[0] - x[0]), 6),
                         "dy": round(float(y[1] - x[1]), 6),
                         "dz": round(float(y[2] - x[2]), 6),
                         "displacement_A": round(float(np.linalg.norm(y - x)), 6)})
        return rows

    disp_v1v2 = disp([a["xyz"] for a in atoms_v1], [a["xyz"] for a in atoms_v2])
    disp_v1v3 = disp([a["xyz"] for a in atoms_v1], coords_v3)
    disp_v2v3 = disp([a["xyz"] for a in atoms_v2], coords_v3)

    # compare v2 chosen torsion (from Phase 15 JSON) with v3
    v2_json = json.loads((ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet" /
                          "T1_v2_cap_correction.json").read_text(encoding="utf-8"))
    v2_phi = {c["methyl_C"]: c["chosen_phi_deg"] for c in v2_json["methyl_corrections"]}
    v2_scan = {}
    for r in v2_json["methyl_torsion_scan"]:
        v2_scan.setdefault(r["methyl_C"], {})[r["phi_deg"]] = r
    compare = []
    for ch in chosen:
        m = ch["methyl_C"]
        phi = ch["chosen_phi_deg"]
        old = v2_scan[m][v2_phi[m]]
        new = next(r for r in scan_rows if r["methyl_C"] == m and r["phi_deg"] == phi)
        compare.append({
            "methyl_C": m, "v2_phi_deg": v2_phi[m], "v3_phi_deg": phi,
            "phi_changed": bool(v2_phi[m] != phi),
            "v2_min_H_O_A": old["min_H_O_A"], "v3_min_H_O_A": new["min_H_O_A"],
            "delta_min_H_O_A": round(new["min_H_O_A"] - old["min_H_O_A"], 4),
            "v2_min_H_H_A": old["min_H_H_A"], "v3_min_H_H_A": new["min_H_H_A"],
            "v2_min_H_C_A": old["min_H_C_A"], "v3_min_H_C_A": new["min_H_C_A"],
            "v2_min_H_Zr_A": old.get("min_H_Zr_A"), "v3_min_H_Zr_A": new["min_H_Zr_A"],
        })

    # whole-cluster non-bonded audit
    contacts_v2, nsev_v2 = nonbonded_cluster_audit(atoms_v2, nbr)
    contacts_v3, nsev_v3 = nonbonded_cluster_audit(atoms_v3, nbr)

    # write scan CSV
    with open(OUT / "T1_methyl_scan_phase16.csv", "w", newline="", encoding="utf-8-sig") as f:
        fieldnames = ["methyl_C", "carboxyl_C", "phi_deg", "n_severe", "n_moderate",
                      "n_legacy_flags", "min_ratio", "min_H_O_A", "min_H_C_A",
                      "min_H_H_A", "min_H_Zr_A", "worst_partner_atom",
                      "worst_partner_element", "worst_distance_A", "worst_ratio",
                      "worst_hbond_like", "severe_pairs"]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in scan_rows:
            w.writerow(r)
    with open(OUT / "T1_v2_v3_methyl_comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(compare[0].keys()))
        w.writeheader()
        w.writerows(compare)
    with open(OUT / "T1_nonbonded_contacts_phase16.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["model", "atom_i", "elem_i", "atom_j", "elem_j", "distance_A",
                    "vdw_sum_A", "ratio", "hbond_like", "severe"])
        for tag, rows in (("v2", contacts_v2), ("v3", contacts_v3)):
            for r in rows:
                w.writerow([tag, r["atom_i"], r["elem_i"], r["atom_j"], r["elem_j"],
                            r["distance_A"], r["vdw_sum_A"], r["ratio"],
                            r["hbond_like"], r["severe"]])
    with open(OUT / "T1_atom_displacements_phase16.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["comparison", "atom", "element", "dx", "dy", "dz", "displacement_A"])
        w.writeheader()
        for tag, rows in (("v1_to_v2", disp_v1v2), ("v1_to_v3", disp_v1v3), ("v2_to_v3", disp_v2v3)):
            for r in rows:
                r2 = dict(r)
                r2["comparison"] = tag
                w.writerow(r2)

    # summary
    def max_by(rows):
        return max(rows, key=lambda r: r["displacement_A"])

    summary = {
        "source_v1": {"path": "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz",
                      "sha256": hashlib.sha256(SRC_V1.read_bytes()).hexdigest()},
        "source_v2": {"path": "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz",
                      "sha256": hashlib.sha256(SRC_V2.read_bytes()).hexdigest()},
        "candidate_v3": {"path": "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz",
                         "sha256": hashlib.sha256((OUT / "T1_v3_candidate.xyz").read_bytes()).hexdigest()},
        "n_atoms": 84,
        "methyls": [{"methyl_C": m, "carboxyl_C": c, "H": hs} for m, c, hs in methyls],
        "phase15_algorithm_defect": {
            "location": "07_科研代码/scripts/phase15_t1_cap_correction.py lines 127-129",
            "old_score": "score = (nclash, min_o, min_h); keep if score < best[0]",
            "effect": "With nclash tied, keeps the SMALLEST min H...O / H...H, i.e. the least clear torsion.",
            "missing": ["H...Zr not scored", "no explicit 1-2/1-3 exclusion", "element thresholds ad hoc"],
        },
        "phase16_score": "minimise n_severe; then maximise min overlapping-normalised clearance d/(r_i+r_j)",
        "vdw_radii_A": VDW,
        "severe_ratio_threshold": SEVERE_RATIO,
        "moderate_ratio_threshold": MODERATE_RATIO,
        "chosen_v3": chosen,
        "v2_vs_v3": compare,
        "methyl_geometry_v1": qc_v1,
        "methyl_geometry_v2": qc_v2,
        "methyl_geometry_v3": qc_v3,
        "max_displacement_A": {
            "v1_to_v2": max_by(disp_v1v2)["displacement_A"],
            "v1_to_v3": max_by(disp_v1v3)["displacement_A"],
            "v2_to_v3": max_by(disp_v2v3)["displacement_A"],
        },
        "heavy_atom_max_displacement_A": {
            tag: max(r["displacement_A"] for r in rows if r["element"] != "H")
            for tag, rows in (("v1_to_v2", disp_v1v2), ("v1_to_v3", disp_v1v3), ("v2_to_v3", disp_v2v3))
        },
        "cluster_nonbonded_audit": {
            "v2": {"n_below_moderate": len(contacts_v2), "n_severe": nsev_v2,
                   "worst": contacts_v2[0] if contacts_v2 else None},
            "v3": {"n_below_moderate": len(contacts_v3), "n_severe": nsev_v3,
                   "worst": contacts_v3[0] if contacts_v3 else None},
        },
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "boundary": ("v3 is a candidate that fixes an objective-function defect in the Phase 15 "
                     "methyl-H torsion selection. Heavy atoms and Zr coordination are unchanged. "
                     "It has no DFT optimisation, no frequency, no BSSE and no human sign-off."),
    }
    (OUT / "T1_geometry_audit_phase16.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "chosen_v3": chosen,
        "v2_vs_v3": compare,
        "max_displacement_A": summary["max_displacement_A"],
        "heavy_atom_max_displacement_A": summary["heavy_atom_max_displacement_A"],
        "cluster_nonbonded_audit": summary["cluster_nonbonded_audit"],
        "v3_sha256": summary["candidate_v3"]["sha256"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
