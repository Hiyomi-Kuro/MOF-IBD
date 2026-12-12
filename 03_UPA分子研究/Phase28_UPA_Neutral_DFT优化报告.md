# Phase 28 Neutral UPA DFT 优化报告

- 阶段：Phase 28（2026-12-12）
- 对象：Neutral UPA，46 atoms，charge 0，multiplicity 1
- 执行状态：**全部 `NOT_RUN`**
- 结论：本阶段**没有**产生任何 UPA QM 能量、受力、轨迹、WFN 或收敛几何

本报告按任务书要求逐字段记录；没有实际运行的字段统一写 `NOT_RUN`，不留空。

## 1. 计算方法（继承 Phase 26 冻结方法）

| 项目 | 值 | 状态 |
|---|---|---|
| 泛函 | PBEsol | 继承，未修改 |
| 色散校正 | D3(BJ) | 继承，未修改 |
| 基组 | TZV2P-MOLOPT-GTH | 继承，未修改 |
| 赝势 | GTH-PBEsol | 继承，未修改 |
| 盒子 | 30 Å | 继承，未修改 |
| 泊松求解器 | ANALYTIC | 继承，未修改 |
| SMEAR | OFF | 继承，未修改 |
| REL_CUTOFF | 80 Ry | 继承，未修改 |
| MGRID CUTOFF | 250 Ry（reference）/ 300 Ry（candidate） | 待真实 QC；**均未运行** |
| 电荷 / 多重度 | 0 / 1 | 输入已核对 |
| 受力输出 | `&FORCE_EVAL/&PRINT/&FORCES ON` | 输入已核对存在 |
| SCF_GUESS | 非 RESTART（force 作业） | 输入已核对 |

## 2. 输入结构

| 作业 | 输入（bundle 相对路径） | 原子数 | SHA-256 | 与 Phase 26 输入 |
|---|---|---:|---|---|
| smoke | `inputs/smoke_test/smoke_water_dimer_energy_force.inp` | 6 | `6cb8ae02b1d7d4110354227a1491a04fbfc7a29811a56c6afd91b17b1dbb77ff` | 逐字节相同 |
| 250 Ry reference | `inputs/force_reference/upa_neutral_c1_force250.inp` | 46 | `1edc85d522af38548534b633222caa31ea345c8563a10f4e288118db814ecc65` | 逐字节相同 |
| 300 Ry candidate | `inputs/force_convergence/upa_neutral_c1_force300.inp` | 46 | `1340f869ac1ca706e9f29d47acd5dd9b9963fbd5fddabe58a435f4a65a07271a` | 逐字节相同 |

静态审计：

- 250/300 的 `&COORD` 块逐行完全一致（46 行）；
- 去除注释、`PROJECT`、`CUTOFF` 数值后，两文件完全相同；
- 元素顺序一致；
- `PROJECT` 与输入 basename 不同（runner/CP2K 命名分离）；
- 原子数、cutoff、REL_CUTOFF、charge、multiplicity 与 manifest 一致。

## 3. 计算环境 fingerprint

| 字段 | 值 |
|---|---|
| fingerprint 状态 | `PENDING_TARGET_BUILD` |
| cluster identity | `NOT_RUN` |
| scheduler | `NOT_RUN` |
| scheduler job id | `NOT_RUN` |
| CP2K version | `NOT_RUN` |
| CP2K source revision | `NOT_RUN` |
| CP2K binary SHA-256 | `NOT_RUN` |
| BASIS_MOLOPT SHA-256 | `NOT_RUN` |
| BASIS_MOLOPT_UCL SHA-256 | `NOT_RUN` |
| GTH_POTENTIALS SHA-256 | `NOT_RUN` |
| dftd3.dat SHA-256 | `NOT_RUN` |
| 冻结来源 | 只能由真实 smoke QC 的 `phase26_fingerprint.py freeze` 产生；**未产生** |

## 4. 作业与运行记录

| 字段 | smoke | 250 Ry | 300 Ry |
|---|---|---|---|
| manifest 状态 | `READY` | `WAIT_SMOKE_QC` | `WAIT_FORCE_QC` |
| 实际提交 | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| scheduler job id | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| 运行时间 | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| 峰值 RSS | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| exit code | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| `PROGRAM ENDED` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| SCF 状态 | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| GEO_OPT 状态 | `NOT_APPLICABLE`（ENERGY_FORCE） | `NOT_APPLICABLE`（ENERGY_FORCE） | `NOT_APPLICABLE`（ENERGY_FORCE） |
| 输出 SHA-256 | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| 独立 run QC | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |

原因：目标 HPC、调度器、allocation、CP2K binary/data 与用户作业级授权全部缺失。详见 `00_项目管理/Phase28_HPC接入与DFT验证报告.md`。

## 5. cutoff 精度验证

| 项目 | 状态 |
|---|---|
| `phase26_force_run_qc.py` 250 Ry | `NOT_RUN` |
| `phase26_force_run_qc.py` 300 Ry | `NOT_RUN` |
| `phase26_force_compare.py compare` | `NOT_RUN` |
| `phase26_force_compare.py qc` | `NOT_RUN` |
| 判据文件 | `00_项目管理/Phase22_force_criteria.json` |
| 判据 SHA-256 | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac` |
| 判据阈值 | RMS 相对 ≤5%；最大分量 ≤1×10⁻⁴ Ha/bohr；相关 ≥0.999 |
| 结果分类 | `NOT_RUN`（不是 PASS / FAIL / INVALID） |

未运行任何本地替代计算，未生成任何 cutoff QC 或逐原子 CSV。

## 6. 四优化器筛选

### 6.1 计划（未生成、未注册）

| 候选 | Optimizer | Trust radius | 20 步 | 状态 |
|---|---|---|---:|---|
| A | BFGS | default | 是 | `NOT_GENERATED` |
| B | BFGS | 0.10 Å | 是 | `NOT_GENERATED` |
| C | BFGS | 0.05 Å | 是 | `NOT_GENERATED` |
| D | LBFGS | default | 是 | `NOT_GENERATED` |

准入条件：`PHASE28_UPA_OPTIMIZER_SCREEN_READY`，即 cutoff QC `PASS`。
当前该状态**未产生**；`optimizer_screen` 组在 manifest 中为 0 作业。

### 6.2 选择规则（冻结，未执行）

| 项目 | 值 |
|---|---|
| 规则版本 | `phase24-screen-rule-v1` |
| 规则 SHA-256 | `869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c` |
| 最少有效候选 | 2 |
| 最低分数差 | 0.02 |
| MAX_FORCE 最低相对下降 | 5% |
| 总能量 | 明确不是选择判据 |

### 6.3 筛选结果

| 字段 | 值 |
|---|---|
| screen QC | `NOT_RUN` |
| 有效候选数 | `NOT_RUN` |
| 选中候选 | `NOT_RUN`（未产生） |
| `selected_candidate` | `NOT_RUN` |
| 结论 | 无；不得用 20 步筛选冒充收敛几何 |

## 7. 失败原因

不是计算失败，而是**外部前置条件缺失**：

1. 无可用目标登录节点（SSH Host 不可解析，无密钥/agent 认证）；
2. 无 Slurm/PBS 客户端；
3. 无 account/allocation/partition；
4. 无 CP2K binary 与四个 data 文件；
5. 本机可用内存 6.02 GB < 46 原子 300 Ry 约 11.9 GB；
6. 用户未提供任何作业级远程计算授权。

## 8. QC 状态

| QC | 状态 |
|---|---|
| smoke QC | `NOT_RUN` |
| fingerprint freeze | `NOT_RUN` |
| 250 Ry run QC | `NOT_RUN` |
| 300 Ry run QC | `NOT_RUN` |
| cutoff force QC | `NOT_RUN` |
| screen QC | `NOT_RUN` |
| WFN 46 原子读取验证 | `NOT_RUN`（Phase 29 入口） |

## 9. 下一阶段（Phase 29）准入

只有同时满足以下条件，Phase 29 才可以开始生产续算：

1. 用户在目标 HPC 上完成 smoke，`phase26_hpc_gate.py smoke-qc` 得到 `PASS` 且 `scope=TARGET_CLUSTER`；
2. fingerprint `FROZEN`，且来自该 smoke；
3. 250 Ry 与 300 Ry（或经授权的 350/400 Ry）均通过独立 run QC；
4. cutoff force QC `PASS`；
5. 四优化器真实运行并通过 `phase26_screen_qc`（`PASS` 或依法判定 `NO_WINNER`）；
6. 46 原子 WFN 读取验证通过；
7. 用户对 s1–s4 生产续算逐项授权。

在此之前，任何 UPA QM 能量、几何或相互作用能都必须标记为不存在。
