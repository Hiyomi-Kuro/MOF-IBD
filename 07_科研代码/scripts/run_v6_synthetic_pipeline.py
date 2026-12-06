#!/usr/bin/env python3
"""Run the isolated V6 SYNTHETIC_TEST_ONLY end-to-end data exercise."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "07_科研代码"
FIXTURE = CODE / "tests" / "fixtures" / "v6_synthetic_e2e"
sys.path.insert(0, str(CODE / "src"))

from mof_ibd.quality_balance import analyze_quality_balance, write_analysis  # noqa: E402
from mof_ibd.serial_sampling import correct_serial_sampling  # noqa: E402


INPUT_NAMES = (
    "samples_SYNTHETIC_TEST_ONLY.csv",
    "calibration_SYNTHETIC_TEST_ONLY.csv",
    "measurements_SYNTHETIC_TEST_ONLY.csv",
    "serial_sampling_SYNTHETIC_TEST_ONLY.csv",
    "expected_results.json",
)


class ValidationMismatch(RuntimeError):
    """Raised if the observed pipeline result misses an independent benchmark."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _assert_close(name: str, observed: float | None, expected: float, tolerance: float) -> dict[str, Any]:
    if observed is None or not math.isfinite(observed):
        raise ValidationMismatch(f"{name}: expected finite {expected}, got {observed!r}")
    error = abs(observed - expected)
    if error > tolerance:
        raise ValidationMismatch(
            f"{name}: observed {observed:.15g}, expected {expected:.15g}; "
            f"absolute error {error:.6g} exceeds {tolerance:.6g}"
        )
    return {"name": name, "observed": observed, "expected": expected, "absolute_error": error, "tolerance": tolerance}


def _read_dict_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("status\nNO_ROWS\n", encoding="utf-8")
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run_demo(output_dir: Path, *, overwrite: bool = False) -> dict[str, Any]:
    """Run calculations, QC, and fixed independent benchmark checks."""
    output_dir = output_dir.resolve()
    if output_dir.exists() and any(output_dir.iterdir()) and not overwrite:
        raise FileExistsError(f"refusing to overwrite nonempty output directory: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    expected = json.loads((FIXTURE / "expected_results.json").read_text(encoding="utf-8"))
    tolerance = float(expected["absolute_tolerance"])
    if expected.get("evidence_label") != "SYNTHETIC_TEST_ONLY":
        raise ValidationMismatch("expected-results fixture is missing its synthetic-only label")

    analysis = analyze_quality_balance(
        FIXTURE / "samples_SYNTHETIC_TEST_ONLY.csv",
        FIXTURE / "measurements_SYNTHETIC_TEST_ONLY.csv",
        FIXTURE / "calibration_SYNTHETIC_TEST_ONLY.csv",
        closure_min=95.0,
        closure_max=102.0,
        min_r_squared=0.995,
    )
    sample = analysis.sample_results[0]
    calibration = analysis.calibration_results[0]
    expected_mass = expected["mass_balance"]
    expected_curve = expected["calibration"]
    checks = [
        _assert_close("initial_upa_free_base_equivalent_mg", sample["initial_upa_equivalent_mg"], expected_mass["initial_upa_free_base_equivalent_mg"], tolerance),
        _assert_close("quantified_output_lower_mg", sample["mass_balance_lower_percent"] * sample["initial_upa_equivalent_mg"] / 100.0, expected_mass["quantified_output_lower_mg"], tolerance),
        _assert_close("censored_output_upper_mg", sample["mass_balance_upper_percent"] * sample["initial_upa_equivalent_mg"] / 100.0, expected_mass["censored_output_upper_mg"], tolerance),
        _assert_close("mass_balance_percent_lower", sample["mass_balance_lower_percent"], expected_mass["percent_lower"], tolerance),
        _assert_close("mass_balance_percent_upper", sample["mass_balance_upper_percent"], expected_mass["percent_upper"], tolerance),
        _assert_close("direct_solid_extract_ee_percent", sample["ee_parent_percent"], expected_mass["direct_solid_extract_ee_percent"], tolerance),
        _assert_close("direct_solid_extract_dl_percent", sample["dl_parent_percent"], expected_mass["direct_solid_extract_dl_percent"], tolerance),
        _assert_close("calibration_slope_area_per_mg_ml", calibration["slope_area_per_mg_ml"], expected_curve["slope_area_per_mg_ml"], tolerance),
        _assert_close("calibration_intercept_area", calibration["intercept_area"], expected_curve["intercept_area"], tolerance),
        _assert_close("calibration_r_squared", calibration["r_squared_descriptive_only"], expected_curve["r_squared"], tolerance),
    ]
    check_concentration = (48100.0 - calibration["intercept_area"]) / calibration["slope_area_per_mg_ml"]
    checks.append(_assert_close("peak_area_48100_concentration_mg_ml", check_concentration, expected_curve["peak_area_48100_concentration_mg_ml"], tolerance))

    serial_rows = correct_serial_sampling(_read_dict_rows(FIXTURE / "serial_sampling_SYNTHETIC_TEST_ONLY.csv"))
    expected_serial = expected["serial_sampling"]
    for row in serial_rows:
        point = row["timepoint_id"]
        checks.append(_assert_close(f"{point}_cumulative_release_lower_mg", float(row["cumulative_net_released_upa_lower_mg"]), expected_serial[f"{point}_cumulative_release_lower_mg"], tolerance))
        checks.append(_assert_close(f"{point}_cumulative_release_upper_mg", float(row["cumulative_net_released_upa_upper_mg"]), expected_serial[f"{point}_cumulative_release_upper_mg"], tolerance))
    checks.append(_assert_close("T2_volume_balance_delta_ml", float(serial_rows[2]["volume_balance_delta_ml"]), expected_serial["T2_volume_balance_delta_ml"], tolerance))

    calibration_status = calibration["acceptance_status"]
    closure_status = sample["closure_window_status"]
    result_status = "PASS_SYNTHETIC_PIPELINE_ONLY" if (
        calibration_status == "WITHIN_CONFIGURED_THRESHOLD"
        and closure_status == "WITHIN_WINDOW"
        and sample["mass_balance_status"] == "CENSORED_INTERVAL"
        and sample["ee_status"] == "DIRECT_SOLID_EXTRACT"
        and sample["dl_status"] == "DIRECT_SOLID_EXTRACT"
        and sample["declared_fraction_n"] == 6
        and len(analysis.fraction_results) == 6
    ) else "FAIL_SYNTHETIC_PIPELINE_ONLY"
    if result_status.startswith("FAIL"):
        raise ValidationMismatch("synthetic quality gates did not produce the expected result classification")

    if any((output_dir / name).exists() for name in ("quality_balance_sample_results.csv", "serial_sampling_SYNTHETIC_TEST_ONLY.csv", "v6_synthetic_pipeline_report.md", "v6_synthetic_pipeline_validation.json")):
        if not overwrite:
            raise FileExistsError(f"refusing to overwrite existing generated outputs in {output_dir}")
    write_analysis(analysis, output_dir, overwrite=overwrite)
    _write_rows(output_dir / "serial_sampling_SYNTHETIC_TEST_ONLY.csv", serial_rows)

    source_hashes = {name: _sha256(FIXTURE / name) for name in INPUT_NAMES}
    source_hashes["run_v6_synthetic_pipeline.py"] = _sha256(Path(__file__))
    report = {
        "evidence_label": "SYNTHETIC_TEST_ONLY",
        "pipeline_status": result_status,
        "calibration_status": calibration_status,
        "mass_balance_status": sample["mass_balance_status"],
        "closure_window_status": closure_status,
        "qc_policy": "Fixture-only thresholds: calibration R² >= 0.995 and interval mass balance within 95-102%; not validated assay acceptance limits.",
        "sample_id": sample["sample_id"],
        "checks": checks,
        "fixture_sha256": source_hashes,
        "expected_values_source": expected["method"],
        "limitations": [
            "Synthetic data exercise validates data plumbing and arithmetic only.",
            "No laboratory observation, analytical-method validation, material loading result, or release claim is represented.",
            "The closure window and calibration threshold are software-fixture values, not project acceptance criteria.",
        ],
    }
    (output_dir / "v6_synthetic_pipeline_validation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    checks_md = "\n".join(
        f"| {check['name']} | {check['observed']:.12g} | {check['expected']:.12g} | {check['absolute_error']:.3g} | {check['tolerance']:.3g} |"
        for check in checks
    )
    markdown = f"""# V6 synthetic end-to-end pipeline report

**Evidence label: SYNTHETIC_TEST_ONLY. Status: {result_status}.**

This exercise processed synthetic peak areas and phase records through calibration, unit normalization, hemihydrate-to-free-base conversion, phase-resolved parent-UPA balance, direct solid extraction EE/DL, serial aliquot/replacement correction, censored-result handling, QC and an output classification. It contains no experimental result.

## QC result

- Calibration: `{calibration_status}` under a fixture-only R² threshold of 0.995.
- Mass balance: `{sample['mass_balance_status']}`; interval closure `{closure_status}` under fixture-only limits 95–102%.
- Direct solid extraction: EE `{sample['ee_parent_percent']:.6g}%`; DL `{sample['dl_parent_percent']:.6g}%`.
- Serial records: `{len(serial_rows)}` timepoints; the final point is explicitly below LOD and remains an interval.
- Checks against fixed Decimal benchmark values: {len(checks)}/{len(checks)} within absolute tolerance {tolerance:g}.

The example QC thresholds do not validate the future HPLC/LC-MS method. A real run still requires project-defined limits derived from method development and the approved protocol.

## Independent benchmark checks

| Quantity | Observed | Expected | Absolute error | Tolerance |
|---|---:|---:|---:|---:|
{checks_md}

## Provenance

The checked input files and this script are SHA-256 indexed in `v6_synthetic_pipeline_validation.json`. All source data and generated output remain under `tests/fixtures/v6_synthetic_e2e`; the real experiment templates and DOE response table were not inputs and remain unfilled.
"""
    (output_dir / "v6_synthetic_pipeline_report.md").write_text(markdown, encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, default=FIXTURE / "generated")
    parser.add_argument("--overwrite", action="store_true", help="replace only outputs in the chosen generated-test directory")
    args = parser.parse_args(argv)
    try:
        result = run_demo(args.outdir, overwrite=args.overwrite)
    except (OSError, ValueError, ValidationMismatch) as exc:
        print(f"SYNTHETIC_TEST_ONLY validation failed: {exc}", file=sys.stderr)
        return 2
    print(f"{result['pipeline_status']}: {args.outdir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
