#!/usr/bin/env python
"""Phase 21 improper-curve analysis with an explicit physical fit definition.

The Phase 20 report called ``E = a * theta**2`` a harmonic force constant even
though the curve is not symmetric about theta = 0 and its minimum is not at
theta = 0.  Phase 21 fits the full local quadratic

    E(theta) = c + b*theta + a*theta**2          (theta in radians)

and reports the coefficients, the vertex ``theta0 = -b/(2a)``, the minimum
energy, R^2, RMSE and every residual.  If the traditional form

    E = E0 + 1/2 * k * (theta - theta0)**2

is used, then ``k = 2a``.  No coefficient from this fit is written back into a
GAFF2 frcmod; the fit is a diagnostic of the local PES shape only.

Only rows with ``qm_valid`` / ``mm_valid`` true enter the corresponding fit and
the corresponding minimum.  Phase 20 original files are never modified.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _solve3(matrix, vector):
    """Gaussian elimination for a 3x3 system (no numpy dependency)."""
    a = [list(map(float, row)) + [float(vector[i])] for i, row in enumerate(matrix)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-14:
            return None
        a[col], a[pivot] = a[pivot], a[col]
        for r in range(col + 1, 3):
            factor = a[r][col] / a[col][col]
            for c in range(col, 4):
                a[r][c] -= factor * a[col][c]
    x = [0.0, 0.0, 0.0]
    for r in (2, 1, 0):
        x[r] = (a[r][3] - sum(a[r][c] * x[c] for c in range(r + 1, 3))) / a[r][r]
    return x


def fit_quadratic(points, max_abs_deg: float = 10.0) -> dict:
    """Fit E = c + b*theta + a*theta^2 to (theta_deg, E) points.

    ``points`` may contain ``None`` energies; those are skipped.  Only points
    with ``abs(theta_deg) <= max_abs_deg`` are used.
    """
    sel = [(math.radians(d), e) for d, e in points
           if e is not None and abs(d) <= max_abs_deg]
    if len(sel) < 3:
        return {"n_points": len(sel), "usable": False,
                "reason": "fewer than 3 valid points in the fit window"}
    n = len(sel)
    s0 = n
    s1 = sum(t for t, _ in sel)
    s2 = sum(t * t for t, _ in sel)
    s3 = sum(t ** 3 for t, _ in sel)
    s4 = sum(t ** 4 for t, _ in sel)
    r0 = sum(e for _, e in sel)
    r1 = sum(t * e for t, e in sel)
    r2 = sum(t * t * e for t, e in sel)
    coeff = _solve3([[s0, s1, s2], [s1, s2, s3], [s2, s3, s4]], [r0, r1, r2])
    if coeff is None:
        return {"n_points": n, "usable": False, "reason": "singular normal equations"}
    c, b, a = coeff
    residuals = []
    ss_res = 0.0
    for theta, e in sel:
        pred = c + b * theta + a * theta * theta
        residuals.append({"theta_deg": round(math.degrees(theta), 6),
                          "observed": e, "predicted": pred,
                          "residual": e - pred})
        ss_res += (e - pred) ** 2
    mean = sum(e for _, e in sel) / n
    ss_tot = sum((e - mean) ** 2 for _, e in sel)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    vertex_rad = -b / (2.0 * a) if abs(a) > 1e-14 else None
    vertex_energy = (c - b * b / (4.0 * a)) if abs(a) > 1e-14 else None
    return {
        "usable": True,
        "model": "E(theta) = c + b*theta + a*theta^2 (theta in radians)",
        "n_points": n,
        "fit_window_abs_deg": max_abs_deg,
        "fit_range_deg": [min(d for d, _ in points if e is not None
                              and abs(d) <= max_abs_deg),
                          max(d for d, _ in points if e is not None
                              and abs(d) <= max_abs_deg)],
        "c": c, "b": b, "a": a,
        "k_equiv_kcal_mol_rad2": 2.0 * a,
        "vertex_theta_deg": (math.degrees(vertex_rad)
                             if vertex_rad is not None else None),
        "vertex_energy": vertex_energy,
        "r2": r2,
        "rmse": math.sqrt(ss_res / n),
        "ss_res": ss_res,
        "residuals": residuals,
    }


def fit_symmetric(points, max_abs_deg: float = 10.0) -> dict:
    """Fit E = c + a*theta^2 (no linear term) for comparison only."""
    sel = [(math.radians(d), e) for d, e in points
           if e is not None and abs(d) <= max_abs_deg]
    if len(sel) < 2:
        return {"n_points": len(sel), "usable": False}
    n = len(sel)
    s0, s2, s4 = n, sum(t * t for t, _ in sel), sum(t ** 4 for t, _ in sel)
    r0, r2 = sum(e for _, e in sel), sum(t * t * e for t, e in sel)
    det = s0 * s4 - s2 * s2
    if abs(det) < 1e-14:
        return {"n_points": n, "usable": False}
    c = (r0 * s4 - r2 * s2) / det
    a = (s0 * r2 - s2 * r0) / det
    ss_res = sum((e - (c + a * t * t)) ** 2 for t, e in sel)
    mean = sum(e for _, e in sel) / n
    ss_tot = sum((e - mean) ** 2 for _, e in sel)
    return {"usable": True, "n_points": n, "c": c, "a": a,
            "k_equiv_kcal_mol_rad2": 2.0 * a,
            "r2": 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0,
            "rmse": math.sqrt(ss_res / n)}


def _f(row, key):
    v = row.get(key)
    return float(v) if v not in (None, "", "None") else None


def _b(row, key):
    return str(row.get(key, "")).lower() == "true"


def analyze(csv_path: Path, max_abs_deg: float = 10.0) -> dict:
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["signed_deviation_deg"] = _f(r, "signed_deviation_deg")
        r["qm_relative_kcal"] = _f(r, "qm_relative_kcal")
        r["mm_relative_kcal"] = _f(r, "mm_relative_kcal")
        r["qm_valid"] = _b(r, "qm_valid")
        r["mm_valid"] = _b(r, "mm_valid")

    qpts = sorted((r["signed_deviation_deg"], r["qm_relative_kcal"])
                  for r in rows if r["qm_valid"])
    mpts = sorted((r["signed_deviation_deg"], r["mm_relative_kcal"])
                  for r in rows if r["mm_valid"])
    qfit = fit_quadratic(qpts, max_abs_deg)
    mfit = fit_quadratic(mpts, max_abs_deg)
    qsym = fit_symmetric(qpts, max_abs_deg)
    msym = fit_symmetric(mpts, max_abs_deg)

    buckets = {}
    for r in rows:
        d = r["signed_deviation_deg"]
        key = round(abs(d), 6)
        side = "+" if d > 0 else "-" if d < 0 else "0"
        buckets.setdefault(key, {})[side] = r
    symmetry = []
    for d, pair in sorted(buckets.items()):
        if d == 0 or "+" not in pair or "-" not in pair:
            continue
        a, b = pair["+"], pair["-"]
        symmetry.append({
            "abs_signed_deviation_deg": d,
            "qm_E_plus_minus_kcal": (a["qm_relative_kcal"] - b["qm_relative_kcal"]
                                     if a["qm_relative_kcal"] is not None
                                     and b["qm_relative_kcal"] is not None else None),
            "mm_E_plus_minus_kcal": (a["mm_relative_kcal"] - b["mm_relative_kcal"]
                                     if a["mm_relative_kcal"] is not None
                                     and b["mm_relative_kcal"] is not None else None),
        })

    qm_valid = [r for r in rows if r["qm_valid"] and r["qm_relative_kcal"] is not None]
    minrow = min(qm_valid, key=lambda r: r["qm_relative_kcal"]) if qm_valid else None
    qmdiff = []
    for r in rows:
        if r["qm_valid"] and r["mm_valid"] and r["qm_relative_kcal"] is not None \
                and r["mm_relative_kcal"] is not None:
            qmdiff.append({"signed_deviation_deg": r["signed_deviation_deg"],
                           "qm_minus_mm_kcal": r["qm_relative_kcal"] - r["mm_relative_kcal"]})
    rms_qm_mm = (math.sqrt(sum(x["qm_minus_mm_kcal"] ** 2 for x in qmdiff) / len(qmdiff))
                 if qmdiff else None)

    return {
        "csv": str(Path(csv_path).relative_to(ROOT)).replace("\\", "/")
        if Path(csv_path).is_relative_to(ROOT) else str(csv_path),
        "definition": "signed_deviation = wrap(achieved_torsion - planar)",
        "fit_model": "E = c + b*theta + a*theta^2; theta in radians; k=2a",
        "fit_window_abs_deg": max_abs_deg,
        "n_points": len(rows),
        "n_qm_valid": sum(1 for r in rows if r["qm_valid"]),
        "n_mm_valid": sum(1 for r in rows if r["mm_valid"]),
        "qm_fit": qfit,
        "mm_fit": mfit,
        "qm_fit_symmetric_only": qsym,
        "mm_fit_symmetric_only": msym,
        "qm_mm_k_ratio_quadratic": (mfit["k_equiv_kcal_mol_rad2"]
                                    / qfit["k_equiv_kcal_mol_rad2"]
                                    if qfit.get("usable") and mfit.get("usable")
                                    and qfit["k_equiv_kcal_mol_rad2"] else None),
        "symmetry_signed": symmetry,
        "max_abs_qm_symmetry_kcal": max(
            (abs(s["qm_E_plus_minus_kcal"]) for s in symmetry
             if s["qm_E_plus_minus_kcal"] is not None), default=None),
        "minimum_signed_deviation_deg": (minrow["signed_deviation_deg"] if minrow else None),
        "minimum_qm_relative_kcal": (minrow["qm_relative_kcal"] if minrow else None),
        "qm_minus_mm": qmdiff,
        "rms_qm_minus_mm_kcal": rms_qm_mm,
        "failed_or_excluded": [
            {"signed_deviation_deg": r["signed_deviation_deg"],
             "qm_valid": r["qm_valid"], "qm_reason": r.get("qm_validity_reason"),
             "mm_valid": r["mm_valid"], "mm_reason": r.get("mm_validity_reason")}
            for r in rows if not (r["qm_valid"] and r["mm_valid"])],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", required=True)
    ap.add_argument("--json", required=True)
    ap.add_argument("--fit-max-abs-deg", type=float, default=10.0)
    args = ap.parse_args(argv)
    meta = analyze(ROOT / args.csv, args.fit_max_abs_deg)
    dest = ROOT / args.json
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in
                      ("n_points", "n_qm_valid", "n_mm_valid",
                       "minimum_signed_deviation_deg", "max_abs_qm_symmetry_kcal")},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
