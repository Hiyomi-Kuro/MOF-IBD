# Phase 15｜T1 DFT 收敛性与资源报告

**日期：** 2026-12-08  
**对象：** T1 v2 candidate（84 原子，C18H28O32Zr6）CP2K 2026.2 PBEsol-D3 单点/截断敏感性  
**状态：** **`METHOD_DIAGNOSTIC_ONLY`**；未达到生产级；周期 312 原子仍 **`BLOCKED_BY_MEMORY`**  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

在本机 WSL1（可用内存约 5.5–8 GB）上：

- **50 Ry、32 Å 盒、PBEsol-D3、EPS_SCF 1×10⁻⁴**：16 步收敛，E = **−918.99377978 Ha**；
- **60 Ry、32 Å 盒、同设置**：15 步收敛，E = **−913.08452643 Ha**；
- 两者相差 **5.90925335 Ha（≈160.8 eV）**；
- **70 Ry 在启动阶段 segfault**（`cp2k.F:386`），**50 Ry + 40 Å 盒也在启动阶段 segfault**；80/100 Ry 未再尝试。

**因此：** 本机只能完成 84 原子簇的低截断诊断，**不能**声称 cutoff 收敛，也**不能**把 50 或 60 Ry 的能量用于任何吸附/结合能。50 与 60 Ry 的 5.9 Ha 差异说明当前设置下总能量对网格/截断高度敏感；需要 ≥200 Ry、稳健 SCF、几何优化和更高内存节点。

---

## 2. 输入审计

| 项 | 设置 | 评价 |
|---|---|---|
| 程序 | CP2K 2026.2（`cp2k.popt`/`cp2k.psmp` SHA `a0be1089…d8e4`） | 与 Phase 14 一致 |
| 方法 | Quickstep，PBEsol（PBE + PBEsol 参数化）+ DFT-D3(BJ) | 与 Yang 2021 的 PBEsol-D3 方向一致 |
| 基组 | Zr **DZVP-MOLOPT-SR-GTH**；O/C/H **TZVP-MOLOPT-GTH** | Zr 为 SR-DZVP，不是 TZV2P；生产应做基组敏感性 |
| 赝势 | GTH-PBE-q12 (Zr)、q6 (O)、q4 (C)、q1 (H) | 与基组匹配 |
| 截断 | 50 / 60 Ry；`NGRIDS 4` | 远低于 Yang 2021 的 200 Ry |
| SCF | `EPS_SCF 1.0E-4`，`MAX_SCF 30`，`SCF_GUESS ATOMIC` | 诊断级；未做 smearing/多初猜 |
| Poisson | `PERIODIC NONE`，`PSOLVER ANALYTIC` | 孤立簇；32 Å 盒 |
| 盒 | 32 × 32 × 32 Å（另试 40 Å） | 簇半径约 6.5 Å；32 Å 盒有约 9 Å 真空 |
| 电荷/多重度 | 0 / 1 | 与 T1 形式电荷/闭壳层假设一致 |
| 坐标 | `T1_v2_candidate.xyz`（重原子同 v1，甲基 H 修正） | 未优化 |
| 输出目录 | `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/` | 每次运行独立目录 |

**输入审计结论：** 输入在语法和化学计量上自洽；但 **cutoff 远低于生产、Zr 基组偏小、无 smearing、无几何优化、无频率、无 BSSE**。这些不是“调一个参数就能生产”的问题，而是资源/方法级别的问题。

---

## 3. 截断敏感性结果

| 运行 | Cutoff / Ry | 盒 / Å | 状态 | 退出 | 墙钟 / s | 峰值总 RSS / kB | E / Ha | SCF 步 |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| `cut50_box32` | 50 | 32 | **收敛** | 0 | 120.5 | 未单独采样 | **−918.993779782448883** | 16 |
| `cut60_box32` | 60 | 32 | **收敛** | 0 | 129.6 | **1,663,352** | **−913.084526429374591** | 15 |
| `cut70_box32` | 70 | 32 | 启动 segfault | 139 | — | — | — | — |
| `cut50_box40` | 50 | 40 | 启动 segfault | 139 | — | — | — | — |
| `cut80_box32` | 80 | 32 | 未运行 | — | — | — | — | — |
| `cut100_box32` | 100 | 32 | 未运行 | — | — | — | — | — |

**能量差：**

\[
E(50\,\mathrm{Ry}) - E(60\,\mathrm{Ry}) = -5.909253353\ \mathrm{Ha} \approx -160.8\ \mathrm{eV}
\]

**解释：**
- 这不是“cutoff 收敛到 5.9 Ha 误差”的正常曲线；正常总能量应随 cutoff 单调/平滑收敛到 <0.01 Ha 量级。
- 50 和 60 Ry 的 SCF 都“收敛”了，但收敛到不同总能量，说明当前网格/截断下总能量对密度积分高度敏感，或两个 SCF 落到了不同解。
- **不同 cutoff 的总能量不能直接比较为吸附能**；本表只用于判断“能否在本机完成更高精度单点”，答案是**不能**。
- Phase 14 的 v1 50 Ry 结果 E = **−917.877327612706267 Ha**（12 步，EPS_SCF 1×10⁻³，缺陷甲基 H）与本阶段 v2 50 Ry **不可比**：几何不同、SCF 阈值不同、H 位置不同。

**与 Phase 14 的对比：**

| 运行 | 几何 | Cutoff | EPS_SCF | E / Ha | 状态 |
|---|---|---:|---:|---:|---|
| Phase 14 `T1_diag_50Ry` | v1（甲基 H 缺陷） | 50 | 1e-3 | −917.8773276 | 诊断 |
| Phase 15 `cut50_box32` | v2（甲基 H 修正） | 50 | 1e-4 | −918.9937798 | 诊断 |
| Phase 15 `cut60_box32` | v2 | 60 | 1e-4 | −913.0845264 | 诊断 |

---

## 4. 内存与运行时边界

| 观察 | 数据 |
|---|---|
| 60 Ry 成功运行的峰值总 RSS | **1.66 GB** |
| 70 Ry 启动失败 | `cp2k.F:386` segfault；WSL 报 `fork: Cannot allocate memory` |
| 50 Ry + 40 Å 盒启动失败 | 同上 |
| WSL 可用内存 | 审计时 5.48 GB；运行中波动 |
| CP2K 进程 | 直接 `cp2k.popt`（单 rank）比 `mpirun` 稳定；系统 OpenMPI 4.1.6 与 CP2K 的 PMIx 不兼容，conda Hydra 5.0.2 也会在部分输入上 segfault |
| 结论 | 本机内存边界约在 60 Ry / 32 Å 盒附近；70 Ry 或更大盒不可行 |

**归档：** 失败的 mpirun 输出 T1v2_cut50_box32_b.out 与空 stdout/stderr 日志已移至 .tmp/runs/2026-12-08/phase15/cp2k_failed_and_logs/，不留在正式运行目录。

**注意：** 1.66 GB 只是 CP2K 进程 RSS，不是“70 Ry 需要 1.66 GB”。70 Ry 的启动失败可能是网格/FFT 分配瞬间超过可用内存，也可能是 WSL1 的 mmap/fork 限制。无论哪种，本机都不能可靠完成。

---

## 5. 生产级 T1 DFT 的资源方案（建议，未申请）

| 任务 | 建议资源 | 依据 |
|---|---|---|
| 84 原子 T1 单点/优化（≥200 Ry，TZV2P/TZV2P-MOLOPT） | **16–32 核，≥64 GB RAM** | 本机 60 Ry 已 1.66 GB；200 Ry + 更大基组/盒预计 10–30 GB 级；留安全余量 |
| 84 原子 T1 频率 | 32 核，≥128 GB | 频率需要更多内存/磁盘 |
| 312 原子周期单点（PBEsol-D3，Γ 点） | **64 核以上，≥256 GB RAM**（最低不低于 128 GB） | Phase 13 在 6.2 GB 空闲时 `mmap errno 12`；周期 FFT + 128 原子 O + 24 Zr |
| 312 原子晶格优化 | 64–128 核，≥512 GB 或分阶段 | 数十步 SCF |
| 存储 | ≥100 GB | 波函数、D3、轨迹、restart |
| 软件 | CP2K 2026.2，GTH/MOLOPT，D3，MPI+OpenMP | 与本地输入一致 |
| 运行时间 | 312 原子单点数十至数百 CPU-core·h；T1 优化数十 core·h | 需实际 benchmark 修正 |

**未做：** 未申请付费 HPC、未上传任何科研文件、未使用未经授权的商业软件。

**Slurm 模板：**
- `04_MOF_MCOF/Phase15_T1_DFT/slurm_templates/t1_optimization.slurm`（32 核 / 64 GB / 48 h）；
- `04_MOF_MCOF/Phase15_T1_DFT/slurm_templates/periodic_single_point.slurm`（64 核 / 256 GB / 72 h）。

模板只含 `#SBATCH` 与 `srun cp2k.psmp`，**未提交**；目标集群需替换 module/路径。

---

## 6. 方法学建议（生产前必须做）

1. **Cutoff 收敛：** 至少 200/250/300 Ry；总能量差 <1–5 meV/atom 才可接受；不能只看 50/60 Ry。
2. **基组：** Zr 从 DZVP-MOLOPT-SR 升到 TZV2P-MOLOPT；O/C/H 做基组敏感性。
3. **SCF：** 加 smearing（Fermi 或 Methfessel-Paxton）、多初猜、`MAX_SCF` ≥100；检查 Mulliken/自旋。
4. **几何：** T1 v2 先做 200 Ry 优化；频率确认无虚频；再谈单点。
5. **BSSE：** 至少对 T1–UPA 复合物做 counterpoise 或明确说明局限。
6. **溶剂：** 真空 vs 水相（隐式/显式）敏感性；不能把真空 E_int 写成水相吸附自由能。
7. **自旋/电荷：** 验证 Zr(IV) d0 闭壳层；检查是否出现氧空位/混合价。
8. **结构化学签字：** T1 仍是 `STRUCTURE_CHEMISTRY_REVIEW_PENDING`；未签字前不得把优化结果用于吸附。

---

## 7. 判定

| 问题 | 判定 |
|---|---|
| 能否在本机完成 84 原子 50/60 Ry 单点？ | **能**（诊断级） |
| 能否在本机完成 70 Ry / 40 Å 盒？ | **不能**（启动 segfault） |
| 能否在本机完成 100 Ry？ | **未尝试；预期不能** |
| cutoff 是否收敛？ | **否**（50 vs 60 Ry 差 5.9 Ha） |
| 是否完成几何优化/频率/BSSE？ | **否** |
| 是否可称“生产级 T1 DFT”？ | **否**（`METHOD_DIAGNOSTIC_ONLY`） |
| 312 原子周期 DFT 是否解阻？ | **否**（`BLOCKED_BY_MEMORY`） |
| 是否已准备 HPC 资源方案/模板？ | **是**（建议 + Slurm 模板，未提交） |

**总体：`METHOD_DIAGNOSTIC_ONLY`（T1）+ `BLOCKED_BY_MEMORY`（周期）。**  
**可以声称：** “CP2K 能在本机对 84 原子 T1 v2 完成 50/60 Ry 诊断单点；70 Ry 和 40 Å 盒受内存限制。”  
**不可以声称：** “T1 DFT 已收敛”或“可以用 50/60 Ry 能量算 UPA 结合能”。
