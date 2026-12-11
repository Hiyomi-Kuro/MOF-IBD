"""Phase 25 optimizer-screen tests: frozen rule, gating, no forced winner."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase25_fixtures as fx
import phase25_upa_screen as screen


class BuildTests(unittest.TestCase):
    def test_screen_is_blocked_without_a_passing_cutoff_qc(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(screen.ScreenError):
                screen.build_inputs(300.0, Path(d) / "missing_qc.json",
                                    outdir=Path(d) / "out")

    def test_screen_is_blocked_for_a_wrong_cutoff(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.force_scenario(Path(d) / "force", cutoff=300.0)
            with self.assertRaises(screen.ScreenError):
                screen.build_inputs(350.0, scene["comparison"],
                                    outdir=Path(d) / "out",
                                    fingerprint_path=scene["fingerprint"])

    def test_four_inputs_differ_only_in_optimizer(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force", cutoff=300.0)
            info = screen.build_inputs(300.0, force["comparison"],
                                       outdir=Path(d) / "screen",
                                       fingerprint_path=force["fingerprint"])
            self.assertEqual(len(info["rows"]), 4)
            texts = []
            for row in info["rows"]:
                text = (Path(d) / row["input"]).read_text(encoding="utf-8")
                texts.append(screen.builder.normalised_without_optimizer(text))
            self.assertEqual(len(set(texts)), 1)
            labels = [r["label"] for r in info["rows"]]
            self.assertEqual(labels, ["A", "B", "C", "D"])

    def test_rule_sha_is_frozen(self):
        self.assertEqual(screen.SELECTION_RULE_SHA, screen.EXPECTED_RULE_SHA)


class AnalysisTests(unittest.TestCase):
    def test_winner_requires_a_margin_and_is_selected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scenario(Path(d))
            fp = fx.write_json(Path(d) / "fp.json", fx.fingerprint())
            analysis = screen.analyze_plan(scene["plan"], fingerprint_path=fp)
            path = Path(d) / "analysis.json"
            path.write_text(json.dumps(analysis), encoding="utf-8")
            screen.write_csv(analysis, Path(d) / "analysis.csv")
            verdict = screen.validate_analysis(path, fingerprint_path=fp)
        self.assertEqual(analysis["selected"], "A")
        self.assertEqual(analysis["selected_job_id"], "upa_neutral_c1_screen_A")
        self.assertTrue(verdict["ok"], verdict["reasons"])

    def test_one_valid_candidate_cannot_win(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scenario(Path(d))
            for row in scene["rows"][1:]:
                (Path(d) / row["input"]).with_suffix(".out").unlink()
            analysis = screen.analyze_plan(scene["plan"])
        self.assertIsNone(analysis["selected"])
        self.assertIn("SECOND_PLACE_UNAVAILABLE", analysis["no_winner_reason"])

    def test_no_candidate_without_output_has_a_winner(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scenario(Path(d))
            for row in scene["rows"]:
                (Path(d) / row["input"]).with_suffix(".out").unlink()
            analysis = screen.analyze_plan(scene["plan"])
        self.assertIsNone(analysis["selected"])

    def test_tampered_rule_sha_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.screen_scenario(Path(d))
            analysis = screen.analyze_plan(scene["plan"])
            analysis["selection_rule_sha256"] = "0" * 64
            path = Path(d) / "analysis.json"
            path.write_text(json.dumps(analysis), encoding="utf-8")
            verdict = screen.validate_analysis(path)
        self.assertFalse(verdict["ok"])
        self.assertIn("SELECTION_RULE_SHA_CHANGED", verdict["reasons"])


if __name__ == "__main__":
    unittest.main()
