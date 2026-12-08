# Phase 16｜UPA–Zr6 局部 QM 相互作用报告

**日期：** 2026-12-08  
**对象：** UPA（中性 / N9⁺）与 T1 v3 Zr6 节点的局部相互作用  
**状态：** **`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE`**  
**证据标签：** `INITIAL_GEOMETRY_ONLY`；**无相互作用能**、无 MD/PMF/GCMC；无湿实验

---

## 1. 一句话结论

P4 的正式相互作用能**没有计算**，因为三个前置门控都未通过：

1. **T1**：`STRUCTURE_CHEMISTRY_REVIEW_PENDING`；v3 已修正甲基 H 扭转目标函数，但无人工签字、无 DFT 优化/频率。
2. **UPA**：`PARTIAL`；电荷和 0.996/0.997 的根因已找到（sqm 3 位小数），C16/C17 `ATOMTYPE_UNVERIFIED`，12/13 improper 为通用回退。
3. **DFT**：`METHOD_DIAGNOSTIC_ONLY`；Phase 15 实际执行的是 PBEsol-D3(0)，50/60 Ry 差 5.909 Ha，cutoff/基组/SCF 未收敛；本机无法稳定重跑 50 Ry 变体。

本阶段只完成：

- 用 T1 v3 重新生成 **24 个** `INITIAL_GEOMETRY_ONLY` 放置（6 方向 × 2 旋转 × 2 态）；
- 选出 **12 个**代表（每态 6 个方向，取无冲突且最小接触更大的旋转）；
- 最短 guest–host 重原子距离 **4.925 Å**，**0 个 <2.5 Å 冲突**；
- 建立 complex/host/guest 的生产 QM 输入与 E_int 协议；
- **没有**输出任何 E_int、吸附能、结合能或自由能。

---

## 2. 门控

| 前置 | 要求 | 当前 | 允许 P4 能量？ |
|---|---|---|---|
| T1 化学 | 人工结构化学批准（含适用范围） | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` | **否** |
| UPA 参数 | 电荷/原子类型/improper 通过验证 | `PARTIAL` | **否**（或仅条件性） |
| DFT 方法 | cutoff/基组/SCF 收敛 | `METHOD_DIAGNOSTIC_ONLY`；50/60 Ry 差 5.9 Ha | **否** |
| 交叉项 | 有 DFT/实验约束 | 未生成；无 DFT 参考 | **否** |

**判定：`BLOCKED_BY_T1_CHEMISTRY_REVIEW`（主）/ `BLOCKED_BY_DFT_CONVERGENCE`（次）。**

---

## 3. 待检验的科学假设（未检验）

以下均为机制假设，不是本阶段结论：

1. UPA 羰基 O 与节点 μ3-OH / 羧酸 O 的氢键；
2. UPA 咪唑 N9（mol2 N3）与节点环境的相互作用；
3. UPA 酰胺 N–H 与 μ3-OH 或羧酸 O 的氢键；
4. UPA 稠合芳环与 BTC 局部片段的 π–π/CH–π；
5. 中性 vs N9⁺ 的局部作用差异；
6. N17⁺（mol2 N4）作为探索性敏感性分支，不默认与 N9⁺ 等比例。

**明确禁止的预设：** MOF-808 的 Zr6 节点不意味着存在“可自由配位的开放金属位点”。Model I 的 24/24 个 Zr 和 T1 的 6/6 个 Zr 都是 8 配位；没有几何证据支持自由开放位点。

---

## 4. 初始构型

### 4.1 方法

- Host：`04_MOF_MCOF/Phase16_T1_review_packet/T1_v3_candidate.xyz`（84 原子）；
- Guest：Phase 15 最低 MMFF94s 构象（中性 46 原子；N9⁺ 47 原子）；
- 放置：guest 长轴与 ±x/±y/±z 六个方向之一对齐，再绕该轴旋转 0°/90°；
- 平移：使 guest 沿该方向最靠近 host 的重原子位于 host 最大半径 + 3.2 Å；
- 检查：guest 重原子与 host 重原子的最短距离、<2.5 Å 冲突计数；
- **没有** docking、MD、最小化或能量计算。

脚本：`07_科研代码/scripts/phase16_upa_zr6_initial_geometry.py`  
目录：`05_载药计算/Phase16_UPA_Zr6_initial_geometry/`

### 4.2 结果

| 项 | 值 |
|---|---|
| Host 最大半径（从质心） | 6.537 Å |
| 构型数 | **24**（中性 12 + N9⁺ 12） |
| 最短 guest–host 重原子距离 | **4.925 Å** |
| <2.5 Å 冲突数 | **0** |
| 代表构型 | **12**（每态 6 个方向，取最小接触更大的旋转） |
| 体系净电荷 | 中性 0；N9⁺ +1 |
| 状态 | **`INITIAL_GEOMETRY_ONLY`** |

代表构型：`representative_12_manifest.csv`。逐构型：`initial_geometry_manifest.csv`、`initial_geometry_summary.json`。

### 4.3 重要限制：这些不是“化学靶向”构型

24 个放置是**长轴刚性放置**，不是按“羰基朝节点 / N9 朝节点 / 酰胺 NH 朝 μ3-OH / 酰胺 NH 朝羧酸 O / 芳环朝 BTC”逐一设计的。代表构型的最短接触原子多为三氟乙基的 F（F2/F3），而不是目标官能团。因此：

- 这些几何只能作为“无碰撞的起始盒”，不能当作“UPA 已与节点结合”；
- 真正的 P4 需要在 T1/DFT 门控通过后，按化学靶向重新放置或做 docking/半刚性搜索；
- 本阶段尝试过一版“锚点对齐 + 碰撞推出”的靶向放置脚本，但 H 键角只有 82–92°、碰撞推出 4–10 Å 后实际接触距离变成 7.8–13.2 Å，化学上不可信；该失败尝试已归档到 `.tmp/runs/2026-12-08/phase16/targeted_attempt_flawed/`，不作为交付。

---

## 5. 如果门控通过：QM 计算协议

### 5.1 输入

- `04_MOF_MCOF/Phase16_DFT/complex_neutral_single_point.inp`
- `04_MOF_MCOF/Phase16_DFT/complex_n9plus_single_point.inp`
- Host / guest 冻结片段：按 `Phase16_DFT/interaction_energy_protocol.md` 从复合物几何提取；
- 同一 XC（PBEsol）、D3(BJ)、基组（Zr TZV2P-MOLOPT-SR-GTH；O/C/H/N/F TZV2P-MOLOPT-GTH）、赝势、CUTOFF（250 Ry 起点）、REL_CUTOFF 80、EPS_SCF 1e-6、盒子、smearing、charge/multiplicity。

### 5.2 公式

\[
E_{\mathrm{int}} = E_{\mathrm{complex}} - E_{\mathrm{host}}(R_{\mathrm{complex}}) - E_{\mathrm{guest}}(R_{\mathrm{complex}})
\]

\[
\Delta E_{\mathrm{def}} =
[E_{\mathrm{host}}(R_{\mathrm{complex}}) - E_{\mathrm{host}}(R_0)]
+
[E_{\mathrm{guest}}(R_{\mathrm{complex}}) - E_{\mathrm{guest}}(R_0)]
\]

- Host/guest 参考能量必须使用**复合物对应的冻结片段几何**；
- BSSE：CP2K counterpoise 可行则做；不可行则做基组敏感性并明确报告；
- 检查净电荷、电子态、SCF 收敛、结构优化、封端模型敏感性。

### 5.3 解释边界

- Neutral 与 N9⁺ 的 E_int 可以分别研究，但**不能**直接把大小差异解释为“生理条件下哪种状态更稳定”；两态质子数不同、水相质子化平衡不同、pH 分布未纳入。
- 真空 E_int **不是**水相吸附自由能、载药量、释放速率或生物利用度。
- T1_acetate 的 E_int **不是**完整 MOF-808 孔道的吸附能；BTC-edge 也只是局部边缘模型。
- 单一构型的 E_int 不是热力学平均；需要多构型/构象加权后才能讨论趋势。

---

## 6. 判定

| 问题 | 判定 |
|---|---|
| 是否执行正式 UPA–Zr6 能量计算？ | **否** |
| 是否建立初始几何？ | **是**（24 个；12 个代表；`INITIAL_GEOMETRY_ONLY`） |
| 最短接触 / 冲突 | 4.925 Å / 0 个 <2.5 Å |
| 是否有 E_int / 吸附能 / 结合能？ | **否** |
| 是否运行 MD/PMF/GCMC？ | **否** |
| 是否建立 complex/host/guest QM 输入？ | **是**（模板与协议） |
| 是否可称“UPA 与 Zr6 节点结合”？ | **否** |
| 是否可称“已获得局部相互作用能”？ | **否** |
| 总体 | **`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE`** |

**可以声称：** “已用 T1 v3 建立 24 个无碰撞的 UPA/T1 初始几何和 12 个代表，作为未来门控通过后的起点；已建立 complex/host/guest 的生产 QM 输入和 E_int/BSSE 协议。”  
**不可以声称：** “UPA 与 Zr6 节点存在结合”、“已获得局部相互作用能”、“N9⁺ 比中性更稳定”、“真空 E_int 等于水相吸附自由能”。
