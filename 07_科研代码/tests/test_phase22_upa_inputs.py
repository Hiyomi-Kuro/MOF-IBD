#!/usr/bin/env python
"""Phase 22 UPA input tests: four thresholds, WFN policy, no production early."""
from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase19_cp2k_inputs as core  # noqa: E402
import phase21_resource_gate as gate  # noqa: E402
import phase22_build_upa_inputs as upa  # noqa: E402

OUTDIR = ROOT / "03_UPA分子研究/Phase22_UPA_QM/optimizers"
AUDIT = ROOT / "03_UPA分子研究/Phase22_UPA_QM/optimizer_screen_audit.json"


class TestScreenInputs(unittest.TestCase):
    def test_four_candidates(self):
        with (OUTDIR / "screening_plan.csv").open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["label"] for r in rows], ["A", "B", "C", "D"])
        self.assertEqual([r["optimizer"] for r in rows], ["BFGS", "BFGS", "BFGS", "LBFGS"])
        self.assertEqual([r["trust_radius_A"] for r in rows], ["", "0.1", "0.05", ""])

    def test_thresholds_and_wfn_policy(self):
        with (OUTDIR / "screening_plan.csv").open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for row in rows:
            text = (ROOT / row["input"]).read_text(encoding="utf-8")
            for token in ("MAX_FORCE 0.00045", "MAX_DR 0.003",
                          "RMS_FORCE 0.0003", "RMS_DR 0.0015"):
                self.assertIn(token, text)
            self.assertIn("&RESTART ON", text)
            self.assertNotIn("QS_SCF 1", text)
            self.assertIn("SCF_GUESS ATOMIC", text)
            self.assertIn("CUTOFF 300", text)

    def test_identical_except_optimizer(self):
        data = json.loads(AUDIT.read_text(encoding="utf-8"))
        self.assertTrue(data["identical_except_optimizer"])
        self.assertEqual(data["non_optimizer_differences"], [])
        self.assertEqual(data["geometry"]["sha256"],
                         "8d2865671f7e042e5491964c1a25c2e2e72f681ec1910942906b51841fb1c492")

    def test_no_production_input(self):
        names = {p.name for p in OUTDIR.glob("*.inp")}
        self.assertFalse(any("production" in n for n in names))
        self.assertEqual(len(names), 4)

    def test_local_resource_gate_refuses_300Ry(self):
        data = json.loads(AUDIT.read_text(encoding="utf-8"))
        self.assertFalse(data["resource_gate"]["allowed"])
        self.assertTrue(any("INSUFFICIENT_MEMORY" in r
                            for r in data["resource_gate"]["reasons"]))


class TestContinuationGuard(unittest.TestCase):
    def test_continuation_without_outputs_refused(self):
        with self.assertRaises(SystemExit):
            upa.continuation("A", "s1")

    def test_restart_guess_requires_atomic_guess(self):
        base = "  &GEO_OPT\n    OPTIMIZER BFGS\n  &END GEO_OPT\n"
        with self.assertRaises(ValueError):
            upa.inject_geo_opt(base, optimizer="BFGS", max_iter=20, trust_radius=None,
                               write_wfn=False, restart_guess=True)
        out = upa.inject_geo_opt(base + "      SCF_GUESS ATOMIC\n", optimizer="BFGS",
                                 max_iter=20, trust_radius=None, write_wfn=False,
                                 restart_guess=True)
        self.assertIn("SCF_GUESS RESTART", out)
        self.assertIn("MAX_ITER 20", out)

    def test_inject_rejects_missing_geopt(self):
        with self.assertRaises(ValueError):
            upa.inject_geo_opt("no geo opt here", optimizer="BFGS", max_iter=20,
                               trust_radius=None, write_wfn=False, restart_guess=False)


class TestWFNPolicy(unittest.TestCase):
    def test_wfn_write_uses_end_of_run_not_each_scf(self):
        text = (OUTDIR / "upa_neutral_c1_screen_A.inp").read_text(encoding="utf-8")
        self.assertIn("&RESTART ON", text)
        self.assertNotIn("QS_SCF", text)


if __name__ == "__main__":
    unittest.main()
