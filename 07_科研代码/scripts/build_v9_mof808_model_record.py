#!/usr/bin/env python3
"""Create the source-backed, explicitly provisional Yang Model I run record."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models" / "I.cif"
AUDIT_PATH = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源审计" / "Yang2021" / "YANG2021_MOF808_PRISTINE_I_audit.json"
OUTPUT = ROOT / "07_科研代码" / "logs" / "V9_Yang2021_MOF808_ModelI_model_record.json"


def main() -> int:
    raw = SOURCE_PATH.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    if audit["parsed_model_sha256"] != digest:
        raise SystemExit("Model I source and audit hash differ")
    if audit["deep_cif_audit"]["pore_calculation_readiness"]["eligible"] is not True:
        raise SystemExit("Model I occupancy/disorder gate is not eligible")
    composition = audit["expanded_unit_cell_composition_occupancy_weighted"]
    if composition != {"C": 96.0, "H": 64.0, "O": 128.0, "Zr": 24.0}:
        raise SystemExit(f"Model I composition differs from source-supported stoichiometry: {composition}")
    model = {
        "model_id": "YANG2021_MOF808_PRISTINE_MODEL_I",
        "material": "MOF-808",
        "phase_id": "YANG2021_MOF808_PRISTINE_MODEL_I",
        "source_phase_id": "YANG2021_MOF808_PRISTINE_MODEL_I",
        "model_type": "PERIODIC_DFT",
        "source_url": "https://doi.org/10.1039/D1MA00330E",
        "source_doi": "10.1039/D1MA00330E",
        "source_accession": "Yang2021 SI periodic model I",
        "source_member_path": "d1ma00330e2_suppl.zip!SI-structures/01 periodic MOF-808 models/I.cif",
        "source_cif_path": str(SOURCE_PATH.resolve()),
        "source_cif_sha256": digest,
        "data_block_name": audit["selected_data_block"],
        "license": "UNKNOWN_PENDING_SOURCE_LICENSE_REVIEW",
        "candidate_association": "NOT_ESTABLISHED",
        "batch_match_status": "PENDING_BATCH_MATCH",
        "expert_approval_pending": True,
        "guest_state": "none_reported",
        "guest_state_evidence": "Yang et al. DOI 10.1039/D1MA00330E pp. 3-4 describe pristine model I as a periodic DFT framework; the source CIF contains only framework atoms and no separately assigned pore guest. Bound formate and node oxo/hydroxo groups are framework chemistry.",
        "activation_assumption": "AS_SOURCE_DFT_COORDINATES; no atom deletion, guest removal, or hypothetical activation model performed.",
        "expected_unit_cell_composition": {key: int(value) for key, value in composition.items()},
        "expected_formula": "C96 H64 O128 Zr24 (derived from the periodic CIF atom sites; source model label and node motif supported by Yang et al.)",
        "ligand_identity": "BTC linkers and six formate ligands per Zr6 node; source paper p.4",
        "node_terminal_groups": "All six formates per Zr6 node are reported as mu2-bridging in model I; source paper p.4. Core Zr6O4(OH)4 motif follows the paper's model description.",
        "charge_state": "CIF atom-site partial charges sum to near zero per asymmetric unit; sum is a rounded force-field/DFT charge model, not formal-charge proof.",
        "charge_sum_asymmetric_unit_e": audit["reported_atom_site_charge_sum_per_asymmetric_unit_e"],
        "zr_o_geometry_screen": audit["zr_o_geometry_screen"],
        "chemistry_connectivity_review": {
            "status": "PROVISIONAL_MODEL_CHEMISTRY",
            "reviewer": "",
            "evidence": "Automatic source CIF atom-site/symmetry audit, explicit no-partial-occupancy result, near-neutral listed charges, and Zr-O distance-shell screen; source paper p.4 describes model I as six mu2-formates per Zr6 node and identifies its DFT-optimized periodic geometry. No independent human reviewer has signed off.",
        },
        "atom_radii_definition": "Explicit CCDC-table Zeo++ radii passed via .rad: H 1.09, C 1.70, O 1.52, Zr 2.00 A; no other host elements occur in this CIF.",
        "output_prefix": "YANG2021_MODEL_I",
        "model_scope": "MODEL_GEOMETRIC_POROSITY only; not an experimental single-crystal model, project batch, UPA loading, or stability result.",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT.resolve()), "source_cif_sha256": digest, "data_block": audit["selected_data_block"], "zr_o_geometry_screen": audit["zr_o_geometry_screen"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
