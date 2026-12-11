"""Phase 26 end-to-end screen -> screen QC -> WFN QC -> s1 input pipeline."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase26_build_upa_inputs as builder
import phase26_fixtures as fx
import phase26_wfn_restart_qc as wfn_qc


def verify(scene, **overrides):
    kwargs = dict(
        stage_input=scene["input"], stage_output=scene["output"],
        stage_exit_code=scene["exit_code"],
        stage_resources=scene["resources"],
        source_wfn=scene["source_wfn"],
        source_wfn_sha256=__import__("phase26_project_artifacts",
                                     fromlist=["sha"]).sha(scene["source_wfn"]),
        copied_wfn=scene["copied_wfn"], next_project=scene["next_project"],
        fingerprint_path=scene["fingerprint"],
        screen_qc_path=scene["screen_qc"],
        stage_final_xyz=scene["final_xyz"])
    kwargs.update(overrides)
    return wfn_qc.verify_stage(**kwargs)


def stage_scene(root: Path, screen: dict, **overrides) -> dict:
    selected = screen["qc"]["selected_candidate"]
    scene = fx.wfn_scene(root, selected=selected,
                         next_project="phase26_upa_neutral_c1_prod_A_s1",
                         next_basename="upa_neutral_c1_prod_A_s1.inp",
                         **overrides)
    scene["fingerprint"] = screen["fingerprint"]
    scene["screen_qc"] = screen["qc_path"]
    return scene


class ScreenToWfnPipelineTests(unittest.TestCase):
    def test_valid_pipeline_reaches_s1_input(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            screen = fx.screen_scene(root / "screen")
            scene = stage_scene(root, screen)
            result = verify(scene)
            self.assertTrue(result["wfn_upa_verified"], result["reasons"])
            self.assertEqual(result["status"], "WFN_UPA_VERIFIED")
            self.assertEqual(result["atom_count"], 46)
            stage = builder.build_stage(
                "A", "s1", screen_qc_path=screen["qc_path"],
                fingerprint_path=screen["fingerprint"],
                outdir=root / "optimizers")
            row = stage["row"]
            self.assertNotEqual(row["project"], stage["input"].stem)
            self.assertTrue(stage["input"].exists())
            self.assertTrue(Path(row["input_wfn"]).exists())
            allowlist = json.loads(stage["allowlist"].read_text(encoding="utf-8"))
            self.assertEqual(allowlist["kind"], "phase26_wfn_input_allowlist")
            self.assertEqual(len(allowlist["entries"]), 1)
            self.assertEqual(allowlist["entries"][0]["project"], row["project"])

    def test_atomic_fallback_breaks_the_chain(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            screen = fx.screen_scene(root / "screen")
            scene = stage_scene(root, screen, fallback=True)
            result = verify(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertFalse(result["classification"]["read_confirmed"])
        self.assertTrue(any("RESTART_NOT_CONFIRMED" in r
                            for r in result["reasons"]))

    def test_missing_fingerprint_cannot_verify(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            screen = fx.screen_scene(root / "screen")
            scene = stage_scene(root, screen)
            result = verify(scene, fingerprint_path=None)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertEqual(result["status"], "WFN_UPA_NOT_VERIFIED")
        self.assertIn("FINGERPRINT_REQUIRED", result["reasons"])

    def test_source_wfn_must_be_the_selected_one(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            screen = fx.screen_scene(root / "screen")
            scene = stage_scene(root, screen)
            other = root / "other.wfn"
            other.write_bytes(b"SYNTHETIC_TEST_ONLY other\n")
            result = verify(scene, source_wfn=other,
                            source_wfn_sha256=__import__(
                                "phase26_project_artifacts",
                                fromlist=["sha"]).sha(other))
        self.assertFalse(result["wfn_upa_verified"])
        self.assertTrue(any("SOURCE_WFN" in r for r in result["reasons"]))

    def test_archive_must_match_the_source_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            screen = fx.screen_scene(root / "screen")
            scene = stage_scene(root, screen)
            scene["copied_wfn"].write_bytes(b"WRONG")
            result = verify(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertIn("COPIED_WFN_SHA_MISMATCH", result["reasons"])

    def test_builder_rejects_a_failed_screen_qc(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            screen = fx.screen_scene(root / "screen", reductions={
                "A": 0.01, "B": 0.01, "C": 0.01, "D": 0.01})
            with self.assertRaises(Exception):
                builder.build_stage("A", "s1", screen_qc_path=screen["qc_path"],
                                    fingerprint_path=screen["fingerprint"],
                                    outdir=root / "optimizers")


if __name__ == "__main__":
    unittest.main()
