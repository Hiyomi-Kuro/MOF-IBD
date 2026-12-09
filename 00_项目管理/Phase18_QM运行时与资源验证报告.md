# Phase 18｜QM 运行时与资源验证报告

**日期：** 2026-12-08  
**范围：** Windows 主机、WSL、CP2K 二进制与数据文件、D3(BJ) 运行验证、Zr KIND 运行验证、内存边界  
**状态：** **`RUNTIME_AVAILABLE_CONSTRAINED`**（WSL1 + CP2K 2026.2 可运行；主机提交内存与物理内存是硬约束）  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 结论摘要

| 问题 | 结论 |
|---|---|
| 本机是否有 CP2K？ | **有**，但只在 WSL1 `phase13-ubuntu` 中 |
| 版本？ | **CP2K 2026.2**，source revision `7bdc449` |
| 是否实际启动成功？ | **是**（`cp2k.psmp --version` 与多次真实 SCF 运行） |
| 数据文件是否齐全？ | **是**（BASIS_MOLOPT / BASIS_MOLOPT_UCL / GTH_POTENTIALS / dftd3.dat 均在位） |
| Zr 基组/赝势是否存在？ | **是**（`Zr TZV2P-MOLOPT-SR-GTH`、`Zr GTH-PBE-q12`） |
| PBEsol-D3(BJ) 是否实际读取？ | **是**（水二聚体输出 a1=0.4466、s8=2.9491、a2=6.1742，色散能 −0.0004728505 Ha） |
| 能否跑 46–47 原子 UPA？ | **可以尝试**（见 P3 报告）；250 Ry / 30 Å 属资源边界 |
| 能否跑 84 / 130 原子片段？ | **未验证**；45 Å / 250 Ry 的内存需求超出本机已实测范围，且受 T1 审核门控 |
| 是否安装/重置任何软件或 WSL 发行版？ | **否** |

---

## 2. 主机资源

| 项 | 值 |
|---|---|
| 操作系统 | Windows 11 10.0.22631 |
| CPU | Intel Core i5-1135G7，4 核 8 线程 |
| 物理内存 | 15.80 GiB |
| 页面文件上限 | 36.14 GiB（测得） |
| 磁盘 | C: 87.8 GB 空闲；D: 52.9 GB 空闲（Phase 18 开始时） |
| Python | 3.12.10 x64（项目自带 site-packages 快照） |

### 2.1 初次失败与根因

第一次启动 CP2K 时 `libtorch_cpu.so`（350 MB）报
`failed to map segment from shared object`。逐层排查：

| 检查 | 结果 |
|---|---|
| 文件本身可读 | 是（SHA-256 可计算） |
| Python `mmap` 整文件 | 间歇成功 |
| ELF 段对齐 | 0x1000，正常 |
| Windows 提交内存 | **limit 50.27 GB，可用 0.05–0.31 GB** |
| 占用最大的进程 | `igfxextN.exe`（PID 17860）私有提交 **32.98 GB** |
| WSL2 启动 | `HCS/ERROR_COMMITMENT_LIMIT`（同一根因） |

**根因不是 CP2K 或 WSL 损坏，而是主机提交内存被一个用户态进程长期占用。**

### 2.2 处理（经用户明确授权）

1. 终止 `igfxextN.exe`（PID 17860），提交内存恢复至约 20 GB 可用；
2. 未安装软件、未重置 WSL、未修改注册表、未重启系统；
3. 处理后 `cp2k.psmp --version` 成功。

> 若该进程再次出现，CP2K 会以同样方式失败。处理方法：结束该进程或重启主机；不要通过重装 CP2K 处理。

---

## 3. WSL 探测

| 发行版 | 版本 | 状态 | 说明 |
|---|---|---|---|
| `Ubuntu-24.04` | WSL2 | **不可用** | `Wsl/Service/CreateInstance/CreateVm/HCS/ERROR_COMMITMENT_LIMIT` |
| `phase13-ubuntu` | WSL1 | **可用** | `4.4.0-22621-Microsoft`，8 逻辑核，约 5 GB 可用内存 |
| `phase13-alpine` | WSL1 | 可用 | 未安装 CP2K |

Phase 16 的 CP2K 成功记录同样来自 WSL1（`/opt/micromamba/envs/cp2k`）。Phase 17 的 “WSL 无法启动” 只覆盖了 WSL2 路径，未尝试 WSL1——这是 Phase 18 恢复运行时的关键差异。

---

## 4. CP2K 与数据文件

| 项 | 值 |
|---|---|
| 二进制 | `/opt/micromamba/envs/cp2k/bin/cp2k.psmp` |
| 二进制 SHA-256 | `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4` |
| 版本 | `CP2K version 2026.2`（revision `7bdc449`） |
| MPI | MPICH（conda-forge 构建），单 rank + OpenMP |
| 数据目录 | `/opt/micromamba/envs/cp2k/share/cp2k/data` |

### 4.1 数据文件 SHA-256

| 文件 | SHA-256 |
|---|---|
| `BASIS_MOLOPT` | `686dd72e7601ee41d4a173e4c7c3946f1e750f03095090f44d3821c180a81a61` |
| `BASIS_MOLOPT_UCL` | `71789c403362b4072f47e7ebb8cbc89e215a3eda5d54059ead597cebf965e413` |
| `GTH_POTENTIALS` | `5a9bfbc3b37a55917ade4fb704b80546d210d843759b94e3915e74acfc3fafb2` |
| `dftd3.dat` | `4aa1e246a1661bb875590a67229cbc0747e9ad5e11ec1b8e47bce30db866dd1d` |

### 4.2 条目核对（不是仅看模板文本）

在真实数据文件中逐条 `grep`：

| 元素 | 基组 | 所在文件 | 赝势 | 结果 |
|---|---|---|---|---|
| H | `TZV2P-MOLOPT-GTH` | BASIS_MOLOPT:91 | `GTH-PBE-q1` | 通过 |
| C | `TZV2P-MOLOPT-GTH` | BASIS_MOLOPT:141 | `GTH-PBE-q4` | 通过 |
| N | `TZV2P-MOLOPT-GTH` | BASIS_MOLOPT:191 | `GTH-PBE-q5` | 通过 |
| O | `TZV2P-MOLOPT-GTH` | BASIS_MOLOPT:241 | `GTH-PBE-q6` | 通过 |
| F | `TZV2P-MOLOPT-GTH` | BASIS_MOLOPT:291 | `GTH-PBE-q7` | 通过 |
| **Zr** | **`TZV2P-MOLOPT-SR-GTH`** | **BASIS_MOLOPT_UCL:669** | **`GTH-PBE-q12`**（GTH_POTENTIALS:3397） | **通过** |

TZVP 敏感性所需条目也真实存在：`Zr TZVP-MOLOPT-SR-GTH`（BASIS_MOLOPT_UCL:658）、C/H/N/O/F `TZVP-MOLOPT-GTH`。

机器可读证据：`00_项目管理/Phase18_CP2K运行时探测.json`（含命令、返回码、原始输出）。

---

## 5. PBEsol-D3(BJ) 实际运行验证

### 5.1 输入

`04_MOF_MCOF/Phase18_DFT/method_validation/water_dimer_d3bj.inp`：水二聚体（O–O 2.900 Å），20 Å 非周期盒，250 Ry / 80 Ry，TZV2P-MOLOPT-GTH，PBEsol + `DFTD3(BJ)` + `REFERENCE_FUNCTIONAL PBEsol`，**SMEAR OFF**。

### 5.2 输出

| 项 | 值 |
|---|---|
| CP2K | 2026.2 |
| SCF | **收敛，11 步**（EPS_SCF 1e-6） |
| Total FORCE_EVAL | **−34.30175783575952 Ha** |
| Dispersion energy | **−0.00047285050476 Ha** |
| s6 / a1 / s8 / a2 | **1.0000 / 0.4466 / 2.9491 / 6.1742** |
| 墙钟 | 约 74 s（OMP=4） |
| 退出码 | 0 |

**判定：** `DFTD3(BJ)` + `PBEsol` 的参数被真实读取，且闭壳层 `SMEAR OFF` 可以收敛。这是一次**方法验证**，不是 UPA 或 MOF 的能量。

### 5.3 与 Phase 16 的关系

Phase 16 的 `diagnostics/rel_dimer_d3bj.out` 已经有一次水二聚体 D3(BJ) 运行（相同 BJ 参数）；Phase 17 把它概括为“D3(BJ) 仅请求未核实”。Phase 18 用独立输入复现并确认了这一点，**修正 Phase 17 的表述**：D3(BJ) 的方法可用性已被实际运行验证；生产级 UPA/complex 仍未验证。

`dftd3.dat` 本身不是“功能名表”格式（28647 行、首行 `286455 57291`、无字母开头行）；功能参数由 CP2K 内部表/运行时提供。因此**不能**用 `grep PBEsol dftd3.dat` 作为验证依据，必须以实际输出中的 a1/s8/a2 为准。

---

## 6. Zr KIND 运行验证

`04_MOF_MCOF/Phase18_DFT/method_validation/zro2_d3bj.inp`：ZrO₂（3 原子），同一 Zr 基组/赝势，250 Ry / 20 Å，PBEsol-D3(BJ)，SMEAR OFF。

| 项 | 结果 |
|---|---|
| 输入解析 | **通过**（Zr KIND 被识别，无 unknown element） |
| SCF | **100 步未收敛**，在两个能量 −78.5131 / −78.6271 Ha 间振荡 |
| 退出 | `SCF run NOT converged`（exit 1） |
| 解释 | 极小 Zr 体系在默认 Broyden 混合下电荷振荡；**不是基组/赝势错误** |

**结论：** Zr 的 `TZV2P-MOLOPT-SR-GTH / GTH-PBE-q12` 在运行时可用。含 Zr 体系需要更稳健的 SCF 设置（更小混合系数、更好初猜、必要时 `IGNORE_CONVERGENCE_FAILURE` 仅用于诊断而非生产）。complex/host 的 SCF 策略必须在正式 E_int 前单独验证。

---

## 7. 资源边界与判断

| 体系 | 原子数 | 状态 |
|---|---:|---|
| 水二聚体 250 Ry / 20 Å | 6 | **完成**，74 s |
| ZrO₂ 250 Ry / 20 Å | 3 | 运行完成但 SCF 未收敛 |
| UPA Neutral/N9⁺ 250 Ry / 30 Å | 46–47 | 见 `Phase18_UPA独立QM与improper验证报告.md` |
| T1 host 250 Ry / 45 Å | 84 | **未运行**（T1 未审核；内存未验证） |
| Neutral complex 250 Ry / 45 Å | 130 | **未运行**（同上） |

Phase 16 的 84 原子 60 Ry / 32 Å 峰值 RSS 为 1.66 GB；250 Ry 的实空间网格约增大 8.5 倍，45 Å 盒再增大体积，估算已超出本机 5 GB 可用物理内存，必须依赖页面文件且可能换页到不可接受的程度。**这是估算，不是实测。**

---

## 8. 复现命令

```powershell
# 运行时探测（只读）
python .\07_科研代码\scripts\phase18_probe_runtime.py

# 单次运行（WSL1）
wsl -d phase13-ubuntu -- bash -lc "cd /mnt/d/.../MOF_IBD && OMP_NUM_THREADS=4 bash 07_科研代码/scripts/phase18_run_cp2k.sh <input.inp>"
```

运行器会在输入旁写 `.out`、`.exit_code`、`.run.txt`，并拒绝覆盖已有输出（除非 `--force`）。

---

## 9. 边界声明

- 本机可以运行 CP2K，但**不是**生产级 DFT 资源；不得用本机结果声称完成周期 MOF 或大规模构象扫描。
- WSL1 对大文件 I/O 与 mmap 有已知限制；Phase 13 RASPA 在 `/mnt/d` 上曾失败。CP2K 当前可读写项目目录，但长作业应保留 restart。
- 未安装任何软件，未修改 WSL 发行版，未重启系统。
- 未执行湿实验。
