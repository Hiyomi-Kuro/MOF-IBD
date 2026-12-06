#!/usr/bin/env python3
"""Build V9 source-supported metadata without inventing human sign-off."""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "07_科研代码" / "logs"
SOURCE_REGISTER = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_四个新原件来源与SHA256登记.csv"
YANG_REGISTER = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_Yang2021_MOF808周期模型清单.csv"
OUTPUT = LOGS / "V9_structure_import_metadata.json"


def parse_composition(value: str) -> dict[str, int]:
    return {str(key): int(float(amount)) for key, amount in json.loads(value).items()}


def main() -> int:
    entries: dict[str, dict] = {}
    with SOURCE_REGISTER.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["artifact_type"] != "CCDC_CIF":
                continue
            accession = row["ccdc_accession"]
            phase = {"1967053": "epsilon_tol_candidate", "1967054": "epsilon_SQUEEZE", "1967055": "delta_SQUEEZE"}[accession]
            guest = {
                "1967053": ("retained", "Toluene orientation disorder (50:50 model in source paper) plus water sites; batch phase remains unconfirmed."),
                "1967054": ("unknown_squeezed_solvent", "PLATON/SQUEEZE reports unmodelled solvent density; exact guest composition unknown."),
                "1967055": ("unknown_squeezed_solvent", "PLATON/SQUEEZE reports unmodelled solvent density; exact guest composition unknown."),
            }[accession]
            entries[row["source_container"]] = {
                "model_id": row["model_id"], "material": "gamma-CD-K; source-phase association provisional",
                "phase_id": phase, "source_phase_id": phase,
                "model_type": "EXPERIMENTAL_DEPOSITED", "source_url": "https://doi.org/10.3390/cryst10010037",
                "source_doi": "10.3390/cryst10010037", "source_accession": f"CCDC {accession}",
                "license": "UNKNOWN", "candidate_association": "NOT_ESTABLISHED",
                "data_block": row["data_block"], "guest_state": guest[0], "guest_state_evidence": guest[1],
                "guest_identity": "toluene; additional disordered solvent/water not fully resolved" if accession == "1967053" else "UNKNOWN_SQUEEZE_SOLVENT",
                "activation_assumption": "AS_DEPOSITED; no guest removal or activation model generated",
                "node_terminal_groups": "Pending crystallographic chemistry review; source paper cell phase match only.",
                "chemistry_connectivity_review": {"status": "PENDING_CHEMICAL_REVIEW", "evidence": "Automatic CIF audit and 2020 article comparison only; no human sign-off."},
                "source_note": "Phase assignment is kept separate from project batch identity; CCDC 1967053 additionally has an external metadata conflict.",
            }
    with YANG_REGISTER.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            label = row["model_label"]
            source_path = f"d1ma00330e2_suppl.zip!{row['source_member_path']}"
            is_model_i = row["model_class"] == "PRISTINE" and label.upper() == "I"
            composition = parse_composition(row["expanded_composition"])
            evidence = (
                "Yang et al., DOI 10.1039/D1MA00330E, pp. 3-4: 18 pristine periodic DFT models; model I has six formates per Zr6 node, all mu2-bridging. CIF atom-site composition, near-neutral listed charges, and Zr-O distance shell were independently audited locally. This is model-level support, not batch sign-off."
                if is_model_i else
                "Yang et al., DOI 10.1039/D1MA00330E, periodic DFT SI CIF. Model-specific terminal geometry is pending because local SI Table S1 is absent."
            )
            entries[source_path] = {
                "model_id": row["model_id"], "material": "MOF-808",
                "phase_id": row["model_id"], "source_phase_id": row["model_id"],
                "model_type": "PERIODIC_DFT", "source_url": "https://doi.org/10.1039/D1MA00330E",
                "source_doi": "10.1039/D1MA00330E", "source_accession": f"Yang2021 SI model {label}",
                "license": "UNKNOWN", "candidate_association": "NOT_ESTABLISHED",
                "data_block": row["data_block"], "guest_state": "none_reported",
                "guest_state_evidence": "The selected SI CIF is a periodic framework model with no separately assigned pore guest; bound aqua/hydroxo/formate/sulfate terminal ligands are part of the framework model.",
                "activation_assumption": "SOURCE_DFT_COORDINATES; no atom deletion or guest removal performed",
                "node_terminal_groups": row["author_supported_terminal_geometry"],
                "expected_unit_cell_composition": composition,
                "expected_formula": " ".join(f"{element}{count}" for element, count in composition.items()),
                "chemistry_connectivity_review": {"status": "PROVISIONAL_MODEL_CHEMISTRY" if is_model_i else "PENDING_CHEMICAL_REVIEW", "evidence": evidence},
                "expert_approval_pending": True, "batch_match_status": "PENDING_BATCH_MATCH",
                "source_note": "Published periodic DFT model only; not experimental single-crystal structure or a project material batch.",
            }
    payload = {
        "schema_version": "1.0",
        "purpose": "V9 source metadata derived from local source CIFs and the cited primary paper; no reviewer identity or batch-match approval is fabricated.",
        "models": entries,
    }
    LOGS.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT.resolve()), "model_entries": len(entries), "human_reviewers_assigned": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
