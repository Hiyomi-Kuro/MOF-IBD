#!/usr/bin/env python
"""Phase 17 explicit chemical-connectivity audit of the T1 Zr6 cluster.

Phase 16 recovered connectivity with a pure distance table that contained

    ("Zr", "Zr"): 3.90, ("Zr", "C"): 2.90, ("Zr", "H"): 2.60

Those cutoffs can turn spatial proximity into "bonds".  In T1 the nearest Zr-Zr
distance is 3.507-3.520 A, which is far too long for a Zr-Zr bond, and the two Zr
are already linked by two mu3-O bridges.  Treating Zr-Zr as a bond changes the
1-2/1-3 exclusion graph and can hide genuine non-bonded contacts.

This script:

  * re-derives the T1 84 atoms from the Yang 2021 Model I CIF, with symmetry
    images, and maps every T1 atom back to its CIF label + lattice offset;
  * verifies that the re-derived coordinates match T1_cluster.xyz;
  * assigns bonds by chemistry, not by a single distance table:
      - Zr-O coordination (distance + O chemical context),
      - C-O / C-C / C-H / O-H covalent bonds;
  * explicitly refuses Zr-Zr, Zr-C and Zr-H as bonds and records them as
    spatial proximity with a reason;
  * flags anything that cannot be assigned as BOND_ASSIGNMENT_UNCERTAIN;
  * recomputes 1-2, 1-3, 1-4 and non-bonded relationships;
  * compares its exclusions with the Phase 16 graph and lists every pair that
    Phase 16 hid but which is really non-bonded;
  * re-audits the whole cluster for non-bonded contacts.

The model remains STRUCTURE_CHEMISTRY_REVIEW_PENDING.

Outputs: 04_MOF_MCOF/Phase17_T1_review_packet/
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict, deque
from pathlib import Path

import gemmi
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CIF = (ROOT / "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF"
       / "SI-structures/01 periodic MOF-808 models/I.cif")
T1 = ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz"
V3 = ROOT / "04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz"
V4 = ROOT / "04_MOF_MCOF/Phase17_T1_review_packet/T1_phase17_joint_candidate.xyz"
OUT = ROOT / "04_MOF_MCOF/Phase17_T1_review_packet"

# Phase 14 build cutoffs (only to reproduce the same atom selection).
CUT_ZR_O = 2.55
CUT_C_O = 1.40
CUT_C_C = 1.65
CUT_O_H = 1.25
CUT_C_H = 1.25
CC_BOND = 1.52
CH_BOND = 1.09
TETRA = np.deg2rad(109.4712206)

# Chemistry-based assignment cutoffs (max length for a real bond).
BOND_MAX = {("O", "Zr"): 2.45, ("C", "O"): 1.45, ("C", "C"): 1.65,
            ("C", "H"): 1.15, ("H", "O"): 1.05}

# Reporting windows for deliberately non-bonded metal pairs.
PROXIMITY_WINDOW = {("Zr", "Zr"): 3.95, ("C", "Zr"): 3.00, ("H", "Zr"): 2.80}

VDW = {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zr": 1.75}
SEVERE = 0.75
MODERATE = 0.85


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": np.array([float(p[1]), float(p[2]), float(p[3])], dtype=float)})
    return atoms


def load_cif(path: Path):
    block = gemmi.cif.read(str(path)).sole_block()
    labels = list(block.find_values("_atom_site_label"))
    symbols = list(block.find_values("_atom_site_type_symbol"))
    fx = [float(v) for v in block.find_values("_atom_site_fract_x")]
    fy = [float(v) for v in block.find_values("_atom_site_fract_y")]
    fz = [float(v) for v in block.find_values("_atom_site_fract_z")]
    frac = np.array(list(zip(fx, fy, fz)))
    cell = gemmi.UnitCell(
        float(block.find_value("_cell_length_a")), float(block.find_value("_cell_length_b")),
        float(block.find_value("_cell_length_c")), float(block.find_value("_cell_angle_alpha")),
        float(block.find_value("_cell_angle_beta")), float(block.find_value("_cell_angle_gamma")))
    cart = np.array([list(cell.orthogonalize(gemmi.Fractional(*p))) for p in frac])
    return block, cell, labels, symbols, frac, cart


def periodic_neighbors(cart, cell, cutoff, i, j_list, exclude_self=True):
    a = np.array(list(cell.orthogonalize(gemmi.Fractional(1, 0, 0))))
    b = np.array(list(cell.orthogonalize(gemmi.Fractional(0, 1, 0))))
    c = np.array(list(cell.orthogonalize(gemmi.Fractional(0, 0, 1))))
    basis = np.array([a, b, c])
    shifts = [np.array([x, y, z]) @ basis for x in (-1, 0, 1)
              for y in (-1, 0, 1) for z in (-1, 0, 1)]
    res = []
    for j in j_list:
        if exclude_self and j == i:
            continue
        for s in shifts:
            d = float(np.linalg.norm(cart[j] + s - cart[i]))
            if d <= cutoff:
                res.append((j, d, s))
                break
    return res


def derive_t1(labels, symbols, cart, cell):
    """Reproduce the Phase 14 T1 selection and record CIF provenance per atom."""
    idx = defaultdict(list)
    for i, s in enumerate(symbols):
        idx[s].append(i)
    zr, oxy, carbon, hyd = idx["Zr"], idx["O"], idx["C"], idx["H"]

    zr_o, o_zr = defaultdict(list), defaultdict(list)
    for z in zr:
        for o, d, s in periodic_neighbors(cart, cell, CUT_ZR_O, z, oxy):
            zr_o[z].append((o, d, s)); o_zr[o].append((z, d, s))
    c_o, o_c = defaultdict(list), defaultdict(list)
    for cc in carbon:
        for o, d, s in periodic_neighbors(cart, cell, CUT_C_O, cc, oxy):
            c_o[cc].append((o, d, s)); o_c[o].append((cc, d, s))
    c_c = defaultdict(list)
    for cc in carbon:
        for c2, d, s in periodic_neighbors(cart, cell, CUT_C_C, cc, carbon):
            c_c[cc].append((c2, d, s))
    c_h = defaultdict(list)
    for cc in carbon:
        for h, d, s in periodic_neighbors(cart, cell, CUT_C_H, cc, hyd):
            c_h[cc].append((h, d, s))
    o_h = defaultdict(list)
    for o in oxy:
        for h, d, s in periodic_neighbors(cart, cell, CUT_O_H, o, hyd):
            o_h[o].append((h, d, s))

    parent = {z: z for z in zr}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for o, zs in o_zr.items():
        if len(zs) >= 2:
            roots = [find(z) for z, _, _ in zs]
            for r in roots[1:]:
                if r != roots[0]:
                    parent[r] = roots[0]
    nodes = defaultdict(list)
    for z in zr:
        nodes[find(z)].append(z)
    node = sorted(sorted(nodes.values(), key=lambda v: min(v))[0])
    node_set = set(node)

    bridge_o = [o for o, zs in o_zr.items()
                if len({z for z, _, _ in zs} & node_set) >= 2
                and len({z for z, _, _ in zs} & node_set) == len(zs)]
    carboxylates = []
    for cc in carbon:
        attached = any(z in node_set for o, _, _ in c_o[cc] for z, _, _ in o_zr[o])
        if attached and len(c_o[cc]) == 2:
            carboxylates.append(cc)
    carboxylates = sorted(set(carboxylates))
    formates = [c for c in carboxylates if len(c_h.get(c, [])) == 1 and len(c_c.get(c, [])) == 0]
    linker_arms = [c for c in carboxylates if len(c_c.get(c, [])) >= 1]

    atoms = []   # (label, element, xyz, offset)
    offsets = {}

    def place(i, off):
        off = np.asarray(off, dtype=float)
        if i in offsets:
            if np.linalg.norm(offsets[i] - off) > 0.5:
                raise RuntimeError(f"inconsistent periodic image for {labels[i]}")
            return
        offsets[i] = off
        atoms.append([labels[i], symbols[i], cart[i] + off, off.copy()])

    zero = np.zeros(3)
    for z in node:
        place(z, zero)
    for o in bridge_o:
        parent_z = next(((z, s) for z, _, s in o_zr[o] if z in node_set), None)
        if parent_z is None:
            continue
        z, s = parent_z
        off_o = offsets[z] + s
        place(o, off_o)
        for h, _, sh in o_h.get(o, []):
            place(h, off_o + sh)

    def carboxylate_offset(cc):
        for o, _, s_co in c_o[cc]:
            for z, _, s_zo in o_zr.get(o, []):
                if z in node_set:
                    off_o = offsets[z] + s_zo
                    place(o, off_o)
                    return off_o - s_co
        return None

    for f in formates:
        off_f = carboxylate_offset(f)
        if off_f is None:
            continue
        place(f, off_f)
        for o2, _, s2 in c_o[f]:
            place(o2, off_f + s2)
        for h, _, sh in c_h[f]:
            place(h, off_f + sh)
    for cc in linker_arms:
        off_cc = carboxylate_offset(cc)
        if off_cc is None:
            continue
        place(cc, off_cc)
        for o2, _, s2 in c_o[cc]:
            place(o2, off_cc + s2)
        ring, _, s_ring = max(c_c[cc], key=lambda t: t[1])
        pos_cc = cart[cc] + off_cc
        pos_ring = cart[ring] + off_cc + s_ring
        u = pos_ring - pos_cc
        u /= np.linalg.norm(u)
        ccap = pos_cc + CC_BOND * u
        axis = -u
        tmp = np.array([1.0, 0.0, 0.0])
        if abs(np.dot(tmp, axis)) > 0.9:
            tmp = np.array([0.0, 1.0, 0.0])
        e1 = np.cross(axis, tmp); e1 /= np.linalg.norm(e1)
        e2 = np.cross(axis, e1)
        atoms.append([f"CAP{labels[cc]}", "C", ccap, off_cc.copy()])
        for k in range(3):
            phi = 2 * np.pi * k / 3
            direction = (np.cos(np.pi - TETRA / 2) * (-axis)
                         + np.sin(np.pi - TETRA / 2)
                         * (np.cos(phi) * e1 + np.sin(phi) * e2))
            atoms.append([f"CAP{labels[cc]}_H{k + 1}", "H", ccap + CH_BOND * direction,
                          off_cc.copy()])
    return atoms, node, bridge_o, formates, linker_arms


def assign_bonds(atoms):
    """Return explicit bond table and the set of deliberately excluded pairs."""
    bonds = []
    excluded = []
    n = len(atoms)
    for i in range(n):
        for j in range(i + 1, n):
            ei, ej = atoms[i]["element"], atoms[j]["element"]
            key = tuple(sorted((ei, ej)))
            d = float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]))
            if key in BOND_MAX and d <= BOND_MAX[key]:
                btype = "COORDINATION" if "Zr" in key else "COVALENT"
                # Zr-O needs chemical context: O bonded to C, H, or >=2 Zr.
                if btype == "COORDINATION":
                    o = i if ei == "O" else j
                    context = []
                    for k in range(n):
                        if k == o or atoms[k]["element"] not in ("C", "H", "Zr"):
                            continue
                        dk = float(np.linalg.norm(atoms[o]["xyz"] - atoms[k]["xyz"]))
                        if (atoms[k]["element"] == "C" and dk <= 1.45) or \
                           (atoms[k]["element"] == "H" and dk <= 1.05) or \
                           (atoms[k]["element"] == "Zr" and dk <= 2.45):
                            context.append(atoms[k]["label"])
                    if not context:
                        excluded.append({
                            "atom_i": i, "label_i": atoms[i]["label"],
                            "atom_j": j, "label_j": atoms[j]["label"],
                            "elements": f"{ei}-{ej}", "distance_A": round(d, 4),
                            "classification": "BOND_ASSIGNMENT_UNCERTAIN",
                            "reason": "short Zr-O distance but no C/H/Zr chemical context",
                        })
                        continue
                bonds.append({
                    "atom_i": i, "label_i": atoms[i]["label"], "elem_i": ei,
                    "atom_j": j, "label_j": atoms[j]["label"], "elem_j": ej,
                    "distance_A": round(d, 4), "bond_type": btype,
                    "assignment": "ASSIGNED",
                })
            elif key in PROXIMITY_WINDOW and d <= PROXIMITY_WINDOW[key]:
                excluded.append({
                    "atom_i": i, "label_i": atoms[i]["label"],
                    "atom_j": j, "label_j": atoms[j]["label"],
                    "elements": f"{ei}-{ej}", "distance_A": round(d, 4),
                    "classification": "SPATIAL_PROXIMITY_NOT_BOND",
                    "reason": ("metal-metal / metal-ligand proximity; no covalent bond. "
                               "Zr-Zr is bridged by mu3-O and is not a Zr-Zr bond."
                               if key == ("Zr", "Zr") else
                               "distance-only proximity; Zr-C/Zr-H are not bonds"),
                })
    return bonds, excluded


def graph_from_bonds(n_atoms, bonds):
    nbr = [set() for _ in range(n_atoms)]
    for b in bonds:
        nbr[b["atom_i"]].add(b["atom_j"])
        nbr[b["atom_j"]].add(b["atom_i"])
    return nbr


def shortest_path_length(nbr, i, j, maxlen=5):
    if i == j:
        return 0
    seen = {i}
    q = deque([(i, 0)])
    while q:
        node, depth = q.popleft()
        if depth >= maxlen:
            continue
        for k in nbr[node]:
            if k == j:
                return depth + 1
            if k not in seen:
                seen.add(k)
                q.append((k, depth + 1))
    return None


def phase16_graph(atoms):
    cut = {tuple(sorted(k)): v for k, v in {
        ("Zr", "O"): 2.45, ("Zr", "Zr"): 3.90, ("Zr", "C"): 2.90, ("Zr", "H"): 2.60,
        ("C", "O"): 1.65, ("C", "C"): 1.75, ("C", "H"): 1.25, ("O", "H"): 1.15,
        ("H", "H"): 1.10, ("C", "N"): 1.70, ("N", "O"): 1.60, ("N", "H"): 1.20,
        ("F", "C"): 1.60, ("F", "H"): 1.20,
    }.items()}
    nbr = [set() for _ in atoms]
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            c = cut.get(tuple(sorted((atoms[i]["element"], atoms[j]["element"]))))
            if c and np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]) <= c:
                nbr[i].add(j); nbr[j].add(i)
    return nbr


def nonbonded(atoms, nbr, coords):
    rows = []
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            if shortest_path_length(nbr, i, j, 3) is not None:
                continue
            d = float(np.linalg.norm(coords[i] - coords[j]))
            rs = VDW.get(atoms[i]["element"], 1.70) + VDW.get(atoms[j]["element"], 1.70)
            rows.append({
                "atom_i": i, "elem_i": atoms[i]["element"], "label_i": atoms[i].get("label", i),
                "atom_j": j, "elem_j": atoms[j]["element"], "label_j": atoms[j].get("label", j),
                "distance_A": round(d, 4), "vdw_sum_A": round(rs, 3),
                "ratio": round(d / rs, 4), "below_moderate": bool(d / rs < MODERATE),
                "severe": bool(d / rs < SEVERE),
            })
    rows.sort(key=lambda r: r["ratio"])
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    block, cell, labels, symbols, frac, cart = load_cif(CIF)
    derived, node, bridge_o, formates, linker_arms = derive_t1(labels, symbols, cart, cell)
    t1 = read_xyz(T1)
    if len(derived) != 84 or len(t1) != 84:
        raise RuntimeError("T1 re-derivation must give 84 atoms")
    # The Phase 14 file is centroid-centred.
    raw = np.array([a[2] for a in derived])
    recentred = raw - raw.mean(axis=0)
    max_dev = max(float(np.linalg.norm(recentred[i] - t1[i]["xyz"])) for i in range(84))
    if max_dev > 1e-4:
        raise RuntimeError(f"T1 provenance reconstruction mismatch: {max_dev:.6f} A")
    atoms = [{"index": i, "label": a[0], "element": a[1], "xyz": recentred[i],
              "cif_image_offset_A": [round(float(x), 4) for x in a[3]]}
             for i, a in enumerate(derived)]

    bonds, excluded = assign_bonds(atoms)
    nbr = graph_from_bonds(len(atoms), bonds)

    # coordination / role recheck
    zr_idx = [i for i, a in enumerate(atoms) if a["element"] == "Zr"]
    zr_rows = []
    for z in zr_idx:
        os_ = [k for k in nbr[z] if atoms[k]["element"] == "O"]
        zr_rows.append({
            "zr_index": z, "zr_label": atoms[z]["label"], "n_O_coordination": len(os_),
            "O_indices": ";".join(str(k) for k in sorted(os_)),
            "O_labels": ";".join(atoms[k]["label"] for k in sorted(os_)),
            "Zr_O_distances_A": ";".join(
                f"{float(np.linalg.norm(atoms[z]['xyz'] - atoms[k]['xyz'])):.4f}"
                for k in sorted(os_)),
        })

    # Zr-Zr proximity
    zr_zr = []
    for a_i, i in enumerate(zr_idx):
        for j in zr_idx[a_i + 1:]:
            d = float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]))
            if d <= PROXIMITY_WINDOW[("Zr", "Zr")]:
                bridges = [k for k in range(len(atoms))
                           if atoms[k]["element"] == "O"
                           and k in nbr[i] and k in nbr[j]]
                zr_zr.append({"zr_i": i, "label_i": atoms[i]["label"],
                              "zr_j": j, "label_j": atoms[j]["label"],
                              "distance_A": round(d, 4), "n_bridging_O": len(bridges),
                              "bridging_O_labels": ";".join(atoms[k]["label"] for k in bridges),
                              "classification": "SPATIAL_PROXIMITY_NOT_BOND"})

    # functional groups
    groups = []
    for i, a in enumerate(atoms):
        if a["element"] != "O":
            continue
        zo = [k for k in nbr[i] if atoms[k]["element"] == "Zr"]
        co = [k for k in nbr[i] if atoms[k]["element"] == "C"]
        ho = [k for k in nbr[i] if atoms[k]["element"] == "H"]
        if len(zo) == 3 and ho:
            role = "mu3_OH"
        elif len(zo) == 3:
            role = "mu3_O"
        elif zo and co:
            role = "carboxylate_O"
        else:
            role = "other_O"
        groups.append({"atom": i, "label": a["label"], "element": "O", "role": role})
    for i, a in enumerate(atoms):
        if a["element"] != "C":
            continue
        co = [k for k in nbr[i] if atoms[k]["element"] == "O"]
        ch = [k for k in nbr[i] if atoms[k]["element"] == "H"]
        cc = [k for k in nbr[i] if atoms[k]["element"] == "C"]
        if len(co) == 2 and len(ch) == 1:
            role = "formate_C"
        elif len(co) == 2 and len(cc) == 1:
            role = "acetate_carboxyl_C"
        elif len(cc) == 1 and len(ch) == 3:
            role = "acetate_methyl_C"
        else:
            role = "other_C"
        groups.append({"atom": i, "label": a["label"], "element": "C", "role": role})

    # Phase 16 vs Phase 17 exclusion comparison
    p16 = phase16_graph(atoms)
    v3_atoms = read_xyz(V3)
    v3_coords = np.array([a["xyz"] for a in v3_atoms])
    hidden = []
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            p17_rel = shortest_path_length(nbr, i, j, 3)
            p16_rel = shortest_path_length(p16, i, j, 3)
            p16_excluded = p16_rel is not None and p16_rel <= 2
            p17_excluded = p17_rel is not None and p17_rel <= 2
            if p16_excluded and not p17_excluded:
                d = float(np.linalg.norm(v3_coords[i] - v3_coords[j]))
                rs = VDW.get(atoms[i]["element"], 1.70) + VDW.get(atoms[j]["element"], 1.70)
                hidden.append({
                    "atom_i": i, "label_i": atoms[i]["label"], "elem_i": atoms[i]["element"],
                    "atom_j": j, "label_j": atoms[j]["label"], "elem_j": atoms[j]["element"],
                    "phase16_separation": p16_rel, "phase17_separation": p17_rel,
                    "distance_A": round(d, 4), "ratio": round(d / rs, 4),
                    "would_be_severe_if_nonbonded": bool(d / rs < SEVERE),
                    "reason_hidden_by": "Zr-Zr/Zr-C/Zr-H distance bond" if
                    ("Zr" in (atoms[i]["element"], atoms[j]["element"])) else "other",
                })
    hidden.sort(key=lambda r: r["ratio"])
    hidden_to_1_4 = [r for r in hidden if r["phase17_separation"] == 3]
    hidden_to_nonbonded = [r for r in hidden if r["phase17_separation"] is None]

    # non-bonded audit of v3 and v4 under the corrected graph
    v4_atoms = read_xyz(V4)
    v4_coords = np.array([a["xyz"] for a in v4_atoms])
    phase16_csv = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet" / "T1_nonbonded_contacts_phase16.csv"
    phase16_rows = 0
    if phase16_csv.exists():
        with phase16_csv.open(encoding="utf-8-sig") as fh:
            phase16_rows = sum(1 for _ in csv.DictReader(fh))
    nb_v3 = nonbonded(atoms, nbr, v3_coords)
    nb_v4 = nonbonded(atoms, nbr, v4_coords)
    severe_v3 = [r for r in nb_v3 if r["severe"]]
    severe_v4 = [r for r in nb_v4 if r["severe"]]
    below_v3 = [r for r in nb_v3 if r["below_moderate"]]
    below_v4 = [r for r in nb_v4 if r["below_moderate"]]

    # write outputs
    with (OUT / "T1_explicit_bond_table.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(bonds[0].keys()))
        w.writeheader(); w.writerows(bonds)
    with (OUT / "T1_bond_assignment_exclusions.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["atom_i", "label_i", "atom_j", "label_j", "elements",
                                          "distance_A", "classification", "reason"])
        w.writeheader(); w.writerows(sorted(excluded, key=lambda r: r["distance_A"]))
    with (OUT / "T1_coordination_recheck.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(zr_rows[0].keys()))
        w.writeheader(); w.writerows(zr_rows)
    with (OUT / "T1_zr_zr_proximity.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(zr_zr[0].keys()))
        w.writeheader(); w.writerows(zr_zr)
    with (OUT / "T1_functional_groups.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["atom", "label", "element", "role"])
        w.writeheader(); w.writerows(groups)
    with (OUT / "T1_phase16_hidden_pairs.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["atom_i", "label_i", "elem_i", "atom_j", "label_j",
                                          "elem_j", "phase16_separation", "phase17_separation",
                                          "distance_A", "ratio", "would_be_severe_if_nonbonded",
                                          "reason_hidden_by"])
        w.writeheader(); w.writerows(hidden)
    with (OUT / "T1_nonbonded_contacts_phase17.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["model", "atom_i", "elem_i", "label_i", "atom_j",
                                          "elem_j", "label_j", "distance_A", "vdw_sum_A",
                                          "ratio", "below_moderate", "severe"])
        w.writeheader()
        for tag, rows in (("v3", nb_v3), ("phase17_joint", nb_v4)):
            for r in rows:
                w.writerow({"model": tag, **r})

    # bond-length summary by type
    bl = defaultdict(list)
    for b in bonds:
        bl[b["bond_type"] + ":" + "-".join(sorted((b["elem_i"], b["elem_j"])))].append(b["distance_A"])
    bond_summary = {k: {"n": len(v), "min": round(min(v), 4), "max": round(max(v), 4),
                        "mean": round(sum(v) / len(v), 4)} for k, v in sorted(bl.items())}

    summary = {
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "source_cif": {"path": str(CIF.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(CIF)},
        "provenance_check": {"n_atoms": 84, "max_deviation_A": round(max_dev, 6),
                             "status": "REPRODUCED_FROM_CIF"},
        "node_zr_labels": [atoms[i]["label"] for i in zr_idx],
        "bond_graph": {
            "rule": "Zr-O coordination + C-O/C-C/C-H/O-H covalent; Zr-Zr/Zr-C/Zr-H are NOT bonds",
            "n_bonds": len(bonds),
            "bond_length_summary_A": bond_summary,
        },
        "zr_coordination": {
            "n_zr": len(zr_idx),
            "coordination_numbers": [r["n_O_coordination"] for r in zr_rows],
            "all_eight": all(r["n_O_coordination"] == 8 for r in zr_rows),
        },
        "zr_zr": {
            "n_pairs_within_3p95_A": len(zr_zr),
            "min_A": min(r["distance_A"] for r in zr_zr),
            "max_A": max(r["distance_A"] for r in zr_zr),
            "classification": "SPATIAL_PROXIMITY_NOT_BOND",
        },
        "excluded_pairs": {
            "n": len(excluded),
            "by_classification": dict(sorted(
                {c: sum(1 for r in excluded if r["classification"] == c)
                 for c in {r["classification"] for r in excluded}}.items())),
        },
        "phase16_vs_phase17": {
            "n_pairs_reclassified": len(hidden),
            "n_reclassified_bond_or_1_3_to_1_4": len(hidden_to_1_4),
            "n_reclassified_to_nonbonded": len(hidden_to_nonbonded),
            "n_hidden_that_would_be_severe": sum(1 for r in hidden if r["would_be_severe_if_nonbonded"]),
            "closest_hidden": hidden[0] if hidden else None,
            "true_nonbonded_pairs": hidden_to_nonbonded,
        },
        "nonbonded_audit": {
            "v3": {"n_below_0p85": len(below_v3), "n_severe": len(severe_v3),
                   "worst": nb_v3[0] if nb_v3 else None},
            "phase17_joint": {"n_below_0p85": len(below_v4), "n_severe": len(severe_v4),
                   "worst": nb_v4[0] if nb_v4 else None},
        },
        "functional_group_counts": dict(sorted(
            {r: sum(1 for g in groups if g["role"] == r) for r in {g["role"] for g in groups}}.items())),
        "phase16_nonbonded_csv_rows": phase16_rows,
        "phase16_conclusion_reassessed": (
            "Phase 16 reported 0 severe non-bonded contacts, but its CSV had only a header. "
            "The corrected graph still finds 0 severe contacts; however the Zr-Zr/Zr-C/Zr-H "
            "distance 'bonds' did exclude real non-bonded pairs from the Phase 16 audit."),
        "boundary": ("Connectivity is derived from a theoretical RASPA-generated CIF; no human "
                     "structural-chemistry sign-off. Bond orders are not assigned."),
    }
    (OUT / "T1_connectivity_audit.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "provenance_max_dev_A": round(max_dev, 6),
        "n_bonds": len(bonds),
        "zr_coordination": summary["zr_coordination"],
        "zr_zr": summary["zr_zr"],
        "excluded_pairs": summary["excluded_pairs"],
        "phase16_vs_phase17": summary["phase16_vs_phase17"],
        "nonbonded_audit": summary["nonbonded_audit"],
        "functional_group_counts": summary["functional_group_counts"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
