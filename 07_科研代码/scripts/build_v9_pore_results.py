from __future__ import annotations

import csv
import json
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STRUCTURE_DIR = ROOT / "04_MOF_MCOF" / "结构文件"
RUN_DIR = ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_ZeoPP原始运行" / "YANG2021_MOF808_MODEL_I"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def run_by_label(result: dict, label: str) -> dict:
    return next(run for run in result["runs"] if run["label"] == label)


def json_text(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def main() -> int:
    ap = argparse.ArgumentParser(description="Assemble a model-isolated V9 pore results CSV from one completed Zeo++ run.")
    ap.add_argument("--run-dir", type=Path, default=RUN_DIR)
    ap.add_argument("--out", type=Path, default=ROOT / "04_MOF_MCOF" / "孔道分析" / "V9_候选真实模型孔隙计算结果.csv")
    args = ap.parse_args()
    run_dir = args.run_dir.resolve()
    result_path = run_dir / "zeopp_result.json"
    if not result_path.exists():
        raise FileNotFoundError(f"Zeo++ run has not completed: {result_path}")
    result = json.loads(result_path.read_text(encoding="utf-8"))
    if result.get("result_classification") != "PASS_MODEL_POROSITY_PROVISIONAL":
        raise RuntimeError("Expected a provisional model-only result classification")

    res = run_by_label(result, "res")
    sa = {probe: run_by_label(result, label) for probe, label in (("1.0", "sa_1p0_100k"), ("1.2", "sa_1p2_main"), ("1.5", "sa_1p5_100k"))}
    vol = {probe: run_by_label(result, label) for probe, label in (("1.0", "vol_1p0_100k"), ("1.2", "vol_1p2_main"), ("1.5", "vol_1p5_100k"))}
    channels = {probe: run_by_label(result, label) for probe, label in (("1.0", "chan_probe_1p0"), ("1.2", "chan_probe_1p2"), ("1.5", "chan_probe_1p5"))}
    psd = run_by_label(result, "psd_1p2_main")
    base = {
        "material": result["model"]["material"],
        "source_model_type": result["model"]["model_type"],
        "source_doi": result["model"]["source_doi"],
        "data_block": result["input"]["block"],
        "source_cif_sha256": result["input"]["sha256"],
        "unit_cell_formula": json_text(result["normalization"]["atom_counts"]),
        "unit_cell_volume_A3": result["normalization"]["unit_cell_volume_A3"],
        "unit_cell_molar_mass_g_mol": result["normalization"]["unit_cell_molar_mass_g_mol"],
        "density_from_expanded_cell_g_cm3": result["normalization"]["density_g_cm3_from_expanded_cell_composition"],
        "Di_largest_included_sphere_A": res["parsed"]["Di_largest_included_sphere_A"],
        "Df_largest_free_sphere_A": res["parsed"]["Df_largest_free_sphere_A"],
        "Dif_largest_included_sphere_on_free_path_A": res["parsed"]["Dif_included_sphere_on_free_path_A"],
        "channel_count_probe_1p2": len(channels["1.2"]["parsed"]["Channels"]["Dimensionalities"]),
        "channel_dimensionalities_probe_1p2": json_text(channels["1.2"]["parsed"]["Channels"]["Dimensionalities"]),
        "ASA_A2_per_cell_probe_1p2": sa["1.2"]["parsed"]["ASA_A^2"],
        "ASA_m2_g_recomputed_from_cell_composition_probe_1p2": sa["1.2"]["composition_normalized"]["ASA_m2_g_from_expanded_cell_composition"],
        "NASA_m2_g_recomputed_from_cell_composition_probe_1p2": sa["1.2"]["composition_normalized"]["NASA_m2_g_from_expanded_cell_composition"],
        "AV_A3_per_cell_probe_1p2": vol["1.2"]["parsed"]["AV_A^3"],
        "AV_fraction_of_cell_probe_1p2": vol["1.2"]["composition_normalized"]["AV_volume_fraction_from_cell_volume"],
        "AV_cm3_g_recomputed_from_cell_composition_probe_1p2": vol["1.2"]["composition_normalized"]["AV_cm3_g_from_expanded_cell_composition"],
        "PSD_probe_radius_A": 1.2,
        "PSD_bins_count": len(psd["parsed"]["psd"]["bins"]),
        "PSD_total_histogram_counts": sum(psd["parsed"]["psd"]["counts"]),
        "analysis_sampling_json": json_text(result["analysis_settings"]),
        "sensitivity_json": json_text({
            probe: {
                "channel": channels[probe]["parsed"],
                "ASA_A2_per_cell": sa[probe]["parsed"]["ASA_A^2"],
                "ASA_m2_g_recomputed": sa[probe]["composition_normalized"]["ASA_m2_g_from_expanded_cell_composition"],
                "AV_A3_per_cell": vol[probe]["parsed"]["AV_A^3"],
                "AV_fraction": vol[probe]["composition_normalized"]["AV_volume_fraction_from_cell_volume"],
                "AV_cm3_g_recomputed": vol[probe]["composition_normalized"]["AV_cm3_g_from_expanded_cell_composition"],
            }
            for probe in ("1.0", "1.2", "1.5")
        }),
        "zeopp_binary": result["software"]["binary"],
        "zeopp_binary_sha256": result["software"]["binary_sha256"],
        "zeopp_source_commit": result["software"]["source_commit"],
        "zeopp_seed": result["software"]["sampler_seed"],
        "radius_definition": result["software"]["atom_radii"],
        "radius_file_relative": result["software"]["radii_file"],
        "raw_run_directory": str(run_dir.relative_to(ROOT)) if run_dir.is_relative_to(ROOT) else str(run_dir),
        "raw_run_outputs_json": json_text({r["label"]: {"file": r["output"], "sha256": r["output_sha256"], "exit_code": r["exit_code"]} for r in result["runs"]}),
        "chemistry_state": result["approval_state"]["chemistry_state"],
        "expert_approval": result["approval_state"]["expert_approval"],
        "batch_match": result["approval_state"]["batch_match"],
        "candidate_association": result["approval_state"]["candidate_association"],
        "limitations": "PROVISIONAL_PERIODIC_DFT_MODEL_ONLY; not an experimental phase, project batch, loading, diffusion, or release measurement; atomistic source model includes its terminal aqua/hydroxo groups and no hypothetical guest deletion was made.",
    }

    model_rows = read_csv(STRUCTURE_DIR / "V9_Yang2021_MOF808周期模型清单.csv")
    source_rows = read_csv(STRUCTURE_DIR / "V9_四个新原件来源与SHA256登记.csv")
    fields = [
        "model_id", "runner_model_id", "model_label", "model_class", "material", "source_model_type", "source_doi", "source_container", "source_member_path", "source_sha256", "source_cif_sha256", "derived_sha256", "data_block", "unit_cell_formula", "unit_cell_volume_A3", "unit_cell_molar_mass_g_mol", "density_from_expanded_cell_g_cm3", "result_status", "result_classification", "Di_largest_included_sphere_A", "Df_largest_free_sphere_A", "Dif_largest_included_sphere_on_free_path_A", "channel_count_probe_1p2", "channel_dimensionalities_probe_1p2", "ASA_A2_per_cell_probe_1p2", "ASA_m2_g_recomputed_from_cell_composition_probe_1p2", "NASA_m2_g_recomputed_from_cell_composition_probe_1p2", "AV_A3_per_cell_probe_1p2", "AV_fraction_of_cell_probe_1p2", "AV_cm3_g_recomputed_from_cell_composition_probe_1p2", "PSD_probe_radius_A", "PSD_bins_count", "PSD_total_histogram_counts", "analysis_sampling_json", "sensitivity_json", "zeopp_binary", "zeopp_binary_sha256", "zeopp_source_commit", "zeopp_seed", "radius_definition", "radius_file_relative", "raw_run_directory", "raw_run_outputs_json", "chemistry_state", "expert_approval", "batch_match", "candidate_association", "blocking_reason", "limitations",
    ]
    records: list[dict[str, object]] = []
    model_i_id = result["model"]["model_id"]
    for model in model_rows:
        row = {field: "" for field in fields}
        row.update({
            "model_id": model["model_id"], "model_label": model["model_label"], "model_class": model["model_class"],
            "material": "MOF-808", "source_model_type": "PERIODIC_DFT_CIF", "source_doi": model["source_doi"],
            "source_container": "d1ma00330e2_suppl.zip", "source_member_path": model["source_member_path"],
            "source_sha256": model["source_member_sha256"], "derived_sha256": model["derived_sha256"], "data_block": model["data_block"],
            "result_status": "NOT_CALCULATED", "result_classification": "NOT_CALCULATED",
            "chemistry_state": model["chemistry_review"], "expert_approval": model["expert_approval"], "batch_match": model["batch_match"],
            "candidate_association": model["project_candidate_association"],
            "blocking_reason": model["zeopp_eligibility"] + "; " + model["author_supported_terminal_geometry"],
            "limitations": "No pore metric is imputed; model-specific chemistry/terminal group or expert gate remains pending.",
        })
        if model["model_label"] == "I" and model["model_class"] == "PRISTINE":
            row.update(base)
            row.update({"runner_model_id": model_i_id, "result_status": "PASS_MODEL_POROSITY_PROVISIONAL", "result_classification": result["result_classification"], "blocking_reason": "EXPERT_APPROVAL_PENDING; PENDING_BATCH_MATCH; no project-candidate association."})
        records.append(row)

    for src in source_rows:
        if src.get("artifact_type") != "CCDC_CIF":
            continue
        row = {field: "" for field in fields}
        row.update({
            "model_id": src["model_id"], "model_label": src["data_block"], "model_class": "CCDC_SINGLE_CRYSTAL", "material": "γ-CD-K phase candidate",
            "source_model_type": "CCDC_CIF", "source_doi": src["doi"], "source_container": src["source_container"], "source_member_path": src["source_path"],
            "source_sha256": src["sha256"], "derived_sha256": src["derived_sha256"], "data_block": src["data_block"],
            "result_status": "NOT_CALCULATED", "result_classification": "NOT_CALCULATED", "chemistry_state": src["chemistry_status"],
            "expert_approval": "PENDING", "batch_match": src["batch_match"], "candidate_association": "NOT_ESTABLISHED",
            "blocking_reason": src["zeopp_status"] + "; " + src["guest_status"] + "; unresolved CCDC/refcode or phase association where recorded.",
            "limitations": "No unresolved partial occupancy, SQUEEZE guest, or solvent model was stripped or treated as zero mass.",
        })
        records.append(row)

    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print(f"wrote {len(records)} model rows to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
