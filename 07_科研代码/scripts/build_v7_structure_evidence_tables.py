#!/usr/bin/env python3
"""Rebuild V7 model-source and candidate-pore evidence CSVs from local CIFs."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.structure_import import _parse_cif  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


LOCAL = [
    {
        "model_id": "COD-4121463_MOF808",
        "material": "MOF-808",
        "path": "04_MOF_MCOF/结构文件/CIF/MOF-808_COD-4121463.cif",
        "model_type": "EXPERIMENTAL_DEPOSITED_COD",
        "phase": "COD 4121463; Fd-3m; deposited crystal model",
        "treatment": "Original deposited CIF; occupancy/guest not repaired",
        "node": "Zr6/BTC; local terminal-group assignment unresolved",
        "gate": "REJECT_UNRESOLVED_DISORDER",
        "candidate_match": "NOT_ESTABLISHED_FOR_PROJECT_BATCH",
        "source": "https://doi.org/10.1021/ja500330a; COD 4121463",
        "license": "COD public domain statement retained in CIF",
    },
    {
        "model_id": "CCDC-1871192_MOF808_NATURE2019",
        "material": "MOF-808",
        "path": "04_MOF_MCOF/结构文件/CIF/external_raw/MOF-808_CCDC-1871192_Nature-2019_original.cif",
        "model_type": "EXPERIMENTAL_DEPOSITED_CCDC",
        "phase": "CCDC 1871192; Fd-3m; deposited crystal model",
        "treatment": "Original publisher CIF; 16 partial occupancy rows and disorder groups 1-8",
        "node": "Zr6/BTC; terminal groups not resolved in the deposited disordered model",
        "gate": "REJECT_UNRESOLVED_DISORDER",
        "candidate_match": "NOT_ESTABLISHED_FOR_PROJECT_BATCH",
        "source": "https://doi.org/10.1038/s41557-018-0171-z; CCDC 1871192",
        "license": "Publisher attachment terms; retain source attribution",
    },
    {
        "model_id": "COD-1516287_MOF5_280K_REFERENCE",
        "material": "MOF-5 (independent software/model reference; not a project candidate)",
        "path": "04_MOF_MCOF/结构文件/新获原始文献结构/MOF-5_COD-1516287_280K_original.cif",
        "model_type": "EXPERIMENTAL_DEPOSITED_COD",
        "phase": "COD 1516287; cubic Fm-3m; 280 K",
        "treatment": "As-deposited, fully occupied, guest-free CIF model",
        "node": "Zn4O-BDC, independently reviewed against deposited geom_bond table",
        "gate": "PASS_MODEL_CHEMISTRY_REVIEW_FOR_METHOD_REFERENCE_ONLY",
        "candidate_match": "NOT_A_PROJECT_CANDIDATE",
        "source": "https://doi.org/10.1021/jp103212z; COD 1516287",
        "license": "COD public domain statement retained in CIF",
    },
    {
        "model_id": "COD-7123330_EHU30_REFERENCE",
        "material": "EHU-30 (separate UiO-66 polymorph; not a TOP3 candidate)",
        "path": "04_MOF_MCOF/结构文件/新获原始文献结构/EHU-30_COD-7123330_original.cif",
        "model_type": "EXPERIMENTAL_DEPOSITED_COD",
        "phase": "COD 7123330 / CCDC 1894173; P63/mmc",
        "treatment": "As-deposited; reported unit-cell formula lacks two expected mu3-OH H coordinates",
        "node": "Zr6 oxo/hydroxo-BDC; incomplete hydrogen coordinates",
        "gate": "BLOCKED_MISSING_NODE_HYDROGEN",
        "candidate_match": "NOT_A_PROJECT_CANDIDATE",
        "source": "https://doi.org/10.1039/C9CC00802K; COD 7123330",
        "license": "COD public domain statement retained in CIF",
    },
    {
        "model_id": "COD-7111973_ZIF8_REFERENCE",
        "material": "ZIF-8 (screened model; rejected)",
        "path": "04_MOF_MCOF/结构文件/新获原始文献结构/ZIF-8_COD-7111973_original.cif",
        "model_type": "EXPERIMENTAL_DEPOSITED_COD",
        "phase": "COD 7111973; I-43m",
        "treatment": "As-deposited; three partial occupancy rows retained",
        "node": "Zn2+/2-methylimidazolate; ordered connectivity not accepted for this file",
        "gate": "REJECT_UNRESOLVED_DISORDER",
        "candidate_match": "NOT_A_PROJECT_CANDIDATE",
        "source": "https://doi.org/10.1039/C3CC47495J; COD 7111973",
        "license": "COD public domain statement retained in CIF",
    },
]


def source_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for model in LOCAL:
        path = ROOT / model["path"]
        if not path.is_file():
            raise FileNotFoundError(path)
        parsed = _parse_cif(path.read_bytes(), {})
        row = {key: model[key] for key in ("model_id", "material", "path", "model_type", "phase", "treatment", "node", "gate", "candidate_match", "source", "license")}
        row.update({
            "source_sha256": sha256(path),
            "reported_formula": parsed["formula_sum"],
            "space_group": parsed["space_group"],
            "cell_A": ";".join(str(parsed[f"cell_{axis}_A"]) for axis in "abc"),
            "partial_occupancy_site_count": str(len(parsed["partial_occupancy_sites"])),
            "disorder_group_site_count": str(len(parsed["disorder_group_sites"])),
            "cif_parse_status": parsed["parse_status"],
            "automated_structure_gate": parsed["structure_gate_status"],
            "guest_or_terminal_group_review": model["node"],
        })
        rows.append(row)

    for accession in ("1967053", "1967054", "1967055"):
        rows.append({
            "model_id": f"CCDC-{accession}_GCDK", "material": "γ-CD-K MOF",
            "path": "NOT_DOWNLOADED", "model_type": "EXPERIMENTAL_DEPOSITED_CCDC",
            "phase": "Unverified per accession; map against paper/CCDC entry after download",
            "treatment": "Original CIF required; solvent/SQUEEZE state unverified",
            "node": "K+/γ-cyclodextrin; exact deposited model not inspected",
            "gate": "BLOCKED_NO_CIF", "candidate_match": "NOT_ESTABLISHED_FOR_PROJECT_BATCH",
            "source": f"https://www.ccdc.cam.ac.uk/structures/; CCDC {accession}; DOI 10.3390/cryst10010037",
            "license": "Verify terms on CCDC entry/download",
            "source_sha256": "", "reported_formula": "", "space_group": "", "cell_A": "",
            "partial_occupancy_site_count": "", "disorder_group_site_count": "",
            "cif_parse_status": "NOT_AVAILABLE", "automated_structure_gate": "BLOCKED_NO_CIF",
            "guest_or_terminal_group_review": "Awaiting original CIF",
        })

    rows.extend([
        {
            "model_id": "YANG2021_MOF808_PRISTINE_PERIODIC_MODEL_SET",
            "material": "MOF-808 pristine theoretical periodic model set (18 models reported by article)",
            "path": "NOT_DOWNLOADED", "model_type": "PERIODIC_DFT",
            "phase": "Model-by-model phase/coordination identity unverified",
            "treatment": "RSC SI ZIP/PDF not locally retrieved; no extraction or CIF hash",
            "node": "OH/H2O/formate/other terminal groups must be inspected per model",
            "gate": "BLOCKED_NO_ASSET", "candidate_match": "NOT_ESTABLISHED_FOR_PROJECT_BATCH",
            "source": "https://doi.org/10.1039/D1MA00330E", "license": "CC BY-NC 3.0; see article",
            "source_sha256": "", "reported_formula": "", "space_group": "", "cell_A": "",
            "partial_occupancy_site_count": "", "disorder_group_site_count": "",
            "cif_parse_status": "NOT_AVAILABLE", "automated_structure_gate": "BLOCKED_NO_ASSET",
            "guest_or_terminal_group_review": "Inspect every downloaded periodic model; do not infer from article model count",
        },
        {
            "model_id": "YANG2021_MOF808_SULFATED_PERIODIC_MODEL_SET",
            "material": "Sulfated MOF-808 theoretical model set (9 models reported; not pristine target)",
            "path": "NOT_DOWNLOADED", "model_type": "PERIODIC_DFT",
            "phase": "Sulfated model; not interchangeable with pristine MOF-808",
            "treatment": "RSC SI ZIP/PDF not locally retrieved",
            "node": "Sulfate coordination/charge identity requires per-model verification",
            "gate": "REJECT_TARGET_IDENTITY_PENDING_SOURCE_REVIEW", "candidate_match": "NOT_A_PRISTINE_TARGET_MODEL",
            "source": "https://doi.org/10.1039/D1MA00330E", "license": "CC BY-NC 3.0; see article",
            "source_sha256": "", "reported_formula": "", "space_group": "", "cell_A": "",
            "partial_occupancy_site_count": "", "disorder_group_site_count": "",
            "cif_parse_status": "NOT_AVAILABLE", "automated_structure_gate": "BLOCKED_NO_ASSET",
            "guest_or_terminal_group_review": "Do not substitute for pristine framework",
        },
    ])

    index_path = ROOT / "04_MOF_MCOF" / "结构文件" / "V7_CoRE_index_search.csv"
    with index_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for item in csv.DictReader(handle):
            if item["row_type"] != "INDEX_NAME_MATCH":
                continue
            is_mil53 = "MIL-53" in item["index_record_id"].upper()
            variant = "ASR" if "ASR" in item["release"] else "FSR"
            rows.append({
                "model_id": f"CoRE-{item['release']}-{item['index_record_id']}",
                "material": "MIL-53(Al) name match" if is_mil53 else "UiO-66(Ce/Zr) name match",
                "path": "INDEX_ONLY_NO_CIF_DOWNLOADED", "model_type": f"CORE_{variant}",
                "phase": "Unverified from filename-only public index",
                "treatment": "ASR: all solvent removed; FSR: free solvent removed; no structure file retrieved",
                "node": f"All_Metals={item['all_metals']}; full formula/linker/terminal groups absent from this index schema",
                "gate": item["selection_status"],
                "candidate_match": "IDENTITY_MISMATCH_TO_PROJECT_CANDIDATE",
                "source": f"{item['source_doi']} record {item['index_record_id']}; index hash {item['index_sha256']}",
                "license": item["license"], "source_sha256": "",
                "reported_formula": "NOT_IN_INDEX_SCHEMA", "space_group": "", "cell_A": "",
                "partial_occupancy_site_count": "", "disorder_group_site_count": "",
                "cif_parse_status": "NOT_AVAILABLE", "automated_structure_gate": "BLOCKED_NO_CIF",
                "guest_or_terminal_group_review": "Not inspectable without source CIF and publication cross-check",
            })
    return rows


def pore_rows() -> list[dict[str, str]]:
    entries = [
        ("CCDC-1967053_GCDK", "γ-CD-K", "BLOCKED_NO_CIF", "CCDC 1967053 original CIF and phase/solvent/SQUEEZE mapping pending"),
        ("CCDC-1967054_GCDK", "γ-CD-K", "BLOCKED_NO_CIF", "CCDC 1967054 original CIF and phase/solvent/SQUEEZE mapping pending"),
        ("CCDC-1967055_GCDK", "γ-CD-K", "BLOCKED_NO_CIF", "CCDC 1967055 original CIF and phase/solvent/SQUEEZE mapping pending"),
        ("COD-4121463_MOF808", "MOF-808", "REJECT_UNRESOLVED_DISORDER", "19 partially occupied sites and disorder groups; no ordered chemistry-validated model"),
        ("CCDC-1871192_MOF808", "MOF-808", "REJECT_UNRESOLVED_DISORDER", "16 partially occupied sites and disorder groups 1-8; no repaired model"),
        ("YANG2021_MOF808_PRISTINE_PERIODIC_MODEL_SET", "MOF-808 pristine DFT alternatives", "BLOCKED_NO_ASSET", "Official RSC SI listed; local files not obtained; per-model termini not verified"),
        ("COD-7123330_EHU30_REFERENCE", "EHU-30 separate model", "BLOCKED_MISSING_NODE_HYDROGEN", "Two expected mu3-OH H coordinates absent; not a TOP3 candidate"),
        ("COD-7111973_ZIF8_REFERENCE", "ZIF-8", "REJECT_UNRESOLVED_DISORDER", "Partial occupancy retained; no ordered model; not a selected candidate"),
        ("MIL101_FE_FUTURE", "MIL-101(Fe) possible future alternative", "BLOCKED_NO_CIF", "No unique phase/terminal groups/source CIF selected; do not promote on calculability"),
        ("UIO66_NH2_FUTURE", "UiO-66-NH2", "BLOCKED_NO_CIF", "No target-phase CIF; Ce/Zr CoRE name hit is not UiO-66-NH2"),
    ]
    return [{
        "model_id": model_id, "material_or_role": material, "scientific_status": status,
        "Di_LCD_A": "", "Df_PLD_A": "", "Dif_A": "", "channel_dimensionality": "",
        "ASA_m2_g": "", "AV_cm3_g": "", "probe_radius_A": "", "atom_radius_set": "",
        "sampling_seed": "", "sampling_counts": "", "model_sha256": "", "zeopp_binary_sha256": "",
        "raw_zeopp_run": "", "blocker": blocker,
        "interpretation": "No numeric value was generated; blank is not zero.",
    } for model_id, material, status, blocker in entries]


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    source = source_rows()
    pore = pore_rows()
    write_csv(ROOT / "04_MOF_MCOF" / "结构文件" / "V7_计算模型来源与候选关联.csv", source)
    write_csv(ROOT / "04_MOF_MCOF" / "孔道分析" / "V7_真实候选或相关备选孔隙结果.csv", pore)
    print(json.dumps({"source_model_rows": len(source), "pore_status_rows": len(pore)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
