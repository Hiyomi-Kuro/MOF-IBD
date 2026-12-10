# Phase 21｜CP2K 完整几何优化收敛审计

**日期：** 2026-12-09
**对象：** CP2K 2026.2 `GEO_OPT` 四项收敛标准、Phase 20 250 Ry 预优化历史、Phase 21 采集器
**代码：** `07_科研代码/scripts/phase21_collect_cp2k.py`
**测试：** `07_科研代码/tests/test_phase21_collector.py`
**真实输出：** `03_UPA分子研究/Phase20_UPA_QM/preopt/upa_neutral_c1_preopt250.out`
（SHA-256 `a26a3a36a12cdd61bb9cc6c3350a121527eaac0ee92a9ec08bc1a589a02cd07a`）

---

## 1. 问题

Phase 20 的采集器只解析：

- `OPT| Maximum gradient`
- `OPT| RMS gradient`

只要打印了 `GEOMETRY OPTIMIZATION COMPLETED`，且最大力低于其 limit，就判为 `OK_GEO_OPT`。它没有解析：

- `OPT| Maximum step size`
- `OPT| RMS step size`

因此一个只有力达标、但位移仍远未达标的几何优化会被误判为收敛。Phase 20 的 8 步预优化本身是 `MAX_ITER` 停止，所以没有触发这个假 PASS；但分类器在原则上允许它。

---

## 2. 四项标准（CP2K 2026.2 输入与输出一致）

| 指标 | 输入阈值 | 输出标签 |
|---|---:|---|
| `MAX_DR` | **3.0×10⁻³ bohr** | `OPT| Maximum step size` |
| `RMS_DR` | **1.5×10⁻³ bohr** | `OPT| RMS step size` |
| `MAX_FORCE` | **4.5×10⁻⁴ Ha/bohr** | `OPT| Maximum gradient` |
| `RMS_FORCE` | **3.0×10⁻⁴ Ha/bohr** | `OPT| RMS gradient` |

每个指标同时有：

- `OPT| Convergence limit for ...`（本次运行实际使用的 limit）
- `OPT| ... is converged YES/NO`（CP2K 自己的判定）

Phase 21 采集器同时使用“数值 ≤ 打印 limit”和“CP2K flag = YES”两条独立证据；两者必须一致。

---

## 3. 状态分类

| 状态 | 条件 |
|---|---|
| `OK_GEO_OPT` | 有完成标记；最后几何步四项指标齐全；四项都 ≤ 各自 limit；四项 CP2K flag 都是 YES；没有后续 SCF 失败/崩溃 |
| `GEO_OPT_COMPLETION_UNVERIFIED` | 有完成标记，但最后几何步缺少至少一项指标，无法独立复核 |
| `GEO_OPT_OUTPUT_INCONSISTENT` | 有完成标记且四项数值齐全，但至少一项超限或 CP2K flag 为 NO |
| `GEO_OPT_NOT_CONVERGED` | `MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED` |
| `SCF_NOT_CONVERGED` | 优化过程中 SCF 失败 |
| `OPERATOR_STOP` | exit 130/143 且无完成标记 |
| `INCOMPLETE` | 输出/退出状态不完整 |
| `CP2K_ABORT` | 非零退出且无完成标记 |
| `INPUT_ERROR` / `SEGFAULT` / `MPI_ABORT` | 保留 Phase 19/20 的失败分类 |

**关键不变量：** `GEO_OPT` 永远不会落到 `OK_ENERGY`。只有 `RUN_TYPE` 不是 `GEO_OPT` 的 ENERGY/ENERGY_FORCE 才可能 `OK_ENERGY`。

---

## 4. 真实 Phase 20 250 Ry 回归

### 4.1 状态

| 项 | 值 |
|---|---|
| `RUN_TYPE` | `GEO_OPT` |
| 完成标记 | **无** |
| `MAX_ITER` 标记 | **有** |
| 完成几何步 | 8 |
| 启动步 | 8 |
| SCF 块 | 9 |
| Phase 21 判定 | **`GEO_OPT_NOT_CONVERGED`** |
| Phase 20 判定 | `GEO_OPT_NOT_CONVERGED`（这一步原本正确） |

### 4.2 最后一个完成步（step 8）的四项指标

| 指标 | 值 | limit | 是否通过 |
|---|---:|---:|---|
| `MAX_DR` | 4.08319003×10⁻² | 3.0×10⁻³ | **否**（13.6×） |
| `RMS_DR` | 1.09544091×10⁻² | 1.5×10⁻³ | **否**（7.3×） |
| `MAX_FORCE` | 8.4017381×10⁻³ | 4.5×10⁻⁴ | **否**（18.7×） |
| `RMS_FORCE` | 1.5668328×10⁻³ | 3.0×10⁻⁴ | **否**（5.2×） |

### 4.3 八步历史（能量与四项指标）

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

**观察：**

- 奇数步能量上升、偶数步能量下降，8 步中有 4 次能量上升；最大相邻变化 2.58 kcal/mol。
- 最好步是 step 6（−255.6468374111 Ha），step 8 比它高 **0.484 kcal/mol**。
- `Trust radius` 从默认 0.25 Å 长到 **0.472 Å**，步长 0.041–0.173 Å，远大于 `MAX_DR 0.003 bohr`（≈0.0016 Å）。
- 四项指标都在下降（力从 0.0228 降到 0.0084，RMS 力从 0.00501 降到 0.00157），说明方向大体正确，但步长/trust radius 过大，导致奇偶振荡。

**结论：** 这不是“收敛后的能量波动”，而是 **未收敛的 BFGS 大步长振荡**。不能用最后一次 SCF 能量或最低能量单点替代收敛几何。

---

## 5. 测试覆盖

`test_phase21_collector.py` 覆盖：

- 真实 Phase 20 8 步输出：四项指标、limit、步数、SCF 块、`MAX_ITER` 状态；
- 四项全通过 → `OK_GEO_OPT`；
- 只有 `MAX_FORCE` 通过、其余失败 → `GEO_OPT_OUTPUT_INCONSISTENT`；
- `RMS_FORCE` 失败；`MAX_DR` 失败；`RMS_DR` 失败；
- 缺任一指标 + 完成标记 → `GEO_OPT_COMPLETION_UNVERIFIED`；
- 完成标记缺失 → 绝不 `OK_GEO_OPT` / `OK_ENERGY`；
- `MAX_ITER`、SIGTERM、SCF 不收敛、SEGFAULT；
- 旧 Phase 19/20 状态仍存在。

所有合成文本都标记 `SYNTHETIC_TEST_ONLY`；真实回归只使用 Phase 20 的真实 `.out`。

---

## 6. 交付与复现

```powershell
$env:PYTHONPATH="$PWD\07_科研代码\environments\python-3.12.10-site-packages;$PWD\07_科研代码\src;$PWD\07_科研代码\scripts"
py -3.12 -m unittest 07_科研代码.tests.test_phase21_collector -v
py -3.12 07_科研代码/scripts/phase21_collect_cp2k.py --dirs 03_UPA分子研究/Phase20_UPA_QM/preopt --json .tmp/phase21_recheck.json
```

---

## 7. 边界

- 本报告不声称 Phase 20 的 8 步预优化是收敛结构。
- 本报告不声称 250 Ry 是生产精度。
- 本报告不把“力在下降”写成“力已收敛”。
- 本报告不修改 Phase 20 的 `.out`、`.csv` 或报告。
