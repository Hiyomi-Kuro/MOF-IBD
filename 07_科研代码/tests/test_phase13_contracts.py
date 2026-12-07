from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "07_科研代码" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from phase13_fix_small_molecule_images import fix_images  # noqa: E402

MD_DIR = ROOT / "05_载药计算" / "Phase13_Pan2025_MD基准复现"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class Phase13SourceContractTests(unittest.TestCase):
    def test_source_ledger_hashes(self) -> None:
        ledger = ROOT / "00_项目管理" / "Phase13_公开资料获取与来源账本.csv"
        with ledger.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(rows), 20)
        for r in rows:
            p = ROOT / r["local_path"]
            self.assertTrue(p.exists(), r["local_path"])
            self.assertEqual(int(r["bytes"]), p.stat().st_size, r["local_path"])
            self.assertEqual(r["sha256"].lower(), sha256(p), r["local_path"])

    def test_repository_blob_shas_recorded(self) -> None:
        ledger = ROOT / "00_项目管理" / "Phase13_公开资料获取与来源账本.csv"
        with ledger.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        repo = [r for r in rows if r["category"] == "author_data_repository"]
        self.assertEqual(len(repo), 18)
        self.assertTrue(all(len(r["upstream_git_blob_sha"]) == 40 for r in repo))


class Phase13MDContractTests(unittest.TestCase):
    def test_input_validation_json(self) -> None:
        data = json.loads((MD_DIR / "00_inputs" / "phase13_md_input_validation.json").read_text(encoding="utf-8"))
        status = {c["check"]: c["status"] for c in data["checks"]}
        self.assertEqual(status["water_oxygen_count"], "PASS")
        self.assertEqual(status["hydrated_total_charge"], "PASS")
        self.assertEqual(status["hydrated_vs_SI_max_charge_delta"], "PASS")
        self.assertEqual(status["empty_total_charge"], "KNOWN_SOURCE_DEFECT")
        self.assertAlmostEqual(data["water_oh_mean_A"], 0.9572, places=3)

    def test_lammps_decks_carry_required_settings(self) -> None:
        empty = (MD_DIR / "00_inputs" / "in.empty_mof_nvt").read_text(encoding="ascii")
        hyd = (MD_DIR / "00_inputs" / "in.mof808_1040wat_tip4pew").read_text(encoding="ascii")
        for text in (empty, hyd):
            self.assertIn("special_bonds   amber", text)
            self.assertIn("pppm", text)
            self.assertIn("timestep        1.0", text)
        self.assertIn("lj/cut/tip4p/long 12 13 12 28 0.1250 12.0 10.0", hyd)
        self.assertIn("fix             sh water shake", hyd)
        self.assertIn("mof808_1040wat_fixed.data", hyd)

    def test_pair_coefficients_use_tip4p_ew_not_mbpol(self) -> None:
        text = (MD_DIR / "00_inputs" / "pair_coeff_hydrated_tip4pew.dat").read_text(encoding="ascii")
        self.assertIn("pair_coeff 12 12 0.16275 3.16435", text)
        # MB-pol effective O parameters must not leak into the TIP4P-Ew branch
        self.assertNotIn("0.269480", text)
        self.assertNotIn("3.263930", text)


class Phase13ForceFieldContractTests(unittest.TestCase):
    def test_all_parameter_rows_match_author_repository(self) -> None:
        p = ROOT / "04_MOF_MCOF" / "Phase13_MOF808_力场清单_v2.csv"
        with p.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 138)
        params = [r for r in rows if r["parameter_class"] != "protocol_setting"]
        self.assertEqual(len(params), 106)
        self.assertTrue(all(r["phase13_cross_check"] == "MATCH" for r in params))
        proto = [r for r in rows if r["parameter_class"] == "protocol_setting"]
        self.assertEqual(len(proto), 32)

    def test_manifest_records_conversions(self) -> None:
        p = ROOT / "04_MOF_MCOF" / "Phase13_MOF808_力场清单_v2.csv"
        with p.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        bonds = [r for r in rows if r["parameter_class"] == "bond"]
        self.assertTrue(bonds)
        self.assertTrue(all("K / 2" in r["phase13_conversion"] for r in bonds))
        sig = [r for r in rows if r["parameter_name"].startswith("sigma_half:")]
        self.assertEqual(len(sig), 12)
        self.assertTrue(all("multiplied by 2" in r["phase13_conversion"] for r in sig))


class Phase13CP2KContractTests(unittest.TestCase):
    def test_model_i_manifest(self) -> None:
        data = json.loads((ROOT / "04_MOF_MCOF" / "Phase13_DFT" / "00_inputs"
                           / "phase13_cp2k_input_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(data["atoms"], 312)
        self.assertEqual(data["elements"], {"Zr": 24, "O": 128, "C": 96, "H": 64})
        inp = (ROOT / "04_MOF_MCOF" / "Phase13_DFT" / "00_inputs"
               / "mof808_modelI_pbesol_d3_prod.inp").read_text(encoding="ascii")
        self.assertIn("SCALED .TRUE.", inp)
        self.assertIn("ABC 25.001000", inp)
        self.assertIn("DZVP-MOLOPT-SR-GTH", inp)


class Phase13SyntheticImageFixTests(unittest.TestCase):
    """SYNTHETIC_TEST_ONLY: a water molecule split across a periodic boundary."""

    def test_split_water_is_made_contiguous(self) -> None:
        content = """SYNTHETIC_TEST_ONLY
3 atoms
2 bonds
1 angles
2 atom types
1 bond types
1 angle types
0.0 10.0 xlo xhi
0.0 10.0 ylo yhi
0.0 10.0 zlo zhi

Masses

1 15.9994
2 1.008

Atoms # full

1 1 1 -1.04844 9.9000000000 5.0000000000 5.0000000000 0 0 0
2 1 2 0.52422 0.5000000000 5.0000000000 5.0000000000 0 0 0
3 1 2 0.52422 9.4000000000 5.5000000000 5.0000000000 0 0 0

Bonds

1 1 1 2
2 1 1 3

Angles

1 1 2 1 3
"""
        with tempfile.TemporaryDirectory(prefix="phase13_synth_") as tmp:
            src = Path(tmp) / "SYNTHETIC_TEST_ONLY_water.data"
            dst = Path(tmp) / "SYNTHETIC_TEST_ONLY_water_fixed.data"
            src.write_text(content, encoding="ascii")
            info = fix_images(src, dst)
            self.assertEqual(info["water_bonds"], 2)
            self.assertLess(info["max_OH_after_A"], 1.2)
            # the fixed file must still declare 3 atoms and keep the header blank line
            text = dst.read_text(encoding="ascii")
            self.assertIn("3 atoms", text)
            self.assertIn("Atoms # full\n\n", text)


class Phase13DeliverableTests(unittest.TestCase):
    def test_reports_exist(self) -> None:
        for rel in [
            "00_项目管理/Phase13_计算资源与工具链门控矩阵.md",
            "00_项目管理/Phase13_公开资料获取与来源账本.csv",
            "00_项目管理/Phase13_软件版本与环境锁定.csv",
            "00_项目管理/Phase13_外部资料缺口更新.csv",
            "00_项目管理/Phase13_Pan2025水分子数与协议勘误.md",
            "04_MOF_MCOF/Phase13_MOF808力场来源链核验.md",
            "04_MOF_MCOF/Phase13_MD模型输入与结构审计.md",
            "04_MOF_MCOF/Phase13_MOF808周期DFT复现报告.md",
            "05_载药计算/Phase13_Pan2025_MD基准复现.md",
            "05_载药计算/Phase13_Ohshima2026_CMC_GCMC复现.md",
        ]:
            self.assertTrue((ROOT / rel).exists(), rel)

    def test_erratum_uses_1040_not_2040(self) -> None:
        text = (ROOT / "00_项目管理" / "Phase13_Pan2025水分子数与协议勘误.md").read_text(encoding="utf-8")
        self.assertIn("1040", text)
        self.assertNotIn("约 2040 个水分子是正确", text)


if __name__ == "__main__":
    unittest.main()
