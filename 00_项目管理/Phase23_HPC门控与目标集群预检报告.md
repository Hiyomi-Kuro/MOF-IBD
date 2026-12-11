# Phase 23 HPC 门控与目标集群预检报告

**状态：** 作业包与门控代码完成；**未提交任何远程作业**；目标集群预检**未执行**（无主机、无 allocation、无授权）。
**结论：** `READY_FOR_USER_HPC`，E1（作业包）`PASS`，E2（目标集群）`NOT_VERIFIED`。

---

## 1. 初始状态与依赖链

| 组 | 初始状态 | 必需前置证据 | 本阶段实际 |
|---|---|---|---|
| `smoke_test` | `READY` | 无 | 输入已准备（6 原子） |
| `force_convergence` | `WAIT_SMOKE_QC` | `smoke_qc`（目标集群、PASS） | 未提交 |
| `optimizer_screen` | `WAIT_FORCE_QC` | `cutoff_force_qc`（PASS、同 cutoff） | 未生成输入 |
| `optimizer_continuation` | `WAIT_SCREEN_QC` | `screen_qc`（已选候选） | 未生成 |
| `improper_C16` | `WAIT_GEOMETRY` | `geometry_evidence`（四项收敛） | 未生成 |
| `improper_C17` | `WAIT_METHOD_VALIDATION` | `c17_method_validation` | 未通过 |

Phase 23 bundle 只包含 **2 个输入**（smoke + force300）和 **13 个静态文件**。这不是遗漏：筛选输入必须由通过 QC 的 cutoff 生成，C16 输入必须由收敛几何生成，C17 输入必须由通过验证的方法生成。bundle 的 `groups.csv` 明确记录每个组的 0 个作业和前置条件。

---

## 2. 证据种类与校验（`phase23_hpc_gate.py`）

| evidence kind | 必须满足 |
|---|---|
| `smoke_qc` | `scope=TARGET_CLUSTER`、`status=PASS`、exit 0、`PROGRAM ENDED`、SCF 收敛、6 原子完整力表、input/output SHA、binary SHA、4 个 data 文件指纹、job_id 与 manifest 绑定 |
| `cutoff_force_qc` | `status=PASS`、判据 SHA = 冻结值、reference=250、candidate ∈ {300,350,400}、几何一致、仅 cutoff 不同、46 原子、候选运行有效、三项判据全过、绑定到 manifest 的 force 输入 SHA |
| `screen_qc` | `status=PASS`、存在 `selected_label`、选中候选输出有效、WFN/restart 非空、轨迹完整、无 SCF 失败、选中 job 在 manifest 中 |
| `geometry_evidence` | `status=GEO_OPT_CONVERGED`、exit 0、PROGRAM ENDED、SCF 收敛、四项判据 + 四个 CP2K flag 全过、46 原子、input/output/final XYZ SHA 齐全、final XYZ = 最后一帧 |
| `c17_method_validation` | `status=METHOD_VALIDATED`、声明容差、环结构检查通过 |

**本地 smoke 永远不能提升 `force_convergence`：** `validate_smoke_qc` 要求 `scope == TARGET_CLUSTER`。本地实测的 QC 文件标记为 `LOCAL_REFERENCE_BUILD`，尝试 promotion 会被拒绝并给出 `SMOKE_QC_NOT_TARGET_CLUSTER`（已实测）。

**上游未 READY 也不能提升下游：** `promote_rows` 检查前置组全部为 `READY`，否则 `GateError`。

---

## 3. Promotion 不再接受自由文本

Phase 22：`--promote GROUP --reason "..."` 即可把任意组改为 READY。

Phase 23：

```
phase23_hpc_bundle.py --promote force_convergence --evidence qc/smoke_qc.json
```

`promote_rows()` 依次：

1. 校验 evidence 内容；
2. 计算 evidence SHA-256；
3. 校验 evidence 与 manifest 行绑定（smoke：job_id + input SHA；force QC：candidate input SHA；screen：selected job；geometry：input SHA）；
4. 校验上游组 READY；
5. 只对目标组行写 `READY`；
6. 追加 `promotion_log.jsonl`（UTC、group、jobs、evidence_kind、evidence 路径与 SHA、expected_state、previous_state、prerequisite、job_id、input/output SHA）；
7. 重写 `SHA256SUMS.csv` 并重新运行独立验证器。

`--promote` 没有 `--evidence` 直接报错；`reason` 字段不存在。

---

## 4. 提交脚本按 manifest 执行

`scripts/submit_phase23.py`（规范文件在 `07_科研代码/scripts/phase23_submit.py`，构建时复制进 bundle）：

* 用 Python `csv.DictReader` 读取 `job_manifest.csv`，不用 `awk -F,`；
* 校验 `omp_threads` 正整数、`mem_request` 形如 `64G`、`max_walltime` 形如 `48:00:00`、input SHA 为 64 位十六进制；
* `--max-concurrent` 必须是正整数，默认 1；
* 只有 `status == READY` 的行可被选中；
* 目标 `.out` 已存在则整批拒绝；
* **默认 dry-run**；`--submit` 才调用 `subprocess.run`；
* `--submit` 前必须存在 `preflight.json`（`status ∈ {PASS, TARGET_BUILD_UNVERIFIED}`）并通过 `phase23_verify_bundle`；
* sbatch/qsub 命令中的 CPU、内存、墙钟、输入路径、SHA 全部来自 manifest。

测试：`test_phase23_hpc_bundle.py` 用 mock 证明 dry-run 不调用调度器；命令字符串断言 `--cpus-per-task=8 --mem=64G --time=48:00:00` 来自 manifest。

---

## 5. 目标集群预检

`scripts/preflight_phase23.sh` 在目标机写 `preflight.json`：

| 字段 | 内容 |
|---|---|
| `cp2k_version` / `source_revision` / `cp2kflags` | 实际 `cp2k --version` 输出 |
| `binary_path` / `binary_sha256` | 实际二进制 |
| `data_dir` / `data_files.{BASIS_MOLOPT,BASIS_MOLOPT_UCL,GTH_POTENTIALS,dftd3.dat}` | 逐文件 SHA-256 |
| `cpu_count` / `memory_mb` | 节点资源 |
| `scheduler` | slurm / pbs / none |
| `allocation_*` | 当前作业/账号/分区（若在作业内运行） |
| `version_matches_local` | 与本地 2026.2 比较 |
| `status` | `PASS` / `TARGET_BUILD_UNVERIFIED` / `FAIL` |

版本不同 → `TARGET_BUILD_UNVERIFIED`：只允许 smoke，不允许 46 原子作业（`ALLOW_46_ATOM_WITH_UNVERIFIED_BUILD = False`）。

本地参考构建（供比对，不是目标机记录）：

* CP2K 2026.2，source revision `7bdc449`
* binary SHA-256 `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`
* data 目录 `/opt/micromamba/envs/cp2k/share/cp2k/data`

**本阶段没有目标机 `preflight.json`。**

---

## 6. Smoke QC：真实运行，但只属于本机

### 6.1 为什么必须真跑

Phase 22 的 `preflight_phase22.sh` 只检查二进制和数据文件存在。Phase 23 的 `smoke_qc.json` 必须由真实的 6 原子 `ENERGY_FORCE` 输出生成：exit code、`PROGRAM ENDED`、SCF、6 原子力表、input/output/resource SHA、binary SHA、data fingerprint 全部绑定。

### 6.2 本机实测（`LOCAL_REFERENCE_BUILD`）

| 项目 | 值 |
|---|---|
| 输入 | `00_项目管理/Phase23_HPC_submission_bundle/inputs/smoke_test/smoke_water_dimer_energy_force.inp` 的运行副本 |
| 输入 SHA-256 | `8b71dda029da74203992c810780b3b74c139399e6119b68d7ce976ecad872d63` |
| 输出 SHA-256 | `968cbb90409b38fbee5e8b1701a41c2787277bdb33840063c3c749b5627febf3` |
| exit code | 0 |
| SCF | 11 步收敛 |
| 力表 | 6 原子，含 `Total atomic force = 3.93462246E-03` |
| 墙钟 | 116 s |
| 峰值 RSS | `RSS_UNAVAILABLE`（WSL1 `/proc/*/status` 的 `VmHWM` 读数为 0；按规则不写猜测值） |
| 记录 | `03_UPA分子研究/Phase23_UPA_QM/smoke_local/` |

`phase23_hpc_gate.py smoke-qc --scope LOCAL_REFERENCE_BUILD` 结果 `PASS`，但 promotion 被拒绝。这是有意设计的：**本机 smoke 不能证明目标集群可用**。

### 6.3 首次 smoke 发现的真实缺陷

第一次 smoke（使用 Phase 22 风格的输入）exit 0、SCF 收敛，但**没有力表**。修复方式见 `Phase23_DFT_cutoff受力比较报告.md` §2.3。修复后重跑才得到 6 行力表。该缺陷若不实际运行 smoke，会在 46 原子作业上才暴露。

---

## 7. 资源记录

`scripts/run_phase23_one.sh` 每个作业写 `*.resources`：

```
runner, job_id, phase23_job_id, job_group, hostname, scheduler,
cp2k_version, cp2k_source_revision, binary_path, binary_sha256,
CP2K_DATA_DIR, data_BASIS_MOLOPT_sha256, data_BASIS_MOLOPT_UCL_sha256,
data_GTH_POTENTIALS_sha256, data_dftd3_dat_sha256,
input_file, input_sha256, output_file, output_sha256,
started_utc, finished_utc, wall_seconds,
peak_rss_mb, peak_rss_source, OMP_NUM_THREADS,
allocated_cpus, allocated_memory,
scf_converged_blocks, scf_not_converged_blocks, exit_code,
scheduler_state, scientific_state,
wfn_sha256, restart_sha256, trajectory_sha256, final_xyz_sha256
```

* `peak_rss_source`：`proc_vmhwm_sampling` 或 `RSS_UNAVAILABLE`；没有 `/usr/bin/time -v` 时不会伪造数值。
* `scheduler_state`：`PROCESS_COMPLETED` / `PROCESS_FAILED`。
* `scientific_state`：`GEO_OPT_COMPLETED` / `GEO_OPT_MAX_ITER` / `GEO_OPT_NOT_APPLICABLE`。

二者分开：`PROCESS_COMPLETED + GEO_OPT_MAX_ITER` 不会被写成科学 PASS。

---

## 8. Bundle 内容

`00_项目管理/Phase23_HPC_submission_bundle/`

| 文件 | 说明 |
|---|---|
| `job_manifest.csv` | 2 行：`smoke_water_dimer`（READY）、`force300`（WAIT_SMOKE_QC） |
| `groups.csv` | 6 组 + 初始状态 + prerequisite + evidence kind + 作业数 |
| `excluded_registry.csv` | Phase 22 的 19 个输入逐项处置 |
| `force_criteria_pointer.json` | 冻结判据路径、SHA、允许 cutoff |
| `SHA256SUMS.csv` | 13 个静态文件 |
| `README.md` / `preflight_notes.md` | 提交顺序与硬规则 |
| `scripts/setup_env.sh` | 二进制/数据/线程 |
| `scripts/preflight_phase23.sh` | 目标机预检 |
| `scripts/run_phase23_one.sh` | 单作业运行与资源记录 |
| `scripts/submit_phase23.py` | CSV manifest 提交器，默认 dry-run |
| `scripts/submit_one_pbs.pbs` | PBS 包装 |

独立验证：`phase23_verify_bundle.py` → `ok=true, problems=[]`，`n_inputs=2, n_files=13`。

验证器独立复核：manifest 唯一性、SHA、无 orphan、组初始状态、README 要求、promotion 证据 SHA 与状态、Phase 22 输入处置（19 个）、脚本 dry-run/CSV/READY/无 glob、资源字段、force 输入确为 250 Ry 的 cutoff-only 派生。

---

## 9. 精确提交步骤（用户获得 HPC 后）

```bash
# 0. 复制 bundle 到目标集群；按集群修改 scripts/setup_env.sh
cd Phase23_HPC_submission_bundle/scripts
./preflight_phase23.sh                 # 生成 ../preflight.json

# 1. dry-run（不调用调度器）
python3 submit_phase23.py --group smoke_test
python3 submit_phase23.py --group smoke_test --submit

# 2. 回收 4 个文件：.out .exit_code .resources .jobmeta.json
#    本地生成目标集群 QC：
py -3.12 07_科研代码/scripts/phase23_hpc_gate.py smoke-qc \
  --input <copied>/smoke_water_dimer_energy_force.inp \
  --job-id smoke_water_dimer --scope TARGET_CLUSTER \
  --preflight <copied>/preflight.json \
  --out 00_项目管理/Phase23_HPC_submission_bundle/qc/smoke_qc.json

# 3. 证据 promotion
py -3.12 07_科研代码/scripts/phase23_hpc_bundle.py \
  --promote force_convergence \
  --evidence 00_项目管理/Phase23_HPC_submission_bundle/qc/smoke_qc.json

# 4. 提交 force，回收后运行比较与 QC
py -3.12 07_科研代码/scripts/phase23_force_compare.py
py -3.12 07_科研代码/scripts/phase23_hpc_gate.py force-qc \
  --comparison 03_UPA分子研究/Phase23_UPA_QM/forces/force_cutoff_comparison.json \
  --out 00_项目管理/Phase23_HPC_submission_bundle/qc/cutoff_force_qc.json
```

只有 `smoke_qc.status=PASS` 且 `scope=TARGET_CLUSTER`，`force_convergence` 才会变成 READY；只有 `cutoff_force_qc.status=PASS`，才允许生成并提交优化器筛选。

---

## 10. 不可声称

* 目标集群 preflight 已完成；
* 目标集群 smoke 已通过；
* bundle 静态验证通过 = 集群一定能跑；
* 本机 smoke 通过 = 46 原子作业可跑；
* 任何 `.out` 已存在（本阶段不存在）。
