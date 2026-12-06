#!/usr/bin/env python3
"""Transcribe Yang 2021 Table S1 and run model-by-model CIF chemistry gates."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "07_科研代码" / "environments" / "python-3.12.10-site-packages"
sys.path.insert(0, str(LOCAL))
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))

from mof_ibd.yang_v10 import MODELS, PDF_LATTICE_A, TABLE_S1, audit_model, sha256_file, verify_occupancy_only_patch

RAW_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI原始CIF" / "SI-structures" / "01 periodic MOF-808 models"
DERIVED_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V9_来源派生结构" / "Yang2021_SI规范化坐标模型" / "SI-structures" / "01 periodic MOF-808 models"
OUT_DIR = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学审计"
CSV_PATH = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_TableS1_18模型节点端基精确对照.csv"
JSON_PATH = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_TableS1_18模型节点端基精确对照.json"
REPORT_PATH = ROOT / "04_MOF_MCOF" / "结构文件" / "V10_Yang_18模型化学完整性审计.md"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    csv_rows: list[dict[str, object]] = []
    for model in MODELS:
        source = RAW_DIR / f"{model}.cif"
        derived = DERIVED_DIR / f"{model}.cif" if model in {"IV", "VI", "XIII"} else source
        patch_check = None
        patch_ok = False
        if derived != source:
            patch_check = verify_occupancy_only_patch(source, derived)
            patch_ok = bool(patch_check["only_occupancy_column_added"])
        record = audit_model(model, derived, source, patch_verified=patch_ok)
        record["patch_check"] = patch_check
        record["table_s1_visual_transcription"] = {
            "source_document": "d1ma00330e1_suppl.pdf",
            "printed_page": "S2 (PDF page 2)",
            "manual_visual_check": True,
            "row": TABLE_S1[model],
            "pore_H2O_as_printed": {"IX": 1, "X": 2, "XI": 3, "XII": 4, "XIII": 5, "XIV": 6, "XVI": 5}.get(model, "—"),
            "average_cubic_lattice_constant_A_as_printed": PDF_LATTICE_A[model],
            "fact_vs_inference": "Table transcription is a source fact; atom counts, node coordination and eligibility below are independent CIF-derived diagnostics.",
        }
        (OUT_DIR / f"Model_{model}_audit.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        records.append(record)

        row: dict[str, object] = {
            "model": model,
            "table_s1_pdf_printed_page": "S2",
            "table_s1_manual_visual_verification": "YES",
            "source_document": "Yang et al. 2021 SI d1ma00330e1_suppl.pdf",
            "h2o_in_pore_as_printed": {"IX": 1, "X": 2, "XI": 3, "XII": 4, "XIII": 5, "XIV": 6, "XVI": 5}.get(model, "—"),
            "average_cubic_a_equals_b_equals_c_A_as_printed": PDF_LATTICE_A[model],
            "source_cif_path": record["source"]["path"],
            "source_cif_sha256": record["source"]["sha256"],
            "derived_cif_path": record["source"]["derived_path"],
            "derived_cif_sha256": record["source"]["derived_sha256"],
            "format_repair_occupancy_only_verified": record["source"]["format_repair_verified_add_occupancy_only"],
            "expected_atom_count_from_table_s1_derived_composition": record["composition"]["expected_atom_count_from_Table_S1"],
            "actual_cif_atom_count": record["composition"]["actual_atom_count"],
            "actual_composition_C_H_O_Zr": json.dumps(record["composition"]["actual_atom_counts"], ensure_ascii=False, sort_keys=True),
            "expected_composition_C_H_O_Zr": json.dumps(record["composition"]["expected_from_Table_S1"], ensure_ascii=False, sort_keys=True),
            "Zr_O_neighbors_lt_2p50A_per_Zr": json.dumps(record["node_chemistry"]["Zr_O_neighbors_lt_2p50A_per_Zr"], ensure_ascii=False, sort_keys=True),
            "expected_periodic_cell_formates_from_table_s1": json.dumps(record["node_chemistry"]["expected_periodic_cell_formate_counts_from_Table_S1"], ensure_ascii=False, sort_keys=True),
            "observed_periodic_cell_formate_connectivity": json.dumps(record["node_chemistry"]["observed_formate_coordination_counts"], ensure_ascii=False, sort_keys=True),
            "observed_pore_water_count": record["node_chemistry"]["unbound_H2O_guest_count_diagnostic"],
            "eligibility": record["status"],
            "blocking_reasons": ";".join(record["blocking_reasons"]),
        }
        for edge in TABLE_S1[model]:
            prefix = f"Zr{edge['zr_i']}_Zr{edge['zr_j']}"
            row[f"{prefix}_alpha_printed"] = edge["alpha_printed"]
            row[f"{prefix}_beta_printed"] = edge["beta_printed"]
            row[f"{prefix}_bridge_annotation"] = edge["edge_bridge_printed"]
        csv_rows.append(row)

    JSON_PATH.write_text(json.dumps({
        "schema_version": "1.0",
        "title": "Yang 2021 Table S1 exact transcription and independent CIF audit",
        "source_pdf": str((ROOT / "01_科研文献" / "新增候选材料证据" / "SI" / "d1ma00330e1_suppl.pdf").resolve()),
        "printed_page": "S2 (PDF page 2)",
        "visual_review": "Rendered at 220 dpi; table columns and spanning μ2-formate glyphs reviewed from the image. The alpha/beta slot values preserve the printed span rather than duplicating one ligand.",
        "records": records,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = list(csv_rows[0])
    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(csv_rows)

    passed = [r["model"] for r in records if r["status"] == "ELIGIBLE_MODEL_POROSITY"]
    blocked = [r for r in records if r["status"] != "ELIGIBLE_MODEL_POROSITY"]
    repair_notes = []
    for r in records:
        if r["patch_check"]:
            repair_notes.append(f"- Model {r['model']}: {r['patch_check']['source_atom_rows']} atom rows; only `_atom_site_occupancy` plus explicit `1.0000` values were added; labels/types/fractional coordinates matched row-for-row: **{r['patch_check']['only_occupancy_column_added']}**. Source SHA `{r['source']['sha256']}`; derived SHA `{r['source']['derived_sha256']}`.")
    lines = [
        "# Yang 2021 MOF-808 18 模型化学完整性审计",
        "",
        "## 原文 Table S1 转录",
        "",
        "已将 SI 印刷页 S2（PDF 第 2 页）以 220 dpi 渲染，并逐行目视核对 18 个模型、六组 Zr–Zr 边的 α/β 子位点、跨 α/β 显示的 μ²-formate、孔内水和平均立方晶胞常数。跨两列的 μ²-formate 只作为一个边桥联配体记录，未重复计数。逐位点转录见结构文件目录中的 V10 CSV/JSON。原文是理论结构模型，不是本项目实物批次。",
        "",
        "Table S1 的 Model III 晶胞参数印刷为 **35.000 Å**；正文第 4 页叙述为 **35.033 Å**。本表逐字保留 Table S1 的 35.000，正文差异单独登记，不用正文值覆盖表格。",
        "",
        "## CIF 与晶胞核验",
        "",
        "18 份 CIF 均为 P1 三斜周期坐标，24 个 Zr（四个 Zr₆ 节点）/晶胞，约 25 Å 的原胞边长与约 59–60° 夹角。Table S1 的 a=b=c 是平均立方晶胞常数，不能与 CIF 的 a、b、c 逐列相减。以 CIF 体积四倍开方得到的立方等效边长与 Table S1 同量级，反映四倍体积的常规立方表示；每个模型的原值和差值在 JSON 中保留。",
        "",
        "所有模型按 Table S1 配体计数独立推导原子组成（四个 Zr₆ 节点/晶胞）。IX–XIV 以及 XVI 的 Table S1 孔水数字按两个四面体孔/周期 CIF 晶胞解释；坐标中的显式 H₂O 数恰为表值的两倍，这一重复数解释属于结构推断，因为 Table S1 未说明计数分母。水客体均保留在 AS_REPORTED 结构中，未做去客体计算。CIF 中无 `_chemical_formula_sum`；形式氧化态/总形式电荷没有由这些坐标独立确立。若存在 `_atom_site_charge`，只作为部分模型电荷和报告，不能当作形式价态证明。每个 Zr 的 O 邻居数使用周期最小像、2.50 Å 诊断阈值，且仍属几何壳层筛查。",
        "",
        "## CIF 格式修复复验",
        "",
        *(repair_notes or ["没有需要复验的 V9 格式派生模型。"]),
        "",
        "## 门控结论",
        "",
        f"- ELIGIBLE_MODEL_POROSITY：{', '.join(passed) if passed else '无'}（专家人工签核与实验批次匹配仍待定；只表示可进入来源理论周期模型孔隙计算）。",
        f"- BLOCKED_REASON：{', '.join(r['model'] for r in blocked) if blocked else '无'}。",
        "",
        "|模型|Table S1 期望原子数|CIF 原子数|组成核验|formate 拓扑核验|孔内水核验|状态/阻塞理由|",
        "|---|---:|---:|---|---|---|---|",
    ]
    for r in records:
        c = r["composition"]
        n = r["node_chemistry"]
        lines.append(f"|{r['model']}|{c['expected_atom_count_from_Table_S1']}|{c['actual_atom_count']}|{c['counts_match']}|{n['formate_count_match']}|{n['pore_water_match']}|{r['status']}{(': ' + ', '.join(r['blocking_reasons'])) if r['blocking_reasons'] else ''}|")
    lines.extend([
        "",
        "所有结构门均为自动化几何/化学计量诊断，没有冒充独立结构化学家签字。合格模型的状态是 PROVISIONAL，仍须专家审查其节点端基化学、模型参数与实际批次的 PXRD/活化状态。被阻断模型的结果字段保持空值，不能用零代替。",
    ])
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"eligible": passed, "blocked": {r["model"]: r["blocking_reasons"] for r in blocked},
                      "csv": str(CSV_PATH), "json": str(JSON_PATH), "report": str(REPORT_PATH)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
