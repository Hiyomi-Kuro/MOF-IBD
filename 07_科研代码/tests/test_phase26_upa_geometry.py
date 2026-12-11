"""Phase 26 UPA geometry evidence tests."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase24_fixtures as p24fx
import phase24_upa_geometry as p24geo
import phase26_final_frame as frame
import phase26_fixtures as fx
import phase26_upa_geometry as geometry


def geo_run(root: Path, *, converged: bool = True, flags_yes: bool = True,
            criteria_ok: bool = True, hit_max: bool = False,
            project: str = "phase26_geo_stage") -> dict:
    run_dir = root / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    atoms = p24fx.atoms46()
    inp = p24fx.write_input(run_dir / "stage_s1.inp", atoms, cutoff=300.0,
                            run_type="GEO_OPT", project=project, max_iter=5)
    out = inp.with_suffix(".out")
    out.write_text(p24fx.geo_opt_out(steps=3, converged=converged,
                                     flags_yes=flags_yes,
                                     criteria_ok=criteria_ok,
                                     hit_max=hit_max), encoding="utf-8")
    frames = [p24fx.atoms46(delta=0.001 * k) for k in range(4)]
    traj = run_dir / f"{project}-pos-1.xyz"
    p24fx.write_trajectory(traj, frames)
    restart = run_dir / f"{project}-1.restart"
    p24fx.write_restart(restart, frames[-1])
    wfn = run_dir / f"{project}-RESTART.wfn"
    wfn.write_bytes(b"SYNTHETIC_TEST_ONLY geometry wfn\n")
    final = run_dir / f"{project}-final.xyz"
    frame.extract(traj, final)
    inp.with_suffix(".exit_code").write_text("0\n", encoding="utf-8")
    pf = fx.preflight(run_dir / "preflight.json", job_id="840001")
    fx.resources(inp.with_suffix(".resources"), run_dir=run_dir, project=project,
                 inp=inp, out=out, job_id="840001", preflight_path=pf,
                 trajectory=str(traj), wfn=str(wfn), restart=str(restart),
                 final_xyz=str(final), output_wfn=str(wfn))
    return {"input": inp, "output": out, "final": final, "trajectory": traj,
            "restart": restart, "wfn": wfn, "dir": run_dir,
            "preflight": pf, "resources": inp.with_suffix(".resources")}


class GeometryTests(unittest.TestCase):
    def test_converged_single_frame_is_valid_and_frequency_unverified(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = geo_run(root)
            payload = geometry.build_evidence(run["input"], run["final"],
                                              fingerprint_path=fpp,
                                              expected_cutoff=300.0)
            self.assertTrue(payload["evidence_valid"], payload["reasons"])
            self.assertTrue(payload["converged"])
            self.assertEqual(payload["frequency_status"],
                             "GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED")
            self.assertFalse(payload["frequency_verified"])
            path = root / "evidence.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            verdict = geometry.validate(path, fingerprint_path=fpp,
                                        expected_cutoff=300.0)
        self.assertTrue(verdict["ok"], verdict["reasons"])
        self.assertTrue(verdict["converged"])

    def test_over_limit_criteria_is_not_converged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = geo_run(root, criteria_ok=False)
            payload = geometry.build_evidence(run["input"], run["final"],
                                              fingerprint_path=fpp)
        self.assertFalse(payload["converged"])
        self.assertTrue(payload["evidence_valid"])
        self.assertTrue(any("CRITERION_OVER_LIMIT" in r
                            for r in payload["criteria_problems"]))

    def test_max_iter_stop_is_not_converged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = geo_run(root, converged=False, hit_max=True)
            payload = geometry.build_evidence(run["input"], run["final"],
                                              fingerprint_path=fpp)
        self.assertFalse(payload["converged"])

    def test_final_xyz_must_equal_last_frame(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = geo_run(root)
            p24fx.write_trajectory(run["trajectory"],
                                   [p24fx.atoms46(delta=0.001 * k)
                                    for k in range(3)] + [p24fx.atoms46(delta=0.05)])
            payload = geometry.build_evidence(run["input"], run["final"],
                                              fingerprint_path=fpp)
        self.assertFalse(payload["evidence_valid"])
        self.assertTrue(any("FINAL_XYZ_NOT_LAST_FRAME" in r
                            for r in payload["reasons"]))

    def test_restart_must_match(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = geo_run(root)
            p24fx.write_restart(run["restart"], p24fx.atoms46(delta=0.5))
            payload = geometry.build_evidence(run["input"], run["final"],
                                              fingerprint_path=fpp)
        self.assertFalse(payload["evidence_valid"])
        self.assertTrue(any("RESTART_COORD_DELTA" in r
                            for r in payload["reasons"]))

    def test_validate_detects_tampered_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fpp = fx.fingerprint(root / "fp.json")
            run = geo_run(root)
            payload = geometry.build_evidence(run["input"], run["final"],
                                              fingerprint_path=fpp)
            payload["output_sha256"] = "0" * 64
            path = root / "evidence.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            verdict = geometry.validate(path, fingerprint_path=fpp)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("OUTPUT_SHA_CHANGED" in r
                            for r in verdict["reasons"]), verdict["reasons"])

    def test_final_frame_extractor_refuses_single_frame(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            traj = root / "one-pos-1.xyz"
            p24fx.write_trajectory(traj, [p24fx.atoms46()])
            with self.assertRaises(frame.FrameError):
                frame.extract(traj, root / "final.xyz")

    def test_final_frame_extractor_is_independent(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            traj = root / "t-pos-1.xyz"
            p24fx.write_trajectory(traj, [p24fx.atoms46(delta=0.001 * k)
                                          for k in range(3)])
            info = frame.extract(traj, root / "final.xyz")
            single = p24geo.read_single_frame(root / "final.xyz")
        self.assertEqual(info["trajectory"]["n_frames"], 3)
        self.assertEqual(info["final_xyz"]["n_atoms"], 46)
        self.assertEqual(single["n_frames"], 1)


if __name__ == "__main__":
    unittest.main()
