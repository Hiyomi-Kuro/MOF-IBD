"""Regression tests for the fixed-axis molecular envelope screen."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ellagate_payload_geometry import enclosing_disk, envelope
import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem


class EllagatePayloadGeometryTests(unittest.TestCase):
    def test_symmetric_disks(self):
        points = np.array([[-2.0, 0.0], [2.0, 0.0]])
        self.assertAlmostEqual(enclosing_disk(points, np.array([1.0, 1.0])), 3.0, places=6)

    def test_unequal_disks(self):
        points = np.array([[-2.0, 0.0], [2.0, 0.0]])
        self.assertAlmostEqual(enclosing_disk(points, np.array([1.0, 2.0])), 3.5, places=6)

    def test_translation_and_rotation(self):
        points = np.array([[0.0, 0.0], [3.0, 0.0], [1.0, 2.0]])
        radii = np.array([1.0, 1.2, 1.1])
        rotated = points @ np.array([[0.0, -1.0], [1.0, 0.0]]) + [8.0, -4.0]
        self.assertAlmostEqual(enclosing_disk(points, radii), enclosing_disk(rotated, radii), places=6)

    def test_molecular_envelope_is_positive(self):
        mol = Chem.AddHs(Chem.MolFromSmiles("c1ccccc1"))
        self.assertEqual(AllChem.EmbedMolecule(mol, randomSeed=17), 0)
        length, diameter = envelope(mol)
        self.assertGreater(length, 5.0)
        self.assertGreater(diameter, 5.0)


if __name__ == "__main__":
    unittest.main()
