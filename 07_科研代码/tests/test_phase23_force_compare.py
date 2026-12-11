#!/usr/bin/env python
"""Phase 23 force-compare tests.

The decisive regression: a 250 vs 300 Ry pair that differs *only* in the MGRID
cutoff must be accepted, while every other method change is rejected.  All
fixtures are synthetic CP2K-shaped text marked SYNTHETIC_TEST_ONLY.
"""
from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase23_force_compare as fc  # noqa: E402


def make_input(path: Path, *, elements=("C", "H"), coords=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
               run_type="ENERGY_FORCE", cutoff="300", rel_cutoff="80",
               psolver="ANALYTIC", box="30 30 30", xc="PBEsol", d3="DFTD3(BJ)",
               basis="TZV2P-MOLOPT-GTH", forces_print=True, project="test"):
    coord = "\n".join(f"      {el} {x:10.6f} {y:10.6f} {z:10.6f}"
                      for el, (x, y, z) in zip(elements, coords))
    print_block = ("  &PRINT\n    &FORCES ON\n    &END FORCES\n  &END PRINT\n"
                   if forces_print else "")
    text = f"""# SYNTHETIC_TEST_ONLY
&GLOBAL
  PROJECT {project}
  RUN_TYPE {run_type}
&END GLOBAL
&FORCE_EVAL
  &DFT
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    CHARGE 0
    MULTIPLICITY 1
    &MGRID
      CUTOFF {cutoff}
      REL_CUTOFF {rel_cutoff}
      NGRIDS 4
    &END MGRID
    &SCF
      SCF_GUESS ATOMIC
      EPS_SCF 1.0E-6
      MAX_SCF 100
      &OUTER_SCF
        EPS_SCF 1.0E-6
        MAX_SCF 10
      &END OUTER_SCF
      &PRINT
        &RESTART OFF
        &END RESTART
      &END PRINT
    &END SCF
    &XC
      &XC_FUNCTIONAL
        &PBE
          PARAMETRIZATION {xc}
        &END PBE
      &END XC_FUNCTIONAL
      &VDW_POTENTIAL
        POTENTIAL_TYPE PAIR_POTENTIAL
        &PAIR_POTENTIAL
          TYPE {d3}
          PARAMETER_FILE_NAME dftd3.dat
          REFERENCE_FUNCTIONAL PBEsol
        &END PAIR_POTENTIAL
      &END VDW_POTENTIAL
    &END XC
    &POISSON
      PERIODIC NONE
      PSOLVER {psolver}
    &END POISSON
  &END DFT
  &SUBSYS
    &CELL
      ABC {box}
      PERIODIC NONE
    &END CELL
    &COORD
{coord}
    &END COORD
    &KIND C
      BASIS_SET {basis}
      POTENTIAL GTH-PBE-q4
    &END KIND
    &KIND H
      BASIS_SET {basis}
      POTENTIAL GTH-PBE-q1
    &END KIND
  &END SUBSYS
{print_block}&END FORCE_EVAL
"""
    path.write_text(text, encoding="utf-8", newline="\n")


def make_output(path: Path, rows, *, scf="converged", ended=True,
                run_type="ENERGY_FORCE", energy=-255.64):
    lines = ["# SYNTHETIC_TEST_ONLY",
             f" GLOBAL| Run type                                               {run_type}"]
    lines.append(f"  *** SCF run {scf} in    21 steps ***" if scf == "converged"
                 else "  *** SCF run NOT converged ***")
    lines.append(" FORCES| Atomic forces [hartree/bohr]")
    lines.append(" FORCES|   Atom     x               y               z               |f|")
    for idx, fx, fy, fz in rows:
        norm = math.sqrt(fx * fx + fy * fy + fz * fz)
        lines.append(f" FORCES| {idx:6d} {fx: .8E} {fy: .8E} {fz: .8E} {norm: .8E}")
    lines.append(" FORCES| Total atomic force                                       3.80250764E-02")
    lines.append(f" ENERGY| Total FORCE_EVAL ( QS ) energy [hartree]           {energy:.15f}")
    if ended:
        lines.append("  **** **** ******  **  PROGRAM ENDED AT                 2026-12-10")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def write_case(tmp: Path, name: str, rows, *, cutoff="300", record_output_sha=True,
               exit_code=0, **kwargs):
    inp = tmp / f"{name}.inp"
    out = tmp / f"{name}.out"
    scf = kwargs.pop("scf", "converged")
    make_input(inp, cutoff=cutoff, **kwargs)
    make_output(out, rows, scf=scf)
    (tmp / f"{name}.exit_code").write_text(str(exit_code), encoding="utf-8")
    fields = {
        "job_id": name, "hostname": "synthetic", "cp2k_version": "2026.2",
        "binary_sha256": "a" * 64, "CP2K_DATA_DIR": "/synthetic/data",
        "input_sha256": fc.sha(inp), "wall_seconds": "100",
        "peak_rss_mb": "1234", "peak_rss_source": "synthetic",
        "allocated_cpus": "8", "allocated_memory": "64G",
    }
    if record_output_sha:
        fields["output_sha256"] = fc.sha(out)
    (tmp / f"{name}.resources").write_text(
        "\n".join(f"{k}={v}" for k, v in fields.items()) + "\n", encoding="utf-8")
    return inp, out


def rows_pair(scale=1.0):
    return [(1, 0.010, -0.020, 0.005), (2, -0.004, 0.003, 0.001)], [
        (1, 0.010 * scale, -0.020 * scale, 0.005 * scale),
        (2, -0.004 * scale, 0.003 * scale, 0.001 * scale)]


class TestMethodExceptCutoff(unittest.TestCase):
    def _pair(self, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            a, b = tmp / "a.inp", tmp / "b.inp"
            make_input(a, cutoff="250")
            make_input(b, **kwargs)
            return fc.read_input(a), fc.read_input(b)

    def test_250_vs_300_is_allowed(self):
        a, b = self._pair(cutoff="300")
        verdict = fc.same_method_except_cutoff(a, b)
        self.assertTrue(verdict["same"], verdict)
        self.assertTrue(verdict["normalised_text_identical"])
        self.assertEqual(verdict["parameter_differences"], [])

    def test_250_vs_350_is_allowed(self):
        a, b = self._pair(cutoff="350")
        self.assertTrue(fc.same_method_except_cutoff(a, b)["same"])
        self.assertEqual(fc.cutoff_rule(a, b), [])

    def test_rel_cutoff_change_rejected(self):
        a, b = self._pair(cutoff="300", rel_cutoff="70")
        self.assertFalse(fc.same_method_except_cutoff(a, b)["same"])

    def test_xc_change_rejected(self):
        a, b = self._pair(cutoff="300", xc="PBE")
        self.assertFalse(fc.same_method_except_cutoff(a, b)["same"])

    def test_d3_change_rejected(self):
        a, b = self._pair(cutoff="300", d3="DFTD3")
        self.assertFalse(fc.same_method_except_cutoff(a, b)["same"])

    def test_basis_change_rejected(self):
        a, b = self._pair(cutoff="300", basis="SZV-MOLOPT-GTH")
        self.assertFalse(fc.same_method_except_cutoff(a, b)["same"])

    def test_box_change_rejected(self):
        a, b = self._pair(cutoff="300", box="40 40 40")
        self.assertFalse(fc.same_method_except_cutoff(a, b)["same"])

    def test_psolver_change_rejected(self):
        a, b = self._pair(cutoff="300", psolver="WAVELET")
        self.assertFalse(fc.same_method_except_cutoff(a, b)["same"])

    def test_forces_print_required(self):
        a, b = self._pair(cutoff="300", forces_print=False)
        problems = fc.cutoff_rule(a, b)
        self.assertIn("CANDIDATE_FORCES_PRINT_BLOCK_MISSING", problems)

    def test_geometry_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            a, b = tmp / "a.inp", tmp / "b.inp"
            make_input(a)
            make_input(b, coords=((0.0, 0.0, 0.0), (1.2, 0.0, 0.0)))
            ok, detail = fc.geometry_check(fc.read_input(a), fc.read_input(b))
            self.assertFalse(ok)
            self.assertAlmostEqual(detail["max_delta_A"], 0.2)

    def test_candidate_cutoff_must_be_allowed(self):
        a, b = self._pair(cutoff="275")
        self.assertTrue(any("CANDIDATE_CUTOFF" in p for p in fc.cutoff_rule(a, b)))


class TestForceTable(unittest.TestCase):
    def test_complete_table(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            _, out = write_case(tmp, "r", ref)
            parsed = fc.parse_forces(out, 2)
            self.assertTrue(parsed["complete"], parsed["problems"])
            self.assertIsNotNone(parsed["energy_Ha"])
            self.assertIsNotNone(parsed["total_atomic_force"])

    def test_missing_atom(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = write_case(tmp, "r", [(1, 0.01, 0.0, 0.0)])
            parsed = fc.parse_forces(out, 2)
            self.assertFalse(parsed["complete"])

    def test_duplicate_index(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = write_case(tmp, "r", [(1, 0.01, 0.0, 0.0), (1, 0.02, 0.0, 0.0)])
            self.assertFalse(fc.parse_forces(out, 2)["complete"])

    def test_non_finite(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = write_case(tmp, "r", [(1, 0.01, 0.0, 0.0), (2, 0.02, 0.0, 0.0)])
            text = out.read_text(encoding="utf-8").replace(" 2.00000000E-02", " NaN")
            out.write_text(text, encoding="utf-8")
            parsed = fc.parse_forces(out, 2)
            self.assertFalse(parsed["complete"])

    def test_energy_missing(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", ref)
            out.write_text("\n".join(line for line in out.read_text(encoding="utf-8").splitlines()
                                     if not line.startswith(" ENERGY|")) + "\n",
                           encoding="utf-8")
            parsed = fc.parse_forces(out, 2)
            self.assertFalse(parsed["complete"])
            self.assertIn("TOTAL_ENERGY_MISSING", parsed["problems"])

    def test_total_force_missing(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", ref)
            out.write_text("\n".join(line for line in out.read_text(encoding="utf-8").splitlines()
                                     if not line.startswith(" FORCES| Total atomic force"))
                           + "\n", encoding="utf-8")
            self.assertIn("TOTAL_ATOMIC_FORCE_MISSING", fc.parse_forces(out, 2)["problems"])

    def test_inconsistent_f_norm(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", ref)
            lines = out.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines):
                if line.startswith(" FORCES|      1"):
                    parts = line.split()
                    lines[i] = line.replace(parts[-1], "9.99999999E-01")
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
            parsed = fc.parse_forces(out, 2)
            self.assertFalse(parsed["complete"])
            self.assertTrue(any("|f| inconsistent" in p for p in parsed["problems"]))


class TestCaseValidity(unittest.TestCase):
    def test_valid_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", cand)
            case = fc.check_case(inp, out, role="candidate")
            self.assertTrue(case["valid"], case["failures"])

    def test_missing_output_sha_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", cand, record_output_sha=False)
            case = fc.check_case(inp, out, role="candidate")
            self.assertIn("OUTPUT_SHA_NOT_RECORDED", case["failures"])

    def test_scf_failure_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", cand, scf="NOT converged")
            self.assertIn("SCF_NOT_CONVERGED", fc.check_case(inp, out, role="candidate")["failures"])

    def test_exit_code_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", cand, exit_code=1)
            case = fc.check_case(inp, out, role="candidate")
            self.assertTrue(any("EXIT_CODE" in f for f in case["failures"]))

    def test_missing_resource_field(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref, cand = rows_pair()
            inp, out = write_case(tmp, "r", cand)
            (tmp / "r.resources").write_text(f"input_sha256={fc.sha(inp)}\n",
                                             encoding="utf-8")
            case = fc.check_case(inp, out, role="candidate")
            self.assertTrue(any("RESOURCE_FIELDS_MISSING" in f for f in case["failures"]))


class TestEndToEnd(unittest.TestCase):
    def _setup(self, tmp: Path):
        ref_rows, cand_rows = rows_pair(1.002)
        ref_inp, ref_out = write_case(tmp, "force250", ref_rows, cutoff="250")
        cand_inp, cand_out = write_case(tmp, "force300", cand_rows, cutoff="300")
        criteria = {
            "phase": 22, "frozen_utc": "2026-12-10T00:00:00Z",
            "reference": {"input_sha256": fc.sha(ref_inp),
                          "output_sha256": fc.sha(ref_out)},
            "criteria": dict(fc.EXPECTED_THRESHOLDS),
        }
        crit_path = tmp / "criteria.json"
        crit_path.write_text(json.dumps(criteria), encoding="utf-8")
        return ref_inp, cand_inp, crit_path

    def test_250_vs_300_synthetic_passes(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref_inp, cand_inp, crit = self._setup(tmp)
            with mock.patch.object(fc, "EXPECTED_CRITERIA_SHA", fc.sha(crit)):
                rc = fc.main(["--reference", str(ref_inp), "--candidate", str(cand_inp),
                              "--criteria", str(crit),
                              "--json", str(tmp / "out.json"),
                              "--csv", str(tmp / "per_atom.csv"),
                              "--audit-json", str(tmp / "audit.json")])
            self.assertEqual(rc, 0)
            result = json.loads((tmp / "out.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "PASS", result)
            self.assertTrue(result["geometry_identical"])
            self.assertTrue(result["same_method_except_cutoff"])
            self.assertTrue((tmp / "per_atom.csv").exists())
            self.assertIn("force_component_correlation", result["comparison"])

    def test_250_vs_300_synthetic_fails_threshold(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref_rows, cand_rows = rows_pair(1.5)
            ref_inp, ref_out = write_case(tmp, "force250", ref_rows, cutoff="250")
            cand_inp, cand_out = write_case(tmp, "force300", cand_rows, cutoff="300")
            criteria = {"phase": 22, "frozen_utc": "x",
                        "reference": {"input_sha256": fc.sha(ref_inp),
                                      "output_sha256": fc.sha(ref_out)},
                        "criteria": dict(fc.EXPECTED_THRESHOLDS)}
            crit = tmp / "criteria.json"
            crit.write_text(json.dumps(criteria), encoding="utf-8")
            with mock.patch.object(fc, "EXPECTED_CRITERIA_SHA", fc.sha(crit)):
                fc.main(["--reference", str(ref_inp), "--candidate", str(cand_inp),
                         "--criteria", str(crit), "--json", str(tmp / "out.json"),
                         "--csv", str(tmp / "per_atom.csv"),
                         "--audit-json", str(tmp / "audit.json")])
            result = json.loads((tmp / "out.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "FAIL")

    def test_not_run_writes_no_per_atom_csv(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref_rows, cand_rows = rows_pair(1.01)
            ref_inp, ref_out = write_case(tmp, "force250", ref_rows, cutoff="250")
            cand_inp, cand_out = write_case(tmp, "force300", cand_rows, cutoff="300")
            cand_out.unlink()
            criteria = {"phase": 22, "frozen_utc": "x",
                        "reference": {"input_sha256": fc.sha(ref_inp),
                                      "output_sha256": fc.sha(ref_out)},
                        "criteria": dict(fc.EXPECTED_THRESHOLDS)}
            crit = tmp / "criteria.json"
            crit.write_text(json.dumps(criteria), encoding="utf-8")
            with mock.patch.object(fc, "EXPECTED_CRITERIA_SHA", fc.sha(crit)):
                fc.main(["--reference", str(ref_inp), "--candidate", str(cand_inp),
                         "--criteria", str(crit), "--json", str(tmp / "out.json"),
                         "--csv", str(tmp / "per_atom.csv"),
                         "--audit-json", str(tmp / "audit.json")])
            result = json.loads((tmp / "out.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "NOT_RUN")
            self.assertFalse((tmp / "per_atom.csv").exists())

    def test_tampered_criteria_sha_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ref_inp, cand_inp, crit = self._setup(tmp)
            data = json.loads(crit.read_text(encoding="utf-8"))
            data["criteria"]["max_component_error_Ha_bohr"]["value"] = 0.1
            crit.write_text(json.dumps(data), encoding="utf-8")
            fc.main(["--reference", str(ref_inp), "--candidate", str(cand_inp),
                     "--criteria", str(crit), "--json", str(tmp / "out.json"),
                     "--csv", str(tmp / "per_atom.csv"),
                     "--audit-json", str(tmp / "audit.json")])
            result = json.loads((tmp / "out.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "INVALID")


class TestCandidateBuilder(unittest.TestCase):
    def test_build_keeps_geometry_and_forces_block(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            gen = tmp / "c300.inp"
            info = fc.build_candidate_input(300.0, gen)
            self.assertEqual(info["cutoff_Ry"], 300.0)
            self.assertTrue(info["method"]["same"])
            self.assertTrue(info["geometry_identical"])
            self.assertTrue(fc.read_input(gen)["forces_print"])

    def test_build_rejects_other_cutoff(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(fc.CompareError):
                fc.build_candidate_input(275.0, Path(d) / "x.inp")


if __name__ == "__main__":
    unittest.main()
