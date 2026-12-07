# Phase 13｜公开计算资源恢复与基准模型复现执行报告

**执行日期：** 2026-12-07（Asia/Shanghai）
**Git 起始提交：** `57342789406c50368f24913a21825cf4f8797cf7`（工作区另有未跟踪的 `02_GitHub工具/third_party/zeopp-lsmo/source/`）
**阶段性质：** 公开资料恢复、历史勘误、最小计算工具链、MOF-808 基准模型真实运行；**没有湿实验、细胞或动物实验**。
**总体状态：** `CONDITIONAL_GO`（TIP4P-Ew MD 晶格基准通过；MB-pol、CMC-GCMC、周期 DFT 未完成）
**证据标签：** 全项目 `NO_WET_LAB`；新计算 `MODEL_ONLY`；未测参数 `NOT_MEASURED`。

---

## 0. 一句话结论

Phase 13 第一次让项目**真正跑起来**：LAMMPS 的 TIP4P-Ew 分支在 100.15 K 复现了 Pan 2025 的 MOF-808 晶格（**35.0820 ± 0.0227 Å vs 35.0803 Å，差 0.005%**），1040 水体系在 298 K 稳定运行 20 ps；Frank 2024 的方法来源和 Pan 2025 的 **106/106** 个参数行都完成了来源链核验；Ohshima SI 完整恢复并纠正了“5-FU/EtOH 是最佳体系”的默认假设。**但是**：MB-pol/MBX 分支未运行，CMC-GCMC 因缺结构/电荷/分子定义未复现，CP2K 周期 DFT 因内存不足未完成，T1 簇未批准。因此这是“基础设施与一个基准通过”，不是“UPA@MOF-808 已可预测”。

---

## 1. 真实获取的资料

| 资料 | 来源 | 本地路径 | 状态 |
|---|---|---|---|
| Frank & Paesani 2024 | NSF-PAR 接受稿 `10529164` | `01_科研文献/Phase13_公开资料/Frank2024/` | 28 页 PDF；**非出版社最终版** |
| Paesani `Data_Repository` MOF-808 | commit `43f941392532668f8a7dbe3c4629bfb16f161f05`（CC-BY-4.0） | `01_科研文献/Phase13_公开资料/Paesani_MOF808_DataRepository/` | 18 个文件；Git blob SHA + 本地 SHA-256 |
| Ohshima 2026 SI | PMC13084436 instance copy | `01_科研文献/Phase13_公开资料/Ohshima2026/` | 16 页 PDF |
| Pan 2025 主文 + SI | Phase 12B 已有 | `01_科研文献/Phase12_补充资料/MD/` | 重新哈希，未重复下载 |
| LAMMPS Windows 安装包 | GitHub release `stable_30Sep2026_update1` | `%LOCALAPPDATA%\mof-ibd-tools\lammps-30Sep2026` | 与官方 SHA256SUMS 匹配 |
| RASPA2 源码 | GitHub tag `v2.0.47` | `.tmp/runs/2026-12-07/phase13/downloads/RASPA2-v2.0.47.tar.gz` | MIT；`COPYING` 已核验 |

**未取得：** ChemRxiv 预印本（HTTP 403；改用 NSF-PAR 接受稿）；Frank 2024 出版社最终版（付费）；ZIF-8 原始结构/Mulliken 电荷（ref 74 未在 SI 中）。

来源账本：`00_项目管理/Phase13_公开资料获取与来源账本.csv`（22 行；18 个仓库文件带 Git blob SHA）。

---

## 2. 软件实际安装状态

| 软件 | 版本 | 位置 | 验收 |
|---|---|---|---|
| LAMMPS（WSL） | 20240207+dfsg-1.1build3 | WSL1 `phase13-ubuntu:/usr/bin/lmp` | 8 ranks；空框架 70 ps、水合 20 ps 真实运行 |
| LAMMPS（Windows） | 30 Sep 2026 Update 1 | `%LOCALAPPDATA%\mof-ibd-tools\lammps-30Sep2026` | `lmp -h`；未用于正式运行（无 MBX/PLUMED） |
| CP2K | **2026.2** | WSL1 `/opt/micromamba/envs/cp2k` | H₂O SCF 10 步收敛；MOF-808 312 原子 SCF ENOMEM |
| RASPA2 | **2.0.47**（内部字符串 2.0.41） | WSL1 `/opt/src/RASPA2-2.0.47` | 可启动、可读输入；ITQ-29 示例 segfault；水盒示例未完成 |
| Python | 3.12.10 + 项目科学包快照 | 项目 `07_科研代码/environments/` | 全量测试通过 |
| Zeo++ | commit `e4bb4db` | 项目自带 | Phase 12B 已验证 |

**未安装：** MBX、PLUMED、ORCA、Gaussian 16、VASP。ORCA 需合法学术许可，未取得即不运行。

**环境说明：**
- WSL1 发行版 `phase13-ubuntu`（Ubuntu 24.04.3）导入在 `%LOCALAPPDATA%\wsl-phase13\ubuntu`；不修改 Windows 功能、不需要管理员。
- 原 WSL2 `Ubuntu-24.04` 因主机内存耗尽后 `vmcompute` 进入 `E_UNEXPECTED`，本阶段未修复（需管理员重启服务或重启主机）。改用 WSL1 隔离发行版。
- 为诊断 WSL2，后台执行过 `wsl --update`，WSL 被更新到 **3.0.5.0**（用户级 Store 应用更新）；这是本阶段造成的环境变化，需在报告中保留。
- 曾临时把 `%USERPROFILE%\.wslconfig` 的 `memory=16GB` 改为 6GB 以测试；任务结束恢复原值（见 §11 清理）。

---

## 3. 实际运行的计算

### 3.1 MD（LAMMPS，TIP4P-Ew 分支）

| 运行 | 体系 | 系综 | 长度 | 结果 |
|---|---|---|---:|---|
| `run01_empty_mof` | 1248 原子空框架 | NVT 300 K 20 ps → NPT 298.15 K 50 ps | 70 ps | a = 35.0503 ± 0.0353 Å |
| `run01_empty_mof`（100 K） | 同上 | NVT 100.15 K 5 ps → NPT 100.15 K 20 ps | 25 ps | **a = 35.0820 ± 0.0227 Å** |
| `run03_hydrated_mof` | 4368 原子（1248 MOF + 1040 H₂O） | NPT 298.15 K | **20 ps** | a = 35.2025 ± 0.0354 Å；T 298.11 K；P 15.4 ± 622 atm |
| `run02_bulk_water` | 512 TIP4P-Ew 水 | NPT 298 K | 1 ps smoke | 初始格点过密，未用于结论 |

**与 Pan 2025 的比较（同温度 100.15 K）：**

| 量 | 本项目 | Pan 2025 Table S6 | 差 |
|---|---:|---:|---:|
| a / Å | **35.0820 ± 0.0227** | 35.0803 ± 0.0001 | **+0.0017（0.005%）** |

**RDF（水合 20 ps）：** 水 O–水 O 第一峰 2.73 Å（g=4.00）；水 O–水 H 1.83 Å；水 O–Zr 在 3.5 Å 内最大 g=0.15，首个宽峰 7.65 Å → **模型内未见水–Zr 直接配位**。

### 3.2 CP2K

- H₂O 周期盒：SCF 10 步收敛，E = **−16.9930497949754 Ha**（软件/输入验证通过）。
- MOF-808 Model I（312 原子 P1 原胞，PBEsol-D3，100 Ry smoke）：SCF 初始化后 **ENOMEM**（`mmap errno 12`），串行/8 ranks 均复现；当时空闲内存约 6.2 GB。

### 3.3 RASPA2

- 构建成功（gcc 13.3，FFTW3/LAPACK/BLAS）。
- ITQ-29/methane 官方示例：读 CIF 后 segfault。
- TIP5P 水盒示例：5000 cycles 运行时间超过前台窗口，转入后台；未形成可引用的载量/逸度结果。
- **没有运行任何 CMC、Widom 或 GCMC 生产计算。**

---

## 4. 输入参数（关键）

| 项 | 值 |
|---|---|
| MOF-808 | 1×1×1，a≈35.08 Å；1248 原子；SI 电荷 |
| 水 | TIP4P-Ew：qH=+0.52422，qM=−1.04844，σ=3.16435 Å，ε=0.16275 kcal/mol，qdist=0.1250 Å |
| 水数 | **1040** |
| 非键 | LJ 12 Å / Coulomb 10 Å；PPPM 1e-5；`special_bonds amber` |
| 系综 | NPT 298.15 K / 1 atm（空框架 100.15 K 对照） |
| 时间步长 | 1 fs |
| 恒温/恒压 | Nosé–Hoover 链 4 / 3 |
| 边界 | p p p |
| CP2K | PBEsol-D3；GTH；Zr DZVP-MOLOPT-SR-GTH；C/H/O TZVP-MOLOPT-GTH；200 Ry（生产）/100 Ry（smoke）；Γ 点 |
| 种子 | 20261207（MD） |

---

## 5. 输出与证据位置

| 内容 | 路径 |
|---|---|
| 空框架 70 ps | `05_载药计算/Phase13_Pan2025_MD基准复现/run01_empty_mof/`（log.lammps, screen.out, final data, restart） |
| 空框架 100 K | 同上（log.100K, screen.100K） |
| 水合 20 ps | `05_载药计算/Phase13_Pan2025_MD基准复现/run03_hydrated_mof/`（log.lammps, screen.out, rdf_water_mof.dat, final data） |
| MD 输入/校验 | `05_载药计算/Phase13_Pan2025_MD基准复现/00_inputs/`（`phase13_md_input_validation.json`） |
| CP2K 输入 | `04_MOF_MCOF/Phase13_DFT/00_inputs/`（prod/smoke + manifest） |
| CP2K 小体系 | `04_MOF_MCOF/Phase13_DFT/run02_water_smoke/cp2k_water.out` |
| CP2K MOF 失败日志 | `04_MOF_MCOF/Phase13_DFT/run01_smoke/serial_test.out` |
| RASPA2 | `05_载药计算/Phase13_Ohshima2026_CMC_GCMC/run00_raspa_smoke/`、`run01_raspa_water_box/` |
| 来源账本 | `00_项目管理/Phase13_公开资料获取与来源账本.csv` |
| 软件锁定 | `00_项目管理/Phase13_软件版本与环境锁定.csv` |
| 本轮临时物 | `.tmp/runs/2026-12-07/phase13/` |

关键 SHA-256：

| 文件 | SHA-256 |
|---|---|
| `mof808_1040wat.data` | `bbb18072123c6f03e24af59628e7f7e533139a147b964a5f363fd0f1840a8802` |
| `mof808_1040wat_fixed.data` | `5b4657a4eebf4b196c4fb89696e125859707dcc924dcfca1ee84afb619d514d6` |
| `mof808_empty_derived.data` | `38b5b48aed0cabaa4ac8ba5484d62f08657df8e6fd86e4e0b1b2c41bd4cfc1ad` |
| `in.mof808_1040wat_tip4pew` | `dff1444833299b62a1e393a3f0f324f77ad012d24c9c99712223d507d7f6d9e6` |
| `mof808_modelI_pbesol_d3_prod.inp` | `780273223d915780c6b18f1b3fb8008774d627b5cbc4907c8fc59c685565ba64` |
| LAMMPS WSL `/usr/bin/lmp` | `4737d6fcd66a7c0dc37bd9bf61b43b8abbec096e134433065cd423ca45a337c0` |
| CP2K `cp2k.popt` | `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4` |
| RASPA2 `simulate` | `c3406da2ab2a3d3d476311b2a10d88e2da23de5413fc32de11d22fa5547a744e` |

---

## 6. 计算结果与原文差异

| 项 | 原文 | 本项目 | 差异/解释 |
|---|---|---|---|
| 空框架 100.15 K 晶格 | 35.0803 ± 0.0001 Å | 35.0820 ± 0.0227 Å | +0.005%；误差定义不同 |
| 水合 298 K 晶格 | 未给 298 K 数值 | 35.2025 ± 0.0354 Å | 只能报告本项目值 |
| 水数 | 1040 | 1040 | 一致 |
| 水模型 | TIP4P-Ew 与 MB-pol/MB-nrg | 仅 TIP4P-Ew | MB-pol 未运行 |
| 时间步长 | 1 fs | 1 fs | 一致 |
| 退火 | 1000/500/298 K | **未做退火**（从作者平衡构型直接 NPT） | 初始构型已平衡；未重复退火 |
| `special_bonds` | MBX `coul/exclude` | `amber` | 语义等价性未逐项验证 |
| 轨迹长度 | 1–2 ns | 20 ps | 未达生产长度 |
| 独立重复 | 未报告 | 1 个种子 | 无 95% CI |

---

## 7. 失败与阻断原因

| 项 | 状态 | 原因 | 是否可用猜测绕过 |
|---|---|---|---|
| MB-pol/MB-nrg MD | `BLOCKED` | stock LAMMPS 无 MBX；未构建 | **否** |
| 空框架原始文件 | `KNOWN_SOURCE_DEFECT` | 电荷 +0.991936；无 image flags | 用派生文件，不猜测 |
| 水 image flags | `FIXED` | 102 个 O–H 跨周期边界；SHAKE 会爆炸 | 格式修复，不改坐标 |
| `special_bonds` | `FIXED` | 默认 0 0 0 给出 +5.3×10⁴ atm | 用 amber，不调参 |
| CMC-GCMC | `BLOCKED` | ZIF-8 结构/电荷、5FU/EtOH 键合项与坐标、RASPA 分子定义缺失 | **否** |
| RASPA2 官方示例 | `PARTIAL` | ITQ-29 示例 segfault；水盒未完成 | 不作为“已验证” |
| 周期 DFT | `BLOCKED_BY_MEMORY` | 312 原子 SCF ENOMEM | **否** |
| T1 簇 DFT | `BLOCKED` | 未批准；无 ORCA 许可 | **否** |
| UPA 局部相互作用 | `BLOCKED` | 依赖 DFT + 簇批准 + 药物参数 | **否** |

---

## 8. 代码与数据路径

| 脚本 | 用途 |
|---|---|
| `07_科研代码/scripts/phase13_prepare_md_inputs.py` | 生成/校验 LAMMPS 输入、TIP4P-Ew 交叉项、水盒 |
| `07_科研代码/scripts/phase13_fix_small_molecule_images.py` | 修复小分子 image flags |
| `07_科研代码/scripts/phase13_check_forcefield_consistency.py` | SI ↔ 作者仓库 106 参数行一致性 |
| `07_科研代码/scripts/phase13_prepare_cp2k_inputs.py` | Model I CP2K 输入 |
| `07_科研代码/tests/test_phase13_contracts.py` | 11 项 Phase 13 契约测试 |
| `07_科研代码/scripts/check_portability.py` | 可移植性 |
| `07_科研代码/scripts/validate_workspace_navigation.py` | 导航链接 |

---

## 9. 测试结果

| 检查 | 命令 | 结果 |
|---|---|---|
| Phase 13 契约测试 | `python -m unittest 07_科研代码.tests.test_phase13_contracts -v` | **11/11 OK** |
| 全量测试 | `python -m unittest discover -s 07_科研代码/tests -p 'test_*.py' -v` | **Ran 109, OK (skipped=1)**，退出码 0；基线 98 + 新增 11 |
| 可移植性 | `python 07_科研代码/scripts/check_portability.py` | **PASS=11 WARN=0 FAIL=0**，扫描 130 个受维护文件，0 盘符路径 |
| 导航 | `python 07_科研代码/scripts/validate_workspace_navigation.py` | 链接 233 条，**issues 0**，历史 archive warning 6 条 |

**PYTHONPATH 说明：** 全量测试需要同时包含 `07_科研代码/src` 与 `07_科研代码/environments/python-3.12.10-site-packages`；仅设 site-packages 会因 `mof_ibd` 不在路径而导入失败（已在本轮发现并纠正，未修改测试）。

**测试边界：** 契约测试证明交付物按设计存在、哈希一致、参数转换正确；不证明科学结论正确，也不证明 CP2K/RASPA2 的物理结果。

---

## 10. 最终 GO/NO-GO 决策

| # | 问题 | 判定 | 依据 |
|---:|---|---|---|
| 1 | Frank 2024 力场来源是否完整核验？ | **GO（方法）/ CONDITIONAL（可重做拟合）** | 方法逐项核验；缺簇坐标/训练集 |
| 2 | Pan 2025 参数与公开模型来源链？ | **GO** | 106/106 参数行匹配；σ/2→σ、K/2 转换核对 |
| 3 | 1040 水模型是否正确建立？ | **GO** | 1040 O/2080 H；O–H 0.9572；总电荷 0 |
| 4 | Pan 2025 MD 基准是否真正运行？ | **CONDITIONAL GO** | TIP4P-Ew 空框架 100.15 K 晶格 0.005%；水合 20 ps；MB-pol 未运行 |
| 5 | Ohshima SI 是否完整恢复？ | **GO** | 16 页 PDF；表 S1–S7、图 S1–S9 齐全 |
| 6 | RASPA2 是否独立运行？ | **CONDITIONAL / PARTIAL** | 已构建、可启动；官方示例未完整通过 |
| 7 | 液相 CMC-GCMC 是否复现？ | **NO** | 缺结构/电荷/分子定义 |
| 8 | CP2K 是否完成周期 DFT 基准？ | **NO** | 输入已生成；SCF ENOMEM |
| 9 | T1 簇模型是否获结构批准？ | **NO** | 未签字；无 ORCA |
| 10 | 是否具备 UPA 局部 DFT 条件？ | **NO** | 8/9 未通过；无药物参数 |
| 11 | 是否有充分依据进入 UPA@MOF-808 下一阶段？ | **CONDITIONAL（仅 MD 方法学）** | 有可执行的 TIP4P-Ew 水/框架基线；无药物、无 MC、无 DFT |

### 10.1 分类结论

| 类别 | 内容 |
|---|---|
| **GO** | Frank 方法核验；Pan 106/106 参数链；1040 水模型；TIP4P-Ew 空框架 100.15 K 晶格；Ohshima SI 恢复；历史勘误 |
| **CONDITIONAL GO** | 水合 20 ps 稳定；CP2K 小体系；RASPA2 构建；LAMMPS Windows 备选 |
| **BLOCKED** | MB-pol/MBX；CMC-GCMC；周期 DFT（内存）；T1 簇；UPA 局部 DFT |
| **NO-GO** | 湿实验/细胞/动物；任何载药率/释放率/疗效；1 bar GCMC 当液相载量；未验证力场的 UPA PMF |

---

## 11. 清理与环境收尾

- 本次调试脚本、WSL 日志、Cygwin 包缓存、失败中间物均在 `.tmp/runs/2026-12-07/phase13/`。
- 失败的 `mof808_1040wat_unwrapped.data`（max bond 86 Å）已移入 `.tmp/runs/2026-12-07/phase13/failed_intermediates/`，未留在正式输入目录。
- 被取代的 `phase13_unwrap_lammps_data.py`（对周期网络会给出 86 Å 的伪键）已移入同一 `.tmp` 目录，正式脚本只保留 `phase13_fix_small_molecule_images.py`。
- 3 个 `__pycache__` 目录已移入 `.tmp/runs/2026-12-07/phase13/pycache/`；正式 `scripts/`、`tests/` 下不再留缓存。
- Cygwin 安装包缓存从项目根目录（setup 默认写入 `https%3a%2f%2f...`）移入 `.tmp/runs/2026-12-07/phase13/cygwin-package-cache/`；项目根目录已无该目录。
- `.wslconfig` 在任务结束恢复原值（`memory=16GB`）；该设置曾与主机 15.8 GB 内存冲突，建议后续改为 6–8 GB（未擅自保留修改）。
- 未删除任何原始 CIF/PDF/SI/SDF/CSV/JSON；未重写 V6—V10 历史 SHA 清单；未 Git commit/push。

---

## 12. 下一阶段建议（按优先级）

1. **把 TIP4P-Ew 水合基准做到生产级**：1 ns × 3 种子，报告 95% CI；补 Li⁺/Na⁺/K⁺ 单离子 RDF/配位数。这是当前最接近“可发布基准”的一项。
2. **构建 LAMMPS + MBX**：跑通 `in.mof_water` 的 MB-pol 分支，与 TIP4P-Ew 对比；这是 Pan 2025 的另一半。
3. **MC 输入**：取得/重建 ZIF-8 结构 + Mulliken 电荷 + 5FU/EtOH 完整分子定义；先 CMC+Widom，再二元 GCMC。
4. **DFT 资源**：在 ≥128 GB 内存节点跑 312 原子 PBEsol-D3 单点，再做晶格优化；同时完成 T1 簇签字。
5. **不要**在 1–4 完成前启动 UPA@MOF-808 载药量预测或湿实验。

---

## 13. 最后的原则

- **真实运行**：MD、CP2K 小体系、RASPA2 启动都有日志、命令、SHA；没有把“计划”写成“结果”。
- **真实失败**：MBX、CMC-GCMC、周期 DFT、T1 簇均按失败/阻断记录，没有用猜测参数绕过。
- **真实边界**：TIP4P-Ew 晶格通过，不等于水合生产级复现，更不等于 UPA 能载入 MOF-808。
- **无湿实验**：载药、释放、稳定性、疗效全部 `NOT_MEASURED` / `NO_WET_LAB`。
