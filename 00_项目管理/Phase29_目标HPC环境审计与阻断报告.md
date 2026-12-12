# Phase 29 目标 HPC 环境审计与阻断报告

- 阶段：Phase 29（2026-12-12）
- 审计时间：2026-12-12T12:19Z 前后（本机 UTC）
- 审计性质：只读环境探测；未提交作业、未安装软件、未修改方法学
- 结论：**目标 HPC 不可用，执行路径 B**
- 阶段状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 远程作业：**0**；真实 QM 数据：**0 条**；fingerprint：`PENDING_TARGET_BUILD`

## 1. 判定

Phase 29 的 P1 要求先确认“用户是否已经提供新的真实 HPC 环境”。本阶段逐项实测后确认：**没有**。

因此按任务书 P1.3 立即停止真实计算路径，不进入 P2–P5；只执行只读验证（Phase 28 bundle 独立验证、历史 SHA 清单只读校验、portability、workspace navigation），并形成本阻断报告。

本阶段没有：

- 安装或编译替代 CP2K；
- 使用本机计算冒充 `TARGET_CLUSTER`；
- 创建 fingerprint、scheduler job ID 或运行目录；
- 提交任何作业；
- 把任何 `NOT_RUN` 改成 `PASS`；
- 降低 cutoff、缩小分子、降低基组或修改计算方法。

## 2. P1.1 十一项环境检查

| # | 检查项 | 实测结果（2026-12-12） | 判定 |
|---:|---|---|---|
| 1 | SSH Host 可解析 | `~/.ssh/config` 仅有 `Host Hiyomi-Kuro-Ubuntu2404`（`HostName` 同名）；`ssh Hiyomi-Kuro-Ubuntu2404` 返回 `Could not resolve hostname` | **不可用** |
| 2 | ssh-agent / 密钥认证 | `~/.ssh` 仅有 `authorized_keys.txt`（98 B）与 `config`，无 `id_*` 私钥；`ssh-agent` 服务 Stopped | **无可用认证** |
| 3 | Slurm / PBS | Windows PATH 上 `sbatch/squeue/scancel/sacct/qsub/qstat/qdel` 全部缺失；WSL1 `phase13-ubuntu` 内同样无这些命令 | **无调度器客户端** |
| 4 | account / allocation | 无 `PHASE26_*`、`PHASE28_*`、`SLURM*`、`PBS*` 环境变量；无配置文件；用户未提供 | **缺失** |
| 5 | partition / queue | 无 | **缺失** |
| 6 | CPU / 内存 / walltime | 目标集群未知；本机 4 核 / 8 逻辑线程、15.8 GB 总内存、探测时可用 5.50 GB；冻结请求为 46 原子 8 threads / 24 GB / 48 h | **无法满足，目标端无法判定** |
| 7 | CP2K binary 存在且可执行 | Windows PATH 上 `cp2k/cp2k.psmp/cp2k.popt/cp2k.ssmp/cp2k.sopt` 全部缺失；WSL1 `/opt/cp2k-libs` 只有 `libint2.so.3`，无 `cp2k*` binary | **不可用** |
| 8 | CP2K version / revision / binary SHA-256 | 无 binary，无法取得 | **缺失** |
| 9 | 四个 data 文件 | `BASIS_MOLOPT`、`BASIS_MOLOPT_UCL`、`GTH_POTENTIALS`、`dftd3.dat` 在本机未找到；无目标端路径，无法计算 SHA | **缺失** |
| 10 | 目标端 Python | 无目标端；本机 `py -3.12` = 3.12.10（Python 3.8.10 也在 PATH，但项目要求 3.12） | **目标端无法验证** |
| 11 | MPI / OpenMP | Windows 有 Microsoft MPI `mpiexec`；无 CP2K 构建；目标端未知 | **无法验证** |

### 2.1 冻结资源请求未被满足

| 作业 | CPU | 内存 | Walltime | 本次判定 |
|---|---:|---:|---:|---|
| smoke | 8 threads | 4 GB | 1 h | 无法验证（无目标端） |
| 46 原子 QM | 8 threads | 24 GB | 48 h | 无法验证；本机可用 5.50 GB < 约 11.9 GB 需求 |

46 原子并发必须为 1；本阶段没有任何可提交队列，因此也不存在并发风险。

### 2.2 为什么不能用本机替代

1. 本机没有 CP2K binary，无法产生真实 SCF、受力、轨迹或 WFN。
2. 本机没有 Slurm/PBS，无法产生 job-bound preflight、scheduler job ID 或 accounting。
3. 46 原子 300 Ry 历史峰值约 10.1 GB，加 1.8 GB 安全余量约 11.9 GB；本机探测时可用 5.50 GB。
4. 任务书与 AGENTS.md 明确禁止把本地计算冒充目标集群、用登录节点 preflight 当目标证据、为适配硬件降低方法学要求。

## 3. P1.2 授权状态

**本任务书本身不构成远程计算提交授权。** 本阶段没有收到以下任何一项作业级授权：

| 授权项 | 状态 |
|---|---|
| smoke（6 原子） | 未授权 |
| 250 Ry reference | 未授权 |
| 300 Ry candidate | 未授权 |
| 350 Ry（仅 300 Ry FAIL 后） | 未授权 |
| 400 Ry（仅 350 Ry FAIL 后） | 未授权 |
| 四优化器 screen | 未授权 |
| 46 原子 WFN 验证 | 未授权 |
| s1 / s2 / s3 / s4 | 均未授权 |

也没有任何集群标识、account、partition 或部署目录可供绑定授权。一次授权不得自动扩展到其他作业；本阶段不存在可扩展的授权。

## 4. 只读验证结果（路径 B 允许的全部动作）

| 检查 | 命令/对象 | 结果 |
|---|---|---|
| Phase 28 bundle 独立验证 | `phase28_verify_bundle.py --bundle <Phase28 bundle>` | `ok=true`、`problems=[]`、20 静态文件、3 作业、`runtime_artifacts_tolerated=[]`、严格发布态 |
| bundle manifest SHA | 同上 | `c2a3385cd4ef3b1aff3337e1491394198fe73de96f77d0091a6c923844606ab6` |
| 判据 SHA | `force_criteria_pointer.json` | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`，与 Phase 22 一致 |
| 历史 SHA 清单 | `phase19_verify_manifests.py`（逐份，只读） | 1865 行，`missing=0`，`changed=16`（Phase 19 已登记 1 条 + Phase 26 F28-02 受控 15 条） |
| portability | `check_portability.py` | `PASS=11 WARN=0 FAIL=0`；扫描 353 个受维护代码/活动文档 |
| workspace navigation | `validate_workspace_navigation.py` | 566 条链接、0 issue；`.tmp` 6 条历史 warning（允许） |
| 全量回归 | `unittest discover` | 915 项：913 通过、2 跳过（82.098 s，退出码 0） |

以上结果证明工程与文档状态可复现，但**不构成任何科研结果**。

## 5. 明确未执行的动作

| 动作 | 状态 | 原因 |
|---|---|---|
| bundle 部署到目标集群 | `NOT_RUN` | 无目标集群 |
| `submit_phase28.py` dry-run（目标部署目录） | `NOT_RUN` | 路径 B 不做部署演练；Phase 28 已在发布 bundle 上验证 dry-run 无副作用 |
| smoke 提交 / QC | `NOT_RUN` | 无 HPC、无授权 |
| fingerprint freeze | `NOT_RUN` | 无 smoke QC |
| 250 Ry / 300 Ry（及 350/400） | `NOT_RUN` | 无 HPC、无授权 |
| cutoff force compare / QC | `NOT_RUN` | 两侧均未运行 |
| 四优化器注册 / 运行 / screen QC | `NOT_RUN` | 无 `PHASE28_UPA_OPTIMIZER_SCREEN_READY` |
| 46 原子 WFN 真实性验证 | `NOT_RUN` | 无 selected_candidate、无真实 WFN |
| s1–s4 生产续算 | `NOT_RUN` | 上游 8 项准入条件均未满足 |
| 本地 CP2K 替代计算 | **未执行，且禁止** | 本机无 CP2K，且不得冒充目标集群 |

## 6. 解除阻断所需的非敏感用户输入

唯一补件入口仍是 **`00_项目管理/Phase28_HPC用户输入清单.md`**（本阶段不新建重复清单，仅在该文件追加 Phase 29 复核记录）。需要用户提供：

1. 可解析、可用用户既有密钥/agent 认证的 SSH Host（不要提供私钥内容）；
2. 调度器类型（Slurm/PBS）与登录节点上的客户端可用性；
3. account / allocation ID、partition / queue；
4. 单作业 CPU、内存、walltime 与节点总内存；
5. CP2K binary 绝对路径、`--version`、source revision、binary SHA-256；
6. data 目录绝对路径与四个 data 文件的 SHA-256；
7. 目标端 Python 版本（项目基线 3.12.x，其他版本须先做兼容性验证）；
8. MPI / OpenMP 方式；
9. 部署根目录（不得含空格）与结果取回方式；
10. 按作业级别逐项授权：smoke / 250 / 300 /（350、400）/ screen / WFN / s1 / s2 / s3 / s4。

不允许把密码、私钥、token、2FA 备份码写入仓库、bundle 或日志；认证由用户本机已授权的 ssh-agent / 密钥完成。

## 7. 阻断结论

```text
Phase 29 执行路径：B
目标 HPC：不可用
调度器：不存在
allocation / partition：不存在
CP2K binary / data：不存在
作业级授权：不存在
远程作业：0
真实 QM 数据：0
fingerprint：PENDING_TARGET_BUILD
阶段状态：BLOCKED_EXTERNAL_PREREQUISITE
```

在用户补齐上述输入并按作业逐项授权前，Phase 29 不得进入 P2–P5，任何 UPA QM 能量、几何、WFN 验证或收敛结论都必须标记为不存在。
