#!/usr/bin/env python3
"""Phase 14 P5 - transcribe and verify Ohshima 2026 SI force-field tables.

The values below were read from the SI PDF (page S14-S15, Tables S4-S7).
The script re-extracts the PDF text and checks that every transcribed number
appears in it, so a typo cannot pass silently.  It does not invent missing
bonded terms: those are still absent from the SI and are reported as gaps.

Outputs:
  05_载药计算/Phase14_Ohshima_CMC_GCMC/ohshima_SI_parameter_transcription.csv
  05_载药计算/Phase14_Ohshima_CMC_GCMC/ohshima_input_gap_audit.json
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "01_科研文献/Phase13_公开资料/Ohshima2026/Ohshima2026_SI_ao5c12120_si_001.pdf"
OUT = ROOT / "05_载药计算/Phase14_Ohshima_CMC_GCMC"

# molecule, table, page, label, atom_type, sigma_A, epsilon_over_k_K, charge_e
ROWS = [
    ("5-FU", "S4", "S14", "0", "C3b", 3.43085, 52.83806, 0.286469),
    ("5-FU", "S4", "S14", "1", "C2b", 3.43085, 52.83806, 0.084092),
    ("5-FU", "S4", "S14", "2", "N2b", 3.26069, 34.72215, -0.508860),
    ("5-FU", "S4", "S14", "3", "C1b", 3.43085, 52.83806, 0.669165),
    ("5-FU", "S4", "S14", "4", "N1b", 3.26069, 34.72215, -0.550596),
    ("5-FU", "S4", "S14", "5", "C4b", 3.43085, 52.83806, 0.508021),
    ("5-FU", "S4", "S14", "6", "Fb", 2.99698, 25.16098, -0.316145),
    ("5-FU", "S4", "S14", "7", "O2b", 3.11815, 30.19317, -0.522077),
    ("5-FU", "S4", "S14", "8", "H2b", 2.57113, 22.14166, 0.342842),
    ("5-FU", "S4", "S14", "9", "O1b", 3.11815, 30.19317, -0.524912),
    ("5-FU", "S4", "S14", "10", "H1b", 2.57113, 22.14166, 0.331081),
    ("5-FU", "S4", "S14", "11", "H4b", 2.57113, 22.14166, 0.200920),
    ("EtOH", "S6", "S15", "0", "CH3e", 3.6072, 120.150, 0.000000),
    ("EtOH", "S6", "S15", "1", "CH2e", 3.4612, 86.291, 0.255600),
    ("EtOH", "S6", "S15", "2", "Oe", 3.1496, 85.053, -0.697110),
    ("EtOH", "S6", "S15", "3", "He", 0.0000, 0.000, 0.441510),
    ("MeOH", "S7", "S15", "0", "Cm", 3.650, 110.450, 0.156400),
    ("MeOH", "S7", "S15", "1", "Om", 3.166, 97.775, -0.654400),
    ("MeOH", "S7", "S15", "2", "Hm", 0.000, 0.000, 0.499800),
    ("hexane", "S5", "S14", "0", "CH3n", 3.760, 108.000, 0.000000),
    ("hexane", "S5", "S14", "1", "CH2n", 3.960, 56.000, 0.000000),
    ("hexane", "S5", "S14", "2", "CH2n", 3.960, 56.000, 0.000000),
    ("hexane", "S5", "S14", "3", "CH2n", 3.960, 56.000, 0.000000),
    ("hexane", "S5", "S14", "4", "CH2n", 3.960, 56.000, 0.000000),
    ("hexane", "S5", "S14", "5", "CH3n", 3.760, 108.000, 0.000000),
]


def main() -> None:
    doc = pymupdf.open(str(PDF))
    text = "\n".join(p.get_text() for p in doc)
    norm = text.replace("\u2212", "-")

    missing = []
    for r in ROWS:
        for v in (r[5], r[6], r[7]):
            s = f"{v:g}"
            # accept both e.g. 52.83806 and 52.8381 formatting variants
            if s not in norm and f"{v:.5f}".rstrip("0").rstrip(".") not in norm:
                missing.append({"row": r[4], "value": s})

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "ohshima_SI_parameter_transcription.csv").open(
        "w", newline="", encoding="utf-8"
    ) as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "molecule",
                "SI_table",
                "SI_page",
                "label",
                "atom_type",
                "sigma_A",
                "epsilon_over_k_K",
                "charge_e",
            ]
        )
        for r in ROWS:
            w.writerow(r)

    sums = {}
    for mol in ("5-FU", "EtOH", "MeOH", "hexane"):
        q = sum(r[7] for r in ROWS if r[0] == mol)
        sums[mol] = round(q, 6)

    audit = {
        "source_pdf": str(PDF.relative_to(ROOT)).replace("\\", "/"),
        "pages": doc.page_count,
        "transcribed_rows": len(ROWS),
        "numbers_not_found_in_pdf_text": missing,
        "charge_sums_e": sums,
        "gaps": {
            "ZIF-8_structure": "not in SI; SI cites ref 74 for the fixed structure",
            "ZIF-8_charges": "Mulliken charges not in SI",
            "5-FU_coordinates": "not in SI",
            "5-FU_bonded_terms": "not in SI (UFF atom types given only)",
            "EtOH_bonded_terms": "not in SI; cites ref 5 (Guevara-Carrion 2021)",
            "MeOH_bonded_terms": "not in SI; cites ref 6",
            "RASPA_molecule_definitions": "not provided",
            "fugacity_table": "only Figure S5, no numeric table",
        },
        "conclusion": (
            "LJ parameters and charges are recoverable; coordinates, bonded terms and "
            "the ZIF-8 structure/charges are not.  A CMC-GCMC reproduction therefore "
            "remains BLOCKED_BY_MISSING_INPUT."
        ),
    }
    (OUT / "ohshima_input_gap_audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(audit, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
