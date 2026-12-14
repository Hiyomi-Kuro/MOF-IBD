# Phase 37｜研究问题与执行路线

**阶段代号：** `IBD_MECHANISM_DRIVEN_MOF_MATCHING_AND_DEEP_CANDIDATE_SCREENING`
**日期：** 2026-12-14
**执行基线：** `origin/main` = `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56`
**项目定位：** `NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH`
**上游入口：** [Phase 36 执行报告](../99_执行报告/Phase36_执行报告.md)、[核心研究假设与下一阶段路线](Phase36_核心研究假设与下一阶段路线.md)

## 0. 本阶段要回答什么

Phase 36 回答的是"哪些 MOF 被报道过、证据多强"。Phase 37 回答一个更窄、更难、也更容易被含糊过去的问题：

> **IBD 的哪一个具体病理环节，需要一种只有 MOF 才能提供的材料功能；这种功能在配位化学上是否成立；现有证据是因果还是相关；如果继续投入，下一项非湿实验工作能否真正推进判断？**

因此本阶段不重新做一次综合打分，也不选新的 TOP1。本阶段做四件事：

1. 把 H₂S、CD-MOF、CUR-Zn 三条主线拆到**活性组分、配位化学、定量上限、相态与稳定性**层面；
2. 把 TNF-α 体系当作**机制证据基准**，说明"靶点因果强"为什么不等于"材料学上最优"；
3. 建立**机制—材料匹配矩阵**与**因果/反证矩阵**，替代跨架构的统一评分；
4. 对 Phase 36 的 B1–B6、T1–T7 评分做一次**方法学复核**，允许修正，不保留旧排名。

## 1. P0 基线核验与历史保护

### 1.1 Git 基线

| 检查 | 实际结果 | 判定 |
|---|---|---|
| `git rev-parse HEAD` | `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56` | 与任务书一致 |
| `git rev-parse origin/main` | `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56` | 一致 |
| `git ls-remote origin refs/heads/main` | `0fee90419ea4088a94b56c0f73cc4aa7fc6a2c56` | 一致，无远程分叉 |
| `git status --short --branch` | `## main...origin/main`；唯一未跟踪路径为 `02_GitHub工具/third_party/zeopp-lsmo/source/` | 受保护 Zeo++ 源码，预期内 |

- 未执行 `git reset --hard`、`git clean -fd`、覆盖性 checkout、rebase 或任何 push。
- 本阶段交付全部留在工作区，未 commit、未 push。

### 1.2 Phase 36 交付完整性

对 `00_项目管理/Phase36_新增文件SHA256.csv` 与 `Phase36_修改文件SHA256.csv` 逐文件重算 SHA-256：

| 台账 | 结果 |
|---|---|
| Phase 36 新增文件 | 10/10 存在，字节数与 SHA-256 全部一致 |
| Phase 36 修改文件 | 4/4 存在，`sha256_after` 与字节数全部一致 |
| 结论 | Phase 36 交付未被本阶段之前的任何操作改动 |

### 1.3 受保护对象

以下对象本阶段只读，不修改、不"修复"、不重排：

- Phase 36 全部文献审计、机制登记、候选矩阵、权重敏感性与 GO/NO-GO 决策；
- Phase 35 结构身份与化学模型审计；
- `04_MOF_MCOF/结构文件/用户补充原始结构/1967053.cif`、`1967054.cif`、`1967055.cif`；
- V9/V10 晶体结构与孔道研究原始证据；
- 原始 PDF、SI、SDF、CSV、JSON 与历史 SHA-256 台账；
- Zeo++ 原始源码与维护代码。

**本阶段没有修改任何 CIF、没有强制 occupancy、没有删除无序原子、没有选择 disorder group、没有生成"活化"或"修复"结构。**

## 2. 研究边界

### 2.1 永久约束（继承）

1. 用户不提供湿实验数据；不得反复要求；不得把缺湿实验写成项目停止条件。
2. 不得把文献实验结果写成项目实测；不得把计算预测写成实验结果。
3. 不做生产级 MD/PMF/GCMC；不重建 HPC submission bundle；不重复探测已知缺失的 HPC 条件。
4. Stage 1 继续 `STAGE1_NOT_RELEASED`。
5. 不把任何材料的文献疗效等同于人体临床疗效。

### 2.2 本阶段允许的计算

- 文献定量数据整理与单位统一；
- 结构身份与相态核验（只读 CIF；不修复）；
- 配位化学与端基/缺陷的化学计量分析；
- 理论容量上限、物种分布、剂量需求与孔隙体积一致性校核；
- 可复现的轻量 Python 计算（标准库即可，不依赖新软件）；
- 有明确科学假设支持的跨材料结构比较。

### 2.3 本阶段明确不做

- 不做 CIF 修复、孔道重建、Zeo++ 新计算、GCMC、DFT；
- 不生成新的 UPA 构象、不重跑历史几何；
- 不为了让某个材料"看起来更好"而改判据、改权重、改评分；
- 不把"文献有 PXRD 峰"写成"已证明三维多孔 MOF"；
- 不把"药物释放曲线"写成"晶体结构保留"或"永久孔隙保留"；
- 不把"16S 菌属变化"写成"菌群介导疗效"。

## 3. 研究问题分解

| 编号 | 问题 | 对应任务 | 主要交付 |
|---|---|---|---|
| Q1 | 哪些 IBD 病理机制最适合 MOF 干预？判别标准是什么？ | E | 主报告 §2 |
| Q2 | HUR 的 H₂S 清除是否具有可解释的化学基础？主要活性来源是什么？容量上限在哪？ | A | HUR 化学机制与容量边界 |
| Q3 | C01/C02 是否是真实、可复用的口服 CD-MOF 平台？相态与结构证据是否支持孔道推断？ | B | CD-MOF 相态配方匹配与 GI 稳定性 |
| Q4 | CUR-MOF/L1 是否具有足够结构证据称为 MOF？框架化是否带来可解释增益？ | C | CUR-Zn 框架身份与框架化增益审计 |
| Q5 | TNF-α 体系为什么因果证据最强？材料学限制在哪？ | D | 主报告 §6 |
| Q6 | Phase 36 的评分是否存在标准不一致、NR 当 0、重复计分或门控冲突？ | E4 | 主报告 §7 + 复核 CSV |
| Q7 | 哪些材料值得进入下一阶段非湿实验研究？哪些 HOLD / NO-GO？ | E5 | 主报告 §9–§10 |

## 4. 证据分级：保留 M0–M4，但拆成五个属性

Phase 36 的 M0–M4 是**单一序数等级**，容易把"靶点敲低"与"材料组分拆分"混成同一件事。Phase 37 保留 M0–M4 作为**结论上限**，同时要求逐项标注五个证据属性：

| 属性 | 代码 | 含义 | 典型证据 |
|---|---|---|---|
| 生化/催化活性 | `A` | 无细胞体系中的明确材料功能 | 酶动力学、H₂S 定量、吸附/释放 |
| 材料组分归因 | `B` | 能区分"活性来自哪个组分" | CR/UiO-66/UR/HUR 四组；空白载体；物理混合 |
| 靶点特异性因果 | `C` | 敲低、中和、阻断、救援 | siRNA + siNC；抗体竞争 ELISA；供体救援 |
| 体内靶点参与 | `D` | 在动物体内测得靶点变化，而非仅表型 | 粪便 H₂S、结肠 TNF-α、靶点蛋白 |
| 独立重复 | `E` | 独立课题组/独立批次重复 | ≥2 篇独立研究 |

**结论上限规则：**

- `M2` 只要求 A 或（A+B）；不能因为"有动物表型"就自动升 M3。
- `M3` 必须有 C；C 可以是敲低/中和/阻断/救援之一，但必须有对照。
- `M4` 必须有 C + D + E + 多层级读数；**本语料仍为 0**。
- **B 不能替代 C。** 四组分拆分说明"谁在起作用"，不等于"通过哪个靶点起作用"。
- **D 不能替代 C。** 体内靶点下降可以是下游结果，不是因果。
- **A 不能替代 B。** 材料在缓冲液里能催化，不等于在材料复合体中由该组分负责。

## 5. 执行顺序（P0 → P1 → P2）

### P0｜基线与证据边界（必须先完成）

1. Git 与 Phase 36 SHA 核验（§1）。
2. 原始文献定位：Dou 2023、Si 2025、Zhao 2025、Liang 2026、Cui 2025、Wu 2023、Chen 2026。
3. 本地 CIF 与 CCDC 审计报告的只读复核。
4. 建立计算登记表与输入 SHA。

### P1｜三条主线深挖（A/B/C）

- **A｜HUR-H₂S**：材料拆解 → 铜价态 → 检测方法 → 化学计量 → 容量上限 → 机制链 → 与 MOF-808 的节点比较（不外推）。
- **B｜CD-MOF**：C01/C02 分开 → CCDC 三相审计 → 峰位匹配 → GI 稳定性证据表 → 组分归因 → 孔道计算可用性判定。
- **C｜CUR-Zn**：投料与配位 → 框架身份七项门控 → 孔隙数据一致性 → 框架化增益 → Zn/CUR/L1 归因 → 安全与批次。

### P2｜机制基准、匹配矩阵与决策（D/E）

- TNF-α 三体系八项比较；
- ROS/RNS 储备线风险比较（不做新计算）；
- 机制—材料匹配矩阵与因果/反证矩阵；
- Phase 36 评分复核；
- 分赛道短名单与 GO/CONDITIONAL/HOLD/NO-GO。

## 6. 硬门控（先于任何排序）

| 门控 | 触发条件 | 处理 |
|---|---|---|
| G1 化学身份不明 | 金属节点、配体或相不可追溯 | `HOLD_UNVERIFIED`，不得进入定量比较 |
| G2 架构误分类 | COF、配位聚合物、介孔硅被当作 MOF | 归入对照，不计 MOF 候选 |
| G3 配体/客体混淆 | 活性配体被当载荷，或反之 | 必须显式标注 `FRAMEWORK_LINKER_ACTIVITY` |
| G4 给药途径错配 | 灌肠/i.p. 被写成口服有效 | 仅作机制基准，不作口服候选 |
| G5 结构完整性未证 | 只有 PXRD 峰，无孔隙/组成/稳定性证据 | 不得称 `CONFIRMED_3D_POROUS_FRAMEWORK` |
| G6 金属浸出未量化 | Cu/Mn/V/Ru/Pt 浸出或体内归趋未知 | 声明级 HOLD；不得宣称安全 |
| G7 因果证据不足 | 只有标志物变化，无靶点阻断/救援 | 结论上限 M1–M2 |
| G8 来源不可追溯 | DOI/题录/SHA 不可核验 | 不进入矩阵 |

## 7. 证伪标准（先写，后做）

| 任务 | 若出现以下结果，则原假设被削弱/否定 |
|---|---|
| A | 文献 Cu 负载量上限不足以解释报告去除量；或 H₂S 去除主要由非材料因素（顶空损失、检测干扰）解释；或 Cu 无法稳定负载 |
| B | C01/C02 的实际相无法映射到任何 CCDC 相；或聚合物壳单独即可解释主要保护/滞留；或 GI 后无晶体结构保留证据 |
| C | PXRD 只能证明"与已知相同构"而不能证明本批孔隙；或孔隙数据内部矛盾；或 L1 未被证明留在框架内 |
| D | M3 只来自靶点读数，载体贡献完全未拆；或口服完整性/金属安全无法支撑 |
| E | 机制匹配只能追到综述二手引用；或不同架构被迫使用同一把尺子 |

## 8. 计算登记（本阶段实际执行）

所有计算只使用 Python 标准库；脚本为 `07_科研代码/scripts/phase37_structural_chemistry_audit.py`。运行输出默认写入 `.tmp/runs/2026-12-14/phase37_mechanism_material_screening/outputs/`，正式引用的数值同时进入主题文档与 CSV。

| ID | 问题 | 方法 | 关键参数/单位 | 输出 | 状态 |
|---|---|---|---|---|---|
| C1 | 3 mM Na₂S 在不同 pH 下的 H₂S/HS⁻ 分布 | 一元酸质量平衡 | pKa1=7.00；无活度系数；无顶空损失 | `phase37_H2S_speciation.csv` | `PROJECT_COMPUTED` |
| C2 | Cu 负载量—H₂S 容量上限 | 化学计量 1:1 | Cu 0.5–10 wt%；H₂S mmol/g、mg/g | `phase37_Cu_capacity_bounds.csv` | `PROJECT_COMPUTED` |
| C3 | 按报告 31.92% 残余反算所需 Cu | 质量平衡 | 3 mM、160 µg/mL、30 min | `phase37_calculations.json` | `PROJECT_COMPUTED` |
| C4 | 每日去除 1/3/10 mmol 硫化物所需材料量 | 化学计量 | Cu 1/3/5 wt%；1:1 | `phase37_daily_material_demand.csv` | `PROJECT_COMPUTED` |
| C5 | UiO-66 与 MOF-808 端基位点密度 | 理想化学式 + 缺陷情景 | 每 Zr₆ 簇；mmol/g | `phase37_node_site_density.csv` | `MODEL_ASSUMPTION` |
| C6 | CUR-MOF 孔隙体积与骨架密度一致性 | Vp ≤ 1/ρ；与母相比较 | cm³/g；g/cm³ | `phase37_CURMOF_pore_consistency.csv` | `PROJECT_COMPUTED` |
| C7 | C01 峰位与三个 CCDC 晶胞的匹配 | 正交晶胞 d 间距 + I 心消光 | Cu Kα1 1.5406 Å；±0.2° | `phase37_C01_peak_matching.csv` | `CONDITIONAL` |

**计算边界：** C5 是理想化学式下的位点上限，不是实测位点数；C6 只检验"报告值是否物理可能"，不重算 BET；C7 只做峰位匹配，不做全谱拟合、强度计算或相定量。三项都不能写成"结构已确认"。

## 9. 文档与数据组织

| 类型 | 路径 |
|---|---|
| 本文件 | `00_项目管理/Phase37_研究问题与执行路线.md` |
| H₂S 主线 | `04_MOF_MCOF/Phase37_HUR-H2S化学机制与容量边界.md` |
| CD-MOF 主线 | `04_MOF_MCOF/Phase37_CD-MOF相态配方匹配与GI稳定性.md` |
| CUR-Zn 主线 | `04_MOF_MCOF/Phase37_CUR-Zn框架身份与框架化增益审计.md` |
| 筛选主报告 | `09_候选材料筛选/Phase37_机制驱动MOF候选筛选主报告.md` |
| 匹配矩阵 | `09_候选材料筛选/Phase37_机制材料匹配矩阵.csv` |
| 因果/反证矩阵 | `09_候选材料筛选/Phase37_机制因果证据与反证矩阵.csv` |
| Phase 36 评分复核 | `09_候选材料筛选/Phase37_Phase36评分复核.csv` |
| 执行报告 | `99_执行报告/Phase37_执行报告.md` |
| SHA 台账 | `00_项目管理/Phase37_新增文件SHA256.csv`、`Phase37_修改文件SHA256.csv` |

## 10. 阶段完成的定义

本阶段完成不以文件数量、测试数量或排名结果为准，而以以下状态为准：

```text
PHASE37_SCOPE = MECHANISM_DRIVEN_MATERIAL_MATCHING
PROJECT_SCOPE = NON_WETLAB_COMPUTATIONAL_AND_EVIDENCE_BASED_RESEARCH
USER_WETLAB_DATA = WILL_NOT_BE_PROVIDED
WETLAB_DATA_COUNT = 0
STAGE1 = STAGE1_NOT_RELEASED
PRODUCTION_MD_PMF_GCMC = NO_GO
CIF_REPAIR = NOT_PERFORMED
PORE_SIMULATION = NOT_PERFORMED
UNIFIED_TOP1 = NOT_OUTPUT
DECISION_UNIT = MECHANISM_TRACK
EVIDENCE_CEILING = M3 (no M4)
```

**一句话：** 本阶段的价值不在于证明某个 MOF 能治疗 IBD，而在于把"机制—材料—证据—风险"四件事对齐，并明确指出哪些对齐是真实的、哪些只是叙事。
