from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "07_科研代码" / "scripts"
SRC = ROOT / "07_科研代码" / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SCRIPTS))

from mof_ibd.zeopp_runtime import default_binary  # noqa: E402


def load_json(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


class Phase12BContractTests(unittest.TestCase):
    def test_resource_ledger_reverifies_migration_and_p0(self) -> None:
        binary = default_binary(ROOT)
        if not binary.is_file():
            self.skipTest(
                f"Zeo++ runtime not available on this checkout: {binary}; "
                "run 07_科研代码/scripts/setup_linux_env.sh on Ubuntu or restore the Windows runtime on Win11"
            )
        script = SCRIPTS / "phase12b_verify_inputs_and_software.py"
        with tempfile.TemporaryDirectory(prefix="phase12b_ledger_") as temp:
            out = Path(temp) / "status.csv"
            done = subprocess.run(
                [sys.executable, str(script), "--out", str(out)],
                cwd=ROOT, capture_output=True, text=True, errors="replace", timeout=600, check=False,
            )
            self.assertEqual(done.returncode, 0, done.stderr[-2000:])
            with out.open("r", encoding="utf-8-sig") as stream:
                rows = list(csv.DictReader(stream))
        migration = [r for r in rows if r["category"] == "migration_ledger"]
        self.assertEqual(len(migration), 6)
        self.assertTrue(all(r["status"] == "SHA256_MATCH" for r in migration))
        p0 = [r for r in rows if r["category"] == "p0_source"]
        self.assertTrue(p0)
        self.assertFalse([r for r in p0 if r["status"] != "PRESENT"])
        software = {r["item"]: r["status"] for r in rows if r["category"] == "software"}
        self.assertEqual(software[f"software:{binary.name}"], "AVAILABLE")

    def test_molecular_identity_regression(self) -> None:
        data = load_json("03_UPA分子研究/Phase12B_分子身份与微观态核验/phase12b_molecular_identity.json")
        self.assertEqual(data["candidates_checked"], 13)
        self.assertEqual(data["identity_match"], 13)
        self.assertEqual(data["identity_mismatch"], 0)
        self.assertEqual(data["regenerated_phase11_conformers"], "NO")
        self.assertEqual(data["ellagic_acid"]["pubchem"]["cid"], 5281855)
        self.assertEqual(
            data["ellagic_acid"]["rdkit_neutral"]["inchi_key"],
            "AFSDNFLWKVMVRB-UHFFFAOYSA-N",
        )
        self.assertGreaterEqual(data["ellagic_acid"]["unique_monoanions"], 1)
        self.assertGreaterEqual(data["ellagic_acid"]["unique_dianions"], 1)

    def test_forcefield_manifest_is_complete_and_text_verified(self) -> None:
        data = load_json("04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.json")
        self.assertEqual(data["transcription_failures"], [])
        self.assertEqual(data["row_counts"]["total"], 138)
        with (ROOT / "04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.csv").open(
                "r", encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 138)
        classes = {row["parameter_class"] for row in rows}
        self.assertTrue({"nonbonded_charge_LJ", "bond", "angle", "dihedral", "improper",
                         "protocol_setting"}.issubset(classes))
        self.assertTrue(all(row["independently_validated_by_project"] == "NO" for row in rows))

    def test_path_regression_reproduces_v9_and_keeps_labels_separate(self) -> None:
        data = load_json("05_载药计算/Phase12B_几何算法勘误与收敛性/phase12b_path_regression.json")
        spans = {}
        for row in data["v9_span_rows"]:
            if row["model"] == "I" and row["pose_source"] == "V9_seed" and str(row["grid"]) == "8":
                spans[row["microstate"]] = float(row["span_A"])
        self.assertAlmostEqual(spans["neutral_free_base"], 16.2594, places=3)
        self.assertAlmostEqual(spans["protonated_N9"], 9.3572, places=3)
        self.assertAlmostEqual(spans["protonated_N17"], 20.7663, places=3)
        baseline = [r for r in data["v10_path_rows"]
                    if str(r["grid"]) == "8" and r["orientation_set"] == "T12"
                    and float(r["radius_scale"]) == 1.0]
        self.assertEqual(len(baseline), 24)
        found = {(r["model"], r["microstate"], r["pose_source"]) for r in baseline
                 if r["status"] == "PATH_FOUND_GRID_APPROXIMATION"}
        self.assertEqual(found, {("V", "neutral_free_base", "V10_seed"),
                                 ("VIII", "protonated_N9", "V10_seed")})
        self.assertTrue(all(r["status"] in {"PATH_FOUND_GRID_APPROXIMATION",
                                            "NOT_FOUND_UNDER_MODEL_AND_SAMPLING"}
                            for r in data["v10_path_rows"]))
        # V9 labels must never be silently merged into the V10 status vocabulary.
        self.assertFalse(any(r["status"] == "GEOMETRIC_PATH_IN_MODEL" for r in data["v9_span_rows"]))
        self.assertTrue(all(r["status"].startswith("ACCESSIBLE_COMPONENT_SPAN")
                            for r in data["v9_span_rows"] if r["span_A"]))

    def test_pbpk_audit_has_no_project_measurements(self) -> None:
        with (ROOT / "00_项目管理/Phase12B_UPA_PBPK_parameter_audit.csv").open(
                "r", encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 33)
        self.assertTrue(all(r["project_measured"] == "NO" for r in rows))
        favaron = [r for r in rows if r["parameter"] == "favaron2024"]
        self.assertEqual(len(favaron), 1)
        self.assertIn("PAYWALL", favaron[0]["notes"])

    def test_phase12b_narrative_boundaries(self) -> None:
        erratum = (ROOT / "05_载药计算/V9路径判据勘误_Phase12B.md").read_text(encoding="utf-8")
        self.assertIn("ACCESSIBLE_COMPONENT_SPAN_GT_2A", erratum)
        self.assertIn("不得合并", erratum)
        report = (ROOT / "05_载药计算/Phase12B_几何算法回归与收敛性报告.md").read_text(encoding="utf-8")
        self.assertIn("NOT_FOUND_UNDER_MODEL_AND_SAMPLING", report)
        dft = (ROOT / "04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_Zr6节点DFT模型方案.md").read_text(encoding="utf-8")
        self.assertIn("BLOCKED", dft)
        self.assertIn("NO_WET_LAB", dft)
        ea = (ROOT / "03_UPA分子研究/Phase12B_EllagicAcid_Evidence_and_MOF_Architecture.md").read_text(encoding="utf-8")
        self.assertIn("NOT_SUPPORTED_AS_DEFAULT_GUEST", ea)
        self.assertIn("没有“鞣花酸单体”", ea)


if __name__ == "__main__":
    unittest.main(verbosity=2)
