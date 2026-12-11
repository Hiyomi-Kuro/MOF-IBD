"""Phase 26 single force-run QC tests (250 Ry must be a real, valid run)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase26_fixtures as fx
import phase26_force_run_qc as fq


def force250(root: Path, **kwargs):
    return fx.force_run(root, project="phase26_upa_neutral_c1_force250",
                        basename="upa_neutral_c1_force250.inp", cutoff=250.0,
                        job_id=kwargs.pop("scheduler_job_id", "810250"), **kwargs)


class ForceRunQcTests(unittest.TestCase):
    def test_valid_250_reference_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = force250(root)
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250",
                                fingerprint_path=fpp, expected_cutoff=250.0)
        self.assertEqual(payload["status"], "PASS", payload["reasons"])
        self.assertEqual(payload["cutoff_Ry"], 250.0)
        self.assertEqual(payload["n_atoms"], 46)
        self.assertTrue(payload["force_table_complete"])
        self.assertTrue(payload["program_ended"])
        self.assertTrue(payload["scheduler_accounting"]["verified"])
        self.assertEqual(payload["job_id"], "force250_reference")
        self.assertEqual(payload["scheduler_job_id"], "810250")

    def test_prepared_input_without_output_is_not_a_run(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = force250(root)
            run["output"].unlink()
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250",
                                fingerprint_path=fpp)
        self.assertEqual(payload["status"], "FAIL")
        self.assertIn("OUTPUT_MISSING", payload["reasons"])

    def test_wrong_job_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = force250(root)
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="999999",
                                fingerprint_path=fpp)
        self.assertEqual(payload["status"], "FAIL")
        self.assertTrue(any("SCHEDULER_JOB_ID_MISMATCH" in r
                            for r in payload["reasons"]))

    def test_missing_accounting_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = force250(root)
            text = run["resources"].read_text(encoding="utf-8")
            for line in text.splitlines():
                if line.startswith("scheduler_accounting_path="):
                    Path(line.split("=", 1)[1]).unlink()
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250",
                                fingerprint_path=fpp)
        self.assertEqual(payload["status"], "FAIL")
        self.assertIn("SCHEDULER_ACCOUNTING_NOT_VERIFIED", payload["reasons"])

    def test_wrong_build_fingerprint_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json", binary_sha256="f" * 64)
            run = force250(root)
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250",
                                fingerprint_path=fpp)
        self.assertEqual(payload["status"], "FAIL")
        self.assertTrue(any("BINARY_SHA_MISMATCH" in r
                            for r in payload["reasons"]))

    def test_cutoff_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = force250(root)
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250",
                                fingerprint_path=fpp, expected_cutoff=300.0)
        self.assertEqual(payload["status"], "FAIL")
        self.assertTrue(any("CUTOFF_DIFFERS_FROM_EXPECTED" in r
                            for r in payload["reasons"]))

    def test_incomplete_force_table_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = force250(root)
            lines = run["output"].read_text(encoding="utf-8").splitlines()
            lines = [line for line in lines
                     if not line.strip().startswith("FORCES|    46")]
            run["output"].write_text("\n".join(lines) + "\n",
                                     encoding="utf-8")
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250",
                                fingerprint_path=fpp)
        self.assertEqual(payload["status"], "FAIL")
        self.assertFalse(payload.get("force_table_complete", False))

    def test_nonzero_exit_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = fx.force_run(root, project="phase26_upa_neutral_c1_force250",
                               basename="upa_neutral_c1_force250.inp",
                               cutoff=250.0, job_id="810250")
            (run["dir"] / "upa_neutral_c1_force250.exit_code").write_text(
                "2\n", encoding="utf-8")
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250",
                                fingerprint_path=fpp)
        self.assertEqual(payload["status"], "FAIL")
        self.assertIn("EXIT_CODE=2", payload["reasons"])

    def test_validate_rejects_tampered_status(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = force250(root)
            payload = fq.qc_run(run["input"], job_id="force250_reference",
                                scheduler_job_id="810250", fingerprint_path=fpp)
            path = root / "qc.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            verdict = fq.validate(path, fingerprint_path=fpp)
            self.assertTrue(verdict["ok"], verdict["reasons"])
            payload["status"] = "FAIL"
            path.write_text(json.dumps(payload), encoding="utf-8")
            verdict = fq.validate(path, fingerprint_path=fpp)
        self.assertFalse(verdict["ok"])
        self.assertIn("STATUS_CHANGED", verdict["reasons"])

    def in_(self, payload, token):
        self.assertTrue(any(token in r for r in payload["reasons"]),
                        payload["reasons"])


if __name__ == "__main__":
    unittest.main()
