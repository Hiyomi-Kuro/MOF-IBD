# Phase 22 DFT cutoff 与逐原子受力收敛报告

**问题：** 300 Ry 是否达到可与 250 Ry 比较的**受力**精度？
**答案：** **尚未验证**。300 Ry 的 46 原子 `ENERGY_FORCE` 作业**没有运行**（本机资源闸门拒绝，HPC 未获授权）。因此本报告只冻结判据、验证 250 Ry 参考、完成输入审计，**不宣布 300 Ry 收敛或未收敛**。

---

## 1. 输入审计（250 Ry vs 300 Ry）

| 项目 | 250 Ry | 300 Ry |
|---|---|---|
| 输入 | `03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp` | `03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp` |
| 输入 SHA-256 | `61832f9148328e881f46ca302245deca8e6e7a318381b83861b1e47a27209e0a` | `f4eeb763ad5ed967ca89338b8589e5d68d496c4c8a0e3c4aef93724b1260a952` |
| 几何 | `Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-pos-1.xyz`（SHA `5c6216…d0f8`） | 同一几何 |
| 原子数 | 46 | 46 |
| 元素顺序 | 相同 | 相同 |
| 最大坐标差 | — | **0.0 Å** |
| `RUN_TYPE` | `ENERGY_FORCE` | `ENERGY_FORCE` |
| 泛函 | PBEsol + D3(BJ) | 相同 |
| 基组 | TZV2P-MOLOPT-GTH | 相同 |
| Poisson | ANALYTIC | 相同 |
| cutoff / REL_CUTOFF | 250 / 80 Ry | 300 / 80 Ry |
| box | 30 Å | 30 Å |
| SCF | EPS_SCF 1e-6, MAX_SCF 100, OUTER_SCF 10 | 相同 |
| SMEAR | OFF | OFF |

唯一允许的差别是 `CUTOFF`。250 Ry 的 `phase19_upa_neutral_c1_geo_opt-pos-1.xyz` 与 300 Ry 输入逐坐标差为 0.0 Å（`phase21_force_compare.audit_inputs` 的历史结果，Phase 22 复算一致）。

---

## 2. 判据在运行前冻结

文件：`00_项目管理/Phase22_force_criteria.json`
SHA-256：`cff6a3b0a1de4350…`
冻结时间：`2026-12-10T12:36:24Z`

| 判据 | 阈值 | 定义 |
|---|---|---|
| `rms_component_error_relative_nonzero` | ≤ **5%** | 仅对 `|F250| ≥ 1e-3 Ha/bohr` 的分量计算 `RMS(ΔF)/RMS(F250)` |
| `max_component_error_Ha_bohr` | ≤ **1×10⁻⁴ Ha/bohr** | 全部 3N 分量中的最大绝对误差 |
| `force_component_correlation` | ≥ **0.999** | 3N 分量的 Pearson r |

冻结规则：**看到 300 Ry 结果后不得修改**。`freeze_criteria()` 在文件已存在时直接报错退出。

### 2.1 判据适用性检查（基于真实 250 Ry 分布）

250 Ry 参考（46 原子，138 个分量）：

| 统计量 | 值 |
|---|---:|
| 最大绝对分量 | 0.016627 Ha/bohr |
| RMS 分量 | 0.005022 Ha/bohr |
| `|F| < 1e-3` 的分量 | **41 / 138（29.7%）** |
| `|F| < 1e-2` 的分量 | **129 / 138（93.5%）** |

结论：**绝大多数分量接近零**，纯相对误差会被小分母放大。因此判据明确规定：

* 近零分量（`|F| < 1e-3`）只用**绝对误差**判定；
* 相对误差只在非零子集上汇总；
* 同时报告逐原子矢量差、最大/RMS 分量误差、相关系数，避免单一指标误导。

这一适用性检查在 300 Ry 运行前完成并写入冻结文件。

---

## 3. 250 Ry 参考运行的真实记录（只读）

| 项目 | 值 |
|---|---|
| 输出 SHA-256 | `ab932fc87954dd5d7d32a699453b8ed6289e1b51ff3b902c86c1f09ec6201548` |
| exit code | 0 |
| SCF | `*** SCF run converged in 21 steps ***` |
| 力表 | 46 个原子，索引 1–46 连续 |
| 总能量 | −255.642176178069661 Ha |
| 墙钟 | 506 s |
| 峰值 RSS | 8701 MB（`ps_sampling`） |
| 运行记录输入 SHA | `61832f91…09e0a`（与输入一致） |

Phase 22 的 `check_case()` 对该历史运行给出 **valid = True**，`failures = []`。

---

## 4. 300 Ry 的实际状态

```
03_UPA分子研究/Phase22_UPA_QM/forces/force250_300_comparison.json
status = NOT_RUN
reason = "300 Ry output absent ..."
geometry_identical = true
case250_failures = []
case300_failures = ["OUTPUT_MISSING"]
```

* 300 Ry 输出文件不存在；
* 本机 MemFree ≈6.3 GB，300 Ry 历史峰值 10.1 GB + 1.8 GB 安全余量 = **11.9 GB**，资源闸门拒绝；
* HPC bundle 中 `force_convergence` 状态为 `READY`，但**未提交**（无 allocation、无用户授权）；
* **没有**逐原子 250/300 Ry 力对照表；`force250_300_per_atom.csv` 不存在。

---

## 5. 严格完整性判定（Phase 22 修复）

Phase 21 的 `phase21_force_compare.py` 只要解析到至少一个原子就写 `"complete": bool(atoms)`。Phase 22 的 `phase22_force_compare.py` 要求：

1. 力表原子数 = 输入原子数；
2. 索引严格为 `1..N`，无重复、无缺失、无乱序；
3. 每个分量有限（NaN/Inf 直接失败）；
4. 两个输入元素顺序一致；
5. 两个输入坐标逐分量差 ≤ 1e-9 Å；
6. 两个输出都有 `PROGRAM ENDED`，无 `[ABORT]`/`SEGFAULT`/`MPI_ABORT`；
7. SCF 收敛；
8. exit code = 0；
9. `RUN_TYPE = ENERGY_FORCE`（输入与输出都检查）；
10. 输入 SHA 与 `.resources` 的 `input_sha256` 一致；
11. 两个输入的方法参数（cutoff、REL_CUTOFF、基组、XC、Poisson、box、电荷、多重度）一致；
12. 输出 SHA 计算并记录；运行记录缺失时记 warning，不伪造。

失败测试覆盖：缺原子、重复索引、非连续索引、非有限值、元素顺序不同、几何 SHA 不同、SCF 失败、非零 exit code、错误 `RUN_TYPE`、输入 SHA 缺失/不符，全部必须判为 `INVALID`。

---

## 6. 如果 300 Ry 不通过（下一阶段流程，尚未执行）

1. 不宣布 300 Ry 为生产 cutoff；
2. 用**完全相同几何**生成 350 Ry 候选；
3. 仍不通过再研究 400 Ry；
4. 每次只改 cutoff，保持基组、泛函、D3、box、Poisson、SCF 不变；
5. 用同一冻结判据评估，不得看到结果后改阈值。

**本阶段只验证 cutoff 收敛，不等于基组收敛。** 即使 300 Ry 通过，也不能声称完整 DFT 收敛。

---

## 7. 不可得出的结论

* 不能因为 250 Ry 能量与 300 Ry 能量在 Phase 20 相差 1.718 kcal/mol 就推断受力也收敛（Phase 20 已证明这是两件不同的事）；
* 不能把 300 Ry 输入存在当成 300 Ry 已运行；
* 不能把 `NOT_RUN` 写成 `PASS`；
* 不能用另一套几何代替 Phase 20 force250 几何；
* 不能把本报告的判据用于未经审计的其它体系。
