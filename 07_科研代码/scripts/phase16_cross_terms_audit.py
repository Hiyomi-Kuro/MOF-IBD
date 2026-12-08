#!/usr/bin/env python
"""Phase 16 UPA-MOF cross-term risk table (no production parameters).

Reads the Phase 16 parmed-extracted UPA GAFF2 LJ data and combines it with the
Phase 13 verified MOF-808 types using Lorentz-Berthelot as a *candidate* rule.
It deliberately does not produce a production force field: no DFT reference
UPA-Zr6 interaction exists yet, and GAFF/GAFF2/CM5/AM1-BCC are not the same
parameter or charge system.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPA_JSON = ROOT / "03_UPA分子研究" / "Phase16_UPA_ForceField" / "UPA_LJ_by_atom.json"
OUT = ROOT / "05_载药计算"

UPA = json.loads(UPA_JSON.read_text(encoding="utf-8"))
MOF = {
    "Zr": {"sigma": 2.7830, "epsilon": 0.0690},
    "c": {"sigma": 3.4000, "epsilon": 0.0860},
    "c2": {"sigma": 3.4000, "epsilon": 0.0860},
    "ca": {"sigma": 3.4000, "epsilon": 0.0860},
    "ha": {"sigma": 2.6000, "epsilon": 0.0150},
    "ho": {"sigma": 2.4214, "epsilon": 0.0150},
    "o1": {"sigma": 2.9600, "epsilon": 0.2100},
    "o2": {"sigma": 2.9600, "epsilon": 0.2100},
    "oh": {"sigma": 2.9600, "epsilon": 0.2100},
    "o": {"sigma": 2.9600, "epsilon": 0.2100},
}
UPA_TYPES = {k: v for k, v in UPA["summary"]["neutral"]["types"].items()
             if k in ("o", "n", "na", "nd", "ns", "f", "hn", "ha", "h4", "hc",
                      "h1", "c", "c3", "c5", "cc", "cd")}
PAIRS = [
    ("Zr", "o"), ("Zr", "n"), ("Zr", "na"), ("Zr", "nd"), ("Zr", "ns"), ("Zr", "f"),
    ("Zr", "hn"), ("Zr", "ha"), ("Zr", "c"), ("Zr", "cc"),
    ("o1", "hn"), ("o1", "ha"), ("o1", "o"), ("oh", "o"), ("oh", "hn"),
    ("c", "o"), ("ca", "o"), ("ha", "o"), ("c2", "hn"),
]


def main():
    rows = []
    for m, u in PAIRS:
        ms, me = MOF[m]["sigma"], MOF[m]["epsilon"]
        us, ue = UPA_TYPES[u]["sigma"], UPA_TYPES[u]["epsilon"]
        rows.append({
            "mof_type": m, "upa_type": u,
            "mof_sigma_A": ms, "mof_epsilon": me,
            "upa_sigma_A": us, "upa_epsilon": ue,
            "sigma_LB_A": round(0.5 * (ms + us), 4),
            "epsilon_LB_kcal": round(math.sqrt(me * ue), 6),
            "sigma_geom_A": round(math.sqrt(ms * us), 4),
            "epsilon_arith_kcal": round(0.5 * (me + ue), 6),
            "note": "",
        })
    rows.append({
        "mof_type": "Zr", "upa_type": "water_O(TIP4P-Ew)",
        "mof_sigma_A": 2.783, "mof_epsilon": 0.069,
        "upa_sigma_A": 3.16435, "upa_epsilon": 0.16275,
        "sigma_LB_A": round(0.5 * (2.783 + 3.16435), 4),
        "epsilon_LB_kcal": round(math.sqrt(0.069 * 0.16275), 6),
        "sigma_geom_A": round(math.sqrt(2.783 * 3.16435), 4),
        "epsilon_arith_kcal": round(0.5 * (0.069 + 0.16275), 6),
        "note": "validated against Phase 13 pair_coeff 1 12 0.105970515 2.973675",
    })
    with open(OUT / "Phase16_cross_terms_risk_table.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    summary = {
        "source": {
            "UPA": "GAFF2/AM1-BCC Phase 15 prmtop (parmed extraction)",
            "MOF": "Pan et al. 2025 SI / author repository, Phase 13 106/106 verified",
            "water": "TIP4P-Ew (Phase 13 branch)",
            "mixing": "Lorentz-Berthelot arithmetic sigma / geometric epsilon (candidate only)",
        },
        "charge_models": {
            "UPA": "AM1-BCC (neutral 1e-6; N9+ 0.996; N17+ 0.997002)",
            "MOF": "CM5 (Frank 2024 / Pan 2025); ligand GAFF, Zr LJ UFF, Zr bonded GA-fitted",
        },
        "key_risks": [
            "GAFF (MOF ligand) vs GAFF2 (UPA) are not the same parameter set.",
            "MOF CM5 and UPA AM1-BCC are different charge models; no joint validation.",
            "Zr is UFF-derived LJ plus GA-fitted bonded terms; Zr-O/N/F cross terms are unvalidated.",
            "A +1 UPA (N9+) in a neutral MOF requires a counterion or neutralizing background.",
            "Lorentz-Berthelot is a candidate, not a validated rule for Zr-O/N or H-bond donor H.",
            "No DFT reference UPA-Zr6 interaction energy exists yet; no LJ fit is justified.",
        ],
        "decision": "NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD",
    }
    (OUT / "Phase16_cross_terms_risk_table.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"n_rows": len(rows), "decision": summary["decision"]}, indent=2))


if __name__ == "__main__":
    main()
