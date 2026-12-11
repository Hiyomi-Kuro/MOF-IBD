#!/usr/bin/env python
"""Phase 23 C16 input tests: converged-geometry evidence is mandatory."""
from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase22_topology as topo  # noqa: E402
import phase23_build_c16_inputs as c16  # noqa: E402
import phase23_force_compare as fc  # noqa: E402

GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"


def copy_geometry(path: Path) -> list:
    _, atoms = topo.read_xyz(GEOM)
    c16.write_xyz(path, atoms, "SYNTHETIC_TEST_ONLY converged geometry")
    return atoms


def opt_block(step, energy, max_dr, rms_dr, max_f, rms_f):
    return "\n".join([
        f" OPT| Step number                                                              {step}",
        f" OPT| Total energy [hartree]                                     {energy:.10f}",
        " OPT| Used time [s]                                                      10.000",
        f" OPT| Maximum step size                                              {max_dr:.10f}",
        " OPT| Convergence limit for maximum step size                       0.0030000000",
        " OPT| Maximum step size is converged                                          YES",
        f" OPT| RMS step size                                                  {rms_dr:.10f}",
        " OPT| Convergence limit for RMS step size                           0.0015000000",
        " OPT| RMS step size is converged                                              YES",
        f" OPT| Maximum gradient                                               {max_f:.10f}",
        " OPT| Convergence limit for maximum gradient                        0.0004500000",
        " OPT| Maximum gradient is converged                                           YES",
        f" OPT| RMS gradient                                                   {rms_f:.10f}",
        " OPT| Convergence limit for RMS gradient                            0.0003000000",
        " OPT| RMS gradient is converged                                               YES",
    ]) + "\n"


def write_converged_run(tmp: Path, *, completed=True):
    inp = tmp / "geo_opt" / "upa_prod.inp"
    inp.parent.mkdir(parents=True, exist_ok=True)
    inp.write_text("# SYNTHETIC_TEST_ONLY\n&GLOBAL\n  PROJECT upa_prod\n"
                   "  RUN_TYPE GEO_OPT\n&END GLOBAL\n", encoding="utf-8")
    out = inp.with_suffix(".out")
    lines = ["# SYNTHETIC_TEST_ONLY", " GLOBAL| Run type                                                          GEO_OPT",
             "  *** SCF run converged in 5 steps ***"]
    lines.append(" OPTIMIZATION STEP:      0")
    lines.append(opt_block(0, -255.64, 0.002, 0.001, 0.0004, 0.0002))
    if completed:
        lines.append(" GEOMETRY OPTIMIZATION COMPLETED")
    else:
        lines.append(" MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED")
    lines.append("  **** **** ******  **  PROGRAM ENDED AT                 2026-12-10")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    inp.with_suffix(".exit_code").write_text("0", encoding="utf-8")
    geometry = tmp / "final.xyz"
    atoms = copy_geometry(geometry)
    pos = Path(str(inp.with_suffix("")) + "-pos-1.xyz")
    pos.write_text(geometry.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    restart = Path(str(inp.with_suffix("")) + "-1.restart")
    coord = "\n".join(f"    {el:<2} {x:.6f} {y:.6f} {z:.6f}" for el, x, y, z in atoms)
    restart.write_text(f"&CP2K\n  &FORCED\n      &COORD\n{coord}\n      &END COORD\n"
                       "  &END FORCED\n&END CP2K\n", encoding="utf-8")
    evidence = {
        "kind": "geometry_evidence", "phase": 23,
        "status": "GEO_OPT_CONVERGED" if completed else "GEO_OPT_NOT_CONVERGED",
        "input": c16.rel(inp), "input_sha256": c16.sha(inp),
        "output": c16.rel(out), "output_sha256": c16.sha(out),
        "exit_code": 0, "program_ended": True, "scf_converged": True,
        "geo_opt_completed": completed, "criteria_pass": True,
        "criteria_flags_pass": True, "n_atoms": 46,
        "final_xyz": c16.rel(geometry), "final_xyz_sha256": c16.sha(geometry),
        "last_frame_sha256": c16.sha(pos), "cutoff_Ry": 300.0,
    }
    ev_path = tmp / "evidence.json"
    ev_path.write_text(json.dumps(evidence), encoding="utf-8")
    return geometry, ev_path


def force_qc(tmp: Path, *, cutoff=300.0, status="PASS") -> Path:
    path = tmp / "force_qc.json"
    path.write_text(json.dumps({
        "kind": "cutoff_force_qc", "phase": 23, "status": status,
        "reasons": [] if status == "PASS" else ["FROZEN_CRITERIA_NOT_MET"],
        "criteria_sha256": fc.EXPECTED_CRITERIA_SHA,
        "reference_cutoff_Ry": 250.0, "candidate_cutoff_Ry": cutoff,
        "candidate_input_sha256": "e" * 64, "candidate_output_sha256": "f" * 64,
        "geometry_identical": True, "same_method_except_cutoff": True, "n_atoms": 46,
    }), encoding="utf-8")
    return path


def run(tmp: Path, geometry, evidence, *, cutoff=300.0, extended=False, qc=None):
    return c16.main([
        "--geometry", str(geometry), "--geometry-evidence", str(evidence),
        "--cutoff", str(cutoff), "--force-qc", str(qc or force_qc(tmp)),
        "--outdir", str(tmp / "scan"),
    ] + (["--extended"] if extended else []))


class TestEvidenceGate(unittest.TestCase):
    def test_requires_converged_status(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp, completed=False)
            data = json.loads(ev.read_text(encoding="utf-8"))
            data["status"] = "GEO_OPT_NOT_CONVERGED"
            ev.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit):
                run(tmp, geometry, ev)

    def test_geometry_sha_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            atoms = copy_geometry(tmp / "other.xyz")
            el, x, y, z = atoms[0]
            atoms[0] = (el, x + 0.01, y, z)
            c16.write_xyz(tmp / "other.xyz", atoms, "SYNTHETIC_TEST_ONLY different")
            with self.assertRaises(SystemExit):
                run(tmp, tmp / "other.xyz", ev)

    def test_failed_force_qc_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            with self.assertRaises(SystemExit):
                run(tmp, geometry, ev, qc=force_qc(tmp, status="FAIL"))

    def test_wrong_cutoff_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            with self.assertRaises(SystemExit):
                run(tmp, geometry, ev, cutoff=275.0)


class TestScan(unittest.TestCase):
    def test_primary_points(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            rc = run(tmp, geometry, ev)
            self.assertEqual(rc, 0)
            manifest = json.loads((tmp / "scan" / "c16_scan_manifest.json")
                                  .read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["points"]), 7)
            self.assertEqual(manifest["status"], "INPUTS_READY_WAITING_FOR_HPC")
            self.assertEqual(manifest["topology"]["quartet"], [24, 26, 25, 46])
            for point in manifest["points"]:
                self.assertEqual(point["quartet"], "24/26/25/46")
                self.assertEqual(point["moving_atoms"], "46")
                self.assertLess(point["max_bond_length_delta_A"], 1e-9)
                self.assertLess(point["max_bond_length_delta_printed_A"], 5e-6)
                self.assertLess(point["xyz_input_max_coord_delta_A"], 1e-9)
                self.assertIsNotNone(point["min_nonbonded_A"])

    def test_extended_points(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            run(tmp, geometry, ev, extended=True)
            manifest = json.loads((tmp / "scan" / "c16_scan_manifest.json")
                                  .read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["points"]), 13)
            self.assertEqual(manifest["points"][0]["requested_deviation_deg"], -30)
            self.assertEqual(manifest["points"][-1]["requested_deviation_deg"], 30)

    def test_xyz_and_cp2k_coordinates_identical(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            run(tmp, geometry, ev)
            inp = tmp / "scan" / "c16_devp00.inp"
            coords = c16.parse_input_coords(inp)
            atoms = c16.read_xyz_full(tmp / "scan" / "c16_devp00.xyz")
            worst = max(abs(a - b) for pa, pb in zip(coords, atoms)
                        for a, b in zip(pa[1:], pb[1:]))
            self.assertLess(worst, 1e-9)

    def test_only_h19_moves(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            run(tmp, geometry, ev)
            base = c16.read_xyz_full(tmp / "scan" / "c16_devp00.xyz")
            moved = c16.read_xyz_full(tmp / "scan" / "c16_devm05.xyz")
            changed = [i for i in range(46)
                       if any(abs(a - b) > 1e-6 for a, b in zip(base[i][1:], moved[i][1:]))]
            self.assertEqual(changed, [45])

    def test_ring_bonds_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            run(tmp, geometry, ev)
            _, bonds = topo.parse_mol2_graph(
                ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2")
            base = c16.read_xyz_full(geometry)
            moved = c16.read_xyz_full(tmp / "scan" / "c16_devp15.xyz")
            worst = max(abs(math.dist(base[a - 1][1:], base[b - 1][1:])
                            - math.dist(moved[a - 1][1:], moved[b - 1][1:]))
                        for a, b in bonds)
            # 1e-6 is the fixed print precision of the CP2K &COORD block.
            self.assertLess(worst, 5e-6)

    def test_default_outdir_is_phase23(self):
        self.assertIn("Phase23_improper_QM", str(c16.OUTDIR))
        self.assertNotIn("Phase22", str(c16.OUTDIR))

    def test_geometry_status_flag_does_not_exist(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            geometry, ev = write_converged_run(tmp)
            with self.assertRaises(SystemExit):
                c16.main(["--geometry", str(geometry), "--geometry-evidence", str(ev),
                          "--cutoff", "300", "--geometry-status", "CONVERGED"])


if __name__ == "__main__":
    unittest.main()
