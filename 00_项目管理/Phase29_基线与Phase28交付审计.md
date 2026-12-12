# Phase 29 基线与 Phase 28 交付审计

- 阶段：Phase 29（2026-12-12 起）
- 唯一基线：`a897056ce5aea6a4ad568dc45edde9e57e89be51`（短 SHA `a897056`，Phase 28 发布提交）
- 上一阶段：Phase 28（执行基线 `4148272`，发布提交 `a897056`）
- 审计性质：只读核验；本阶段未修改历史报告、历史 SHA 清单、Phase 22 冻结判据或 Phase 28 bundle
- 审计结论：基线一致；`a897056` 的全部内容就是 Phase 28 交付本身，没有未知外部提交；工作区除受保护的历史未跟踪 Zeo++ 源码树外无改动；Phase 28 的物理证据状态（0 作业、0 QM 数据、PENDING fingerprint）未被本阶段改写

## 1. 基线与版本关系

| 项目 | 值 | 说明 |
|---|---|---|
| Phase 29 实际基线 HEAD | `a897056ce5aea6a4ad568dc45edde9e57e89be51` | 执行时 `git rev-parse HEAD` |
| `origin/main` | `a897056ce5aea6a4ad568dc45edde9e57e89be51` | 与 HEAD 相同；远程未前进 |
| 提交时间 | 2026-12-12 20:00:00 +0800 | Phase 28 交付提交 |
| 工作区（开始时） | 仅 1 项历史未跟踪目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` | 与 Phase 26/27/28 记录一致；未删除、未移动、未归档 |
| Phase 28 执行基线 | `4148272` | 历史执行起点，不是当前仓库状态 |
| Phase 28 发布提交 | `a897056` | Phase 29 执行基线 |
| Phase 27 发布提交 | `4148272` | Phase 28 执行基线 |
| 本阶段 Git 操作 | 无 commit / push / reset / clean / checkout | 任务书禁止，未执行 |

`git log --oneline` 前 5 位：`a897056` → `4148272` → `782d4b7` → `d9756c8` → `e0f497f`。

## 2. `a897056` 相对 `4148272` 的差异审计

`git diff --name-status 4148272..a897056` 共 71 项，全部为 Phase 28 交付：

- 新增 `00_项目管理/Phase28_HPC_submission_bundle/`（20 个静态文件 + 3 个冻结输入）；
- 新增 Phase 28 执行报告、基线审计、HPC 接入报告、门控矩阵、缺陷审计、bundle 验证记录、fingerprint 指针、新增/修改 SHA 台账、清理归档账本；
- 新增 `03_UPA分子研究/Phase28_UPA_Neutral_DFT优化报告.md` 与 `04_MOF_MCOF/Phase28_QM_master_run_summary.csv/json`；
- 修改 15 个 `07_科研代码/scripts/phase26_*.py`（F28-02 BOM 容忍），新增 5 个 `phase28_*` 脚本与 5 个 Phase 28 测试；
- 修改 `AGENTS.md`、`README.md`、`00_项目管理/研究资料导航_2026-10-27.md`（阶段状态同步）。

未发现任何与 Phase 28 交付无关的提交、外部合并或用户改动。`a897056` 不是“新的科研阶段”，而是 Phase 28 的发布快照。

## 3. Phase 28 交付独立核验

| 项目 | 结果 |
|---|---|
| Phase 28 执行报告 | 存在；结论为路径 B、`BLOCKED_EXTERNAL_PREREQUISITE`、0 作业 |
| Phase 28 bundle 严格验证 | 本阶段重新运行：`ok=true`、`problems=[]`、20 静态文件、3 作业 |
| manifest SHA | `c2a3385cd4ef3b1aff3337e1491394198fe73de96f77d0091a6c923844606ab6`，与 Phase 28 记录一致 |
| 判据 SHA | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`，与 Phase 22 一致 |
| 运行产物 | `runtime_artifacts_tolerated=[]`；无 `runs/`、`jobs/`、`qc/`、`__pycache__/` |
| 生成脚本 | 6 个（3 作业 × Slurm/PBS），每个渲染两次逐字节一致 |
| 三个冻结输入 | SHA 与 Phase 26 manifest 一致；未变化 |
| Phase 28 主登记表 | 3 行，`n_executed=0`、`n_with_qm_energy=0`、`n_with_geometry_evidence=0`；本阶段未改写 |
| fingerprint | `PENDING_TARGET_BUILD`；本阶段未改写 |

完整机器可读记录：`.tmp/runs/2026-12-12/phase29/bundle_verify.json`（本阶段实时生成，不是快照复制）。该文件位于 `.tmp`，不属于发布 bundle。

## 4. 历史证据只读校验（Phase 14–28）

使用只读校验器 `07_科研代码/scripts/phase19_verify_manifests.py`，逐份清单校验，**不重写任何清单**：

| 清单 | 行数 | missing | changed | doc 快照 |
|---|---:|---:|---:|---:|
| Phase 14 | 66 | 0 | 0 | 2 |
| Phase 15（RASPA 冻结） | 7 | 0 | 0 | 0 |
| Phase 15 | 214 | 0 | 0 | 0 |
| Phase 16 | 157 | 0 | 0 | 3 |
| Phase 17 | 167 | 0 | 0 | 3 |
| Phase 18 | 145 | 0 | 0 | 3 |
| Phase 19 | 193 | 0 | **1** | 3 |
| Phase 20 | 184 | 0 | 0 | 0 |
| Phase 21 | 268 | 0 | 0 | 0 |
| Phase 22 | 124 | 0 | 0 | 0 |
| Phase 23 | 54 | 0 | 0 | 0 |
| Phase 24 | 73 | 0 | 0 | 0 |
| Phase 25 | 64 | 0 | 0 | 3 |
| Phase 26 | 78 | 0 | **15** | 0 |
| Phase 27 | 7 | 0 | 0 | 0 |
| Phase 28（新增文件） | 49 | 0 | 0 | 0 |
| Phase 28（修改文件台账） | 15 | 0 | 0 | 0 |
| **合计** | **1865** | **0** | **16** | 17 |

两类 `changed` 都是历史已登记、非本阶段引入：

1. **Phase 19 的 1 条**：`07_科研代码/tests/test_phase19_collector.py`，Phase 19 任务书要求修复路径乱码，Phase 20–29 一贯登记。
2. **Phase 26 的 15 条**：Phase 28 F28-02 受控修改，逐文件旧/新 SHA 见 `00_项目管理/Phase28_修改文件SHA256.csv`。

历史清单文件本身字节未改动；Phase 26 bundle 内同名脚本字节未改动。Phase 28 新增/修改台账在本阶段复核中 `missing=0`、`changed=0`。

## 5. 环境再核验（只读）

详见 `Phase29_目标HPC环境审计与阻断报告.md`。摘要：

| 检查项 | 本阶段实测 | 与 Phase 28 差异 |
|---|---|---|
| 调度器客户端 | `sbatch/squeue/scancel/sacct/qsub/qstat/qdel` 全部缺失；WSL1 `phase13-ubuntu` 内也没有 | 无变化 |
| `PHASE26_*` / `PHASE28_*` / `SLURM*` / `PBS*` 环境变量 | 全部未设置 | 无变化 |
| SSH Host | 仅 `Hiyomi-Kuro-Ubuntu2404`，`getaddrinfo failed` | 无变化 |
| SSH 私钥 / agent | `~/.ssh` 无 `id_*`；`ssh-agent` Stopped | 无变化 |
| CP2K 可执行文件 | Windows PATH 5 个候选名全部缺失；WSL1 仅有 `/opt/cp2k-libs/libint2.so.3`，无 `cp2k*` binary | 无变化（Phase 28 已记录本机无 CP2K） |
| data 目录与四个 data 文件 | 本机未找到；目标端不存在 | 无变化 |
| 本机 CPU / 内存 | 4 核 / 8 逻辑线程；15.8 GB 总内存，探测时可用 **5.50 GB** | 可用内存比 Phase 28 的 6.02 GB 更低 |
| 46 原子 300 Ry 需求 | ≈11.9 GB | 不满足 |
| 目标端 Python 3.12 | 无目标端；本机 `py -3.12` = 3.12.10 | 无变化 |
| MPI | Windows Microsoft MPI `mpiexec` 存在；无 CP2K 构建；目标端未知 | 无变化 |
| allocation / account / partition | 无 | 无变化 |
| 作业级远程授权 | 无（用户未提供 smoke / 250 / 300 / screen / WFN / s1–s4 任一授权） | 无变化 |

未读取、复制或记录任何密码、私钥、token 或 2FA 备份码。

## 6. 审计结论

1. 基线 `a897056` 与 `origin/main` 一致；该提交就是 Phase 28 交付，没有未知外部变化。
2. 工作区仅有受保护的历史未跟踪 Zeo++ 源码树；本阶段未触碰。
3. Phase 14–28 历史清单 1865 行，`missing=0`、`changed=16`（全部为历史已登记的 Phase 19 与 Phase 26 受控修改）。
4. Phase 28 bundle 独立验证仍为 `ok=true`、`problems=[]`、严格发布态；本阶段没有修改 bundle。
5. 目标 HPC、调度器、allocation、CP2K binary/data 与作业级授权仍全部缺失，真实科研计算继续被外部前置条件阻断。
