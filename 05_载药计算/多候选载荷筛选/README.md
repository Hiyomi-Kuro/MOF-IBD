# 05_载药计算 / 多候选载荷筛选（Phase 11）

本目录是 **Phase 11 候选活性小分子载荷筛选** 的主入口。它把 V1–V10 以 UPA 为唯一载荷的工作，扩展为“临床证据分层 + 分子药剂学数据 + MOF/载体几何适配”三部分；**没有开展任何湿实验**。

## 从这里开始

1. [候选筛选报告](candidate_payload_screening_report.md)：长名单、A–E 证据层级、5 个 INCLUDE、3 个 HOLD、5 个 EXCLUDE、反证与不确定性。
2. [证据缺口与未来数据需求](evidence_gaps_and_future_data_requirements.md)：P0/P1/P2，说明进入真实载药研究还缺什么。
3. [Phase 11 执行报告](../../99_执行报告/Phase11_候选IBD小分子筛选执行报告.md)：命令、退出码、失败、SHA-256。

## 数据表

| 文件 | 行数/内容 | 说明 |
|---|---|---|
| [candidate_payload_master.csv](candidate_payload_master.csv) | 13 个候选 | 身份、监管状态、A–E 等级、决策 |
| [candidate_evidence_matrix.csv](candidate_evidence_matrix.csv) | 32 条 | 每个候选—来源一行；含监管/临床/载体/阴性检索 |
| [clinical_trial_extraction.csv](clinical_trial_extraction.csv) | 15 项 | 32 字段；`NOT_REPORTED_IN_ABSTRACT` 不等于阴性 |
| [molecular_properties.csv](molecular_properties.csv) | 13 个候选 | PubChem/RDKit 描述符；pKa/溶解度分列 |
| [mof_payload_compatibility.csv](mof_payload_compatibility.csv) | 8 个载荷微观态 | MOF-808 尺寸/静态命中/路径/配位风险 |
| [source_registry.csv](source_registry.csv) | 47 条 | DOI/PMID/标签/URL/本地路径/SHA/全文状态 |

## 几何运行

[`V11_MOF808多载荷几何_run01/`](V11_MOF808多载荷几何_run01/)：

- `V11_multi_payload_geometry.json`：完整汇总、参数、限制、每模型/每态结果；
- `V11_payload_static_pose_trials.csv`：8,400 条静态姿态原始记录；
- `best_pose_Model_*.sdf`：每个模型/态的最佳无碰撞示例姿态（仅示例，不是结合构象）。

宿主是 V10 已过化学门控的 7 个 Yang 2021 pristine MOF-808 理论周期模型（I、II、V、VIII、XI、XV、XVI）；**不是本项目合成批次**。

## 关键边界（请勿越过）

- 静态命中率不是载药概率；周期内部路径不是外表面进入或扩散；没有吸附能/MD/对接。
- 5-ASA 的几何“容易”不等于高载药量；其临床剂量为克级。
- Curcumin 的 CUR-Zn-MOF 是“配体路线”，不是“孔内客体”；两者不能混称。
- Quercetin 的 CD-MOF 文献使用的是 quercetin-TPP 偶联物，不是游离 quercetin。
- γ-CD-K 未解决相/客体问题，不做定量孔容/载药排序。
- 动物研究维持 NO-GO；没有任何本项目湿实验数据。

## 复现

```powershell
$env:PYTHONPATH = (Resolve-Path '.\07_科研代码\environments\python-3.12.10-site-packages').Path + ';' + (Resolve-Path '.\07_科研代码\src').Path + ';' + (Resolve-Path '.\07_科研代码\scripts').Path
python '.\07_科研代码\scripts\build_phase11_payload_dataset.py' --rawdir '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening\raw'
python '.\07_科研代码\scripts\sample_payloads_v11_multimodel_geometry.py' --models I II V VIII XI XV XVI --trials-per-state 150 --seed 20261124
python '.\07_科研代码\scripts\build_phase11_tables.py'
```

外部元数据抓取与标签解析脚本：`fetch_phase11_external_sources.py`、`parse_phase11_labels.py`、`resolve_phase11_trials.py`。原始抓取缓存与失败的首次运行保存在 `.tmp/runs/2026-11-24/phase11_candidate_payload_screening/`，未永久删除。
