"""Build a source- and readiness-aware registry for Phase 4 candidate structures."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "04_MOF_MCOF" / "结构文件" / "结构来源登记表.csv"
HEADERS = [
    "材料", "名义组成/化学式", "金属节点/连接体", "原始结构来源与 DOI/编号",
    "本地 CIF 与 SHA-256", "晶胞/空间群", "客体/溶剂", "部分占位/无序",
    "活化状态", "孔计算适用性", "处理/当前状态",
]
ROWS = [
    ["MOF-808 (COD-4121463)", "名义 Zr6O4(OH)4(BTC)2 框架；实际节点封端/客体依样品而异", "Zr6 节点 / BTC（三羧基苯）", "Furukawa et al. 2014 DOI 10.1021/ja500330a；COD 4121463", "结构文件/CIF/MOF-808_COD-4121463.cif 与计算就绪结构/来源原始文件/MOF-808_COD-4121463_original.cif；两者 SHA-256 d114abff4615254ed37cb0fafd82af7dc0d8884878f1de5445c3502d3b955da7", "a=b=c 35.0764 Å；Fd-3m No.227", "CIF 客体/溶剂归属未解决", "ASU 25 条位点记录中 19 条部分占位；含无序组 1/2；Zr 配位氧含替代位点", "未从该 CIF 确定", "不适用于正式 PLD/LCD；输入门控拒绝", "原件逐字节复制且未改原子/占位；哈希一致；详见 deep audit JSON"],
    ["MIL-101(Fe)", "Fe-oxo/carboxylate 框架；准确式随阴离子封端/客体变化", "Fe(III)-oxo 节点 / 对苯二甲酸根 BDC", "结构参考与 CIF 来源线索：Sudik/Lebedev 原始数据在 DOI 10.1039/D0DT04341A 的衍射参照中使用；本阶段未取得具体 CIF", "本地无 CIF；SHA-256 不适用", "项目输入未核实", "样品依赖且未核实", "未核实", "未核实", "不能用于本项目孔计算", "结构变体、封端、客体和活化状态尚未指定；不以名义孔径代替结构文件"],
    ["γ-CD-K MOF", "γ-环糊精/K+ 框架；晶型与客体/溶剂状态不同", "K+ 连接 γ-cyclodextrin", "Crystals 2020 DOI 10.3390/cryst10010037；CCDC 1967053/1967054/1967055", "本地无 CIF；SHA-256 不适用", "本阶段未取得沉积文件核实", "原文对部分结构用 PLATON/SQUEEZE 处理无序溶剂；逐条状态待核", "须以目标 CCDC 沉积结构核实", "须以目标 CCDC 沉积结构核实", "本地无 CIF，不能用于孔计算", "可从 CCDC 按编号取得；本阶段未下载、哈希或验证"],
    ["UiO-66", "Zr6O4(OH)4 节点 / 对苯二甲酸根 BDC", "Zr6 节点 / BDC", "Cavka et al. 2008 DOI 10.1021/ja8057953", "本地无 CIF；SHA-256 不适用", "项目输入未核实", "未核实", "未核实", "未核实", "不能用于本项目孔计算", "不能与氨基衍生物共用化学组成标签"],
    ["UiO-66-NH2", "Zr6 节点 / 2-氨基对苯二甲酸根 NH2-BDC", "Zr6 节点 / NH2-BDC（2-aminoterephthalate）", "Cui et al. 2025 DOI 10.1186/s12951-025-03376-0；结构化学资料 DOI 10.1039/C6TA01676F", "本地无 CIF；SHA-256 不适用", "项目输入未核实", "未核实", "未核实", "未核实", "不能用于本项目孔计算", "已修正项目误写的 BPDC；修订理由见材料组成修订记录"],
    ["UiO-67", "Zr6 节点 / 联苯-4,4′-二羧酸根 BPDC", "Zr6 节点 / BPDC", "Cavka et al. 2008 DOI 10.1021/ja8057953", "本地无 CIF；SHA-256 不适用", "项目输入未核实", "未核实", "未核实", "未核实", "不能用于本项目孔计算", "作为结构化学对照；UiO-67 不能标为 UiO-66-NH2"],
    ["氨基 UiO-67", "Zr6 节点 / 氨基联苯二羧酸 NH2-BPDC；具体取代位置依衍生物", "Zr6 节点 / NH2-BPDC", "RSC SI DOI 10.1039/D4SC05493H", "本地无 CIF；SHA-256 不适用", "项目输入未核实", "未核实", "未核实", "未核实", "不能用于本项目孔计算", "需按具体取代位置/晶体结构标记；不外推自 UiO-66-NH2"],
    ["ZIF-8", "Zn(2-methylimidazolate)2", "Zn2+ 四面体节点 / 2-甲基咪唑根", "Park et al. 2006 DOI 10.1126/science.1122160", "本地无 CIF；SHA-256 不适用", "项目输入未核实", "未核实", "未核实", "未核实", "不能用于本项目孔计算", "结构来源可追溯；尚未取得目标活化/缺陷模型"],
    ["Cu-DT MCOF", "Cu(II)-配位 DHBD/TFP COF；母体 keto-enamine，配位后呈 enol-imine 特征", "Cu(II) 与 N/O 位点配位；DHBD=3,3′-dihydroxybiphenyl diamine；TFP=triformylphloroglucinol", "Luo et al. 2024 DOI 10.1002/eem2.12732", "本地无 CIF；SHA-256 不适用", "主文采用粉末衍射、AA 堆叠模型与 Pawley 拟合；项目中未取得实验 CIF", "客体/活化状态未核实", "主文报告 EDS 元素分布及 XPS Cu(II)；未找到定量 ICP/铜含量；SI 下载返回 HTTP 403", "主文热分析为电池负极材料；不代表胃肠稳定性", "没有可审计周期结构输入，不适用于本项目孔计算", "主文报告 N2 吸附孔径分布中心约 3.69 nm、BET 23.56 m2/g；吸附模型分布不等于静态孔口或 UPA 可达性"],
    ["SBA-15（非 MOF 对照）", "介孔二氧化硅 SiO2；孔结构依批次", "硅氧网络；非金属有机节点", "项目 UPA@SBA-15 文献 DOI 10.1002/mabi.202500530；非唯一晶体模型", "不适用；本地无具体批次结构文件", "实验批次表征", "依批次表征水/残溶", "不适用", "实验批次实测", "用批次孔径/BET 作载药参照", "不以理想 CIF 代替实际批次；非 MOF 比较材料"],
]

if any(len(row) != len(HEADERS) for row in ROWS):
    raise ValueError("Structure source registry contains a row with the wrong field count")

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(HEADERS)
    writer.writerows(ROWS)
print(f"Wrote {len(ROWS)} source records with {len(HEADERS)} fields each to {OUTPUT}")
