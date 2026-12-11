# Phase 25 DFT cutoff 受力比较报告

**日期：** 2026-12-11
**状态：** `WAIT_TARGET_HPC`（输入已配对审计；**没有 250/300 Ry 真实受力数据**）
**一句话：** 250 Ry reference 与 300 Ry candidate 已在同一几何、同一方法下配对登记；目标 build 上两侧都尚未运行。

---

## 1. 配对输入

| 作业 | 组 | 原子 | cutoff | 输入 SHA-256 | 状态 |
|---|---|---:|---:|---|---|
| `force250_reference` | `force_reference` | 46 | 250 Ry | `c82fb2fa0fdb7239dba37c3f1a836dda74e924104e8781b0ad161d5760c5bc00` | `WAIT_SMOKE_QC` |
| `force300` | `force_convergence` | 46 | 300 Ry | `cfedf069fca019cd7b414981f6c6530ae2e41f0f4146a4c270c46b3d53460204` | `WAIT_FORCE_QC` |

- 250 Ry 来源（只读）：`03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force250.inp`，SHA `61832f91…27209e0a`。
- 生成规则：只改 `PROJECT`（以及 candidate 的 MGRID `CUTOFF`）；坐标、元素顺序、basis、potential、PBEsol、D3(BJ)、REL_CUTOFF、SCF、box、Poisson、`FORCES ON` 全部不变。
- 独立 bundle 验证：
  - `geometry_identical = true`（坐标逐分量相等，≤1×10⁻⁹ Å）
  - `identical_except_cutoff = true`（规范化全文相等，仅 masked CUTOFF）
  - 46 原子、charge 0、multiplicity 1、`ENERGY_FORCE`、`FORCES ON` 均通过。

## 2. 冻结判据（Phase 22，未修改）

文件：`00_项目管理/Phase22_force_criteria.json`
SHA：`cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`

| 指标 | 判据 |
|---|---:|
| `rms_component_error_relative_nonzero` | ≤ 5% |
| `max_component_error_Ha_bohr` | ≤ 1×10⁻⁴ Ha/bohr |
| `force_component_correlation` | ≥ 0.999 |

Phase 25 的比较器在运行前重读该文件并校验 SHA；任何字节变化即 `INVALID`。

## 3. 比较器修复（D09/D10/D21）

`07_科研代码/scripts/phase25_force_compare.py`：

- reference 必须是 `force250_reference` 的真实 rerun；传入 Phase 20 历史文件直接 `INVALID`；
- 校验 rerun 的 cutoff=250、exit 0、`PROGRAM ENDED`、SCF 正向收敛、46 原子、完整力表；
- 校验 `reference_rerun.input.path == force_reference.input.path`；
- 两侧必须匹配同一个 `target_build_fingerprint.json`；hostname 不参与比较；
- 逐原子 CSV 由 rerun 重新计算，列内写入 `reference_input_sha256`，并与 JSON 的 `per_atom` 逐值交叉校验；
- QC 重新打开 input/output/resources/exit_code，重算三项指标，拒绝被篡改的 JSON 或 CSV；
- 300 FAIL → 350，350 FAIL → 400，400 FAIL → 方法重评；每次只改 cutoff。

## 4. 当前结果

| 项目 | 状态 | 证据 |
|---|---|---|
| 250 Ry 目标 build 重跑 | `NOT_RUN` | 无 run_dir、无 `.out`、无 `.resources` |
| 300 Ry 目标 build 运行 | `NOT_RUN` | 同上 |
| cutoff force QC | `NOT_RUN` | 无 `cutoff_force_comparison.json` |
| 逐原子 CSV | 不存在 | — |
| 300 Ry PASS/FAIL | 未知 | 不得推断 |

主登记表：`04_MOF_MCOF/Phase25_QM_master_run_summary.csv`（14 行，0 个结果）。

## 5. 单元测试覆盖（合成数据，不是科学结果）

`test_phase25_force_compare.py` 22 项，覆盖：

- 同一 build 的 250/300 配对 PASS；
- 历史 reference 拒绝；
- reference cutoff 错误；
- 几何/方法差异；
- binary/data fingerprint 差异；
- 缺 fingerprint；
- 输出缺失 → `NOT_RUN`；
- 指标 FAIL；
- CSV 使用 rerun；
- CSV/JSON 篡改；
- 力表缺失、exit 非 0；
- manifest cutoff 不一致；
- 300 FAIL → 350 晋级。

合成夹具全部以 `SYNTHETIC_TEST_ONLY` 标记，不进入主登记表。

## 6. 不能得出的结论

- 没有 250/300 真实力，任何“cutoff 已收敛”或“300 Ry 可用”都是无证据陈述。
- cutoff 力收敛不等于 basis-set 收敛。
- 不能把本地或历史 Phase 20 的 250 Ry 结果当作目标 build 的 reference。
