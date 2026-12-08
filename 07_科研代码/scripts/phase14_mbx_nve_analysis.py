#!/usr/bin/env python3
"""Phase 14 P2-C: parse an MBX/LAMMPS NVE log and report energy drift.

Reads the thermo table (Step Time Temp PotEng KinEng TotEng) and reports
max deviation, linear drift, and drift per atom per ps.  No fitting to
physical models; pure bookkeeping.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "05_载药计算/Phase14_Mbpol_MBX/run01_water3_nve"


def main() -> None:
    lines = (RUN / "log.lammps").read_text(errors="replace").splitlines()
    rows = []
    started = False
    for ln in lines:
        s = ln.split()
        if len(s) == 6 and s[0].isdigit() and s[5].replace(".", "").replace("-", "").isdigit():
            rows.append([float(v) for v in s])
            started = True
        elif started and not s:
            pass
    if not rows:
        raise SystemExit("no thermo rows found")
    arr = np.array(rows)
    step, time_fs, temp, pe, ke, etot = arr.T
    e0 = etot[0]
    dev = etot - e0
    slope = np.polyfit(time_fs, etot, 1)[0]  # kcal/mol per fs
    n_atoms = 9
    report = {
        "run": str(RUN.relative_to(ROOT)).replace("\\", "/"),
        "n_steps": int(step[-1]),
        "time_fs": float(time_fs[-1]),
        "n_atoms": n_atoms,
        "E_total_first_kcal_per_mol": round(float(etot[0]), 6),
        "E_total_last_kcal_per_mol": round(float(etot[-1]), 6),
        "max_abs_deviation_kcal_per_mol": round(float(np.max(np.abs(dev))), 6),
        "linear_drift_kcal_per_mol_per_ps": round(float(slope * 1000), 5),
        "drift_per_atom_kcal_per_mol_per_ps": round(float(slope * 1000 / n_atoms), 6),
        "temperature_first_last_K": [round(float(temp[0]), 2), round(float(temp[-1]), 2)],
        "temperature_min_max_K": [round(float(temp.min()), 2), round(float(temp.max()), 2)],
        "note": (
            "3-water MB-pol cluster, NVE, 0.5 fs, non-periodic, MBX cutoff 100 A. "
            "Machinery/energy-conservation test only."
        ),
    }
    (RUN / "nve_energy_drift.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
