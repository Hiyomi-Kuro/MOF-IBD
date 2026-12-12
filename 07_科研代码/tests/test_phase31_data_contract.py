"""SYNTHETIC_TEST_ONLY regression tests for the Phase 31 data contract.

Every identifier, mass, concentration, recovery fraction and approval record in
this file is invented for software verification. None of it is a laboratory
observation, a material batch, a CoA, or a method-validation result.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

from mof_ibd.experiment_bundle import (  # noqa: E402
    ExperimentBundleError,
    build_sample_id,
    build_sample_id_v12,
    ingest_experiment_bundle,
)
from mof_ibd.quality_balance import (  # noqa: E402
    QualityBalanceError,
    analyze_quality_balance,
    validate_independent_units,
)

FRACTIONS = [
    ("bound_solid", "bound_solid", 6.0),
    ("supernatant", "supernatant", 3.0),
    ("wash_01", "wash", 0.5),
    ("precipitate", "precipitate", 0.1),
    ("filter_rinse", "filter_rinse", 0.2),
    ("vessel_rinse", "vessel_rinse", 0.2),
]
SAMPLE_HEADERS = (
    "sample_id", "batch_id", "material", "process_replicate", "initial_mass_mg",
    "initial_mass_unit", "drug_form", "assay_fraction", "assay_basis",
    "initial_mass_sd_mg", "initial_mass_sd_unit", "assay_fraction_sd",
    "carrier_mass_mg", "carrier_mass_unit", "carrier_mass_sd_mg", "carrier_mass_sd_unit",
    "curve_id", "expected_fraction_ids", "expected_analytes",
    "material_batch_id", "group_id", "timepoint_id", "independent_unit_id", "carrier_mass_basis",
)
MEASUREMENT_HEADERS = (
    "sample_id", "fraction_id", "fraction_class", "analyte", "analyte_role",
    "quantitation_basis", "measurement_status", "technical_replicate_id",
    "concentration_value", "concentration_unit", "concentration_sd", "peak_area",
    "area_sd", "dilution_factor", "dilution_factor_sd", "fraction_volume_ml",
    "fraction_volume_sd_ml", "loq_value", "loq_unit", "upa_equivalent_factor",
    "quality_note", "raw_measured_value", "recovery_correction_id",
)


def write_rows(path: Path, headers: tuple[str, ...] | list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def sample_row(
    sample_id: str, *, group: str | None = "FREE_UPA", timepoint: str | None = "T0",
    unit: str | None = "UNIT_1", material_batch: str | None = "MB1",
    batch: str = "B1", material: str = "SYNTHETIC_MATERIAL",
    carrier_basis: str | None = "dry", carrier_mass: str = "10",
) -> dict:
    row = {
        "sample_id": sample_id, "batch_id": batch, "material": material,
        "process_replicate": "R1", "initial_mass_mg": "10", "initial_mass_unit": "mg",
        "drug_form": "free_base", "assay_fraction": "1", "assay_basis": "drug_form",
        "initial_mass_sd_mg": "0.01", "initial_mass_sd_unit": "mg", "assay_fraction_sd": "0.005",
        "carrier_mass_mg": carrier_mass, "carrier_mass_unit": "mg",
        "carrier_mass_sd_mg": "0.02", "carrier_mass_sd_unit": "mg",
        "curve_id": "", "expected_fraction_ids": ";".join(f[0] for f in FRACTIONS),
        "expected_analytes": "UPA", "material_batch_id": material_batch,
        "group_id": group, "timepoint_id": timepoint, "independent_unit_id": unit,
        "carrier_mass_basis": carrier_basis,
    }
    return row


def measurement_rows(sample_id: str, *, replicates: int = 1, concentration: dict[str, float] | None = None) -> list[dict]:
    concentrations = concentration or {fraction: amount for fraction, _, amount in FRACTIONS}
    rows = []
    for fraction_id, fraction_class, _ in FRACTIONS:
        for index in range(1, replicates + 1):
            rows.append({
                "sample_id": sample_id, "fraction_id": fraction_id,
                "fraction_class": fraction_class, "analyte": "UPA", "analyte_role": "parent",
                "quantitation_basis": "concentration", "measurement_status": "measured",
                "technical_replicate_id": f"T{index}",
                "concentration_value": str(concentrations[fraction_id]),
                "concentration_unit": "mg/mL", "concentration_sd": "0.01",
                "peak_area": "", "area_sd": "", "dilution_factor": "1",
                "dilution_factor_sd": "0.01", "fraction_volume_ml": "1",
                "fraction_volume_sd_ml": "0.02", "loq_value": "0.001", "loq_unit": "mg/mL",
                "upa_equivalent_factor": "1", "quality_note": "SYNTHETIC_TEST_ONLY",
                "raw_measured_value": "", "recovery_correction_id": "",
            })
    return rows


class SyntheticQualityBalanceStatisticsTests(unittest.TestCase):
    """Statistical isolation and dry-basis DL behaviour at the CSV core."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mofibd_p31_qb_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.samples = self.root / "samples.csv"
        self.measurements = self.root / "measurements.csv"

    def run_case(self, samples: list[dict], measurements: list[dict]):
        write_rows(self.samples, SAMPLE_HEADERS, samples)
        write_rows(self.measurements, MEASUREMENT_HEADERS, measurements)
        return analyze_quality_balance(self.samples, self.measurements)

    def stats(self, result, metric="mass_balance_percent"):
        return [row for row in result.batch_statistics if row["metric"] == metric]

    def test_groups_sharing_material_and_batch_are_never_pooled(self):
        samples = [
            sample_row("S1", group="FREE_UPA", unit="UNIT_1"),
            sample_row("S2", group="LOAD_GCDK", unit="UNIT_2"),
        ]
        measurements = measurement_rows("S1") + measurement_rows("S2")
        result = self.run_case(samples, measurements)
        rows = self.stats(result)
        self.assertEqual({row["group_id"] for row in rows}, {"FREE_UPA", "LOAD_GCDK"})
        self.assertTrue(all(row["independent_unit_n"] == 1 for row in rows))
        self.assertTrue(all(row["status"] == "DESCRIPTIVE_SINGLE_INDEPENDENT_UNIT" for row in rows))

    def test_timepoints_are_statistically_isolated(self):
        samples = [
            sample_row("S1", timepoint="T0", unit="UNIT_1"),
            sample_row("S2", timepoint="T24", unit="UNIT_1"),
        ]
        measurements = measurement_rows("S1") + measurement_rows("S2")
        result = self.run_case(samples, measurements)
        rows = self.stats(result)
        self.assertEqual({row["timepoint_id"] for row in rows}, {"T0", "T24"})
        self.assertTrue(all(row["independent_unit_n"] == 1 for row in rows))

    def test_same_unit_two_timepoints_does_not_inflate_n(self):
        samples = [
            sample_row("S1", timepoint="T0", unit="UNIT_1"),
            sample_row("S2", timepoint="T24", unit="UNIT_1"),
        ]
        result = self.run_case(samples, measurement_rows("S1") + measurement_rows("S2"))
        self.assertEqual(sum(row["independent_unit_n"] for row in self.stats(result)), 2)
        self.assertNotIn(2, [row["independent_unit_n"] for row in self.stats(result)])

    def test_technical_replicates_do_not_increase_independent_n(self):
        samples = [sample_row("S1")]
        result = self.run_case(samples, measurement_rows("S1", replicates=3))
        rows = self.stats(result)
        self.assertTrue(all(row["independent_unit_n"] == 1 for row in rows))
        self.assertTrue(all(row["sample_n"] == 1 for row in rows))
        self.assertTrue(all(row["technical_replicate_n"] == 3 for row in result.fraction_results))

    def test_two_independent_units_are_counted_not_sample_ids(self):
        samples = [sample_row("S1", unit="UNIT_1"), sample_row("S2", unit="UNIT_2")]
        result = self.run_case(samples, measurement_rows("S1") + measurement_rows("S2"))
        rows = self.stats(result)
        self.assertTrue(all(row["independent_unit_n"] == 2 for row in rows))
        self.assertTrue(all(row["status"] == "CALCULATED" for row in rows))

    def test_different_material_batches_are_not_merged(self):
        samples = [
            sample_row("S1", material_batch="MB1", batch="B1", unit="UNIT_1"),
            sample_row("S2", material_batch="MB2", batch="B2", unit="UNIT_2"),
        ]
        result = self.run_case(samples, measurement_rows("S1") + measurement_rows("S2"))
        rows = self.stats(result)
        self.assertEqual({row["material_batch_id"] for row in rows}, {"MB1", "MB2"})
        self.assertEqual({row["batch_id"] for row in rows}, {"B1", "B2"})

    def test_duplicate_unit_and_timepoint_fails_closed(self):
        samples = [sample_row("S1", unit="UNIT_1"), sample_row("S2", unit="UNIT_1")]
        with self.assertRaisesRegex(QualityBalanceError, "more than one sample at timepoint"):
            self.run_case(samples, measurement_rows("S1") + measurement_rows("S2"))

    def test_conflicting_unit_identity_fails_closed(self):
        samples = [sample_row("S1", unit="UNIT_1", batch="B1"), sample_row("S2", unit="UNIT_1", batch="B2", timepoint="T24")]
        with self.assertRaisesRegex(QualityBalanceError, "conflicting material/batch/group/replicate"):
            self.run_case(samples, measurement_rows("S1") + measurement_rows("S2"))

    def test_missing_design_fields_disable_statistics_instead_of_pooling(self):
        samples = [sample_row("S1", group=None, timepoint=None, unit=None, material_batch=None)]
        result = self.run_case(samples, measurement_rows("S1"))
        rows = self.stats(result)
        self.assertTrue(all(row["mean"] is None for row in rows))
        self.assertTrue(all(row["independent_unit_n"] is None for row in rows))
        self.assertTrue(all(row["status"].startswith("NOT_COMPUTABLE_MISSING_DESIGN_FIELDS") for row in rows))
        self.assertTrue(all(row["status"].startswith("NOT_COMPUTABLE") for row in result.between_batch_statistics))

    def test_missing_carrier_basis_blocks_dl(self):
        samples = [sample_row("S1", carrier_basis=None)]
        row = self.run_case(samples, measurement_rows("S1")).sample_results[0]
        self.assertIsNone(row["dl_parent_percent"])
        self.assertEqual(row["dl_status"], "UNVERIFIED_CARRIER_MASS_BASIS")
        self.assertEqual(row["dl_denominator_basis"], "NOT_ESTABLISHED_DRY_BASIS")

    def test_wet_basis_mass_cannot_be_used_as_dry_denominator(self):
        samples = [sample_row("S1", carrier_basis="wet", carrier_mass="10")]
        row = self.run_case(samples, measurement_rows("S1")).sample_results[0]
        self.assertIsNone(row["dl_parent_percent"])
        self.assertEqual(row["dl_status"], "UNVERIFIED_CARRIER_MASS_BASIS")
        self.assertEqual(row["carrier_mass_basis"], "wet")

    def test_declared_dry_basis_produces_dl(self):
        row = self.run_case([sample_row("S1")], measurement_rows("S1")).sample_results[0]
        self.assertAlmostEqual(row["dl_parent_percent"], 37.5)
        self.assertEqual(row["dl_status"], "DIRECT_SOLID_EXTRACT")
        self.assertEqual(row["dl_denominator_basis"], "DRY_CARRIER_MASS")

    def test_unknown_carrier_basis_is_refused(self):
        samples = [sample_row("S1", carrier_basis="as_received")]
        with self.assertRaisesRegex(QualityBalanceError, "carrier_mass_basis must be dry or wet"):
            self.run_case(samples, measurement_rows("S1"))

    def test_validate_independent_units_accepts_serial_unit_and_rejects_split(self):
        rows = [
            {"material": "M", "material_batch_id": "MB", "batch_id": "B", "group_id": "G",
             "timepoint_id": "T0", "independent_unit_id": "U1", "process_replicate": "R1"},
            {"material": "M", "material_batch_id": "MB", "batch_id": "B", "group_id": "G",
             "timepoint_id": "T1", "independent_unit_id": "U1", "process_replicate": "R1"},
        ]
        self.assertEqual(validate_independent_units(rows), (True, "VERIFIED"))
        rows.append(dict(rows[0]))
        with self.assertRaisesRegex(QualityBalanceError, "more than one sample at timepoint"):
            validate_independent_units(rows)


class SyntheticBundleFactory:
    """Build a schema-1.2 SYNTHETIC_TEST_ONLY bundle with hashed artifacts."""

    def __init__(self, root: Path):
        self.root = root
        self.bundle = {
            "schema_version": "1.2",
            "data_class": "SYNTHETIC_TEST_ONLY",
            "bundle_id": "SYNTHETIC_TEST_ONLY_P31_BUNDLE",
            "study_id": "SYNTHETIC_TEST_ONLY_STUDY",
            "upa_coa": {
                "coa_id": "SYNTHETIC_TEST_ONLY_COA",
                "upa_lot": "SYNTHETIC_TEST_ONLY_LOT",
                "drug_form": "free_base",
                "assay_fraction": 1.0,
                "assay_basis": "drug_form",
                "free_base_equivalent_fraction": 1.0,
                "coa_record_id": "coa_file",
            },
            "raw_artifacts": [],
            "samples": [],
            "calibration": [],
            "measurements": [],
            "feed_measurements": [],
            "qc_records": [],
            "serial_sampling": [],
            "elemental_leaching": [],
            "analysis_events": [],
            "recovery_corrections": [],
            "sample_collection_started_utc": "2026-10-22T12:00:00Z",
            "method": {
                "method_id": "SYNTHETIC_TEST_ONLY_METHOD",
                "method_version": "SYNTHETIC_TEST_ONLY_1",
                "method_status": "IN_DEVELOPMENT",
                "feed_aggregation": "ARITHMETIC_MEAN_OF_TECHNICAL_INJECTIONS",
                "serial_volume_tolerance_ml": 0.05,
            },
        }
        self.add_artifact("coa_file", "upa_coa_SYNTHETIC_TEST_ONLY.txt", "SYNTHETIC CoA; not a real certificate\n")
        self.add_artifact("hplc_raw", "hplc_raw_SYNTHETIC_TEST_ONLY.csv", "SYNTHETIC_TEST_ONLY chromatogram\n")
        self.add_artifact("balance_raw", "balance_SYNTHETIC_TEST_ONLY.txt", "SYNTHETIC_TEST_ONLY balance printout\n")
        self.add_artifact("kf_raw", "kf_SYNTHETIC_TEST_ONLY.txt", "SYNTHETIC_TEST_ONLY water content\n")
        self.add_artifact("mass_conversion", "conversion_SYNTHETIC_TEST_ONLY.txt", "SYNTHETIC_TEST_ONLY dry-basis conversion\n")
        self.add_artifact("recovery_raw", "recovery_SYNTHETIC_TEST_ONLY.txt", "SYNTHETIC_TEST_ONLY recovery validation\n")
        self.add_artifact("recovery_approval", "recovery_approval_SYNTHETIC_TEST_ONLY.txt", "SYNTHETIC_TEST_ONLY approval\n")
        self.add_artifact("method_validation", "method_validation_SYNTHETIC_TEST_ONLY.txt", "SYNTHETIC_TEST_ONLY validation\n")
        self.set_sample(self.default_sample())
        self.bundle["feed_measurements"] = self.default_feed()
        self.bundle["qc_records"] = [self.default_qc()]

    def add_artifact(self, record_id: str, name: str, text: str) -> None:
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.bundle["raw_artifacts"].append({
            "record_id": record_id, "uri": name, "sha256": digest, "record_type": "SYNTHETIC_TEST_ONLY",
        })

    def default_sample(self, **overrides) -> dict:
        sample = {
            "sample_id": build_sample_id_v12(
                "SYNTHETIC_TEST_ONLY_STUDY", "SYNTHETIC_TEST_ONLY_MATERIAL", "SYNTHETIC_TEST_ONLY_LOT",
                "SYNTHETIC_TEST_ONLY_MATERIAL_LOT", "SYNTHETIC_TEST_ONLY_BATCH", "SYNTHETIC_UNIT_1",
                "LOAD_GCDK", "T0",
            ),
            "batch_id": "SYNTHETIC_TEST_ONLY_BATCH",
            "material": "SYNTHETIC_TEST_ONLY_MATERIAL",
            "material_batch_id": "SYNTHETIC_TEST_ONLY_MATERIAL_LOT",
            "process_replicate": "SYNTHETIC_R1",
            "independent_unit_id": "SYNTHETIC_UNIT_1",
            "group_id": "LOAD_GCDK",
            "timepoint_id": "T0",
            "initial_mass_mg": 10, "initial_mass_unit": "mg",
            "drug_form": "free_base", "assay_fraction": 1.0, "assay_basis": "drug_form",
            "carrier_mass": {
                "as_weighed_value": 10.0, "as_weighed_unit": "mg", "basis": "wet",
                "water_content_fraction": 0.1, "water_content_method": "SYNTHETIC_KF",
                "water_content_record_id": "kf_raw", "dry_mass_mg": 9.0,
                "weighing_record_id": "balance_raw", "conversion_record_id": "mass_conversion",
                "conversion_equation": "dry_mass_mg = as_weighed_mg * (1 - water_content_fraction)",
            },
            "curve_id": "SYNTHETIC_TEST_ONLY_CURVE",
            "expected_fraction_ids": "bound_solid;supernatant;wash_01;precipitate;filter_rinse;vessel_rinse",
            "expected_fraction_classes": ["bound_solid", "supernatant", "wash", "precipitate", "filter_rinse", "vessel_rinse"],
            "expected_analytes": "UPA",
            "coa_id": "SYNTHETIC_TEST_ONLY_COA",
            "source_record_id": "hplc_raw",
        }
        sample.update(overrides)
        return sample

    def set_sample(self, sample: dict) -> None:
        self.bundle["samples"] = [sample]
        self.bundle["measurements"] = []
        for fraction_id, fraction_class, amount in FRACTIONS:
            self.bundle["measurements"].append({
                "sample_id": sample["sample_id"],
                "batch_id": sample["batch_id"],
                "fraction_id": fraction_id, "fraction_class": fraction_class,
                "analyte": "UPA", "analyte_role": "parent", "analyte_kind": "drug_parent",
                "quantitation_basis": "concentration", "measurement_status": "measured",
                "technical_replicate_id": "SYNTHETIC_T1",
                "concentration_value": amount, "concentration_unit": "mg/mL",
                "dilution_factor": 1, "fraction_volume_ml": 1, "fraction_volume_unit": "mL",
                "upa_equivalent_factor": 1, "instrument_run_id": "SYNTHETIC_RUN_001",
                "injection_id": f"SYNTHETIC_INJ_{fraction_id}", "source_record_id": "hplc_raw",
                "loq_value": 0.001, "loq_unit": "mg/mL", "lod_value": 0.0005, "lod_unit": "mg/mL",
            })

    def default_feed(self) -> list[dict]:
        sample_id = self.bundle["samples"][0]["sample_id"]
        return [{
            "feed_id": "SYNTHETIC_TEST_ONLY_T0_FEED",
            "sample_id": sample_id, "batch_id": self.bundle["samples"][0]["batch_id"],
            "analyte": "UPA", "analyte_role": "parent", "measurement_status": "measured",
            "technical_replicate_id": f"SYNTHETIC_FEED_T{index}",
            "concentration_value": 1.0, "concentration_unit": "mg/mL",
            "dilution_factor": 1.0, "feed_volume_ml": 10.0, "upa_equivalent_factor": 1.0,
            "loq_value": 0.001, "loq_unit": "mg/mL",
            "instrument_run_id": "SYNTHETIC_RUN_001",
            "injection_id": f"SYNTHETIC_FEED_INJ_{index}", "source_record_id": "hplc_raw",
        } for index in (1, 2)]

    def default_qc(self) -> dict:
        return {
            "qc_id": "SYNTHETIC_TEST_ONLY_QC", "sample_id": self.bundle["samples"][0]["sample_id"],
            "analyte": "UPA", "status": "PASS", "observed_value": 1.0,
            "lower_limit": 0.95, "upper_limit": 1.05, "unit": "fraction",
            "criterion_frozen_utc": "2026-10-22T00:00:00Z",
            "criterion_reference": "SYNTHETIC_TEST_ONLY criterion; not a real acceptance limit",
            "source_record_id": "hplc_raw",
        }

    def add_recovery(self, **overrides) -> dict:
        entry = {
            "correction_id": "SYNTHETIC_RECOVERY_1",
            "correction_type": "EXTRACTION_RECOVERY",
            "factor_definition": "corrected_amount = raw_amount / recovery_fraction",
            "recovery_fraction": 0.5,
            "analyte": "UPA",
            "material": "SYNTHETIC_TEST_ONLY_MATERIAL",
            "matrix": "SYNTHETIC_TEST_ONLY_MATRIX",
            "method_id": "SYNTHETIC_TEST_ONLY_METHOD",
            "method_version": "SYNTHETIC_TEST_ONLY_1",
            "validation_status": "VALIDATED",
            "validation_record_id": "recovery_raw",
            "approval_record_id": "recovery_approval",
            "approved_utc": "2026-10-20T09:00:00Z",
        }
        entry.update(overrides)
        self.bundle["recovery_corrections"] = [entry]
        return entry

    def save(self, name: str = "bundle_SYNTHETIC_TEST_ONLY.json") -> Path:
        path = self.root / name
        path.write_text(json.dumps(self.bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def ingest(self, *, allow_synthetic=True, outdir: str = "out"):
        path = self.save()
        return ingest_experiment_bundle(path, self.root / outdir, allow_synthetic_test_only=allow_synthetic)


class SyntheticBundleContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mofibd_p31_bundle_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.factory = SyntheticBundleFactory(self.root)

    def test_v1_2_bundle_is_accepted_with_full_contract(self):
        report = self.factory.ingest()
        self.assertEqual(report["schema_version"], "1.2")
        self.assertEqual(report["real_data_contract_completeness"], "V1_2_FULL")
        self.assertEqual(report["statistics_unit"], "INDEPENDENT_PREPARATION_UNIT")
        self.assertEqual(report["statistics_status"], "VERIFIED")
        self.assertEqual(report["carrier_mass_basis"], "DRY_DECLARED_AND_RECONCILED")
        with (self.root / "out" / "quality_balance" / "quality_balance_sample_results.csv").open(encoding="utf-8-sig", newline="") as handle:
            row = next(csv.DictReader(handle))
        self.assertAlmostEqual(float(row["carrier_mass_mg"]), 9.0)
        self.assertAlmostEqual(float(row["dl_parent_percent"]), 40.0)
        self.assertEqual(row["dl_denominator_basis"], "DRY_CARRIER_MASS")
        self.assertEqual(row["independent_unit_id"], "SYNTHETIC_UNIT_1")

    def test_v1_2_sample_id_lineage_is_enforced(self):
        sample = self.factory.default_sample()
        sample["sample_id"] += "__WRONG"
        self.factory.set_sample(sample)
        with self.assertRaisesRegex(ExperimentBundleError, "independent unit/group/timepoint lineage"):
            self.factory.ingest()

    def test_v1_2_requires_structured_carrier_mass(self):
        sample = self.factory.default_sample()
        sample.pop("carrier_mass")
        sample["carrier_mass_mg"] = 10
        self.factory.set_sample(sample)
        with self.assertRaisesRegex(ExperimentBundleError, "cannot prove dry basis"):
            self.factory.ingest()

    def test_v1_2_dry_mass_arithmetic_is_reconciled(self):
        sample = self.factory.default_sample()
        sample["carrier_mass"]["dry_mass_mg"] = 9.5
        self.factory.set_sample(sample)
        with self.assertRaisesRegex(ExperimentBundleError, "does not equal as-weighed mass"):
            self.factory.ingest()

    def test_v1_2_water_content_record_must_be_hashed(self):
        sample = self.factory.default_sample()
        sample["carrier_mass"]["water_content_record_id"] = "MISSING_KF"
        self.factory.set_sample(sample)
        with self.assertRaisesRegex(ExperimentBundleError, "water_content_record_id is not linked"):
            self.factory.ingest()

    def test_v1_2_duplicate_independent_unit_timepoint_is_refused(self):
        first = self.factory.default_sample()
        second = dict(first)
        second["sample_id"] = build_sample_id_v12(
            "SYNTHETIC_TEST_ONLY_STUDY", "SYNTHETIC_TEST_ONLY_MATERIAL", "SYNTHETIC_TEST_ONLY_LOT",
            "SYNTHETIC_TEST_ONLY_MATERIAL_LOT", "SYNTHETIC_TEST_ONLY_BATCH", "SYNTHETIC_UNIT_1",
            "LOAD_GCDK", "T0",
        ) + "_SPLIT"
        # A split sample_id must not be accepted as a second independent unit.
        self.factory.bundle["samples"].append(second)
        with self.assertRaisesRegex(ExperimentBundleError, "does not match|incomplete"):
            self.factory.ingest()

    def test_free_base_equivalent_fraction_is_checked(self):
        self.factory.bundle["upa_coa"]["free_base_equivalent_fraction"] = 0.9
        with self.assertRaisesRegex(ExperimentBundleError, "free_base_equivalent_fraction is inconsistent"):
            self.factory.ingest()

    def test_feed_aggregation_must_be_pre_frozen(self):
        self.factory.bundle["method"].pop("feed_aggregation")
        with self.assertRaisesRegex(ExperimentBundleError, "feed_aggregation"):
            self.factory.ingest()
        self.factory.bundle["method"]["feed_aggregation"] = "MEDIAN_OF_ALL_INJECTIONS"
        with self.assertRaisesRegex(ExperimentBundleError, "feed_aggregation"):
            self.factory.ingest(outdir="out2")

    def test_project_design_must_match_coa(self):
        sample = self.factory.default_sample(assay_fraction=0.98)
        self.factory.set_sample(sample)
        with self.assertRaisesRegex(ExperimentBundleError, "assay_fraction differs"):
            self.factory.ingest()

    def test_validated_recovery_correction_is_applied_and_raw_value_retained(self):
        self.factory.add_recovery()
        target = next(row for row in self.factory.bundle["measurements"] if row["fraction_id"] == "supernatant")
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1",
            "raw_value": 1.5, "corrected_value": 3.0,
            "target_field": "concentration_value", "input_already_corrected": False,
        }
        report = self.factory.ingest()
        self.assertEqual(report["recovery_correction_count"], 1)
        with (self.root / "out" / "quality_balance" / "quality_balance_measurement_details.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        corrected = next(row for row in rows if row["fraction_id"] == "supernatant")
        self.assertAlmostEqual(float(corrected["raw_measured_value"]), 1.5)
        self.assertEqual(corrected["recovery_correction_id"], "SYNTHETIC_RECOVERY_1")
        self.assertAlmostEqual(float(corrected["computed_concentration_mg_ml"]), 3.0)
        with (self.root / "out" / "recovery_correction_register.csv").open(encoding="utf-8-sig", newline="") as handle:
            register = next(csv.DictReader(handle))
        self.assertEqual(register["original_value_retained"], "True")

    def test_unvalidated_recovery_is_refused(self):
        self.factory.add_recovery(validation_status="NOT_VALIDATED")
        target = next(row for row in self.factory.bundle["measurements"] if row["fraction_id"] == "supernatant")
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1", "raw_value": 1.5, "corrected_value": 3.0,
            "target_field": "concentration_value",
        }
        with self.assertRaisesRegex(ExperimentBundleError, "unvalidated recovery correction"):
            self.factory.ingest()

    def test_recovery_without_validation_artifact_is_refused(self):
        self.factory.add_recovery(validation_record_id="MISSING_RECOVERY_RECORD")
        with self.assertRaisesRegex(ExperimentBundleError, "validation_record_id is not linked"):
            self.factory.ingest()

    def test_cross_material_recovery_is_refused(self):
        self.factory.add_recovery(material="OTHER_MATERIAL")
        target = next(row for row in self.factory.bundle["measurements"] if row["fraction_id"] == "supernatant")
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1", "raw_value": 1.5, "corrected_value": 3.0,
            "target_field": "concentration_value",
        }
        with self.assertRaisesRegex(ExperimentBundleError, "cross-material correction refused"):
            self.factory.ingest()

    def test_double_recovery_correction_is_refused(self):
        self.factory.add_recovery()
        target = next(row for row in self.factory.bundle["measurements"] if row["fraction_id"] == "supernatant")
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1", "raw_value": 1.5, "corrected_value": 3.0,
            "target_field": "concentration_value", "input_already_corrected": True,
        }
        with self.assertRaisesRegex(ExperimentBundleError, "double correction refused"):
            self.factory.ingest()

    def test_recovery_arithmetic_mismatch_is_refused(self):
        self.factory.add_recovery()
        target = next(row for row in self.factory.bundle["measurements"] if row["fraction_id"] == "supernatant")
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1", "raw_value": 1.5, "corrected_value": 2.9,
            "target_field": "concentration_value",
        }
        with self.assertRaisesRegex(ExperimentBundleError, "does not equal raw value / validated recovery fraction"):
            self.factory.ingest()

    def test_blank_and_recovery_correction_order_is_verified(self):
        self.factory.add_recovery()
        target = next(row for row in self.factory.bundle["measurements"] if row["fraction_id"] == "supernatant")
        target["blank_correction"] = {
            "sample_response": 2.5, "blank_response": 1.0, "corrected_response": 1.5,
            "target_field": "concentration_value", "unit": "mg/mL",
        }
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1", "raw_value": 1.5, "corrected_value": 3.0,
            "target_field": "concentration_value",
        }
        self.factory.ingest()
        target["recovery_correction"]["raw_value"] = 1.6
        target["recovery_correction"]["corrected_value"] = 3.2
        target["concentration_value"] = 3.2
        with self.assertRaisesRegex(ExperimentBundleError, "order is inconsistent"):
            self.factory.ingest(outdir="out2")

    def test_synthetic_bundle_cannot_be_relabelled_as_real_even_with_test_flag(self):
        self.factory.bundle["data_class"] = "REAL_EXPERIMENTAL_DATA"
        self.factory.bundle["method"]["method_status"] = "LAB_VALIDATED"
        self.factory.bundle["method"]["validation_record_id"] = "method_validation"
        with self.assertRaisesRegex(ExperimentBundleError, "SYNTHETIC_TEST_ONLY marker"):
            self.factory.ingest(allow_synthetic=True, outdir="relabelled")


class LegacyBundleCompatibilityTests(unittest.TestCase):
    """Schema 1.0/1.1 stay readable but never gain unit/dry-basis claims."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mofibd_p31_legacy_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        fixture = ROOT / "07_科研代码" / "tests" / "fixtures" / "v7_experiment_bundles"
        self.bundle = json.loads((fixture / "upa_bundle_SYNTHETIC_TEST_ONLY.json").read_text(encoding="utf-8"))
        for name in ("upa_coa_SYNTHETIC_TEST_ONLY.txt", "hplc_raw_SYNTHETIC_TEST_ONLY.csv"):
            (self.root / name).write_bytes((fixture / name).read_bytes())
        for artifact in self.bundle["raw_artifacts"]:
            artifact["sha256"] = hashlib.sha256((self.root / artifact["uri"]).read_bytes()).hexdigest()

    def save(self) -> Path:
        path = self.root / "bundle_SYNTHETIC_TEST_ONLY.json"
        path.write_text(json.dumps(self.bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def test_v1_0_remains_readable_but_statistics_are_disabled(self):
        report = ingest_experiment_bundle(self.save(), self.root / "out", allow_synthetic_test_only=True)
        self.assertEqual(report["schema_version"], "1.0")
        self.assertEqual(report["statistics_unit"], "NOT_COMPUTABLE")
        self.assertEqual(report["real_data_contract_completeness"], "V1_0_PARTIAL_NO_UNIT_OR_DRY_BASIS")
        self.assertEqual(report["carrier_mass_basis"], "NOT_DECLARED_LEGACY_SCHEMA")
        with (self.root / "out" / "quality_balance" / "quality_balance_sample_results.csv").open(encoding="utf-8-sig", newline="") as handle:
            row = next(csv.DictReader(handle))
        self.assertEqual(row["dl_status"], "UNVERIFIED_CARRIER_MASS_BASIS")
        self.assertEqual(row["dl_parent_percent"], "")

    def test_v1_1_remains_readable_but_independent_n_is_not_claimed(self):
        self.bundle["schema_version"] = "1.1"
        sample = self.bundle["samples"][0]
        sample["group_id"] = "SYNTHETIC_GROUP_001"
        sample["timepoint_id"] = "SYNTHETIC_T0"
        sample["sample_id"] = build_sample_id(
            self.bundle["study_id"], sample["material"], self.bundle["upa_coa"]["upa_lot"],
            sample["material_batch_id"], sample["batch_id"], sample["process_replicate"],
            sample["group_id"], sample["timepoint_id"],
        )
        for row in self.bundle["measurements"]:
            row["sample_id"] = sample["sample_id"]
            row["lod_value"] = 0.0005
            row["lod_unit"] = "mg/mL"
        self.bundle["feed_measurements"] = [{
            "feed_id": "SYNTHETIC_TEST_ONLY_INPUT_FEED", "sample_id": sample["sample_id"],
            "batch_id": sample["batch_id"], "analyte": "UPA", "analyte_role": "parent",
            "measurement_status": "measured", "technical_replicate_id": f"SYNTHETIC_FEED_T{index}",
            "concentration_value": 1.0, "concentration_unit": "mg/mL", "dilution_factor": 1.0,
            "feed_volume_ml": 10.0, "upa_equivalent_factor": 1.0, "loq_value": 0.001,
            "loq_unit": "mg/mL", "instrument_run_id": "SYNTHETIC_RUN_001",
            "injection_id": f"SYNTHETIC_FEED_INJ_{index}", "source_record_id": "hplc_raw",
        } for index in (1, 2)]
        report = ingest_experiment_bundle(self.save(), self.root / "out", allow_synthetic_test_only=True)
        self.assertEqual(report["schema_version"], "1.1")
        self.assertEqual(report["statistics_unit"], "NOT_COMPUTABLE")
        self.assertIn("MISSING_DESIGN_FIELDS", report["statistics_status"])
        with (self.root / "out" / "quality_balance" / "quality_balance_batch_statistics.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        self.assertTrue(all(row["independent_unit_n"] == "" for row in rows))
        self.assertTrue(all(row["mean"] == "" for row in rows))


class CsvCliBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mofibd_p31_cli_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.samples = self.root / "samples.csv"
        self.measurements = self.root / "measurements.csv"
        write_rows(self.samples, SAMPLE_HEADERS, [sample_row("S1")])
        write_rows(self.measurements, MEASUREMENT_HEADERS, measurement_rows("S1"))

    def test_csv_cli_refuses_real_experiment_data(self):
        import upa_quality_balance

        code = upa_quality_balance.main([
            "analyze", "--samples", str(self.samples), "--measurements", str(self.measurements),
            "--outdir", str(self.root / "out"), "--data-class", "REAL_EXPERIMENT_DATA",
        ])
        self.assertEqual(code, 2)
        self.assertFalse((self.root / "out").exists())

    def test_csv_cli_writes_scope_boundary(self):
        import upa_quality_balance

        code = upa_quality_balance.main([
            "analyze", "--samples", str(self.samples), "--measurements", str(self.measurements),
            "--outdir", str(self.root / "out"), "--data-class", "SYNTHETIC_TEST_ONLY",
        ])
        self.assertEqual(code, 0)
        scope = json.loads((self.root / "out" / "quality_balance_run_scope.json").read_text(encoding="utf-8"))
        self.assertEqual(scope["data_class"], "SYNTHETIC_TEST_ONLY")
        self.assertEqual(scope["real_experiment_data_release"], "NOT_RELEASED")
        self.assertEqual(scope["stage1_release"], "STAGE1_NOT_RELEASED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
