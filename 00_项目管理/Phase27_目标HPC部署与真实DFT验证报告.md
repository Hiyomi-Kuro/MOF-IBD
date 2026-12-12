# Phase 27 目标 HPC 部署与真实 DFT 验证报告

- 阶段：Phase 27（2026-12-12）
- 唯一基线：`782d4b7880f46bc2e6237e75037957d788758a08`
- 执行路径：**B（无目标 HPC / allocation / 远程授权）**
- 最终状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 远程作业：**0**
- 真实 QM 数据：**0 条**
- 目标 build fingerprint：`PENDING_TARGET_BUILD`（未冻结）

## 1. 结论摘要

Phase 27 的首要目标是“在真实目标 HPC 上取得第一批经过独立 QC 的 QM 证据”。执行前的 P0 环境审计表明：

- 本执行环境**没有**任何可用的 Slurm/PBS 客户端；
- **没有** `PHASE26_*` / `SLURM*` / `PBS*` 环境变量，**没有** allocation、account、partition；
- 唯一 SSH 别名指向本机虚拟机名，`ssh` 无法解析，**没有**已授权的 HPC 登录节点；
- 本机**没有** CP2K 可执行文件；WSL1 仅有 `cp2k-libs` 与 `mbx` 等目录，`cp2k` 不在 PATH；
- 本机 8 逻辑核 / 15.8 GB RAM，执行时可用 **7.2 GB**，低于 46 原子 300 Ry 约 **11.9 GB** 的需求；
- 用户未对本阶段远程计算作出授权。

因此按任务书第九节执行**路径 B**：不提交任何作业，不伪造 fingerprint，不生成任何 250/300 Ry 结果，不把本地运行冒充目标集群运行。
Phase 26 的工程交付与科学门控保持原状，Phase 27 完成的是**环境审计、部署演练与门控不可绕过性验证**。

## 2. P0 目标环境核验

### 2.1 逐项探测结果

| 参数 | 探测方式 | 结果 | 状态 |
|---|---|---|---|
| HPC cluster identity | SSH 别名解析 + 连接探测 | 仅 `Hiyomi-Kuro-Ubuntu2404`（本机虚拟机名），`Could not resolve hostname` | NOT_AVAILABLE |
| Scheduler | `Get-Command sbatch/squeue/scancel/sinfo/sacct/qsub/qstat` | 7/7 全部 ABSENT | NOT_AVAILABLE |
| Account / allocation | 环境变量与本地配置 | 无 `PHASE26_ACCOUNT`，无 allocation 记录 | NOT_AVAILABLE |
| Partition / queue | 调度器查询 | 无调度器可查询 | NOT_AVAILABLE |
| CPU / 内存 / walltime | 本机 + 调度器政策 | 本机 8 逻辑核、15.8 GB、可用 7.2 GB；目标集群政策不可知 | NOT_AVAILABLE |
| CP2K binary | `Get-Command cp2k`；WSL `command -v cp2k` | Windows 无；WSL1 `/opt` 仅有 `cp2k-libs` 等目录，无 `cp2k` 可执行 | NOT_AVAILABLE |
| CP2K version / revision | 需目标 binary | 无 binary，无法取得 | NOT_AVAILABLE |
| Binary SHA256 | 需目标 binary | 无法计算 | NOT_AVAILABLE |
| Data directory | 需目标安装 | 无法取得 | NOT_AVAILABLE |
| 四个 data 文件 SHA256 | 需 `BASIS_MOLOPT`、`BASIS_MOLOPT_UCL`、`GTH_POTENTIALS`、`dftd3.dat` | 无法取得 | NOT_AVAILABLE |
| Python | `python --version`；`py -3.12 --version` | 默认 3.8.10；3.12.10 可由 `py -3.12` 调用 | PARTIAL（本地满足） |
| 远程计算授权 | 任务书与用户会话 | 未授权 | NOT_GRANTED |

### 2.2 环境变量核验

| 变量 | 状态 |
|---|---|
| `PHASE26_CP2K_BIN` | 未设置 |
| `PHASE26_CP2K_DATA_DIR` | 未设置 |
| `PHASE26_OMP_THREADS` | 未设置 |
| `PHASE26_PYTHON` | 未设置 |
| `PHASE26_CLUSTER_ID` | 未设置 |
| `PHASE26_ACCOUNT` | 未设置 |
| `PHASE26_PARTITION` | 未设置 |
| `PHASE26_ALLOCATED_MEMORY` | 未设置 |
| `PHASE26_WALLTIME` | 未设置 |
| `PHASE26_ALLOCATED_CPUS` | 未设置 |
| `CP2K_MODE` | 未设置 |

未通过手写变量伪造 job-bound 证据；`setup_env.sh` 中缺失值保持为空，由作业内 preflight fail closed。

### 2.3 凭据安全

- 只读取了 SSH 配置中的 `Host`/`HostName` 等非秘密字段，用于判断是否存在目标登录节点；
- 未读取、复制、记录任何私钥、密码、token 或认证文件；
- 仓库、bundle、日志与本报告均不含秘密信息；
- 本机 `~/.ssh` 中无 `id_rsa` / `id_ed25519`，`ssh-agent` 服务为 `Stopped/Disabled`。

## 3. Phase 26 bundle 部署演练

### 3.1 独立验证

```text
py -3.12 00_项目管理/Phase26_HPC_submission_bundle/scripts/phase26_verify_bundle.py --bundle .
→ ok: true, problems: [], n_files: 19
→ manifest_sha256 7cc0cb35dc29befa48da85aa904f5e1e0aed99f7115b30fe3521edb6abd20891
→ criteria sha cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac (matches_phase22=true)
```

新记录：`00_项目管理/Phase27_bundle_verification.json`（本阶段真实调用，非快照复制）。

### 3.2 无提交 dry-run（smoke）

```text
py -3.12 scripts/submit_phase26.py --bundle . --group smoke_test
[dry-run] script …/jobs/smoke_water_dimer.slurm (sha256 f952d0de…eedb5)
[dry-run] sbatch --parsable '…/jobs/smoke_water_dimer.slurm'
[dry-run] 1 job(s) would be submitted (max_concurrent=1, heavy=0); no scheduler was called
```

| 检查项 | 结果 |
|---|---|
| 指令形式 | `sbatch --parsable <script>`，argv-only（无 `shell=True`、无 `--wrap`） |
| 路径 | 脚本与输入均为绝对路径；发布路径不含空格 |
| 输入 SHA | 渲染时按 manifest 校验，smoke `6cb8ae02…b77ff` |
| PROJECT | `phase26_smoke_water_dimer`，与输入 basename 不同 |
| run_dir | `runs/smoke_water_dimer`（相对 bundle） |
| 资源 | 8 threads / 4G / 01:00:00 / 6 原子 |
| OMP threads | 由 `PHASE26_OMP_THREADS` 传入，未硬编码 |
| 调度器调用 | 无（dry-run 明确不调用） |
| 旧运行产物 | 提交前无 `runs/smoke_water_dimer/*` 运行文件 |

随后把 dry-run 生成的 `jobs/`、`runs/`、`scripts/__pycache__/` 移入 `.tmp/runs/2026-12-12/phase27/bundle_dryrun_artifacts/`，发布目录恢复为 Git 干净状态（`git status` 仅剩历史未跟踪 Zeo++ 源码树）。

### 3.3 门控不可绕过性演练

在 `.tmp/runs/2026-12-12/phase27/rehearsal_bundle/` 副本上执行，不触碰发布目录：

| 演练 | 结果 |
|---|---|
| 无证据晋级 `force250_reference` | 拒绝：`evidence missing`，manifest 仍 `WAIT_SMOKE_QC` |
| 手写 `PASS` + `TARGET_CLUSTER` 字符串 | 拒绝：`WRONG_SCHEMA:None; PATHS_MISSING` |
| 用伪造 QC 冻结 fingerprint | 拒绝：`smoke QC field missing: input`，文件仍 `PENDING_TARGET_BUILD` |
| 未列文件注入 `scripts/`、`inputs/` | 拒绝：`UNLISTED_FILE` |
| 篡改已登记输入 | 拒绝：`SHA_MISMATCH` + `BYTES_MISMATCH` + `INPUT_SHA_MISMATCH` |

结论：在无真实目标证据的情况下，晋级链与指纹链均无法被文本伪造绕过。

## 4. 未执行的计算与科学状态

| 作业 | manifest 状态 | 真实运行 | scheduler job ID | 科学状态 |
|---|---|---|---|---|
| `smoke_water_dimer` | `READY` | 否 | 无 | `NOT_RUN` |
| `force250_reference` | `WAIT_SMOKE_QC` | 否 | 无 | `NOT_RUN` |
| `force300` | `WAIT_FORCE_QC` | 否 | 无 | `NOT_RUN` |
| 250/300 cutoff 比较 | 未启动 | 否 | 无 | `NOT_RUN` |
| optimizer screen（Phase 28） | 未注册 | 否 | 无 | `NOT_RUN` |

- 没有 `preflight.json`、`.out`、`.resources`、`.exit_code` 产生于任何计算节点；
- 没有 FROZEN fingerprint；没有 250 Ry 或 300 Ry 能量/受力；
- 没有 cutoff QC，因此**不得**进入 Phase 28 的四优化器筛选。

## 5. 资源可行性判断（为什么不能用本地替代）

| 项目 | 数值 | 说明 |
|---|---|---|
| 46 原子 300 Ry 历史峰值需求 | ≈11.9 GB | Phase 22/24 记录（含安全余量） |
| 本机总内存 | 15.8 GB | 8 逻辑核 |
| 执行时可用内存 | 7.2 GB | 明显不足 |
| 本机 CP2K | 无 PATH 可执行；WSL1 仅库 | 无法承担 46 原子作业 |

即使本机可运行，也只能产生 `LOCAL_REFERENCE_BUILD` 证据：Phase 26 门控明确禁止其提升 46 原子作业，也不得作为目标 build fingerprint 来源。因此不存在“本地替代目标集群”的合法路径。

## 6. 门控矩阵（Phase 27 结束时）

| 门控 | 状态 | 依据 |
|---|---|---|
| A. T1 结构化学审核 | `BLOCKED` | 11 项仍 `PENDING`，无 reviewer/date/signature |
| B. UPA QM | `PARTIAL` | 仅有工程链；无真实 46 原子运行 |
| C. UPA 力场 | `PARTIAL` | GAFF2/AM1-BCC 历史状态未变；C16/C17 `ATOMTYPE_UNVERIFIED` |
| D. DFT 方法 | `PARTIAL` | 输入配对与 QC 已实现；250/300 均未运行 |
| E1. 作业包/提交基础设施 | `PASS` | bundle 独立验证 `ok=true`；argv-only；fail closed |
| E2. 目标集群 smoke QC | `NOT_VERIFIED` | 无目标 HPC，无真实 smoke |
| F. 局部 QM / E_int | `BLOCKED` | T1 未批准；无 host/guest/complex 运行 |
| G. 交叉力场 | `NO_GO` | 无 UPA–Zr₆ 交叉项证据 |
| H. 生产 MD/PMF/GCMC | `NO_GO` | 前置门控未满足 |

**总体**：`CONDITIONAL_GO`；阶段状态 `BLOCKED_EXTERNAL_PREREQUISITE`（仅允许方法学与工程推进）。

## 7. 阻断原因与解除条件

阻断根因只有一类：**外部前置条件缺失**，不是代码或方法缺陷。

解除需要用户提供并授权（逐项清单见 `00_项目管理/Phase27_HPC用户输入清单.md`）：

1. 可用且已授权的目标登录节点（SSH 别名或主机名，**不要**提供密码/私钥）；
2. 调度器类型（Slurm/PBS）与真实 account、partition/queue、allocation；
3. 实际可分配的 CPU、内存、walltime；
4. CP2K 可执行文件绝对路径、版本、源码 revision、data 目录；
5. 迁移到 HPC 的部署目录（**不得含空格**）；
6. 明确授权：smoke、250 Ry、300 Ry（以及必要时 350/400 Ry）逐级提交。

获得上述条件后，按 Phase 26 bundle README 的强制顺序执行；本报告第 8 节给出浓缩序列。

## 8. HPC 到位后的执行序列（不在本阶段执行）

```text
1) 同步 bundle 到目标（目录无空格）→ verify_bundle.py --bundle . 必须 ok=true
2) dry-run smoke → 检查 argv/路径/SHA/PROJECT/资源
3) 提交 smoke → 取回完整运行目录（.inp/.out/.resources/.exit_code/preflight.json/preflight.log/.jobmeta.json/accounting）
4) 本地 phase26_hpc_gate.py smoke-qc + validate，必须 PASS 且 scope=TARGET_CLUSTER
5) phase26_fingerprint.py freeze → status=FROZEN
6) phase26_promote.py 晋级 force250_reference → 同步控制文件 → 重新 verify → 提交 250 Ry
7) phase26_force_run_qc.py qc --expected-cutoff 250 → PASS 才继续
8) 晋级 force300 → 提交 → 独立 QC
9) phase26_force_compare.py compare + qc → 冻结判据 PASS/FAIL
10) PASS 才登记 Phase 28 四优化器筛选
```

任何一步未通过，保持当前状态并停止，不得跨级提交。

## 9. 合规声明

本阶段：

- 未提交、未排队、未伪造任何远程作业；
- 未生成任何 250/300 Ry 能量或受力数值；
- 未把登录节点（本机）preflight 当目标证据；
- 未手写、未编辑 `target_build_fingerprint.json`；
- 未修改 Phase 22 冻结判据、未修改 bundle 输入与脚本；
- 未修改、未重写 Phase 14–26 历史报告与 SHA 清单；
- 未执行 `git reset`、强制覆盖、未授权 commit 或 push。
