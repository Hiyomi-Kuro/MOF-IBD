#!/usr/bin/env python3
"""Phase 38 candidate-direction quantitative audit.

All inputs are published literature values or explicitly labelled
MODEL_ASSUMPTION scenarios.  This script does not read wet-lab data, does not
write into source directories, and does not overwrite an existing run output.

Outputs (written to --outdir):
  phase38_calculations.json
  phase38_formula_stoichiometry.csv
  phase38_inputs_and_assumptions.csv
  phase38_dose_metal_bounds.csv
  phase38_se_safety_bounds.csv
  phase38_payload_mass_burden.csv
  phase38_release_mass_balance.csv
  phase38_hydrogel_transport.csv
  phase38_hydrogel_composite_burden.csv

Conventions:
  - Missing literature values are written as "NR"; they are never replaced by 0.
  - Scenario calculations are labelled MODEL_ASSUMPTION or
    ASSUMPTION_RANGE_ONLY, not experimental predictions.
  - No third-party dependencies; Python 3.12 standard library only.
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
    "C": 12.011,
    "N": 14.007,
    "O": 15.999,
    "F": 18.998,
    "S": 32.06,
    "K": 39.098,
    "Mn": 54.938,
    "Zn": 65.38,
    "Se": 78.971,
    "Zr": 91.224,
    "Ce": 140.116,
}


def parse_formula(formula: str) -> dict[str, float]:
    """Parse a flat molecular formula such as C32H22N2O16Zr."""
    tokens = re.findall(r"([A-Z][a-z]?)(\d*)", formula)
    if not tokens or "".join(el + num for el, num in tokens) != formula:
        raise ValueError(f"Unsupported formula: {formula}")
    counts: dict[str, float] = {}
    for element, number in tokens:
        if element not in ATOMIC_WEIGHTS:
            raise ValueError(f"Unknown element: {element}")
        count = int(number) if number else 1
        counts[element] = counts.get(element, 0) + count
    return counts


def formula_mass(counts: dict[str, float]) -> float:
    return sum(ATOMIC_WEIGHTS[el] * n for el, n in counts.items())


def mass_fractions(counts: dict[str, float]) -> dict[str, float]:
    total = formula_mass(counts)
    return {el: ATOMIC_WEIGHTS[el] * n / total for el, n in counts.items()}


def pct(value: float, digits: int = 2) -> float:
    return round(value * 100.0, digits)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "NR") for k in fieldnames})


def build_outputs(outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=False)

    inputs: list[dict] = []
    def add_input(item_id, parameter, value, unit, source, assumption):
        inputs.append({
            "item_id": item_id,
            "parameter": parameter,
            "value": value,
            "unit": unit,
            "source": source,
            "assumption_or_uncertainty": assumption,
        })

    # ------------------------------------------------------------------
    # 1. Formula stoichiometry (published crystal formulas / ideal models)
    # ------------------------------------------------------------------
    formulas = [
        ("ellagic_acid", "C14H6O8", "neutral ellagic acid", "PubChem CID 5281855; project Phase12B"),
        ("SU102_hydrate", "C32H34N2O22Zr", "DMA2[Zr(C14H3O8)2]·6H2O", "Svensson Grape et al. Nature Water 2023, main text/SI"),
        ("SU102_activated", "C32H22N2O16Zr", "DMA2[Zr(C14H3O8)2]", "Svensson Grape et al. Nature Water 2023 SI"),
        ("azo_mof_L", "C26H16N2O4", "2'-phenyldiazenyl-1,1':4',1''-terphenyl-4,4''-dicarboxylate dianion", "Li et al. Adv Sci 2026; formula derived and checked with RDKit"),
        ("azo_mof_framework", "C78H48N6O14Zn3", "[Zn3(L)3(µ2-O)(µ3-O)]", "Li et al. Adv Sci 2026, formula from reported ligand and node"),
        ("MOF808_ideal", "Zr6C24H16O32", "Zr6O4(OH)4(BTC)2(HCOO)6", "Project Phase13/14; Hsieh 2026 uses same formula"),
        ("UiO66_ideal", "Zr6C48H28O32", "Zr6O4(OH)4(BDC)6", "Ideal defect-free model; real samples have defects"),
        ("ZIF8_ideal", "ZnC8H10N4", "Zn(2-methylimidazolate)2", "Ideal ZIF-8 formula"),
        ("budesonide", "C25H34O6", "budesonide", "PubChem; project payload library"),
        ("mesalamine", "C7H7NO3", "5-aminosalicylic acid", "PubChem; project payload library"),
        ("6_mercaptopurine", "C5H4N4S", "6-mercaptopurine", "PubChem"),
        ("upadacitinib", "C17H19F3N6O", "upadacitinib", "PubChem CID 58557659; project UPA library"),
    ]
    formula_rows = []
    formula_json = {}
    for key, formula, label, source in formulas:
        counts = parse_formula(formula)
        mw = formula_mass(counts)
        frac = mass_fractions(counts)
        formula_json[key] = {
            "formula": formula,
            "label": label,
            "molar_mass_g_mol": round(mw, 3),
            "mass_fraction_percent": {el: pct(v) for el, v in frac.items()},
            "source": source,
        }
        formula_rows.append({
            "item_id": key,
            "formula": formula,
            "description": label,
            "molar_mass_g_mol": round(mw, 3),
            "Zr_wt_percent": pct(frac.get("Zr", 0.0)) if "Zr" in frac else "NA",
            "Zn_wt_percent": pct(frac.get("Zn", 0.0)) if "Zn" in frac else "NA",
            "Ce_wt_percent": pct(frac.get("Ce", 0.0)) if "Ce" in frac else "NA",
            "Se_wt_percent": pct(frac.get("Se", 0.0)) if "Se" in frac else "NA",
            "source": source,
        })

    # SU-102 charge balance and ligand partition
    su_h = parse_formula("C32H34N2O22Zr")
    su_a = parse_formula("C32H22N2O16Zr")
    frac_su_h = mass_fractions(su_h)
    frac_su_a = mass_fractions(su_a)
    ellagate_counts = parse_formula("C14H3O8")
    ellagate_mw = formula_mass(ellagate_counts)
    dma_counts = parse_formula("C2H8N")
    dma_mw = formula_mass(dma_counts)
    water_mw = formula_mass(parse_formula("H2O"))
    su102 = {
        "hydrate_formula": "C32H34N2O22Zr",
        "activated_formula": "C32H22N2O16Zr",
        "charge_balance": "Zr4+ + 2 x ellagate3- = -2; 2 x DMA+ = +2; net 0",
        "hydrate_molar_mass_g_mol": round(formula_mass(su_h), 3),
        "activated_molar_mass_g_mol": round(formula_mass(su_a), 3),
        "hydrate_Zr_wt_percent": pct(frac_su_h["Zr"]),
        "activated_Zr_wt_percent": pct(frac_su_a["Zr"]),
        "hydrate_ellagate_wt_percent": pct(2 * ellagate_mw / formula_mass(su_h)),
        "activated_ellagate_wt_percent": pct(2 * ellagate_mw / formula_mass(su_a)),
        "hydrate_DMA_wt_percent": pct(2 * dma_mw / formula_mass(su_h)),
        "activated_DMA_wt_percent": pct(2 * dma_mw / formula_mass(su_a)),
        "hydrate_water_wt_percent": pct(6 * water_mw / formula_mass(su_h)),
        "reported_BET_m2_g": {"as_synthesized_DMA": 472, "Li": 528, "Na": 573, "K": 580},
        "reported_pore_volume_cm3_g": {"as_synthesized_DMA": 0.32, "Li": 0.33, "Na": 0.33, "K": 0.35},
        "reported_EDX_M_Zr": {"Na": "1.7+/-0.3", "K": "1.6+/-0.3", "ideal": 2},
        "reported_stability_pH": "3-12 (main text); pH 0 transforms to ellagic acid hydrate (CCDC 1149400); pH 14 transforms",
        "reported_PBS_stability": ">14 days by PXRD (some intensity changes)",
        "Zr_leaching": "NR (no ICP-MS/Zr leaching measurement in article or SI)",
        "gastric_pH_1_2": "NR/outside tested stable range; pH 1.2 not reported as stable",
    }
    add_input("SU102_formula", "SU-102 ideal formula", "DMA2[Zr(C14H3O8)2]·6H2O / activated DMA2[Zr(C14H3O8)2]", "formula", "10.1038/s44221-023-00070-z and SI", "Ideal formula; real samples may have defects/residual solvent")
    add_input("SU102_Vp", "SU-102 pore volume", "0.32 (DMA), 0.33 (Na), 0.35 (K)", "cm3/g", "Nature Water 2023 SI Figs. S11-S14", "N2 sorption; no drug-loading experiment")
    add_input("SU102_BET", "SU-102 BET surface area", "472 (DMA), 573 (Na), 580 (K)", "m2/g", "Nature Water 2023 SI", "N2 sorption")
    add_input("Km_mouse", "Mouse-to-human body-weight scaling factor (Km ratio)", "3/37", "dimensionless", "FDA guidance / standard allometric Km convention", "Screening HED only; not a PK prediction")
    add_input("Zn_UL", "Adult zinc upper limit (reference)", 40.0, "mg/day", "Common adult UL reference; screening only", "Not a patient-specific limit; bioavailability and leaching not modeled")
    add_input("clinical_5ASA", "5-ASA adult daily dose reference", 2400.0, "mg/day", "Local mesalamine label (Dailymed SPL); Phase35-37 candidate payload evidence", "Maintenance/induction ranges vary (e.g., up to 4.8 g/day); 2.4 g/day used as one reference")
    add_input("clinical_UPA", "Upadacitinib adult daily dose reference", "15 (maintenance) / 45 (induction)", "mg/day", "Danese 2022 Lancet 10.1016/S0140-6736(22)00581-5; local UPA label extracts", "UC induction 45 mg for 8 weeks, maintenance 15/30 mg; used only for mass-burden scenarios")
    add_input("clinical_budesonide", "Budesonide UC MMX daily dose reference", 9.0, "mg/day", "Local budesonide label extract (Dailymed SPL)", "One labeled UC dose; not a project formulation")
    add_input("clinical_6MP", "6-MP adult daily dose reference", 50.0, "mg/day", "General IBD clinical reference; requires TPMT/NUDT15 monitoring", "Illustrative only; 6-MP has a narrow therapeutic window")

    # ------------------------------------------------------------------
    # 2. Dose / metal exposure bounds
    # ------------------------------------------------------------------
    dose_rows = []

    # SU-102 scenario at a 5 mg/kg mouse dose (using SU-101 colitis dose as
    # a scenario anchor only; not an SU-102 efficacy claim).
    su102_mouse_dose_mg_kg = 5.0
    su102_zr_mg_kg = su102_mouse_dose_mg_kg * frac_su_h["Zr"]
    su102_ea_mg_kg = su102_mouse_dose_mg_kg * (2 * ellagate_mw / formula_mass(su_h))
    su102_hed_zr = su102_zr_mg_kg * 3.0 / 37.0
    dose_rows.append({
        "scenario_id": "SU102_scenario_5mgkg",
        "material": "SU-102 hydrate (hypothetical oral dose)",
        "dose_basis": "5 mg/kg mouse (scenario anchored to SU-101 colitis dose; NOT an SU-102 efficacy claim)",
        "material_dose_mg_kg": su102_mouse_dose_mg_kg,
        "metal_or_active": "Zr",
        "metal_or_active_wt_percent": pct(frac_su_h["Zr"]),
        "metal_or_active_mg_kg": round(su102_zr_mg_kg, 4),
        "HED_mg_kg_day": round(su102_hed_zr, 4),
        "adult70kg_mg_day": round(su102_hed_zr * 70, 3),
        "reference_limit_mg_day": "NR (no established oral Zr UL used here)",
        "percent_of_reference_limit": "NR",
        "assumptions": "100% framework mass; full metal content; no absorption/leaching fraction; mouse-to-human Km 3/37",
    })
    dose_rows.append({
        "scenario_id": "SU102_ellagate_scenario_5mgkg",
        "material": "SU-102 hydrate (hypothetical oral dose)",
        "dose_basis": "5 mg/kg mouse (scenario only)",
        "material_dose_mg_kg": su102_mouse_dose_mg_kg,
        "metal_or_active": "ellagate ligand (as ellagic acid equivalent)",
        "metal_or_active_wt_percent": pct(2 * ellagate_mw / formula_mass(su_h)),
        "metal_or_active_mg_kg": round(su102_ea_mg_kg, 4),
        "HED_mg_kg_day": round(su102_ea_mg_kg * 3.0 / 37.0, 4),
        "adult70kg_mg_day": round(su102_ea_mg_kg * 3.0 / 37.0 * 70, 3),
        "reference_limit_mg_day": "NR (not a safety limit; ligand release fraction unmeasured)",
        "percent_of_reference_limit": "NR",
        "assumptions": "Assumes complete ligand release as ellagic acid; actual release in GI fluids NR",
    })

    # Azo-MOF: 6-MP loading 147 mg/g, mouse dose 7.644 mg/kg 6-MP equivalent.
    azo_frac = mass_fractions(parse_formula("C78H48N6O14Zn3"))
    azo_loading_mg_g = 147.0
    azo_loading_fraction = azo_loading_mg_g / 1000.0
    for loading_label, loading_fraction in [
        ("reported_14.7wt", azo_loading_fraction),
        ("sensitivity_10wt", 0.10),
        ("sensitivity_20wt", 0.20),
    ]:
        six_mp_dose = 7.644  # mg/kg, reported
        carrier_dose = six_mp_dose / loading_fraction
        zn_dose = carrier_dose * azo_frac["Zn"]
        hed = zn_dose * 3.0 / 37.0
        adult = hed * 70.0
        ul = 40.0  # adult zinc UL, mg/day (common reference; not a project measurement)
        dose_rows.append({
            "scenario_id": f"AzoMOF_{loading_label}",
            "material": "Azo-MOF [Zn3(L)3(O)2] + 6-MP",
            "dose_basis": "7.644 mg/kg 6-MP equivalent (Li 2026 reported); mouse-to-human Km 3/37",
            "material_dose_mg_kg": round(carrier_dose, 3),
            "metal_or_active": "Zn",
            "metal_or_active_wt_percent": pct(azo_frac["Zn"]),
            "metal_or_active_mg_kg": round(zn_dose, 4),
            "HED_mg_kg_day": round(hed, 4),
            "adult70kg_mg_day": round(adult, 3),
            "reference_limit_mg_day": ul,
            "percent_of_reference_limit": round(adult / ul * 100, 1),
            "assumptions": "Ideal Zn3(L)3(O)2 formula; loading sensitivity; assumes full carrier dose and full Zn content without leaching/absorption; UL is a screening reference, not a toxicity finding",
        })

    # 6-MP HED
    six_mp_hed = 7.644 * 3.0 / 37.0
    dose_rows.append({
        "scenario_id": "AzoMOF_6MP_HED",
        "material": "6-MP payload",
        "dose_basis": "7.644 mg/kg mouse (reported)",
        "material_dose_mg_kg": 7.644,
        "metal_or_active": "6-mercaptopurine",
        "metal_or_active_wt_percent": 100.0,
        "metal_or_active_mg_kg": 7.644,
        "HED_mg_kg_day": round(six_mp_hed, 4),
        "adult70kg_mg_day": round(six_mp_hed * 70, 3),
        "reference_limit_mg_day": "clinical 6-MP dosing is individualized/TDM; no single UL used",
        "percent_of_reference_limit": "NR",
        "assumptions": "Mouse-to-human Km 3/37; not a clinical dose recommendation",
    })

    # MOF metal fractions for burden table
    mof_metal = {
        "MOF-808_ideal": pct(mass_fractions(parse_formula("Zr6C24H16O32"))["Zr"]),
        "UiO-66_ideal": pct(mass_fractions(parse_formula("Zr6C48H28O32"))["Zr"]),
        "ZIF-8_ideal": pct(mass_fractions(parse_formula("ZnC8H10N4"))["Zn"]),
    }
    # UPA hypothetical 20 wt% loading in MOF-808 / UiO-66
    for drug_name, daily_dose_mg in [("upadacitinib_15mg", 15.0), ("upadacitinib_45mg", 45.0), ("budesonide_9mg", 9.0)]:
        for mof_name, metal_pct in mof_metal.items():
            carrier_mg = daily_dose_mg / 0.20
            metal_mg = carrier_mg * metal_pct / 100.0
            dose_rows.append({
                "scenario_id": f"hypothetical_20wt_{drug_name}_{mof_name}",
                "material": f"{mof_name} loaded at hypothetical 20 wt% with {drug_name}",
                "dose_basis": f"{daily_dose_mg} mg/day adult dose (clinical reference dose for drug class; not a project formulation)",
                "material_dose_mg_kg": "NA",
                "metal_or_active": "Zr" if "Zr" in mof_name or "UiO" in mof_name or "808" in mof_name else "Zn",
                "metal_or_active_wt_percent": metal_pct,
                "metal_or_active_mg_kg": "NA",
                "HED_mg_kg_day": "NA",
                "adult70kg_mg_day": round(metal_mg, 3),
                "reference_limit_mg_day": "NR (metal-specific oral limits not applied here)",
                "percent_of_reference_limit": "NR",
                "assumptions": "20 wt% loading is a MODEL_ASSUMPTION (no experimental UPA/budesonide loading in these MOFs); ideal MOF formula; full carrier mass",
            })

    # ------------------------------------------------------------------
    # 3. Se-Se safety bounds
    # ------------------------------------------------------------------
    se_rows = []
    se_ul_mg_day = 0.400  # 400 micrograms/day adult UL (common reference)
    mouse_material_dose = 5.0  # mg/kg scenario
    hed_material_mg_day = mouse_material_dose * 3.0 / 37.0 * 70.0
    for se_wt in [1.0, 2.0, 5.0, 10.0]:
        mass_for_ul = se_ul_mg_day / (se_wt / 100.0)
        se_at_hed = hed_material_mg_day * se_wt / 100.0
        se_rows.append({
            "se_wt_percent": se_wt,
            "material_mass_for_400ug_Se_mg": round(mass_for_ul, 2),
            "scenario_mouse_dose_mg_kg": mouse_material_dose,
            "scenario_HED_material_mg_day_70kg": round(hed_material_mg_day, 2),
            "scenario_Se_mg_day_70kg": round(se_at_hed, 4),
            "percent_of_400ug_UL": round(se_at_hed / se_ul_mg_day * 100.0, 1),
            "assumptions": "Illustrative Se mass fraction; assumes complete release/absorption; UL 400 ug/day is a screening reference; species-specific toxicity not captured",
        })
    bond_energy = {
        "Se_Se_kJ_mol": 172.0,
        "C_Se_kJ_mol": 244.0,
        "S_S_kJ_mol_reference": 240.0,
        "Se_Se_over_S_S_ratio": round(172.0 / 240.0, 3),
        "source": "Xu et al. Acc Chem Res 2013 DOI 10.1021/ar4000339 (Se-Se 172, C-Se 244 kJ/mol); S-S ~240 kJ/mol is a textbook reference value",
        "note": "Bond energy alone does not establish selectivity; GSH and ROS can both cleave Se-Se",
    }
    add_input("Se_UL", "Adult selenium upper limit (reference)", 0.4, "mg/day", "Common adult UL (400 ug/day); not a project measurement", "Screening reference only; not patient-specific")
    add_input("Se_bond", "Se-Se / C-Se bond energies", "172 / 244", "kJ/mol", "10.1021/ar4000339", "Gas-phase bond-energy scale; not a kinetic or biological selectivity measure")

    # ------------------------------------------------------------------
    # 4. Payload mass burden at clinical/reference daily doses
    # ------------------------------------------------------------------
    payload_rows = []
    payload_cases = [
        ("CD-MOF/5-ASA (CD-MOF loading)", "5-ASA", 2400.0, 0.299, "Si 2025 reported 29.9 wt% in CD-MOF", "NR", "BET 579.2 -> 107.44 m2/g after loading; K content not quantified here"),
        ("CD-MOF/5-ASA microspheres", "5-ASA", 2400.0, 0.120, "Si 2025 reported 12 wt% in ASA@CM/SL microspheres", "NR", "Polymer+Ca2+ dilution; 12 wt% whole microsphere"),
        ("Ce-MOF/5-ASA (enema; not oral)", "5-ASA", 2400.0, 0.334, "Yin 2020 reported 33.4% loading in Ce-MOF (enema route)", "NR", "Route mismatch: enema only; not an oral candidate"),
        ("Azo-MOF/6-MP", "6-MP", 50.0, 0.147, "Li 2026 reported 147 mg/g", "13.17% Zn (ideal formula)", "Zn mass 44.8 mg/day at 50 mg 6-MP/day if this loading were used"),
        ("QT-CMOF@HAS/quercetin", "quercetin", 113.0, 0.1886, "Zhao 2025 reported 18.86% loading; 113 mg/day = 20 mg/kg mouse HED", "NR", "Quercetin is not a standard clinical IBD drug at this dose; illustrative only"),
        ("MOF-808/UPA hypothetical", "upadacitinib", 15.0, 0.20, "MODEL_ASSUMPTION 20 wt%; no published UPA-MOF loading", "40.14% Zr (ideal)", "45 mg induction dose would require 225 mg carrier and 90.3 mg Zr/day"),
        ("UiO-66/UPA hypothetical", "upadacitinib", 15.0, 0.20, "MODEL_ASSUMPTION 20 wt%; no published UPA-MOF loading", "32.89% Zr (ideal)", "Not a formulation claim"),
        ("MOF-808/budesonide hypothetical", "budesonide", 9.0, 0.20, "MODEL_ASSUMPTION 20 wt%; no published loading", "40.14% Zr (ideal)", "9 mg/day UC MMX reference dose; loading unmeasured"),
    ]
    for name, payload, dose_mg, loading, source, metal, note in payload_cases:
        carrier = dose_mg / loading
        metal_mg = "NR"
        if metal != "NR":
            wt = float(metal.split("%")[0])
            metal_mg = round(carrier * wt / 100.0, 2)
        payload_rows.append({
            "case": name,
            "payload": payload,
            "reference_daily_dose_mg": dose_mg,
            "loading_mass_fraction": loading,
            "loading_wt_percent": round(loading * 100, 2),
            "carrier_mass_mg_day": round(carrier, 1),
            "metal_content": metal,
            "metal_mass_mg_day": metal_mg,
            "loading_source": source,
            "notes": note,
        })

    # ------------------------------------------------------------------
    # 5. Release / mass-balance audit (published values)
    # ------------------------------------------------------------------
    release_rows = [
        {
            "study": "Si 2025 CD-MOF/5-ASA",
            "payload": "5-ASA",
            "loading": "29.9 wt% (CD-MOF); 12 wt% (microspheres)",
            "EE": "NR",
            "medium_1": "SGF: <15% (microspheres) vs 28.7% (ASA@CM)",
            "medium_2": "SCF 24 h: 75.5% (microspheres); SCF 18 h: 41.1%",
            "stimulus": "pH; H2O2 0.5/1.0 mM increased cumulative release to 47.3/54.6% (compare 41.1% in SCF; exact time point should be checked against original figure/SI)",
            "mass_balance": "NR (recovery of total 5-ASA not reported)",
            "note": "Text reports SCF 41.1% at 18 h and 24 h release 75.5%; time-point mismatch should be checked against original figure/SI",
        },
        {
            "study": "Zhao 2025 QT-CMOF@HAS",
            "payload": "quercetin-TPP (QT)",
            "loading": "18.86 wt%",
            "EE": "NR",
            "medium_1": "SGF pH 1.2: 26.29% at 0.5 h (QT-CMOF); HAS slows release to 28.43% at 6 h across SGF/SIF",
            "medium_2": "SIF pH 6.8: 75.13% at 6 h (QT-CMOF)",
            "stimulus": "GSH 2/5/10 mM: 46.91/54.86/72.92% at 96 h vs 33.23% without GSH",
            "mass_balance": "NR",
            "note": "Payload is a synthetic TPP conjugate, not free quercetin; shell is a coating, not a bulk hydrogel",
        },
        {
            "study": "Li 2026 Azo-MOF/CAMM",
            "payload": "6-MP",
            "loading": "147 mg/g (14.7 wt%)",
            "EE": "83%",
            "medium_1": "SGF/SIF: <5% leakage",
            "medium_2": "SCF pH 7.4: 16.0% at 4 h, 84.3% at 72 h; GI transit model: 91.3% at 96 h",
            "stimulus": "sodium dithionite 1/10/100 mM; rat liver microsomes + NADPH: 42.7% at 4 h, 67.3% at 36 h; pH >7 collapse",
            "mass_balance": "91.3% cumulative release; unrecovered fraction ~8.7% of loaded 6-MP (assuming 100% initial loading); no separate framework/Zn balance",
            "note": "pH 7.4 itself degrades the framework; 'hypoxia' tests used chemical reductant/microsomes, not controlled O2 or gut bacteria",
        },
        {
            "study": "Yin 2020 Ce-MOF@PSS",
            "payload": "5-ASA",
            "loading": "33.4 wt%",
            "EE": "NR",
            "medium_1": "PBS pH 7.4, 0.5 uM H2O2: 20.1% at 24 h",
            "medium_2": "PBS pH 7.4, 50 uM H2O2: 68.2% at 24 h",
            "stimulus": "H2O2 (Ce3+ -> Ce4+, mesopore -> macropore)",
            "mass_balance": "NR",
            "note": "Rectal enema only; linker is p-phthalic acid (PTA), not ellagic acid",
        },
        {
            "study": "Chen 2026 mAb-MHPE",
            "payload": "anti-TNF-alpha mAb",
            "loading": "NR (EE 94.64 +/- 1.38%)",
            "EE": "94.64 +/- 1.38%",
            "medium_1": "FaSSGF: 3.87 +/- 2.29% mAb release (mAb-MHPE) vs 39.95 +/- 6.07% (mAb-MHP)",
            "medium_2": "FaSSIF/FaSSCF profiles reported; numeric values not extracted here",
            "stimulus": "pH/coating; Mn redox antioxidant",
            "mass_balance": "NR",
            "note": "Loading capacity not stated in extracted text; Mn release measured but Mn biodistribution not quantified in capture",
        },
        {
            "study": "Gao 2022 SA@ZIF-8-siRNA",
            "payload": "TNF-alpha siRNA",
            "loading": "NR",
            "EE": "84.2% (MOF-siRNA); 79.3% (SA@MOF-siRNA)",
            "medium_1": "SGF/SIF release profiles reported; numeric values not extracted here",
            "medium_2": "pH-responsive release; colon enrichment",
            "stimulus": "pH; alginate hydrogel",
            "mass_balance": "NR",
            "note": "EE reported; total mass balance and loading capacity NR",
        },
    ]

    # ------------------------------------------------------------------
    # 6. Hydrogel transport scaling and composite burden
    # ------------------------------------------------------------------
    transport_rows = []
    for L_um in [50, 100, 200, 500, 1000]:
        for D in [1e-10, 1e-11, 1e-12]:
            L_m = L_um * 1e-6
            t_s = L_m * L_m / D
            transport_rows.append({
                "diffusion_path_um": L_um,
                "D_eff_m2_s": D,
                "t_RMS_s": round(t_s, 1),
                "t_RMS_h": round(t_s / 3600.0, 3),
                "assumption": "ASSUMPTION_RANGE_ONLY: t ~ L^2/D; spherical/1D order-of-magnitude; no measured D_eff or swelling/erosion",
            })
    composite_rows = []
    for mof_wt in [5.0, 10.0, 20.0]:
        for loading_wt in [10.0, 20.0, 30.0]:
            drug_wt_composite = mof_wt * loading_wt / 100.0
            mass_15 = 15.0 / (drug_wt_composite / 100.0)
            mass_30 = 30.0 / (drug_wt_composite / 100.0)
            for mof_name, metal_pct in mof_metal.items():
                composite_rows.append({
                    "MOF_wt_percent_in_composite": mof_wt,
                    "drug_loading_wt_percent_in_MOF": loading_wt,
                    "drug_wt_percent_in_composite": round(drug_wt_composite, 2),
                    "composite_mass_for_15mg_dose_mg": round(mass_15, 1),
                    "composite_mass_for_30mg_dose_mg": round(mass_30, 1),
                    "MOF_type": mof_name,
                    "metal_wt_percent_in_MOF": metal_pct,
                    "metal_mg_for_15mg_dose": round(mass_15 * mof_wt / 100.0 * metal_pct / 100.0, 2),
                    "metal_mg_for_30mg_dose": round(mass_30 * mof_wt / 100.0 * metal_pct / 100.0, 2),
                    "assumption": "MODEL_ASSUMPTION: ideal mixing, no swelling/erosion; metal fraction of ideal MOF",
                })

    # ------------------------------------------------------------------
    # Write outputs
    # ------------------------------------------------------------------
    write_csv(outdir / "phase38_formula_stoichiometry.csv",
              ["item_id", "formula", "description", "molar_mass_g_mol", "Zr_wt_percent", "Zn_wt_percent", "Ce_wt_percent", "Se_wt_percent", "source"],
              formula_rows)
    write_csv(outdir / "phase38_inputs_and_assumptions.csv",
              ["item_id", "parameter", "value", "unit", "source", "assumption_or_uncertainty"],
              inputs)
    write_csv(outdir / "phase38_dose_metal_bounds.csv",
              ["scenario_id", "material", "dose_basis", "material_dose_mg_kg", "metal_or_active", "metal_or_active_wt_percent", "metal_or_active_mg_kg", "HED_mg_kg_day", "adult70kg_mg_day", "reference_limit_mg_day", "percent_of_reference_limit", "assumptions"],
              dose_rows)
    write_csv(outdir / "phase38_se_safety_bounds.csv",
              ["se_wt_percent", "material_mass_for_400ug_Se_mg", "scenario_mouse_dose_mg_kg", "scenario_HED_material_mg_day_70kg", "scenario_Se_mg_day_70kg", "percent_of_400ug_UL", "assumptions"],
              se_rows)
    write_csv(outdir / "phase38_payload_mass_burden.csv",
              ["case", "payload", "reference_daily_dose_mg", "loading_mass_fraction", "loading_wt_percent", "carrier_mass_mg_day", "metal_content", "metal_mass_mg_day", "loading_source", "notes"],
              payload_rows)
    write_csv(outdir / "phase38_release_mass_balance.csv",
              ["study", "payload", "loading", "EE", "medium_1", "medium_2", "stimulus", "mass_balance", "note"],
              release_rows)
    write_csv(outdir / "phase38_hydrogel_transport.csv",
              ["diffusion_path_um", "D_eff_m2_s", "t_RMS_s", "t_RMS_h", "assumption"],
              transport_rows)
    write_csv(outdir / "phase38_hydrogel_composite_burden.csv",
              ["MOF_wt_percent_in_composite", "drug_loading_wt_percent_in_MOF", "drug_wt_percent_in_composite", "composite_mass_for_15mg_dose_mg", "composite_mass_for_30mg_dose_mg", "MOF_type", "metal_wt_percent_in_MOF", "metal_mg_for_15mg_dose", "metal_mg_for_30mg_dose", "assumption"],
              composite_rows)

    summary = {
        "metadata": {
            "phase": "Phase 38",
            "date": "2027-01-01",
            "scope": "NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH",
            "wetlab_data_count": 0,
            "note": "Published literature values and MODEL_ASSUMPTION scenarios only; NR is never treated as zero.",
        },
        "formula_stoichiometry": formula_json,
        "SU102": su102,
        "azo_mof": {
            "formula": "C78H48N6O14Zn3",
            "ideal_Zn_wt_percent": pct(azo_frac["Zn"]),
            "reported_6MP_loading_mg_g": azo_loading_mg_g,
            "reported_EE_percent": 83.0,
            "reported_mouse_6MP_dose_mg_kg": 7.644,
            "reported_GI_leakage_percent": "<5.0",
            "reported_cumulative_release_percent": 91.3,
            "release_gap_percent_of_loaded": round(100.0 - 91.3, 1),
        },
        "se_se": bond_energy,
        "hydrogel_transport_examples": {
            "L100um_D1e-11_h": round((100e-6) ** 2 / 1e-11 / 3600, 3),
            "L500um_D1e-11_h": round((500e-6) ** 2 / 1e-11 / 3600, 3),
            "L1000um_D1e-11_h": round((1000e-6) ** 2 / 1e-11 / 3600, 3),
        },
        "missing_data_policy": "NR values remain NR in CSV outputs and are not replaced by 0.",
        "files": [
            "phase38_formula_stoichiometry.csv",
            "phase38_inputs_and_assumptions.csv",
            "phase38_dose_metal_bounds.csv",
            "phase38_se_safety_bounds.csv",
            "phase38_payload_mass_burden.csv",
            "phase38_release_mass_balance.csv",
            "phase38_hydrogel_transport.csv",
            "phase38_hydrogel_composite_burden.csv",
        ],
    }
    (outdir / "phase38_calculations.json").write_text(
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
        "files": summary["files"],
        "SU102_hydrate_Zr_wt_percent": summary["SU102"]["hydrate_Zr_wt_percent"],
        "AzoMOF_Zn_wt_percent": summary["azo_mof"]["ideal_Zn_wt_percent"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
