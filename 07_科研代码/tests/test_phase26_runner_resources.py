"""Phase 26 resource-record tests: no field concatenation, strict SHAs."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import phase26_fixtures as fx
import phase26_resources as res


class ResourceParserTests(unittest.TestCase):
    def test_phase25_concatenation_is_rejected(self):
        text = ("runner=phase25_run_one.sh\n"
                "scheduler_accounting_sha256=" + "a" * 64 +
                " echo OMP_NUM_THREADS=8\n")
        parsed = res.parse_text(text)
        self.assertIn("RESOURCE_LINE_MALFORMED:2:'scheduler_accounting_sha256="
                      + "a" * 64 + " echo OMP_NUM_THREADS=8'", parsed["problems"],
                      parsed)
        self.assertNotIn("OMP_NUM_THREADS", parsed["fields"])

    def test_duplicate_key_is_rejected(self):
        parsed = res.parse_text("exit_code=0\nexit_code=1\n")
        self.assertIn("RESOURCE_KEY_DUPLICATE:exit_code", parsed["problems"])

    def test_sha_must_be_64_hex(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            smoke = fx.smoke_run(root)
            path = smoke["resources"]
            text = path.read_text(encoding="utf-8")
            text = text.replace("binary_sha256=", "binary_sha256=ZZ", 1)
            path.write_text(text, encoding="utf-8")
            verdict = res.validate(path)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any(p.startswith("RESOURCE_SHA_INVALID:binary_sha256")
                            for p in verdict["problems"]), verdict["problems"])

    def test_numeric_fields_must_parse(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            smoke = fx.smoke_run(root)
            path = smoke["resources"]
            text = path.read_text(encoding="utf-8")
            text = text.replace("exit_code=0", "exit_code=zero")
            path.write_text(text, encoding="utf-8")
            verdict = res.validate(path)
        self.assertFalse(verdict["ok"])
        self.assertIn("RESOURCE_NUMERIC_INVALID:exit_code='zero'",
                      verdict["problems"])

    def test_accounting_sha_mismatch_invalidates(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            smoke = fx.smoke_run(root)
            path = smoke["resources"]
            text = path.read_text(encoding="utf-8")
            text = text.replace("scheduler_accounting_sha256=",
                                "scheduler_accounting_sha256=" + "0" * 64 + "\n#", 1)
            path.write_text(text, encoding="utf-8")
            verdict = res.validate(path)
        self.assertEqual(verdict["status"], "RESOURCE_EVIDENCE_INVALID")
        self.assertIn("RESOURCE_ACCOUNTING_SHA_MISMATCH", verdict["problems"])

    def test_accounting_file_missing_invalidates(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            smoke = fx.smoke_run(root)
            path = smoke["resources"]
            text = path.read_text(encoding="utf-8")
            for line in text.splitlines():
                if line.startswith("scheduler_accounting_path="):
                    acct = Path(line.split("=", 1)[1])
            acct.unlink()
            verdict = res.validate(path)
        self.assertIn("RESOURCE_ACCOUNTING_FILE_MISSING", verdict["problems"])

    def test_valid_smoke_record_passes(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_run(Path(d))
            verdict = res.validate(smoke["resources"])
        self.assertTrue(verdict["ok"], verdict["problems"])
        self.assertEqual(verdict["status"], "VALID")
        self.assertTrue(verdict["accounting"]["verified"])
        self.assertEqual(len(verdict["fields"]), len(set(verdict["fields"])))

    def test_atomic_write_rejects_invalid_values(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "r.resources"
            with self.assertRaises(res.ResourceError):
                res.write_atomic(dest, {"bad key": "1"})
            self.assertFalse(dest.exists())

    def test_every_required_key_appears_once(self):
        with tempfile.TemporaryDirectory() as d:
            smoke = fx.smoke_run(Path(d))
            text = smoke["resources"].read_text(encoding="utf-8")
        keys = [line.split("=", 1)[0] for line in text.splitlines() if "=" in line]
        self.assertEqual(len(keys), len(set(keys)))
        for key in res.REQUIRED:
            self.assertIn(key, keys)


if __name__ == "__main__":
    unittest.main()
