#!/usr/bin/env python
"""Phase 21 guard tests: resources, T1, E_int, HPC bundle, frozen files."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase21_force_compare as fc  # noqa: E402
import phase21_resource_gate as gate  # noqa: E402

BUNDLE = ROOT / "00_项目管理" / "Phase21_HPC_submission_bundle"
UPA = ROOT / "03_UPA分子研究" / "Phase21_UPA_QM"
T1_FORM = (ROOT / "04_MOF_MCOF" / "Phase19_T1结构化学审核资料包" /
           "T1_review_form_phase19.csv")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestResourceGate(unittest.TestCase):
    def test_missing_estimate_refused(self):
        v = gate.gate(None, 20000)
        self.assertFalse(v["allowed"])
        self.assertIn("NO_TASK_ESTIMATE", v["reasons"])

    def test_estimate_below_historical_peak_refused(self):
        v = gate.gate(8000, 20000, historical_peak_mb=8701)
        self.assertFalse(v["allowed"])
        self.assertTrue(any("BELOW_HISTORICAL_PEAK" in r for r in v["reasons"]))

    def test_insufficient_memory_refused(self):
        v = gate.gate(8701, 8590, min_free_mb=1800)
        self.assertFalse(v["allowed"])
        self.assertTrue(any("INSUFFICIENT_MEMORY" in r for r in v["reasons"]))

    def test_cp2k_running_refused(self):
        v = gate.gate(8701, 20000, cp2k_running=True)
        self.assertFalse(v["allowed"])

    def test_enough_memory_allowed(self):
        v = gate.gate(8701, 20000, min_free_mb=1800)
        self.assertTrue(v["allowed"])
        self.assertEqual(v["required_mb"], 10501)

    def test_wsl1_uses_memfree_not_derived(self):
        v = gate.gate(5000, 7000, mem_available_mb=None)
        self.assertEqual(v["mem_basis"], "MemFree_CONSERVATIVE")
        self.assertEqual(v["free_mb"], 7000)

    def test_memavailable_used_when_present(self):
        v = gate.gate(5000, 7000, mem_available_mb=9000)
        self.assertEqual(v["mem_basis"], "MemAvailable")
        self.assertTrue(v["allowed"])

    def test_parse_meminfo_kb_to_mb(self):
        info = gate.parse_meminfo("MemTotal: 16571704 kB\nMemFree: 8590836 kB\nSwapFree: 34146748 kB\n")
        self.assertEqual(info["MemTotal"], 16183)
        self.assertEqual(info["MemFree"], 8389)
        self.assertEqual(info["SwapFree"], 33346)


class TestRunnerSafety(unittest.TestCase):
    def test_runner_requires_estimate_and_has_no_6000_default(self):
        t = (ROOT / "07_科研代码" / "scripts" / "phase21_run_cp2k.sh").read_text(encoding="utf-8")
        self.assertIn("EST_RSS_MB is required", t)
        self.assertIn("EST_RSS_MB:-", t)
        self.assertNotIn("EST_RSS_MB:-6000", t)
        self.assertIn("mem_free_mb", t)
        self.assertIn("MemFree_CONSERVATIVE", t)
        self.assertIn("pgrep -af 'cp2k\\.psmp'", t)
        self.assertIn("RSS_UNAVAILABLE", t)

    def test_registry_has_no_unconditional_pass(self):
        t = (ROOT / "07_科研代码" / "scripts" /
             "phase21_build_master_summary.py").read_text(encoding="utf-8")
        self.assertNotIn("all(True for _ in rows)", t)
        self.assertIn("coverage_complete", t)


class TestT1StillBlocked(unittest.TestCase):
    def test_review_form_all_pending_and_blank(self):
        with T1_FORM.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 11)
        self.assertEqual({r["decision"] for r in rows}, {"PENDING"})
        for r in rows:
            self.assertEqual(r["reviewer"], "")
            self.assertEqual(r["date"], "")
            self.assertEqual(r["signature"], "")

    def test_phase21_summary_does_not_sign(self):
        p = ROOT / "04_MOF_MCOF" / "Phase21_T1专家审核决策摘要.md"
        self.assertTrue(p.exists())
        t = p.read_text(encoding="utf-8")
        self.assertIn("A = `BLOCKED`", t)
        self.assertIn("F = `BLOCKED`", t)
        self.assertIn("不是**审核结果", t)
        self.assertNotIn("reviewer:", t)

    def test_no_fragment_qm_output(self):
        for p in (ROOT / "04_MOF_MCOF").rglob("fragments/*/*.inp"):
            self.assertFalse(p.with_suffix(".out").exists(),
                             f"fragment QM executed without T1 approval: {p}")

    def test_no_phase21_eint_report(self):
        hits = [p for p in (ROOT / "05_载药计算").rglob("*")
                if p.is_file() and "Phase21" in p.name]
        self.assertEqual(hits, [])


class TestForce300Audit(unittest.TestCase):
    def test_force300_geometry_is_same_as_force250(self):
        audit = fc.audit_inputs(
            ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp",
            UPA / "forces/upa_neutral_c1_force300.inp")
        self.assertTrue(audit["same_geometry"])
        self.assertTrue(audit["element_sequence_identical"])
        self.assertEqual(audit["max_coordinate_diff_A"], 0.0)
        self.assertFalse(audit["force300_output_exists"])

    def test_force300_input_uses_300_ry(self):
        t = (UPA / "forces/upa_neutral_c1_force300.inp").read_text(encoding="utf-8")
        self.assertIn("CUTOFF 300", t)
        self.assertIn("ENERGY_FORCE", t)


class TestImproperAnchors(unittest.TestCase):
    def test_four_anchors_and_signed_convention(self):
        d = UPA / "improper_anchors"
        names = sorted(p.name for p in d.glob("anchor_*.inp"))
        self.assertEqual(names, ["anchor_devm05.inp", "anchor_devm30.inp",
                                 "anchor_devp00.inp", "anchor_devp30.inp"])
        with (d / "anchor_manifest.csv").open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            self.assertAlmostEqual(float(r["signed"]), float(r["requested"]), places=4)
        self.assertAlmostEqual(float(next(r for r in rows if r["tag"] == "devm30")["achieved"]), 150.0, places=3)
        self.assertAlmostEqual(float(next(r for r in rows if r["tag"] == "devp30")["achieved"]), -150.0, places=3)

    def test_anchor_geometry_matches_phase20(self):
        # signed -30 has target 150, which is Phase 20's requested +30 point.
        pairs = {"anchor_devm30.xyz": "scan_neutral_devp30.xyz",
                 "anchor_devm05.xyz": "scan_neutral_devp05.xyz",
                 "anchor_devp00.xyz": "scan_neutral_devp00.xyz",
                 "anchor_devp30.xyz": "scan_neutral_devm30.xyz"}
        p21 = UPA / "improper_anchors"
        p20 = ROOT / "03_UPA分子研究/Phase20_improper_QM/scan250"

        def xyz(p):
            ls = p.read_text(encoding="utf-8").splitlines()
            n = int(ls[0].split()[0])
            return [l.split() for l in ls[2:2 + n]]
        for a, b in pairs.items():
            x, y = xyz(p21 / a), xyz(p20 / b)
            diff = max(abs(float(u[k]) - float(v[k]))
                       for u, v in zip(x, y) for k in (1, 2, 3))
            self.assertLess(diff, 1e-5, a)


class TestRestraintInputStructure(unittest.TestCase):
    def test_correct_sections_present(self):
        t = (ROOT / "04_MOF_MCOF/Phase21_restraint/restraint_acetamide_k050.inp").read_text(encoding="utf-8")
        self.assertIn("&COLVAR", t)
        self.assertIn("&TORSION", t)
        self.assertIn("&COLLECTIVE", t)
        self.assertIn("&RESTRAINT", t)
        self.assertIn("TARGET [deg]", t)
        self.assertIn("K [kcalmol]", t)
        # ATOMS must be inside TORSION, never directly inside COLLECTIVE.
        coll = t.split("&COLLECTIVE", 1)[1].split("&END COLLECTIVE", 1)[0]
        self.assertNotIn("ATOMS", coll)


class TestHpcBundle(unittest.TestCase):
    def test_bundle_has_no_outputs(self):
        if not BUNDLE.exists():
            self.skipTest("HPC bundle not generated")
        self.assertEqual(list(BUNDLE.rglob("*.out")), [])
        self.assertEqual(list(BUNDLE.rglob("*.exit_code")), [])

    def test_job_manifest_all_not_run(self):
        p = BUNDLE / "job_manifest.csv"
        if not p.exists():
            self.skipTest("HPC bundle not generated")
        with p.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertTrue(rows)
        self.assertEqual({r["status"] for r in rows}, {"NOT_RUN"})

    def test_bundle_readme_says_not_submitted(self):
        t = (BUNDLE / "README.md").read_text(encoding="utf-8")
        self.assertIn("not submitted", t)
        self.assertIn("No remote allocation", t)

    def test_bundle_hashes_verify(self):
        p = BUNDLE / "SHA256SUMS.csv"
        if not p.exists():
            self.skipTest("HPC bundle not generated")
        with p.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            self.assertEqual(sha(BUNDLE / r["relative_path"]), r["sha256"], r["relative_path"])


class TestFrozenPhase20Files(unittest.TestCase):
    def test_phase20_registry_files_unchanged(self):
        manifest = ROOT / "00_项目管理" / "Phase20_新增文件SHA256.csv"
        with manifest.open(encoding="utf-8-sig", newline="") as fh:
            rows = {r["relative_path"]: r["sha256"] for r in csv.DictReader(fh)}
        for rel in ("04_MOF_MCOF/Phase20_QM_master_run_summary.csv",
                    "04_MOF_MCOF/Phase20_QM_master_run_summary.json",
                    "03_UPA分子研究/Phase20_improper_QM/scan250/improper_scan_neutral_amide250.csv"):
            self.assertIn(rel, rows)
            self.assertEqual(sha(ROOT / rel), rows[rel], rel)

    def test_no_phase21_parameter_overwrite(self):
        for p in (ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField").rglob("*"):
            self.assertNotIn("Phase21", p.name)


if __name__ == "__main__":
    unittest.main()
