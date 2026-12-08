#!/usr/bin/env python
"""Phase 16 T1 structural-chemistry review packet (no approval).

Rebuilds the human-review packet for T1_v1/v2/v3, adds the Phase 16 methyl
torsion audit, the BTC-edge feasibility/candidate assessment, and a blank
review form.  The status is intentionally STRUCTURE_CHEMISTRY_REVIEW_PENDING.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet"
V1 = ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz"
V2 = ROOT / "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz"
V3 = OUT / "T1_v3_candidate.xyz"
CIF = (ROOT / "04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF"
       / "SI-structures/01 periodic MOF-808 models/I.cif")
BTC = OUT / "BTC_edge/T1_BTC_edge_candidate.xyz"
BTC_JSON = OUT / "BTC_edge/T1_BTC_edge_build.json"

CUT = {tuple(sorted(k)): v for k, v in {
    ("Zr", "O"): 2.45, ("Zr", "Zr"): 3.90, ("Zr", "C"): 2.90, ("Zr", "H"): 2.60,
    ("C", "O"): 1.65, ("C", "C"): 1.75, ("C", "H"): 1.25, ("O", "H"): 1.15,
    ("H", "H"): 1.10,
}.items()}


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": np.array([float(p[1]), float(p[2]), float(p[3])])})
    return atoms


def nbrs(atoms):
    out = [set() for _ in atoms]
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            c = CUT.get(tuple(sorted((atoms[i]["element"], atoms[j]["element"]))))
            if c and np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]) <= c:
                out[i].add(j)
                out[j].add(i)
    return out


def roles(atoms, nbr):
    r = {}
    for i, a in enumerate(atoms):
        el = a["element"]
        ns = nbr[i]
        nel = lambda e: sum(1 for k in ns if atoms[k]["element"] == e)
        if el == "Zr":
            r[i] = "Zr_node"
        elif el == "O":
            if nel("Zr") == 3 and nel("H") == 1:
                r[i] = "mu3_OH"
            elif nel("Zr") == 3:
                r[i] = "mu3_O"
            elif nel("Zr") in (1, 2) and nel("C") == 1:
                r[i] = "carboxylate_O"
            else:
                r[i] = "other_O"
        elif el == "C":
            if nel("O") == 2 and nel("H") == 1:
                r[i] = "formate_C"
            elif nel("O") == 2 and nel("C") == 1:
                r[i] = "acetate_carboxyl_C"
            elif nel("C") == 1 and nel("H") == 3:
                r[i] = "acetate_methyl_C"
            else:
                r[i] = "other_C"
        elif el == "H":
            heavy = [k for k in ns if atoms[k]["element"] != "H"]
            if len(heavy) == 1 and atoms[heavy[0]]["element"] == "C":
                r[i] = "C_H"
            elif len(heavy) == 1 and atoms[heavy[0]]["element"] == "O":
                r[i] = "O_H"
            else:
                r[i] = "H_other"
    return r


def angle(a, b, c):
    v1, v2 = a - b, c - b
    co = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    return math.degrees(math.acos(max(-1.0, min(1.0, co))))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    atoms = read_xyz(V3)
    nbr = nbrs(atoms)
    role = roles(atoms, nbr)
    counts = defaultdict(int)
    for v in role.values():
        counts[v] += 1

    v1 = read_xyz(V1)
    v2 = read_xyz(V2)
    disp13 = [float(np.linalg.norm(atoms[i]["xyz"] - v1[i]["xyz"])) for i in range(len(atoms))]
    disp23 = [float(np.linalg.norm(atoms[i]["xyz"] - v2[i]["xyz"])) for i in range(len(atoms))]

    # atom table
    with open(OUT / "T1_atom_table.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["atom_index", "element", "role", "x", "y", "z", "n_neighbours",
                    "neighbours", "disp_v1_to_v3_A", "disp_v2_to_v3_A"])
        for a in atoms:
            i = a["index"]
            w.writerow([i, a["element"], role[i], *[f"{x:.6f}" for x in a["xyz"]],
                        len(nbr[i]), ";".join(str(j) for j in sorted(nbr[i])),
                        f"{disp13[i]:.6f}", f"{disp23[i]:.6f}"])

    # coordination
    coord = []
    for i, a in enumerate(atoms):
        if a["element"] != "Zr":
            continue
        os_ = sorted([j for j in nbr[i] if atoms[j]["element"] == "O"],
                     key=lambda j: np.linalg.norm(a["xyz"] - atoms[j]["xyz"]))
        coord.append({"zr_index": i, "n_O": len(os_),
                      "zr_o_A": ";".join(f"{np.linalg.norm(a['xyz']-atoms[j]['xyz']):.4f}" for j in os_),
                      "o_indices": ";".join(map(str, os_)),
                      "o_roles": ";".join(role[j] for j in os_),
                      "mean_Zr_O_A": round(float(np.mean([np.linalg.norm(a["xyz"]-atoms[j]["xyz"]) for j in os_])), 4)})
    with open(OUT / "T1_coordination_table.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(coord[0].keys()))
        w.writeheader()
        w.writerows(coord)

    # charge accounting
    nzr, no, noh = counts["Zr_node"], counts["mu3_O"], counts["mu3_OH"]
    nform, nacet = counts["formate_C"], counts["acetate_carboxyl_C"]
    formal = 4 * nzr - 2 * no - noh - nform - nacet
    charge = [
        ("Zr(IV)", nzr, 4, 4 * nzr), ("mu3-O(2-)", no, -2, -2 * no),
        ("mu3-OH(-)", noh, -1, -noh), ("formate HCOO(-)", nform, -1, -nform),
        ("acetate CH3COO(-) cap", nacet, -1, -nacet), ("TOTAL", "", "", formal),
    ]
    with open(OUT / "T1_charge_accounting.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["fragment", "count", "unit_charge", "subtotal"])
        w.writerows(charge)

    # bonds
    bonds = []
    for i in range(len(atoms)):
        for j in nbr[i]:
            if j > i:
                bonds.append((i, j))
    stats = {}
    for label, pair in [("Zr-O", ("Zr", "O")), ("C-O", ("C", "O")), ("C-C", ("C", "C")),
                        ("C-H", ("C", "H")), ("O-H", ("O", "H")), ("Zr-Zr", ("Zr", "Zr"))]:
        vals = [float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"])) for i, j in bonds
                if tuple(sorted((atoms[i]["element"], atoms[j]["element"]))) == tuple(sorted(pair))]
        stats[label] = vals
    with open(OUT / "T1_bond_lengths.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["bond_type", "n", "min_A", "max_A", "mean_A", "values_A"])
        for label, vals in stats.items():
            w.writerow([label, len(vals), round(min(vals), 4), round(max(vals), 4),
                        round(sum(vals) / len(vals), 4), ";".join(f"{v:.4f}" for v in vals)])

    # carboxylate modes
    modes = []
    for i, a in enumerate(atoms):
        if role[i] not in ("formate_C", "acetate_carboxyl_C"):
            continue
        os_ = [j for j in nbr[i] if atoms[j]["element"] == "O"]
        zr_counts = [sum(1 for k in nbr[j] if atoms[k]["element"] == "Zr") for j in os_]
        modes.append({"c_index": i, "c_role": role[i], "o_indices": ";".join(map(str, os_)),
                      "zr_counts_per_O": ";".join(map(str, zr_counts)),
                      "coordination_pattern": "|".join(map(str, zr_counts)),
                      "all_O_zr_total": sum(zr_counts)})
    with open(OUT / "T1_carboxylate_modes.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(modes[0].keys()))
        w.writeheader()
        w.writerows(modes)

    # Zr-Zr
    zr = [i for i, a in enumerate(atoms) if a["element"] == "Zr"]
    zpairs = []
    for ia in range(len(zr)):
        for ib in range(ia + 1, len(zr)):
            i, j = zr[ia], zr[ib]
            shared = [k for k in (nbr[i] & nbr[j]) if atoms[k]["element"] == "O"]
            zpairs.append({"i": i, "j": j,
                           "distance_A": round(float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"])), 4),
                           "n_bridging_O": len(shared),
                           "bridging_O_roles": ";".join(role[k] for k in shared)})
    with open(OUT / "T1_zr_zr_pairs.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(zpairs[0].keys()))
        w.writeheader()
        w.writerows(zpairs)

    # methyl geometry v1/v2/v3
    methyls = [(i, sorted(k for k in nbr[i] if atoms[k]["element"] == "C")[0],
                sorted(k for k in nbr[i] if atoms[k]["element"] == "H"))
               for i, a in enumerate(atoms)
               if role[i] == "acetate_methyl_C"]
    with open(OUT / "T1_methyl_geometry.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["model", "methyl_C", "carboxyl_C", "H_indices", "H_C_C_deg", "H_C_H_deg", "C_H_A"])
        for tag, model in (("v1", v1), ("v2", v2), ("v3", atoms)):
            for m, c, hs in methyls:
                hcc = [round(angle(model[h]["xyz"], model[m]["xyz"], model[c]["xyz"]), 2) for h in hs]
                hch = [round(angle(model[hs[a]]["xyz"], model[m]["xyz"], model[hs[b]]["xyz"]), 2)
                       for a in range(3) for b in range(a + 1, 3)]
                ch = [round(float(np.linalg.norm(model[h]["xyz"] - model[m]["xyz"])), 3) for h in hs]
                w.writerow([tag, m, c, ";".join(map(str, hs)), ";".join(map(str, hcc)),
                            ";".join(map(str, hch)), ";".join(map(str, ch))])

    # source SHAs
    sources = [
        ("Yang2021 Model I CIF", CIF),
        ("T1_v1 (Phase 14)", V1),
        ("T1_v2 (Phase 15 candidate)", V2),
        ("T1_v3 (Phase 16 candidate)", V3),
        ("T1_BTC_edge (Phase 16 optional candidate)", BTC),
    ]
    with open(OUT / "T1_source_sha256.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["item", "relative_path", "sha256", "bytes"])
        for name, p in sources:
            w.writerow([name, str(p.relative_to(ROOT)).replace("\\", "/"), sha(p), p.stat().st_size])

    # BTC edge geometry check
    btc_check = None
    if BTC.exists():
        batoms = read_xyz(BTC)
        bnbr = nbrs(batoms)
        # added atoms are the last 17 in the builder's ordering
        added = set(range(len(batoms) - 17, len(batoms)))
        rows = []
        for i in sorted(added):
            for j in range(len(batoms) - 17):
                if j in bnbr[i] or (bnbr[i] & bnbr[j]):
                    continue
                d = float(np.linalg.norm(batoms[i]["xyz"] - batoms[j]["xyz"]))
                rs = {"H": 1.20, "C": 1.70, "O": 1.52, "Zr": 1.75}[batoms[i]["element"]] + \
                     {"H": 1.20, "C": 1.70, "O": 1.52, "Zr": 1.75}[batoms[j]["element"]]
                rows.append({"added_atom": i, "added_element": batoms[i]["element"],
                             "t1_atom": j, "t1_element": batoms[j]["element"],
                             "distance_A": round(d, 4), "vdw_sum_A": round(rs, 3),
                             "ratio": round(d / rs, 4)})
        rows.sort(key=lambda r: r["ratio"])
        btc_check = {"n_added_atoms": len(added), "n_nonbonded_pairs": len(rows),
                     "min_ratio": rows[0]["ratio"], "worst": rows[0],
                     "n_severe_ratio_lt_0_75": sum(1 for r in rows if r["ratio"] < 0.75),
                     "n_moderate_ratio_lt_0_85": sum(1 for r in rows if r["ratio"] < 0.85)}
        (OUT / "BTC_edge/T1_BTC_edge_geometry_check.json").write_text(
            json.dumps({"summary": btc_check, "contact_rows": rows[:40]}, indent=2, ensure_ascii=False),
            encoding="utf-8")

    # review form
    questions = [
        "T1 是否代表合理的 MOF-808 Zr6 节点？",
        "乙酸帽（acetate cap）作为 BTC 连接子的截断是否可以接受？",
        "是否需要 BTC 扩展片段（T1_BTC_edge）作为补充模型？",
        "T1_v3 的甲基氢修正（109.47°/1.09 A，修正后的扭转选择）是否合理？",
        "Zr(IV)/闭壳层单线态（charge 0, multiplicity 1）假设是否合理？",
        "是否允许 T1 用于局部 UPA 相互作用计算（不是周期吸附/载药）？",
        "是否需要完整 DFT 几何优化/频率后才能批准？",
    ]
    with open(OUT / "T1_review_form.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["item", "question", "reviewer_decision", "reviewer_name", "reviewer_date", "comments"])
        for k, q in enumerate(questions, 1):
            w.writerow([k, q, "PENDING", "", "", ""])

    review_md = ["# Phase 16｜T1 结构化学人工审查表", "",
                 "**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`",
                 "**批准：** `NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST`", "",
                 "本表只提供审查问题与证据入口；不伪造审核者姓名、签字或批准状态。", "",
                 "| # | 审查问题 | 决定（PENDING / ACCEPT / REJECT / CONDITIONAL） | 审核者 | 日期 | 意见 |",
                 "|---:|---|---|---|---|---|"]
    for k, q in enumerate(questions, 1):
        review_md.append(f"| {k} | {q} | **PENDING** | | | |")
    review_md += ["", "## 证据入口", "",
                  "- `T1_geometry_audit_phase16.json`、`T1_methyl_scan_phase16.csv`",
                  "- `T1_methyl_geometry.csv`、`T1_atom_table.csv`、`T1_coordination_table.csv`",
                  "- `T1_charge_accounting.csv`、`T1_bond_lengths.csv`、`T1_carboxylate_modes.csv`",
                  "- `T1_v2_v3_methyl_comparison.csv`、`T1_atom_displacements_phase16.csv`",
                  "- `BTC_edge/T1_BTC_edge_build.json`、`BTC_edge/T1_BTC_edge_geometry_check.json`",
                  "- `DFT_inputs_and_diagnostics.md`", "",
                  "## 审核边界", "",
                  "- 审核者必须独立判断；本阶段不因为 v3 几何更合理就自动批准。",
                  "- 未签字前，T1 不得用于正式 UPA 吸附能、载药量或周期 MD。"]
    (OUT / "T1_review_form.md").write_text("\n".join(review_md) + "\n", encoding="utf-8")

    # README index
    readme = """# Phase 16 T1 review packet

**Status:** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`  
**Approval:** `NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST`

This packet regenerates and extends the Phase 15 T1 review packet.  It keeps
T1_v1 and T1_v2 byte-for-byte, adds T1_v3 (corrected methyl-H torsion objective)
and an optional T1_BTC_edge candidate.  Nothing here is an approval.

## Files

| File | Content |
|---|---|
| `T1_atom_table.csv` | 84 atoms of T1_v3: element, role, coordinates, neighbours, v1/v2 displacements |
| `T1_coordination_table.csv` | six Zr, eight O each, Zr-O distances and O roles |
| `T1_charge_accounting.csv` | formal-charge accounting (0) |
| `T1_bond_lengths.csv` | Zr-O / C-O / C-C / C-H / O-H / Zr-Zr statistics |
| `T1_carboxylate_modes.csv` | 12 carboxylates, each O-Zr count |
| `T1_zr_zr_pairs.csv` | 15 Zr-Zr pairs and bridging O |
| `T1_methyl_geometry.csv` | v1/v2/v3 H-C-C, H-C-H, C-H |
| `T1_methyl_scan_phase16.csv` | 6 methyls x 24 torsions, all contacts |
| `T1_v2_v3_methyl_comparison.csv` | v2 vs v3 chosen torsion and clearances |
| `T1_nonbonded_contacts_phase16.csv` | whole-cluster 1-4+ contacts |
| `T1_atom_displacements_phase16.csv` | v1->v2, v1->v3, v2->v3 per atom |
| `T1_geometry_audit_phase16.json` | audit summary and SHA-256 |
| `T1_v3_candidate.xyz` | candidate with corrected methyl-H torsion |
| `T1_source_sha256.csv` | CIF, v1, v2, v3, BTC-edge SHAs |
| `T1_review_form.md` / `.csv` | blank human review form |
| `BTC_edge/` | optional BTC-edge candidate + build/check JSON |
| `DFT_inputs_and_diagnostics.md` | input/method audit pointers |

## Boundary

T1 is a geometric cut from the theoretical Yang 2021 Model I cell, not an
experimental MOF-808 crystal.  The acetate cap is not a BTC linker.  T1_v3 has
no DFT optimisation, no frequency, no BSSE and no human sign-off.
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    summary = {
        "n_atoms": len(atoms),
        "role_counts": dict(sorted(counts.items())),
        "formal_charge_sum": formal,
        "n_zr_cn": [r["n_O"] for r in coord],
        "bond_stats": {k: {"n": len(v), "min": round(min(v), 4), "max": round(max(v), 4),
                           "mean": round(sum(v) / len(v), 4)} for k, v in stats.items()},
        "max_displacement_v1_to_v3_A": round(max(disp13), 4),
        "max_displacement_v2_to_v3_A": round(max(disp23), 4),
        "heavy_atom_max_displacement_v1_to_v3_A": round(max(disp13[i] for i, a in enumerate(atoms) if a["element"] != "H"), 6),
        "btc_edge": btc_check,
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
    }
    (OUT / "T1_packet_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
