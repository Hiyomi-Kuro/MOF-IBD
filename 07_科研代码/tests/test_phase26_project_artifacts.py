"""Phase 26 PROJECT/basename naming tests (the core structural fix)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase26_fixtures as fx
import phase26_project_artifacts as artifacts


class ProjectNamingTests(unittest.TestCase):
    def test_project_equals_basename_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            path = p24fx.write_input(Path(d) / "same.inp", project="same")
            self.assertEqual(artifacts.parse_project(path), "same")
            self.assertEqual(artifacts.input_basename(path), "same")

    def test_project_differs_from_basename(self):
        with tempfile.TemporaryDirectory() as d:
            path = p24fx.write_input(Path(d) / "job_A.inp",
                                     project="phase26_job_A")
            run_dir = Path(d) / "run"
            payload = artifacts.resolve(run_dir, path)
        self.assertEqual(payload["project"], "phase26_job_A")
        self.assertEqual(payload["basename"], "job_A")
        self.assertTrue(payload["output"].endswith("job_A.out"))
        self.assertTrue(payload["trajectory"].endswith(
            "phase26_job_A-pos-1.xyz"))
        self.assertTrue(payload["wfn"].endswith("phase26_job_A-RESTART.wfn"))
        self.assertTrue(payload["final_xyz"].endswith(
            "phase26_job_A-final.xyz"))

    def test_project_with_underscores_and_dots(self):
        with tempfile.TemporaryDirectory() as d:
            path = p24fx.write_input(Path(d) / "x.inp",
                                     project="phase26_upa_c1.screen_A")
            self.assertEqual(artifacts.parse_project(path),
                             "phase26_upa_c1.screen_A")

    def test_same_project_with_different_input_name(self):
        with tempfile.TemporaryDirectory() as d:
            one = p24fx.write_input(Path(d) / "one.inp", project="phase26_x")
            two = p24fx.write_input(Path(d) / "two.inp", project="phase26_x")
            self.assertEqual(artifacts.parse_project(one), "phase26_x")
            self.assertEqual(artifacts.parse_project(two), "phase26_x")
            self.assertNotEqual(artifacts.input_basename(one),
                                artifacts.input_basename(two))

    def test_missing_project_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "none.inp"
            path.write_text("&GLOBAL\n  RUN_TYPE ENERGY\n&END GLOBAL\n",
                            encoding="utf-8")
            with self.assertRaises(artifacts.ProjectError) as ctx:
                artifacts.parse_project(path)
        self.assertIn("PROJECT_MISSING", str(ctx.exception))

    def test_duplicate_project_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "dup.inp"
            path.write_text("&GLOBAL\n  PROJECT a\n  PROJECT b\n&END GLOBAL\n",
                            encoding="utf-8")
            with self.assertRaises(artifacts.ProjectError) as ctx:
                artifacts.parse_project(path)
        self.assertIn("PROJECT_DUPLICATE", str(ctx.exception))

    def test_invalid_project_name_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.inp"
            path.write_text("&GLOBAL\n  PROJECT with space\n&END GLOBAL\n",
                            encoding="utf-8")
            with self.assertRaises(artifacts.ProjectError):
                artifacts.parse_project(path)

    def test_manifest_consistency_detects_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            path = p24fx.write_input(Path(d) / "job.inp", project="phase26_job")
            payload = artifacts.resolve(Path(d) / "run", path)
            problems = artifacts.manifest_consistency(payload, {
                "project": "phase26_other", "run_dir": str(Path(d) / "run"),
                "input": "job.inp"})
        self.assertTrue(any("PROJECT_MISMATCH" in p for p in problems))
        self.assertFalse(any("RUN_DIR_MISMATCH" in p for p in problems))

    def test_stale_artifacts_are_project_prefixed(self):
        with tempfile.TemporaryDirectory() as d:
            run_dir = Path(d) / "run"
            run_dir.mkdir()
            (run_dir / "phase26_job-RESTART.wfn").write_bytes(b"x")
            (run_dir / "phase26_job-pos-1.xyz").write_text("1\n", encoding="utf-8")
            (run_dir / "job.out").write_text("x", encoding="utf-8")
            payload = artifacts.artifact_paths(run_dir, "phase26_job", "job")
            found = artifacts.stale_artifacts(payload)
            self.assertIn("phase26_job-RESTART.wfn", found)
            self.assertIn("phase26_job-pos-1.xyz", found)
            self.assertIn("job.out", found)
            allowed = artifacts.stale_artifacts(
                payload, allowed=("wfn",))
            self.assertNotIn("phase26_job-RESTART.wfn", allowed)

    def test_resolve_from_run_dir_is_unambiguous(self):
        with tempfile.TemporaryDirectory() as d:
            run_dir = Path(d) / "run"
            run_dir.mkdir()
            p24fx.write_input(run_dir / "a.inp", project="phase26_a")
            p24fx.write_input(run_dir / "b.inp", project="phase26_b")
            with self.assertRaises(artifacts.ProjectError) as ctx:
                artifacts.resolve_from_run_dir(run_dir)
        self.assertIn("RUN_INPUT_AMBIGUOUS", str(ctx.exception))

    def test_real_bundle_uses_project_basename_split(self):
        root = Path(__file__).resolve().parents[2]
        bundle = root / "00_项目管理/Phase26_HPC_submission_bundle"
        for name in ("smoke_test/smoke_water_dimer_energy_force.inp",
                     "force_reference/upa_neutral_c1_force250.inp",
                     "force_convergence/upa_neutral_c1_force300.inp"):
            path = bundle / "inputs" / name
            self.assertNotEqual(artifacts.parse_project(path), path.stem,
                                f"{name} does not exercise the split")


if __name__ == "__main__":
    unittest.main()
