# Phase 16｜DFT 方法学与收敛性报告

**日期：** 2026-12-08  
**对象：** Phase 15 T1 v2 CP2K 诊断输入；Phase 16 T1 v3 / UPA / 复合物生产模板  
**软件：** CP2K 2026.2（`/opt/micromamba/envs/cp2k/bin/cp2k.popt`，SHA `a0be1089…d8e4`）  
**状态：** **`METHOD_DIAGNOSTIC_ONLY`**；本机生产级 T1 DFT **`BLOCKED_BY_MEMORY`**；P4 仍 **`BLOCKED_BY_DFT_CONVERGENCE`**  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 15 的 T1 输入**实际执行的是 PBEsol-D3(0)**（零阻尼），不是报告中所写的 PBEsol-D3(BJ)。XC 泛函确实是 PBEsol（已用显式 PBEsol 输入逐位复现水分子能量）；缺失的 `REL_CUTOFF` 不是 5.9 Ha 能量差的来源。50/60 Ry 的 5.909253353 Ha 差异是 **cutoff 远未收敛**的表现，不能用于任何吸附/结合能。本机无法稳定重跑 50 Ry 变体（`mmap errno 12`），因此生产级 T1 DFT 仍由内存阻断；Phase 16 已建立显式、可执行的 250 Ry / TZV2P / D3(BJ) 模板与 Slurm 模板，但未提交。

---

## 2. Phase 15 输入逐项审计

审计对象：

- `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut50_box32/T1v2_cut50_box32.inp`
- `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut60_box32/T1v2_cut60_box32.inp`

| 项 | Phase 15 输入 | 审计判定 |
|---|---|---|
| 程序 | CP2K 2026.2，`cp2k.popt`，单 rank，2 threads | 与 Phase 15 报告一致 |
| XC 写法 | `&XC_FUNCTIONAL PBE` + `&PBE PARAMETRIZATION PBEsol` | **实际为 PBEsol**；触发“shortcut + explicit functional”警告，但能量与显式 PBEsol 逐位一致 |
| D3 写法 | `POTENTIAL_TYPE PAIR_POTENTIAL`，`TYPE DFTD3`，`REFERENCE_FUNCTIONAL PBEsol` | **D3 零阻尼（D3(0)）**；CP2K 2026.2 中 `DFTD3` = zero damping，`DFTD3(BJ)` = BJ damping |
| 基组文件 | `BASIS_MOLOPT` | Zr DZVP-MOLOPT-SR-GTH、O/C/H TZVP-MOLOPT-GTH 均在该文件；Zr TZV2P **不在**该文件 |
| Zr 基组/赝势 | DZVP-MOLOPT-SR-GTH / GTH-PBE-q12 | 存在；生产应升到 TZV2P-MOLOPT-SR-GTH（`BASIS_MOLOPT_UCL`） |
| O/C/H 基组/赝势 | TZVP-MOLOPT-GTH / GTH-PBE-q6/q4/q1 | 存在 |
| MGRID | `CUTOFF 50/60`，`NGRIDS 4`；未写 REL_CUTOFF | 默认 REL_CUTOFF 60；水分子测试显示其影响 <6×10⁻⁸ Ha，不是 5.9 Ha 的来源 |
| SCF | `SCF_GUESS ATOMIC`，`EPS_SCF 1e-4`，`MAX_SCF 30`；无 smearing/outer SCF | 诊断级；生产需 1e-6、MAX_SCF ≥100、smearing、多初猜 |
| Poisson | `PERIODIC NONE`，`PSOLVER ANALYTIC` | 孤立簇正确 |
| 盒 | 32×32×32 Å；另试 40 Å | 32 Å 对中性簇可用但需盒收敛测试；40 Å 在本机启动失败 |
| 电荷/多重度 | 0 / 1 | 与 T1 形式电荷/闭壳层假设一致，但未做自旋/能隙验证 |
| 坐标 | T1 v2 candidate | 84 原子；v2 甲基 H 已修正，但仍未人工批准 |
| 输出 | `cutoff_series/*.out` | 50/60 Ry 成功；70 Ry、50 Ry/40 Å 启动 segfault |

---

## 3. 实际执行的方法：PBEsol-D3(0)

### 3.1 XC：PBEsol 已确认

在 50 Ry、TZV2P-MOLOPT-GTH、12 Å 盒的水分子上比较：

| 输入 | 总能量 / Ha |
|---|---:|
| Phase 15 写法（PBE shortcut + `&PBE PARAMETRIZATION PBEsol`） | **−14.462920417083225** |
| 显式 PBEsol（`&XC_FUNCTIONAL` + `&PBE PARAMETRIZATION PBEsol`） | **−14.462920417083225** |
| 纯 PBE（`&XC_FUNCTIONAL PBE`） | −14.533934617565796 |

Phase 15 写法与显式 PBEsol **逐位相同**，与 PBE 相差 0.0710142 Ha。因此 Phase 15 的 XC 是 PBEsol；警告是输入风格警告，不是方法错误。

### 3.2 D3：实际为零阻尼，不是 BJ

CP2K 2026.2 输入参考明确：

- `TYPE DFTD3` = “Grimme D3 method (zero damping)”；
- `TYPE DFTD3(BJ)` = “Grimme D3 method (Becke-Johnson damping)”。

Phase 15 输入写的是 `TYPE DFTD3`，所以执行的是 **D3(0)**。直接证据来自 Phase 16 复跑时 CP2K 在 SCF 前写出的 D3 设置：

```
Dispersion potential type: DFT-D3
Scaling parameter (s6)    1.0000000000000000
Scaling parameter (s8)    0.61199999999999999
Zero Damping parameter (sr6)   1.3450000000000000
Zero Damping parameter (sr8)   1.0000000000000000
```

文件：`04_MOF_MCOF/Phase16_DFT/diagnostics/t1_cut50_d3zero_verbose_partial.dftd`。

水二聚体对照（50 Ry，同 XC/基组）：

| D3 类型 | Dispersion energy / Ha |
|---|---:|
| D3(0) | −0.00057110535159 |
| D3(BJ) | −0.00047285050476 |

**判定：** Phase 15 的 T1 `Dispersion energy = −0.08178825995449 Ha` 属于 **D3(0)**；Phase 15 报告中的 “PBEsol-D3(BJ)” 是文档错误。D3(BJ) 的 T1 色散能尚未计算；生产模板已显式写 `TYPE DFTD3(BJ)`。

---

## 4. 截断收敛性

### 4.1 Phase 15 的两个诊断点

| Cutoff / Ry | 盒 / Å | 状态 | 退出 | SCF 步 | E / Ha | 色散 / Ha |
|---:|---:|---|---:|---:|---:|---:|
| 50 | 32 | 收敛 | 0 | 16 | **−918.993779782448883** | −0.08178825995449 |
| 60 | 32 | 收敛 | 0 | 15 | **−913.084526429374591** | −0.08178825995449 |
| 70 | 32 | 启动 segfault | 139 | — | — | — |
| 50 | 40 | 启动 segfault | 139 | — | — | — |

\[
E(50)-E(60) = -5.909253353\ \mathrm{Ha} \approx -160.8\ \mathrm{eV}
\]

这个差值不是“收敛到 5.9 Ha 误差”的正常曲线；它说明 50/60 Ry 对 84 原子 Zr/O/TZVP 簇的平面波网格**远未收敛**，两次 SCF 甚至可能落到不同解。不同 cutoff 的总能量不能当作吸附能，也不能用它们的差做任何物理结论。

### 4.2 本机能否重跑 50 Ry 变体

Phase 16 尝试了 4 个 50 Ry 变体（`TYPE DFTD3(BJ)`、显式 REL_CUTOFF 50、`EPS_SCF 1e-6`、`MAX_SCF 100`）以及 60 Ry + D3(BJ)。全部在 SCF 前 4–5 s 内以 `SIGSEGV` / `mmap, errno: 12`（exit 139）失败。运行时 WSL1 可用内存 4.68 GB（Phase 15 成功时为 5.58 GB）。这说明：

- 本机内存边界不稳定，`BLOCKED_BY_MEMORY` 不是一次性偶发；
- 不应反复重跑已确认失败的高内存计算；
- 失败输入/输出保留在 `.tmp/runs/2026-12-08/phase16/cp2k_t1_tests/`，不作为结果。

### 4.3 生产 cutoff 方案

建议在 HPC 上按 200 / 250 / 300 Ry（必要时 350 Ry）做同结构、同基组、同盒子、同 XC/D3 的收敛测试。初始判据：每原子能量变化 1–2 meV，同时检查最大力和 SCF 收敛。250 Ry 是模板起点，不代表已经收敛。

---

## 5. 基组与赝势可用性

| 元素 | Phase 15 | 生产建议 | 本地数据库核实 |
|---|---|---|---|
| Zr | DZVP-MOLOPT-SR-GTH + GTH-PBE-q12 | **TZV2P-MOLOPT-SR-GTH** + GTH-PBE-q12 | TZV2P 在 `BASIS_MOLOPT_UCL`（第 669 行）；`BASIS_MOLOPT` 只有 SZV/DZVP |
| O | TZVP-MOLOPT-GTH + GTH-PBE-q6 | TZV2P-MOLOPT-GTH + q6 | `BASIS_MOLOPT` 第 241 行 |
| C | TZVP-MOLOPT-GTH + GTH-PBE-q4 | TZV2P-MOLOPT-GTH + q4 | `BASIS_MOLOPT` 第 141 行 |
| H | TZVP-MOLOPT-GTH + GTH-PBE-q1 | TZV2P-MOLOPT-GTH + q1 | `BASIS_MOLOPT` 第 91 行 |
| F（UPA） | — | TZV2P-MOLOPT-GTH + GTH-PBE-q7 | `BASIS_MOLOPT` 第 291 行 |
| N（UPA） | — | TZV2P-MOLOPT-GTH + GTH-PBE-q5 | `BASIS_MOLOPT` 第 191 行 |

**关键修正：** 不能只把 `BASIS_SET` 改成 `TZV2P-MOLOPT-SR-GTH` 而不加载 `BASIS_MOLOPT_UCL`；否则 Zr 基组找不到。Phase 16 模板同时加载 `BASIS_MOLOPT` 与 `BASIS_MOLOPT_UCL`。

---

## 6. SCF、几何、频率、BSSE 状态

| 项 | 状态 | 说明 |
|---|---|---|
| SCF 收敛 | 诊断级 | Phase 15 `EPS_SCF 1e-4`、`MAX_SCF 30`、无 smearing/outer SCF；生产模板 `1e-6`、100 步、Fermi smearing、outer SCF |
| T1 几何优化 | **未做** | Phase 16 模板含未约束优化与“仅 H 优化”两阶段；未运行 |
| 频率 | **未做** | 模板存在；84 原子全 Hessian 需 32–64 核 / 128–256 GB |
| BSSE / counterpoise | **未做** | 协议已写；CP2K counterpoise 可行性需在 HPC 上确认 |
| 自旋/能隙 | **未做** | Zr(IV) d0 闭壳层假设未用 DFT 验证；需检查能隙、Mulliken 自旋、是否出现混合价/氧空位 |
| 溶剂 | **未做** | 真空；不能写成水相吸附自由能 |

---

## 7. Phase 16 生产模板

目录：`04_MOF_MCOF/Phase16_DFT/`

| 文件 | 计算对象 | 关键设置 |
|---|---|---|
| `t1_single_point.inp` | T1 v3，84 原子 | 250 Ry，REL_CUTOFF 80，TZV2P，PBEsol，D3(BJ)，40 Å 盒，charge 0/mult 1 |
| `t1_geo_opt.inp` | 同上 | 未约束 BFGS，MAX_FORCE 4.5×10⁻⁴ |
| `t1_geo_opt_stage1_h_only.inp` | 同上 | 56 个重原子固定，仅 28 H 优化 |
| `t1_frequency.inp` | 同上 | `VIBRATIONAL_ANALYSIS`，全 Hessian |
| `upa_neutral_energy.inp` / `upa_n9plus_energy.inp` | UPA 46/47 原子 | 30 Å 盒，charge 0/+1，mult 1 |
| `upa_neutral_geo_opt.inp` | UPA 中性 | BFGS |
| `complex_neutral_single_point.inp` / `complex_n9plus_single_point.inp` | T1 + UPA 初始几何 | 45 Å 盒，charge 0/+1；坐标路径指向 Phase 16 initial geometry |
| `interaction_energy_protocol.md` | Host–Guest | 同一方法算 complex/host/guest；E_int 公式、形变能、BSSE 边界 |
| `slurm/*.slurm` | 5 个作业模板 | 记录 module/MPI/内存/墙钟/输入 SHA/退出码；**未提交** |

所有模板显式写出：XC、D3 阻尼类型、基组、赝势、CUTOFF、REL_CUTOFF、EPS_SCF、MAX_SCF、总电荷、多重度、盒子、计算对象。模板是 HPC 输入，不是本地运行结果。

### 7.1 模板语法验证（水分子，50 Ry）

为避免交付不可解析的 HPC 输入，Phase 16 用同一套 `&DFT`/`&SCF`/`&XC`/D3(BJ)/`&MGRID` 段在水分子上做了语法验证：

| 验证 | 结果 |
|---|---|
| `&SMEAR ON` + `METHOD FERMI_DIRAC` + `ADDED_MOS` + `&OUTER_SCF` + `TYPE DFTD3(BJ)` | **exit 0**，SCF 12 步，E = −14.463018708 Ha |
| `&FIXED_ATOMS` + `COMPONENTS_TO_FIX XYZ` + `LIST` | **exit 0**，3 步水分子优化 |
| 顶层 `&VIBRATIONAL_ANALYSIS`（不在 `&MOTION` 内） | **exit 0**，频率输出出现 |

**修正记录：** 初版模板写了 `METHOD FERMI`，CP2K 2026.2 报 `invalid value for enumeration:FERMI`；有效值是 `FERMI_DIRAC`。初版还把 `&VIBRATIONAL_ANALYSIS` 放在 `&MOTION` 内，CP2K 报 `unknown subsection VIBRATIONAL_ANALYSIS of section MOTION`；正确的是顶层 section。两者已在交付前修正并验证。**未做：** 250 Ry / 84 原子 T1 模板未在本机运行（内存阻断）。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| Phase 15 是否真的执行 PBEsol？ | **是**（水分子显式 PBEsol 逐位复现） |
| Phase 15 是否真的执行 D3(BJ)？ | **否**；执行的是 **D3(0)** |
| 缺失 REL_CUTOFF 是否是 5.9 Ha 差的主因？ | **否**；水分子测试 <6×10⁻⁸ Ha |
| 50/60 Ry 是否收敛？ | **否**；差 5.909 Ha |
| 本机能否完成 70 Ry / 40 Å / 更多 50 Ry 变体？ | **否**；`mmap errno 12`，exit 139 |
| 是否完成 T1 几何优化/频率/BSSE？ | **否** |
| 是否可称“生产级 T1 DFT”？ | **否**（`METHOD_DIAGNOSTIC_ONLY`） |
| 是否已建立可执行生产模板？ | **是**（250 Ry / TZV2P / D3(BJ) / Slurm，未提交） |
| P4 局部 QM 的 DFT 门控 | **`BLOCKED_BY_DFT_CONVERGENCE`** |

**可以声称：** “Phase 15 的 XC 是 PBEsol；D3 是零阻尼；50/60 Ry 诊断点存在但远未收敛；本机无法稳定重跑更多 T1 变体；生产模板已按 250 Ry / TZV2P / D3(BJ) 建立。”  
**不可以声称：** “Phase 15 用了 D3(BJ)”、“T1 DFT 已收敛”、“50/60 Ry 能量可用于结合能”、“本机可完成生产级 T1 DFT”。
