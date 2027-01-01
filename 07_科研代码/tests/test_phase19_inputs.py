#!/usr/bin/env python
"""Phase 19 input / evidence guards.

These tests encode the Phase 19 non-negotiables:

* Neutral and N9+ must never be compared by absolute total energy;
* the GAFF2 improper atoms must be mapped in the frcmod order;
* the Phase 15 frcmod files must not be overwritten;
* with T1 still PENDING there must be no host/guest/complex QM output and no
  interaction-energy report;
* failed runs must still exist.
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase19_geometry as geom  # noqa: E402
import phase19_cp2k_inputs as inputs  # noqa: E402

UPA19 = ROOT / "03_UPA分子研究" / "Phase19_UPA_QM"
FF15 = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField"
FRAG18 = ROOT / "04_MOF_MCOF" / "Phase18_DFT" / "fragments"
T1_19 = ROOT / "04_MOF_MCOF" / "Phase19_T1结构化学审核资料包"
EINT19 = ROOT / "05_载药计算" / "Phase19_UPA_Zr6局部QM相互作用报告.md"

STATE_ATOMS = {"neutral": 46, "N9_plus": 47}
STATE_CHARGE = {"neutral": 0, "N9_plus": 1}
STATE_COUNTS = {"neutral": {"C": 17, "H": 19, "F": 3, "N": 6, "O": 1},
                "N9_plus": {"C": 17, "H": 20, "F": 3, "N": 6, "O": 1}}
VALENCE = {"C": 4, "H": 1, "F": 7, "N": 5, "O": 6}


def _elements_from_coord_block(text: str):
    block = re.search(r"&COORD(.*?)&END COORD", text, re.S)
    if not block:
        raise AssertionError("no &COORD block")
    counts = {}
    for line in block.group(1).strip().splitlines():
        p = line.split()
        if len(p) >= 4:
            counts[p[0]] = counts.get(p[0], 0) + 1
    return counts


def _charge(text: str) -> int:
    return int(re.search(r"^\s*CHARGE\s+(-?\d+)", text, re.M).group(1))


def _n_electrons(counts, charge):
    return sum(VALENCE[el] * n for el, n in counts.items()) - charge


class TestUpaInputs(unittest.TestCase):
    def _inputs(self, state):
        d = UPA19 / "method" if state == "neutral" else UPA19 / "geo_opt"
        if not d.exists():
            self.skipTest(f"{d} not generated yet")
        tag = "neutral" if state == "neutral" else "N9_plus"
        # the geo_opt directory holds both states; only keep this state's files
        return [p for p in sorted(d.glob("*.inp")) if f"upa_{tag}_" in p.name]

    def test_element_counts_and_charge(self):
        for state, n_atoms in STATE_ATOMS.items():
            files = self._inputs(state)
            if not files:
                continue
            for path in files:
                text = path.read_text(encoding="utf-8")
                counts = _elements_from_coord_block(text)
                self.assertEqual(sum(counts.values()), n_atoms, path.name)
                if state == "neutral":
                    self.assertEqual(counts, STATE_COUNTS[state], path.name)
                self.assertEqual(_charge(text), STATE_CHARGE[state], path.name)

    def test_electron_count_is_144_for_both_states(self):
        for state in STATE_ATOMS:
            n = _n_electrons(STATE_COUNTS[state], STATE_CHARGE[state])
            self.assertEqual(n, 144, state)
        # 144 electrons, closed shell: 72 doubly occupied orbitals, so the HOMO
        # is orbital 72 and the LUMO 73 in both states.
        self.assertEqual(144 // 2, 72)


class TestCrossStateHygiene(unittest.TestCase):
    def test_relative_energies_reject_mixed_states(self):
        rows = [{"state": "neutral", "label": "c1", "energy_Ha": -255.63},
                {"state": "N9_plus", "label": "c1", "energy_Ha": -255.99}]
        with self.assertRaises(ValueError):
            geom.relative_energies(rows, "neutral")

    def test_relative_energies_within_one_state(self):
        rows = [{"state": "neutral", "label": "c1", "energy_Ha": -255.630},
                {"state": "neutral", "label": "c2", "energy_Ha": -255.628}]
        out = geom.relative_energies(rows, "neutral")
        self.assertEqual(out[0]["relative_kcal"], 0.0)
        self.assertAlmostEqual(out[1]["relative_kcal"], 1.2550189, places=5)

    def test_missing_energy_is_an_error(self):
        with self.assertRaises(ValueError):
            geom.relative_energies([{"state": "neutral", "energy_Ha": None}], "neutral")


class TestImproperMapping(unittest.TestCase):
    def test_amide_improper_is_resolved_in_frcmod_order(self):
        for state, mol2 in (("neutral", FF15 / "neutral" / "UPA_neutral_gaff2.mol2"),
                            ("N9_plus", FF15 / "N9_plus" / "UPA_N9_plus_gaff2.mol2")):
            res = geom.resolve_improper(mol2, "n-ns-c-o")
            self.assertEqual(res["atoms_1based"], [5, 8, 6, 7], state)
            self.assertEqual(res["labels"], ["N1", "N2", "C5", "O1"], state)
            self.assertEqual(res["types"], ["n", "ns", "c", "o"], state)
            # central atom must sit in position 3 (Amber improper convention)
            self.assertEqual(res["types"][2], "c", state)

    def test_permutations_are_not_silently_accepted(self):
        mol2 = FF15 / "neutral" / "UPA_neutral_gaff2.mol2"
        res = geom.improper_quartet_from_mol2(mol2, "n-ns-c-o")
        self.assertGreater(res["n_matches"], 1)  # many permutations exist ...
        exact = [m for m in res["matches"] if m["types"] == ["n", "ns", "c", "o"]]
        self.assertEqual(len(exact), 1)          # ... but only one is in order

    def test_dihedral_matches_known_geometries(self):
        # cis (0 deg) and trans (180 deg) butane-like backbone along x then y
        planar = [(0, 0, 0), (1.5, 0, 0), (2.0, 1.4, 0), (3.5, 1.4, 0)]
        self.assertAlmostEqual(abs(geom.dihedral(*planar)), 180.0, places=6)
        # rotate the last atom 90 deg out of the plane
        out_of_plane = [(0, 0, 0), (1.5, 0, 0), (2.0, 1.4, 0), (2.0, 1.4, 1.5)]
        self.assertAlmostEqual(abs(geom.dihedral(*out_of_plane)), 90.0, places=6)

    def test_improper_deviation_folds_across_180(self):
        self.assertAlmostEqual(geom.improper_deviation(-179.0), 1.0)
        self.assertAlmostEqual(geom.improper_deviation(176.6), 3.4)
        self.assertAlmostEqual(geom.improper_deviation(150.0), 30.0)


class TestFrcmodImmutability(unittest.TestCase):
    def test_phase15_frcmods_match_their_recorded_hashes(self):
        manifest = ROOT / "00_项目管理" / "Phase15_输入与输出SHA256.csv"
        if not manifest.exists():
            self.skipTest("Phase 15 manifest missing")
        with manifest.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        key = "relative_path" if "relative_path" in (rows[0] if rows else {}) else "相对路径"
        targets = [r for r in rows if (r.get(key) or "").endswith(".frcmod")]
        self.assertGreaterEqual(len(targets), 3)
        for r in targets:
            path = ROOT / r[key]
            self.assertTrue(path.exists(), r[key])
            got = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(got, r["sha256"], f"{r[key]} was modified")

    def test_no_phase19_candidate_frcmod_overwrites_phase15(self):
        for path in FF15.rglob("*.frcmod"):
            self.assertNotIn("Phase19", str(path))
        # a candidate, if it ever exists, must live in a Phase 19 directory
        for path in ROOT.glob("03_UPA分子研究/Phase19*/**/*.frcmod"):
            self.assertIn("Phase19", str(path))


class TestT1PendingGate(unittest.TestCase):
    def test_t1_packet_says_pending(self):
        form = T1_19 / "T1_review_form_phase19.csv"
        if not form.exists():
            self.skipTest("Phase 19 T1 packet not generated yet")
        with form.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 11)
        for r in rows:
            self.assertEqual(r["decision"], "PENDING")
            self.assertFalse(r["reviewer"].strip())
            self.assertFalse(r["date"].strip())
            self.assertFalse(r["signature"].strip())

    def test_no_fragment_qm_output_while_t1_pending(self):
        if FRAG18.exists():
            outs = list(FRAG18.rglob("*.out"))
            self.assertEqual(outs, [], "host/guest/complex QM output exists without T1 approval")

    def test_no_interaction_energy_report_without_real_eint(self):
        self.assertFalse(EINT19.exists(),
                         "an E_int report must not exist before a real E_int was computed")


class TestFailedRunsKept(unittest.TestCase):
    def test_phase18_failed_runs_are_preserved(self):
        base = ROOT / ".tmp" / "runs" / "2026-12-08" / "phase18"
        if not base.exists():
            self.skipTest("historical .tmp Phase 18 failed-run archive not present in this checkout")
        outs = list(base.rglob("*.out"))
        self.assertGreater(len(outs), 0)

    def test_phase19_input_error_fixture_is_preserved(self):
        base = ROOT / ".tmp" / "runs" / "2026-12-09" / "phase19" / "forbidden_print_keyword"
        if not base.exists():
            self.skipTest("no Phase 19 input-error fixture")
        self.assertTrue((base / "zro2_B_broyden_alpha_0.2.out").exists())
        self.assertTrue((base / "zro2_B_broyden_alpha_0.2.exit_code").exists())


class TestCp2kRenderer(unittest.TestCase):
    def test_poisson_solver_is_explicit(self):
        atoms = [("O", 0.0, 0.0, 0.0), ("H", 0.96, 0.0, 0.0), ("H", -0.24, 0.93, 0.0)]
        for solver in inputs.POISSON_SOLVERS:
            text = inputs.render(project="p", atoms=atoms, charge=0, multiplicity=1,
                                 box=20.0, cutoff=250.0, rel_cutoff=80.0,
                                 basis_family="TZV2P", run_type="ENERGY",
                                 psolver=solver)
            self.assertIn(f"PSOLVER {solver}", text)
            self.assertIn("PERIODIC NONE", text)

    def test_no_forbidden_forces_print_section(self):
        atoms = [("O", 0.0, 0.0, 0.0)]
        text = inputs.render(project="p", atoms=atoms, charge=0, multiplicity=1,
                             box=20.0, cutoff=250.0, rel_cutoff=80.0,
                             basis_family="TZV2P", run_type="ENERGY_FORCE")
        self.assertNotIn("&FORCES", text)

    def test_constraint_only_for_geo_opt(self):
        atoms = [("O", 0.0, 0.0, 0.0), ("H", 1.0, 0.0, 0.0), ("H", 0.0, 1.0, 0.0),
                 ("H", 0.0, 0.0, 1.0)]
        with self.assertRaises(ValueError):
            inputs.render(project="p", atoms=atoms, charge=0, multiplicity=1, box=20.0,
                          cutoff=250.0, rel_cutoff=80.0, basis_family="TZV2P",
                          run_type="ENERGY", constraint={"atoms": [1, 2, 3, 4],
                                                         "target_deg": 170.0})
        text = inputs.render(project="p", atoms=atoms, charge=0, multiplicity=1, box=20.0,
                             cutoff=250.0, rel_cutoff=80.0, basis_family="TZV2P",
                             run_type="GEO_OPT", constraint={"atoms": [1, 2, 3, 4],
                                                             "target_deg": 170.0})
        self.assertIn("&CONSTRAINT", text)
        self.assertIn("TARGET [deg] 170.0000", text)


if __name__ == "__main__":
    unittest.main()
