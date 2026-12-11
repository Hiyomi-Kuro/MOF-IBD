"""Phase 24 C16 builder tests: single-frame geometry, H19-only, bonds intact."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

import phase24_build_c16_inputs as builder
import phase24_fixtures as fx
import phase24_upa_geometry as geo


def _setup(directory: Path, *, cutoff: float = 300.0, geometry=None,
           evidence_cutoff: float | None = 300.0):
    force = fx.force_scenario(directory / "force", cand_cutoff=cutoff)
    scene = fx.geometry_scenario(directory / "geo", cutoff=cutoff, frames=3)
    ev_path = directory / "geometry_evidence.json"
    if geometry is not None:
        geo.write_single_frame(scene["final_xyz"], geometry,
                               f"{fx.SYNTHETIC} custom geometry")
    ev = geo.build_evidence(scene["input"], scene["final_xyz"])
    if evidence_cutoff is None:
        ev["method"]["cutoff_Ry"] = None
    else:
        ev["method"]["cutoff_Ry"] = evidence_cutoff
    ev_path.write_text(json.dumps(ev, indent=2) + "\n", encoding="utf-8")
    return force, scene, ev_path


def _run(directory: Path, force, scene, ev_path, *, extended=False, cutoff=300.0):
    return builder.main([
        "--geometry", str(scene["final_xyz"]),
        "--geometry-evidence", str(ev_path),
        "--cutoff", str(cutoff),
        "--force-qc", str(force["qc"]),
        "--outdir", str(directory / "c16"),
    ] + (["--extended"] if extended else []))


class BuildTests(unittest.TestCase):
    def test_seven_point_scan_is_built(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory)
            code = _run(directory, force, scene, ev_path)
            manifest = json.loads((directory / "c16" / "c16_scan_manifest.json")
                                  .read_text(encoding="utf-8"))
            with (directory / "c16" / "c16_scan_manifest.csv").open(
                    encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
        self.assertEqual(code, 0)
        self.assertEqual(manifest["n_points"], 7)
        self.assertEqual(manifest["status"], "INPUTS_READY_WAITING_FOR_HPC")
        self.assertEqual(len(rows), 7)
        self.assertEqual(manifest["moving_atoms"], [46])
        self.assertEqual(manifest["geometry"]["n_frames"], 1)

    def test_extended_scan_has_thirteen_points(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory)
            _run(directory, force, scene, ev_path, extended=True)
            manifest = json.loads((directory / "c16" / "c16_scan_manifest.json")
                                  .read_text(encoding="utf-8"))
        self.assertEqual(manifest["n_points"], 13)

    def test_only_h19_moves_and_bonds_are_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory)
            _run(directory, force, scene, ev_path)
            manifest = json.loads((directory / "c16" / "c16_scan_manifest.json")
                                  .read_text(encoding="utf-8"))
        for point in manifest["points"]:
            self.assertEqual(point["moving_atoms"], "46")
            self.assertEqual(point["changed_atoms"], "46")
            self.assertLessEqual(point["max_bond_length_delta_A"], 5e-6)
            self.assertLessEqual(point["max_bond_length_delta_printed_A"], 5e-6)
            self.assertLessEqual(point["xyz_input_max_coord_delta_A"], 1e-9)
            self.assertEqual(point["quartet"], "24/26/25/46")
            self.assertEqual(point["scan_mode"], "RIGID_FRAGMENT_ROTATION")

    def test_signed_deviation_is_symmetric_about_180(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory)
            _run(directory, force, scene, ev_path)
            manifest = json.loads((directory / "c16" / "c16_scan_manifest.json")
                                  .read_text(encoding="utf-8"))
        by_dev = {p["requested_deviation_deg"]: p for p in manifest["points"]}
        self.assertAlmostEqual(by_dev[+5]["signed_deviation_deg"], 5.0, places=3)
        self.assertAlmostEqual(by_dev[-5]["signed_deviation_deg"], -5.0, places=3)
        self.assertAlmostEqual(by_dev[0]["signed_deviation_deg"], 0.0, places=3)


class RejectionTests(unittest.TestCase):
    def test_multiframe_trajectory_cannot_be_the_geometry(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory)
            traj = scene["trajectory"]
            with self.assertRaises(SystemExit) as ctx:
                builder.main(["--geometry", str(traj),
                              "--geometry-evidence", str(ev_path),
                              "--cutoff", "300",
                              "--force-qc", str(force["qc"]),
                              "--outdir", str(directory / "c16")])
        self.assertIn("FINAL_XYZ_HAS_3_FRAMES", str(ctx.exception))

    def test_sha_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory)
            data = json.loads(ev_path.read_text(encoding="utf-8"))
            data["final_xyz"]["sha256"] = "0" * 64
            ev_path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                _run(directory, force, scene, ev_path)
        self.assertIn("FINAL_XYZ_SHA_MISMATCH", str(ctx.exception))

    def test_coordinates_must_equal_the_trajectory_last_frame(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(
                directory, geometry=fx.atoms46(delta=0.5))
            with self.assertRaises(SystemExit) as ctx:
                _run(directory, force, scene, ev_path)
        self.assertIn("last_frame", str(ctx.exception).lower())

    def test_atom_count_must_be_46(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory,
                                           geometry=fx.atoms46()[:-1])
            with self.assertRaises(SystemExit) as ctx:
                _run(directory, force, scene, ev_path)
        message = str(ctx.exception)
        self.assertTrue("ATOM_COUNT=45" in message or "TRUNCATED" in message,
                        message)

    def test_element_order_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            last = len(fx.atoms46()) - 1
            force, scene, ev_path = _setup(directory,
                                           geometry=fx.atoms46(swap=(0, last)))
            with self.assertRaises(SystemExit) as ctx:
                _run(directory, force, scene, ev_path)
        self.assertIn("ELEMENT_ORDER", str(ctx.exception))

    def test_missing_cutoff_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory, evidence_cutoff=None)
            with self.assertRaises(SystemExit) as ctx:
                _run(directory, force, scene, ev_path)
        self.assertIn("GEOMETRY_CUTOFF_MISSING", str(ctx.exception))

    def test_cutoff_must_match_the_force_qc(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory, cutoff=300.0,
                                           evidence_cutoff=350.0)
            with self.assertRaises(SystemExit) as ctx:
                _run(directory, force, scene, ev_path, cutoff=300.0)
        self.assertTrue("GEOMETRY_CUTOFF" in str(ctx.exception)
                        or "rejected" in str(ctx.exception))

    def test_unvalidated_force_qc_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            force, scene, ev_path = _setup(directory, cutoff=300.0)
            failing = fx.force_scenario(directory / "failing",
                                        cand_cutoff=300.0, forces_scale=1.5)
            with self.assertRaises(SystemExit):
                _run(directory, failing, scene, ev_path)


if __name__ == "__main__":
    unittest.main()
