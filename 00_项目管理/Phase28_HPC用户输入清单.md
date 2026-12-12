# Phase 28 HPC 用户输入清单

- 阶段：Phase 28（2026-12-12）
- 用途：解除 `BLOCKED_EXTERNAL_PREREQUISITE`，进入真实 smoke / 250 / 300 / screen
- 安全要求：**不要**在本文件、仓库或 bundle 中写入密码、私钥、token、2FA 备份码、Kerberos keytab。
  只需提供 SSH 别名（或主机名）和授权声明；认证由用户本机 ssh-agent / 已授权密钥完成。

本清单是 Phase 27 清单的 Phase 28 增量版；未填写项不能由代理猜测。

## 1. 连接

| 字段 | 用户填写 | 示例（仅格式） |
|---|---|---|
| SSH 别名（`~/.ssh/config` Host）或登录主机名 | | `mycluster-login` |
| 登录用户（如允许记录） | | `alice` |
| 是否已在本机完成密钥/2FA 登录测试 | | `是` |
| 是否有出网限制（影响传输） | | `无` |

> 当前实测：`Hiyomi-Kuro-Ubuntu2404` 不可解析，`~/.ssh` 无 `id_*`，`ssh-agent` 已停止。该 Host 不是集群。

## 2. 调度器与资源

| 字段 | 用户填写 | Phase 26/28 冻结请求 |
|---|---|---|
| 调度器 | | Slurm 或 PBS |
| Account / allocation ID | | 需覆盖 250/300 与筛选 |
| Partition / queue | | 允许 CPU 作业 |
| 单作业 CPU 核数 | | ≥8 |
| 单作业内存 | | ≥24 GB |
| 单作业 walltime | | ≥48:00:00 |
| 节点总内存 | | 用于并发判断 |
| 46 原子并发 | | 必须允许并发 1 串行 |
| 队列限制 | | 提交数/时长限制说明 |

若集群上限低于冻结请求：**停止并重新评估资源方案**，不得改输入、降 cutoff 或缩体系。

## 3. CP2K 与数据

| 字段 | 用户填写 |
|---|---|
| CP2K 绝对路径 | |
| 可执行权限 | |
| `--version` 版本 | |
| Source revision | |
| binary SHA-256（允许计算） | |
| data 目录绝对路径 | |
| `BASIS_MOLOPT` 存在并允许 SHA | |
| `BASIS_MOLOPT_UCL` 存在并允许 SHA | |
| `GTH_POTENTIALS` 存在并允许 SHA | |
| `dftd3.dat` 存在并允许 SHA | |
| MPI / OpenMP 方式 | |
| 作业内 Python 3.12.x | |

> 项目验证版本为 Python 3.12.x。若只有 3.6–3.11，需先做兼容性验证并记录，不能默认兼容。

## 4. 部署

| 字段 | 用户填写 |
|---|---|
| 部署根目录（**不得含空格**） | |
| 传输方式 | `rsync` / `scp` / 共享盘 |
| 是否允许代理创建目录 | |
| 结果取回路径 | |
| 是否允许代理读取 CP2K/data SHA | |

## 5. 授权（逐项勾选，缺一不可）

```text
我确认：
1. 上述连接与资源配置真实可用；
2. 授权在 <集群标识> / <account> / <partition> 上提交 Phase 28 的：
   [ ] smoke（6 原子，8 threads / 4G / 1h）
   [ ] 250 Ry reference（46 原子，8 threads / 24G / 48h）
   [ ] 300 Ry candidate（同上）
   [ ] 350 Ry（仅 300 Ry FAIL 后需要）
   [ ] 400 Ry（仅 350 Ry FAIL 后需要）
   [ ] 四优化器筛选（仅在 cutoff QC PASS 后）
3. 未在仓库、bundle 或文档中存放任何密码、私钥或 token；
4. 理解并接受：在 smoke QC、fingerprint、250 QC、300 QC、cutoff QC 全部通过前，
   Phase 28 不得宣称任何 QM 结论；
5. 理解 46 原子作业必须串行，且失败/中断输出同样保留。

签名（姓名）：________    日期（UTC）：________
```

## 6. 收到输入后的处理顺序

1. 核验 HEAD 仍为 `4148272`（或审计其后的新提交）；
2. 部署 Phase 28 bundle，运行 `phase28_verify_bundle.py --bundle .`，必须 `ok=true` 且无运行产物；
3. 只做 dry-run，检查 PROJECT、argv、路径、资源；
4. 按 smoke → fingerprint → 250 → 300 → cutoff → screen 顺序逐级授权与独立 QC；
5. 任何一级失败即停止，不得跨级。

## 7. 当前阻断清单

- [ ] 可解析、可认证的目标登录节点
- [ ] 调度器类型与客户端
- [ ] account / allocation
- [ ] partition / queue
- [ ] CPU / 内存 / walltime 实际可用值
- [ ] CP2K binary 绝对路径、版本、revision、SHA-256
- [ ] data 目录与四个 data 文件 SHA-256
- [ ] 目标端 Python 版本
- [ ] 按作业级别的远程计算授权

## 8. Phase 29 复核（2026-12-12）

本清单仍是唯一补件入口，Phase 29 不新建重复清单。Phase 29 以 `a897056`（Phase 28 发布提交）为基线重新实测：

| 检查 | Phase 29 实测 |
|---|---|
| SSH Host `Hiyomi-Kuro-Ubuntu2404` | 仍不可解析（`Could not resolve hostname`） |
| `~/.ssh` 私钥 / ssh-agent | 无 `id_*`；ssh-agent Stopped |
| Slurm / PBS 客户端 | Windows 与 WSL1 均无 |
| `PHASE26_*` / `PHASE28_*` / `SLURM*` / `PBS*` | 全部未设置 |
| allocation / account / partition | 未提供 |
| CP2K binary / 四个 data 文件 | 本机与目标端均无 |
| 本机可用内存 | 5.50 GB（46 原子约需 11.9 GB） |
| 作业级授权 | 无（smoke / 250 / 300 / 350 / 400 / screen / WFN / s1–s4 均未授权） |

结论：§7 的 9 项阻断全部未解除，Phase 29 保持 `BLOCKED_EXTERNAL_PREREQUISITE`，0 远程作业。用户补齐本清单 §1–§5 并逐项授权后，才可从目标端 bundle 验证与 dry-run 重新开始。
