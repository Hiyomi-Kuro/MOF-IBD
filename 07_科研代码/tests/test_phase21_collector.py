#!/usr/bin/env python
"""Phase 21 collector tests: all four GEO_OPT criteria and the new statuses.

The real Phase 20 250 Ry pre-optimisation output is the primary regression.  All
other fixtures are synthetic CP2K-shaped text marked ``SYNTHETIC_TEST_ONLY``;
they exercise one criterion at a time and can never be mistaken for a run.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase21_collect_cp2k as c21  # noqa: E402

REAL_PREOPT = (ROOT / "03_UPA分子研究" / "Phase20_UPA_QM" / "preopt" /
               "upa_neutral_c1_preopt250.out")
FIX = ROOT / ".tmp" / "runs" / "2026-12-09" / "phase21" / f"unit_fixtures_{os.getpid()}"

HEADER = (
    "# SYNTHETIC_TEST_ONLY - CP2K-shaped text, not a real calculation\n"
    " GLOBAL| Run type                                              {run_type}\n"
    " CP2K| version string:                                         CP2K version 2026.2\n"
)


def scf(steps=5, energy=-100.0):
    return (f" *** SCF run converged in {steps:4d} steps ***\n\n"
            f"  Total energy:                                   {energy:.14f}\n")


def energy_line(e=-100.0):
    return f" ENERGY| Total FORCE_EVAL ( QS ) energy [hartree]           {e:.14f}\n"


def opt(step, e, max_dr=0.0005, rms_dr=0.0002, max_f=0.0002, rms_f=0.0001,
        flag=True, include=None):
    include = include or {"max_dr", "rms_dr", "max_f", "rms_f"}
    lines = [
        " OPT| **************************************************************************",
        f" OPT| Step number                                                              {step}",
        " OPT| Optimization method                                                   BFGS",
        f" OPT| Total energy [hartree]                                     {e:.10f}",
        " OPT| Used time [s]                                                      10.000",
        " OPT| **************************************************************************",
    ]
    if "max_dr" in include:
        lines += [f" OPT| Maximum step size                                              {max_dr:.10f}",
                  " OPT| Convergence limit for maximum step size                       0.0030000000",
                  f" OPT| Maximum step size is converged                                          {'YES' if flag else 'NO'}"]
    if "rms_dr" in include:
        lines += [f" OPT| RMS step size                                                  {rms_dr:.10f}",
                  " OPT| Convergence limit for RMS step size                           0.0015000000",
                  f" OPT| RMS step size is converged                                              {'YES' if flag else 'NO'}"]
    if "max_f" in include:
        lines += [f" OPT| Maximum gradient                                               {max_f:.10f}",
                  " OPT| Convergence limit for maximum gradient                        0.0004500000",
                  f" OPT| Maximum gradient is converged                                           {'YES' if flag else 'NO'}"]
    if "rms_f" in include:
        lines += [f" OPT| RMS gradient                                                   {rms_f:.10f}",
                  " OPT| Convergence limit for RMS gradient                            0.0003000000",
                  f" OPT| RMS gradient is converged                                               {'YES' if flag else 'NO'}"]
    return "\n".join(lines) + "\n"


def step_header(n):
    return (" --------------------------\n"
            f" OPTIMIZATION STEP:      {n}\n"
            " --------------------------\n")


def write(name, text, exit_code="0"):
    FIX.mkdir(parents=True, exist_ok=True)
    path = FIX / name
    path.write_text(text, encoding="utf-8")
    if exit_code is not None:
        (FIX / name.replace(".out", ".exit_code")).write_text(str(exit_code), encoding="utf-8")
    return path


def check(name, text, exit_code="0"):
    path = write(name, text, exit_code)
    rec = c21.parse_out(path)
    code = int(exit_code) if exit_code is not None else None
    status, note = c21.classify(rec, code)
    return status, note, rec


class TestRealPhase20Preopt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec = c21.parse_out(REAL_PREOPT)
        cls.status, cls.note = c21.classify(cls.rec, 0)

    def test_status_is_max_iter_not_ok(self):
        self.assertEqual(self.status, "GEO_OPT_NOT_CONVERGED")
        self.assertNotEqual(self.status, "OK_GEO_OPT")
        self.assertNotEqual(self.status, "OK_ENERGY")

    def test_all_four_criteria_parsed(self):
        self.assertAlmostEqual(self.rec["geo_opt_max_dr"], 0.0408319003, places=10)
        self.assertAlmostEqual(self.rec["geo_opt_rms_dr"], 0.0109544091, places=10)
        self.assertAlmostEqual(self.rec["geo_opt_max_force"], 0.0084017381, places=10)
        self.assertAlmostEqual(self.rec["geo_opt_rms_force"], 0.0015668328, places=10)

    def test_printed_limits(self):
        self.assertEqual(self.rec["geo_opt_dr_limits"], [0.003, 0.0015])
        self.assertEqual(self.rec["geo_opt_force_limits"], [0.00045, 0.0003])

    def test_each_criterion_fails(self):
        for key in ("max_dr", "rms_dr", "max_force", "rms_force"):
            self.assertFalse(self.rec["geo_opt_criteria"][key]["pass"], key)
            self.assertFalse(self.rec["geo_opt_criteria"][key]["converged_flag"], key)

    def test_last_step_is_complete_but_not_converged(self):
        self.assertTrue(self.rec["geo_opt_last_step_complete"])
        self.assertFalse(self.rec["geo_opt_criteria_pass"])
        self.assertFalse(self.rec["geo_opt_converged"])

    def test_steps_and_scf_blocks(self):
        self.assertEqual(self.rec["geo_opt_steps_completed"], 8)
        self.assertEqual(self.rec["geo_opt_steps_started"], 8)
        self.assertEqual(self.rec["n_scf_blocks"], 9)


class TestGeoOptFourCriteria(unittest.TestCase):
    def test_all_four_pass_is_ok(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf() + energy_line()
                + opt(0, -100.0, max_dr=0.04, rms_dr=0.01, max_f=0.01, rms_f=0.004,
                      flag=False)
                + step_header(1) + scf(4, -100.01) + energy_line(-100.01)
                + opt(1, -100.01)
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, _, rec = check("geo_all_pass.out", text)
        self.assertEqual(status, "OK_GEO_OPT")
        self.assertTrue(rec["geo_opt_converged"])

    def test_only_max_force_passes_is_inconsistent(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + opt(0, -100.0, max_dr=0.04, rms_dr=0.01, max_f=0.0002, rms_f=0.004,
                      flag=False)
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, _, rec = check("geo_only_maxforce.out", text)
        self.assertEqual(status, "GEO_OPT_OUTPUT_INCONSISTENT")
        self.assertTrue(rec["geo_opt_criteria"]["max_force"]["pass"])
        self.assertFalse(rec["geo_opt_criteria"]["rms_force"]["pass"])

    def test_rms_force_fails(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + opt(0, -100.0, max_dr=0.0005, rms_dr=0.0002,
                      max_f=0.0002, rms_f=0.0004, flag=False)
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, _, rec = check("geo_rmsforce_fail.out", text)
        self.assertEqual(status, "GEO_OPT_OUTPUT_INCONSISTENT")
        self.assertFalse(rec["geo_opt_criteria"]["rms_force"]["pass"])

    def test_max_dr_fails(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + opt(0, -100.0, max_dr=0.004, rms_dr=0.0002,
                      max_f=0.0002, rms_f=0.0001, flag=False)
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, _, rec = check("geo_maxdr_fail.out", text)
        self.assertEqual(status, "GEO_OPT_OUTPUT_INCONSISTENT")
        self.assertFalse(rec["geo_opt_criteria"]["max_dr"]["pass"])

    def test_rms_dr_fails(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + opt(0, -100.0, max_dr=0.0005, rms_dr=0.002,
                      max_f=0.0002, rms_f=0.0001, flag=False)
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, _, rec = check("geo_rmsdr_fail.out", text)
        self.assertEqual(status, "GEO_OPT_OUTPUT_INCONSISTENT")
        self.assertFalse(rec["geo_opt_criteria"]["rms_dr"]["pass"])

    def test_missing_metric_is_completion_unverified(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + opt(0, -100.0, include={"max_dr", "rms_dr", "max_f"})
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, note, rec = check("geo_missing_rmsf.out", text)
        self.assertEqual(status, "GEO_OPT_COMPLETION_UNVERIFIED")
        self.assertFalse(rec["geo_opt_last_step_complete"])

    def test_marker_and_flags_conflict(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + opt(0, -100.0, max_dr=0.0005, rms_dr=0.0002,
                      max_f=0.0002, rms_f=0.0001, flag=False)
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, _, _ = check("geo_marker_conflict.out", text)
        self.assertEqual(status, "GEO_OPT_OUTPUT_INCONSISTENT")

    def test_four_metrics_but_marker_missing_is_not_ok(self):
        text = HEADER.format(run_type="GEO_OPT") + scf() + opt(0, -100.0)
        for code in ("0", None, "1"):
            status, _, _ = check(f"geo_nomarker_{code}.out", text, code)
            self.assertNotEqual(status, "OK_GEO_OPT", code)
            self.assertNotEqual(status, "OK_ENERGY", code)

    def test_max_iter(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + opt(0, -100.0, max_dr=0.04, rms_dr=0.01, max_f=0.01, rms_f=0.004,
                      flag=False)
                + "\n MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED\n")
        status, _, _ = check("geo_maxiter21.out", text)
        self.assertEqual(status, "GEO_OPT_NOT_CONVERGED")

    def test_sigterm(self):
        text = HEADER.format(run_type="GEO_OPT") + scf() + opt(0, -100.0)
        status, _, _ = check("geo_sigterm21.out", text, exit_code="143")
        self.assertEqual(status, "OPERATOR_STOP")

    def test_scf_failure(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + " SCF run NOT converged\n [ABORT] SCF run NOT converged\n")
        status, _, _ = check("geo_scf_fail21.out", text, exit_code="1")
        self.assertEqual(status, "SCF_NOT_CONVERGED")

    def test_segfault(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf()
                + "\n Segmentation fault (core dumped)\nSIGSEGV\n")
        status, _, _ = check("geo_segv21.out", text, exit_code="139")
        self.assertEqual(status, "SEGFAULT")

    def test_phase21_input_error_signatures(self):
        cases = {
            "fire": " invalid value for enumeration:FIRE\n",
            "constraint": " Constraint section error: you have to specify ...\n",
            "subsection": " unknown subsection COLLECTIVE_VARIABLES of section CONSTRAINT\n",
        }
        for name, line in cases.items():
            text = HEADER.format(run_type="ENERGY") + line
            status, _, _ = check(f"input_error_{name}.out", text, exit_code="1")
            self.assertEqual(status, "INPUT_ERROR", name)


class TestTaxonomy(unittest.TestCase):
    def test_new_statuses_present(self):
        self.assertIn("GEO_OPT_COMPLETION_UNVERIFIED", c21.STATUSES)
        self.assertIn("GEO_OPT_OUTPUT_INCONSISTENT", c21.STATUSES)

    def test_old_statuses_kept(self):
        for s in ("NOT_RUN", "INCOMPLETE", "INPUT_ERROR", "SCF_NOT_CONVERGED",
                  "CP2K_ABORT", "MPI_ABORT", "SEGFAULT", "OK_ENERGY",
                  "OK_GEO_OPT", "GEO_OPT_NOT_CONVERGED", "OK_VIBRATIONAL",
                  "OK_BSSE", "OPERATOR_STOP"):
            self.assertIn(s, c21.STATUSES)


if __name__ == "__main__":
    unittest.main()
