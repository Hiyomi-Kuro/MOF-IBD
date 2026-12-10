#!/usr/bin/env python
"""Phase 22 improper topology tests: Amber order, ring safety, no fake scans."""
from __future__ import annotations

import csv
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase19_geometry as geom  # noqa: E402
import phase22_prmtop as prmtop  # noqa: E402
import phase22_topology as topo  # noqa: E402

FF = ROOT / "03_UPA分子研究" / "Phase15_UPA_ForceField"
NEUTRAL = FF / "neutral"
AUDIT_CSV = ROOT / "03_UPA分子研究" / "Phase22_UPA_improper数据.csv"
AUDIT_JSON = ROOT / "03_UPA分子研究" / "Phase22_UPA_improper分析.json"
GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"


class TestAmberConventions(unittest.TestCase):
    def setUp(self):
        self.top = prmtop.load(NEUTRAL / "UPA_neutral.prmtop")

    def test_atom_number_mapping(self):
        self.assertEqual(prmtop.atom_number(0), 1)
        self.assertEqual(prmtop.atom_number(75), 26)
        self.assertEqual(prmtop.atom_number(-75), 26)
        with self.assertRaises(ValueError):
            prmtop.atom_number(7)

    def test_improper_count_and_central_atom(self):
        impropers = self.top.impropers()
        self.assertEqual(len(impropers), 13)
        for entry in impropers:
            self.assertLess(entry["section"], "ZZZ")
            self.assertTrue(entry["improper"])
            self.assertEqual(entry["atoms"][2], self.top.atom(entry["atoms"][2])["index"])

    def test_c16_order_is_24_26_25_46(self):
        c16 = [d for d in self.top.impropers() if d["atoms"][2] == 25]
        self.assertEqual(len(c16), 1)
        self.assertEqual(c16[0]["atoms"], [24, 26, 25, 46])
        self.assertAlmostEqual(c16[0]["parameter"]["K"], 10.5)
        self.assertAlmostEqual(c16[0]["parameter"]["phase_deg"], 180.0, places=3)
        self.assertEqual(c16[0]["atoms"][2], 25)  # central is third

    def test_c17_order_is_22_25_26_27(self):
        c17 = [d for d in self.top.impropers() if d["atoms"][2] == 26]
        self.assertEqual(len(c17), 1)
        self.assertEqual(c17[0]["atoms"], [22, 25, 26, 27])

    def test_c12_order_is_20_27_19_18(self):
        c12 = [d for d in self.top.impropers() if d["atoms"][2] == 19]
        self.assertEqual(len(c12), 1)
        self.assertEqual(c12[0]["atoms"], [20, 27, 19, 18])

    def test_amide_order_is_5_8_6_7(self):
        amide = [d for d in self.top.impropers() if d["atoms"][2] == 6]
        self.assertEqual(len(amide), 1)
        self.assertEqual(amide[0]["atoms"], [5, 8, 6, 7])

    def test_mol2_and_prmtop_types_agree(self):
        atoms, _ = topo.parse_mol2_graph(NEUTRAL / "UPA_neutral_gaff2.mol2")
        self.assertEqual(len(atoms), self.top.n_atoms)
        for i, atom in enumerate(atoms):
            self.assertEqual(atom["name"][:4], self.top.atom_names[i])
            self.assertEqual(atom["type"], self.top.atom_types[i])


class TestFeasibility(unittest.TestCase):
    def setUp(self):
        self.atoms, self.bonds = topo.parse_mol2_graph(NEUTRAL / "UPA_neutral_gaff2.mol2")
        self.adj = topo.adjacency(len(self.atoms), self.bonds)

    def test_c16_is_rigidly_scannable(self):
        info = topo.improper_feasibility((24, 26, 25, 46), self.adj)
        self.assertTrue(info["feasible"])
        self.assertEqual(info["moving_atoms"], [46])

    def test_c17_ring_closure_rejected(self):
        info = topo.improper_feasibility((22, 25, 26, 27), self.adj)
        self.assertFalse(info["feasible"])
        self.assertEqual(info["mode"], "RING_CLOSURE_REQUIRES_COLLECTIVE")

    def test_c12_ring_closure_rejected(self):
        info = topo.improper_feasibility((20, 27, 19, 18), self.adj)
        self.assertFalse(info["feasible"])
        self.assertEqual(info["mode"], "RING_CLOSURE_REQUIRES_COLLECTIVE")

    def test_amide_is_scannable(self):
        info = topo.improper_feasibility((5, 8, 6, 7), self.adj)
        self.assertTrue(info["feasible"])

    def test_non_bonded_axis_rejected(self):
        info = topo.improper_feasibility((5, 1, 6, 7), self.adj)
        self.assertFalse(info["feasible"])
        self.assertIn("AXIS_J_K_NOT_BONDED", info["reasons"])

    def test_center_first_list_is_not_a_parameter_order(self):
        # Phase 16 order for C16 was 25/24/26/46 (centre first); Amber's is
        # 24/26/25/46.  Both describe the same atom set but not the same torsion.
        center_first = (25, 24, 26, 46)
        amber_order = (24, 26, 25, 46)
        self.assertNotEqual(center_first, amber_order)
        self.assertEqual(set(center_first), set(amber_order))


class TestRigidRotation(unittest.TestCase):
    def setUp(self):
        _, self.atoms = topo.read_xyz(GEOM)
        self.points = [a[1:] for a in self.atoms]
        self.mol2_atoms, self.bonds = topo.parse_mol2_graph(NEUTRAL / "UPA_neutral_gaff2.mol2")

    def test_c16_scan_preserves_every_bond(self):
        start = geom.dihedral(self.points[23], self.points[25], self.points[24], self.points[45])
        for target in (150.0, 180.0, 210.0):
            moved, meta = topo.set_improper_rigid(self.points, self.bonds, (24, 26, 25, 46), target)
            self.assertLess(meta["max_bond_length_delta_A"], 1e-9)
            achieved = geom.dihedral(moved[23], moved[25], moved[24], moved[45])
            expected = ((target + 180.0) % 360.0) - 180.0
            self.assertLess(abs(((achieved - expected + 180.0) % 360.0) - 180.0), 1e-6)

    def test_c16_only_h19_moves(self):
        moved, meta = topo.set_improper_rigid(self.points, self.bonds, (24, 26, 25, 46), 150.0)
        changed = [i + 1 for i, (a, b) in enumerate(zip(self.points, moved))
                   if any(abs(x - y) > 1e-9 for x, y in zip(a, b))]
        self.assertEqual(changed, [46])

    def test_c17_rotation_refused(self):
        with self.assertRaises(ValueError):
            topo.set_improper_rigid(self.points, self.bonds, (22, 25, 26, 27), 150.0)

    def test_c12_rotation_refused(self):
        with self.assertRaises(ValueError):
            topo.set_improper_rigid(self.points, self.bonds, (20, 27, 19, 18), 150.0)


class TestAuditOutputs(unittest.TestCase):
    def test_audit_csv_has_41_rows_and_key_orders(self):
        if not AUDIT_CSV.exists():
            self.skipTest("audit CSV missing")
        with AUDIT_CSV.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 41)
        neutral = {r["role"]: r for r in rows if r["state"] == "neutral"}
        self.assertEqual(neutral["C16"]["parameter_ordered_atom_indices"], "24/26/25/46")
        self.assertEqual(neutral["C17"]["parameter_ordered_atom_indices"], "22/25/26/27")
        self.assertEqual(neutral["FUSED_C12"]["parameter_ordered_atom_indices"], "20/27/19/18")
        self.assertEqual(neutral["AMIDE"]["parameter_ordered_atom_indices"], "5/8/6/7")
        self.assertEqual(neutral["C16"]["scan_feasibility"], "RIGID_FRAGMENT_ROTATION")
        self.assertEqual(neutral["C17"]["scan_feasibility"],
                         "RING_CLOSURE_REQUIRES_COLLECTIVE")
        for r in rows:
            self.assertNotEqual(r["center_atom_index"], r["parameter_ordered_atom_indices"].split("/")[0])

    def test_phase21_errata_marks_nonzero_points_invalid(self):
        if not AUDIT_JSON.exists():
            self.skipTest("audit JSON missing")
        data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
        errata = data["phase21_fused_scan_errata"]
        self.assertEqual(errata["n_points"], 13)
        self.assertEqual(errata["n_bond_topology_broken"], 12)
        self.assertTrue(errata["all_nonzero_points_invalid"])
        worst = max(p["max_bond_length_delta_A"] for p in errata["points"])
        self.assertGreater(worst, 0.3)

    def test_geometry_checks_use_180_reference(self):
        if not AUDIT_JSON.exists():
            self.skipTest("audit JSON missing")
        data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
        c16 = data["geometry_checks"]["phase19_scan_dev00"]["impropers"]["C16"]
        self.assertAlmostEqual(abs(c16["dihedral_deg"]), 180.0, delta=2.0)
        self.assertLess(abs(c16["deviation_from_180_deg"]), 2.0)


if __name__ == "__main__":
    unittest.main()
