"""SYNTHETIC_TEST_ONLY safety/integration tests for V7 structure and lab-data intake."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import stat
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.doe_analysis import DoeInputError, RESPONSE_COLUMNS, analyze_doe_csv  # noqa: E402
from mof_ibd.configuration_space import configuration_space_path  # noqa: E402
from mof_ibd.experiment_bundle import ExperimentBundleError, _validate_real_method_gate, build_sample_id, ingest_experiment_bundle  # noqa: E402
from mof_ibd.crystal_geometry import pore_model_gate, pore_result_gate  # noqa: E402
from mof_ibd.structure_import import (  # noqa: E402
    _parse_cif,
    StructureImportError,
    import_structures,
    scan_payloads,
)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class V7StructureIntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mofibd_v7_structure_test_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = ROOT / "07_科研代码" / "tests" / "fixtures" / "v7_structure_import"
        self.mini_cif = (self.fixture / "open_cell_SYNTHETIC_TEST_ONLY.cif").read_bytes()

    def test_rigid_configuration_path_finds_open_and_refuses_sealed_synthetic_cells(self):
        import gemmi
        import numpy as np

        cell = gemmi.UnitCell(4, 4, 4, 90, 90, 90)
        common = {
            "guest_xyz_A": [[-0.2, 0, 0], [0.2, 0, 0]],
            "guest_radii_A": [0.2, 0.2],
            "grid_shape": [4, 4, 4],
            "orientations_euler_deg": [[0, 0, 0], [0, 0, 90]],
            "orientation_neighbors": [[1], [0]],
            "start_fractional": [0.125, 0.125, 0.125],
            "target_fractional": [0.625, 0.125, 0.125],
            "start_orientation_indices": [0],
            "spatial_edge_check_step_A": 0.25,
            "angular_edge_check_step_deg": 10,
        }
        opened = configuration_space_path(
            **common, host_fractional=np.empty((0, 3)), host_radii_A=[], cell=cell,
        )
        self.assertEqual(opened["status"], "PATH_FOUND_GRID_APPROXIMATION")
        wall = [[x, y, z] for x in (0.375, 0.875) for y in (0.125, 0.375, 0.625, 0.875) for z in (0.125, 0.375, 0.625, 0.875)]
        sealed = configuration_space_path(
            **common, host_fractional=wall, host_radii_A=[0.4] * len(wall), cell=cell,
        )
        self.assertEqual(sealed["status"], "NOT_FOUND_UNDER_MODEL_AND_SAMPLING")
        self.assertEqual(sealed["path"], [])

    def test_empty_source_event_is_waiting_and_repeat_is_a_deterministic_stop(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        ledger = self.root / "source_event_ledger.json"
        first = import_structures(
            incoming, self.root / "run_first", run_zeopp=True, event_ledger_path=ledger,
        )
        self.assertEqual(first["overall_status"], "WAITING_USER_SOURCE")
        self.assertEqual(first["candidate_cif_count"], 0)
        self.assertEqual(first["zeopp_runs"], [])
        second = import_structures(
            incoming, self.root / "run_repeat", run_zeopp=True, event_ledger_path=ledger,
        )
        self.assertEqual(second["source_event_status"], "NO_NEW_SOURCE_EVENT")
        self.assertEqual(second["overall_status"], "WAITING_USER_SOURCE")
        self.assertEqual(second["candidate_cif_count"], 0)
        self.assertEqual(second["zeopp_runs"], [])
        self.assertFalse((self.root / "run_repeat" / "zeopp_runs").exists())

    def test_new_structure_bytes_trigger_one_intake_but_same_bytes_do_not_reimport(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        ledger = self.root / "source_event_ledger.json"
        import_structures(incoming, self.root / "run_empty", event_ledger_path=ledger)
        cif = incoming / "open_cell_SYNTHETIC_TEST_ONLY.cif"
        cif.write_bytes(self.mini_cif)
        event = import_structures(
            incoming, self.root / "run_new", run_zeopp=True, event_ledger_path=ledger,
        )
        self.assertEqual(event["source_event_status"], "NEW_OR_CHANGED_SOURCE_EVENT")
        self.assertEqual(event["candidate_cif_count"], 1)
        self.assertEqual(event["zeopp_runs"], [])
        self.assertEqual(event["overall_status"], "INTAKE_RECORDED_REVIEW_REQUIRED")
        repeat = import_structures(
            incoming, self.root / "run_unchanged", run_zeopp=True, event_ledger_path=ledger,
        )
        self.assertEqual(repeat["source_event_status"], "NO_NEW_SOURCE_EVENT")
        self.assertEqual(repeat["candidate_cif_count"], 0)
        self.assertEqual(repeat["zeopp_runs"], [])

    def test_unknown_identity_and_chemistry_cannot_reach_zeopp_gate(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        cif = incoming / "open_cell_SYNTHETIC_TEST_ONLY.cif"
        cif.write_bytes(self.mini_cif)
        before = file_hash(cif)
        report = import_structures(incoming, self.root / "run")
        with (self.root / "run" / "structure_source_register.csv").open(encoding="utf-8-sig", newline="") as handle:
            row = next(csv.DictReader(handle))
        self.assertEqual(row["parse_status"], "PASS")
        self.assertEqual(row["model_type"], "UNKNOWN")
        self.assertEqual(row["license"], "UNKNOWN")
        self.assertEqual(row["pore_calculation_status"], "BLOCKED_GATE_NOT_PASSED")
        self.assertEqual(report["zeopp_runs"], [])
        self.assertEqual(file_hash(cif), before)

    def test_existing_mof808_partial_occupancy_is_rejected(self):
        source = ROOT / "04_MOF_MCOF" / "结构文件" / "CIF" / "MOF-808_COD-4121463.cif"
        result = _parse_cif(source.read_bytes(), {})
        self.assertEqual(result["structure_gate_status"], "REJECT_UNRESOLVED_DISORDER")
        self.assertGreater(len(result["partial_occupancy_sites"]), 0)

    def test_missing_expected_node_hydrogen_is_blocked(self):
        source = ROOT / "04_MOF_MCOF" / "结构文件" / "新获原始文献结构" / "EHU-30_COD-7123330_original.cif"
        raw = source.read_bytes()
        actual = _parse_cif(raw, {})["unit_cell_composition"]
        expected = dict(actual)
        expected["H"] = expected.get("H", 0) + 2
        result = _parse_cif(raw, {"expected_unit_cell_composition": expected})
        self.assertEqual(result["expected_composition_check"], "MISSING_EXPECTED_HYDROGEN")
        self.assertEqual(result["structure_gate_status"], "BLOCKED_MISSING_NODE_HYDROGEN")

    def test_metadata_block_before_coordinates_does_not_hide_later_structure_block(self):
        multi = (
            b"data_audit_metadata\n_audit_block_doi 10.0000/synthetic\n\n"
            + self.mini_cif
        )
        result = _parse_cif(multi, {})
        self.assertEqual(result["data_block_name"], "open_cell_SYNTHETIC_TEST_ONLY")
        self.assertEqual(result["parse_status"], "PASS")

    def test_multiple_coordinate_blocks_require_explicit_block_selection(self):
        first = self.mini_cif
        second = self.mini_cif.replace(
            b"data_open_cell_SYNTHETIC_TEST_ONLY",
            b"data_second_SYNTHETIC_TEST_ONLY",
            1,
        )
        multi = first + b"\n" + second
        with self.assertRaisesRegex(StructureImportError, "multiple coordinate blocks"):
            _parse_cif(multi, {})
        selected = _parse_cif(multi, {"data_block": "second_SYNTHETIC_TEST_ONLY"})
        self.assertEqual(selected["data_block_name"], "second_SYNTHETIC_TEST_ONLY")

    def test_long_real_ccdc_cif_is_parsed_and_disorder_remains_blocked(self):
        source = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构" / "1967053.cif"
        if not source.is_file():
            self.skipTest("V9 user source CIF not present in this checkout")
        before = file_hash(source)
        self.assertGreater(source.stat().st_size, 300_000)
        result = _parse_cif(source.read_bytes(), {})
        self.assertEqual(result["parse_status"], "PASS")
        self.assertEqual(result["data_block_name"], "mof23ktol")
        self.assertEqual(result["structure_gate_status"], "REJECT_UNRESOLVED_DISORDER")
        self.assertEqual(file_hash(source), before)

    def test_zip_with_multiple_valid_structures_is_scanned_without_filesystem_extract(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        archive_path = incoming / "multi_SYNTHETIC_TEST_ONLY.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("models/one.cif", self.mini_cif)
            archive.writestr("models/two.cif", self.mini_cif.replace(b"C1 C", b"C2 C", 1))
        payloads, rejected = scan_payloads(incoming)
        self.assertEqual(rejected, [])
        self.assertEqual(len(payloads), 2)
        self.assertTrue(all(payload.content_type == "CIF" for payload in payloads))
        self.assertFalse((incoming / "models").exists())

    def test_source_hash_drift_triggers_a_new_event_receipt(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        cif = incoming / "open_cell_SYNTHETIC_TEST_ONLY.cif"
        cif.write_bytes(self.mini_cif)
        ledger = self.root / "source_event_ledger.json"
        first = import_structures(incoming, self.root / "run_first", event_ledger_path=ledger)
        self.assertEqual(first["source_event_status"], "NEW_OR_CHANGED_SOURCE_EVENT")
        first_hash = file_hash(cif)
        cif.write_bytes(b"# source revision SYNTHETIC_TEST_ONLY\n" + self.mini_cif)
        second = import_structures(incoming, self.root / "run_second", event_ledger_path=ledger)
        self.assertEqual(second["source_event_status"], "NEW_OR_CHANGED_SOURCE_EVENT")
        self.assertNotEqual(first_hash, file_hash(cif))

    def test_unknown_guest_and_distinct_model_ids_fail_provisional_result_gate(self):
        guest_record = {
            "model_id": "MODEL_A", "phase_id": "PHASE_A", "source_phase_id": "PHASE_A",
            "source_url": "https://doi.org/10.0000/synthetic", "source_cif_sha256": "a" * 64,
            "guest_state": "UNKNOWN", "guest_state_evidence": "",
        }
        guest_gate = pore_model_gate(guest_record, [1.0], [0])
        self.assertFalse(guest_gate.eligible)
        self.assertTrue(any("guest_state" in reason for reason in guest_gate.reasons))
        result = pore_result_gate({
            "status": "PASS", "material": "MOF-808", "model_id": "MODEL_A",
            "phase_id": "PHASE_A", "source_phase_id": "PHASE_A",
            "source_url": "https://doi.org/10.0000/synthetic", "source_cif_sha256": "a" * 64,
            "program_commit": "test", "atom_radii_definition": "test",
            "occupancy_gate_status": "PASS", "guest_state": "none_reported",
            "probe_radius_A": 1.2,
        }, aggregated_model_ids=["MODEL_A", "MODEL_B"])
        self.assertFalse(result.eligible)
        self.assertTrue(any("cannot be merged" in reason for reason in result.reasons))

    def test_incorrect_expected_material_composition_is_rejected(self):
        result = _parse_cif(self.mini_cif, {"expected_unit_cell_composition": {"C": 2, "O": 1}})
        self.assertEqual(result["structure_gate_status"], "REJECT_CHEMICAL_COMPOSITION_MISMATCH")

    def test_zip_path_traversal_is_rejected_without_extraction(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        archive_path = incoming / "hostile_SYNTHETIC_TEST_ONLY.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("../../escape.cif", self.mini_cif)
        payloads, rejected = scan_payloads(incoming)
        self.assertEqual(payloads, [])
        self.assertIn("path traversal", rejected[0]["reason"])
        self.assertFalse((self.root / "escape.cif").exists())

    def test_unsupported_source_extension_is_explicitly_rejected(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        (incoming / "payload.exe").write_bytes(b"MZ\x00SYNTHETIC_TEST_ONLY")
        payloads, rejected = scan_payloads(incoming)
        self.assertEqual(payloads, [])
        self.assertIn("unsupported source file extension", rejected[0]["reason"])

    def test_zip_symlink_is_rejected(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        archive_path = incoming / "symlink_SYNTHETIC_TEST_ONLY.zip"
        info = zipfile.ZipInfo("link.cif")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr(info, "../../escape.cif")
        payloads, rejected = scan_payloads(incoming)
        self.assertEqual(payloads, [])
        self.assertIn("symbolic link", rejected[0]["reason"])

    def test_zip_compression_ratio_limit_is_enforced(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        archive_path = incoming / "ratio_SYNTHETIC_TEST_ONLY.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            archive.writestr("large.cif", b"0" * (2 * 1024 * 1024))
        payloads, rejected = scan_payloads(incoming)
        self.assertEqual(payloads, [])
        self.assertIn("ratio limit", rejected[0]["reason"])

    def test_duplicate_scientific_model_id_with_different_cif_hashes_is_blocked(self):
        incoming = self.root / "incoming"
        incoming.mkdir()
        (incoming / "a.cif").write_bytes(self.mini_cif)
        (incoming / "b.cif").write_bytes(b"# altered SYNTHETIC_TEST_ONLY source comment\n" + self.mini_cif)
        metadata = {
            "models": {
                name: {
                    "model_id": "SYNTHETIC_TEST_ONLY_DUPLICATE_ID",
                    "model_type": "RESEARCHER_DERIVED",
                    "material": "SYNTHETIC_TEST_ONLY",
                    "phase_id": "SYNTHETIC_TEST_ONLY_PHASE",
                    "guest_state": "none; synthetic fixture",
                    "source_accession": "SYNTHETIC_TEST_ONLY_SOURCE",
                    "source_note": "SYNTHETIC_TEST_ONLY; never a scientific provenance claim",
                    "license": "UNKNOWN",
                    "expected_unit_cell_composition": {"C": 1, "O": 1},
                    "ligand_identity": "SYNTHETIC_TEST_ONLY",
                    "node_terminal_groups": "not applicable; synthetic test",
                    "charge_state": "synthetic neutral test cell",
                    "chemistry_connectivity_review": {"status": "PASS", "reviewer": "SYNTHETIC_TEST_ONLY", "evidence": "test gate only"},
                }
                for name in ("a.cif", "b.cif")
            }
        }
        metadata_path = incoming / "structure_import_metadata.json"
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        import_structures(incoming, self.root / "run", metadata_path=metadata_path)
        with (self.root / "run" / "structure_source_register.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["model_identity_status"] == "BLOCKED_DUPLICATE_MODEL_ID_CONFLICT" for row in rows))
        self.assertTrue(all(row["pore_calculation_status"] == "BLOCKED_GATE_NOT_PASSED" for row in rows))


class V7ExperimentBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mofibd_v7_bundle_test_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture_dir = ROOT / "07_科研代码" / "tests" / "fixtures" / "v7_experiment_bundles"
        self.bundle = json.loads((self.fixture_dir / "upa_bundle_SYNTHETIC_TEST_ONLY.json").read_text(encoding="utf-8"))
        for name in ("upa_coa_SYNTHETIC_TEST_ONLY.txt", "hplc_raw_SYNTHETIC_TEST_ONLY.csv"):
            shutil.copy2(self.fixture_dir / name, self.root / name)
        self.bundle["raw_artifacts"][0]["sha256"] = file_hash(self.root / "upa_coa_SYNTHETIC_TEST_ONLY.txt")
        self.bundle["raw_artifacts"][1]["sha256"] = file_hash(self.root / "hplc_raw_SYNTHETIC_TEST_ONLY.csv")
        self.path = self.root / "bundle_SYNTHETIC_TEST_ONLY.json"
        self._save()

    def _save(self):
        self.path.write_text(json.dumps(self.bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    def _upgrade_bundle_to_v1_1(self):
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
        self.bundle["feed_measurements"] = [
            {
                "feed_id": "SYNTHETIC_TEST_ONLY_INPUT_FEED",
                "sample_id": sample["sample_id"],
                "batch_id": sample["batch_id"],
                "analyte": "UPA",
                "analyte_role": "parent",
                "measurement_status": "measured",
                "technical_replicate_id": f"SYNTHETIC_FEED_T{index}",
                "concentration_value": 1.0,
                "concentration_unit": "mg/mL",
                "dilution_factor": 1.0,
                "feed_volume_ml": 10.0,
                "upa_equivalent_factor": 1.0,
                "loq_value": 0.001,
                "loq_unit": "mg/mL",
                "instrument_run_id": "SYNTHETIC_RUN_001",
                "injection_id": f"SYNTHETIC_FEED_INJ_{index}",
                "source_record_id": "hplc_raw",
            }
            for index in (1, 2)
        ]

    def _run(self, *, allow_synthetic=True):
        self._save()
        return ingest_experiment_bundle(self.path, self.root / "output", allow_synthetic_test_only=allow_synthetic)

    def test_end_to_end_pipeline_only_and_artifact_hashes(self):
        report = self._run()
        self.assertEqual(report["status"], "PASS_PIPELINE_ONLY")
        self.assertEqual(report["analytical_method_status"], "NOT_VALIDATED_BY_THIS_PIPELINE")
        self.assertEqual(report["elemental_leaching"], "REPORTED_SEPARATELY; NOT_ADDED_TO_UPA_MASS_BALANCE")
        with (self.root / "output" / "quality_balance" / "quality_balance_sample_results.csv").open(encoding="utf-8-sig", newline="") as handle:
            result = next(csv.DictReader(handle))
        self.assertAlmostEqual(float(result["mass_balance_percent"]), 100.0)
        self.assertTrue((self.root / "output" / "sha256_index.csv").is_file())
        self.assertEqual((self.root / "output" / f"source_bundle_{report['bundle_sha256']}.json").read_bytes(), self.path.read_bytes())

    def test_v1_1_canonical_sample_lineage_and_composite_measurement_keys_pass(self):
        self._upgrade_bundle_to_v1_1()
        report = self._run()
        self.assertEqual(report["schema_version"], "1.1")
        self.assertEqual(report["status"], "PASS_PIPELINE_ONLY")

    def test_v1_1_sample_id_mismatch_is_refused(self):
        self._upgrade_bundle_to_v1_1()
        self.bundle["samples"][0]["sample_id"] += "__WRONG"
        for row in self.bundle["measurements"]:
            row["sample_id"] = self.bundle["samples"][0]["sample_id"]
        with self.assertRaisesRegex(ExperimentBundleError, "does not match.*lineage"):
            self._run()

    def test_v1_1_measured_feed_solution_is_used_as_mass_balance_denominator(self):
        self._upgrade_bundle_to_v1_1()
        for row in self.bundle["feed_measurements"]:
            row["concentration_value"] = 1.25
        report = self._run()
        with (self.root / "output" / "quality_balance" / "quality_balance_sample_results.csv").open(encoding="utf-8-sig", newline="") as handle:
            result = next(csv.DictReader(handle))
        self.assertAlmostEqual(float(result["initial_upa_equivalent_mg"]), 12.5)
        self.assertAlmostEqual(float(result["mass_balance_percent"]), 80.0)
        self.assertEqual(result["input_amount_basis"], "MEASURED_FEED_SOLUTION_PARENT_UPA_EQUIVALENT")
        self.assertEqual(report["feed_measurement_row_count"], 2)

    def test_v1_1_requires_quantifiable_duplicate_feed_measurements(self):
        self._upgrade_bundle_to_v1_1()
        self.bundle["feed_measurements"][0]["concentration_value"] = 0.0005
        with self.assertRaisesRegex(ExperimentBundleError, "below LOQ"):
            self._run()
        self._upgrade_bundle_to_v1_1()
        self.bundle["feed_measurements"].pop()
        with self.assertRaisesRegex(ExperimentBundleError, "at least two technical injections"):
            self._run()

    def test_real_method_requires_lab_validation_and_hashed_validation_artifact(self):
        self.bundle["data_class"] = "REAL_EXPERIMENTAL_DATA"
        with self.assertRaisesRegex(ExperimentBundleError, "requires method_status 'LAB_VALIDATED'"):
            _validate_real_method_gate(self.bundle, {}, "REAL_EXPERIMENTAL_DATA")
        self.bundle["method"]["method_status"] = "LAB_VALIDATED"
        self.bundle["method"]["validation_record_id"] = "missing_method_validation"
        with self.assertRaisesRegex(ExperimentBundleError, "does not link to a hashed method-validation artifact"):
            _validate_real_method_gate(self.bundle, {}, "REAL_EXPERIMENTAL_DATA")

    def test_duplicate_sample_fraction_analyte_technical_key_is_refused(self):
        duplicate = dict(self.bundle["measurements"][0])
        duplicate["injection_id"] = "SYNTHETIC_TEST_ONLY_DUPLICATE_INJECTION"
        self.bundle["measurements"].append(duplicate)
        with self.assertRaisesRegex(ExperimentBundleError, "duplicate sample/fraction/analyte/technical replicate key"):
            self._run()

    def test_real_data_cli_refuses_synthetic_fixture(self):
        with self.assertRaisesRegex(ExperimentBundleError, "SYNTHETIC_TEST_ONLY"):
            self._run(allow_synthetic=False)

    def test_real_data_class_cannot_relabel_synthetic_fixture(self):
        self.bundle["data_class"] = "REAL_EXPERIMENTAL_DATA"
        with self.assertRaisesRegex(ExperimentBundleError, "SYNTHETIC_TEST_ONLY"):
            self._run(allow_synthetic=False)

    def test_wrong_unit_is_refused(self):
        self.bundle["measurements"][0]["concentration_unit"] = "mg/g"
        self._save()
        with self.assertRaisesRegex(ValueError, "unsupported concentration unit"):
            self._run()

    def test_missing_batch_is_refused(self):
        self.bundle["samples"][0].pop("batch_id")
        with self.assertRaisesRegex(ExperimentBundleError, "batch_id is missing"):
            self._run()

    def test_sample_mixup_is_refused(self):
        self.bundle["measurements"][0]["sample_id"] = "SYNTHETIC_TEST_ONLY_OTHER_SAMPLE"
        with self.assertRaisesRegex(ExperimentBundleError, "unknown sample_id"):
            self._run()

    def test_unknown_coa_basis_is_refused(self):
        self.bundle["upa_coa"]["assay_basis"] = "UNKNOWN"
        with self.assertRaisesRegex(ExperimentBundleError, "unknown CoA assay_basis"):
            self._run()

    def test_missing_wash_fraction_is_refused(self):
        self.bundle["samples"][0]["expected_fraction_classes"].remove("wash")
        with self.assertRaisesRegex(ExperimentBundleError, "required mass-balance fractions missing"):
            self._run()

    def test_qc_failure_stops_analysis(self):
        self.bundle["qc_records"][0]["status"] = "FAIL"
        with self.assertRaisesRegex(ExperimentBundleError, "QC_FAILED"):
            self._run()

    def test_not_measured_is_not_zero(self):
        self.bundle["measurements"][0]["measurement_status"] = "not_measured"
        self.bundle["measurements"][0]["concentration_value"] = ""
        with self.assertRaisesRegex(ExperimentBundleError, "not zero"):
            self._run()

    def test_negative_blank_correction_is_preserved_as_failure(self):
        row = self.bundle["measurements"][0]
        row["blank_correction"] = {
            "sample_response": 8, "blank_response": 9,
            "corrected_response": -1, "target_field": "concentration_value",
            "unit": "mg/mL",
        }
        with self.assertRaisesRegex(ExperimentBundleError, "negative blank-corrected"):
            self._run()

    def test_excess_replacement_volume_is_refused(self):
        self.bundle["serial_sampling"] = [{
            "sample_id": "SYNTHETIC_TEST_ONLY_SAMPLE_001", "batch_id": "SYNTHETIC_TEST_ONLY_BATCH_001",
            "series_id": "SYNTHETIC_TEST_ONLY_SERIES_1", "stage_id": "SYNTHETIC_STAGE_1",
            "timepoint_id": "SYNTHETIC_T0", "time_min": 0,
            "vessel_volume_before_sample_ml": 10, "vessel_volume_unit": "mL",
            "sample_volume_ml": 0.5, "sample_volume_unit": "mL",
            "replacement_volume_ml": 1.0, "replacement_volume_unit": "mL",
            "upa_concentration_mg_ml": 0.1, "upa_concentration_unit": "mg/mL",
            "measurement_status": "quantified", "loq_mg_ml": 0.01, "loq_unit": "mg/mL",
            "replacement_upa_concentration_mg_ml": 0, "replacement_upa_concentration_unit": "mg/mL",
            "replacement_measurement_status": "zero_reported", "replacement_loq_mg_ml": 0.01,
            "replacement_loq_unit": "mg/mL", "baseline_liquid_upa_lower_mg": 0,
            "baseline_liquid_upa_upper_mg": 0, "baseline_liquid_upa_unit": "mg",
            "source_record_id": "hplc_raw"
        }]
        with self.assertRaisesRegex(ExperimentBundleError, "EXCESS_REPLACEMENT_VOLUME"):
            self._run()

    def test_icp_upa_cannot_enter_parent_drug_mass_balance(self):
        self.bundle["elemental_leaching"] = [{
            "sample_id": "SYNTHETIC_TEST_ONLY_SAMPLE_001", "batch_id": "SYNTHETIC_TEST_ONLY_BATCH_001",
            "analyte": "UPA", "value": 1.0, "unit": "mg/L", "source_record_id": "hplc_raw"
        }]
        with self.assertRaisesRegex(ExperimentBundleError, "does not belong in elemental"):
            self._run()

    def test_empty_doe_responses_are_still_refused(self):
        template = ROOT / "08_实验研究设计" / "DOE第二版分析输入模板.csv"
        with self.assertRaises(DoeInputError):
            analyze_doe_csv(template, RESPONSE_COLUMNS[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
