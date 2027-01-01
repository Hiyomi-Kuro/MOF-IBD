#!/usr/bin/env python3
"""Phase 39 deep audit of SU-102 and oral macromolecule MOF delivery.

This script uses only published literature values, official regulatory label
statements and explicitly labelled stoichiometric / scenario calculations.
It does not read wet-lab data, does not write into source directories and
refuses to overwrite an existing output directory.

Outputs written to --outdir:
  phase39_calculations.json
  Phase39_核心文献增量证据登记表.csv
  Phase39_SU-102关键门控矩阵.csv
  Phase39_大分子递送归因矩阵.csv
  Phase39_剂量与金属暴露边界.csv
  Phase39_大分子质量平衡审计.csv

Conventions:
  - Missing literature values are "NR" and never replaced by 0.
  - FEED_STOICHIOMETRY and MODEL_ASSUMPTION rows are not measured loading,
    exposure or toxicity conclusions.
  - No oral reference dose/upper limit is invented for zirconium.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path

ATOMIC_WEIGHTS = {
    "H": 1.008,
    "Li": 6.94,
    "C": 12.011,
    "N": 14.007,
    "O": 15.999,
    "Na": 22.990,
    "Mg": 24.305,
    "Cl": 35.45,
    "Si": 28.085,
    "K": 39.098,
    "Ca": 40.078,
    "Mn": 54.938,
    "Zn": 65.38,
    "Zr": 91.224,
    "Bi": 208.9804,
}

KM_MOUSE_TO_HUMAN = 3.0 / 37.0
ADULT_WEIGHT_KG = 70.0
MOUSE_WEIGHT_KG = 0.020
ACCESS_DATE = "2027-01-01"


def parse_formula(formula: str) -> dict[str, float]:
    """Parse a flat formula with integer subscripts."""
    tokens = re.findall(r"([A-Z][a-z]?)(\d*)", formula)
    if not tokens or "".join(el + num for el, num in tokens) != formula:
        raise ValueError(f"Unsupported formula: {formula}")
    counts: dict[str, float] = {}
    for element, number in tokens:
        if element not in ATOMIC_WEIGHTS:
            raise ValueError(f"Unknown element: {element}")
        counts[element] = counts.get(element, 0) + (int(number) if number else 1)
    return counts


def combine_parts(parts: list[tuple[float, str]]) -> dict[str, float]:
    counts: dict[str, float] = {}
    for multiplier, formula in parts:
        for element, number in parse_formula(formula).items():
            counts[element] = counts.get(element, 0.0) + multiplier * number
    return counts


def formula_mass(counts: dict[str, float]) -> float:
    return sum(ATOMIC_WEIGHTS[el] * n for el, n in counts.items())


def mass_fractions(counts: dict[str, float]) -> dict[str, float]:
    total = formula_mass(counts)
    return {el: ATOMIC_WEIGHTS[el] * n / total for el, n in counts.items()}


def pct(value: float, digits: int = 2) -> float:
    return round(value * 100.0, digits)


def parts_formula_texts(parts: list[tuple[float, str]]) -> list[str]:
    return [formula for _, formula in parts]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "NR") for key in fieldnames})


# ---------------------------------------------------------------------------
# Quantitative core
# ---------------------------------------------------------------------------

def compute_metrics() -> dict:
    ea = parse_formula("C14H6O8")
    ellagate = parse_formula("C14H3O8")
    dma_cation = parse_formula("C2H8N")
    dma_free = parse_formula("C2H7N")
    ndma = parse_formula("C2H6N2O")
    water = parse_formula("H2O")

    ea_mw = formula_mass(ea)
    ellagate_mw = formula_mass(ellagate)
    dma_mw = formula_mass(dma_cation)
    dma_free_mw = formula_mass(dma_free)
    ndma_mw = formula_mass(ndma)
    water_mw = formula_mass(water)

    # SU-102 forms: published formulas (2023 main/SI; 2025 Nat Commun SI Table S1)
    su102_forms_def = {
        "SU102_hydrate_2023": {
            "label": "DMA2[Zr(C14H3O8)2]·6H2O",
            "parts": [(1, "Zr"), (2, "C14H3O8"), (2, "C2H8N"), (6, "H2O")],
            "water_count": 6, "dma_per_zr": 2.0,
            "source": "Svensson Grape et al., Nature Water 2023; SI Table 2/TGA",
            "basis": "as-synthesized/ hydrated DMA form",
        },
        "SU102_activated_2023": {
            "label": "DMA2[Zr(C14H3O8)2] (0 H2O model)",
            "parts": [(1, "Zr"), (2, "C14H3O8"), (2, "C2H8N")],
            "water_count": 0, "dma_per_zr": 2.0,
            "source": "Svensson Grape et al., Nature Water 2023 SI (activated formula)",
            "basis": "2023 activated formula; 2025 TGA shows coordinated water retained at 80 C",
        },
        "SU102_Li_2025": {
            "label": "(Li1.995,DMA0.005)[Zr(C14H3O8)2]·10H2O",
            "parts": [(1, "Zr"), (2, "C14H3O8"), (1.995, "Li"), (0.005, "C2H8N"), (10, "H2O")],
            "water_count": 10, "dma_per_zr": 0.005,
            "source": "Oppenheim et al., Nat Commun 2025 SI Table S1",
            "basis": "two 1-day 1 M LiCl exchanges; ICP-MS Li:Zr; CHN formula fit",
        },
        "SU102_Na_2025": {
            "label": "(Na1.965,DMA0.035)[Zr(C14H3O8)2]·10H2O",
            "parts": [(1, "Zr"), (2, "C14H3O8"), (1.965, "Na"), (0.035, "C2H8N"), (10, "H2O")],
            "water_count": 10, "dma_per_zr": 0.035,
            "source": "Oppenheim et al., Nat Commun 2025 SI Table S1",
            "basis": "two 1-day 1 M NaCl exchanges; ICP-MS Na:Zr; CHN formula fit",
        },
        "SU102_K_2025": {
            "label": "(K1.979,DMA0.021)[Zr(C14H3O8)2]·10H2O",
            "parts": [(1, "Zr"), (2, "C14H3O8"), (1.979, "K"), (0.021, "C2H8N"), (10, "H2O")],
            "water_count": 10, "dma_per_zr": 0.021,
            "source": "Oppenheim et al., Nat Commun 2025 SI Table S1",
            "basis": "two 1-day 1 M KCl exchanges; ICP-MS K:Zr; CHN formula fit",
        },
        "SU102_Mg_2025": {
            "label": "(Mg0.957,DMA0.086)[Zr(C14H3O8)2]·10H2O",
            "parts": [(1, "Zr"), (2, "C14H3O8"), (0.957, "Mg"), (0.086, "C2H8N"), (10, "H2O")],
            "water_count": 10, "dma_per_zr": 0.086,
            "source": "Oppenheim et al., Nat Commun 2025 SI Table S1",
            "basis": "two 1-day 1 M MgCl2 exchanges; ICP-MS Mg:Zr; CHN formula fit",
        },
        "SU102_TMA_2025": {
            "label": "TMA2[Zr(C14H3O8)2]·8H2O",
            "parts": [(1, "Zr"), (2, "C14H3O8"), (2, "C4H12N"), (8, "H2O")],
            "water_count": 8, "dma_per_zr": 0.0,
            "source": "Oppenheim et al., Nat Commun 2025 SI Table S1",
            "basis": "2 M TMACl exchange; NMR ~100%; not an oral candidate",
        },
    }
    su102_forms: dict[str, dict] = {}
    for key, spec in su102_forms_def.items():
        counts = combine_parts(spec["parts"])
        mw = formula_mass(counts)
        frac = mass_fractions(counts)
        dma_wt = spec["dma_per_zr"] * dma_mw / mw
        ellagate_wt = 2 * ellagate_mw / mw
        water_wt = spec.get("water_count", 0) * water_mw / mw
        cation = None
        cation_wt = 0.0
        for element in ("Li", "Na", "K", "Mg"):
            if element in counts:
                cation = element
                cation_wt = ATOMIC_WEIGHTS[element] * counts[element] / mw
        if "C4H12N" in parts_formula_texts(spec["parts"]):
            cation = "TMA"
            cation_wt = 2 * formula_mass(parse_formula("C4H12N")) / mw
        su102_forms[key] = {
            "formula": spec["label"],
            "molar_mass_g_mol": round(mw, 3),
            "Zr_wt_percent": pct(frac.get("Zr", 0.0)),
            "ellagate_wt_percent": pct(ellagate_wt),
            "DMA_per_Zr": spec["dma_per_zr"],
            "DMA_wt_percent": pct(dma_wt),
            "water_wt_percent": pct(water_wt),
            "exchange_cation": cation or "NA",
            "exchange_cation_wt_percent": pct(cation_wt),
            "exchange_percent_of_2_DMA": round((2.0 - spec["dma_per_zr"]) / 2.0 * 100.0, 2),
            "source": spec["source"],
            "basis": spec["basis"],
        }

    # Comparator formulas
    comparator_defs = {
        "SZC_mid_hydrate": {
            "formula": "Na1.5H0.5ZrSi3O9·2.5H2O",
            "parts": [(1, "Zr"), (1.5, "Na"), (0.5, "H"), (3, "Si"), (9, "O"), (2.5, "H2O")],
            "label": "sodium zirconium cyclosilicate (LOKELMA label; 2-3 H2O midpoint)",
        },
        "UiO66_NH2_ideal": {
            "formula": "Zr6C48H34N6O32",
            "parts": [(1, "Zr6C48H34N6O32")],
            "label": "ideal defect-free UiO-66-NH2",
        },
        "UiO66_ideal": {
            "formula": "Zr6C48H28O32",
            "parts": [(1, "Zr6C48H28O32")],
            "label": "ideal defect-free UiO-66 (BDC)",
        },
        "ZIF8_ideal": {
            "formula": "ZnC8H10N4",
            "parts": [(1, "ZnC8H10N4")],
            "label": "ideal ZIF-8 Zn(2-methylimidazolate)2",
        },
        "Mn_2MIM_ideal": {
            "formula": "MnC8H10N4",
            "parts": [(1, "MnC8H10N4")],
            "label": "hypothetical Mn(2-methylimidazolate)2 stoichiometry (not shown to be Chen material)",
        },
        "SU101_anhydrous_base": {
            "formula": "C14H6Bi2O11",
            "parts": [(1, "C14H6Bi2O11")],
            "label": "SU-101 core Bi2O(H2O)2(C14H2O8) excluding nH2O",
        },
    }
    comparators: dict[str, dict] = {}
    for key, spec in comparator_defs.items():
        counts = combine_parts(spec["parts"])
        mw = formula_mass(counts)
        frac = mass_fractions(counts)
        comparators[key] = {
            "formula": spec["formula"],
            "label": spec["label"],
            "molar_mass_g_mol": round(mw, 3),
            "Zr_wt_percent": pct(frac["Zr"]) if "Zr" in frac else "NA",
            "Zn_wt_percent": pct(frac["Zn"]) if "Zn" in frac else "NA",
            "Mn_wt_percent": pct(frac["Mn"]) if "Mn" in frac else "NA",
            "Bi_wt_percent": pct(frac["Bi"]) if "Bi" in frac else "NA",
            "ellagate_wt_percent": pct(2 * ellagate_mw / mw) if key.startswith("SU102") or key == "SU101_anhydrous_base" else "NA",
        }
    # SU-101 contains one ellagate per formula unit, not two.
    if "SU101_anhydrous_base" in comparators:
        comparators["SU101_anhydrous_base"]["ellagate_wt_percent"] = pct(ellagate_mw / formula_mass(combine_parts([(1, "C14H6Bi2O11")])))

    # Scenario: 5 mg/kg mouse SU-102 (anchored to SU-101 oral DSS dose, not an SU-102 dose)
    scenario_mouse_dose = 5.0
    scenario_material_adult_mg_day = scenario_mouse_dose * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG
    su102_scenario = {}
    for key, form in su102_forms.items():
        su102_scenario[key] = {
            "material_dose_mg_kg_mouse": scenario_mouse_dose,
            "material_HED_mg_kg_day": round(scenario_mouse_dose * KM_MOUSE_TO_HUMAN, 4),
            "material_adult70kg_mg_day": round(scenario_material_adult_mg_day, 3),
            "Zr_mg_kg_mouse": round(scenario_mouse_dose * form["Zr_wt_percent"] / 100.0, 4),
            "Zr_adult70kg_mg_day": round(scenario_material_adult_mg_day * form["Zr_wt_percent"] / 100.0, 4),
            "ellagate_adult70kg_mg_day": round(scenario_material_adult_mg_day * form["ellagate_wt_percent"] / 100.0, 4),
            "DMA_adult70kg_mg_day": round(scenario_material_adult_mg_day * form["DMA_wt_percent"] / 100.0, 5),
        }

    # NDMA stoichiometric bounds from residual DMA
    ndma_factor_from_dma_cation = ndma_mw / dma_mw
    # Mirvish 1970 illustrative upper estimate: <=3 ug DMN from 12 mg DMA.HCl + 60 mg NaNO2
    dma_hcl_mw = formula_mass(parse_formula("C2H8ClN"))
    mirvish_yield = (3.0e-6 / ndma_mw) / (0.012 / dma_hcl_mw)
    ndma_ai_ng_day = 96.0
    ndma_ai_mg_day = ndma_ai_ng_day * 1e-6
    allowed_dma_mg_day_100 = ndma_ai_mg_day / ndma_factor_from_dma_cation
    allowed_dma_wt_percent_100 = allowed_dma_mg_day_100 / scenario_material_adult_mg_day * 100.0
    allowed_dma_mg_day_mirvish = allowed_dma_mg_day_100 / mirvish_yield
    allowed_dma_wt_percent_mirvish = allowed_dma_mg_day_mirvish / scenario_material_adult_mg_day * 100.0
    ndma_bounds = {}
    for key in ("SU102_hydrate_2023", "SU102_activated_2023", "SU102_Li_2025", "SU102_Na_2025", "SU102_K_2025", "SU102_Mg_2025"):
        dma_mg_day = su102_scenario[key]["DMA_adult70kg_mg_day"]
        ndma_100_mg_day = dma_mg_day * ndma_factor_from_dma_cation
        ndma_mirvish_mg_day = ndma_100_mg_day * mirvish_yield
        ndma_bounds[key] = {
            "DMA_adult70kg_mg_day": dma_mg_day,
            "NDMA_100pct_conversion_mg_day": round(ndma_100_mg_day, 5),
            "NDMA_100pct_conversion_ng_day": round(ndma_100_mg_day * 1e6, 1),
            "NDMA_percent_of_96ng_AI_at_100pct": round(ndma_100_mg_day * 1e6 / ndma_ai_ng_day * 100.0, 1),
            "NDMA_at_Mirvish_yield_mg_day": round(ndma_mirvish_mg_day, 7),
            "NDMA_at_Mirvish_yield_ng_day": round(ndma_mirvish_mg_day * 1e6, 2),
            "NDMA_percent_of_96ng_AI_at_Mirvish_yield": round(ndma_mirvish_mg_day * 1e6 / ndma_ai_ng_day * 100.0, 1),
        }

    # Zr leaching / absorption scenarios for SU-102 hydrate at 5 mg/kg mouse
    zr_total_mouse_mg_kg = scenario_mouse_dose * su102_forms["SU102_hydrate_2023"]["Zr_wt_percent"] / 100.0
    zr_total_adult_mg_day = su102_scenario["SU102_hydrate_2023"]["Zr_adult70kg_mg_day"]
    zr_scenarios = []
    for leach_pct in (0.1, 1.0, 10.0, 100.0):
        for absorb_pct, absorb_label in ((0.1, "human_citrate_0.1%"), (0.7, "human_oxalate_0.7%"), (100.0, "upper_bound_100%")):
            systemic_adult = zr_total_adult_mg_day * (leach_pct / 100.0) * (absorb_pct / 100.0)
            zr_scenarios.append({
                "leaching_fraction_percent": leach_pct,
                "absorption_fraction_percent": absorb_pct,
                "absorption_scenario": absorb_label,
                "leached_Zr_adult70kg_mg_day": round(zr_total_adult_mg_day * leach_pct / 100.0, 5),
                "systemic_Zr_adult70kg_mg_day": round(systemic_adult, 6),
            })

    # Comparator SZC doses
    szc = comparators["SZC_mid_hydrate"]
    szc_rows = []
    for daily_g in (5.0, 10.0, 15.0):
        szc_rows.append({
            "material_adult70kg_g_day": daily_g,
            "Zr_adult70kg_g_day": round(daily_g * szc["Zr_wt_percent"] / 100.0, 3),
            "Zr_mg_day": round(daily_g * 1000.0 * szc["Zr_wt_percent"] / 100.0, 1),
        })

    # Cui 2025 dose and feed reconstruction
    sirna_mw_range_kda = (13.5, 17.5)
    sirna_mid_kda = 15.5
    cui = {}
    for label, nmol in (("efficacy", 200.0), ("safety", 6.0)):
        masses_mg = [nmol * mw * 0.001 for mw in sirna_mw_range_kda]
        mid_mg = nmol * sirna_mid_kda * 0.001
        mg_kg_range = [m / MOUSE_WEIGHT_KG for m in masses_mg]
        mid_mg_kg = mid_mg / MOUSE_WEIGHT_KG
        cui[label] = {
            "nmol_per_mouse": nmol,
            "sirna_mass_mg_range": [round(x, 3) for x in masses_mg],
            "sirna_mass_mg_mid_15.5kda": round(mid_mg, 3),
            "sirna_mg_kg_mouse_range": [round(x, 2) for x in mg_kg_range],
            "sirna_mg_kg_mouse_mid": round(mid_mg_kg, 2),
            "HED_mg_kg_day_mid": round(mid_mg_kg * KM_MOUSE_TO_HUMAN, 3),
            "adult70kg_mg_day_mid": round(mid_mg_kg * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG, 1),
        }
    # 500 nM * 4 mL = 2 nmol; use mass range
    feed_masses_mg = [2.0 * mw * 0.001 for mw in sirna_mw_range_kda]
    feed_wt_range = [m / 1.0 * 100.0 for m in feed_masses_mg]
    required_mof_mg_mouse = 1.0 * 200.0 / 2.0  # 100 mg if 2 nmol per 1 mg feed and 100% of feed retained
    required_mof_mg_kg = required_mof_mg_mouse / MOUSE_WEIGHT_KG
    zr_wt_range = (comparators["UiO66_NH2_ideal"]["Zr_wt_percent"], comparators["UiO66_ideal"]["Zr_wt_percent"])
    zr_mg_kg_mouse_range = [required_mof_mg_kg * z / 100.0 for z in zr_wt_range]
    zr_adult_g_day_range = [x * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG / 1000.0 for x in zr_mg_kg_mouse_range]
    # Linker feed mole fraction in Cui synthesis
    nh2_mmol = 110.0 / 181.15
    tpa_mmol = 1900.0 / 166.13
    nh2_mol_percent = nh2_mmol / (nh2_mmol + tpa_mmol) * 100.0
    zrcl4_mmol = 120.0 / 233.04
    cui["feed"] = {
        "sirna_feed_nmol": 2.0,
        "sirna_feed_mg_range": [round(x, 4) for x in feed_masses_mg],
        "feed_sirna_wt_percent_range": [round(x, 2) for x in feed_wt_range],
        "required_mof_at_100pct_feed_retention_mg_per_mouse": required_mof_mg_mouse,
        "required_mof_mg_kg_mouse": required_mof_mg_kg,
        "UiO66_Zr_wt_percent_range": list(zr_wt_range),
        "required_Zr_mg_kg_mouse_range": [round(x, 1) for x in zr_mg_kg_mouse_range],
        "required_Zr_adult70kg_g_day_range": [round(x, 2) for x in zr_adult_g_day_range],
        "NH2_BDC_mol_percent_of_total_linkers": round(nh2_mol_percent, 2),
        "ZrCl4_mmol": round(zrcl4_mmol, 3),
        "linker_to_Zr_molar_ratio": round((nh2_mmol + tpa_mmol) / zrcl4_mmol, 1),
    }

    # Chen 2026 feed Mn:mAb upper bound
    mncl2_4h2o_mw = formula_mass(parse_formula("MnCl2H8O4"))
    mn_feed_mg = 0.250 * 7.9 * (ATOMIC_WEIGHTS["Mn"] / mncl2_4h2o_mw)
    mab_feed_mg = 0.500
    mn_mab_feed_ratio = mn_feed_mg / mab_feed_mg
    chen = {
        "mab_dose_mg_kg_mouse": 10.0,
        "mab_HED_mg_kg_day": round(10.0 * KM_MOUSE_TO_HUMAN, 4),
        "mab_adult70kg_mg_day": round(10.0 * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG, 2),
        "MnCl2_4H2O_feed_mg": round(0.250 * 7.9, 4),
        "Mn_feed_mg": round(mn_feed_mg, 4),
        "mAb_feed_mg": mab_feed_mg,
        "Mn_to_mAb_feed_mass_ratio": round(mn_mab_feed_ratio, 4),
        "max_Mn_mg_kg_mouse_at_10mgkg_mAb": round(10.0 * mn_mab_feed_ratio, 3),
        "max_Mn_HED_mg_kg_day": round(10.0 * mn_mab_feed_ratio * KM_MOUSE_TO_HUMAN, 3),
        "max_Mn_adult70kg_mg_day": round(10.0 * mn_mab_feed_ratio * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG, 1),
        "percent_IOM_Mn_UL_11mg": round(10.0 * mn_mab_feed_ratio * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG / 11.0 * 100.0, 0),
        "percent_EFSA_Mn_safe_8mg": round(10.0 * mn_mab_feed_ratio * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG / 8.0 * 100.0, 0),
    }

    # Gao 2022 dose
    gao = {}
    for label, nmol in (("efficacy", 5.0),):
        masses_mg = [nmol * mw * 0.001 for mw in sirna_mw_range_kda]
        mg_kg_range = [m / MOUSE_WEIGHT_KG for m in masses_mg]
        gao[label] = {
            "nmol_per_mouse": nmol,
            "sirna_mass_mg_range": [round(x, 4) for x in masses_mg],
            "sirna_mg_kg_mouse_range": [round(x, 2) for x in mg_kg_range],
            "adult70kg_mg_day_range": [round(x * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG, 1) for x in mg_kg_range],
        }

    # Wu 2023 dose
    wu = {
        "sirna_dose_mg_kg_mouse": 0.5,
        "sirna_dose_mg_kg_mouse_range": "0.4-0.6",
        "adult70kg_mg_day": round(0.5 * KM_MOUSE_TO_HUMAN * ADULT_WEIGHT_KG, 2),
        "EE_ZTGC_percent": 68.84,
        "GSH_LE_ZTGC_percent": 37.45,
    }

    # SU-101 comparator composition
    su101 = comparators["SU101_anhydrous_base"]
    su102_h = su102_forms["SU102_hydrate_2023"]
    return {
        "atomic_weights": ATOMIC_WEIGHTS,
        "ellagic_acid_MW": round(ea_mw, 3),
        "ellagate_MW": round(ellagate_mw, 3),
        "DMA_cation_MW": round(dma_mw, 3),
        "DMA_free_base_MW": round(dma_free_mw, 3),
        "NDMA_MW": round(ndma_mw, 3),
        "water_MW": round(water_mw, 3),
        "SU102_forms": su102_forms,
        "comparators": comparators,
        "su102_5mgkg_scenario": {
            "anchor": "5 mg/kg mouse is an arbitrary scenario anchored to SU-101 oral DSS dose, NOT an SU-102 dose",
            "material_adult70kg_mg_day": round(scenario_material_adult_mg_day, 3),
            "forms": su102_scenario,
        },
        "SU102_Zr_leaching_scenarios": zr_scenarios,
        "SU102_DMA_NDMA_bounds": {
            "NDMA_AI_ng_day": ndma_ai_ng_day,
            "Mirvish_1970_illustrative_nitrosation_yield_fraction": round(mirvish_yield, 6),
            "Mirvish_1970_illustrative_yield_percent": round(mirvish_yield * 100.0, 4),
            "allowed_DMA_wt_percent_for_96ng_at_100pct_conversion": round(allowed_dma_wt_percent_100, 6),
            "allowed_DMA_wt_percent_for_96ng_at_Mirvish_yield": round(allowed_dma_wt_percent_mirvish, 4),
            "by_form": ndma_bounds,
        },
        "SZC_comparator": {"Zr_wt_percent": szc["Zr_wt_percent"], "rows": szc_rows},
        "CUI_2025": cui,
        "WU_2023": wu,
        "CHEN_2026": chen,
        "GAO_2022": gao,
        "SU101_comparison": {
            "Bi_wt_percent_anhydrous": su101["Bi_wt_percent"],
            "ellagate_wt_percent_anhydrous": su101["ellagate_wt_percent"],
            "SU102_hydrate_Zr_wt_percent": su102_h["Zr_wt_percent"],
            "SU102_hydrate_ellagate_wt_percent": su102_h["ellagate_wt_percent"],
            "ellagate_ratio_SU102_hydrate_over_SU101_anhydrous": round(
                su102_h["ellagate_wt_percent"] / su101["ellagate_wt_percent"], 2
            ),
        },
        "missing_data_policy": "NR remains NR; no value is replaced by zero; no Zr oral limit is invented.",
    }


# ---------------------------------------------------------------------------
# Formal CSV builders
# ---------------------------------------------------------------------------

def literature_rows() -> list[dict]:
    checked = "Crossref/Europe PMC checked 2027-01-01: no retraction/correction detected"
    rows = [
        {
            "evidence_id": "A39-01", "direction": "A",
            "citation": "Svensson Grape et al., Nature Water 2023, 1, 433-442",
            "year": 2023, "journal": "Nature Water", "doi": "10.1038/s44221-023-00070-z",
            "pmid": "NR", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "SU-102 Zr-ellagate MOF",
            "key_new_findings": "Main text and SI re-extracted: R-3c (No. 14), pts net, isolated ZrO8 square antiprism, 12 A 1D channels; pH 3-12 24 h PXRD stable; pH 0 converts to ellagic acid hydrate (CCDC 1149400); pH 2 SMT adsorption retains PXRD peak positions with intensity changes (SI Fig. 33b); PBS 37 C >14 d PXRD retained with intensity changes; hydrothermal 180 C 24 h PXRD retained but BET falls 472->361 m2/g and pore volume 0.32->0.28 cm3/g; water-treatment HPLC reports no detectable EA leaching; no Zr ICP-MS; no SGF/SIF/bile/enzyme/mucus data.",
            "verification_or_correction": "Structure is published 3D ED result; local CIF absent; CCDC 2167934 metadata verified via DataCite (10.5517/ccdc.csd.cc2brxcd); official CCDC Access Structures attempt returned interactive validation/captcha so no CIF was downloaded and no independent refinement is claimed.",
            "evidence_level_M": "M0_IBD",
            "source_location": "Nature article HTML; SI PDF in .tmp/runs/2027-01-01/phase38_candidate_directions/sources/; CCDC DataCite API",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Baseline SU-102 structure/stability evidence; confirms pH 2 PXRD but pH 1.2 remains NR.",
            "limitations": "Non-IBD water-treatment study; PXRD-only stability; no Zr leaching, EA release, oral PK or efficacy.",
        },
        {
            "evidence_id": "A39-02", "direction": "A",
            "citation": "Oppenheim et al., Nature Communications 2025, 16, 4297",
            "year": 2025, "journal": "Nature Communications", "doi": "10.1038/s41467-025-59551-2",
            "pmid": "40341422", "pmcid": "PMC12062333", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "SU-102 and Li/Na/K/Mg/TMA-exchanged SU-102",
            "key_new_findings": "Two 1-day 1 M MCl exchanges at room temperature give near-stoichiometric exchange: Li 99.75%, Na 98.25%, K 98.95%, Mg 95.7%, TMA ~100%. SI Table S1 formulas: Li1.995/DMA0.005, Na1.965/DMA0.035, K1.979/DMA0.021, Mg0.957/DMA0.086; exchanged solids formulated with 10 H2O, DMA-SU-102 with 6 H2O. PXRD/N2 sorption/BET; pore limiting diameter ~11.5 A; BET DMA 605, Na 601, K 475, Mg 505, TMA 340 m2/g; Mg-SU-102 512 water cycling; TGA indicates coordinated water retained at 80 C.",
            "verification_or_correction": "Project recalculated mass fractions and residual DMA fractions from SI Table S1 formulas. The 2023 EDX Na:Zr 1.7/K:Zr 1.6 was protocol-limited; 2025 two 1-day exchanges show near-complete but not absolute DMA removal.",
            "evidence_level_M": "M0_IBD",
            "source_location": "Nature Communications article; SI1 Table S1 and TGA; SI2 peer-review file",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Resolves DMA exchange feasibility and exposes hydration/residual-DMA uncertainty; still no GI/oral/leaching data.",
            "limitations": "Water-vapor sorption not GI fluid; no Zr leaching, cytotoxicity, oral PK or IBD data.",
        },
        {
            "evidence_id": "A39-03", "direction": "A",
            "citation": "CCDC 2167934: Experimental Crystal Structure Determination (DataCite record)",
            "year": 2022, "journal": "Cambridge Structural Database (dataset)", "doi": "10.5517/ccdc.csd.cc2brxcd",
            "pmid": "NR", "pmcid": "NR", "study_type": "dataset_record", "peer_review_status": "deposited_dataset",
            "material_or_system": "SU-102 crystal structure deposition",
            "key_new_findings": "DataCite metadata identifies CCDC 2167934, format CIF, related article Nature Water 2023 and ChemRxiv 2022; chemical subject name describes catena-[bis(dimethylammonium) bis(mu-7-hydroxy-5,10-dioxo-...tris(olate))-zirconium(IV)].",
            "verification_or_correction": "Official CCDC Access Structures search/download was blocked by an interactive validation request; no CIF downloaded; no fabricated or reconstructed CIF; local CIF SHA remains NR.",
            "evidence_level_M": "NA", "source_location": "DataCite API 10.5517/ccdc.csd.cc2brxcd; CCDC Access Structures attempt",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Dataset metadata current; no CIF retrieved",
            "phase39_relevance": "Confirms traceable deposition but not an independent project structure determination.",
            "limitations": "Metadata only; coordinates/occupancies/disorder not inspected.",
        },
        {
            "evidence_id": "A39-04", "direction": "A",
            "citation": "Svensson Grape et al., Journal of the American Chemical Society 2020, 142, 16795-16804",
            "year": 2020, "journal": "J Am Chem Soc", "doi": "10.1021/jacs.0c07525",
            "pmid": "32894014", "pmcid": "PMC7586326", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "SU-101 Bi-ellagate MOF",
            "key_new_findings": "First ellagate MOF; Bi2O(H2O)2(C14H2O8)·nH2O; ~7 A pores; neutral framework; pH 2-14 stability; H2S uptake 15.95 mmol/g; green ambient synthesis.",
            "verification_or_correction": "Comparator structure; project calculation on anhydrous core C14H6Bi2O11 gives Bi 54.4 wt% and ellagate 38.8 wt% (hydration excluded).",
            "evidence_level_M": "M0_IBD", "source_location": "Phase38 A01; Crossref/PMC metadata; ideal formula calculation in phase39_deep_audit.py",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Comparator establishing ellagate-MOF precedent and higher acid stability than SU-102.",
            "limitations": "Bi not Zr; non-IBD.",
        },
        {
            "evidence_id": "A39-05", "direction": "A",
            "citation": "Wang et al., Biomaterials Advances 2026, 181, 214646",
            "year": 2026, "journal": "Biomaterials Advances", "doi": "10.1016/j.bioadv.2025.214646",
            "pmid": "41365274", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "SU-101 Bi-ellagate MOF; oral DSS mouse colitis",
            "key_new_findings": "SU-101 5 mg/kg oral outperformed 5-ASA in DSS colitis; rod-like, zeta -38.51 mV; radical scavenging and SOD/CAT-like claims; barrier, microbiota and arginine metabolism changes.",
            "verification_or_correction": "Abstract-only capture; no free EA/Bi salt/physical mixture deconvolution found in abstract; cannot be transferred to Zr-SU-102.",
            "evidence_level_M": "M2", "source_location": "PubMed 41365274 abstract; DOI page",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Only oral ellagate-MOF in vivo precedent; raises differentiation bar for SU-102.",
            "limitations": "Abstract only; Bi not Zr; no component attribution; no independent replication.",
        },
        {
            "evidence_id": "A39-06", "direction": "A",
            "citation": "Svensson Grape et al., ChemRxiv 2025 (v2)",
            "year": 2025, "journal": "ChemRxiv", "doi": "10.26434/chemrxiv-2024-n90rn-v2",
            "pmid": "NR", "pmcid": "NR", "study_type": "preprint", "peer_review_status": "preprint_NOT_PEER_REVIEWED",
            "material_or_system": "Zr-ellagate family (guest-directed synthesis)",
            "key_new_findings": "Preprint reports a family of anionic Zr-ellagate MOFs obtained by changing guest/structure-directing species.",
            "verification_or_correction": "Not peer-reviewed; not used for definitive structure/porosity claims.",
            "evidence_level_M": "NA", "source_location": "Crossref metadata 2027-01-01",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Preprint; no retraction update detected",
            "phase39_relevance": "Indicates SU-102 is one member of a broader family; no oral data.",
            "limitations": "Preprint status; no SI/CIF verified locally.",
        },
        {
            "evidence_id": "A39-07", "direction": "A",
            "citation": "Bala et al., Journal of Pharmaceutical and Biomedical Analysis 2006, 40, 206-210",
            "year": 2006, "journal": "J Pharm Biomed Anal", "doi": "10.1016/j.jpba.2005.07.006",
            "pmid": "16111850", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "free ellagic acid",
            "key_new_findings": "Water solubility 9.7 ug/mL; pH 7.4 phosphate 33.1 ug/mL; pKa1 ~5.6; lactone opening >pH 9.6; BCS IV as summarised in project Phase12B.",
            "verification_or_correction": "Baseline free-EA solubility; full text not locally re-extracted in Phase39.",
            "evidence_level_M": "M0", "source_location": "PubMed 16111850; project Phase12B review",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Free-EA comparator for SU-102 oral delivery hypothesis.",
            "limitations": "Physicochemical only; not IBD.",
        },
        {
            "evidence_id": "A39-08", "direction": "A",
            "citation": "Marin et al., Journal of Ethnopharmacology 2013, 150, 925-934",
            "year": 2013, "journal": "J Ethnopharmacol", "doi": "10.1016/j.jep.2013.09.030",
            "pmid": "24140585", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "free ellagic acid; DSS mouse colitis",
            "key_new_findings": "Acute DSS: 2% dietary EA; chronic DSS: 0.5% dietary EA; reduced IL-6/TNF-alpha/IFN-gamma and COX-2/iNOS; blocked p38 MAPK, NF-kB and STAT3.",
            "verification_or_correction": "Abstract re-extracted 2027-01-01; dietary percent doses are far above a 5 mg/kg SU-102 scenario.",
            "evidence_level_M": "M2", "source_location": "PubMed 24140585 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Free-EA oral benchmark; shows high dietary doses used in mouse DSS studies.",
            "limitations": "Free EA; no human RCT; no SU-102.",
        },
        {
            "evidence_id": "A39-09", "direction": "A",
            "citation": "Xiong et al., European Journal of Nutrition 2025, 64, 64",
            "year": 2025, "journal": "European Journal of Nutrition", "doi": "10.1007/s00394-024-03577-7",
            "pmid": "39775279", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "free ellagic acid; DSS mouse UC",
            "key_new_findings": "EA alleviated DSS UC; Nrf2 activation with ROS/NLRP3 reduction; gut microbiota shifts.",
            "verification_or_correction": "Abstract re-extracted; dose not given in abstract.",
            "evidence_level_M": "M2", "source_location": "PubMed 39775279 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Free-EA ROS/NLRP3 mechanism comparator; cannot be attributed to SU-102.",
            "limitations": "Free EA; animal only; no target rescue; dose NR in abstract.",
        },
        {
            "evidence_id": "A39-10", "direction": "A",
            "citation": "Li et al., Food & Function 2023, 14, 7550-7561",
            "year": 2023, "journal": "Food & Function", "doi": "10.1039/d3fo01226c",
            "pmid": "37526638", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "free ellagic acid; DSS mouse chronic colitis",
            "key_new_findings": "EA reshaped gut microbiota and activated tight junction/PPAR gene expression in colon.",
            "verification_or_correction": "Abstract re-extracted; correlational microbiome data.",
            "evidence_level_M": "M2", "source_location": "PubMed 37526638 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Free-EA microbiome/barrier comparator.",
            "limitations": "Free EA; animal only; no FMT/sterile-gut causality.",
        },
        {
            "evidence_id": "A39-11", "direction": "A",
            "citation": "Peng et al., International Journal of Food Sciences and Nutrition 2023, 74, 476-486",
            "year": 2023, "journal": "Int J Food Sci Nutr", "doi": "10.1080/09637486.2023.2230525",
            "pmid": "37455358", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "free ellagic acid; TNBS rat colitis",
            "key_new_findings": "EA improved TNBS barrier dysfunction via NF-kB/RhoA-ROCK-MLC and mucin/TJ genes.",
            "verification_or_correction": "Abstract re-extracted; no dose in abstract.",
            "evidence_level_M": "M2", "source_location": "PubMed 37455358 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Free-EA barrier/mucin comparator.",
            "limitations": "Free EA; rat only; no target rescue.",
        },
        {
            "evidence_id": "A39-12", "direction": "A",
            "citation": "Liu et al., Biomolecules 2026, 16, 434",
            "year": 2026, "journal": "Biomolecules", "doi": "10.3390/biom16030434",
            "pmid": "41897369", "pmcid": "PMC13024377", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "free ellagic acid; GPR35 agonist",
            "key_new_findings": "EA is a GPR35 agonist; in vitro epithelial repair blocked by GPR35 antagonist CID2745687; in vivo DSS symptom improvement.",
            "verification_or_correction": "Abstract + target assay verified; in vivo GPR35 dependence not fully established in abstract.",
            "evidence_level_M": "M2", "source_location": "PubMed 41897369; PMC13024377 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Free-EA target mechanism comparator; requires EA release if applied to SU-102.",
            "limitations": "Free EA; antagonist only in vitro; no human.",
        },
        {
            "evidence_id": "A39-13", "direction": "A",
            "citation": "Minato et al., Molecular Nutrition & Food Research 2025, 69, e70067",
            "year": 2025, "journal": "Mol Nutr Food Res", "doi": "10.1002/mnfr.70067",
            "pmid": "40255128", "pmcid": "PMC12319513", "study_type": "clinical_proof_of_principle", "peer_review_status": "peer_reviewed",
            "material_or_system": "pomegranate juice (ellagitannin-rich food)",
            "key_new_findings": "12-week pomegranate juice intervention reduced fecal calprotectin and modulated transcriptional response in 16 IBD patients.",
            "verification_or_correction": "Food intervention not EA monomer; small sample.",
            "evidence_level_M": "M1", "source_location": "PubMed 40255128; PMC12319513 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Human IBD context for ellagitannins/EA but not SU-102 evidence.",
            "limitations": "Pomegranate juice not EA; no SU-102; small n.",
        },
        {
            "evidence_id": "S39-01", "direction": "S",
            "citation": "FDA LOKELMA (sodium zirconium cyclosilicate) prescribing information, NDA 207078",
            "year": 2026, "journal": "DailyMed/FDA label", "doi": "NR",
            "pmid": "NR", "pmcid": "NR", "study_type": "regulatory_label", "peer_review_status": "regulatory",
            "material_or_system": "sodium zirconium cyclosilicate (oral non-absorbed Zr silicate)",
            "key_new_findings": "5-15 g/day oral; formula Na1.5H0.5ZrSi3O9·2-3H2O; non-absorbed insoluble zirconium silicate; clinical urine/blood zirconium similar to untreated patients (undetectable or near LLOQ); rat mass balance recovered in feces without systemic absorption; 5 g dose contains ~400 mg sodium.",
            "verification_or_correction": "Label section 11/12.3 checked 2027-01-01; project computed Zr ~22.8 wt% (midpoint 2.5 H2O) -> 1.14-3.43 g Zr/day at 5-15 g/day material.",
            "evidence_level_M": "NA", "source_location": "DailyMed setid 90bf8e28-748d-4e4b-a19f-9cf483370eff; FDA NDA 207078",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Current label; no recall/withdrawal found",
            "phase39_relevance": "Comparator showing insoluble oral Zr at gram/day is not absorbed; does NOT set a soluble-Zr or SU-102 oral safety limit.",
            "limitations": "Insoluble silicate; non-IBD; not a soluble Zr reference dose.",
        },
        {
            "evidence_id": "S39-02", "direction": "S",
            "citation": "Greiter et al., Science of the Total Environment 2011, 409, 3701-3710",
            "year": 2011, "journal": "Science of the Total Environment", "doi": "10.1016/j.scitotenv.2011.06.031",
            "pmid": "21724239", "pmcid": "NR", "study_type": "human_tracer", "peer_review_status": "peer_reviewed",
            "material_or_system": "stable Zr isotopes in healthy adult volunteers",
            "key_new_findings": "Total fractional absorption of ingested Zr was 0.001 (0.1%) from citrate-buffered water and 0.007 (0.7%) from oxalate solution; plasma/urine follow-up to 100 days; refined compartmental biokinetic model.",
            "verification_or_correction": "Human oral absorption values are chemical-form dependent; used only as scenario range for hypothetical SU-102 leaching.",
            "evidence_level_M": "NA", "source_location": "PubMed 21724239; DOI metadata",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Basis for 0.1-0.7% absorption scenario range; no SU-102-specific absorption.",
            "limitations": "Small healthy-volunteer study; citrate/oxalate forms not SU-102.",
        },
        {
            "evidence_id": "S39-03", "direction": "S",
            "citation": "ICRP, Annals of the ICRP 1989, 20, 29-31 (Zirconium)",
            "year": 1989, "journal": "Annals of the ICRP", "doi": "10.1016/0146-6453(89)90011-0",
            "pmid": "NR", "pmcid": "NR", "study_type": "biokinetic_review", "peer_review_status": "peer_reviewed_review",
            "material_or_system": "zirconium biokinetics",
            "key_new_findings": "Gastrointestinal absorption in rats 0.03-0.2% for several chemical forms; absorbed Zr deposits selectively in skeleton (~90% retained after entry to blood); whole-body retention components include 7 d (50%) and long-term component; animal data show long bone-surface retention.",
            "verification_or_correction": "Used to distinguish systemic absorption from tissue retention; not a toxicity threshold.",
            "evidence_level_M": "NA", "source_location": "ICRP Publication 1989 DOI metadata; summary text",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Historical review; no retraction",
            "phase39_relevance": "Long-term bone retention concern if soluble Zr is absorbed repeatedly; supports compartment separation.",
            "limitations": "Radiation-protection biokinetic model; not oral toxicity limit; animal-derived absorption.",
        },
        {
            "evidence_id": "S39-04", "direction": "S",
            "citation": "US EPA Provisional Peer-Reviewed Toxicity Values for Soluble Zirconium Compounds (CASRN 7440-67-7), 2012",
            "year": 2012, "journal": "US EPA PPRTV", "doi": "NR",
            "pmid": "NR", "pmcid": "NR", "study_type": "regulatory_toxicity_review", "peer_review_status": "EPA_peer_reviewed",
            "material_or_system": "soluble zirconium compounds",
            "key_new_findings": "No RfD/RfC for zirconium in US EPA IRIS/HEAST, ATSDR or WHO; no adequate human oral dose-response; chronic rat studies have major limitations; no oral reference dose derived; Appendix screening values flagged as not a p-RfD.",
            "verification_or_correction": "Confirms that an authoritative oral Zr limit applicable to SU-102 is NR; project did not invent one.",
            "evidence_level_M": "NA", "source_location": "US EPA PPRTV PDF (hhpprtv.ornl.gov/issue_papers/Zirconium.pdf)",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Final PPRTV 2012; no retraction",
            "phase39_relevance": "Direct basis for marking oral Zr threshold NR.",
            "limitations": "Secondary regulatory review; no SU-102 data.",
        },
        {
            "evidence_id": "S39-05", "direction": "S",
            "citation": "Mirvish, Journal of the National Cancer Institute 1970, 44, 633-639",
            "year": 1970, "journal": "JNCI", "doi": "10.1093/jnci/44.3.633",
            "pmid": "11515432", "pmcid": "NR", "study_type": "kinetics", "peer_review_status": "peer_reviewed",
            "material_or_system": "dimethylamine nitrosation in aqueous/gastric model",
            "key_new_findings": "NDMA formation maximal near pH 3.4, proportional to DMA and nitrite squared, with discrepancies at pH 1-2; illustrative meal estimate <=3 ug NDMA from 12 mg DMA·HCl + 60 mg NaNO2; food slows and ascorbate inhibits.",
            "verification_or_correction": "Used only as an illustrative low-yield bound (0.0275% molar yield) for residual-DMA nitrosation; not an SU-102 measurement.",
            "evidence_level_M": "NA", "source_location": "PubMed 11515432; DOI abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Quantifies why trace residual DMA in an oral MOF is a nitrosamine hazard to specify.",
            "limitations": "Old kinetics; not a human in vivo SU-102 study; nitrite/food dependent.",
        },
        {
            "evidence_id": "S39-06", "direction": "S",
            "citation": "Carcinogenesis 1988, 9, 179-181 (methylamines in human gastric fluid)",
            "year": 1988, "journal": "Carcinogenesis", "doi": "10.1093/carcin/9.1.179",
            "pmid": "3335043", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "human gastric fluid DMA and nitrite",
            "key_new_findings": "Human gastric fluid contains 12.6 +/- 1.4 nmol/mL DMA; adding sodium nitrite formed NDMA.",
            "verification_or_correction": "Supports biological plausibility of gastric nitrosation; no SU-102 tested.",
            "evidence_level_M": "NA", "source_location": "PubMed 3335043 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Human gastric fluid is a nitrosatable environment for released DMA.",
            "limitations": "In vitro gastric fluid; nitrite added; no dose-response for MOF.",
        },
        {
            "evidence_id": "S39-07", "direction": "S",
            "citation": "Food and Chemical Toxicology 2004, 42, 51-63",
            "year": 2004, "journal": "Food and Chemical Toxicology", "doi": "10.1016/j.fct.2003.08.005",
            "pmid": "14630130", "pmcid": "NR", "study_type": "in_vitro_GI_model", "peer_review_status": "peer_reviewed",
            "material_or_system": "dynamic in vitro gastrointestinal model; nitrite + DMA/food",
            "key_new_findings": "Substantial NDMA formed when nitrite and DMA or codfish were introduced; nitrate ADI scenarios produced 2.3-422 ug NDMA in the model; orange juice/tea reduced but did not eliminate formation.",
            "verification_or_correction": "Supports hazard plausibility; model cannot be converted into SU-102 NDMA prediction.",
            "evidence_level_M": "NA", "source_location": "PubMed 14630130 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Shows food/nitrite modulation; supports measuring residual DMA/NDMA rather than assuming zero.",
            "limitations": "In vitro dynamic model; no MOF; nitrate/nitrite scenario dependent.",
        },
        {
            "evidence_id": "S39-08", "direction": "S",
            "citation": "FDA CDER Nitrosamine Impurity Acceptable Intake Limits (NDMA 96 ng/day; final guidance 2024, table updated 2026-09-24)",
            "year": 2026, "journal": "FDA guidance/web table", "doi": "NR",
            "pmid": "NR", "pmcid": "NR", "study_type": "regulatory_limit", "peer_review_status": "regulatory",
            "material_or_system": "NDMA impurity acceptable intake",
            "key_new_findings": "Recommended acceptable intake for NDMA is 96 ng/day (lifetime 1 in 100,000 cancer risk; compound-specific TD50 derivation).",
            "verification_or_correction": "Used only as a benchmark for worst-case residual-DMA nitrosation; not a measured NDMA level and not a DMA oral limit.",
            "evidence_level_M": "NA", "source_location": "FDA CDER nitrosamine AI table; FDA 2024 final guidance",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Current FDA guidance; no withdrawal",
            "phase39_relevance": "Defines the residual-DMA specification target under a worst-case nitrosation scenario.",
            "limitations": "Impurity AI for drug products; does not establish that SU-102 forms NDMA.",
        },
        {
            "evidence_id": "S39-09", "direction": "S",
            "citation": "Institute of Medicine, Dietary Reference Intakes for Vitamin A, Vitamin K, Arsenic, Boron, Chromium, Copper, Iodine, Iron, Manganese, Molybdenum, Nickel, Silicon, Vanadium, and Zinc, 2001",
            "year": 2001, "journal": "National Academies Press", "doi": "10.17226/10026",
            "pmid": "NR", "pmcid": "NR", "study_type": "dietary_reference", "peer_review_status": "expert_panel",
            "material_or_system": "manganese and zinc tolerable upper intake levels",
            "key_new_findings": "Adult UL 11 mg/day for manganese and 40 mg/day for zinc (from food, water and supplements).",
            "verification_or_correction": "Used as reference limits for oral Mn/Zn exposure comparison; not IBD-specific and not nanoparticle-specific.",
            "evidence_level_M": "NA", "source_location": "NAP DOI 10.17226/10026; chapters on Mn and Zn",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Current reference; no retraction",
            "phase39_relevance": "Shows Mn-ZIF feed upper bound can exceed adult Mn UL; ZIF-8 Zn exposure needs quantification.",
            "limitations": "General healthy population; not elemental metal nanoparticle absorption.",
        },
        {
            "evidence_id": "S39-10", "direction": "S",
            "citation": "EFSA NDA Panel, EFSA Journal 2023, 21, e8413 (manganese upper intake level)",
            "year": 2023, "journal": "EFSA Journal", "doi": "10.2903/j.efsa.2023.8413",
            "pmid": "38075631", "pmcid": "PMC10704406", "study_type": "risk_assessment", "peer_review_status": "peer_reviewed",
            "material_or_system": "manganese dietary intake",
            "key_new_findings": "No UL could be established due to insufficient dose-response data; safe level of intake 8 mg/day for adults based on high-consumer dietary intake; neurotoxicity is the critical endpoint.",
            "verification_or_correction": "Used as a second, more conservative Mn benchmark alongside IOM 11 mg/day.",
            "evidence_level_M": "NA", "source_location": "EFSA Journal DOI; PubMed 38075631; PMC10704406",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Strengthens Mn safety concern for Mn-ZIF at 10 mg/kg mAb feed stoichiometry.",
            "limitations": "Dietary safe level not a clinical limit for IBD patients.",
        },
        {
            "evidence_id": "E39-01", "direction": "E",
            "citation": "Cui et al., Journal of Nanobiotechnology 2025, 23, 301",
            "year": 2025, "journal": "Journal of Nanobiotechnology", "doi": "10.1186/s12951-025-03376-0",
            "pmid": "40247297", "pmcid": "PMC12007195", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "Lactobacillus acidophilus EVs-coated UiO-66-NH2@TNF-alpha siRNA",
            "key_new_findings": "UiO-66-NH2 synthesis: ZrCl4 120 mg + NH2-BDC 110 mg + terephthalic acid 1.9 g in DMF (two-linker feed; NH2-BDC ~5.0 mol% of total linkers); XRD and BET 1036.15->916.36 m2/g, pore volume 0.65->0.50 cm3/g; siRNA loading: 1 mg MOF + 500 nM siRNA in 4 mL (2 nmol feed; ~2.7-3.5 wt% feed if 13.5-17.5 kDa); EE shown graphically only (numeric NR); LC NR; pH 3.0 >90% release/24 h, pH 7.4 small amount; EV coating 1 mg/mL MOF + 0.5 mg/mL EV protein via extrusion; in vitro EV alone and EV@UiO-66 (no siRNA) reduce TNF-alpha >45%, UiO-66@siRNA 57%, full 78%; in vivo 200 nmol siRNA/mouse x5 d; safety 6 nmol once; no siNC; no EV@siRNA; no physical mixture; Zr leaching NR.",
            "verification_or_correction": "Correction 10.1186/s12951-025-03413-y changes corresponding-author designation only. Phase38 registry incorrectly stated 'siRNA vs siNC'; full text/SI contain no siNC, so causal level is downgraded to M2 (TNF-alpha reduction associated with siRNA but sequence specificity unproven).",
            "evidence_level_M": "M2",
            "source_location": "PMC12007195; Springer article/PDF; SI .doc (MOESM1); correction page",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Correction 10.1186/s12951-025-03413-y (author designation only); no retraction",
            "phase39_relevance": "Only one of four papers with XRD/BET-verified crystalline MOF and the strongest candidate architecture for attribution research; MOF necessity still unproven.",
            "limitations": "No siNC, no EV@siRNA, no physical mixture, no Zr leaching; 200 nmol/mouse is 100x the reported preparation feed and cannot be reconciled without unstated LC/concentration; safety dose 33x lower.",
        },
        {
            "evidence_id": "E39-02", "direction": "E",
            "citation": "Cui et al., Journal of Nanobiotechnology 2025, 23, 341 (Correction)",
            "year": 2025, "journal": "Journal of Nanobiotechnology", "doi": "10.1186/s12951-025-03413-y",
            "pmid": "NR", "pmcid": "NR", "study_type": "correction", "peer_review_status": "peer_reviewed",
            "material_or_system": "Correction to Cui 2025",
            "key_new_findings": "Correction states Chenyang Cui was incorrectly denoted corresponding author; correct corresponding authors are Zhaowei Sun and Haibo Weng. No data, figures or methods changed.",
            "verification_or_correction": "Confirms correction is administrative; not a retraction; does not resolve missing siNC or dose/loading issues.",
            "evidence_level_M": "NA", "source_location": "Springer correction page; Crossref update-to record",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Administrative correction; no retraction",
            "phase39_relevance": "Source status clarification.",
            "limitations": "Administrative only.",
        },
        {
            "evidence_id": "E39-03", "direction": "E",
            "citation": "Wu et al., Chemical Engineering Journal 2023, 468, 143655",
            "year": 2023, "journal": "Chemical Engineering Journal", "doi": "10.1016/j.cej.2023.143655",
            "pmid": "NR", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "ZIF-8/siTNF-alpha/GSH@CaCO3 (ZTGC)",
            "key_new_findings": "One-pot ZIF-8 with in-situ siTNF-alpha/GSH and CaCO3 mineralization; no XRD/BET in article/SI; siRNA EE ZIF-8/siTNF-alpha 80.29%, ZIF-8/siTNF-alpha@CaCO3 74.59%, ZIF-8/siNC@CaCO3 74.84%, ZTGC 68.84%; GSH LE 37.45%; LC NR; SGF pH 1.5 2 h -> SIF pH 6.8 4 h causes CaCO3 shell loss and size decrease; siRNA release not quantified numerically; oral 500 ug siRNA/kg + 618 ug GSH/kg x7 d in DSS+CCl4 model; controls siNC, ZIF-8/siTNF@CaCO3, ZIF-8/siNC@CaCO3, ZIF-8/GSH@CaCO3; no empty ZIF-8, no CaCO3-only, no physical mixture; RhoB fluorescence in colon/liver; Zn/Ca leaching NR.",
            "verification_or_correction": "SI Tables S1/S2 extracted; TNF-alpha mRNA text reports ~21% for G4 'outperforming' G2 ~30% and free siRNA ~92%, an internal wording/sign inconsistency; no Zn/Ca mass balance.",
            "evidence_level_M": "M3",
            "source_location": "PDF local EVID-07; Elsevier SI mmc1.docx Table S1/S2",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Best component-control structure among four (siTNF vs siNC vs GSH vs CaCO3), but lacks LC, mass balance and Zn/Ca leaching; MOF crystallinity unverified.",
            "limitations": "No XRD/BET; no LC; no Zn/Ca release or biodistribution; liver-injury co-model confounds; data wording inconsistencies.",
        },
        {
            "evidence_id": "E39-04", "direction": "E",
            "citation": "Chen et al., Journal of Controlled Release 2026, 389, 114411",
            "year": 2026, "journal": "Journal of Controlled Release", "doi": "10.1016/j.jconrel.2025.114411",
            "pmid": "41242667", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "Mn-ZIF + anti-TNF-alpha mAb + HA-PEG + Eudragit S100 (mAb-MHPE)",
            "key_new_findings": "Biomineralization-like synthesis: 500 uL mAb 1 mg/mL + 250 uL 2-MIM 13 mg/mL + 250 uL MnCl2·4H2O 7.9 mg/mL + 50 uL H2O2 3.7 mg/mL; mAb EE 94.64 +/- 1.38%; no XRD/BET/TGA/LC; XPS shows Mn4+ prevalent; mAb-MOF 171.5 nm; HA-PEG inner coating; ES100 outer coating at 1:2 w/w mAb-MHP:ES100; FaSSGF 2 h mAb release 39.95% (mAb-MHP) -> 3.87% (mAb-MHPE); oral 10 mg/kg mAb in acute DSS (6 d), TNBS (2 d) and chronic DSS (3 cycles); controls empty oral MOF, free mAb oral/i.v., mAb-MHA/MPEG/MHP/MHPE; no polymer-only, no physical mixture, no Mn-free core; Mn release in GI fluids plotted but no tissue biodistribution.",
            "verification_or_correction": "SI and synthesis feed extracted; feed Mn:mAb mass ratio = 1.097 w/w (0.548 mg Mn : 0.500 mg mAb); no LC; Mn EE measured by ICP-AES but numerical value not reported in text/SI. Conference slide reports mAb-MHPE EE 99.69% and mAb-MHP EE 96.97% (non-peer-reviewed).",
            "evidence_level_M": "M3",
            "source_location": "PDF local EVID-11; Elsevier SI mmc1.docx; CRS 2025 presentation PDF",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Highest clinical unmet need and strongest in vivo oral antibody package, but Mn feed upper bound exceeds adult Mn UL >5x; outer ES100 drives gastric protection.",
            "limitations": "No XRD/BET so Mn-ZIF identity unverified; LC NR; no Mn biodistribution; no polymer-only/physical mixture; fecal/urinary metal balance absent.",
        },
        {
            "evidence_id": "E39-05", "direction": "E",
            "citation": "Chen, C. et al. CRS 2025 Annual Meeting presentation: Metal-Organic Framework for Oral Antibody Delivery in Inflammatory Bowel Disease Treatment",
            "year": 2025, "journal": "Controlled Release Society presentation", "doi": "NR",
            "pmid": "NR", "pmcid": "NR", "study_type": "conference_presentation", "peer_review_status": "NOT_PEER_REVIEWED",
            "material_or_system": "mAb-MHP / mAb-MHPE (companion slide to Chen 2026)",
            "key_new_findings": "Slide reports mAb-MHP size 180.5 +/- 14.7 nm, EE 96.97 +/- 2.38%; mAb-MHPE size 243.4 +/- 13.8 nm, EE 99.69 +/- 0.11%; FaSSGF release profile and chronic DSS cytokine reductions.",
            "verification_or_correction": "Not peer-reviewed; EE numbers for mAb-MHPE/MHP are not present in the journal text/SI; recorded as CONFERENCE_SLIDE_ONLY and not used as primary paper values.",
            "evidence_level_M": "NA", "source_location": "controlledreleasesociety.org 2025 archival PPT PDF (3088247.pdf)",
            "access_date": ACCESS_DATE, "retraction_correction_status": "Slide; no peer review",
            "phase39_relevance": "Supplementary context only; does not fix missing LC/mass balance/Mn biodistribution.",
            "limitations": "Conference slide; no peer review; no raw data.",
        },
        {
            "evidence_id": "E39-06", "direction": "E",
            "citation": "Gao et al., Journal of Nanobiotechnology 2022, 20, 404",
            "year": 2022, "journal": "Journal of Nanobiotechnology", "doi": "10.1186/s12951-022-01603-6",
            "pmid": "36064365", "pmcid": "PMC9446571", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "SA@ZIF-8-siTNF-alpha (alginate/Ca hydrogel beads containing ZIF-8-siRNA)",
            "key_new_findings": "ZIF-8 synthesis: 10 mg zinc nitrate hexahydrate + 200 mg 2-MIM at 45 C; siRNA added during MOF fabrication but amount NR; 100 mg MOF in 5 mL 5% sodium alginate crosslinked into ~1.57 mm beads; EE 84.2% (MOF-siRNA) and 79.3% (SA@MOF-siRNA); LC NR; bead mass after pH 1.5 2 h = 54.71%, after pH 6.8 4 h = 30.2%, after pH 7.4 18 h = 11.3%; 52.3% intact siRNA in SA@MOF vs 84.12% released from bare MOF after SGF/SIF; oral 5 nmol siRNA/mouse/day in DSS; no free siRNA, no empty MOF, no SA-only; blood RhoB higher for SA@MOF than MOF; Zn leaching NR.",
            "verification_or_correction": "Correct article number is 20:404 (Phase38 registry had 384); M2 because siNC control exists but free siRNA/empty MOF/SA-only controls are absent and target validation is weak.",
            "evidence_level_M": "M2", "source_location": "PDF local EVID-13; PMC9446571 article text",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Shows alginate shell, not MOF, provides the dominant gastric/intestinal protection (52.3% intact vs 84.12% released from bare MOF).",
            "limitations": "No LC/Zn leaching; no free siRNA/empty MOF/SA-only; no XRD/BET; systemic RhoB signal not metal PK.",
        },
        {
            "evidence_id": "E39-07", "direction": "E",
            "citation": "Targeted oral delivery of microencapsulated TNF-alpha siRNA in an experimental model of colitis, Drug Delivery and Translational Research 2025",
            "year": 2025, "journal": "Drug Delivery and Translational Research", "doi": "10.1007/s13346-025-01936-3",
            "pmid": "40770585", "pmcid": "NR", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "TNF-alpha siRNA lipid nanoparticles in gastroresistant alginate microparticles (non-MOF)",
            "key_new_findings": "Encapsulation yield of siRNA and LNPs in microparticles >=90%; oral administration reduced clinical score/therapeutic index in TNBS colitis; near-complete tissue damage removal; biodistribution showed colon targeting and LNP/microparticle colocalization.",
            "verification_or_correction": "Non-MOF comparator showing oral siRNA protection/targeting is achievable without MOF.",
            "evidence_level_M": "M2", "source_location": "PubMed 40770585 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Sets comparator bar for MOF oral siRNA carrier necessity.",
            "limitations": "Abstract-only capture; mouse TNBS; no clinical data.",
        },
        {
            "evidence_id": "E39-08", "direction": "E",
            "citation": "Oral TNF-alpha siRNA delivery via milk-derived exosomes for effective treatment of inflammatory bowel disease, Bioactive Materials 2024, 34, 138-149",
            "year": 2024, "journal": "Bioactive Materials", "doi": "10.1016/j.bioactmat.2023.12.010",
            "pmid": "38223538", "pmcid": "PMC10784143", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "milk-derived exosomes loaded with TNF-alpha siRNA (non-MOF)",
            "key_new_findings": "Milk exosomes protect siRNA and reach colonic tissue after oral administration; reduced TNF-alpha and alleviated DSS colitis.",
            "verification_or_correction": "Non-MOF oral siRNA comparator.",
            "evidence_level_M": "M2", "source_location": "PubMed 38223538; PMC10784143 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Shows biologic vesicle carriers can achieve oral siRNA delivery without metal.",
            "limitations": "Abstract-only capture; milk exosome standardization/regulatory issues.",
        },
        {
            "evidence_id": "E39-09", "direction": "E",
            "citation": "Faggiani et al., Translational Gastroenterology and Hepatology 2026, 11, 53 (SOR102)",
            "year": 2026, "journal": "Translational Gastroenterology and Hepatology", "doi": "10.21037/tgh-2026-0032",
            "pmid": "42291178", "pmcid": "PMC13263963", "study_type": "clinical_proof_of_concept", "peer_review_status": "peer_reviewed",
            "material_or_system": "SOR102 oral gut-restricted bispecific anti-TNF/anti-IL-23 domain antibody",
            "key_new_findings": "Three-part clinical development program in healthy participants and UC patients evaluating safety/tolerability of orally delivered gut-restricted biologic.",
            "verification_or_correction": "Non-MOF oral biologic clinical comparator; demonstrates oral anti-TNF/IL-23 biologic feasibility is already being tested clinically.",
            "evidence_level_M": "NA", "source_location": "PubMed 42291178; PMC13263963 article",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Raises the translational bar: MOF oral antibody must beat non-MOF oral biologic platforms, not just oral free mAb.",
            "limitations": "Domain antibody format, not full mAb; early clinical safety study.",
        },
        {
            "evidence_id": "E39-10", "direction": "E",
            "citation": "Development and potential application of an oral ColoPulse infliximab tablet with colon specific release: a feasibility study, International Journal of Pharmaceutics 2016, 505, 175-186",
            "year": 2016, "journal": "International Journal of Pharmaceutics", "doi": "10.1016/j.ijpharm.2016.03.027",
            "pmid": "26997425", "pmcid": "NR", "study_type": "primary_formulation", "peer_review_status": "peer_reviewed",
            "material_or_system": "oral ileo-colonic targeted infliximab tablet (non-MOF)",
            "key_new_findings": "5 mg infliximab tablets with enteric ColoPulse coating; stability and release feasibility demonstrated.",
            "verification_or_correction": "Non-MOF oral antibody comparator.",
            "evidence_level_M": "NA", "source_location": "PubMed 26997425 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Shows enteric tablet protection is achievable without MOF.",
            "limitations": "Feasibility/stability only; no clinical efficacy.",
        },
        {
            "evidence_id": "E39-11", "direction": "E",
            "citation": "Infliximab formulation strategy for a stable ileo-colonic targeted oral dosage form intended for topical IBD treatment, Journal of Drug Delivery Science and Technology 2021, 64, 102552",
            "year": 2021, "journal": "Journal of Drug Delivery Science and Technology", "doi": "10.1016/j.jddst.2021.102552",
            "pmid": "NR", "pmcid": "NR", "study_type": "primary_formulation", "peer_review_status": "peer_reviewed",
            "material_or_system": "sugar-glass infliximab + ileo-colonic targeted tablet (non-MOF)",
            "key_new_findings": "IFX in sugar glass matrix compounded into ColoPulse-IFX tablets; stable, potent and coating performance maintained during storage.",
            "verification_or_correction": "Non-MOF oral antibody comparator.",
            "evidence_level_M": "NA", "source_location": "Crossref metadata; ScienceDirect abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Demonstrates oral antibody formulation progress outside MOF field.",
            "limitations": "Formulation/stability only; no clinical efficacy.",
        },
        {
            "evidence_id": "E39-12", "direction": "E",
            "citation": "Mow et al., International Journal of Molecular Sciences 2026, 27, 3758",
            "year": 2026, "journal": "International Journal of Molecular Sciences", "doi": "10.3390/ijms27093758",
            "pmid": "42123342", "pmcid": "PMC13164188", "study_type": "primary", "peer_review_status": "peer_reviewed",
            "material_or_system": "oral colon-targeted lipid nanoparticles (upadacitinib)",
            "key_new_findings": "Oral colon-targeted LNP enhanced UPA delivery/efficacy in murine UC.",
            "verification_or_correction": "Existing non-MOF oral comparator; UPA already has oral clinical use.",
            "evidence_level_M": "M2", "source_location": "Phase38 registry E11; PubMed 42123342 abstract",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Shows oral small-molecule/LNP competition; MOF must demonstrate incremental value.",
            "limitations": "Not MOF; not antibody/siRNA.",
        },
        {
            "evidence_id": "E39-13", "direction": "E",
            "citation": "Danese et al., The Lancet 2022, 399, 2113-2128",
            "year": 2022, "journal": "The Lancet", "doi": "10.1016/S0140-6736(22)00581-5",
            "pmid": "35644166", "pmcid": "NR", "study_type": "clinical_trial", "peer_review_status": "peer_reviewed",
            "material_or_system": "upadacitinib oral JAK1 inhibitor (UC phase 3)",
            "key_new_findings": "Oral UPA 45 mg induction then 15/30 mg maintenance achieved clinical/endoscopic remission in moderate-to-severe UC.",
            "verification_or_correction": "Establishes high oral small-molecule clinical bar.",
            "evidence_level_M": "NA", "source_location": "PubMed 35644166; Phase38 registry E12",
            "access_date": ACCESS_DATE, "retraction_correction_status": checked,
            "phase39_relevance": "Clinical comparator for oral therapy; not a biologic.",
            "limitations": "Not MOF; not siRNA/antibody.",
        },
    ]
    return rows


def gate_rows() -> list[dict]:
    rows = [
        {
            "gate_id": "G1-01", "category": "structure_identity",
            "question": "Can the official SU-102 CIF be obtained and independently reanalysed?",
            "available_evidence": "CCDC 2167934 DataCite metadata exists (CIF format; related article/preprint). Official CCDC Access Structures search/download returned an interactive validation/captcha; no CIF file was downloaded. Local CIF is absent.",
            "evidence_source": "DataCite 10.5517/ccdc.csd.cc2brxcd; CCDC Access Structures attempt 2027-01-01",
            "status": "PARTIAL_METADATA_ONLY",
            "decision_impact": "Cannot claim independent CIF refinement, occupancy audit or topology recalculation; published structure only.",
            "falsification_or_reopen_condition": "Obtain official CIF through CCDC/author; record SHA-256; independently parse composition/occupancy/Zr-O topology without editing original.",
            "notes": "No fabricated or reconstructed CIF; G1 not fully passed.",
        },
        {
            "gate_id": "G1-02", "category": "structure_identity",
            "question": "Are space group, topology, node and channel geometry documented?",
            "available_evidence": "Published 3D ED: R-3c (No. 14), pts net, isolated ZrO8 square antiprism (CN=8), each Zr chelated by four ellagate catecholates, 12 A 1D channels along c; Pawley a=35.396 A, c=16.450 A; 3D ED a=36.197 A, c=16.316 A, R1=0.1650.",
            "evidence_source": "Nature Water 2023 main text and SI Tables 1-2",
            "status": "PASS_LITERATURE_ONLY",
            "decision_impact": "Structure identity is traceable enough for literature-based gate analysis, but not a project independent determination.",
            "falsification_or_reopen_condition": "Contradicted if official CIF/refinement shows different connectivity, disorder or formula.",
            "notes": "All structural attributes in Phase39 are labelled published/literature, not project CIF recomputation.",
        },
        {
            "gate_id": "G1-03", "category": "stoichiometry_charge",
            "question": "Are formula, charge balance and mass fractions internally consistent?",
            "available_evidence": "DMA2[Zr(C14H3O8)2]·6H2O: Zr4+ + 2 ellagate3- = -2, balanced by 2 DMA+; project recomputed MW 889.84, Zr 10.25 wt%, ellagate 67.24 wt%, DMA 10.36 wt%, H2O 12.15 wt%; activated 0-H2O formula MW 781.75, Zr 11.67 wt%.",
            "evidence_source": "Published formula + project phase39_deep_audit.py calculation",
            "status": "PASS_PROJECT_COMPUTED_FROM_PUBLISHED_FORMULA",
            "decision_impact": "Charge and stoichiometry are consistent; EA is a framework ligand, not a guest.",
            "falsification_or_reopen_condition": "Recompute after official CIF occupancy/water content is known.",
            "notes": "Computed from published formula, not from local CIF.",
        },
        {
            "gate_id": "G1-04", "category": "stoichiometry_hydration",
            "question": "What is the hydration/activation stoichiometry and Zr wt% basis?",
            "available_evidence": "2023 uses 6 H2O as-synthesized and 0 H2O activated formula; 2025 SI uses 6 H2O for DMA-SU-102 and 10 H2O for Li/Na/K/Mg-exchanged forms; TGA shows coordinated water retained at 80 C. Project Zr wt% spans 9.62-11.79% across published forms. 2023 main-text activated CHN 'expected' (C 47.46, H 2.74, N 6.92%) does not match the SI activated formula (project computed C 49.17, H 2.83, N 3.58%) and measured C 46.91, H 3.94, N 2.78%; bulk CHN is batch/guest dependent.",
            "evidence_source": "Nature Water 2023 SI; Nat Commun 2025 SI Table S1/TGA",
            "status": "INCONSISTENT_HYDRATION_MODELS",
            "decision_impact": "Dose and metal-fraction calculations must state hydration basis; a single 'activated' Zr wt% is not defensible across studies.",
            "falsification_or_reopen_condition": "Resolve water content per batch by TGA/Karl Fischer and match to dose basis.",
            "notes": "Hydration differences change Zr wt% by ~10-15% relative and exchanged forms by more due to 10 H2O.",
        },
        {
            "gate_id": "G1-05", "category": "counterion_exchange",
            "question": "Can DMA+ be exchanged for Na+/K+? How complete?",
            "available_evidence": "2023: 2 x 30 min 1 M MCl at RT gives EDX Na:Zr 1.7+/-0.3 and K:Zr 1.6+/-0.3 (partial exchange) and qualitative NMR DMA absence; 2025: two 1-day 1 M MCl exchanges give ICP-MS near-stoichiometric exchange: Li 99.75%, Na 98.25%, K 98.95%, Mg 95.7%, TMA ~100%.",
            "evidence_source": "Nature Water 2023 SI Table 3; Nat Commun 2025 main text/SI Table S1",
            "status": "PROTOCOL_DEPENDENT_PARTIAL_TO_NEAR_COMPLETE",
            "decision_impact": "Near-complete Na/K exchange is experimentally achievable, but the original short protocol is not sufficient for 'DMA-free' claims.",
            "falsification_or_reopen_condition": "Need batch-specific residual DMA quantification (e.g., HPLC/LC-MS/NMR) on the exact oral batch.",
            "notes": "2025 exchange shows the material is not intrinsically limited to 1.6-1.7 cation/Zr.",
        },
        {
            "gate_id": "G1-06", "category": "counterion_residual",
            "question": "Is the material truly DMA-free after exchange?",
            "available_evidence": "2025 SI Table S1 formulas retain residual DMA: Li 0.005, Na 0.035, K 0.021, Mg 0.086 DMA per Zr (0.25-4.3% of original 2 DMA/Zr). Measured CHN N: Li 0.11%, Na <0.10%, K 0.15%, Mg 0.22%, TMA 2.64%. No direct NDMA measurement.",
            "evidence_source": "Nat Commun 2025 SI Table S1; project residual-DMA calculations",
            "status": "NEAR_COMPLETE_NOT_ABSOLUTE_DMA_FREE",
            "decision_impact": "Na/K/Mg forms reduce DMA by 95.7-99.0%, but residual is nonzero and quantitatively uncertain near CHN detection; a nitrosamine specification is needed.",
            "falsification_or_reopen_condition": "Report residual DMA by a validated low-LOD method and NDMA after simulated gastric nitrite challenge.",
            "notes": "TMA form is not an oral candidate; Mg residual DMA is highest (0.086/Zr).",
        },
        {
            "gate_id": "G1-07", "category": "ligand_chemistry",
            "question": "How does coordination change ellagic acid catechol/lactone groups?",
            "available_evidence": "Framework ellagate is C14H3O8^3-: 3 of 4 phenolic oxygens deprotonated, one phenol H remains and H-bonds along c-axis helices; two catechol chelation sites engage Zr; lactone carbonyls protrude into channels; Zr(IV) has no Ce(III)/Ce(IV)-like redox couple.",
            "evidence_source": "Nature Water 2023 main text/Fig. 1; SI NMR; project chemistry audit",
            "status": "PASS_LITERATURE_ONLY",
            "decision_impact": "Classical free-EA catechol antioxidant chemistry is substantially disrupted; residual one OH is H-bonded, not a free catechol. Antioxidant retention is unproven.",
            "falsification_or_reopen_condition": "Requires direct radical-scavenging/ROS assays on SU-102 vs free EA and metal salts.",
            "notes": "Coordination does not prove zero antioxidant activity; it shifts burden of proof.",
        },
        {
            "gate_id": "G2-01", "category": "GI_stability",
            "question": "Is SU-102 stable at pH 3-12?",
            "available_evidence": "10 mg solid in 1 mL solution, 24 h, PXRD retained at pH 3-12; water-treatment PXRD also retained.",
            "evidence_source": "Nature Water 2023 main text; SI Fig. 19/21",
            "status": "PASS_BULK_PXRD_24H",
            "decision_impact": "Supports short-term bulk stability in mild acid to base, not GI fluid stability or site integrity.",
            "falsification_or_reopen_condition": "Add BET/composition/leaching after exposure; PXRD alone cannot exclude pore collapse or partial dissolution.",
            "notes": "24 h screening, not simulated gastric/intestinal fluids.",
        },
        {
            "gate_id": "G2-02", "category": "GI_stability",
            "question": "What happens at extreme pH (0 and 14)?",
            "available_evidence": "pH 0: complete transformation to ellagic acid hydrate (CCDC 1149400); pH 14 also transforms by PXRD.",
            "evidence_source": "Nature Water 2023 SI Fig. 19",
            "status": "FAIL_EXTREME_ACID_BASE",
            "decision_impact": "Acid degradation is real at pH 0; pH 1.2 cannot be assumed stable.",
            "falsification_or_reopen_condition": "Direct pH 1.2/1.5 SGF with pepsin and ionic strength must be measured; no interpolating between pH 0 and pH 2.",
            "notes": "pH 0 is not gastric pH; pH 14 is not colonic pH, but defines chemical boundaries.",
        },
        {
            "gate_id": "G2-03", "category": "GI_stability",
            "question": "Is SU-102 stable in gastric pH 1.2-1.5 / SGF?",
            "available_evidence": "pH 1.2-1.5 SGF with pepsin: NR. Closest datum: SMT adsorption at pH 2 for up to 24 h; SI Fig. 33b PXRD peak positions retained with intensity changes. No BET/composition/Zr leaching at pH 2.",
            "evidence_source": "Nature Water 2023 SI Fig. 33b; no direct pH 1.2 data in 2023/2025 papers",
            "status": "NR_PH1_2_NO_INTERPOLATION",
            "decision_impact": "Critical unresolved gate for intact oral framework; requires enteric coating or direct data. pH 2 retention does not prove pH 1.2 stability.",
            "falsification_or_reopen_condition": "Direct PXRD + BET + Zr/ligand release in USP SGF pH 1.2 for 2 h; if rapid transformation, stop uncoated oral intact-framework claim.",
            "notes": "Task explicitly forbids interpolating pH 0 and pH 3 results; pH 2 is supportive but still above gastric range.",
        },
        {
            "gate_id": "G2-04", "category": "GI_stability",
            "question": "Is SU-102 stable in PBS at 37 C?",
            "available_evidence": "PBS 37 C >14 d PXRD retained with some intensity changes; no BET, composition, Zr, or EA release after PBS.",
            "evidence_source": "Nature Water 2023 SI Fig. 20",
            "status": "PARTIAL_PXRD_ONLY",
            "decision_impact": "Supports aqueous persistence but does not prove porosity or absence of slow leaching; could also mean too stable to release EA in colon.",
            "falsification_or_reopen_condition": "Measure BET, Zr ICP-MS, EA release and mass balance in PBS/colonic fluids over time.",
            "notes": "Stability and release must be assessed together.",
        },
        {
            "gate_id": "G2-05", "category": "GI_stability",
            "question": "Does PXRD retention guarantee all structural sites remain intact?",
            "available_evidence": "After hydrothermal treatment 180 C 24 h, PXRD retained but BET fell 472->361 m2/g (-23.5%) and pore volume 0.32->0.28 cm3/g (-12.5%).",
            "evidence_source": "Nature Water 2023 SI Figs. 21-22",
            "status": "PXRD_PASS_BUT_POROSITY_LOSS",
            "decision_impact": "Direct counterexample to equating PXRD peaks with full structural/pore integrity; must use multiple methods.",
            "falsification_or_reopen_condition": "Any GI stability claim must include at least PXRD + N2 sorption/BET or equivalent + metal/ligand release.",
            "notes": "Key methodological finding for A2.",
        },
        {
            "gate_id": "G2-06", "category": "GI_stability",
            "question": "What is known about SIF, bile salts, enzymes and mucus?",
            "available_evidence": "Simulated intestinal fluid, bile salts, intestinal enzymes and mucus diffusion/retention for SU-102: NR in 2023/2025 papers.",
            "evidence_source": "Literature search + article/SI audit",
            "status": "NR",
            "decision_impact": "Cannot claim colonic stability/transport; need environment matrix including FaSSIF/FaSSCF, bile, pepsin/pancreatin, mucin.",
            "falsification_or_reopen_condition": "Direct in vitro GI matrix with PXRD/BET/ICP-MS/HPLC and particle tracking.",
            "notes": "Absence of data is not evidence of stability.",
        },
        {
            "gate_id": "G2-07", "category": "ligand_leaching",
            "question": "Does SU-102 release ellagic acid in water/GI fluids?",
            "available_evidence": "Water-treatment tests (tap water/wastewater, hours) found no detectable EA leaching by HPLC and PXRD unchanged; no GI/bile/enzyme/colon release curves; pH 0 converts to EA hydrate.",
            "evidence_source": "Nature Water 2023 main text; methods HPLC conditions; SI Fig. 32/33",
            "status": "PARTIAL_WATER_ONLY",
            "decision_impact": "No direct evidence of EA release in the colon; if SU-102 is too stable, M2 fails; if pH 0-like dissolution occurs in stomach, M1/M2 both lose intact carrier.",
            "falsification_or_reopen_condition": "Measure EA release (free vs bound) and mass balance in SGF/SIF/colonic medium; quantify intact framework and degradation products.",
            "notes": "HPLC water treatment is not a drug-release study.",
        },
        {
            "gate_id": "G2-08", "category": "metal_leaching",
            "question": "Does Zr leach from SU-102 in GI fluids or water?",
            "available_evidence": "Zr ICP-MS/OES leaching: NR in 2023 and 2025 papers; water-treatment study measured only EA by HPLC, not Zr.",
            "evidence_source": "Nature Water 2023; Nat Commun 2025; no Zr leaching data",
            "status": "NR",
            "decision_impact": "G6 cannot pass; 'no Zr leaching' must not be claimed. Total Zr is 9.6-11.7 wt% depending form.",
            "falsification_or_reopen_condition": "Quantify Zr in supernatant/dialysate by ICP-MS at GI pH, with mass balance and speciation.",
            "notes": "No safety threshold can convert absent leaching data into safety.",
        },
        {
            "gate_id": "G2-09", "category": "enteric_coating",
            "question": "Could enteric coating solve gastric instability, and would it confound attribution?",
            "available_evidence": "No coated SU-102 data. In Chen 2026, Eudragit S100 outer coating reduced FaSSGF mAb release from 39.95% to 3.87% for Mn-ZIF/mAb; coated free EA or coated empty SU-102 have not been tested.",
            "evidence_source": "Chen 2026 J Control Release; no SU-102 coating study",
            "status": "UNTESTED_ATTRIBUTION_CONFOUND",
            "decision_impact": "Coating could protect SU-102 through stomach, but then protection is attributable to coating; coated free EA and coating-only controls are required to claim SU-102 gain.",
            "falsification_or_reopen_condition": "Compare coated SU-102 vs coated free EA vs coating-only vs uncoated SU-102 in SGF/SIF and efficacy.",
            "notes": "Enteric coating shifts the hypothesis from acid-stable MOF to colon-targeted coated formulation.",
        },
        {
            "gate_id": "G3-01", "category": "zirconium_exposure",
            "question": "What is the total and leachable Zr exposure at a hypothetical oral dose?",
            "available_evidence": "5 mg/kg mouse scenario (anchored to SU-101 oral dose, NOT an SU-102 dose): hydrate 28.38 mg material/day adult HED -> 2.91 mg total Zr/day; activated 3.31 mg/day; Na/K/Mg hydrated forms 2.73-2.89 mg/day. Leaching fraction NR; if 100% leached and 0.1-0.7% absorbed (human Zr citrate/oxalate), systemic Zr ~0.003-0.020 mg/day; if 100% absorbed, 2.91 mg/day.",
            "evidence_source": "Project calculation; Greiter 2011; ICRP 1989; LOKELMA label",
            "status": "SCENARIO_ONLY_NO_THRESHOLD",
            "decision_impact": "No authoritative oral Zr limit exists (US EPA PPRTV: no RfD/RfC). Total exposure is far below oral SZC 1.1-3.4 g Zr/day (non-absorbed), but absorbed soluble Zr is retained in bone for long periods. Cannot declare safe or unsafe.",
            "falsification_or_reopen_condition": "Measure actual leached/absorbed fraction and tissue retention; define comparator only after chemical form is known.",
            "notes": "Distinguish total ingested, leached, absorbed and retained quantities; no invented limit.",
        },
        {
            "gate_id": "G3-02", "category": "dma_ndma",
            "question": "Is residual DMA a nitrosamine prerequisite risk?",
            "available_evidence": "Original DMA 2/Zr (10.36-11.79 wt%). 2025 exchanged forms: Na 0.035/Zr (0.176 wt%), K 0.021/Zr (0.102 wt%), Mg 0.086/Zr (0.442 wt%), Li 0.005/Zr (0.025 wt%). At 28.38 mg/day adult, Na-form DMA ~0.050 mg/day; worst-case 100% nitrosation gives ~80,000 ng NDMA/day vs FDA AI 96 ng/day; at an illustrative 0.0275% molar yield (Mirvish 1970 upper meal estimate) ~22 ng/day; intact DMA form gives ~1,300 ng/day at the same low yield. No NDMA measured.",
            "evidence_source": "Nat Commun 2025 SI; Mirvish 1970; Carcinogenesis 1988; Food Chem Toxicol 2004; FDA NDMA AI 96 ng/day; project calculation",
            "status": "HAZARD_UNQUANTIFIED_SCENARIO",
            "decision_impact": "Residual DMA must be specified and tested; 'near-complete exchange' is not the same as DMA-free. Worst-case depends strongly on nitrosation yield, food/nitrite/ascorbate and whether DMA is released in stomach.",
            "falsification_or_reopen_condition": "Validated residual DMA assay plus simulated gastric nitrite/NDMA formation test; set specification before oral development.",
            "notes": "Scenarios are not measurements; actual nitrosation yield in patients is unknown.",
        },
        {
            "gate_id": "G4-01", "category": "mechanism_M1",
            "question": "Does intact SU-102 framework itself have antioxidant/anti-inflammatory activity?",
            "available_evidence": "No SU-102 cell/animal/catalytic data. SU-101 abstract claims radical scavenging/SOD/CAT-like activity (Bi system, no component split). SU-102 is a visible-light photocatalyst (band gap 2.73 eV) generating ROS for SMT degradation; Zr(IV) lacks Ce-like redox cycling.",
            "evidence_source": "Nature Water 2023 SI Fig. 35; Wang 2026 abstract; project chemistry audit",
            "status": "UNVERIFIED_WEAK_AND_POSSIBLY_PRO_OXIDANT",
            "decision_impact": "M1 is speculative; visible-light ROS generation is a potential pro-oxidant liability, not evidence of antioxidant activity.",
            "falsification_or_reopen_condition": "Direct dark/light ROS scavenging and cell assays comparing SU-102, free EA, Zr salt, physical mixture and SU-101; no Ce-MOF analogy.",
            "notes": "Do not transfer Ce-MOF SOD/CAT mechanism to Zr-SU-102.",
        },
        {
            "gate_id": "G4-02", "category": "mechanism_M2",
            "question": "Does SU-102 release free EA that produces the observed/expected bioactivity?",
            "available_evidence": "No GI/colonic EA release curve; water-treatment HPLC no detectable EA; PBS >14 d PXRD stable; pH 0 transforms to EA hydrate. Free EA has M2 animal DSS/TNBS data (some at 2%/0.5% diet), but SU-102 has no IBD data.",
            "evidence_source": "Nature Water 2023; free-EA literature A39-08..A39-12",
            "status": "NO_DIRECT_RELEASE_EVIDENCE",
            "decision_impact": "M2 is plausible only if release occurs; stable PBS suggests release may be too slow in colon. Free EA animal evidence cannot be transferred to SU-102 without release data.",
            "falsification_or_reopen_condition": "Time-resolved EA release/mass balance in SGF/SIF/colonic medium and comparison of SU-102 vs free EA vs physical mixture.",
            "notes": "EA is a framework ligand, not a loaded guest.",
        },
        {
            "gate_id": "G4-03", "category": "mechanism_M3",
            "question": "Does SU-102 ion exchange/guest loading provide a distinct IBD mechanism?",
            "available_evidence": "Anionic 12 A 1D channels; Na/K/Li/Mg/TMA exchange; cationic EOC adsorption (atenolol loading 0.20+/-0.03 mg/mg = ~20 wt%; regenerated ~100% with saturated NaCl); no IBD drug loading/release; EA is anionic framework ligand so M3 is not applicable to EA itself.",
            "evidence_source": "Nature Water 2023 main text/SI Fig. 34; Nat Commun 2025",
            "status": "DEMONSTRATED_MATERIAL_FUNCTION_NOT_IBD_MECHANISM",
            "decision_impact": "M3 is the only experimentally demonstrated function of SU-102 (cation exchange/adsorption), but it applies to cationic co-drugs (e.g., berberine-type) not to EA; no IBD evidence.",
            "falsification_or_reopen_condition": "If pursued, test cationic IBD drug loading/release, competition with GI cations, framework integrity, and local efficacy vs free drug.",
            "notes": "This is a distinct hypothesis from 'SU-102 delivers EA'.",
        },
        {
            "gate_id": "G4-04", "category": "mechanism_antioxidant",
            "question": "Is antioxidant activity of coordinated ellagate retained?",
            "available_evidence": "Free EA radical scavenging depends on catechol OH; SU-102 ellagate has 3/4 phenolic O deprotonated/coordinated and only one protonated phenol H-bonded; no DPPH/ABTS/ORAC/cell ROS assay for SU-102; lactone carbonyls retained; UV-vis band gap 2.73 eV with photocatalytic ROS generation.",
            "evidence_source": "Nature Water 2023; Phase12B EA chemistry; project functional-group audit",
            "status": "UNVERIFIED_REDUCED_PLAUSIBILITY",
            "decision_impact": "Cannot claim 'ligand is drug = activity retained'; may be reduced or context-dependent (antioxidant vs photocatalytic pro-oxidant).",
            "falsification_or_reopen_condition": "Measure radical scavenging and cellular ROS with SU-102 vs free EA vs ZrOCl2 vs physical mixture under dark/light.",
            "notes": "Only one phenolic OH remains; catechol chelation is engaged.",
        },
        {
            "gate_id": "G5-01", "category": "differentiation_SU101",
            "question": "Is SU-102 differentiated from Bi-SU-101?",
            "available_evidence": "SU-101: Bi-ellagate, ~7 A neutral framework, pH 2-14 stable, H2S uptake 15.95 mmol/g, 2026 oral DSS 5 mg/kg abstract with SOD/CAT-like/barrier/microbiota claims; SU-102: Zr-ellagate, 12 A anionic framework, pH 3-12 (pH 0 transforms), ion exchange, no IBD data. Ideal anhydrous SU-101 is ~54.4 wt% Bi/38.8 wt% ellagate; SU-102 hydrate is 10.25 wt% Zr/67.24 wt% ellagate.",
            "evidence_source": "Grape 2020; Wang 2026 abstract; Nature Water 2023; project calculations",
            "status": "POTENTIAL_NOT_DEMONSTRATED",
            "decision_impact": "SU-102 has higher ligand fraction, lower metal mass fraction and unique cation exchange, but SU-101 already has oral IBD precedent and better acid range. Zr vs Bi safety not directly comparable; no head-to-head.",
            "falsification_or_reopen_condition": "Demonstrate a function SU-101 cannot provide (cationic co-drug exchange) or a clear Zr-vs-Bi safety advantage with leaching/tissue data; otherwise differentiation is narrative only.",
            "notes": "Do not treat Bi heavy-metal risk as proven superior without data.",
        },
        {
            "gate_id": "G5-02", "category": "differentiation_free_EA",
            "question": "Is SU-102 better than free ellagic acid or a simple enteric EA formulation?",
            "available_evidence": "Free EA has M2 DSS/TNBS animal data at dietary 2%/0.5% (acute/chronic; doses much higher than a 5 mg/kg SU-102 scenario) but is BCS IV with low solubility; no SU-102 vs free EA release/activity/efficacy comparison.",
            "evidence_source": "Bala 2006; Marin 2013; Xiong 2025; Li 2023; Peng 2023",
            "status": "NOT_DEMONSTRATED",
            "decision_impact": "If SU-102 only acts by releasing EA, a simpler enteric EA formulation may be preferable; SU-102 must show a unique delivery/retention/ion-exchange gain without extra metal/DMA risk.",
            "falsification_or_reopen_condition": "Head-to-head SU-102 vs free EA vs physical mixture at matched EA dose with release and efficacy readouts.",
            "notes": "Free EA dose in mouse diet is not directly equivalent to 5 mg/kg SU-102.",
        },
        {
            "gate_id": "G5-03", "category": "overall_decision",
            "question": "Does the SU-102 core oral hypothesis pass Phase39 prerequisites?",
            "available_evidence": "Identity PASS (literature only); GI stability unverified at pH 1.2; DMA exchange near-complete but residual/nitrosamine unresolved; Zr leaching NR and no oral limit; M1/M2 unproven; M3 only for cationic guests; differentiation potential only. No SU-102 IBD data.",
            "evidence_source": "Phase39 synthesis",
            "status": "HOLD_UNVERIFIED",
            "decision_impact": "Do not advance SU-102 as an oral EA/IBD candidate; retain only as a narrow structural/ion-exchange reserve. No parallel material main line.",
            "falsification_or_reopen_condition": "Reopen only with official CIF + pH 1.2/SGF stability + Zr ICP-MS + residual DMA/NDMA specification + EA release/activity + head-to-head SU-101/free-EA evidence.",
            "notes": "Downgrade from Phase38 CONDITIONAL_GO based on deeper evidence and unresolved gates.",
        },
    ]
    return rows


def attribution_rows() -> list[dict]:
    rows: list[dict] = []

    def add(study, system, architecture, control_type, reported, result, confounder, M, necessity, source):
        rows.append({
            "entry_id": f"{study}-{len(rows)+1:02d}",
            "study_id": study,
            "system": system,
            "architecture_or_location": architecture,
            "control_type": control_type,
            "control_reported": reported,
            "result_or_role": result,
            "remaining_confounder": confounder,
            "evidence_level_M": M,
            "mof_necessity_status": necessity,
            "source": source,
        })

    cui_sys = "UiO-66-NH2@TNF-alpha siRNA + L. acidophilus EV coating"
    cui_arch = "UiO-66-type crystalline core; siRNA surface electrostatic adsorption (pores ~6 A cannot admit >20 A siRNA); EV bilayer coating; not pore encapsulation"
    cui_src = "Cui 2025 J Nanobiotechnol 23:301; PMC12007195; SI MOESM1"
    add("E03", cui_sys, cui_arch, "free_cargo", "REPORTED",
        "Free TNF-alpha siRNA in vitro/in vivo; free siRNA alone inactive in vitro; in vivo free siRNA group did not improve; no siNC control.",
        "Free siRNA has no protection; but no non-targeting siRNA to exclude sequence-independent effects.",
        "M2", "NOT_PROVEN", cui_src)
    add("E03", cui_sys, cui_arch, "empty_MOF", "REPORTED",
        "Empty UiO-66-NH2 in vitro lacks anti-inflammatory activity; in vivo empty MOF group did not improve body weight/DAI vs DSS.",
        "Confirms MOF alone is not the main anti-inflammatory agent, but no EV@MOF-only in vivo comparison.",
        "M2", "NOT_PROVEN", cui_src)
    add("E03", cui_sys, cui_arch, "physical_mixture", "NOT_REPORTED",
        "Physical mixture of UiO-66-NH2 + free siRNA not tested.",
        "Cannot distinguish loading/condensation from simple co-administration.",
        "M2", "NOT_TESTED", cui_src)
    add("E03", cui_sys, cui_arch, "loaded_MOF", "REPORTED",
        "UiO-66-NH2@siRNA reduced TNF-alpha 57% in LPS macrophages; in vivo improved vs free siRNA/empty MOF; pH 3 >90% release/24 h.",
        "Loading stably associates siRNA and acid-labile core releases it; MOF surface adsorption not pore loading; no LC numeric.",
        "M2", "PARTIAL_CONTRIBUTION", cui_src)
    add("E03", cui_sys, cui_arch, "polymer_or_coating_only", "REPORTED",
        "EV alone and EV@UiO-66 (no siRNA) reduced TNF-alpha >45% in vitro and regulated IL-6/IL-1beta/IL-10; EV improved serum stability/uptake; EV not tested alone in vivo.",
        "EV is an active anti-inflammatory/targeting component; no EV@siRNA (without MOF) control.",
        "M2", "EV_MAJOR_CONTRIBUTOR", cui_src)
    add("E03", cui_sys, cui_arch, "MOF_plus_coating", "REPORTED",
        "EVs@UiO-66@siRNA reduced TNF-alpha 78% in vitro and was best in vivo (body weight, DAI, colon TNF-alpha); EV coating improved serum/RNase stability and colon fluorescence.",
        "Additive/synergistic effect not decomposed; EV coating vs MOF core vs siRNA not fully factorial.",
        "M2", "NOT_PROVEN", cui_src)
    add("E03", cui_sys, cui_arch, "non_targeting_siRNA", "NOT_REPORTED",
        "No scrambled/non-targeting siRNA in full text or SI; Phase38 registry statement 'siRNA vs siNC' is incorrect.",
        "Sequence specificity unproven; TNF-alpha reduction may include non-specific RNA/EV effects.",
        "M2", "NOT_TESTED", cui_src)
    add("E03", cui_sys, cui_arch, "OVERALL_ASSESSMENT", "PARTIAL",
        "MOF is a crystalline UiO-66-type adsorbent/acid-labile siRNA carrier, but EV contributes major anti-inflammatory activity and target specificity is untested; dose/loading inconsistency unresolved.",
        "No mass balance, no Zr leaching, no siNC, no EV@siRNA, no physical mixture, no LC numeric.",
        "M2", "MOF_NECESSITY_NOT_PROVEN", cui_src)

    wu_sys = "ZIF-8/siTNF-alpha/GSH@CaCO3 (ZTGC)"
    wu_arch = "In-situ occlusion/encapsulation during ZIF-8 synthesis (3.4 A window cannot admit >20 A siRNA); CaCO3 mineral shell; not pore diffusion loading"
    wu_src = "Wu 2023 Chem Eng J 468:143655; SI mmc1.docx Table S1/S2"
    add("E04", wu_sys, wu_arch, "free_cargo", "PARTIAL",
        "Free siTNF-alpha (G6) and free GSH tested in vitro; free siRNA had low cellular uptake/weak inhibition; no free siRNA in vivo group.",
        "Free cargo baseline exists only in vitro; no in vivo free siRNA comparator.",
        "M3", "NOT_PROVEN", wu_src)
    add("E04", wu_sys, wu_arch, "empty_MOF", "NOT_REPORTED",
        "No empty ZIF-8, no empty CaCO3-only, no ZIF-8@CaCO3 without cargo.",
        "Carrier ROS/Zn/Ca effects cannot be separated from cargo.",
        "M3", "NOT_TESTED", wu_src)
    add("E04", wu_sys, wu_arch, "physical_mixture", "NOT_REPORTED",
        "No physical mixture of ZIF-8/CaCO3 + siRNA/GSH.",
        "Cannot distinguish encapsulation from simple mixture.",
        "M3", "NOT_TESTED", wu_src)
    add("E04", wu_sys, wu_arch, "loaded_MOF", "REPORTED",
        "ZIF-8/siTNF-alpha and @CaCO3 active in vitro; acid pre-treatment loses activity (G3/G5); ZTGC best in vivo; siRNA EE 68.84%, GSH LE 37.45%, LC NR.",
        "In-situ encapsulation + CaCO3 shell protects through SGF/SIF; no LC or release mass balance.",
        "M3", "PARTIAL_CONTRIBUTION", wu_src)
    add("E04", wu_sys, wu_arch, "polymer_or_coating_only", "PARTIAL",
        "CaCO3 shell tested only as cargo-loaded variants (ZIF-8/siNC@CaCO3, ZIF-8/GSH@CaCO3); shell exfoliates in SGF/SIF; no CaCO3-only or shell-only control.",
        "Shell is the main acid-protection component; its independent effect cannot be quantified.",
        "M3", "SHELL_MAJOR_CONTRIBUTOR", wu_src)
    add("E04", wu_sys, wu_arch, "MOF_plus_coating", "REPORTED",
        "ZTGC vs ZIF-8/siTNF@CaCO3 vs ZIF-8/GSH@CaCO3 shows added GSH antioxidant benefit and siRNA effect; ZTGC best in DSS+CCl4.",
        "Zn/Ca release not measured; GSH is itself active; liver-injury co-model confounds IBD effect.",
        "M3", "NOT_PROVEN", wu_src)
    add("E04", wu_sys, wu_arch, "non_targeting_siRNA", "REPORTED",
        "ZIF-8/siNC@CaCO3 included in vitro and in vivo; supports sequence-specific TNF-alpha effect, but no rescue and some text reporting inconsistencies.",
        "Target specificity partially supported (M3) but no neutralization/rescue; data sign ambiguity remains.",
        "M3", "PARTIAL_TARGET_SPECIFICITY", wu_src)
    add("E04", wu_sys, wu_arch, "OVERALL_ASSESSMENT", "PARTIAL",
        "Best component-control subset among four (siTNF vs siNC vs GSH vs CaCO3), but no empty MOF/CaCO3-only/physical mixture, no LC/mass balance, no Zn/Ca leaching; no XRD/BET.",
        "MOF identity inferred from synthesis only; core vs shell attribution incomplete.",
        "M3", "MOF_NECESSITY_NOT_PROVEN", wu_src)

    chen_sys = "Mn-ZIF/anti-TNF-alpha mAb + HA-PEG + Eudragit S100 (mAb-MHPE)"
    chen_arch = "In-situ biomineralization-like entrapment of ~150 kDa mAb with Mn/2-MIM (MOF pore loading impossible); HA-PEG inner layer; ES100 outer enteric layer"
    chen_src = "Chen 2026 J Control Release 389:114411; SI mmc1.docx; CRS 2025 slide"
    add("E05", chen_sys, chen_arch, "free_cargo", "REPORTED",
        "Free mAb oral and i.v. compared; oral free mAb failed in DSS/TNBS; i.v. mAb active at same dose; competitive ELISA confirms preserved mAb TNF binding.",
        "Antibody target activity preserved after loading; oral free mAb degraded/inactive.",
        "M3", "NOT_PROVEN", chen_src)
    add("E05", chen_sys, chen_arch, "empty_MOF", "REPORTED",
        "Empty oral MOF group included in acute DSS/TNBS; did not reproduce full mAb-MHPE efficacy; Mn has antioxidant/ROS-scavenging activity.",
        "MOF/Mn contributes ROS scavenging, not full antibody efficacy; no Mn-free MOF comparison.",
        "M3", "PARTIAL_CONTRIBUTION", chen_src)
    add("E05", chen_sys, chen_arch, "physical_mixture", "NOT_REPORTED",
        "No physical mixture of empty Mn-MOF + free mAb.",
        "Cannot distinguish entrapment/protection from co-administration.",
        "M3", "NOT_TESTED", chen_src)
    add("E05", chen_sys, chen_arch, "loaded_MOF", "REPORTED",
        "mAb-MOF EE 94.64%; coating series mAb-MHA/MPEG/MHP improved mucus/CD44 targeting; oral vs i.v. same dose comparable/superior in acute models; LC NR.",
        "Loading protects/avoids oral degradation and delivers locally; no LC or location proof; Mn-ZIF identity unverified (no XRD/BET).",
        "M3", "PARTIAL_CONTRIBUTION", chen_src)
    add("E05", chen_sys, chen_arch, "polymer_or_coating_only", "NOT_REPORTED",
        "No HA-PEG-only or ES100-only control; polymer effects inferred from mAb-MHA/MPEG/MHP/MHPE comparisons and polymer content.",
        "HA-PEG/ES100 likely major contributors to mucus targeting and gastric protection; exact independent contribution untested.",
        "M3", "COATING_MAJOR_CONTRIBUTOR", chen_src)
    add("E05", chen_sys, chen_arch, "MOF_plus_coating", "REPORTED",
        "HA-PEG (MHP) improved mucus penetration/CD44 targeting; ES100 (MHPE) reduced FaSSGF mAb release 39.95% -> 3.87%; MHPE best in acute/chronic DSS.",
        "Outer ES100 drives gastric protection; inner HA-PEG drives targeting; MOF core contribution not isolated; no polymer-only control.",
        "M3", "NOT_PROVEN", chen_src)
    add("E05", chen_sys, chen_arch, "non_targeting_siRNA", "NA_ANTIBODY",
        "Not applicable to antibody modality; no isotype antibody control reported.",
        "Target specificity supported by competitive ELISA and TNF-neutralization, but no isotype antibody.",
        "M3", "TARGET_ENGAGEMENT_PARTIAL", chen_src)
    add("E05", chen_sys, chen_arch, "OVERALL_ASSESSMENT", "PARTIAL",
        "Strongest oral antibody efficacy package and clinical need, but Mn feed upper bound (~62 mg Mn/day adult at 10 mg/kg mAb) exceeds IOM UL 11 mg/day >5x; no Mn biodistribution; no LC; Mn-ZIF crystallinity unverified.",
        "Mn safety is a hard flag; coating/HA-PEG effects and MOF core not separated.",
        "M3", "MOF_NECESSITY_NOT_PROVEN_AND_Mn_SAFETY_FLAG", chen_src)

    gao_sys = "SA@ZIF-8-siTNF-alpha (alginate/Ca hydrogel beads containing ZIF-8-siRNA)"
    gao_arch = "In-situ encapsulation/occlusion in ZIF-8 during synthesis (3.4 A window cannot admit >20 A siRNA); millimeter alginate/Ca bead shell; not pore loading"
    gao_src = "Gao 2022 J Nanobiotechnol 20:404; PMC9446571"
    add("E06", gao_sys, gao_arch, "free_cargo", "NOT_REPORTED",
        "No free siRNA group; only siNC control.",
        "Cannot establish benefit over free siRNA protection.",
        "M2", "NOT_TESTED", gao_src)
    add("E06", gao_sys, gao_arch, "empty_MOF", "NOT_REPORTED",
        "No empty ZIF-8 or empty SA@MOF group.",
        "Carrier effects cannot be separated.",
        "M2", "NOT_TESTED", gao_src)
    add("E06", gao_sys, gao_arch, "physical_mixture", "NOT_REPORTED",
        "No physical mixture of SA@MOF + siRNA.",
        "Encapsulation vs mixture unresolved.",
        "M2", "NOT_TESTED", gao_src)
    add("E06", gao_sys, gao_arch, "loaded_MOF", "REPORTED",
        "MOF-siRNA vs SA@MOF-siRNA; EE 84.2%/79.3%; bare MOF-siRNA rapidly releases 84.12% siRNA after SGF/SIF; SA@MOF retains 52.3% intact siRNA.",
        "MOF alone is acid-labile and releases siRNA; alginate shell is responsible for survival.",
        "M2", "PARTIAL_CONTRIBUTION", gao_src)
    add("E06", gao_sys, gao_arch, "polymer_or_coating_only", "NOT_REPORTED",
        "No sodium alginate-only or empty SA bead control; shell effect inferred from bare MOF vs SA@MOF.",
        "Alginate protection cannot be quantified independently; no SA-only/free siRNA control.",
        "M2", "SHELL_MAJOR_CONTRIBUTOR", gao_src)
    add("E06", gao_sys, gao_arch, "MOF_plus_coating", "REPORTED",
        "SA@MOF-siTNF-alpha improved colon fluorescence, tissue penetration and DSS efficacy vs bare MOF-siRNA; bead mass drops 100->54.71->30.2->11.3% across pH 1.5/6.8/7.4.",
        "Shell degrades substantially; MOF + alginate improve delivery, but mechanistic split incomplete; blood RhoB higher with SA@MOF.",
        "M2", "NOT_PROVEN", gao_src)
    add("E06", gao_sys, gao_arch, "non_targeting_siRNA", "REPORTED",
        "SA@MOF-siNC included; sequence specificity partially supported; target validation weak (no free siRNA/empty MOF).",
        "siNC supports specificity but no direct target blockade/rescue.",
        "M2", "PARTIAL_TARGET_SPECIFICITY", gao_src)
    add("E06", gao_sys, gao_arch, "OVERALL_ASSESSMENT", "PARTIAL",
        "Alginate hydrogel shell, not MOF, explains most gastric/intestinal survival; no LC/Zn leaching; no XRD/BET; systemic RhoB signal not metal PK.",
        "Weakest MOF-specific attribution among four; hybrid bead concept may be replaced by non-MOF carriers.",
        "M2", "MOF_NECESSITY_NOT_PROVEN", gao_src)
    return rows


def dose_rows(metrics: dict) -> list[dict]:
    rows: list[dict] = []
    forms = metrics["SU102_forms"]
    scenario = metrics["su102_5mgkg_scenario"]

    def add(record_id, section, material, scenario_or_dose, basis, metal, wt, material_mg_kg, metal_mg_kg, hed, adult, leach, absorb, systemic, ref, percent, status, source, notes):
        rows.append({
            "record_id": record_id, "section": section,
            "material_or_system": material, "scenario_or_dose": scenario_or_dose,
            "basis_or_fraction": basis, "metal_or_cation": metal,
            "metal_or_cation_wt_percent": wt,
            "total_material_mg_kg_mouse": material_mg_kg,
            "total_metal_or_cation_mg_kg_mouse": metal_mg_kg,
            "HED_mg_kg_day": hed, "adult70kg_mg_day": adult,
            "leaching_fraction": leach, "absorption_fraction": absorb,
            "systemic_or_equivalent_mg_day": systemic,
            "reference_limit_or_comparator": ref,
            "percent_or_ratio_to_reference": percent,
            "data_status": status, "source": source,
            "assumptions_and_notes": notes,
        })

    for key, form in forms.items():
        add(
            f"SU102-FORM-{key}", "SU102_composition", "SU-102 form",
            form["formula"], form["basis"], "Zr", form["Zr_wt_percent"],
            "NA", "NA", "NA", "NA", "NA", "NA", "NA",
            "NO_ORAL_Zr_LIMIT", "NR",
            "PROJECT_COMPUTED_FROM_PUBLISHED_FORMULA", form["source"],
            f"Zr {form['Zr_wt_percent']} wt%; ellagate {form['ellagate_wt_percent']} wt%; DMA/Zr {form['DMA_per_Zr']}; DMA {form['DMA_wt_percent']} wt%; H2O {form['water_wt_percent']} wt%; cation {form['exchange_cation']} {form['exchange_cation_wt_percent']} wt%; exchange {form['exchange_percent_of_2_DMA']}% of 2 DMA/Zr; MW {form['molar_mass_g_mol']} g/mol.",
        )

    for key in ("SU102_hydrate_2023", "SU102_activated_2023", "SU102_Na_2025", "SU102_K_2025", "SU102_Mg_2025"):
        form = forms[key]
        sc = scenario["forms"][key]
        add(
            f"SU102-DOSE-{key}", "SU102_dose_scenario", "SU-102 form",
            "5 mg/kg mouse oral scenario (anchored to SU-101 dose)", "NOT_AN_SU102_DOSE",
            "Zr", form["Zr_wt_percent"], 5.0, sc["Zr_mg_kg_mouse"],
            sc["material_HED_mg_kg_day"], sc["Zr_adult70kg_mg_day"],
            "NR", "NR", "NR", "NO_ORAL_Zr_LIMIT", "NR",
            "MODEL_ASSUMPTION", "Project calculation; Km 3/37; 70 kg adult; SU-102 form",
            f"Total Zr exposure if all material passes GI tract; leached/absorbed fraction NR; ellagate adult {sc['ellagate_adult70kg_mg_day']} mg/day; DMA adult {sc['DMA_adult70kg_mg_day']} mg/day.",
        )

    for idx, scen in enumerate(metrics["SU102_Zr_leaching_scenarios"], 1):
        add(
            f"SU102-LEACH-{idx:02d}", "SU102_leaching_scenario", "SU-102 hydrate at 5 mg/kg mouse scenario",
            f"{scen['leaching_fraction_percent']}% Zr leached; {scen['absorption_fraction_percent']}% absorbed ({scen['absorption_scenario']})",
            "SCENARIO_ASSUMPTION", "Zr", forms["SU102_hydrate_2023"]["Zr_wt_percent"],
            5.0, scenario["forms"]["SU102_hydrate_2023"]["Zr_mg_kg_mouse"],
            "NR", scen["leached_Zr_adult70kg_mg_day"],
            scen["leaching_fraction_percent"], scen["absorption_fraction_percent"],
            scen["systemic_Zr_adult70kg_mg_day"], "NO_ORAL_Zr_LIMIT", "NR",
            "MODEL_ASSUMPTION", "Project calculation; Greiter 2011 human absorption 0.1%/0.7% for citrate/oxalate; ICRP 1989",
            "Not a measured leached/absorbed fraction; 100% absorption is an upper bound. Absorbed Zr deposits mainly in skeleton; long retention.",
        )

    # SZC comparator
    szc = metrics["SZC_comparator"]
    for idx, row in enumerate(szc["rows"], 1):
        add(
            f"SZC-{idx:02d}", "Zr_comparator", "sodium zirconium cyclosilicate (LOKELMA)",
            f"{row['material_adult70kg_g_day']} g/day oral", "NON_ABSORBED_INSOLUBLE_SILICATE",
            "Zr", szc["Zr_wt_percent"], "NA", "NA", "NA", row["Zr_mg_day"],
            "NA", "~0 (label: not absorbed)", "~0", "FDA label 5-15 g/day; no oral Zr UL", "NA",
            "LITERATURE_DERIVED_REGULATORY", "FDA LOKELMA label NDA 207078; formula Na1.5H0.5ZrSi3O9·2-3H2O",
            f"Project computed Zr {szc['Zr_wt_percent']} wt% at midpoint 2.5 H2O; material dose {row['material_adult70kg_g_day']} g/day -> Zr {row['Zr_mg_day']} mg/day; not systemic; comparator only, not SU-102 safety proof.",
        )

    # DMA / NDMA bounds
    ndma = metrics["SU102_DMA_NDMA_bounds"]
    for key in ("SU102_hydrate_2023", "SU102_activated_2023", "SU102_Li_2025", "SU102_Na_2025", "SU102_K_2025", "SU102_Mg_2025"):
        form = forms[key]
        b = ndma["by_form"][key]
        add(
            f"SU102-DMA-{key}", "SU102_DMA_NDMA_scenario", "SU-102 form",
            "5 mg/kg mouse scenario -> adult70kg HED", "NOT_AN_SU102_DOSE",
            "DMA+ (residual)", form["DMA_wt_percent"], 5.0, "NA",
            scenario["forms"][key]["material_HED_mg_kg_day"], b["DMA_adult70kg_mg_day"],
            "100% release assumption", "nitrosation yield scenario", b["NDMA_100pct_conversion_mg_day"],
            "FDA NDMA AI 96 ng/day", b["NDMA_percent_of_96ng_AI_at_100pct"],
            "MODEL_ASSUMPTION", "Nat Commun 2025 SI; Mirvish 1970; FDA NDMA AI",
            f"NDMA at 100% nitrosation = {b['NDMA_100pct_conversion_ng_day']} ng/day; at illustrative Mirvish 1970 molar yield ({ndma['Mirvish_1970_illustrative_yield_percent']}%) = {b['NDMA_at_Mirvish_yield_ng_day']} ng/day; actual yield unknown; no NDMA measured; DMA-free not proven.",
        )

    add(
        "SU102-NDMA-THRESHOLD-01", "SU102_DMA_NDMA_scenario", "SU-102 oral exposure at 5 mg/kg HED scenario",
        "Residual DMA needed for <=96 ng NDMA/day", "100% nitrosation",
        "DMA+ (residual)", ndma["allowed_DMA_wt_percent_for_96ng_at_100pct_conversion"],
        5.0, "NA", "NA", 0.000096, "1.0", "1.0", 0.000096,
        "FDA NDMA AI 96 ng/day", 100.0, "MODEL_ASSUMPTION", "Project calculation",
        f"At 100% conversion, residual DMA must be <={ndma['allowed_DMA_wt_percent_for_96ng_at_100pct_conversion']} wt% in material; at illustrative Mirvish yield, <={ndma['allowed_DMA_wt_percent_for_96ng_at_Mirvish_yield']} wt%. Na-form modelled residual 0.176 wt%; Mg 0.442 wt%. This is a specification target, not a measured value.",
    )

    # Cui
    cui = metrics["CUI_2025"]
    for label in ("efficacy", "safety"):
        d = cui[label]
        add(
            f"CUI-DOSE-{label}", "macromolecule_dose", "UiO-66-NH2@siRNA/EV (Cui 2025)",
            f"{d['nmol_per_mouse']} nmol siRNA/mouse", "reported dose; MW 13.5-17.5 kDa; 20 g mouse assumed",
            "siRNA", "NA", d["sirna_mg_kg_mouse_mid"], "NA", d["HED_mg_kg_day_mid"], d["adult70kg_mg_day_mid"],
            "NA", "NA", "NA", "NO_UL_FOR_SiRNA_CARGO", "NA",
            "LITERATURE_DERIVED_PLUS_ASSUMPTION", "Cui 2025 PMC12007195",
            f"Mass range {d['sirna_mass_mg_range']} mg/mouse; mg/kg range {d['sirna_mg_kg_mouse_range']}; mid uses 15.5 kDa; no LC so carrier mass NR; efficacy 200 nmol vs safety 6 nmol (33.3x).",
        )
    feed = cui["feed"]
    add(
        "CUI-FEED-01", "macromolecule_dose", "UiO-66-NH2@siRNA/EV (Cui 2025)",
        "Preparation feed: 1 mg MOF + 500 nM siRNA in 4 mL", "2 nmol siRNA; MW 13.5-17.5 kDa",
        "siRNA/MOF feed", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA",
        "1 mg MOF per 2 nmol siRNA", f"{feed['feed_sirna_wt_percent_range']} wt% feed only",
        "FEED_STOICHIOMETRY_NOT_MEASURED_LC", "Cui 2025 Methods",
        f"Feed siRNA mass {feed['sirna_feed_mg_range']} mg per 1 mg MOF; feed wt% {feed['feed_sirna_wt_percent_range']}; EE graphic only; actual LC <= feed and numeric NR. Linker feed: NH2-BDC {feed['NH2_BDC_mol_percent_of_total_linkers']} mol% of total linkers; linker/Zr molar ratio {feed['linker_to_Zr_molar_ratio']}.",
    )
    add(
        "CUI-FEED-02", "macromolecule_dose", "UiO-66-NH2@siRNA/EV (Cui 2025)",
        "If 200 nmol in vivo used the reported 2 nmol/mg feed at 100% retention", "MOF mass requirement = 100 mg/mouse; FEED_STOICHIOMETRY_ASSUMPTION",
        "Zr (UiO-66-NH2 ideal)", f"{feed['UiO66_Zr_wt_percent_range'][0]}-{feed['UiO66_Zr_wt_percent_range'][1]} wt%",
        feed["required_mof_mg_kg_mouse"], f"{feed['required_Zr_mg_kg_mouse_range'][0]}-{feed['required_Zr_mg_kg_mouse_range'][1]}",
        "NA", f"{feed['required_Zr_adult70kg_g_day_range'][0]}-{feed['required_Zr_adult70kg_g_day_range'][1]} g/day",
        "NA", "NA", "NA", "NO_ORAL_Zr_LIMIT", "NR",
        "FEED_STOICHIOMETRY_ASSUMPTION_NOT_IN_VIVO_FORMULATION", "Project calculation from published feed; Cui 2025 Methods",
        "Cannot be reconciled with a normal 100-150 uL gavage without an unstated ~100x concentrate/loading change; suggests dose-unit or formulation-reporting inconsistency. Do not report as actual exposure; requires author clarification/LC.",
    )

    # Wu
    wu = metrics["WU_2023"]
    add(
        "WU-DOSE-01", "macromolecule_dose", "ZIF-8/siTNF/GSH@CaCO3 (Wu 2023)",
        "500 ug siRNA/kg oral", "reported dose", "siRNA", "NA", 0.5, "NA",
        round(0.5 * KM_MOUSE_TO_HUMAN, 4), wu["adult70kg_mg_day"], "NA", "NA", "NA",
        "NO_UL_FOR_SiRNA_CARGO", "NA", "LITERATURE_DERIVED", "Wu 2023 Methods; SI Table S2",
        f"siRNA EE ZTGC {wu['EE_ZTGC_percent']}%; GSH LE {wu['GSH_LE_ZTGC_percent']}%; LC NR -> carrier mass, Zn/Ca exposure and organ burden NR (do not fill).",
    )

    # Chen
    chen = metrics["CHEN_2026"]
    add(
        "CHEN-DOSE-01", "macromolecule_dose", "Mn-ZIF/mAb + HA-PEG + ES100 (Chen 2026)",
        "10 mg mAb/kg oral", "reported dose", "mAb", "NA", 10.0, "NA",
        chen["mab_HED_mg_kg_day"], chen["mab_adult70kg_mg_day"], "NA", "NA", "NA",
        "NO_UL_FOR_mAb_CARGO", "NA", "LITERATURE_DERIVED", "Chen 2026 Methods",
        "mAb EE 94.64% (mAb-MOF); LC NR; carrier mass NR; dosing 6 d acute DSS, 2 d TNBS, or chronic cycles. Conference slide EE mAb-MHPE 99.69% not peer-reviewed.",
    )
    add(
        "CHEN-MN-01", "macromolecule_dose", "Mn-ZIF/mAb (Chen 2026)",
        "10 mg mAb/kg with published synthesis feed Mn:mAb ratio", "FEED_STOICHIOMETRY_UPPER_BOUND; Mn EE measured but numerical value NR",
        "Mn", "NA", 10.0, chen["max_Mn_mg_kg_mouse_at_10mgkg_mAb"],
        chen["max_Mn_HED_mg_kg_day"], chen["max_Mn_adult70kg_mg_day"],
        "100% retention of feed Mn assumed", "oral GI absorption NR", "NR",
        "IOM adult Mn UL 11 mg/day; EFSA safe level 8 mg/day",
        f"{chen['percent_IOM_Mn_UL_11mg']}% of IOM UL; {chen['percent_EFSA_Mn_safe_8mg']}% of EFSA safe level",
        "FEED_STOICHIOMETRY_UPPER_BOUND", "Chen 2026 Methods; IOM 2001; EFSA 2023",
        f"Feed: 0.500 mg mAb + {chen['Mn_feed_mg']} mg Mn from 1.975 mg MnCl2·4H2O -> Mn:mAb {chen['Mn_to_mAb_feed_mass_ratio']} w/w; upper-bound adult Mn {chen['max_Mn_adult70kg_mg_day']} mg/day; actual could be lower if Mn EE <100%, but no Mn EE value/biodistribution reported. Even 20% retention exceeds 11 mg/day.",
    )

    # Gao
    gao = metrics["GAO_2022"]
    d = gao["efficacy"]
    add(
        "GAO-DOSE-01", "macromolecule_dose", "SA@ZIF-8-siTNF-alpha (Gao 2022)",
        "5 nmol siRNA/mouse/day oral", "MW 13.5-17.5 kDa; 20 g mouse assumed", "siRNA", "NA",
        d["sirna_mg_kg_mouse_range"][1], "NA", "NA", d["adult70kg_mg_day_range"][1],
        "NA", "NA", "NA", "NO_UL_FOR_SiRNA_CARGO", "NA", "LITERATURE_DERIVED_PLUS_ASSUMPTION",
        "Gao 2022 Methods; PMC9446571",
        f"Mass range {d['sirna_mass_mg_range']} mg/mouse; mg/kg range {d['sirna_mg_kg_mouse_range']}; adult range {d['adult70kg_mg_day_range']} mg/day (at 17.5 kDa shown); EE 84.2%/79.3%; LC NR -> carrier mass/Zn exposure NR (do not fill).",
    )

    # Ideal formula references
    for key in ("UiO66_NH2_ideal", "UiO66_ideal", "ZIF8_ideal", "Mn_2MIM_ideal", "SU101_anhydrous_base"):
        comp = metrics["comparators"][key]
        metal = None
        wt = "NA"
        for cand in ("Zr", "Zn", "Mn", "Bi"):
            if comp.get(f"{cand}_wt_percent", "NA") != "NA":
                metal = cand
                wt = comp[f"{cand}_wt_percent"]
                break
        add(
            f"REF-{key}", "ideal_formula_reference", comp["label"], comp["formula"], "IDEAL_STOICHIOMETRY_REFERENCE_ONLY",
            metal, wt, "NA", "NA", "NA", "NA", "NA", "NA", "NA",
            "NOT_A_SAFETY_LIMIT_OR_MEASURED_BATCH", "NA", "PROJECT_COMPUTED", "Project phase39_deep_audit.py",
            f"Ideal formula MW {comp['molar_mass_g_mol']} g/mol; metal wt% {wt}; not actual batch composition; do not multiply by unmeasured LC.",
        )
    return rows


def mass_balance_rows() -> list[dict]:
    return [
        {
            "study_id": "E03", "system": "UiO-66-NH2@siRNA/EV (Cui 2025)", "payload": "TNF-alpha siRNA",
            "feed_amount_reported": "1 mg MOF + 500 nM siRNA in 4 mL = 2 nmol siRNA; ~0.027-0.035 mg if 13.5-17.5 kDa",
            "feed_basis": "Preparation method; in vivo 200 nmol/mouse formulation concentration not reported",
            "supernatant_or_wash_reported": "Washed 3x DEPC water; supernatant/wash siRNA not quantified",
            "final_solid_cargo_reported": "NR numeric (EE shown graphically only); UiO-66@siRNA active; LC NR",
            "release_medium_intact_reported": "pH 3.0 >90% release/24 h; pH 7.4 small amount (no numeric); pH 5 intermediate; release assay via microplate reader; intact fraction not separately quantified",
            "degradation_products_reported": "NR",
            "EE_reported": "graphic only (numeric NR)", "EE_basis": "FAM-siRNA fluorescence input 50-200 nM; no full mass balance",
            "DLC_reported": "NR", "DLC_basis": "NR",
            "total_mass_recovery_reported": "NR", "intact_cargo_recovery_reported": "NR",
            "release_pct_reported": ">90% at pH 3/24 h (release medium, intact not distinguished)", "unrecovered_pct_reported": "NR",
            "assay_method": "FAM fluorescence/microplate reader; gel electrophoresis stability; no LC-MS/UV quantification",
            "missing_streams": "supernatant, 3 washes, solid extraction, intact vs degraded release, mass of final formulation",
            "status": "INCOMPLETE_MASS_BALANCE", "notes": "EE cannot be treated as total recovery; 200 nmol dose unreconciled with 2 nmol/mg feed.",
        },
        {
            "study_id": "E04", "system": "ZIF-8/siTNF/GSH@CaCO3 (Wu 2023)", "payload": "siTNF-alpha + GSH",
            "feed_amount_reported": "siRNA/GSH feed ratios varied; final formulation feed amounts NR; EE/LE reported",
            "feed_basis": "SI Tables S1/S2; no LC",
            "supernatant_or_wash_reported": "NR",
            "final_solid_cargo_reported": "EE siRNA 68.84% (ZTGC), 74.59% (@CaCO3), 80.29% (bare), 74.84% (siNC@CaCO3); GSH LE 37.45%; LC NR",
            "release_medium_intact_reported": "pH-responsive sustained release claimed; no quantitative release curve/number in text/SI",
            "degradation_products_reported": "NR",
            "EE_reported": "68.84% (ZTGC siRNA); 37.45% (GSH LE)", "EE_basis": "Cy5-siRNA fluorescence/supernatant; GSH depletion; no full mass balance",
            "DLC_reported": "NR", "DLC_basis": "NR",
            "total_mass_recovery_reported": "NR", "intact_cargo_recovery_reported": "NR",
            "release_pct_reported": "NR numeric", "unrecovered_pct_reported": "NR",
            "assay_method": "Cy5 fluorescence (siRNA); GSH assay; DLS/SEM; no LC-MS/UV mass balance",
            "missing_streams": "feed amounts, supernatant/washes, solid extraction, release, degradation, Zn/Ca balance",
            "status": "INCOMPLETE_MASS_BALANCE", "notes": "100-EE (31.16% for ZTGC) includes supernatant/wash/degradation and is not unrecovered fraction.",
        },
        {
            "study_id": "E05", "system": "Mn-ZIF/mAb + HA-PEG + ES100 (Chen 2026)", "payload": "anti-TNF-alpha mAb",
            "feed_amount_reported": "0.500 mg mAb; 1.975 mg MnCl2·4H2O (0.548 mg Mn); 3.25 mg 2-MIM; 0.185 mg H2O2",
            "feed_basis": "Methods 2.2; mAb 1 mg/mL x 0.5 mL",
            "supernatant_or_wash_reported": "Bradford supernatant for EE; wash not quantified",
            "final_solid_cargo_reported": "mAb EE 94.64 +/- 1.38% (mAb-MOF); mAb-MHPE 99.69% only in CRS 2025 slide; LC NR",
            "release_medium_intact_reported": "FaSSGF 2 h mAb release 3.87% (mAb-MHPE) vs 39.95% (mAb-MHP); FaSSIF slower; FaSSCF rapid; Mn release plotted (no numeric table); intact vs degraded mAb not separated",
            "degradation_products_reported": "NR",
            "EE_reported": "94.64 +/- 1.38% (mAb-MOF)", "EE_basis": "Bradford protein assay supernatant; not full mass balance",
            "DLC_reported": "NR", "DLC_basis": "NR (yield also NR)",
            "total_mass_recovery_reported": "NR", "intact_cargo_recovery_reported": "NR",
            "release_pct_reported": "3.87% or 39.95% FaSSGF 2 h depending coating", "unrecovered_pct_reported": "NR",
            "assay_method": "Bradford; competitive ELISA for binding; DLS/TEM/XPS; Mn ICP-AES for EE value not reported; no LC-MS stability mass balance",
            "missing_streams": "LC, yield, washes, solid extraction, intact mAb in release, Mn mass balance/biodistribution",
            "status": "INCOMPLETE_MASS_BALANCE", "notes": "Feed Mn:mAb 1.097 w/w; outer ES100 accounts for major FaSSGF protection; Mn EE numerical value missing.",
        },
        {
            "study_id": "E06", "system": "SA@ZIF-8-siTNF-alpha (Gao 2022)", "payload": "TNF-alpha siRNA",
            "feed_amount_reported": "ZIF-8 synthesis 10 mg zinc nitrate + 200 mg 2-MIM; siRNA amount added NR; 100 mg MOF in 5 mL 5% alginate",
            "feed_basis": "Methods; no siRNA feed mass",
            "supernatant_or_wash_reported": "NR",
            "final_solid_cargo_reported": "EE 84.2% (MOF-siRNA) and 79.3% (SA@MOF-siRNA); LC NR",
            "release_medium_intact_reported": "After SGF/SIF: 52.3% intact siRNA in SA@MOF vs 84.12% released from bare MOF; pH 1.2-7.4 release profile (dialysis/lyophilization) but intact vs degraded not separated",
            "degradation_products_reported": "NR",
            "EE_reported": "84.2%/79.3%", "EE_basis": "siRNA encapsulation assay; no full mass balance",
            "DLC_reported": "NR", "DLC_basis": "NR",
            "total_mass_recovery_reported": "NR", "intact_cargo_recovery_reported": "NR",
            "release_pct_reported": "84.12% from bare MOF; 47.7% not intact in SA@MOF (not equal to released only)", "unrecovered_pct_reported": "NR",
            "assay_method": "Dialysis + lyophilization/fluorescence or gel; no LC-MS mass balance; bead mass loss by weighing",
            "missing_streams": "siRNA feed mass, supernatant/washes, solid extraction, release/degradation, Zn balance",
            "status": "INCOMPLETE_MASS_BALANCE", "notes": "Bead mass falls to 11.3% after sequential GI buffers; alginate shell is main protection.",
        },
    ]


def build_outputs(outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=False)
    metrics = compute_metrics()
    lit = literature_rows()
    gates = gate_rows()
    attr = attribution_rows()
    dose = dose_rows(metrics)
    mb = mass_balance_rows()

    write_csv(outdir / "Phase39_核心文献增量证据登记表.csv",
              ["evidence_id", "direction", "citation", "year", "journal", "doi", "pmid", "pmcid",
               "study_type", "peer_review_status", "material_or_system", "key_new_findings",
               "verification_or_correction", "evidence_level_M", "source_location", "access_date",
               "retraction_correction_status", "phase39_relevance", "limitations"], lit)
    write_csv(outdir / "Phase39_SU-102关键门控矩阵.csv",
              ["gate_id", "category", "question", "available_evidence", "evidence_source", "status",
               "decision_impact", "falsification_or_reopen_condition", "notes"], gates)
    write_csv(outdir / "Phase39_大分子递送归因矩阵.csv",
              ["entry_id", "study_id", "system", "architecture_or_location", "control_type",
               "control_reported", "result_or_role", "remaining_confounder", "evidence_level_M",
               "mof_necessity_status", "source"], attr)
    write_csv(outdir / "Phase39_剂量与金属暴露边界.csv",
              ["record_id", "section", "material_or_system", "scenario_or_dose", "basis_or_fraction",
               "metal_or_cation", "metal_or_cation_wt_percent", "total_material_mg_kg_mouse",
               "total_metal_or_cation_mg_kg_mouse", "HED_mg_kg_day", "adult70kg_mg_day",
               "leaching_fraction", "absorption_fraction", "systemic_or_equivalent_mg_day",
               "reference_limit_or_comparator", "percent_or_ratio_to_reference", "data_status",
               "source", "assumptions_and_notes"], dose)
    write_csv(outdir / "Phase39_大分子质量平衡审计.csv",
              ["study_id", "system", "payload", "feed_amount_reported", "feed_basis",
               "supernatant_or_wash_reported", "final_solid_cargo_reported",
               "release_medium_intact_reported", "degradation_products_reported",
               "EE_reported", "EE_basis", "DLC_reported", "DLC_basis",
               "total_mass_recovery_reported", "intact_cargo_recovery_reported",
               "release_pct_reported", "unrecovered_pct_reported", "assay_method",
               "missing_streams", "status", "notes"], mb)
    summary = {
        "metadata": {
            "phase": "Phase 39",
            "date": "2027-01-01",
            "scope": "NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH",
            "wetlab_data_count": 0,
            "note": "Literature/regulatory values and MODEL_ASSUMPTION/FEED_STOICHIOMETRY scenarios only; NR is never zero; no Zr oral limit invented.",
        },
        "metrics": metrics,
        "row_counts": {
            "literature": len(lit), "gates": len(gates), "attribution": len(attr),
            "dose_metal": len(dose), "mass_balance": len(mb),
        },
        "files": [
            "Phase39_核心文献增量证据登记表.csv",
            "Phase39_SU-102关键门控矩阵.csv",
            "Phase39_大分子递送归因矩阵.csv",
            "Phase39_剂量与金属暴露边界.csv",
            "Phase39_大分子质量平衡审计.csv",
        ],
    }
    (outdir / "phase39_calculations.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", required=True, help="New output directory (must not exist)")
    args = parser.parse_args()
    outdir = Path(args.outdir)
    if outdir.exists():
        raise SystemExit(f"Refusing to overwrite existing output directory: {outdir}")
    summary = build_outputs(outdir)
    print(json.dumps({
        "outdir": str(outdir),
        "rows": summary["row_counts"],
        "SU102_hydrate_Zr_wt_percent": summary["metrics"]["SU102_forms"]["SU102_hydrate_2023"]["Zr_wt_percent"],
        "SU102_Na_exchange_percent": summary["metrics"]["SU102_forms"]["SU102_Na_2025"]["exchange_percent_of_2_DMA"],
        "NDMA_allowable_DMA_wt_percent_100pct": summary["metrics"]["SU102_DMA_NDMA_bounds"]["allowed_DMA_wt_percent_for_96ng_at_100pct_conversion"],
        "Chen_max_Mn_adult_mg_day": summary["metrics"]["CHEN_2026"]["max_Mn_adult70kg_mg_day"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
