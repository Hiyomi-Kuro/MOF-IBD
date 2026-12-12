"""Phase 28 BOM-tolerant evidence JSON tests (F28-02).

All JSON here is synthetic.  Nothing is a QM result.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase26_fingerprint as fp
import phase26_fixtures as fx
import phase26_force_compare as fc
import phase26_force_run_qc as fq
import phase26_screen_qc as screen_qc
import phase28_evidence as evidence

BOM = b"\xef\xbb\xbf"


def write(path: Path, payload: dict, *, bom: bool = False) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(payload, indent=2).encode("utf-8")
    path.write_bytes(BOM + data if bom else data)
    return path


class EvidenceReaderTests(unittest.TestCase):
    def test_plain_utf8_and_bom_both_parse(self):
        with tempfile.TemporaryDirectory() as d:
            plain = write(Path(d) / "plain.json", {"a": 1})
            bom = write(Path(d) / "bom.json", {"a": 1}, bom=True)
            self.assertEqual(evidence.load(plain), {"a": 1})
            self.assertEqual(evidence.load(bom), {"a": 1})

    def test_sha_is_over_the_original_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            plain = write(Path(d) / "plain.json", {"a": 1})
            bom = write(Path(d) / "bom.json", {"a": 1}, bom=True)
            self.assertNotEqual(evidence.sha256_file(plain),
                                evidence.sha256_file(bom))
            self.assertEqual(evidence.sha256_file(bom),
                             evidence.sha256_bytes(bom.read_bytes()))

    def test_empty_file_is_rejected_with_reason(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "empty.json"
            path.write_bytes(b"")
            with self.assertRaises(evidence.EvidenceError) as ctx:
                evidence.load(path)
            self.assertIn("EVIDENCE_EMPTY", str(ctx.exception))

    def test_truncated_json_is_rejected_with_reason(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "cut.json"
            path.write_bytes(BOM + b'{"kind": "phase26_smoke_qc", "sta')
            with self.assertRaises(evidence.EvidenceError) as ctx:
                evidence.load(path)
            self.assertIn("EVIDENCE_JSON_INVALID", str(ctx.exception))
            self.assertNotIsInstance(ctx.exception, json.JSONDecodeError)

    def test_non_object_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "list.json"
            path.write_bytes(b"[1, 2, 3]")
            with self.assertRaises(evidence.EvidenceError) as ctx:
                evidence.load(path)
            self.assertIn("EVIDENCE_NOT_OBJECT", str(ctx.exception))

    def test_utf16_is_rejected_as_not_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "utf16.json"
            path.write_bytes('{"a": 1}'.encode("utf-16"))
            with self.assertRaises(evidence.EvidenceError) as ctx:
                evidence.load(path)
            self.assertIn("EVIDENCE_NOT_UTF8", str(ctx.exception))

    def test_missing_file_is_rejected(self):
        with self.assertRaises(evidence.EvidenceError):
            evidence.load(Path("does-not-exist-28.json"))

    def test_loads_text_accepts_bom(self):
        self.assertEqual(evidence.loads_text("\ufeff{\"a\": 2}"), {"a": 2})


class BomEvidenceIntegrationTests(unittest.TestCase):
    def test_bom_fingerprint_is_accepted_and_content_checked(self):
        with tempfile.TemporaryDirectory() as d:
            path = fx.fingerprint(Path(d) / "fp.json")
            payload = json.loads(path.read_text(encoding="utf-8"))
            write(path, payload, bom=True)
            loaded = fp.load(path)
        self.assertEqual(loaded["status"], "FROZEN")

    def test_bom_cutoff_comparison_still_validates(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            ref = fx.force_run(root, project="phase26_upa_neutral_c1_force250",
                               basename="upa_neutral_c1_force250.inp",
                               cutoff=250.0, job_id="820250")
            forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
                      for i in range(46)]
            cand = fx.force_run(
                root, project="phase26_upa_neutral_c1_force300",
                basename="upa_neutral_c1_force300.inp", cutoff=300.0,
                job_id="820300",
                forces=[(x * 1.02, y * 1.02, z * 1.02)
                        for x, y, z in forces])
            q250 = fq.qc_run(ref["input"], job_id="force250_reference",
                             scheduler_job_id="820250", fingerprint_path=fpp,
                             expected_cutoff=250.0)
            q300 = fq.qc_run(cand["input"], job_id="force300",
                             scheduler_job_id="820300", fingerprint_path=fpp,
                             expected_cutoff=300.0)
            q250_path = write(root / "q250.json", q250)
            q300_path = write(root / "q300.json", q300, bom=True)
            result = fc.compare(q250_path, q300_path, fingerprint_path=fpp)
            comparison = write(root / "comparison.json", result, bom=True)
            verdict = fc.validate_qc(comparison, fingerprint_path=fpp,
                                     expected_cutoff=300.0)
        self.assertTrue(verdict["ok"], verdict["reasons"])

    def test_bom_comparison_with_tampered_metric_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            ref = fx.force_run(root, project="phase26_upa_neutral_c1_force250",
                               basename="upa_neutral_c1_force250.inp",
                               cutoff=250.0, job_id="820250")
            forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
                      for i in range(46)]
            cand = fx.force_run(
                root, project="phase26_upa_neutral_c1_force300",
                basename="upa_neutral_c1_force300.inp", cutoff=300.0,
                job_id="820300",
                forces=[(x * 1.02, y * 1.02, z * 1.02)
                        for x, y, z in forces])
            q250 = fq.qc_run(ref["input"], job_id="force250_reference",
                             scheduler_job_id="820250", fingerprint_path=fpp,
                             expected_cutoff=250.0)
            q300 = fq.qc_run(cand["input"], job_id="force300",
                             scheduler_job_id="820300", fingerprint_path=fpp,
                             expected_cutoff=300.0)
            result = fc.compare(write(root / "q250.json", q250),
                                write(root / "q300.json", q300),
                                fingerprint_path=fpp)
            result["comparison"]["force_component_correlation"] = 0.5
            path = write(root / "comparison.json", result, bom=True)
            verdict = fc.validate_qc(path, fingerprint_path=fpp)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("TAMPERED" in r for r in verdict["reasons"]),
                        verdict["reasons"])

    def test_bom_screen_qc_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = fx.screen_scene(root)
            payload = json.loads(scene["qc_path"].read_text(encoding="utf-8"))
            write(scene["qc_path"], payload, bom=True)
            verdict = screen_qc.validate(scene["qc_path"],
                                         fingerprint_path=scene["fingerprint"])
        self.assertTrue(verdict["ok"], verdict["reasons"])

    def test_bom_screen_qc_with_missing_candidate_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = fx.screen_scene(root)
            payload = json.loads(scene["qc_path"].read_text(encoding="utf-8"))
            payload["selected_candidate"].pop("wfn_sha256")
            write(scene["qc_path"], payload, bom=True)
            verdict = screen_qc.validate(scene["qc_path"],
                                         fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])

    def test_broken_evidence_returns_reasons_not_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "broken.json"
            path.write_bytes(BOM + b'{"kind":')
            verdict = screen_qc.validate(path,
                                         fingerprint_path=Path(d) / "missing.json")
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("EVIDENCE_JSON_INVALID" in reason
                            for reason in verdict["reasons"]),
                        verdict["reasons"])


if __name__ == "__main__":
    unittest.main()
