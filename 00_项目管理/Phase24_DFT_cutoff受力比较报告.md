# Phase 24 DFT cutoff 受力比较报告

**日期：** 2026-12-11
**状态：** `NOT_RUN`（**没有 300 Ry 逐原子受力数据**）
**判据：** Phase 22 冻结文件 `00_项目管理/Phase22_force_criteria.json`
**判据 SHA-256：** `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`（未修改）

---

## 1. 当前事实

| 项目 | 值 | 证据 |
|---|---|---|
| 参考输入 | `03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp` | 存在 |
| 参考输出 | `…/upa_neutral_c1_force250.out` | SHA-256 `ab932fc87954dd5d7d32a699453b8ed6289e1b51ff3b902c86c1f09ec6201548` |
| 候选输入 | `00_项目管理/Phase24_HPC_submission_bundle/inputs/force_convergence/upa_neutral_c1_force300.inp` | SHA-256 `c75e77b0d48276aebf573ff5ae73051af53c148230d69b3160c6a83e56711b4a` |
| 候选输出 | **不存在** | — |
| 比较结果 | `03_UPA分子研究/Phase24_UPA_QM/forces/force_cutoff_comparison.json` → `status=NOT_RUN` | `reference_cutoff_Ry=250`、`candidate_cutoff_Ry=300` |
| 逐原子 CSV | **未生成** | 只有真实对比才写 |

`reason`：`candidate output absent; the input is a prepared job, not a precision check`。

**本阶段没有生成任何 300 Ry 力值，也不存在 250/300 逐原子对照表。**

---

## 2. 判据（冻结，不允许看到数据后修改）

| 判据 | 阈值 | 适用 |
|---|---:|---|
| 非近零分量 RMS 相对误差 | ≤ 5% | 分量 |
| 最大单分量绝对误差 | ≤ 1×10⁻⁴ Ha/bohr | 分量 |
| 力分量相关系数 | ≥ 0.999 | 分量 |

阈值来自 Phase 22 冻结文件；`phase24_force_compare` 只读取并校验 SHA，绝不写入。

---

## 3. Phase 24 的比较协议（比 Phase 23 更严）

`phase24_force_compare.compare()`：

1. **判据审计**：`criteria_sha256` 必须等于冻结值，阈值必须逐项相等；
2. **方法同构**：把两份输入规范化（去注释、忽略 `PROJECT`、只把 `&MGRID` 内的 `CUTOFF` 换成占位符），要求**全文相等**——任何其它关键字变化都会破坏相等；
3. **几何同构**：46 原子、元素顺序一致、逐坐标差 ≤ 1e-9 Å；
4. **cutoff 规则**：参考必须 250、候选 ∈ {300,350,400}、候选 > 参考、两边各只有一个 `CUTOFF`、两边都有 `&FORCE_EVAL/&PRINT/&FORCES ON`；
5. **两侧运行合法性**：完整力表（表头、1..N 无缺无重、`|f|` 与矢量一致、有限值）、`ENERGY_FORCE`、`PROGRAM ENDED`、SCF 收敛、exit 0、input/output SHA 与资源记录一致；
6. **环境同构（新增）**：两边的 `cp2k_version`、`source_revision`、`binary_sha256`、四个数据 SHA 必须完整且逐项相等；
7. **历史缺口（新增）**：如果参考就是 Phase 20 的 250 Ry 文件，必须提供 `--reference-rerun`（目标 build 上的 250 Ry 重跑）；
8. 通过后才计算三项指标并写出逐原子 CSV。

任何一步失败：环境不完整 `INVALID`、环境不一致 `INVALID`、方法差异 `INVALID`、几何差异 `INVALID`、判据不满足 `FAIL`。

### 3.1 为什么必须要求 250 Ry 重跑

Phase 20 的 `.resources` 只有 `input_sha256`，**没有** binary/data 指纹。Phase 24 不伪造这份历史指纹，因此：

* 想把「250→300 的力差」归因于 cutoff，必须在**同一 build** 上重跑 250 Ry；
* 重跑结果以 `--reference-rerun` 传入；此时参考侧按候选级资源完整性校验；
* 在此之前，任何 250/300 差异都只能写「cutoff + 未知环境差异」，不能写「cutoff 收敛」。

---

## 4. QC 复核（`validate_cutoff_qc`）

即使调用了比较器，QC 仍会：

* 重新读取 reference/candidate 的输入、输出、资源与 exit code；
* 用同一段代码**重算**逐原子比较与三项指标；
* 与存储的指标逐项比较（`1e-12` / `1e-10` 容差），不一致即 `COMPARISON_FIELD_TAMPERED`；
* 要求 `candidate_cutoff_Ry` 等于 manifest 中的 cutoff；
* 要求 `candidate` 的 input SHA 等于 manifest 中该 force 行的 SHA；
* 要求候选资源带 scheduler job id。

QC wrapper 只是「指针 + SHA」：`comparison` 文件必须存在、SHA 必须匹配，内部结论由重算决定。

---

## 5. 决策树（未被触发）

| 结果 | 下一步 |
|---|---|
| 300 Ry PASS | 300 Ry 作为当前候选生产 cutoff |
| 300 Ry FAIL | 追加 350 Ry（`--add-force-candidate 350 --prior-comparison <FAIL json>`） |
| 350 Ry FAIL | 追加 400 Ry |
| 400 Ry FAIL | 重新评估 DFT 方法（cutoff 之外的误差源） |

约束：

* 每次只运行一个候选；
* 每次只改变 cutoff；
* cutoff 受力收敛 ≠ 基组收敛；
* 未运行前不得写 PASS/FAIL，只能写 `NOT_RUN`。

---

## 6. 资源事实

| 项目 | 值 |
|---|---|
| 46 原子 300 Ry 峰值估计 | 11.9 GB（Phase 22/23 记录） |
| 本机 Windows 空闲 | 5.8 GB |
| WSL 可用 | 2.63 GB |
| 结论 | **本机不能运行**；需要目标 HPC 与授权 |

因此本阶段的 300 Ry 状态保持 `NOT_RUN`，不生成逐原子 CSV，不修改判据。

---

## 7. 不能得出的结论

* 300 Ry 是否收敛：**未知**；
* 250 Ry 是否足够：**不能**由本阶段证明；
* 250/300 差异的成因：在 250 Ry 重跑之前**不能**归因于 cutoff；
* 基组收敛：完全未验证（本阶段未做基组外推）。
