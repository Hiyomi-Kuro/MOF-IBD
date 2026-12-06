"""V6 parser and integrated-flow tests using only SYNTHETIC_TEST_ONLY inputs."""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "07_科研代码"
FIXTURE = CODE / "tests" / "fixtures" / "v6_synthetic_e2e"
sys.path.insert(0, str(CODE / "src"))
sys.path.insert(0, str(CODE / "scripts"))

from mof_ibd.quality_balance import QualityBalanceError, analyze_quality_balance  # noqa: E402
from run_v6_synthetic_pipeline import run_demo  # noqa: E402


class V6AnalysisHardeningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.samples = self.root / "samples.csv"
        self.measurements = self.root / "measurements.csv"
        self.calibration = self.root / "calibration.csv"
        for source, dest in (
            ("samples_SYNTHETIC_TEST_ONLY.csv", self.samples),
            ("measurements_SYNTHETIC_TEST_ONLY.csv", self.measurements),
            ("calibration_SYNTHETIC_TEST_ONLY.csv", self.calibration),
        ):
            dest.write_bytes((FIXTURE / source).read_bytes())

    @staticmethod
    def _read(path: Path) -> tuple[list[str], list[dict[str, str]]]:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return list(reader.fieldnames or []), list(reader)

    @staticmethod
    def _write(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

    def _analyze(self):
        return analyze_quality_balance(self.samples, self.measurements, self.calibration)

    def test_end_to_end_fixture_matches_fixed_independent_expected_values(self) -> None:
        output = self.root / "generated"
        report = run_demo(output)
        self.assertEqual(report["evidence_label"], "SYNTHETIC_TEST_ONLY")
        self.assertEqual(report["pipeline_status"], "PASS_SYNTHETIC_PIPELINE_ONLY")
        expected = json.loads((FIXTURE / "expected_results.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(report["checks"]), 18)
        self.assertTrue((output / "v6_synthetic_pipeline_report.md").exists())
        self.assertEqual(expected["method"], report["expected_values_source"])

    def test_below_lod_and_zero_reported_keep_distinct_interval_labels(self) -> None:
        headers, rows = self._read(self.measurements)
        below = next(row for row in rows if row["fraction_id"] == "vessel_rinse")
        below.update({
            "measurement_status": "below_lod", "concentration_value": "", "peak_area": "",
            "lod_value": "2", "lod_unit": "mg/L", "loq_value": "5", "loq_unit": "mg/L",
        })
        zero = next(row for row in rows if row["fraction_id"] == "precipitate")
        zero.update({
            "measurement_status": "zero_reported", "concentration_value": "0", "concentration_unit": "mg/L",
            "peak_area": "", "loq_value": "5", "loq_unit": "mg/L",
        })
        self._write(self.measurements, headers, rows)
        result = self._analyze()
        by_id = {row["fraction_id"]: row["status"] for row in result.fraction_results}
        self.assertEqual(by_id["vessel_rinse"], "BELOW_LOD_INTERVAL")
        self.assertEqual(by_id["precipitate"], "ZERO_REPORTED_INTERVAL")
        self.assertIsNone(result.sample_results[0]["mass_balance_percent"])

    def test_elemental_leachate_cannot_be_mixed_into_upa_balance(self) -> None:
        headers, rows = self._read(self.measurements)
        target = next(row for row in rows if row["fraction_id"] == "wash_01")
        target.update({"analyte": "Zr", "analyte_role": "degradant", "analyte_kind": "elemental_leachate"})
        self._write(self.measurements, headers, rows)
        with self.assertRaisesRegex(QualityBalanceError, "separate leachate dataset"):
            self._analyze()

    def test_measured_zero_negative_and_missing_are_not_silently_imputed(self) -> None:
        headers, rows = self._read(self.measurements)
        target = next(row for row in rows if row["fraction_id"] == "precipitate")
        target.update({"concentration_value": "0", "concentration_unit": "mg/L"})
        self._write(self.measurements, headers, rows)
        with self.assertRaisesRegex(QualityBalanceError, "zero must be explicitly marked zero_reported"):
            self._analyze()

        headers, rows = self._read(self.measurements)
        target = next(row for row in rows if row["fraction_id"] == "precipitate")
        target.update({"concentration_value": "-1"})
        self._write(self.measurements, headers, rows)
        with self.assertRaisesRegex(QualityBalanceError, "must be >= 0"):
            self._analyze()

        headers, rows = self._read(self.measurements)
        target = next(row for row in rows if row["fraction_id"] == "precipitate")
        target.update({"measurement_status": "not_measured", "concentration_value": "", "peak_area": ""})
        self._write(self.measurements, headers, rows)
        with self.assertRaisesRegex(QualityBalanceError, "missing/not_measured is refused"):
            self._analyze()

    def test_new_mass_and_volume_units_are_normalized_to_mg_and_ml(self) -> None:
        result = self._analyze()
        sample = result.sample_results[0]
        self.assertAlmostEqual(sample["initial_upa_equivalent_mg"], 19.146972109507422, places=12)
        details = {row["fraction_id"]: row for row in result.measurement_details}
        self.assertAlmostEqual(details["bound_solid"]["fraction_volume_ml"], 50.0)
        self.assertAlmostEqual(details["loading_supernatant"]["computed_concentration_mg_ml"], 0.25)
        self.assertEqual(details["bound_solid"]["analyte_kind"], "drug_parent")


if __name__ == "__main__":
    unittest.main(verbosity=2)
