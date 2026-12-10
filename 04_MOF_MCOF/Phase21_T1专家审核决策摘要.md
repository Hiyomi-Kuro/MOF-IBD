# Phase 21｜T1 结构化学专家审核决策摘要

**日期：** 2026-12-09
**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`
**门控：** A = `BLOCKED`；F = `BLOCKED`
**签字：** 无。本文件**不是**审核结果，不包含任何真实或代签的姓名、日期、签字。

本摘要只整理审核者做决定所需的信息，不复制新的 T1 资料包。原始审核表保持
`04_MOF_MCOF/Phase19_T1结构化学审核资料包/T1_review_form_phase19.csv`
（SHA-256 `2dc5ff533c9fc204ec55ecc5e73d683354b4b26ff373e4a9768ae9fac019692d`），
11 行仍全部为 `PENDING`，`reviewer` / `date` / `signature` 全空。

---

## 1. 两个候选模型的差异

| 项 | `T1_acetate`（= `T1_v3` / `T1_phase17_joint`） | `T1_BTC_edge` |
|---|---|---|
| 原子数 | 84 | 97 |
| 分子式 | Zr6C18H28O32 | Zr6C25H30O36 |
| 新增内容 | — | 一个局部 BTC 芳环环境 + 两个远端 COOH 帽 |
| 几何来源 | Phase 14 模板 + Phase 15 甲基 H 修正 + Phase 16/17 坐标下降审计 | 在 acetate 模型上追加，**未做 DFT 优化** |
| 最少非键接触比（Phase 16） | — | 0.8577（C···O 2.7619 Å vs 3.22 Å），无 <0.75 严重冲突 |
| 状态 | `CANDIDATE` | `CANDIDATE_WITH_CAP_ASSUMPTION` |

两个模型**不是等价模型**。`T1_acetate` 是节点局部模型；`T1_BTC_edge` 多出
BTC 芳环接触，但多出的两个 COOH 帽是几何假设。

---

## 2. `T1_acetate` 能回答与不能回答的问题

**可以（仅在审核者授权后）：**

- Zr–O 键长、Zr 配位数与节点局部配位几何；
- μ3-O²⁻ 与 μ3-OH⁻ 的局部化学差异；
- 12 个桥连羧酸根的配位模式；
- UPA 官能团与 Zr6 节点的**局部**相互作用（冻结几何单点 + BSSE）。

**不可以：**

- 完整 MOF-808 孔道、孔径、BET、GCMC、等温线；
- BTC 芳环 π–π 堆积（模型没有芳环）；
- 扩散、PMF、水/离子竞争；
- 任何湿实验结论。

---

## 3. `T1_BTC_edge` 能回答与不能回答的问题

**可以（仅在审核者授权后）：**

- BTC 羧酸根与 Zr6 的局部配位环境；
- 芳环附近的空间位阻/接触（在封端假设内）；
- UPA 芳环与 BTC 边缘的**局部**接触几何。

**不可以：**

- 完整 BTC 三羧酸臂的构象与连接；
- 把两个远端 COOH 帽当作真实晶体结构；
- 用未优化几何给出平衡键长/角度；
- 任何周期性、孔道、溶剂、离子结论。

---

## 4. 需要审核者明确判断的假设

1. **4 个 μ3-O²⁻ + 4 个 μ3-OH⁻ 的质子位置**：仅由 O–H 距离判定，未做中子/
   DFT 验证；审核者需说明是否接受这一质子化模式。
2. **乙酸帽假设**：6 个乙酸根作为截断 BTC 臂的局部替代；甲基取向来自
   6×24 扫描，不是能量最小点。
3. **BTC-edge 远端 COOH 封端假设**：两个 COOH 帽是构造假设，缺少晶体学
   依据；审核者需说明在什么范围内可接受。
4. **Zr–O / Zr–Zr 几何来源**：Zr–Zr 3.5069–3.52 Å 来自模型构造，未与
   MOF-808 实验 CIF/EXAFS 逐项比对。
5. **无 DFT 优化、无频率**：两个模型都是静态构造几何；Phase 15 的 T1 DFT
   实际为 PBEsol-D3(0)，50/60 Ry 差 5.909 Ha，**未用于本模型**。
6. **闭壳层单重态**：charge 0、multiplicity 1 是模型假设，不是实验测定。

---

## 5. 是否需要与 MOF-808 晶体结构/CIF 独立比较

**建议需要。** 至少应核对：

- Zr6 节点的 Zr–O / Zr–Zr 距离分布；
- μ3-O/μ3-OH 的数量与位置；
- 羧酸根配位模式（桥连 vs 端基）；
- BTC 芳环与节点的相对取向。

未完成独立 CIF 比较之前，不得把任一模型称为“实验结构”。

---

## 6. 11 项审核决定（逐项）

审核者需对以下 11 项分别给出 `ACCEPT` / `REJECT` / `NEEDS_CHANGE`，并填写
姓名、日期、签字与适用范围。当前全部 `PENDING`。

| # | review_item | 问题摘要 | 当前决定 |
|---:|---|---|---|
| 1 | `methyl_h_geometry` | 18 个乙酸甲基 H 的 H–C–C 109.47°、C–H 1.09 Å 是否可接受 | `PENDING` |
| 2 | `joint_scan_final_structure` | Phase 17 联合审计候选（相对 v3 最大位移 2.4×10⁻⁵ Å）是否可作为静态 T1 几何 | `PENDING` |
| 3 | `zr_coordination_and_composition` | 6×8 配位 Zr(IV)、4 μ3-O、4 μ3-OH、6 甲酸根、6 乙酸帽是否可接受 | `PENDING` |
| 4 | `carboxylate_connectivity` | 12 个 μ-η¹:η¹ 桥连羧酸根及显式键图是否可接受 | `PENDING` |
| 5 | `zr4_oxidation_state` | Zr(IV) 形式氧化态是否可接受 | `PENDING` |
| 6 | `closed_shell_singlet` | 闭壳层单重态（charge 0, multiplicity 1）是否可接受 | `PENDING` |
| 7 | `acetate_cap_reasonableness` | 乙酸帽作为截断 BTC 臂的局部替代是否合理 | `PENDING` |
| 8 | `btc_edge_cap_assumption` | BTC-edge 的两个 COOH 帽对目标问题是否可接受 | `PENDING` |
| 9 | `applicable_questions` | 模型可用于哪些问题：`LOCAL_NODE_ONLY` / `LOCAL_NODE_AND_BTC_CONTACT` / `NEITHER` | `PENDING` |
| 10 | `permission_for_local_qm` | 是否授权局部 QM 主客体相互作用，以及范围 | `PENDING` |
| 11 | `model_choice` | 批准哪个模型：`T1_acetate only` / `T1_BTC_edge only` / `both with different scope` / `neither` / `need another model` | `PENDING` |

---

## 7. 审核者应明确授权的计算范围

建议审核者在第 10/11 项中明确写出：

- **允许对象**：Neutral UPA 与 N9⁺ UPA 分别与**单个** T1 模型的作用；
- **允许内容**：冻结几何的单点 `E_int`，以及同一冻结几何的 counterpoise
  BSSE 校正；
- **明确排除**：几何优化后的“最低能结合构象”、自由能、熵、溶剂化校正、
  多构象 Boltzmann 平均、完整孔道/周期性计算；
- **电荷记账**：Neutral 0 = 0 + 0；N9⁺ +1 = 0 + +1；不得加入未经论证的
  反离子；
- **三件套要求**：complex / host / guest 必须同一冻结几何、同一 XC/D3/
  basis/cutoff/box/Poisson/SCF 设置；未做 BSSE 时不得写 BSSE-free；
- **模型范围**：`T1_acetate` 仅节点局部；`T1_BTC_edge` 仅在其封端假设内
  的局部 BTC 接触；两者都不能回答完整 MOF 孔道问题。

---

## 8. 当前边界（必须保留）

- 11 行仍全部 `PENDING`；本文件**没有**代签、没有默认批准。
- 因此 A 门控继续 `BLOCKED`，F 门控继续 `BLOCKED`。
- **禁止**在 T1 未批准时运行任何 host / guest / complex QM。
- 禁止把本摘要写成“专家已审核”或“模型已批准”。
- 禁止把两个模型当作等价模型，或把局部 E_int 写成水相吸附自由能/结合能。

---

## 9. 证据路径

- 审核表：`04_MOF_MCOF/Phase19_T1结构化学审核资料包/T1_review_form_phase19.csv`
- 范围说明：`04_MOF_MCOF/Phase19_T1结构化学审核资料包/T1_model_scope_and_limits.md`
- 模型清单：`04_MOF_MCOF/Phase19_T1结构化学审核资料包/T1_model_manifest_phase19.csv`
- 几何审计：`04_MOF_MCOF/Phase19_T1结构化学审核资料包/T1_geometry_audit_phase19.json`
- Phase 20 只读复核：`04_MOF_MCOF/Phase20_T1审核复核_只读.json`
- Phase 21 复核结果：`00_项目管理/Phase21_基线与Phase20审计.md` §10 T1
