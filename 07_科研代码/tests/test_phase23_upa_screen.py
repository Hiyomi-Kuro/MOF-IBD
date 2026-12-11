#!/usr/bin/env python
"""Phase 23 optimizer-screen analyzer tests (SYNTHETIC_TEST_ONLY fixtures)."""
from __future__ import annotations

import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase22_topology as topo  # noqa: E402
import phase23_upa_screen_analyze as analyze  # noqa: E402

GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"
MOL2 = ROOT / "03_UPA分子研究/Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2"


def opt_block(step, energy, max_dr, rms_dr, max_f, rms_f, flag=True):
    lines = [
        " OPT| **************************************************************************",
        f" OPT| Step number                                                              {step}",
        " OPT| Optimization method                                                   BFGS",
        f" OPT| Total energy [hartree]                                     {energy:.10f}",
        " OPT| Used time [s]                                                      10.000",
        " OPT| **************************************************************************",
        f" OPT| Maximum step size                                              {max_dr:.10f}",
        " OPT| Convergence limit for maximum step size                       0.0030000000",
        f" OPT| Maximum step size is converged                                          {'YES' if flag else 'NO'}",
        f" OPT| RMS step size                                                  {rms_dr:.10f}",
        " OPT| Convergence limit for RMS step size                           0.0015000000",
        f" OPT| RMS step size is converged                                              {'YES' if flag else 'NO'}",
        f" OPT| Maximum gradient                                               {max_f:.10f}",
        " OPT| Convergence limit for maximum gradient                        0.0004500000",
        f" OPT| Maximum gradient is converged                                           {'YES' if flag else 'NO'}",
        f" OPT| RMS gradient                                                   {rms_f:.10f}",
        " OPT| Convergence limit for RMS gradient                            0.0003000000",
        f" OPT| RMS gradient is converged                                               {'YES' if flag else 'NO'}",
    ]
    return "\n".join(lines) + "\n"


def write_output(path: Path, forces, *, scf_ok=True, completed=True, hit_max=False,
                 energies=None):
    energies = energies or [-100.0 - 0.01 * i for i in range(len(forces))]
    lines = ["# SYNTHETIC_TEST_ONLY - not a calculation",
             " GLOBAL| Run type                                                          GEO_OPT"]
    if scf_ok:
        lines.append("  *** SCF run converged in    5 steps ***")
    else:
        lines.append("  *** SCF run NOT converged ***")
    for step, (max_f, rms_f, max_dr, rms_dr) in enumerate(forces):
        lines.append(f" OPTIMIZATION STEP:      {step}")
        flag = step == len(forces) - 1 and completed
        lines.append(opt_block(step, energies[step], max_dr, rms_dr, max_f, rms_f,
                               flag=flag))
    if completed:
        lines.append(" GEOMETRY OPTIMIZATION COMPLETED")
    if hit_max:
        lines.append(" MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED")
    lines.append("  **** **** ******  **  PROGRAM ENDED AT                 2026-12-10")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_trajectory(path: Path, atoms, frames=3, distort=None):
    parts = []
    for f in range(frames):
        pts = [(el, x, y, z) for el, x, y, z in atoms]
        if distort is not None and f == frames - 1:
            i, j, delta = distort
            el, x, y, z = pts[j]
            pts[j] = (el, x + delta, y, z)
        parts.append(str(len(pts)))
        parts.append(f"i = {f}")
        parts += [f"{el:<2} {x:.6f} {y:.6f} {z:.6f}" for el, x, y, z in pts]
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_restart(path: Path, atoms):
    coord = "\n".join(f"    {el:<2} {x:.6f} {y:.6f} {z:.6f}" for el, x, y, z in atoms)
    path.write_text(f"&CP2K\n  &FORCE_EVAL\n    &SUBSYS\n      &COORD\n{coord}\n"
                    "      &END COORD\n    &END SUBSYS\n  &END FORCE_EVAL\n&END CP2K\n",
                    encoding="utf-8")


def make_candidate(tmp: Path, label, *, forces, wfn=True, scf_ok=True,
                   output_sha_ok=True, distort=None, completed=True,
                   hit_max=False):
    job = f"upa_neutral_c1_screen_{label}"
    d = tmp / job
    d.mkdir(parents=True, exist_ok=True)
    inp = d / f"{job}.inp"
    inp.write_text(f"# SYNTHETIC_TEST_ONLY\n&GLOBAL\n  PROJECT {job}\n"
                   f"  RUN_TYPE GEO_OPT\n&END GLOBAL\n", encoding="utf-8")
    out = d / f"{job}.out"
    write_output(out, forces, scf_ok=scf_ok, completed=completed, hit_max=hit_max)
    (d / f"{job}.exit_code").write_text("0", encoding="utf-8")
    _, atoms = topo.read_xyz(GEOM)
    write_trajectory(d / f"{job}-pos-1.xyz", atoms, frames=len(forces) + 1,
                     distort=distort)
    write_restart(d / f"{job}-1.restart", atoms)
    if wfn:
        (d / f"{job}-RESTART.wfn").write_bytes(b"SYNTHETIC_WFN" * 100)
    resources = [
        f"input_sha256={analyze.sha(inp)}",
        f"output_sha256={analyze.sha(out) if output_sha_ok else '0' * 64}",
        "wall_seconds=100", "peak_rss_mb=RSS_UNAVAILABLE",
        "peak_rss_source=RSS_UNAVAILABLE", "exit_code=0",
        "scf_converged_blocks=3", "scf_not_converged_blocks=0",
    ]
    (d / f"{job}.resources").write_text("\n".join(resources) + "\n", encoding="utf-8")
    return {
        "job_id": job, "label": label, "optimizer": "BFGS",
        "trust_radius_A": "", "max_iter": 20, "cutoff_Ry": 300,
        "rel_cutoff_Ry": 80, "box_A": 30, "charge": 0, "multiplicity": 1,
        "n_atoms": 46, "geometry": str(GEOM), "geometry_sha256": analyze.sha(GEOM),
        "input": (d / f"{job}.inp").relative_to(tmp).as_posix(),
        "input_sha256": analyze.sha(inp), "write_wfn": True, "scf_guess": "ATOMIC",
        "status": "WAIT_SCREEN_RUN",
    }


def write_plan(tmp: Path, rows: list) -> Path:
    path = tmp / "screening_plan.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


GOOD = [(0.008, 0.0015, 0.04, 0.010),
        (0.004, 0.0008, 0.02, 0.005),
        (0.0004, 0.0002, 0.002, 0.001)]
FLAT = [(0.008, 0.0015, 0.04, 0.010)] * 3


class TestAnalysis(unittest.TestCase):
    def test_valid_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            plan = write_plan(tmp, [make_candidate(tmp, "A", forces=GOOD)])
            report = analyze.analyze_plan(plan, root=tmp)
            cand = report["candidates"][0]
            self.assertTrue(cand["output_valid"], cand["reasons"])
            self.assertTrue(cand["wfn_nonempty"])
            self.assertTrue(cand["restart_nonempty"])
            self.assertTrue(cand["trajectory_complete"])
            self.assertRegex(cand["wfn"]["sha256"], r"^[0-9a-f]{64}$")
            self.assertAlmostEqual(
                cand["metrics"]["max_force_relative_reduction"],
                (0.008 - 0.0004) / 0.008)

    def test_empty_wfn_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            plan = write_plan(tmp, [make_candidate(tmp, "A", forces=GOOD, wfn=False)])
            cand = analyze.analyze_plan(plan, root=tmp)["candidates"][0]
            self.assertFalse(cand["output_valid"])
            self.assertIn("WFN_MISSING_OR_EMPTY", cand["reasons"])

    def test_scf_failure_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            plan = write_plan(tmp, [make_candidate(tmp, "A", forces=GOOD, scf_ok=False)])
            cand = analyze.analyze_plan(plan, root=tmp)["candidates"][0]
            self.assertIn("SCF_FAILURE", cand["reasons"])

    def test_output_sha_mismatch_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            plan = write_plan(tmp, [make_candidate(tmp, "A", forces=GOOD,
                                                  output_sha_ok=False)])
            cand = analyze.analyze_plan(plan, root=tmp)["candidates"][0]
            self.assertIn("OUTPUT_SHA_MISMATCH", cand["reasons"])

    def test_missing_output_waits(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            row = make_candidate(tmp, "A", forces=GOOD)
            (tmp / row["job_id"] / f"{row['job_id']}.out").unlink()
            plan = write_plan(tmp, [row])
            report = analyze.analyze_plan(plan, root=tmp)
            self.assertEqual(report["status"], "WAIT_SCREEN_OUTPUT")
            self.assertIsNone(report["selected"])

    def test_bond_distortion_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _, bonds = topo.parse_mol2_graph(MOL2)
            i, j = sorted(bonds)[0]
            plan = write_plan(tmp, [make_candidate(tmp, "A", forces=GOOD,
                                                  distort=(i - 1, j - 1, 0.5))])
            cand = analyze.analyze_plan(plan, root=tmp)["candidates"][0]
            self.assertFalse(cand["output_valid"])
            self.assertTrue(any("BOND_LENGTH_CHANGED" in r for r in cand["reasons"]))

    def test_ranking_selects_clear_winner(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            rows = [make_candidate(tmp, "A", forces=FLAT),
                    make_candidate(tmp, "B", forces=GOOD)]
            report = analyze.analyze_plan(write_plan(tmp, rows), root=tmp)
            self.assertEqual(report["status"], "SCREEN_COMPLETE")
            self.assertEqual(report["selected"], "B")

    def test_no_winner_when_nothing_improves(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            rows = [make_candidate(tmp, "A", forces=FLAT),
                    make_candidate(tmp, "B", forces=FLAT)]
            report = analyze.analyze_plan(write_plan(tmp, rows), root=tmp)
            self.assertIsNone(report["selected"])
            self.assertTrue(report["no_winner_reason"])

    def test_geo_evidence_needs_convergence(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            row = make_candidate(tmp, "A", forces=GOOD, completed=False, hit_max=True)
            ev = analyze.geo_evidence(analyze.analyze_geo_opt(tmp / row["input"]))
            self.assertEqual(ev["status"], "GEO_OPT_NOT_CONVERGED")
            self.assertIn("GEO_OPT_NOT_COMPLETED", ev["reasons"])
            self.assertFalse(ev["frequency_verified"])

    def test_geo_evidence_converged(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            row = make_candidate(tmp, "A", forces=GOOD)
            ev = analyze.geo_evidence(analyze.analyze_geo_opt(tmp / row["input"]))
            self.assertEqual(ev["status"], "GEO_OPT_CONVERGED", ev["reasons"])
            self.assertEqual(ev["n_atoms"], 46)
            self.assertTrue(ev["criteria_pass"])
            self.assertTrue(ev["criteria_flags_pass"])
            self.assertIn("FREQUENCY_UNVERIFIED", ev["note"])


if __name__ == "__main__":
    unittest.main()
