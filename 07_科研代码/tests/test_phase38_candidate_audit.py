"""Regression tests for the Phase 38 candidate-direction audit."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import phase38_candidate_direction_audit as audit


class Phase38FormulaTests(unittest.TestCase):
    def test_su102_hydrate_composition(self):
        counts = audit.parse_formula("C32H34N2O22Zr")
        frac = audit.mass_fractions(counts)
        self.assertAlmostEqual(audit.formula_mass(counts), 889.84, places=2)
        self.assertAlmostEqual(frac["Zr"] * 100.0, 10.25, places=2)

    def test_azo_mof_zn_fraction(self):
        frac = audit.mass_fractions(audit.parse_formula("C78H48N6O14Zn3"))
        self.assertAlmostEqual(frac["Zn"] * 100.0, 13.17, places=2)
        ligand = audit.formula_mass(audit.parse_formula("C26H16N2O4"))
        self.assertAlmostEqual(ligand, 420.424, places=2)

    def test_mof808_zr_fraction(self):
        frac = audit.mass_fractions(audit.parse_formula("Zr6C24H16O32"))
        self.assertAlmostEqual(frac["Zr"] * 100.0, 40.14, places=2)

    def test_formula_rejects_bad_token(self):
        with self.assertRaises(ValueError):
            audit.parse_formula("C2H3(Oh)")

    def test_build_outputs_keeps_nr_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            summary = audit.build_outputs(out)
            self.assertEqual(summary["metadata"]["wetlab_data_count"], 0)
            self.assertEqual(len(summary["files"]), 8)
            with (out / "phase38_dose_metal_bounds.csv").open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertTrue(any(r["reference_limit_mg_day"].startswith("NR") for r in rows))
            with self.assertRaises(FileExistsError):
                audit.build_outputs(out)


class Phase38DeliverableTests(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[2]

    def test_comparison_matrix_has_six_tracks_and_no_global_rank(self):
        path = self.ROOT / "09_候选材料筛选" / "Phase38_六类方向比较矩阵.csv"
        with path.open(encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
            self.assertEqual(len(rows), 6)
            self.assertEqual({r["direction_id"] for r in rows}, set("ABCDEF"))
            self.assertIn("cross_architecture_rank", reader.fieldnames)
        scores = [
            "novelty_score", "ibd_match_score", "structural_chemistry_score", "mechanism_evidence_score",
            "material_feasibility_score", "oral_feasibility_score", "safety_score",
            "translational_value_score", "nonwetlab_feasibility_score",
        ]
        for row in rows:
            for key in scores:
                self.assertTrue(row[key].isdigit(), (row["direction_id"], key, row[key]))
                self.assertTrue(1 <= int(row[key]) <= 5)
            self.assertIn("NOT_OUTPUT", row["cross_architecture_rank"])
            self.assertIn(row["overall_status"], {"GO", "CONDITIONAL_GO", "HOLD_UNVERIFIED", "NO_GO"})

    def test_sensitivity_is_within_track_only(self):
        path = self.ROOT / "09_候选材料筛选" / "Phase38_六类方向权重敏感性.csv"
        with path.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 18)
        self.assertEqual({r["scenario"] for r in rows}, {"equal", "evidence_heavy", "novelty_heavy"})
        for scenario in {r["scenario"] for r in rows}:
            for track in {r["track"] for r in rows}:
                track_rows = [r for r in rows if r["scenario"] == scenario and r["track"] == track]
                self.assertEqual(sorted(int(r["track_rank"]) for r in track_rows), [1, 2])
                self.assertTrue(all("NOT a cross-architecture" in r["note"] for r in track_rows))

    def test_evidence_register_covers_six_directions(self):
        path = self.ROOT / "01_科研文献" / "Phase38_候选方向文献证据登记表.csv"
        with path.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertGreaterEqual(len(rows), 60)
        self.assertEqual({r["direction"] for r in rows}, set("ABCDEF"))
        for row in rows:
            self.assertTrue(row["evidence_id"])
            self.assertTrue(row["doi"] != "NR" or row["study_type"] == "search_audit")
            self.assertTrue(row["key_findings"])


if __name__ == "__main__":
    unittest.main()
