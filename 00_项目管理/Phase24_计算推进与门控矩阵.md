# Phase 24 计算推进与门控矩阵

**日期：** 2026-12-11
**总体：** `CONDITIONAL_GO`
**一句话：** 代码、证据链、bundle 与独立验证已就位；目标 HPC 未授权，300 Ry 未运行，UPA 几何未收敛，因此 B/C/D 仍 `PARTIAL`，E2 `NOT_VERIFIED`。

---

## 1. 门控矩阵

| 门控 | 状态 | 依据 | 缺口 |
|---|---|---|---|
| **A：T1** | `BLOCKED` | 11 项人工审核仍 `PENDING`；Phase 24 未代签 | 真实结构化学专家签字；`T1_acetate` 与 `T1_BTC_edge` 不得视为等价 |
| **B：UPA QM** | `PARTIAL` | 筛选/续算/分析器完成；WFN 解析器已用 6 次真实 CP2K 运行标定；门控拒绝无 cutoff QC 的输入 | 无筛选输出、无收敛几何、`WFN_UPA_VERIFIED=false` |
| **C：UPA 力场** | `PARTIAL` | C16 生成器强制单帧收敛几何 + cutoff 一致；C17 方法状态已量化 | C16 未生成（无收敛几何）；C17 无环耦合坐标 |
| **D：DFT** | `PARTIAL` | 判据 SHA 审计通过；cutoff-only 判定 + 环境同构检查 + 原始文件重算 | 300 Ry 未运行；无逐原子对照；基组未验证 |
| **E1：HPC 软件与 bundle** | `PASS` | Phase 24 bundle 2 输入 / 13 静态文件；独立验证 `ok=true`；提交器 argv + 真实轮询；运行器四级内存口径 | 仅作业包层 |
| **E2：目标 HPC** | `NOT_VERIFIED` | 无 preflight、无 smoke、无真实作业 | 目标机 preflight + smoke QC + 资源记录 |
| **F：局部 QM** | `BLOCKED` | T1 未批准 | 不得运行 host/guest/complex QM；不得生成 E_int/BSSE |
| **G：交叉力场** | `NO_GO` | 无多姿态 QM 能量/力参考 | — |
| **H：生产 MD** | `NO_GO` | 交叉参数、水模型、离子模型、稳定性均未验证 | — |

E1 与 E2 分离：bundle 静态验证 PASS ≠ 目标集群可执行。

---

## 2. 本阶段真实执行的计算

| 计算 | 体系 | 规模 | 结果 |
|---|---|---|---|
| WFN 写出（`SCF_GUESS ATOMIC`，`&RESTART ON`） | 水二聚体 | 6 原子 / 300 Ry | exit 0，11 步 SCF，5636 B WFN，107 s |
| WFN 读取（匹配 PROJECT 名） | 水二聚体 | 6 原子 / 300 Ry | exit 0，**1 步 SCF**，18 s |
| WFN 缺失 | 水二聚体 | 6 原子 / 300 Ry | exit 0，11 步，`This file does not exist`，回退 ATOMIC |
| WFN 文件名不匹配 | 水二聚体 | 6 原子 / 300 Ry | exit 0，11 步，同上 |
| WFN 损坏（截断，无 stderr） | 水二聚体 | 6 原子 / 300 Ry | exit 2，停在 SCF 前 |
| WFN 损坏（截断，捕获 stderr） | 水二聚体 | 6 原子 / 300 Ry | exit 2，`Unformatted file structure has been corrupted` |
| 46 原子 300 Ry 受力 | UPA | 46 原子 | **未运行**（本机空闲 5.8 GB / WSL 2.63 GB < 11.9 GB；无 HPC 授权） |
| 优化器筛选 | UPA | 46 原子 | **未生成输入**（无 cutoff QC） |
| 续算 s1–s4 | UPA | 46 原子 | **未生成** |
| C16 扫描 | UPA | 46 原子 | **未生成**（无收敛几何） |
| C17 曲线 | UPA | 46 原子 | **未生成**（无方法） |
| host/guest/complex QM | — | — | **未运行**（T1 BLOCKED） |
| 生产 MD/PMF/GCMC | — | — | **未运行**（G/H NO_GO） |

所有本机运行均为 `LOCAL_REFERENCE_BUILD`，不构成目标集群验证。

---

## 3. 为什么 B/C/D 不能升级

### B

* cutoff 未验证 → 不能确定筛选 cutoff；
* 没有筛选运行 → 没有选择；
* 没有 UPA 阶段 → `WFN_UPA_VERIFIED=false`；
* 没有四项收敛几何。

### C

* C16 强制要求单帧收敛几何与一致 cutoff；Phase 20 的 8 步结构不满足；
* C17 的 `k-l` 在环内，环耦合集体坐标尚未建立；
* 乙酰胺 K=10/20 只证明「几何收敛 ≠ 角度到位」。

### D

* 300 Ry 未运行；
* 即使通过，也只是单一几何上的 cutoff 受力收敛，不是基组收敛；
* 历史 250 Ry 缺 binary/data 指纹，必须先重跑。

### E2

* 无 `preflight.json`；
* 无目标机 smoke；
* 因此 46 原子作业不得提交。

---

## 4. Phase 24 新增可信度

| 改进 | 证据 |
|---|---|
| 几何证据与 trajectory 真正分离 | `extract_final_xyz` + 单帧强制 + ≤1e-8 Å 一致性；22 项测试 |
| C16 不再可能读第一帧 | `read_single_frame`；12 项测试 |
| C16 不再接受缺失 cutoff | `GEOMETRY_CUTOFF_MISSING`；2 项测试 |
| scope 不能自我声明 | 无 `--scope`；preflight + 运行记录推导；27 项 gate 测试 |
| cutoff QC 从原始文件重算 | `recompute()` + 指标篡改检测；13 项测试 |
| screen QC 从原始输出重算 | `validate_analysis`；14 项测试 |
| promotion 按作业 | `promote_job` + 原子写 + 追加日志；350 Ry 晋级测试 |
| 提交器无 shell、真并发 | argv + `shell=False` + squeue/qstat 轮询；18 项测试 |
| 内存口径正确 | sacct > cgroup > 进程树 > launcher（单独字段） |
| WFN 读取判据来自真实实验 | 6 次 CP2K 运行的日志签名；14 项测试 |
| 正向 SCF 证据 | 无 success 行即 `INVALID` |

---

## 5. 解除条件（按顺序）

1. 用户提供目标集群与 allocation；
2. `preflight_phase24.sh` → `preflight.json`（`status=PASS`）；
3. smoke 提交 → 回收 → `phase24_hpc_gate.py smoke-qc`（scope 由证据推导）；
4. 按作业提升 `force_convergence`；
5. 提交 300 Ry；回收输出；
6. 目标 build 上重跑 250 Ry 作为 `--reference-rerun`；
7. `phase24_force_compare.py compare` → `phase24_hpc_gate.py force-qc`；
8. PASS 后生成筛选输入、提交、分析、按作业提升续算；
9. 分阶段续算至四项收敛（标注频率未验证）；
10. 生成 `geometry_evidence`（单帧），构建 C16；
11. C17 另行建立并验证环耦合方法；
12. T1 真实签字后才进入 F/G/H。

---

## 6. 不可提前宣布

* B/C/D/F/G/H 均不得写成 PASS；
* E1 PASS ≠ E2；
* `READY_FOR_USER_HPC` ≠ 已运行；
* 本地 6 原子 WFN 实验 ≠ UPA WFN 验证；
* 任何 `NOT_RUN` / `WAIT_*` 都不能进入结果表。
