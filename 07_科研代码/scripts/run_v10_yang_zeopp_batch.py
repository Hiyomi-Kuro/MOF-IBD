#!/usr/bin/env python3
"""Run V10 Zeo++ on every chemically gated Yang pristine model."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(LOCAL))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.yang_v10 import MODELS, sha256_file
from mof_ibd.zeopp_runtime import default_binary

AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
RAW_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models"
DERIVED_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI规范化坐标模型" / "SI-structures" / "01 periodic MOF-808 models"
MODEL_RECORD_DIR = ROOT / "07_科研代码" / "logs" / "V10_model_records"
RUN_ROOT = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP原始运行"
RUNNER = ROOT / "07_科研代码" / "scripts" / "run_zeopp_open_framework.py"
RESULT_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP孔隙比较.csv"
PSD_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_PSD_1p2原始分布.csv"
LOG_JSON = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_batch_execution.json"
COMMANDS_CSV = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_commands_and_exit_codes.csv"

AREA_SAMPLES = 10_000
VOLUME_SAMPLES = 20_000
PSD_SAMPLES = 2_000

COMMIT = "e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9"
BINARY = default_binary(ROOT)
OUTPUT_DIR_NAME = ""


def now_sg() -> str:
    return datetime.now(ZoneInfo("Asia/Singapore")).isoformat(timespec="seconds")


def model_record(model: str, audit: dict, cif: Path) -> dict:
    actual_water = int(audit["node_chemistry"]["unbound_H2O_guest_count_diagnostic"])
    file_hash = sha256_file(cif)
    source_url = "https://doi.org/10.1039/D1MA00330E"
    chemistry = {
        "status": "PROVISIONAL_MODEL_CHEMISTRY",
        "reviewer": "",
        "evidence": ("Yang 2021 Table S1 was visually transcribed from printed p. S2; periodic CIF atom counts, "
                     "explicit formate connectivity, pore-water count and Zr-O distance shells were independently "
                     "audited in V10. Automated review only; independent expert approval and batch match remain pending."),
    }
    expected = audit["composition"]["expected_from_Table_S1"]
    actual = audit["composition"]["actual_atom_counts"]
    record = {
        "schema_version": "1.0",
        "model_id": f"YANG2021_MOF808_PRISTINE_{model}",
        "material": "MOF-808",
        "model_type": "PERIODIC_DFT",
        "phase_id": f"Yang2021_pristine_periodic_model_{model}",
        "source_phase_id": f"Yang2021_pristine_periodic_model_{model}",
        "source_doi": "10.1039/D1MA00330E",
        "source_url": source_url,
        "source_accession": "Yang 2021 Electronic Supplementary Information ZIP member",
        "source_member_path": f"SI-structures/01 periodic MOF-808 models/{model}.cif",
        "source_cif_path": str(cif.resolve()),
        "source_cif_sha256": file_hash,
        "original_zip_member_sha256": audit["source"]["sha256"],
        "cif_patch_source_sha256": audit["source"]["sha256"],
        "data_block_name": audit["cell"]["data_block_name"],
        "expected_formula": "Table S1-derived (not printed CIF formula)",
        "expected_unit_cell_composition": expected,
        "actual_coordinate_composition": actual,
        "ligand_identity": "Zr6 nodes linked by BTC; terminal and bridging ligands as Table S1; all explicit coordinates retained",
        "node_terminal_groups": audit["table_s1_visual_transcription"]["row"],
        "guest_state": "retained" if actual_water else "none_reported",
        "guest_identity": f"explicit pore H2O, n={actual_water} per periodic CIF cell; retained AS_REPORTED" if actual_water else "",
        "guest_state_evidence": ("Yang Table S1 water-in-pore entry, two-cage multiplicity inference, and explicit O-H coordinates in CIF; no guest removal." if actual_water
                                 else "Table S1 marks no pore H2O; bound aqua/hydroxo terminal ligands remain part of the framework and are not removed."),
        "guest_treatment": "AS_REPORTED; no atom deletion or guest removal",
        "charge_state": "source DFT partial charges if present; formal framework charge not independently established",
        "charge_sum_asymmetric_unit_e": audit["node_chemistry"]["sum_of_atom_site_charge_values_if_present"],
        "chemistry_connectivity_review": chemistry,
        "expert_approval_pending": True,
        "batch_match_status": "PENDING_BATCH_MATCH",
        "candidate_association": "NOT_ESTABLISHED",
        "activation_assumption": "None; source periodic DFT geometry calculated as deposited",
        "atom_radii_definition": "Pinned Zeo++ CCDC table radii passed with -r: H 1.09, C 1.70, O 1.52, Zr 2.00 A",
        "zr_o_geometry_screen": audit["node_chemistry"]["Zr_O_neighbors_lt_2p50A_per_Zr"],
        "license": "Zeo++ license and preserved runtime notices in 07_科研代码/environments/zeopp-lsmo-cygwin/",
        "output_prefix": f"YANG2021_MODEL_{model}",
        "model_scope": "MODEL_GEOMETRIC_POROSITY_ONLY; no experimental batch, loading, adsorption, or stability claim",
    }
    return record


def parsed_run(result: dict, label: str) -> dict:
    return next(x["parsed"] for x in result["runs"] if x["label"] == label)


def main() -> int:
    if not BINARY.is_file():
        raise SystemExit(f"Zeo++ binary missing: {BINARY}; set MOF_IBD_ZEOOP_BINARY "
                         "or run 07_科研代码/scripts/setup_linux_env.sh on Ubuntu")
    MODEL_RECORD_DIR.mkdir(parents=True, exist_ok=True)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    all_model_records: list[dict] = []
    for model in MODELS:
        audit = json.loads((AUDIT_DIR / f"Model_{model}_audit.json").read_text(encoding="utf-8"))
        if audit["status"] != "ELIGIBLE_MODEL_POROSITY":
            all_model_records.append({"model": model, "status": "BLOCKED_BEFORE_ZEOPP", "reason": audit["blocking_reasons"], "start": now_sg(), "end": now_sg()})
            print(f"BLOCKED {model}: {','.join(audit['blocking_reasons'])}", flush=True)
            continue
        cif = Path(audit["source"]["derived_path"])
        rec = model_record(model, audit, cif)
        record_path = MODEL_RECORD_DIR / f"Model_{model}.json"
        record_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        outdir = RUN_ROOT / f"YANG2021_MODEL_{model}"
        start = now_sg()
        argv = [
            sys.executable, str(RUNNER), "--cif", str(cif), "--model-record", str(record_path),
            "--outdir", str(outdir), "--prefix", f"YANG2021_MODEL_{model}",
            "--provisional-model-only", "--area-samples", str(AREA_SAMPLES),
            "--volume-samples", str(VOLUME_SAMPLES), "--psd-samples", str(PSD_SAMPLES),
            "--sensitivity-area-samples", str(AREA_SAMPLES), "--sensitivity-volume-samples", str(VOLUME_SAMPLES),
        ]
        print(f"START {model} {start}", flush=True)
        done = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, errors="replace", timeout=7200, check=False)
        (MODEL_RECORD_DIR / f"Model_{model}_runner.stdout.txt").write_text(done.stdout, encoding="utf-8")
        (MODEL_RECORD_DIR / f"Model_{model}_runner.stderr.txt").write_text(done.stderr, encoding="utf-8")
        end = now_sg()
        model_run = {"model": model, "status": "PASS" if done.returncode == 0 else "FAILED_RUN", "exit_code": done.returncode,
                     "start": start, "end": end, "argv": argv, "model_record_sha256": sha256_file(record_path),
                     "cif_input_sha256": sha256_file(cif), "binary_sha256": sha256_file(BINARY),
                     "outdir": str(outdir.resolve()), "stdout_sha256": sha256_file(MODEL_RECORD_DIR / f"Model_{model}_runner.stdout.txt"),
                     "stderr_sha256": sha256_file(MODEL_RECORD_DIR / f"Model_{model}_runner.stderr.txt")}
        if done.returncode == 0:
            result_path = outdir / "zeopp_result.json"
            model_run["zeopp_result_sha256"] = sha256_file(result_path)
            result = json.loads(result_path.read_text(encoding="utf-8"))
            model_run["result_classification"] = result.get("result_classification")
            model_run["all_subcommand_exit_codes_zero"] = all(x.get("exit_code") == 0 for x in result["runs"])
        else:
            model_run["error_tail"] = (done.stderr + "\n" + done.stdout)[-4000:]
        all_model_records.append(model_run)
        print(f"DONE {model} rc={done.returncode} {end}", flush=True)

    LOG_JSON.write_text(json.dumps({"schema_version": "1.0", "started_at_sg": all_model_records[0]["start"] if all_model_records else now_sg(),
                                   "finished_at_sg": now_sg(), "software_commit": COMMIT,
                                   "binary_sha256": sha256_file(BINARY),
                                   "settings": {"high_accuracy": True, "probe_radius_A": 1.2, "sampling": {"area_per_atom": AREA_SAMPLES, "volume_per_cell": VOLUME_SAMPLES, "psd_per_cell": PSD_SAMPLES,
                                                "sensitivity_area_per_atom": AREA_SAMPLES, "sensitivity_volume_per_cell": VOLUME_SAMPLES},
                                                "radius_file": "H 1.09; C 1.70; O 1.52; Zr 2.00 A", "seed": "Zeo++ built-in default 994879221; not controllable by this CLI"},
                                   "models": all_model_records}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Full comparison table; blocked and failed models retain blank numeric fields.
    output_rows: list[dict] = []
    psd_rows: list[dict] = []
    for model in MODELS:
        audit = json.loads((AUDIT_DIR / f"Model_{model}_audit.json").read_text(encoding="utf-8"))
        base = {"model": model, "model_group": "PRISTINE", "eligibility": audit["status"],
                "source_cif_sha256": audit["source"]["sha256"], "derived_cif_sha256": audit["source"]["derived_sha256"],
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
                "block_or_failure_reason": ""}
        record = next((x for x in all_model_records if x["model"] == model), None)
        if not record or record["status"] != "PASS":
            base.update({"calculation_status": "BLOCKED_OR_FAILED", "block_or_failure_reason": ";".join(record.get("reason", [])) if record else "no run ledger entry"})
            output_rows.append(base)
            continue
        zeo_path = RUN_ROOT / f"YANG2021_MODEL_{model}" / "zeopp_result.json"
        z = json.loads(zeo_path.read_text(encoding="utf-8"))
        res = parsed_run(z, "res")
        sa = parsed_run(z, "sa_1p2_main")
        vol = parsed_run(z, "vol_1p2_main")
        ch = parsed_run(z, "chan_probe_1p2").get("Channels", {})
        sens = {}
        for pr, sa_lab, vol_lab, chan_lab in [("1.0", "sa_1p0_sensitivity", "vol_1p0_sensitivity", "chan_probe_1p0"),
                                                ("1.2", "sa_1p2_main", "vol_1p2_main", "chan_probe_1p2"),
                                                ("1.5", "sa_1p5_sensitivity", "vol_1p5_sensitivity", "chan_probe_1p5")]:
            s1, v1 = parsed_run(z, sa_lab), parsed_run(z, vol_lab)
            c1 = parsed_run(z, chan_lab).get("Channels", {})
            sens[pr] = {"ASA_m2_g": s1.get("ASA_m^2/g"), "AV_cm3_g": v1.get("AV_cm^3/g"),
                        "volume_fraction": v1.get("AV_Volume_fraction"),
                        "dimensionality": c1.get("Dimensionalities", [])}
        psd_run = parsed_run(z, "psd_1p2_main").get("psd", {})
        bins = psd_run.get("bins", [])
        counts = psd_run.get("counts", [])
        cumulative = psd_run.get("cumulatives", [])
        derivatives = psd_run.get("derivatives", [])
        if isinstance(bins, list):
            for idx, b in enumerate(bins):
                psd_rows.append({"model": model, "probe_radius_A": 1.2, "psd_bin_A": b,
                                 "count": counts[idx] if idx < len(counts) else "",
                                 "cumulative": cumulative[idx] if idx < len(cumulative) else "",
                                 "derivative": derivatives[idx] if idx < len(derivatives) else ""})
        raw_hashes = {x["output"]: x["output_sha256"] for x in z["runs"] if x.get("output")}
        base.update({"calculation_status": z.get("result_classification", record.get("result_classification", "PASS")),
                     "Di_A": res.get("Di_largest_included_sphere_A"), "Df_A": res.get("Df_largest_free_sphere_A"),
                     "Dif_A": res.get("Dif_included_sphere_on_free_path_A"), "ASA_A2_per_cell": sa.get("ASA_A^2"),
                     "ASA_m2_g": sa.get("ASA_m^2/g"), "AV_A3_per_cell": vol.get("AV_A^3"),
                     "AV_cm3_g": vol.get("AV_cm^3/g"), "accessible_volume_fraction": vol.get("AV_Volume_fraction"),
                     "channel_dimensionality_probe1p2": json.dumps(ch.get("Dimensionalities", [])),
                     "channel_profile_probe1p2": json.dumps(ch, ensure_ascii=True),
                     "density_g_cm3": z.get("normalization", {}).get("density_g_cm3_from_expanded_cell_composition"),
                     "unit_cell_volume_A3": z.get("normalization", {}).get("unit_cell_volume_A3"),
                     "area_samples_per_atom": z.get("analysis_settings", {}).get("accessible_surface_samples_per_atom"),
                     "volume_samples_per_cell": z.get("analysis_settings", {}).get("accessible_volume_samples_per_cell"),
                     "psd_samples_per_cell": z.get("analysis_settings", {}).get("psd_samples_per_cell"),
                     "sensitivity_1p0_1p2_1p5": json.dumps(sens, ensure_ascii=True, sort_keys=True),
                     "psd_raw_file": str((RUN_ROOT / f"YANG2021_MODEL_{model}" / f"YANG2021_MODEL_{model}_psd_1p2.psd_histo").resolve()),
                     "raw_zeopp_output_sha256": json.dumps(raw_hashes, ensure_ascii=True, sort_keys=True),
                     "binary_sha256": z.get("software", {}).get("binary_sha256"), "zeopp_commit": z.get("software", {}).get("source_commit"),
                     "sampler_seed": z.get("software", {}).get("sampler_seed"), "metric_sensitivity_is_confidence_interval": "NO"})
        output_rows.append(base)

    with RESULT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)
    if psd_rows:
        with PSD_CSV.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(psd_rows[0]))
            writer.writeheader()
            writer.writerows(psd_rows)
    with COMMANDS_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        cols = ["model", "status", "exit_code", "start", "end", "outdir", "cif_input_sha256", "model_record_sha256", "binary_sha256", "zeopp_result_sha256", "argv"]
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for r in all_model_records:
            writer.writerow({k: json.dumps(r.get(k), ensure_ascii=False) if k == "argv" else r.get(k, "") for k in cols})
    print(json.dumps({"models_passed": [r["model"] for r in all_model_records if r["status"] == "PASS"],
                      "models_blocked_or_failed": [{"model": r["model"], "status": r["status"], "reason": r.get("reason", r.get("error_tail", ""))} for r in all_model_records if r["status"] != "PASS"],
                      "result_csv": str(RESULT_CSV.resolve()), "psd_csv_rows": len(psd_rows)}, ensure_ascii=False, indent=2))
    return 0 if all(r["status"] in {"PASS", "BLOCKED_BEFORE_ZEOPP"} for r in all_model_records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
