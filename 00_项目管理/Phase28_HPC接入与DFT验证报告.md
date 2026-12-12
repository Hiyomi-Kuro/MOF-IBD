# Phase 28 HPC 接入与真实 DFT 验证报告

- 阶段：Phase 28（2026-12-12）
- 执行路径：**B（目标 HPC 不可用）**
- 阶段状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 远程作业：**0**；真实 QM 数据：**0 条**；冻结 fingerprint：**否**
- 本报告只记录实际观测，不包含任何推测的集群参数

## 1. 结论

目标 HPC、调度器、allocation、partition、CP2K binary/data 与用户作业级授权在 2026-12-12 仍然全部缺失。
因此 Phase 28 **没有**执行 smoke、250 Ry、300 Ry、cutoff 比较或四优化器筛选，也**没有**生成 `TARGET_CLUSTER` 证据或冻结 fingerprint。

本阶段完成的是可以脱离 HPC 完成的全部工程工作：F27-01/F27-02 修复、Phase 28 独立 bundle 重建、严格发布态验证、BOM 与 dry-run 回归测试、全量测试与交付文档。

## 2. 环境核验（只读，2026-12-12）

| # | 检查项 | 实测结果 | 判定 |
|---:|---|---|---|
| 1 | SSH 登录节点解析 | `Hiyomi-Kuro-Ubuntu2404` → `getaddrinfo failed` | 不可用 |
| 2 | SSH 认证 | `~/.ssh` 无 `id_*` 私钥；`ssh-agent` Stopped/Disabled | 无可用认证 |
| 3 | Slurm / PBS | `sbatch`、`squeue`、`scancel`、`sinfo`、`sacct`、`qsub`、`qstat`、`qdel`、`srun` 全部缺失 | 无调度器客户端 |
| 4 | account / allocation | 无（无环境变量、无配置文件、无用户提供值） | 缺失 |
| 5 | partition / queue | 无 | 缺失 |
| 6 | CPU 数量 | 本机 8 逻辑核；目标集群未知 | 无法判定 |
| 7 | 单作业内存上限 | 目标集群未知；本机 15.8 GB 总内存，当前可用 6.02 GB | 无法满足 46 原子 |
| 8 | walltime 上限 | 目标集群未知 | 无法判定 |
| 9 | 节点内存 / 并发 | 本机单节点；46 原子默认并发 1 已写入 bundle | 仅本机信息 |
| 10 | CP2K binary 绝对路径 | Windows PATH 上 `cp2k`/`cp2k.psmp`/`cp2k.popt`/`cp2k.ssmp`/`cp2k.sopt` 全部缺失 | 不可用 |
| 11 | CP2K 版本 | 无 binary，无法取得 | 缺失 |
| 12 | CP2K revision | 无 binary，无法取得 | 缺失 |
| 13 | binary SHA-256 | 无 binary，无法计算 | 缺失 |
| 14 | data 目录 | 无 | 缺失 |
| 15 | 四个 data 文件 | `BASIS_MOLOPT`、`BASIS_MOLOPT_UCL`、`GTH_POTENTIALS`、`dftd3.dat` 均无目标端路径，无法计算 SHA | 缺失 |
| 16 | 目标端 Python 3.12 | 无目标端；本机 `py -3.12` = 3.12.10 | 无法验证目标端 |
| 17 | MPI / OpenMP | 本机有 Microsoft MPI `mpiexec`；无 CP2K 构建；目标端未知 | 无法验证 |

WSL 变化：Phase 19 曾使用 WSL1 `Ubuntu` 内的 CP2K；本阶段 `wsl -l -v` 仅列出 `Ubuntu-24.04`（WSL2，Stopped）、`phase13-alpine`、`phase13-ubuntu`。
`Ubuntu-24.04` 内 `command -v cp2k` / `cp2k.psmp` 均为空，`/opt` 下无 CP2K。**本机已无任何可运行的 CP2K。**

## 3. 为什么不能在本机替代

1. 46 原子 300 Ry 的历史峰值约 10.1 GB，加 1.8 GB 安全余量约 **11.9 GB**；本机当前可用 6.02 GB。
2. 即使内存足够，本机也没有 CP2K binary，没有调度器，无法产生 job-bound preflight、scheduler job id 或 accounting。
3. 任务书与项目规范明确禁止把本地计算冒充目标集群、用登录节点 preflight 当目标证据、为适配硬件降低 cutoff 或方法学要求。
4. 因此本阶段不运行任何本地 CP2K 替代计算，也不生成任何 cutoff QC。

## 4. Phase 28 bundle

### 4.1 位置与静态验证

- 路径：`00_项目管理/Phase28_HPC_submission_bundle/`
- 自带验证器：`scripts/phase28_verify_bundle.py`
- 独立验证（在本阶段真实调用）：

```text
ok = true
problems = []
n_files = 20
n_jobs = 3
manifest_sha256 = c2a3385cd4ef3b1aff3337e1491394198fe73de96f77d0091a6c923844606ab6
declared_groups = smoke_test, force_reference, force_convergence,
                  optimizer_screen, optimizer_continuation, improper_C16
criteria.sha256 = cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac
criteria.matches_phase22 = true
runtime_artifacts_tolerated = []
strict_publication_state = true
generated scripts = 6 (3 jobs × Slurm/PBS), each rendered twice byte-identically
```

完整记录：`00_项目管理/Phase28_bundle_verification.json`（本阶段实时生成，不是快照复制）。

### 4.2 与 Phase 26 的关系

| 项目 | 处理 |
|---|---|
| 三个 `.inp` | **逐字节复制** Phase 26 bundle 的冻结输入，`input_sha256` 与 Phase 26 manifest 完全一致 |
| 证据 schema | 保持 `phase26_*` kind 与资源键，Phase 26 独立验证器继续有效 |
| 资源请求 | 不变：smoke 8 threads / 4G / 1 h；250/300 Ry 8 threads / 24G / 48 h |
| 判据 | `Phase22_force_criteria.json`，SHA 固定 `cff6a3b0…b64ac` |
| Phase 26 bundle | **0 字节修改** |

### 4.3 工程修复

- **F28-01 dry-run 无副作用**：默认只在内存渲染；`--emit-plan DIR` 必须指向 bundle 之外；`jobs/`、`runs/` 仅在 `--submit` 时创建；提交前验证 bundle 且拒绝已有运行态。
- **F28-02 BOM 容忍**：`phase28_evidence.py` + 15 个仓库级读取点；SHA 始终按原始字节。
- **严格发布态**：验证器默认把 `runs/`、`jobs/`、`qc/`、`__pycache__/`（包括空目录）判为失败；`--allow-runtime` 只用于运行后取证。
- **脚本确定性**：Slurm/PBS 各渲染两次，必须逐字节相同，SHA 记入验证记录。

### 4.4 已执行的 dry-run（无提交）

在发布 bundle 上执行：

```text
python3 scripts/submit_phase28.py --group smoke_test
[dry-run] script <bundle>/jobs/smoke_water_dimer.slurm
          (sha256 5dd036932b2c96872740f3c3e0dd3b6314f775668dc232a831252f0edcc8c0c6,
           rendered=in-memory only)
[dry-run] sbatch --parsable '<bundle>/jobs/smoke_water_dimer.slurm'
[dry-run] 1 job(s) would be submitted (max_concurrent=1, heavy=0);
          no scheduler was called and the bundle was not modified
```

- 执行后 `job_manifest.csv`、`SHA256SUMS.csv`、`target_build_fingerprint.json` 的 SHA 全部不变；
- `jobs/`、`runs/` 未创建；
- 严格验证器仍为 `ok=true`；
- `--emit-plan .tmp/runs/2026-12-12/phase28/dry_run/` 生成的脚本 SHA 与计划一致，发布目录不变。

## 5. 真实计算门控（未进入）

按任务书 P2/P3，只有以下链条全部成立才能宣称科研推进：

```text
真实 smoke → 独立 smoke QC (scope=TARGET_CLUSTER) → fingerprint FROZEN
→ 250 Ry run QC PASS → 300 Ry run QC PASS
→ cutoff force compare QC PASS → PHASE28_UPA_OPTIMIZER_SCREEN_READY
→ 四优化器真实运行 → screen QC PASS / NO_WINNER
```

本阶段实际状态：

| 环节 | 状态 | 证据 |
|---|---|---|
| smoke 提交 | `NOT_RUN` | 无 scheduler job id |
| smoke QC | `NOT_RUN` | 无 `.out` / `.resources` / `preflight.json` |
| fingerprint | `PENDING_TARGET_BUILD` | `Phase28_HPC_submission_bundle/target_build_fingerprint.json` |
| 250 Ry | `NOT_RUN` | manifest `WAIT_SMOKE_QC` |
| 300 Ry | `NOT_RUN` | manifest `WAIT_FORCE_QC` |
| cutoff QC | `NOT_RUN` | 无两侧 run QC |
| `PHASE28_UPA_OPTIMIZER_SCREEN_READY` | **未产生** | 前置未满足 |
| 四优化器 | `NOT_REGISTERED` / `NOT_RUN` | `optimizer_screen` 组 0 作业 |
| screen QC | `NOT_RUN` | 无候选输出 |

主登记表 `04_MOF_MCOF/Phase28_QM_master_run_summary.csv/json` 3 行，`n_executed=0`、`n_with_qm_energy=0`，所有真实运行字段为 `NOT_RUN`。

## 6. 用户提供下列条件后的强制顺序

> 不要把密码、私钥、token、2FA 备份码写入仓库或 bundle。认证由用户本机 ssh-agent / 已授权密钥完成。

1. 在目标集群部署 bundle（路径不得含空格）：

   ```bash
   rsync -a 00_项目管理/Phase28_HPC_submission_bundle/ <user>@<login>:<deploy_root>/
   cd <deploy_root>
   python3 scripts/phase28_verify_bundle.py --bundle .
   ```

   必须 `ok=true`、`runtime_artifacts_tolerated=[]`。

2. 配置环境（示例键名，值由用户提供）：

   ```bash
   export PHASE28_CP2K_BIN=/abs/path/cp2k.psmp
   export PHASE28_CP2K_DATA_DIR=/abs/path/data
   export PHASE28_CLUSTER_ID=<cluster-name>
   export PHASE28_ACCOUNT=<account>
   export PHASE28_PARTITION=<partition>
   export PHASE28_ALLOCATED_MEMORY=24G
   export PHASE28_WALLTIME=48:00:00
   export PHASE28_PYTHON=python3
   ```

3. 仍然只做 dry-run：

   ```bash
   python3 scripts/submit_phase28.py --group smoke_test
   ```

   检查 PROJECT、绝对路径、资源、argv；确认 bundle 未被修改。

4. 取得用户对 **smoke** 的明确授权后：

   ```bash
   python3 scripts/submit_phase28.py --group smoke_test --submit
   ```

5. 取回完整运行目录（不得裁剪、不得覆盖），本地执行：

   ```bash
   python3 07_科研代码/scripts/phase26_hpc_gate.py smoke-qc \
     --input <run>/<basename>.inp --job-id smoke_water_dimer \
     --preflight <run>/preflight.json --out qc/smoke_qc.json
   python3 07_科研代码/scripts/phase26_fingerprint.py freeze \
     --smoke-qc qc/smoke_qc.json --preflight <run>/preflight.json \
     --resources <run>/<basename>.resources \
     --out 00_项目管理/Phase28_HPC_submission_bundle/target_build_fingerprint.json
   python3 07_科研代码/scripts/phase26_promote.py \
     --bundle 00_项目管理/Phase28_HPC_submission_bundle \
     --job-id force250_reference --evidence qc/smoke_qc.json
   ```

6. 250 Ry：只在 fingerprint 为 `FROZEN` 且用户单独授权后提交；运行后执行 `phase26_force_run_qc.py qc`，QC PASS 才能晋级。
7. 300 Ry：同样单独授权、单独 QC；随后执行 `phase26_force_compare.py compare` 与 `qc`。
8. 300 Ry `FAIL` 时按 350 → 400 Ry 逐级评估，每一级都要重新注册、提交、独立 QC 与单独授权；400 Ry 仍 `FAIL` 则停止筛选，转入方法学重新评估。
9. 只有 cutoff QC `PASS` 才允许：

   ```text
   PHASE28_UPA_OPTIMIZER_SCREEN_READY
   ```

   随后用统一生成器构建四个 20 步输入（BFGS default / BFGS 0.10 / BFGS 0.05 / LBFGS），先做输入审计，再串行提交；分析后构建 `phase26_screen_qc`。
10. Phase 28 在真实 screen QC 后结束；s1–s4 生产续算与 46 原子 WFN 读取验证属于 Phase 29。

## 7. 仍然阻断的科学任务

- 目标集群 job-bound preflight、6 原子 smoke；
- FROZEN `target_build_fingerprint`；
- 46 原子 250 Ry reference 与独立 run QC；
- 46 原子 300 Ry candidate 与独立 run QC；
- 250/300（及必要时 350/400）Ry 逐原子受力比较与 cutoff QC；
- `PHASE28_UPA_OPTIMIZER_SCREEN_READY`；
- 四优化器真实筛选、screen QC、候选选择；
- 46 原子 WFN 读取验证、s1–s4 生产续算、收敛 UPA 几何；
- C16/C17 QM 参考、T1 人工签字、E_int/BSSE、生产 MD/PMF/GCMC；
- 湿实验。

## 8. 明确禁止（Phase 28 追加）

- 把本报告或 bundle 的 `READY` 状态写成“已提交/已获得结果”；
- 用本机 dry-run、脚本 SHA 或合成测试冒充目标集群证据；
- 因缺少 HPC 而手写或冻结 fingerprint；
- 把 `Phase27_bundle_verification.json` 当作 Phase 28 当前状态；
- 在 cutoff QC 未通过时宣布 `PHASE28_UPA_OPTIMIZER_SCREEN_READY`；
- 把 20 步筛选输出写成收敛几何；
- 把 `--allow-runtime` 审计过的副本重新发布。
