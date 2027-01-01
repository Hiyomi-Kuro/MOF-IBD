"""Regression tests for the Phase 39 deep audit."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import phase39_deep_audit as audit


class Phase39MetricsTests(unittest.TestCase):
    def test_su102_formula_and_exchange_metrics(self):
        metrics = audit.compute_metrics()
        forms = metrics["SU102_forms"]
        self.assertAlmostEqual(forms["SU102_hydrate_2023"]["molar_mass_g_mol"], 889.84, places=2)
        self.assertAlmostEqual(forms["SU102_hydrate_2023"]["Zr_wt_percent"], 10.25, places=2)
        self.assertEqual(forms["SU102_activated_2023"]["water_wt_percent"], 0.0)
        self.assertAlmostEqual(forms["SU102_Na_2025"]["exchange_percent_of_2_DMA"], 98.25, places=2)
        self.assertAlmostEqual(forms["SU102_Na_2025"]["DMA_wt_percent"], 0.18, places=2)
        self.assertAlmostEqual(forms["SU102_Mg_2025"]["exchange_percent_of_2_DMA"], 95.7, places=1)
        self.assertEqual(forms["SU102_TMA_2025"]["exchange_cation"], "TMA")

    def test_ndma_and_dma_bounds(self):
        metrics = audit.compute_metrics()
        ndma = metrics["SU102_DMA_NDMA_bounds"]
        self.assertEqual(ndma["NDMA_AI_ng_day"], 96.0)
        self.assertAlmostEqual(ndma["Mirvish_1970_illustrative_yield_percent"], 0.0275, places=4)
        self.assertAlmostEqual(ndma["allowed_DMA_wt_percent_for_96ng_at_100pct_conversion"], 0.00021, places=5)
        na = ndma["by_form"]["SU102_Na_2025"]
        self.assertGreater(na["NDMA_100pct_conversion_ng_day"], 80000.0)
        self.assertLess(na["NDMA_at_Mirvish_yield_ng_day"], 96.0)
        intact = ndma["by_form"]["SU102_hydrate_2023"]
        self.assertGreater(intact["NDMA_at_Mirvish_yield_ng_day"], 96.0)

    def test_comparator_and_macromolecule_metrics(self):
        metrics = audit.compute_metrics()
        self.assertAlmostEqual(metrics["comparators"]["UiO66_NH2_ideal"]["Zr_wt_percent"], 31.2, places=1)
        self.assertAlmostEqual(metrics["comparators"]["ZIF8_ideal"]["Zn_wt_percent"], 28.73, places=2)
        self.assertAlmostEqual(metrics["comparators"]["SU101_anhydrous_base"]["Bi_wt_percent"], 54.41, places=2)
        self.assertAlmostEqual(metrics["SZC_comparator"]["Zr_wt_percent"], 22.83, places=2)
        self.assertEqual(metrics["CUI_2025"]["feed"]["feed_sirna_wt_percent_range"], [2.7, 3.5])
        self.assertEqual(metrics["CUI_2025"]["feed"]["required_mof_at_100pct_feed_retention_mg_per_mouse"], 100.0)
        self.assertAlmostEqual(metrics["CHEN_2026"]["Mn_to_mAb_feed_mass_ratio"], 1.0966, places=3)
        self.assertGreater(metrics["CHEN_2026"]["max_Mn_adult70kg_mg_day"], 60.0)
        self.assertGreater(metrics["CHEN_2026"]["percent_IOM_Mn_UL_11mg"], 500.0)

    def test_zr_scenarios_keep_nr_policy(self):
        metrics = audit.compute_metrics()
        scenarios = metrics["SU102_Zr_leaching_scenarios"]
        self.assertTrue(any(s["leaching_fraction_percent"] == 100.0 and s["absorption_fraction_percent"] == 0.7 for s in scenarios))
        self.assertIn("NR", metrics["missing_data_policy"])


class Phase39OutputTests(unittest.TestCase):
    def test_build_outputs_rows_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            summary = audit.build_outputs(out)
            self.assertEqual(summary["metadata"]["wetlab_data_count"], 0)
            self.assertEqual(summary["row_counts"], {
                "literature": 36, "gates": 25, "attribution": 32, "dose_metal": 47, "mass_balance": 4,
            })
            self.assertTrue((out / "phase39_calculations.json").is_file())
            with self.assertRaises(FileExistsError):
                audit.build_outputs(out)

            with (out / "Phase39_核心文献增量证据登记表.csv").open(encoding="utf-8") as handle:
                lit = list(csv.DictReader(handle))
            self.assertEqual({r["direction"] for r in lit}, {"A", "E", "S"})
            cui = next(r for r in lit if r["evidence_id"] == "E39-01")
            self.assertIn("no siNC", cui["verification_or_correction"])
            self.assertIn("M2", cui["evidence_level_M"])

            with (out / "Phase39_SU-102关键门控矩阵.csv").open(encoding="utf-8") as handle:
                gates = {r["gate_id"]: r for r in csv.DictReader(handle)}
            self.assertIn("NR_PH1_2", gates["G2-03"]["status"])
            self.assertIn("NOT_ABSOLUTE_DMA_FREE", gates["G1-06"]["status"])
            self.assertIn("PXRD_PASS_BUT_POROSITY_LOSS", gates["G2-05"]["status"])
            self.assertIn("HOLD_UNVERIFIED", gates["G5-03"]["status"])

            with (out / "Phase39_大分子递送归因矩阵.csv").open(encoding="utf-8") as handle:
                attr = list(csv.DictReader(handle))
            self.assertEqual({r["study_id"] for r in attr}, {"E03", "E04", "E05", "E06"})
            physical = [r for r in attr if r["control_type"] == "physical_mixture"]
            self.assertEqual(len(physical), 4)
            self.assertTrue(all(r["control_reported"] == "NOT_REPORTED" for r in physical))
            cui_nt = next(r for r in attr if r["study_id"] == "E03" and r["control_type"] == "non_targeting_siRNA")
            self.assertEqual(cui_nt["control_reported"], "NOT_REPORTED")

            with (out / "Phase39_剂量与金属暴露边界.csv").open(encoding="utf-8") as handle:
                dose = list(csv.DictReader(handle))
            self.assertTrue(any(r["record_id"] == "CHEN-MN-01" for r in dose))
            self.assertTrue(any("NO_ORAL_Zr_LIMIT" in r["reference_limit_or_comparator"] for r in dose))
            self.assertTrue(any(r["data_status"].startswith("FEED_STOICHIOMETRY") for r in dose))
            self.assertFalse(any("15 mg/L" in r["assumptions_and_notes"] for r in dose if r["record_id"].startswith("SU102-DOSE")))

            with (out / "Phase39_大分子质量平衡审计.csv").open(encoding="utf-8") as handle:
                mb = list(csv.DictReader(handle))
            self.assertEqual(len(mb), 4)
            self.assertTrue(all(r["status"] == "INCOMPLETE_MASS_BALANCE" for r in mb))
            self.assertTrue(all(r["unrecovered_pct_reported"] == "NR" for r in mb))


class Phase39DeliverableTests(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[2]

    def test_required_csv_deliverables_exist_with_expected_rows(self):
        required = {
            "01_科研文献/Phase39_核心文献增量证据登记表.csv": 30,
            "09_候选材料筛选/Phase39_SU-102关键门控矩阵.csv": 20,
            "09_候选材料筛选/Phase39_大分子递送归因矩阵.csv": 24,
            "09_候选材料筛选/Phase39_剂量与金属暴露边界.csv": 30,
            "09_候选材料筛选/Phase39_大分子质量平衡审计.csv": 4,
        }
        for rel, minimum in required.items():
            path = self.ROOT / rel
            self.assertTrue(path.is_file(), rel)
            with path.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertGreaterEqual(len(rows), minimum, rel)
            self.assertTrue(rows[0], rel)

    def test_key_deliverable_documents_exist(self):
        docs = [
            "00_项目管理/Phase39_研究问题与执行路线.md",
            "04_MOF_MCOF/Phase39_SU-102口服可行性与机制归因审计.md",
            "05_载药计算/Phase39_MOF口服大分子递送架构与归因审计.md",
            "09_候选材料筛选/Phase39_两条主线比较与GO_NO_GO决策.md",
            "99_执行报告/Phase39_执行报告.md",
            "07_科研代码/scripts/phase39_deep_audit.py",
            "07_科研代码/tests/test_phase39_deep_audit.py",
        ]
        for rel in docs:
            self.assertTrue((self.ROOT / rel).is_file(), rel)

    def test_decision_mentions_hold_and_attribution_caution(self):
        path = self.ROOT / "09_候选材料筛选" / "Phase39_两条主线比较与GO_NO_GO决策.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("HOLD_UNVERIFIED", text)
        self.assertIn("CONDITIONAL_GO", text)
        self.assertIn("MOF 必要性", text)
        self.assertIn("收敛", text)


if __name__ == "__main__":
    unittest.main()
