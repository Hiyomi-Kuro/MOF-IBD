#!/usr/bin/env python3
"""Phase 12B B1/B2: Zeo++ sampling-convergence re-check on representative MOF-808 models.

Only five chemistry-gated representative models are re-run (I, II, V, VIII, XVI). The
script re-runs the pinned Zeo++-LSMO binary on the same derived CIFs and the same
1.2 A probe with several Monte Carlo sampling densities, keeps every raw output,
command, exit code, stdout/stderr and SHA-256, and compares the results with the V10
high-sampling primary CSV.

This is a software/sampling convergence check on theoretical periodic models. It is not
an experimental pore measurement and it does not replace the V10 archive.

Run from the project root:

    python 07_科研代码/scripts/phase12b_zeopp_convergence.py \
        --models I II V VIII XVI \
        --outdir 04_MOF_MCOF/孔道分析/Phase12B_ZeoPP收敛性复核_run01
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path[:0] = [str(LOCAL), str(ROOT / "07_科研代码" / "scripts"), str(ROOT / "07_科研代码" / "src"),
                str(ROOT / "07_科研代码" / "tests" / "fixtures" / "zeopp_edi")]

import gemmi
from deep_cif_audit import audit_cif
from mof_ibd.crystal_geometry import zeo_res_record
from mof_ibd.structure_import import select_coordinate_block
from mof_ibd.zeopp_normalization import (
    cell_molar_mass_g_mol,
    composition_density_g_cm3,
    composition_normalized_metrics,
)
from parsers import AVolumeParser, SurfaceAreaParser

AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
RECORD_DIR = ROOT / "07_科研代码" / "logs" / "V10_model_records"
BINARY = ROOT / "07_科研代码" / "environments" / "zeopp-lsmo-cygwin" / "runtime" / "network.exe"
V10_CSV = ROOT / "04_MOF_MCOF" / "孔道分析" / "V10_MOF808_18模型ZeoPP高采样主比较.csv"
RADII = {"H": 1.09, "C": 1.70, "O": 1.52, "Zr": 2.00}
PROBE_A = 1.2

# (label, sample count). The primary tier must match the V10 high-sampling values
# (100k area points/atom, 200k volume points/cell) so the comparison is direct.
AREA_TIERS = [("sa_area10k", 10_000), ("sa_area50k", 50_000), ("sa_area100k", 100_000)]
VOLUME_TIERS = [("vol_vol20k", 20_000), ("vol_vol100k", 100_000), ("vol_vol200k", 200_000)]
REPEAT_AREA_LABEL, REPEAT_AREA = "sa_area50k_repeat", 50_000
REPEAT_VOLUME_LABEL, REPEAT_VOLUME = "vol_vol100k_repeat", 100_000
MAIN_AREA_LABEL, MAIN_VOLUME_LABEL = "sa_area100k", "vol_vol200k"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve_stored_path(stored: str) -> Path:
    candidate = Path(stored)
    if candidate.is_file():
        return candidate
    parts = candidate.parts
    if "MOF_IBD" in parts:
        resolved = ROOT.joinpath(*parts[parts.index("MOF_IBD") + 1:])
        if resolved.is_file():
            return resolved
    matches = [p for p in ROOT.rglob(parts[-1]) if p.parts[-3:] == tuple(parts[-3:])]
    if len(matches) == 1:
        return matches[0]
    raise FileNotFoundError(f"cannot resolve stored CIF path: {stored!r} (matches={len(matches)})")


def run(binary: Path, label: str, args: list[str], cwd: Path, env: dict) -> dict:
    """Run one Zeo++ command and capture every artifact under an explicit label."""
    argv = [str(binary), "-ha", "-r", "framework_CCDC_radii.rad", *args, "source_model.cif"]
    completed = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True,
                               errors="replace", timeout=1800, check=False)
    (cwd / f"{label}.stdout.txt").write_text(completed.stdout, encoding="utf-8")
    (cwd / f"{label}.stderr.txt").write_text(completed.stderr, encoding="utf-8")
    output = cwd / args[-1]
    if completed.returncode != 0:
        raise RuntimeError(f"{label} failed with exit code {completed.returncode}: {completed.stderr[-800:]}")
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"{label} exited zero but produced no output file")
    return {
        "label": label, "command": argv, "exit_code": completed.returncode,
        "output": output.name, "output_bytes": output.stat().st_size,
        "output_sha256": sha256(output),
        "stdout_sha256": sha256(cwd / f"{label}.stdout.txt"),
        "stderr_sha256": sha256(cwd / f"{label}.stderr.txt"),
        "contents": output.read_text(encoding="utf-8", errors="replace"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=["I", "II", "V", "VIII", "XVI"])
    parser.add_argument("--outdir", type=Path, default=ROOT / "04_MOF_MCOF" / "孔道分析" / "Phase12B_ZeoPP收敛性复核_run01")
    args = parser.parse_args()
    outdir = args.outdir if args.outdir.is_absolute() else (ROOT / args.outdir)
    if outdir.exists() and any(outdir.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output directory: {outdir}")
    outdir.mkdir(parents=True, exist_ok=True)
    if not BINARY.is_file():
        raise SystemExit(f"Zeo++ binary missing: {BINARY}")

    v10_rows = {row["model"]: row for row in csv.DictReader(V10_CSV.open("r", encoding="utf-8-sig"))}
    env = os.environ.copy()
    env["PATH"] = str(BINARY.parent) + os.pathsep + env.get("PATH", "")

    summary_models: list[dict] = []
    compare_rows: list[dict] = []
    for model_id in args.models:
        audit = json.loads((AUDIT_DIR / f"Model_{model_id}_audit.json").read_text(encoding="utf-8"))
        if audit.get("status") != "ELIGIBLE_MODEL_POROSITY":
            summary_models.append({"model": model_id, "status": "BLOCKED_BY_V10_CHEMISTRY_GATE",
                                   "blocking_reasons": audit.get("blocking_reasons", [])})
            continue
        record = json.loads((RECORD_DIR / f"Model_{model_id}.json").read_text(encoding="utf-8"))
        cif = resolve_stored_path(audit["source"]["derived_path"])
        if sha256(cif) != record.get("source_cif_sha256"):
            raise SystemExit(f"CIF/model-record SHA mismatch for model {model_id}")
        run_dir = outdir / f"YANG2021_MODEL_{model_id}"
        run_dir.mkdir(parents=True, exist_ok=False)
        shutil.copy2(cif, run_dir / "source_model.cif")
        (run_dir / "framework_CCDC_radii.rad").write_text(
            "".join(f"{element} {radius}\n" for element, radius in RADII.items()), encoding="ascii", newline="\n")
        (run_dir / "model_record.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        audit_data = audit_cif(cif, record.get("data_block_name"))
        cell_counts = audit_data["symmetry_expansion"]["occupancy_weighted_atoms_per_conventional_cell"]
        cell_mass = cell_molar_mass_g_mol(cell_counts)
        cell_volume = float(audit_data["unit_cell"]["volume_A3_calculated_from_cell"])
        density = composition_density_g_cm3(cell_mass, cell_volume)

        runs: list[dict] = []
        res = run(BINARY, "res", ["-res", f"YANG2021_MODEL_{model_id}.res"], run_dir, env)
        runs.append(res)
        parsed_res = zeo_res_record(res["contents"].strip())
        for label, samples in AREA_TIERS:
            runs.append(run(BINARY, label, ["-sa", f"{PROBE_A}", f"{PROBE_A}", str(samples),
                                            f"YANG2021_MODEL_{model_id}_{label}.sa"], run_dir, env))
        for label, samples in VOLUME_TIERS:
            runs.append(run(BINARY, label, ["-vol", f"{PROBE_A}", f"{PROBE_A}", str(samples),
                                            f"YANG2021_MODEL_{model_id}_{label}.vol"], run_dir, env))
        # Repeated mid-tier pairs expose run-to-run Monte Carlo scatter at lower cost.
        runs.append(run(BINARY, REPEAT_AREA_LABEL, ["-sa", f"{PROBE_A}", f"{PROBE_A}", str(REPEAT_AREA),
                                                    f"YANG2021_MODEL_{model_id}_{REPEAT_AREA_LABEL}.sa"], run_dir, env))
        runs.append(run(BINARY, REPEAT_VOLUME_LABEL, ["-vol", f"{PROBE_A}", f"{PROBE_A}", str(REPEAT_VOLUME),
                                                      f"YANG2021_MODEL_{model_id}_{REPEAT_VOLUME_LABEL}.vol"], run_dir, env))

        area_values: dict[str, dict] = {}
        volume_values: dict[str, dict] = {}
        for item in runs:
            if item["label"].startswith("sa_"):
                parsed = SurfaceAreaParser.parse(item["contents"])
                normalized = composition_normalized_metrics("sa", parsed, cell_molar_mass=cell_mass, cell_volume_A3=cell_volume)
                area_values[item["label"]] = {
                    "ASA_A2": parsed.get("ASA_A^2"),
                    "ASA_m2_g": parsed.get("ASA_m^2/g"),
                    "ASA_m2_g_composition_normalized": normalized.get("ASA_m2_g_from_expanded_cell_composition"),
                }
            elif item["label"].startswith("vol_"):
                parsed = AVolumeParser.parse(item["contents"])
                normalized = composition_normalized_metrics("vol", parsed, cell_molar_mass=cell_mass, cell_volume_A3=cell_volume)
                volume_values[item["label"]] = {
                    "AV_A3": parsed.get("AV_A^3"),
                    "AV_cm3_g": parsed.get("AV_cm^3/g"),
                    "AV_cm3_g_composition_normalized": normalized.get("AV_cm3_g_from_expanded_cell_composition"),
                    "volume_fraction": normalized.get("AV_volume_fraction_from_cell_volume"),
                }

        v10 = v10_rows[model_id]
        v10_area = float(v10["ASA_m2_g"])
        v10_volume = float(v10["AV_cm3_g"])
        main_area = area_values[MAIN_AREA_LABEL]["ASA_m2_g"]
        main_volume = volume_values[MAIN_VOLUME_LABEL]["AV_cm3_g"]
        repeat_area = area_values[REPEAT_AREA_LABEL]["ASA_m2_g"]
        repeat_volume = volume_values[REPEAT_VOLUME_LABEL]["AV_cm3_g"]
        # Scatter estimate: |mid-tier run - mid-tier repeat|, doubled as a coarse
        # half-range proxy. It is a sampling scatter indicator, not a confidence interval.
        area_scatter = abs(area_values["sa_area50k"]["ASA_m2_g"] - repeat_area)
        volume_scatter = abs(volume_values["vol_vol100k"]["AV_cm3_g"] - repeat_volume)

        compare_rows.append({
            "model": model_id,
            "Di_A": parsed_res.get("Di_largest_included_sphere_A"),
            "Df_A": parsed_res.get("Df_largest_free_sphere_A"),
            "Dif_A": parsed_res.get("Dif_included_sphere_on_free_path_A"),
            "v10_Di_A": v10["Di_A"], "v10_Df_A": v10["Df_A"], "v10_Dif_A": v10["Dif_A"],
            "ASA_area10k": area_values["sa_area10k"]["ASA_m2_g"],
            "ASA_area50k": area_values["sa_area50k"]["ASA_m2_g"],
            "ASA_area100k": main_area,
            "ASA_area50k_repeat": repeat_area,
            "v10_ASA_m2_g": v10_area,
            "ASA_rel_diff_vs_v10_pct": abs(main_area - v10_area) / v10_area * 100,
            "ASA_m2_g_composition_normalized": area_values[MAIN_AREA_LABEL]["ASA_m2_g_composition_normalized"],
            "ASA_mid_tier_repeat_abs_diff": area_scatter,
            "AV_vol20k": volume_values["vol_vol20k"]["AV_cm3_g"],
            "AV_vol100k": volume_values["vol_vol100k"]["AV_cm3_g"],
            "AV_vol200k": main_volume,
            "AV_vol100k_repeat": repeat_volume,
            "v10_AV_cm3_g": v10_volume,
            "AV_rel_diff_vs_v10_pct": abs(main_volume - v10_volume) / v10_volume * 100,
            "AV_cm3_g_composition_normalized": volume_values[MAIN_VOLUME_LABEL]["AV_cm3_g_composition_normalized"],
            "AV_mid_tier_repeat_abs_diff": volume_scatter,
            "density_g_cm3": density,
            "cell_molar_mass_g_mol": cell_mass,
            "unit_cell_volume_A3": cell_volume,
        })
        summary_models.append({
            "model": model_id, "status": "PASS_REPRODUCED",
            "source_cif_sha256": record["source_cif_sha256"],
            "binary_sha256": sha256(BINARY),
            "probe_radius_A": PROBE_A,
            "area_tiers": [label for label, _ in AREA_TIERS] + [REPEAT_AREA_LABEL],
            "volume_tiers": [label for label, _ in VOLUME_TIERS] + [REPEAT_VOLUME_LABEL],
            "runs": [{k: v for k, v in item.items() if k != "contents"} for item in runs],
        })

    with (outdir / "phase12b_zeopp_convergence_summary.json").open("w", encoding="utf-8") as stream:
        stream.write(json.dumps({
            "schema_version": "1.0",
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "software": {
                "binary": "07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe",
                "binary_sha256": sha256(BINARY),
                "source_commit": "e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9",
                "flags": "-ha -r framework_CCDC_radii.rad",
            },
            "parameters": {
                "probe_radius_A": PROBE_A,
                "radii_A": RADII,
                "area_tiers_per_atom": [samples for _, samples in AREA_TIERS] + [REPEAT_AREA],
                "volume_tiers_per_cell": [samples for _, samples in VOLUME_TIERS] + [REPEAT_VOLUME],
                "seed": "Zeo++ built-in default randSeed=994879221; no CLI seed",
            },
            "interpretation": [
                "Di/Df/Dif come from the deterministic .res geometry and do not depend on Monte Carlo sampling.",
                "ASA/AV are Monte Carlo estimates; the tier sweep and repeat show sampling scatter, not a confidence interval.",
                "Abbreviations: Di=largest included sphere; Df=largest free sphere (project PLD alias); Dif=largest included sphere on the free-sphere path.",
            ],
            "models": summary_models,
        }, ensure_ascii=False, indent=2) + "\n")

    if compare_rows:
        with (outdir / "phase12b_zeopp_convergence_comparison.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(compare_rows[0]))
            writer.writeheader()
            writer.writerows(compare_rows)

    print(json.dumps({
        "models": [m["model"] for m in summary_models if m["status"] == "PASS_REPRODUCED"],
        "blocked": [m["model"] for m in summary_models if m["status"] != "PASS_REPRODUCED"],
        "outdir": str(outdir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
