#!/usr/bin/env python
"""Phase 23 screen-input and staged-continuation tests."""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase22_topology as topo  # noqa: E402
import phase23_build_upa_inputs as build  # noqa: E402
import phase23_force_compare as fc  # noqa: E402
import phase23_hpc_gate as gate  # noqa: E402
import phase23_upa_screen_analyze as analyze  # noqa: E402

GEOM = ROOT / "03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz"


def force_qc(path: Path, cutoff=300.0, status="PASS") -> Path:
    path.write_text(json.dumps({
        "kind": "cutoff_force_qc", "phase": 23, "status": status,
        "reasons": [] if status == "PASS" else ["FROZEN_CRITERIA_NOT_MET"],
        "criteria_sha256": fc.EXPECTED_CRITERIA_SHA,
        "reference_cutoff_Ry": 250.0, "candidate_cutoff_Ry": cutoff,
        "candidate_input_sha256": "e" * 64, "candidate_output_sha256": "f" * 64,
        "geometry_identical": True, "same_method_except_cutoff": True, "n_atoms": 46,
    }), encoding="utf-8")
    return path


def opt_block(step, energy, max_dr, rms_dr, max_f, rms_f, flag=True):
    return "\n".join([
        f" OPT| Step number                                                              {step}",
        f" OPT| Total energy [hartree]                                     {energy:.10f}",
        " OPT| Used time [s]                                                      10.000",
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
    ]) + "\n"


def synth_screen(outdir: Path, label: str, row: dict, *, wfn_bytes=b"WFN" * 100,
                 scf_ok=True, sha_ok=True, steps=3) -> dict:
    inp = outdir / row["input"]
    stem = inp.with_suffix("")
    out = inp.with_suffix(".out")
    lines = ["# SYNTHETIC_TEST_ONLY", " GLOBAL| Run type                                                          GEO_OPT",
             "  *** SCF run converged in 5 steps ***" if scf_ok
             else "  *** SCF run NOT converged ***"]
    forces = [(0.008, 0.0015, 0.04, 0.01), (0.004, 0.0008, 0.02, 0.005),
              (0.0004, 0.0002, 0.002, 0.001)][:steps]
    for i, (f, rf, dr, rdr) in enumerate(forces):
        lines.append(f" OPTIMIZATION STEP:      {i}")
        lines.append(opt_block(i, -100.0 - 0.01 * i, dr, rdr, f, rf,
                               flag=(i == len(forces) - 1)))
    lines.append(" MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED")
    lines.append("  **** **** ******  **  PROGRAM ENDED AT                 2026-12-10")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (inp.with_suffix(".exit_code")).write_text("0", encoding="utf-8")
    _, atoms = topo.read_xyz(GEOM)
    frames = [str(len(atoms)), "i = 0"] + [f"{el:<2} {x:.6f} {y:.6f} {z:.6f}"
                                           for el, x, y, z in atoms]
    for f in range(1, steps + 1):
        frames += [str(len(atoms)), f"i = {f}"] + [f"{el:<2} {x:.6f} {y:.6f} {z:.6f}"
                                                   for el, x, y, z in atoms]
    Path(str(stem) + "-pos-1.xyz").write_text("\n".join(frames) + "\n", encoding="utf-8")
    coord = "\n".join(f"    {el:<2} {x:.6f} {y:.6f} {z:.6f}" for el, x, y, z in atoms)
    Path(str(stem) + "-1.restart").write_text(
        f"&CP2K\n  &FORCE_EVAL\n    &SUBSYS\n      &COORD\n{coord}\n      &END COORD\n"
        "    &END SUBSYS\n  &END FORCE_EVAL\n&END CP2K\n", encoding="utf-8")
    Path(str(stem) + "-RESTART.wfn").write_bytes(wfn_bytes)
    res = [f"input_sha256={analyze.sha(inp)}",
           f"output_sha256={analyze.sha(out) if sha_ok else '0' * 64}",
           "wall_seconds=100", "peak_rss_mb=RSS_UNAVAILABLE",
           "peak_rss_source=RSS_UNAVAILABLE", "exit_code=0"]
    inp.with_suffix(".resources").write_text("\n".join(res) + "\n", encoding="utf-8")
    row = dict(row)
    row["input_sha256"] = analyze.sha(inp)
    row["output_sha256"] = analyze.sha(out)
    return row


class TestScreenInputs(unittest.TestCase):
    def test_requires_force_qc(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            with self.assertRaises(SystemExit):
                build.screen_inputs(300.0, tmp / "missing.json", tmp / "out")

    def test_rejects_failed_qc(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            qc = force_qc(tmp / "qc.json", status="FAIL")
            with self.assertRaises(SystemExit):
                build.screen_inputs(300.0, qc, tmp / "out")

    def test_rejects_cutoff_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            qc = force_qc(tmp / "qc.json", cutoff=350.0)
            with self.assertRaises(SystemExit):
                build.screen_inputs(300.0, qc, tmp / "out")

    def test_builds_four_identical_except_optimizer(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            qc = force_qc(tmp / "qc.json")
            outdir = tmp / "opt"
            build.screen_inputs(300.0, qc, outdir)
            with (outdir / "screening_plan.csv").open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 4)
            audit = json.loads((outdir / "optimizer_screen_audit.json").read_text(encoding="utf-8"))
            self.assertTrue(audit["identical_except_optimizer"])
            texts = [build._normalised_without_optimizer(
                (outdir / Path(r["input"]).name).read_text(encoding="utf-8")) for r in rows]
            self.assertEqual(len(set(texts)), 1)
            for row in rows:
                text = (outdir / Path(row["input"]).name).read_text(encoding="utf-8")
                self.assertIn("CUTOFF 300", text)
                self.assertIn("SCF_GUESS ATOMIC", text)
                self.assertIn("MAX_ITER 20", text)


class TestContinuationInputs(unittest.TestCase):
    def _prepare(self, tmp: Path):
        qc = force_qc(tmp / "qc.json")
        outdir = tmp / "opt"
        build.screen_inputs(300.0, qc, outdir)
        with (outdir / "screening_plan.csv").open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        return outdir, rows

    def test_continuation_properties(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            outdir, rows = self._prepare(tmp)
            row = next(r for r in rows if r["label"] == "B")
            row = synth_screen(outdir, "B", row)
            build.continuation("B", "s1", 50, outdir)
            plan_dir = outdir / "production" / "B_s1"
            plan = json.loads((plan_dir / "continuation_plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["max_iter"], 50)
            self.assertFalse(plan["hessian_reused"])
            self.assertEqual(plan["wfn_copy_to"], f"{plan['project']}-RESTART.wfn")
            text = (ROOT / plan["input"]).read_text(encoding="utf-8")
            self.assertIn("SCF_GUESS RESTART", text)
            self.assertIn("MAX_ITER 50", text)
            self.assertIn(f"PROJECT {plan['project']}", text)
            self.assertIn("TRUST_RADIUS 0.1", text)

    def test_continuation_rejects_missing_wfn(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            outdir, rows = self._prepare(tmp)
            row = next(r for r in rows if r["label"] == "A")
            row = synth_screen(outdir, "A", row, wfn_bytes=b"")
            with self.assertRaises(SystemExit):
                build.continuation("A", "s1", 50, outdir)

    def test_continuation_rejects_scf_failure(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            outdir, rows = self._prepare(tmp)
            row = next(r for r in rows if r["label"] == "A")
            row = synth_screen(outdir, "A", row, scf_ok=False)
            with self.assertRaises(SystemExit):
                build.continuation("A", "s1", 50, outdir)

    def test_continuation_rejects_output_sha_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            outdir, rows = self._prepare(tmp)
            row = next(r for r in rows if r["label"] == "A")
            row = synth_screen(outdir, "A", row, sha_ok=False)
            with self.assertRaises(SystemExit):
                build.continuation("A", "s1", 50, outdir)

    def test_stage_two_requires_stage_one_plan(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            outdir, rows = self._prepare(tmp)
            row = next(r for r in rows if r["label"] == "A")
            synth_screen(outdir, "A", row)
            with self.assertRaises(SystemExit):
                build.continuation("A", "s2", 50, outdir)

    def test_stage_projects_are_unique(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            outdir, rows = self._prepare(tmp)
            row = next(r for r in rows if r["label"] == "A")
            synth_screen(outdir, "A", row)
            build.continuation("A", "s1", 50, outdir)
            s1 = json.loads((outdir / "production/A_s1/continuation_plan.json")
                            .read_text(encoding="utf-8"))
            self.assertEqual(s1["project"], "phase23_upa_neutral_c1_prod_A_s1")
            # s2 needs s1 artefacts; create them from the s1 input
            s1_row = {"input": s1["input"], "input_sha256": s1["input_sha256"]}
            synth_screen(outdir, "A", s1_row)
            build.continuation("A", "s2", 50, outdir)
            s2 = json.loads((outdir / "production/A_s2/continuation_plan.json")
                            .read_text(encoding="utf-8"))
            self.assertEqual(s2["project"], "phase23_upa_neutral_c1_prod_A_s2")
            self.assertNotEqual(s1["project"], s2["project"])


if __name__ == "__main__":
    unittest.main()
