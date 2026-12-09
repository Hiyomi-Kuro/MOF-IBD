#!/usr/bin/env python
"""Phase 19 collector tests: status taxonomy and BSSE bookkeeping.

The BSSE fixture is the *real* CP2K 2026.2 water-dimer counterpoise output from
Phase 18; the failure-mode fixtures are synthetic CP2K-shaped text and are
labelled SYNTHETIC_TEST_ONLY so they can never be mistaken for evidence.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase19_collect_cp2k as collector  # noqa: E402

BSse_OUT = ROOT / "04_MOF_MCOF" / "Phase18_DFT" / "method_validation" / "water_dimer_bsse.out"
ENERGY_OUT = ROOT / "04_MOF_MCOF" / "Phase18_DFT" / "method_validation" / "water_dimer_d3bj.out"
ZRO2_OUT = ROOT / "04_MOF_MCOF" / "Phase18_DFT" / "method_validation" / "zro2_d3bj.out"
FORBIDDEN = (ROOT / ".tmp" / "runs" / "2026-12-09" / "phase19" /
             "forbidden_print_keyword" / "zro2_B_broyden_alpha_0.2.out")
HARTREE_TO_KCAL = collector.HARTREE_TO_KCAL


SYNTH_DIR = ROOT / ".tmp" / "runs" / "2026-12-09" / "phase19" / "unit_fixtures"


def _write(tmpdir: Path, name: str, text: str) -> Path:
    tmpdir.mkdir(parents=True, exist_ok=True)
    path = tmpdir / name
    path.write_text(text, encoding="utf-8")
    (tmpdir / name.replace(".out", ".exit_code")).write_text("0", encoding="utf-8")
    return path


SYNTHETIC_HEADER = """ GLOBAL| Run type                                              {run_type}
 CP2K| version string:                                         CP2K version 2026.2
"""


class TestBsseParsing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec = collector.parse_out(BSse_OUT)
        cls.bsse = cls.rec["bsse"]

    def test_run_type_detected(self):
        self.assertEqual(self.rec["run_type"], "BSSE")

    def test_five_subruns(self):
        self.assertEqual(len(self.bsse["blocks"]), 5)
        self.assertEqual(self.bsse["n_fragments"], 2)

    def test_block_masks(self):
        keys = {(b["conf"], b["subconf"]) for b in self.bsse["blocks"]}
        self.assertEqual(keys, {("10", "10"), ("01", "01"), ("11", "10"),
                                ("11", "01"), ("11", "11")})

    def test_complex_energy_is_the_last_scf_total(self):
        self.assertAlmostEqual(self.bsse["complex_energy_Ha"], -34.30175783575952, places=12)

    def test_fragment_energies(self):
        self.assertAlmostEqual(self.bsse["fragment_energies_Ha"][0], -17.15382020085557, places=12)
        self.assertAlmostEqual(self.bsse["fragment_energies_Ha"][1], -17.15374265267129, places=12)

    def test_fragment_never_reported_as_interaction_energy(self):
        for e in self.bsse["fragment_energies_Ha"]:
            self.assertGreater(abs(self.bsse["int_uncorrected_Ha"] - e), 1.0)

    def test_uncorrected_and_corrected_differ(self):
        self.assertGreater(self.bsse["int_cp_corrected_Ha"],
                           self.bsse["int_uncorrected_Ha"])

    def test_bsse_correction_sign_and_size(self):
        self.assertGreater(self.bsse["bsse_correction_Ha"], 0.0)
        self.assertAlmostEqual(self.bsse["bsse_correction_kcal"], 0.10695470, places=6)

    def test_printed_table_consistency(self):
        self.assertTrue(self.bsse["complete"])
        for key, value in self.bsse["consistency"].items():
            self.assertTrue(value, f"{key} failed")

    def test_not_reported_as_plain_energy_run(self):
        status, _ = collector.classify(self.rec, 0)
        self.assertEqual(status, "OK_BSSE")
        self.assertNotEqual(status, "OK_ENERGY")

    def test_bsse_with_unconverged_subscf_is_not_ok(self):
        text = (SYNTHETIC_HEADER.format(run_type="BSSE") +
                " -  BSSE CALCULATION         FRAGMENT CONF: 10        FRAGMENT SUBCONF: 10     -\n"
                " *** SCF run NOT converged ***\n"
                "  Total energy:  -10.0000000000\n"
                " -  BSSE CALCULATION         FRAGMENT CONF: 01        FRAGMENT SUBCONF: 01     -\n"
                " *** SCF run converged in    9 steps ***\n"
                "  Total energy:   -9.0000000000\n"
                " -  BSSE CALCULATION         FRAGMENT CONF: 11        FRAGMENT SUBCONF: 10     -\n"
                " *** SCF run converged in    9 steps ***\n"
                "  Total energy:  -10.0002000000\n"
                " -  BSSE CALCULATION         FRAGMENT CONF: 11        FRAGMENT SUBCONF: 01     -\n"
                " *** SCF run converged in    9 steps ***\n"
                "  Total energy:   -9.0002000000\n"
                " -  BSSE CALCULATION         FRAGMENT CONF: 11        FRAGMENT SUBCONF: 11     -\n"
                " *** SCF run converged in    9 steps ***\n"
                "  Total energy:  -19.0005000000\n")
        rec = collector.parse_out(_write(SYNTH_DIR,
                                         "syn_bsse.out", text))
        status, note = collector.classify(rec, 0)
        self.assertEqual(status, "SCF_NOT_CONVERGED", note)
        self.assertFalse(rec["bsse"]["complete"])


class TestStatusTaxonomy(unittest.TestCase):
    def test_energy_run_is_ok_energy(self):
        rec = collector.parse_out(ENERGY_OUT)
        status, _ = collector.classify(rec, 0)
        self.assertEqual(status, "OK_ENERGY")
        self.assertIsNone(rec["bsse"])

    def test_phase18_zro2_is_scf_not_converged_not_segfault(self):
        rec = collector.parse_out(ZRO2_OUT)
        status, note = collector.classify_failure(
            ZRO2_OUT.read_text(encoding="utf-8", errors="replace"), 1)
        self.assertEqual(status, "SCF_NOT_CONVERGED", note)

    def test_real_input_error_is_not_a_segfault(self):
        if not FORBIDDEN.exists():
            self.skipTest("archived INPUT_ERROR fixture not present")
        text = FORBIDDEN.read_text(encoding="utf-8", errors="replace")
        status, evidence = collector.classify_failure(text, 1)
        self.assertEqual(status, "INPUT_ERROR")
        self.assertIn("FORCES", evidence)
        self.assertNotEqual(status, "SEGFAULT")

    def test_segfault_is_detected_only_from_a_real_signal(self):
        status, _ = collector.classify_failure(
            "CP2K\n [ABORT] \n *** SIGSEGV *** invalid memory reference\n", 139)
        self.assertEqual(status, "SEGFAULT")

    def test_generic_abort_is_not_segfault(self):
        status, _ = collector.classify_failure(
            "CP2K " + SYNTHETIC_HEADER.format(run_type="ENERGY") +
            " * [ABORT]   Some other reason\n", 1)
        self.assertEqual(status, "CP2K_ABORT")

    def test_mpi_abort_is_not_cp2k_abort(self):
        status, _ = collector.classify_failure(
            "Abort(1) on node 0: application called MPI_Abort(MPI_COMM_WORLD, 1)\n", 1)
        self.assertEqual(status, "MPI_ABORT")

    def test_operator_stop(self):
        status, note = collector.classify_failure("normal output, no abort\n", 143)
        self.assertEqual(status, "OPERATOR_STOP")
        self.assertIn("SIGTERM", note)


class TestGeoOptAndFrequencyHonesty(unittest.TestCase):
    def test_geo_opt_hit_max_iter_is_not_completed(self):
        text = (SYNTHETIC_HEADER.format(run_type="GEO_OPT") +
                " *** SCF run converged in   12 steps ***\n"
                " Information: Optimization step\n"
                " MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED\n")
        rec = collector.parse_out(_write(SYNTH_DIR,
                                         "syn_geo_max.out", text))
        self.assertFalse(rec["geo_opt_completed"])
        self.assertTrue(rec["geo_opt_hit_max_iter"])
        status, _ = collector.classify(rec, 0)
        self.assertNotEqual(status, "OK_GEO_OPT")

    def test_geo_opt_completed_marker(self):
        text = (SYNTHETIC_HEADER.format(run_type="GEO_OPT") +
                " *** SCF run converged in   12 steps ***\n"
                " GEOMETRY OPTIMIZATION COMPLETED\n")
        rec = collector.parse_out(_write(SYNTH_DIR,
                                         "syn_geo_ok.out", text))
        status, _ = collector.classify(rec, 0)
        self.assertEqual(status, "OK_GEO_OPT")

    def test_vibrational_without_completion_is_not_ok(self):
        text = (SYNTHETIC_HEADER.format(run_type="VIBRATIONAL_ANALYSIS") +
                " *** SCF run converged in   12 steps ***\n"
                " VIBRATIONAL ANALYSIS| start\n")
        rec = collector.parse_out(_write(SYNTH_DIR,
                                         "syn_freq.out", text))
        self.assertFalse(rec["vibrational_completed"])
        status, _ = collector.classify(rec, 0)
        self.assertNotEqual(status, "OK_VIBRATIONAL")

    def test_not_run_when_no_output(self):
        tmp = ROOT / ".tmp" / "runs" / "2026-12-09" / "phase19" / "collector_unit"
        tmp.mkdir(parents=True, exist_ok=True)
        inp = tmp / "syn_missing.out_holder.inp"
        inp.write_text("&GLOBAL\n&END GLOBAL\n", encoding="utf-8")
        rows = collector.collect([tmp], pattern="syn_missing*.inp")
        self.assertEqual(rows[0]["status"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
