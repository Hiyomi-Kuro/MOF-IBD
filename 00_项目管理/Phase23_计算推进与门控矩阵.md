# Phase 23 计算推进与门控矩阵

**日期：** 2026-12-10
**总体：** `CONDITIONAL_GO`
**一句话：** 计算链的代码、判据和证据门控已经打通到可执行；但目标 HPC 未授权、300 Ry 未运行、UPA 几何未收敛，因此 B/C/D 仍为 `PARTIAL`，E2 未验证。

---

## 1. 门控矩阵

| 门控 | 状态 | 依据 | 缺口 |
|---|---|---|---|
| **A：T1** | `BLOCKED` | Phase 21/22 的 11 项审核仍全部 `PENDING`；Phase 23 未代签 | 真实结构化学专家签字；`T1_acetate` 与 `T1_BTC_edge` 不得视为等价 |
| **B：UPA QM** | `PARTIAL` | 优化器筛选/续算生成器与分析器完成；门控拒绝无 cutoff QC 的输入 | 无筛选输出、无收敛几何、UPA WFN 未验证 |
| **C：UPA 力场** | `PARTIAL` | C16 生成器可执行且必须绑定收敛几何；C17 方法学状态已量化 | C16 未生成（无收敛几何）；C17 无方法；C12 旧扫描无效 |
| **D：DFT** | `PARTIAL` | 250 Ry 参考合法；判据 SHA 审计通过；cutoff-only 判定修复；FORCES 打印缺陷已定位并修复 | 300 Ry 未运行；无逐原子对照；基组未验证 |
| **E1：HPC bundle** | `PASS` | Phase 23 bundle 2 输入 / 13 静态文件；manifest/SHA/依赖链/提交器/运行器；独立验证 PASS；测试覆盖拒绝路径 | 仅作业包层 |
| **E2：目标集群** | `NOT_VERIFIED` | 无 preflight、无 smoke、无真实作业 | 目标机 preflight + smoke QC + 资源记录 |
| **F：局部 QM** | `BLOCKED` | T1 未批准 | 不得运行 host/guest/complex QM；不得生成 E_int/BSSE |
| **G：交叉力场** | `NO_GO` | 无多姿态 QM 能量/力参考 | — |
| **H：生产 MD** | `NO_GO` | 交叉参数、水模型、离子模型、稳定性均未验证 | — |

E1 与 E2 分开：bundle 静态验证 PASS 不等于目标集群可执行。

---

## 2. 本阶段实际执行的计算

| 计算 | 体系 | 结果 |
|---|---|---|
| 水二聚体 `ENERGY_FORCE` 300 Ry（带 FORCES 打印块） | 6 原子 | exit 0、SCF 11 步、6 原子力表、wall 116 s、RSS `RSS_UNAVAILABLE`；`LOCAL_REFERENCE_BUILD` |
| 同输入去掉 FORCES 打印块 | 6 原子 | exit 0、**无力表**（缺陷复现） |
| 46 原子 300 Ry | UPA | **未运行**（本机 6.6 GB < 11.9 GB） |
| 优化器筛选 | UPA | **未生成输入**（无 cutoff QC） |
| C16 扫描 | UPA | **未生成输入**（无收敛几何） |
| C17 曲线 | UPA | **未生成**（无方法） |
| host/guest/complex QM | — | **未运行**（T1 BLOCKED） |
| 生产 MD/PMF/GCMC | — | **未运行**（G/H NO_GO） |

---

## 3. 为什么 B/C/D 不能升级

### B

* 300 Ry 受力未验证 → 不能确定筛选 cutoff；
* 没有 UPA 筛选运行；
* 没有 UPA WFN 写出/读取证据；
* 没有四项收敛几何。

### C

* C16 明确要求收敛几何，Phase 20 的 8 步结构不满足；
* C17 的 `k-l` 在环内，方法尚未建立；
* 乙酰胺 K=10/20 只证明“几何收敛不等于角度到位”。

### D

* 300 Ry 未运行；
* 即使通过，也只是单一几何上的 cutoff 受力收敛，不是基组收敛。

### E2

* 没有目标集群 `preflight.json`；
* 没有目标机 smoke；
* 因此 46 原子作业不得提交。

---

## 4. Phase 23 的新增可信度

| 改进 | 证据 |
|---|---|
| cutoff 判定不再必然 INVALID | `phase23_force_compare` + 29 项测试（250/300、250/350 正向；其它参数变化拒绝） |
| 力表缺陷被发现 | 本地 smoke 无 FORCES 块 → 无力表；带块 → 6 原子力表 |
| 判据不可篡改 | SHA 审计 + 篡改测试判 INVALID |
| promotion 不再接受自由文本 | evidence JSON + SHA + 绑定 + 上游 READY + 独立验证 |
| scheduler 参数来自 manifest | Python CSV 读取 + dry-run 测试 |
| smoke 必须真实 | 6 原子完整力表、exit、SCF、binary/data 指纹 |
| 续算不再“文件存在即可” | 输入/输出/资源 SHA、SCF、轨迹、WFN、restart、键长 |
| C16 不再人工声明收敛 | `--geometry-status` 被移除，强制 evidence |
| C17 不再夸大 | 1° 容差下 0 个 K 通过，环结构未验证 |

---

## 5. 解除条件（按顺序）

1. 用户提供目标集群与 allocation，执行 `preflight_phase23.sh`；
2. 提交 smoke，回收输出，生成 `TARGET_CLUSTER` 的 `smoke_qc.json`；
3. 提升 `force_convergence`，提交 300 Ry；
4. 运行 `phase23_force_compare.py`，生成 `cutoff_force_qc.json`；
5. PASS 后生成并提交优化器筛选；
6. 回收筛选输出，`phase23_upa_screen_analyze.py` 排序并选方案；
7. 分阶段续算至四项收敛（标注频率未验证）；
8. 生成 `geometry_evidence`，构建 C16 输入；
9. C17 另行建立并验证环耦合方法；
10. T1 真实签字后才能进入 F/G/H。

---

## 6. 不可提前宣布

* B/C/D/F/G/H 均不得写成 PASS；
* E1 PASS 不等于 E2；
* `READY_FOR_USER_HPC` 不是“已运行”；
* 本地 smoke 不是目标集群验证；
* 任何 `NOT_RUN` 都不能进入结果表。
