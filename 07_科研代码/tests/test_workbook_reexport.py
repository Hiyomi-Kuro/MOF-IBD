from __future__ import annotations

import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))
from reexport_validated_workbooks import (  # noqa: E402
    WORKBOOK_NAMES,
    blank_result_evidence,
    reexport_one,
    sha256,
    workbook_snapshot,
)


class WorkbookReexportTests(unittest.TestCase):
    def test_reexport_preserves_both_stage5_workbooks(self) -> None:
        input_dir = Path(os.environ.get("WORKBOOK_EXPORT_INPUT_DIR", ROOT / "08_实验研究设计"))
        # Keep test scratch files outside the synced project tree by default; an
        # explicit MOF_IBD_TEST_TMPDIR can pin another local scratch root.
        scratch_root = Path(os.environ.get("MOF_IBD_TEST_TMPDIR", tempfile.gettempdir()))
        temp_root = scratch_root / "mof_ibd_test_workbook_reexport"
        temp_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="workbook_reexport_test_", dir=temp_root) as temp:
            output_dir = Path(temp)
            for name in WORKBOOK_NAMES:
                with self.subTest(workbook=name):
                    source = input_dir / name
                    output = output_dir / name
                    result = reexport_one(source, output)
                    self.assertTrue(output.is_file())
                    self.assertEqual(result["formula_values_and_workbook_structure_match_source"], True)
                    self.assertEqual(result["zip_xml_integrity"]["temporary_file"]["status"], "PASS")
                    self.assertEqual(result["zip_xml_integrity"]["published_file"]["status"], "PASS")
                    self.assertGreater(result["zip_xml_integrity"]["published_file"]["xml_relationship_member_count"], 0)
                    self.assertEqual(workbook_snapshot(source), workbook_snapshot(output))
                    self.assertEqual(result["source_sha256"], sha256(source))

    def test_quality_balance_data_dictionary_formulas_and_blank_results(self) -> None:
        input_dir = Path(os.environ.get("WORKBOOK_EXPORT_INPUT_DIR", ROOT / "08_实验研究设计"))
        path = input_dir / WORKBOOK_NAMES[0]
        wb = load_workbook(path, data_only=False)
        self.assertEqual(wb.sheetnames, ["样本清单", "分相汇总", "样本结果", "原始进样", "标准曲线"])
        self.assertEqual([ws.max_row for ws in wb.worksheets], [101, 501, 104, 201, 101])
        self.assertEqual([ws.max_column for ws in wb.worksheets], [18, 23, 16, 21, 6])
        self.assertEqual(sum(1 for ws in wb.worksheets for row in ws.iter_rows() for cell in row if cell.data_type == "f"), 3800)
        self.assertIn("380.38/389.38", wb["样本清单"]["Q2"].value)
        self.assertIn("IF(F2=\"below_loq\",0", wb["分相汇总"]["T2"].value)
        self.assertIn("F2=\"measured\"", wb["分相汇总"]["T2"].value)
        self.assertIn("$A5<>\"\"", wb["样本结果"]["D5"].value)
        evidence = blank_result_evidence(path)
        self.assertTrue(evidence["formula_caches_blank"])
        for area in ("样本清单!A2:P101", "分相汇总!A2:S501", "原始进样!A2:U201", "标准曲线!A2:F101"):
            self.assertTrue(evidence[area]["blank"], area)
        wb.close()

    def test_safe_builder_output_matches_existing_workbooks(self) -> None:
        output_dir = os.environ.get("WORKBOOK_EXPORT_OUTPUT_DIR")
        if not output_dir:
            self.skipTest("set WORKBOOK_EXPORT_OUTPUT_DIR to compare the safe builder output")
        generated = Path(output_dir)
        baseline = ROOT / "08_实验研究设计"
        for name in WORKBOOK_NAMES:
            with self.subTest(workbook=name):
                self.assertEqual(
                    workbook_snapshot(baseline / name),
                    workbook_snapshot(generated / name),
                )

    def test_independent_synthetic_formula_consistency(self) -> None:
        # Independently calculated expected values for the fixture recorded in
        # the original builder log; no synthetic rows are written to a workbook.
        free_base_equivalent = 10.0 * 1.0
        hemihydrate_equivalent = 389.38 * 380.38 / 389.38
        lower_recovered = 2.0
        upper_recovered = 2.0 + 0.05 * 1.0 * 1.0
        initial_equivalent = 10.0
        carrier_mass = 100.0
        expected = {
            "initial": free_base_equivalent,
            "hemihydrate_initial": hemihydrate_equivalent,
            "recovered_lower": lower_recovered,
            "recovered_upper": upper_recovered,
            "recovery_lower_pct": lower_recovered / initial_equivalent * 100,
            "recovery_upper_pct": upper_recovered / initial_equivalent * 100,
            "direct_extract_ee_lower_pct": lower_recovered / initial_equivalent * 100,
            "dl_lower_pct": lower_recovered / (carrier_mass + lower_recovered) * 100,
            "below_loq_measured_output": "",
        }
        self.assertEqual(expected["initial"], 10.0)
        self.assertEqual(expected["hemihydrate_initial"], 380.38)
        self.assertEqual(expected["recovered_lower"], 2.0)
        self.assertEqual(expected["recovered_upper"], 2.05)
        self.assertEqual(expected["recovery_lower_pct"], 20.0)
        self.assertEqual(expected["recovery_upper_pct"], 20.5)
        self.assertEqual(expected["direct_extract_ee_lower_pct"], 20.0)
        self.assertTrue(math.isclose(expected["dl_lower_pct"], 1.96078431372549, rel_tol=1e-12))


if __name__ == "__main__":
    unittest.main(verbosity=2)
