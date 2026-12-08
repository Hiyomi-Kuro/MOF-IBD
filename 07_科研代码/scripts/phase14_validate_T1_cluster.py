#!/usr/bin/env python3
"""Phase 14 - geometry validation of the T1 Zr6 cluster cut.

Checks (no force field, distance bookkeeping only):
  * Zr coordination number (O within 2.55 A)
  * Zr-O bond-length range
  * shortest non-bonded contact
  * acetate C-C cap length and methyl C-H lengths
  * composition vs the T1 target

Writes 04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster_validation.json
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT"
XYZ = OUT / "T1_cluster.xyz"

CUT_ZR_O = 2.55
CUT_C_C = 1.70
CUT_C_H = 1.20


def main() -> None:
    lines = XYZ.read_text(encoding="utf-8").splitlines()
    n = int(lines[0])
    els, xyz = [], []
    for line in lines[2 : 2 + n]:
        p = line.split()
        els.append(p[0])
        xyz.append([float(v) for v in p[1:4]])
    x = np.array(xyz)

    d = np.linalg.norm(x[:, None, :] - x[None, :, :], axis=-1)
    np.fill_diagonal(d, 99.0)

    zr = [i for i, e in enumerate(els) if e == "Zr"]
    ox = [i for i, e in enumerate(els) if e == "O"]
    cc = [i for i, e in enumerate(els) if e == "C"]
    hh = [i for i, e in enumerate(els) if e == "H"]

    cn = {}
    bonds = []
    for i in zr:
        ds = [d[i, j] for j in ox if d[i, j] <= CUT_ZR_O]
        cn[i] = len(ds)
        bonds.extend(ds)

    # shortest contacts by element pair
    pairs = {}
    for a in range(n):
        for b in range(a + 1, n):
            key = "-".join(sorted((els[a], els[b])))
            pairs[key] = min(pairs.get(key, 99.0), float(d[a, b]))

    # acetate C-C: carboxylate C (2 O) to sp3 C (0 O)
    cap_cc = []
    for i in cc:
        nO = sum(1 for j in ox if d[i, j] < 1.45)
        if nO != 2:
            continue
        for j in cc:
            if j == i:
                continue
            nOj = sum(1 for k in ox if d[j, k] < 1.45)
            if nOj == 0 and d[i, j] < CUT_C_C:
                cap_cc.append(float(d[i, j]))
    ch = []
    for i in cc:
        for j in hh:
            if d[i, j] < CUT_C_H:
                ch.append(float(d[i, j]))

    comp = Counter(els)
    report = {
        "file": str(XYZ.relative_to(ROOT)).replace("\\", "/"),
        "total_atoms": n,
        "composition": dict(sorted(comp.items())),
        "expected_composition": {"Zr": 6, "O": 32, "C": 18, "H": 28},
        "composition_matches_T1": dict(sorted(comp.items()))
        == {"C": 18, "H": 28, "O": 32, "Zr": 6},
        "zr_coordination_numbers": sorted(cn.values()),
        "all_zr_cn_8": all(v == 8 for v in cn.values()),
        "zr_o_bonds": {
            "n": len(bonds),
            "min": round(min(bonds), 4),
            "max": round(max(bonds), 4),
            "mean": round(float(np.mean(bonds)), 4),
        },
        "shortest_contacts_A": {k: round(v, 3) for k, v in sorted(pairs.items())},
        "acetate_C_C_bonds_A": [round(v, 4) for v in sorted(cap_cc)],
        "methyl_C_H_bonds_A": [round(v, 4) for v in sorted(ch)],
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
    }
    (OUT / "T1_cluster_validation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
