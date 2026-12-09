# Phase 18｜计算推进与门控矩阵

**日期：** 2026-12-08  
**上游：** Phase 17 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**（方法学与输入完整性推进；**不是**生产 MD 放行）  
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 工作包状态

| 工作包 | 目标 | 状态 | 门控 | 关键证据 | 仍存在的阻断 |
|---|---|---|---|---|---|
| **P0** 基线与遗留问题 | Git/SHA/测试、复现 Zr KIND 缺陷 | **完成** | `PASS` | 131 测试；214/214、167/167；Phase 17 host/complex 真实运行均 ABORT | 无 |
| **P1** CP2K 输入生成器 | 完整 KIND、坐标映射、电荷、验证器 | **完成** | `PASS`（静态） | 2 套片段 + 20 个 UPA + 7 组变体 + 2 个补充；11/11 套验证 PASS | 84/130 原子片段未实际运行 |
| **P2** 运行时与方法学 | CP2K、D3(BJ)、smearing、收敛、BSSE | **部分完成** | `PARTIAL` | CP2K 2026.2 可运行；D3(BJ) 实跑；SMEAR OFF 收敛；UPA 收敛扫描 | E_int 收敛与生产 BSSE 未做 |
| **P3** UPA 独立 QM | 单点、优化、电子结构、improper | **部分完成** | `PARTIAL` / `QM_REFERENCE_PENDING` | 单点与收敛扫描（见 UPA 报告） | 几何优化/频率/improper 曲线未完成 |
| **P4** T1 人工审核 | 真实签字与模型选择 | **未通过** | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` | 10/10 PENDING，无姓名/日期/签字 | 无人工审核 |
| **P5** 首次 E_int | Neutral UPA–Zr6 | **未执行** | `BLOCKED` | 输入已修复，但 T1 未签字 | T1 + 资源 + 收敛 |
| **P6** 交叉力场 | QM 参考 | **未推进** | `NO_GO` | 无新 QM 力/能量参考 | 无 QM 参考 |
| **P7** 测试 | Phase 18 测试 | **完成** | `PASS` | `test_phase18_*` | — |
| **P8** 交付 | 报告/SHA/导航 | **完成** | `PASS` | 见执行报告 | — |

---

## 2. 七个门控

### A. T1 结构

**`BLOCKED`**

- 几何/连接图审计：Phase 17 已通过；
- 人工审核：**10/10 PENDING**，无姓名、日期、签字、模型选择；
- 本阶段**没有**伪造或自动批准任何审核项；
- 结果：任何 UPA–Zr6 complex/host/guest 的 QM 运行都不允许执行。

### B. UPA 独立 QM

**`PARTIAL` / `QM_REFERENCE_PENDING`**

- Neutral c1 / N9⁺ c1 单点：见 `Phase18_UPA独立QM与improper验证报告.md`；
- Neutral/N9⁺ c1 单点与 HOMO/LUMO 已完成；几何优化、频率、improper 扫描：**未完成**；
- 因此不能称为“UPA 已 QM 验证”。

### C. UPA 力场

**`PARTIAL`**（与 Phase 17 相同）

- 原始与归一化 AM1-BCC 两套保留；
- C16/C17 仍 `ATOMTYPE_UNVERIFIED`；
- improper 仍 12 通用 + 1 specific；
- 本阶段没有 QM improper 曲线，不能拟合或改 K。

### D. DFT 方法

**`PARTIAL` / `METHOD_VALIDATED_PARTIAL`**

- CP2K 2026.2 实际运行；
- PBEsol-D3(BJ) 参数与色散能实跑确认；
- SMEAR OFF 可收敛（水二聚体、UPA 单点）；
- UPA 的 cutoff / REL_CUTOFF / 盒子 / 基组敏感性：见 DFT 报告（REL_CUTOFF 收敛；CUTOFF/盒子未达 1 kcal/mol；TZVP 差 8.89 kcal/mol）；
- **E_int 的收敛判据（≤0.5–1.0 kcal/mol）无法评估**，因为没有获批的 complex/host/guest 运行；
- 生产 BSSE 未做；仅在方法层测试 CP2K `&BSSE`。

### E. CP2K 输入

**`PASS`（Phase 18 输入；运行时解析边界已写明）**

- 所有元素均有 KIND；Zr 使用核实的 `TZV2P-MOLOPT-SR-GTH / GTH-PBE-q12`；
- host/guest 是 complex 的精确子集；电荷守恒；三件套设置一致；
- 静态验证 11/11 套 PASS（含 7 组收敛变体与 2 个补充输入）；
- Phase 17 的缺陷输入已用真实 CP2K 运行证明不可用；
- 84/130 原子片段本身**未经 CP2K 实际解析**（T1 未审核），只验证了 KIND 表在 ZrO₂ 中可用。

### F. 局部 QM 相互作用

**`BLOCKED`**

- 无 E_complex / E_host / E_guest；
- 无 E_int、无 ΔE_def、无 BSSE 校正；
- 阻断：`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + 资源边界。

### G. 交叉力场

**`NO_GO`**

- 没有新的 QM 能量/力参考；
- 53 个姿态仍含未弛豫立体排斥；
- 不得用 MM 对和拟合交叉项。

### H. 生产 MD

**`NO_GO`**

- 需要 A、C、D、F 全部通过，并补充周期模型、水、离子、反离子与重复模拟。

---

## 3. 允许 / 不允许声称的事

| 可以 | 不可以 |
|---|---|
| Phase 17 的 Zr KIND 缺失已复现并用真实 CP2K 证明 | “Phase 17 输入只是没跑” |
| Phase 18 片段输入通过元素/基组/赝势/坐标/电荷/设置验证 | “84/130 原子片段已能跑” |
| CP2K 2026.2 与数据文件在本机可用 | “本机可做生产级周期 DFT” |
| PBEsol-D3(BJ) 参数与色散能被实际读取 | “D3(BJ) 只停留在模板” |
| SMEAR OFF 在闭壳层小体系与 UPA 单点收敛 | “smearing 问题已彻底解决” |
| UPA 单点/收敛扫描已执行（若结果支持） | “UPA 已完成 QM 几何优化/频率验证” |
| T1 审核仍为 PENDING | “T1 已获结构化学批准” |
| 仍无 UPA–Zr6 E_int | 任何“结合能/吸附能/水相自由能”数值 |

---

## 4. 最小放行路径

1. **T1 人工签字**（`Phase17_T1_review_packet/`），明确模型范围；
2. **SCF 策略**：为含 Zr 体系确定稳健混合/初猜，先在 T1 host 上验证；
3. **资源**：84/130 原子 45 Å / 250 Ry 的内存实测（本机可能不足，需 HPC）；
4. **E_int 收敛**：200/250/300 Ry、REL_CUTOFF、35/40/45 Å、TZVP/TZV2P，以 E_int 判据；
5. **BSSE**：在获批体系上执行 ghost 基组 counterpoise；
6. **UPA 优化/频率/improper**：完成后再谈力场修正；
7. **交叉项与生产 MD**：最后。

---

## 5. 判定

| 项 | 判定 |
|---|---|
| P0 | `PASS` |
| P1 | `PASS`（静态） |
| P2 | `PARTIAL` |
| P3 | `PARTIAL` / `QM_REFERENCE_PENDING` |
| P4 | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` |
| P5 | `BLOCKED` |
| P6 | `NO_GO` |
| P7 | `PASS` |
| P8 | `PASS` |
| **A T1** | **`BLOCKED`** |
| **B UPA QM** | **`PARTIAL`** |
| **C UPA 力场** | **`PARTIAL`** |
| **D DFT 方法** | **`PARTIAL`** |
| **E CP2K 输入** | **`PASS`** |
| **F 局部 QM** | **`BLOCKED`** |
| **G 交叉力场** | **`NO_GO`** |
| **H 生产 MD** | **`NO_GO`** |
| **总体** | **`CONDITIONAL_GO`（仅方法学推进）** |

**不是 `GO_FOR_LOCAL_QM_INTERACTION`：** T1 未签字，complex/host/guest 未运行。
**不是总体 `BLOCKED`：** 运行时已恢复、输入缺陷已修复、UPA 单点可执行。
**不是 `NO_GO`：** 未发现不可修复的科学错误。
