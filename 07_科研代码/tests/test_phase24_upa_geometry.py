"""Phase 24 geometry-evidence tests.

The central regression: a multi-frame trajectory must never be usable as the
final XYZ, and the last frame (not the first) is the geometry.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as fx
import phase24_upa_geometry as geo


class TrajectoryParsingTests(unittest.TestCase):
    def test_multiframe_parse_counts_frames_and_index(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d) / "geo", frames=4)
            traj = geo.read_trajectory(scene["trajectory"])
        self.assertEqual(traj["problems"], [])
        self.assertEqual(traj["n_frames"], 4)
        self.assertEqual(traj["last_frame_index"], 3)
        self.assertEqual(traj["n_atoms"], 46)

    def test_first_and_last_frame_differ(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d) / "geo", frames=3)
            traj = geo.read_trajectory(scene["trajectory"])
        first = traj["frames"][0]["atoms"]
        last = traj["frames"][-1]["atoms"]
        self.assertNotEqual(first, last)
        self.assertGreater(geo.max_coord_delta(first, last), 1e-3)

    def test_truncated_trajectory_is_detected(self):
        path = Path(tempfile.mkdtemp()) / "trunc.xyz"
        atoms = fx.atoms46()
        lines = [str(len(atoms)), fx.SYNTHETIC, str(len(atoms)), fx.SYNTHETIC]
        lines += [f"{el} {x:.6f} {y:.6f} {z:.6f}" for el, x, y, z in atoms[:10]]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        traj = geo.read_trajectory(path)
        self.assertTrue(traj["truncated"])
        self.assertTrue(any("TRUNCATED" in p for p in traj["problems"]))

    def test_element_order_change_between_frames_is_detected(self):
        path = Path(tempfile.mkdtemp()) / "swap.xyz"
        last = len(fx.atoms46()) - 1
        fx.write_trajectory(path, [fx.atoms46(), fx.atoms46(swap=(0, last))])
        traj = geo.read_trajectory(path)
        self.assertTrue(any("ELEMENT_ORDER_CHANGED" in p for p in traj["problems"]))

    def test_atom_count_change_between_frames_is_detected(self):
        path = Path(tempfile.mkdtemp()) / "count.xyz"
        fx.write_trajectory(path, [fx.atoms46(), fx.atoms46()[:-1]])
        traj = geo.read_trajectory(path)
        self.assertTrue(any("ATOM_COUNT_CHANGED" in p for p in traj["problems"]))

    def test_non_finite_coordinate_is_detected(self):
        path = Path(tempfile.mkdtemp()) / "nan.xyz"
        atoms = fx.atoms46()
        lines = [str(len(atoms)), fx.SYNTHETIC]
        for idx, (el, x, y, z) in enumerate(atoms):
            x = "nan" if idx == 3 else f"{x:.6f}"
            lines.append(f"{el} {x} {y:.6f} {z:.6f}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        traj = geo.read_trajectory(path)
        self.assertTrue(any("NON_FINITE" in p for p in traj["problems"]))

    def test_single_frame_reader_rejects_multiframe(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d) / "geo", frames=3)
            single = geo.read_single_frame(scene["trajectory"])
        self.assertIn("FINAL_XYZ_HAS_3_FRAMES", single["problems"])


class FinalXyzSeparationTests(unittest.TestCase):
    def test_extract_matches_last_frame_not_first(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d) / "geo", frames=3)
            info = geo.extract_final_xyz(scene["trajectory"],
                                         Path(d) / "final.xyz")
            traj = geo.read_trajectory(scene["trajectory"])
            single = geo.read_single_frame(Path(d) / "final.xyz")
        self.assertEqual(single["n_frames"], 1)
        self.assertLessEqual(info["max_coord_delta_A"], geo.FINAL_XYZ_TOLERANCE_A)
        self.assertLessEqual(geo.max_coord_delta(traj["frames"][-1]["atoms"],
                                                 single["atoms"]),
                             geo.FINAL_XYZ_TOLERANCE_A)
        self.assertGreater(geo.max_coord_delta(traj["frames"][0]["atoms"],
                                               single["atoms"]), 1e-3)

    def test_extract_refuses_a_broken_trajectory(self):
        path = Path(tempfile.mkdtemp()) / "bad.xyz"
        path.write_text("46\nSYNTHETIC_TEST_ONLY\nH 0 0 0\n", encoding="utf-8")
        with self.assertRaises(geo.GeometryError):
            geo.extract_final_xyz(path, Path(tempfile.mkdtemp()) / "final.xyz")


class EvidenceValidationTests(unittest.TestCase):
    def test_valid_evidence_passes(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo")
            verdict = geo.validate_evidence(scene["evidence"], expected_cutoff=300.0)
        self.assertTrue(verdict["ok"], verdict["reasons"])
        self.assertEqual(verdict["evidence"]["final_xyz"]["n_frames"], 1)
        self.assertEqual(verdict["evidence"]["trajectory"]["n_frames"], 3)

    def test_status_is_frequency_unverified(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo")
        self.assertEqual(scene["evidence_data"]["status"],
                         "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED")
        self.assertFalse(scene["evidence_data"]["frequency"]["frequency_verified"])

    def test_evidence_becomes_pending_when_not_converged(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d) / "geo", hit_max=True,
                                         converged=False)
            ev = geo.build_evidence(scene["input"], scene["final_xyz"])
        self.assertEqual(ev["status"], "GEO_OPT_PENDING")
        self.assertIn("GEO_OPT_NOT_COMPLETED", ev["problems"])

    def test_first_frame_cannot_be_the_final_xyz(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d) / "geo", frames=3)
            first = Path(d) / "first.xyz"
            traj = geo.read_trajectory(scene["trajectory"])
            geo.write_single_frame(first, traj["frames"][0]["atoms"], fx.SYNTHETIC)
            ev = geo.build_evidence(scene["input"], first)
            verdict = geo.validate_evidence_dict(ev)
        self.assertTrue(any(r.startswith("FINAL_XYZ_NOT_LAST_FRAME") for r in verdict))

    def test_restart_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo")
            fx.write_restart(scene["restart"],
                             fx.atoms46(delta=0.5))
            verdict = geo.validate_evidence(scene["evidence"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("RESTART_COORD_DELTA" in r for r in verdict["reasons"]))

    def test_final_xyz_sha_tamper_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo")
            data = json.loads(scene["evidence"].read_text(encoding="utf-8"))
            data["final_xyz"]["sha256"] = "0" * 64
            scene["evidence"].write_text(json.dumps(data), encoding="utf-8")
            verdict = geo.validate_evidence(scene["evidence"])
        self.assertFalse(verdict["ok"])
        self.assertIn("FINAL_XYZ_SHA_MISMATCH", verdict["reasons"])

    def test_missing_cutoff_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo")
            data = json.loads(scene["evidence"].read_text(encoding="utf-8"))
            data["method"]["cutoff_Ry"] = None
            scene["evidence"].write_text(json.dumps(data), encoding="utf-8")
            verdict = geo.validate_evidence(scene["evidence"])
        self.assertFalse(verdict["ok"])
        self.assertIn("GEOMETRY_CUTOFF_MISSING", verdict["reasons"])

    def test_cutoff_must_match_the_force_qc(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo", cutoff=350.0)
            verdict = geo.validate_evidence(scene["evidence"], expected_cutoff=300.0)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("GEOMETRY_CUTOFF" in r for r in verdict["reasons"]))

    def test_element_order_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            last = len(fx.atoms46()) - 1
            scene = fx.geometry_scenario(Path(d) / "geo", frames=1, swap=(0, last))
            ev = geo.build_evidence(scene["input"], scene["final_xyz"])
            verdict = geo.validate_evidence_dict(ev)
        self.assertIn("ELEMENT_ORDER_DIFFERS_FROM_REFERENCE", verdict)

    def test_missing_referenced_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo")
            scene["wfn"].unlink()
            verdict = geo.validate_evidence(scene["evidence"])
        self.assertFalse(verdict["ok"])
        self.assertIn("WFN_MISSING", verdict["reasons"])

    def test_trajectory_frame_count_tamper_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.evidence_scenario(Path(d) / "geo")
            data = json.loads(scene["evidence"].read_text(encoding="utf-8"))
            data["trajectory"]["n_frames"] = 1
            data["trajectory"]["last_frame_index"] = 0
            scene["evidence"].write_text(json.dumps(data), encoding="utf-8")
            verdict = geo.validate_evidence(scene["evidence"])
        self.assertFalse(verdict["ok"])
        self.assertIn("TRAJECTORY_FRAME_COUNT_MISMATCH", verdict["reasons"])
        self.assertIn("TRAJECTORY_LAST_FRAME_INDEX_MISMATCH", verdict["reasons"])


class CoordinateDigestTests(unittest.TestCase):
    def test_digest_distinguishes_first_and_last(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.geometry_scenario(Path(d) / "geo", frames=3)
            traj = geo.read_trajectory(scene["trajectory"])
        self.assertNotEqual(geo.coord_digest(traj["frames"][0]["atoms"]),
                            geo.coord_digest(traj["frames"][-1]["atoms"]))

    def test_digest_is_stable_under_round_trip(self):
        atoms = fx.atoms46()
        self.assertEqual(geo.coord_digest(atoms), geo.coord_digest(list(atoms)))


if __name__ == "__main__":
    unittest.main()
