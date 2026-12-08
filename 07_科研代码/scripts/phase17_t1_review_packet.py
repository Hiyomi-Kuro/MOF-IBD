#!/usr/bin/env python
"""Phase 17 T1 structural-chemistry review packet (no approval).

Builds the updated human-review packet for the Phase 17 joint-audited T1
candidate.  The status is deliberately STRUCTURE_CHEMISTRY_REVIEW_PENDING and
every decision field is empty/PENDING: this script cannot and does not sign off
a structure.

Outputs: 04_MOF_MCOF/Phase17_T1_review_packet/
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P16 = ROOT / "04_MOF_MCOF" / "Phase16_T1_review_packet"
OUT = ROOT / "04_MOF_MCOF" / "Phase17_T1_review_packet"

CANDIDATES = [
    ("T1_v1", ROOT / "04_MOF_MCOF/Phase14_Zr6_DFT/T1_cluster.xyz",
     "original Phase 14 cut; methyl H template defect (H-C-C 54.7 deg)",
     "HISTORICAL_ONLY"),
    ("T1_v2", ROOT / "04_MOF_MCOF/T1_chemistry_review_packet/T1_v2_candidate.xyz",
     "Phase 15 methyl-H fix; torsion-selection objective was inverted",
     "HISTORICAL_ONLY"),
    ("T1_v3", P16 / "T1_v3_candidate.xyz",
     "Phase 16 corrected objective; 6x24 scan; heavy atoms unchanged",
     "CANDIDATE"),
    ("T1_phase17_joint", OUT / "T1_phase17_joint_candidate.xyz",
     "Phase 17 joint coordinate-descent audit; numerically identical to v3",
     "CANDIDATE"),
    ("T1_BTC_edge", P16 / "BTC_edge/T1_BTC_edge_candidate.xyz",
     "97-atom optional BTC edge model with two COOH cap assumptions",
     "CANDIDATE_WITH_CAP_ASSUMPTION"),
]

REVIEW_ITEMS = [
    ("methyl_h_geometry",
     "Are the 18 acetate methyl H geometries (109.47 deg, C-H 1.09 A) acceptable?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("joint_scan_final_structure",
     "Is the Phase 17 joint-audited candidate (identical to v3) acceptable as the static T1 geometry?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("zr_coordination_and_composition",
     "Are 6 x 8-coordinate Zr(IV), 4 mu3-O, 4 mu3-OH, 6 formate and 6 acetate caps acceptable?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("carboxylate_connectivity",
     "Are the 12 bridging carboxylates (mu-eta1:eta1) and the explicit bond graph acceptable?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("zr4_oxidation_state",
     "Is the Zr(IV) formal oxidation-state assignment acceptable?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("closed_shell_singlet",
     "Is the closed-shell singlet (charge 0, multiplicity 1) assumption acceptable?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("acetate_cap_reasonableness",
     "Is the acetate cap a reasonable local stand-in for the truncated BTC arm?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("btc_edge_cap_assumption",
     "Are the two COOH caps of the BTC-edge model acceptable for the intended local question?",
     "ACCEPT / REJECT / NEEDS_CHANGE"),
    ("applicable_questions",
     "For which questions may this model be used (local node only / aromatic contacts / neither)?",
     "LOCAL_NODE_ONLY / LOCAL_NODE_AND_BTC_CONTACT / NEITHER"),
    ("permission_for_local_qm",
     "Is local QM host-guest interaction calculation on this model authorised, and within what scope?",
     "AUTHORISE / AUTHORISE_WITH_CONDITIONS / DO_NOT_AUTHORISE"),
]

MODEL_SCOPE = [
    {
        "model": "T1_acetate",
        "atoms": 84,
        "formula": "C18H28O32Zr6",
        "suitable_for": ("Zr6 local coordination; mu3-O/mu3-OH chemistry; Zr-O bond lengths; "
                         "local formate/acetate cap effects"),
        "not_suitable_for": ("complete BTC aromatic ring; full MOF-808 pore wall; "
                             "direct pi-pi interpretation"),
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
    },
    {
        "model": "T1_BTC_edge",
        "atoms": 97,
        "formula": "C25H30O36Zr6",
        "suitable_for": ("local BTC aromatic electronic environment; aromatic contacts; "
                         "BTC carboxylate steric context"),
        "not_suitable_for": ("two remote COOH caps are a geometric assumption; no DFT "
                             "optimisation; not a periodic pore"),
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
    },
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    manifest = []
    for name, path, note, status in CANDIDATES:
        manifest.append({"model": name, "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                         "sha256": sha(path), "note": note, "review_status": status})
    with (OUT / "T1_candidate_manifest.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0].keys()))
        w.writeheader(); w.writerows(manifest)

    with (OUT / "T1_model_scope_comparison.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(MODEL_SCOPE[0].keys()))
        w.writeheader(); w.writerows(MODEL_SCOPE)

    rows = []
    for key, question, options in REVIEW_ITEMS:
        rows.append({
            "item": key, "question": question, "options": options,
            "reviewer_decision": "PENDING",
            "reviewer_comment": "",
            "reviewer_name": "",
            "reviewer_date": "",
            "reviewer_signature": "",
            "review_scope": "",
            "conditions": "",
        })
    with (OUT / "T1_review_form_phase17.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    # model-choice block
    model_choice = [{
        "question": ("Which model(s) does the reviewer approve? "
                     "T1_acetate only / T1_BTC_edge only / both with different scope / "
                     "neither / need another model"),
        "reviewer_decision": "PENDING",
        "reviewer_comment": "",
        "reviewer_name": "", "reviewer_date": "", "reviewer_signature": "",
        "review_scope": "", "conditions": "",
    }]
    with (OUT / "T1_model_choice_form.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(model_choice[0].keys()))
        w.writeheader(); w.writerows(model_choice)

    readme = """# Phase 17｜T1 结构化学人工审核包

**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`
**审核者：** 待指定（本文件不代表任何批准）

本包把 Phase 16 的审核材料更新到 Phase 17 联合几何审计结果。它**不是**批准书。

## 1. 本轮新增/更新

| 文件 | 内容 |
|---|---|
| `T1_phase17_geometry_audit.json` | 6×24 联合扫描、5 个起点、收敛记录、最终几何指标 |
| `T1_phase17_methyl_scan.csv` | 每个起点/轮次/甲基/角度的候选评分（当前完整候选评估） |
| `T1_phase17_joint_sweeps.csv` | 每轮接受的角度与全局分数 |
| `T1_phase17_methyl_comparison.csv` | v1/v2/v3/Phase17 的扭转与接触对比 |
| `T1_phase17_joint_candidate.xyz` | Phase 17 联合审计候选（与 v3 数值等价） |
| `T1_explicit_bond_table.csv` | 从 CIF 重建的显式键表（仅共价/配位） |
| `T1_bond_assignment_exclusions.csv` | 明确排除的原子对与原因（Zr–Zr 等） |
| `T1_coordination_recheck.csv` / `T1_zr_zr_proximity.csv` | Zr 配位与 Zr–Zr 空间邻近 |
| `T1_nonbonded_contacts_phase17.csv` | 修正连接图后的全簇非键接触 |
| `T1_contact_threshold_sensitivity.csv` | 4 套 vdW 半径方案的敏感性 |
| `T1_candidate_manifest.csv` | v1/v2/v3/Phase17/BTC-edge 的 SHA 与状态 |
| `T1_review_form_phase17.csv` / `.md` | 10 项人工审核表（全部 PENDING） |
| `T1_model_choice_form.csv` | T1_acetate / BTC-edge 适用范围选择 |

## 2. 审核者必须明确回答

1. 18 个甲基 H 几何是否可接受；
2. Phase 17 联合审计候选是否可作为静态 T1 几何；
3. 6×8 配位 Zr(IV)、4 μ3-O、4 μ3-OH、6 甲酸根、6 乙酸帽是否可接受；
4. 12 个桥连羧酸根与显式键表是否可接受；
5. Zr(IV) 价态是否可接受；
6. 闭壳层单线态（charge 0, mult 1）是否可接受；
7. 乙酸帽作为截断 BTC 臂的局部替代是否合理；
8. BTC-edge 的两个 COOH 帽假设是否可接受；
9. 模型适用于哪些问题；
10. 是否允许进行局部 QM 主客体相互作用计算，范围是什么。

## 3. 模型选择

审核者必须在以下之一中明确选择：

- 仅批准 `T1_acetate`；
- 仅批准 `T1_BTC_edge`；
- 两者均可，但适用问题不同；
- 两者均不批准；
- 需要其他模型。

**本阶段不自行决定哪个模型“就是”正确的 MOF-808 节点。**

## 4. 边界

- 本包不含 DFT 几何优化、频率或 BSSE；
- 联合审计的最大化间隙是**几何间隙最优**，不是能量最低构象；
- BTC-edge 的两个 COOH 帽是显式几何假设；
- 没有审核者姓名、日期、意见和签字，状态不能变为 `PASS`。
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    md = ["# T1 结构化学审核表（Phase 17）", "",
          "**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`", "",
          "> 审核者填写；空白表示尚未审核。不得由脚本或代理代签。", "",
          "| # | 审核项 | 问题 | 可选项 | 决定 | 意见 | 审核者 | 日期 | 签字 | 范围/条件 |",
          "|---:|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        md.append(f"| {i} | `{r['item']}` | {r['question']} | {r['options']} | "
                  f"**{r['reviewer_decision']}** |  |  |  |  |  |")
    md += ["", "## 模型选择", "",
           "| 问题 | 决定 | 意见 | 审核者 | 日期 | 签字 | 范围/条件 |",
           "|---|---|---|---|---|---|---|",
           f"| {model_choice[0]['question']} | **PENDING** |  |  |  |  |  |", "",
           "## 审核范围声明（必填）", "",
           "审核者需写明：本批准仅适用于局部节点模型 / 仅适用于特定问题 / 是否要求 DFT 优化或频率后再批准。", ""]
    (OUT / "T1_review_form_phase17.md").write_text("\n".join(md), encoding="utf-8")

    summary = {
        "status": "STRUCTURE_CHEMISTRY_REVIEW_PENDING",
        "approval": "NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST",
        "n_review_items": len(rows),
        "n_pending": sum(1 for r in rows if r["reviewer_decision"] == "PENDING"),
        "model_choice": "PENDING",
        "reviewer_fields_present": any(r["reviewer_name"] or r["reviewer_signature"] for r in rows),
        "candidates": manifest,
        "model_scope": MODEL_SCOPE,
        "boundary": ("No reviewer name/date/comment/signature was invented. The status cannot "
                     "become PASS without a real human review."),
    }
    (OUT / "T1_review_packet_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"status": summary["status"], "n_pending": summary["n_pending"],
                      "reviewer_fields_present": summary["reviewer_fields_present"],
                      "candidates": [c["model"] for c in manifest]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
