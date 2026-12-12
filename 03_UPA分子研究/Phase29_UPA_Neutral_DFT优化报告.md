# Phase 29 Neutral UPA DFT 优化报告

- 阶段：Phase 29（2026-12-12）
- 对象：Neutral UPA，46 atoms，charge 0，multiplicity 1
- 执行状态：**全部真实计算 `NOT_RUN`**
- 结论：本阶段**没有**产生任何 UPA QM 能量、受力、轨迹、WFN、WFN 读取验证或收敛几何
- 原因类别：外部前置条件缺失（不是计算失败）

本报告按任务书 P5 逐字段记录；没有实际运行的字段统一写 `NOT_RUN`，不留空。上游方法与输入继承 Phase 26/28，未修改。

## 1. 计算方法（继承 Phase 26 冻结方法，未修改）

| 项目 | 值 | 状态 |
|---|---|---|
| 泛函 | PBEsol | 继承 |
| 色散校正 | D3(BJ) | 继承 |
| 基组 | TZV2P-MOLOPT-GTH | 继承 |
| 赝势 | GTH-PBEsol | 继承 |
| 盒子 | 30 Å 非周期 | 继承 |
| 泊松求解器 | ANALYTIC | 继承 |
| SMEAR | OFF | 继承 |
| REL_CUTOFF | 80 Ry | 继承 |
| MGRID CUTOFF | 250 Ry（reference）/ 300 Ry（candidate） | 均未运行 |
| 电荷 / 多重度 | 0 / 1 | 输入已核对 |
| 受力输出 | `&FORCE_EVAL/&PRINT/&FORCES ON` | 输入已核对存在 |
| SCF_GUESS（force 作业） | `ATOMIC` | 输入已核对 |
| 生产续算最大步数 | `STAGE_MAX_ITER = 50` | 生成器常量，未修改 |

冻结四项几何收敛判据（生成器与几何证据模块共用）：

| 判据 | 阈值 |
|---|---:|
| MAX_FORCE | 4.5×10⁻⁴ Ha/bohr |
| RMS_FORCE | 3.0×10⁻⁴ Ha/bohr |
| MAX_DR | 3.0×10⁻³ bohr |
| RMS_DR | 1.5×10⁻³ bohr |

不得只凭 `PROGRAM ENDED`、exit code 0、达到 MAX_ITER、总能量下降、存在 XYZ 或存在 WFN 文件中的任一项宣布收敛。

## 2. 冻结输入

| 作业 | 输入（bundle 相对路径） | 原子数 | SHA-256 | 与 Phase 26 输入 |
|---|---|---:|---|---|
| smoke | `inputs/smoke_test/smoke_water_dimer_energy_force.inp` | 6 | `6cb8ae02b1d7d4110354227a1491a04fbfc7a29811a56c6afd91b17b1dbb77ff` | 逐字节相同 |
| 250 Ry reference | `inputs/force_reference/upa_neutral_c1_force250.inp` | 46 | `1edc85d522af38548534b633222caa31ea345c8563a10f4e288118db814ecc65` | 逐字节相同 |
| 300 Ry candidate | `inputs/force_convergence/upa_neutral_c1_force300.inp` | 46 | `1340f869ac1ca706e9f29d47acd5dd9b9963fbd5fddabe58a435f4a65a07271a` | 逐字节相同 |

Phase 29 未生成新的 UPA 输入、未改写任何 `.inp`、未修改 cutoff 或方法学。

## 3. 计算环境 fingerprint

| 字段 | 值 |
|---|---|
| fingerprint 状态 | `PENDING_TARGET_BUILD` |
| 文件 | `00_项目管理/Phase28_HPC_submission_bundle/target_build_fingerprint.json` |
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

本阶段未手写、未编辑、未冻结 fingerprint。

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

原因：无目标 HPC、无调度器、无 allocation/partition、无 CP2K binary/data、无作业级授权。详见 `00_项目管理/Phase29_目标HPC环境审计与阻断报告.md`。

## 5. cutoff 精度验证

| 项目 | 状态 |
|---|---|
| `phase26_force_run_qc.py` 250 Ry | `NOT_RUN` |
| `phase26_force_run_qc.py` 300 Ry | `NOT_RUN` |
| `phase26_force_compare.py compare` | `NOT_RUN` |
| `phase26_force_compare.py qc` | `NOT_RUN` |
| 判据文件 | `00_项目管理/Phase22_force_criteria.json` |
| 判据 SHA-256 | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac` |
| 阈值 | RMS 相对 ≤5%；最大分量差 ≤1×10⁻⁴ Ha/bohr；相关 ≥0.999 |
| 结果分类 | `NOT_RUN`（不是 PASS / FAIL / INVALID） |

未运行本地替代计算，未生成 cutoff QC 或逐原子 CSV，未修改冻结判据。

## 6. 四优化器筛选

### 6.1 计划（未生成、未注册、未运行）

| 候选 | Optimizer | Trust radius | 步数 | 状态 |
|---|---|---|---:|---|
| A | BFGS | default | 20 | `NOT_GENERATED` |
| B | BFGS | 0.10 Å | 20 | `NOT_GENERATED` |
| C | BFGS | 0.05 Å | 20 | `NOT_GENERATED` |
| D | LBFGS | default | 20 | `NOT_GENERATED` |

准入条件：`PHASE28_UPA_OPTIMIZER_SCREEN_READY`（cutoff QC PASS）。当前**未产生**；`optimizer_screen` 组在 manifest 中为 0 作业。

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

## 7. 46 原子 WFN 真实性验证

### 7.1 准入状态

| 条件 | 状态 |
|---|---|
| screen QC PASS | `NOT_RUN` |
| `selected_candidate` VALID | `NOT_RUN` |
| 46 原子最终单帧 XYZ | `NOT_RUN` |
| 与该 XYZ 对应的真实 WFN | `NOT_RUN` |
| fingerprint FROZEN | `NOT_RUN` |

因此本阶段**没有执行** WFN 验证，`WFN_UPA_VERIFIED` 仍为 **false**。

### 7.2 代码契约审计（只读，非运行结果）

审计对象：`07_科研代码/scripts/phase26_wfn_restart_qc.py`、`phase26_build_upa_inputs.py`，以及 `test_phase26_screen_to_wfn_pipeline.py`、`test_phase26_wfn_input_allowlist.py` 等测试。

现有实现已要求：

1. 来源只能是经 fingerprint 验证的 `phase26_screen_qc` 的 `selected_candidate`，或经 `validate` 重算的上一阶段 QC；
2. 来源最终 XYZ 必须 46 原子、元素顺序与参考 UPA 一致、与阶段输入几何差 ≤1×10⁻⁵ Å；
3. 输入必须 `SCF_GUESS RESTART`；CP2K 输出须出现 `Density guess: RESTART`，不得回退 ATOMIC；
4. SCF 收敛、`PROGRAM ENDED`、exit code 0；
5. 输入 WFN 与输出 WFN 的路径和 SHA 分开登记；归档输入副本必须是 `<next_project>-RESTART.input.wfn` 且与来源 WFN 逐字节一致；
6. scheduler job ID 与 accounting 已验证；FROZEN fingerprint 必须匹配；
7. 无 `--atoms` 命令行参数，6 原子探针不能晋级为 46 原子验证。

本阶段未发现需要修改的真实缺陷，**未改代码**。该审计只证明“验证流程有正确的失败关闭契约”，**不等于** CP2K 已成功读取 46 原子 WFN。

## 8. s1–s4 生产级分阶段优化

### 8.1 准入条件（8 项，全部未满足）

| # | 条件 | 状态 |
|---:|---|---|
| 1 | smoke QC PASS | `NOT_RUN` |
| 2 | fingerprint FROZEN | `NOT_RUN` |
| 3 | 250 Ry run QC PASS | `NOT_RUN` |
| 4 | 300 Ry（或合法更高 cutoff）run QC PASS | `NOT_RUN` |
| 5 | cutoff QC PASS | `NOT_RUN` |
| 6 | screen QC PASS | `NOT_RUN` |
| 7 | `selected_candidate` VALID | `NOT_RUN` |
| 8 | 46 原子 WFN 真实性验证 PASS | `NOT_RUN` |
| 9 | 用户对 s1–s4 的逐项授权 | 未授权 |

因此 s1–s4 **未生成、未注册、未提交、未运行**。

### 8.2 计划中的阶段来源（未执行）

| 阶段 | 几何来源 | WFN 来源 | 状态 |
|---|---|---|---|
| s1 | selected_candidate 最后一帧 | selected_candidate WFN | `NOT_RUN` |
| s2 | s1 最终单帧 | s1 已验证输出 WFN | `NOT_RUN` |
| s3 | s2 最终单帧 | s2 已验证输出 WFN | `NOT_RUN` |
| s4 | s3 最终单帧 | s3 已验证输出 WFN | `NOT_RUN` |

每阶段必须有独立 run directory、独立 PROJECT、独立输入/输出 SHA、独立 WFN QC、独立几何证据与独立 scheduler accounting；不得并行执行两个 46 原子生产作业；不得覆盖历史运行目录。

### 8.3 收敛状态

| 字段 | 值 |
|---|---|
| 已执行阶段数 | 0 |
| 是否获得收敛几何 | **否** |
| MAX_FORCE / RMS_FORCE / MAX_DR / RMS_DR | `NOT_RUN` |
| CP2K GEO_OPT convergence status | `NOT_RUN` |
| 最终几何 SHA-256 | `NOT_RUN` |
| 最终能量对应优化步 | `NOT_RUN` |
| 阶段停止原因 | 外部前置条件缺失，未进入计算 |

本阶段不存在 `MAX_STAGE_LIMIT_REACHED`，因为根本没有阶段启动；也不存在“已收敛提前停止”，因为没有几何。

## 9. 失败/阻断原因

不是计算失败，而是**外部前置条件缺失**：

1. 无可用目标登录节点（`Hiyomi-Kuro-Ubuntu2404` 不可解析，无 `id_*`，ssh-agent Stopped）；
2. 无 Slurm/PBS 客户端；
3. 无 account / allocation / partition；
4. 无 CP2K binary 与四个 data 文件（本机 Windows 与 WSL1 均无 CP2K 可执行文件）；
5. 本机可用内存 5.50 GB < 46 原子 300 Ry 约 11.9 GB；
6. 用户未提供任何作业级远程计算授权。

本阶段没有失败作业、没有中断作业、没有 SCF 失败或 scheduler 异常记录，因为远程作业数为 0。

## 10. QC 状态

| QC | 状态 |
|---|---|
| smoke QC | `NOT_RUN` |
| fingerprint freeze | `NOT_RUN` |
| 250 Ry run QC | `NOT_RUN` |
| 300 Ry run QC | `NOT_RUN` |
| cutoff force QC | `NOT_RUN` |
| screen QC | `NOT_RUN` |
| 46 原子 WFN 读取验证 | `NOT_RUN` |
| s1–s4 几何证据 | `NOT_RUN` |

## 11. 科研结论边界

本阶段**没有**取得以下任何一项，也不得宣称：

- Neutral UPA 的 QM 能量、受力、轨迹、WFN 或收敛几何；
- UPA–MOF-808 吸附能；
- UPA–Zr₆ 相互作用能；
- BSSE 校正结果；
- 水相吸附自由能；
- 载药量、释放性能或生物学治疗效果。

T1 的 11 项结构化学审核仍须由真实人工 reviewer 完成，本阶段未代签。C16/C17 的 QM 参考仍受各自独立的几何与方法学门控阻断。未启动生产 MD、PMF、GCMC 或湿实验。

## 12. 解除阻断后的强制顺序

1. 用户按 `00_项目管理/Phase28_HPC用户输入清单.md` 提供连接、调度器、allocation/partition、资源、CP2K/data、Python 与逐项授权；
2. 部署 Phase 28 bundle，运行 `phase28_verify_bundle.py --bundle .`，必须 `ok=true` 且无运行产物；
3. 只做 dry-run，检查 PROJECT、argv、绝对路径与资源；
4. 按 smoke → fingerprint → 250 → 300 → cutoff → screen 顺序逐级授权与独立 QC；
5. cutoff QC PASS 后才允许 `PHASE28_UPA_OPTIMIZER_SCREEN_READY`；
6. screen QC 产生有效 `selected_candidate` 后才允许 46 原子 WFN 验证；
7. WFN 验证 PASS 且用户单独授权后才允许 s1；s1 未收敛且通过 WFN/几何证据后才允许 s2，依次到 s4；
8. 任何一级失败立即停止，保留全部原始文件与失败证据。
