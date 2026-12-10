# Phase 21｜UPA QM 优化器稳定性与几何优化报告

**日期：** 2026-12-09
**对象：** UPA Neutral c1（46 原子）的 BFGS 能量振荡、优化器候选、WFN/checkpoint 与最终收敛标准
**结论：** **没有**获得收敛的 UPA DFT 几何；B 门控仍 **`PARTIAL`**。Phase 20 的 250 Ry 8 步预优化是 `GEO_OPT_NOT_CONVERGED`，不能延长原 BFGS 作业；Phase 21 完成稳定性诊断、优化器候选输入与小体系验证，但 300 Ry UPA 作业被本机资源闸门拒绝，已转入 HPC 包。

---

## 1. Phase 20 优化历史审计

证据：`03_UPA分子研究/Phase21_UPA_QM/preopt_audit_phase21.json`

### 1.1 文件完整性

| 文件 | 值 |
|---|---|
| 输出 | `Phase20_UPA_QM/preopt/upa_neutral_c1_preopt250.out`，260 278 B，SHA-256 `a26a3a36…` |
| 轨迹 | `phase20_upa_neutral_c1_preopt250-pos-1.xyz`，24 312 B，SHA-256 `4ef809fc…` |
| 轨迹帧数 | **8**（step 1–8，每帧 46 原子） |
| `FINAL-1_8.xyz` | 3 238 B，SHA-256 `8d286567…`；与轨迹最后一帧逐坐标差 **0.0 Å** |
| restart | `phase20_upa_neutral_c1_preopt250-1.restart`，8 755 B，SHA-256 `110ce3d4…`；`STEP_START_VAL=8`，46 原子，坐标与最后一帧一致 |
| Hessian | `phase20_upa_neutral_c1_preopt250-BFGS.Hessian`，153 456 B，SHA-256 `4df0fcce…`；非空，Fortran unformatted 二进制 |
| WFN | **不存在**（目录中无 `*.wfn`；输入 `&PRINT &RESTART OFF`） |
| 可用性 | `usable_for_geometry_restart=true`（几何/Hessian）；`usable_for_electronic_restart=false`（无 WFN） |

**关键：** 最后一次 SCF 能量不能反推未保存的几何；Phase 20 的最后一帧是可信坐标，但没有 WFN，不能称为“完整电子结构续算”。

### 1.2 八步能量与四项指标

| step | E / Ha | MAX_DR | RMS_DR | MAX_FORCE | RMS_FORCE | trust radius / Å | ΔE 下降? |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | −255.6421761781 | — | — | — | — | — | — |
| 1 | −255.6411521513 | 0.1456283490 | 0.0286575844 | 0.0228363249 | 0.0050106197 | 0.4724315332 | NO |
| 2 | −255.6452669818 | 0.0797618377 | 0.0158524547 | 0.0197859967 | 0.0029591254 | 0.4724315332 | YES |
| 3 | −255.6427916170 | 0.1025835069 | 0.0207166297 | 0.0228154704 | 0.0043388735 | 0.4724315332 | NO |
| 4 | −255.6463769083 | 0.0692231887 | 0.0129519136 | 0.0126234041 | 0.0021172772 | 0.4724315332 | YES |
| 5 | −255.6435480416 | 0.1159557314 | 0.0202568008 | 0.0253997865 | 0.0038083539 | 0.4724315332 | NO |
| 6 | −255.6468374111 | 0.0736175061 | 0.0129665929 | 0.0164130868 | 0.0021825200 | 0.4724315332 | YES |
| 7 | −255.6442505276 | 0.1730453001 | 0.0228812879 | 0.0181412420 | 0.0030764674 | 0.4724315332 | NO |
| 8 | −255.6460657889 | 0.0408319003 | 0.0109544091 | 0.0084017381 | 0.0015668328 | 0.4724315332 | NO |

**振荡指标：**

- 9 个能量点（step 0–8），4 次能量上升；
- 最大相邻变化 **2.582 kcal/mol**；
- 最好 step 6；step 8 比 step 6 高 **0.484 kcal/mol**；
- 偶数步平均比奇数步低 **0.002409 Ha ≈ 1.512 kcal/mol**。

**诊断：** 方向大体正确（MAX_FORCE 0.0228→0.0084，RMS_FORCE 0.00501→0.00157），但 trust radius 0.472 Å 与 0.04–0.17 Å 的步长过大，造成奇偶振荡。**不能**直接延长原 BFGS 作业。

---

## 2. 优化器候选（单因素）

输入目录：`03_UPA分子研究/Phase21_UPA_QM/optimizers/`

| 输入 | 优化器 | 改变的单因素 | MAX_ITER | cutoff |
|---|---|---|---:|---:|
| `upa_bfgs_default.inp` | BFGS | 历史对照 | 20 | 300 Ry |
| `upa_bfgs_tr010.inp` | BFGS | `TRUST_RADIUS 0.10 Å` | 20 | 300 Ry |
| `upa_bfgs_tr005.inp` | BFGS | `TRUST_RADIUS 0.05 Å` | 20 | 300 Ry |
| `upa_lbfgs.inp` | LBFGS | 优化器 | 20 | 300 Ry |
| `upa_cg.inp` | CG | 优化器 | 20 | 300 Ry |
| `upa_bfgs_tr010_production.inp` | BFGS | `TRUST_RADIUS 0.10 Å` | 200 | 300 Ry |

> `FIRE` 与 `FIRE2` 在本机 CP2K 2026.2 二进制上均被拒绝（`invalid value for enumeration`），因此没有 UPA FIRE 输入；失败记录保留在 `optimizer_validation/fire_rejected_evidence/`。

所有候选：

- 起点：`phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz`（Phase 20 最后一帧）；
- 电荷/多重度：0 / 1；
- 泛函/基组：PBEsol-D3(BJ) / TZV2P-MOLOPT-GTH；
- box：30 Å；`PSOLVER ANALYTIC`；`SMEAR OFF`；
- `MAX_FORCE 4.5×10⁻⁴`、`MAX_DR 3.0×10⁻³`、`RMS_FORCE 3.0×10⁻⁴`、`RMS_DR 1.5×10⁻³`；
- 每次只改变优化器或一个 `TRUST_RADIUS`，不同时改变 cutoff/基组/box/SCF。

**这些 UPA 输入全部 `NOT_RUN`。** 没有把候选输入写成已执行。

---

## 3. 小体系优化器验证（9 原子乙酰胺）

目的：在花 46 原子成本之前，验证 CP2K 2026.2 是否接受每个优化器、`&BFGS TRUST_RADIUS`、WFN 打印与重启语法，并观察 2–3 步的能量/梯度趋势。**这不是 UPA 结果，也不是收敛结构。**

输入目录：`03_UPA分子研究/Phase21_UPA_QM/optimizer_validation/`

| 输入 | 优化器 | 状态 | 完成步 | 能量变化 / kcal·mol⁻¹ | MAX_FORCE 首→末 / Ha·bohr⁻¹ | 备注 |
|---|---|---|---:|---:|---:|---|
| `acetamide_bfgs_default.inp` | BFGS | `GEO_OPT_NOT_CONVERGED` | 3 | −0.458 | 2.611×10⁻³ → 2.156×10⁻³ | 能量单调下降；3 步未收敛 |
| `acetamide_bfgs_tr010.inp` | BFGS TRUST_RADIUS 0.10 | `GEO_OPT_NOT_CONVERGED` | 3 | −0.458 | 2.611×10⁻³ → 2.156×10⁻³ | 与 default **完全相同**：0.10 Å 的 cap 在 3 步内未触发 |
| `acetamide_lbfgs.inp` | LBFGS | `GEO_OPT_NOT_CONVERGED` | 3 | −0.111 | 5.211×10⁻³ → 2.378×10⁻³ | 能量单调下降；梯度下降 |
| `acetamide_cg.inp` | CG | `OPERATOR_STOP` | 2 | −0.215 | 5.063×10⁻³ → 5.063×10⁻³ | 线搜索过慢（1245 s 仅 2 步），人工停止；保留 `.out`/exit 143 |
| `acetamide_fire2.inp` | FIRE2 | `INPUT_ERROR` | 0 | — | — | `invalid value for enumeration: FIRE2`；保留为证据 |
| `acetamide_fire.inp` | FIRE | `INPUT_ERROR` | 0 | — | — | `invalid value for enumeration: FIRE`；保留为证据 |

### 3.2 FIRE/FIRE2 的二进制差异

- CP2K 2026.2 手册列出 `BFGS|LBFGS|CG|FIRE|FIRE2`；
- 本机二进制对 `OPTIMIZER FIRE` 和 `OPTIMIZER FIRE2` 都直接报
  `invalid value for enumeration`；
- 因此 Phase 21 实际可用的优化器只有 **BFGS、LBFGS、CG**；
- 不把 FIRE/FIRE2 写成已运行或已比较；
- 失败输入/输出保留在 `optimizer_validation/fire_rejected_evidence/`。

**结论：** 小体系验证只证明了 BFGS/LBFGS/CG 的语法与短期行为；BFGS 与 BFGS TR0.10 在前 3 步完全相同（cap 未触发），LBFGS 单调下降，CG 线搜索成本过高被人工停止。**没有**在小体系上选出“最佳优化器”，更不能外推到 UPA。

**解释边界：**

- 小体系的行为不能直接外推到 46 原子 UPA；
- 3 步不是收敛；所有小体系状态都只能是 `GEO_OPT_NOT_CONVERGED` 或 `OK_GEO_OPT`（若 3 步内四项全过）；
- 本阶段只用它排除语法错误和明显不稳定的优化器。

---

## 4. WFN 与 checkpoint

### 4.1 Phase 20 的状态

- 无 WFN；
- restart 只有几何/优化器状态，不含波函数；
- Hessian 非空，但“文件存在”不等于“与新输入兼容”；
- 因此 Phase 20 的 restart **不能**描述为完整电子结构续算。

### 4.2 Phase 21 的 WFN 写/读验证

输入目录：`03_UPA分子研究/Phase21_UPA_QM/restart_validation/`

- `run1_energy/water_dimer_wfn_energy.inp`：`ENERGY`，`&SCF &PRINT &RESTART ON &EACH QS_SCF 1`；
- `run2_geoopt/water_dimer_wfn_geoopt.inp`：`GEO_OPT`，`SCF_GUESS RESTART`，`MAX_ITER 2`；
- 运行前把 run1 的 `phase21_wfn_restart-RESTART.wfn` 复制为 run2 的 `phase21_wfn_geoopt-RESTART.wfn`；
- run2 使用 `ALLOW_WFN_RESTART=1`，允许读取已有 WFN，但仍拒绝覆盖 `.out`/轨迹/restart。

**CP2K 2026.2 缺陷：** 若把 WFN 打印写成 `&RESTART ON &EACH QS_SCF 1`，本机二进制在
`write_mo_set_to_restart` 中 SIGABRT；改为 `&RESTART ON`（无 `&EACH`）、`QS_SCF 0` 或
`QS_SCF 20` 都正常退出并生成 WFN。正式输入使用无 `&EACH` 的稳定写法。

| 项 | run1 `ENERGY`（写 WFN） | run2 `GEO_OPT`（读 WFN） |
|---|---|---|
| 状态 | `OK_ENERGY`（exit 0） | `GEO_OPT_NOT_CONVERGED`（MAX_ITER 2，exit 0） |
| `SCF_GUESS` | `ATOMIC` | `RESTART` |
| 首个 SCF 收敛步数 | **11** | **1** |
| WFN 文件 | `phase21_wfn_restart-RESTART.wfn`，5 636 B | `phase21_wfn_geoopt-RESTART.wfn`，5 636 B（含 `.bak-1`） |
| WFN SHA-256 | `057e7a1bdb7d5bd574b2475acff43af40079678c36a4d455ae9792b43865a998` | 同源复制 |
| 峰值 RSS | 2 678 MB | 2 679 MB |
| 墙钟 | 100 s | 174 s |

**结论：** CP2K 2026.2 的 WFN 写/读在本机小体系上**实际可用**：`SCF_GUESS RESTART` 把首个 SCF 从 11 步降到 1 步。但这是水二聚体，不是 UPA；UPA 仍需在 HPC 上验证。

### 4.3 正式 UPA 续算要求

若未来在 HPC 上续算，必须：

- 每个优化步骤保存几何（`-pos-1.xyz`）；
- 保存可复用 WFN（`-RESTART.wfn`，`&PRINT &RESTART ON`）；
- 保存 restart 与 Hessian；
- 每次续算建立新 `PROJECT`；
- 记录输入 SHA、restart 来源 SHA、WFN 来源 SHA；
- 验证实际续算坐标与 WFN 与声明一致；
- 不得把缺失 WFN 的 restart 描述为完整电子结构续算。

---

## 5. 资源闸门与 UPA 试运行

### 5.1 为什么没有做 46 原子 3 步试运行

| 任务 | 历史峰值 | 需要（含 1 800 MB 安全余量） | 当前 MemFree | 判定 |
|---|---:|---:|---:|---|
| UPA 250 Ry | 8 701 MB | 10 501 MB | ≈8 590 MB | **拒绝** |
| UPA 300 Ry | 10 109 MB | 11 909 MB | ≈8 590 MB | **拒绝** |

Phase 20 的 250 Ry 单点已经 8.70 GB；当前机器只有约 8.59 GB MemFree。即使 250 Ry 3 步试运行也不满足 1.5–2 GB 安全余量。**没有启动** UPA 试运行，也没有用 swap 硬撑。

### 5.2 已做的替代工作

- 解析 Phase 20 8 步历史，量化振荡；
- 生成 6 个 300 Ry 优化器候选 + 1 个生产候选；
- 小体系验证语法/行为；
- WFN 写/读验证；
- 生成 HPC 作业包（`00_项目管理/Phase21_HPC_submission_bundle/`）。

---

## 6. 最终收敛标准（未达到）

正式 UPA 结构必须同时达到：

- `MAX_DR ≤ 3.0×10⁻³ bohr`；
- `RMS_DR ≤ 1.5×10⁻³ bohr`；
- `MAX_FORCE ≤ 4.5×10⁻⁴ Ha/bohr`；
- `RMS_FORCE ≤ 3.0×10⁻⁴ Ha/bohr`；
- 有 `GEOMETRY OPTIMIZATION COMPLETED`；
- 最后几何步四项齐全且 CP2K flag 全 YES；
- 无后续 SCF 失败/崩溃。

同时必须检查：

- 键长、键角；
- 酰胺平面性；
- 稠合芳环平面性；
- N9/N17 局部几何；
- 环构象；
- 结构异常；
- 最后几个几何步的 SCF 稳定性。

**当前状态：** 没有 UPA 结构满足以上任何一条“完整四项”标准。Phase 20 的 step 8 四项全部超限；250 Ry 只是预优化，300 Ry 未运行。

---

## 7. 结论

| 问题 | 回答 |
|---|---|
| 是否解决 BFGS 能量振荡？ | **诊断清楚，未解决**：trust radius 过大 + 步长过大；候选输入已准备，未在 UPA 上执行 |
| 是否比较了 LBFGS/CG/更保守 BFGS？ | 仅在小体系验证语法/行为；UPA 上未执行 |
| 是否有可复用 WFN/checkpoint？ | Phase 20 **没有** WFN；Phase 21 在小体系验证了 WFN 写/读；UPA 尚无 |
| 是否达到 300 Ry 最终几何优化标准？ | **否**；300 Ry UPA 未运行 |
| 最后执行到哪一步？ | Phase 20 250 Ry 8 步 `MAX_ITER`；Phase 21 诊断 + 小体系验证 + HPC 包 |
| B 门控 | **`PARTIAL`** |

---

## 8. 复现

```powershell
$env:PYTHONPATH="$PWD\07_科研代码\environments\python-3.12.10-site-packages;$PWD\07_科研代码\src;$PWD\07_科研代码\scripts"
py -3.12 07_科研代码/scripts/phase21_optimizer_diagnose.py
py -3.12 -m unittest 07_科研代码.tests.test_phase21_collector -v
```

---

## 9. 边界

- 本报告不声称 Phase 20 的 8 步预优化是收敛结构。
- 本报告不声称 250 Ry 是生产精度。
- 本报告不把“力在下降”写成“力已收敛”。
- 本报告不把乙酰胺小体系结果写成 UPA 结果。
- 本报告不把 HPC 包写成已提交或已获得结果。
- 本报告不声称存在任何 UPA–Zr₆ E_int。
