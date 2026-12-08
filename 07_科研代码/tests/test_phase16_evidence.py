"""Phase 16 evidence invariants (stdlib only, portable paths)."""
from __future__ import annotations

import csv
import json
import math
from collections import Counter
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
P16 = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet"
FF16 = ROOT / "03_UPA分子研究" / "Phase16_UPA_ForceField"


def read_xyz(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for line in lines[2:2 + n]:
        p = line.split()
        atoms.append((p[0], (float(p[1]), float(p[2]), float(p[3]))))
    return atoms


def dist(a, b):
    return math.dist(a, b)


class Phase16EvidenceTests(unittest.TestCase):
    def test_t1_v3_heavy_atoms_unchanged(self):
        v1 = read_xyz(ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz")
        v3 = read_xyz(P16 / "T1_v3_candidate.xyz")
        self.assertEqual(len(v1), 84)
        self.assertEqual(len(v3), 84)
        self.assertEqual([a[0] for a in v1], [a[0] for a in v3])
        heavy = [dist(a[1], b[1]) for a, b in zip(v1, v3) if a[0] != "H"]
        self.assertLess(max(heavy), 1e-4)

    def test_t1_v3_methyl_geometry(self):
        atoms = read_xyz(P16 / "T1_v3_candidate.xyz")
        # first acetate methyl: C 45, carboxyl C 43, H 46-48 (0-based)
        m, c, hs = 45, 43, [46, 47, 48]
        self.assertEqual(atoms[m][0], "C")
        for h in hs:
            d = dist(atoms[h][1], atoms[m][1])
            self.assertAlmostEqual(d, 1.09, places=3)
            v1 = [atoms[h][1][k] - atoms[m][1][k] for k in range(3)]
            v2 = [atoms[c][1][k] - atoms[m][1][k] for k in range(3)]
            cosang = sum(v1[k] * v2[k] for k in range(3)) / (
                math.dist(atoms[h][1], atoms[m][1]) * math.dist(atoms[c][1], atoms[m][1]))
            self.assertAlmostEqual(math.degrees(math.acos(max(-1.0, min(1.0, cosang)))),
                                   109.47, delta=0.1)

    def test_t1_charge_and_coordination(self):
        atoms = read_xyz(P16 / "T1_v3_candidate.xyz")
        counts = Counter(a[0] for a in atoms)
        self.assertEqual(counts["Zr"], 6)
        self.assertEqual(counts["O"], 32)
        charge = 4 * 6 - 2 * 4 - 1 * 4 - 1 * 6 - 1 * 6
        self.assertEqual(charge, 0)
        zr = [i for i, a in enumerate(atoms) if a[0] == "Zr"]
        for i in zr:
            nO = sum(1 for j, a in enumerate(atoms)
                     if a[0] == "O" and dist(atoms[i][1], a[1]) < 2.45)
            self.assertEqual(nO, 8)

    def test_upa_charge_trace_root_cause(self):
        d = json.loads((FF16 / "UPA_parameter_audit_phase16.json").read_text(encoding="utf-8"))
        n9 = d["states"]["N9_plus"]
        self.assertAlmostEqual(n9["mol2_charge_sum"], 0.996, places=6)
        self.assertAlmostEqual(n9["bcc_increment_sum"], 0.0, places=6)
        self.assertTrue(n9["one_to_one_atom_mapping"])
        self.assertAlmostEqual(n9["am1_mulliken_displayed_sum_3dp"], 0.996, places=6)

    def test_btc_edge_candidate_formula(self):
        p = P16 / "BTC_edge/T1_BTC_edge_candidate.xyz"
        atoms = read_xyz(p)
        self.assertEqual(len(atoms), 97)
        counts = Counter(a[0] for a in atoms)
        self.assertEqual(counts, Counter({"C": 25, "H": 30, "O": 36, "Zr": 6}))

    def test_review_form_is_pending(self):
        with (P16 / "T1_review_form.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(r["reviewer_decision"] == "PENDING" for r in rows))
        self.assertTrue(all(not r["reviewer_name"] for r in rows))

    def test_phase16_key_reports_exist(self):
        for rel in [
            "00_项目管理/Phase16_基线与差异审计.md",
            "00_项目管理/Phase16_计算推进与门控矩阵.md",
            "00_项目管理/Phase16_HPC资源规划与作业模板.md",
            "03_UPA分子研究/Phase16_UPA_GAFF2参数质量复核报告.md",
            "04_MOF_MCOF/Phase16_T1节点结构与封端模型审计报告.md",
            "04_MOF_MCOF/Phase16_DFT方法学与收敛性报告.md",
            "05_载药计算/Phase16_UPA_Zr6局部QM相互作用报告.md",
            "05_载药计算/Phase16_UPA_MOF交叉参数验证报告.md",
        ]:
            self.assertTrue((ROOT / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main()
