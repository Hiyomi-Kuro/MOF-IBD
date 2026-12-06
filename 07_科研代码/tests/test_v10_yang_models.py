"""V10 Yang Table S1 transcription, periodic CIF, and geometry-control tests."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "07_科研代码"
sys.path.insert(0, str(CODE / "src"))
sys.path.insert(0, str(CODE / "scripts"))
sys.path.insert(0, str(CODE / "environments" / "python-3.12.10-site-packages"))

import gemmi
import numpy as np

from mof_ibd.configuration_space import configuration_space_path
from mof_ibd.crystal_geometry import zeo_res_record
from mof_ibd.yang_v10 import (
    MODELS, TABLE_S1, audit_model, expected_composition, periodic_distances,
    table_counts, verify_occupancy_only_patch,
)
from audit_v10_ccdc_gamma_cd import symmetry_expanded_macrocycle_graph

AUDIT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
RAW_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models"
FIXED_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI规范化坐标模型" / "SI-structures" / "01 periodic MOF-808 models"


class TestYangTableS1Transcription(unittest.TestCase):
    def test_all_models_and_six_actual_zr_pairs_are_present(self):
        self.assertEqual(list(TABLE_S1), MODELS)
        for model in MODELS:
            self.assertEqual(len(TABLE_S1[model]), 6)
            self.assertEqual({(x["zr_i"], x["zr_j"]) for x in TABLE_S1[model]},
                             {(str(i), str(j)) for i, j in [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 1)]})

    def test_spanning_bridge_is_one_ligand_not_two_alpha_beta_ligands(self):
        self.assertEqual(table_counts("I")["μ2-formate"], 6)
        self.assertEqual(table_counts("II")["μ2-formate"], 3)
        self.assertEqual(table_counts("II")["κ1-formate"], 3)
        self.assertEqual(table_counts("III")["μ2-formate"], 1)
        self.assertEqual(table_counts("III")["κ1-formate"], 5)
        self.assertEqual(table_counts("XVII")["aqua"], 3)
        self.assertEqual(table_counts("XVIII")["hydroxo"], 6)

    def test_table_derived_expected_compositions_include_water_multiplicity(self):
        self.assertEqual(expected_composition("I"), {"C": 96, "H": 64, "O": 128, "Zr": 24})
        self.assertEqual(expected_composition("IX"), {"C": 96, "H": 68, "O": 130, "Zr": 24})
        self.assertEqual(expected_composition("XIV"), {"C": 96, "H": 88, "O": 140, "Zr": 24})
        self.assertEqual(expected_composition("XVI"), {"C": 96, "H": 132, "O": 162, "Zr": 24})
        self.assertEqual(expected_composition("VI"), {"C": 92, "H": 76, "O": 128, "Zr": 24})


class TestYangCifAudit(unittest.TestCase):
    def test_v9_occupancy_header_repairs_preserve_all_atom_rows(self):
        for model in ("IV", "VI", "XIII"):
            result = verify_occupancy_only_patch(RAW_DIR / f"{model}.cif", FIXED_DIR / f"{model}.cif")
            self.assertTrue(result["only_occupancy_column_name_added"])
            self.assertTrue(result["all_atom_data_rows_byte_tokens_unchanged"])
            self.assertTrue(result["derived_occupancies_all_one"])

    def test_18_model_audit_gate_blocks_only_specific_chemistry_mismatches(self):
        expected_blocked = {"VI", "VII", "XVIII"}
        eligible = []
        for model in MODELS:
            record = json.loads((AUDIT_DIR / f"Model_{model}_audit.json").read_text(encoding="utf-8"))
            if record["status"] == "ELIGIBLE_MODEL_POROSITY":
                eligible.append(model)
            else:
                self.assertIn(model, expected_blocked)
        self.assertEqual(set(MODELS) - set(eligible), expected_blocked)
        self.assertEqual(len(eligible), 15)

    def test_model_vi_missing_hydrogen_and_model_xviii_unlisted_water_are_not_repaired(self):
        vi = json.loads((AUDIT_DIR / "Model_VI_audit.json").read_text(encoding="utf-8"))
        xviii = json.loads((AUDIT_DIR / "Model_XVIII_audit.json").read_text(encoding="utf-8"))
        self.assertEqual(vi["composition"]["expected_from_Table_S1"]["H"] - vi["composition"]["actual_atom_counts"]["H"], 4)
        self.assertEqual(xviii["node_chemistry"]["unbound_H2O_guest_count_diagnostic"], 10)
        self.assertEqual(vi["status"], "BLOCKED_REASON")
        self.assertEqual(xviii["status"], "BLOCKED_REASON")

    def test_triclinic_primitive_cell_has_fourfold_volume_cubic_representation(self):
        model_i = json.loads((AUDIT_DIR / "Model_I_audit.json").read_text(encoding="utf-8"))
        cubic = model_i["cell"]["cubic_equivalent_a_A_from_4x_primitive_volume"]
        self.assertAlmostEqual(cubic, 35.28, delta=0.05)
        self.assertAlmostEqual(model_i["cell"]["alpha_deg"], 60.0, delta=1.0)
        self.assertAlmostEqual(model_i["cell"]["beta_deg"], 60.0, delta=1.0)

    def test_periodic_minimum_image_handles_boundary_in_triclinic_cell(self):
        cell = gemmi.UnitCell(10, 11, 12, 70, 80, 60)
        frac = np.asarray([[0.99, 0.2, 0.2], [0.01, 0.2, 0.2]])
        dist, shifts = periodic_distances(frac, cell)
        cart = [cell.orthogonalize(gemmi.Fractional(*map(float, x))) for x in frac]
        xyz = [np.asarray([p.x, p.y, p.z]) for p in cart]
        direct = np.linalg.norm(xyz[1] - xyz[0])
        self.assertLess(dist[0, 1], direct)
        self.assertEqual(tuple(shifts[0, 1]), (1, 0, 0))

    def test_zeopp_di_df_dif_remain_separate(self):
        row = zeo_res_record("model.cif 18.6 11.4 18.2")
        self.assertEqual(row["Di_largest_included_sphere_A"], 18.6)
        self.assertEqual(row["Df_largest_free_sphere_A"], 11.4)
        self.assertEqual(row["Dif_included_sphere_on_free_path_A"], 18.2)


class TestRigidBodyPathControls(unittest.TestCase):
    def test_open_and_closed_periodic_reference_clamps(self):
        cell = gemmi.UnitCell(4, 4, 4, 90, 90, 90)
        common = {
            "guest_xyz_A": [[-0.2, 0, 0], [0.2, 0, 0]],
            "guest_radii_A": [0.2, 0.2],
            "grid_shape": [4, 4, 4],
            "orientations_euler_deg": [[0, 0, 0], [0, 0, 90]],
            "orientation_neighbors": [[1], [0]],
            "start_fractional": [0.125, 0.125, 0.125],
            "target_fractional": [0.625, 0.125, 0.125],
            "start_orientation_indices": [0],
            "spatial_edge_check_step_A": 0.25,
            "angular_edge_check_step_deg": 10,
        }
        open_result = configuration_space_path(**common, host_fractional=np.empty((0, 3)), host_radii_A=[], cell=cell)
        self.assertEqual(open_result["status"], "PATH_FOUND_GRID_APPROXIMATION")
        wall = [[x, y, z] for x in (0.375, 0.875) for y in (0.125, 0.375, 0.625, 0.875) for z in (0.125, 0.375, 0.625, 0.875)]
        closed_result = configuration_space_path(**common, host_fractional=wall, host_radii_A=[0.4] * len(wall), cell=cell)
        self.assertEqual(closed_result["status"], "NOT_FOUND_UNDER_MODEL_AND_SAMPLING")
        self.assertEqual(closed_result["path"], [])

    def test_periodic_image_clash_and_local_start_candidates(self):
        cell = gemmi.UnitCell(4, 4, 4, 90, 90, 90)
        common = {
            "guest_xyz_A": [[0, 0, 0]], "guest_radii_A": [0.5],
            "host_fractional": [[0.99, 0.125, 0.125]], "host_radii_A": [0.5],
            "cell": cell, "grid_shape": [4, 4, 4],
            "orientations_euler_deg": [[0, 0, 0]], "orientation_neighbors": [[]],
        }
        blocked = configuration_space_path(
            **common, start_fractional=[0, 0, 0], target_fractional=[0.625, 0.125, 0.125],
        )
        self.assertEqual(blocked["status"], "START_POSE_BLOCKED")
        recovered = configuration_space_path(
            **common, start_fractional=[0, 0, 0], target_fractional=[0.625, 0.125, 0.125],
            start_fractional_candidates=[[0.625, 0.125, 0.125]],
        )
        self.assertEqual(recovered["status"], "PATH_FOUND_GRID_APPROXIMATION")
        self.assertEqual(recovered["start_cell_candidates"], 2)


class TestCcdcCyclodextrinTopology(unittest.TestCase):
    def test_symmetry_expanded_ordered_structures_have_eight_glucose_macrocycle(self):
        base = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构"
        for identifier in ("1967054", "1967055"):
            document = gemmi.cif.read_file(str(base / f"{identifier}.cif"))
            block = next(b for b in document if b.find_loop("_atom_site_label") is not None)
            small = gemmi.make_small_structure_from_block(block)
            topology = symmetry_expanded_macrocycle_graph(block, small)
            self.assertEqual(topology["status"], "CONFIRMED_FULL_OCCUPANCY_8_GLUCOSE_CYCLIC_TOPOLOGY")
            self.assertGreater(topology["central_cell_confirmed_eight_unit_cycles"], 0)
            for component in topology["candidate_components"]:
                self.assertEqual(component["glucopyranose_C5O_cycle_count"], 8)
                self.assertEqual(component["exocyclic_O_bridge_count_linking_distinct_sugar_cycles"], 8)
                self.assertEqual(set(component["sugar_cycle_graph_degrees"].values()), {2})

    def test_partial_occupancy_structure_stays_pending_for_strict_macrocycle_graph(self):
        cif = ROOT / "04_MOF_MCOF" / "结构文件" / "用户补充原始结构" / "1967053.cif"
        document = gemmi.cif.read_file(str(cif))
        block = next(b for b in document if b.find_loop("_atom_site_label") is not None)
        topology = symmetry_expanded_macrocycle_graph(block, gemmi.make_small_structure_from_block(block))
        self.assertEqual(topology["status"], "PENDING_NO_COMPLETE_C48O40_COMPONENT_FROM_FULL_OCCUPANCY_GRAPH")


if __name__ == "__main__":
    unittest.main()
