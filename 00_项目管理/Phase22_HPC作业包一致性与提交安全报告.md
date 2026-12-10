# Phase 22 HPC 作业包一致性与提交安全报告

**执行日期：** 2026-12-10（UTC）
**作业包：** `00_项目管理/Phase22_HPC_submission_bundle/`
**状态：** 已构建、已独立验证、**未提交任何远程作业**。没有 Phase 22 的 `.out` 来自 HPC。

---

## 1. 为什么必须重建

Phase 21 bundle 的证据见 `Phase22_基线与Phase21审计.md` §4：

| 问题 | Phase 21 事实 | Phase 22 处置 |
|---|---|---|
| manifest 与实际文件不一致 | 24 行 manifest / 26 个 `.inp` | `phase22_verify_bundle.py` 强制一一对应 |
| orphan 输入 | `upa_fire.inp`、`upa_fire2.inp` | 写入 `excluded_registry.csv`，标 `EXCLUDED_INPUT_ERROR`；新 bundle 中不存在 |
| 通配符提交 | `submit_all_*.sh` 遍历 `inputs/*/*.inp` | Phase 22 脚本只读 manifest，`--group` 指定组，禁止 glob |
| 无 dry-run | 直接 `sbatch` / `qsub` | 默认 dry-run；只有显式 `--submit` 才提交 |
| 资源记录不足 | 版本、输入 SHA、exit code | 增加 17 个字段（见 §5） |
| 生产候选混入 | 200 步 production 与 20 步筛选同目录 | 生产候选标 `HELD_UNTIL_SCREEN`，不进入第一批 |
| 错误几何混入 | 13 个 fused-ring 输入 | 全部 `INVALID_GEOMETRY_PENDING_REBUILD` |

Phase 21 bundle **未清理、未覆盖**；本报告只读引用其 SHA。

---

## 2. Phase 22 bundle 的构建方式

`07_科研代码/scripts/phase22_hpc_bundle.py`：

1. **显式 allowlist**：每个 job 的源路径写死在 `build_sources()`，不使用目录 glob；
2. 构建到 `.tmp/runs/2026-12-10/phase22/bundle_staging/`；
3. 生成 `job_manifest.csv`、`groups.csv`、`excluded_registry.csv`、`README.md`、`scripts/`；
4. 生成 `SHA256SUMS.csv`（覆盖全部静态文件，不含自身）；
5. 调用**独立**的 `phase22_verify_bundle.py`；
6. 只有验证 PASS 才整体移动到正式目录；目标已存在时拒绝覆盖。

本次构建结果：

```
bundle: 00_项目管理/Phase22_HPC_submission_bundle
n_inputs: 19
n_files (静态): 30
verify: PASS
```

---

## 3. 作业组与初始状态

| Job group | 初始状态 | 前置条件 | 输入数 | 内容 |
|---|---|---|---:|---|
| `smoke_test` | **READY** | NONE | 1 | 6 原子水二聚体 300 Ry `ENERGY_FORCE` |
| `force_convergence` | **READY** | NONE | 1 | 46 原子 300 Ry `ENERGY_FORCE`（与 force250 同几何） |
| `optimizer_screen` | `WAIT_FORCE_QC` | force_convergence | 4 | 20 步 A–D 优化器候选 |
| `optimizer_continuation` | `WAIT_SCREEN` | optimizer_screen | 0 | 筛选完成后按最后一帧 + WFN 生成 |
| `improper_C16` | `WAIT_GEOMETRY` | optimizer_continuation | 13 | 修正后的 `24-26-25-46` 扫描 |
| `improper_C17` | `WAIT_METHOD_VALIDATION` | restraint_validation | 0 | 方法未验证，不生成输入 |

只有 `READY` 行可提交。`optimizer_screen` 必须等 250/300 Ry 受力比较 PASS；`improper_C16` 必须等收敛的 Neutral 几何；`improper_C17` 必须等环耦合方法验证。

---

## 4. Manifest 是唯一提交来源

`job_manifest.csv` 字段：

```
job_id, job_group, job_name, input, source, source_sha256, input_sha256,
bytes, run_type, n_atoms, cutoff_Ry, rel_cutoff_Ry, box_A, psolver,
charge, multiplicity, omp_threads, mem_request, max_walltime,
prerequisite, status, notes
```

规则与验证结果：

| 规则 | 验证 |
|---|---|
| manifest 与目录内 `.inp` 一一对应 | PASS（19/19） |
| `SHA256SUMS.csv` 覆盖全部静态文件 | PASS（30/30） |
| 每个输入有 `source_sha256` 且等于实际 SHA | PASS |
| `job_id`、输入路径、输入 SHA 唯一 | PASS |
| manifest 之外无 `.inp` | PASS |
| FIRE/FIRE2 不在 manifest | PASS |
| 13 个 fused-ring 不在 manifest | PASS |
| 200 步 production 不在 manifest | PASS |
| 非 READY 组没有 READY 行（除非有 promotion 记录） | PASS |
| 提交脚本 dry-run 默认、无 glob、只读 READY | PASS |

验证命令：

```
py -3.12 07_科研代码/scripts/phase22_verify_bundle.py
```

验证器是独立模块，不复用构建器的判断。

---

## 5. 提交脚本

| 文件 | 作用 |
|---|---|
| `scripts/setup_env.sh` | `CP2K_BIN`、`CP2K_DATA_DIR`、`OMP_NUM_THREADS` |
| `scripts/preflight_phase22.sh` | 记录 CP2K 版本、二进制 SHA、data 目录 4 个必需文件；版本不同则记录 |
| `scripts/run_phase22_one.sh` | 单作业：SHA 校验、拒绝覆盖、资源记录、输出 SHA |
| `scripts/submit_phase22_slurm.sh` | Slurm；默认 dry-run；`--submit` 才提交；默认 `--max-concurrent 1` |
| `scripts/submit_phase22_pbs.sh` | PBS；同上 |
| `scripts/submit_one_pbs.pbs` | PBS 单作业包装 |

安全检查：

* 输入 SHA 与 manifest 不符 → 退出 5；
* 已存在 `.out` → 退出 4；
* 缺少 CP2K 或 data 文件 → 退出 6/7；
* `--submit` 前必须有 `preflight.json`，且 preflight 必须通过；
* 只从 manifest 的 `$2`（job_group）、`$4`（input）、`$7`（input_sha256）取行；
* 任何时刻默认最多 1 个 Phase 22 作业（`--max-concurrent`）。

dry-run 实测（WSL bash，未调用 sbatch/qsub）：

```
$ bash submit_phase22_slurm.sh --group smoke_test
[dry-run] sbatch --job-name=smoke_water_dimer --wrap="bash .../run_phase22_one.sh ..."
[dry-run] 1 job(s) would be submitted (no sbatch called)

$ bash submit_phase22_slurm.sh --group optimizer_screen
no READY jobs in requested group(s): optimizer_screen,
```

---

## 6. 资源记录字段

`run_phase22_one.sh` 写入 `<job>.resources`：

| 字段 | 来源 |
|---|---|
| `job_id` | `SLURM_JOB_ID` / `PBS_JOBID` / 参数 |
| `hostname` | `hostname` |
| `cp2k_version` | `cp2k --version` |
| `binary_path`、`binary_sha256` | `command -v` + `sha256sum` |
| `CP2K_DATA_DIR` | 环境 |
| `input_file`、`input_sha256` | 运行前重算并与 manifest 比对 |
| `output_file`、`output_sha256` | 运行后计算 |
| `started_utc`、`finished_utc`、`wall_seconds` | `date` |
| `peak_rss_mb` | `/usr/bin/time -v` 的 `Maximum resident set size` |
| `peak_rss_source` | `/usr/bin/time -v` 或 `RSS_UNAVAILABLE` |
| `OMP_NUM_THREADS` | 环境 |
| `allocated_cpus` | `SLURM_CPUS_PER_TASK` / `NCPUS` |
| `allocated_memory` | `SLURM_MEM_PER_NODE` / `PHASE22_ALLOCATED_MEMORY` |
| `scf_converged_blocks` | 输出中 `SCF run converged` 计数 |
| `exit_code` | 实际退出码 |
| `scheduler_state` | `COMPLETED` / `FAILED`（结合 exit code） |

如果 `/usr/bin/time` 不可用，**必须**写 `RSS_UNAVAILABLE`，不得用 CP2K 的 `Estimated peak process memory` 冒充实测 RSS。

---

## 7. 目标集群环境验证（必须按顺序）

1. `preflight_phase22.sh`：记录目标 CP2K 版本、编译特性（`cp2kflags`）、binary SHA、data 目录；
2. 检查 `BASIS_MOLOPT`、`BASIS_MOLOPT_UCL`、`GTH_POTENTIALS`、`dftd3.dat` 均存在；
3. 运行 `smoke_test`（6 原子，300 Ry，`ENERGY_FORCE`）；
4. 确认 smoke：
   * exit code = 0；
   * `SCF run converged`；
   * `FORCES| Atomic forces` 有 6 个原子且索引连续；
   * `.resources` 的 `peak_rss_mb` 不是 `RSS_UNAVAILABLE`（除非集群确实不支持）；
   * `input_sha256`、`output_sha256` 均写入且与文件一致；
5. 记录目标 binary SHA。**允许**与本机 `a0be1089…d8e4` 不同，但必须记录差异并在 smoke 通过后才允许 46 原子作业；
6. 不得假设 HPC 上的 CP2K 与本机完全相同。

本机 2026.2 的 `--version` 输出：

```
CP2K version 2026.2
Source code revision 7bdc449
cp2kflags: omp libint ... parallel ... 
SHA-256 a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4
```

---

## 8. Excluded registry（26 个 Phase 21 输入逐项处置）

`excluded_registry.csv` 统计：

| disposition | 数量 |
|---|---:|
| `INVALID_GEOMETRY_PENDING_REBUILD` | 13 |
| `SUPERSEDED_BY_PHASE22_SCREEN` | 5 |
| `HELD_DUPLICATE_OF_PHASE20_AMIDE_SCAN` | 4 |
| `EXCLUDED_INPUT_ERROR` | 2 |
| `COPIED_TO_PHASE22_FORCE_CONVERGENCE` | 1 |
| `HELD_UNTIL_SCREEN` | 1 |
| **合计** | **26** |

其中 `listed_in_phase21_job_manifest == False` 的**只有** `upa_fire.inp` 和 `upa_fire2.inp`，与 24/26 不一致完全对应。

---

## 9. 明确禁止

* 直接运行 Phase 21 的 `submit_all_slurm.sh` / `submit_all_pbs.sh`；
* 在未取得用户明确授权和有效 HPC allocation 时执行 `sbatch` / `qsub`；
* 手工把 `WAIT_*` 改成 `READY` 而不写 promotion 记录；
* 用通配符提交 `.inp`；
* 覆盖已有 `.out`；
* 把提交但未完成的作业写成结果；
* 把 `RSS_UNAVAILABLE` 换成 CP2K 估计值。

---

## 10. 结论

* Phase 22 bundle 的 manifest、SHA 清单和实际文件**一一对应**；
* FIRE/FIRE2、13 个 fused-ring、200 步 production **全部被阻止**；
* 提交脚本默认 dry-run，并且只认 manifest 的 `READY` 行；
* preflight 和 smoke 是 46 原子作业的前置闸门；
* **没有任何远程作业被提交。**
