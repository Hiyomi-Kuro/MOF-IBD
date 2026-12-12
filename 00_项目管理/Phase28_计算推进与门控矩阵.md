# Phase 28 计算推进与门控矩阵

- 阶段：Phase 28（2026-12-12）
- 基线：`4148272`
- 执行路径：B
- 状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 总体门控：`CONDITIONAL_GO`

## 1. 科研门控（沿用 Phase 21–27 口径）

| 门控 | 含义 | 状态 | 依据 |
|---|---|---|---|
| A | T1 结构化学审核 / 模型选择 | `BLOCKED` | T1 11 项仍 `PENDING`，无人工签字；本阶段未代签 |
| B | UPA QM 几何与电子结构 | `PARTIAL` | 只有准备输入与历史 Phase 20 部分数据；无收敛 Neutral UPA 几何 |
| C | UPA 力场参数 | `PARTIAL` | GAFF2/AM1-BCC 仍为 `PARTIAL`；C16/C17 `ATOMTYPE_UNVERIFIED` |
| D | DFT 方法学（cutoff/受力） | `PARTIAL` | 判据冻结，输入配对有效；**250/300 Ry 本阶段均未运行** |
| E1 | 计算基础设施与作业包 | `PASS` | Phase 28 bundle 独立验证 `ok=true`；dry-run 无副作用；BOM/fail-closed 测试通过 |
| E2 | 目标集群真实作业验证 | `NOT_VERIFIED` | 无调度器、无 allocation、无授权、无 CP2K |
| F | 局部 QM（UPA–Zr₆） | `BLOCKED` | T1 未签字；无 host/guest/complex QM |
| G | 交叉相互作用力场 | `NO_GO` | 无 E_int/BSSE 证据 |
| H | 生产 MD / PMF / GCMC | `NO_GO` | A/F 阻断 |

**总体：`CONDITIONAL_GO`** —— 允许继续工程与方法学准备，不允许宣称任何 QM 结论。

## 2. Phase 28 工程门控（本阶段新增，可独立判定）

| 门控 | 检查 | 状态 | 证据 |
|---|---|---|---|
| F28-G1 | F27-01 dry-run 无副作用 | `PASS` | `test_phase28_dry_run.py` 9 项；bundle 快照不变 |
| F28-G2 | F27-02 BOM 容忍与按字节 SHA | `PASS` | `test_phase28_bom_json.py` 14 项 |
| F28-G3 | Phase 28 bundle 独立验证 | `PASS` | `Phase28_bundle_verification.json`：`ok=true`、20 文件、3 作业 |
| F28-G4 | 严格发布态（无运行产物） | `PASS` | 验证器默认拒绝 `runs/ jobs/ qc/ __pycache__/`，含空目录 |
| F28-G5 | 生成脚本确定性 | `PASS` | 6 个脚本各渲染两次、逐字节一致 |
| F28-G6 | 输入与 Phase 26 冻结输入一致 | `PASS` | 三个 `.inp` 逐字节相同，SHA 与 Phase 26 manifest 一致 |
| F28-G7 | 判据与选择规则冻结 | `PASS` | 判据 `cff6a3b0…b64ac`；screen rule `869bd053…c6f9c` |
| F28-G8 | 全量回归 | `PASS` | 915 项：913 通过、2 跳过（Phase 27 基线 862） |

## 3. 晋级规则（不得跨级）

```text
READY_FOR_USER_HPC
  └─(用户授权 smoke)─> 真实 smoke
        └─ smoke QC PASS + scope=TARGET_CLUSTER
              └─ fingerprint FROZEN
                    └─(用户授权 250)─> 250 Ry → 独立 run QC PASS
                          └─(用户授权 300)─> 300 Ry → 独立 run QC PASS
                                └─ cutoff force compare + QC PASS
                                      └─ PHASE28_UPA_OPTIMIZER_SCREEN_READY
                                            └─(用户授权 screen)─> 四优化器串行
                                                  └─ screen QC PASS / NO_WINNER
```

- 任何一级失败：停止，不写下一级 `READY`。
- 300 Ry `FAIL`：按 350 → 400 Ry 逐级评估，每一级重新授权、注册、提交、独立 QC。
- 400 Ry 仍 `FAIL`：停止优化器筛选，转入 DFT 方法学重新评估。
- 20 步筛选不是收敛几何；`NO_WINNER` 是合法结果，不得强行选优。

## 4. 当前阻断清单

| 阻断项 | 解除条件 |
|---|---|
| 目标登录节点 | 提供可解析、可用用户既有密钥/agent 认证的 SSH Host |
| 调度器 | Slurm 或 PBS 客户端在登录节点可用 |
| allocation / partition | 有效 account 与允许计算的 partition/queue |
| 资源 | 单作业 ≥8 CPU、≥24 GB、≥48 h；节点允许 46 原子串行 |
| CP2K | binary 绝对路径、可执行、`--version` 与 revision 可取、SHA-256 可算 |
| data | 四个 data 文件齐全且 SHA-256 可算 |
| Python | 目标端 3.12.x（或先完成兼容性验证） |
| 授权 | 用户按 smoke / 250 / 300 /（350/400）/ screen 逐项明确授权 |

以上任意一项缺失，Phase 28 保持 `BLOCKED_EXTERNAL_PREREQUISITE`。
