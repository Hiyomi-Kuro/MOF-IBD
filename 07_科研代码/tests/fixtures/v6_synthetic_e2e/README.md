# V6 end-to-end synthetic fixture

**SYNTHETIC_TEST_ONLY — no row in this folder is an experiment or analytical-method result.**

The fixture covers a declared hemihydrate input, assay correction, a five-level peak-area calibration, direct solid extraction, phase-resolved parent-UPA accounting, unit normalization across µg/mg and mL/L, a below-LOQ stream, and a serial-sampling series with zero-reported and below-LOD values. It is isolated under `tests/fixtures`; do not copy its values into the blank experimental workbooks or DOE response table.

`expected_results.json` contains benchmark values calculated independently from the listed constants using decimal arithmetic. The integration harness reads those fixed values and checks them against the analysis engine within the explicit absolute tolerances in that file. The example QC window and calibration threshold exist only to verify program flow; they are not method-validation acceptance criteria.
