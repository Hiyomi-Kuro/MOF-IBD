from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))
if LOCAL.exists():
    sys.path.insert(0, str(LOCAL))

from mof_ibd.crystal_geometry import (
    minimum_image_distance, pairwise_clashes, periodic_pairwise_clashes,
    pore_input_gate, pore_model_gate, pore_result_gate, wrap_fractional, zeo_res_record,
)
from deep_cif_audit import audit_cif
from mof_ibd.zeopp_normalization import (
    cell_molar_mass_g_mol, composition_density_g_cm3, composition_normalized_metrics,
)


class Phase4CoreTests(unittest.TestCase):
    def test_fractional_wrapping_and_periodic_distance(self):
        import gemmi
        wrapped = wrap_fractional([1.1, -0.1, 2.0])
        self.assertTrue(all(abs(a-b) < 1e-12 for a,b in zip(wrapped, [0.1, 0.9, 0.0])))
        cell = gemmi.UnitCell(10, 10, 10, 90, 90, 90)
        self.assertAlmostEqual(minimum_image_distance([0.99, 0, 0], [0.01, 0, 0], cell), 0.2, places=5)

    def test_clash_checker(self):
        clashes = pairwise_clashes([[0, 0, 0]], [[2.9, 0, 0]], [1.5], [1.5])
        self.assertEqual(len(clashes), 1)
        self.assertAlmostEqual(clashes[0][2], 2.9)
        self.assertEqual(pairwise_clashes([[0, 0, 0]], [[3.1, 0, 0]], [1.5], [1.5]), [])

    def test_periodic_clash_checker_with_synthetic_cubic_fixture(self):
        import gemmi
        cell = gemmi.UnitCell(10, 10, 10, 90, 90, 90)
        host_frac = [[0.99, 0.5, 0.5]]
        guest_xyz = [[0.1, 5.0, 5.0]]
        clashes = periodic_pairwise_clashes(host_frac, [1.0], guest_xyz, [1.0], cell)
        self.assertEqual(len(clashes), 1)
        self.assertAlmostEqual(clashes[0][2], 0.2, places=5)

    def test_zeopp_result_units_and_columns(self):
        got = zeo_res_record("mof.res 10.2 7.1 4.8")
        self.assertEqual(got["lcd_A"], 10.2)
        self.assertEqual(got["largest_free_sphere_A"], 7.1)
        self.assertEqual(got["pld_A"], 7.1)
        self.assertEqual(got["Di_largest_included_sphere_A"], 10.2)
        self.assertEqual(got["Df_largest_free_sphere_A"], 7.1)
        self.assertEqual(got["Dif_included_sphere_on_free_path_A"], 4.8)
        with self.assertRaises(ValueError):
            zeo_res_record("mof.res 10.2 7.1")

    def test_zeopp_mass_specific_metrics_use_full_cell_composition(self):
        counts = {"C": 96, "H": 48, "O": 64, "Zr": 12}
        mass = cell_molar_mass_g_mol(counts)
        volume = 5003.113470376129
        density = composition_density_g_cm3(mass, volume)
        self.assertAlmostEqual(mass, 3320.064, places=6)
        # Independently recalculated from 3320.064 g/mol, 5003.113470376129 A^3,
        # and 1.66053906660 (g/mol)/A^3; the former 1.10158 reference was inconsistent.
        self.assertAlmostEqual(density, 1.10193302795, places=10)

        sa = composition_normalized_metrics(
            "sa", {"Density": 0.0761056, "ASA_A^2": 361.54, "NASA_A^2": 0.0},
            cell_molar_mass=mass, cell_volume_A3=volume,
        )
        self.assertEqual(sa["zeopp_reported_density_g_cm3"], 0.0761056)
        self.assertAlmostEqual(sa["ASA_m2_g_from_expanded_cell_composition"], 655.8, places=1)

        vol = composition_normalized_metrics(
            "vol", {"Density": 0.0761056, "AV_A^3": 4512.79, "NAV_A^3": 0.0},
            cell_molar_mass=mass, cell_volume_A3=volume,
        )
        self.assertAlmostEqual(vol["AV_cm3_g_from_expanded_cell_composition"], 0.8186, places=3)
        self.assertAlmostEqual(vol["AV_volume_fraction_from_cell_volume"], 0.9020, places=4)

    def test_disordered_structure_is_rejected(self):
        gate = pore_input_gate([1.0, 0.5], ["0", "1"])
        self.assertFalse(gate.eligible)
        self.assertTrue(any("partial occupancy" in x for x in gate.reasons))
        self.assertTrue(any("disorder groups" in x for x in gate.reasons))

    def test_unverified_guest_removal_and_nonmatching_phase_name_are_rejected(self):
        complete = {
            "model_id": "SYNTHETIC_PHASE_A_ORDERED_01",
            "phase_id": "phase_A",
            "source_phase_id": "phase_A",
            "source_url": "https://example.invalid/source",
            "source_cif_sha256": "a" * 64,
            "guest_state": "removed_with_evidence",
            "guest_treatment_evidence": "SYNTHETIC_TEST_ONLY explicit source statement",
        }
        accepted = pore_model_gate(complete, [1.0, 1.0], ["0", "0"])
        self.assertTrue(accepted.eligible)

        unverified_removal = dict(complete, guest_treatment_evidence="")
        rejected = pore_model_gate(unverified_removal, [1.0, 1.0], ["0", "0"])
        self.assertFalse(rejected.eligible)
        self.assertTrue(any("guest removal requires" in reason for reason in rejected.reasons))

        mislabeled_phase = dict(complete, phase_id="phase_B")
        rejected = pore_model_gate(mislabeled_phase, [1.0, 1.0], ["0", "0"])
        self.assertFalse(rejected.eligible)
        self.assertTrue(any("does not match the source-deposited phase" in reason for reason in rejected.reasons))

    def test_scientific_pore_pass_requires_provenance_and_rejects_mixed_models(self):
        result = {
            "status": "PASS", "material": "SYNTHETIC_REFERENCE_FRAMEWORK",
            "model_id": "SYNTHETIC_PHASE_A_MODEL_1", "phase_id": "phase_A",
            "source_phase_id": "phase_A", "source_url": "https://example.invalid/source",
            "source_cif_sha256": "b" * 64, "program_commit": "e4bb4db054bd3a8b11f1075e4bc48ae73bc22ba9",
            "probe_radius_A": 1.2, "atom_radii_definition": "SYNTHETIC_TEST_ONLY explicit set",
            "occupancy_gate_status": "PASS", "guest_state": "retained",
        }
        accepted = pore_result_gate(result, aggregated_model_ids=["SYNTHETIC_PHASE_A_MODEL_1"])
        self.assertTrue(accepted.eligible)
        rejected = pore_result_gate(result, aggregated_model_ids=["MODEL_A", "MODEL_B"])
        self.assertFalse(rejected.eligible)
        self.assertTrue(any("cannot be merged" in reason for reason in rejected.reasons))

        missing_hash = dict(result, source_cif_sha256="")
        rejected = pore_result_gate(missing_hash)
        self.assertFalse(rejected.eligible)
        self.assertTrue(any("source_cif_sha256 is required" in reason for reason in rejected.reasons))

    def test_real_cif_audit_reproducibility_and_source_hash(self):
        cif = ROOT / "04_MOF_MCOF" / "结构文件" / "CIF" / "MOF-808_COD-4121463.cif"
        first = audit_cif(cif)
        second = audit_cif(cif)
        digest = hashlib.sha256(cif.read_bytes()).hexdigest()
        self.assertEqual(first["input"]["sha256"], digest)
        self.assertEqual(first["input"]["sha256"], second["input"]["sha256"])
        self.assertEqual(first["asymmetric_unit"]["site_rows"], 25)
        self.assertEqual(first["symmetry_expansion"]["site_count_including_disorder_alternatives"], 2960)
        self.assertEqual(first["symmetry_expansion"]["element_site_counts_including_alternatives"]["Zr"], 96)
        self.assertFalse(first["pore_calculation_readiness"]["eligible"])
        self.assertGreater(len(first["coordination_diagnostics"]["reported_Zr_O_bond_records"]), 0)

    def test_output_integrity_for_audit(self):
        cif = ROOT / "04_MOF_MCOF" / "结构文件" / "CIF" / "MOF-808_COD-4121463.cif"
        record = audit_cif(cif)
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "audit.json"
            out.write_text(json.dumps(record), encoding="utf-8")
            loaded = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(loaded["input"]["bytes"], cif.stat().st_size)
            self.assertTrue(loaded["input"]["sha256"])

    def test_upa_structure_and_stereochemistry(self):
        from rdkit import Chem
        from rdkit.Chem import rdMolDescriptors
        smiles = "CC[C@@H]1CN(C[C@@H]1C2=CN=C3N2C4=C(NC=C4)N=C3)C(=O)NCC(F)(F)F"
        mol = Chem.MolFromSmiles(smiles)
        self.assertIsNotNone(mol)
        self.assertEqual(rdMolDescriptors.CalcMolFormula(mol), "C17H19F3N6O")
        centers = Chem.FindMolChiralCenters(mol, includeUnassigned=True)
        self.assertEqual(len(centers), 2)
        self.assertTrue(all(label in ("R", "S") for _, label in centers))
        from upa_advanced_conformers import protonate_at
        for index in (9, 17):
            charged = protonate_at(mol, index)
            self.assertEqual(Chem.GetFormalCharge(charged), 1)
            self.assertEqual(rdMolDescriptors.CalcMolFormula(charged), "C17H20F3N6O+")
            self.assertEqual(Chem.FindMolChiralCenters(charged, includeUnassigned=True)[:2], centers)
        with self.assertRaises(ValueError):
            protonate_at(mol, 11)

    def test_idealized_speciation_covers_required_gi_pH_scenarios(self):
        from upa_advanced_conformers import _speciation
        rows = _speciation(4.7, [1.2, 5.5, 6.8, 7.4])
        self.assertEqual([row["pH_scenario"] for row in rows], [1.2, 5.5, 6.8, 7.4])
        for row in rows:
            self.assertAlmostEqual(row["protonated_fraction_ideal"] + row["neutral_fraction_ideal"], 1.0)
        self.assertGreater(rows[0]["protonated_fraction_ideal"], rows[-1]["protonated_fraction_ideal"])

    def test_upa_conformer_seed_reproducibility(self):
        from rdkit import Chem
        from rdkit.Chem import AllChem
        smiles = "CC[C@@H]1CN(C[C@@H]1C2=CN=C3N2C4=C(NC=C4)N=C3)C(=O)NCC(F)(F)F"
        coords = []
        for _ in range(2):
            mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
            params = AllChem.ETKDGv3(); params.randomSeed = 78521; params.numThreads = 1
            cid = AllChem.EmbedMolecule(mol, params)
            self.assertGreaterEqual(cid, 0)
            conf = mol.GetConformer(cid)
            coords.append([[conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y, conf.GetAtomPosition(i).z]
                           for i in range(mol.GetNumAtoms())])
        import numpy as np
        self.assertTrue(np.allclose(coords[0], coords[1], atol=1e-6))


if __name__ == "__main__":
    unittest.main(verbosity=2)
