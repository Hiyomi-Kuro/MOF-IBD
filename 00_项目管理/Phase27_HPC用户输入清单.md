# Phase 27 HPC 用户输入清单

- 阶段：Phase 27（2026-12-12）
- 用途：解除 `BLOCKED_EXTERNAL_PREREQUISITE` 所需的最小输入
- 安全要求：**不要**把密码、私钥、token、2FA 备份码、Kerberos keytab 写入本文件、仓库、bundle 或任何执行报告。
  只需提供 SSH 别名（或主机名）和授权声明；认证由用户本机的 ssh-agent / 已授权密钥完成。

填写方式：把本文件另存为 `Phase27_HPC用户输入清单_已填写.md`，或在会话中逐条回复。
表中“示例”仅说明格式，不是本项目可用值。

## 1. 连接与授权

| 字段 | 用户填写 | 示例 |
|---|---|---|
| SSH 别名（`~/.ssh/config` 中的 Host）或登录主机名 | | `mycluster-login` |
| 登录用户（如允许记录） | | `alice` |
| 是否已在用户本机完成密钥/2FA 登录测试 | | `是` |
| 是否授权本代理在目标集群提交计算作业 | | `是，授权 smoke/250/300` |
| 授权范围（逐项勾选） | | `smoke`、`250 Ry`、`300 Ry`、（可选）`350/400 Ry` |
| 是否允许读取目标集群上的 CP2K 版本与 data 文件 SHA | | `是` |

## 2. 调度器与资源

| 字段 | 用户填写 | 示例 |
|---|---|---|
| 调度器类型 | | `Slurm` 或 `PBS` |
| Account / allocation ID | | `proj-12345` |
| Partition / queue 名称 | | `cpu` / `batch` |
| 单作业可用 CPU 核数 | | `8` |
| 单作业内存上限（GB） | | `24` |
| 单作业 walltime 上限 | | `48:00:00` |
| 节点总内存（GB，用于并发判断） | | `128` |
| 是否允许 46 原子作业以并发 1 串行运行 | | `是` |
| 队列是否有提交数量/时长限制 | | `无` / 说明 |

> 说明：Phase 26 manifest 的 250 Ry / 300 Ry 资源请求为 **8 threads、24 G、48 h**。
> 若集群上限低于该值，请明确说明；**不得**通过修改输入或降低方法学要求来适配，需要重新评估资源方案。

## 3. CP2K 与数据

| 字段 | 用户填写 | 示例 |
|---|---|---|
| CP2K 可执行文件绝对路径 | | `/opt/cp2k/bin/cp2k.psmp` |
| 可执行文件权限（可执行？） | | `是` |
| CP2K 版本（`--version`） | | `CP2K version 2026.2` |
| 源码 revision / git describe | | `v2026.2` |
| 是否允许对 binary 计算 SHA-256 | | `是` |
| data 目录绝对路径 | | `/opt/cp2k/data` |
| 四个 data 文件是否齐全 | | `BASIS_MOLOPT`、`BASIS_MOLOPT_UCL`、`GTH_POTENTIALS`、`dftd3.dat` |
| 是否允许对四个 data 文件计算 SHA-256 | | `是` |
| MPI / OpenMP 运行方式 | | `srun` / `mpirun -np 8` / 纯 OMP |
| 作业内是否可运行 `python3` | | `是`，版本 `3.12.x` |

> Python 要求：bundle 内 preflight、资源解析、单帧提取脚本需要 Python 3。
> 项目验证过的版本是 **3.12.x**；若集群仅有 3.6–3.11，请说明，需先做兼容性验证，不能默认视为兼容。

## 4. 部署与传输

| 字段 | 用户填写 | 示例 |
|---|---|---|
| HPC 上的部署根目录（**不得含空格**） | | `/scratch/alice/mof_ibd_phase26_bundle` |
| 传输方式偏好 | | `rsync` / `scp` / 共享盘 |
| 是否允许代理创建该目录 | | `是` |
| 运行结果取回路径（本地） | | 由项目决定 |
| 是否有出网限制（影响 pip/conda） | | `无` |

## 5. 结果与证据约定

| 约定 | 需确认 |
|---|---|
| 保留原始 `.inp`/`.out`/`.resources`/`.exit_code`/`preflight.json`/`preflight.log`/`.jobmeta.json`/scheduler accounting，不裁剪、不挑选 | `同意` |
| 运行目录不得覆盖；重复运行使用新的 run 目录 | `同意` |
| 本地负责独立 QC 与 promotion，HPC 保留原始文件 | `同意` |
| promotion 后只同步控制文件（`job_manifest.csv`、`SHA256SUMS.csv`、`target_build_fingerprint.json`、`promotion_log.jsonl`） | `同意` |
| 失败作业同样保留原始输出并登记 | `同意` |

## 6. 授权声明模板

```text
我确认：
1. 上述连接与资源配置真实可用；
2. 授权在 <集群标识> 上以 <account> / <partition> 提交 Phase 27 的
   [ ] smoke  [ ] 250 Ry  [ ] 300 Ry  [ ] （可选）350/400 Ry 作业；
3. 未在仓库、bundle 或文档中存放任何密码、私钥或 token；
4. 理解并接受：在 smoke QC、fingerprint、250 Ry QC、300 Ry QC、
   cutoff comparison QC 全部通过之前，Phase 27 不得宣称得到 QM 结论。

签名（姓名）：________    日期（UTC）：________
```

## 7. 收到输入后的处理顺序

1. 核验 HEAD 仍为 `782d4b7`（或审计其后的新提交）；
2. 重新执行 `phase26_verify_bundle.py`，确认 `ok=true`；
3. 按 `Phase27_目标HPC部署与真实DFT验证报告.md` 第 8 节顺序执行；
4. 每一关独立 QC 通过后才晋级，禁止批量跨级提交；
5. 全部通过后，Phase 28 才获得 `PHASE28_UPA_OPTIMIZER_SCREEN_READY` 准入。

## 8. 当前阻断清单（未提供即无法继续）

- [ ] 可解析、可认证的目标登录节点
- [ ] 调度器类型
- [ ] account / allocation
- [ ] partition / queue
- [ ] CPU / 内存 / walltime 实际可用值
- [ ] CP2K binary 绝对路径、版本、revision、SHA-256
- [ ] data 目录与四个 data 文件 SHA-256
- [ ] 目标端 Python 版本
- [ ] 明确的远程计算授权（按作业级别）
