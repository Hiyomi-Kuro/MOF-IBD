# Phase 22 UPA Neutral QM 优化报告

**目标：** 首次获得可信的 Neutral UPA（46 原子，电荷 0，多重度 1）高精度几何。
**本阶段结果：** **未获得收敛几何。** 4 个 20 步优化器候选已按“只改优化器”原则生成并通过输入审计，但 300 Ry 46 原子作业在本机被资源闸门拒绝，HPC 作业包未提交。**没有任何 UPA QM 作业运行。**

---

## 1. 输入几何

| 项目 | 值 |
|---|---|
| 路径 | `03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz` |
| SHA-256 | `8d2865671f7e042e5491964c1a25c2e2e72f681ec1910942906b51841fb1c492` |
| 原子数 | 46 |
| 元素顺序 | 与 `Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2` 一致（已校验） |
| 几何状态 | **Phase 20 8 步 pre-optimisation，未收敛**（`GEO_OPT_NOT_CONVERGED`） |
| 净电荷 / 多重度 | 0 / 1 |

Phase 20 的最后一步四项指标全部超限（`phase21_collect_cp2k.py` 解析）：

| 指标 | 最后一步 | 阈值 | 结果 |
|---|---:|---:|---|
| MAX_DR | 0.040832 bohr | 3.0×10⁻³ | FAIL |
| RMS_DR | 0.010954 bohr | 1.5×10⁻³ | FAIL |
| MAX_FORCE | 8.40×10⁻³ Ha/bohr | 4.5×10⁻⁴ | FAIL |
| RMS_FORCE | 1.567×10⁻³ Ha/bohr | 3.0×10⁻⁴ | FAIL |

因此它只能作为 Phase 22 的**起始结构**，不是结果。

---

## 2. 优化器筛选输入（4 个）

目录：`03_UPA分子研究/Phase22_UPA_QM/optimizers/`

| 方案 | 优化器 | TRUST_RADIUS | MAX_ITER | 输入 SHA-256 前缀 |
|---|---|---|---:|---|
| A | BFGS | default | 20 | `de05ae0696103fe0…` |
| B | BFGS | 0.10 Å | 20 | `c96f6ecb7b4ca570…` |
| C | BFGS | 0.05 Å | 20 | `22dd7bbc40875076…` |
| D | LBFGS | default | 20 | `d19432e835ae7a0b…` |

所有方案的共同设置：

```
RUN_TYPE GEO_OPT
charge 0, multiplicity 1
PBEsol-D3(BJ), TZV2P-MOLOPT-GTH
CUTOFF 300 Ry, REL_CUTOFF 80 Ry
box 30 Å, PSOLVER ANALYTIC, SMEAR OFF
EPS_SCF 1e-6, MAX_SCF 100, OUTER_SCF 10
MAX_FORCE 0.00045, MAX_DR 0.003
RMS_FORCE 0.0003, RMS_DR 0.0015
```

`optimizer_screen_audit.json` 的 `identical_except_optimizer = true`，`non_optimizer_differences = []`：去掉注释、`PROJECT`、优化器名和 `TRUST_RADIUS` 后，四个输入逐字节相同。几何 SHA 全部为 `8d2865…c492`。

**CG 未进入第一批**：Phase 21 本机 CG 1245 s 仅完成 2 步（`OPERATOR_STOP`），不作为优先候选。FIRE/FIRE2 已被 CP2K 2026.2 拒绝，不纳入。

**200 步 production 候选未生成**。只有筛选完成并按 §4 选择方案后，`phase22_build_upa_inputs.py --continuation-from <A|B|C|D>` 才会生成续算输入；筛选输出缺失时它直接报错退出。

---

## 3. 本机资源闸门

`phase21_resource_gate.gate()`（Phase 22 复用）：

```
est_rss_mb        = 10100   (Phase 20 300 Ry 实测峰值)
historical_peak   = 10100
min_free_mb       = 1800
free_mb           = 6334    (WSL1 MemFree, 2026-12-10)
required_mb       = 11900
allowed           = false
reasons           = ["INSUFFICIENT_MEMORY (6334 MB free < 11900 MB needed)"]
```

本机**不运行** 46 原子 300 Ry 作业。未通过降低 cutoff、减少 SCF 或降低收敛标准来“凑”一次运行。

---

## 4. 筛选判据（不是只看总能量）

20 步后必须比较：

| 指标 | 观察 |
|---|---|
| Energy | 总能量变化与稳定性 |
| MAX_FORCE / RMS_FORCE | 是否持续下降 |
| MAX_DR / RMS_DR | 是否持续下降 |
| Trust radius | 是否过度增长 |
| Step size | 是否奇偶振荡 |
| SCF | 每一步是否收敛 |
| Geometry | 键长/键角/构象是否异常 |

**禁止**仅挑最低能量的某一步作为最终结构。若 20 步没有收敛，按梯度趋势、优化器稳定性、trust radius、SCF 稳定性和几何合理性选择续算方案，不得预设 TR0.05 或 LBFGS 必然更好。

Phase 21 的 9 原子验证只说明语法和行为，不构成 UPA 结论：

| 小体系 | 状态 | 最后 MAX_FORCE |
|---|---|---:|
| BFGS default | `GEO_OPT_NOT_CONVERGED`（3 步） | 2.156×10⁻³ |
| BFGS TR0.10 | `GEO_OPT_NOT_CONVERGED`（3 步） | 2.156×10⁻³ |
| LBFGS | `GEO_OPT_NOT_CONVERGED`（3 步） | 2.378×10⁻³ |
| CG | `OPERATOR_STOP`（2 步） | 5.063×10⁻³ |

---

## 5. 生产续算规则（生成器已实现，未运行）

`phase22_build_upa_inputs.py --continuation-from <label> --stage s1` 必须：

1. 找到该方案自己的 `<screen>-pos-1.xyz` **最后一帧**（不是别的优化器的帧）；
2. 找到该方案的 `-1.restart` 与 `-RESTART.wfn`；
3. 校验最后一帧的原子数、元素顺序与参考几何完全一致；
4. 使用新的 `PROJECT`（`phase22_upa_neutral_c1_prod_<label>_<stage>`）；
5. `SCF_GUESS RESTART`；
6. 输出 `continuation_plan.json`，记录：
   * screen 输入与 SHA；
   * 最后一帧路径与 SHA；
   * WFN 源路径、SHA、目标文件名；
   * restart 路径与 SHA；
   * 原子顺序、电荷、多重度、cutoff、基组检查；
7. **不复制二进制 WFN**；由操作员按 plan 把 WFN 复制成新项目名；
8. 不混用不同优化器的 Hessian。跨项目续算只用最后一帧 + WFN；Hessian 不跨优化器复用。

当前 `continuation("A","s1")` 会因缺少 `.out/-pos-1.xyz/-RESTART.wfn/-1.restart` 直接 `SystemExit`，状态保持 `WAIT_SCREEN`。

---

## 6. WFN 策略

Phase 21 已在小体系（水二聚体）验证：

* `&RESTART ON`（默认末次写出）可正常产生 WFN 并被下一次运行读取；
* `&EACH QS_SCF 1` 在 CP2K 2026.2 上触发 `write_mo_set_to_restart` 崩溃（`MPI_ABORT`，exit 134）。

Phase 22 的所有 UPA 输入使用 **end-of-run `&RESTART ON`**，不含 `QS_SCF` 每步写出。

**但 Phase 21 的 WFN 验证只在水二聚体上完成，没有在 UPA 上完成。** 因此第一次 UPA HPC 运行必须确认：

* WFN 是否写出；
* 文件非空；
* 文件 SHA；
* 下一次运行是否成功读取；
* SCF 是否确实从 RESTART 初猜；
* 原子顺序、基组、方法是否兼容。

在这些确认之前，`WFN_UPA_VERIFIED = false`。

---

## 7. 最终 GEO_OPT 收敛标准（必须同时满足）

| 指标 | 阈值 |
|---|---:|
| MAX_DR | ≤ 3.0×10⁻³ bohr |
| RMS_DR | ≤ 1.5×10⁻³ bohr |
| MAX_FORCE | ≤ 4.5×10⁻⁴ Ha/bohr |
| RMS_FORCE | ≤ 3.0×10⁻⁴ Ha/bohr |

另外：

* 存在 `GEOMETRY OPTIMIZATION COMPLETED`；
* 最后一步四项指标全部解析成功；
* CP2K 四个 convergence flag 全部 YES；
* exit code = 0；
* SCF 全部收敛；
* 无后续崩溃；
* 最终 XYZ 与最后轨迹帧一致。

没有频率/Hessian 时只能标 `GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`，不能称为已确认的局部极小值。

---

## 8. 结构化学检查清单（收敛后才可执行）

* 酰胺平面性；
* C5=O1、C5–N1、C5–N2；
* 稠合五元环、六元环；
* C16/C17 局部几何；
* N3/N6、N9；
* C–C、C–N、C–O 键长；
* 关键键角；
* 是否存在非物理环扭曲。

本阶段**没有**收敛几何，因此这些检查全部未执行。

---

## 9. 状态与不可得出的结论

| 项目 | 状态 |
|---|---|
| 4 个筛选输入 | `WAIT_FORCE_QC` |
| 筛选运行 | `NOT_RUN` |
| 生产续算 | `WAIT_SCREEN` |
| 收敛 Neutral 几何 | **不存在** |
| UPA WFN 续算验证 | **未验证** |
| 门控 B | `PARTIAL` |

不能声称：

* 300 Ry 是生产 cutoff（P2 未通过）；
* Phase 20 8 步结构是收敛结构；
* 优化器筛选已完成；
* UPA WFN 已验证；
* 任何 Phase 22 UPA 总能量或力是结果。

**Phase 22 的成功标准是首次获得可信的 Neutral UPA 高精度几何；本阶段尚未达到。**
