#!/usr/bin/env python
"""Phase 20 collector tests: completion-aware status classification.

The real Phase 19 neutral-UPA ``GEO_OPT`` output is used as the primary
regression: it converged its SCF, completed two OPT reports and was then
interrupted, and Phase 19 wrongly called it ``OK_ENERGY``.

Every other fixture is synthetic CP2K-shaped text marked
``SYNTHETIC_TEST_ONLY`` so it can never be mistaken for a real run.  The BSSE
fixtures are the real Phase 18 water-dimer counterpoise output (full and
truncated), because the BSSE parser is shared with Phase 19.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase20_collect_cp2k as c20  # noqa: E402

PHASE19_GEO = (ROOT / "03_UPA分子研究" / "Phase19_UPA_QM" / "geo_opt" /
               "upa_neutral_c1_geo_opt.out")
BSse_OUT = ROOT / "04_MOF_MCOF" / "Phase18_DFT" / "method_validation" / "water_dimer_bsse.out"
FIX = ROOT / ".tmp" / "runs" / "2026-12-09" / "phase20" / "unit_fixtures_phase20"

HEADER = (
    "# SYNTHETIC_TEST_ONLY - CP2K-shaped text, not a real calculation\n"
    " GLOBAL| Run type                                              {run_type}\n"
    " CP2K| version string:                                         CP2K version 2026.2\n"
)


def scf(steps: int, energy: float) -> str:
    return (f" *** SCF run converged in {steps:4d} steps ***\n\n"
            f"  Total energy:                                   {energy:.14f}\n")


def energy_line(e: float) -> str:
    return f" ENERGY| Total FORCE_EVAL ( QS ) energy [hartree]           {e:.14f}\n"


def opt(step: int, e: float, maxg: float, rms: float, mem: int = 1000) -> str:
    return (
        " OPT| **************************************************************************\n"
        f" OPT| Step number                                                              {step}\n"
        " OPT| Optimization method                                                   BFGS\n"
        f" OPT| Total energy [hartree]                                     {e:.10f}\n"
        " OPT| Used time [s]                                                      10.000\n"
        " OPT| **************************************************************************\n"
        f" OPT| Estimated peak process memory [MiB]                                   {mem}\n"
        f" OPT| Maximum gradient                                              {maxg:.10f}\n"
        f" OPT| Convergence limit for maximum gradient                        0.0004500000\n"
        f" OPT| RMS gradient                                                  {rms:.10f}\n"
        f" OPT| Convergence limit for RMS gradient                            0.0003000000\n")


def opt_step_header(n: int) -> str:
    return (" --------------------------\n"
            f" OPTIMIZATION STEP:      {n}\n"
            " --------------------------\n")


def write(name: str, text: str, exit_code="0") -> Path:
    FIX.mkdir(parents=True, exist_ok=True)
    path = FIX / name
    path.write_text(text, encoding="utf-8")
    (FIX / name.replace(".out", ".exit_code")).write_text(str(exit_code), encoding="utf-8")
    return path


def classify_fixture(name, text, exit_code="0"):
    path = write(name, text, exit_code=exit_code)
    rec = c20.parse_out(path)
    status, _note = c20.classify(rec, int(exit_code) if exit_code is not None else None)
    return status, rec


class TestRealPhase19GeoOpt(unittest.TestCase):
    """The exact output Phase 19 misclassified as OK_ENERGY."""

    @classmethod
    def setUpClass(cls):
        cls.rec = c20.parse_out(PHASE19_GEO)
        cls.status, cls.note = c20.classify(cls.rec, None)

    def test_is_not_ok_energy(self):
        self.assertNotEqual(self.status, "OK_ENERGY")

    def test_is_incomplete(self):
        self.assertEqual(self.status, "INCOMPLETE")

    def test_run_type(self):
        self.assertEqual(self.rec["run_type"], "GEO_OPT")

    def test_completion_marker_absent(self):
        self.assertFalse(self.rec["geo_opt_completed"])
        self.assertFalse(self.rec["geo_opt_hit_max_iter"])

    def test_real_opt_step_parsing(self):
        # CP2K 2026.2 prints "OPT| Step number", never "Information: Optimization step".
        self.assertEqual(self.rec["geo_opt_steps_completed"], 1)
        self.assertEqual(self.rec["geo_opt_steps_started"], 2)
        self.assertEqual([b["step"] for b in self.rec["opt_blocks"]], [0, 1])

    def test_initial_and_final_step_energies(self):
        self.assertAlmostEqual(self.rec["geo_opt_initial_energy_Ha"], -255.6329000513, places=10)
        self.assertAlmostEqual(self.rec["geo_opt_final_energy_Ha"], -255.6394388496, places=10)

    def test_last_scf_energy_is_not_the_final_geometry_energy(self):
        # SCF of the unfinished third step converged at -255.6422310901 Ha.
        self.assertAlmostEqual(self.rec["geo_opt_last_scf_energy_Ha"], -255.6422310901, places=10)
        self.assertNotAlmostEqual(self.rec["geo_opt_last_scf_energy_Ha"],
                                  self.rec["geo_opt_final_energy_Ha"], places=6)

    def test_forces_from_the_last_completed_step(self):
        self.assertAlmostEqual(self.rec["geo_opt_max_force"], 0.0177484882, places=10)
        self.assertAlmostEqual(self.rec["geo_opt_rms_force"], 0.0045006452, places=10)
        self.assertEqual(self.rec["geo_opt_force_limits"], [0.00045, 0.0003])

    def test_not_converged(self):
        self.assertFalse(self.rec["geo_opt_converged"])

    def test_cp2k_memory_estimate_recorded(self):
        self.assertEqual(self.rec["opt_blocks"][-1]["peak_memory_MiB"], 9687.0)


class TestGeoOptStatuses(unittest.TestCase):
    def test_completed_is_ok_geo_opt(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf(5, -100.0) + energy_line(-100.0)
                + opt(0, -100.0, 0.010, 0.002) + opt_step_header(1)
                + scf(4, -100.01) + energy_line(-100.01) + opt(1, -100.01, 0.0004, 0.0002)
                + "\n *** GEOMETRY OPTIMIZATION COMPLETED ***\n")
        status, rec = classify_fixture("geo_completed.out", text)
        self.assertEqual(status, "OK_GEO_OPT")
        self.assertTrue(rec["geo_opt_converged"])

    def test_max_iter_is_not_abort_and_not_energy(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf(5, -100.0) + energy_line(-100.0)
                + opt(0, -100.0, 0.010, 0.002) + opt_step_header(1)
                + scf(4, -100.01) + energy_line(-100.01) + opt(1, -100.01, 0.004, 0.002)
                + "\n MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED\n")
        status, rec = classify_fixture("geo_maxiter.out", text)
        self.assertEqual(status, "GEO_OPT_NOT_CONVERGED")
        self.assertNotEqual(status, "OK_ENERGY")
        self.assertNotEqual(status, "CP2K_ABORT")
        self.assertFalse(rec["geo_opt_completed"])

    def test_operator_stop_exit_143(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf(20, -255.63) + energy_line(-255.63)
                + opt(0, -255.63, 0.017, 0.004) + opt_step_header(1))
        status, _ = classify_fixture("geo_sigterm.out", text, exit_code="143")
        self.assertEqual(status, "OPERATOR_STOP")
        self.assertNotEqual(status, "OK_ENERGY")

    def test_no_exit_code_is_incomplete(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf(20, -255.63) + energy_line(-255.63)
                + opt(0, -255.63, 0.017, 0.004) + opt_step_header(1))
        status, _ = classify_fixture("geo_noexit.out", text, exit_code=None)
        self.assertEqual(status, "INCOMPLETE")

    def test_scf_failure_inside_geo_opt(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf(5, -100.0) + energy_line(-100.0)
                + opt(0, -100.0, 0.010, 0.002) + opt_step_header(1)
                + " SCF run NOT converged\n [ABORT] SCF run NOT converged\n")
        status, _ = classify_fixture("geo_scf_fail.out", text, exit_code="1")
        self.assertEqual(status, "SCF_NOT_CONVERGED")

    def test_every_unfinished_geo_opt_is_never_ok_energy(self):
        text = (HEADER.format(run_type="GEO_OPT") + scf(5, -100.0) + energy_line(-100.0)
                + opt(0, -100.0, 0.010, 0.002) + opt_step_header(1))
        for code in ("0", "1", "143", None):
            status, _ = classify_fixture(f"geo_unfinished_{code}.out", text, exit_code=code)
            self.assertNotEqual(status, "OK_ENERGY", f"exit={code}")


class TestVibrationalStatuses(unittest.TestCase):
    def test_incomplete_vibrational_is_not_scf_not_converged(self):
        text = (HEADER.format(run_type="VIBRATIONAL_ANALYSIS") + scf(6, -100.0)
                + energy_line(-100.0) + "\n VIB| starting displacements ...\n")
        status, rec = classify_fixture("vib_incomplete.out", text, exit_code=None)
        self.assertEqual(status, "VIBRATIONAL_INCOMPLETE")
        self.assertNotEqual(status, "SCF_NOT_CONVERGED")
        self.assertEqual(rec["n_frequencies_parsed"], 0)

    def test_completed_vibrational(self):
        text = (HEADER.format(run_type="VIBRATIONAL_ANALYSIS") + scf(6, -100.0)
                + energy_line(-100.0)
                + " VIB| Frequency (cm^-1)     Intensity\n"
                + " VIB|       1    3456.78    12.34\n"
                + " VIB|       2    3200.11     8.90\n"
                + " VIB|       3    1650.42    33.10\n"
                + " VIB| Sum of electronic and zero-point energies = -100.00\n")
        status, rec = classify_fixture("vib_completed.out", text)
        self.assertEqual(status, "OK_VIBRATIONAL")
        self.assertEqual(rec["n_frequencies_parsed"], 3)

    def test_vibrational_with_scf_failure(self):
        text = (HEADER.format(run_type="VIBRATIONAL_ANALYSIS")
                + " SCF run NOT converged\n [ABORT] SCF run NOT converged\n")
        status, _ = classify_fixture("vib_scf_fail.out", text, exit_code="1")
        self.assertEqual(status, "SCF_NOT_CONVERGED")


class TestFailureModes(unittest.TestCase):
    def test_segfault(self):
        text = (HEADER.format(run_type="ENERGY") + scf(3, -100.0)
                + "\n Segmentation fault (core dumped)\nSIGSEGV\n")
        status, _ = classify_fixture("segfault.out", text, exit_code="139")
        self.assertEqual(status, "SEGFAULT")

    def test_input_error(self):
        text = (HEADER.format(run_type="ENERGY")
                + "\n unknown subsection FORCES of section PRINT\n")
        status, _ = classify_fixture("input_error.out", text, exit_code="1")
        self.assertEqual(status, "INPUT_ERROR")

    def test_mpi_abort(self):
        text = (HEADER.format(run_type="ENERGY")
                + "\n application called MPI_Abort(MPI_COMM_WORLD, 1)\n")
        status, _ = classify_fixture("mpi_abort.out", text, exit_code="134")
        self.assertEqual(status, "MPI_ABORT")

    def test_energy_ok(self):
        text = HEADER.format(run_type="ENERGY") + scf(7, -100.5) + energy_line(-100.5)
        status, rec = classify_fixture("energy_ok.out", text)
        self.assertEqual(status, "OK_ENERGY")
        self.assertAlmostEqual(rec["energy_Ha"], -100.5, places=8)


class TestBsseRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec = c20.parse_out(BSse_OUT)
        cls.status, _ = c20.classify(cls.rec, 0)

    def test_ok_bsse(self):
        self.assertEqual(self.status, "OK_BSSE")
        self.assertTrue(self.rec["bsse"]["complete"])

    def test_water_dimer_numbers_unchanged(self):
        b = self.rec["bsse"]
        self.assertAlmostEqual(b["int_uncorrected_kcal"], 3.643, places=3)
        self.assertAlmostEqual(b["bsse_correction_kcal"], 0.107, places=3)
        self.assertAlmostEqual(b["int_cp_corrected_kcal"], 3.750, places=3)

    def test_partial_bsse_is_not_ok(self):
        text = BSse_OUT.read_text(encoding="utf-8", errors="replace")
        cut = text.find("BSSE CALCULATION FRAGMENT CONF:", text.find("BSSE CALCULATION FRAGMENT CONF:") + 1)
        cut = text.find("BSSE CALCULATION FRAGMENT CONF:", cut + 1)
        partial = text[:cut] if cut > 0 else text[:len(text) // 2]
        status, rec = classify_fixture("bsse_partial.out", partial)
        self.assertNotEqual(status, "OK_BSSE")
        self.assertFalse(rec["bsse"]["complete"])


class TestResourceRecording(unittest.TestCase):
    def test_zero_peak_rss_is_unavailable(self):
        FIX.mkdir(parents=True, exist_ok=True)
        base = FIX / "res_zero"
        (base.with_suffix(".resources")).write_text(
            "wall_seconds=10\npeak_rss_mb=0\npeak_rss_source=proc_vmhwm\n", encoding="utf-8")
        out = c20.read_resources(base)
        self.assertEqual(out["peak_rss_mb"], "RSS_UNAVAILABLE")

    def test_missing_resource_file_is_unavailable(self):
        out = c20.read_resources(FIX / "nothing_here")
        self.assertEqual(out["peak_rss_mb"], "RSS_UNAVAILABLE")

    def test_real_values_are_kept(self):
        FIX.mkdir(parents=True, exist_ok=True)
        base = FIX / "res_real"
        (base.with_suffix(".resources")).write_text(
            "wall_seconds=74\npeak_rss_mb=2678\npeak_rss_source=ps_sampling\n"
            "mem_available_start_mb=9026\nswap_free_start_mb=33386\n", encoding="utf-8")
        out = c20.read_resources(base)
        self.assertEqual(out["peak_rss_mb"], "2678")
        self.assertEqual(out["wall_seconds"], "74")


class TestStatusTaxonomy(unittest.TestCase):
    def test_phase19_statuses_still_exist(self):
        for s in ("NOT_RUN", "INCOMPLETE", "INPUT_ERROR", "SCF_NOT_CONVERGED",
                  "CP2K_ABORT", "MPI_ABORT", "SEGFAULT", "OK_ENERGY", "OK_GEO_OPT",
                  "OK_VIBRATIONAL", "OK_BSSE", "OPERATOR_STOP"):
            self.assertIn(s, c20.STATUSES)

    def test_new_statuses_exist(self):
        self.assertIn("GEO_OPT_NOT_CONVERGED", c20.STATUSES)
        self.assertIn("VIBRATIONAL_INCOMPLETE", c20.STATUSES)


if __name__ == "__main__":
    unittest.main()
