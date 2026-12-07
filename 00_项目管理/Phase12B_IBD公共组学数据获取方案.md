# Phase 12B｜IBD 公共组学数据获取与分析方案

**日期：** 2026-12-07
**状态：** `ACQUISITION_PLAN_ONLY`（本轮未下载任何矩阵）
**边界：** 探索性工作；不影响 B0–B6 的计算方法学门控。公共转录组不是本项目样本，不能证明 UPA/MOF 的疗效或安全性。

---

## 1. 目标

为“炎症微环境 → 材料设计假设”建立可复现的数据入口，而不是做药物疗效推断。

只使用 **processed matrix + metadata**；**禁止下载 raw FASTQ**。

---

## 2. 数据集与获取

| 数据集 | 内容 | 获取入口 | 访问 | 本轮状态 |
|---|---|---|---|---|
| **SCP259**（Smillie 2019, *Cell*, DOI 10.1016/j.cell.2019.06.029；PMID 31348891） | 366,650 cells；18 UC + 12 healthy；51 个上皮/基质/免疫亚群 | Broad Single Cell Portal SCP259 | processed matrix 公开；raw 受控（DUOS） | `PLANNED_NOT_DOWNLOADED` |
| **GSE134809**（Martin 2019, *Cell*, DOI 10.1016/j.cell.2019.08.008；PMID 31474370） | 回肠 CD 病变 scRNA-seq；GIMATS 模块 | GEO GSE134809；Zenodo 10.5281/zenodo.3862132（besca 重处理） | processed 公开 | `PLANNED_NOT_DOWNLOADED` |
| E-MTAB-9543（Elmentaite 2021, *Nature*） | 成人 gut 图谱 | EBI SCA | processed 公开 | 可选，P2 |
| HCA / CELLxGENE | 整合视图 | HCA / CZ | 公开 | 仅用于交叉检查 |

**记录要求：** accession、版本/下载日期、文件 SHA-256、metadata 字段、细胞数、样本数。

---

## 3. 样本与元数据映射表（模板）

下载后必须先建下表，再做任何差异分析：

| 字段 | 说明 | 必须 |
|---|---|---|
| dataset | SCP259 / GSE134809 | 是 |
| sample_id | 原始样本 ID | 是 |
| patient_id | 患者/受试者 ID | 是 |
| disease | UC / CD / healthy | 是 |
| tissue_site | 结肠/回肠/直肠；具体段 | 是 |
| inflammation_status | inflamed / non-inflamed / unknown | 是 |
| treatment_status | 抗 TNF / 未治疗 / 未知 | 是 |
| cell_type_L1/L2 | 上皮/基质/免疫；亚群 | 是 |
| batch | 10x run / 处理批次 | 是 |
| n_cells | 该样本细胞数 | 是 |
| qc_pass | QC 是否通过 | 是 |

**规则：**

1. 不同组织（回肠 vs 结肠）**不直接混合**。
2. 不同疾病阶段（活动期 vs 缓解期）**分层**。
3. 批次作为协变量；报告批次与生物学条件的混杂。
4. 细胞类型比例变化与表达变化分开报告。

---

## 4. 关注的微环境轴与基因

| 轴 | 代表基因 | 材料设计含义（假设） |
|---|---|---|
| 上皮屏障 | EPCAM, MUC2, TJP1, OCLN, CLDN1 | 黏液/紧密连接损伤 → 黏膜黏附/保护需求 |
| 巨噬细胞 | CD68, IL1B, TNF, S100A8/A9 | 炎症因子 → 抗氧化/抗炎载荷假设 |
| 中性粒细胞 | FCGR3B, CXCR2, MPO, ELANE | ROS/蛋白酶 → 响应性材料假设 |
| JAK–STAT | JAK1/2/3, STAT1/3, SOCS1/3 | UPA 靶通路 → 适应证背景，不是材料疗效 |
| ROS/氧化应激 | NQO1, HMOX1, GPX1, SOD2 | 氧化还原响应设计 |
| MMP/重塑 | MMP1/3/9/12, TIMP1 | 屏障降解/组织重塑 |
| 缺氧 | HIF1A, VEGFA, SLC2A1 | 缺氧响应/代谢 |
| 药物转运/代谢 | ABCB1, ABCG2, SLCO2B1, CYP3A4 | 局部暴露/外排假设 |

**禁止：** 把“某基因在炎症上调”写成“MOF 载 UPA 会有效”。

---

## 5. 分析步骤（下载后）

1. 读入 processed matrix（稀疏矩阵）+ metadata。
2. 统一基因名/ID；记录版本。
3. QC：细胞数、线粒体比例、双细胞（沿用原作者 QC 标签优先）。
4. 细胞类型注释：优先使用原作者标签，不强行重聚类覆盖。
5. 分层：dataset × tissue × inflammation × cell type。
6. 描述性统计：各层细胞比例、关键基因表达分布。
7. 批次敏感性：按 batch 分层/回归。
8. 输出：样本映射表、细胞类型 × 条件比例表、关键基因汇总表。
9. **不做**：药物反应预测、材料疗效推断、跨疾病合并的因果结论。

---

## 6. 数据量与权限风险

| 风险 | 处理 |
|---|---|
| SCP259 矩阵很大（~366k 细胞） | 只取 processed matrix；分块读入；不下载 raw |
| GSE134809 版本差异 | 固定 GEO/Zenodo 版本与日期 |
| metadata 不完整 | 先完成映射表；缺失字段标 `UNKNOWN`，不猜 |
| 权限不足 | 记录 `ACCESS_BLOCKED`，不绕过 |
| 批次/站点混杂 | 分层 + 敏感性；不合并不同组织 |

---

## 7. 本轮结论

| 问题 | 回答 |
|---|---|
| 是否下载了数据？ | **否** |
| 是否产生了生物学结论？ | **否** |
| 是否影响核心计算门控？ | **否** |
| 下一步 | 按本方案获取 processed matrix + metadata，先建映射表 |

**边界：** 公共数据；`NOT_MEASURED`（不是本项目样本）；`NO_WET_LAB`。
