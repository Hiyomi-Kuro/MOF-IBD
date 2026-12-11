"""Phase 26 promotion tests: only a real, job-bound, re-validated evidence passes."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase26_fixtures as fx
import phase26_force_run_qc as force_run
import phase26_hpc_gate as gate
import phase26_job_manifest as manifest
import phase26_promote as promote
import phase26_register_jobs as register

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "00_项目管理/Phase26_HPC_submission_bundle"


class PromotionTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.bundle = self.root / "bundle"
        shutil.copytree(BUNDLE, self.bundle,
                        ignore=shutil.ignore_patterns("runs", "jobs", "qc"))
        self.qc = self.bundle / "qc"
        self.qc.mkdir()
        self.fingerprint = self.bundle / "target_build_fingerprint.json"
        self._smoke()

    def tearDown(self):
        self._tmp.cleanup()

    # ---- helpers ------------------------------------------------------
    def _smoke(self):
        run_dir = self.bundle / "runs/smoke_water_dimer"
        run_dir.mkdir(parents=True)
        atoms = list(p24fx.WATER_DIMER)
        inp = p24fx.write_input(run_dir / "smoke_water_dimer_energy_force.inp",
                                atoms, run_type="ENERGY_FORCE",
                                project="phase26_smoke_water_dimer", forces=True)
        out = inp.with_suffix(".out")
        out.write_text(p24fx.energy_force_out(atoms), encoding="utf-8")
        inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
        pf = fx.preflight(run_dir / "preflight.json", job_id="424242")
        fx.resources(inp.with_suffix(".resources"), run_dir=run_dir,
                     project="phase26_smoke_water_dimer", inp=inp, out=out,
                     job_id="424242", preflight_path=pf)
        payload = gate.build(inp, job_id="smoke_water_dimer", preflight_path=pf)
        self.assertEqual(payload["status"], "PASS", payload["reasons"])
        (self.qc / "smoke_qc.json").write_text(json.dumps(payload),
                                               encoding="utf-8")
        from phase26_fingerprint import freeze_from_smoke
        freeze_from_smoke(self.qc / "smoke_qc.json", pf,
                          inp.with_suffix(".resources"), self.fingerprint)
        self.smoke_run = run_dir
        self.smoke_qc = self.qc / "smoke_qc.json"

    def _force_run(self, *, dest: str, job_id: str, project: str,
                   basename: str, cutoff: float, scheduler_id: str,
                   scale: float = 1.0):
        row = manifest.find(manifest.load(self.bundle), job_id)
        run_dir = self.bundle / dest
        run_dir.mkdir(parents=True)
        inp = run_dir / basename
        shutil.copyfile(self.bundle / row["input"], inp)
        atoms = p24fx.atoms46()
        forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
                  for i in range(46)]
        out = inp.with_suffix(".out")
        out.write_text(p24fx.energy_force_out(
            atoms, forces=[(x * scale, y * scale, z * scale)
                           for x, y, z in forces]), encoding="utf-8")
        inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
        pf = fx.preflight(run_dir / "preflight.json", job_id=scheduler_id)
        fx.resources(inp.with_suffix(".resources"), run_dir=run_dir,
                     project=project, inp=inp, out=out, job_id=scheduler_id,
                     preflight_path=pf)
        return inp, scheduler_id, row

    def _force_qc(self, job_id: str, inp: Path, scheduler_id: str,
                  cutoff: float) -> Path:
        payload = force_run.qc_run(
            inp, job_id=job_id, scheduler_job_id=scheduler_id,
            fingerprint_path=self.fingerprint, expected_cutoff=cutoff,
            manifest_input_sha=manifest.find(manifest.load(self.bundle),
                                             job_id)["input_sha256"])
        path = self.qc / f"{job_id}_run_qc.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.assertEqual(payload["status"], "PASS", payload["reasons"])
        return path

    def _promote_force250(self):
        return promote.promote(self.bundle, job_id="force250_reference",
                               evidence=self.smoke_qc,
                               fingerprint_path=self.fingerprint)

    # ---- tests --------------------------------------------------------
    def test_smoke_evidence_promotes_force250_and_completes_smoke(self):
        result = self._promote_force250()
        rows = {r["job_id"]: r for r in manifest.load(self.bundle)}
        self.assertEqual(rows["force250_reference"]["status"], "READY")
        self.assertEqual(rows["smoke_water_dimer"]["status"], "COMPLETED")
        self.assertEqual(len(result["changed"]), 2)
        log = (self.bundle / "promotion_log.jsonl").read_text(
            encoding="utf-8").splitlines()
        self.assertEqual(len(log), 2)
        record = json.loads(log[0])
        self.assertIn("previous_status", record)
        self.assertIn("evidence_sha256", record)
        self.assertIn("validator_version", record)

    def test_force_chain_reaches_ready(self):
        self._promote_force250()
        inp250, sid250, _ = self._force_run(
            dest="runs/force250_reference", job_id="force250_reference",
            project="phase26_upa_neutral_c1_force250",
            basename="upa_neutral_c1_force250.inp", cutoff=250.0,
            scheduler_id="830250")
        q250 = self._force_qc("force250_reference", inp250, sid250, 250.0)
        promote.promote(self.bundle, job_id="force300", evidence=q250,
                        fingerprint_path=self.fingerprint)
        rows = {r["job_id"]: r for r in manifest.load(self.bundle)}
        self.assertEqual(rows["force300"]["status"], "READY")
        self.assertEqual(rows["force250_reference"]["status"], "COMPLETED")

    def test_wrong_evidence_kind_is_rejected(self):
        inp250, sid250, _ = self._force_run(
            dest="runs/force250_reference", job_id="force250_reference",
            project="phase26_upa_neutral_c1_force250",
            basename="upa_neutral_c1_force250.inp", cutoff=250.0,
            scheduler_id="830250")
        q250 = self._force_qc("force250_reference", inp250, sid250, 250.0)
        before = (self.bundle / "job_manifest.csv").read_bytes()
        with self.assertRaises(promote.PromotionError):
            promote.promote(self.bundle, job_id="force250_reference",
                            evidence=q250, fingerprint_path=self.fingerprint)
        self.assertEqual((self.bundle / "job_manifest.csv").read_bytes(), before)

    def test_hand_written_pass_json_is_rejected(self):
        fake = self.qc / "fake.json"
        fake.write_text(json.dumps({
            "kind": "phase26_smoke_qc", "phase": 26, "status": "PASS",
            "scope": "TARGET_CLUSTER", "job_id": "smoke_water_dimer"}),
            encoding="utf-8")
        with self.assertRaises(promote.PromotionError):
            promote.promote(self.bundle, job_id="force250_reference",
                            evidence=fake, fingerprint_path=self.fingerprint)

    def test_evidence_from_another_job_is_rejected(self):
        inp250, sid250, _ = self._force_run(
            dest="runs/force250_reference", job_id="force250_reference",
            project="phase26_upa_neutral_c1_force250",
            basename="upa_neutral_c1_force250.inp", cutoff=250.0,
            scheduler_id="830250")
        q250 = self._force_qc("force250_reference", inp250, sid250, 250.0)
        data = json.loads(q250.read_text(encoding="utf-8"))
        data["job_id"] = "force300"
        q250.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(promote.PromotionError):
            promote.promote(self.bundle, job_id="force250_reference",
                            evidence=q250, fingerprint_path=self.fingerprint)

    def test_tampered_raw_output_is_rejected(self):
        self._promote_force250()
        inp250, sid250, _ = self._force_run(
            dest="runs/force250_reference", job_id="force250_reference",
            project="phase26_upa_neutral_c1_force250",
            basename="upa_neutral_c1_force250.inp", cutoff=250.0,
            scheduler_id="830250")
        q250 = self._force_qc("force250_reference", inp250, sid250, 250.0)
        inp250.with_suffix(".out").write_text(
            inp250.with_suffix(".out").read_text(encoding="utf-8") + "# tamper\n",
            encoding="utf-8")
        with self.assertRaises(promote.PromotionError):
            promote.promote(self.bundle, job_id="force300", evidence=q250,
                            fingerprint_path=self.fingerprint)

    def test_wrong_fingerprint_is_rejected(self):
        self._promote_force250()
        inp250, sid250, _ = self._force_run(
            dest="runs/force250_reference", job_id="force250_reference",
            project="phase26_upa_neutral_c1_force250",
            basename="upa_neutral_c1_force250.inp", cutoff=250.0,
            scheduler_id="830250")
        q250 = self._force_qc("force250_reference", inp250, sid250, 250.0)
        fake = fx.fingerprint(self.root / "wrong_fp.json",
                              binary_sha256="f" * 64)
        with self.assertRaises(promote.PromotionError):
            promote.promote(self.bundle, job_id="force300", evidence=q250,
                            fingerprint_path=fake)

    def test_prerequisite_that_has_not_run_is_rejected(self):
        screen_dir = self.bundle / "runs/screen/A"
        screen_dir.mkdir(parents=True)
        inp = p24fx.write_input(screen_dir / "screen_A.inp", p24fx.atoms46(),
                                project="phase26_screen_A")
        register.register_input(self.bundle, {
            "job_id": "upa_neutral_c1_screen_A",
            "job_group": "optimizer_screen",
            "input": inp.relative_to(self.bundle).as_posix(),
            "run_dir": "runs/screen/A",
            "prerequisite": "force300",
        })
        with self.assertRaises(promote.PromotionError):
            promote.promote(self.bundle, group="optimizer_screen",
                            evidence=self.smoke_qc,
                            fingerprint_path=self.fingerprint)

    def test_second_promotion_is_idempotent(self):
        self._promote_force250()
        before = (self.bundle / "job_manifest.csv").read_bytes()
        result = self._promote_force250()
        self.assertTrue(result["idempotent"])
        self.assertEqual(before, (self.bundle / "job_manifest.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
