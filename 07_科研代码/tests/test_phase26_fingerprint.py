"""Phase 26 fingerprint tests: frozen only from a real smoke QC."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase26_fingerprint as fp
import phase26_fixtures as fx
import phase26_hpc_gate as gate


def smoke_qc(root: Path) -> dict:
    smoke = fx.smoke_run(root)
    qc = gate.build(smoke["input"], job_id="smoke_water_dimer",
                    preflight_path=smoke["preflight"])
    path = root / "smoke_qc.json"
    path.write_text(json.dumps(qc), encoding="utf-8")
    return {"smoke": smoke, "qc": qc, "path": path}


class FingerprintTests(unittest.TestCase):
    def test_freeze_from_valid_smoke_qc(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = smoke_qc(root)
            out = root / "target_build_fingerprint.json"
            payload = fp.freeze_from_smoke(scene["path"],
                                           scene["smoke"]["preflight"],
                                           scene["smoke"]["resources"], out)
            loaded = fp.load(out)
        self.assertEqual(payload["status"], "FROZEN")
        self.assertEqual(loaded["schema_version"], "phase26-fingerprint-v2")
        self.assertEqual(loaded["target"]["smoke_job_id"], "424242")
        self.assertEqual(loaded["target"]["cluster_identity"],
                         "slurm:synthetic-cluster")

    def test_non_pass_smoke_cannot_freeze(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = smoke_qc(root)
            data = json.loads(scene["path"].read_text(encoding="utf-8"))
            data["status"] = "FAIL"
            scene["path"].write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(fp.FingerprintError):
                fp.freeze_from_smoke(scene["path"],
                                     scene["smoke"]["preflight"],
                                     scene["smoke"]["resources"],
                                     root / "fp.json")

    def test_tampered_smoke_output_cannot_freeze(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = smoke_qc(root)
            scene["smoke"]["output"].write_text(
                scene["smoke"]["output"].read_text(encoding="utf-8") + "#x\n",
                encoding="utf-8")
            with self.assertRaises(fp.FingerprintError):
                fp.freeze_from_smoke(scene["path"],
                                     scene["smoke"]["preflight"],
                                     scene["smoke"]["resources"],
                                     root / "fp.json")

    def test_template_is_not_frozen(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "fp.json"
            fp.write(fp.template(), path)
            self.assertEqual(fp.load(path, require_frozen=False)["status"],
                             "PENDING_TARGET_BUILD")
            with self.assertRaises(fp.FingerprintError):
                fp.load(path)

    def test_matches_allows_different_hostname(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            fingerprint = fp.load(fpp)
            resources = {
                "cluster_identity": fx.CLUSTER,
                "cp2k_version": fx.VERSION,
                "cp2k_source_revision": fx.REVISION,
                "binary_sha256": fx.BINARY_SHA,
                "hostname": "compute-99",
                **{f"data_{k.replace('.', '_')}_sha256": v
                   for k, v in fx.DATA_SHAS.items()},
            }
            verdict = fp.matches(fingerprint, resources)
        self.assertTrue(verdict["matches"], verdict["problems"])
        self.assertEqual(verdict["hostname_note"], "HOSTNAME_DIFFERS_ALLOWED")

    def test_matches_rejects_binary_and_data_changes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fingerprint = fp.load(fx.fingerprint(root / "fp.json"))
            resources = {
                "cluster_identity": fx.CLUSTER,
                "cp2k_version": fx.VERSION,
                "cp2k_source_revision": fx.REVISION,
                "binary_sha256": "f" * 64,
                "hostname": "compute-01",
                **{f"data_{k.replace('.', '_')}_sha256": v
                   for k, v in fx.DATA_SHAS.items()},
            }
            resources["data_dftd3_dat_sha256"] = "0" * 64
            verdict = fp.matches(fingerprint, resources)
        self.assertFalse(verdict["matches"])
        self.assertIn("BINARY_SHA_MISMATCH", verdict["problems"])
        self.assertIn("DATA_SHA_MISMATCH:dftd3.dat", verdict["problems"])

    def test_not_frozen_fingerprint_never_matches(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fingerprint = fp.load(fx.fingerprint(root / "fp.json",
                                                 status="PENDING_TARGET_BUILD"),
                                  require_frozen=False)
            verdict = fp.matches(fingerprint, {"cluster_identity": fx.CLUSTER})
        self.assertFalse(verdict["matches"])
        self.assertIn("FINGERPRINT_STATUS=PENDING_TARGET_BUILD",
                      verdict["problems"])

    def test_real_bundle_template_is_pending(self):
        root = Path(__file__).resolve().parents[2]
        path = (root / "00_项目管理/Phase26_HPC_submission_bundle/"
                "target_build_fingerprint.json")
        payload = fp.load(path, require_frozen=False)
        self.assertEqual(payload["status"], "PENDING_TARGET_BUILD")


if __name__ == "__main__":
    unittest.main()
