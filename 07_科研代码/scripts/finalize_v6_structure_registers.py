#!/usr/bin/env python3
"""Build V6 pore-results CSV and append reviewed structure-status rows."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STRUCT = ROOT / "04_MOF_MCOF" / "结构文件"
PORE = ROOT / "04_MOF_MCOF" / "孔道分析"
RUN = PORE / "V6_MOF5_COD1516287_run01"


def _relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def main() -> int:
    result = json.loads((RUN / "zeopp_result.json").read_text(encoding="utf-8"))
    review = json.loads((RUN / "review_addendum.json").read_text(encoding="utf-8"))
    if not result["scientific_result_gate"]["eligible"] or review["review_status"] != "PASS_METADATA_CORRECTION_NO_GEOMETRY_OR_NUMERIC_DATA_CHANGED":
        raise SystemExit("MOF-5 result is not in reviewed scientific-PASS state")
    run_by_label = {row["label"]: row for row in result["runs"]}
    res = run_by_label["res"]["parsed"]
    channels = run_by_label["chan_probe_1p2"]["parsed"]["Channels"]
    area = run_by_label["sa_1p2_main"]["composition_normalized"]
    volume = run_by_label["vol_1p2_main"]["composition_normalized"]
    cif = ROOT / result["input"]["path"].replace("/", "\\")
    model = result["model"]
    source_sha = result["input"]["sha256"]
    area_m2_g = area["ASA_m2_g_from_expanded_cell_composition"]
    volume_cm3_g = volume["AV_cm3_g_from_expanded_cell_composition"]
    volume_fraction = volume["AV_volume_fraction_from_cell_volume"]

    pore_fields = [
        "record_id", "material", "model_id", "structure_role", "source_accession", "source_url", "local_file", "local_sha256",
        "space_group", "cell_a_A", "cell_volume_A3", "asu_site_rows", "partial_occupancy_rows", "disorder_groups",
        "pore_input_status", "probe_radius_A", "PLD_definition", "PLD_A", "LCD_A", "Di_largest_included_sphere_A",
        "Df_largest_free_sphere_A", "Dif_included_sphere_on_free_path_A", "accessible_surface_area_m2_g",
        "accessible_pore_volume_cm3_g", "accessible_volume_fraction", "channel_count", "channel_dimensionality",
        "area_samples_per_atom", "volume_samples_per_cell", "psd_samples_per_cell", "psd_file", "calculation_status", "blocker",
    ]
    blank = {field: "" for field in pore_fields}
    rows: list[dict[str, object]] = []

    def add(**values: object) -> None:
        row = dict(blank)
        row.update(values)
        rows.append(row)

    cod808 = STRUCT / "CIF" / "MOF-808_COD-4121463.cif"
    nature808 = STRUCT / "CIF" / "external_raw" / "MOF-808_CCDC-1871192_Nature-2019_original.cif"
    ehu = STRUCT / "新获原始文献结构" / "EHU-30_COD-7123330_original.cif"
    zif8 = STRUCT / "新获原始文献结构" / "ZIF-8_COD-7111973_original.cif"
    mof5 = STRUCT / "新获原始文献结构" / "MOF-5_COD-1516287_280K_original.cif"
    rows_from_ledger = {r["candidate_id"]: r for r in csv.DictReader((STRUCT / "V6_结构来源台账_2026-10-23.csv").open("r", encoding="utf-8-sig", newline=""))}
    for record_id, path, material, source, status, blocker in [
        ("COD-4121463", cod808, "MOF-808", "https://www.crystallography.net/cod/4121463.cif", "REJECT_PARTIAL_OCCUPANCY_AND_DISORDER", "19 of 25 asymmetric-unit site rows are partially occupied and disorder groups 1-2 remain unresolved; no metrics calculated."),
        ("CCDC-1871192", nature808, "MOF-808", rows_from_ledger["CCDC-1871192-NATURE-2019"]["official_asset_url"], "REJECT_PARTIAL_OCCUPANCY_AND_DISORDER", "Raw experimental CIF has 16 partially occupied site rows and disorder groups 1-8; retained unchanged, no metrics calculated."),
        ("COD-7123330", ehu, "EHU-30", "https://www.crystallography.net/cod/7123330.cif", "CONDITIONAL_CHEMISTRY_INCOMPLETE", "Source formula is short by two expected mu3-OH hydrogens per half-node; the exploratory geometry run is excluded from scientific metrics."),
        ("COD-7111973", zif8, "ZIF-8", "https://www.crystallography.net/cod/7111973.cif", "REJECT_PARTIAL_OCCUPANCY", "Three partially occupied asymmetric-unit rows (minimum occupancy 0.5); no ordered reconstruction or metrics."),
    ]:
        ledger_id = {"COD-4121463": "COD-4121463", "CCDC-1871192": "CCDC-1871192-NATURE-2019", "COD-7123330": "COD-7123330-EHU30", "COD-7111973": "COD-7111973-ZIF8"}[record_id]
        source_record = rows_from_ledger[ledger_id]
        add(record_id=record_id, material=material, model_id=record_id, structure_role="source-deposited model; not a project batch certification",
            source_accession=record_id, source_url=source, local_file=_relative(path) if path.exists() else "",
            local_sha256=source_record["sha256"], pore_input_status=status, calculation_status=status, blocker=blocker)

    for record_id, accession in (("CCDC-1967053", "1967053"), ("CCDC-1967054", "1967054"), ("CCDC-1967055", "1967055")):
        source_record = rows_from_ledger[record_id]
        add(record_id=record_id, material="γ-CD-K MOF", model_id="", structure_role="unresolved deposited phase; CIF required",
            source_accession=accession, source_url=source_record["official_asset_url"], local_file="", local_sha256="",
            pore_input_status="BLOCKED_NO_CIF_OR_PHASE_MAPPING", calculation_status="NOT_CALCULATED",
            blocker="CCDC structure access returned a General Enquiry response; accession-to-phase, SQUEEZE/guest state and crystallographic model remain unverified.")

    add(record_id="SBA-15-LOT-SPECIFIC", material="SBA-15", model_id="", structure_role="batch-specific non-MOF comparison; periodic CIF not applicable",
        source_accession="not applicable", source_url="https://doi.org/10.1002/mabi.202500530", pore_input_status="BATCH_CHARACTERIZATION_REQUIRED",
        calculation_status="NOT_CALCULATED", blocker="Require this project batch's gas-adsorption and pore-size data; do not substitute a periodic CIF or literature batch.")
    add(record_id="MIL-101-Fe-ROUTE", material="MIL-101(Fe)", model_id="", structure_role="conditional future route; no selected phase/model",
        source_accession="RSC paper DOI 10.1039/D1MH01663F; CCDC 2088533-2088537", source_url="https://pubs.rsc.org/en/content/articlelanding/2021/mh/d1mh01663f",
        pore_input_status="BLOCKED_NO_SELECTED_LOCAL_CIF", calculation_status="NOT_CALCULATED",
        blocker="Several related deposited structures exist; no phase, solvent, Fe-node capping or project material batch has been selected or verified.")

    add(record_id="COD-1516287-MOF5-280K", material="MOF-5 Zn4O(BDC)3", model_id=model["model_id"], structure_role="independent method validation only; not TOP3",
        source_accession="COD 1516287; 280 K", source_url=model["source_url"], local_file=_relative(mof5), local_sha256=source_sha,
        space_group=result["input"]["unit_cell"]["space_group_hm"], cell_a_A=result["input"]["unit_cell"]["a_A"],
        cell_volume_A3=result["normalization"]["unit_cell_volume_A3"], asu_site_rows=result["input"]["asymmetric_unit"]["site_rows"],
        partial_occupancy_rows=result["input"]["asymmetric_unit"]["partial_occupancy_rows"], disorder_groups="none",
        pore_input_status="PASS_CHEMISTRY_AND_OCCUPANCY_FOR_SOURCE_MODEL",
        probe_radius_A=result["analysis_settings"]["baseline_probe_and_channel_radius_A"],
        PLD_definition="Zeo++ Df (largest free sphere; project geometric bottleneck alias)", PLD_A=res["Df_largest_free_sphere_A"],
        LCD_A=res["Di_largest_included_sphere_A"], Di_largest_included_sphere_A=res["Di_largest_included_sphere_A"],
        Df_largest_free_sphere_A=res["Df_largest_free_sphere_A"], Dif_included_sphere_on_free_path_A=res["Dif_included_sphere_on_free_path_A"],
        accessible_surface_area_m2_g=area_m2_g, accessible_pore_volume_cm3_g=volume_cm3_g, accessible_volume_fraction=volume_fraction,
        channel_count=len(channels["Dimensionalities"]),
        channel_dimensionality=channels["Dimensionalities"][0],
        area_samples_per_atom=result["analysis_settings"]["accessible_surface_samples_per_atom"],
        volume_samples_per_cell=result["analysis_settings"]["accessible_volume_samples_per_cell"],
        psd_samples_per_cell=result["analysis_settings"]["psd_samples_per_cell"],
        psd_file=_relative(RUN / "MOF5_280K_psd_1p2.psd_histo"),
        calculation_status=result["status"],
        blocker="A real source-deposited open framework calculation, not a project candidate or activated sample. No UPA transport, adsorption, loading, aqueous stability, Zn-leaching or safety conclusion.")

    pore_csv = PORE / "第六阶段真实晶体孔隙计算结果.csv"
    with pore_csv.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=pore_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    status_path = STRUCT / "结构获取与计算就绪状态.csv"
    with status_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        status_fields = list(reader.fieldnames or [])
        status_rows = list(reader)
    existing = {row["record_id"] for row in status_rows}
    state_additions = [
        {"record_id": "COD-7123330-EHU30", "material": "EHU-30", "structure_role": "Independent geometry-only diagnostic; not TOP3", "source_accession": "COD 7123330; CCDC 1894173", "source_url": "https://www.crystallography.net/cod/7123330.cif", "local_file": _relative(ehu), "local_bytes": ehu.stat().st_size, "local_sha256": rows_from_ledger["COD-7123330-EHU30"]["sha256"], "model_identity": "COD-7123330_EHU30_SOURCE_AS_DEPOSITED", "structure_status": "COD_RAW_CIF_HASH_VERIFIED; GEMMI_PARSE_PASS", "disorder_status": "No partial occupancy/disorder; reported formula C24H12O16Zr3 omits two expected mu3-OH H coordinates from source-published node formula.", "pore_input_status": "CONDITIONAL_CHEMISTRY_INCOMPLETE", "calculation_status": "CONDITIONAL_GEOMETRY_RUN_ONLY; SCIENTIFIC METRICS WITHHELD", "blocker": "CIF hydrogen count is incomplete against the source-published Zr6O4(OH)4(BDC)6 node; all area/volume/pore metrics are ineligible.", "as_of": "2026-10-23"},
        {"record_id": "COD-1516287-MOF5-280K", "material": "MOF-5 Zn4O(BDC)3", "structure_role": "Independent real open-framework method validation; not TOP3", "source_accession": "COD 1516287; 280 K", "source_url": model["source_url"], "local_file": _relative(mof5), "local_bytes": mof5.stat().st_size, "local_sha256": source_sha, "model_identity": model["model_id"], "structure_status": "COD_RAW_CIF_HASH_VERIFIED; GEMMI_0.7.5_AUDIT_PASS; CHEMISTRY_CONNECTIVITY_REVIEW_PASS", "disorder_status": "7 ASU sites, all occupancy 1; no disorder; expanded C192H96O104Zn32 equals 8 formula units; reported Zn-O/carboxylate geometry supports Zn4O-BDC connectivity.", "pore_input_status": "PASS_FOR_INDEPENDENT_METHOD_VALIDATION", "probe_radius_A": "1.2", "PLD_definition": "Zeo++ Df largest free sphere", "PLD_A": res["Df_largest_free_sphere_A"], "LCD_A": res["Di_largest_included_sphere_A"], "Di_largest_included_sphere_A": res["Di_largest_included_sphere_A"], "Df_largest_free_sphere_A": res["Df_largest_free_sphere_A"], "Dif_included_sphere_on_free_path_A": res["Dif_included_sphere_on_free_path_A"], "accessible_volume_pct": 100 * volume_fraction, "channel_dimensionality": channels["Dimensionalities"][0], "calculation_status": "PASS_REAL_OPEN_FRAMEWORK_MODEL_METHOD_VALIDATION", "blocker": "Method validation only, not TOP3, project sample, activated-state, UPA transport, adsorption, loading or safety evidence.", "as_of": "2026-10-23"},
        {"record_id": "COD-7111973-ZIF8", "material": "ZIF-8", "structure_role": "Screened structure; rejected", "source_accession": "COD 7111973", "source_url": "https://www.crystallography.net/cod/7111973.cif", "local_file": _relative(zif8), "local_bytes": zif8.stat().st_size, "local_sha256": rows_from_ledger["COD-7111973-ZIF8"]["sha256"], "model_identity": "COD-7111973_ZIF8_SOURCE_AS_DEPOSITED", "structure_status": "COD_RAW_CIF_HASH_VERIFIED; GEMMI_PARSE_PASS", "disorder_status": "9 ASU rows; three partial-occupancy rows, minimum 0.5; unresolved disorder model.", "pore_input_status": "REJECT_PARTIAL_OCCUPANCY", "calculation_status": "NOT_CALCULATED", "blocker": "No occupancy repair or unique ordered reconstruction was made.", "as_of": "2026-10-23"},
    ]
    status_rows.extend(row for row in state_additions if row["record_id"] not in existing)
    with status_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=status_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(status_rows)
    print(json.dumps({"pore_result_csv": _relative(pore_csv), "pore_result_rows": len(rows), "status_csv": _relative(status_path), "status_rows": len(status_rows), "mof5": {"PLD_Df_A": res["Df_largest_free_sphere_A"], "LCD_Di_A": res["Di_largest_included_sphere_A"], "ASA_m2_g": area_m2_g, "AV_cm3_g": volume_cm3_g, "AV_fraction": volume_fraction}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
