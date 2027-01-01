#!/usr/bin/env python3
"""Run V9-matched high-sampling Zeo++ primary metrics for gated Yang models.

The common 1.2 A primary probe uses the V9 Model I high-reference sampling
(100k area points/atom, 200k volume points/cell, 20k PSD points/cell).
1.0/1.5 A probe sensitivity runs use the explicitly recorded 10k/20k
sampling tier; those are not substituted for the primary values.
"""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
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
RUN_ROOT = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_ZeoPP高采样原始运行"
MODEL_RECORD_DIR = ROOT / "07_科研代码" / "logs" / "V10_model_records"
RUNNER = ROOT / "07_科研代码" / "scripts" / "run_zeopp_open_framework.py"
BINARY = default_binary(ROOT)
RESULT_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP高采样主比较.csv"
PSD_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_PSD_1p2高采样原始分布.csv"
LOG_JSON = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_high_batch_execution.json"
COMMANDS_CSV = ROOT / "07_科研代码" / "logs" / "V10_ZeoPP_high_commands_and_exit_codes.csv"

PRIMARY_AREA_SAMPLES = 100_000
PRIMARY_VOLUME_SAMPLES = 200_000
PRIMARY_PSD_SAMPLES = 20_000
SENSITIVITY_AREA_SAMPLES = 10_000
SENSITIVITY_VOLUME_SAMPLES = 20_000


def now_sg() -> str:
    return datetime.now(ZoneInfo("Asia/Singapore")).isoformat(timespec="seconds")


def parsed_run(result: dict, label: str) -> dict:
    return next(x["parsed"] for x in result["runs"] if x["label"] == label)


def main() -> int:
    if not BINARY.is_file():
        raise SystemExit(f"Zeo++ binary missing: {BINARY}; set MOF_IBD_ZEOOP_BINARY "
                         "or run 07_科研代码/scripts/setup_linux_env.sh on Ubuntu")
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    MODEL_RECORD_DIR.mkdir(parents=True, exist_ok=True)
    all_runs: list[dict] = []

    for model in MODELS:
        audit_path = AUDIT_DIR / f"Model_{model}_audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        if audit["status"] != "ELIGIBLE_MODEL_POROSITY":
            all_runs.append({"model": model, "status": "BLOCKED_BEFORE_ZEOPP",
                             "reason": audit["blocking_reasons"], "start": now_sg(), "end": now_sg()})
            print(f"BLOCKED {model}: {','.join(audit['blocking_reasons'])}", flush=True)
            continue

        cif = Path(audit["source"]["derived_path"]).resolve()
        record_path = MODEL_RECORD_DIR / f"Model_{model}.json"
        if not record_path.is_file():
            raise SystemExit(f"missing validated model record: {record_path}")
        model_record = json.loads(record_path.read_text(encoding="utf-8"))
        if model_record.get("source_cif_sha256", "").lower() != sha256_file(cif):
            raise SystemExit(f"model-record/CIF SHA-256 mismatch for model {model}")

        outdir = RUN_ROOT / f"YANG2021_MODEL_{model}"
        if outdir.exists() and any(outdir.iterdir()):
            raise SystemExit(f"refusing to overwrite high-sampling directory: {outdir}")
        start = now_sg()
        argv = [
            sys.executable, str(RUNNER), "--cif", str(cif), "--model-record", str(record_path),
            "--outdir", str(outdir), "--prefix", f"YANG2021_MODEL_{model}",
            "--provisional-model-only", "--area-samples", str(PRIMARY_AREA_SAMPLES),
            "--volume-samples", str(PRIMARY_VOLUME_SAMPLES), "--psd-samples", str(PRIMARY_PSD_SAMPLES),
            "--sensitivity-area-samples", str(SENSITIVITY_AREA_SAMPLES),
            "--sensitivity-volume-samples", str(SENSITIVITY_VOLUME_SAMPLES),
        ]
        print(f"START_HIGH {model} {start}", flush=True)
        try:
            done = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True,
                                  errors="replace", timeout=7200, check=False)
            stdout, stderr, exit_code = done.stdout, done.stderr, done.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            exit_code = 124

        stdout_path = MODEL_RECORD_DIR / f"Model_{model}_high_runner.stdout.txt"
        stderr_path = MODEL_RECORD_DIR / f"Model_{model}_high_runner.stderr.txt"
        stdout_path.write_text(stdout, encoding="utf-8")
        stderr_path.write_text(stderr, encoding="utf-8")
        end = now_sg()
        item = {
            "model": model, "status": "PASS" if exit_code == 0 else "FAILED_RUN",
            "exit_code": exit_code, "start": start, "end": end, "argv": argv,
            "model_record_sha256": sha256_file(record_path), "cif_input_sha256": sha256_file(cif),
            "binary_sha256": sha256_file(BINARY), "outdir": str(outdir.resolve()),
            "stdout_sha256": sha256_file(stdout_path), "stderr_sha256": sha256_file(stderr_path),
        }
        if exit_code == 0:
            result_path = outdir / "zeopp_result.json"
            result = json.loads(result_path.read_text(encoding="utf-8"))
            item["zeopp_result_sha256"] = sha256_file(result_path)
            item["result_classification"] = result.get("result_classification")
            item["all_subcommand_exit_codes_zero"] = all(x.get("exit_code") == 0 for x in result["runs"])
        else:
            item["error_tail"] = (stderr + "\n" + stdout)[-4000:]
        all_runs.append(item)
        print(f"DONE_HIGH {model} rc={exit_code} {end}", flush=True)

    LOG_JSON.write_text(json.dumps({
        "schema_version": "1.0", "started_at_sg": all_runs[0]["start"] if all_runs else now_sg(),
        "finished_at_sg": now_sg(), "binary_sha256": sha256_file(BINARY),
        "software_commit": "e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9",
        "settings": {
            "high_accuracy": True, "probe_radius_A": 1.2,
            "primary_sampling": {"area_per_atom": PRIMARY_AREA_SAMPLES,
                                 "volume_per_cell": PRIMARY_VOLUME_SAMPLES,
                                 "psd_per_cell": PRIMARY_PSD_SAMPLES},
            "probe_sensitivity_sampling": {"area_per_atom": SENSITIVITY_AREA_SAMPLES,
                                           "volume_per_cell": SENSITIVITY_VOLUME_SAMPLES},
            "radius_file": "H 1.09; C 1.70; O 1.52; Zr 2.00 A",
            "seed": "Zeo++ built-in default randSeed=994879221; no CLI seed option",
            "interpretation": "High-sampling 1.2 A primary metrics; 1.0/1.5 A sensitivities use the lower sampling tier.",
        }, "models": all_runs,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rows: list[dict] = []
    psd_rows: list[dict] = []
    for model in MODELS:
        audit = json.loads((AUDIT_DIR / f"Model_{model}_audit.json").read_text(encoding="utf-8"))
        item = next(x for x in all_runs if x["model"] == model)
        row = {
            "model": model, "eligibility": audit["status"], "calculation_status": item["status"],
            "blocking_or_run_reason": json.dumps(item.get("reason", item.get("error_tail", "")), ensure_ascii=True),
            "source_cif_sha256": audit["source"]["sha256"],
            "derived_cif_sha256": audit["source"]["derived_sha256"],
            "guest_state": "PORE_WATER_RETAINED_AS_REPORTED" if audit["node_chemistry"]["unbound_H2O_guest_count_diagnostic"] else "NO_PORE_GUEST_REPORTED",
            "pore_water_count_per_periodic_cell": audit["node_chemistry"]["unbound_H2O_guest_count_diagnostic"],
            "Di_A": "", "Df_A": "", "Dif_A": "", "ASA_A2_per_cell": "", "ASA_m2_g": "",
            "AV_A3_per_cell": "", "AV_cm3_g": "", "accessible_volume_fraction": "",
            "channel_dimensionality_probe1p2": "", "density_g_cm3": "", "unit_cell_volume_A3": "",
            "area_samples_per_atom": "", "volume_samples_per_cell": "", "psd_samples_per_cell": "",
            "sensitivity_1p0_1p2_1p5": "", "psd_raw_file": "", "raw_zeopp_output_sha256": "",
            "binary_sha256": item.get("binary_sha256", ""), "sampler_seed": "994879221",
            "metric_sensitivity_is_confidence_interval": "NO",
        }
        if item["status"] == "PASS":
            z = json.loads((Path(item["outdir"]) / "zeopp_result.json").read_text(encoding="utf-8"))
            res = parsed_run(z, "res")
            sa = parsed_run(z, "sa_1p2_main")
            vol = parsed_run(z, "vol_1p2_main")
            chan = parsed_run(z, "chan_probe_1p2").get("Channels", {})
            sens = {}
            for probe, sa_label, vol_label, chan_label in [
                ("1.0", "sa_1p0_sensitivity", "vol_1p0_sensitivity", "chan_probe_1p0"),
                ("1.2", "sa_1p2_main", "vol_1p2_main", "chan_probe_1p2"),
                ("1.5", "sa_1p5_sensitivity", "vol_1p5_sensitivity", "chan_probe_1p5"),
            ]:
                s1, v1 = parsed_run(z, sa_label), parsed_run(z, vol_label)
                c1 = parsed_run(z, chan_label).get("Channels", {})
                sens[probe] = {"ASA_m2_g": s1.get("ASA_m^2/g"), "AV_cm3_g": v1.get("AV_cm^3/g"),
                               "volume_fraction": v1.get("AV_Volume_fraction"),
                               "dimensionality": c1.get("Dimensionalities", [])}
            raw_hashes = {x["output"]: x["output_sha256"] for x in z["runs"] if x.get("output")}
            psd = parsed_run(z, "psd_1p2_main").get("psd", {})
            bins, counts = psd.get("bins", []), psd.get("counts", [])
            cumulatives, derivatives = psd.get("cumulatives", []), psd.get("derivatives", [])
            for index, value in enumerate(bins):
                psd_rows.append({
                    "model": model, "probe_radius_A": 1.2, "psd_bin_A": value,
                    "count": counts[index] if index < len(counts) else "",
                    "cumulative": cumulatives[index] if index < len(cumulatives) else "",
                    "derivative": derivatives[index] if index < len(derivatives) else "",
                    "sampling_points_per_cell": z.get("analysis_settings", {}).get("psd_samples_per_cell", ""),
                })
            norm = z.get("normalization", {})
            row.update({
                "calculation_status": z.get("result_classification", item["status"]),
                "Di_A": res.get("Di_largest_included_sphere_A"),
                "Df_A": res.get("Df_largest_free_sphere_A"),
                "Dif_A": res.get("Dif_included_sphere_on_free_path_A"),
                "ASA_A2_per_cell": sa.get("ASA_A^2"),
                "ASA_m2_g": sa.get("ASA_m^2/g"),
                "AV_A3_per_cell": vol.get("AV_A^3"), "AV_cm3_g": vol.get("AV_cm^3/g"),
                "accessible_volume_fraction": vol.get("AV_Volume_fraction"),
                "channel_dimensionality_probe1p2": json.dumps(chan.get("Dimensionalities", [])),
                "density_g_cm3": norm.get("density_g_cm3_from_expanded_cell_composition"),
                "unit_cell_volume_A3": norm.get("unit_cell_volume_A3"),
                "area_samples_per_atom": z.get("analysis_settings", {}).get("accessible_surface_samples_per_atom"),
                "volume_samples_per_cell": z.get("analysis_settings", {}).get("accessible_volume_samples_per_cell"),
                "psd_samples_per_cell": z.get("analysis_settings", {}).get("psd_samples_per_cell"),
                "sensitivity_1p0_1p2_1p5": json.dumps(sens, ensure_ascii=True, sort_keys=True),
                "psd_raw_file": str((Path(item["outdir"]) / f"YANG2021_MODEL_{model}_psd_1p2.psd_histo").resolve()),
                "raw_zeopp_output_sha256": json.dumps(raw_hashes, ensure_ascii=True, sort_keys=True),
            })
        rows.append(row)

    with RESULT_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with PSD_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        columns = ["model", "probe_radius_A", "psd_bin_A", "count", "cumulative", "derivative", "sampling_points_per_cell"]
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(psd_rows)
    with COMMANDS_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        cols = ["model", "status", "exit_code", "start", "end", "outdir", "cif_input_sha256",
                "model_record_sha256", "binary_sha256", "zeopp_result_sha256", "argv"]
        writer = csv.DictWriter(stream, fieldnames=cols)
        writer.writeheader()
        for item in all_runs:
            writer.writerow({k: json.dumps(item.get(k), ensure_ascii=False) if k == "argv" else item.get(k, "") for k in cols})

    failures = [x for x in all_runs if x["status"] not in {"PASS", "BLOCKED_BEFORE_ZEOPP"}]
    print(json.dumps({
        "models_passed": [x["model"] for x in all_runs if x["status"] == "PASS"],
        "models_blocked_or_failed": [{"model": x["model"], "status": x["status"],
                                      "reason": x.get("reason", x.get("error_tail", ""))}
                                     for x in all_runs if x["status"] != "PASS"],
        "result_csv": str(RESULT_CSV.resolve()), "psd_csv_rows": len(psd_rows),
    }, ensure_ascii=False, indent=2), flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
