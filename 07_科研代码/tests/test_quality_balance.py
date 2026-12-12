"""Synthetic-only unit fixtures for UPA mass-balance arithmetic.

Every numeric value in this file is invented for software verification. These
fixtures are not laboratory observations and must never be copied into result
tables or used as research evidence.
"""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.quality_balance import (  # noqa: E402
    QualityBalanceError,
    UPA_ANHYDROUS_MW_G_MOL,
    UPA_HEMIHYDRATE_MW_G_MOL,
    analyze_quality_balance,
)


class SyntheticMassBalanceTests(unittest.TestCase):
    """All cases are synthetic calculations; no experiment data are included."""

    FRACTIONS = ["solid", "supernatant", "wash_01", "precipitate", "filter_rinse", "vessel_rinse"]
    AMOUNTS_MG = [6.0, 3.0, 0.5, 0.1, 0.2, 0.2]

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.samples = self.root / "samples.csv"
        self.measurements = self.root / "measurements.csv"
        self.calibration = self.root / "calibration.csv"
        self._write_base()

    @staticmethod
    def write_rows(path: Path, headers: tuple[str, ...], rows: list[dict[str, str]]) -> None:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

    def _write_base(self, *, drug_form="free_base", assay_basis="drug_form", expected_analytes="UPA"):
        sample_row = {
            "sample_id": "SYNTHETIC_001", "batch_id": "SYNTHETIC_BATCH_A",
            "material": "SYNTHETIC_MOF", "process_replicate": "R1",
            "initial_mass_mg": "10", "drug_form": drug_form,
            "assay_fraction": "1", "assay_basis": assay_basis,
            "initial_mass_sd_mg": "0.01", "assay_fraction_sd": "0.005",
            "carrier_mass_mg": "10", "carrier_mass_sd_mg": "0.02",
            "carrier_mass_basis": "dry",
            "curve_id": "SYNTHETIC_CURVE", "expected_fraction_ids": ";".join(self.FRACTIONS),
            "expected_analytes": expected_analytes,
        }
        headers = (
            "sample_id", "batch_id", "material", "process_replicate", "initial_mass_mg",
            "drug_form", "assay_fraction", "assay_basis", "initial_mass_sd_mg",
            "assay_fraction_sd", "carrier_mass_mg", "carrier_mass_sd_mg", "carrier_mass_basis",
            "curve_id", "expected_fraction_ids", "expected_analytes",
        )
        self.write_rows(self.samples, headers, [sample_row])
        observation_headers = (
            "sample_id", "fraction_id", "fraction_class", "analyte", "analyte_role",
            "quantitation_basis", "measurement_status", "technical_replicate_id",
            "concentration_value", "concentration_unit", "concentration_sd", "peak_area",
            "area_sd", "dilution_factor", "dilution_factor_sd", "fraction_volume_ml",
            "fraction_volume_sd_ml", "loq_value", "loq_unit", "upa_equivalent_factor", "quality_note",
        )
        classes = ["bound_solid", "supernatant", "wash", "precipitate", "filter_rinse", "vessel_rinse"]
        rows = []
        for fraction_id, fraction_class, amount in zip(self.FRACTIONS, classes, self.AMOUNTS_MG):
            rows.append({
                "sample_id": "SYNTHETIC_001", "fraction_id": fraction_id,
                "fraction_class": fraction_class, "analyte": "UPA", "analyte_role": "parent",
                "quantitation_basis": "concentration", "measurement_status": "measured",
                "technical_replicate_id": "T1", "concentration_value": str(amount),
                "concentration_unit": "mg/mL", "concentration_sd": "0.01" if fraction_id == "solid" else "",
                "peak_area": "", "area_sd": "", "dilution_factor": "1",
                "dilution_factor_sd": "0.01" if fraction_id == "solid" else "",
                "fraction_volume_ml": "1", "fraction_volume_sd_ml": "0.02" if fraction_id == "solid" else "",
                "loq_value": "0.001", "loq_unit": "mg/mL", "upa_equivalent_factor": "1",
                "quality_note": "SYNTHETIC FIXTURE ONLY",
            })
        self.write_rows(self.measurements, observation_headers, rows)
        self.write_rows(self.calibration, (
            "curve_id", "analyte", "concentration_value", "concentration_unit", "peak_area", "standard_replicate_id",
        ), [])

    def test_synthetic_streams_conserve_input_and_calculate_direct_ee_dl(self):
        result = analyze_quality_balance(self.samples, self.measurements)
        row = result.sample_results[0]
        self.assertAlmostEqual(row["initial_upa_equivalent_mg"], 10.0)
        self.assertAlmostEqual(row["measured_output_upa_equivalent_mg"], 10.0)
        self.assertAlmostEqual(row["mass_balance_percent"], 100.0)
        self.assertAlmostEqual(row["ee_parent_percent"], 60.0)
        self.assertAlmostEqual(row["dl_parent_percent"], 37.5)
        self.assertEqual(row["closure_window_status"], "NOT_ASSESSED")

    def test_hemihydrate_is_converted_to_free_base_equivalent(self):
        self._write_base(drug_form="hemihydrate", assay_basis="drug_form")
        row = analyze_quality_balance(self.samples, self.measurements).sample_results[0]
        expected = UPA_ANHYDROUS_MW_G_MOL / UPA_HEMIHYDRATE_MW_G_MOL
        self.assertAlmostEqual(row["hemihydrate_to_free_base_factor"], expected)
        self.assertAlmostEqual(row["initial_upa_equivalent_mg"], 10.0 * expected)

    def test_degradant_can_be_added_only_with_explicit_parent_equivalence(self):
        sample_headers = (
            "sample_id", "batch_id", "material", "process_replicate", "initial_mass_mg",
            "drug_form", "assay_fraction", "assay_basis", "initial_mass_sd_mg",
            "assay_fraction_sd", "carrier_mass_mg", "carrier_mass_sd_mg", "carrier_mass_basis",
            "curve_id", "expected_fraction_ids", "expected_analytes",
        )
        sample = {
            "sample_id": "SYNTHETIC_001", "batch_id": "SYNTHETIC_BATCH_A", "material": "SYNTHETIC_MOF",
            "process_replicate": "R1", "initial_mass_mg": "10", "drug_form": "free_base",
            "assay_fraction": "1", "assay_basis": "drug_form", "initial_mass_sd_mg": "",
            "assay_fraction_sd": "", "carrier_mass_mg": "10", "carrier_mass_sd_mg": "",
            "carrier_mass_basis": "dry",
            "curve_id": "SYNTHETIC_CURVE", "expected_fraction_ids": "solid",
            "expected_analytes": "UPA;DP1",
        }
        self.write_rows(self.samples, sample_headers, [sample])
        measurement_headers = (
            "sample_id", "fraction_id", "fraction_class", "analyte", "analyte_role",
            "quantitation_basis", "measurement_status", "technical_replicate_id",
            "concentration_value", "concentration_unit", "concentration_sd", "peak_area",
            "area_sd", "dilution_factor", "dilution_factor_sd", "fraction_volume_ml",
            "fraction_volume_sd_ml", "loq_value", "loq_unit", "upa_equivalent_factor", "quality_note",
        )
        rows = []
        for analyte, role, value, factor in (("UPA", "parent", "6", "1"), ("DP1", "degradant", "2", "0.5")):
            rows.append({
                "sample_id": "SYNTHETIC_001", "fraction_id": "solid", "fraction_class": "bound_solid",
                "analyte": analyte, "analyte_role": role, "quantitation_basis": "concentration",
                "measurement_status": "measured", "technical_replicate_id": "T1",
                "concentration_value": value, "concentration_unit": "mg/mL", "concentration_sd": "",
                "peak_area": "", "area_sd": "", "dilution_factor": "1", "dilution_factor_sd": "",
                "fraction_volume_ml": "1", "fraction_volume_sd_ml": "", "loq_value": "0.001",
                "loq_unit": "mg/mL", "upa_equivalent_factor": factor, "quality_note": "SYNTHETIC FIXTURE ONLY",
            })
        self.write_rows(self.measurements, measurement_headers, rows)
        row = analyze_quality_balance(self.samples, self.measurements).sample_results[0]
        self.assertAlmostEqual(row["measured_output_upa_equivalent_mg"], 7.0)
        self.assertAlmostEqual(row["bound_degradants_upa_equivalent_mg"], 1.0)
        self.assertAlmostEqual(row["ee_parent_percent"], 60.0)

    def test_below_loq_is_reported_as_an_interval_not_zero(self):
        with self.measurements.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        target = next(row for row in rows if row["fraction_id"] == "filter_rinse")
        target.update({
            "measurement_status": "below_loq", "concentration_value": "", "peak_area": "",
            "loq_value": "0.1",
        })
        headers = tuple(rows[0].keys())
        self.write_rows(self.measurements, headers, rows)
        row = analyze_quality_balance(self.samples, self.measurements).sample_results[0]
        self.assertIsNone(row["mass_balance_percent"])
        self.assertEqual(row["mass_balance_status"], "CENSORED_INTERVAL")
        self.assertAlmostEqual(row["mass_balance_lower_percent"], 98.0)
        self.assertAlmostEqual(row["mass_balance_upper_percent"], 99.0)

    def test_first_order_uncertainty_is_propagated_when_all_sd_terms_exist(self):
        row = analyze_quality_balance(self.samples, self.measurements).sample_results[0]
        self.assertIsNotNone(row["initial_upa_equivalent_sd_mg"])
        self.assertIsNotNone(row["ee_parent_sd_percent"])
        self.assertIsNotNone(row["dl_parent_sd_percent"])

    def test_sample_peak_area_uses_supplied_standard_curve_without_extrapolation(self):
        with self.measurements.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        target = next(row for row in rows if row["fraction_id"] == "solid")
        target.update({"quantitation_basis": "peak_area", "concentration_value": "", "concentration_unit": "", "peak_area": "130"})
        self.write_rows(self.measurements, tuple(rows[0].keys()), rows)
        curve_rows = []
        for index, concentration in enumerate((0.001, 0.002, 0.003, 0.004, 0.005), start=1):
            curve_rows.append({
                "curve_id": "SYNTHETIC_CURVE", "analyte": "UPA", "concentration_value": str(concentration),
                "concentration_unit": "mg/mL", "peak_area": str(10000 * concentration + 100),
                "standard_replicate_id": f"STD{index}",
            })
        self.write_rows(self.calibration, tuple(curve_rows[0].keys()), curve_rows)
        result = analyze_quality_balance(self.samples, self.measurements, self.calibration)
        self.assertAlmostEqual(result.fraction_results[0]["upa_equivalent_mg"], 0.003)
        self.assertAlmostEqual(result.calibration_results[0]["r_squared_descriptive_only"], 1.0)

    def test_empty_or_missing_expected_measurements_are_refused(self):
        self.write_rows(self.measurements, (
            "sample_id", "fraction_id", "fraction_class", "analyte", "analyte_role",
            "quantitation_basis", "measurement_status", "technical_replicate_id",
            "concentration_value", "concentration_unit", "concentration_sd", "peak_area",
            "area_sd", "dilution_factor", "dilution_factor_sd", "fraction_volume_ml",
            "fraction_volume_sd_ml", "loq_value", "loq_unit", "upa_equivalent_factor", "quality_note",
        ), [])
        with self.assertRaisesRegex(QualityBalanceError, "未测"):
            analyze_quality_balance(self.samples, self.measurements)
        self._write_base()
        with self.measurements.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.write_rows(self.measurements, tuple(rows[0].keys()), rows[:-1])
        with self.assertRaisesRegex(QualityBalanceError, "required fraction/analyte records"):
            analyze_quality_balance(self.samples, self.measurements)


if __name__ == "__main__":
    unittest.main(verbosity=2)

