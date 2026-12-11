"""Phase 24 HPC gate tests.

Covers the Phase 23 defects: scope by free argument, an unenforced
version gate, a promotion that trusts a stored JSON, and group-level promotion
that blocks a later cutoff.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as fx
import phase24_hpc_gate as gate
import phase24_upa_geometry as geo


def _rows(smoke, force_inputs, *, force_cutoff=300.0, force_status="WAIT_SMOKE_QC"):
    rows = [{
        "job_id": "smoke_water_dimer", "job_group": "smoke_test",
        "input_sha256": geo.sha(smoke["input"]), "status": "READY",
        "cutoff_Ry": "300", "prerequisite": "NONE",
    }]
    for name, path in force_inputs:
        rows.append({
            "job_id": name, "job_group": "force_convergence",
            "input_sha256": geo.sha(path), "status": force_status,
            "cutoff_Ry": str(int(force_cutoff)), "prerequisite": "smoke_test",
        })
    return rows


class PreflightTests(unittest.TestCase):
    def test_no_preflight_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke", write_preflight=False)
            with self.assertRaises(gate.GateError):
                gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=Path(d) / "missing.json")

    def test_target_scope_needs_a_scheduler_run_record(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke", scheduler="none")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
        self.assertNotEqual(qc["scope"], "TARGET_CLUSTER")
        self.assertEqual(qc["status"], "FAIL")

    def test_preflight_scope_cannot_override_a_schedulerless_run(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke", scheduler="slurm")
            res = smoke["resources"]
            text = "\n".join(
                ("scheduler=none" if line.startswith("scheduler=")
                 else "job_id=none" if line.startswith("job_id=") else line)
                for line in res.read_text(encoding="utf-8").splitlines())
            res.write_text(text + "\n", encoding="utf-8")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
        self.assertEqual(qc["scope"], "LOCAL_REFERENCE_BUILD")
        self.assertEqual(qc["scope_evidence_basis"], "NO_SCHEDULER")
        self.assertIn("RUN_RECORD_HAS_NO_SCHEDULER", qc["failures"])
        self.assertEqual(qc["status"], "FAIL")

    def test_binary_mismatch_between_preflight_and_run_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke")
            pf = json.loads(smoke["preflight"].read_text(encoding="utf-8"))
            pf["binary_sha256"] = "1" * 64
            smoke["preflight"].write_text(json.dumps(pf), encoding="utf-8")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
        self.assertEqual(qc["status"], "FAIL")
        self.assertIn("PREFLIGHT_BINARY_SHA_MISMATCH", qc["failures"])

    def test_version_mismatch_blocks_promotion(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke", version="2026.3")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
            path = Path(d) / "smoke_qc.json"
            path.write_text(json.dumps(qc), encoding="utf-8")
            verdict = gate.validate_smoke_qc(path)
        self.assertEqual(qc["status"], "FAIL")
        self.assertFalse(verdict["ok"])

    def test_dataclass_gap_cannot_be_faked(self):
        """A QC that claims a matching build but no fingerprint must be rejected."""
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
            qc["build_matches_local"] = {"matches": True, "checks": {}}
            qc["data_fingerprint"] = {"BASIS_MOLOPT": "", "BASIS_MOLOPT_UCL": "",
                                      "GTH_POTENTIALS": "", "dftd3.dat": ""}
            path = Path(d) / "smoke_qc.json"
            path.write_text(json.dumps(qc), encoding="utf-8")
            verdict = gate.validate_smoke_qc(path)
        self.assertFalse(verdict["ok"])
        self.assertIn("SMOKE_DATA_FINGERPRINT_INCOMPLETE", verdict["reasons"])

    def test_missing_scheduler_job_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke", scheduler="slurm",
                                     job_id="UNKNOWN")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
            path = Path(d) / "smoke_qc.json"
            path.write_text(json.dumps(qc), encoding="utf-8")
            verdict = gate.validate_smoke_qc(path)
        self.assertEqual(qc["status"], "FAIL")
        self.assertFalse(verdict["ok"])


class SmokeQcRevalidationTests(unittest.TestCase):
    def _good_qc(self, directory):
        smoke = fx.smoke_scenario(directory / "smoke")
        qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                preflight_path=smoke["preflight"])
        path = directory / "smoke_qc.json"
        path.write_text(json.dumps(qc), encoding="utf-8")
        return smoke, path, qc

    def test_good_qc_passes(self):
        with tempfile.TemporaryDirectory() as d:
            _, path, qc = self._good_qc(Path(d))
            verdict = gate.validate_smoke_qc(path)
        self.assertEqual(qc["status"], "PASS")
        self.assertTrue(verdict["ok"], verdict["reasons"])
        self.assertTrue(verdict["promotion_grade"])

    def test_output_sha_tamper_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, path, qc = self._good_qc(Path(d))
            qc["output_sha256"] = "0" * 64
            path.write_text(json.dumps(qc), encoding="utf-8")
            verdict = gate.validate_smoke_qc(path)
        self.assertFalse(verdict["ok"])
        self.assertIn("SMOKE_OUTPUT_SHA_MISMATCH", verdict["reasons"])

    def test_missing_resources_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, path, qc = self._good_qc(Path(d))
            smoke["resources"].unlink()
            verdict = gate.validate_smoke_qc(path)
        self.assertFalse(verdict["ok"])
        self.assertIn("SMOKE_RESOURCES_FILE_MISSING", verdict["reasons"])

    def test_missing_resources_field_fails_the_build(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke")
            res = smoke["resources"]
            text = "\n".join(line for line in res.read_text(encoding="utf-8").splitlines()
                             if not line.startswith("allocated_memory="))
            res.write_text(text + "\n", encoding="utf-8")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
        self.assertEqual(qc["status"], "FAIL")
        self.assertIn("RESOURCE_FIELD_MISSING:allocated_memory", qc["failures"])


class PromotionTests(unittest.TestCase):
    def _setup(self, directory):
        smoke = fx.smoke_scenario(directory / "smoke")
        qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                preflight_path=smoke["preflight"])
        smoke_qc = directory / "smoke_qc.json"
        smoke_qc.write_text(json.dumps(qc), encoding="utf-8")
        force = fx.force_scenario(directory / "force", cand_cutoff=300.0)
        rows = _rows(smoke, [("force300", force["candidate"])])
        return smoke, smoke_qc, qc, force, rows

    def _screen_row(self, force, *, status="WAIT_FORCE_QC", cutoff="300"):
        return {"job_id": "upa_neutral_c1_screen_A", "job_group": "optimizer_screen",
                "input_sha256": "a" * 64, "status": status,
                "cutoff_Ry": cutoff, "prerequisite": "force_convergence"}

    def test_force_cannot_be_promoted_before_the_smoke_is_ready(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force, rows = self._setup(Path(d))
            rows[0]["status"] = "HELD"
            with self.assertRaises(gate.GateError):
                gate.promote_job(rows, "force_convergence", "force300", smoke_qc)

    def test_local_smoke_cannot_promote_force(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_scenario(Path(d) / "smoke", scheduler="none")
            qc = gate.build_smoke_qc(smoke["input"], job_id="smoke_water_dimer",
                                    preflight_path=smoke["preflight"])
            smoke_qc = Path(d) / "smoke_qc.json"
            smoke_qc.write_text(json.dumps(qc), encoding="utf-8")
            force = fx.force_scenario(Path(d) / "force", cand_cutoff=300.0)
            rows = _rows(smoke, [("force300", force["candidate"])])
            with self.assertRaises(gate.GateError) as ctx:
                gate.promote_job(rows, "force_convergence", "force300", smoke_qc)
        self.assertIn("SMOKE_QC_NOT_TARGET_CLUSTER", str(ctx.exception))

    def test_valid_evidence_promotes_exactly_one_job(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force, rows = self._setup(Path(d))
            result = gate.promote_job(rows, "force_convergence", "force300",
                                      smoke_qc)
        self.assertEqual(result["promoted"], ["force300"])
        ready = [r for r in result["rows"]
                 if r["job_group"] == "force_convergence" and r["status"] == "READY"]
        self.assertEqual(len(ready), 1)
        self.assertEqual(result["log"]["job_id"], "force300")
        self.assertEqual(result["log"]["evidence_kind"], "smoke_qc")

    def test_already_ready_job_cannot_be_promoted_again(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force, rows = self._setup(Path(d))
            first = gate.promote_job(rows, "force_convergence", "force300", smoke_qc)
            with self.assertRaises(gate.GateError):
                gate.promote_job(first["rows"], "force_convergence", "force300",
                                 smoke_qc)

    def test_350_ry_can_be_promoted_after_a_ready_300_ry(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force300, rows = self._setup(Path(d))
            first = gate.promote_job(rows, "force_convergence", "force300", smoke_qc)
            force350 = fx.force_scenario(Path(d) / "force350", cand_cutoff=350.0)
            rows350 = [dict(r) for r in first["rows"]]
            rows350.append({"job_id": "force350", "job_group": "force_convergence",
                            "input_sha256": geo.sha(force350["candidate"]),
                            "status": "WAIT_SMOKE_QC", "cutoff_Ry": "350",
                            "prerequisite": "smoke_test"})
            second = gate.promote_job(rows350, "force_convergence", "force350",
                                      smoke_qc)
        states = {r["job_id"]: r["status"] for r in second["rows"]}
        self.assertEqual(states["force300"], "READY")
        self.assertEqual(states["force350"], "READY")

    def test_screen_promotion_uses_the_cutoff_qc(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force, rows = self._setup(Path(d))
            ready = gate.promote_job(rows, "force_convergence", "force300", smoke_qc)
            rows2 = ready["rows"] + [self._screen_row(force)]
            result = gate.promote_job(rows2, "optimizer_screen",
                                      "upa_neutral_c1_screen_A", force["qc"])
        self.assertEqual(result["promoted"], ["upa_neutral_c1_screen_A"])
        self.assertEqual(result["log"]["cutoff_Ry"], "300")

    def test_cutoff_qc_for_another_cutoff_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force, rows = self._setup(Path(d))
            force350 = fx.force_scenario(Path(d) / "force350", cand_cutoff=350.0)
            ready = gate.promote_job(rows, "force_convergence", "force300", smoke_qc)
            rows2 = ready["rows"] + [self._screen_row(force350, cutoff="350")]
            with self.assertRaises(gate.GateError):
                gate.promote_job(rows2, "optimizer_screen",
                                 "upa_neutral_c1_screen_A", force350["qc"])

    def test_cutoff_qc_input_sha_must_match_the_force_row(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force, rows = self._setup(Path(d))
            rows[1]["input_sha256"] = "0" * 64
            ready = {"rows": rows}
            rows2 = rows + [self._screen_row(force)]
            with self.assertRaises(gate.GateError) as ctx:
                gate.promote_job(rows2, "optimizer_screen",
                                 "upa_neutral_c1_screen_A", force["qc"])
        self.assertIn("DIFFERS_FROM_MANIFEST", str(ctx.exception))

    def test_screen_promotion_requires_a_ready_force_row(self):
        with tempfile.TemporaryDirectory() as d:
            smoke, smoke_qc, qc, force, rows = self._setup(Path(d))
            rows2 = [dict(r) for r in rows] + [self._screen_row(force)]
            with self.assertRaises(gate.GateError):
                gate.promote_job(rows2, "optimizer_screen",
                                 "upa_neutral_c1_screen_A", force["qc"])


class CutoffQcRevalidationTests(unittest.TestCase):
    def test_tampered_metric_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            data = json.loads(force["comparison"].read_text(encoding="utf-8"))
            data["comparison"]["rms_component_error_relative_nonzero"] = 0.0
            force["comparison"].write_text(json.dumps(data), encoding="utf-8")
            verdict = gate.validate_cutoff_force_qc(force["comparison"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("TAMPERED" in r for r in verdict["reasons"]))

    def test_environment_difference_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force", env_equal=False)
            verdict = gate.validate_cutoff_force_qc(force["comparison"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("ENVIRONMENT_DIFFERS" in r for r in verdict["reasons"]))

    def test_failing_comparison_is_not_promotable(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force", forces_scale=1.5)
            verdict = gate.validate_cutoff_force_qc(force["comparison"])
        self.assertFalse(verdict["ok"])
        self.assertIn("COMPARISON_STATUS=FAIL", verdict["reasons"])

    def test_qc_pointing_at_a_changed_comparison_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            force = fx.force_scenario(Path(d) / "force")
            qc = json.loads(force["qc"].read_text(encoding="utf-8"))
            qc["comparison_sha256"] = "0" * 64
            force["qc"].write_text(json.dumps(qc), encoding="utf-8")
            verdict = gate.validate_cutoff_force_qc(force["qc"])
        self.assertFalse(verdict["ok"])
        self.assertIn("QC_COMPARISON_SHA_MISMATCH", verdict["reasons"])


class ScreenQcTests(unittest.TestCase):
    def test_screen_qc_selected_job_outside_the_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan = fx.screen_plan(root / "opt", labels=("A", "B"))
            import csv
            with plan.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            from phase24_upa_screen_analyze import analyze_plan
            fx.complete_screen_run(rows[0], force_reduction=0.40)
            fx.complete_screen_run(rows[1], force_reduction=0.06)
            report = analyze_plan(plan, root=root / "opt")
            analysis = root / "analysis.json"
            analysis.write_text(json.dumps(report), encoding="utf-8")
            qc = gate.build_screen_qc(analysis)
            qc_path = root / "screen_qc.json"
            qc_path.write_text(json.dumps(qc), encoding="utf-8")
            # no manifest row at all -> the selected job cannot be bound
            verdict = gate.validate_screen_qc(qc_path, manifest_rows=[])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("NOT_IN_MANIFEST" in r for r in verdict["reasons"]))


class ManifestTests(unittest.TestCase):
    def test_duplicate_job_id_is_detected(self):
        rows = [{"job_id": "a", "job_group": "smoke_test", "input": "x.inp",
                 "input_sha256": "1" * 64, "status": "READY"},
                {"job_id": "a", "job_group": "smoke_test", "input": "y.inp",
                 "input_sha256": "2" * 64, "status": "READY"}]
        problems = gate.validate_manifest(rows)
        self.assertIn("DUPLICATE_JOB_ID:a", problems)

    def test_unknown_group_is_detected(self):
        rows = [{"job_id": "a", "job_group": "not_a_group", "input": "x.inp",
                 "input_sha256": "1" * 64, "status": "READY"}]
        self.assertIn("UNKNOWN_GROUP:a", gate.validate_manifest(rows))


if __name__ == "__main__":
    unittest.main()
