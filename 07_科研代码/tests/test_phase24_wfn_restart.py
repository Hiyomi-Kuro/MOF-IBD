"""Phase 24 WFN-restart verification tests.

The classifier is calibrated on real CP2K 2026.2 output; the probe self-test is
re-run here when the recorded probe files are present.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as fx
import phase24_upa_geometry as geo
import phase24_wfn_restart_qc as wfn

CONFIRMED_OUT = (
    " SCF PARAMETERS         Density guess:                                   RESTART\n"
    " *** SCF run converged in     1 steps ***\n"
    " PROGRAM ENDED AT\n"
)
FALLBACK_OUT = (
    " SCF PARAMETERS         Density guess:                                   RESTART\n"
    " *** WARNING in qs_initial_guess.F:308 :: User requested to restart the  ***\n"
    " *** phase24_x-RESTART.wfn. This file does not exist.                   ***\n"
    " *** of the keyword WFN_RESTART_FILE_NAME. Calculation continues using   ***\n"
    " *** ATOMIC GUESS.                                                       ***\n"
    " *** SCF run converged in    11 steps ***\n"
    " PROGRAM ENDED AT\n"
)
CORRUPT_OUT = (
    " SCF PARAMETERS         Density guess:                                   RESTART\n"
    " Extrapolation method: initial_guess\n"
)
CORRUPT_ERR = ("At line 866 of file qs_mo_io.F\n"
               "Fortran runtime error: Unformatted file structure has been corrupted\n"
               "Error termination. Backtrace:\n")
RESTART_INPUT = "&SCF\n  SCF_GUESS RESTART\n&END SCF\n"
ATOMIC_INPUT = "&SCF\n  SCF_GUESS ATOMIC\n&END SCF\n"


class ClassifierTests(unittest.TestCase):
    def test_confirmed_read(self):
        v = wfn.classify(CONFIRMED_OUT, input_text=RESTART_INPUT, exit_code=0)
        self.assertEqual(v["label"], "RESTART_READ_CONFIRMED")
        self.assertTrue(v["read_confirmed"])
        self.assertEqual(v["scf_steps"], 1)

    def test_atomic_fallback_is_not_a_read(self):
        v = wfn.classify(FALLBACK_OUT, input_text=RESTART_INPUT, exit_code=0)
        self.assertEqual(v["label"], "RESTART_FELL_BACK_TO_ATOMIC")
        self.assertFalse(v["read_confirmed"])

    def test_corrupt_wfn_is_detected_from_stderr(self):
        v = wfn.classify(CORRUPT_OUT, input_text=RESTART_INPUT, exit_code=2,
                         stderr_text=CORRUPT_ERR)
        self.assertEqual(v["label"], "RESTART_FILE_CORRUPTED")

    def test_incomplete_without_stderr(self):
        v = wfn.classify(CORRUPT_OUT, input_text=RESTART_INPUT, exit_code=2)
        self.assertEqual(v["label"], "RESTART_READ_FAILED_INCOMPLETE")

    def test_atomic_guess_is_not_a_restart(self):
        v = wfn.classify(CONFIRMED_OUT, input_text=ATOMIC_INPUT, exit_code=0)
        self.assertEqual(v["label"], "RESTART_NOT_REQUESTED")

    def test_real_probe_self_test(self):
        if not wfn.PROBE_DIR.exists():
            self.skipTest("recorded probe absent")
        result = wfn.self_test()
        self.assertEqual(result["status"], "PASS", result["problems"])
        self.assertEqual(len(result["results"]), 6)
        self.assertEqual(result["results"]["ok"]["scf_steps"], 1)
        self.assertEqual(result["results"]["missing"]["scf_steps"], 11)


class VerifyTests(unittest.TestCase):
    def _stage(self, directory: Path, *, out_text=CONFIRMED_OUT,
               project="phase24_stage_s2", copy_name=None, atoms=46):
        stage = Path(directory)
        stage.mkdir(parents=True, exist_ok=True)
        source = stage / "screen-RESTART.wfn"
        source.write_bytes(b"SYNTHETIC_TEST_ONLY wfn\n")
        inp = stage / f"{project}.inp"
        inp.write_text(f"# SYNTHETIC_TEST_ONLY\nPROJECT {project}\n" + RESTART_INPUT,
                       encoding="utf-8")
        out = stage / f"{project}.out"
        out.write_text(out_text, encoding="utf-8")
        exit_path = stage / f"{project}.exit_code"
        exit_path.write_text("0\n" if "PROGRAM ENDED" in out_text else "2\n",
                             encoding="utf-8")
        copied = stage / (copy_name or f"{project}-RESTART.wfn")
        copied.write_bytes(source.read_bytes())
        return {"source": source, "input": inp, "output": out,
                "exit": exit_path, "copied": copied, "project": project,
                "atoms": atoms}

    def test_confirmed_read_with_upa_atoms_is_verified(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d))
            verdict = wfn.verify(s["source"], expected_wfn_sha=geo.sha(s["source"]),
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=s["exit"], copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=46)
        self.assertEqual(verdict["status"], "WFN_RESTART_READ_CONFIRMED")
        self.assertTrue(verdict["wfn_upa_verified"])

    def test_six_atom_success_does_not_verify_upa(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d), atoms=6)
            verdict = wfn.verify(s["source"], expected_wfn_sha=geo.sha(s["source"]),
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=s["exit"], copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=6)
        self.assertTrue(verdict["wfn_parser_verified"])
        self.assertFalse(verdict["wfn_upa_verified"])

    def test_atomic_fallback_fails(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d), out_text=FALLBACK_OUT, atoms=46)
            verdict = wfn.verify(s["source"], expected_wfn_sha=geo.sha(s["source"]),
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=s["exit"],
                                 copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=46)
        self.assertNotEqual(verdict["status"], "WFN_RESTART_READ_CONFIRMED")
        self.assertIn("RESTART_NOT_CONFIRMED:RESTART_FELL_BACK_TO_ATOMIC",
                      verdict["reasons"])
        self.assertFalse(verdict["wfn_upa_verified"])

    def test_wrong_wfn_sha_fails(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d))
            verdict = wfn.verify(s["source"], expected_wfn_sha="0" * 64,
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=s["exit"], copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=46)
        self.assertIn("SOURCE_WFN_SHA_MISMATCH", verdict["reasons"])

    def test_copied_wfn_name_must_match_the_new_project(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d), copy_name="wrong-RESTART.wfn")
            verdict = wfn.verify(s["source"], expected_wfn_sha=geo.sha(s["source"]),
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=s["exit"], copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=46)
        self.assertTrue(any("COPIED_WFN_NAME" in r for r in verdict["reasons"]))
        self.assertFalse(verdict["wfn_upa_verified"])

    def test_copied_wfn_content_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d))
            s["copied"].write_bytes(b"different bytes\n")
            verdict = wfn.verify(s["source"], expected_wfn_sha=geo.sha(s["source"]),
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=s["exit"], copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=46)
        self.assertIn("COPIED_WFN_SHA_MISMATCH", verdict["reasons"])

    def test_stage_resource_record_must_name_the_same_wfn(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d))
            res = Path(d) / "stage.resources"
            res.write_text("wfn_sha256=" + "0" * 64 + "\n", encoding="utf-8")
            verdict = wfn.verify(s["source"], expected_wfn_sha=geo.sha(s["source"]),
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=s["exit"], stage_resources=res,
                                 copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=46)
        self.assertIn("STAGE_READ_DIFFERENT_WFN", verdict["reasons"])

    def test_missing_exit_code_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            s = self._stage(Path(d))
            verdict = wfn.verify(s["source"], expected_wfn_sha=geo.sha(s["source"]),
                                 stage_input=s["input"], stage_output=s["output"],
                                 exit_path=Path(d) / "nope.exit_code",
                                 copied_wfn=s["copied"],
                                 next_project=s["project"], atom_count=46)
        self.assertIn("STAGE_EXIT_CODE_MISSING", verdict["reasons"])


if __name__ == "__main__":
    unittest.main()
