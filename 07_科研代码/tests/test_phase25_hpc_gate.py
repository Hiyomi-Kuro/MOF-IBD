"""Phase 25 gate tests: job-bound preflight, fingerprint, smoke QC."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase25_fingerprint as fp
import phase25_fixtures as fx
import phase25_hpc_gate as gate


class PreflightScopeTests(unittest.TestCase):
    def test_smoke_on_compute_node_passes(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d))
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"])
        self.assertEqual(qc["status"], "PASS", qc["failures"])
        self.assertEqual(qc["scope"], "TARGET_CLUSTER")
        self.assertEqual(qc["scheduler_job_id"], "424242")
        self.assertEqual(qc["n_atoms"], 6)
        self.assertTrue(qc["force_table_complete"])

    def test_login_node_preflight_is_never_target(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d), unbound=True)
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"])
        self.assertEqual(qc["status"], "FAIL")
        self.assertIn("PREFLIGHT_NOT_JOB_BOUND", qc["failures"])
        self.assertNotEqual(qc["scope"], "TARGET_CLUSTER")

    def test_different_hostname_same_build_is_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d), preflight_host="login-01",
                                      resource_host="compute-07")
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"])
        self.assertEqual(qc["status"], "PASS", qc["failures"])
        self.assertEqual(qc["hostname_note"], "DIFFERENT_NODES_ALLOWED")

    def test_job_id_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d), job_id="111111")
            text = scene["resources"].read_text(encoding="utf-8")
            text = text.replace("job_id=111111", "job_id=424242")
            scene["resources"].write_text(text, encoding="utf-8")
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"])
        self.assertEqual(qc["status"], "FAIL")
        self.assertIn("PREFLIGHT_JOB_ID_MISMATCH", qc["failures"])

    def test_binary_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d), binary_sha="0" * 64)
            text = scene["resources"].read_text(encoding="utf-8")
            text = text.replace("binary_sha256=" + "0" * 64,
                                "binary_sha256=" + fx.BINARY_SHA)
            scene["resources"].write_text(text, encoding="utf-8")
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"])
        self.assertEqual(qc["status"], "FAIL")
        self.assertIn("PREFLIGHT_BINARY_SHA_MISMATCH", qc["failures"])

    def test_preflight_sha_not_recorded_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d))
            text = scene["resources"].read_text(encoding="utf-8")
            text = text.replace("preflight_sha256=", "preflight_sha256=NONE\n#")
            scene["resources"].write_text(text, encoding="utf-8")
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"])
        self.assertEqual(qc["status"], "FAIL")
        self.assertIn("RUN_PREFLIGHT_SHA_NOT_RECORDED", qc["failures"])


class FingerprintTests(unittest.TestCase):
    def test_freeze_and_cross_node_match(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d), preflight_host="compute-01",
                                      resource_host="compute-01")
            qc_path = Path(d) / "smoke_qc.json"
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"])
            qc_path.write_text(json.dumps(qc, indent=2), encoding="utf-8")
            out = Path(d) / "fingerprint.json"
            frozen = gate.freeze_fingerprint(qc_path, scene["preflight"],
                                             scene["resources"], out)
            self.assertEqual(frozen["status"], "FROZEN")
            self.assertEqual(frozen["target"]["smoke_job_id"], "424242")
            data = json.loads(out.read_text(encoding="utf-8"))
            # Another node with the same build must match.
            other = {"cluster_identity": fx.CLUSTER, "hostname": "compute-99",
                     "cp2k_version": fx.VERSION,
                     "cp2k_source_revision": fx.REVISION,
                     "binary_sha256": fx.BINARY_SHA,
                     **{fp.DATA_KEY[k]: v for k, v in fx.DATA_SHAS.items()}}
            verdict = fp.matches(data, other)
            self.assertTrue(verdict["matches"], verdict["problems"])
            self.assertEqual(verdict["hostname_note"], "HOSTNAME_DIFFERS_ALLOWED")

    def test_fingerprint_rejects_other_binary(self):
        with tempfile.TemporaryDirectory() as d:
            payload = fx.fingerprint(target={"binary_sha256": "1" * 64})
            path = fx.write_json(Path(d) / "fp.json", payload)
            resources = {"cluster_identity": fx.CLUSTER,
                         "cp2k_version": fx.VERSION,
                         "cp2k_source_revision": fx.REVISION,
                         "binary_sha256": fx.BINARY_SHA,
                         "hostname": "compute-01",
                         **{fp.DATA_KEY[k]: v for k, v in fx.DATA_SHAS.items()}}
            verdict = fp.matches(json.loads(path.read_text(encoding="utf-8")),
                                 resources)
        self.assertFalse(verdict["matches"])
        self.assertIn("BINARY_SHA_MISMATCH", verdict["problems"])

    def test_fingerprint_requires_frozen_status(self):
        with tempfile.TemporaryDirectory() as d:
            payload = fx.fingerprint(status="PENDING_TARGET_BUILD")
            path = fx.write_json(Path(d) / "fp.json", payload)
            resources = {"cluster_identity": fx.CLUSTER,
                         "cp2k_version": fx.VERSION,
                         "cp2k_source_revision": fx.REVISION,
                         "binary_sha256": fx.BINARY_SHA,
                         **{fp.DATA_KEY[k]: v for k, v in fx.DATA_SHAS.items()}}
            verdict = fp.matches(json.loads(path.read_text(encoding="utf-8")),
                                 resources)
        self.assertFalse(verdict["matches"])
        self.assertTrue(any("FINGERPRINT_STATUS" in p for p in verdict["problems"]))

    def test_smoke_qc_with_fingerprint_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as d:
            scene = fx.smoke_scenario(Path(d))
            payload = fx.fingerprint(target={"data_files": {
                **fx.DATA_SHAS, "GTH_POTENTIALS": "2" * 64}})
            path = fx.write_json(Path(d) / "fp.json", payload)
            qc = gate.build_smoke_qc(scene["input"], job_id="424242",
                                     preflight_path=scene["preflight"],
                                     fingerprint=json.loads(path.read_text(
                                         encoding="utf-8")))
        self.assertEqual(qc["status"], "FAIL")
        self.assertTrue(any("DATA_SHA_MISMATCH" in f for f in qc["failures"]))


if __name__ == "__main__":
    unittest.main()
