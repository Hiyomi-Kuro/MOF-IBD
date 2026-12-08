#!/usr/bin/env python
"""Phase 17 non-bonded contact threshold sensitivity for the T1 cluster.

Phase 16 used one fixed radius set:

    H 1.20, C 1.70, N 1.55, O 1.52, F 1.47, Zr 1.75 A

and the ratios 0.75 (severe) / 0.85 (moderate) as if they were universal.  They
are not: 0.75/0.85 are practical screening ratios, not a chemical law.  Zr has no
Bondi vdW radius at all; transition-metal radii differ between tabulations.

This script:

  * documents the provenance of each radius;
  * tests several defensible radius schemes, including Zr = 1.75 / 2.00 / 2.10 A
    and a "no Zr vdW" scheme where Zr contacts are judged only by absolute
    distance and by coordination chemistry;
  * reports absolute and normalised distances for every short contact;
  * shows which contacts change classification between schemes;
  * treats the 48 Zr-O coordination bonds as coordination chemistry, not as
    vdW clashes (excluded from the non-bonded test and reported separately).

Outputs: 04_MOF_MCOF/Phase17_T1_review_packet/
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict, deque
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
V3 = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet" / "T1_v3_candidate.xyz"
V4 = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet" / "T1_phase17_joint_candidate.xyz"
OUT = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet"

BOND_MAX = {("O", "Zr"): 2.45, ("C", "O"): 1.45, ("C", "C"): 1.65,
            ("C", "H"): 1.15, ("H", "O"): 1.05}

SCHEMES = {
    "phase16_alvarez_1p75": {
        "source": ("Bondi 1964 for H/C/N/O/F; Zr 1.75 A is the Phase 16 working "
                   "transition-metal value. Not a Bondi value."),
        "radii": {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zr": 1.75},
    },
    "zr_2p00_pyykko_style": {
        "source": ("Bondi 1964 for H/C/N/O/F; Zr 2.00 A, a common Pyykko-style "
                   "transition-metal tabulation. Approximate screening value."),
        "radii": {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zr": 2.00},
    },
    "zr_2p10_upper_bound": {
        "source": ("Bondi 1964 for H/C/N/O/F; Zr 2.10 A upper-bound screening value "
                   "to test Zr-radius sensitivity."),
        "radii": {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47, "Zr": 2.10},
    },
    "no_zr_vdw": {
        "source": ("Bondi 1964 for H/C/N/O/F; Zr excluded from the vdW ratio. Zr "
                   "contacts are judged by absolute distance and coordination chemistry."),
        "radii": {"H": 1.20, "C": 1.70, "N": 1.55, "O": 1.52, "F": 1.47},
    },
}


def read_xyz(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append({"index": len(atoms), "element": p[0],
                      "xyz": np.array([float(p[1]), float(p[2]), float(p[3])], dtype=float)})
    return atoms


def bond_graph(atoms):
    nbr = [set() for _ in atoms]
    bonds = []
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            c = BOND_MAX.get(tuple(sorted((atoms[i]["element"], atoms[j]["element"]))))
            if c and np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]) <= c:
                nbr[i].add(j); nbr[j].add(i)
                bonds.append((i, j))
    return nbr, bonds


def path_length(nbr, i, j, maxlen=3):
    if i == j:
        return 0
    seen = {i}; q = deque([(i, 0)])
    while q:
        node, depth = q.popleft()
        if depth >= maxlen:
            continue
        for k in nbr[node]:
            if k == j:
                return depth + 1
            if k not in seen:
                seen.add(k); q.append((k, depth + 1))
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    summaries = {}
    coordination_rows = []
    for tag, path in (("v3", V3), ("phase17_joint", V4)):
        atoms = read_xyz(path)
        nbr, bonds = bond_graph(atoms)
        # Zr-O coordination list (chemistry, not vdW)
        if tag == "phase17_joint":
            for i, j in bonds:
                if {atoms[i]["element"], atoms[j]["element"]} == {"Zr", "O"}:
                    coordination_rows.append({
                        "zr_atom": i if atoms[i]["element"] == "Zr" else j,
                        "o_atom": j if atoms[i]["element"] == "Zr" else i,
                        "distance_A": round(float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"])), 4),
                        "judgement": "COORDINATION_BOND_NOT_VDW_CLASH",
                    })
        # collect all 1-4+ contacts up to 4.2 A
        pairs = []
        for i in range(len(atoms)):
            for j in range(i + 1, len(atoms)):
                if path_length(nbr, i, j, 3) is not None:
                    continue
                d = float(np.linalg.norm(atoms[i]["xyz"] - atoms[j]["xyz"]))
                if d <= 4.2:
                    pairs.append((i, j, d))
        scheme_counts = {}
        for name, spec in SCHEMES.items():
            radii = spec["radii"]
            sub = []
            for i, j, d in pairs:
                ei, ej = atoms[i]["element"], atoms[j]["element"]
                if ei not in radii or ej not in radii:
                    sub.append({"atom_i": i, "elem_i": ei, "atom_j": j, "elem_j": ej,
                                "distance_A": round(d, 4), "ratio": None,
                                "severe": False, "moderate": False,
                                "zr_contact_absolute_only": True})
                    continue
                rs = radii[ei] + radii[ej]
                ratio = d / rs
                sub.append({"atom_i": i, "elem_i": ei, "atom_j": j, "elem_j": ej,
                            "distance_A": round(d, 4), "vdw_sum_A": round(rs, 3),
                            "ratio": round(ratio, 4),
                            "severe": bool(ratio < 0.75), "moderate": bool(ratio < 0.85),
                            "zr_contact_absolute_only": False})
            scheme_counts[name] = {
                "n_contacts_le_4p2A": len(pairs),
                "n_severe_lt_0p75": sum(1 for r in sub if r["severe"]),
                "n_moderate_lt_0p85": sum(1 for r in sub if r["moderate"]),
                "n_zr_contacts_absolute_only": sum(1 for r in sub if r["zr_contact_absolute_only"]),
                "worst_ratio": min((r["ratio"] for r in sub if r["ratio"] is not None),
                                   default=None),
                "worst": min((r for r in sub if r["ratio"] is not None),
                             key=lambda r: r["ratio"], default=None),
            }
            for r in sub:
                r.update({"model": tag, "scheme": name, "radius_source": spec["source"]})
                rows.append(r)
        summaries[tag] = scheme_counts

    # classification changes across schemes for the same pair
    changes = []
    by_pair = defaultdict(dict)
    for r in rows:
        key = (r["model"], r["atom_i"], r["atom_j"])
        by_pair[key][r["scheme"]] = r["ratio"]
    for (model, i, j), ratios in by_pair.items():
        valid = {k: v for k, v in ratios.items() if v is not None}
        if len(valid) < 2:
            continue
        lo, hi = min(valid.values()), max(valid.values())
        if lo < 0.85 <= hi or lo < 0.75 <= hi:
            changes.append({"model": model, "atom_i": i, "atom_j": j,
                            "ratios": valid, "min": round(lo, 4), "max": round(hi, 4),
                            "classification_changes": True})

    fieldnames = ["model", "scheme", "atom_i", "elem_i", "atom_j", "elem_j", "distance_A",
                  "vdw_sum_A", "ratio", "severe", "moderate", "zr_contact_absolute_only",
                  "radius_source"]
    with (OUT / "T1_contact_threshold_sensitivity.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    with (OUT / "T1_zr_o_coordination_not_vdw.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["zr_atom", "o_atom", "distance_A", "judgement"])
        w.writeheader(); w.writerows(coordination_rows)

    summary = {
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "thresholds": {
            "severe": 0.75, "moderate": 0.85,
            "interpretation": ("Practical screening ratios for short non-bonded contacts. "
                               "They are NOT a universal chemical law and do not by themselves "
                               "prove a steric clash."),
        },
        "radius_sources": {k: v["source"] for k, v in SCHEMES.items()},
        "zr_radius_boundary": (
            "Zr has no Bondi vdW radius. Values ~1.75-2.10 A are screening choices, not a "
            "measured Zr vdW radius. The 48 Zr-O contacts are coordination bonds and are "
            "judged chemically, not by vdW overlap."),
        "schemes": summaries,
        "n_contacts_with_scheme_dependent_classification": len(changes),
        "scheme_dependent_contacts": changes[:50],
        "boundary": ("Only the T1_acetate node cluster is tested. This does not audit the "
                     "periodic MOF-808 pore or any host-guest contact."),
    }
    (OUT / "T1_contact_threshold_sensitivity.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
