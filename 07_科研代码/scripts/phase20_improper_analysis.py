#!/usr/bin/env python
"""Phase 20 improper-curve analysis: curvature, symmetry, QM/MM difference.

Reads ``improper_scan_<state>_<tag>.csv`` produced by
``phase20_improper_scan.py collect`` and writes a JSON summary.  It never
invents missing points: if a QM point is absent the fit simply excludes it and
the JSON records how many points were used.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def harmonic_k(rows, key):
    """Least-squares k for E = k * theta^2 over |theta| <= 10 deg (radians)."""
    sel = [(math.radians(r["requested_deviation_deg"]), r[key])
           for r in rows if abs(r["requested_deviation_deg"]) <= 10 and r[key] is not None]
    if len(sel) < 3:
        return None, len(sel)
    num = sum(t * t * e for t, e in sel)
    den = sum(t ** 4 for t, _ in sel)
    return (num / den if den else None), len(sel)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", required=True)
    ap.add_argument("--json", required=True)
    ap.add_argument("--anchor", default=None,
                    help="300 Ry anchor Ha for the +5 deg geometry (optional)")
    args = ap.parse_args(argv)

    with (ROOT / args.csv).open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["requested_deviation_deg"] = float(r["requested_deviation_deg"])
        r["achieved_torsion_deg"] = float(r["achieved_torsion_deg"])
        for k in ("qm_energy_Ha", "qm_relative_kcal", "mm_eptot_kcal",
                  "mm_relative_kcal", "gaff2_improper_term_kcal"):
            r[k] = float(r[k]) if r.get(k) not in (None, "", "None") else None
    rows.sort(key=lambda r: r["requested_deviation_deg"])

    qm_k, qm_n = harmonic_k(rows, "qm_relative_kcal")
    mm_k, mm_n = harmonic_k(rows, "mm_relative_kcal")

    symmetry = []
    by = {r["requested_deviation_deg"]: r for r in rows}
    for d in (5, 10, 15, 20, 25, 30):
        if d in by and -d in by:
            a, b = by[d], by[-d]
            symmetry.append({
                "abs_deviation_deg": d,
                "qm_plus_minus_kcal": (round(a["qm_relative_kcal"] - b["qm_relative_kcal"], 4)
                                       if None not in (a["qm_relative_kcal"],
                                                       b["qm_relative_kcal"]) else None),
                "mm_plus_minus_kcal": (round(a["mm_relative_kcal"] - b["mm_relative_kcal"], 4)
                                       if None not in (a["mm_relative_kcal"],
                                                       b["mm_relative_kcal"]) else None),
            })

    qm_points = [r for r in rows if r["qm_energy_Ha"] is not None]
    meta = {
        "csv": args.csv,
        "n_points": len(rows),
        "n_qm_points": len(qm_points),
        "n_qm_scf_ok": sum(1 for r in qm_points if r.get("qm_scf_converged") == "True"),
        "scan_mode": "RIGID_SCAN_NO_RELAXATION",
        "cutoff_Ry": rows[0].get("cutoff_Ry"),
        "qm_harmonic_k_kcal_mol_rad2": round(qm_k, 2) if qm_k else None,
        "qm_fit_points": qm_n,
        "mm_harmonic_k_kcal_mol_rad2": round(mm_k, 2) if mm_k else None,
        "mm_fit_points": mm_n,
        "mm_over_qm_k": (round(mm_k / qm_k, 3) if qm_k and mm_k else None),
        "symmetry": symmetry,
        "max_abs_symmetry_kcal": (max(abs(s["qm_plus_minus_kcal"]) for s in symmetry
                                      if s["qm_plus_minus_kcal"] is not None)
                                  if any(s["qm_plus_minus_kcal"] is not None
                                         for s in symmetry) else None),
        "minimum_point_deg": (min(qm_points, key=lambda r: r["qm_relative_kcal"])
                              ["requested_deviation_deg"] if qm_points else None),
        "geometry_unchanged_all": all(r.get("geometry_unchanged") == "True" for r in rows),
    }
    if args.anchor:
        anchor = float(args.anchor)
        p5 = by.get(5.0)
        if p5 and p5["qm_energy_Ha"] is not None:
            delta = p5["qm_energy_Ha"] - anchor
            meta["anchor_300Ry_Ha"] = anchor
            meta["anchor_delta_Ha"] = delta
            meta["anchor_delta_kcal"] = round(delta * 627.5094740631, 4)

    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
