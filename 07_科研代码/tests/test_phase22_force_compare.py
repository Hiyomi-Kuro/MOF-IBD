#!/usr/bin/env python
"""Phase 22 force-comparison tests: incomplete tables must never be "complete"."""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase22_force_compare as fc  # noqa: E402


def make_input(path: Path, *, elements=("C", "H"), coords=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
               run_type="ENERGY_FORCE", cutoff="300", psolver="ANALYTIC",
               box="30 30 30"):
    coord = "\n".join(f"      {el} {x:10.6f} {y:10.6f} {z:10.6f}"
                      for el, (x, y, z) in zip(elements, coords))
    text = f"""&GLOBAL
  PROJECT test
  RUN_TYPE {run_type}
&END GLOBAL
&FORCE_EVAL
  &DFT
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    CHARGE 0
    MULTIPLICITY 1
    &MGRID
      CUTOFF {cutoff}
      REL_CUTOFF 80
    &END MGRID
    &XC
      &XC_FUNCTIONAL
        &PBE
          PARAMETRIZATION PBEsol
        &END PBE
      &END XC_FUNCTIONAL
      &VDW_POTENTIAL
        &PAIR_POTENTIAL
          TYPE DFTD3(BJ)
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
      BASIS_SET TZV2P-MOLOPT-GTH
      POTENTIAL GTH-PBE-q4
    &END KIND
    &KIND H
      BASIS_SET TZV2P-MOLOPT-GTH
      POTENTIAL GTH-PBE-q1
    &END KIND
  &END SUBSYS
&END FORCE_EVAL
"""
    path.write_text(text, encoding="utf-8", newline="\n")


def make_output(path: Path, rows, *, scf="converged", ended=True, run_type="ENERGY_FORCE"):
    lines = [" GLOBAL| Run type                                                   " + run_type]
    lines.append(f"  *** SCF run {scf} in    21 steps ***" if scf == "converged"
                 else "  *** SCF run NOT converged ***")
    lines.append(" FORCES| Atomic forces [hartree/bohr]")
    lines.append(" FORCES|   Atom     x               y               z               |f|")
    for idx, fx, fy, fz in rows:
        lines.append(f" FORCES| {idx:6d} {fx: .8E} {fy: .8E} {fz: .8E} "
                     f"{abs(fx) + abs(fy) + abs(fz): .8E}")
    lines.append(" FORCES| Total atomic force                                       3.80250764E-02")
    lines.append(" ENERGY| Total FORCE_EVAL ( QS ) energy [hartree]           -255.642176178069661")
    if ended:
        lines.append("  **** **** ******  **  PROGRAM ENDED AT                 2026-12-09")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def make_case(tmp: Path, rows, *, name="run", scf="converged", exit_code=0,
              run_type="ENERGY_FORCE", record_sha=True):
    inp = tmp / f"{name}.inp"
    out = tmp / f"{name}.out"
    make_input(inp, run_type=run_type)
    make_output(out, rows, scf=scf, run_type=run_type)
    (tmp / f"{name}.exit_code").write_text(str(exit_code), encoding="utf-8")
    resources = []
    if record_sha:
        resources.append(f"input_sha256={fc.sha(inp)}")
    (tmp / f"{name}.resources").write_text("\n".join(resources) + "\n", encoding="utf-8")
    return inp, out


class TestForceTableParsing(unittest.TestCase):
    def test_complete_two_atom_table(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _, out = make_case(tmp, [(1, 0.001, -0.002, 0.003), (2, -0.001, 0.0, 0.0)])
            parsed = fc.parse_forces(out, 2)
            self.assertTrue(parsed["complete"], parsed["problems"])
            self.assertEqual(parsed["n_atoms"], 2)

    def test_missing_atom_is_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _, out = make_case(tmp, [(1, 0.001, -0.002, 0.003)])
            parsed = fc.parse_forces(out, 2)
            self.assertFalse(parsed["complete"])
            self.assertTrue(any("2 atoms" in p or "indices" in p for p in parsed["problems"]))

    def test_duplicate_index_is_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _, out = make_case(tmp, [(1, 0.001, 0.0, 0.0), (1, 0.002, 0.0, 0.0)])
            parsed = fc.parse_forces(out, 2)
            self.assertFalse(parsed["complete"])
            self.assertTrue(any("indices" in p for p in parsed["problems"]))

    def test_non_contiguous_is_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _, out = make_case(tmp, [(1, 0.001, 0.0, 0.0), (3, 0.002, 0.0, 0.0)])
            parsed = fc.parse_forces(out, 3)
            self.assertFalse(parsed["complete"])

    def test_non_finite_force_is_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp = tmp / "run.inp"
            out = tmp / "run.out"
            make_input(inp)
            text = (" GLOBAL| Run type ENERGY_FORCE\n  *** SCF run converged in 1 steps ***\n"
                    " FORCES| Atomic forces [hartree/bohr]\n"
                    " FORCES|      1        NaN  0.0E+00  0.0E+00   0.0E+00\n"
                    " FORCES| Total atomic force 1.0E+00\n")
            out.write_text(text, encoding="utf-8")
            parsed = fc.parse_forces(out, 1)
            self.assertFalse(parsed["complete"])
            self.assertTrue(any("non-finite" in p for p in parsed["problems"]))


class TestCaseValidity(unittest.TestCase):
    def test_valid_case(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = make_case(tmp, [(1, 0.001, -0.002, 0.003), (2, -0.001, 0.0, 0.0)])
            case = fc.check_case(inp, out)
            self.assertTrue(case["valid"], case["failures"])

    def test_scf_failure_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = make_case(tmp, [(1, 0.001, 0.0, 0.0), (2, 0.002, 0.0, 0.0)], scf="NOT converged")
            case = fc.check_case(inp, out)
            self.assertIn("SCF_NOT_CONVERGED", case["failures"])

    def test_nonzero_exit_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = make_case(tmp, [(1, 0.001, 0.0, 0.0), (2, 0.002, 0.0, 0.0)], exit_code=1)
            case = fc.check_case(inp, out)
            self.assertTrue(any("EXIT_CODE" in f for f in case["failures"]))

    def test_wrong_run_type_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = make_case(tmp, [(1, 0.001, 0.0, 0.0), (2, 0.002, 0.0, 0.0)],
                                 run_type="ENERGY")
            case = fc.check_case(inp, out)
            self.assertTrue(any("RUN_TYPE" in f for f in case["failures"]))

    def test_missing_input_sha_record_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = make_case(tmp, [(1, 0.001, 0.0, 0.0), (2, 0.002, 0.0, 0.0)],
                                 record_sha=False)
            case = fc.check_case(inp, out)
            self.assertIn("INPUT_SHA_NOT_IN_RUN_RECORD", case["failures"])

    def test_sha_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = make_case(tmp, [(1, 0.001, 0.0, 0.0), (2, 0.002, 0.0, 0.0)])
            (tmp / "run.resources").write_text("input_sha256=deadbeef\n", encoding="utf-8")
            case = fc.check_case(inp, out)
            self.assertIn("INPUT_SHA_MISMATCH", case["failures"])

    def test_missing_output_is_not_valid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            inp, out = make_case(tmp, [(1, 0.001, 0.0, 0.0)])
            out.unlink()
            case = fc.check_case(inp, out)
            self.assertFalse(case["valid"])
            self.assertEqual(case["failures"], ["OUTPUT_MISSING"])


class TestGeometryAndMethod(unittest.TestCase):
    def test_same_geometry(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            p1, p2 = tmp / "a.inp", tmp / "b.inp"
            make_input(p1)
            make_input(p2)
            ok, detail = fc.same_geometry(fc.read_input(p1), fc.read_input(p2))
            self.assertTrue(ok)
            self.assertLessEqual(detail, 1e-9)

    def test_element_order_difference_detected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            p1, p2 = tmp / "a.inp", tmp / "b.inp"
            make_input(p1, elements=("C", "H"))
            make_input(p2, elements=("H", "C"))
            ok, detail = fc.same_geometry(fc.read_input(p1), fc.read_input(p2))
            self.assertFalse(ok)
            self.assertIn("element", detail)

    def test_method_difference_detected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            p1, p2 = tmp / "a.inp", tmp / "b.inp"
            make_input(p1, cutoff="300")
            make_input(p2, cutoff="350")
            ok, diffs = fc.same_method(fc.read_input(p1), fc.read_input(p2))
            self.assertFalse(ok)
            self.assertIn("cutoff_Ry", diffs)


class TestCriteria(unittest.TestCase):
    def test_freeze_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            out = tmp / "r.out"
            make_output(out, [(i, 0.001, 0.0, 0.0) for i in range(1, 3)])
            parsed = fc.parse_forces(out, 2)
            criteria = fc.freeze_criteria(parsed, tmp / "criteria.json")
            self.assertIn("criteria", criteria)
            with self.assertRaises(SystemExit):
                fc.freeze_criteria(parsed, tmp / "criteria.json")

    def test_evaluation_fails_when_relative_error_large(self):
        criteria = {"criteria": {
            "rms_component_error_relative_nonzero": {"operator": "<=", "value": 0.05},
            "max_component_error_Ha_bohr": {"operator": "<=", "value": 1e-4},
            "force_component_correlation": {"operator": ">=", "value": 0.999}}}
        comp = {"rms_component_error_relative_nonzero": 0.2,
                "max_component_error_Ha_bohr": 1e-5,
                "force_component_correlation": 0.9999}
        result = fc.evaluate(criteria, comp)
        self.assertFalse(result["pass"])

    def test_evaluation_passes_all(self):
        criteria = {"criteria": {
            "rms_component_error_relative_nonzero": {"operator": "<=", "value": 0.05},
            "max_component_error_Ha_bohr": {"operator": "<=", "value": 1e-4},
            "force_component_correlation": {"operator": ">=", "value": 0.999}}}
        comp = {"rms_component_error_relative_nonzero": 0.01,
                "max_component_error_Ha_bohr": 1e-5,
                "force_component_correlation": 0.9999}
        self.assertTrue(fc.evaluate(criteria, comp)["pass"])


class TestRealReference(unittest.TestCase):
    def test_phase20_250Ry_case_is_valid(self):
        inp = ROOT / "03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp"
        out = inp.with_suffix(".out")
        if not out.exists():
            self.skipTest("Phase 20 force250 output missing")
        case = fc.check_case(inp, out)
        self.assertTrue(case["valid"], case["failures"])
        self.assertEqual(case["force"]["n_atoms"], 46)

    def test_frozen_criteria_exist_and_300_not_run(self):
        criteria = ROOT / "00_项目管理/Phase22_force_criteria.json"
        self.assertTrue(criteria.exists())
        data = json.loads(criteria.read_text(encoding="utf-8"))
        self.assertEqual(data["phase"], 22)
        summary = ROOT / "03_UPA分子研究/Phase22_UPA_QM/forces/force250_300_comparison.json"
        if summary.exists():
            self.assertIn(json.loads(summary.read_text(encoding="utf-8"))["status"],
                          {"NOT_RUN", "INVALID", "FAIL", "PASS"})

    def test_per_atom_csv_absent_when_not_run(self):
        csv_path = ROOT / "03_UPA分子研究/Phase22_UPA_QM/forces/force250_300_per_atom.csv"
        summary = ROOT / "03_UPA分子研究/Phase22_UPA_QM/forces/force250_300_comparison.json"
        if not summary.exists():
            self.skipTest("comparison summary missing")
        status = json.loads(summary.read_text(encoding="utf-8"))["status"]
        if status == "NOT_RUN":
            self.assertFalse(csv_path.exists(),
                             "a NOT_RUN comparison must not write per-atom numbers")


if __name__ == "__main__":
    unittest.main()
