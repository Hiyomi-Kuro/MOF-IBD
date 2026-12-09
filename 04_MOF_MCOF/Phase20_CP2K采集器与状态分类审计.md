# Phase 20｜CP2K 采集器与状态分类审计

**日期：** 2026-12-09
**对象：** `07_科研代码/scripts/phase20_collect_cp2k.py`（取代 Phase 19 的 `phase19_collect_cp2k.py` 作为 Phase 20 采集器；Phase 19 文件保留原字节）
**测试：** `07_科研代码/tests/test_phase20_collector.py`（31 项）

---

## 1. 结论

| 项 | 结果 |
|---|---|
| 未完成 `GEO_OPT` 被标 `OK_ENERGY` | **已修复**。Phase 19 Neutral c1 真实输出现在判为 `INCOMPLETE` |
| 真实 CP2K 2026.2 步数解析 | **可用**。`OPT| Step number` + `OPTIMIZATION STEP:`，不再依赖不存在的 `Information: Optimization step` |
| 最后完成的几何步能量 | **正确提取**：−255.6394388496 Ha（不是最后一个 SCF 的 −255.6422310901 Ha） |
| `MAX_ITER` | 独立状态 `GEO_OPT_NOT_CONVERGED`，不再并入 `CP2K_ABORT` |
| 频率未完成 | 独立状态 `VIBRATIONAL_INCOMPLETE`，不再误报 `SCF_NOT_CONVERGED` |
| BSSE | 沿用 Phase 19 解析器，水二聚体 3.643 / +0.107 / 3.750 kcal/mol 回归不变 |
| 旧状态兼容 | Phase 19 的 12 个状态全部保留 |

---

## 2. 状态机

```
NOT_RUN              没有 .out
INPUT_ERROR          CP2K 拒绝输入（unknown keyword/subsection 等）
SEGFAULT             SIGSEGV / segmentation fault / exit 139
MPI_ABORT            application called MPI_Abort / exit 134
OPERATOR_STOP        exit 130/143 且没有完成标记（人工 SIGINT/SIGTERM）
SCF_NOT_CONVERGED    SCF run NOT converged
CP2K_ABORT           其它非零退出且无完成标记
INCOMPLETE           .out 存在但没有 exit code，且没有完成标记

OK_ENERGY            ENERGY / ENERGY_FORCE 的 SCF 收敛且有能量
OK_GEO_OPT           出现 GEOMETRY OPTIMIZATION COMPLETED
GEO_OPT_NOT_CONVERGED 出现 MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED
OK_VIBRATIONAL       频率表非空 + ZPE/完成摘要 + SCF 收敛
VIBRATIONAL_INCOMPLETE 频率分析未完成（SCF 可能收敛）
OK_BSSE              BSSE 全部子作业收敛且与打印表一致
```

### 2.1 强制不变量

**任何 `RUN_TYPE GEO_OPT` 只要没有 `GEOMETRY OPTIMIZATION COMPLETED`，就不可能返回 `OK_ENERGY`。**

实现方式不是“再加一个 if”，而是把 `GEO_OPT` 分支提前并**终止**：

```python
if run_type == "GEO_OPT":
    if rec["geo_opt_completed"]: return "OK_GEO_OPT"
    if rec["scf_not_converged"]: return "SCF_NOT_CONVERGED"
    if rec["geo_opt_hit_max_iter"]: return "GEO_OPT_NOT_CONVERGED"
    if exit_code is None: return "INCOMPLETE"
    if exit_code != 0: return "CP2K_ABORT"
    return "INCOMPLETE"          # exit 0 但没有完成标记
```

`OK_ENERGY` 只可能出现在 `GEO_OPT` 分支之外。

### 2.2 崩溃签名前置

`classify()` 在判断任何“成功”之前，先检查输入错误、段错误与 `MPI_Abort`。因此即使一个 `.out` 里已经有一块收敛的 SCF，只要后续出现 `SIGSEGV`，它也不会被标成 `OK_*`。

Phase 19 的采集器只在 `collect()` 包装层做这一步，直接调用 `classify()` 时不会触发；Phase 20 把它下移到 `classify()`，并由测试 `test_segfault` / `test_mpi_abort` 守住。

---

## 3. 真实 CP2K 2026.2 输出解析

### 3.1 实际文本结构

来自 `03_UPA分子研究/Phase19_UPA_QM/geo_opt/upa_neutral_c1_geo_opt.out`：

```
 OPT| Step number                                                              0
 OPT| Optimization method                                                   BFGS
 OPT| Total energy [hartree]                                     -255.6329000513
 OPT| Used time [s]                                                      763.667
 OPT| **************************************************************************
 OPT| Estimated peak process memory [MiB]                                   9687

 --------------------------
 OPTIMIZATION STEP:      1
 --------------------------
 ...
 OPT| Step number                                                              1
 OPT| Total energy [hartree]                                     -255.6394388496
 OPT| Maximum gradient                                              0.0177484882
 OPT| Convergence limit for maximum gradient                        0.0004500000
 OPT| RMS gradient                                                  0.0045006452
 OPT| Convergence limit for RMS gradient                            0.0003000000
```

### 3.2 解析规则

| 字段 | 规则 | 该文件的实测值 |
|---|---|---|
| 完成的几何步 | `OPT| Step number N` 的 N（取最大） | **1**（有 step 0 与 step 1） |
| 已开始的几何步 | `OPTIMIZATION STEP: N` 的 N（取最大） | **2**（第 2 步启动，未完成） |
| 初始能量 | 最小 `Step number` 块的 `OPT| Total energy` | **−255.6329000513 Ha** |
| 最后完成步能量 | 最大 `Step number` 块的 `OPT| Total energy` | **−255.6394388496 Ha** |
| 最后 SCF 能量 | 每个 `SCF run converged in N steps` 后的 `Total energy:` | **−255.6422310901 Ha**（未完成步） |
| 最大/ RMS 梯度 | 最后一个 OPT 块的 `Maximum/RMS gradient` | **0.0177484882 / 0.0045006452 Ha/bohr** |
| 收敛限 | `Convergence limit for maximum/RMS gradient` | **[0.00045, 0.0003]** |
| 是否收敛 | 完成标记 **且** max gradient ≤ 限值 | **False** |
| CP2K 内存估计 | `OPT| Estimated peak process memory [MiB]` | **9 687 MiB** |

**为什么不能用 `ENERGY|` 行做“最后 SCF 能量”：** 该文件在第三个 SCF 收敛后就被中断，`ENERGY| Total FORCE_EVAL` 从未打印。若只看 `ENERGY|`，会错误地得到 −255.6394 Ha。Phase 20 改为从 `SCF run converged` 后的 `Total energy:` 读取，并把它**只**放进 `geo_opt_last_scf_energy_Ha`。

**为什么不能把最后 SCF 能量当几何步能量：** 最后一个 SCF（−255.6422310901 Ha）对应的几何步没有完成更新；把它报告为“优化后的能量”会高估 1.75 kcal/mol。

---

## 4. 频率分析

46 原子体系尚未有任何真实 Hessian 运行，因此频率解析器**无法**用本机真实输出验证。Phase 20 采用保守策略：

- 必须有 `Frequency (cm^-1)` 表，且至少有 1 行“序号 + 小数”模式；
- 必须有 `Sum of electronic and zero-point energies` 或 `VIBRATIONAL ANALYSIS ... completed/done`；
- SCF 必须收敛。

三者缺一 → `VIBRATIONAL_INCOMPLETE`。SCF 本身失败 → `SCF_NOT_CONVERGED`。

**边界：** 该解析器的“完成”判定是防御性的，不是对 CP2K 2026.2 频率输出的完整验证。Phase 20 没有执行任何频率计算，因此没有 `OK_VIBRATIONAL` 的真实样本。这一点必须在后续阶段用真实 Hessian 输出补验。

---

## 5. 失败情形覆盖

| 情形 | 触发特征 | 结果 |
|---|---|---|
| Phase 19 Neutral c1 真实中断 | 无 exit code、无完成标记 | `INCOMPLETE` |
| 人工停止 | exit 143 / 130 | `OPERATOR_STOP` |
| 达到 MAX_ITER | `MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED` | `GEO_OPT_NOT_CONVERGED` |
| GEO_OPT 内 SCF 不收敛 | `SCF run NOT converged` | `SCF_NOT_CONVERGED` |
| GEO_OPT 正常完成 | `GEOMETRY OPTIMIZATION COMPLETED` | `OK_GEO_OPT` |
| 频率未完成 | 无频率表 | `VIBRATIONAL_INCOMPLETE` |
| 频率完成 | 频率表 + ZPE 摘要 | `OK_VIBRATIONAL` |
| BSSE 成功 | 5 个子作业 + 一致性检查 | `OK_BSSE` |
| BSSE 部分失败 | 子作业缺失/不收敛 | `INCOMPLETE` 或 `SCF_NOT_CONVERGED` |
| 真实段错误 | `SIGSEGV` / exit 139 | `SEGFAULT` |
| 输入错误 | `unknown subsection/keyword` | `INPUT_ERROR` |
| MPI_Abort | `application called MPI_Abort` / exit 134 | `MPI_ABORT` |

全部由 `test_phase20_collector.py` 覆盖（31 项）。

---

## 6. BSSE 回归

Phase 19 的六类数据在 Phase 20 中保持严格分离：

| 量 | 水二聚体实测 |
|---|---:|
| fragment 能量（各自基组） | 见 `bsse.fragment_energies_Ha` |
| ghost fragment 能量 | 见 `bsse.fragment_ghost_energies_Ha` |
| complex 能量 | 见 `bsse.complex_energy_Ha` |
| 未修正 E_int | **+3.643 kcal/mol** |
| BSSE correction | **+0.107 kcal/mol** |
| CP 校正 E_int | **+3.750 kcal/mol** |

`OK_BSSE` 要求全部子作业收敛 **且** 打印表与反算值一致（容差 2×10⁻⁶ Ha）。

**边界：** 水二聚体只验证解析机制，**不是** UPA 或 UPA–Zr₆ 的结合能证据。

---

## 7. 资源字段读取

采集器从 `<base>.resources` / `<base>.run.txt` 读取 Phase 20 运行器字段，并做两件事：

1. 缺失 → `RSS_UNAVAILABLE`；
2. 历史文件里的 `peak_rss_mb=0` → 重标为 `RSS_UNAVAILABLE`，`peak_rss_source` 注明 `ZERO_IS_NOT_A_MEASUREMENT`。

因此主登记表中不会出现“0 MB”这种不可能值。

---

## 8. 测试

```
python -m unittest 07_科研代码.tests.test_phase20_collector
Ran 31 tests ... OK
```

分组：

| 组 | 数量 | 内容 |
|---|---:|---|
| `TestRealPhase19GeoOpt` | 9 | 真实输出：非 `OK_ENERGY`、`INCOMPLETE`、步数、能量、受力、内存估计 |
| `TestGeoOptStatuses` | 6 | 完成 / MAX_ITER / 人工停止 / 无 exit code / SCF 失败 / 全部未完成均不得为 `OK_ENERGY` |
| `TestVibrationalStatuses` | 3 | 未完成 / 完成 / SCF 失败 |
| `TestFailureModes` | 4 | SEGFAULT / INPUT_ERROR / MPI_ABORT / OK_ENERGY |
| `TestBsseRegression` | 3 | OK_BSSE、六类数值、部分失败不得 OK |
| `TestResourceRecording` | 3 | 0 → 不可用、缺失 → 不可用、真实值保留 |
| `TestStatusTaxonomy` | 2 | 12 个旧状态 + 2 个新状态 |
| 合计 | **31** | |

---

## 9. 未解决问题

1. 频率解析未用真实 46 原子 Hessian 验证（成本原因）。
2. `GEO_OPT_NOT_CONVERGED` 的“MAX_ITER”语义只在合成输出上测试；Phase 19 的真实输出没有触发该标记，因此该分支尚无真实样本。
3. BSSE 仍只在水二聚体上验证；没有 UPA–Zr₆ 的 BSSE（T1 门控）。
