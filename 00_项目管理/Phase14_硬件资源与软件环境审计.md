# Phase 14｜硬件资源与软件环境审计

**审计时间：** 2026-12-08 02:15–02:40（UTC+8）  
**上游基线：** Phase 13 `CONDITIONAL_GO`；GitHub `main` = 本地 HEAD = `7cfa7c010068d2e461ec1382e4774d7167f2b702`  
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 版本控制与工作区状态

| 项 | 实测值 | 说明 |
|---|---|---|
| 本地 HEAD | `7cfa7c010068d2e461ec1382e4774d7167f2b702` | 与 Phase 14 任务给定基线一致 |
| `origin/main`（fetch 后） | 同上 | `git rev-list --left-right --count HEAD...origin/main` = `0 0` |
| 操作 | 仅 `git fetch origin main` | **未** commit / push / reset / 覆盖 |
| 未提交修改 | 2 个 Phase 13 RASPA2 运行产物（`run01_raspa_water_box/Output/.../output_Box_1.1.1_298.000000_0.data`、`Restart/.../restart_Box_1.1.1_298.000000_0`） | Phase 13 运行残留，**原样保留**，不进入 Phase 14 证据 |
| 未跟踪目录 | `02_GitHub工具/third_party/zeopp-lsmo/source/` | 既有 Zeo++ 源码，**原样保留** |
| 判断 | 本地不落后远程，无需 fast-forward | — |

---

## 2. Python 测试基线

命令（项目固定解释器，不使用系统 Python 3.8）：

```powershell
$env:PYTHONPATH="$PWD\environments\python-3.12.10-site-packages;$PWD\src;$PWD\scripts;$PWD\tests\fixtures\zeopp_edi"
%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe -m unittest discover -s tests -p "test_*.py"
```

| 项 | 实测值 | Phase 13 基线 |
|---|---:|---:|
| Ran | **109** | 109 |
| OK（通过） | **108** | 108 |
| skipped | **1** | 1 |
| failed / errors | **0** | 0 |
| 用时 | **17.5 s** | — |
| 差异 | **0** | — |

> 测试前若未设置 `PYTHONPATH`，`test_doe_analysis.py` 会因 `ModuleNotFoundError: mof_ibd` 失败；这是环境变量问题，不是代码回归。按 `07_科研代码/scripts/set_workspace_env.ps1` 的路径设置后全部通过。

---

## 3. 主机硬件

| 项 | 实测值 |
|---|---|
| CPU | Intel Core i5-1135G7 @ 2.40 GHz |
| 物理核心 / 逻辑线程 | **4 / 8** |
| 物理内存 | 16,969,424,896 B = **15.80 GiB**（`TotalVisibleMemorySize` 16,571,704 KB） |
| 审计时空闲内存 | 9,234,372 KB ≈ **8.81 GiB**（构建 MBX 时降至约 7.8 GB） |
| GPU 1 | Intel Iris Xe Graphics（共享内存，`AdapterRAM` 1 GB 为占位值） |
| GPU 2 | NVIDIA GeForce MX450（2 GB，驱动 32.0.15.9144） |
| 虚拟显示 | MuMu / USB Mobile Monitor / GameViewer（非计算 GPU） |
| 磁盘 C: | 90.3 GB 可用 / 109.7 GB 已用 |
| 磁盘 D:（项目盘） | **54.6 GB 可用** / 221.1 GB 已用（WSL 根盘 200 GB，91 GB 可用） |
| 操作系统 | Windows 11 家庭中文版 10.0.22631 |

**与 Phase 13 对比：** CPU、核心数、内存容量完全一致（i5-1135G7 / 4C8T / 15.8 GB）。**未发生变化**，但空闲内存随负载在 6–9 GB 间波动。

---

## 4. WSL 运行时（不是 Windows 标称内存）

| 项 | 实测值 |
|---|---|
| 发行版 | `phase13-ubuntu`（Ubuntu 24.04.3 LTS），**WSL1** |
| 内核 | `4.4.0-22621-Microsoft` |
| 逻辑 CPU | 8 |
| MemTotal | 16,571,704 kB ≈ **16,183 MB** |
| MemAvailable（审计时） | ≈ **8,981 MB**（2.1 GB 已被 MD 占用后约 7.8 GB） |
| SwapTotal | 36,135,548 kB ≈ 34.5 GB |
| 根文件系统 | 200 GB，91 GB 可用 |
| 其他发行版 | `Ubuntu-24.04`（WSL2，Stopped）、`phase13-alpine`（WSL1，Stopped） |

> **WSL 实际可用内存 ≈ 8–9 GB，低于 Windows 空闲内存**。任何“≤16 GB 就能跑”的推断都不成立。Phase 13 的 312 原子 CP2K `ENOMEM` 与本节一致。

---

## 5. 计算软件

| 软件 | 版本 / 构建 | 可执行文件 | SHA-256 | 状态 |
|---|---|---|---|---|
| LAMMPS（WSL） | **7 Feb 2024 - Update 1**（Ubuntu `20240207+dfsg-1.1build3`） | `/usr/bin/lmp` | `4737d6fc…a337c0` | 可用；**不含 MBX 包** |
| OpenMPI | **4.1.6** | `/usr/bin/mpirun` | — | 可用 |
| CP2K | **2026.2**（source rev `7bdc449`，conda-forge） | `/opt/micromamba/envs/cp2k/bin/cp2k.psmp` | `a0be1089…7d8e4` | 小体系可用；312 原子受内存阻断 |
| RASPA2 | **2.0.47** 源码（二进制内部字符串 2.0.41） | `/opt/src/RASPA2-2.0.47/src/.libs/simulate` | `c3406da2…a744e` | 构建存在；官方示例仍 segfault（见 P5） |
| MBX | **v1.4.0**（`master`，2026-12-01 push；tarball `FC1B722A…3E2A`） | 编译中 | — | Phase 14 首次获取源码 |
| g++ / gcc | 13.3.0（Ubuntu 24.04） | `/usr/bin/g++` | — | 可用；大模板 TU 在 WSL1 触发 cc1plus mmap 失败 |
| Git（WSL） | **缺失** | — | — | 需在 Windows 侧下载源码 |
| gdb | **缺失** | — | — | 无法本地回溯 segfault |

### 5.1 缺失的分子参数化软件

| 软件 | 用途 | 状态 |
|---|---|---|
| AmberTools（`antechamber` / `sqm` / `tleap` / `parmchk2`） | GAFF2 + AM1-BCC | **MISSING** |
| OpenFF Toolkit / OpenMM / Interchange | OpenFF Sage | **MISSING** |
| ORCA | 簇 DFT（需学术许可） | **MISSING** |
| Gaussian 16 | Yang 2021 簇方法（商业许可） | **MISSING** |
| xTB / CREST | 快速构象/半经验 | **MISSING** |
| Open Babel | 格式转换/电荷 | **MISSING** |

---

## 6. Python 科学环境（项目固定快照）

| 包 | 版本 | 来源 |
|---|---|---|
| Python | **3.12.10**（64-bit） | `%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe` |
| RDKit | **2026.09.1** | `07_科研代码/environments/python-3.12.10-site-packages` |
| NumPy | 2.5.4 | 同上 |
| SciPy | 1.18.1 | 同上 |
| Gemmi | 0.7.5 | 同上 |
| PyMuPDF | 1.28.2 | 同上 |
| Matplotlib | 3.11.1 | 同上 |
| openpyxl | 3.1.5 | 同上 |

> 系统 `python` 默认是 **3.8.10**（`系统 PATH 上的 Python 3.8.10`），**不能**用于本项目科学包；所有 Phase 14 脚本必须显式使用 3.12.10 解释器。

---

## 7. Phase 13 关键输入在位性与哈希

| 文件 | 字节 | SHA-256 | 与 Phase 13 账本 |
|---|---:|---|---|
| `.../updated_parameters_2025/inputs/in.mof_water` | 9,695 | `3d11ab79…0c59bd` | **一致** |
| `.../updated_parameters_2025/inputs/mbx.json` | 586 | `89098cdc…f0fe9` | **一致** |
| `.../updated_parameters_2025/structure/mof808_1040wat.data` | 1,140,703 | `bbb18072…0a8802` | **一致** |
| `.../updated_parameters_2025/force_field/PAIR_COEFFICIENTS` | 6,236 | `7bffc218…d37688` | **一致** |
| `05_载药计算/Phase13_Pan2025_MD基准复现/00_inputs/mof808_1040wat_fixed.data` | 1,110,004 | `5b4657a4…d514d6` | Phase 14 新登记（派生修复文件） |
| `.../00_inputs/pair_coeff_hydrated_tip4pew.dat` | 3,498 | `d163225d…4e1d40` | Phase 14 新登记（派生参数文件） |
| `.../run03_hydrated_mof/restart_hydrated_mof.bin` | 1,311,157 | `af809642…1aa85` | Phase 13 生产 restart |

所有 Phase 13 原始输入、输出、日志和 SHA 清单**未被修改**。

---

## 8. 资源结论与 Phase 14 预算

1. **硬件与 Phase 13 相同**：4 物理核 / 8 线程 / 15.8 GB，WSL 实际可用 8–9 GB。
2. **MD 预算**：Phase 13 实测 1040 水 4368 原子 NPT 为 **21.2 steps/s**（8 ranks）。Phase 14 10 ps 性能复测得 **21.0 steps/s**（477 s / 10,000 步，峰值 RSS 366 MB）。200 ps ≈ **2.65 h/重复**；3 重复 + 每重复 10 ps 再平衡 ≈ **8.3 h**，低于 18 h 门限 → 执行 200 ps × 3。
3. **DFT 预算**：312 原子周期 SCF 在 8–9 GB 可用内存下不可行；只允许低截断方法学诊断，且必须标 `METHOD_DIAGNOSTIC_ONLY`。
4. **MBX 预算**：源码可获取，但 WSL1 + gcc 13 对生成的多项式 TU 存在 mmap 上限；需对超大 TU 降级 `-O0`。LAMMPS 需从源码以 `PKG_MBX=ON` 重建，Ubuntu 预编译包不含 MBX。
5. **磁盘预算**：D 盘 54.6 GB 可用；三条 200 ps 轨迹按 5 ps dump 间隔预计 < 40 MB，充足。
6. **禁止并行大型计算**：Phase 14 的 3 条 MD 轨迹**串行**执行；构建/审计任务只用剩余核心。

**P0 判定：`PASS`（基线可复现、资源已实测）。**
