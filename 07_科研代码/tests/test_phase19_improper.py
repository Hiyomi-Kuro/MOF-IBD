#!/usr/bin/env python
"""Phase 19 improper-scan plumbing tests (geometry + GAFF2 reference).

These do not re-run CP2K or sander; they pin down the parts that are easy to get
silently wrong: the torsion definition, the rotation that produces a scan point,
the frcmod parsing (Amber pads the type tokens), the GAFF2 improper formula and
its equilibrium angle, and the prmtop/XYZ atom-order gate.
"""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase19_geometry as geom  # noqa: E402
import phase19_mm_improper as mm  # noqa: E402
import phase19_cp2k_inputs as core  # noqa: E402

FF = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField"
XYZ = ROOT / "03_UPA分子研究" / "Phase17_UPA_QM" / "coordinates" / "UPA_neutral_c1.xyz"


class TestFrcmodParsing(unittest.TestCase):
    def test_all_impropers_are_parsed(self):
        impropers = mm.read_frcmod_impropers(FF / "neutral" / "UPA_neutral_gaff2.frcmod")
        self.assertEqual(len(impropers), 13)

    def test_amide_improper_parameter(self):
        impropers = mm.read_frcmod_impropers(FF / "neutral" / "UPA_neutral_gaff2.frcmod")
        amide = [i for i in impropers if i["types"] == ["n", "ns", "c", "o"]]
        self.assertEqual(len(amide), 1)
        self.assertEqual(amide[0]["PK"], 10.5)
        self.assertEqual(amide[0]["PHASE"], 180.0)
        self.assertEqual(amide[0]["PN"], 2.0)

    def test_general_ring_impropers_are_present(self):
        impropers = mm.read_frcmod_impropers(FF / "neutral" / "UPA_neutral_gaff2.frcmod")
        ring = [i for i in impropers if i["types"][2] in ("cc", "cd")]
        self.assertGreaterEqual(len(ring), 7)
        for i in ring:
            self.assertEqual(i["PK"], 10.5)
            self.assertIn("general improper", i["comment"])


class TestImproperFormula(unittest.TestCase):
    def test_minimum_is_at_the_phase_angle(self):
        # pn = 2 and phase = 180 deg means both 0 and 180 deg are minima and
        # 90 deg is the maximum of this single improper term.
        self.assertAlmostEqual(mm.improper_term_kcal(10.5, 180.0, 2.0, 180.0), 0.0, places=9)
        self.assertAlmostEqual(mm.improper_term_kcal(10.5, 180.0, 2.0, 0.0), 0.0, places=9)
        self.assertAlmostEqual(mm.improper_term_kcal(10.5, 180.0, 2.0, 90.0), 21.0, places=9)

    def test_barrier_and_shape(self):
        for dev, expect in ((5, 0.1600), (10, 0.6334), (20, 2.4570), (30, 5.25)):
            got = mm.improper_term_kcal(10.5, 180.0, 2.0, 180.0 - dev)
            self.assertAlmostEqual(got, expect, places=3,
                                   msg=f"deviation {dev} deg")

    def test_symmetry_about_the_phase(self):
        a = mm.improper_term_kcal(10.5, 180.0, 2.0, 180.0 - 12.0)
        b = mm.improper_term_kcal(10.5, 180.0, 2.0, 180.0 + 12.0)
        self.assertAlmostEqual(a, b, places=9)


class TestScanGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, atoms = core.read_xyz(XYZ)
        cls.points = [(a[1], a[2], a[3]) for a in atoms]
        cls.quartet = (4, 7, 5, 6)  # 0-based: N1, N2, C5, O1

    def test_target_is_reached_exactly(self):
        i, j, k, l = self.quartet
        for dev in (0.0, 5.0, 10.0, 20.0, 30.0):
            moved = geom.set_dihedral(self.points, i, j, k, l, 180.0 - dev)
            got = geom.dihedral(moved[i], moved[j], moved[k], moved[l])
            self.assertAlmostEqual(geom.improper_deviation(got), dev, places=6)

    def test_bond_length_is_preserved(self):
        i, j, k, l = self.quartet
        before = math.dist(self.points[k], self.points[l])
        moved = geom.set_dihedral(self.points, i, j, k, l, 160.0)
        after = math.dist(moved[k], moved[l])
        self.assertAlmostEqual(before, after, places=9)

    def test_only_the_out_of_plane_atom_moves(self):
        i, j, k, l = self.quartet
        moved = geom.set_dihedral(self.points, i, j, k, l, 165.0)
        for idx, (a, b) in enumerate(zip(self.points, moved)):
            if idx == l:
                self.assertGreater(math.dist(a, b), 1e-3)
            else:
                self.assertLess(math.dist(a, b), 1e-12, f"atom {idx + 1} moved")

    def test_real_scan_manifest_matches_targets(self):
        outdir = ROOT / "03_UPA分子研究" / "Phase19_improper_QM"
        manifests = sorted(outdir.glob("scan/scan_manifest_*.csv"))
        if not manifests:
            self.skipTest("no scan manifest yet")
        import csv
        with manifests[0].open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            self.assertAlmostEqual(float(r["achieved_deg"]), float(r["target_deg"]), places=4)


class TestAtomOrderGate(unittest.TestCase):
    def test_matching_order_passes(self):
        atoms = mm.read_xyz(XYZ)
        prmtop = FF / "neutral" / "UPA_neutral.prmtop"
        self.assertTrue(mm.check_order(atoms, prmtop))

    def test_wrong_order_raises(self):
        atoms = mm.read_xyz(XYZ)
        swapped = list(atoms)
        swapped[0], swapped[6] = swapped[6], swapped[0]  # C1 <-> O1
        prmtop = FF / "neutral" / "UPA_neutral.prmtop"
        with self.assertRaises(ValueError):
            mm.check_order(swapped, prmtop)

    def test_prmtop_atomic_numbers_are_46(self):
        z = mm.prmtop_atomic_numbers(FF / "neutral" / "UPA_neutral.prmtop")
        self.assertEqual(len(z), 46)
        self.assertEqual(sum(1 for v in z if v == 6), 17)
        self.assertEqual(sum(1 for v in z if v == 1), 19)
        self.assertEqual(sum(1 for v in z if v == 7), 6)
        self.assertEqual(sum(1 for v in z if v == 9), 3)
        self.assertEqual(sum(1 for v in z if v == 8), 1)


if __name__ == "__main__":
    unittest.main()
