"""Phase 26 end-to-end integration: screen -> QC -> WFN -> s1, force chain."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase23_force_compare as base
import phase26_build_upa_inputs as builder
import phase26_final_frame as frame
import phase26_fixtures as fx
import phase26_force_compare as force_compare
import phase26_force_run_qc as force_run
import phase26_project_artifacts as artifacts


class EndToEndTests(unittest.TestCase):
    def test_screen_qc_wfn_and_s1_form_one_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            screen = fx.screen_scene(root / "screen")
            self.assertEqual(screen["qc"]["status"], "PASS", screen["qc"]["reasons"])
            selected = screen["qc"]["selected_candidate"]
            scene = fx.wfn_scene(
                root, selected=selected,
                next_project="phase26_upa_neutral_c1_prod_A_s1",
                next_basename="upa_neutral_c1_prod_A_s1.inp")
            from phase26_wfn_restart_qc import verify_stage
            qc = verify_stage(
                stage_input=scene["input"], stage_output=scene["output"],
                stage_exit_code=scene["exit_code"],
                stage_resources=scene["resources"],
                source_wfn=scene["source_wfn"],
                source_wfn_sha256=artifacts.sha(scene["source_wfn"]),
                copied_wfn=scene["copied_wfn"],
                next_project=scene["next_project"],
                fingerprint_path=screen["fingerprint"],
                screen_qc_path=screen["qc_path"],
                stage_final_xyz=scene["final_xyz"])
            self.assertTrue(qc["wfn_upa_verified"], qc["reasons"])
            info = builder.build_stage(
                selected["label"], "s1", screen_qc_path=screen["qc_path"],
                fingerprint_path=screen["fingerprint"],
                outdir=root / "optimizers")
            row = info["row"]
            summary = base.read_input(info["input"])
            single = frame.read_single_frame(Path(selected["final_xyz"]["path"]))
            self.assertEqual(artifacts.parse_project(info["input"]), row["project"])
            self.assertNotEqual(info["input"].stem, row["project"])
            self.assertEqual(summary["n_atoms"], 46)
            self.assertEqual(summary["charge"], "0")
            self.assertEqual(summary["multiplicity"], "1")
            self.assertEqual(summary["cutoff_Ry"], 300.0)
            self.assertLessEqual(frame.max_delta(single["atoms"], summary["atoms"]),
                                 1e-5)
            self.assertIn("SCF_GUESS RESTART", info["input"].read_text(
                encoding="utf-8"))
            allow = json.loads(info["allowlist"].read_text(encoding="utf-8"))
            self.assertEqual(allow["entries"][0]["source_job_id"],
                             selected["job_id"])

    def test_force_250_300_cutoff_chain(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            ref = fx.force_run(root, project="phase26_upa_neutral_c1_force250",
                               basename="upa_neutral_c1_force250.inp",
                               cutoff=250.0, job_id="850250")
            forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
                      for i in range(46)]
            cand = fx.force_run(root, project="phase26_upa_neutral_c1_force300",
                                basename="upa_neutral_c1_force300.inp",
                                cutoff=300.0, job_id="850300",
                                forces=[(x * 1.02, y * 1.02, z * 1.02)
                                        for x, y, z in forces])
            q250 = force_run.qc_run(ref["input"], job_id="force250_reference",
                                    scheduler_job_id="850250",
                                    fingerprint_path=fpp,
                                    expected_cutoff=250.0)
            self.assertEqual(q250["status"], "PASS", q250["reasons"])
            q300 = force_run.qc_run(cand["input"], job_id="force300",
                                    scheduler_job_id="850300",
                                    fingerprint_path=fpp,
                                    expected_cutoff=300.0)
            self.assertEqual(q300["status"], "PASS", q300["reasons"])
            q250_path = root / "q250.json"
            q300_path = root / "q300.json"
            q250_path.write_text(json.dumps(q250), encoding="utf-8")
            q300_path.write_text(json.dumps(q300), encoding="utf-8")
            result = force_compare.compare(q250_path, q300_path,
                                           fingerprint_path=fpp)
            self.assertEqual(result["status"], "PASS", result.get("reason"))
            detail = force_compare.write_detail(result, root / "detail.csv")
            self.assertEqual(detail["n_atoms"], 46)
            comp_path = root / "comparison.json"
            comp_path.write_text(json.dumps(result), encoding="utf-8")
            verdict = force_compare.validate_qc(
                comp_path, fingerprint_path=fpp, expected_cutoff=300.0,
                detail_path=root / "detail.csv")
            self.assertTrue(verdict["ok"], verdict["reasons"])

    def test_screen_analysis_waits_without_a_plan(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            import phase26_upa_screen_analyze as analyzer
            analysis = analyzer.analyze_plan(root / "missing_plan.csv",
                                             target_fingerprint=None)
        self.assertEqual(analysis["status"], "WAIT_SCREEN_INPUT")
        self.assertIsNone(analysis["selected_candidate"])

    def test_reference_order_matches_real_geometry(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = fx.screen_scene(root)
            selected = scene["qc"]["selected_candidate"]
            single = frame.read_single_frame(Path(selected["final_xyz"]["path"]))
        from phase26_upa_screen_analyze import reference_elements
        self.assertEqual([a[0] for a in single["atoms"]], reference_elements())
        self.assertEqual(len(single["atoms"]), 46)


if __name__ == "__main__":
    unittest.main()
