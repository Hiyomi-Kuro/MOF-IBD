#!/usr/bin/env python
"""Phase 15 T1 Zr6 cluster chemistry-review packet builder.

Reads the frozen Phase 14 T1_cluster.xyz (84 atoms) and produces an
independent, auditable coordination / charge / bond-length / capping packet
plus a methyl-hydrogen orientation sensitivity scan.

It does NOT approve the cluster.  The status is intentionally left as
STRUCTURE_CHEMISTRY_REVIEW_PENDING; approval requires a human structural
chemist.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem

RDLogger.DisableLog("rdApp.*")

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "04_MOF_MCOF" / "Phase14_Zr6_DFT" / "T1_cluster.xyz"
OUT = ROOT / "04_MOF_MCOF" / "T1_chemistry_review_packet"
OUT.mkdir(parents=True, exist_ok=True)

CUT = {tuple(sorted(k)): v for k, v in {
    ("Zr", "O"): 2.45,
    ("Zr", "Zr"): 3.90,
    ("C", "O"): 1.65,
    ("C", "C"): 1.75,
    ("C", "H"): 1.25,
    ("O", "H"): 1.15,
    ("H", "H"): 1.10,
    ("Zr", "C"): 2.90,
    ("Zr", "H"): 2.60,
}.items()}


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": (float(p[1]), float(p[2]), float(p[3]))})
    if len(atoms) != n:
        raise RuntimeError("XYZ atom count mismatch")
    return atoms


def dist(a, b):
    return math.dist(a["xyz"], b["xyz"])


def bonded(e1, e2, d):
    key = tuple(sorted((e1, e2)))
    cut = CUT.get(key)
    return cut is not None and d <= cut


def neighbours(atoms, i):
    return [j for j in range(len(atoms)) if j != i and bonded(atoms[i]["element"], atoms[j]["element"], dist(atoms[i], atoms[j]))]


def build_bonds(atoms):
    bonds = []
    for i in range(len(atoms)):
        for j in neighbours(atoms, i):
            if j > i:
                bonds.append((i, j))
    return bonds


def classify(atoms, bonds):
    nbr = {i: set() for i in range(len(atoms))}
    for i, j in bonds:
        nbr[i].add(j)
        nbr[j].add(i)
    roles = {}
    for i, a in enumerate(atoms):
        el = a["element"]
        ns = nbr[i]
        nel = lambda e: sum(1 for k in ns if atoms[k]["element"] == e)
        if el == "Zr":
            roles[i] = "Zr_node"
        elif el == "O":
            if nel("Zr") == 3 and nel("H") == 1:
                roles[i] = "mu3_OH"
            elif nel("Zr") == 3:
                roles[i] = "mu3_O"
            elif nel("Zr") in (1, 2) and nel("C") == 1:
                roles[i] = "carboxylate_O"
            elif nel("H") == 1 and nel("Zr") == 0:
                roles[i] = "hydroxyl_or_water"
            else:
                roles[i] = "other_O"
        elif el == "C":
            if nel("O") == 2 and nel("H") == 1:
                roles[i] = "formate_C"
            elif nel("O") == 2 and nel("C") == 1:
                roles[i] = "acetate_carboxyl_C"
            elif nel("C") == 1 and nel("H") == 3:
                roles[i] = "acetate_methyl_C"
            else:
                roles[i] = "other_C"
        elif el == "H":
            heavy = [k for k in ns if atoms[k]["element"] != "H"]
            if len(heavy) == 1 and atoms[heavy[0]]["element"] == "C":
                roles[i] = "C_H"
            elif len(heavy) == 1 and atoms[heavy[0]]["element"] == "O":
                roles[i] = "O_H"
            elif len(heavy) == 1 and atoms[heavy[0]]["element"] == "Zr":
                roles[i] = "Zr_H"
            else:
                roles[i] = "H_other"
        else:
            roles[i] = "other"
    return roles, nbr


def rot_h_about_axis(h, origin, axis, theta):
    # Rodrigues rotation
    v = [h[k] - origin[k] for k in range(3)]
    c, s = math.cos(theta), math.sin(theta)
    ax, ay, az = axis
    dot = v[0] * ax + v[1] * ay + v[2] * az
    cross = [ay * v[2] - az * v[1], az * v[0] - ax * v[2], ax * v[1] - ay * v[0]]
    out = [v[k] * c + cross[k] * s + axis[k] * dot * (1 - c) for k in range(3)]
    return tuple(out[k] + origin[k] for k in range(3))


def main():
    atoms = read_xyz(SRC)
    import hashlib
    src_sha = hashlib.sha256(SRC.read_bytes()).hexdigest()
    bonds = build_bonds(atoms)
    roles, nbr = classify(atoms, bonds)

    counts = {}
    for r in roles.values():
        counts[r] = counts.get(r, 0) + 1

    # ---------- coordination table ----------
    coord_rows = []
    for i, a in enumerate(atoms):
        if a["element"] != "Zr":
            continue
        os = sorted([j for j in nbr[i] if atoms[j]["element"] == "O"], key=lambda j: dist(a, atoms[j]))
        coord_rows.append({
            "zr_index": i, "n_O": len(os),
            "zr_o_distances_A": ";".join(f"{dist(a, atoms[j]):.4f}" for j in os),
            "o_indices": ";".join(str(j) for j in os),
            "o_roles": ";".join(roles[j] for j in os),
            "mean_Zr_O_A": round(sum(dist(a, atoms[j]) for j in os) / len(os), 4),
        })

    # ---------- charge accounting ----------
    zirconium = counts.get("Zr_node", 0)
    mu3o = counts.get("mu3_O", 0)
    mu3oh = counts.get("mu3_OH", 0)
    formate = counts.get("formate_C", 0)
    acetate = counts.get("acetate_carboxyl_C", 0)
    formal = 4 * zirconium - 2 * mu3o - 1 * mu3oh - 1 * formate - 1 * acetate

    charge_rows = [
        {"fragment": "Zr(IV)", "count": zirconium, "unit_charge": 4, "subtotal": 4 * zirconium},
        {"fragment": "mu3-O(2-)", "count": mu3o, "unit_charge": -2, "subtotal": -2 * mu3o},
        {"fragment": "mu3-OH(-)", "count": mu3oh, "unit_charge": -1, "subtotal": -mu3oh},
        {"fragment": "formate HCOO(-)", "count": formate, "unit_charge": -1, "subtotal": -formate},
        {"fragment": "acetate CH3COO(-) cap", "count": acetate, "unit_charge": -1, "subtotal": -acetate},
        {"fragment": "TOTAL formal charge", "count": "", "unit_charge": "", "subtotal": formal},
    ]

    # ---------- bond length distributions ----------
    def collect(pairs):
        vals = []
        for i, j in bonds:
            e = tuple(sorted((atoms[i]["element"], atoms[j]["element"])))
            if e == tuple(sorted(pairs)):
                vals.append(dist(atoms[i], atoms[j]))
        return vals

    bond_stats = {}
    for label, pair in [("Zr-O", ("Zr", "O")), ("C-O", ("C", "O")),
                        ("C-C", ("C", "C")), ("C-H", ("C", "H")),
                        ("O-H", ("O", "H")), ("Zr-Zr", ("Zr", "Zr"))]:
        vals = collect(pair)
        bond_stats[label] = {
            "n": len(vals), "min": round(min(vals), 4) if vals else None,
            "max": round(max(vals), 4) if vals else None,
            "mean": round(sum(vals) / len(vals), 4) if vals else None,
            "values": [round(v, 4) for v in vals],
        }

    # ---------- Zr-Zr and Zr bridging ----------
    zr_idx = [i for i, a in enumerate(atoms) if a["element"] == "Zr"]
    zr_pairs = []
    for a_i in range(len(zr_idx)):
        for b_i in range(a_i + 1, len(zr_idx)):
            i, j = zr_idx[a_i], zr_idx[b_i]
            shared = sorted(nbr[i] & nbr[j])
            shared_o = [k for k in shared if atoms[k]["element"] == "O"]
            zr_pairs.append({"i": i, "j": j, "distance_A": round(dist(atoms[i], atoms[j]), 4),
                             "n_bridging_O": len(shared_o),
                             "bridging_O_roles": ";".join(roles[k] for k in shared_o)})

    # ---------- carboxylate coordination modes ----------
    mode_rows = []
    for i, a in enumerate(atoms):
        if roles[i] not in ("formate_C", "acetate_carboxyl_C"):
            continue
        os = [j for j in nbr[i] if atoms[j]["element"] == "O"]
        zr_contact = {j: [k for k in nbr[j] if atoms[k]["element"] == "Zr"] for j in os}
        modes = sorted({len(v) for v in zr_contact.values()})
        mode_rows.append({
            "c_index": i, "c_role": roles[i],
            "o_indices": ";".join(str(j) for j in os),
            "zr_counts_per_O": ";".join(str(len(zr_contact[j])) for j in os),
            "coordination_pattern": "|".join(f"{len(zr_contact[j])}" for j in os),
            "all_O_zr_total": sum(len(zr_contact[j]) for j in os),
        })

    # ---------- methyl / formate geometry QC ----------
    def angle(i, j, k):
        a, b, c = atoms[i]["xyz"], atoms[j]["xyz"], atoms[k]["xyz"]
        v1 = [a[t] - b[t] for t in range(3)]
        v2 = [c[t] - b[t] for t in range(3)]
        co = sum(v1[t] * v2[t] for t in range(3)) / (math.dist(a, b) * math.dist(c, b))
        return math.degrees(math.acos(max(-1.0, min(1.0, co))))

    geometry_qc = {"methyls": [], "formates": []}
    for i, a in enumerate(atoms):
        if roles[i] == "acetate_methyl_C":
            hs = [k for k in nbr[i] if atoms[k]["element"] == "H"]
            c_carb = [k for k in nbr[i] if atoms[k]["element"] == "C"]
            if len(hs) != 3 or len(c_carb) != 1:
                continue
            hcc = [angle(h, i, c_carb[0]) for h in hs]
            hch = [angle(hs[0], i, hs[1]), angle(hs[0], i, hs[2]), angle(hs[1], i, hs[2])]
            geometry_qc["methyls"].append({
                "methyl_C": i, "carboxyl_C": c_carb[0],
                "H_C_C_deg": [round(x, 2) for x in hcc],
                "H_C_H_deg": [round(x, 2) for x in hch],
                "max_dev_from_tetrahedral_deg": round(max(abs(x - 109.47) for x in hcc + hch), 2),
                "defect": bool(max(abs(x - 109.47) for x in hcc + hch) > 10.0),
            })
        elif roles[i] == "formate_C":
            hs = [k for k in nbr[i] if atoms[k]["element"] == "H"]
            os_ = [k for k in nbr[i] if atoms[k]["element"] == "O"]
            if len(hs) == 1 and len(os_) == 2:
                geometry_qc["formates"].append({
                    "formate_C": i, "O_C_H_deg": [round(angle(o, i, hs[0]), 2) for o in os_],
                    "O_C_O_deg": round(angle(os_[0], i, os_[1]), 2),
                })
    n_methyl_defect = sum(1 for m in geometry_qc["methyls"] if m["defect"])

    # ---------- methyl H orientation scan ----------
    methyl_scan = []
    for m, a in enumerate(atoms):
        if roles[m] != "acetate_methyl_C":
            continue
        heavy = [k for k in nbr[m] if atoms[k]["element"] == "C"]
        if len(heavy) != 1:
            continue
        c_carb = heavy[0]
        own_o = [k for k in nbr[c_carb] if atoms[k]["element"] == "O"]
        hs = [k for k in nbr[m] if atoms[k]["element"] == "H"]
        if len(hs) != 3:
            continue
        own = {m, c_carb, *own_o, *hs}
        axis = [c_carb_x - m_x for c_carb_x, m_x in zip(atoms[c_carb]["xyz"], a["xyz"])]
        norm = math.sqrt(sum(x * x for x in axis))
        axis = [x / norm for x in axis]
        best = None
        for deg in range(0, 120, 5):
            theta = math.radians(deg)
            new_h = {h: rot_h_about_axis(atoms[h]["xyz"], a["xyz"], axis, theta) for h in hs}
            # non-bonded contacts to atoms OUTSIDE this acetate fragment
            min_ho = min_hh = min_hc = 99.0
            n_clash = 0
            for h, pos in new_h.items():
                for k, b in enumerate(atoms):
                    if k in own:
                        continue
                    d = math.dist(pos, b["xyz"])
                    el = atoms[k]["element"]
                    if el == "O":
                        min_ho = min(min_ho, d)
                        if d < 2.2:
                            n_clash += 1
                    elif el == "H":
                        min_hh = min(min_hh, d)
                        if d < 1.9:
                            n_clash += 1
                    elif el == "C":
                        min_hc = min(min_hc, d)
                        if d < 2.4:
                            n_clash += 1
            row = {"methyl_C": m, "carboxyl_C": c_carb, "rotation_deg": deg,
                   "min_H_O_outside_A": round(min_ho, 4), "min_H_H_outside_A": round(min_hh, 4),
                   "min_H_C_outside_A": round(min_hc, 4), "n_contacts_below_vdw_cut": n_clash}
            methyl_scan.append(row)
            score = (n_clash, min_ho, min_hh)
            if best is None or score < best[0]:
                best = (score, row)
        if best:
            methyl_scan.append({"methyl_C": m, "carboxyl_C": c_carb, "rotation_deg": "BEST",
                                "min_H_O_outside_A": best[1]["min_H_O_outside_A"],
                                "min_H_H_outside_A": best[1]["min_H_H_outside_A"],
                                "min_H_C_outside_A": best[1]["min_H_C_outside_A"],
                                "n_contacts_below_vdw_cut": best[1]["n_contacts_below_vdw_cut"]})

    # ---------- truncation / under-coordination surface ----------
    surface = []
    for i, a in enumerate(atoms):
        if roles[i] == "acetate_methyl_C":
            surface.append({"index": i, "role": roles[i], "reason": "artificial methyl cap replacing linker aromatic C"})
        elif roles[i] == "carboxylate_O":
            nzr = sum(1 for k in nbr[i] if atoms[k]["element"] == "Zr")
            if nzr == 1:
                surface.append({"index": i, "role": roles[i], "reason": "carboxylate O bound to only one Zr (terminal in this node cut)"})
    # atoms with no Zr contact that are not obviously organic
    orphan = []
    for i, a in enumerate(atoms):
        if a["element"] == "O" and not any(atoms[k]["element"] == "Zr" for k in nbr[i]):
            orphan.append({"index": i, "role": roles[i]})

    # ---------- write files ----------
    with (OUT / "T1_atom_table.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["atom_index", "element", "role", "x", "y", "z", "n_neighbours", "neighbours"])
        for a in atoms:
            i = a["index"]
            w.writerow([i, a["element"], roles[i], *[f"{x:.6f}" for x in a["xyz"]],
                        len(nbr[i]), ";".join(str(j) for j in sorted(nbr[i]))])

    with (OUT / "T1_coordination_table.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(coord_rows[0].keys()))
        w.writeheader()
        w.writerows(coord_rows)

    with (OUT / "T1_charge_accounting.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(charge_rows[0].keys()))
        w.writeheader()
        w.writerows(charge_rows)

    with (OUT / "T1_bond_lengths.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["bond_type", "n", "min_A", "max_A", "mean_A", "values_A"])
        for label, st in bond_stats.items():
            w.writerow([label, st["n"], st["min"], st["max"], st["mean"], ";".join(f"{v:.4f}" for v in st["values"])])

    with (OUT / "T1_carboxylate_modes.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(mode_rows[0].keys()))
        w.writeheader()
        w.writerows(mode_rows)

    with (OUT / "T1_zr_zr_pairs.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(zr_pairs[0].keys()))
        w.writeheader()
        w.writerows(zr_pairs)

    with (OUT / "T1_methyl_orientation_scan.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(methyl_scan[0].keys()))
        w.writeheader()
        w.writerows(methyl_scan)

    # minimum over all methyl orientations
    scan_vals = [r for r in methyl_scan if r["rotation_deg"] != "BEST"]
    global_min_ho = min(r["min_H_O_outside_A"] for r in scan_vals)
    global_min_hh = min(r["min_H_H_outside_A"] for r in scan_vals)
    max_clashes = max(r["n_contacts_below_vdw_cut"] for r in scan_vals)
    # methyl H-O distances in the frozen cluster
    frozen_ho = []
    for i, a in enumerate(atoms):
        if atoms[i]["element"] != "H" or roles[i] != "C_H":
            continue
        for j, b in enumerate(atoms):
            if b["element"] == "O":
                frozen_ho.append((math.dist(a["xyz"], b["xyz"]), i, j))
    frozen_ho.sort()

    summary = {
        "source_xyz": "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz",
        "source_xyz_sha256": src_sha,
        "n_atoms": len(atoms),
        "composition": {el: sum(1 for a in atoms if a["element"] == el) for el in ("C", "H", "O", "Zr")},
        "role_counts": counts,
        "formal_charge_sum": formal,
        "target_formula": "Zr6(mu3-O)4(mu3-OH)4(HCOO)6(CH3COO)6",
        "n_zr_cn": [r["n_O"] for r in coord_rows],
        "bond_stats": {k: {kk: v[kk] for kk in ("n", "min", "max", "mean")} for k, v in bond_stats.items()},
        "zr_zr": {"min": min(p["distance_A"] for p in zr_pairs), "max": max(p["distance_A"] for p in zr_pairs)},
        "methyl_geometry_defect": {
            "n_methyls_with_defect": n_methyl_defect,
            "expected_tetrahedral_deg": 109.47,
            "tolerance_deg": 10.0,
            "methyls": geometry_qc["methyls"],
            "note": "Phase 14 generated the 18 methyl H with an ideal-tetrahedron template whose sign/orientation is wrong: each H sits on the C-C axis side, giving H-C-C about 54.7 deg and H-C-H 90 deg. This is a real geometry defect, not a packing clash.",
        },
        "formate_geometry": geometry_qc["formates"],
        "methyl_scan": {
            "n_methyls": counts.get("acetate_methyl_C", 0),
            "orientations_per_methyl": len(range(0, 120, 5)),
            "global_min_H_O_outside_acetate_A": round(global_min_ho, 4),
            "global_min_H_H_outside_acetate_A": round(global_min_hh, 4),
            "max_contact_count_below_vdw_cut": max_clashes,
            "frozen_cluster_shortest_H_O": [
                {"H": i, "O": j, "distance_A": round(d, 4)} for d, i, j in frozen_ho[:10]
            ],
            "note": "The scan rotates only the 3 methyl H about the methyl-C/carboxyl-C axis; contacts to atoms of the same acetate fragment are excluded. Distances are geometric only.",
        },
        "surface_atoms": surface,
        "orphan_O": orphan,
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "boundary": "The T1 cluster is a geometric cut from a theoretical Yang 2021 Model I cell; it is not an experimental MOF-808 structure and is not approved for production adsorption calculations.",
    }
    with (OUT / "T1_review_summary.json").open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)

    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
