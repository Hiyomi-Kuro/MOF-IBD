# Phase 18｜DFT 方法学与收敛性报告

**日期：** 2026-12-08  
**范围：** CP2K 2026.2、PBEsol-D3(BJ)、SMEAR OFF、CUTOFF / REL_CUTOFF / 盒子 / 基组敏感性、BSSE 机制、Zr 体系 SCF  
**状态：** **`PARTIAL` / `METHOD_VALIDATED_PARTIAL`**；E_int 收敛 **`NOT_EVALUATED_FOR_E_INT`**  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 结论摘要

| 问题 | 结论 |
|---|---|
| CP2K 是否真实运行？ | **是**，2026.2，WSL1 |
| PBEsol-D3(BJ) 是否真实读取？ | **是**（a1/s8/a2 与色散能见 §3） |
| SMEAR OFF 能否收敛？ | **能**（水二聚体 11 步；UPA Neutral 21 步；N9⁺ 20 步） |
| UPA 总能量对 CUTOFF 是否稳定？ | **否**（250→300 差 1.09 kcal/mol） |
| UPA 总能量对 REL_CUTOFF / 盒子 / 基组是否稳定？ | REL_CUTOFF 稳定；盒子非单调（1.7–2.7）；TZVP 差 8.89 kcal/mol |
| E_int 是否收敛？ | **未评估**：T1 未签字，complex/host/guest 不允许运行 |
| BSSE 是否做？ | 水二聚体机制已执行；**生产体系未做** |
| Zr 体系 SCF 是否稳定？ | **否**：ZrO₂ 极小体系 100 步未收敛（混合问题） |

---

## 2. 运行时

详见 `00_项目管理/Phase18_QM运行时与资源验证报告.md`。要点：

- CP2K 2026.2（binary SHA `a0be1089…d8e4`）位于 WSL1 `phase13-ubuntu`；
- WSL2 仍因 Windows 提交内存不足无法启动；
- 初次 `libtorch_cpu.so` 映射失败由 `igfxextN.exe` 占 33 GB 提交内存导致，不是 CP2K 损坏；
- 单点输入写 `-RESTART.wfn` 在 WSL1 上会中止，已统一改为 `&RESTART OFF`。

---

## 3. PBEsol-D3(BJ) 验证

### 3.1 三个水二聚体单点

同一几何（O–O 2.900 Å）、20 Å 盒、250 Ry / 80 Ry、TZV2P-MOLOPT-GTH、PBEsol、SMEAR OFF：

| 变体 | E_total / Ha | E_disp / Ha | E_total − E_disp / Ha | SCF 步 |
|---|---:|---:|---:|---:|
| D3(BJ) | −34.30175783575952 | −0.00047285050476 | −34.30128498525476 | 11 |
| D3(0) | −34.30185609060636 | −0.00057110535159 | −34.30128498525477 | 11 |
| 无 D3 | −34.30128498525478 | — | −34.30128498525478 | 11 |

**结论：**

1. 三种设置的**电子能一致到 10⁻¹⁴ Ha**，说明差异只来自色散修正；
2. D3(BJ) 输出参数 **s6=1.0000、a1=0.4466、s8=2.9491、a2=6.1742**——这是 PBEsol 的 BJ 参数组合；
3. D3(0) 与 D3(BJ) 的色散能差 0.00009825 Ha ≈ **0.0617 kcal/mol**（该二聚体）；
4. Phase 15 的 D3(0) 历史结果保留，**不与 D3(BJ) 合并**。

### 3.2 关于 `dftd3.dat`

本机 `dftd3.dat`（SHA `4aa1e246…6dd1d`）是数值参考表（首行 `286455 57291`，无功能名行）。因此“`grep PBEsol dftd3.dat`”不是有效验证。**有效证据是运行输出中的 a1/s8/a2 与色散能**。

Phase 17 把 D3(BJ) 概括为“仅请求未核实”；Phase 18 修正为：**方法层已由实际运行验证；生产体系仍未验证**。

---

## 4. Smearing

| 体系 | 设置 | SCF | 结果 |
|---|---|---|---|
| 水二聚体 | SMEAR OFF | 11 步 | 收敛 |
| UPA Neutral c1 | SMEAR OFF | 21 步 | 收敛 |
| UPA N9⁺ c1 | SMEAR OFF | 20 步 | 收敛 |
| ZrO₂ | SMEAR OFF | 100 步 | **未收敛**（电荷振荡，非 smearing 问题） |

本阶段**没有**使用 Fermi-Dirac smearing，也没有分数占据或电子熵。因此不需要报告 -TS；也不存在“为了收敛而默认开 smearing”的问题。

ZrO₂ 的失败说明：含 Zr 体系需要更稳健的 SCF 策略（更小混合系数、更好的初猜、必要时分步收敛）。这必须在任何 complex/host 生产计算前单独验证。

---

## 5. CUTOFF / REL_CUTOFF / 盒子 / 基组

### 5.1 计划修正

Phase 17 的 `convergence_plan.csv` 把 **40 Å 标为 core**，而交互能协议要求 **45 Å 统一盒子**——自相矛盾。Phase 18 明确：

- **片段 E_int（未来）**：45 Å 为主，35/40 Å 仅敏感性；
- **孤立 UPA 分子（本阶段）**：30 Å 为主，35/40 Å 为盒子敏感性；
- 所有比较必须同一几何、同一电子态。

### 5.2 UPA Neutral c1 总能量敏感性

同一 MMFF94s 几何、同一 SCF；D3 色散能均为 −0.02735241217503 Ha：

| 变体 | E_total / Ha | Δ vs 250/80/30/TZV2P / kcal·mol⁻¹ |
|---|---:|---:|
| **250 Ry / REL 80 / 30 Å / TZV2P（基线）** | **−255.634644633647** | 0 |
| CUTOFF 200 Ry | −255.644414357070 | **−6.13** |
| CUTOFF 300 Ry | −255.632900051269 | **+1.09** |
| REL_CUTOFF 60 Ry | −255.634644658096 | −0.000015 |
| REL_CUTOFF 100 Ry | −255.634644633627 | +0.000000013 |
| 盒子 35 Å | −255.630366234869 | **+2.68** |
| 盒子 40 Å | −255.632006324817 | **+1.66** |
| TZVP | −255.620483716755 | **+8.89** |

**解释：**

- REL_CUTOFF 已收敛（<10⁻⁴ kcal/mol）；
- CUTOFF 未达 1 kcal/mol：250→300 差 1.09，200→250 差 6.13；350 Ry 未运行；
- 盒子未收敛且非单调（30→35 差 2.68；30→40 差 1.66；35 比 40 高 1.03）——30 Å 不足以支撑 1 kcal/mol 级总能量；
- TZVP 与 TZV2P 差 8.89 kcal/mol，不能混用。

因此 **250 Ry / 30 Å / TZV2P 不是 1 kcal/mol 级收敛设置**。这是总能量结论；E_int 可能因误差抵消更稳定，但未验证。

### 5.3 E_int 收敛判据

**未评估。** 判据是“相邻精度的 E_int 差值 ≤0.5 kcal/mol（最大 1.0）”。本阶段没有 complex/host/guest 运行，因此：

- 不能把 UPA 总能量差当作 E_int 差；
- 不能声称 250 Ry 已足够用于 E_int；
- 状态：`NOT_EVALUATED_FOR_E_INT`。

---

## 6. BSSE

CP2K 2026.2 原生支持 `&BSSE`（`FORCE_EVAL/BSSE`），要求每个元素额外定义 `X_ghost` KIND 并加 `GHOST`。本阶段：

- 已按官方文档建立水二聚体 counterpoise 输入 `method_validation/water_dimer_bsse.inp`；
- **关键发现：`&BSSE` 必须配合 `RUN_TYPE BSSE`。** 用 `RUN_TYPE ENERGY` 时 CP2K 只做普通单点，`&BSSE` 被静默跳过（该错误输出已归档到 `.tmp/runs/2026-12-08/phase18/failed_bom/`）；
- `RUN_TYPE BSSE` 实际执行 4 个配置的 SCF（`FRAGMENT CONF 01/11` 等），结果：

| 项 | 值 |
|---|---|
| CP-corrected total energy | −34.301587 Ha |
| 1-body contribution | −17.153820 Ha |
| 1-body contribution | −17.153743 Ha |
| 2-body contribution / BSSE-free interaction energy | **+0.005975 Ha ≈ +3.75 kcal/mol** |

- 该水二聚体几何是“两个水同向排列”（O–O 2.900 Å，非氢键构型），所以 +3.75 kcal/mol 的排斥**不是水的物理结合能**；此测试只证明 CP2K 的 ghost/`&BSSE` 机制可执行。
- **UPA–Zr6 的生产 BSSE 未做**：没有获批的 complex/host/guest，也不允许在 T1 未签字时运行。因此正式 E_int（若未来获得）必须明确写“未做 BSSE 修正”或补做。

如果方法层测试失败，本阶段将明确写“未做 BSSE 修正”，不会把未修正结果称为 BSSE-free。

---

## 7. Zr 体系 SCF 诊断

`method_validation/zro2_d3bj.inp`（Zr + 2 O，20 Å，250 Ry）：

| 项 | 结果 |
|---|---|
| Zr KIND 解析 | **成功** |
| SCF | 100 步未收敛，在两个能量间振荡 |
| 能量 | −78.5131 / −78.6271 Ha 交替 |
| 退出 | `SCF run NOT converged`（exit 1） |

**解释：** 基组/赝势可用；失败是 SCF 混合/电子结构问题。含 Zr 的 84/130 原子体系不能直接套用当前 `P_Mix 0.4` 默认设置。

---

## 8. 资源边界

| 体系 | 原子数 | 250 Ry 状态 |
|---|---:|---|
| 水二聚体 / 20 Å | 6 | 完成（74 s） |
| ZrO₂ / 20 Å | 3 | 运行完成但未收敛 |
| UPA / 30 Å | 46–47 | 完成（约 8 min/单点，OMP=4） |
| T1 host / 45 Å | 84 | **未运行**（T1 未审核；内存未验证） |
| Neutral complex / 45 Å | 130 | **未运行**（同上） |

Phase 16 的 84 原子 60 Ry / 32 Å 峰值 RSS 1.66 GB；250 Ry 的网格约 8.5 倍，45 Å 盒再增大体积，**估算**超出本机约 5 GB 可用物理内存。必须实测或使用 HPC，不能把估算写成结论。

---

## 9. 判定

| 项 | 判定 |
|---|---|
| CP2K 与数据文件 | `PASS` |
| PBEsol-D3(BJ) 方法层 | `PASS`（水二聚体） |
| SMEAR OFF（闭壳层） | `PASS`（水、UPA） |
| UPA 总能量敏感性 | **`NOT_CONVERGED`（1 kcal/mol 级）** |
| E_int 收敛 | `NOT_EVALUATED_FOR_E_INT` |
| BSSE（生产） | `NOT_DONE` |
| 含 Zr SCF | `NOT_CONVERGED`（ZrO₂ 诊断） |
| 总体 DFT 门控 | **`PARTIAL`** |

**不可以声称：** “PBEsol-D3(BJ) 已为 UPA–Zr6 生产验证”“250 Ry 已收敛”“E_int 已收敛”“BSSE 已完成”“smearing 问题已解决”。
