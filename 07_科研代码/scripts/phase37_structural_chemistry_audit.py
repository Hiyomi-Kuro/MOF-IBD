#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 37 lightweight structural-chemistry audit calculations.

Scope
-----
This script performs *only* transparent, assumption-explicit arithmetic and
crystallographic peak matching.  It does NOT create, repair or modify any
crystal structure, and it does NOT perform pore or adsorption simulation.

Calculations
------------
C1  H2S/HS- speciation from pH and pKa1 (mass balance, no activity correction).
C2  Stoichiometric H2S capacity bound for a Cu-based scavenger versus Cu loading.
C3  Material mass required to remove 1/3/10 mmol sulfide per day.
C4  Terminal (exchangeable) coordination-site density of ideal UiO-66 and
    MOF-808 nodes, per cluster and per gram.
C5  Physical bound on specific pore volume versus skeletal density, applied to
    the CUR-MOF / CUR-MOF/L1 N2 sorption values reported by Liang et al. 2026.
C6  Reflection matching of the C01 (Si et al. 2025) XRD peak positions against
    the three local gamma-CD-K CCDC unit cells.

All numeric inputs are literature values or values read from local CIF headers.
Every assumption is printed in the output so that a reader can recompute.

Usage
-----
    python 07_科研代码/scripts/phase37_structural_chemistry_audit.py
    python 07_科研代码/scripts/phase37_structural_chemistry_audit.py --out-dir .tmp/runs/2026-12-14/phase37_mechanism_material_screening

The default output directory is a run directory under .tmp (never a formal
evidence directory).  Use --out-dir to redirect.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CIF_DIR = PROJECT_ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构"
DEFAULT_OUT = (
    PROJECT_ROOT
    / ".tmp"
    / "runs"
    / "2026-12-14"
    / "phase37_mechanism_material_screening"
    / "outputs"
)

# ---------------------------------------------------------------------------
# Reference constants (literature values; sources are written into the output)
# ---------------------------------------------------------------------------
CU_ATOMIC_MASS = 63.546          # g/mol
S_ATOMIC_MASS = 32.06            # g/mol
H2S_MOLAR_MASS = 34.081          # g/mol
PKA1_H2S = 7.0                   # literature range 6.98-7.05; single value used
CU_KA1_ANGSTROM = 1.5406         # Cu K-alpha1, used for 2-theta conversion

# Ideal node stoichiometries
# UiO-66: Zr6O4(OH)4(BDC)6 ; BDC(2-) = C8H4O4 (164.12 g/mol)
# MOF-808: Zr6O4(OH)6(BTC)2(HCOO)6 ; BTC(3-) = C9H3O6 (207.12 g/mol), HCOO = 45.02
ZR = 91.224
O = 15.999
H = 1.008
C = 12.011
BDC = 8 * C + 4 * H + 4 * O
BTC = 9 * C + 3 * H + 6 * O
FORMATE = C + H + 2 * O
OH = O + H

UIO66_FORMULA_MASS = 6 * ZR + 4 * O + 4 * OH + 6 * BDC
MOF808_FORMULA_MASS = 6 * ZR + 4 * O + 6 * OH + 2 * BTC + 6 * FORMATE

AVOGADRO = 6.02214076e23

# C01 observed XRD peaks (2-theta, degrees) reported in Si et al. 2025,
# Adv. Healthcare Mater., DOI 10.1002/adhm.202501160, Section 2.1 / Fig. 1E.
C01_OBSERVED_2THETA = [5.8, 7.1, 8.2, 13.5, 16.7, 20.9]

# CUR-MOF N2 sorption values reported by Liang et al. 2026,
# Chem. Eng. J., DOI 10.1016/j.cej.2026.175527, Section 3.1 / Fig. 1E-F.
CURMOF_REPORTED = [
    # sample, BET m2/g, total pore volume cm3/g, pore diameter nm
    ("CUR-MOF", 1635.0, 6.709, 3.3),
    ("CUR-MOF/L1", 1959.0, 8.091, 3.8),
]
# Parent phase medi-MOF-1 (CCDC 1039284, Su et al. 2015, DOI 10.1039/c4cc10159f)
# BET/pore values as restated by Sun et al. 2026, DOI 10.3390/ijms27062871.
MEDIMOOF1_REFERENCE = {
    "bet_m2_g": 2531.0,
    "total_pore_volume_cm3_g": 0.34,
    "pore_diameter_nm": 1.007,
    "ccdc": "1039284",
    "source_doi": "10.1039/c4cc10159f",
    "restated_by_doi": "10.3390/ijms27062871",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def h2s_speciation(ph_values, total_mM=3.0, pka=PKA1_H2S):
    """Return H2S and HS- fractions/concentrations (ideal dilute, 25 C)."""
    rows = []
    for ph in ph_values:
        ratio = 10.0 ** (ph - pka)          # [HS-]/[H2S]
        f_h2s = 1.0 / (1.0 + ratio)
        f_hs = ratio / (1.0 + ratio)
        rows.append(
            {
                "pH": round(ph, 2),
                "fraction_H2S": round(f_h2s, 5),
                "fraction_HS_minus": round(f_hs, 5),
                "total_sulfide_mM": total_mM,
                "H2S_mM_if_total_3mM": round(total_mM * f_h2s, 5),
                "HS_minus_mM_if_total_3mM": round(total_mM * f_hs, 5),
                "assumption": "pKa1=7.00, no activity coefficients, no headspace loss, no S2-",
            }
        )
    return rows


def cu_capacity_table(cu_wt_percent_values):
    """Upper-bound H2S capacity if every Cu binds exactly one sulfide."""
    rows = []
    for wt in cu_wt_percent_values:
        cu_mmol_per_g = (wt / 100.0) / CU_ATOMIC_MASS * 1000.0
        h2s_mg_per_g = cu_mmol_per_g * H2S_MOLAR_MASS / 1000.0 * 1000.0
        rows.append(
            {
                "Cu_wt_percent": wt,
                "Cu_mmol_per_g": round(cu_mmol_per_g, 4),
                "H2S_capacity_mmol_per_g_1to1": round(cu_mmol_per_g, 4),
                "H2S_capacity_mg_per_g_1to1": round(h2s_mg_per_g, 3),
                "H2S_capacity_wt_percent_1to1": round(h2s_mg_per_g / 10.0, 3),
                "assumption": "Cu:S = 1:1 (CuS-like); no UiO-66 contribution; no kinetic limitation",
            }
        )
    return rows


def observed_removal_consistency():
    """Back-calculate the Cu loading required by the reported 31.92% residual."""
    challenge_mM = 3.0
    residual_fraction = 0.3192
    dose_g_per_L = 160e-6 / 1e-3  # 160 ug/mL -> 0.16 g/L
    removed_mM = challenge_mM * (1.0 - residual_fraction)
    removed_mmol_per_g = removed_mM / dose_g_per_L
    required_cu_g_per_g = removed_mmol_per_g * CU_ATOMIC_MASS / 1000.0
    required_cu_wt_percent = required_cu_g_per_g * 100.0
    return {
        "challenge_mM_Na2S": challenge_mM,
        "reported_residual_fraction": residual_fraction,
        "material_dose_g_per_L": dose_g_per_L,
        "removed_mM": round(removed_mM, 5),
        "removed_mmol_per_g_material": round(removed_mmol_per_g, 5),
        "required_Cu_wt_percent_if_1to1": round(required_cu_wt_percent, 3),
        "interpretation": (
            "A 1:1 Cu:S stoichiometry would require the material to be ~81 wt% Cu. "
            "HUR is majority UiO-66 (Zr) plus HPMCAS, so the reported removal cannot be "
            "explained by stoichiometric Cu-sulfide formation alone without an unaccounted "
            "sink (headspace loss, oxidation, kit interference, or UiO-66 adsorption)."
        ),
    }


def daily_material_demand(sulfide_mmol_per_day=(1.0, 3.0, 10.0), cu_wt_percent=(1.0, 3.0, 5.0)):
    rows = []
    for mmol in sulfide_mmol_per_day:
        for wt in cu_wt_percent:
            cu_mg_needed = mmol * CU_ATOMIC_MASS
            material_mg = cu_mg_needed / (wt / 100.0)
            rows.append(
                {
                    "sulfide_mmol_per_day": mmol,
                    "Cu_wt_percent": wt,
                    "Cu_mg_needed_1to1": round(cu_mg_needed, 2),
                    "material_mg_per_day_1to1": round(material_mg, 1),
                    "material_g_per_day_1to1": round(material_mg / 1000.0, 3),
                    "assumption": "1:1 Cu:S; no recycling; no UiO-66 contribution; 100% accessibility",
                }
            )
    return rows


def node_site_density():
    """Ideal terminal-site density per Zr6 cluster and per gram."""
    rows = []
    # UiO-66: ideal 12 linkers; defect-free has no open site. Three scenarios.
    for defects, label in (
        (0, "ideal_12_linkers_no_open_site"),
        (1, "1_missing_linker_2_open_sites"),
        (2, "2_missing_linkers_4_open_sites"),
    ):
        # each missing linker removes one BDC and creates two terminal OH/H2O sites
        open_sites = 2 * defects
        mass = UIO66_FORMULA_MASS - defects * BDC + defects * 2 * OH
        clusters_per_g = AVOGADRO / mass
        rows.append(
            {
                "material": "UiO-66",
                "scenario": label,
                "formula_mass_g_per_mol": round(mass, 2),
                "Zr6_clusters_per_g": round(clusters_per_g, 6),
                "open_sites_per_cluster": open_sites,
                "open_sites_mmol_per_g": round(open_sites / mass * 1000.0, 4),
                "note": "terminal OH/H2O assumed fully removable; no steric/kinetic limit",
            }
        )
    # MOF-808: 6 terminal formates per cluster, exchangeable
    rows.append(
        {
            "material": "MOF-808",
            "scenario": "6_terminal_formates_exchangeable",
            "formula_mass_g_per_mol": round(MOF808_FORMULA_MASS, 2),
            "Zr6_clusters_per_g": round(AVOGADRO / MOF808_FORMULA_MASS, 6),
            "open_sites_per_cluster": 6,
            "open_sites_mmol_per_g": round(6 / MOF808_FORMULA_MASS * 1000.0, 4),
            "note": "ideal Zr6O4(OH)6(BTC)2(HCOO)6; formate removal assumed complete",
        }
    )
    return {
        "rows": rows,
        "formula_masses": {
            "BDC": round(BDC, 3),
            "BTC": round(BTC, 3),
            "formate": round(FORMATE, 3),
            "UiO-66_ideal": round(UIO66_FORMULA_MASS, 3),
            "MOF-808_ideal": round(MOF808_FORMULA_MASS, 3),
        },
    }


def pore_volume_bound():
    """Physical bound Vp <= 1/rho_skeletal; evaluate reported values."""
    rows = []
    for rho in (0.15, 0.30, 0.50, 0.80, 1.00, 1.20, 1.40):
        rows.append(
            {
                "skeletal_density_g_per_cm3": rho,
                "max_specific_pore_volume_cm3_per_g": round(1.0 / rho, 4),
                "max_porosity_fraction": 1.0,
            }
        )
    reported = []
    for sample, bet, vp, pore_nm in CURMOF_REPORTED:
        implied_rho = 1.0 / vp
        # Geometric consistency: for cylindrical pores S = 4V/d; for slit pores S = 2V/d.
        s_cyl = 4.0 * vp / (pore_nm * 1e-7) / 1e4  # cm2/g -> m2/g
        s_slit = 2.0 * vp / (pore_nm * 1e-7) / 1e4
        reported.append(
            {
                "sample": sample,
                "reported_BET_m2_per_g": bet,
                "reported_total_pore_volume_cm3_per_g": vp,
                "reported_pore_diameter_nm": pore_nm,
                "implied_max_skeletal_density_g_per_cm3": round(implied_rho, 4),
                "geometric_S_from_V_cylinder_m2_per_g": round(s_cyl, 1),
                "geometric_S_from_V_slit_m2_per_g": round(s_slit, 1),
                "BET_over_geometric_S_cylinder": round(bet / s_cyl, 3),
                "ratio_to_parent_medi_MOF_1_pore_volume": round(
                    vp / MEDIMOOF1_REFERENCE["total_pore_volume_cm3_g"], 2
                ),
                "ratio_to_parent_pore_diameter": round(
                    pore_nm / MEDIMOOF1_REFERENCE["pore_diameter_nm"], 2
                ),
                "verdict": (
                    "INTERNALLY_INCONSISTENT: the reported pore volume and pore diameter "
                    "imply a much larger surface area than the reported BET; the pore volume "
                    "is also ~20x the parent phase at a claimed isostructural topology. "
                    "Either a unit/calculation error or interparticle condensation is being "
                    "reported as framework pore volume; it cannot be used as a framework "
                    "pore-volume value."
                ),
            }
        )
    return {
        "bound_table": rows,
        "reported_values": reported,
        "parent_reference": MEDIMOOF1_REFERENCE,
    }


def parse_cif_header(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    header = text[:20000]

    def grab(tag):
        m = re.search(rf"^{re.escape(tag)}\s+['\"]?([^'\"\n]+)", header, re.MULTILINE)
        return m.group(1).strip() if m else None

    cell = {}
    for key, tag in (
        ("a", "_cell_length_a"),
        ("b", "_cell_length_b"),
        ("c", "_cell_length_c"),
        ("alpha", "_cell_angle_alpha"),
        ("beta", "_cell_angle_beta"),
        ("gamma", "_cell_angle_gamma"),
    ):
        raw = grab(tag)
        if raw is None:
            raise ValueError(f"{path.name}: missing {tag}")
        cell[key] = float(re.sub(r"\(.*\)", "", raw))
    sg = grab("_symmetry_space_group_name_H-M") or grab("_space_group_name_H-M_alt")
    return cell, sg


def d_spacing(h, k, l, cell):
    a, b, c = cell["a"], cell["b"], cell["c"]
    al, be, ga = (math.radians(cell[x]) for x in ("alpha", "beta", "gamma"))
    # General triclinic formula; all three cells here are orthogonal.
    ca, cb, cg = math.cos(al), math.cos(be), math.cos(ga)
    sg_ = math.sin(ga)
    inv_d2 = (
        (h * h) / (a * a)
        + (k * k) / (b * b)
        + (l * l) / (c * c)
        + (2 * k * l * ca) / (b * c)
        + (2 * h * l * cb) / (a * c)
        + (2 * h * k * cg) / (a * b)
    )
    return 1.0 / math.sqrt(inv_d2)


def two_theta(d):
    lam = CU_KA1_ANGSTROM
    s = lam / (2.0 * d)
    if s >= 1.0:
        return None
    return 2.0 * math.degrees(math.asin(s))


def allowed_I_centered(h, k, l):
    return (h + k + l) % 2 == 0


def match_peaks(cif_paths):
    results = []
    for path in cif_paths:
        cell, sg = parse_cif_header(path)
        reflections = []
        for h in range(0, 9):
            for k in range(0, 9):
                for l in range(0, 9):
                    if h == k == l == 0:
                        continue
                    if not allowed_I_centered(h, k, l):
                        continue
                    d = d_spacing(h, k, l, cell)
                    tt = two_theta(d)
                    if tt is None or tt < 4.0 or tt > 32.0:
                        continue
                    reflections.append((tt, d, (h, k, l)))
        # collapse symmetry-equivalent duplicates by rounded 2-theta
        uniq = {}
        for tt, d, hkl in reflections:
            key = round(tt, 2)
            if key not in uniq:
                uniq[key] = (tt, d, hkl)
        refl_sorted = sorted(uniq.values())
        matches = []
        for obs in C01_OBSERVED_2THETA:
            best = None
            for tt, d, hkl in refl_sorted:
                delta = abs(tt - obs)
                if best is None or delta < best[0]:
                    best = (delta, tt, d, hkl)
            if best is not None:
                delta, tt, d, hkl = best
                matches.append(
                    {
                        "observed_2theta": obs,
                        "nearest_calc_2theta": round(tt, 3),
                        "abs_delta_deg": round(delta, 3),
                        "d_obs_angstrom": round(CU_KA1_ANGSTROM / (2 * math.sin(math.radians(obs / 2))), 3),
                        "hkl": list(hkl),
                        "within_0p2deg": delta <= 0.2,
                    }
                )
        results.append(
            {
                "cif": path.name,
                "sha256": sha256(path),
                "space_group": sg,
                "cell": cell,
                "observed_2theta": C01_OBSERVED_2THETA,
                "matches": matches,
                "n_within_0p2deg": sum(1 for m in matches if m["within_0p2deg"]),
                "note": (
                    "Peak-position matching only. No structure factors, no intensities, "
                    "no preferred orientation, no zero-shift refinement. A phase assignment "
                    "cannot be made from peak positions alone."
                ),
            }
        )
    return results


def write_csv(path: Path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    speciation = h2s_speciation([6.0, 6.5, 6.8, 7.0, 7.4, 8.0])
    cu_capacity = cu_capacity_table([0.5, 1.0, 2.0, 3.0, 5.0, 10.0])
    consistency = observed_removal_consistency()
    demand = daily_material_demand()
    nodes = node_site_density()
    pores = pore_volume_bound()
    cifs = [CIF_DIR / "1967053.cif", CIF_DIR / "1967054.cif", CIF_DIR / "1967055.cif"]
    peak_match = match_peaks(cifs)

    payload = {
        "script": "07_科研代码/scripts/phase37_structural_chemistry_audit.py",
        "generated_utc": None,
        "software": "Python standard library only",
        "constants": {
            "Cu_atomic_mass": CU_ATOMIC_MASS,
            "H2S_molar_mass": H2S_MOLAR_MASS,
            "pKa1_H2S": PKA1_H2S,
            "Cu_Ka1_angstrom": CU_KA1_ANGSTROM,
            "Avogadro": AVOGADRO,
        },
        "C1_H2S_speciation": {
            "rows": speciation,
            "interpretation": (
                "At pH 7.4 only ~28.5% of total dissolved sulfide is H2S; at pH 6.5 it is ~76%. "
                "A 3 mM Na2S challenge therefore does not mean 3 mM free H2S, and volatile "
                "H2S loss to headspace is not accounted for in the source assay."
            ),
        },
        "C2_Cu_capacity": {
            "rows": cu_capacity,
            "reported_removal_backcalc": consistency,
        },
        "C3_daily_material_demand": {"rows": demand},
        "C4_node_site_density": nodes,
        "C5_pore_volume_bound": pores,
        "C6_C01_peak_matching": {
            "rows": peak_match,
            "caveat": "Conditional; not a phase assignment.",
        },
    }

    from datetime import datetime, timezone

    payload["generated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    (out_dir / "phase37_calculations.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    write_csv(
        out_dir / "phase37_H2S_speciation.csv",
        speciation,
        [
            "pH",
            "fraction_H2S",
            "fraction_HS_minus",
            "total_sulfide_mM",
            "H2S_mM_if_total_3mM",
            "HS_minus_mM_if_total_3mM",
            "assumption",
        ],
    )
    write_csv(
        out_dir / "phase37_Cu_capacity_bounds.csv",
        cu_capacity,
        [
            "Cu_wt_percent",
            "Cu_mmol_per_g",
            "H2S_capacity_mmol_per_g_1to1",
            "H2S_capacity_mg_per_g_1to1",
            "H2S_capacity_wt_percent_1to1",
            "assumption",
        ],
    )
    write_csv(
        out_dir / "phase37_daily_material_demand.csv",
        demand,
        [
            "sulfide_mmol_per_day",
            "Cu_wt_percent",
            "Cu_mg_needed_1to1",
            "material_mg_per_day_1to1",
            "material_g_per_day_1to1",
            "assumption",
        ],
    )
    write_csv(
        out_dir / "phase37_node_site_density.csv",
        nodes["rows"],
        [
            "material",
            "scenario",
            "formula_mass_g_per_mol",
            "Zr6_clusters_per_g",
            "open_sites_per_cluster",
            "open_sites_mmol_per_g",
            "note",
        ],
    )
    write_csv(
        out_dir / "phase37_CURMOF_pore_consistency.csv",
        pores["reported_values"],
        [
            "sample",
            "reported_BET_m2_per_g",
            "reported_total_pore_volume_cm3_per_g",
            "reported_pore_diameter_nm",
            "implied_max_skeletal_density_g_per_cm3",
            "geometric_S_from_V_cylinder_m2_per_g",
            "geometric_S_from_V_slit_m2_per_g",
            "BET_over_geometric_S_cylinder",
            "ratio_to_parent_medi_MOF_1_pore_volume",
            "ratio_to_parent_pore_diameter",
            "verdict",
        ],
    )
    peak_rows = []
    for block in peak_match:
        for m in block["matches"]:
            row = {
                "cif": block["cif"],
                "cif_sha256": block["sha256"],
                "space_group": block["space_group"],
                "a_angstrom": block["cell"]["a"],
                "b_angstrom": block["cell"]["b"],
                "c_angstrom": block["cell"]["c"],
            }
            row.update(m)
            peak_rows.append(row)
    write_csv(
        out_dir / "phase37_C01_peak_matching.csv",
        peak_rows,
        [
            "cif",
            "cif_sha256",
            "space_group",
            "a_angstrom",
            "b_angstrom",
            "c_angstrom",
            "observed_2theta",
            "nearest_calc_2theta",
            "abs_delta_deg",
            "d_obs_angstrom",
            "hkl",
            "within_0p2deg",
        ],
    )

    print(json.dumps(
        {
            "out_dir": str(out_dir),
            "files": sorted(p.name for p in out_dir.iterdir()),
            "C2_backcalc_required_Cu_wt_percent": consistency["required_Cu_wt_percent_if_1to1"],
            "C5_verdicts": [r["verdict"] for r in pores["reported_values"]],
            "C6_matches": [
                {"cif": b["cif"], "n_within_0p2deg": b["n_within_0p2deg"]}
                for b in peak_match
            ],
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
