"""Phase 26 250/300 Ry comparison tests."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import phase26_fixtures as fx
import phase26_force_compare as fc
import phase26_force_run_qc as fq


def pair(root: Path, *, scale: float = 1.02, cutoff: float = 300.0,
         ref_job: str = "820250", cand_job: str = "820300"):
    fpp = fx.fingerprint(root / "fp.json")
    ref = fx.force_run(root, project="phase26_upa_neutral_c1_force250",
                       basename="upa_neutral_c1_force250.inp", cutoff=250.0,
                       job_id=ref_job)
    forces = [(2e-5 * (i + 1), -3e-5 * (i + 1), 5e-6 * (i + 1))
              for i in range(46)]
    cand = fx.force_run(root, project=f"phase26_upa_neutral_c1_force{int(cutoff)}",
                        basename=f"upa_neutral_c1_force{int(cutoff)}.inp",
                        cutoff=cutoff, job_id=cand_job,
                        forces=[(x * scale, y * scale, z * scale)
                                for x, y, z in forces])
    q250 = fq.qc_run(ref["input"], job_id="force250_reference",
                     scheduler_job_id=ref_job, fingerprint_path=fpp,
                     expected_cutoff=250.0)
    q300 = fq.qc_run(cand["input"], job_id=f"force{int(cutoff)}",
                     scheduler_job_id=cand_job, fingerprint_path=fpp,
                     expected_cutoff=cutoff)
    q250_path = root / "force250_run_qc.json"
    q300_path = root / "force300_run_qc.json"
    q250_path.write_text(json.dumps(q250), encoding="utf-8")
    q300_path.write_text(json.dumps(q300), encoding="utf-8")
    return {"fingerprint": fpp, "ref": ref, "cand": cand,
            "q250": q250, "q300": q300, "q250_path": q250_path,
            "q300_path": q300_path}


class ForceComparisonTests(unittest.TestCase):
    def test_valid_pair_passes_frozen_criteria(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = pair(root)
            result = fc.compare(scene["q250_path"], scene["q300_path"],
                                fingerprint_path=scene["fingerprint"])
            self.assertEqual(result["status"], "PASS", result.get("reason"))
            self.assertEqual(result["reference_cutoff_Ry"], 250.0)
            self.assertEqual(result["candidate_cutoff_Ry"], 300.0)
            self.assertTrue(result["evaluation"]["pass"])
            detail = fc.write_detail(result, root / "detail.csv")
            self.assertEqual(detail["n_atoms"], 46)
            path = root / "comparison.json"
            path.write_text(json.dumps(result), encoding="utf-8")
            verdict = fc.validate_qc(path, fingerprint_path=scene["fingerprint"],
                                     expected_cutoff=300.0,
                                     detail_path=root / "detail.csv")
        self.assertTrue(verdict["ok"], verdict["reasons"])

    def test_two_250_runs_are_not_a_cutoff_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = pair(root, cutoff=300.0)
            data = json.loads(scene["q300_path"].read_text(encoding="utf-8"))
            data["cutoff_Ry"] = 250.0
            scene["q300_path"].write_text(json.dumps(data), encoding="utf-8")
            result = fc.compare(scene["q250_path"], scene["q300_path"],
                                fingerprint_path=scene["fingerprint"])
        self.assertEqual(result["status"], "INVALID")

    def test_prepared_candidate_without_run_is_not_comparable(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = pair(root)
            scene["cand"]["output"].unlink()
            result = fc.compare(scene["q250_path"], scene["q300_path"],
                                fingerprint_path=scene["fingerprint"])
        self.assertEqual(result["status"], "INVALID")

    def test_tampered_comparison_metric_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = pair(root)
            result = fc.compare(scene["q250_path"], scene["q300_path"],
                                fingerprint_path=scene["fingerprint"])
            result["comparison"]["max_component_error_Ha_bohr"] = 999.0
            path = root / "comparison.json"
            path.write_text(json.dumps(result), encoding="utf-8")
            verdict = fc.validate_qc(path, fingerprint_path=scene["fingerprint"])
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("COMPARISON_FIELD_TAMPERED" in r
                            for r in verdict["reasons"]), verdict["reasons"])

    def test_tampered_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = pair(root)
            result = fc.compare(scene["q250_path"], scene["q300_path"],
                                fingerprint_path=scene["fingerprint"])
            path = root / "comparison.json"
            path.write_text(json.dumps(result), encoding="utf-8")
            csv_path = root / "detail.csv"
            fc.write_detail(result, csv_path)
            text = csv_path.read_text(encoding="utf-8-sig")
            rows = text.splitlines()
            cells = rows[1].split(",")
            cells[2] = "999.0"
            rows[1] = ",".join(cells)
            csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
            verdict = fc.validate_qc(path, fingerprint_path=scene["fingerprint"],
                                     detail_path=csv_path)
        self.assertFalse(verdict["ok"])
        self.assertTrue(any("DETAIL_CSV_TAMPERED" in r
                            for r in verdict["reasons"]), verdict["reasons"])

    def test_different_build_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = pair(root)
            scene["cand"]["resources"].write_text(
                scene["cand"]["resources"].read_text(encoding="utf-8").replace(
                    "data_dftd3_dat_sha256=",
                    "data_dftd3_dat_sha256=0" ), encoding="utf-8")
            result = fc.compare(scene["q250_path"], scene["q300_path"],
                                fingerprint_path=scene["fingerprint"])
        self.assertEqual(result["status"], "INVALID")

    def test_promotion_sequence_is_frozen(self):
        self.assertEqual(fc.promotion(300.0, {"pass": True})["next"],
                         "optimizer_screen")
        self.assertEqual(fc.promotion(300.0, {"pass": False})["cutoff"], 350.0)
        self.assertEqual(fc.promotion(350.0, {"pass": False})["cutoff"], 400.0)
        self.assertEqual(fc.promotion(400.0, {"pass": False})["next"],
                         "method_reassessment")
        self.assertEqual(fc.EXPECTED_CRITERIA_SHA,
                         "cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac")


if __name__ == "__main__":
    unittest.main()
