#!/usr/bin/env python3
"""Rebuild the high-sampling comparison and PSD table from retained raw JSON."""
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
RUN_ROOT = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP高采样原始运行"
RESULT_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP高采样主比较.csv"
PSD_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_PSD_1p2高采样原始分布.csv"
LOG_JSON = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_high_batch_execution.json"
COMMANDS_CSV = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_high_commands_and_exit_codes.csv"


def parsed(result: dict, label: str) -> dict:
    return next(run["parsed"] for run in result["runs"] if run["label"] == label)


def main() -> int:
    ledger = json.loads(LOG_JSON.read_text(encoding="utf-8"))
    by_model = {item["model"]: item for item in ledger["models"]}
    if set(by_model) != set(MODELS):
        raise SystemExit("high-sampling ledger is missing model rows")

    rows: list[dict] = []
    psd_rows: list[dict] = []
    for model in MODELS:
        audit = json.loads((AUDIT_DIR / f"Model_{model}_audit.json").read_text(encoding="utf-8"))
        record = by_model[model]
        row = {
            "model": model, "model_group": "PRISTINE", "eligibility": audit["status"],
            "calculation_status": record["status"],
            "block_or_failure_reason": ";".join(map(str, record.get("reason", []))) or record.get("error_tail", ""),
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
        if record["status"] != "PASS":
            rows.append(row)
            continue
        result_path = RUN_ROOT / f"YANG2021_MODEL_{model}" / "zeopp_result.json"
        if not result_path.is_file():
            raise SystemExit(f"high-sampling PASS row lacks raw Zeo++ JSON: {model}")
        result = json.loads(result_path.read_text(encoding="utf-8"))
        res, sa, vol = parsed(result, "res"), parsed(result, "sa_1p2_main"), parsed(result, "vol_1p2_main")
        channel = parsed(result, "chan_probe_1p2").get("Channels", {})
        sensitivity = {}
        for probe, sa_label, vol_label, chan_label in [
            ("1.0", "sa_1p0_sensitivity", "vol_1p0_sensitivity", "chan_probe_1p0"),
            ("1.2", "sa_1p2_main", "vol_1p2_main", "chan_probe_1p2"),
            ("1.5", "sa_1p5_sensitivity", "vol_1p5_sensitivity", "chan_probe_1p5"),
        ]:
            sa_probe, vol_probe = parsed(result, sa_label), parsed(result, vol_label)
            ch = parsed(result, chan_label).get("Channels", {})
            sensitivity[probe] = {
                "ASA_m2_g": sa_probe.get("ASA_m^2/g"), "AV_cm3_g": vol_probe.get("AV_cm^3/g"),
                "volume_fraction": vol_probe.get("AV_Volume_fraction"),
                "dimensionality": ch.get("Dimensionalities", []),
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
        raw_hashes = {run["output"]: run["output_sha256"] for run in result["runs"] if run.get("output")}
        normalization = result.get("normalization", {})
        row.update({
            "calculation_status": result.get("result_classification", record["status"]),
            "Di_A": res.get("Di_largest_included_sphere_A"), "Df_A": res.get("Df_largest_free_sphere_A"),
            "Dif_A": res.get("Dif_included_sphere_on_free_path_A"),
            "ASA_A2_per_cell": sa.get("ASA_A^2"), "ASA_m2_g": sa.get("ASA_m^2/g"),
            "AV_A3_per_cell": vol.get("AV_A^3"), "AV_cm3_g": vol.get("AV_cm^3/g"),
            "accessible_volume_fraction": vol.get("AV_Volume_fraction"),
            "channel_dimensionality_probe1p2": json.dumps(channel.get("Dimensionalities", [])),
            "channel_profile_probe1p2": json.dumps(channel, ensure_ascii=True),
            "density_g_cm3": normalization.get("density_g_cm3_from_expanded_cell_composition"),
            "unit_cell_volume_A3": normalization.get("unit_cell_volume_A3"),
            "area_samples_per_atom": result.get("analysis_settings", {}).get("accessible_surface_samples_per_atom"),
            "volume_samples_per_cell": result.get("analysis_settings", {}).get("accessible_volume_samples_per_cell"),
            "psd_samples_per_cell": result.get("analysis_settings", {}).get("psd_samples_per_cell"),
            "sensitivity_area_samples_per_atom": result.get("analysis_settings", {}).get("sensitivity_area_samples_per_atom"),
            "sensitivity_volume_samples_per_cell": result.get("analysis_settings", {}).get("sensitivity_volume_samples_per_cell"),
            "sensitivity_1p0_1p2_1p5": json.dumps(sensitivity, ensure_ascii=True, sort_keys=True),
            "psd_raw_file": str((RUN_ROOT / f"YANG2021_MODEL_{model}" / f"YANG2021_MODEL_{model}_psd_1p2.psd_histo").resolve()),
            "raw_zeopp_output_sha256": json.dumps(raw_hashes, ensure_ascii=True, sort_keys=True),
            "binary_sha256": result.get("software", {}).get("binary_sha256"),
            "zeopp_commit": result.get("software", {}).get("source_commit"),
            "sampler_seed": result.get("software", {}).get("sampler_seed"),
            "metric_sensitivity_is_confidence_interval": "NO",
        })
        rows.append(row)

    fields = list(dict.fromkeys(key for row in rows for key in row))
    with RESULT_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    with PSD_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["model", "probe_radius_A", "psd_bin_A", "count", "cumulative", "derivative", "sampling_points_per_cell"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(psd_rows)
    with COMMANDS_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["model", "status", "exit_code", "start", "end", "outdir", "cif_input_sha256",
                  "model_record_sha256", "binary_sha256", "zeopp_result_sha256", "argv"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for item in ledger["models"]:
            writer.writerow({key: json.dumps(item.get(key), ensure_ascii=False) if key == "argv" else item.get(key, "")
                             for key in fields})
    passed = [row["model"] for row in rows if str(row["calculation_status"]).startswith("PASS")]
    print(json.dumps({"models_with_high_sampling_values": passed,
                      "blocked_or_failed": [row["model"] for row in rows if row["model"] not in set(passed)],
                      "comparison_csv": str(RESULT_CSV.resolve()), "psd_csv_rows": len(psd_rows)},
                     ensure_ascii=False, indent=2))
    return 0 if len(passed) == sum(item["status"] == "PASS" for item in ledger["models"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
