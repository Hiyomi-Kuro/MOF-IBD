# Phase 35 执行报告

**阶段代号：** `NON_WETLAB_COMPUTATIONAL_RESEARCH_PIVOT`
**执行日期：** 2026-12-14（Asia/Shanghai）
**执行基线：** `c9562b6ff2abd81c8fa5dbce276f5b0fe3e11786`
**项目定位：** `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`
**总体状态：** `NON_WETLAB_RESEARCH_ONLY`（准备与方法学推进）；Stage 1 `STAGE1_NOT_RELEASED`
**湿实验数据：** 0 条；用户已声明不会提供

---

## 1. P0｜Git 基线与历史成果保护

### 1.1 基线核验

| 命令 | 结果 |
|---|---|
| `git status --short --branch` | `## main...origin/main`；唯一未跟踪项为受保护的 `02_GitHub工具/third_party/zeopp-lsmo/source/` |
| `git rev-parse HEAD` | `c9562b6ff2abd81c8fa5dbce276f5b0fe3e11786` |
| `git rev-parse origin/main` | `c9562b6ff2abd81c8fa5dbce276f5b0fe3e11786` |
| `git ls-remote origin refs/heads/main` | `c9562b6…`（与本地一致） |
| `git log -10 --oneline` | `c9562b6` → `cde9360` → `7a63176` → `d42c2ff` → `0996f35` → `a897056` → `4148272` → `782d4b7` → `d9756c8` → `e0f497f` |

**结论：** 实际远程 `main` 与预期 SHA 一致，无需回退。

### 1.2 Phase 31–34 历史 SHA 核验

方法：读取各阶段 `新增文件SHA256.csv` / `修改文件SHA256.csv`，对每条路径计算 `git show c9562b6:<path>` 的 SHA-256。

- 台账总行数：**60**。
- 与基线逐字节一致：**43/60**。
- 其余 17 条均为**已登记的后阶段修改链**：
  - Phase 31 新增 `sample_size.py`、`upa_sample_size.py` 后被 Phase 32/33 继续修改（2 条）；
  - `AGENTS.md`、`README.md`、`研究资料导航`、`08_实验研究设计/README.md` 在 Phase 31→34 间逐阶段修改（15 条）。
- **缺失：0**；**未解释的不一致：0**。
- Phase 31 的 `sample_size.py` 链：`e73b5dc5`（P31 新增）→ `83828273`（P32）→ `f204108b`（P33，基线）——与台账一致。

### 1.3 受保护对象

以下对象未 reset、未 clean、未 rebase、未覆盖：

- Phase 31–34 历史报告与历史 SHA 台账；
- 原始 CIF/CCDC/RSC SI；
- UPA SDF/MOL2/XYZ、DFT 原始输入输出；
- Zeo++ 原始源码树；
- 历史模型与原始计算结果；
- 已发布 HPC submission bundles。

**Phase 30–34 报告正文未修改。**

---

## 2. P1｜项目范围变更

用户声明已写入：

1. `AGENTS.md` §0 第 0 条（长期有效）；
2. 根 `README.md` 首段；
3. `00_项目管理/研究资料导航_2026-10-27.md` 首段；
4. `00_项目管理/Phase35_项目范围调整与研究路线.md` §1。

原文：

> 用户明确声明：不会向 MOF-IBD 项目提供湿实验数据。所有后续研究阶段不得将用户提供湿实验数据作为前置条件，不得反复要求用户补充湿实验数据。项目当前以公开文献、公开结构数据、计算建模、理论分析和可复现的软件研究为主要研究路线。湿实验结果缺失不构成当前非湿实验研究的停止条件。任何计算预测不得冒充真实实验结果。

研究定位由 `EXPERIMENTAL_PREPARATION_AND_COMPUTATIONAL_RESEARCH` 调整为 `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`。

**未做：** 未删除任何湿实验设计文档；未重写 Phase 30–34；未把 A1–A8 标为满足；未把 Stage 1 标为放行。

---

## 3. P2｜A1–A8 与 Stage 1 重分类

新建 [湿实验门控与计算研究范围映射](../00_项目管理/Phase35_湿实验门控与计算研究范围映射.md)。

| 门控 | 历史状态 | 当前处理 | 阻断计算研究？ |
|---|---|---|---|
| A1 UPA CoA | `PENDING_USER_INPUT` | 用公开可追溯分子身份资料 | 否 |
| A2 HPLC 方法 | `PENDING_METHOD_VALIDATION` | 保留历史设计，不要求用户提供 | 否 |
| A3 溶剂/母体稳定性 | `DESIGN_ONLY` | 计算只给理论假设 | 否 |
| A4 材料批次 | `PENDING_MATERIAL_BATCH` | 用公开结构/文献模型，不声称代表批次 | 否 |
| A5 全过程回收 | `PENDING_METHOD_VALIDATION` | 湿实验门 | 否 |
| A6 Bundle 1.2 | `PARTIAL` | 保留软件能力与合成测试 | 否 |
| A7 SAP/样本量 | `PENDING_DESIGN_APPROVAL` | 保留历史设计，不用模拟数据冻结 n | 否 |
| A8 湿实验授权 | `PENDING_USER_INPUT` | 非计算研究启动条件 | 否 |

**满足数仍为 0/8。** Stage 1 继续 `STAGE1_NOT_RELEASED`；文件明确：原因是缺少真实湿实验验证，不是项目停止；不阻断计算研究；不得把计算结果晋级为实验验证。

---

## 4. P3｜非湿实验资产与缺口

新建 [资产与缺口盘点](../00_项目管理/Phase35_非湿实验研究资产与缺口盘点.md)，按 8 个等级分类：

- `SOURCE_VERIFIED`：53 个 PDF、57 个 Markdown、4 个结构来源原件、Yang 18+9 CIF、γ-CD-K 3 CIF、历史 SHA 台账。
- `MODEL_VALIDATED`：15/18 Yang 模型、T1_v3（未签字）、UPA 三微观态。
- `COMPUTATION_EXECUTED`：250 Ry 单点/8 步优化、250 vs 300 Ry 单点、水二聚体 BSSE、ZrO₂ SCF、Zeo++ 15/18、V9/V10 几何筛选、Phase 35 审计。
- `COMPUTATION_QC_PASSED`：BSSE 解析、Phase 28 bundle、Phase 35 结构复核与几何判据。
- `LITERATURE_DERIVED`：20 条登记。
- `MODEL_ONLY`：所有理论模型与几何见证。
- `SYNTHETIC_TEST_ONLY`：测试夹具。
- `BLOCKED`：300 Ry 力、收敛几何、E_int、WFN、s1–s4、C16/C17、目标 HPC、生产 MD。

**关键缺口分类：** 结构（需外部确认）、参数（需 QM/参数化）、算力（当前不足）、外部证据（用户不提供，但不阻断）。

---

## 5. P4｜结构身份与化学模型审计

新建 [候选 MOF 结构身份与化学模型审计报告](../04_MOF_MCOF/Phase35_候选MOF结构身份与化学模型审计报告.md)。
脚本：`07_科研代码/scripts/phase35_structure_identity_audit.py`。
输出：`04_MOF_MCOF/Phase35_结构身份审计/`。

### 5.1 实际执行

- 独立重读 **23 个 CIF**：18 Yang 2021 模型 + CCDC 1967053/54/55 + COD-4121463 + CCDC 1871192。
- 重算：晶胞、空间群、报告式、ASU 位点、部分占位、disorder groups、占位加权组成、Zr–O CN（≤2.50 Å）、K–O CN（≤3.20 Å）、甲酸根/BTC 碳分类、水/羟基/羧酸氧分类、形式电荷记账。
- 与 V10 历史台账比对：已解析的 15 个模型 + 3 个派生副本的组成、Zr CN、甲酸根计数、源 SHA **全部一致**。

### 5.2 新发现

1. **Yang SI 格式缺陷：** `IV.cif`、`VI.cif`、`XIII.cif` 的 `_atom_site_*` loop 声明 5 个标签却每行 6 个值（occupancy 缺标签），Gemmi 0.7.5 严格解析失败。项目已有“仅补 occupancy 标签”的派生副本；派生副本重算与 V10 一致。**原始文件字节未改，派生副本必须随引用标注。**
2. **Model VII** 的 1 个 Zr CN=9（其余 23 个 CN=7），V10 已因甲酸根连接计数不符阻断。
3. **Model XVIII** 甲酸根碳 0、C=72，与 Table S1 组成及孔水计数不符，V10 阻断成立。
4. **MOF-808 实验 CIF**（COD-4121463：25 位点/19 部分占位；CCDC 1871192：22 位点/16 部分占位）ASU 筛 Zr CN=7；不能作为有序孔道模型。
5. **γ-CD-K**：1967053 有 15 个部分占位 + 甲苯/未知溶剂；1967054/55 有 PLATON SQUEEZE 未知客体；三份均不能进入定量孔道计算。

### 5.3 边界

- 未解决无序、未删除原子、未修改占位、未生成“活化”模型。
- 未把 Yang Model I 写成真实批次。
- 未代签 T1（11 项仍 `PENDING`）。
- 未做 PLD/LCD/ASA/AV。

---

## 6. P5｜V9/V10 几何路径一致性

新建 [V9–V10 几何路径一致性审计](../05_载药计算/Phase35_V9-V10几何路径一致性审计.md)。
脚本：`07_科研代码/scripts/phase35_geometry_path_criterion.py`。
输出：`05_载药计算/Phase35_V9V10几何路径审计/`。

### 6.1 输入（同 V9/V10）

- Model I CIF SHA：`8b3974a0…c8d933`
- UPA SDF SHA：`875653de…37eb6d`
- 312 宿主位点；同一半径表；27 邻胞。

### 6.2 结果

| 判据 | 结果 |
|---|---|
| 静态姿态 | 12/6/4、11/9/7、11/10/5，与 V9 一致 |
| C1′ V9 `span>2 Å` | grid 8：16.2594 / 9.3572 / 20.7663 Å；**6/6 通过，无判别力** |
| C2 V10 半胞可达 | Model I 在 grid 6/8/10、12/24 取向、两个种子下 **15/15 `NOT_FOUND`**（3 态 × 5 配置） |
| 正对照 | Model V/neutral grid 8、V/N9⁺ grid 10、VIII/N9⁺ grid 8/10 找到路径 |
| C3 细插值 0.25 Å/5° | 4/4 条正对照路径仍成立，最小间隙 0.053–0.645 Å |
| 取向变化 | 4/4 条均为 0（固定取向平移路径） |
| 网格敏感性 | 非单调：V/neutral grid 8 找到、grid 10 未找到；V/N9⁺ 仅 grid 10 找到 |

### 6.3 结论

> V9 与 V10 在 Model I 上的差异不是模型差异，而是“可及分量跨度”与“半胞目标可达”的判据差异，叠加起始姿态与网格采样。V9 的 3/3 不能作为 V10 4/49 的反证；V10 的 `NOT_FOUND` 也不能证明 Model I 不存在通路。硬球几何路径仍不是扩散。

---

## 7. P6｜UPA 微观态与 UPA–Zr₆

- **微观态：** Neutral / N9⁺ / N17⁺ 保留为独立分支；未指定“生理优势态”；未跨质子数直接比较真空总能量。
- **N9⁺ 有 EMA pKa1 4.7（咪唑氮）文献依据；N17⁺ 仅探索性。**
- **UPA–Zr₆：** Phase 16 只有 `INITIAL_GEOMETRY_ONLY`，**仍无 E_int**。
- **T1：** 11 项 `PENDING`，无签字。
- **已有 UPA–Zr₆ 构型审计（只读）：** Phase 15/16 的 24 个构型全部为 `INITIAL_GEOMETRY_ONLY`；Phase 16 复核最短主客体距离约 4.925 Å，0 个 <2.5 Å 冲突；Phase 17 的 53 个化学靶向姿态为 `PRELIMINARY_GEOMETRY_ONLY`（3600 次尝试）。**没有任何 E_int。**
- **T1 版本关系：** v1 存在甲基 H 模板缺陷（H–C–C 54.7°）；v2 仅修甲基 H；v3 由 Phase 16/17 联合几何审计产生（仅甲基 H 扭转，重原子 0 位移，0 严重非键冲突）。三者均未获人工签字，不能当作“已验证节点模型”。
- **电荷/电子态：** UPA 三态 GAFF2/AM1-BCC 拓扑存在，但阳离子电荷和 0.996/0.997、C16/C17 `ATOMTYPE_UNVERIFIED`；宿主片段历史缺 `&KIND Zr` 的缺陷已在 Phase 18 修复，但 84/130 原子片段本身未运行。
- **本阶段未运行任何 QM**；最小可执行方案写入范围文件 §8（host/guest/complex + BSSE + 同几何同参数 + 元素 KIND + 资源门槛）。
- **禁止：** 在 T1 未签字、无真实运行、无 BSSE 时输出 E_int 或吸附自由能。

---

## 8. P7｜HPC 与生产模拟门控

### 8.1 本阶段环境复核（只做一次）

| 项目 | 结果 |
|---|---|
| `sbatch/squeue/qsub/qstat/sinfo` | 全部 `MISSING` |
| `SLURM_*` / `PBS_*` / `PHASE28_*` 环境变量 | 无 |
| Windows `cp2k` | `MISSING` |
| SSH 别名解析 | `hiyomi-kuro-ubuntu2404`（可解析） |
| SSH 私钥 / ssh-agent | 0 个 `id_*`；agent `Stopped` |
| 可用物理内存 | 9.36 GB < 46 原子 300 Ry 约 11.9 GB |

**结论：** 仍无可用目标 HPC、allocation、调度器与认证条件；不重建 bundle、不提交作业、不伪装 `PASS`。状态保持 `BLOCKED_EXTERNAL_PREREQUISITE`。

### 8.2 生产模拟

`NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` 继续有效。未开展 MD/PMF/GCMC/吸附自由能/释放动力学。

---

## 9. P8｜公开文献驱动的 IBD 材料研究

新建 [IBD–MOF 文献证据登记表](../01_科研文献/Phase35_IBD_MOF文献证据登记表.csv)：20 条，字段含 DOI、题目、第一作者、年份、期刊、对象、方法、关键结果、本地来源、证据等级、可用于本项目、caveat。

- 19 条有 DOI 或明确 PII；1 条本地抓取页 DOI 与题目不匹配，标 `LITERATURE_DERIVED_UNVERIFIED`，禁止引用。
- 覆盖：MOF 口服递送综述、刺激响应 MOF–IBD 综述、MOF-808 水相稳定性、CD-MOF 5-ASA/槲皮素/姜黄素、Zr-MOF H₂S/siRNA、MOF 纳米酶、水凝胶组合策略。
- **所有条目保持 `LITERATURE_DERIVED`，未转写为本项目实验。**

### 9.1 当前可支撑与不可支撑的科研成果

| 可支撑（有可复核证据） | 不可支撑（证据不足） |
|---|---|
| UPA 三微观态身份与构象集合（公开结构与本地构象文件） | UPA 在生理条件下的优势质子化态 |
| MOF-808 Yang 模型组成/配位/端基的独立复核 | MOF-808 真实批次的孔道或载药量 |
| γ-CD-K 三份 CIF 的身份与孔道阻断原因 | γ-CD-K 的定量孔径或 UPA 进入 |
| V9/V10 判据差异的算法学解释 | UPA 的扩散系数或释放动力学 |
| 硬球几何见证与插值收敛（Model V/VIII） | 任何材料的载药、释放、稳定性或疗效 |
| 文献层面的 IBD–MOF 设计策略与风险 | 本项目的湿实验结论 |
| 失败关闭、SHA 追溯与 QC 方法学 | Stage 1 放行或临床转化可行性 |

### 9.2 十个文献问题与当前证据状态

| # | 问题 | 当前证据状态 |
|---|---|---|
| 1 | MOF 用于 IBD 的研究进展 | 有综述与多项原始研究（LIT-01/02/04–09） |
| 2 | γ-CD-MOF 用于肠道递送 | 有 CD-MOF 5-ASA、槲皮素、姜黄素等（LIT-04/05/09） |
| 3 | MOF-808 在胃肠环境的稳定性 | 有 MOF-808 水相电解质/缓冲液稳定性研究（LIT-03）；**本项目未测** |
| 4 | Zr-MOF 潜在安全性与降解 | 有 Zr-MOF 体内外研究（LIT-14/15/16），但缺少统一浸出/降解定量；**本项目未测** |
| 5 | MOF 的 ROS 清除与抗氧化 | 有多项纳米酶/抗氧化 MOF（LIT-12/13/14/17） |
| 6 | MOF 的炎症微环境响应 | 有 pH/ROS/GSH/缺氧响应设计（LIT-02/04/07/11） |
| 7 | MOF 与肠道黏膜屏障相互作用 | 有 H₂S 清除/屏障修复与黏液相关讨论（LIT-15），但机制多为文献推断 |
| 8 | MOF 与藻酸盐水凝胶组合 | 本阶段文献登记未覆盖专门研究；项目内仅有早期设计文档，**证据缺口** |
| 9 | 小分子 JAK 抑制剂口服递送 | 本地 UPA 文献库有口服递送/结肠靶向研究（另目录），本表未逐条登记；**需补登记** |
| 10 | UPA 与现有 MOF 孔道的结构匹配 | 仅有 `MODEL_ONLY` 硬球几何（V9/V10/Phase 35）；**无实验或 QM 证据** |

**说明：** 标“证据缺口”或“需补登记”的项不得用推测补齐；下一阶段可优先补 8 与 9 的 DOI 级登记。

---

## 10. P9｜交付文件

| 文件 | 状态 |
|---|---|
| `00_项目管理/Phase35_项目范围调整与研究路线.md` | 新增 |
| `00_项目管理/Phase35_湿实验门控与计算研究范围映射.md` | 新增 |
| `00_项目管理/Phase35_非湿实验研究资产与缺口盘点.md` | 新增 |
| `05_载药计算/Phase35_V9-V10几何路径一致性审计.md` | 新增 |
| `04_MOF_MCOF/Phase35_候选MOF结构身份与化学模型审计报告.md` | 新增 |
| `99_执行报告/Phase35_执行报告.md` | 本文件 |
| `00_项目管理/Phase35_新增文件SHA256.csv` | 新增 |
| `00_项目管理/Phase35_修改文件SHA256.csv` | 新增 |
| `01_科研文献/Phase35_IBD_MOF文献证据登记表.csv` | 新增 |
| `07_科研代码/scripts/phase35_structure_identity_audit.py` | 新增 |
| `07_科研代码/scripts/phase35_geometry_path_criterion.py` | 新增 |
| `04_MOF_MCOF/Phase35_结构身份审计/` | 新增（JSON + CSV） |
| `05_载药计算/Phase35_V9V10几何路径审计/` | 新增（JSON + CSV） |
| `05_载药计算/README.md` | 新增（主题入口） |
| `AGENTS.md` | 修改（范围声明 + Phase 35 状态） |
| `README.md` | 修改（范围声明 + Phase 35 入口） |
| `00_项目管理/研究资料导航_2026-10-27.md` | 修改（Phase 35 入口） |
| `04_MOF_MCOF/README.md` | 修改（Phase 35 审计入口） |
| `07_科研代码/README.md` | 修改（两个 Phase 35 审计脚本入口） |

未创建空白文件；未覆盖历史报告与原始证据。

---

## 11. P10｜测试与质量验收

| 检查 | 结果 |
|---|---|
| 全量 unittest | **996 项（994 通过、2 跳过）**，与 Phase 34 基线一致 |
| 本阶段新增 unittest | 0（未修改核心库；新增脚本为独立审计工具） |
| portability | `PASS=11 WARN=0 FAIL=0` |
| 导航 | 672 链接，0 issue，6 条 `.tmp` 历史归档 warning（既有） |
| 结构审计输入 SHA | 全部记录在 JSON；Model I SHA 与冻结值一致 |
| 几何审计输入 SHA | Model I CIF 与 UPA SDF 均与冻结值一致 |
| 原始 CIF/SDF/PDF | 未修改字节 |

**测试通过不等于科研结论通过，也不等于 Stage 1 放行。**

---

## 12. 最终验收：十个问题

**1. 是否正式将“用户不会提供湿实验数据”写入 AGENTS.md 和 README.md？**
是。`AGENTS.md` §0 第 0 条、根 `README.md` 首段、研究导航首段、范围文件 §1 均已写入。

**2. 是否停止将湿实验数据作为计算研究的前置条件？**
是。A1–A8 保留历史状态（0/8），但不再阻断计算研究；文件明确“湿实验数据缺失不构成停止条件”。

**3. 当前非湿实验研究有哪些可以继续推进的科研问题？**
UPA 微观态与构象；MOF-808/γ-CD-K 结构身份与节点化学；硬球几何与连续路径判据；公开文献中的 IBD–MOF 证据；计算方法学与不确定性；在资源允许时的 UPA–Zr₆ QM。

**4. V9/V10 的几何路径差异是否得到解释？**
是。差异来自判据（span vs 半胞可达）+ 起始姿态 + 网格采样，不是模型差异。V9 判据 6/6 通过、无判别力；V10 Model I 15/15 `NOT_FOUND`；正对照 4 条路径在细插值下仍成立。

**5. MOF-808 与 γ-CD-K 的结构模型还有哪些问题？**
MOF-808：实验 CIF 部分占位/无序未解决；Yang 模型是理论模型；IV/VI/XIII 有 loop arity 格式缺陷；T1 未签字。γ-CD-K：1967053 部分占位 + metadata 冲突；1967054/55 SQUEEZE 未知客体；三份均不能定量孔道。

**6. UPA–Zr₆ 相互作用研究有哪些真实进展？**
本阶段没有新的 QM 运行；仍只有 `INITIAL_GEOMETRY_ONLY`，无 E_int/BSSE。真实进展是：完成结构身份复核、明确 T1 未签字、写出最小可执行 QM 方案与资源门槛。

**7. 哪些计算可以独立完成？**
结构身份/化学计量复核、文献证据登记、硬球几何与判据收敛、采样敏感性、软件失败关闭测试、方法学文档。这些不依赖用户湿实验或目标 HPC。

**8. 哪些计算仍受 DFT/HPC 阻断？**
300 Ry 逐原子力、UPA 收敛几何、46 原子 WFN 验证、s1–s4、C16/C17 QM、UPA–Zr₆ E_int/BSSE、生产 MD/PMF/GCMC。

**9. 是否有任何结果被错误地当成真实实验结果？**
没有。全部新结果标 `MODEL_ONLY` / `SOURCE_VERIFIED` / `LITERATURE_DERIVED`；0 条湿实验数据；0 个真实 Bundle；0 个材料批次；0 个签字。

**10. 下一阶段最值得开展的科研任务是什么？**
在**不依赖用户湿实验**的前提下：(a) 把 C3 连续路径判据固化为方法学标准，并对 7 个代表模型做系统多网格/多姿态扫描；(b) 对 Yang 模型的端基/孔水分类做可复核的几何-化学关联分析；(c) 在资源允许时，先做小体系 QM 方法学验证，再按 T1 签字后的最小方案尝试 UPA–Zr₆ host/guest/complex + BSSE。**不建议**继续扩建 HPC bundle 或反复探测同一环境。

---

## 13. 最终项目状态

```text
PROJECT_SCOPE = NON_WETLAB_COMPUTATIONAL_RESEARCH

USER_WETLAB_DATA = WILL_NOT_BE_PROVIDED

WETLAB_DATA_INTAKE = NOT_A_PROJECT_PREREQUISITE

STAGE1 = STAGE1_NOT_RELEASED

LITERATURE_RESEARCH = ALLOWED

STRUCTURAL_ANALYSIS = ALLOWED

GEOMETRY_COMPUTATION = ALLOWED_WHEN_MODEL_VALIDATED

QM = CONDITIONAL_ON_COMPUTATIONAL_RESOURCES_AND_SCIENTIFIC_GATES

PRODUCTION_MD = BLOCKED_UNTIL_FORCEFIELD_VALIDATION

SYNTHETIC_DATA_AS_EXPERIMENT = PROHIBITED
```

补充状态：

```text
HPC = BLOCKED_EXTERNAL_PREREQUISITE
UPA_GEOMETRY = MODEL_ONLY (no diffusion, no loading)
UPA_ZR6_E_INT = NOT_COMPUTED
T1_STRUCTURE_CHEMISTRY = PENDING (not signed)
WETLAB_EXPERIMENT_COUNT = 0
TARGET_CLUSTER_JOBS_SUBMITTED = 0
```

---

## 14. 清场与可移植性

- 运行日志：`.tmp/runs/2026-12-14/phase35/unittest_run.log`
- 审计脚本早期版本输出：`.tmp/runs/2026-12-14/phase35/structure_audit_v1/`、`v2/`、`v3/`、`geometry_v1/`（可恢复，不覆盖正式输出）
- 正式输出保留在主题目录，未移入 `.tmp`。
- 未删除、未覆盖任何原始 CIF/SDF/PDF/历史报告/历史 SHA 台账。
- 受保护 Zeo++ 源码树仍为未跟踪状态，未移动。

---

## 15. 明确未完成 / 未验证

1. 无任何本项目湿实验数据（用户已声明不会提供）。
2. 无 UPA–Zr₆ 相互作用能、BSSE、吸附自由能。
3. 无 300 Ry 逐原子力对照、无收敛 UPA DFT 几何、无 46 原子 WFN 验证。
4. 无目标 HPC 作业、无 allocation、无调度器。
5. 无生产 MD/PMF/GCMC。
6. T1 结构化学审核未签字。
7. γ-CD-K 的 SQUEEZE 客体与 1967053 metadata 冲突未解决。
8. Yang SI 三个 CIF 的格式缺陷只能通过派生副本绕开，原始文件未修复。
9. 文献登记中 1 条 DOI 未核实、部分作者/期刊字段未从本地抓取页机器提取。

以上未完成项不得用文档数量、测试数量或几何见证替代。
