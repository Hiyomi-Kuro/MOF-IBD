"""Phase 18 evidence and gate tests (stdlib only, portable paths)."""
from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MGMT = ROOT / "00_项目管理"
DFT18 = ROOT / "04_MOF_MCOF" / "Phase18_DFT"
UPA18 = ROOT / "03_UPA分子研究" / "Phase18_UPA_QM"
T1_REVIEW = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet"


class Phase18EvidenceTests(unittest.TestCase):
    def test_runtime_probe_is_real_and_complete(self):
        probe = json.loads((MGMT / "Phase18_CP2K运行时探测.json").read_text(encoding="utf-8"))
        self.assertTrue(probe["wsl"]["reachable"])
        self.assertTrue(probe["cp2k"]["launches"])
        self.assertEqual(probe["cp2k"]["version_string"], "CP2K version 2026.2")
        self.assertEqual(probe["data_entries"]["required_missing"], [])
        self.assertTrue(probe["d3"]["pbesol_bj_parameters_verified"])
        ev = probe["d3"]["executed_validation"]
        self.assertAlmostEqual(ev["a1"], 0.4466)
        self.assertAlmostEqual(ev["s8"], 2.9491)
        self.assertAlmostEqual(ev["a2"], 6.1742)
        self.assertLess(ev["dispersion_energy_Ha"], 0.0)

    def test_static_input_validation_passes(self):
        report = json.loads((DFT18 / "input_validation.json").read_text(encoding="utf-8"))
        self.assertTrue(report["ok"])
        self.assertGreaterEqual(report["n_sets"], 10)
        self.assertTrue(report["probe_used"])
        for result in report["results"]:
            self.assertEqual(result["fails"], [], result["path"])

    def test_fragment_inputs_are_not_executed(self):
        for manifest in DFT18.glob("fragments/*/fragment_manifest.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(data["execution"], "NOT_EXECUTED")
            self.assertFalse(list(manifest.parent.glob("*.out")),
                             f"{manifest.parent.name} must not have a CP2K output "
                             "before T1 chemistry review")

    def test_t1_review_is_still_pending(self):
        with (T1_REVIEW / "T1_review_form_phase17.csv").open(encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(r["reviewer_decision"] == "PENDING" for r in rows))
        self.assertTrue(all(not r["reviewer_name"] for r in rows))
        self.assertTrue(all(not r["reviewer_signature"] for r in rows))
        summary = json.loads((T1_REVIEW / "T1_review_packet_summary.json").read_text(
            encoding="utf-8"))
        self.assertEqual(summary["status"], "STRUCTURE_CHEMISTRY_REVIEW_PENDING")

    def test_no_formal_interaction_energy_report_without_execution(self):
        target = ROOT / "05_载药计算" / "Phase18_UPA_Zr6首个局部QM相互作用报告.md"
        runs = json.loads((DFT18 / "cp2k_run_summary.json").read_text(encoding="utf-8"))
        fragment_runs = [r for r in runs["runs"]
                         if "/fragments/" in r["input"] and r["status"] != "NOT_RUN"]
        if not fragment_runs:
            self.assertFalse(target.exists(),
                             "E_int report must not exist before a real complex/host/guest run")
            self.assertFalse(list((ROOT / "05_载药计算").glob("Phase18_*E_int*")))

    def test_runs_and_failures_are_preserved(self):
        runs = json.loads((DFT18 / "cp2k_run_summary.json").read_text(encoding="utf-8"))
        by_name = {Path(r["input"]).name: r for r in runs["runs"]}
        self.assertIn("water_dimer_d3bj.inp", by_name)
        self.assertEqual(by_name["water_dimer_d3bj.inp"]["status"], "OK_ENERGY")
        self.assertIsNotNone(by_name["water_dimer_d3bj.inp"]["energy_Ha"])
        # ZrO2 loaded the Zr KIND but did not converge; the failure is kept on disk.
        self.assertEqual(by_name["zro2_d3bj.inp"]["status"], "FAILED")
        self.assertTrue((DFT18 / "method_validation" / "zro2_d3bj.out").exists())
        self.assertTrue((DFT18 / "method_validation" / "zro2_d3bj.exit_code").exists())

    def test_d3_variants_differ_as_expected(self):
        runs = json.loads((DFT18 / "cp2k_run_summary.json").read_text(encoding="utf-8"))
        by_name = {Path(r["input"]).name: r for r in runs["runs"]}
        bj = by_name["water_dimer_d3bj.inp"]
        zero = by_name["water_dimer_d3zero.inp"]
        none = by_name["water_dimer_nod3.inp"]
        self.assertTrue(bj["dispersion_Ha"] < 0)
        self.assertTrue(zero["dispersion_Ha"] < 0)
        self.assertIsNone(none["dispersion_Ha"])
        # electronic SCF energy without dispersion should be nearly identical
        self.assertAlmostEqual(bj["energy_Ha"] - bj["dispersion_Ha"],
                               zero["energy_Ha"] - zero["dispersion_Ha"], places=5)
        self.assertAlmostEqual(bj["energy_Ha"] - bj["dispersion_Ha"],
                               none["energy_Ha"], places=5)

    def test_upa_inputs_are_not_marked_executed(self):
        summary = json.loads((UPA18 / "inputs" / "upa_qm_input_summary.json").read_text(
            encoding="utf-8"))
        self.assertEqual(summary["execution"], "NOT_EXECUTED")
        self.assertEqual(summary["n_inputs"], 20)

    def test_probe_used_real_data_file_entries(self):
        probe = json.loads((MGMT / "Phase18_CP2K运行时探测.json").read_text(encoding="utf-8"))
        basis = probe["data_entries"]["basis"]
        potential = probe["data_entries"]["potential"]
        self.assertIn("Zr TZV2P-MOLOPT-SR-GTH", basis)
        self.assertIn("Zr GTH-PBE-q12", potential)
        for el in ("H", "C", "N", "O", "F"):
            self.assertIn(f"{el} TZV2P-MOLOPT-GTH", basis)
            self.assertIn(f"{el} GTH-PBE-q{ {'H':1,'C':4,'N':5,'O':6,'F':7}[el] }".replace(" ", ""),
                          {k.replace(" ", "") for k in potential})

    def test_phase18_reports_exist(self):
        for rel in [
            "00_项目管理/Phase18_基线与遗留问题审计.md",
            "00_项目管理/Phase18_QM运行时与资源验证报告.md",
            "00_项目管理/Phase18_计算推进与门控矩阵.md",
            "04_MOF_MCOF/Phase18_CP2K输入完整性审计.md",
            "04_MOF_MCOF/Phase18_DFT方法学与收敛性报告.md",
            "03_UPA分子研究/Phase18_UPA独立QM与improper验证报告.md",
            "99_执行报告/Phase18_执行报告.md",
        ]:
            self.assertTrue((ROOT / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main()
