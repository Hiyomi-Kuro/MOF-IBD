# Phase 35｜项目范围正式调整与研究路线

**阶段代号：** `NON_WETLAB_COMPUTATIONAL_RESEARCH_PIVOT`
**执行日期：** 2026-12-14（Asia/Shanghai）
**执行基线：** `c9562b6ff2abd81c8fa5dbce276f5b0fe3e11786`（= `origin/main` = 远程 `main`，Phase 34 发布提交）
**文件性质：** 项目长期范围文件。除非项目负责人以书面方式修改本文件 §1 的声明，否则 Phase 35 及全部后续阶段均受其约束。

---

## 1. 项目范围声明（长期约束）

> 用户明确声明：不会向 MOF-IBD 项目提供湿实验数据。所有后续研究阶段不得将用户提供湿实验数据作为前置条件，不得反复要求用户补充湿实验数据。项目当前以公开文献、公开结构数据、计算建模、理论分析和可复现的软件研究为主要研究路线。湿实验结果缺失不构成当前非湿实验研究的停止条件。任何计算预测不得冒充真实实验结果。

该声明于 Phase 35 写入 `AGENTS.md` §0 与根 `README.md` 首段，并在本研究路线文件中作为范围基线。

### 1.1 声明的操作性含义

1. 不再把“用户提供 UPA 载药实验数据”作为项目继续推进的前提。
2. 不再要求用户提供 HPLC/UPLC 色谱原始文件、标准曲线、回收率、释放曲线、溶解度、稳定性或浸出实验数据。
3. 不再要求用户提供材料湿实验表征结果作为计算研究的启动条件。
4. A1–A8 的湿实验数据补齐不再是 Phase 35 及后续计算研究的验收标准；其历史状态保留，见 [湿实验门控与计算研究范围映射](Phase35_湿实验门控与计算研究范围映射.md)。
5. 不得反复向用户索取湿实验原始数据。
6. 不得因缺少用户湿实验数据而停止全部计算研究。
7. 不得用合成数据、模拟实验数据或文献数据伪造本项目湿实验结果。
8. 公开文献中的实验数据可以收集、提取和分析，但必须登记为 `LITERATURE_DERIVED`，不得登记为 `PROJECT_WETLAB_DATA`。

### 1.2 研究定位

| 项目 | 调整前 | 调整后 |
|---|---|---|
| 研究定位 | `EXPERIMENTAL_PREPARATION_AND_COMPUTATIONAL_RESEARCH` | `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH` |
| 交付前置 | 曾隐含依赖真实湿实验数据 | 公开文献、公开结构、计算建模、理论分析与可复现软件 |
| 实验数据状态 | 0 条（Phase 34 盘点） | 0 条；且不再计划由用户提供 |
| Stage 1 | `STAGE1_NOT_RELEASED` | `STAGE1_NOT_RELEASED`（原因与影响重新解释，见 §4） |

本项目**不是**“实验已完成、只差计算”，也**不是**“计算可以替代实验”。它是一个以可复核计算与证据分层为核心的非湿实验研究项目；未来湿实验验证属于论文讨论与研究展望。

---

## 2. 新研究路线的科学内容

保留并优先推进以下问题：

1. UPA 分子结构与微观态：中性、N9⁺、N17⁺、构象分布、官能团与氢键网络。
2. MOF/MCOF 晶体结构及节点化学：MOF-808（Zr₆/BTC/甲酸根/缺陷）与 γ-CD-K MOF（K⁺/γ-CD/客体）。
3. 孔道与 UPA 几何匹配：硬球可及空间、连通分量、连续几何路径，严格区分“找到几何见证”与“证明可扩散”。
4. UPA–MOF 宿主–客体相互作用：在结构化学审核与计算资源允许时开展 QM；当前只能给出机制假设与最小可执行方案。
5. MOF 水相稳定性理论：配位键、端基、缺陷、磷酸盐/碳酸盐竞争的理论分析；不把文献稳定性数据写成本项目实测。
6. 分子模拟与计算方法学：判据定义、采样收敛、失败关闭、可重复性与不确定性。
7. MOF 用于 IBD 口服递送的公开文献证据：按 DOI 登记，保持 `LITERATURE_DERIVED` 属性。
8. 候选材料筛选与机制假设：以证据分层与 GO/NO-GO 表达，不以文档数量代替科学结论。
9. 计算结果的可重复性与不确定性分析：输入 SHA、参数、软件版本、原始输出、独立 QC。

---

## 3. 允许 / 条件允许 / 禁止

| 类别 | 状态 | 说明 |
|---|---|---|
| 文献研究 | `ALLOWED` | 必须登记 DOI、来源与证据等级；不得转写为本项目实验 |
| 结构分析 | `ALLOWED` | 原始 CIF 只读；不得删除占位、不得擅自选 disorder group |
| 几何计算 | `ALLOWED_WHEN_MODEL_VALIDATED` | 硬球/网格结果只能标 `MODEL_ONLY` |
| QM 计算 | `CONDITIONAL_ON_COMPUTATIONAL_RESOURCES_AND_SCIENTIFIC_GATES` | 需结构化学审核、资源与输入完整性 |
| 生产 MD / PMF / GCMC | `BLOCKED_UNTIL_FORCEFIELD_VALIDATION` | 电荷、节点参数、交叉项、溶剂模型未验证前不得开展 |
| 目标 HPC 作业 | `BLOCKED_EXTERNAL_PREREQUISITE` | 无调度器、allocation、远程授权；不得伪装为 PASS |
| 合成数据当实验 | `PROHIBITED` | 合成夹具只能标 `SYNTHETIC_TEST_ONLY` |
| 计算预测当实验结果 | `PROHIBITED` | 所有计算结论必须带 `MODEL_ONLY` / `COMPUTATION_*` 证据等级 |

---

## 4. Stage 1 与 A1–A8 的重新解释

- Stage 1 继续为 `STAGE1_NOT_RELEASED`。
- 原因：没有真实湿实验验证，而不是“计算研究失败”。
- Stage 1 未放行**不妨碍**继续开展结构、文献、几何与方法学研究。
- 不得把 Stage 1 未放行描述成整个项目停止。
- 不得把计算结果晋级为实验验证结果。
- 不得因本项目不再等待湿实验数据，就擅自把 Stage 1 标为 `RELEASED`。

项目整体新增状态：

```text
PROJECT_SCOPE = NON_WETLAB_COMPUTATIONAL_RESEARCH
USER_WETLAB_DATA = WILL_NOT_BE_PROVIDED
WETLAB_DATA_INTAKE = NOT_A_PROJECT_PREREQUISITE
STAGE1 = STAGE1_NOT_RELEASED
```

---

## 5. 历史阶段定位（不重写历史）

Phase 30–34 的湿实验准备、A1–A8 放行体系、SAP 与样本量分析、Bundle 1.2 数据契约，全部**保留为历史真实记录**。它们的定位改为：

| 历史内容 | 当时定位 | Phase 35 定位 |
|---|---|---|
| Phase 30 分析方法与材料批次准备 | 湿实验启动前置 | 历史设计资产；不再要求用户执行 |
| Phase 31 质量平衡数据契约 | 真实数据接收契约 | 软件能力与合成测试资产；真实数据不预期到达 |
| Phase 32/33 区组设计与样本量 | Stage 1 统计放行 | 方法学资产；不得据模拟数据冻结正式 n |
| Phase 34 真实输入盘点 | A1–A8 解阻 | 证明“用户数据不会到达”的最终盘点；作为范围变更依据 |
| A1–A8 | 湿实验放行门 | 重新分类为历史门控，不阻断计算研究 |

**不得**修改 Phase 30–34 报告正文、结论或历史 SHA 台账来解释新范围。

---

## 6. 研究路线（Phase 35 起）

```text
公开文献 + 公开结构
        ↓
结构身份与化学模型审计（不解决无序、不伪造批次）
        ↓
模型选择与边界声明（理论模型 ≠ 实验批次）
        ↓
几何 / 电子结构计算（有明确判据与收敛检验）
        ↓
独立 QC 与不确定性分析
        ↓
机制假设 / 候选材料排序 / 后续验证方案
```

路线约束：

1. 每一步必须能追溯到 `source_structure → structure_validation → model_definition → input_coordinates → calculation_parameters → software_version → raw_output → independent_QC → scientific_interpretation`。
2. 结构模型未通过身份与化学审计时，只能做诊断性计算，不得输出定量孔道排名。
3. 几何“未找到路径”只能写 `NOT_FOUND_UNDER_MODEL_AND_SAMPLING`。
4. QM 相互作用能必须有真实运行、独立 QC 与 BSSE 方案；当前没有。
5. 生产级 MD/PMF/GCMC 继续 `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD`。

---

## 7. Phase 35 实际推进的科学工作

| 工作 | 文件 | 状态 |
|---|---|---|
| 结构身份与化学模型独立复核（18 Yang 模型 + 3 CCDC + 2 实验 MOF-808） | [候选 MOF 结构身份与化学模型审计报告](../../04_MOF_MCOF/Phase35_候选MOF结构身份与化学模型审计报告.md) | 完成，诊断层 |
| V9/V10 几何路径判据一致性审计 + 插值收敛检验 | [V9–V10 几何路径一致性审计](../../05_载药计算/Phase35_V9-V10几何路径一致性审计.md) | 完成，`MODEL_ONLY` |
| 非湿实验资产与缺口盘点 | [资产与缺口盘点](Phase35_非湿实验研究资产与缺口盘点.md) | 完成 |
| 公开文献证据登记 | [IBD–MOF 文献证据登记表](../../01_科研文献/Phase35_IBD_MOF文献证据登记表.csv) | 完成，`LITERATURE_DERIVED` |
| UPA–Zr₆ 最小 QM 方案 | 本文件 §8 + Phase 35 执行报告 | 方案层，未运行 |

---

## 8. UPA–Zr₆ 后续 QM 的最小可执行方案（未运行）

前置条件（全部满足才可提交）：

1. T1 v1/v2/v3 结构来源与版本关系经结构化学负责人书面确认；当前 T1 11 项仍 `PENDING`，本项目不代签。
2. 选定一个单帧、收敛、电荷明确的 UPA 微观态几何；当前 Neutral c1 的 250 Ry 优化 8 步未收敛。
3. 宿主片段必须包含全部元素 KIND（历史 Phase 17 缺 `&KIND Zr` 的缺陷不得复现）。
4. 方法：与已有 250 Ry 参考一致的 `PBEsol-D3(BJ)`、`TZV2P`、`ANALYTIC`、`SMEAR OFF`，并记录 binary/data SHA。
5. 三件套：host、guest、complex 同几何同参数；BSSE 用 `RUN_TYPE BSSE`；否则不得报 E_int。
6. 资源：46 原子 300 Ry 约需 11.9 GB；当前本机与 WSL 均不足，目标 HPC 未授权。

在上述 1–6 未满足前，任何 `E_int`、结合自由能或吸附能都属于禁止输出。

---

## 9. 交付与验收

Phase 35 交付文件见 [Phase 35 执行报告](../../99_执行报告/Phase35_执行报告.md) §9。验收要求：

- 项目范围文件与 `AGENTS.md`、`README.md`、研究导航一致；
- 至少一项可复核的非湿实验科学工作（本阶段：结构身份独立复核 + 几何判据/插值收敛审计）；
- 不虚构计算结果，不以工程测试替代科研结论；
- 历史报告与原始证据字节不变。

---

## 10. 变更控制

- 本文件 §1 的声明只能由项目负责人以明确书面指令修改。
- 修改时必须新建带日期的修订记录，保留原声明与生效区间；不得静默覆盖。
- 任何“重新引入湿实验数据前置条件”的提案，必须同时说明资源、伦理、统计与方法验证方案，并单独批准。
