"""Phase 25 C16 input tests: H19-only rotation on a converged single frame."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase25_build_c16_inputs as c16
import phase25_fixtures as fx
import phase25_upa_geometry as geo


def prepare(directory: Path, *, criteria_ok: bool = True) -> dict:
    directory = Path(directory)
    scene = fx.geometry_scenario(directory / "geo", criteria_ok=criteria_ok)
    fp = fx.write_json(directory / "fp.json", fx.fingerprint())
    final = directory / "final_converged.xyz"
    geo.extract_final_frame(scene["trajectory"], final)
    evidence = directory / "geometry_evidence.json"
    geo.build_evidence(scene["input"], final, evidence_out=evidence,
                       fingerprint_path=fp)
    force = fx.force_scenario(directory / "force", cutoff=300.0)
    outdir = directory / "c16"
    code = c16.main([
        "--geometry", str(final), "--geometry-evidence", str(evidence),
        "--cutoff", "300", "--force-qc", str(force["comparison"]),
        "--fingerprint", str(fp), "--outdir", str(outdir)])
    return {"code": code, "outdir": outdir, "fp": fp,
            "evidence": evidence, "force": force}


class C16Tests(unittest.TestCase):
    def test_seven_points_move_only_h19(self):
        with tempfile.TemporaryDirectory() as d:
            result = prepare(Path(d))
            manifest = json.loads((result["outdir"] /
                                   "c16_scan_manifest.json").read_text(
                                       encoding="utf-8"))
        self.assertEqual(result["code"], 0)
        self.assertEqual(manifest["n_points"], 7)
        self.assertEqual([r["requested_deviation_deg"] for r in manifest["rows"]],
                         [-15, -10, -5, 0, 5, 10, 15])
        for row in manifest["rows"]:
            self.assertEqual(row["moving_atoms"], "46")
            self.assertEqual(row["changed_atoms"], "46")
            self.assertLess(row["max_bond_length_delta_printed_A"], 5e-6)
            self.assertLess(row["xyz_input_max_coord_delta_A"], 1e-9)
            self.assertEqual(row["quartet"], "24/26/25/46")

    def test_no_energy_is_invented(self):
        with tempfile.TemporaryDirectory() as d:
            result = prepare(Path(d))
            manifest = json.loads((result["outdir"] /
                                   "c16_scan_manifest.json").read_text(
                                       encoding="utf-8"))
            text = (result["outdir"] / "c16_scan_manifest.csv").read_text(
                encoding="utf-8-sig")
        self.assertNotIn("QM_energy", text)
        self.assertNotIn("MM_energy", text)
        self.assertIn("only geometry inputs", manifest["note"])

    def test_unconverged_geometry_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                prepare(Path(d), criteria_ok=False)

    def test_nonbonded_clashes_are_held(self):
        with tempfile.TemporaryDirectory() as d:
            result = prepare(Path(d))
            manifest = json.loads((result["outdir"] /
                                   "c16_scan_manifest.json").read_text(
                                       encoding="utf-8"))
        for row in manifest["rows"]:
            if row["clash"]:
                self.assertTrue(row["status"].startswith("HOLD"))


if __name__ == "__main__":
    unittest.main()
