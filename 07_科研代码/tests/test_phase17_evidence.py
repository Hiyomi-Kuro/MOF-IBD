"""Phase 17 evidence invariants (stdlib only, portable paths)."""
from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
P17 = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet"
Q17 = ROOT / "03_UPA分子研究" / "Phase17_UPA_QM"
D17 = ROOT / "04_MOF_MCOF" / "Phase17_DFT"
POSE17 = ROOT / "05_载药计算" / "Phase17_UPA_Zr6_chemical_pose_set"
CROSS17 = ROOT / "05_载药计算" / "Phase17_cross_term_reference"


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


def angle(a, b, c):
    v1 = [a[k] - b[k] for k in range(3)]
    v2 = [c[k] - b[k] for k in range(3)]
    co = sum(v1[k] * v2[k] for k in range(3)) / (
        math.dist(a, b) * math.dist(c, b))
    return math.degrees(math.acos(max(-1.0, min(1.0, co))))


class Phase17EvidenceTests(unittest.TestCase):
    def test_joint_scan_has_144_candidates_per_sweep(self):
        rows = list(csv.DictReader((P17 / "T1_phase17_methyl_scan.csv").open(
            encoding="utf-8-sig")))
        self.assertGreater(len(rows), 0)
        groups = defaultdict(list)
        for r in rows:
            groups[(r["start"], r["sweep"])].append(r)
        for key, g in groups.items():
            self.assertEqual(len(g), 144, key)
            self.assertEqual(len({r["methyl_C"] for r in g}), 6)
            self.assertEqual(len({r["phi_deg"] for r in g}), 24)

    def test_joint_audit_converges_to_v3_angles(self):
        d = json.loads((P17 / "T1_phase17_geometry_audit.json").read_text(encoding="utf-8"))
        expected = {"45": 30, "52": 30, "59": 30, "66": 90, "73": 90, "80": 90}
        self.assertEqual({k: int(v) for k, v in d["final_phi"].items()}, expected)
        for start in d["starts"]:
            self.assertEqual({k: int(v) for k, v in start["final_phi"].items()}, expected)
        self.assertLess(d["v3_to_phase17_max_displacement_A"], 1e-4)
        self.assertEqual(d["v3_to_phase17_heavy_max_displacement_A"], 0.0)

    def test_joint_candidate_methyl_geometry(self):
        atoms = read_xyz(P17 / "T1_phase17_joint_candidate.xyz")
        self.assertEqual(len(atoms), 84)
        for m, c, hs in [(45, 43, [46, 47, 48]), (52, 50, [53, 54, 55]),
                         (59, 57, [60, 61, 62]), (66, 64, [67, 68, 69]),
                         (73, 71, [74, 75, 76]), (80, 78, [81, 82, 83])]:
            for h in hs:
                self.assertAlmostEqual(dist(atoms[h][1], atoms[m][1]), 1.09, places=3)
                self.assertAlmostEqual(angle(atoms[h][1], atoms[m][1], atoms[c][1]),
                                       109.47, delta=0.1)

    def test_connectivity_zr_zr_is_not_a_bond(self):
        bonds = list(csv.DictReader((P17 / "T1_explicit_bond_table.csv").open(
            encoding="utf-8-sig")))
        self.assertTrue(bonds)
        self.assertFalse(any({r["elem_i"], r["elem_j"]} == {"Zr"} for r in bonds))
        self.assertFalse(any({r["elem_i"], r["elem_j"]} == {"Zr", "C"} for r in bonds))
        self.assertFalse(any({r["elem_i"], r["elem_j"]} == {"Zr", "H"} for r in bonds))
        d = json.loads((P17 / "T1_connectivity_audit.json").read_text(encoding="utf-8"))
        self.assertTrue(d["zr_coordination"]["all_eight"])
        self.assertEqual(d["zr_zr"]["n_pairs_within_3p95_A"], 12)
        self.assertEqual(d["zr_zr"]["classification"], "SPATIAL_PROXIMITY_NOT_BOND")
        self.assertGreaterEqual(d["zr_zr"]["min_A"], 3.50)
        self.assertLessEqual(d["zr_zr"]["max_A"], 3.53)

    def test_cluster_nonbonded_audit_zero_severe(self):
        d = json.loads((P17 / "T1_connectivity_audit.json").read_text(encoding="utf-8"))
        for model in ("v3", "phase17_joint"):
            self.assertEqual(d["nonbonded_audit"][model]["n_severe"], 0, model)
        self.assertEqual(d["phase16_vs_phase17"]["n_hidden_that_would_be_severe"], 0)
        self.assertEqual(d["phase16_vs_phase17"]["n_reclassified_to_nonbonded"], 3)

    def test_threshold_sensitivity_does_not_change_conclusion(self):
        d = json.loads((P17 / "T1_contact_threshold_sensitivity.json").read_text(
            encoding="utf-8"))
        self.assertEqual(d["n_contacts_with_scheme_dependent_classification"], 0)
        for model in ("v3", "phase17_joint"):
            for scheme in d["schemes"][model].values():
                self.assertEqual(scheme["n_severe_lt_0p75"], 0)
                self.assertEqual(scheme["n_moderate_lt_0p85"], 0)

    def test_pose_set_is_preliminary_and_collision_checked(self):
        rows = list(csv.DictReader((POSE17 / "pose_manifest.csv").open(encoding="utf-8-sig")))
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(r["status"] == "PRELIMINARY_GEOMETRY_ONLY" for r in rows))
        self.assertTrue(all(float(r["min_heavy_heavy_A"]) >= 2.30 for r in rows))
        self.assertTrue(all(int(r["n_heavy_overlap_lt0p80"]) == 0 for r in rows))
        for r in rows:
            self.assertTrue((POSE17 / r["xyz_path"]).exists(), r["pose_id"])

    def test_upa_atom_mapping(self):
        d = json.loads((Q17 / "qm_readiness_summary.json").read_text(encoding="utf-8"))
        for state in ("neutral", "N9_plus"):
            self.assertEqual(d["states"][state]["identity"]["N9_site"]["mol2_index"], 18)
            self.assertEqual(d["states"][state]["identity"]["N9_site"]["mol2_name"], "N3")
            self.assertEqual(d["states"][state]["identity"]["N17_site"]["mol2_index"], 21)
            self.assertEqual(d["states"][state]["identity"]["N17_site"]["mol2_name"], "N4")
        self.assertEqual(d["states"]["N9_plus"]["identity"]["N9_site"]["n_H"], 1)
        self.assertEqual(d["states"]["neutral"]["identity"]["N9_site"]["n_H"], 0)

    def test_upa_charge_provenance(self):
        d = json.loads((Q17 / "qm_readiness_summary.json").read_text(encoding="utf-8"))
        self.assertAlmostEqual(d["states"]["neutral"]["mol2_charge_sum"], 0.000001, places=6)
        self.assertAlmostEqual(d["states"]["N9_plus"]["mol2_charge_sum"], 0.996, places=6)
        self.assertAlmostEqual(d["states"]["N9_plus"]["normalized_charge_sum"], 1.0, places=6)
        self.assertAlmostEqual(d["states"]["N9_plus"]["residual_per_atom"], 8.511e-5, places=9)
        rows = list(csv.DictReader((Q17 / "charge_original_vs_normalized.csv").open(
            encoding="utf-8-sig")))
        n9 = [r for r in rows if r["state"] == "N9_plus"]
        self.assertEqual(len(n9), 47)
        self.assertAlmostEqual(sum(float(r["normalized_charge"]) for r in n9), 1.0, places=6)

    def test_dft_settings_and_charge_bookkeeping(self):
        audit = json.loads((D17 / "template_audit.json").read_text(encoding="utf-8"))
        self.assertEqual(audit["execution"], "NOT_EXECUTED")
        self.assertEqual(audit["n_templates"], 9)
        book = list(csv.DictReader((D17 / "interaction_charge_bookkeeping.csv").open(
            encoding="utf-8-sig")))
        self.assertEqual(len(book), 2)
        self.assertTrue(all(r["sum_ok"] == "True" for r in book))
        self.assertEqual({r["complex_charge"] for r in book}, {"0", "1"})
        rows = list(csv.DictReader((D17 / "template_settings_phase16.csv").open(
            encoding="utf-8-sig")))
        self.assertTrue(all(float(r["cutoff_Ry"]) == 250.0 for r in rows))
        self.assertTrue(all(r["xc_block"] == "PBEsol" for r in rows))
        self.assertTrue(all(r["vdw_type"] == "DFTD3(BJ)" for r in rows))

    def test_eint_is_blocked_and_no_qm_result_file(self):
        d = json.loads((Q17 / "qm_readiness_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(d["execution"], "NOT_EXECUTED")
        self.assertEqual(d["status"], "QM_REFERENCE_PENDING")
        probe = json.loads((Q17 / "software_probe.json").read_text(encoding="utf-8"))
        self.assertFalse(probe["any_qm_on_path"])
        self.assertFalse(probe["wsl"]["ok"])
        report = (ROOT / "05_载药计算/Phase17_UPA_Zr6局部QM相互作用报告.md").read_text(
            encoding="utf-8")
        self.assertIn("无相互作用能", report)
        self.assertIn("BLOCKED_BY_T1_CHEMISTRY_REVIEW", report)
        self.assertFalse(list(POSE17.glob("*E_int*")))

    def test_cross_terms_remain_no_go(self):
        d = json.loads((CROSS17 / "cross_term_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(d["cross_forcefield_gate"],
                         "NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD")
        self.assertEqual(d["status"], "QM_REFERENCE_PENDING")
        self.assertNotEqual(d["mof_charge_model"]["host_net_charge_raw_T1"], 0.0)
        self.assertGreater(d["n_poses"], 0)

    def test_review_form_is_pending_and_cannot_auto_pass(self):
        rows = list(csv.DictReader((P17 / "T1_review_form_phase17.csv").open(
            encoding="utf-8-sig")))
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(r["reviewer_decision"] == "PENDING" for r in rows))
        self.assertTrue(all(not r["reviewer_name"] for r in rows))
        self.assertTrue(all(not r["reviewer_signature"] for r in rows))
        summary = json.loads((P17 / "T1_review_packet_summary.json").read_text(
            encoding="utf-8"))
        self.assertEqual(summary["status"], "STRUCTURE_CHEMISTRY_REVIEW_PENDING")
        self.assertFalse(summary["reviewer_fields_present"])

    def test_fragment_inputs_share_box_and_charge(self):
        frag = D17 / "fragments"
        sets = [d for d in frag.iterdir() if d.is_dir()]
        self.assertGreaterEqual(len(sets), 2)
        for d in sets:
            man = json.loads((d / "fragment_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(man["status"], "NOT_EXECUTED")
            self.assertEqual(man["box_A"], 45.0)
            self.assertTrue(man["charge_bookkeeping_ok"])
            self.assertEqual(man["host_charge"], 0)
            for tag in ("complex", "host", "guest"):
                text = (d / f"{tag}.inp").read_text(encoding="utf-8")
                self.assertIn("ABC 45.0 45.0 45.0", text)
                self.assertIn(f"CHARGE {man[tag + '_charge']}", text)
            self.assertEqual(man["guest_atoms"] + man["host_atoms"],
                             len(read_xyz(POSE17 / "poses" / Path(man["source_pose"]).name)))
        for path in frag.glob("*/complex.inp"):
            self.assertNotIn("E_int", path.read_text(encoding="utf-8"))

    def test_phase17_key_reports_exist(self):
        for rel in [
            "00_项目管理/Phase17_基线与差异审计.md",
            "00_项目管理/Phase17_计算推进与门控矩阵.md",
            "00_项目管理/Phase17_HPC执行与资源规划.md",
            "04_MOF_MCOF/Phase17_T1联合几何复核报告.md",
            "04_MOF_MCOF/Phase17_DFT方法学与收敛性报告.md",
            "03_UPA分子研究/Phase17_UPA_QM构象与improper验证报告.md",
            "03_UPA分子研究/Phase17_UPA电荷精度与替代电荷方案报告.md",
            "05_载药计算/Phase17_UPA_Zr6局部QM相互作用报告.md",
            "05_载药计算/Phase17_UPA_MOF交叉项参考验证报告.md",
        ]:
            self.assertTrue((ROOT / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main()
