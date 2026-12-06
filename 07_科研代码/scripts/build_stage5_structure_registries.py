"""Write the Stage 5 structure-access and real-material pore-result registries."""
from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
AS_OF = "2026-10-23"

records = [
    {
        "record_id": "COD-4121463", "material": "MOF-808", "structure_role": "本地文献晶体结构；未通过正式孔计算输入门控",
        "source_accession": "COD 4121463; Furukawa et al. DOI 10.1021/ja500330a",
        "source_url": "https://www.crystallography.net/cod/4121463.html",
        "local_file": "04_MOF_MCOF/结构文件/CIF/MOF-808_COD-4121463.cif",
        "local_bytes": "18881", "local_sha256": "d114abff4615254ed37cb0fafd82af7dc0d8884878f1de5445c3502d3b955da7",
        "model_identity": "COD原始CIF；立方Fd-3m；尚未构建用于孔计算的有序/活化模型",
        "structure_status": "LOCAL_FILE_PRESENT; RAW_FILE_HASH_VERIFIED",
        "disorder_status": "25个ASU记录中19个部分占位；无序组1/2；客体溶剂身份未决",
        "pore_input_status": "REJECTED_BY_INPUT_GATE",
        "blocker": "必须先由化学/晶体学人员确认溶剂、节点封端与占位模型；不得直接删除占位或选一个无序组。",
    },
    {
        "record_id": "A1-Y21-MOF808-CIF-set", "material": "MOF-808", "structure_role": "论文所述pristine periodic模型集候选",
        "source_accession": "Yang et al. 2021; DOI 10.1039/D1MA00330E; paper reports 18 models",
        "source_url": "https://pubs.rsc.org/en/content/articlelanding/2021/ma/d1ma00330e",
        "model_identity": "主文报告18个无缺陷周期模型；SI ZIP内部CIF数、文件名与一一对应关系未核实",
        "structure_status": "OFFICIAL_SI_ZIP_REQUEST_403; NO CIF DOWNLOADED",
        "disorder_status": "每个模型的配位水/羟基/甲酸根与占位须逐文件核实",
        "pore_input_status": "NO_LOCAL_STRUCTURE",
        "blocker": "官方SI ZIP请求返回403 HTML；候选结构集不能代替本地坐标文件或证明特定活化态。",
    },
    {
        "record_id": "A1-Y21-SMOF808-CIF-set", "material": "S-MOF-808", "structure_role": "硫酸化MOF-808对照结构候选；非pristine MOF-808",
        "source_accession": "Yang et al. 2021; DOI 10.1039/D1MA00330E; paper reports 9 models",
        "source_url": "https://pubs.rsc.org/en/content/articlelanding/2021/ma/d1ma00330e",
        "model_identity": "主文报告9个周期硫酸化模型；每节点1–3个硫酸根及多种配位构型",
        "structure_status": "OFFICIAL_SI_ZIP_REQUEST_403; NO CIF DOWNLOADED",
        "disorder_status": "具体硫酸根构型、占位与模型坐标待原始CIF核验",
        "pore_input_status": "NO LOCAL STRUCTURE",
        "blocker": "官方SI ZIP请求返回403 HTML；硫酸化模型不得用作本项目pristine MOF-808结果。",
    },
]

for accession in ("1967053", "1967054", "1967055"):
    records.append({
        "record_id": f"CCDC-{accession}", "material": "γ-CD-K MOF",
        "structure_role": "γ-CD-MOF-1文献新相单晶沉积候选",
        "source_accession": f"CCDC {accession}; Krūkle-Bērziņa et al. 2020; DOI 10.3390/cryst10010037",
        "source_url": "https://www.ccdc.cam.ac.uk/structures/",
        "model_identity": "三个编号分别对应δ、ε、ε·tol相之一；编号-相映射未通过原始CIF核实",
        "structure_status": "CCDC SEARCH RETURNED GENERAL ENQUIRY; NO CIF DOWNLOADED",
        "disorder_status": "论文称两种结构使用SQUEEZE处理无序溶剂；具体编号未核实",
        "pore_input_status": "NO LOCAL STRUCTURE",
        "blocker": "目标搜索与Ibuprofen控制查询返回完全相同的General Enquiry响应；未到结构摘要/下载流程。",
    })

records.extend([
    {
        "record_id": "SBA-15-LOT-SPECIFIC", "material": "SBA-15", "structure_role": "非MOF介孔二氧化硅比较材料；批次依赖",
        "source_accession": "UPA@SBA-15文献DOI 10.1002/mabi.202500530；无唯一周期CIF",
        "source_url": "https://doi.org/10.1002/mabi.202500530",
        "model_identity": "无定形/介孔SiO2批次须以本项目材料BET、孔容和孔径分布表征",
        "structure_status": "PERIODIC CIF NOT APPLICABLE TO MATERIAL LOT",
        "disorder_status": "按具体SBA-15批次实测；不适用周期晶体占位门控",
        "pore_input_status": "ZEO++ CIF ANALYSIS NOT PLANNED",
        "blocker": "未收到本批次气体吸附原始数据；不以理想化周期结构代替批次孔径。",
    },
    {
        "record_id": "MIL-101-Fe-STRUCTURE", "material": "MIL-101(Fe)", "structure_role": "条件性备选；未指定具体节点/封端/溶剂模型",
        "source_accession": "结构线索 DOI 10.1039/D0DT04341A；未取得本项目指定CIF",
        "source_url": "https://doi.org/10.1039/D0DT04341A",
        "model_identity": "需由具体材料批次、Fe节点封端和客体状态确定",
        "structure_status": "NO LOCAL CIF",
        "disorder_status": "未核实",
        "pore_input_status": "NO LOCAL STRUCTURE",
        "blocker": "无具体CIF与目标活化态；材料未进入本轮平行小试。",
    },
])

access_fields = [
    "record_id", "material", "structure_role", "source_accession", "source_url",
    "local_file", "local_bytes", "local_sha256", "model_identity", "structure_status",
    "disorder_status", "pore_input_status", "probe_radius_A", "PLD_definition",
    "PLD_A", "LCD_A", "Di_largest_included_sphere_A", "Df_largest_free_sphere_A",
    "Dif_included_sphere_on_free_path_A", "accessible_volume_pct", "channel_dimensionality",
    "calculation_status", "blocker", "as_of",
]
pore_fields = [
    "record_id", "material", "source_accession", "local_file", "local_sha256",
    "input_readiness", "PLD_definition", "PLD_A", "LCD_A", "Di_A", "Df_A", "Dif_A",
    "probe_radius_A", "accessible_volume_pct", "accessible_surface_area_m2_g",
    "psd_output", "channel_dimensionality", "calculation_status", "reason", "as_of",
]

for row in records:
    row.update({
        "probe_radius_A": "", "PLD_definition": "未冻结：将用D_f最大自由球径明确标注几何瓶颈，不混同D_if",
        "PLD_A": "", "LCD_A": "", "Di_largest_included_sphere_A": "",
        "Df_largest_free_sphere_A": "", "Dif_included_sphere_on_free_path_A": "",
        "accessible_volume_pct": "", "channel_dimensionality": "",
        "calculation_status": "NOT_CALCULATED_ON_PROJECT_MATERIAL",
        "as_of": AS_OF,
    })

structure_dir = ROOT / "04_MOF_MCOF" / "结构文件"
pore_dir = ROOT / "04_MOF_MCOF" / "孔道分析"
pore_dir.mkdir(parents=True, exist_ok=True)
with (structure_dir / "结构获取与计算就绪状态.csv").open("w", encoding="utf-8-sig", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=access_fields, extrasaction="ignore")
    writer.writeheader()
    for row in records:
        writer.writerow(row)
with (pore_dir / "第五阶段真实孔径结果.csv").open("w", encoding="utf-8-sig", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=pore_fields, extrasaction="ignore")
    writer.writeheader()
    for row in records:
        writer.writerow({
            "record_id": row["record_id"], "material": row["material"],
            "source_accession": row["source_accession"], "local_file": row.get("local_file", ""),
            "local_sha256": row.get("local_sha256", ""), "input_readiness": row["pore_input_status"],
            "PLD_definition": row["PLD_definition"], "PLD_A": "", "LCD_A": "", "Di_A": "", "Df_A": "", "Dif_A": "",
            "probe_radius_A": "", "accessible_volume_pct": "", "accessible_surface_area_m2_g": "",
            "psd_output": "", "channel_dimensionality": "", "calculation_status": row["calculation_status"],
            "reason": row["blocker"], "as_of": AS_OF,
        })
print(f"WROTE {len(records)} structure rows and {len(records)} pore rows; project-material metric cells remain blank.")
