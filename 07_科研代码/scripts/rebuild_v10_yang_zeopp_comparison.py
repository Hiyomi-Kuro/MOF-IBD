#!/usr/bin/env python3
"""Rebuild the V10 low-sampling comparison/PSD CSVs from immutable raw JSON.

This postprocessor is safe after a batch process reaches its output aggregation
stage and does not execute Zeo++ or modify any per-model raw run directory.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.yang_v10 import MODELS

AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
RUN_ROOT = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP原始运行"
RESULT_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP孔隙比较.csv"
PSD_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_PSD_1p2原始分布.csv"
LOG_JSON = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_batch_execution.json"
COMMANDS_CSV = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_commands_and_exit_codes.csv"


def parsed(result: dict, label: str) -> dict:
    return next(run["parsed"] for run in result["runs"] if run["label"] == label)


def main() -> int:
    ledger = json.loads(LOG_JSON.read_text(encoding="utf-8"))
    by_model = {x["model"]: x for x in ledger["models"]}
    if set(by_model) != set(MODELS):
        raise SystemExit(f"batch ledger model set incomplete: {sorted(set(MODELS) - set(by_model))}")

    rows: list[dict] = []
    psd_rows: list[dict] = []
    for model in MODELS:
        audit = json.loads((AUDIT_DIR / f"Model_{model}_audit.json").read_text(encoding="utf-8"))
        run_record = by_model[model]
        base = {
            "model": model, "model_group": "PRISTINE", "eligibility": audit["status"],
            "calculation_status": run_record["status"],
            "block_or_failure_reason": ";".join(map(str, run_record.get("reason", []))) or run_record.get("error_tail", ""),
            "source_cif_sha256": audit["source"]["sha256"],
            "derived_cif_sha256": audit["source"]["derived_sha256"],
            "guest_state": "PORE_WATER_RETAINED_AS_REPORTED" if audit["node_chemistry"]["unbound_H2O_guest_count_diagnostic"] else "NO_PORE_GUEST_REPORTED",
            "pore_water_count_per_periodic_cell": audit["node_chemistry"]["unbound_H2O_guest_count_diagnostic"],
            "cif_mass_composition": json.dumps(audit["composition"]["actual_atom_counts"], ensure_ascii=True, sort_keys=True),
            "literature_node_endpoints": json.dumps(audit["table_s1_visual_transcription"]["row"], ensure_ascii=True, sort_keys=True),
            "node_endpoints_printed": json.dumps(audit["table_s1_visual_transcription"]["row"], ensure_ascii=True, sort_keys=True),
            "expected_periodic_cell_formates_from_Table_S1": json.dumps(
                audit["node_chemistry"]["expected_periodic_cell_formate_counts_from_Table_S1"],
                ensure_ascii=True, sort_keys=True),
            "Zr_O_neighbor_counts_lt_2p5A": json.dumps(audit["node_chemistry"]["Zr_O_neighbors_lt_2p50A_per_Zr"], sort_keys=True),
            "source_cif_path": audit["source"]["path"], "derived_cif_path": audit["source"]["derived_path"],
            "command_log_directory": str((RUN_ROOT / f"YANG2021_MODEL_{model}").resolve()),
        }
        if run_record["status"] != "PASS":
            rows.append(base)
            continue

        raw_path = RUN_ROOT / f"YANG2021_MODEL_{model}" / "zeopp_result.json"
        if not raw_path.is_file():
            raise SystemExit(f"PASS ledger row lacks raw result: {model}")
        result = json.loads(raw_path.read_text(encoding="utf-8"))
        res = parsed(result, "res")
        sa = parsed(result, "sa_1p2_main")
        vol = parsed(result, "vol_1p2_main")
        chan = parsed(result, "chan_probe_1p2").get("Channels", {})
        sensitivity = {}
        for probe, sa_label, vol_label, chan_label in [
            ("1.0", "sa_1p0_sensitivity", "vol_1p0_sensitivity", "chan_probe_1p0"),
            ("1.2", "sa_1p2_main", "vol_1p2_main", "chan_probe_1p2"),
            ("1.5", "sa_1p5_sensitivity", "vol_1p5_sensitivity", "chan_probe_1p5"),
        ]:
            s1, v1 = parsed(result, sa_label), parsed(result, vol_label)
            c1 = parsed(result, chan_label).get("Channels", {})
            sensitivity[probe] = {
                "ASA_m2_g": s1.get("ASA_m^2/g"), "AV_cm3_g": v1.get("AV_cm^3/g"),
                "volume_fraction": v1.get("AV_Volume_fraction"),
                "dimensionality": c1.get("Dimensionalities", []),
            }

        psd = parsed(result, "psd_1p2_main").get("psd", {})
        bins, counts = psd.get("bins", []), psd.get("counts", [])
        cumulatives, derivatives = psd.get("cumulatives", []), psd.get("derivatives", [])
        for index, value in enumerate(bins):
            psd_rows.append({
                "model": model, "probe_radius_A": 1.2, "psd_bin_A": value,
                "count": counts[index] if index < len(counts) else "",
                "cumulative": cumulatives[index] if index < len(cumulatives) else "",
                "derivative": derivatives[index] if index < len(derivatives) else "",
                "sampling_points_per_cell": result.get("analysis_settings", {}).get("psd_samples_per_cell", ""),
            })
        raw_hashes = {x["output"]: x["output_sha256"] for x in result["runs"] if x.get("output")}
        norm = result.get("normalization", {})
        base.update({
            "calculation_status": result.get("result_classification", run_record["status"]),
            "Di_A": res.get("Di_largest_included_sphere_A"),
            "Df_A": res.get("Df_largest_free_sphere_A"),
            "Dif_A": res.get("Dif_included_sphere_on_free_path_A"),
            "ASA_A2_per_cell": sa.get("ASA_A^2"), "ASA_m2_g": sa.get("ASA_m^2/g"),
            "AV_A3_per_cell": vol.get("AV_A^3"), "AV_cm3_g": vol.get("AV_cm^3/g"),
            "accessible_volume_fraction": vol.get("AV_Volume_fraction"),
            "channel_dimensionality_probe1p2": json.dumps(chan.get("Dimensionalities", [])),
            "channel_profile_probe1p2": json.dumps(chan, ensure_ascii=True),
            "density_g_cm3": norm.get("density_g_cm3_from_expanded_cell_composition"),
            "unit_cell_volume_A3": norm.get("unit_cell_volume_A3"),
            "area_samples_per_atom": result.get("analysis_settings", {}).get("accessible_surface_samples_per_atom"),
            "volume_samples_per_cell": result.get("analysis_settings", {}).get("accessible_volume_samples_per_cell"),
            "psd_samples_per_cell": result.get("analysis_settings", {}).get("psd_samples_per_cell"),
            "sensitivity_1p0_1p2_1p5": json.dumps(sensitivity, ensure_ascii=True, sort_keys=True),
            "psd_raw_file": str((RUN_ROOT / f"YANG2021_MODEL_{model}" / f"YANG2021_MODEL_{model}_psd_1p2.psd_histo").resolve()),
            "raw_zeopp_output_sha256": json.dumps(raw_hashes, ensure_ascii=True, sort_keys=True),
            "binary_sha256": result.get("software", {}).get("binary_sha256"),
            "zeopp_commit": result.get("software", {}).get("source_commit"),
            "sampler_seed": result.get("software", {}).get("sampler_seed"),
            "metric_sensitivity_is_confidence_interval": "NO",
        })
        rows.append(base)

    columns = list(dict.fromkeys(key for row in rows for key in row))
    with RESULT_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    with PSD_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        columns = ["model", "probe_radius_A", "psd_bin_A", "count", "cumulative", "derivative", "sampling_points_per_cell"]
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(psd_rows)

    with COMMANDS_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        columns = ["model", "status", "exit_code", "start", "end", "outdir", "cif_input_sha256",
                   "model_record_sha256", "binary_sha256", "zeopp_result_sha256", "argv"]
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for entry in ledger["models"]:
            writer.writerow({key: json.dumps(entry.get(key), ensure_ascii=False) if key == "argv" else entry.get(key, "")
                             for key in columns})

    passed = [row["model"] for row in rows if str(row["calculation_status"]).startswith("PASS")]
    passed_set = set(passed)
    print(json.dumps({"models_with_porosity_values": passed,
                      "blocked_or_failed": [row["model"] for row in rows if row["model"] not in passed_set],
                      "comparison_csv": str(RESULT_CSV.resolve()), "psd_csv_rows": len(psd_rows)},
                     ensure_ascii=False, indent=2))
    return 0 if len(passed) == len([x for x in ledger["models"] if x["status"] == "PASS"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
