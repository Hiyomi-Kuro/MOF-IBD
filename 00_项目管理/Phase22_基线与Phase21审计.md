# Phase 22 基线与 Phase 21 审计

**执行日期：** 2026-12-10（UTC）
**唯一基线：** `15de070430d2efb5c05b072cd036834d7910630f`
**Phase 21 执行基线：** `9fc8b1735ffa40b037d40c1722d83d64764bfcfc`
**本阶段性质：** 审计 + 方法修复 + HPC 作业包；**没有任何远程 HPC 作业被提交**。

---

## 0. 结论摘要

| 项目 | 结果 | 证据 |
|---|---|---|
| 本地 HEAD 与 GitHub main | **一致**，均为 `15de070`，不存在后续提交 | `git rev-parse HEAD`、`git rev-parse origin/main` |
| 工作区已跟踪文件 | 干净（`git status` 无 `M`/`D`） | `git status --porcelain` |
| 未跟踪文件 | 2 项历史遗留，非本阶段产生 | 见 §2 |
| Phase 14–20 历史 SHA | missing 0 / changed 0（Phase 19 有 1 条已登记变更） | `phase19_verify_manifests.py` |
| Phase 21 新增文件 SHA | 268 行，missing 0 / changed 0 / unlisted 0 | `phase21_build_sha_manifest.py --verify` |
| Phase 21 测试基线 | 342 项：341 PASS、1 SKIP | `unittest discover` |
| CP2K 残留进程 | 基线时 0 个 | `pgrep -a cp2k` |
| WSL1 / 内存 | `phase13-ubuntu` WSL1 可启动；MemFree ≈6.3 GB，SwapFree ≈34 GB | `/proc/meminfo` |
| Phase 21 登记输入 | 96 行总登记（Phase 21 自身 45 行，19 行有输出） | `Phase21_QM_master_run_summary.csv` |
| Phase 21 HPC bundle | 26 个 `.inp`，`job_manifest.csv` 只有 24 行，2 个 orphan | §4 |
| Phase 21 fused-ring scan | 13 个输入；**12 个非零点破坏键长**，最大 0.458 Å | §5 |

---

## 1. Git 与基线

```
HEAD            15de070430d2efb5c05b072cd036834d7910630f
origin/main     15de070430d2efb5c05b072cd036834d7910630f
父提交          9fc8b17  (Phase 21 执行基线)
```

`git fetch origin` 后 `origin/main` 仍为 `15de070`。因此 Phase 22 以 `15de070` 为唯一基线，**不需要**先合并或重置。本阶段未执行 commit / push / reset。

---

## 2. 工作区与未跟踪文件

`git status --porcelain -uall` 只有一项未跟踪目录：

```
?? 02_GitHub工具/third_party/zeopp-lsmo/source/
```

| 路径 | 性质 | 处置 |
|---|---|---|
| `02_GitHub工具/third_party/zeopp-lsmo/source/` | 预先存在的 Zeo++ 上游源码树（含自己的 `.git`），不是 Phase 22 产物 | **保留，不移动**；不参与 Phase 22 计算 |
| `05_杞借嵂璁＄畻/` | 历史编码错误目录（`05_载药计算` 的乱码副本），其中只有空目录 `Phase13_Pan2025_MD鍩哄噯澶嶇幇`，**无文件** | **保留，待专门清理**；本阶段不动，避免与正式 `05_载药计算/` 混淆 |

两者都不影响 Phase 22 的输入、输出或 SHA 校验。

---

## 3. Phase 14–21 历史 SHA 校验（只读）

命令：

```
py -3.12 07_科研代码/scripts/phase19_verify_manifests.py \
  --manifest 00_项目管理/Phase14_输入来源与SHA256.csv \
  --manifest 00_项目管理/Phase15_输入与输出SHA256.csv \
  --manifest 00_项目管理/Phase16_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase17_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase18_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase19_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase20_新增文件SHA256.csv
py -3.12 07_科研代码/scripts/phase21_build_sha_manifest.py --verify
```

| 清单 | 行数 | missing | changed | 文档快照变更（预期） |
|---|---:|---:|---:|---:|
| Phase 14 | 66 | 0 | 0 | 2（README、导航） |
| Phase 15 | 214 | 0 | 0 | 0 |
| Phase 16 | 157 | 0 | 0 | 3（README、AGENTS、导航） |
| Phase 17 | 167 | 0 | 0 | 3 |
| Phase 18 | 145 | 0 | 0 | 3 |
| Phase 19 | 193 | 0 | **1**（`07_科研代码/tests/test_phase19_collector.py`，旧 `06f0dce1…` → 新 `48ca1b2b…`） | 3 |
| Phase 20 | 184 | 0 | 0 | 0 |
| Phase 21 | 268 | 0 | 0 | 0（unlisted 0） |

Phase 19 的 1 条变更是 AGENTS.md §7 已登记的 Phase 19 乱码路径修复，**不是本阶段造成**。清单文件本身未被改写。

Phase 21 历史证据（本阶段只读）：

| 文件 | SHA-256 前缀 |
|---|---|
| `99_执行报告/Phase21_执行报告.md` | `edd62a2a392bff59…` |
| `00_项目管理/Phase21_HPC_submission_bundle/job_manifest.csv` | `997f5e11e1aab0c7…` |
| `00_项目管理/Phase21_HPC_submission_bundle/SHA256SUMS.csv` | `1cd58fd0aa6d06eb…` |
| `03_UPA分子研究/Phase21_improper_QM/fused_ring_scan/fused_manifest.csv` | `e3d4b7ebf2a9e36e…` |
| `04_MOF_MCOF/Phase21_QM_master_run_summary.csv` | `fa407ece9bb57bc5…` |

Phase 22 的勘误只写在本阶段文档和新增 CSV/JSON 中，**不回写 Phase 21 原始报告**。

---

## 4. Phase 21 HPC bundle 的 24/26 不一致

目录：`00_项目管理/Phase21_HPC_submission_bundle/`

| 项目 | 数量 |
|---|---:|
| 目录内实际 `.inp` | **26** |
| `job_manifest.csv` 行数 | **24** |
| `SHA256SUMS.csv` 中的 `.inp` 行 | **26** |
| manifest 未列出的文件 | **2**：`upa_fire.inp`、`upa_fire2.inp` |

根本原因（已核对 `phase21_hpc_bundle.py`）：

1. `copy_inputs()` 只做 `shutil.copy2`，**从不清空目标目录**，旧文件会残留；
2. `submit_all_slurm.sh` / `submit_all_pbs.sh` 遍历 `inputs/*/*.inp`，不读 manifest。

后果：若直接运行 Phase 21 的 `submit_all`，可能提交：

* 已被本机 CP2K 2026.2 判为 `INPUT_ERROR` 的 FIRE/FIRE2；
* 尚未完成筛选的 200 步 production 候选；
* 13 个坐标定义错误的 fused-ring 输入。

Phase 22 的处置见 `Phase22_HPC作业包一致性与提交安全报告.md` 与 `Phase22_HPC_submission_bundle/excluded_registry.csv`。Phase 21 bundle **未修改、未删除**。

---

## 5. Phase 21 fused-ring scan 的几何审计

`03_UPA分子研究/Phase21_improper_QM/fused_ring_scan/` 共 13 个输入。Phase 22 用真实 Amber 拓扑重算后确认：

* Phase 21 使用 `(19, 18, 20, 27)` = `C12-N3-C13-N6`，并把 C12 放在第一位；
* Amber 实际参数顺序是 `(20, 27, 19, 18)` = `C13-N6-C12-N3`，中心原子 C12 位于**第三位**；
* 平面参考应为 **180°**，不是 0°；
* 旋转的是环原子 N6（27），绕 N3–C13 非键轴旋转，`k-l` 键是环键。

逐点键长比较（相对 0° 点）：

| 点 | 最大键长变化 | 典型被破坏的键 |
|---|---:|---|
| +30° | 0.4577 Å | C17–N6 +0.4577、C10–N6 +0.3868、C12–N6 +0.1138 |
| +25° | 0.3341 Å | C17–N6 +0.3341、C10–N6 +0.2803、C12–N6 +0.0805 |
| −30° | 0.4408 Å | C17–N6 +0.4408、C10–N6 +0.3832、C12–N6 +0.1138 |
| 0° | 0 Å | 参考点 |

这与任务给出的 N6–C10 `1.3783→1.7650`（Δ=0.3867）和 N6–C12 `1.3800→1.4938`（Δ=0.1138）**一致**。完整逐点数据：

* `03_UPA分子研究/Phase22_UPA_improper拓扑与扫描坐标审计/phase21_fused_scan_errata.csv`
* `03_UPA分子研究/Phase22_UPA_improper分析.json` → `phase21_fused_scan_errata`

结论：13 个输入全部标记 `INVALID_GEOMETRY_PENDING_REBUILD`，不进入任何可提交清单；原始文件保留为失败方法学证据。

---

## 6. Phase 21 登记输入与输出状态

`04_MOF_MCOF/Phase21_QM_master_run_summary.csv` 共 **96** 行登记（含 Phase 18–21 对照）。

Phase 21 自身：**45 行**，其中 19 行有输出 SHA；状态分布：

| 状态 | 行数 |
|---|---:|
| `NOT_RUN` | 26 |
| `MPI_ABORT` | 6 |
| `GEO_OPT_NOT_CONVERGED` | 5 |
| `INPUT_ERROR` | 5 |
| `OPERATOR_STOP` | 1 |
| `SCF_NOT_CONVERGED` | 1 |
| `OK_ENERGY` | 1 |

全部 96 行的状态分布：`NOT_RUN 36`、`OK_ENERGY 29`、`INPUT_ERROR 7`、`INCOMPLETE 6`、`GEO_OPT_NOT_CONVERGED 6`、`MPI_ABORT 6`、`SCF_NOT_CONVERGED 3`、`OPERATOR_STOP 2`、`OK_BSSE 1`。

任何 `NOT_RUN` / `WAIT_*` 都没有被本阶段改写成已完成。

---

## 7. 本机运行环境（基线时）

| 项目 | 值 | 命令 |
|---|---|---|
| 物理内存 | 15.8 GB | `Win32_OperatingSystem` |
| 可用物理内存 | ≈6.2 GB（WSL1 MemFree 6.3 GB） | `free -m` |
| Swap free | ≈34 GB | `/proc/meminfo` |
| WSL 发行版 | `phase13-ubuntu` = WSL1；`Ubuntu-24.04` = WSL2（无 CP2K） | `wsl -l -v` |
| CP2K | 2026.2，rev `7bdc449`，SHA-256 `a0be1089…d8e4` | `cp2k.psmp --version`、`sha256sum` |
| 数据目录 | `/opt/micromamba/envs/cp2k/share/cp2k/data` | 含 `BASIS_MOLOPT` 等 |
| CP2K 残留进程 | 0 | `pgrep -a cp2k` |

300 Ry 46 原子作业历史峰值 10.1 GB，加 1.8 GB 安全余量需要 11.9 GB，**本机不能运行**。本阶段只运行 9 原子乙酰胺小体系（K=10/20），见 `04_MOF_MCOF/Phase22_CP2K受约束几何优化方法验证.md`。

---

## 8. 不可得出的结论

* Phase 21 bundle 的修复不等于任何远程作业已提交或已执行；
* Phase 21 fused-ring 的 13 个能量（若未来有人运行）不能解释为单一 improper 的 QM 势能；
* Phase 21 的 45 行登记中只有 19 行有输出，**不能**把其余行计为完成；
* 本机资源读数只描述 2026-12-10 的这台机器，不是 HPC 集群的资源保证。
