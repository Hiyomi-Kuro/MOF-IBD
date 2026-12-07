# Phase 12B｜MOF-808 力场清单与 Pan 2025 复现评估

**日期：** 2026-12-07
**对象：** Pan et al. 2025, *Chem. Sci.* 16, 12129（DOI 10.1039/d5sc01596k），本地主文 + 36 页 SI + PMC Markdown。
**状态：** `PARAMETERS_EXTRACTED` / `REPRODUCTION_BLOCKED`
**证据边界：** 本文件是参数清单与复现方案；**没有运行任何 MD、PMF 或自由能计算**。

> **Phase 13 勘误指针（2026-12-07）：** 本文第 3 节“~2040 个水/晶胞”应改为 **1040**；SI §1.3 给出可及体积 31,110.21 Å³、按水密度估算约 1,040，作者数据文件亦为 1040 个水。另：Frank 2024 全文已取得（NSF-PAR 接受稿），CM5/ωB97X-D/def2-TZVP/300 畸变结构/GA/UFF/GAFF 来源已核实；SI 的 106 个参数行与作者仓库逐行匹配。详见 [`Phase13_Pan2025水分子数与协议勘误.md`](../../00_项目管理/Phase13_Pan2025水分子数与协议勘误.md) 和 [`Phase13_MOF808力场来源链核验.md`](Phase13_MOF808力场来源链核验.md)。**原文正文保留不改。**

---

## 1. 结论摘要

1. Pan 2025 的 MOF-808 力场参数（电荷、LJ、键、角、二面角、 improper）**已从本地 SI Table S1–S5 逐条转录**，共 138 行，全部数值在 SI 文本中复核存在。
2. 但**关键来源没有在本地文件中说明**：
   - 部分电荷的推导方法（Phase 12A 记为 CM5）在 Pan 2025 主文/SI 中找不到；
   - 键合参数 GA 拟合所用的电子结构级别（Phase 12A 记为 ωB97X-D/def2-TZVP）在本地文件中找不到；
   - Zr 的 LJ 参数值在 Table S1 中有，但“来自 UFF”的归属在本地文件中找不到。
   - SI §1.1 明确说力场基于 **Frank & Paesani 2024**（SI ref 1），该全文不在本地。
3. 因此：**可以完整转录“用了什么数”，但不能仅凭本地文件独立证明“这些数怎么来的”。** 严格复现 Pan 2025 需要 Frank 2024 全文（或作者输入文件）。
4. 本机没有 LAMMPS / GROMACS / OpenMM / PLUMED / RASPA，**复现 BLOCKED**。
5. Pan 2025 不提供任何药物参数或药物–MOF 交叉项；**UPA/budesonide/鞣花酸的生产级 MD/PMF 继续禁止**。

---

## 2. 已提取的力场内容

清单：`04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.csv`
JSON：`Phase12B_MOF808_forcefield_manifest.json`

| 类别 | 行数 | 来源 |
|---|---:|---|
| 电荷 + LJ（12 原子类型 × 3 字段） | 36 | SI Table S1 |
| 键（K, r₀） | 11 | SI Table S2 |
| 角（K, θ₀；含分段 O–Zr–O） | 27 | SI Table S3 |
| 二面角（K, χ, N） | 29 | SI Table S4 |
| Improper | 3 | SI Table S5 |
| 协议/全局设置 | 32 | SI §1–2、Table S6 |

### 2.1 关键数值（示例，完整见 CSV）

| 原子 | 类型 | 电荷 / e | ε / kcal·mol⁻¹ | σ/2 / Å |
|---|---|---:|---:|---:|
| Zr | Zr | +1.565694 | 0.069000 | 1.391500 |
| o1（BTC 羧酸氧） | o1 | −0.389495 | 0.210000 | 1.480000 |
| oh（μ3-OH 氧） | oh | −0.703638 | 0.210000 | 1.480000 |
| o（μ3-O） | o | −0.813039 | 0.210000 | 1.480000 |

### 2.2 全局设置

| 项目 | 值 |
|---|---|
| 框架 | 柔性 |
| 水模型 | TIP4P-Ew（Horn 2004） |
| 碱金属离子 | Joung & Cheatham 2008（TIP4P-Ew 配套） |
| 交叉 LJ | Lorentz–Berthelot |
| 软件 | LAMMPS（+ MBX 用于 MB-pol/MB-nrg 分支） |
| 超胞 | 1×1×1 |
| 系综 | NPT，298 K，1 atm |
| 恒温/恒压 | Nosé–Hoover 链（4 / 0.1 ps；3 / 1 ps） |
| 积分 | velocity-Verlet，1 fs |
| 截断 | LJ 12 Å，Coulomb 10 Å（TIP4P-Ew 分支）；MB-pol 分支 9 Å |
| 长程静电 | PPPM（LAMMPS）/ PME（MBX） |
| 水数 | ~2040 分子/胞（可及体积 31,110.21 Å³） |
| 退火 | 1000 K 20 ps → 500 K 20 ps → 298 K 100 ps |
| PMF | 1–2 ns NPT/窗口 |
| 自由能 | FDTI/FEP，δ=0.002；11 λ vdW + 6 λ recharge；softcore |
| 误差 | 95% CI（block averaging） |

---

## 3. 来源核验矩阵

| 项目 | 本地 SI 是否给出值 | 本地是否给出出处 | 独立复现 |
|---|---|---|---|
| 电荷数值 | 是（S1） | **否**（方法未说明） | 否 |
| Zr LJ 数值 | 是（S1） | **否**（UFF 归属未说明） | 否 |
| 键/角/二面角数值 | 是（S2–S5） | GA 再拟合（S1 §1.1） | 否 |
| GA 的电子结构级别 | **否** | **否** | 否 |
| 水/离子模型 | 是 | 是（refs 4–5） | 否 |
| MD 协议 | 是 | 是 | 否 |
| 药物参数/交叉项 | **否** | — | 否 |

**处理：** 在清单中把 `value_present_in_local_source` 与 `independently_validated_by_project` 分列；所有来源缺口写进 JSON 的 `provenance_gaps`。**不用任意 UFF 参数填补缺口后称“已验证力场”。**

---

## 4. 复现方案（软件到位后）

### 4.1 最小可接受基准

目标：复现 Pan 2025 的一个水/碱金属离子体系，而不是复现整篇论文。

| 步骤 | 内容 | 通过判据 |
|---:|---|---|
| 1 | 用 SI Table S1–S5 构建 LAMMPS 输入（MOF-808 1×1×1 + TIP4P-Ew + ~2040 水） | 输入 SHA、软件版本、参数来源齐全 |
| 2 | NPT 298 K/1 atm 平衡（退火协议） | 晶格常数 35.08 Å 附近；无框架崩塌 |
| 3 | 水分布/RDF | O–O RDF 与 TIP4P-Ew 体相一致；孔内水密度合理 |
| 4 | 单个 Na⁺/K⁺ 的配位与 RDF | 与 Pan 2025 图/表趋势一致（不要求逐位复现） |
| 5 | PMF（LP→SP） | 收敛、滞回、误差报告 |
| 6 | 与 Pan 2025 数值比较 | 趋势一致；差异给出解释 |

### 4.2 明确不做

- 不做 UPA、budesonide、鞣花酸的 production MD/PMF。
- 不用未验证的 UFF/DREIDING 混合力场补 Zr–O 键合项。
- 不把单条轨迹的扩散系数当结论。
- 不把 298 K 的水/离子结果外推到胃肠介质（磷酸盐、碳酸盐、胆盐）。

### 4.3 迁移到 MOF-808 + 药物的前置条件

1. 取得并核验 Frank 2024 全文（电荷/DFT 级别）。
2. 药物参数：UPA/budesonide/EA 的 GAFF/OpenFF 参数 + 电荷（RESP/AM1-BCC），并与 DFT 对照。
3. 药物–框架交叉项：至少用 DFT 二聚体/片段扫描校验 ε、σ。
4. 药物质子化：UPA pKa 4.7（实验）；EA 多级酚解离；budesonide 中性。
5. 反离子/介质：Na⁺/Cl⁻/磷酸盐/碳酸盐/胆盐参数来源。
6. 框架端基：与 V10 模型一一对应；不能混用不同端基。
7. 先做 1 个中性药物的 1 个模型，报告收敛/滞回/误差，再扩展。

以上任一未满足 → 仍为 `BLOCKED`。

---

## 5. 与 Phase 12A 记述的差异（必须记录）

Phase 12A 审计报告 §6.2 与门控文档写到 Pan 2025“GA 拟合到 ωB97X-D/def2-TZVP；CM5 电荷；Zr LJ 取 UFF”。Phase 12B 在本地 Pan 2025 主文、36 页 SI 与 PMC Markdown 中**未能找到**这三项出处。

处理：

- **不删除** Phase 12A 的记述（历史审计文本）。
- 在本文件与清单中标记 `NOT_VERIFIED_LOCAL`。
- 若后续取得 Frank 2024 全文并确认，再升级为 `VERIFIED_FROM_CITED_SOURCE`。
- 在此之前，任何“Pan 2025 力场已被本项目独立复现”的说法均为 **NO**。

---

## 6. 当前状态

| 项目 | 状态 |
|---|---|
| 参数转录 | 完成（138 行，文本复核 0 失败） |
| 参数来源完整性 | 部分（电荷/DFT 级别/Zr LJ 归属缺失） |
| LAMMPS/PLUMED | `MISSING` |
| Frank 2024 全文 | `PAYWALL_USER_ACCESS_REQUIRED` |
| 复现计算 | **BLOCKED** |
| 药物 MD/PMF | **NO-GO** |

**边界：** `MODEL_ONLY`；`NOT_MEASURED`；`NO_WET_LAB`。不得把本清单当成“已验证力场”。
