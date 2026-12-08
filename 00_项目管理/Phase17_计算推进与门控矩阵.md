# Phase 17｜计算推进与门控矩阵

**日期：** 2026-12-08  
**上游：** Phase 16 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**（仅方法学/证据链推进；**不是**局部 QM 放行，**不是**生产 MD 放行）  
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 工作包状态

| 工作包 | 目标 | 状态 | 门控 | 关键证据 | 仍存在的阻断 |
|---|---|---|---|---|---|
| **P0** 遗留问题/源码审计 | 修复联合扫描、连接图、阈值敏感性 | **完成** | **`PASS`** | 5/5 起点收敛到 v3 角度；CIF 推导偏差 1×10⁻⁶ Å；123 对重新分类；0 严重 | 无（P0 范围内） |
| **P1** T1 人工审核 | 更新审核包 | **完成到候选** | **`STRUCTURE_CHEMISTRY_REVIEW_PENDING`** | 10 项审核表全 PENDING；模型选择 PENDING；无签字 | 无人工审核；无 DFT 优化/频率 |
| **P2** UPA QM | 独立 QM 构象 + improper | **完成到作业包** | **`QM_REFERENCE_PENDING` / `PARTIAL`** | 10 个构象的 CP2K 输入（每构象 sp+opt）；N9=N3 idx18、N17=N4 idx21；27 行 improper 优先级 | 无 QM 运行时；未执行 |
| **P3** DFT 方法 | 模板审计、收敛、smearing、BSSE | **完成到静态审计** | **`METHOD_DIAGNOSTIC_ONLY` + `BLOCKED_BY_MISSING_SOFTWARE`** | 9 模板一致（除盒子）；盒子 30/40/45 Å 不一致；D3(BJ) 仅请求 | 无 200/250/300 Ry；smearing 未验证；BSSE 未做 |
| **P4** UPA–Zr6 构型 | 化学靶向姿态 | **完成到初步几何** | **`PRELIMINARY_GEOMETRY_ONLY`** | 3600 尝试 / 53 接受；4 μ3-OH、4 μ3-O、12 羧酸根 O；Zr 全 8 配位 | T1 未签字；无能量；姿态未优化 |
| **P5** 局部 QM E_int | 首次可信 E_int | **未执行** | **`BLOCKED`** | 协议/输入/姿态已有 | T1 审核 + DFT 收敛 + QM 运行时 |
| **P6** 交叉力场 | QM 参考验证 | **完成到敏感性表** | **`NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` / `QM_REFERENCE_PENDING`** | 53 姿态、4378 对；Spearman 0.993–0.9995；per-type 电荷净 +0.088/+0.793 | 无 QM 参考；姿态含立体排斥 |
| **P7** 统一门控 | 本文件 | **完成** | **`PASS`** | 本文件 | 无新数值 |
| **P8** 交付 | 报告/SHA/测试 | **完成** | **`PASS`** | 见交付清单 | — |

---

## 2. Phase 17 必答的 20 个问题

| # | 问题 | 回答 | 依据 |
|---:|---|---|---|
| 1 | Phase 16 T1_v3 的六组甲基氢是否真正通过联合几何审计？ | **是**。5 个确定性起点全部收敛到 30/30/30/90/90/90；0 严重冲突；与 v3 最大差异 2.4×10⁻⁵ Å。 | `T1_phase17_geometry_audit.json`、`T1_phase17_joint_sweeps.csv` |
| 2 | Phase 16 的距离推断连接图是否错误排除了部分非键接触？ | **是**。123 对重新分类；其中 120 对只是 1–3→1–4，3 对（Zr···Zr 4.96–4.97 Å）成为真正非键；0 个因此变成严重冲突。 | `T1_phase16_hidden_pairs.csv`、`T1_connectivity_audit.json` |
| 3 | 是否需要新的 T1_v4 候选？ | **几何上不需要**。联合审计结果与 v3 数值等价；已输出 `T1_phase17_joint_candidate.xyz` 作为可追溯证据，不另立结构。 | 同上 |
| 4 | T1_v3 的甲基氢扭转是否接近能量最低构象？ | **未知**。只得到 `GEOMETRIC_CLEARANCE_OPTIMUM`，没有能量模型。 | 本报告与几何审计 JSON |
| 5 | T1_acetate 是否获得结构化学批准？ | **否**。10 项审核全 PENDING，无姓名/日期/签字。 | `Phase17_T1_review_packet/T1_review_form_phase17.csv` |
| 6 | BTC-edge 是否适合研究 UPA–BTC 局部相互作用？ | **条件性/未批准**。可研究局部芳环与羧酸根空间效应；两个 COOH 帽是显式假设；不是完整孔壁。 | `T1_model_scope_comparison.csv` |
| 7 | UPA Neutral 的独立 QM 构象是否稳定？ | **未计算**。只有 MMFF94s 构象与 CP2K 输入。 | `Phase17_UPA_QM/`、`software_probe.json` |
| 8 | UPA N9⁺ 的独立 QM 构象是否稳定？ | **未计算**。 | 同上 |
| 9 | C16/C17 的 GAFF2 类型歧义是否通过 QM 参考进一步判断？ | **否**。仍 `ATOMTYPE_UNVERIFIED`；本阶段未做替代拓扑或 QM。 | `Phase17_UPA_QM构象与improper验证报告.md` |
| 10 | 酰胺和稠合芳环 improper 是否能重现 QM 势能曲线？ | **未验证**。只有优先级与扫描协议，没有 QM 曲线。 | `improper_qm_priority.csv`、`improper_qm_scan_protocol.md` |
| 11 | AM1-BCC 电荷精度问题能否通过独立高精度路线解决？ | **未解决**。路线 A（修补 sqm 输出）与 B（RESP）均因无 AmberTools/QM 运行时阻断；路线 C（原始+归一化）完成。 | `Phase17_UPA电荷精度与替代电荷方案报告.md` |
| 12 | CP2K 的 PBEsol-D3(BJ) 是否得到实际验证？ | **否**。模板请求 D3(BJ)，但 `dftd3.dat` 的 PBEsol 参数与一次实际 SCF 都未核实。 | `Phase17_DFT/template_audit.json` |
| 13 | smearing 设置是否适合当前有限簇？ | **未验证**。模板 `SMEAR ON`；无 SCF/占据/熵输出。Phase 17 给出先 OFF 的决策顺序。 | `Phase17_DFT/smearing_decision.md` |
| 14 | cutoff、基组和盒子是否达到可接受数值收敛？ | **否**。250 Ry 仅模板；盒子 30/40/45 Å 不一致；无 200/250/300 Ry 数据。 | `Phase17_DFT方法学与收敛性报告.md` |
| 15 | E_int 是否在不同计算精度下稳定？ | **无 E_int**，无法回答。 | P5 |
| 16 | 是否首次获得 Neutral UPA–Zr6 的可信局部 QM 相互作用能？ | **否**。 | `Phase17_UPA_Zr6局部QM相互作用报告.md` |
| 17 | 是否获得 N9⁺ 的局部 QM 相互作用能？ | **否**。 | 同上 |
| 18 | 这些相互作用是否对封端模型和初始姿态敏感？ | **不能量化**；但已建立 53 个化学靶向姿态（含 T1_acetate 与 BTC-edge），可作为未来敏感性研究的起点。 | `pose_manifest.csv` |
| 19 | 是否有足够 QM 数据进入交叉力场开发？ | **否**。没有 QM E_int/力参考；交叉项仍 `NO_GO`。 | P6 |
| 20 | 是否有资格开展生产级 UPA@MOF-808 MD？ | **否**。 | 本矩阵 |

---

## 3. 七个门控（必须分开判断）

### A. T1 结构

**`BLOCKED`**（人工审核）。

- 联合几何审计：**通过**（0 严重冲突；5/5 起点一致）；
- 连接图：**通过**（CIF 推导；Zr–Zr 非键）；
- 人工审核：**未通过**（10/10 PENDING）；
- DFT 优化/频率：**未做**。

### B. UPA QM

**`BLOCKED` / `PARTIAL`**。

- 分子身份、质子化位点、原子映射：**通过**；
- 代表构象与 CP2K 输入：**已建立**；
- QM 几何/能量：**未执行**（无运行时）。

### C. UPA 力场

**`PARTIAL`**。

- 原始 AM1-BCC 与归一化拓扑保留；
- 电荷和偏差根因明确；
- C16/C17 `ATOMTYPE_UNVERIFIED`；
- improper 12 通用 + 1 specific；
- 无 QM 参考。

### D. DFT 方法

**`BLOCKED` / `METHOD_DIAGNOSTIC_ONLY`**。

- XC=PBEsol：Phase 16 已逐位复现；
- D3(BJ)：仅请求，未核实；
- cutoff/基组/盒子/E_int 收敛：**未做**；
- smearing：**未验证**；
- BSSE：**未做**；
- 运行时：**无**。

### E. 局部 QM 相互作用

**`BLOCKED`**。

- 53 个初步姿态与协议已有；
- 没有 complex/host/guest 单点；
- 没有 E_int、ΔE_def、BSSE。

### F. 交叉力场

**`NO_GO`**。

- 无 QM 参考；
- per-type MOF 电荷净 +0.088/+0.793；
- 初步姿态含未弛豫立体排斥；
- 只做了敏感性表，不拟合参数。

### G. 生产 MD

**`NO_GO`**。

- 需要 C、E、F 全部通过；
- 还需要周期模型、水、离子、N9⁺ 反离子、初始构型与重复模拟；
- 当前均未满足。

---

## 4. 允许的状态与本阶段实际使用

| 状态 | 用于 |
|---|---|
| `PASS` | P0、P7、P8 |
| `PARTIAL` | P2（UPA 力场/电荷）、C |
| `BLOCKED` | A、B、D、E、P5 |
| `BLOCKED_BY_MISSING_SOFTWARE` | P3、P5（本机运行时） |
| `STRUCTURE_CHEMISTRY_REVIEW_PENDING` | P1、T1 |
| `METHOD_DIAGNOSTIC_ONLY` | P3 |
| `PRELIMINARY_GEOMETRY_ONLY` | P4 |
| `QM_REFERENCE_PENDING` | P2、P6 |
| `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` | P6 |
| `CONDITIONAL_GO` | 总体 |

---

## 5. 本阶段可以/不可以声称的事

| 可以 | 不可以 |
|---|---|
| Phase 16 联合评分 bug 已修复；v3 通过联合几何审计 | “T1 已获结构化学批准” |
| 连接图已从 CIF 重建；Zr–Zr 不是共价键；123 对重新分类 | “Phase 16 的 0 严重冲突是错的”（修正后仍 0） |
| Phase 17 候选与 v3 数值等价；不需要 v4 | “T1 已 DFT 优化/频率验证” |
| 4 套 vdW 半径方案下结论不变 | “0.75/0.85 是普适化学定律” |
| UPA 身份与 N9/N17 映射核对；10 个构象的 CP2K 输入（sp+opt）已建 | “UPA 已 QM 优化/验证” |
| AM1-BCC 偏差逐原子量化；原始/归一化分开 | “AM1-BCC 精度已解决” |
| DFT 模板除盒子外一致；盒子 30/40/45 Å 不一致 | “PBEsol-D3(BJ) 已验证” |
| 53 个化学靶向初步姿态（3600 尝试） | “UPA 已与 Zr6 结合” |
| 交叉项在不同方案下排序稳定 | “交叉力场已验证” |
| 没有任何湿实验 | 任何载药/释放/细胞/动物结论 |

---

## 6. 最小放行路径

1. **T1 人工签字**：审核 `Phase17_T1_review_packet/`；明确“仅局部节点”范围；
2. **恢复 QM 运行时**：修复 WSL 或使用获批 HPC；先水分子 smoke；
3. **DFT 收敛**：200/250/300 Ry、REL_CUTOFF、盒子（host/guest/complex 统一 45 Å）、TZVP/TZV2P；以 **E_int** 判据；smearing 先 OFF；BSSE；
4. **P5 局部 QM**：先 1 个 Neutral 构型 complex/host/guest；通过后再扩展 N9⁺/BTC-edge；
5. **P6 交叉项**：只有 P5 有 QM 趋势后才讨论 LB/拟合；
6. **G 生产 MD**：最后；仍需周期模型、水、离子、反离子与重复模拟。

---

## 7. 判定

| 项 | 判定 |
|---|---|
| P0 | `PASS` |
| P1 | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` |
| P2 | `QM_REFERENCE_PENDING` / `PARTIAL` |
| P3 | `METHOD_DIAGNOSTIC_ONLY` + `BLOCKED_BY_MISSING_SOFTWARE` |
| P4 | `PRELIMINARY_GEOMETRY_ONLY` |
| P5 | `BLOCKED` |
| P6 | `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` / `QM_REFERENCE_PENDING` |
| P7 | `PASS` |
| P8 | `PASS` |
| **A T1 结构** | **`BLOCKED`** |
| **B UPA QM** | **`BLOCKED` / `PARTIAL`** |
| **C UPA 力场** | **`PARTIAL`** |
| **D DFT 方法** | **`BLOCKED` / `METHOD_DIAGNOSTIC_ONLY`** |
| **E 局部 QM** | **`BLOCKED`** |
| **F 交叉力场** | **`NO_GO`** |
| **G 生产 MD** | **`NO_GO`** |
| **总体** | **`CONDITIONAL_GO`（仅方法学推进）** |

**不是 `GO_FOR_LOCAL_QM_INTERACTION`：** T1 未签字、DFT 未收敛、无 QM 运行时。  
**不是总体 `BLOCKED`：** P0 已修复、53 个靶向姿态与 10 个 QM 输入已建、阻断是“待人工/待资源/待收敛”。  
**不是总体 `NO_GO`：** 没有发现不可修复的科学错误。
