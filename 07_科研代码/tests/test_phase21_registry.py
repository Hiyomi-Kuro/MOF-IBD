#!/usr/bin/env python
"""Phase 21 registry coverage tests: no unconditional PASS.

Each fixture is built in ``.tmp`` and is synthetic.  The tests prove that a
missing required root, a duplicate path, a duplicate run_id, an unregistered
input, a missing expected count or a missing key input all flip
``coverage_complete`` to false.
"""
from __future__ import annotations

import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase21_build_master_summary as reg  # noqa: E402

BASE = ROOT / ".tmp" / "runs" / "2026-12-09" / "phase21" / f"registry_fixture_{os.getpid()}"

INPUT = """# SYNTHETIC_TEST_ONLY registry fixture
&GLOBAL
  PROJECT fixture
  RUN_TYPE ENERGY
&END GLOBAL
&FORCE_EVAL
  METHOD Quickstart
  &DFT
    &MGRID
      CUTOFF 250
      REL_CUTOFF 80
    &END MGRID
    &POISSON
      PERIODIC NONE
      PSOLVER ANALYTIC
    &END POISSON
  &END DFT
  &SUBSYS
    &CELL
      ABC 20 20 20
      PERIODIC NONE
    &END CELL
    &COORD
      H 10 10 10
      H 10 10 10.8
    &END COORD
  &END SUBSYS
&END FORCE_EVAL
"""


def reset():
    if BASE.exists():
        shutil.rmtree(BASE)
    BASE.mkdir(parents=True)


def inp(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(INPUT, encoding="utf-8")


class TestCoverage(unittest.TestCase):
    def setUp(self):
        reset()

    def test_complete_tree_passes_and_optional_skips(self):
        inp(BASE / "req_a" / "a.inp")
        result = reg.build(["req_a"], base=BASE, optional_roots=["opt_missing"],
                           expected_min={"req_a": 1}, required_inputs=["req_a/a.inp"])
        self.assertTrue(result["coverage_complete"])
        self.assertEqual(result["errors"], [])
        self.assertTrue(any(s["status"] == "SKIPPED" for s in result["root_status"]))

    def test_missing_required_root_fails(self):
        result = reg.build(["does_not_exist"], base=BASE)
        self.assertFalse(result["coverage_complete"])
        self.assertTrue(any("required root missing" in e for e in result["errors"]))

    def test_duplicate_root_fails(self):
        inp(BASE / "req_a" / "a.inp")
        result = reg.build(["req_a", "req_a"], base=BASE)
        self.assertFalse(result["coverage_complete"])
        self.assertTrue(any("duplicate input" in e for e in result["errors"]))

    def test_duplicate_run_id_fails(self):
        inp(BASE / "root_one" / "same" / "dup.inp")
        inp(BASE / "root_two" / "same" / "dup.inp")
        result = reg.build(["root_one", "root_two"], base=BASE)
        self.assertFalse(result["coverage_complete"])
        self.assertTrue(any("duplicate run_id" in e for e in result["errors"]))

    def test_unregistered_input_fails(self):
        inp(BASE / "req_a" / "a.inp")
        inp(BASE / "watch" / "stray.inp")
        result = reg.build(["req_a"], base=BASE, watch_roots=["watch"])
        self.assertFalse(result["coverage_complete"])
        self.assertTrue(any("outside registered roots" in e for e in result["errors"]))

    def test_missing_expected_count_fails(self):
        inp(BASE / "req_a" / "a.inp")
        result = reg.build(["req_a"], base=BASE, expected_min={"req_a": 2})
        self.assertFalse(result["coverage_complete"])
        self.assertTrue(any("missing expected inputs" in e for e in result["errors"]))

    def test_missing_key_input_fails(self):
        inp(BASE / "req_a" / "a.inp")
        result = reg.build(["req_a"], base=BASE, required_inputs=["req_a/absent.inp"])
        self.assertFalse(result["coverage_complete"])

    def test_missing_baseline_input_fails(self):
        inp(BASE / "req_a" / "a.inp")
        result = reg.build(["req_a"], base=BASE,
                           baseline_inputs=["03_UPA分子研究/removed.inp"])
        self.assertFalse(result["coverage_complete"])
        self.assertTrue(any("baseline input no longer registered" in e
                            for e in result["errors"]))

    def test_no_rows_is_not_automatically_complete(self):
        result = reg.build([], base=BASE)
        self.assertFalse(result["coverage_complete"])


class TestRealRegistry(unittest.TestCase):
    def test_phase21_registry_reports_some_verdict(self):
        path = ROOT / "04_MOF_MCOF" / "Phase21_QM_master_run_summary.json"
        if not path.exists():
            self.skipTest("Phase 21 registry has not been generated yet")
        import json
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("coverage_complete", data)
        self.assertIn("root_status", data)
        self.assertIsInstance(data["coverage_errors"], list)


if __name__ == "__main__":
    unittest.main()
