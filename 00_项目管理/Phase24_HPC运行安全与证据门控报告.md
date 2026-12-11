# Phase 24 HPC 运行安全与证据门控报告

**日期：** 2026-12-11
**状态：** `READY_FOR_USER_HPC`（**未提交任何远程作业**）
**一句话：** 提交器、运行器、门控与 bundle 已按「不可绕过」重写；目标集群仍无 preflight、无 smoke、无 allocation 授权，因此 E2 仍为 `NOT_VERIFIED`。

---

## 1. 身份不再可以自我声明

Phase 23 允许 `--scope TARGET_CLUSTER`。Phase 24 **删除了这个参数**：

* `phase24_hpc_gate.resolve_scope(preflight, resources)` 是唯一决定 scope 的地方；
* `TARGET_CLUSTER` 需要同时满足：

  1. `preflight.json` 存在且 `scope=TARGET_CLUSTER`、`status=PASS`；
  2. 预检与运行记录的 `hostname` 一致；
  3. `binary_sha256` 一致；
  4. 四个数据文件 SHA 一致；
  5. 运行记录里的 `scheduler ∈ {slurm,pbs}` 且 `job_id` 非空（不是 `none`/`UNKNOWN`）。

* 证据依据写入 QC：`scope_evidence_basis = PREFLIGHT_PLUS_RUN_RECORD`；
* 只有这个 basis + `status=PASS` 才能作为 promotion 证据；本地运行只能是 `LOCAL_REFERENCE_BUILD`。

### 1.1 smoke QC 会重新打开真实文件

`validate_smoke_qc()` 重新读取 QC 记录的 input / output / resources / exit_code / preflight，逐个重算 SHA-256 并与记录比较；任一不一致即拒绝。手写一份 JSON 无法通过。

### 1.2 目标 build 门控

本地参考：CP2K 2026.2 / rev `7bdc449` / 二进制 `a0be1089…307d8e4`；四个数据文件 SHA 见 `Phase24_基线与Phase23缺陷审计.md` §1。

`build_matches_local()` 检查 version、source revision、binary SHA、四个数据 SHA 全部相等。**不相等时：**

* 6 原子 smoke 仍可运行，用于环境诊断；
* 46 原子作业**不可**提升，除非存在 `phase24_reference_build_equivalence` 协议（`kind` 正确、`status=ESTABLISHED`、引用真实 250 Ry 重跑输入/输出及其 SHA、`approved_by` 非空、目标数据指纹完整）。

当前不存在该协议，因此「不同 build」路径是关闭的。

### 1.3 250/300 Ry 环境同构的历史缺口

Phase 20 的 250 Ry `.resources` **没有记录 binary/data SHA**。Phase 24 明确记录这一缺口，不伪造历史指纹：

* `compare()` 记录 `reference_is_historical_phase20`；
* 若参考文件就是 Phase 20 的 `upa_neutral_c1_force250.inp` 且没有 `--reference-rerun`，`validate_cutoff_qc()` 返回 `HISTORICAL_REFERENCE_NEEDS_RERUN`；
* 正确做法：在目标 build 上重跑 250 Ry，作为 `--reference-rerun`，再由 Phase 24 比较协议判定。

---

## 2. bundle 与独立验证

`00_项目管理/Phase24_HPC_submission_bundle/`：

| 项目 | 值 |
|---|---|
| 输入 | **2**（smoke 6 原子、force300 46 原子） |
| 静态文件 | **13** |
| 独立验证 | `ok=true`、`problems=[]`、`warnings=[]` |
| `job_manifest.csv` SHA-256 | `8b15f6095ab4eeeabc46573390beff7bed072d9320bccd90b02f2e8e0afe0a19` |
| smoke 输入 SHA-256 | `3ccff5c967f746a771d8dffefc1bc52dda67bc8a463654a92d7308f79fc9960a` |
| force300 输入 SHA-256 | `c75e77b0d48276aebf573ff5ae73051af53c148230d69b3160c6a83e56711b4a` |
| 运行器 SHA-256 | `529c3fc819fb81a6e97b64d3166ea3308e647d7518d879a2bf19f4f78ea5580e` |
| 提交器 SHA-256 | `28fb65a9fe28a1aa59acd5d7e5efe66b7a396e92b85290304a219afdbde1347c` |
| 预检脚本 SHA-256 | `6cad81b6666d94baf7a9f137d1c4fdcfd2712062ffd3196f369c26935d6ab316` |

每个作业有独立的 `project` 与 `run_dir`（`runs/<job_id>/`），manifest 中一一对应且唯一；验证器对重复 `run_dir`、重复 `project`、路径穿越都会报错。

### 2.1 按作业 promotion

`phase24_hpc_bundle.py --promote-group <group> --job-id <job> --evidence <json>`：

1. 只提升该 `job_id`；
2. 已 READY 的同一作业不能再次提升；
3. 上游只检查**绑定作业**（smoke QC → smoke 行；cutoff QC → 对应 cutoff 的 force 行；screen QC → 被选中的筛选作业）；
4. manifest 用临时文件 + `os.replace` 原子替换；
5. `promotion_log.jsonl` 只追加；
6. 提升后立即整包独立验证。

因此「300 Ry READY 后追加 350 Ry」是可行的（D13 已修复，有回归测试）。

### 2.2 350/400 Ry 晋级路径

* 只有先前对比 `status=FAIL` 且新 cutoff 更高时，`--add-force-candidate` 才写入；
* 新作业以 `WAIT_SMOKE_QC` 加入，用同一份目标集群 smoke QC 提升；
* 300 Ry 的 READY 状态不会阻断 350 Ry。

---

## 3. 提交器安全

`07_科研代码/scripts/phase24_hpc_submit.py`（bundle 内为 `scripts/submit_phase24.py`）：

| 风险 | 处置 |
|---|---|
| shell 注入 | 所有调度器调用为 **argv 列表**，`shell=False`；验证器在去掉 docstring 后检查 `shell=True` 不存在 |
| job id 注入 | `^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$` 白名单 |
| 路径穿越 | 拒绝 `..`、绝对路径；逐级 `os.path.islink` 检查；`realpath` 必须仍在 bundle 内 |
| Slurm 命令拼接 | 生成独立 `.slurm` 脚本，`sbatch --parsable <script>`，**不使用 `--wrap`** |
| PBS 环境变量 | `-v` 字段全部来自受验证的 manifest 列 |
| 资源参数 | `omp_threads` / `mem_request` / `max_walltime` 各自正则校验，不使用 CSV 切片 |

默认 **dry-run**。`--submit` 额外要求：

* `preflight.json` 存在且 `status=PASS`；
* `phase24_verify_bundle` 通过。

### 3.1 并发

* `squeue --noheader --format=%i|%j|%T` 或 `qstat -u <user>`；
* `active_count()` 统计 `RUNNING/PENDING/CONFIGURING/COMPLETING/SUSPENDED`（PBS 的 `R/Q/H`）；
* 达到上限**真正等待**（`sleep` + 超时），不是打印后继续；
* 调度器不可查询 → **fail closed**（抛错，不提交）；
* 46 原子作业默认强制 `max_concurrent=1`；要放宽必须 `--allow-concurrent-46-atom --node-memory-gb <GB>`，且 2×64G 必须小于节点内存，否则拒绝。

### 3.2 旧产物

运行器在启动前检查 7 类产物：`.out`、`.exit_code`、`.resources`、`.jobmeta.json`、`-pos-1.xyz`、`-1.restart`、`-RESTART.wfn`（另含 `.rss_samples`、`.stderr`）。任一存在即拒绝，退出码 5。输入被复制到独立 `run_dir`，不在原目录运行。

---

## 4. 内存采集口径

Phase 23 采样 `/proc/$child/status`，在 mpirun 下只得到 launcher。Phase 24 运行器按优先级记录：

| 次序 | 来源 | `peak_rss_source` |
|---|---|---|
| 1 | Slurm `sacct --format=MaxRSS` | `SLURM_SACCT_MAXRSS` |
| 2 | `/sys/fs/cgroup/memory.peak` | `CGROUP_MEMORY_PEAK` |
| 3 | 同一进程组所有进程 `VmHWM` 之和 | `PROCESS_TREE_SUM_VMHWM` |
| 4 | 仅 launcher | `LAUNCHER_ONLY_NOT_JOB_LEVEL`（`peak_rss_mb=RSS_UNAVAILABLE`，另有 `launcher_rss_mb`） |
| — | 都不可用 | `RSS_UNAVAILABLE` |

同时记录 `allocated_tasks`、`cpus_per_task`、`allocated_cpus`、`total_allocated_cpus`、`allocated_memory`、`walltime_limit`、`scheduler`、`job_id`。

**launcher RSS 永远不会被写成作业峰值。**

---

## 5. 当前不能声称的事

* 没有任何目标集群 `preflight.json`；
* 没有目标集群 smoke QC；
* 没有任何远程作业被提交；
* bundle 验证 PASS 只代表**作业包层**（E1），不代表目标机可执行（E2）；
* `READY_FOR_USER_HPC` 不是「已运行」。

---

## 6. 用户执行顺序（拿到 allocation 后）

```bash
cd 00_项目管理/Phase24_HPC_submission_bundle/scripts
./preflight_phase24.sh                          # -> ../preflight.json
python3 submit_phase24.py --group smoke_test     # dry-run，先看 argv
python3 submit_phase24.py --group smoke_test --submit
# 回收 *.out *.exit_code *.resources *.jobmeta.json *.stderr 后：
python3 phase24_hpc_gate.py smoke-qc --input <smoke.inp> --job-id smoke_water_dimer \
        --preflight <bundle>/preflight.json --out <bundle>/qc/smoke_qc.json
python3 phase24_hpc_bundle.py --promote-group force_convergence \
        --job-id force300 --evidence <bundle>/qc/smoke_qc.json
python3 submit_phase24.py --group force_convergence --submit
python3 phase24_force_compare.py compare --candidate <bundle>/inputs/force_convergence/upa_neutral_c1_force300.inp \
        --reference-rerun <250 Ry rerun inp>
python3 phase24_hpc_gate.py force-qc --comparison ... --manifest-cutoff 300 \
        --manifest-input-sha <force300 sha> --out <bundle>/qc/cutoff_force_qc.json
```

顺序不可跳过 smoke；300 Ry 未 PASS 前不生成筛选输入。
