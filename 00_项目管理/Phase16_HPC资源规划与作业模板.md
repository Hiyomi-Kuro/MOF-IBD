# Phase 16｜HPC 资源规划与作业模板

**日期：** 2026-12-08  
**目的：** 在**不申请付费 HPC、不上传科研文件、不自动提交作业**的前提下，给出可执行的 CP2K 生产计算资源方案与 Slurm 模板  
**状态：** `PLANNING_ONLY`；本机生产级 T1 DFT 仍 **`BLOCKED_BY_MEMORY`**  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 本机边界（为什么需要 HPC）

| 项 | 本机 |
|---|---|
| CPU | Intel Core i5-1135G7，4 核 8 线程，2.40 GHz |
| 物理内存 | 15.80 GiB（16,969,424,896 bytes） |
| WSL | WSL1，Ubuntu 24.04.3，内核 4.4.0-22621-Microsoft |
| WSL 可用内存 | Phase 15 审计 5.48 GB；Phase 16 复跑时 4.68 GB |
| CP2K | 2026.2，`/opt/micromamba/envs/cp2k/bin/cp2k.popt`，SHA `a0be1089…d8e4` |
| 生产级 T1 | **不可行** |

### 1.1 已实测的边界

| 运行 | 结果 |
|---|---|
| T1 84 原子，50 Ry / 32 Å | 成功，16 SCF 步，E = −918.99377978 Ha |
| T1 84 原子，60 Ry / 32 Å | 成功，15 SCF 步，E = −913.08452643 Ha；峰值 RSS **1,663,352 kB（1.66 GB）**，墙钟 129.6 s |
| T1 70 Ry / 32 Å | 启动 segfault（`cp2k.F:386`） |
| T1 50 Ry / 40 Å | 启动 segfault |
| Phase 16 T1 50 Ry + D3(BJ) / 显式 REL_CUTOFF / 紧 SCF | 启动 segfault，`mmap errno 12`，exit 139（可用 4.68 GB） |
| 水分子 50 Ry / 12 Å | 成功，秒级 |
| 水二聚体 50 Ry / 12 Å | 成功，D3 对照 |

**解释：** 1.66 GB 只是 60 Ry 成功运行的进程 RSS；70 Ry 的失败发生在网格/FFT 分配瞬间，可能是 WSL1 的 mmap/fork 限制或瞬时内存峰值。无论哪种，本机边界在 **60 Ry / 32 Å** 附近，不能靠“少开几个线程”解决。

---

## 2. 任务分类与资源起点

以下是**规划起点**，不是已验证的最低需求；必须用 HPC 上的实际 benchmark 修正。

| 任务 | 原子数 | 建议起点 | 说明 |
|---|---:|---|---|
| UPA 47 原子 QM（单点/优化） | 46–47 | 8–16 核，32–64 GB | 250 Ry，TZV2P，30 Å 盒 |
| UPA 47 原子频率 | 46–47 | 16 核，64 GB | 3N 位移；UPA 较小 |
| T1 84 原子单点 | 84 | **16–32 核，64–128 GB** | 250 Ry，TZV2P，40 Å 盒 |
| T1 84 原子优化 | 84 | **32 核，128 GB 起步** | 200 步 × 单点；实际 10–30× 单点成本 |
| T1 84 原子频率 | 84 | **32–64 核，128–256 GB** | 252 个位移；磁盘/内存都高 |
| T1–UPA 复合物单点（约 130 原子） | 130 | **32–64 核，128–256 GB 起步** | 45 Å 盒 |
| T1–UPA 复合物优化 | 130 | 64 核，256 GB 起步 | 可能数百步 |
| 312 原子周期单点 | 312 | 64+ 核，256 GB 以上 | Phase 13 在 6.2 GB 空闲时 `mmap errno 12`；本阶段不重开 |
| 312 原子晶格优化 | 312 | 64–128 核，512 GB 或分阶段 | 数十步 SCF |

### 2.1 内存估算依据

- CP2K 的实空间网格点数约随 `CUTOFF^{3/2}` 增长；250 Ry 相对 60 Ry 约 `(250/60)^{3/2} ≈ 8.5×`。
- 基组从 TZVP 升到 TZV2P，基函数数量和矩阵规模增加；Zr 从 DZVP-SR 升到 TZV2P-SR 也增加。
- 84 原子 60 Ry 已 1.66 GB；250 Ry + TZV2P 的 10–30 GB 量级是合理起点，但**必须实测**。
- 130 原子复合物再乘 2–3 倍；频率再乘位移/磁盘开销。
- 这些数字**不是**“已验证的最低内存”；不要用它们申请刚好卡边的节点。

---

## 3. Slurm 模板

目录：`04_MOF_MCOF/Phase16_DFT/slurm/`

| 模板 | 任务 | 任务数 | 内存 | 墙钟 | 备注 |
|---|---|---:|---:|---:|---|
| `t1_single_point.slurm` | T1 单点 | 32 | 128 GB | 24 h | 250 Ry / TZV2P / 40 Å |
| `t1_geo_opt.slurm` | T1 优化 | 32 | 128 GB | 72 h | BFGS 200 步 |
| `t1_frequency.slurm` | T1 频率 | 64 | 256 GB | 120 h | 全 Hessian |
| `upa_qm.slurm` | UPA QM | 8 | 32 GB | 4 h | 中性/N9⁺ |
| `complex_single_point.slurm` | 复合物单点 | 64 | 256 GB | 48 h | 130 原子 |
| `batch_configurations.slurm` | 12 个代表构型 | 64 | 256 GB | 72 h | `--array=0-11` |

每个模板都包含：

- `module purge` / `module load cp2k/2026.2-openmpi` **占位**（目标集群必须替换为实际模块）；
- `#SBATCH --ntasks` / `--cpus-per-task=2` / `--mem` / `--time`；
- `sha256sum <input>.inp > <input>.inp.sha256`；
- `srun cp2k.psmp -i ... -o ...`；
- `echo "exit_code=$rc" > <input>.exit_code`；
- 注释明确“未提交；需 T1 化学审核 + DFT 收敛门控通过”。

**未做：** 未申请付费 HPC、未上传任何科研文件、未提交任何外部作业。

---

## 4. HPC benchmark 计划（拿到资源后第一步）

不要直接跑 250 Ry 全优化。建议：

1. **T1 单点 200 Ry**：16 核 / 64 GB / 40 Å 盒；记录墙钟、峰值 RSS、SCF 步数、是否收敛。
2. 若峰值 RSS < 50% 申请内存，升到 **250 Ry**；再升 **300 Ry**。
3. **T1 5 步优化**（200 或 250 Ry）：记录每步墙钟/力；估算 200 步成本。
4. **UPA 47 原子 250 Ry**：单点 + 5 步优化；校准小体系成本。
5. **T1–UPA 单点**：用 1 个代表构型，测 130 原子成本。
6. **频率**：先做 UPA 频率，再做 T1 部分 Hessian/全 Hessian；确认磁盘配额。
7. 用实测数据更新本文件的资源表；不要用本地 50/60 Ry 线性外推。

### 4.1 收敛判据（建议）

- 总能量：200/250/300 Ry 之间每原子变化 ≤1–2 meV；
- 最大力：优化收敛 ≤4.5×10⁻⁴ Ha/bohr（≈0.023 eV/Å），并检查残余力分布；
- SCF：`EPS_SCF 1e-6`，outer SCF 收敛，无 smearing 异常占据；
- 频率：无真正虚频（排除整体平移/转动零频）；
- 电荷/自旋：检查 Mulliken/自旋，确认 Zr(IV) d0 闭壳层假设或记录偏离。

---

## 5. 软件、MPI/OpenMP 与文件

| 项 | 要求 |
|---|---|
| CP2K | 2026.2（与本地输入一致）；记录 `cp2k.psmp --version` 和二进制 SHA |
| 基组文件 | `BASIS_MOLOPT` + `BASIS_MOLOPT_UCL`（Zr TZV2P-MOLOPT-SR-GTH 在 UCL） |
| 赝势 | `GTH_POTENTIALS`（Zr q12、O q6、C q4、H q1、N q5、F q7） |
| D3 | `dftd3.dat`；`TYPE DFTD3(BJ)`；`REFERENCE_FUNCTIONAL PBEsol` |
| MPI/OpenMP | 模板用 `--ntasks=32/64`、`--cpus-per-task=2`；实际按集群调优，记录 `OMP_NUM_THREADS` |
| 输入 SHA | 每次运行保存 `.inp.sha256` |
| 输出 | 保存 `.out`、`.exit_code`、Slurm `.out/.err`、restart/wfn（如需要） |
| 磁盘 | T1 单点/优化 ≥20 GB；频率 ≥100 GB；复合物 ≥100 GB（估算，需实测） |

---

## 6. 风险登记

| # | 风险 | 等级 | 缓解 |
|---:|---|---|---|
| 1 | 250 Ry / 40 Å 内存超申请 | 高 | 先 200 Ry benchmark；逐步升；申请 2× 估算 |
| 2 | `cp2k.psmp` 与集群 MPI 不兼容 | 中 | 用集群提供的 CP2K 模块；记录 MPI 版本；先跑水分子 smoke |
| 3 | 基组文件缺失（Zr TZV2P 不在 BASIS_MOLOPT） | 中 | 同时加载 `BASIS_MOLOPT_UCL`；运行前 `grep` 核实 |
| 4 | SCF 不收敛/落到不同解 | 高 | `EPS_SCF 1e-6`、MAX_SCF 100、smearing、多初猜、检查能隙 |
| 5 | 频率出现真虚频 | 中 | 先优化到更紧的力；检查虚频模式；必要时降对称/加约束 |
| 6 | BSSE 未做 | 中 | counterpoise 或基组敏感性；报告中明确 |
| 7 | 队列墙钟不足 | 中 | checkpoint/restart；分段优化；先短 benchmark |
| 8 | 把 50/60 Ry 诊断能量当生产 | 高 | 明确 `METHOD_DIAGNOSTIC_ONLY`；不用于 E_int |
| 9 | 未审核 T1 就提交生产 | 高 | 门控检查表；无签字不提交 |

---

## 7. 提交前检查表（未来使用）

- [ ] T1 已获人工结构化学批准，批准范围写明“局部节点”而非“周期吸附”；
- [ ] UPA 电荷/原子类型/improper 已按 Phase 16 报告处理（或明确条件性接受）；
- [ ] DFT cutoff/基组/SCF 已收敛（200/250/300 Ry 数据）；
- [ ] 输入 SHA、坐标 SHA、软件版本已记录；
- [ ] 基组/赝势文件在集群上存在；
- [ ] Slurm 模块/分区/账户已替换；
- [ ] 先跑水分子/小体系 smoke；
- [ ] 运行后保存 `.out`、`.exit_code`、Slurm 日志；
- [ ] 失败作业归档，不挑选性删除；
- [ ] 不把真空 E_int 写成水相吸附自由能。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| 本机能否完成生产级 T1 DFT？ | **否**（`BLOCKED_BY_MEMORY`） |
| 是否形成可执行 HPC 方案？ | **是**（资源表 + benchmark 计划 + Slurm 模板） |
| 是否提交作业/申请付费资源/上传文件？ | **否** |
| 是否已验证 HPC 资源数字？ | **否**（规划起点，需 benchmark） |
| 是否可直接开展 UPA@MOF-808 生产 MD？ | **否**（P2/P5/P6 门控未过） |
