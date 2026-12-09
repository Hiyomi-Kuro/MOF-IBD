# Phase 18｜基线与遗留问题审计

**日期：** 2026-12-08  
**范围：** Git 基线、Phase 15/16/17 哈希清单只读校验、Phase 17 测试基线、Phase 17 产物在位性、Phase 17 遗留缺陷复现、运行时初探  
**结论：** **Git HEAD = `origin/main` = `7200682f260619fed361c01ce87a51c0bee4c365`，工作区无已跟踪修改。Phase 15 214/214、Phase 17 167/167 哈希匹配；Phase 16 154/157（3 条 doc 为 Phase 17 更新后的历史快照，预期）。测试 131 项（130 通过、1 跳过）。Phase 17 遗留缺陷 `P0_CRITICAL_CP2K_MISSING_ZR_KIND` 已实际复现：两套片段输入中的 complex 与 host 均含 6 个 Zr 原子，但没有 `&KIND Zr`。**

---

## 1. Git 基线

| 项 | 值 |
|---|---|
| 分支 | `main` |
| 本地 HEAD | `7200682f260619fed361c01ce87a51c0bee4c365` |
| `origin/main` | `7200682f260619fed361c01ce87a51c0bee4c365` |
| 预期 Phase 17 HEAD | `7200682f260619fed361c01ce87a51c0bee4c365`（一致） |
| 预期 Phase 17 原始基线 | `43e438935f94846e6056804b84556d08a03e026d`（历史父提交，不再是 HEAD） |
| 工作区（已跟踪） | **无修改** |
| 未跟踪 | Phase 18 新增输出 + 既有 `02_GitHub工具/third_party/zeopp-lsmo/source/` |

**没有执行** `git add`、`commit`、`push`、`reset` 或强制覆盖。

### 1.1 工作区异常（既有，不是本阶段产生）

| 路径 | 说明 | 处理 |
|---|---|---|
| `02_GitHub工具/third_party/zeopp-lsmo/source/` | Phase 12 以前的第三方 Zeo++ 源码树，长期未跟踪 | 不移动 |
| `05_杞借嵂璁＄畻/`（乱码目录名，内含空的 `Phase13_Pan2025_MD鍩哄噯澶嶇幇/00_inputs/`） | 早期 PowerShell 以错误编码创建的**空目录树**，不是科研证据 | 本阶段不动；如需清理，按 AGENTS.md 移入 `.tmp/清理归档_YYYY-MM-DD/` 并记账 |

---

## 2. 历史哈希清单只读校验

逐条重算 SHA-256，未改写任何清单：

| 清单 | 条数 | 存在且匹配 | 缺失 | 不匹配 | 清单自身 SHA-256 |
|---|---:|---:|---:|---:|---|
| `Phase15_输入与输出SHA256.csv` | 214 | **214** | 0 | 0 | `77ca7d95…c5ca446` |
| `Phase16_新增文件SHA256.csv` | 157 | **154** | 0 | 3 | `3b40867c…560c20a` |
| `Phase17_新增文件SHA256.csv` | **167** | **167** | 0 | 0 | `ce893ae0…4cbdad` |

Phase 16 的 3 条不匹配全部是 `doc` 类：`README.md`、`AGENTS.md`、`00_项目管理/研究资料导航_2026-10-27.md`。它们在 Phase 17 被合法更新，历史清单保留旧字节快照，因此按历史快照不再匹配——**预期，不是损坏**，也没有用当前字节重写清单。

校验明细：`.tmp/runs/2026-12-08/phase18/baseline/manifest_verification.json`。

---

## 3. 质量基线（Phase 18 开始时实测）

| 项 | 结果 |
|---|---|
| unittest | **131 项：130 通过、1 跳过、0 失败**（12.976 s） |
| portability | **PASS 10 / WARN 0 / FAIL 1**；FAIL = `vendor-hashes`（`__pycache__` 827 项，已知，不重写旧哈希） |
| navigation | **333 链接、0 issues、6 个 `.tmp` archive warnings** |
| absolute-paths | 171 个受维护代码/活动文档，未发现盘符绝对路径 |
| 运行环境 | Python 3.12.10 x64（`C:\Users\Helioscope\AppData\Local\Python\pythoncore-3.12-64`）；系统 `python` 为 3.8.10，需先注入 3.12 |
| OpenBLAS | 默认多线程在 4.7 GB 空闲内存下 `Memory allocation still failed`；已用 `OPENBLAS_NUM_THREADS=1` 复现基线 |

日志：`.tmp/runs/2026-12-08/phase18/baseline/`。

---

## 4. Phase 17 关键产物在位性

| 路径 | 内容 | 状态 |
|---|---|---|
| `04_MOF_MCOF/Phase17_DFT/fragments/` | 2 组 complex/host/guest（45 Å） | 在位，**含 Zr KIND 缺失缺陷** |
| `03_UPA分子研究/Phase17_UPA_QM/` | Neutral/N9⁺ 各 5 构象，`_sp` + `_opt` 共 20 输入 | 在位，未执行 |
| `04_MOF_MCOF/Phase17_T1_review_packet/` | 10 项审核表、连接图、接触表 | 在位，10/10 PENDING |
| `05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/` | **53** 个 `PRELIMINARY_GEOMETRY_ONLY` 姿态 | 在位 |
| `04_MOF_MCOF/Phase16_DFT/upa_neutral_energy.inp` | Phase 17 片段生成模板（C/F/H/N/O 五种 KIND） | 在位，**无 Zr KIND** |

原子数核对：Neutral 姿态 130（84 host + 46 guest）、N9⁺ 姿态 131（84 + 47）、T1 候选 84、UPA Neutral c1 46、UPA N9⁺ c1 47，与 Phase 17 报告一致。

---

## 5. P0 缺陷复现：`P0_CRITICAL_CP2K_MISSING_ZR_KIND`

### 5.1 复现方法

对 Phase 17 两套片段输入逐文件统计 `&COORD` 中元素与 `&KIND` 块：

| 文件 | 坐标原子数 | Zr 原子数 | 有 `&KIND Zr` |
|---|---:|---:|---|
| `neutral_.../complex.inp` | 130 | **6** | **否** |
| `neutral_.../host.inp` | 84 | **6** | **否** |
| `neutral_.../guest.inp` | 46 | 0 | 否（不需要） |
| `N9plus_.../complex.inp` | 131 | **6** | **否** |
| `N9plus_.../host.inp` | 84 | **6** | **否** |
| `N9plus_.../guest.inp` | 47 | 0 | 否（不需要） |

### 5.2 根本原因

`07_科研代码/scripts/phase17_build_fragment_inputs.py:30` 使用
`04_MOF_MCOF/Phase16_DFT/upa_neutral_energy.inp` 作为模板；该模板只是一个 46 原子 UPA 分子输入，只定义了 C/F/H/N/O 五种 KIND（模板第 116–135 行）。生成器只替换 `PROJECT`、`CHARGE`、`MULTIPLICITY`、盒子与 `&COORD`，**从不重建 KIND 表**。因此任何含 Zr 的片段都会保留“有 Zr 坐标、无 Zr KIND”的状态。

### 5.3 后果

- CP2K 在输入解析阶段就会报未知元素/缺少 KIND 并中止；`complex.inp` 与 `host.inp` **不能直接运行**。
- 因此 Phase 17 的 `NOT_EXECUTED` 不仅是“没有运行时”，这两套文件本身即使在有 CP2K 的机器上也会立即失败。
- 该缺陷直到 Phase 18 才被指出，原因见 5.4。

### 5.4 为什么 Phase 17 测试没有发现

`07_科研代码/tests/test_phase17_evidence.py::test_fragment_inputs_share_box_and_charge` 只检查：

- `status == NOT_EXECUTED`、`box_A == 45.0`、电荷记账、`ABC 45.0 45.0 45.0`、`CHARGE n`、host+guest 原子数。

它**没有**检查坐标元素集合与 `&KIND` 集合是否一致，也没有检查基组/赝势条目。测试通过只说明“盒子与电荷一致”，不说明输入可运行。Phase 18 的新验证器与测试已补上这一层（见 `Phase18_CP2K输入完整性审计.md`）。

---

## 6. 运行时基线（与 Phase 17 的差异）

Phase 17 记录“WSL 无法启动、Windows 无 CP2K，`BLOCKED_BY_MISSING_SOFTWARE`”。Phase 18 重新探测后得到更精确的图景：

| 项 | Phase 18 实测 |
|---|---|
| Windows CP2K | 无 |
| WSL2 `Ubuntu-24.04` | 仍无法启动：`Wsl/Service/CreateInstance/CreateVm/HCS/ERROR_COMMITMENT_LIMIT` |
| WSL1 `phase13-ubuntu` | **可以启动**（`4.4.0-22621-Microsoft`，8 逻辑核，约 4 GB 可用） |
| WSL1 中的 CP2K | **存在**：`/opt/micromamba/envs/cp2k/bin/cp2k.psmp`，SHA-256 `a0be1089…d8e4` |
| 初次尝试 | `libtorch_cpu.so`（350 MB）`failed to map segment`；根因是 **Windows 提交内存耗尽**（commit limit 50.27 GB，可用 0.05–0.31 GB；`igfxextN.exe` 单独占 32.98 GB 私有提交） |
| 处理 | 经用户授权，以管理员权限终止 `igfxextN.exe`；提交内存恢复到约 20 GB 可用 |
| 处理后 | `cp2k.psmp --version` **成功**：`CP2K version 2026.2`（source revision `7bdc449`） |

详细证据：`00_项目管理/Phase18_QM运行时与资源验证报告.md`、`00_项目管理/Phase18_CP2K运行时探测.json`。

**判定：** 本机运行时从“不存在”变为“**可用但受主机内存约束**”。这不等于生产级 DFT 资源充足；UPA（46–47 原子）可尝试，T1 host（84）与 complex（130–131）在 45 Å / 250 Ry 下未验证，且受 T1 人工审核门控。

---

## 7. Phase 17 → Phase 18 的差异（本阶段目标）

| 主题 | Phase 17 | Phase 18 |
|---|---|---|
| 片段 KIND | 只有 C/F/H/N/O | **按坐标自动生成全部元素 KIND，含 Zr** |
| 输入验证 | 盒子/电荷 | **元素、基组、赝势、坐标映射、设置一致性、SHA、数据文件条目** |
| UPA QM 输入 | `SMEAR ON` | **`SMEAR OFF` 优先**，重新生成 20 个输入 |
| D3(BJ) | 仅请求，未核实 | **实际运行确认 PBEsol-BJ 参数与色散能** |
| 运行时 | `BLOCKED_BY_MISSING_SOFTWARE` | **WSL1 CP2K 2026.2 可启动**；内存边界仍需实测 |
| 局部 E_int | 无 | 仍受 T1 审核与资源约束（见门控矩阵） |

---

## 8. P0 判定

| 项 | 判定 |
|---|---|
| Git 基线是否一致？ | **是**（HEAD = origin/main = `7200682`） |
| Phase 15/16/17 清单是否被改写？ | **否**（只读重算） |
| Phase 15 证据是否完整？ | **是**（214/214） |
| Phase 17 证据是否完整？ | **是**（167/167） |
| Phase 16 证据是否完整？ | **是**（154/154 证据文件；3 条 doc 预期不匹配） |
| 测试基线是否清楚？ | **是**（131：130/1/0） |
| `P0_CRITICAL_CP2K_MISSING_ZR_KIND` 是否复现？ | **是**（6 个 Zr、无 KIND，2 套输入） |
| 原始 CIF / T1 v1–v3 / UPA 拓扑是否改变？ | **否** |
| 是否执行 Git 写操作？ | **否** |
| 是否执行湿实验？ | **否** |
