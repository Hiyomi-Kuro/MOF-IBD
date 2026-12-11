# Phase 26 计算推进与门控矩阵

- 阶段：Phase 26（2026-12-11）
- 基线：`d9756c8e2fdb99eef1c9be9b6e179a2d949787a9`
- 总体状态：`CONDITIONAL_GO`
- 阶段状态：`READY_FOR_USER_HPC`
- 远程作业：0；allocation：无；路径：B

## 1. 科学门控（沿用 Phase 22–25 定义）

| 门控 | 状态 | 依据 |
|---|---|---|
| A. T1 结构化学审核 | `BLOCKED` | 11 项仍 `PENDING`；无 reviewer/date/signature；未代签 |
| B. UPA QM | `PARTIAL` | 只有筛选/续算/WFN QC 工程链；无真实 46 原子收敛几何 |
| C. UPA 力场 | `PARTIAL` | GAFF2/AM1-BCC 历史状态未变；C16/C17 `ATOMTYPE_UNVERIFIED` |
| D. DFT 方法 | `PARTIAL` | 250/300 输入配对与 QC 已实现；两侧均未运行 |
| E1. 作业包/提交基础设施 | `PASS` | bundle 自包含并独立验证；argv-only；fail closed |
| E2. 目标集群 smoke QC | `NOT_VERIFIED` | 无目标 HPC，无真实 smoke |
| F. 局部 QM / E_int | `BLOCKED` | T1 未批准；未运行 host/guest/complex；无 E_int/BSSE |
| G. 交叉力场 | `NO_GO` | 无 UPA–Zr₆ 交叉项证据 |
| H. 生产 MD/PMF/GCMC | `NO_GO` | 前置门控未满足 |

**总体**：`CONDITIONAL_GO` —— 仅允许继续方法学与工程推进，不允许生产级模拟。

## 2. Phase 26 工程门控（新增/强化）

| 门控 | 状态 | 证据 |
|---|---|---|
| P0-1 runner 资源记录 | `PASS` | 每键一行、严格解析、原子安装、测试 |
| P0-2 preflight fail closed | `PASS` | 作业内 job-bound；失败不启动 CP2K |
| P0-3 PROJECT/basename 分离 | `PASS` | 唯一解析器；bundle 三个输入均不同名 |
| P0-4 WFN 输入 allowlist | `PASS` | 声明、SHA、名称、归档、未登记拒绝 |
| P0-5 screen QC 契约 | `PASS` | 单一 schema；完整 selected_candidate；NO_WINNER |
| P0-6 promotion 防绕过 | `PASS` | 按 kind 独立验证；重开原始文件；原子写 |
| P0-7 250 Ry run QC | `PASS`（实现层） | 单次运行 QC；无真实运行 |
| P0-8 fingerprint 统一 | `PASS`（实现层） | bundle 内唯一路径；`PENDING_TARGET_BUILD` |
| P1-1 动态作业注册 | `PASS`（实现层） | 注册/去重/前置/日志；无真实筛选作业 |
| P1-2 Slurm/PBS 状态 | `PASS` | 显式映射；未知 fail closed；fake scheduler 测试 |
| P1-3 quick completion | `PASS` | accounting/history 证据；不把消失当失败 |
| P1-4 路径安全 | `PASS` | 含空格指令路径拒绝；argv-only |

“实现层 PASS”表示代码与测试完成，但没有目标 HPC 的真实运行证据。

## 3. 晋级链状态

| 作业 | manifest 状态 | 真实运行 | 说明 |
|---|---|---|---|
| `smoke_water_dimer` | `READY` | 否 | 6 原子；PROJECT 与 basename 不同 |
| `force250_reference` | `WAIT_SMOKE_QC` | 否 | 需要真实 smoke QC |
| `force300` | `WAIT_FORCE_QC` | 否 | 需要真实 250 Ry run QC |
| `optimizer_screen` A–D | 未注册 | 否 | cutoff QC 通过后才注册 |
| `production_s1..s4` | 未注册 | 否 | screen QC 后逐阶段注册 |
| `improper_C16` | 未注册 | 否 | 需要收敛几何 + cutoff QC |

## 4. 进入下一阶段的最低条件

1. 用户提供目标 HPC 的登录信息、调度器类型、account/partition、allocation、CP2K binary 与 data 目录；
2. 明确授权远程计算；
3. 在作业内生成 job-bound preflight；
4. smoke QC PASS 并冻结 fingerprint；
5. 250 Ry run QC PASS；
6. 300 Ry run QC PASS；
7. cutoff comparison `status=PASS` 且 `qc` 通过。

以上任一未满足，Phase 26 保持 `READY_FOR_USER_HPC`，不得宣称科学计算完成。

## 5. 禁止

- 不得把 `READY_FOR_USER_HPC` 写成已提交或已获得结果；
- 不得用登录节点 preflight 作为目标证据；
- 不得用 hostname 或自由文本 `approved_by` 代替 build fingerprint；
- 不得把历史 250 Ry 当目标 reference；
- 不得在 250 run QC 未通过时提前晋级 300；
- 不得跳过 screen QC 直接注册 s1。
