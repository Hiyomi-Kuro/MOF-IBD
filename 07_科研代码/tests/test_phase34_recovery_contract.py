"""Phase 34 regression tests for Bundle 1.2 recovery-correction provenance.

Defect (Phase 34 F34-SW-01): a measurement row that declared only
``recovery_correction_id`` (the field documented in the Phase 33 pilot field
list) was accepted while no structured ``recovery_correction`` object existed.
The emitted measurement details then carried the id with an empty
``raw_measured_value``, i.e. an uncorrected value claimed to be corrected.

The fix is fail-closed: an id without a structured object, or an id that does
not match the object, is rejected before any calculation.

All bundles here are SYNTHETIC_TEST_ONLY fixtures. They do not represent, and
must never be reported as, real experimental data.
"""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SRC_DIR = TESTS_DIR.parent / "src"
for path in (SRC_DIR, TESTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from test_phase31_data_contract import SyntheticBundleFactory  # noqa: E402
from mof_ibd.experiment_bundle import ExperimentBundleError  # noqa: E402


class RecoveryProvenanceContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="mofibd_p34_recovery_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.factory = SyntheticBundleFactory(self.root)

    def _target(self) -> dict:
        return next(
            row for row in self.factory.bundle["measurements"] if row["fraction_id"] == "supernatant"
        )

    def test_declared_correction_id_without_object_is_refused(self) -> None:
        self.factory.add_recovery()
        self._target()["recovery_correction_id"] = "SYNTHETIC_RECOVERY_1"
        with self.assertRaisesRegex(ExperimentBundleError, "declared without a structured"):
            self.factory.ingest()

    def test_correction_id_must_match_structured_object(self) -> None:
        self.factory.add_recovery()
        target = self._target()
        target["recovery_correction_id"] = "OTHER_CORRECTION"
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1",
            "raw_value": 1.5,
            "corrected_value": 3.0,
            "target_field": "concentration_value",
        }
        with self.assertRaisesRegex(ExperimentBundleError, "does not match the structured"):
            self.factory.ingest()

    def test_matching_id_with_object_is_still_applied(self) -> None:
        self.factory.add_recovery()
        target = self._target()
        target["recovery_correction_id"] = "SYNTHETIC_RECOVERY_1"
        target["recovery_correction"] = {
            "correction_id": "SYNTHETIC_RECOVERY_1",
            "raw_value": 1.5,
            "corrected_value": 3.0,
            "target_field": "concentration_value",
        }
        report = self.factory.ingest()
        self.assertEqual(report["recovery_correction_count"], 1)
        csv_path = (
            self.root / "out" / "quality_balance" / "quality_balance_measurement_details.csv"
        )
        with csv_path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        corrected = next(row for row in rows if row["fraction_id"] == "supernatant")
        self.assertAlmostEqual(float(corrected["raw_measured_value"]), 1.5)
        self.assertEqual(corrected["recovery_correction_id"], "SYNTHETIC_RECOVERY_1")
        self.assertAlmostEqual(float(corrected["computed_concentration_mg_ml"]), 3.0)


if __name__ == "__main__":
    unittest.main()
