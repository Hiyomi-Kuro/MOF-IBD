"""Phase 24 Neutral UPA optimizer-screen analyser tests."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as fx
import phase24_upa_geometry as geo
import phase24_upa_screen_analyze as screen


def _rows(plan: Path) -> list:
    with plan.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


class CandidateTests(unittest.TestCase):
    def test_valid_candidate_records_positive_scf_and_last_frame(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A",))
            row = _rows(plan)[0]
            fx.complete_screen_run(row, force_reduction=0.4)
            cand = screen.analyze_candidate(row, root=root / "opt")
        self.assertTrue(cand["output_valid"], cand["reasons"])
        self.assertTrue(cand["scf_positive_evidence"])
        self.assertEqual(cand["scf_failures"], 0)
        self.assertEqual(cand["trajectory"]["last_frame_index"], 3)
        self.assertIsNotNone(cand["last_frame_xyz"])
        self.assertEqual(cand["last_frame_xyz"]["n_frames"], 1)
        self.assertEqual(cand["trajectory"]["last_frame_coord_sha256"],
                         cand["last_frame_xyz"]["coord_sha256"])

    def test_missing_positive_scf_evidence_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A",))
            row = _rows(plan)[0]
            fx.complete_screen_run(row, scf_positive=False)
            cand = screen.analyze_candidate(row, root=root / "opt")
        self.assertFalse(cand["output_valid"])
        self.assertIn("SCF_NO_POSITIVE_CONVERGENCE_EVIDENCE", cand["reasons"])

    def test_scf_failure_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A",))
            row = _rows(plan)[0]
            art = fx.complete_screen_run(row)
            text = art["output"].read_text(encoding="utf-8")
            art["output"].write_text(text.replace(
                "*** SCF run converged in     3 steps ***",
                "*** SCF run converged in     3 steps ***\n"
                "*** SCF run NOT converged ***"), encoding="utf-8")
            cand = screen.analyze_candidate(row, root=root / "opt")
        self.assertFalse(cand["output_valid"])
        self.assertIn("SCF_FAILURE", cand["reasons"])

    def test_wfn_sha_must_match_the_run_record(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A",))
            row = _rows(plan)[0]
            art = fx.complete_screen_run(row)
            text = "\n".join(
                ("wfn_sha256=" + "0" * 64) if line.startswith("wfn_sha256=") else line
                for line in art["resources"].read_text(encoding="utf-8").splitlines())
            art["resources"].write_text(text + "\n", encoding="utf-8")
            cand = screen.analyze_candidate(row, root=root / "opt")
        self.assertFalse(cand["output_valid"])
        self.assertIn("WFN_SHA_MISMATCH", cand["reasons"])

    def test_missing_output_is_wait_not_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A",))
            row = _rows(plan)[0]
            cand = screen.analyze_candidate(row, root=root / "opt")
        self.assertEqual(cand["status"], "WAIT_SCREEN_OUTPUT")
        self.assertFalse(cand["output_valid"])


class SelectionTests(unittest.TestCase):
    def test_selection_rule_is_frozen(self):
        rule = screen.SELECTION_RULE
        self.assertEqual(rule["version"], "phase24-screen-rule-v1")
        self.assertTrue(rule["total_energy_is_not_a_criterion"])
        self.assertEqual(screen.SELECTION_RULE_SHA,
                         screen.SELECTION_RULE_SHA.lower())
        self.assertEqual(len(screen.SELECTION_RULE_SHA), 64)

    def test_clear_winner_is_selected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A", "B"))
            rows = _rows(plan)
            fx.complete_screen_run(rows[0], force_reduction=0.40)
            fx.complete_screen_run(rows[1], force_reduction=0.06)
            report = screen.analyze_plan(plan, root=root / "opt")
        self.assertEqual(report["status"], "SCREEN_COMPLETE")
        self.assertEqual(report["selected"], "A")
        self.assertEqual(report["selection_rule_sha256"], screen.SELECTION_RULE_SHA)

    def test_no_winner_when_scores_are_tied(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A", "B"))
            rows = _rows(plan)
            fx.complete_screen_run(rows[0], force_reduction=0.20)
            fx.complete_screen_run(rows[1], force_reduction=0.20)
            report = screen.analyze_plan(plan, root=root / "opt")
        self.assertIsNone(report["selected"])
        self.assertIn("margin", report["no_winner_reason"])

    def test_no_winner_when_force_reduction_is_too_small(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A",))
            rows = _rows(plan)
            fx.complete_screen_run(rows[0], force_reduction=0.01)
            report = screen.analyze_plan(plan, root=root / "opt")
        self.assertIsNone(report["selected"])

    def test_all_invalid_candidates_fail_the_screen(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A",))
            rows = _rows(plan)
            fx.complete_screen_run(rows[0], scf_positive=False)
            report = screen.analyze_plan(plan, root=root / "opt")
        self.assertEqual(report["status"], "SCREEN_FAILED")
        self.assertIsNone(report["selected"])


class AnalysisRevalidationTests(unittest.TestCase):
    def _analysis(self, directory: Path):
        root = Path(directory)
        plan = fx.screen_plan(root / "opt", labels=("A", "B"))
        rows = _rows(plan)
        fx.complete_screen_run(rows[0], force_reduction=0.40)
        fx.complete_screen_run(rows[1], force_reduction=0.06)
        report = screen.analyze_plan(plan, root=root / "opt")
        path = root / "analysis.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        return report, path

    def test_analysis_revalidates(self):
        with tempfile.TemporaryDirectory() as d:
            report, path = self._analysis(Path(d))
            verdict = screen.validate_analysis(path)
        self.assertTrue(verdict["ok"], verdict["reasons"])
        self.assertEqual(verdict["selected"], report["selected"])

    def test_selection_tamper_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            report, path = self._analysis(Path(d))
            data = json.loads(path.read_text(encoding="utf-8"))
            data["selected"] = "B"
            path.write_text(json.dumps(data), encoding="utf-8")
            verdict = screen.validate_analysis(path)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("SELECTED_CHANGED" in r for r in verdict["reasons"]))

    def test_rule_change_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            report, path = self._analysis(Path(d))
            data = json.loads(path.read_text(encoding="utf-8"))
            data["selection_rule_sha256"] = "0" * 64
            path.write_text(json.dumps(data), encoding="utf-8")
            verdict = screen.validate_analysis(path)
        self.assertFalse(verdict["ok"])
        self.assertIn("SELECTION_RULE_SHA_CHANGED", verdict["reasons"])

    def test_validity_tamper_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            report, path = self._analysis(Path(d))
            data = json.loads(path.read_text(encoding="utf-8"))
            data["candidates"][0]["output_valid"] = not data["candidates"][0]["output_valid"]
            path.write_text(json.dumps(data), encoding="utf-8")
            verdict = screen.validate_analysis(path)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("VALIDITY_CHANGED" in r for r in verdict["reasons"]))


if __name__ == "__main__":
    unittest.main()
