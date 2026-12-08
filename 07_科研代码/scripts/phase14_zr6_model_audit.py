#!/usr/bin/env python3
"""Phase 14 - structural audit of the MOF-808 Model I periodic cell (P1).

Reads the Yang et al. 2021 SI Model I CIF and reports, without modifying it:
  * cell, composition and CIF-charge sum
  * Zr coordination numbers and Zr-O bond-length statistics
  * mu3-O / mu3-OH counts (O bonded to three Zr, +/- H)
  * carboxylate vs formate carbon classification
  * terminal-group inventory relevant to the T1 cluster cut

Outputs (04_MOF_MCOF/Phase14_Zr6_DFT/):
  modelI_structure_audit.json
  modelI_zr_coordination.csv
  modelI_bridging_oxygen.csv

The script does not build or optimise any cluster; it only characterises the
periodic source structure.  MODEL_ONLY.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import gemmi
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CIF = (
    ROOT
    / "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF"
    / "SI-structures/01 periodic MOF-808 models/I.cif"
)
OUT = ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT"

# covalent-ish cutoffs used only for connectivity bookkeeping (Angstrom)
CUT_ZR_O = 2.55
CUT_O_H = 1.25
CUT_C_O = 1.40
CUT_C_C = 1.65
CUT_C_H = 1.25


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_sites(path: Path):
    doc = gemmi.cif.read(str(path))
    block = doc.sole_block()
    labels = list(block.find_values("_atom_site_label"))
    symbols = list(block.find_values("_atom_site_type_symbol"))
    fx = list(block.find_values("_atom_site_fract_x"))
    fy = list(block.find_values("_atom_site_fract_y"))
    fz = list(block.find_values("_atom_site_fract_z"))
    try:
        charges = [float(v) for v in block.find_values("_atom_site_charge")]
    except Exception:
        charges = [0.0] * len(labels)
    cell = gemmi.UnitCell(
        float(block.find_value("_cell_length_a")),
        float(block.find_value("_cell_length_b")),
        float(block.find_value("_cell_length_c")),
        float(block.find_value("_cell_angle_alpha")),
        float(block.find_value("_cell_angle_beta")),
        float(block.find_value("_cell_angle_gamma")),
    )
    frac = np.array([[float(x), float(y), float(z)] for x, y, z in zip(fx, fy, fz)])
    cart = np.array([list(cell.orthogonalize(gemmi.Fractional(*p))) for p in frac])
    return block, cell, labels, symbols, charges, frac, cart


def periodic_pairs(cart: np.ndarray, cell: gemmi.UnitCell, cutoff: float, sel_i, sel_j):
    """Return list of (i, j, distance, image_shift) for i in sel_i, j in sel_j."""
    a, b, c = cell.orthogonalize(gemmi.Fractional(1, 0, 0)), cell.orthogonalize(
        gemmi.Fractional(0, 1, 0)
    ), cell.orthogonalize(gemmi.Fractional(0, 0, 1))
    basis = np.array([list(a), list(b), list(c)])
    shifts = [
        np.array([na, nb, nc]) @ basis
        for na in (-1, 0, 1)
        for nb in (-1, 0, 1)
        for nc in (-1, 0, 1)
    ]
    out = []
    for i in sel_i:
        for j in sel_j:
            if i == j:
                continue
            for s in shifts:
                d = float(np.linalg.norm(cart[j] + s - cart[i]))
                if d <= cutoff:
                    out.append((i, j, d, tuple(int(round(v)) for v in s @ np.linalg.inv(basis))))
                    break
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    block, cell, labels, symbols, charges, frac, cart = load_sites(CIF)
    idx = defaultdict(list)
    for i, s in enumerate(symbols):
        idx[s].append(i)

    zr = idx["Zr"]
    oxy = idx["O"]
    carbon = idx["C"]
    hyd = idx["H"]

    zr_o = periodic_pairs(cart, cell, CUT_ZR_O, zr, oxy)
    o_h = periodic_pairs(cart, cell, CUT_O_H, oxy, hyd)
    c_o = periodic_pairs(cart, cell, CUT_C_O, carbon, oxy)
    c_c = periodic_pairs(cart, cell, CUT_C_C, carbon, carbon)
    c_h = periodic_pairs(cart, cell, CUT_C_H, carbon, hyd)

    zr_neigh = defaultdict(list)
    for i, j, d, _ in zr_o:
        zr_neigh[i].append((j, d))
    o_zr = defaultdict(list)
    for i, j, d, _ in zr_o:
        o_zr[j].append((i, d))
    o_h_neigh = defaultdict(list)
    for i, j, d, _ in o_h:
        o_h_neigh[i].append((j, d))

    cn_dist = Counter(len(v) for v in zr_neigh.values())
    zr_bond = [d for v in zr_neigh.values() for _, d in v]

    rows_zr = []
    for z in zr:
        ds = sorted(d for _, d in zr_neigh[z])
        rows_zr.append(
            {
                "label": labels[z],
                "index": z,
                "coordination_number_O": len(ds),
                "mean_Zr_O_A": round(float(np.mean(ds)), 4) if ds else None,
                "min_Zr_O_A": round(min(ds), 4) if ds else None,
                "max_Zr_O_A": round(max(ds), 4) if ds else None,
                "O_labels": ";".join(sorted(labels[j] for j, _ in zr_neigh[z])),
            }
        )

    # classify oxygens
    bridge_rows = []
    counts = Counter()
    for o in oxy:
        nzr = o_zr.get(o, [])
        nh = o_h_neigh.get(o, [])
        if len(nzr) == 3:
            kind = "mu3-OH" if nh else "mu3-O"
        elif len(nzr) == 2:
            kind = "mu2-O"
        elif len(nzr) == 1:
            kind = "terminal-O"
        else:
            kind = "non-Zr-O"
        counts[kind] += 1
        if len(nzr) >= 1:
            bridge_rows.append(
                {
                    "label": labels[o],
                    "index": o,
                    "kind": kind,
                    "n_Zr": len(nzr),
                    "n_H": len(nh),
                    "mean_Zr_O_A": round(float(np.mean([d for _, d in nzr])), 4),
                    "Zr_labels": ";".join(sorted(labels[i] for i, _ in nzr)),
                    "H_labels": ";".join(sorted(labels[i] for i, _ in nh)),
                }
            )

    # classify carbons by local connectivity
    c_o_neigh = defaultdict(list)
    for i, j, d, _ in c_o:
        c_o_neigh[i].append(j)
    c_c_neigh = defaultdict(list)
    for i, j, d, _ in c_c:
        c_c_neigh[i].append(j)
    c_h_neigh = defaultdict(list)
    for i, j, d, _ in c_h:
        c_h_neigh[i].append(j)

    cclass = Counter()
    for cc in carbon:
        no = len(set(c_o_neigh.get(cc, [])))
        nc = len(set(c_c_neigh.get(cc, [])))
        nh = len(set(c_h_neigh.get(cc, [])))
        if no == 2 and nc == 0 and nh == 1:
            cclass["formate_C"] += 1
        elif no == 2 and nc >= 1:
            cclass["carboxylate_C_of_linker"] += 1
        elif no == 0:
            cclass["hydrocarbon_C"] += 1
        else:
            cclass[f"other_C(O{no},C{nc},H{nh})"] += 1

    # Zr6 node grouping: connected components of Zr linked by mu3-O
    parent = {z: z for z in zr}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for o, nzr in o_zr.items():
        if len(nzr) >= 2:
            zs = [i for i, _ in nzr]
            for k in range(1, len(zs)):
                union(zs[0], zs[k])
    comp = defaultdict(list)
    for z in zr:
        comp[find(z)].append(z)
    nodes = [sorted(v) for v in comp.values()]

    summary = {
        "source_cif": str(CIF.relative_to(ROOT)).replace("\\", "/"),
        "source_sha256": sha256(CIF),
        "spacegroup": block.find_value("_symmetry_space_group_name_H-M"),
        "cell": {
            "a": cell.a,
            "b": cell.b,
            "c": cell.c,
            "alpha": cell.alpha,
            "beta": cell.beta,
            "gamma": cell.gamma,
            "volume_A3": round(cell.volume, 3),
        },
        "atom_counts": dict(sorted(Counter(symbols).items())),
        "total_atoms": len(symbols),
        "cif_charge_sum": round(sum(charges), 6),
        "cutoffs_A": {
            "Zr-O": CUT_ZR_O,
            "O-H": CUT_O_H,
            "C-O": CUT_C_O,
            "C-C": CUT_C_C,
            "C-H": CUT_C_H,
        },
        "zr_coordination_number_distribution": dict(sorted(cn_dist.items())),
        "zr_o_bond_length": {
            "n": len(zr_bond),
            "mean": round(float(np.mean(zr_bond)), 4),
            "min": round(float(np.min(zr_bond)), 4),
            "max": round(float(np.max(zr_bond)), 4),
        },
        "oxygen_classes": dict(sorted(counts.items())),
        "carbon_classes": dict(sorted(cclass.items())),
        "zr6_nodes": {"n_nodes": len(nodes), "node_sizes": [len(n) for n in nodes]},
        "interpretation_note": (
            "Connectivity audit only. Cutoffs are bookkeeping cutoffs, not a "
            "force-field definition. Model I is a theoretical RASPA-generated "
            "structure, not an experimental MOF-808 batch."
        ),
    }

    (OUT / "modelI_structure_audit.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    import csv

    with (OUT / "modelI_zr_coordination.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows_zr[0].keys()))
        w.writeheader()
        w.writerows(rows_zr)
    with (OUT / "modelI_bridging_oxygen.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(bridge_rows[0].keys()))
        w.writeheader()
        w.writerows(bridge_rows)

    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
