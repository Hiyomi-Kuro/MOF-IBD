"""Phase 18 input-integrity tests (stdlib only, portable paths)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import phase18_build_fragment_inputs as builder
import phase18_validate_cp2k_inputs as validator

ROOT = Path(__file__).resolve().parents[2]
FRAG = ROOT / "04_MOF_MCOF" / "Phase18_DFT" / "fragments"
UPA = ROOT / "03_UPA分子研究" / "Phase18_UPA_QM" / "inputs"
FRAG_SETS = ("neutral_A_carbonyl_c1_h6_r210", "N9_plus_B_amideNH_c1_h79_r285")
P17_FRAG = ROOT / "04_MOF_MCOF" / "Phase17_DFT" / "fragments"


class Phase18InputTests(unittest.TestCase):
    def test_fragment_sets_exist(self):
        for name in FRAG_SETS:
            for tag in ("complex.inp", "host.inp", "guest.inp", "fragment_manifest.json"):
                self.assertTrue((FRAG / name / tag).exists(), f"{name}/{tag}")

    def test_every_element_has_a_kind(self):
        for name in FRAG_SETS:
            for tag in ("complex", "host", "guest"):
                parsed = validator.parse_input(FRAG / name / f"{tag}.inp")
                elements = {el for el, *_ in parsed["coords"]}
                self.assertEqual(elements - set(parsed["kinds"]), set(),
                                 f"{name}/{tag}: missing KIND")
                self.assertEqual(set(parsed["kinds"]) - elements, set(),
                                 f"{name}/{tag}: orphan KIND")

    def test_zr_kind_is_verified_basis_and_potential(self):
        for name in FRAG_SETS:
            for tag in ("complex", "host"):
                parsed = validator.parse_input(FRAG / name / f"{tag}.inp")
                self.assertIn("Zr", parsed["kinds"], f"{name}/{tag} has Zr atoms")
                self.assertEqual(parsed["kinds"]["Zr"]["BASIS_SET"], "TZV2P-MOLOPT-SR-GTH")
                self.assertEqual(parsed["kinds"]["Zr"]["POTENTIAL"], "GTH-PBE-q12")
            guest = validator.parse_input(FRAG / name / "guest.inp")
            self.assertNotIn("Zr", guest["kinds"], f"{name}: guest is UPA only")

    def test_non_zr_kinds_are_verified(self):
        expected = {
            "H": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q1"),
            "C": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q4"),
            "N": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q5"),
            "O": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q6"),
            "F": ("TZV2P-MOLOPT-GTH", "GTH-PBE-q7"),
        }
        for name in FRAG_SETS:
            for tag in ("complex", "host", "guest"):
                parsed = validator.parse_input(FRAG / name / f"{tag}.inp")
                for el, (basis, potential) in expected.items():
                    if el in parsed["kinds"]:
                        self.assertEqual(parsed["kinds"][el]["BASIS_SET"], basis)
                        self.assertEqual(parsed["kinds"][el]["POTENTIAL"], potential)

    def test_coordinates_are_source_plus_common_translation(self):
        for name in FRAG_SETS:
            man = json.loads((FRAG / name / "fragment_manifest.json").read_text(encoding="utf-8"))
            source = ROOT / man["source_pose"]
            atoms = validator.read_xyz(source)
            t = tuple(man["translation_A"])
            for tag, subset in (("complex", atoms),
                                ("host", atoms[:man["host_atoms"]]),
                                ("guest", atoms[man["host_atoms"]:])):
                parsed = validator.parse_input(FRAG / name / f"{tag}.inp")
                self.assertEqual(len(parsed["coords"]), len(subset), f"{name}/{tag}")
                for i, ((e1, *c1), (e2, *c2)) in enumerate(zip(parsed["coords"], subset)):
                    self.assertEqual(e1, e2, f"{name}/{tag} atom {i + 1} element")
                    for k in range(3):
                        self.assertAlmostEqual(c1[k], c2[k] + t[k], places=5,
                                               msg=f"{name}/{tag} atom {i + 1}")

    def test_host_guest_are_exact_partition(self):
        for name in FRAG_SETS:
            man = json.loads((FRAG / name / "fragment_manifest.json").read_text(encoding="utf-8"))
            host = validator.parse_input(FRAG / name / "host.inp")["coords"]
            guest = validator.parse_input(FRAG / name / "guest.inp")["coords"]
            complex_ = validator.parse_input(FRAG / name / "complex.inp")["coords"]
            self.assertEqual(len(host), man["host_atoms"])
            self.assertEqual(len(guest), man["guest_atoms"])
            self.assertEqual(tuple(host) + tuple(guest), tuple(complex_))
            self.assertEqual(len(complex_), man["complex_atoms"])

    def test_atom_counts_and_charges(self):
        expected = {
            "neutral_A_carbonyl_c1_h6_r210": (130, 84, 46, 0, 0, 0),
            "N9_plus_B_amideNH_c1_h79_r285": (131, 84, 47, 1, 0, 1),
        }
        for name, (n_c, n_h, n_g, q_c, q_h, q_g) in expected.items():
            man = json.loads((FRAG / name / "fragment_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((man["complex_atoms"], man["host_atoms"], man["guest_atoms"]),
                             (n_c, n_h, n_g))
            self.assertEqual((man["charge_complex"], man["charge_host"], man["charge_guest"]),
                             (q_c, q_h, q_g))
            self.assertEqual(q_c, q_h + q_g)
            for tag, q in (("complex", q_c), ("host", q_h), ("guest", q_g)):
                parsed = validator.parse_input(FRAG / name / f"{tag}.inp")
                self.assertEqual(int(parsed["dft"]["CHARGE"]), q)
                self.assertEqual(str(parsed["dft"]["MULTIPLICITY"]), "1")

    def test_three_inputs_share_all_settings(self):
        keys = ("cutoff", "rel_cutoff", "xc", "vdw", "scf_eps", "max_scf",
                "smear", "box", "periodic", "poisson", "run_type")
        for name in FRAG_SETS:
            settings = {tag: validator.settings_of(
                validator.parse_input(FRAG / name / f"{tag}.inp"))
                for tag in ("complex", "host", "guest")}
            for key in keys:
                self.assertEqual(settings["complex"][key], settings["host"][key],
                                 f"{name}: {key} complex/host")
                self.assertEqual(settings["complex"][key], settings["guest"][key],
                                 f"{name}: {key} complex/guest")
            self.assertEqual([float(x) for x in settings["complex"]["box"].split()],
                             [45.0, 45.0, 45.0])
            self.assertEqual(settings["complex"]["smear"], "off")
            self.assertEqual(settings["complex"]["vdw"], "DFTD3(BJ)")

    def test_static_validator_passes(self):
        for name in FRAG_SETS:
            result = validator.validate_fragment_set(FRAG / name, probe=None)
            self.assertEqual(result["fails"], [], name)

    def test_phase17_fragment_inputs_really_lacked_zr_kind(self):
        """Regression guard: documents the Phase 17 defect this phase fixes."""
        sets = [d for d in P17_FRAG.iterdir() if d.is_dir()]
        self.assertGreaterEqual(len(sets), 2)
        for d in sets:
            for tag in ("complex", "host"):
                text = (d / f"{tag}.inp").read_text(encoding="utf-8")
                self.assertIn("Zr", text)
                self.assertNotIn("&KIND Zr", text,
                                 f"{d.name}/{tag} unexpectedly already has a Zr KIND")

    def test_upa_inputs_are_complete_and_smear_off(self):
        with (UPA / "conformer_manifest_phase18.csv").open(encoding="utf-8") as fh:
            rows = list(__import__("csv").DictReader(fh))
        self.assertEqual(len(rows), 20)
        for row in rows:
            parsed = validator.parse_input(ROOT / row["path"])
            elements = {el for el, *_ in parsed["coords"]}
            self.assertEqual(elements - set(parsed["kinds"]), set(), row["path"])
            self.assertNotIn("Zr", parsed["kinds"])
            self.assertEqual(validator.settings_of(parsed)["smear"], "off")
            self.assertEqual(int(parsed["dft"]["CHARGE"]), int(row["charge"]))
        states = {row["state"] for row in rows}
        self.assertEqual(states, {"neutral", "N9_plus"})


if __name__ == "__main__":
    unittest.main()
