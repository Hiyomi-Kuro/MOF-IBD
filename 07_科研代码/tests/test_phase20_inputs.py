#!/usr/bin/env python
"""Phase 20 evidence tests: registry coverage, inputs, gates, runner semantics.

These tests are guards on *this* phase's artefacts.  They intentionally read the
real files produced by the Phase 20 runs where available, and fall back to
structural checks only for things that cannot be re-executed in a unit test
(a full CP2K run).
"""
from __future__ import annotations

import csv
import hashlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase19_geometry as geom  # noqa: E402
import phase19_mm_improper as mm  # noqa: E402

MASTER_CSV = ROOT / "04_MOF_MCOF" / "Phase20_QM_master_run_summary.csv"
MASTER_JSON = ROOT / "04_MOF_MCOF" / "Phase20_QM_master_run_summary.json"
SCAN_DIR = ROOT / "03_UPA分子研究" / "Phase20_improper_QM" / "scan250"
PRMTOP = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField" / "neutral" / "UPA_neutral.prmtop"
FRCMOD = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField" / "neutral" / "UPA_neutral_gaff2.frcmod"
RUNNER = ROOT / "07_科研代码" / "scripts" / "phase20_run_cp2k.sh"
SMOKE = ROOT / ".tmp" / "runs" / "2026-12-09" / "phase20" / "smoke"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def master_rows():
    with MASTER_CSV.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


class TestMasterRegistryCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = master_rows()

    def test_registry_exists(self):
        self.assertTrue(MASTER_CSV.exists())
        self.assertTrue(MASTER_JSON.exists())
        self.assertGreaterEqual(len(self.rows), 33)

    def test_run_ids_unique(self):
        ids = [r["run_id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_six_method_inputs_registered(self):
        method = [r for r in self.rows if r["category"] == "method_sensitivity"]
        names = {Path(r["input"]).stem for r in method}
        for n in ("upa_neutral_m1_250_30_analytic", "upa_neutral_m2_300_30_analytic",
                  "upa_neutral_m3_300_35_analytic", "upa_neutral_m4_300_40_analytic",
                  "upa_neutral_m5_300_30_wavelet", "upa_neutral_m6_300_40_wavelet"):
            self.assertIn(n, names)

    def test_method_statuses_are_not_overstated(self):
        by = {Path(r["input"]).stem: r for r in self.rows}
        self.assertEqual(by["upa_neutral_m3_300_35_analytic"]["status"], "NOT_RUN")
        self.assertEqual(by["upa_neutral_m4_300_40_analytic"]["status"], "NOT_RUN")
        self.assertEqual(by["upa_neutral_m6_300_40_wavelet"]["status"], "NOT_RUN")
        self.assertEqual(by["upa_neutral_m5_300_30_wavelet"]["status"], "OPERATOR_STOP")
        self.assertIn(by["upa_neutral_m1_250_30_analytic"]["status"],
                      ("INCOMPLETE", "SCF_NOT_CONVERGED"))
        self.assertIn(by["upa_neutral_m2_300_30_analytic"]["status"],
                      ("INCOMPLETE", "SCF_NOT_CONVERGED"))

    def test_phase19_geo_opt_is_not_ok_energy(self):
        row = next(r for r in self.rows if r["input"].endswith("upa_neutral_c1_geo_opt.inp"))
        self.assertEqual(row["status"], "INCOMPLETE")
        self.assertEqual(row["geo_opt_completed"], "False")

    def test_every_phase19_input_is_listed(self):
        phase19 = [r for r in self.rows if r["stage"] == "Phase19"]
        self.assertEqual(len(phase19), 27)

    def test_no_zero_peak_rss(self):
        for r in self.rows:
            self.assertNotEqual(r["peak_rss_mb"], "0", r["input"])
            self.assertIn(r["peak_rss_mb"], ("RSS_UNAVAILABLE",) + tuple(
                str(v) for v in range(1, 40000)))

    def test_output_sha_present_when_executed(self):
        for r in self.rows:
            if r["status"] != "NOT_RUN":
                self.assertTrue(r["output_sha256"], r["input"])


class TestUpaInputs(unittest.TestCase):
    def test_neutral_feasibility_electronic_state(self):
        p = ROOT / "03_UPA分子研究" / "Phase20_UPA_QM" / "feasibility" / "upa_neutral_c1_ef250.inp"
        t = p.read_text(encoding="utf-8")
        self.assertIn("CHARGE 0", t)
        self.assertIn("MULTIPLICITY 1", t)
        self.assertIn("CUTOFF 250", t)
        self.assertIn("ENERGY_FORCE", t)

    def test_preopt_is_bounded(self):
        p = ROOT / "03_UPA分子研究" / "Phase20_UPA_QM" / "preopt" / "upa_neutral_c1_preopt250.inp"
        t = p.read_text(encoding="utf-8")
        self.assertIn("RUN_TYPE GEO_OPT", t)
        self.assertIn("MAX_FORCE 0.00045", t)
        self.assertIn("MAX_ITER 8", t)
        self.assertIn("CHARGE 0", t)
        self.assertIn("MULTIPLICITY 1", t)

    def test_n9_plus_input_keeps_charge_and_multiplicity(self):
        p = ROOT / "03_UPA分子研究" / "Phase19_UPA_QM" / "geo_opt" / "upa_N9_plus_c1_geo_opt.inp"
        t = p.read_text(encoding="utf-8")
        self.assertIn("CHARGE 1", t)
        self.assertIn("MULTIPLICITY 1", t)

    def test_restart_audit_says_not_usable(self):
        import json
        rec = json.loads((ROOT / "03_UPA分子研究" / "Phase20_UPA_QM" /
                          "restart_audit_phase20.json").read_text(encoding="utf-8"))
        self.assertFalse(rec["has_wavefunction"])
        self.assertFalse(rec["usable_for_restart"])
        self.assertTrue(rec["matches_trajectory_last_frame"])
        self.assertEqual(rec["n_atoms"], 46)


class TestImproperScan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = SCAN_DIR / "scan_manifest_neutral_amide250.csv"
        with cls.manifest.open(encoding="utf-8-sig", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_bidirectional_thirteen_points(self):
        devs = sorted(float(r["requested_deviation_deg"]) for r in self.rows)
        self.assertEqual(devs, [-30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30])

    def test_signs_map_to_opposite_torsions(self):
        plus = next(r for r in self.rows if float(r["requested_deviation_deg"]) == 30)
        minus = next(r for r in self.rows if float(r["requested_deviation_deg"]) == -30)
        self.assertAlmostEqual(float(plus["achieved_torsion_deg"]), 150.0, places=3)
        self.assertAlmostEqual(float(minus["achieved_torsion_deg"]), -150.0, places=3)
        self.assertGreater(float(plus["achieved_torsion_deg"]), 0)
        self.assertLess(float(minus["achieved_torsion_deg"]), 0)

    def test_actual_angle_recorded_and_used(self):
        for r in self.rows:
            achieved = float(r["achieved_torsion_deg"])
            dev = geom.improper_deviation(achieved, 180.0)
            self.assertAlmostEqual(dev, float(r["actual_deviation_deg"]), places=5)
            self.assertLess(abs(dev - abs(float(r["requested_deviation_deg"]))), 0.01)

    def test_qm_and_mm_share_the_same_xyz(self):
        with (SCAN_DIR / "mm_neutral_amide250" / "mm_energies.csv").open(
                encoding="utf-8-sig", newline="") as fh:
            mmrows = {r["tag"]: r for r in csv.DictReader(fh)}
        for r in self.rows:
            self.assertEqual(mmrows[r["tag"]]["xyz_sha256"], r["xyz_sha256"])
            atoms = mm.read_xyz(ROOT / r["xyz"])
            mm.check_order(atoms, PRMTOP)   # raises on any element-order mismatch

    def test_mm_reproduces_phase19_points(self):
        with (SCAN_DIR / "mm_neutral_amide250" / "mm_energies.csv").open(
                encoding="utf-8-sig", newline="") as fh:
            by = {r["tag"]: r for r in csv.DictReader(fh)}
        # Phase 19 values at 0/5/10/20/30 degrees (same geometry, same prmtop).
        for tag, expected in (("devp00", 24.1458), ("devp05", 24.811),
                              ("devp10", 26.1249), ("devp20", 30.6677),
                              ("devp30", 37.6671)):
            self.assertAlmostEqual(float(by[tag]["mm_eptot_kcal"]), expected, places=3)

    def test_scan_is_labelled_rigid(self):
        self.assertEqual(self.rows[0]["mode"], "RIGID_SCAN_NO_RELAXATION")


class TestParameterIntegrity(unittest.TestCase):
    def test_original_frcmod_unchanged(self):
        manifest = ROOT / "00_项目管理" / "Phase15_输入与输出SHA256.csv"
        with manifest.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        key = "relative_path" if "relative_path" in rows[0] else "相对路径"
        hits = [r for r in rows if r[key].endswith("UPA_neutral_gaff2.frcmod")]
        self.assertTrue(hits, "frcmod not listed in the Phase 15 manifest")
        for r in hits:
            path = ROOT / r[key]
            self.assertEqual(sha(path), r["sha256"].strip().lower())

    def test_no_phase20_parameter_file_overwrites_phase15(self):
        phase15 = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField"
        for p in phase15.rglob("*"):
            self.assertNotIn("Phase20", p.name)


class TestT1Gate(unittest.TestCase):
    def test_t1_review_still_pending(self):
        p = ROOT / "04_MOF_MCOF" / "Phase19_T1结构化学审核资料包" / "T1_review_form_phase19.csv"
        with p.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertTrue(rows)
        statuses = {r["decision"] for r in rows}
        self.assertEqual(statuses, {"PENDING"})
        for r in rows:                       # no invented reviewer/date/signature
            self.assertEqual(r["reviewer"], "")
            self.assertEqual(r["date"], "")
            self.assertEqual(r["signature"], "")

    def test_no_fragment_qm_output(self):
        for p in (ROOT / "04_MOF_MCOF").rglob("fragments/*/*.inp"):
            self.assertFalse(p.with_suffix(".out").exists(),
                             f"fragment QM was executed without T1 approval: {p}")

    def test_no_interaction_energy_report(self):
        hits = [p for p in (ROOT / "05_载药计算").rglob("*")
                if p.is_file() and ("Phase19" in p.name or "Phase20" in p.name)]
        self.assertEqual(hits, [])


class TestRunnerScript(unittest.TestCase):
    """Structural guards; the behavioural proof is the real smoke run (§P2)."""

    def test_runner_changes_into_input_directory(self):
        t = RUNNER.read_text(encoding="utf-8")
        self.assertIn('inp_dir="$(cd "$(dirname "$inp")" && pwd)"', t)
        self.assertIn('cd "$inp_dir"', t)

    def test_runner_refuses_overwrite(self):
        t = RUNNER.read_text(encoding="utf-8")
        self.assertIn("refusing to overwrite existing output", t)
        self.assertIn("refusing to overwrite existing artefact", t)

    def test_runner_never_writes_zero_rss(self):
        t = RUNNER.read_text(encoding="utf-8")
        self.assertIn("RSS_UNAVAILABLE", t)

    def test_runner_serialises_cp2k(self):
        t = RUNNER.read_text(encoding="utf-8")
        self.assertIn("pgrep -af 'cp2k\\.psmp'", t)

    def test_smoke_artifacts_stayed_in_input_directory(self):
        if not SMOKE.exists():
            self.skipTest("smoke directory not present on this machine")
        outs = list(SMOKE.glob("*.out"))
        self.assertTrue(outs, "no smoke output found")
        self.assertTrue((SMOKE / (outs[0].stem + ".resources")).exists())
        self.assertTrue((SMOKE / (outs[0].stem + ".exit_code")).exists())
        # Nothing from the smoke project may have leaked into the repository root.
        leaked = [p for p in ROOT.glob("*phase20_smoke*")]
        self.assertEqual(leaked, [])


if __name__ == "__main__":
    unittest.main()
