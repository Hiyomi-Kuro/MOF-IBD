# Phase 29 执行报告

- 阶段：Phase 29（2026-12-12 起）
- 唯一基线：`a897056ce5aea6a4ad568dc45edde9e57e89be51`（短 SHA `a897056`，Phase 28 发布提交）
- 上一阶段：Phase 28（执行基线 `4148272`，发布提交 `a897056`）
- 执行路径：**B（外部前置条件仍未解除）**
- 最终状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 总体门控：`CONDITIONAL_GO`
- 远程作业：**0**；真实 QM 数据：**0 条**；fingerprint：**PENDING_TARGET_BUILD**

## 1. 任务书最终 15 问

| # | 问题 | 回答 |
|---:|---|---|
| 1 | 本阶段实际 Git 基线及工作区状态 | HEAD=`origin/main`=`a897056ce5aea6a4ad568dc45edde9e57e89be51`；`a897056` 即 Phase 28 发布提交；工作区仅受保护的历史未跟踪 `02_GitHub工具/third_party/zeopp-lsmo/source/`；未执行 commit/push/reset/clean/checkout |
| 2 | 执行路径 | **B** |
| 3 | HPC 是否真实可用 | **否**。SSH Host 不可解析、无密钥/agent、无 Slurm/PBS、无 allocation/partition、无 CP2K binary/data |
| 4 | 各项授权是否满足 | **全部不满足**：smoke、250、300、350、400、screen、WFN、s1–s4 均未授权 |
| 5 | 各项门控 PASS/FAIL/NOT_RUN | A=`BLOCKED`；B/C/D=`PARTIAL`；E1=`PASS`；E2=`NOT_VERIFIED`；F=`BLOCKED`；G/H=`NO_GO`；真实计算前置链 17 项全部 `NOT_RUN` |
| 6 | 真实远程作业数量 | **0** |
| 7 | 真实 QM 数据数量 | **0 条**（无能量、受力、轨迹、WFN） |
| 8 | fingerprint 状态 | `PENDING_TARGET_BUILD`；未手写、未冻结 |
| 9 | UPA WFN 是否真实读取 | **否**。`WFN_UPA_VERIFIED=false`；仅完成代码契约只读审计 |
| 10 | s1–s4 执行及收敛状态 | 全部 `NOT_RUN`；执行阶段数 0；无收敛判断 |
| 11 | 是否得到 Neutral UPA 收敛几何 | **否**，不存在 |
| 12 | 测试结果 | 915 项：913 通过、2 跳过（82.098 s，退出码 0）；无新增/删除测试 |
| 13 | 新增/修改文件与 SHA256 | 见 §10 与 `00_项目管理/Phase29_新增文件SHA256.csv`、`Phase29_修改文件SHA256.csv` |
| 14 | `.tmp` 精确归档位置 | `.tmp/runs/2026-12-12/phase29/`（测试日志、bundle 验证 JSON、历史清单校验 JSON、环境探测脚本） |
| 15 | 下一阶段 GO/NO-GO | 工程准备 `GO`；真实 smoke/250/300/screen/WFN/s1–s4 全部 `NO-GO`，直到用户补齐 HPC 与逐项授权 |

**一句话结论：** Phase 29 按任务书重新审计了目标 HPC、调度器、资源、CP2K 与授权，并完成 Phase 28 bundle 严格验证、1865 行历史清单只读校验、portability、导航与 915 项回归；外部前置条件仍全部缺失，因此**没有提交任何作业、没有产生任何 QM 数据、没有冻结 fingerprint、没有执行 WFN 验证或 s1–s4**。本阶段宁可诚实地停在阻断，也没有用重复工程开发制造“科研已推进”的假象。

## 2. 基线核验

| 项目 | 结果 |
|---|---|
| HEAD | `a897056ce5aea6a4ad568dc45edde9e57e89be51` |
| `origin/main` | 同 HEAD |
| 工作区（开始） | 仅 `02_GitHub工具/third_party/zeopp-lsmo/source/` 未跟踪（历史保护目录） |
| 本阶段 Git 提交 | 无 |
| `a897056` 相对 `4148272` 的差异 | 71 项，全部为 Phase 28 交付；无未知外部提交 |
| Phase 14–28 历史清单 | 1865 行，missing=0；changed=16（Phase 19 已登记 1 条 + Phase 26 F28-02 受控 15 条） |

详细核验见 `00_项目管理/Phase29_基线与Phase28交付审计.md`。

## 3. P1 外部环境解锁审计（路径 B 判定）

按任务书 P1.1 逐项实测：

| # | 检查 | 结果 |
|---:|---|---|
| 1 | SSH Host 解析 | `Hiyomi-Kuro-Ubuntu2404` → `Could not resolve hostname` |
| 2 | 认证 | `~/.ssh` 无 `id_*`；ssh-agent Stopped |
| 3 | Slurm/PBS | Windows 与 WSL1 均无 `sbatch/squeue/qstat/qsub` 等 |
| 4 | account/allocation | 无环境变量、无配置、用户未提供 |
| 5 | partition/queue | 无 |
| 6 | CPU/内存/walltime | 目标未知；本机 8 逻辑线程、15.8 GB 总内存、探测时可用 5.50 GB；46 原子需约 11.9 GB |
| 7 | CP2K binary | Windows PATH 全部缺失；WSL1 仅有 `libint2.so.3`，无 `cp2k*` |
| 8 | CP2K version/revision/SHA | 无法取得 |
| 9 | 四个 data 文件 | 本机未找到；目标端不存在 |
| 10 | Python | 无目标端；本机 `py -3.12`=3.12.10 |
| 11 | MPI/OpenMP | 本机有 Microsoft MPI，无 CP2K 构建；目标端未知 |

**判定：** 目标 HPC、资源参数与授权均不满足。按任务书 P1.3 立即停止真实计算路径，不进入 P2–P5。

详细记录见 `00_项目管理/Phase29_目标HPC环境审计与阻断报告.md`。

## 4. 路径 B 只读验证（本阶段实际执行）

| 检查 | 结果 |
|---|---|
| Phase 28 bundle 独立验证 | `ok=true`、`problems=[]`、20 静态文件、3 作业、`runtime_artifacts_tolerated=[]`、严格发布态 |
| bundle manifest SHA | `c2a3385cd4ef3b1aff3337e1491394198fe73de96f77d0091a6c923844606ab6` |
| 判据指针 SHA | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`（与 Phase 22 一致） |
| 三个冻结输入 | 与 Phase 26 manifest 一致，未变化 |
| 历史 SHA 清单 | 1865 行，missing=0，changed=16（全部历史已登记） |
| portability | `PASS=11 WARN=0 FAIL=0`；353 个受维护代码/活动文档 |
| workspace navigation | 566 链接、0 issue；`.tmp` 6 条历史 warning（允许） |
| 全量 unittest | 915 项：913 通过、2 跳过；`Ran 915 tests in 82.098s`、`OK (skipped=2)` |

这些结果只证明工程与文档可复现，**不是科研结果**。

## 5. 真实计算链状态

| 环节 | 状态 | 证据 |
|---|---|---|
| 目标端 bundle 部署 + 验证 | `NOT_RUN` | 无目标集群 |
| smoke 提交 / QC | `NOT_RUN` | 无 scheduler job id |
| fingerprint | `PENDING_TARGET_BUILD` | bundle 内模板未改 |
| 250 Ry reference | `NOT_RUN` | manifest `WAIT_SMOKE_QC` |
| 300 Ry candidate | `NOT_RUN` | manifest `WAIT_FORCE_QC` |
| cutoff QC | `NOT_RUN` | 两侧均未运行 |
| `PHASE28_UPA_OPTIMIZER_SCREEN_READY` | **未产生** | 前置未满足 |
| 四优化器 | `NOT_REGISTERED` / `NOT_RUN` | `optimizer_screen` 组 0 作业 |
| screen QC / `selected_candidate` | `NOT_RUN` | 无候选输出 |
| 46 原子 WFN 真实性验证 | `NOT_RUN` | 无 selected_candidate / 真实 WFN |
| s1–s4 | `NOT_RUN` | 上游 9 项准入条件未满足 |
| Neutral UPA 收敛几何 | **不存在** | — |

Phase 29 没有建立或更新 QM master run summary，因为**没有任何实际运行记录**；Phase 28 的 `04_MOF_MCOF/Phase28_QM_master_run_summary.csv/json` 保持原状（3 行、`n_executed=0`）。这是任务书“仅在有实际运行记录时建立或更新”的直接执行。

### 5.1 科研状态分层（不得混淆）

| 层级 | 本阶段状态 | 说明 |
|---|---|---|
| 输入生成 | `NOT_RUN` | 未生成任何新 UPA 输入；沿用 Phase 28 冻结输入 |
| 静态输入验证 | `PASS`（工程层） | Phase 28 bundle 验证 `ok=true`；三个 `.inp` SHA 与 Phase 26 一致 |
| 真实作业提交 | `NOT_RUN`（0 个） | 无 HPC、无授权 |
| 真实作业完成 | `NOT_RUN`（0 个） | 无 scheduler job ID |
| SCF 收敛 | `NOT_RUN` | 无输出 |
| GEO_OPT 收敛 | `NOT_RUN` | 无轨迹 |
| WFN 读取验证 | `NOT_RUN` | `WFN_UPA_VERIFIED=false` |
| 几何证据验证 | `NOT_RUN` | 无最终单帧 |
| 科研结论 | **无** | 不得由工程 PASS 推导任何 QM 结论 |

## 6. WFN 与 s1–s4 的只读代码审计

任务书 P3/P6 要求重点审查 WFN 与生产续算模块。本阶段只读审计结论：

- `phase26_wfn_restart_qc.py` 已强制 screen/previous QC 来源、46 原子与元素顺序、`SCF_GUESS RESTART`、`Density guess: RESTART`、无 ATOMIC 回退、SCF 收敛、`PROGRAM ENDED`、exit 0、输入/输出 WFN SHA 分离、归档输入副本、scheduler accounting、FROZEN fingerprint；无 `--atoms` 参数。
- `phase26_build_upa_inputs.py` 固定 `STAGE_MAX_ITER=50`；s1 只接受 screen QC，s2–s4 只接受上一阶段已验证 QC；每阶段独立目录、PROJECT、输入与 SHA。
- 相关测试（`test_phase26_screen_to_wfn_pipeline.py`、`test_phase26_wfn_input_allowlist.py`、`test_phase26_upa_geometry.py` 等）覆盖上述契约。

**未发现需要修改的真实缺陷，本阶段没有改代码。** 该审计只证明验证流程有失败关闭契约，不等于 CP2K 已读取 46 原子 WFN；`WFN_UPA_VERIFIED` 仍为 false。

## 7. 科研结论与边界

本阶段最多应争取“Neutral UPA 的真实、可复现、经独立 QC 的 DFT 收敛几何和电子结构证据”，但实际**一项也未取得**。因此不得宣称：

- UPA–MOF-808 吸附能；
- UPA–Zr₆ 相互作用能；
- BSSE 校正结果；
- 水相吸附自由能；
- 载药量、释放性能或生物学治疗效果。

T1 的 11 项结构化学审核仍须由真实人工 reviewer 完成，未代签。C16/C17 QM 参考仍受独立门控阻断。未启动生产 MD、PMF、GCMC 或湿实验。

## 8. 测试与验收

| 检查 | 结果 |
|---|---|
| 全量 unittest | **915 项：913 通过、2 跳过**（82.098 s，退出码 0） |
| 新增测试 | 0（本阶段未改代码） |
| 删除/跳过新增 | 0 |
| `test_phase26_*` | 包含在 915 项回归中，全部通过 |
| `check_portability.py` | `PASS=11 WARN=0 FAIL=0` |
| `validate_workspace_navigation.py` | 566 链接、0 issue |
| Phase 28 bundle 独立验证 | `ok=true` |
| Phase 14–28 清单只读校验 | missing=0、changed=16（历史已登记） |
| 本地 CP2K 进程 | 无（未启动任何 CP2K） |
| 远程作业 | 0 |

## 9. 交付物

| 交付物 | 路径 |
|---|---|
| 本报告 | `99_执行报告/Phase29_执行报告.md` |
| 基线与 Phase 28 交付审计 | `00_项目管理/Phase29_基线与Phase28交付审计.md` |
| 目标 HPC 环境审计与阻断报告 | `00_项目管理/Phase29_目标HPC环境审计与阻断报告.md` |
| 计算推进与门控矩阵 | `00_项目管理/Phase29_计算推进与门控矩阵.md` |
| UPA Neutral DFT 报告 | `03_UPA分子研究/Phase29_UPA_Neutral_DFT优化报告.md` |
| 新增文件 SHA-256 | `00_项目管理/Phase29_新增文件SHA256.csv` |
| 修改文件旧/新 SHA-256 | `00_项目管理/Phase29_修改文件SHA256.csv` |
| 补件入口（沿用） | `00_项目管理/Phase28_HPC用户输入清单.md`（追加 Phase 29 复核记录，不新建重复清单） |
| Phase 29 QM master run summary | **未建立**（无实际运行记录；Phase 28 表保持原状） |

同步更新（不重写历史阶段报告）：`README.md`、`AGENTS.md`、`00_项目管理/研究资料导航_2026-10-27.md`。

## 10. 新增与修改文件

新增 5 个文档：

1. `99_执行报告/Phase29_执行报告.md`
2. `00_项目管理/Phase29_基线与Phase28交付审计.md`
3. `00_项目管理/Phase29_目标HPC环境审计与阻断报告.md`
4. `00_项目管理/Phase29_计算推进与门控矩阵.md`
5. `03_UPA分子研究/Phase29_UPA_Neutral_DFT优化报告.md`

另新增 2 份 SHA 台账（本文件 §9）。逐文件 SHA-256 见台账；修改文件的旧/新 SHA 见 `Phase29_修改文件SHA256.csv`。

本阶段未修改：Phase 28 报告、Phase 22 冻结判据、历史 SHA 清单、Phase 26/28 bundle 内任何静态文件、任何 `.inp`、任何科研代码或测试。

## 11. 中间产物与 `.tmp`

| 内容 | 去向 |
|---|---|
| 全量测试日志 | `.tmp/runs/2026-12-12/phase29/full_tests.log` |
| Phase 28 bundle 验证 JSON | `.tmp/runs/2026-12-12/phase29/bundle_verify.json` |
| 历史清单逐份校验 JSON 与汇总脚本 | `.tmp/runs/2026-12-12/phase29/manifest_checks/`、`.tmp/runs/2026-12-12/phase29/summarize_manifests.py` |
| 环境探测输出 | `.tmp/runs/2026-12-12/phase29/` |
| 运行产生的 `__pycache__`（若有） | 归档到 `.tmp/runs/2026-12-12/phase29/pycache/` |

未删除任何正式证据，未覆盖既有 `.tmp` 档案，未移动受保护的 Zeo++ 源码树。

## 12. 下一阶段准入

### 允许

- 继续工程与方法学准备；
- 在用户补齐输入后，从目标端 bundle 严格验证与 dry-run 开始；
- 按 smoke → fingerprint → 250 → 300 → cutoff → screen 逐级推进。

### 禁止

- 在 HPC 缺失时用本机计算冒充 `TARGET_CLUSTER`；
- 手写或冻结 fingerprint；
- 在 cutoff QC 未通过时宣布 `PHASE28_UPA_OPTIMIZER_SCREEN_READY`；
- 在 screen QC 未产生有效 `selected_candidate` 时执行 WFN 验证或 s1；
- 把 20 步筛选输出写成收敛几何；
- 把代码契约审计写成 WFN 读取成功；
- 宣称任何 UPA–MOF 吸附能、E_int、BSSE、吸附自由能、载药或疗效；
- 启动生产 MD/PMF/GCMC 或湿实验；
- 代签 T1 审核。

### 解除阻断所需输入

见 `00_项目管理/Phase29_目标HPC环境审计与阻断报告.md` §6 与 `00_项目管理/Phase28_HPC用户输入清单.md`。核心是：可认证的目标登录节点、Slurm/PBS、account/allocation/partition、满足 8 threads / 24 GB / 48 h 的资源、CP2K binary 与四个 data 文件、目标端 Python 3.12（或经验证的兼容方案），以及逐作业授权。

## 13. 最终判定

```text
执行路径：B
HPC：不可用
授权：无
远程作业：0
真实 QM 数据：0
fingerprint：PENDING_TARGET_BUILD
WFN_UPA_VERIFIED：false
s1–s4：NOT_RUN
Neutral UPA 收敛几何：不存在
阶段状态：BLOCKED_EXTERNAL_PREREQUISITE
总体门控：CONDITIONAL_GO
```
