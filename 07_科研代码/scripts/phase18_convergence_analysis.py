#!/usr/bin/env python
"""Phase 18 UPA total-energy convergence summary.

Reads the CP2K run summary and reports how the *total energy* of the neutral
UPA c1 single point changes with CUTOFF, REL_CUTOFF, box and basis set.

It deliberately does not compute an interaction energy: E_int convergence can
only be judged on approved complex/host/guest runs, which this phase does not
perform.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HA_TO_KCAL = 627.5094740631
BASE = "03_UPA分子研究/Phase18_UPA_QM/inputs/upa_neutral_c1_energy.inp"
CONV = "03_UPA分子研究/Phase18_UPA_QM/convergence"

LABELS = [
    ("baseline", "CUTOFF=250, REL=80, box=30, TZV2P", BASE),
    ("cutoff_200", "CUTOFF=200", f"{CONV}/cutoff_200/upa_neutral_c1_energy.inp"),
    ("cutoff_300", "CUTOFF=300", f"{CONV}/cutoff_300/upa_neutral_c1_energy.inp"),
    ("rel_60", "REL_CUTOFF=60", f"{CONV}/rel_60/upa_neutral_c1_energy.inp"),
    ("rel_100", "REL_CUTOFF=100", f"{CONV}/rel_100/upa_neutral_c1_energy.inp"),
    ("box_35", "box=35 A", f"{CONV}/box_35/upa_neutral_c1_energy.inp"),
    ("box_40", "box=40 A", f"{CONV}/box_40/upa_neutral_c1_energy.inp"),
    ("basis_tzvp", "TZVP", f"{CONV}/basis_tzvp/upa_neutral_c1_energy.inp"),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", default="04_MOF_MCOF/Phase18_DFT/cp2k_run_summary.json")
    ap.add_argument("--csv", default="04_MOF_MCOF/Phase18_DFT/upa_total_energy_convergence.csv")
    ap.add_argument("--json", default="04_MOF_MCOF/Phase18_DFT/upa_total_energy_convergence.json")
    args = ap.parse_args(argv)
    runs = json.loads((ROOT / args.runs).read_text(encoding="utf-8"))
    by_input = {r["input"]: r for r in runs["runs"]}
    base = by_input.get(BASE)
    base_e = base.get("energy_Ha") if base and base.get("status") == "OK_ENERGY" else None

    rows = []
    for label, note, inp in LABELS:
        rec = by_input.get(inp)
        energy = rec.get("energy_Ha") if rec and rec.get("status") == "OK_ENERGY" else None
        delta = (energy - base_e) if (energy is not None and base_e is not None) else None
        rows.append({
            "label": label, "parameter": note, "input": inp,
            "status": (rec or {}).get("status", "NOT_RUN"),
            "scf_steps": (rec or {}).get("scf_steps"),
            "energy_Ha": energy,
            "delta_vs_baseline_Ha": delta,
            "delta_vs_baseline_kcal_mol": (delta * HA_TO_KCAL) if delta is not None else None,
        })

    dest = ROOT / args.csv
    with dest.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    summary = {
        "phase": 18, "object": "UPA neutral c1 single point (frozen MMFF94s geometry)",
        "ha_to_kcal": HA_TO_KCAL, "baseline_energy_Ha": base_e,
        "rows": rows,
        "e_int_evaluated": False,
        "e_int_note": "E_int convergence (0.5-1.0 kcal/mol) requires approved "
                      "complex/host/guest runs; T1 review is PENDING, so it is NOT_EVALUATED.",
    }
    (ROOT / args.json).write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                  encoding="utf-8")
    for r in rows:
        print(f"{r['label']:<12} {r['status']:<10} E={r['energy_Ha']} "
              f"dE={r['delta_vs_baseline_kcal_mol']}")
    print("E_int convergence: NOT_EVALUATED (no approved fragment runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
