# Phase 25 计算推进与门控矩阵

**日期：** 2026-12-11
**总体：** `CONDITIONAL_GO`
**性质：** 只推进方法学与可执行性，不产生新的科学数值。

---

## 1. 门控矩阵

| 门 | 内容 | 状态 | 证据 | 不能得出的结论 |
|---|---|---|---|---|
| A | T1 结构与化学审核 | `BLOCKED` | `00_项目管理/Phase21_T1专家审核决策摘要.md`；11 项仍 `PENDING` | 未签字，不能运行 host/guest/complex QM |
| B | UPA QM 几何 | `PARTIAL` | Phase 25 生成器 + 测试；无收敛几何 | 无四项收敛、无频率、无局部极小值证明 |
| C | UPA 力场 | `PARTIAL` | C16 输入生成器；C16/C17 仍 `ATOMTYPE_UNVERIFIED` | 不能把 C16 结果冒充 C17 |
| D | DFT cutoff | `PARTIAL` | 250/300 输入配对审计 PASS；无真实运行 | 不能说 cutoff 已收敛 |
| E1 | HPC 工作流（bundle 层） | `PASS` | `Phase25_bundle_verification.json` `ok=true`；95 项 Phase 25 测试 | PASS 仅限静态/fake scheduler，非真实集群 |
| E2 | 目标 build 身份 | `NOT_VERIFIED` | `Phase25_target_build_fingerprint.json` 为 `PENDING_TARGET_BUILD` | 不能声称目标集群已确认 |
| F | 局部 QM 参考 | `BLOCKED` | 无 C16/C17 QM 能量 | 不能生成 E_int/BSSE 或拟合曲线 |
| G | 交叉力场 | `NO_GO` | T1/A、F 未满足 | 不能开始交叉项拟合 |
| H | 生产 MD/PMF/GCMC | `NO_GO` | 无收敛几何、无 E_int | 不能启动生产级模拟 |

## 2. 条件性 GO 的含义

允许继续：

- 用户在自己拥有授权的目标集群上执行 Phase 25 bundle；
- 在 smoke 成功后冻结 fingerprint；
- 在同一 build 上完成 250/300 Ry 配对；
- cutoff QC 通过后构建筛选输入。

不允许：

- 用本地或历史数据替代目标 build；
- 在 T1 未签字时运行 UPA–Zr₆ QM；
- 在无收敛几何时生成 C16/C17 QM 参考；
- 生成没有三件套和 BSSE 的 E_int；
- 把 `READY_FOR_USER_HPC` 写成“已提交”或“已获得结果”。

## 3. 晋级规则

| 当前 | 证据 | 下一步 |
|---|---|---|
| `smoke_test` READY | bundle 验证 PASS | 提交 smoke |
| `force_reference` WAIT_SMOKE_QC | smoke QC PASS + fingerprint FROZEN | promote → READY |
| `force_convergence` WAIT_FORCE_QC | 250 rerun 完成 | promote → READY |
| cutoff QC | 300 与 250 在同一 fingerprint | PASS → 构建 screen；FAIL → 350 |
| screen | 四候选 + 规则 | `selected` 或 `null` |
| continuation | selected screen + WFN QC | s1 → s2 → …，收敛即停 |
| C16 | 收敛单帧 + cutoff QC | 七点几何输入；QM 另行授权 |

## 4. 资源边界

- 46 原子历史峰值约 8.7 GB（250 Ry）与约 11.9 GB 估算（300 Ry）；目标 build 需重新测量。
- 本机当前内存不足以运行 46 原子 300 Ry；未尝试。
- 默认并发 1；没有节点内存证明不允许两个 46 原子作业并发。
- 申请内存不应机械写死 64G；Phase 25 manifest 使用 smoke 4G、46 原子 24G，按实际 allocation 调整。
