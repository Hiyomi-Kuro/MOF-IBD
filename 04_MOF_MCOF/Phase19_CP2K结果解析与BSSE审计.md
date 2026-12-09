# Phase 19｜CP2K 结果解析与 BSSE 审计

**日期：** 2026-12-09
**对象：** `07_科研代码/scripts/phase19_collect_cp2k.py`（新增）、`phase18_collect_cp2k.py`（保留不改）
**验证样本：** CP2K 2026.2 真实输出 `04_MOF_MCOF/Phase18_DFT/method_validation/water_dimer_bsse.out`
**状态：** 解析器已修复并通过 22 项自动化测试；**仍无生产体系 BSSE**

---

## 1. 结论

| 问题 | 结论 |
|---|---|
| Phase 18 采集器能否解析 BSSE？ | **不能**。`RUN_TYPE BSSE` 的输出里没有 `ENERGY| Total FORCE_EVAL` 行，Phase 18 采集器会把成功的 counterpoise 记成 `FAILED` 且 `energy_Ha = None` |
| 是否把 `[ABORT]` 一律当崩溃？ | **是**。Phase 18 用一条 `\[ABORT\]|MPI_Abort|SIGSEGV` 合并正则，无法区分输入错误、SCF 不收敛、MPI 中止与真实内存错误 |
| 新解析器是否区分十种状态？ | **是**，另加 `INCOMPLETE`（进程未写 exit code）与 `OPERATOR_STOP`（人工 SIGTERM） |
| BSSE 字段是否按真实格式提取？ | **是**，从 5 个 `BSSE CALCULATION FRAGMENT CONF/SUBCONF` 子作业的 `Total energy:` 反算，再与 6 位小数的 `BSSE RESULTS` 表交叉校验 |
| 是否会混淆未修正与 BSSE 校正？ | **不会**：`int_uncorrected_Ha` 与 `int_cp_corrected_Ha` 是两个独立字段，且做了一致性断言 |
| 水二聚体结果是否与 Phase 18 一致？ | **一致**，见 §5 |

---

## 2. Phase 18 采集器的三个具体缺陷

`07_科研代码/scripts/phase18_collect_cp2k.py`（保留原样，作为历史证据）：

| 位置 | 代码 | 问题 |
|---|---|---|
| L85–88 | `if re.search(r"\[ABORT\]\|application called MPI_Abort\|SIGSEGV\|segmentation fault", text)` | 四种完全不同的失败被合并成 `aborted=True` |
| L111–118 | `if rec["aborted"] ... status="FAILED"` | 输入解析错误、SCF 不收敛、真实崩溃全部变成 `FAILED` |
| L61–67 | 只找 `ENERGY\| Total FORCE_EVAL …` 与 `Total energy:` | BSSE 作业没有 `ENERGY\|` 行；`Total energy:` 会被 `CP-corrected Total energy:` 误匹配 |
| 全局 | 没有 BSSE 分支 | counterpoise 的 5 个子作业、1-body/2-body、校正符号全部丢失 |

**实证：** 用 Phase 18 采集器解析 `water_dimer_bsse.out`，`scf_converged=False`（因为它的正则要求 `SCF run converged in` 但取的是最后一个匹配——实际能取到），`energy_Ha` 会被赋成 `CP-corrected Total energy` 的截断值 −34.301587，**既不是 complex 总能量，也不是任何真实 E_int**。

---

## 3. CP2K 2026.2 的真实 BSSE 输出格式（逐行证据）

`water_dimer_bsse.inp`：`RUN_TYPE BSSE`，`&BSSE` 里两个 `&FRAGMENT`（原子 1–3 / 4–6），`&KIND *_ghost` + `GHOST`。

输出中出现 **5 个** SCF 作业，每个前面有一行标记：

```
 -  BSSE CALCULATION         FRAGMENT CONF: 10        FRAGMENT SUBCONF: 10     -   (L659)
 -  BSSE CALCULATION         FRAGMENT CONF: 01        FRAGMENT SUBCONF: 01     -   (L1360)
 -  BSSE CALCULATION         FRAGMENT CONF: 11        FRAGMENT SUBCONF: 10     -   (L2061)
 -  BSSE CALCULATION         FRAGMENT CONF: 11        FRAGMENT SUBCONF: 01     -   (L3097)
 -  BSSE CALCULATION         FRAGMENT CONF: 11        FRAGMENT SUBCONF: 11     -   (L4133)
```

掩码语义（由能量反推并经 5 行一致验证）：

- `SUBCONF` = **哪些片段是真实原子**（带电荷、带赝势）；
- `CONF` = **哪些片段的基组存在**（⊇ SUBCONF）；
- 全部 `1` 且 `SUBCONF` 只有一位为 1 = 该片段在完整基组下的 ghost 计算。

每个子作业各自收敛并打印自己的 `Total energy:`：

| 序 | CONF/SUBCONF | 含义 | 输出行 | 总能量 / Ha | SCF 步 |
|---:|---|---|---:|---:|---:|
| 1 | 10 / 10 | 片段 1，仅自身基组 | L1321 | −17.15382020085557 | 11 |
| 2 | 01 / 01 | 片段 2，仅自身基组 | L2022 | −17.15374265267129 | 11 |
| 3 | 11 / 10 | 片段 1，完整基组（片段 2 为 ghost） | L3052 | −17.15390538226641 | 11 |
| 4 | 11 / 01 | 片段 2，完整基组（片段 1 为 ghost） | L4088 | −17.15382791442559 | 11 |
| 5 | 11 / 11 | complex | L4834 | −34.30175783575952 | 11 |

结尾的汇总表只有 6 位小数（L4879–4887）：

```
 -                 CP-corrected Total energy:      -34.301587                  -
 -                       1-body contribution:      -17.153820                  -
 -                       1-body contribution:      -17.153743                  -
 -                       2-body contribution:        0.005975                  -
 -                 BSSE-free interaction energy:        0.005975               -
```

**关键格式事实：**

1. BSSE 作业**没有** `ENERGY| Total FORCE_EVAL ( QS ) energy` 行；
2. `Total energy:` 出现在每个子作业末尾，且汇总表的 `CP-corrected Total energy:` 也含 "Total energy:" 子串——**必须行首锚定**；
3. 表里的 "1-body contribution" 就是各片段自身基组能量，**不是** interaction energy；
4. "2-body contribution" 与 "BSSE-free interaction energy" 数值相同，都是 CP 校正后的相互作用能。

---

## 4. 解析器实现

`07_科研代码/scripts/phase19_collect_cp2k.py`：

### 4.1 状态分类（优先级从高到低）

| 优先级 | 判据 | 状态 |
|---:|---|---|
| 1 | `unknown subsection/keyword`、`input_parsing.F` | `INPUT_ERROR` |
| 2 | `SIGSEGV` / `segmentation fault` / `SIGBUS` / exit 139 | `SEGFAULT` |
| 3 | `application called MPI_Abort` / exit 134 | `MPI_ABORT` |
| 4 | `SCF run NOT converged`（含 CP2K 为此发出的 `[ABORT]`） | `SCF_NOT_CONVERGED` |
| 5 | 其它 `[ABORT]` | `CP2K_ABORT` |
| 6 | exit 130 / 143 | `OPERATOR_STOP` |
| 7 | 有 `.out` 但无 exit code | `INCOMPLETE` |
| 8 | `RUN_TYPE BSSE` 且 5 段全收敛且与打印表一致 | `OK_BSSE` |
| 9 | `VIBRATIONAL_ANALYSIS` 且完成标记 | `OK_VIBRATIONAL` |
| 10 | `GEOMETRY OPTIMIZATION COMPLETED` | `OK_GEO_OPT` |
| 11 | SCF 收敛 + 有能量 | `OK_ENERGY` |
| 12 | 无 `.out` | `NOT_RUN` |

**这条顺序就是修复的核心：** `[ABORT]` 排在最后，绝不再被当成 segmentation fault。

### 4.2 BSSE 反算公式（与 CP2K 表逐项对齐）

```
E_f1   = block(10,10)          E_f2   = block(01,01)
E_f1*  = block(11,10)          E_f2*  = block(11,01)
E_cx   = block(11,11)

BSSE_f = E_f*  − E_f                       (< 0：ghost 基组降低了片段能量)
BSSE_correction = −Σ BSSE_f                (> 0：校正后相互作用变弱)
E_int_uncorrected = E_cx − Σ E_f
E_int_CP          = E_cx − Σ E_f*
CP-corrected total = E_cx − Σ BSSE_f
2-body = CP-corrected total − Σ E_f  (应等于 E_int_CP)
```

一致性断言（`bsse["consistency"]`）：`cp_corrected_total_matches_printed`、`bsse_free_matches_recomputed_cp`、`two_body_matches_recomputed_cp`、`one_body_matches_fragment_energies`、`bie_is_not_fragment_energy`。

### 4.3 防止四类误判的硬约束

| 风险 | 实现 |
|---|---|
| BSSE 作业被当普通 ENERGY | `run_type` 必须为 `BSSE` 才进入 BSSE 分支；`OK_BSSE ≠ OK_ENERGY`（有测试） |
| 片段能量被当 E_int | `int_*` 由 complex 减片段算出，并有断言 \|E_int − 任一 E_frag\| > 1 Ha |
| 未修正能量被标成 BSSE-free | 两个字段独立存放，未做 BSSE 时 `bsse=None`，报告层无法"借用" |
| 失败的 BSSE 被标 OK | 任一子作业 `SCF run NOT converged` → `complete=False` → `SCF_NOT_CONVERGED` |

---

## 5. 验证结果（真实水二聚体）

| 量 | 本解析器 | CP2K 打印表 | 差 |
|---|---:|---:|---:|
| E_complex / Ha | −34.30175783575952 | — | — |
| E_f1 / E_f2 / Ha | −17.15382020085557 / −17.15374265267129 | −17.153820 / −17.153743 | < 2×10⁻⁶ |
| E_f1* / E_f2* / Ha | −17.15390538226641 / −17.15382791442559 | — | — |
| CP-corrected total / Ha | −34.30158739259438 | −34.301587 | **一致** |
| 1-body contributions / Ha | −17.1538202, −17.1537427 | −17.153820, −17.153743 | 一致 |
| 2-body contribution / Ha | 0.00597546093248269 | 0.005975 | 一致 |
| BSSE-free interaction / Ha | 0.00597546093248269 | 0.005975 | 一致 |
| **未修正 E_int / Ha (kcal/mol)** | **0.00580501776734 (3.643)** | 不打印 | — |
| **BSSE correction / Ha (kcal/mol)** | **0.00017044316514 (0.107)** | 不打印 | — |
| **CP 校正后 E_int / Ha (kcal/mol)** | **0.00597546093248 (3.750)** | 0.005975 | 一致 |

与 Phase 18 报告 §6.3 的「CP-corrected total −34.301587 Ha、BSSE-free interaction +0.005975 Ha（+3.75 kcal/mol）」**完全一致**；本阶段新增的是**未修正值 3.643 kcal/mol 与校正量 0.107 kcal/mol 的显式分离**。

**边界（必须重申）：** 这是 2.9 Å 平移堆叠的水二聚体几何，**不是**氢键构型，其 +3.75 kcal/mol 是**排斥**，**不能**引用为水的结合能。它只验证机制。

---

## 6. 失败分类的实证（本阶段真实产生）

`&FORCES` 不是 CP2K 2026.2 `DFT%PRINT` 的子节。用带该节的输入实跑，CP2K 立即报：

```
 * [ABORT]  unknown subsection FORCES of section PRINT   input/input_parsing.F:192
```

控制台同时出现 `application called MPI_Abort(MPI_COMM_WORLD, 1)`。**如果按 Phase 18 的逻辑，这会被写成"MPI 中止/崩溃"**；正确的分类是 `INPUT_ERROR`，证据是输入解析阶段失败，与内存、SCF、体系大小无关。

失败原样保留：

```
.tmp/runs/2026-12-09/phase19/forbidden_print_keyword/
  zro2_B_broyden_alpha_0.2.inp        SHA-256 150e30b6…971a  （重建后与 run.txt 记录一致）
  zro2_B_broyden_alpha_0.2.out
  zro2_B_broyden_alpha_0.2.exit_code  1
  zro2_B_broyden_alpha_0.2.run.txt
```

同类实证：Phase 18 的 `zro2_d3bj.out`（SCF 100 步不收敛）在旧逻辑下是 `FAILED`，新逻辑为 **`SCF_NOT_CONVERGED`**——它有 `[ABORT]`，但那不是内存错误。

---

## 7. 自动化测试

`07_科研代码/tests/test_phase19_collector.py`：**22 项全部通过**（`Ran 22 tests ... OK`）。

| 组 | 覆盖 |
|---|---|
| `TestBsseParsing`（11 项） | 5 子作业、掩码、complex 能量、片段能量、片段≠E_int、校正符号与量级 0.10695 kcal、打印表一致、BSSE≠ENERGY、未收敛子作业不能 OK |
| `TestStatusTaxonomy`（9 项） | 真实 ENERGY→OK_ENERGY；Phase 18 ZrO₂→SCF_NOT_CONVERGED；真实输入错误→INPUT_ERROR（不是 SEGFAULT）；只有真实信号才 SEGFAULT；通用 ABORT≠SEGFAULT；MPI_Abort≠CP2K_ABORT；SIGTERM→OPERATOR_STOP |
| `TestGeoOptAndFrequencyHonesty`（4 项） | MAX_ITER 不算完成；完成标记才算 OK_GEO_OPT；频率未完成不算 OK；无输出→NOT_RUN |

合成夹具全部放在 `.tmp/runs/2026-12-09/phase19/unit_fixtures/` 并标注 `SYNTHETIC_TEST_ONLY`（文件内注释），不会被误认为证据。

---

## 8. 未解决 / 不能声称

1. **生产 UPA–Zr₆ 的 BSSE 仍未做**：T1 未签字，P6 未执行。
2. 本解析器只针对 CP2K 2026.2 的 `RUN_TYPE BSSE` 格式；其它版本或 `&BSSE` + `FRAGMENT` 变体（多片段 >2、重叠片段）**未验证**。
3. 多片段（n > 2）掩码逻辑已按位实现，但**没有真实 n>2 输出**可验证——代码保留该分支，报告不声称已验证。
4. 本文件不产生任何相互作用能结论；§5 的数字只用于验证解析器。
