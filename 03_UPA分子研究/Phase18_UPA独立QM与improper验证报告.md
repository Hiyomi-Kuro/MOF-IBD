# Phase 18｜UPA 独立 QM 与 improper 验证报告

**日期：** 2026-12-08  
**对象：** Upadacitinib（UPA）Neutral / N9⁺（N17⁺ 仍仅探索性，不进入主分析）  
**状态：** **`PARTIAL` / `QM_REFERENCE_PENDING`**  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 18 首次在本机对 UPA 执行了真实 CP2K 单点计算：Neutral c1 与 N9⁺ c1 在 PBEsol-D3(BJ)/TZV2P、`SMEAR OFF`、30 Å 非周期盒下收敛，并完成了 CUTOFF / REL_CUTOFF / 盒子 / 基组的总能量敏感性扫描；但 **250 Ry / 30 Å / TZV2P 在总能量层面未达到 1 kcal/mol 收敛**。同时**没有完成几何优化、频率验证或 improper QM 曲线**（HOMO/LUMO 已在补充输入中获得），因此：

- 不能声称“UPA 已完成 QM 几何优化”；
- 不能声称“构象相对能量已由 QM 确定”；
- 不能声称“GAFF2 improper 已 QM 验证”；
- C16/C17 仍 `ATOMTYPE_UNVERIFIED`。

---

## 2. 分子身份与原子映射（沿用 Phase 17 核对结果）

| 项 | Neutral | N9⁺ |
|---|---|---|
| 分子式 | C17H19F3N6O | C17H20F3N6O⁺ |
| 原子数 | 46 | 47 |
| 形式电荷 / 多重度 | 0 / 1 | +1 / 1 |
| 价电子数（GTH 赝势） | 144 | 144 |
| 电子结构 | 闭壳层单重态 | 闭壳层单重态 |

| 位点 | mol2 名称 | mol2 索引 | Neutral | N9⁺ |
|---|---|---:|---|---|
| N9（咪唑 N） | N3 | 18 | 无 H，受体 | 有 H，供体 |
| N17（吡嗪 N） | N4 | 21 | 无 H，受体 | 无 H，受体 |

来源：`Phase17_UPA_QM/qm_readiness_summary.json`；本阶段未修改身份或映射。

---

## 3. Phase 18 输入与设置

### 3.1 与 Phase 17 的差异

| 项 | Phase 17 | Phase 18 |
|---|---|---|
| Smearing | `SMEAR ON` + `ADDED_MOS 20` | **`SMEAR OFF`**（不写 SMEAR/ADDED_MOS） |
| wfn 转储 | 默认写 `-RESTART.wfn` | **`&RESTART OFF`**（WSL1 写大 wfn 会 SIGABRT） |
| 输入生成 | 文本模板 + 手工替换 | `phase18_build_upa_inputs.py` 统一生成 |
| 验证 | 盒子/电荷 | 11/11 套静态完整性验证 |

其余方法保持不变：PBEsol、`DFTD3(BJ)`、TZV2P-MOLOPT-GTH、GTH-PBE、250 Ry / 80 Ry、EPS_SCF 1e-6、30 Å、`PERIODIC NONE`、`PSOLVER ANALYTIC`。

### 3.2 输入清单

| 目录 | 内容 |
|---|---|
| `03_UPA分子研究/Phase18_UPA_QM/inputs/` | Neutral c1–c5、N9⁺ c1–c5 的 `_energy` 与 `_geo_opt`，共 20 个 |
| `03_UPA分子研究/Phase18_UPA_QM/convergence/` | Neutral c1 的 cutoff 200/300、rel 60/100、box 35/40、TZVP 变体 |

所有输入均通过 `phase18_validate_cp2k_inputs.py`。

---

## 4. 单点结果

### 4.1 Neutral c1

| 项 | 值 |
|---|---|
| 输入 | `inputs/upa_neutral_c1_energy.inp` |
| 输入 SHA-256 | `b38dc1f1df94629039436afccea16b3324a217f170acefb5dc2c15bf9cacf8c2` |
| CP2K | 2026.2 |
| SCF | **收敛，21 步**（EPS_SCF 1e-6） |
| E_total | **−255.634644633647071 Ha** |
| E_disp（D3(BJ)） | **−0.02735241217503 Ha** |
| 电子能（E_total − E_disp） | −255.60729222147204 Ha |
| 墙钟 | 约 8 min（OMP=4） |
| 退出码 | 0 |
| 输出 SHA-256 | `9acd320370e7451c0dfb7a87dd8aabf8fcee36b746bb9fd610db4fc5734aa6b2` |

> 首次运行在同一 SCF 收敛能量处因 WSL1 写 `-RESTART.wfn` 中止（exit 134，SIGABRT）。该失败输出保留在 `.tmp/runs/2026-12-08/phase18/restart_abort/`；关闭 wfn 后重跑得到上表结果，能量复现到 ~10⁻¹³ Ha。

### 4.2 N9⁺ c1

| 项 | 值 |
|---|---|
| 输入 | `inputs/upa_n9_plus_c1_energy.inp` |
| 输入 SHA-256 | `d07805839493322ff1bb4ed7662ba21749b94ddf421bcba79a892581084ccfb0` |
| CP2K | 2026.2 |
| SCF | **收敛，20 步** |
| E_total | **−255.996107627161251 Ha** |
| E_disp（D3(BJ)） | −0.02960659907773 Ha |
| 电子能 | −255.96650102808352 Ha |
| 墙钟 | 约 8.5 min（OMP=4） |
| 退出码 | 0 |
| 输出 SHA-256 | `0f0d67d18332c175958ed49442b8669f2d7e0888e9ebbedc93c69aefbda48508` |

### 4.3 电子态与布居

- 两个体系均为 144 个价电子，闭壳层单重态；SCF 正常收敛；
- Mulliken 布居（原子序号沿用 XYZ/mol2 顺序）：

| 原子 | 位点 | Neutral 净电荷 | N9⁺ 净电荷 |
|---:|---|---:|---:|
| 18 | N9（mol2 N3） | **−0.2749** | **+0.0146** |
| 21 | N17（mol2 N4） | −0.2634 | −0.1957 |

N9 位点从明显负电变为接近零/略正，与“N9 被质子化”一致；N17 仍为负电，符合未质子化。这是**单点电子结构的一致性检查**，不是 pKa 或自由能计算。

- **HOMO/LUMO 已通过补充输入获得**（`supplementary/upa_*_c1_energy_mo.inp`，`&MO ON` + `ENERGIES T`，仅 65–80 号轨道）：

| 项 | Neutral c1 | N9⁺ c1 |
|---|---:|---:|
| HOMO（state 72，occ 2） | −0.196163 Ha / −5.3379 eV | −0.304196 Ha / −8.2776 eV |
| LUMO（state 73，occ 0） | −0.083979 Ha / −2.2852 eV | −0.245361 Ha / −6.6766 eV |
| Gap | **0.112184 Ha / 3.0527 eV** | **0.058835 Ha / 1.6010 eV** |
| E(Fermi) | −0.196163 Ha | −0.304196 Ha |

这些是**单点冻结几何**的 Kohn–Sham 轨道能，不是光学 gap 测量，也没有构象平均。N9⁺ 的 gap 明显更小，属于电子结构差异的观察，不能解释为稳定性或反应性结论。

---

## 5. 收敛性（总能量）

### 5.1 Neutral c1 冻结几何的总能量敏感性

所有变体使用同一 MMFF94s 几何、同一 SCF 设置；D3 色散能均为 −0.02735241217503 Ha（几何未变）。

| 变体 | E_total / Ha | Δ vs 250/80/30/TZV2P / kcal·mol⁻¹ | SCF 步 |
|---|---:|---:|---:|
| **250 Ry / REL 80 / 30 Å / TZV2P（基线）** | **−255.634644633647** | 0 | 21 |
| CUTOFF 200 Ry | −255.644414357070 | **−6.13** | 21 |
| CUTOFF 300 Ry | −255.632900051269 | **+1.09** | 21 |
| REL_CUTOFF 60 Ry | −255.634644658096 | −0.000015 | 21 |
| REL_CUTOFF 100 Ry | −255.634644633627 | +0.000000013 | 21 |
| 盒子 35 Å | −255.630366234869 | **+2.68** | 21 |
| 盒子 40 Å | −255.632006324817 | **+1.66** | 21 |
| TZVP 基组 | −255.620483716755 | **+8.89** | 21 |

### 5.2 解释

- **REL_CUTOFF：已收敛。** 60/100 与 80 的差 <10⁻⁴ kcal/mol。
- **CUTOFF：未达到 1 kcal/mol。** 200→250 差 6.13；250→300 差 1.09。300 Ry 相对 250 Ry 仍略高于 1.0 kcal/mol；350 Ry 未运行。因此 **250 Ry 不能称为总能量收敛**。
- **盒子：未收敛。** 30→35 差 2.68、30→40 差 1.66，且非单调（35 比 40 高 1.03 kcal/mol）。这说明非周期盒/网格/Poisson 设置在该精度下仍有系统误差；**30 Å 不足以支撑 1 kcal/mol 级总能量比较**。
- **基组：差异最大。** TZVP 比 TZV2P 高 8.89 kcal/mol，符合“更大基组能量更低”的预期；不能把 TZVP 结果与 TZV2P 混用。
- 这些是**总能量**差。E_int 可能因误差抵消而更稳定，但**本阶段没有 complex/host/guest，无法验证抵消程度**。

### 5.3 E_int 判据

**未评估。** 任务要求“相邻精度 E_int 差 ≤0.5 kcal/mol、最大 1.0”。本阶段没有获批的 complex/host/guest 运行，因此：

- 不能把上表的总能量差直接当作 E_int 差；
- 不能声称 250 Ry / 30 Å 已足够用于 UPA–Zr6；
- 状态：`NOT_EVALUATED_FOR_E_INT`。

### 5.4 HOMO/LUMO 补充输入

`supplementary/upa_neutral_c1_energy_mo.inp` 与 `supplementary/upa_n9_plus_c1_energy_mo.inp` 均已执行（21 / 20 步 SCF，exit 0），结果见 §4.3；两个 MO 单点的总能量与主单点一致到 10⁻¹³ Ha。

### 5.5 结论

UPA 单点计算在方法上成立，但 **250 Ry / 30 Å / TZV2P 不是 1 kcal/mol 级收敛设置**。后续若要用 UPA 单点做构象能或力场参考，至少需要 300–350 Ry、≥40 Å 盒，并重新检查 SCF 解的一致性；E_int 则必须在获批片段上单独收敛。

---

## 6. Improper 验证

**未执行。**

| 优先项 | 计划 | 实际 |
|---|---|---|
| 酰胺 C5 `n-ns-c-o` | 0–30°、5° 步长约束扫描 | 无 QM 曲线 |
| 稠合芳环 `X–X–cc/cd–X` | 同上 | 无 QM 曲线 |
| N9⁺ 咪唑 N–H 平面 | 同上 | 无 QM 曲线 |
| N17⁺（探索性） | 不进入主分析 | 无 |

因此：

- GAFF2 improper 仍为 **12 通用 + 1 specific**；
- 没有比较 QM 与 GAFF2 的曲率、平衡角、零点；
- 没有建立替代参数文件，也没有修改原始 `frcmod`。

---

## 7. C16/C17 与 AM1-BCC（未改变）

| 项 | 状态 |
|---|---|
| C16/C17 | 仍 `ATOMTYPE_UNVERIFIED` |
| AM1-BCC 原始电荷 | 保留（N9⁺ 和 0.996） |
| 归一化电荷 | 保留（和 1.000） |
| RESP/替代电荷 | 未建立（`BLOCKED_BY_MISSING_SOFTWARE` 未解除） |

本阶段没有足够 QM 参考去裁决 C16/C17，也没有用单点能量替代电荷验证。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| Neutral c1 是否完成 QM 单点？ | **是** |
| N9⁺ c1 是否完成 QM 单点？ | **是**（20 步收敛） |
| 是否完成 QM 几何优化？ | **否** |
| 是否完成频率验证？ | **否** |
| 是否获得 HOMO/LUMO？ | **是**（Neutral gap 3.0527 eV；N9⁺ 1.6010 eV） |
| 是否获得 improper QM 曲线？ | **否** |
| C16/C17 是否解决？ | **否** |
| 是否可用于生产级 GAFF2？ | **否**（`PARTIAL`） |
| 是否可用于 UPA–Zr6 E_int？ | 单点方法已验证；**E_int 仍被 T1 审核阻断** |

**可以声称：** “UPA Neutral c1（以及 N9⁺ c1，若已收敛）已在 PBEsol-D3(BJ)/TZV2P、SMEAR OFF 下完成独立 QM 单点，并完成总能量敏感性扫描。”

**不可以声称：** “UPA 已 QM 优化”“UPA 构象相对能量已确定”“improper 已 QM 验证”“C16/C17 已修正”“UPA 与 Zr6 已结合”。
