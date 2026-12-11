"""Phase 25 geometry evidence tests: last frame, single frame, independent proof."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase25_fixtures as fx
import phase25_upa_geometry as geo


class ExtractionTests(unittest.TestCase):
    def test_final_frame_is_the_last_not_the_first(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d), frames=4, shift_last=0.05)
            out = Path(d) / "final_converged.xyz"
            info = geo.extract_final_frame(scene["trajectory"], out)
            last = p24fx.atoms46(delta=0.001 * 4, shift_last=0.05)
            first = p24fx.atoms46()
            self.assertLessEqual(info["max_coord_delta_A"], 1e-8)
            self.assertEqual(info["final_xyz"]["n_frames"], 1)
            self.assertNotEqual(last[-1][1], first[-1][1])

    def test_single_frame_trajectory_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "single.xyz"
            p24fx.write_trajectory(path, [p24fx.atoms46()])
            with self.assertRaises(geo.GeometryError):
                geo.extract_final_frame(path, Path(d) / "out.xyz")

    def test_wrong_atom_count_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "six.xyz"
            p24fx.write_trajectory(path, [list(p24fx.WATER_DIMER)] * 2)
            with self.assertRaises(geo.GeometryError):
                geo.extract_final_frame(path, Path(d) / "out.xyz")


class EvidenceTests(unittest.TestCase):
    def test_evidence_validates_and_keeps_shas_apart(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d))
            fp_path = fx.write_json(Path(d) / "fp.json", fx.fingerprint())
            out = Path(d) / "final_converged.xyz"
            geo.extract_final_frame(scene["trajectory"], out)
            evidence = Path(d) / "geometry_evidence.json"
            ev = geo.build_evidence(scene["input"], out,
                                    evidence_out=evidence,
                                    fingerprint_path=fp_path,
                                    expected_cutoff=300.0)
            verdict = geo.validate_evidence(evidence, fingerprint_path=fp_path,
                                             expected_cutoff=300.0)
            traj_sha = p24fx.geo.sha(scene["trajectory"])
            final_sha = p24fx.geo.sha(out)
            self.assertTrue(verdict["ok"], verdict["reasons"])
            self.assertTrue(verdict["converged"])
            self.assertNotEqual(traj_sha, final_sha)
            self.assertEqual(ev["final_xyz"]["n_frames"], 1)

    def test_tampered_final_xyz_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d))
            fp_path = fx.write_json(Path(d) / "fp.json", fx.fingerprint())
            out = Path(d) / "final_converged.xyz"
            geo.extract_final_frame(scene["trajectory"], out)
            evidence = Path(d) / "geometry_evidence.json"
            geo.build_evidence(scene["input"], out, evidence_out=evidence,
                               fingerprint_path=fp_path)
            text = out.read_text(encoding="utf-8").splitlines()
            parts = text[2].split()
            parts[1] = f"{float(parts[1]) + 0.1:.10f}"
            text[2] = " ".join(parts)
            out.write_text("\n".join(text) + "\n", encoding="utf-8")
            verdict = geo.validate_evidence(evidence, fingerprint_path=fp_path)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("FINAL_XYZ_SHA_MISMATCH" in r for r in verdict["reasons"]))

    def test_unconverged_geometry_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d), criteria_ok=False)
            fp_path = fx.write_json(Path(d) / "fp.json", fx.fingerprint())
            out = Path(d) / "final_converged.xyz"
            geo.extract_final_frame(scene["trajectory"], out)
            evidence = Path(d) / "geometry_evidence.json"
            geo.build_evidence(scene["input"], out, evidence_out=evidence,
                               fingerprint_path=fp_path)
            verdict = geo.validate_evidence(evidence, fingerprint_path=fp_path)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("CRITERION_OVER_LIMIT" in r for r in verdict["reasons"]))

    def test_frequency_is_never_verified(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d))
            fp_path = fx.write_json(Path(d) / "fp.json", fx.fingerprint())
            out = Path(d) / "final_converged.xyz"
            geo.extract_final_frame(scene["trajectory"], out)
            evidence = Path(d) / "geometry_evidence.json"
            geo.build_evidence(scene["input"], out, evidence_out=evidence,
                               fingerprint_path=fp_path)
            verdict = geo.validate_evidence(evidence, fingerprint_path=fp_path)
        self.assertFalse(verdict["frequency_verified"])
        self.assertEqual(verdict["frequency_status"],
                         "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED")

    def test_missing_evidence_is_rejected(self):
        verdict = geo.validate_evidence(Path("does-not-exist.json"))
        self.assertFalse(verdict["ok"])
        self.assertIn("EVIDENCE_FILE_MISSING", verdict["reasons"])


if __name__ == "__main__":
    unittest.main()
