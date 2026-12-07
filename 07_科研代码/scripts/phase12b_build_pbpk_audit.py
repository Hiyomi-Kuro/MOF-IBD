#!/usr/bin/env python3
"""Phase 12B B6: build the UPA PBPK / clinical-pharmacology parameter audit table.

Values are transcribed from the local FDA NDA 211675 clinical pharmacology review and
from the local Riad et al. 2026 open-access paper. Nothing is inferred from abstracts.
Favaron 2024 is not in the workspace and is recorded as PAYWALL_USER_ACCESS_REQUIRED.

Run from the project root.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTDIR = ROOT / "00_项目管理"

FDA = "FDA NDA 211675 ClinPharm review (2019), local PDF p.8 Table 1 / §2.1 / §3.2 / PBPK section"
RIAD = "Riad et al. 2026, J. Pharm. Sci., DOI 10.1016/j.xphs.2026.104185 (local PDF, CC BY-NC-ND)"
BHATNAGAR24 = "Bhatnagar et al. 2024, Clin. Pharmacol. Ther., DOI 10.1002/cpt.3359 (local PDF; not re-extracted here)"

PARAMS = [
    # name, value, unit, source, source_type, applicability, identifiability, transferable_to_local_delivery, notes
    ("molecular_weight_free_base", "380.38", "g/mol", FDA, "primary_regulatory", "UPA anhydrous free base", "measured/defined", "YES (mass basis)", "Do not mix with hemihydrate 389.38."),
    ("molecular_weight_hemihydrate", "389.38", "g/mol", FDA, "primary_regulatory", "commercial hemihydrate", "measured/defined", "YES (weighing basis)", "Assay/CoA basis, not the pore guest."),
    ("pKa", "4.7", "-", FDA, "primary_regulatory", "weak base", "measured", "YES (speciation)", "Only UPA experimental pKa verified locally."),
    ("water_solubility_37C", "0.2", "mg/mL", FDA, "primary_regulatory", "pure water, 37 C", "measured", "YES (medium-dependent)", "pH-dependent; not a GI-medium value."),
    ("ethanol_solubility_37C", "433", "mg/L", FDA, "primary_regulatory", "absolute ethanol", "measured", "PARTIAL (solvent screen)", ""),
    ("THF_solubility_37C", "95", "mg/mL", FDA, "primary_regulatory", "THF", "measured", "NO (process only)", ""),
    ("apparent_permeability_Papp", "11.5e-6", "cm/s", FDA, "primary_regulatory", "pH 6.5 in vitro", "measured", "PARTIAL (input to PBPK)", "Not an in vivo Peff."),
    ("partition_coefficient_pH7.4", "2.5", "-", FDA, "primary_regulatory", "n-octanol/buffer pH 7.4", "measured", "PARTIAL", "Not logP; do not equate with XLogP3 2.7."),
    ("fraction_unbound_plasma_fup", "0.48", "-", FDA, "primary_regulatory", "human plasma", "measured", "YES (systemic PBPK)", "52% bound."),
    ("blood_to_plasma_ratio", "1.0", "-", FDA, "primary_regulatory", "human", "measured", "YES", ""),
    ("volume_of_distribution_ss", "224", "L", FDA, "population_PK", "RA, 74 kg, ER", "estimated (popPK)", "PARTIAL", "~3.03 L/kg; formulation-dependent."),
    ("terminal_half_life", "8-14", "h", FDA, "primary_regulatory", "ER formulation", "observed range", "YES (systemic)", ""),
    ("apparent_clearance", "40.9", "L/h", FDA, "population_PK", "RA patients", "estimated (popPK)", "PARTIAL", ""),
    ("Tmax_median", "2-3", "h", FDA, "primary_regulatory", "single dose", "observed", "PARTIAL (IR/ER differs)", ""),
    ("food_effect_AUC_GMR", "1.29 (1.23-1.36)", "ratio", FDA, "primary_regulatory", "high-fat/high-calorie meal, study M15-878", "observed", "PARTIAL", "Text also states +30% AUC."),
    ("food_effect_Cmax_GMR", "1.39 (1.28-1.51)", "ratio", FDA, "primary_regulatory", "high-fat/high-calorie meal, study M15-878", "observed", "PARTIAL", "Text also states +40% Cmax."),
    ("metabolism_primary", "CYP3A4 (minor CYP2D6)", "-", FDA, "primary_regulatory", "human", "measured", "YES (DDI, first pass)", "No known active metabolites."),
    ("unchanged_drug_plasma", "79", "% of radioactivity", FDA, "ADME", "mass balance", "measured", "PARTIAL", ""),
    ("excretion_feces", "53", "% of dose", FDA, "ADME", "mass balance", "measured", "NO (systemic)", ""),
    ("excretion_urine", "43", "% of dose", FDA, "ADME", "mass balance", "measured", "NO (systemic)", ""),
    ("transporter_substrate", "P-gp and BCRP", "-", FDA, "in_vitro", "efflux", "measured", "PARTIAL", "PBPK suggests minor in vivo effect."),
    ("pbpk_software_applicant", "Simcyp V17", "-", FDA, "applicant_PBPK", "IR->ER DDI bridge", "model choice", "NO (structural reuse only)", "ADAM + minimal PBPK."),
    ("pbpk_Peff_applicant", "10.2e-4", "cm/s", FDA, "applicant_PBPK", "predicted by Mech Peff", "predicted", "PARTIAL", "Not measured."),
    ("pbpk_structure", "ADAM absorption + minimal PBPK", "-", FDA, "applicant_PBPK", "systemic exposure", "model structure", "NO", "Built for DDI bridging, not colonic local exposure."),
    ("pbpk_software_riad2026", "Simcyp V22.0", "-", RIAD, "peer_reviewed", "ER 15/30/45 mg IVIVC", "model choice", "NO", ""),
    ("pbpk_Peff_riad2026", "4.484e-4", "cm/s", RIAD, "peer_reviewed", "MechPeff from MDCK Papp 8.1e-6 cm/s", "predicted", "PARTIAL", "Different from the 2019 applicant value; do not mix."),
    ("pbpk_solubility_riad2026", "SIVA 4.0 estimate from measured media solubility", "-", RIAD, "peer_reviewed", "biorelevant solubility", "estimated", "PARTIAL", ""),
    ("pbpk_distribution_riad2026", "single adjusting compartment 2.67 L/kg; kin/kout optimized", "L/kg", RIAD, "peer_reviewed", "biphasic disposition", "optimized", "NO", ""),
    ("pbpk_acceptance", "absolute %PE <= 20%", "%", RIAD, "peer_reviewed", "model accuracy criterion", "acceptance criterion", "NO", ""),
    ("ivivc_level", "Level A mechanistic IVIVC (15/30/45 mg ER)", "-", RIAD, "peer_reviewed", "dissolution -> exposure", "validated internally/externally", "NO (ER tablet only)", "Does not cover MOF or alginate."),
    ("favaron2024", "NOT AVAILABLE", "-", "Favaron et al. 2024, DOI 10.1016/j.jconrel.2024.04.024", "paywalled", "colonic concentration estimation for oral ER", "UNKNOWN", "UNKNOWN", "PAYWALL_USER_ACCESS_REQUIRED; do not infer parameters from the abstract."),
    ("bhatnagar2024", "CD dose/exposure-response (local PDF, not re-extracted)", "-", BHATNAGAR24, "peer_reviewed", "CD dose selection", "model-based", "NO", "Used only as context; not a local-delivery model."),
    ("bhatnagar2025", "NOT AVAILABLE locally", "-", "Bhatnagar et al. 2025, DOI 10.1111/cts.70295 (PMC12324812)", "open_access_not_downloaded", "model-informed development", "UNKNOWN", "NO", "Optional; no parameter extracted."),
]


def main() -> int:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, value, unit, source, source_type, applicability, identifiability, transferable, notes in PARAMS:
        rows.append({
            "parameter": name,
            "value": value,
            "unit": unit,
            "source": source,
            "source_type": source_type,
            "applicability": applicability,
            "identifiability": identifiability,
            "transferable_to_mof_or_alginate_local_delivery": transferable,
            "notes": notes,
            "project_measured": "NO",
        })
    out = OUTDIR / "Phase12B_UPA_PBPK_parameter_audit.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": len(rows),
        "sources": {
            "FDA_ClinPharm": "01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf",
            "Riad_2026": "01_科研文献/UPA文献索引/pdf/ (local PDF, 9 pages)",
            "Favaron_2024": "MISSING - PAYWALL_USER_ACCESS_REQUIRED",
        },
        "explicit_exclusions": [
            "No parameter was inferred from an abstract.",
            "No ER-tablet parameter is presented as a validated MOF/hydrogel parameter.",
            "No colonic local exposure value is claimed.",
        ],
    }
    (OUTDIR / "Phase12B_UPA_PBPK_parameter_audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "out": str(out)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
