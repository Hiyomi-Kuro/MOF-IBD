# Phase 22 计算推进与门控矩阵

**日期：** 2026-12-10
**总体：** `CONDITIONAL_GO`
**说明：** 本阶段完成 HPC 作业包修复、Amber improper 拓扑重建、C16 坐标修正、力比较判据冻结与 Neutral UPA 优化器输入；**没有提交任何远程作业，没有收敛的 UPA 几何，没有 C16/C17 QM 能量，没有 E_int/BSSE。**

---

## 1. 门控矩阵

| 门控 | 状态 | 依据 | 缺口 |
|---|---|---|---|
| **A：T1** | `BLOCKED` | Phase 21 的 11 项审核仍全部 `PENDING`，reviewer/date/signature 全空；Phase 22 未代签 | 真实结构化学专家签字；两个候选（`T1_acetate`、`T1_BTC_edge`）不得视为等价 |
| **B：UPA QM** | `PARTIAL` | 4 个 20 步优化器输入已生成并通过“只改优化器”审计；本机资源闸门拒绝 300 Ry | cutoff 未验证；无收敛几何；WFN 未在 UPA 上验证 |
| **C：UPA 力场** | `PARTIAL` | 酰胺 improper 有 Phase 20 刚性 QM 扫描 + GAFF2 同几何比较；prmtop 顺序已修正；C16 输入已生成 | C16 未运行（等收敛几何）；C17 无方法；C12 旧扫描无效 |
| **D：DFT** | `PARTIAL` | 250 Ry 参考合法；力判据已冻结；300 Ry 输入审计通过、几何一致 | 300 Ry 未运行；无逐原子 250/300 对照；基组未验证 |
| **E：计算基础设施** | `PASS` | Phase 22 bundle 19 输入 / 30 静态文件；manifest 与 SHA 一一对应；独立验证 PASS；提交脚本默认 dry-run、只认 READY、无 glob；资源字段 17 项 | 目标集群 preflight/smoke 尚未执行（无 allocation）；执行闸门仍关闭 |
| **F：局部 QM** | `BLOCKED` | T1 未批准 | 不得运行 host/guest/complex QM；不得生成 E_int/BSSE |
| **G：交叉力场** | `NO_GO` | 无多姿态 QM 能量/力参考 | — |
| **H：生产 MD** | `NO_GO` | 交叉参数、水模型、离子模型、稳定性均未验证 | — |

---

## 2. 为什么不是 PASS

### B 不能 PASS

* 300 Ry cutoff 未通过冻结的受力判据（根本没有 300 Ry 输出）；
* 没有收敛的 Neutral UPA 几何；
* Phase 20 的 8 步结构四项指标全部超限；
* UPA WFN 续算未验证。

### C 不能 PASS

* C16 的 13 个输入建立在**未收敛**的 Phase 20 几何上，状态 `WAIT_GEOMETRY`；
* C17 的 `k-l` 键在环内，不能刚性旋转，方法未验证；
* Phase 21 的 C12 扫描破坏键长，不能作为参考；
* 只有酰胺一个 improper 有真实 QM 参考，不能代表 UPA 全部 improper。

### D 不能 PASS

* 300 Ry 未运行；
* 即使 300 Ry 通过，也只是 cutoff 受力收敛，**不是基组收敛**。

### E 为什么可以是 PASS

Phase 22 的 E 条件针对**作业包与提交安全**：

* `job_manifest.csv` 是唯一注册来源；
* `SHA256SUMS.csv` 覆盖全部静态文件；
* 无 orphan `.inp`；
* FIRE/FIRE2、13 个 fused-ring、200 步 production 全部被阻止；
* 提交脚本默认 dry-run，显式 `--submit` 才提交；
* 资源记录字段完整；
* 独立验证器 PASS。

但必须同时注明：**目标集群的 preflight 与 smoke 尚未运行**，因此在真实执行前 E 的“可执行性”仍未在目标机器上验证。E=PASS 不等于允许现在提交。

---

## 3. 本阶段实际运行的计算

| 计算 | 状态 | 结果 |
|---|---|---|
| 小体系 restraint K=10 | 本机 WSL1 运行（9 原子乙酰胺） | 见 `Phase22_CP2K受约束几何优化方法验证.md` |
| 小体系 restraint K=20 | 本机 WSL1 运行（9 原子乙酰胺） | 同上 |
| 46 原子 300 Ry | **未运行** | 资源闸门拒绝；HPC 未授权 |
| C16/C17 QM | **未运行** | 等收敛几何/方法 |
| host/guest/complex QM | **未运行** | T1 BLOCKED |
| 生产 MD/PMF/GCMC | **未运行** | G/H NO_GO |

---

## 4. Phase 23 的前置条件

只有满足以下条件，才考虑：

1. Neutral UPA 高精度结构（四项收敛 + 频率或明确标注 `FREQUENCY_UNVERIFIED`）；
2. 300 Ry（或更高）受力判据 PASS；
3. C16 QM 参考在收敛几何上完成；
4. C17 环耦合方法验证；
5. T1 真实人工签字（A PASS）；
6. 目标集群 smoke + 资源记录验证。

Phase 23 才考虑：N9+ 高精度结构、C17 进一步验证、多构象 QM/MM、T1 批准后的局部 UPA–Zr₆ 相互作用。
