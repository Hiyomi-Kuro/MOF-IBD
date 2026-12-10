#!/usr/bin/env python
"""Phase 22 HPC bundle tests: manifest is the only door to submission."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "scripts"))

import phase22_verify_bundle as verify  # noqa: E402

BUNDLE = ROOT / "00_项目管理" / "Phase22_HPC_submission_bundle"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_bundle(tmp: Path) -> Path:
    dest = tmp / "bundle"
    shutil.copytree(BUNDLE, dest)
    return dest


def read_manifest(bundle: Path) -> tuple:
    with (bundle / "job_manifest.csv").open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return list(rows[0]), rows


def write_manifest(bundle: Path, fields, rows):
    with (bundle / "job_manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def rewrite_sums(bundle: Path):
    rows = []
    for p in sorted(bundle.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.csv" and not verify.is_runtime(p):
            rows.append({"relative_path": p.relative_to(bundle).as_posix(),
                         "sha256": sha(p), "bytes": p.stat().st_size})
    with (bundle / "SHA256SUMS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["relative_path", "sha256", "bytes"])
        w.writeheader()
        w.writerows(rows)


class TestRealBundle(unittest.TestCase):
    def test_real_bundle_verifies(self):
        result = verify.verify(BUNDLE)
        self.assertTrue(result["ok"], result["problems"])
        self.assertEqual(result["n_inputs"], 19)

    def test_groups_and_counts(self):
        result = verify.verify(BUNDLE)
        self.assertEqual(result["groups"]["smoke_test"], 1)
        self.assertEqual(result["groups"]["force_convergence"], 1)
        self.assertEqual(result["groups"]["optimizer_screen"], 4)
        self.assertEqual(result["groups"]["improper_C16"], 13)
        self.assertEqual(result["groups"]["optimizer_continuation"], 0)
        self.assertEqual(result["groups"]["improper_C17"], 0)

    def test_only_smoke_and_force_are_ready(self):
        _, rows = read_manifest(BUNDLE)
        ready = {r["job_group"] for r in rows if r["status"] == "READY"}
        self.assertEqual(ready, {"smoke_test", "force_convergence"})

    def test_fire_and_fused_and_production_absent(self):
        _, rows = read_manifest(BUNDLE)
        names = {Path(r["input"]).name for r in rows}
        self.assertNotIn("upa_fire.inp", names)
        self.assertNotIn("upa_fire2.inp", names)
        self.assertNotIn("upa_bfgs_tr010_production.inp", names)
        self.assertFalse(any(n.startswith("fused_") for n in names))

    def test_excluded_registry(self):
        with (BUNDLE / "excluded_registry.csv").open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        by = {r["file"]: r for r in rows}
        self.assertEqual(by["upa_fire.inp"]["disposition"], "EXCLUDED_INPUT_ERROR")
        self.assertEqual(by["upa_fire2.inp"]["disposition"], "EXCLUDED_INPUT_ERROR")
        self.assertEqual(by["upa_bfgs_tr010_production.inp"]["disposition"], "HELD_UNTIL_SCREEN")
        fused = [r for r in rows if r["file"].startswith("fused_")]
        self.assertEqual(len(fused), 13)
        self.assertTrue(all(r["disposition"] == "INVALID_GEOMETRY_PENDING_REBUILD"
                            for r in fused))
        unlisted = {r["file"] for r in rows if r["listed_in_phase21_job_manifest"] == "False"}
        self.assertEqual(unlisted, {"upa_fire.inp", "upa_fire2.inp"})

    def test_inputs_and_sums_are_one_to_one(self):
        with (BUNDLE / "SHA256SUMS.csv").open(encoding="utf-8-sig", newline="") as fh:
            sums = {r["relative_path"]: r["sha256"] for r in csv.DictReader(fh)}
        _, rows = read_manifest(BUNDLE)
        self.assertEqual({r["input"] for r in rows},
                         {k for k in sums if k.endswith(".inp")})
        for r in rows:
            self.assertEqual(r["input_sha256"], sums[r["input"]])

    def test_scripts_are_dry_run_by_default(self):
        for name in ("submit_phase22_slurm.sh", "submit_phase22_pbs.sh"):
            text = (BUNDLE / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("--submit", text)
            self.assertIn("READY", text)
            self.assertNotIn("inputs/*/*.inp", text)
            self.assertIn("dry-run", text.lower())
        run = (BUNDLE / "scripts" / "run_phase22_one.sh").read_text(encoding="utf-8")
        self.assertIn("refusing to overwrite", run)
        self.assertIn("input SHA mismatch", run)
        self.assertIn("RSS_UNAVAILABLE", run)
        self.assertIn("output_sha256", run)


class TestMutationDetection(unittest.TestCase):
    def test_orphan_input_detected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            orphan = bundle / "inputs" / "optimizer_screen" / "upa_fire.inp"
            orphan.write_text("&GLOBAL\n&END GLOBAL\n", encoding="utf-8")
            rewrite_sums(bundle)
            result = verify.verify(bundle)
            self.assertFalse(result["ok"])
            self.assertTrue(any("ORPHAN_INPUT" in p for p in result["problems"]))

    def test_missing_manifest_input_detected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            target = next((bundle / "inputs" / "optimizer_screen").glob("*.inp"))
            target.unlink()
            rewrite_sums(bundle)
            result = verify.verify(bundle)
            self.assertFalse(result["ok"])
            self.assertTrue(any("MANIFEST_INPUT_MISSING" in p for p in result["problems"]))

    def test_ready_without_promotion_detected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            fields, rows = read_manifest(bundle)
            for r in rows:
                if r["job_group"] == "optimizer_screen":
                    r["status"] = "READY"
            write_manifest(bundle, fields, rows)
            rewrite_sums(bundle)
            result = verify.verify(bundle)
            self.assertFalse(result["ok"])
            self.assertTrue(any("READY_WITHOUT_PROMOTION" in p for p in result["problems"]))

    def test_promotion_log_allows_ready(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            fields, rows = read_manifest(bundle)
            for r in rows:
                if r["job_group"] == "optimizer_screen":
                    r["status"] = "READY"
            write_manifest(bundle, fields, rows)
            (bundle / "promotion_log.jsonl").write_text(
                json.dumps({"group": "optimizer_screen", "jobs": ["x"],
                            "reason": "force QC PASS", "status": "READY"}) + "\n",
                encoding="utf-8")
            rewrite_sums(bundle)
            result = verify.verify(bundle)
            self.assertTrue(result["ok"], result["problems"])

    def test_fire_in_manifest_detected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            fields, rows = read_manifest(bundle)
            row = dict(rows[0])
            row["job_id"] = "fire_bad"
            row["input"] = "inputs/smoke_test/upa_fire.inp"
            row["input_sha256"] = "0" * 64
            row["source_sha256"] = "0" * 64
            (bundle / row["input"]).write_text("&GLOBAL\n&END GLOBAL\n", encoding="utf-8")
            rows.append(row)
            write_manifest(bundle, fields, rows)
            rewrite_sums(bundle)
            result = verify.verify(bundle)
            self.assertFalse(result["ok"])
            self.assertTrue(any("EXCLUDED_INPUT_IN_MANIFEST" in p for p in result["problems"]))

    def test_tampered_input_sha_detected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            target = next((bundle / "inputs" / "optimizer_screen").glob("*.inp"))
            target.write_text(target.read_text(encoding="utf-8") + "\n# tampered\n",
                              encoding="utf-8")
            rewrite_sums(bundle)
            result = verify.verify(bundle)
            self.assertFalse(result["ok"])
            self.assertTrue(any("INPUT_SHA_MISMATCH" in p for p in result["problems"]))

    def test_duplicate_job_id_detected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = copy_bundle(Path(d))
            fields, rows = read_manifest(bundle)
            dup = dict(rows[1])
            dup["input"] = rows[0]["input"]
            dup["input_sha256"] = rows[0]["input_sha256"]
            rows.append(dup)
            write_manifest(bundle, fields, rows)
            rewrite_sums(bundle)
            result = verify.verify(bundle)
            self.assertFalse(result["ok"])
            self.assertTrue(any("DUPLICATE" in p for p in result["problems"]))


if __name__ == "__main__":
    unittest.main()
