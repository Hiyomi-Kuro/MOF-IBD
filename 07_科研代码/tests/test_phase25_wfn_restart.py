"""Phase 25 WFN restart tests: separate SHAs, screen provenance, 46 atoms."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase24_upa_geometry as p24geo
import phase25_fixtures as fx
import phase25_wfn_restart_qc as wfn


def run(scene, **overrides):
    kwargs = dict(
        stage_input=scene["input"], stage_output=scene["output"],
        stage_exit_code=scene["exit_code"], stage_resources=scene["resources"],
        source_wfn=scene["source_wfn"],
        source_wfn_sha256=p24geo.sha(scene["source_wfn"]),
        copied_wfn=scene["copied_wfn"], next_project=scene["next_project"],
        screen_qc_path=scene["screen_qc"])
    kwargs.update(overrides)
    return wfn.verify_stage(**kwargs)


class WfnTests(unittest.TestCase):
    def test_correct_restart_is_verified_for_46_atoms(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d))
            result = run(scene)
        self.assertTrue(result["wfn_upa_verified"], result["reasons"])
        self.assertEqual(result["status"], "WFN_UPA_VERIFIED")
        self.assertEqual(result["atom_count"], 46)
        self.assertEqual(result["classification"]["density_guess_banner"], "RESTART")
        self.assertEqual(result["input_wfn"]["sha256"],
                         result["source_wfn_sha256"])
        self.assertNotEqual(result["input_wfn"]["path"],
                            result["output_wfn"]["path"])

    def test_six_atom_probe_cannot_become_upa_verification(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d), atoms=6)
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertTrue(any("SCREEN_SELECTED_ATOMS" in r for r in result["reasons"]))

    def test_atomic_fallback_is_not_a_read(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d), fallback=True)
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertFalse(result["classification"]["read_confirmed"])
        self.assertTrue(any("RESTART_NOT_CONFIRMED" in r for r in result["reasons"]))

    def test_scf_failure_is_not_a_read(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d), converged=False)
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertFalse(result["classification"]["scf_converged"])

    def test_nonzero_exit_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d), exit_code=2)
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertTrue(any("STAGE_EXIT_CODE" in r for r in result["reasons"]))

    def test_wrong_copied_wfn_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d), wrong_source=True)
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertIn("COPIED_WFN_SHA_MISMATCH", result["reasons"])

    def test_source_wfn_sha_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d))
            result = run(scene, source_wfn_sha256="0" * 64)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertIn("SOURCE_WFN_SHA_MISMATCH", result["reasons"])

    def test_source_wfn_must_belong_to_selected_screen_job(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d))
            qc = json.loads(scene["screen_qc"].read_text(encoding="utf-8"))
            qc["selected_candidate"]["wfn"] = {
                "path": p24geo.rel(scene["output_wfn"]),
                "sha256": p24geo.sha(scene["output_wfn"])}
            scene["screen_qc"].write_text(json.dumps(qc), encoding="utf-8")
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertIn("SOURCE_WFN_NOT_THE_SELECTED_SCREEN_WFN", result["reasons"])

    def test_input_and_output_wfn_must_be_separate(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d))
            text = scene["resources"].read_text(encoding="utf-8")
            fields = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
            input_path = fields["input_wfn_path"]
            output = scene["output_wfn"]
            text = text.replace(f"output_wfn_path={output}",
                                f"output_wfn_path={input_path}")
            scene["resources"].write_text(text, encoding="utf-8")
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertIn("INPUT_AND_OUTPUT_WFN_NOT_SEPARATED", result["reasons"])

    def test_output_wfn_sha_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.wfn_scenario(Path(d))
            text = scene["resources"].read_text(encoding="utf-8")
            text = text.replace("output_wfn_sha256=",
                                "output_wfn_sha256=" + "0" * 64 + "\n#", 1)
            scene["resources"].write_text(text, encoding="utf-8")
            result = run(scene)
        self.assertFalse(result["wfn_upa_verified"])
        self.assertIn("OUTPUT_WFN_SHA_MISMATCH", result["reasons"])

    def test_parser_self_test_is_not_upa(self):
        result = wfn.self_test()
        self.assertNotIn("wfn_upa_verified", result)
        self.assertIn("LOCAL_REFERENCE_BUILD", result["note"])


if __name__ == "__main__":
    unittest.main()
