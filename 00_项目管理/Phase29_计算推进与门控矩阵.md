# Phase 29 计算推进与门控矩阵

- 阶段：Phase 29（2026-12-12）
- 基线：`a897056`
- 执行路径：**B**
- 阶段状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 总体门控：`CONDITIONAL_GO`
- 远程作业：0；真实 QM 数据：0；fingerprint：`PENDING_TARGET_BUILD`

## 1. 科研门控（沿用 Phase 21–28 口径）

| 门控 | 含义 | 状态 | 依据 |
|---|---|---|---|
| A | T1 结构化学审核 / 模型选择 | `BLOCKED` | T1 11 项仍 `PENDING`，无人工签字；本阶段未代签 |
| B | UPA QM 几何与电子结构 | `PARTIAL` | 只有冻结输入与历史 Phase 20 部分数据；**无收敛 Neutral UPA 几何** |
| C | UPA 力场参数 | `PARTIAL` | GAFF2/AM1-BCC 仍 `PARTIAL`；C16/C17 `ATOMTYPE_UNVERIFIED` |
| D | DFT 方法学（cutoff/受力） | `PARTIAL` | 判据冻结、输入配对有效；**250/300 Ry 本阶段均未运行** |
| E1 | 计算基础设施与作业包 | `PASS` | Phase 28 bundle 独立验证 `ok=true`；严格发布态；915 项回归通过 |
| E2 | 目标集群真实作业验证 | `NOT_VERIFIED` | 无调度器、无 allocation、无 CP2K、无授权 |
| F | 局部 QM（UPA–Zr₆） | `BLOCKED` | T1 未签字；无 host/guest/complex QM |
| G | 交叉相互作用力场 | `NO_GO` | 无 E_int/BSSE 证据 |
| H | 生产 MD / PMF / GCMC | `NO_GO` | A/F 阻断 |

**总体：`CONDITIONAL_GO`** —— 允许继续工程与方法学准备；不允许宣称任何 QM 结论。

## 2. Phase 29 工程门控（本阶段实际执行）

| 门控 | 检查 | 状态 | 证据 |
|---|---|---|---|
| F29-G1 | 基线唯一性与差异审计 | `PASS` | HEAD=`origin/main`=`a897056`；`a897056` 全部为 Phase 28 交付 |
| F29-G2 | 工作区保护 | `PASS` | 仅受保护的历史未跟踪 Zeo++ 源码树；未移动、未删除 |
| F29-G3 | Phase 28 bundle 严格独立验证 | `PASS` | `ok=true`、20 文件、3 作业、`problems=[]`、`runtime_artifacts_tolerated=[]` |
| F29-G4 | 历史 SHA 清单只读校验 | `PASS` | 1865 行，missing=0，changed=16（全部历史已登记） |
| F29-G5 | portability | `PASS` | `PASS=11 WARN=0 FAIL=0` |
| F29-G6 | workspace navigation | `PASS` | 566 链接、0 issue；6 条 `.tmp` 历史 warning |
| F29-G7 | 全量回归 | `PASS` | 915 项：913 通过、2 跳过 |
| F29-G8 | 无虚假科研数据 | `PASS` | 0 作业、0 QM 数据、fingerprint 未冻结、未创建运行目录 |

## 3. 真实计算前置链（本阶段全部未进入）

| # | 前置条件 | 状态 | 阻塞原因 |
|---:|---|---|---|
| 1 | 目标 HPC 可登录 | `NOT_RUN` | SSH Host 不可解析，无密钥/agent |
| 2 | 调度器可用 | `NOT_RUN` | 无 Slurm/PBS 客户端 |
| 3 | allocation / partition | `NOT_RUN` | 用户未提供 |
| 4 | CP2K binary / data | `NOT_RUN` | 本机与目标端均无 |
| 5 | 用户逐项授权 | `NOT_RUN` | 未收到任何作业级授权 |
| 6 | bundle 部署 + 目标端独立验证 | `NOT_RUN` | 无部署目标 |
| 7 | 真实 smoke + 独立 smoke QC（`scope=TARGET_CLUSTER`） | `NOT_RUN` | 无作业 |
| 8 | fingerprint `FROZEN` | `NOT_RUN` | 无 smoke QC |
| 9 | 250 Ry reference + run QC | `NOT_RUN` | manifest 仍 `WAIT_SMOKE_QC` |
| 10 | 300 Ry candidate + run QC | `NOT_RUN` | manifest 仍 `WAIT_FORCE_QC` |
| 11 | cutoff force compare + QC | `NOT_RUN` | 两侧均未运行 |
| 12 | `PHASE28_UPA_OPTIMIZER_SCREEN_READY` | **未产生** | 第 11 项未通过 |
| 13 | 四优化器真实筛选 | `NOT_REGISTERED` / `NOT_RUN` | 第 12 项未产生 |
| 14 | screen QC / `selected_candidate` | `NOT_RUN` | 无候选输出 |
| 15 | 46 原子 WFN 真实性验证 | `NOT_RUN` | 无 selected_candidate / 真实 WFN |
| 16 | s1–s4 生产续算 | `NOT_RUN` | 第 1–15 项未满足 |
| 17 | Neutral UPA 收敛几何 | **不存在** | 第 16 项未执行 |

## 4. 晋级规则（不得跨级）

```text
BLOCKED_EXTERNAL_PREREQUISITE
  └─(用户提供 HPC + 逐项授权)─> bundle 部署 + 目标端严格验证
        └─(授权 smoke)─> 真实 smoke
              └─ smoke QC PASS + scope=TARGET_CLUSTER
                    └─ fingerprint FROZEN
                          └─(授权 250)─> 250 Ry → 独立 run QC PASS
                                └─(授权 300)─> 300 Ry → 独立 run QC PASS
                                      └─ cutoff force compare + QC PASS
                                            └─ PHASE28_UPA_OPTIMIZER_SCREEN_READY
                                                  └─(授权 screen)─> 四优化器串行
                                                        └─ screen QC PASS / NO_WINNER
                                                              └─(授权 WFN)─> 46 原子 WFN 真实性验证
                                                                    └─(授权 s1..s4)─> 逐阶段独立 QC
                                                                          └─ 四项收敛判据 PASS → 停止
```

- 任何一级失败：停止，不写下一级 `READY`。
- 300 Ry `FAIL`：按 350 → 400 Ry 逐级评估，每一级重新授权、注册、提交、独立 QC。
- 400 Ry 仍 `FAIL`：停止优化器筛选，转入 DFT 方法学重新评估。
- 20 步筛选不是收敛几何；`NO_WINNER` 是合法结果，不得强行选优。
- s1 已满足四项收敛判据即停止，不运行 s2–s4。

## 5. WFN 与 s1–s4 的准入审计（代码层，未执行）

本阶段只读审计了 `phase26_wfn_restart_qc.py`、`phase26_build_upa_inputs.py`、`phase26_upa_geometry.py`、`phase26_screen_qc.py` 及对应测试。结论：**现有契约足以表达任务书 P3/P4 的要求，本阶段未发现需要修改的真实缺陷，未改代码。**

WFN QC 已强制：

- 来源只能是经 fingerprint 验证的 `phase26_screen_qc` 的 `selected_candidate`，或经验证的上一阶段 QC；
- 来源 XYZ 必须是 46 原子、元素顺序匹配、与输入几何差 ≤1×10⁻⁵ Å；
- 输入必须 `SCF_GUESS RESTART`，CP2K 输出须有 `Density guess: RESTART`、无 ATOMIC 回退、SCF 收敛、`PROGRAM ENDED`、exit 0；
- 输入 WFN 与输出 WFN 路径/SHA 分开登记；归档输入副本与来源 WFN 逐字节一致；
- scheduler job ID 与 accounting 已验证；fingerprint 匹配；
- 无 `--atoms` 命令行参数，6 原子探针不能晋级。

s1–s4 生成器已固定 `STAGE_MAX_ITER=50`，s1 只接受 screen QC，s2–s4 只接受上一阶段已验证 QC；每阶段独立目录、PROJECT、输入与 SHA。

这些是**代码审计结论**，不是 WFN 读取验证结果；`WFN_UPA_VERIFIED` 仍为 **false**。

## 6. 下一阶段 GO / NO-GO

| 事项 | 判断 |
|---|---|
| 继续工程与方法学准备 | `GO` |
| 在目标 HPC 上执行 smoke / 250 / 300 / screen | `NO-GO`（外部前置条件缺失） |
| 46 原子 WFN 真实性验证 | `NO-GO`（无 screen QC / selected_candidate） |
| s1–s4 生产续算 | `NO-GO`（上游 8 项准入条件均未满足） |
| 宣称 Neutral UPA 收敛几何 | `NO-GO`（不存在） |
| 宣称 UPA–MOF E_int / BSSE / 吸附自由能 | `NO-GO`（T1 未签字，无 host/guest/complex QM） |
| 启动生产 MD / PMF / GCMC / 湿实验 | `NO-GO` |
