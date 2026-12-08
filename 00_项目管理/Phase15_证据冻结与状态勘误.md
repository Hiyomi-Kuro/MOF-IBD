# Phase 15｜证据冻结与状态勘误

**日期：** 2026-12-08  
**上游：** Phase 14 `CONDITIONAL_GO`  
**本文件性质：** P0 只读证据冻结 + 状态勘误；不启动、不终止任何遗留进程  
**证据标签：** `AUDIT_ONLY`；全项目 `NO_WET_LAB`

---

## 1. Git 基线（实测，不假定本地 = GitHub）

| 项 | 值 |
|---|---|
| 分支 | `main` |
| 本地 HEAD | `1d8af5215f9b21f5db48cf1ba01353bb585401e4` |
| `origin/main` | `1d8af5215f9b21f5db48cf1ba01353bb585401e4` |
| `git rev-list --left-right --count HEAD...origin/main` | `0 0` |
| 工作区 | 除 1 个未跟踪目录外干净 |
| 未跟踪 | `02_GitHub工具/third_party/zeopp-lsmo/source/`（Phase 14 已记录，原样保留） |
| 最新提交 | `1d8af52`，2026-12-08 10:39:00 +0800；包含 Phase 14 报告、门控矩阵、状态表、UPA/Zr6 运行产物与 7 个 Phase 13 RASPA 输出 |
| 本阶段 Git 操作 | **未 commit、未 push、未 reset** |

**勘误：** Phase 14 报告写的 `7cfa7c0` 是“提交前快照”；当前 `main` 已前进到 `1d8af52`。详见 `Phase14_状态勘误与一致性审计.md` §5。

---

## 2. Phase 13 遗留 RASPA2 进程与输出冻结

### 2.1 进程状态：已结束，不再运行

| 项 | 实测 |
|---|---|
| 检查时间 | 2026-12-08 11:00–11:05 +0800 |
| Windows 进程 | 无 `raspa*` / `simulate*`；仅 `wslservice` 服务进程 |
| WSL `phase13-ubuntu` 内 `ps` | `NO_RASPA_PROCESS` |
| 启动时间（输出文件记录） | Mon Dec 7 23:35:38 2026 |
| 结束时间（输出文件记录） | Tue Dec 8 10:40:11 2026 |
| 结束状态 | `Simulation finished, 0 warnings`（5000 cycles，2000 initialization，512 TIP5P 水，298 K，24.83 Å 盒） |
| 当前目录状态 | **`FROZEN_COMPLETED_LEGACY_OUTPUT`**，不是 `MUTABLE_LEGACY_OUTPUT` |

**结论：** Phase 14 报告中的“仍在运行”警告已经过时。该进程不是被 Phase 15 终止的；它在 2026-12-08 10:40:11 自行完成，随后人工提交 `1d8af52` 捕获了最终文件。**不需要终止任何进程**；也没有进程可终止。

### 2.2 7 个被最新提交修改的文件

| 文件（相对项目根） | 字节 | SHA-256 |
|---|---:|---|
| `05_载药计算/Phase13_Ohshima2026_CMC_GCMC/run01_raspa_water_box/Output/System_0/output_Box_1.1.1_298.000000_0.data` | 133,458 | `4b3d819d512139c0003a18aa9f6085ea59137dd98f2df9811acd20b8d258bc1b` |
| `…/RadialDistributionFunctions/System_0/RDF_Framework_Hw.dat` | 13,586 | `4f163b9ecd23f033730a869cbe8893c70c7aea8fca3cf67f1a7a1fc7fc5a1308` |
| `…/RDF_Framework_Ow.dat` | 13,586 | `4f163b9ecd23f033730a869cbe8893c70c7aea8fca3cf67f1a7a1fc7fc5a1308` |
| `…/RDF_Hw_Hw.dat` | 16,459 | `0d67c0bf5c99722cc0bcebb464838affce4e1876102ca4e935297d140811cd1f` |
| `…/RDF_Ow_Hw.dat` | 16,317 | `317da6a86d03de1fb34a0321e6924bf65da06986e9b923ef5cef22eb08ebac72` |
| `…/RDF_Ow_Ow.dat` | 16,220 | `9b98763f021a7358270e650ef4f099f9ee95f283acaf1c80826155b0e85e2d83` |
| `…/Restart/System_0/restart_Box_1.1.1_298.000000_0` | 1,040,795 | `633e27b8838db4c7cfc102dce1fe45863c4f0af73304320a86ff3af48e9a7f04` |

逐文件 SHA-256、Git blob 与 HEAD 匹配结果见 `00_项目管理/Phase15_RASPA遗留输出冻结SHA256.csv`（7/7 `match=True`）。整个运行目录 18 个文件的 SHA-256 清单见 `.tmp/runs/2026-12-08/phase15/raspa_water_box_sha256.txt`。

### 2.3 证据等级

该目录是 **Phase 13 的 TIP5P 水盒 RASPA2 运行**，不是 Phase 14/15 的 MOF-808 水合证据，也不是 TIP4P-Ew。它可以作为 RASPA2 环境/输入格式的历史验证，但**不得**用于 Phase 15 的任何载药、吸附或水结构结论。

---

## 3. Phase 14 状态勘误摘要

完整表见 `Phase14_状态勘误与一致性审计.md`。关键三条：

| # | 旧记录 | 当前值 | 证据 |
|---|---|---|---|
| A | P1 `seeds 2-3 running` | **3 个种子全部完成**；a = 35.1962 Å，95% CI [35.1930, 35.1994] Å | Phase 14 报告 §3 |
| B | RASPA2 `PARTIAL_SEGFAULT`；MBX `not_installed`；GDB `MISSING` | RASPA2 **2/2 官方示例通过**；MBX **v1.4.0 编译 + 34/34 单测**；GDB **已安装并用于回溯** | Phase 14 报告 §4/§7 |
| C | 根 README 首段“截至 V10” | 已推进到 Phase 14/15；README 已更新 | 根 `README.md` |

原始 CSV 未被改写；本阶段只新增勘误文件。

---

## 4. 环境基线（2026-12-08 实测）

| 类别 | 值 |
|---|---|
| CPU | Intel Core i5-1135G7，4 核 8 线程 |
| RAM | 15.80 GiB（16,969,424,896 bytes） |
| GPU | Intel Iris Xe + NVIDIA GeForce MX450（2 GB），未用于计算 |
| 磁盘 | C: 94.8 GB 空闲 / 214.7 GB；D: 57.6 GB 空闲 / 296.0 GB |
| OS | Windows 10.0.22631 |
| WSL | `phase13-ubuntu` WSL1，Ubuntu 24.04.3 LTS，kernel 4.4.0-22621-Microsoft；MemTotal 16,183 MB；审计时 available 5.48 GB（随运行波动） |
| Python | 3.12.10 x64；RDKit 2026.09.1；NumPy 2.5.4；SciPy 1.18.1；gemmi 0.7.5；PyMuPDF 1.28.2 |
| LAMMPS | 7 Feb 2024 Update 1；SHA `4737d6fc…a337c0` |
| CP2K | 2026.2；`cp2k.popt`/`cp2k.psmp` SHA `a0be1089…d8e4` |
| RASPA2 | 2.0.47 源码 / 2.0.41 内部串；SHA `c3406da2…a744e` |
| OpenMPI | 系统 4.1.6；conda `mpiexec.hydra` 5.0.2（CP2K 用后者/直接 `cp2k.popt`） |
| AmberTools | **26.0**（conda-forge，`/opt/phase15_ambertools`，Python 3.14.10；antechamber/sqm/parmchk2/tleap/sander 均在位） |
| OpenFF Toolkit / OpenMM / Interchange | **未安装**（本阶段主路线选 AmberTools，不混用） |
| MBX | v1.4.0；`libmbx.a` SHA `32671bb2…2914c`；34/34 单测 |
| GDB | `/usr/bin/gdb` 可用 |
| 网络 | PyPI / conda-forge 可访问（2026-12-08 11:01） |

精确版本、可执行文件 SHA 与状态见 `Phase15_软件环境基线.csv` 与 `Phase15_软件版本与环境锁定.csv`。

---

## 5. 测试、可移植性与导航

| 项 | 结果 |
|---|---|
| 全量 unittest | **109 项：108 通过、1 跳过、0 失败**（24.2 s） |
| 跳过项 | `test_workbook_reexport...test_safe_builder_output_matches_existing_workbooks`，原因 `set WORKBOOK_EXPORT_OUTPUT_DIR to compare the safe builder output` |
| 基线 | 与 Phase 14 的 109 项一致；无新增失败 |
| `check_portability.py` | **PASS=10 / WARN=0 / FAIL=1** |
| `vendor-hashes` FAIL | 仍为 `__pycache__` 字节码缓存漂移：5,848 项中 827 项问题（缺失/哈希变化）；**未**用当前字节覆盖 `runtime_sha256.csv` |
| 绝对路径扫描 | 1,150 个受维护文件，0 个盘符绝对路径 |
| 导航链接 | **279 链接，0 issues，6 个历史 `.tmp` warning**（允许） |

**结论：** 环境哈希失败仍是已知的字节码缓存问题，不是科学数据损坏；不通过重写旧哈希清单“修复”。

---

## 6. 本阶段冻结/新增证据清单

| 类别 | 位置 |
|---|---|
| UPA 构象重采样 | `03_UPA分子研究/Phase15_UPA_Conformers/`（SDF、CSV、JSON、SHA 待清单） |
| UPA GAFF2/AM1-BCC | `03_UPA分子研究/Phase15_UPA_ForceField/{neutral,N9_plus,N17_plus}/` |
| T1 审查包 | `04_MOF_MCOF/T1_chemistry_review_packet/` |
| T1 CP2K cutoff 系列 | `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/` |
| UPA–Zr6 初始几何 | `05_载药计算/Phase15_UPA_Zr6_initial_geometry/`（`INITIAL_GEOMETRY_ONLY`） |
| RASPA 遗留输出冻结 | `00_项目管理/Phase15_RASPA遗留输出冻结SHA256.csv` |

所有新增文件的 SHA-256 将写入 `00_项目管理/Phase15_输入与输出SHA256.csv`。

---

## 7. 边界

- 本文件不产生任何载药、释放、稳定性、细胞或动物结论；
- RASPA 遗留输出是 TIP5P 水盒，不是 MOF-808 水合证据；
- Phase 14 的勘误只修正状态/版本/进程描述，不改变科学结论；
- 未终止任何进程，未删除任何原始文件，未重写历史哈希。

**判定：`PASS`（证据冻结与状态勘误完成）。**
