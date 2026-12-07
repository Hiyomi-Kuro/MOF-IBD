# V6 synthetic end-to-end pipeline report

**Evidence label: SYNTHETIC_TEST_ONLY. Status: PASS_SYNTHETIC_PIPELINE_ONLY.**

This exercise processed synthetic peak areas and phase records through calibration, unit normalization, hemihydrate-to-free-base conversion, phase-resolved parent-UPA balance, direct solid extraction EE/DL, serial aliquot/replacement correction, censored-result handling, QC and an output classification. It contains no experimental result.

## QC result

- Calibration: `WITHIN_CONFIGURED_THRESHOLD` under a fixture-only R² threshold of 0.995.
- Mass balance: `CENSORED_INTERVAL`; interval closure `WITHIN_WINDOW` under fixture-only limits 95–102%.
- Direct solid extraction: EE `62.6731%`; DL `23.0769%`.
- Serial records: `3` timepoints; the final point is explicitly below LOD and remains an interval.
- Checks against fixed Decimal benchmark values: 18/18 within absolute tolerance 1e-08.

The example QC thresholds do not validate the future HPLC/LC-MS method. A real run still requires project-defined limits derived from method development and the approved protocol.

## Independent benchmark checks

| Quantity | Observed | Expected | Absolute error | Tolerance |
|---|---:|---:|---:|---:|
| initial_upa_free_base_equivalent_mg | 19.1469721095 | 19.1469721095 | 0 | 1e-08 |
| quantified_output_lower_mg | 18.9 | 18.9 | 0 | 1e-08 |
| censored_output_upper_mg | 18.90001 | 18.90001 | 0 | 1e-08 |
| mass_balance_percent_lower | 98.710124462 | 98.710124462 | 1.42e-14 | 1e-08 |
| mass_balance_percent_upper | 98.7101766896 | 98.7101766896 | 1.42e-14 | 1e-08 |
| direct_solid_extract_ee_percent | 62.6730948965 | 62.6730948965 | 0 | 1e-08 |
| direct_solid_extract_dl_percent | 23.0769230769 | 23.0769230769 | 0 | 1e-08 |
| calibration_slope_area_per_mg_ml | 2000000 | 2000000 | 0 | 1e-08 |
| calibration_intercept_area | 100 | 100 | 0 | 1e-08 |
| calibration_r_squared | 1 | 1 | 0 | 1e-08 |
| peak_area_48100_concentration_mg_ml | 0.024 | 0.024 | 0 | 1e-08 |
| T0_cumulative_release_lower_mg | 0 | 0 | 0 | 1e-08 |
| T0_cumulative_release_upper_mg | 1e-05 | 1e-05 | 1.69e-21 | 1e-08 |
| T1_cumulative_release_lower_mg | 0.2 | 0.2 | 0 | 1e-08 |
| T1_cumulative_release_upper_mg | 0.2 | 0.2 | 0 | 1e-08 |
| T2_cumulative_release_lower_mg | 0.0019999 | 0.0019999 | 0 | 1e-08 |
| T2_cumulative_release_upper_mg | 0.0020199 | 0.0020199 | 4.34e-19 | 1e-08 |
| T2_volume_balance_delta_ml | 0 | 0 | 0 | 1e-08 |

## Provenance

The checked input files and this script are SHA-256 indexed in `v6_synthetic_pipeline_validation.json`. All source data and generated output remain under `tests/fixtures/v6_synthetic_e2e`; the real experiment templates and DOE response table were not inputs and remain unfilled.
