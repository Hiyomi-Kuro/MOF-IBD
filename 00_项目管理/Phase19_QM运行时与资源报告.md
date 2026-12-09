# Phase 19｜QM 运行时与资源报告

**日期：** 2026-12-09
**探测方式：** 只读命令行探测 + 实际 CP2K 运行的 `.run.txt` / `.resources` 记录
**原则：** 不安装软件、不修改 WSL 设置、不终止系统进程（只终止本阶段自己启动的作业）

---

## 1. 结论摘要

| 项 | 状态 |
|---|---|
| CP2K 2026.2（WSL1） | **可用**，binary SHA-256 与 Phase 18 完全相同 |
| WSL2 `Ubuntu-24.04` | **本阶段可启动**（Phase 18 为 `ERROR_COMMITMENT_LIMIT`），但**没有 CP2K** |
| 物理内存 | 15.8 GB；本阶段可用 5.6–6.3 GB（随 Windows 侧负载波动） |
| CPU | 8 逻辑核 |
| D: 剩余空间 | 60.2 GB |
| 串行 vs 并行 | **必须串行**：两个 CP2K 作业并行会把可用内存压到 0.7 GB 并进入 swap，单步时间从 ~8 s 涨到 15–20 s，并导致一个作业被 OOM 杀死（见 §6） |
| Python 环境 | PATH 上的 `python` 是 **3.8.10**，项目固定包是 **3.12**；必须用 `py -3.12` + 手工 `PYTHONPATH`（见 §5） |

---

## 2. CP2K 运行时

```
binary      /opt/micromamba/envs/cp2k/bin/cp2k.psmp
version     CP2K version 2026.2
revision    7bdc449
compiler    GCC 15.3.0
flags       omp libint fftw3 libxc elpa parallel scalapack mpi_f08 cosma libxs
            libxsmm plumed2 spglib sirius libtorch hdf5 trexio
binary SHA  a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4
data dir    /opt/micromamba/envs/cp2k/share/cp2k/data
```

| 数据文件 | SHA-256（与 Phase 18 逐字节相同） |
|---|---|
| `BASIS_MOLOPT` | `686dd72e7601ee41d4a173e4c7c3946f1e750f03095090f44d3821c180a81a61` |
| `BASIS_MOLOPT_UCL` | `71789c403362b4072f47e7ebb8cbc89e215a3eda5d54059ead597cebf965e413` |
| `GTH_POTENTIALS` | `5a9bfbc3b37a55917ade4fb704b80546d210d843759b94e3915e74acfc3fafb2` |
| `dftd3.dat` | `4aa1e246a1661bb875590a67229cbc0747e9ad5e11ec1b8e47bce30db866dd1d` |

**运行方式：** 单 rank `cp2k.psmp` + OpenMP，`OMP_NUM_THREADS` 3–4，`OPENBLAS_NUM_THREADS=1`。
每次运行都在输入旁写 `.run.txt`（binary、数据目录、线程数、输入 SHA-256、UTC 起止时间）、`.exit_code`、`.resources`（墙钟、峰值 RSS、当时的 `/proc/meminfo`）。

---

## 3. WSL 状态

| Distro | 版本 | 状态 | 内核 | CP2K |
|---|---|---|---|---|
| `phase13-ubuntu` (WSL1) | 1 | **可用** | `4.4.0-22621-Microsoft` | **有**（2026.2） |
| `Ubuntu-24.04` (WSL2) | 2 | **可启动** | `6.18.58.1-microsoft-standard-WSL2` | **无** |
| `phase13-alpine` (WSL1) | 1 | 未使用 | — | — |

WSL2 实测：8 核、15 GB 总内存、14 GB 可用、4 GB swap。Phase 18 记录的 `ERROR_COMMITMENT_LIMIT` **本阶段未复现**——说明当时是 Windows 侧提交内存被占满（`igfxextN` 33 GB）导致的暂时状态，不是 WSL2 本身不可用。

**但是：** WSL2 里没有 CP2K，而"安装软件"在本阶段被明确禁止。因此本阶段所有 QM 仍然只在 WSL1 上跑。**不得**把"WSL2 能启动"写成"算力提升"。

---

## 4. 内存与串行化策略（本阶段最重要的运维结论）

| 观测 | 数据 | 结论 |
|---|---|---|
| ZrO₂ 三原子作业峰值 RSS | **4191 MB** | 三原子就要 4.2 GB——大头是 CP2K/libtorch 固定开销 |
| UPA 46 原子作业峰值 RSS | **≈ 5.6 GB** | 46 原子只比三原子多 1.4 GB |
| 两作业并行时的可用内存 | 744 MB（swap 用掉 3.4 GB） | 进入 swap |
| 两作业并行时的单步时间 | 15–20 s（串行 8 s） | 慢 2 倍以上 |
| 并行期间被杀的作业 | `zro2_D_broyden_alpha_0.05.out` 停在 SCF 步 17，无 exit code | OOM，不是 CP2K 错误 |

**由此确定的执行策略：**

1. 任一时刻**只跑一个** CP2K 作业；
2. 长作业（几何优化）用 `OMP_NUM_THREADS=4`；
3. 失败/被杀的作业保留原始 `.out`，并在报告中明确标注原因是内存而非算法失败。

---

## 5. Python 环境（必须记录的可移植性问题）

```
PATH 上的 python : D:\Python3.8.10\python.exe   (3.8.10)   ← 不是项目环境
项目固定包       : 07_科研代码/environments/python-3.12.10-site-packages
可用的 3.12      : C:\Users\Helioscope\AppData\Local\Python\pythoncore-3.12-64\python.exe
```

`07_科研代码/scripts/set_workspace_env.ps1` 会检查 `python --version` 是否为 3.12，在 3.8 上**直接抛错**。本阶段使用的实际调用方式：

```powershell
$env:PYTHONPATH="<root>\07_科研代码\environments\python-3.12.10-site-packages;<root>\07_科研代码\src;<root>\07_科研代码\scripts"
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
py -3.12 -m unittest discover -s "07_科研代码\tests" -p "test_*.py"
```

验证：`numpy 2.5.4`、`scipy 1.18.1`、`rdkit 2026.09.1`、`gemmi 0.7.5` 均可导入。

**未修改** `set_workspace_env.ps1`（属于可移植性基础设施，改动会影响其它机器）；只在本文件记录绕行方式。

---

## 6. 本阶段实际运行的资源记录

| 作业 | 体系 | 步数 | 墙钟 | 峰值 RSS | 结果 |
|---|---|---:|---:|---:|---|
| `zro2_A_default_broyden` | ZrO₂ 3 原子 | 100 SCF | ≈ 14 min | —（包装被打断） | SCF_NOT_CONVERGED |
| `zro2_B_broyden_alpha_0.2` | ZrO₂ 3 原子 | 54 SCF | **492 s** | **4191 MB** | 收敛 |
| `zro2_C_broyden_alpha_0.1` | ZrO₂ 3 原子 | 67 SCF | **657 s** | **4194 MB** | 收敛 |
| `zro2_D_broyden_alpha_0.05` | ZrO₂ 3 原子 | 17（被杀） | — | — | **OOM 杀死，无 exit code** |
| `upa_neutral_m5_300_30_wavelet` | UPA 46 原子 | 3 SCF（人工停止） | 649 s | ≈ 5.4 GB（`ps` 实测） | OPERATOR_STOP |
| `upa_neutral_c1_geo_opt` | UPA 46 原子 | 2 个几何步 | 见 UPA 报告 | **10.1 GB**（同规模单点实测） | `GEO_OPT_PARTIAL`（人工停止） |

**WAVELET 泊松求解的实测代价（用于否决该方案）：**

| 求解器 | 盒子 | CUTOFF | 单 SCF 步 |
|---|---|---:|---:|
| `ANALYTIC` | 30 Å | 250 Ry | 23 s（Phase 18） |
| `ANALYTIC` | 30 Å | 300 Ry | 33–40 s（本阶段） |
| `WAVELET` | 30 Å | 300 Ry | **170.6 s / 208.1 s**（前两步） |

即 WAVELET 在本机比 ANALYTIC 慢 **5–6 倍**。这直接否决了"用 WAVELET 消除 30 Å 盒子敏感性"的方案：一个 46 原子单点将需要约 70 分钟。

---

## 7. 磁盘与归档

- D: 剩余 60.2 GB；
- 所有中间产物、失败运行、测试夹具有序放在 `.tmp/runs/2026-12-09/phase19/`；
- 正式运行证据（输入/输出/退出码/资源）留在主题目录 `03_UPA分子研究/Phase19_*`、`04_MOF_MCOF/Phase19_*`。

---

## 8. 运行结束时的复查结果

| 检查 | 结果 |
|---|---|
| 没有 CP2K 进程残留 | **确认**（`ps` 计数 0） |
| 内存恢复 | WSL `free -m`：可用 **9905 MB**（收尾时），无 swap 压力 |
| 正式 `.out` 与 `.inp` 配对 | 配对；例外已在 §6 明确标注（`zro2_A`/`zro2_D` 包装被打断或 OOM，`m5` 人工停止） |
| `.resources` | 已写（早期 `m5` 的采样器用 `VmHWM` 失败，峰值 RSS 记为 0；改用 `ps` 采样后正常） |
| 峰值 RSS 实测 | ZrO₂ 4.19 GB；UPA 46 原子 **10.1 GB**（300 Ry/30 Å，25 min/点）；乙酰胺 2.4 GB |
| 根目录散落文件 | CP2K 曾把 geo_opt 的 `-pos-1.xyz` / `-1.restart` / `-BFGS.Hessian` 写到**项目根**，已移回 `geo_opt/`；根目录现无 Phase 19 散落文件 |
