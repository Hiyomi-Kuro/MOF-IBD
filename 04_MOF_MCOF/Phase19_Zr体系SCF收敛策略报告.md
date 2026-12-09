# Phase 19｜Zr 体系 SCF 收敛策略报告

**日期：** 2026-12-09
**模型：** 冻结的 Phase 18 ZrO₂ 三原子测试（Zr + 2 O，Zr–O = 1.80 Å）
**输入目录：** `04_MOF_MCOF/Phase19_DFT/zro2_scf/`
**CP2K：** 2026.2（rev `7bdc449`），WSL1 `phase13-ubuntu`，`OMP_NUM_THREADS=4`
**结论状态：** `CONVERGED_WITH_REDUCED_MIXING_ALPHA`（**仅三原子诊断模型**，不是 84/130 原子体系的收敛证明）

---

## 1. 结论

| 问题 | 结论 |
|---|---|
| 默认 SCF 能否收敛？ | **不能**。100 步后收敛判据卡在 0.9767，总能量在两个态之间等幅振荡 0.11399 Ha（71.5 kcal/mol） |
| 存在可重复收敛的设置吗？ | **有**。`BROYDEN_MIXING` + `ALPHA 0.2` 在 **54 步**收敛；`ALPHA 0.1` 在 **67 步**收敛，两者终态能量相差 **1.27×10⁻⁵ Ha（0.008 kcal/mol）** |
| 是否使用了 `IGNORE_CONVERGENCE_FAILURE`？ | **没有**。全部运行 `EPS_SCF 1e-6`，失败就是失败 |
| 是否使用 smearing 掩盖？ | **没有**。所有主变体 `SMEAR OFF`；smear 仅作为诊断变体 |
| 能否据此放行 T1 host/complex？ | **不能**。三原子收敛不代表 84/130 原子带 6 个 Zr 的簇必然收敛，见 §6 |

---

## 2. 模型与共同设置

| 项 | 值 |
|---|---|
| 坐标 | Zr (10,10,10)、O (11.8,10,10)、O (8.2,10,10) Å（与 Phase 18 `zro2_d3bj.inp` 完全一致） |
| 盒子 | 20 Å，`PERIODIC NONE`，`PSOLVER ANALYTIC` |
| 泛函/色散 | PBEsol + DFTD3(BJ)，`REFERENCE_FUNCTIONAL PBEsol` |
| 基组/赝势 | Zr `TZV2P-MOLOPT-SR-GTH` / `GTH-PBE-q12`；O `TZV2P-MOLOPT-GTH` / `GTH-PBE-q6` |
| 电荷/多重度 | 0 / 1（闭壳层） |
| 网格 | CUTOFF 250 Ry，REL_CUTOFF 80 Ry，NGRIDS 4 |
| SCF | `SCF_GUESS ATOMIC`，`EPS_SCF 1e-6`，`MAX_SCF 100`，`OUTER_SCF EPS_SCF 1e-6 MAX_SCF 10` |
| 变体 | **只改 SCF 求解器**，其余全部相同 |

---

## 3. 结果

| 变体 | 混合/求解器 | 步数 | 收敛 | E_total / Ha | E_disp / Ha | Zr Mulliken | 退出码 |
|---|---|---:|---|---:|---:|---:|---:|
| `A_default_broyden` | CP2K 默认（Broyden，ALPHA 0.4） | 100 | **否** | 振荡 | — | — | 1 |
| `B_broyden_alpha_0.2` | Broyden，ALPHA 0.2 | **54** | **是** | **−78.891520435529** | −0.00062772280813 | +1.059875 | 0 |
| `C_broyden_alpha_0.1` | Broyden，ALPHA 0.1 | **67** | **是** | **−78.891533090871** | −0.00062772280813 | +1.059878 | 0 |

B 与 C 的终态能量差：**1.27×10⁻⁵ Ha = 0.0080 kcal/mol**。两者 Mulliken 电荷一致到 3×10⁻⁶ e。这说明 ALPHA 0.2 与 0.1 收敛到**同一个电子态**，不是两个不同的解。

### 3.1 默认设置的振荡细节（A）

最后 20 步严格两态交替：

```
E(odd step)  = -78.6270851476 Ha
E(even step) = -78.5130988954 Ha
ΔE           =  0.1139862522 Ha = 71.54 kcal/mol
Convergence  =  0.97670380  （100 步内完全没有下降）
```

收敛判据在**步 11 之后就固定在 0.9767**，此后不再改善——这不是"收敛慢"，而是电荷密度在两个解之间周期跳动，Broyden 历史被污染。

### 3.2 为什么降低 ALPHA 有效

- Broyden 的默认 `ALPHA` 为 0.4；对 Zr（12 价电子、4d/5s 弥散）这种容易被极化的小体系，一次混合步长过大 → 密度在两个局部极小之间来回过冲。
- 把步长降到 0.2，第一次 SCF 迭代的收敛量从 1.99 降到 0.219，之后单调下降：`0.219 → 8.1e-5（中位）→ 2.6e-7`。
- ALPHA 0.1 也收敛，但**更慢**（67 步），说明 0.2 已接近该体系的最佳值，继续降低只增加步数。

---

## 4. 能量与电子结构的可核查性

| 量 | 值 |
|---|---|
| B 的 `ENERGY\| Total FORCE_EVAL` | −78.891520435529316 Ha |
| B 的 DFTD3(BJ) 色散能 | −0.00062772280813 Ha |
| Mulliken：Zr | 10.940125（净 +1.059875） |
| Mulliken：O（各） | 6.529938 / 6.529937（净 −0.529938） |
| Mulliken 总电荷 | 0.000000（体系为中性） |
| 收敛的 SCF 步 | B 54 步；C 67 步 |

Zr 的 Mulliken 净电荷 +1.06 与 Zr(IV) 的形式电荷 +4 差很远，这是**正常的**：Mulliken 布居把大量电子密度算给 Zr 的 4d/5s 壳层，叠加 GTH 赝势把 12 个芯电子移出显式处理。**不得**用 +1.06 论证 Zr 的氧化态，也不得用手算的 Zr–O 距离反推电荷。

---

## 5. 资源实测

| 变体 | 墙钟 | 峰值 RSS | 备注 |
|---|---:|---:|---|
| B（54 步） | **492 s**（8.2 min） | **4191 MB** | 约 9.1 s/SCF 步 |
| A（100 步，不收敛） | ≈ 14 min | — | 包装脚本被并发编辑打断，未写 `.resources`；见 §8 |
| 并行 UPA 作业时的 C | 明显变慢（单步 15–20 s） | 3.6–3.8 GB | 内存竞争，见 §8 |

**重要：** 三原子体系的峰值 RSS 已达 **4.2 GB**，其中大部分是 CP2K/libtorch 的运行基线。这意味着 46 原子 UPA 的 5.6 GB、84 原子片段的更高占用，主要不是"体系变大"造成的，而是**固定开销**。在 6 GB 可用物理内存的机器上，**任何两个 CP2K 作业并行都会进入 swap**（实测：两作业并行时 `free` 只剩 744 MB、swap 用掉 3.4 GB，两边都降到 15–20 s/步）。

---

## 6. 这些结果能外推到哪里（关键边界）

| 能说 | 不能说 |
|---|---|
| 该 CP2K 构建能读 Zr 基组/赝势并完成 SCF | 84/130 原子 T1 片段一定收敛 |
| `ALPHA 0.2` 在这一个三原子模型上可重复收敛 | `ALPHA 0.2` 是生产级最优参数 |
| 默认 0.4 在这个模型上失败且原因明确（过冲） | 所有含 Zr 体系的失败都是同一个原因 |
| 收敛解对 ALPHA 不敏感（0.2 与 0.1 同解） | 该能量有任何化学意义（它只是一个测试三原子体） |

**84/130 原子体系的新风险：**

1. 体系变大 → 更多近简并态，混合过冲可能更严重；
2. 6 个 Zr 的 d 态可能形成窄带，SMAR OFF 下的占据可能不稳定；
3. 45 Å 盒子的泊松求解成本远高于 20 Å（见 Phase 19 UPA 方法报告）；
4. 内存：单个 130 原子作业预计 ≥ 8–10 GB，本机（16 GB 物理、6 GB 可用）**不足以安全运行**，需要 swap 或更高内存的机器。

---

## 7. 建议的含 Zr 生产设置（待 84/130 原子验证）

```
&SCF
  SCF_GUESS ATOMIC
  EPS_SCF 1.0E-6
  MAX_SCF 100
  &MIXING
    METHOD BROYDEN_MIXING
    ALPHA 0.2
  &END MIXING
  &OUTER_SCF
    EPS_SCF 1.0E-6
    MAX_SCF 10
  &END OUTER_SCF
  &PRINT
    &RESTART OFF
    &END RESTART
  &END PRINT
&END SCF
```

- 该设置**只**在 ZrO₂ 三原子上验证过；用于 84/130 原子前必须重跑收敛测试；
- 若 84/130 原子仍不收敛，下一步顺序为：① ALPHA 0.1；② Pulay 混合；③ 从收敛的片段密度热启动；④ 若仍失败，转 OT（需要体系有明确 gap）或提高资源；
- **禁止**用 `IGNORE_CONVERGENCE_FAILURE` 产出正式结果；
- 任何"只有放宽 EPS_SCF 才收敛"的结果必须标 `DIAGNOSTIC_ONLY`。

---

## 8. 失败与异常记录（全部保留）

| 事件 | 证据 | 处理 |
|---|---|---|
| 默认 SCF 100 步不收敛 | `zro2_A_default_broyden.out`（末尾 `SCF run NOT converged` + `[ABORT]`） | 归类为 `SCF_NOT_CONVERGED`，不是段错误；保留原样 |
| `&PRINT &FORCES` 语法错误 | `.tmp/runs/2026-12-09/phase19/forbidden_print_keyword/` | 归类为 `INPUT_ERROR`；输入已按 SHA 精确重建 |
| A 的运行包装被并发编辑打断 | A 无 `.exit_code` / `.resources` | 属操作失误（在脚本执行期间修改了脚本）；A 的 `.out` 完整，结论不受影响；**后续运行不再修改执行中的脚本** |
| 两个作业并行导致 swap | 见 §5 | 改为严格串行 |

---

## 9. 未完成项

1. `ALPHA 0.05`、`PULAY_MIXING`、`OT`、`SMEAR ON` 四个变体**没有完成**（D 被 OOM 杀死，E/F/G 未执行），见 §10。
2. **84/130 原子 T1 片段的 SCF 收敛测试未做**——T1 未签字，且内存不足。
3. 没有对 ZrO₂ 做几何优化或频率（它是诊断模型，不是研究对象）。
4. **内存实测更新：** 后期 46 原子 UPA 单点在 300 Ry 下峰值 RSS 达 **10.1 GB**（不是早期的 5.6 GB），说明"UPA 5.6 GB"是乐观值；84/130 原子片段预计需要 12 GB 以上，**本机无法安全运行**。

---

## 10. 扩展变体（同一模型）

| 变体 | 状态 | 结果 |
|---|---|---|
| `D_broyden_alpha_0.05` | **`INCOMPLETE`（OOM 杀死）** | 跑到 SCF 步 17 时被内存压力杀死（当时同时有 5.6 GB 的 UPA 作业在跑，可用内存 0.7 GB），无 exit code；`.out` 保留在 `zro2_scf/`，**不得**当作收敛证据 |
| `E_pulay_alpha_0.2` | **`NOT_RUN`** | 因内存/时间预算未执行 |
| `F_ot_diis` | **`NOT_RUN`** | 同上 |
| `G_broyden_alpha_0.05_nsmear` | **`NOT_RUN`** | 同上 |

**解析规则：** 任何变体的结论以 `04_MOF_MCOF/Phase19_DFT/zro2_scf_run_summary.csv` 的 `status` 列为准（`OK_ENERGY` 才算收敛；`SCF_NOT_CONVERGED` / `INCOMPLETE` 一律不算）。该 CSV 由 `phase19_collect_cp2k.py` 生成，不是手工填写。

**因此本报告的核心结论只建立在 A / B / C 三个变体上：**

- A（默认 0.4）**不收敛**；
- B（0.2）**54 步收敛**；
- C（0.1）**67 步收敛**，与 B 同解（差 0.008 kcal/mol）。

"Broyden vs Pulay"与"OT vs 对角化"两组比较**没有**完成，不能声称已经比较过。

