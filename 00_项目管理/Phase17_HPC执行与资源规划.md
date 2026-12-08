# Phase 17｜HPC 执行与资源规划

**日期：** 2026-12-08  
**目的：** 在**不申请付费 HPC、不上传科研文件、不自动提交作业**的前提下，给出 Phase 17 的 CP2K 执行方案、资源起点与作业包位置  
**状态：** `PLANNING_ONLY`；本机 **`BLOCKED_BY_MISSING_SOFTWARE`**（WSL 无法启动，Windows 无 CP2K）  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 本机边界

| 项 | 本机 |
|---|---|
| CPU | Intel Core i5-1135G7，4 核 8 线程，2.40 GHz |
| 物理内存 | 15.80 GiB（16,969,424,896 bytes）；Phase 17 实测空闲约 **4.85 GB** |
| WSL | Phase 16 可用（WSL1）；Phase 17 **无法启动**：`Wsl/Service/CreateInstance/CreateVm/ConfigureGpu/HCS/VM_E_INVALID_STATE`（另见 `WSL_E_NETNAME_DELETED`） |
| CP2K | Phase 16 在 WSL `/opt/micromamba/envs/cp2k/bin/cp2k.popt`；当前不可达 |
| xtb / ORCA / Psi4 / sqm | **未安装** |
| 生产级 T1 DFT | **不可行** |

### 1.1 Phase 16 已实测的边界（保留）

| 运行 | 结果 |
|---|---|
| T1 84 原子，50 Ry / 32 Å | 成功，16 SCF 步，E = −918.99377978 Ha |
| T1 84 原子，60 Ry / 32 Å | 成功，15 SCF 步，E = −913.08452643 Ha；峰值 RSS 1.66 GB；墙钟 129.6 s |
| T1 70 Ry / 32 Å | 启动 segfault |
| T1 50 Ry / 40 Å | 启动 segfault |
| T1 50 Ry + D3(BJ) / 显式 REL_CUTOFF / 紧 SCF | `mmap errno 12`，exit 139 |

**解释：** 本机边界在 60 Ry / 32 Å 附近；不能靠“少开线程”解决。Phase 17 **不重复**这些已确认失败的高内存计算。

---

## 2. Phase 17 作业包

| 作业包 | 路径 | 内容 | 状态 |
|---|---|---|---|
| UPA 构象 QM | `03_UPA分子研究/Phase17_UPA_QM/inputs/` | Neutral 5 + N9⁺ 5，各 `_sp` / `_opt` | **未提交/未执行** |
| UPA Slurm 数组 | `03_UPA分子研究/Phase17_UPA_QM/slurm/upa_conformer_jobs.slurm` | 10 个 `_sp` | **未提交** |
| T1 / complex 模板 | `04_MOF_MCOF/Phase16_DFT/*.inp` | 9 个生产模板 | 复用；**未运行** |
| 收敛计划 | `04_MOF_MCOF/Phase17_DFT/convergence_plan.csv` | 200/250/300/350 Ry × REL_CUTOFF × 盒子 | 计划 |
| E_int 协议 | `04_MOF_MCOF/Phase17_DFT/interaction_energy_protocol.md` | complex/host/guest 同设置 | 计划 |
| 片段修复 | `04_MOF_MCOF/Phase17_DFT/fragments/` | 2 组 complex/host/guest 45 Å 输入 | **已生成，未运行** |

> Phase 16 的 host/guest 模板用 40/30 Å，complex 用 45 Å；Phase 17 已把“统一 45 Å”列为执行前必须修复项。

---

## 3. 资源起点（规划，不是已验证最低需求）

| 任务 | 原子数 | 建议起点 | 说明 |
|---|---:|---|---|
| UPA 单点（47） | 46–47 | 8–16 核，32–64 GB | 250 Ry，TZV2P，30 Å 盒 |
| UPA 优化（47） | 46–47 | 16 核，64 GB | 200 步 BFGS |
| UPA 频率（47） | 46–47 | 16–32 核，64–128 GB | 3N 位移 |
| T1 单点（84） | 84 | 16–32 核，64–128 GB | 250 Ry，TZV2P，40→45 Å 盒 |
| T1 优化（84） | 84 | 32 核，128 GB 起 | 200 步 × 单点 |
| T1 频率（84） | 84 | 32–64 核，128–256 GB | 252 位移；磁盘高 |
| complex 单点（约 130） | 130 | 32–64 核，128–256 GB 起 | 45 Å 盒 |
| complex 优化 | 130 | 64 核，256 GB 起 | 数百步 |
| host/guest 冻结片段 | 84 / 46–47 | 16–32 核，64–128 GB | **必须与 complex 同 45 Å 盒** |
| 312 原子周期单点 | 312 | 64+ 核，256 GB 以上 | Phase 13 已 `mmap errno 12`；本阶段不重开 |

### 3.1 内存估算依据

- 实空间网格点数约随 `CUTOFF^{3/2}` 增长；250 Ry 相对 60 Ry 约 `(250/60)^{3/2} ≈ 8.5×`。
- TZVP→TZV2P 与 Zr DZVP-SR→TZV2P-SR 增加基函数与矩阵规模。
- 84 原子 60 Ry 已 1.66 GB；250 Ry + TZV2P 的 10–30 GB 量级是合理起点，**必须实测**。
- 130 原子复合物再乘 2–3 倍；频率再乘位移/磁盘开销。

**这些不是“已验证的最低内存”。**

---

## 4. Benchmark 顺序

不要直接跑 250 Ry 全优化。建议：

1. **水分子 smoke**：50 Ry / 12 Å，确认 CP2K、MPI、基组/赝势文件可用；
2. **UPA 47 原子 250 Ry 单点**：8–16 核 / 64 GB；记录墙钟、峰值 RSS、SCF 步数、能否收敛；
3. **T1 84 原子 200 Ry 单点**：16 核 / 64 GB / 45 Å；记录同上；
4. 若峰值 RSS < 50% 申请内存：升 250 Ry，再 300 Ry；
5. **T1 5 步优化**：记录每步墙钟/力，估算 200 步；
6. **complex 130 原子单点**：1 个最可信 Neutral 姿态；
7. **host/guest 冻结片段**：同 45 Å、同设置；
8. **E_int 收敛**：200/250/300 Ry × REL_CUTOFF 60/80/100 × 盒子 35/40/45；
9. 通过后再做 N9⁺、BTC-edge、BSSE、多构型；
10. 用实测数据更新本文件；不要用 50/60 Ry 线性外推。

### 4.1 收敛判据

- **E_int** 在 200/250/300 Ry 间变化 ≤0.5–1.0 kcal/mol；
- REL_CUTOFF 与盒子的 E_int 变化同量级；
- 基组 TZVP/TZV2P 变化必须报告；
- SCF `EPS_SCF 1e-6`，必要时 1e-7；
- 最大力 ≤4.5×10⁻⁴ Ha/bohr（优化）；
- 频率无真虚频（排除平动/转动零频）；
- 检查 Mulliken 电荷/自旋，确认 Zr(IV) d0 闭壳层或记录偏离；
- 不满足 → `NOT_CONVERGED`，不得输出正式 E_int。

---

## 5. 软件与文件

| 项 | 要求 |
|---|---|
| CP2K | 2026.2（与本地输入一致）；记录 `--version` 与二进制 SHA |
| 基组 | `BASIS_MOLOPT` + `BASIS_MOLOPT_UCL`（Zr TZV2P-MOLOPT-SR-GTH 在 UCL） |
| 赝势 | `GTH_POTENTIALS`（Zr q12、O q6、C q4、H q1、N q5、F q7） |
| D3 | `dftd3.dat`；`TYPE DFTD3(BJ)`；`REFERENCE_FUNCTIONAL PBEsol`；**运行前核实 PBEsol 条目** |
| MPI/OpenMP | 模板 `--ntasks=32/64`、`--cpus-per-task=2`；记录 `OMP_NUM_THREADS` |
| 输入 SHA | 每次运行保存 `.inp.sha256` |
| 输出 | `.out`、`.exit_code`、Slurm `.out/.err`、restart/wfn（如需要） |
| 磁盘 | T1 单点/优化 ≥20 GB；频率 ≥100 GB；复合物 ≥100 GB（估算，需实测） |

---

## 6. 风险登记

| # | 风险 | 等级 | 缓解 |
|---:|---|---|---|
| 1 | 250 Ry / 45 Å 内存超申请 | 高 | 先 200 Ry benchmark；申请 2× 估算 |
| 2 | 集群 CP2K 与本地输入不兼容 | 中 | 用集群模块；先水分子 smoke |
| 3 | 基组/赝势缺失 | 中 | 运行前 grep `BASIS_MOLOPT_UCL` / `GTH_POTENTIALS` |
| 4 | SCF 不收敛/落到不同解 | 高 | EPS_SCF 1e-6、MAX_SCF 100、多初猜；smearing 先 OFF |
| 5 | 频率出现真虚频 | 中 | 先优化到更紧的力；检查虚频模式 |
| 6 | BSSE 未做 | 中 | counterpoise 或基组敏感性；明确写“未修正” |
| 7 | 队列墙钟不足 | 中 | checkpoint/restart；分段优化 |
| 8 | 把 50/60 Ry 诊断当生产 | 高 | 明确 `METHOD_DIAGNOSTIC_ONLY` |
| 9 | 未审核 T1 就提交生产 | 高 | 门控检查表；无签字不提交 |
| 10 | host/guest/complex 盒子不一致 | **高** | **统一 45 Å；从复合物提取片段** |
| 11 | 把 MM 对和当 E_int | 高 | P6 明确标 `MM_PAIR_SUM...`；不拟合参数 |

---

## 7. 提交前检查表

- [ ] T1 已获人工结构化学批准，范围写明“局部节点”；
- [ ] UPA 电荷/原子类型/improper 已按 Phase 16/17 报告处理；
- [ ] DFT cutoff/基组/盒子/SCF 已收敛（200/250/300 Ry）；
- [ ] host/guest/complex 统一 45 Å 盒子；
- [ ] smearing OFF 先试；ON 时记录占据/熵；
- [ ] 输入 SHA、坐标 SHA、软件版本已记录；
- [ ] 基组/赝势/`dftd3.dat` 在集群上存在；
- [ ] Slurm 模块/分区/账户已替换；
- [ ] 先跑水分子/小体系 smoke；
- [ ] 运行后保存 `.out`、`.exit_code`、Slurm 日志；
- [ ] 失败作业归档，不挑选性删除；
- [ ] 不把真空 E_int 写成水相吸附自由能。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| 本机能否完成 Phase 17 生产级 DFT？ | **否**（`BLOCKED_BY_MISSING_SOFTWARE` / 内存边界） |
| 是否形成可执行 HPC 方案？ | **是**（资源表 + benchmark + 作业包 + 收敛计划） |
| 是否提交作业/申请付费资源/上传文件？ | **否** |
| 是否已验证 HPC 资源数字？ | **否**（规划起点，需 benchmark） |
| 是否可直接开展生产 MD？ | **否** |
