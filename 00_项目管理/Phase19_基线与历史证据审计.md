# Phase 19｜基线与历史证据审计

**日期：** 2026-12-09
**上游：** Phase 18 `CONDITIONAL_GO`（`99_执行报告/Phase18_执行报告.md`）
**性质：** 只读审计 + 基线冻结。本文件不改写任何 Phase 15–18 证据；唯一新增内容是对 Phase 18 表述不一致的**勘误**（§9）。
**证据标签：** `MODEL_ONLY`；**无湿实验**。

---

## 1. 结论摘要

| 项 | 结论 |
|---|---|
| 最新 Git HEAD | `8fd7b66cdd823a5897504509f9a3922b0e441975`（2026-12-09 13:08），与 `origin/main` 同步 |
| 工作区（已跟踪文件） | 开始时**无修改**；仅 1 个**未跟踪**目录 `02_GitHub工具/third_party/zeopp-lsmo/source/`（非本阶段产生） |
| Phase 15 SHA | **214/214 完整**（missing 0 / changed 0） |
| Phase 16 SHA | **157 行**：missing 0 / changed 0；**3 条 doc 行为历史快照**（README / AGENTS / 导航，预期变化） |
| Phase 17 SHA | **167 行**：missing 0 / changed 0；同样 3 条 doc 快照 |
| Phase 18 SHA | **145 行**：missing 0 / changed 0 |
| 测试基线 | **152 项：151 通过、1 跳过、0 失败**（与 Phase 18 一致） |
| CP2K | WSL1 `phase13-ubuntu`：2026.2 可运行；binary SHA `a0be1089…d8e4` **未变**；4 个数据文件 SHA **未变** |
| WSL2 `Ubuntu-24.04` | **本阶段可启动**（`6.18.58.1-microsoft-standard-WSL2`，8 核、14 GB 可用）；**但未安装 CP2K** |
| Phase 18 GEO_OPT 输入 | **19 个 GEO_OPT 输入全部未执行**（0 个 `.out`） |
| Phase 18 UPA 输入执行率 | 38 个 `.inp` 中 **11 个有 `.out`**（全部为 ENERGY / ENERGY+MO） |
| T1 审核 | **10/10 `PENDING`**，无姓名/日期/签字/模型选择 |
| Phase 18 HOMO/LUMO 表述 | **不一致**：§1 与 §5.1 称「没有 HOMO/LUMO」，§5.4 与补充输出证明**确已执行**。勘误见 §9 |

**一句话：** Phase 15–18 的历史证据字节级完整；Phase 18 的「未执行」清单比它自己的摘要更保守（19 个 GEO_OPT 确实没有跑），但它对 HOMO/LUMO 的摘要写错了方向——这部分已经算过，且数值正确。

---

## 2. Git / GitHub 基线

```
HEAD      8fd7b66cdd823a5897504509f9a3922b0e441975   2026-12-09 13:08:00
parent    7200682f260619fed361c01ce87a51c0bee4c365   2026-12-08 20:27:00  (Phase 18 报告所记 HEAD)
remote    origin https://github.com/Hiyomi-Kuro/MOF-IBD.git  (fetch/push)
branch    main...origin/main  (无 ahead/behind 记录)
```

- `8fd7b66` 是 Phase 18 交付物的提交（新增 Phase 18 报告、SHA 清单、UPA/DFT 输入与输出等）。
- 本阶段**未执行** `git commit` / `git push` / `git reset`。
- 工作区唯一的未跟踪项是 `02_GitHub工具/third_party/zeopp-lsmo/source/`，属于 Zeo++ 参考源码目录（Phase 13 遗留），不是 Phase 19 产物，本阶段未触碰。

---

## 3. 历史 SHA 复核（只读）

Phase 15/16/17 的 `*_build_sha_manifest.py` **没有 `--verify` 模式**：把 `--verify` 传进去会**重写**清单。本阶段先用它们触发过一次重写（Phase 16/17 的 3 行 doc 快照被更新为当前 README/AGENTS/导航哈希），发现后立即用 `git checkout --` 从 HEAD 恢复字节，`git diff --stat` 现为空，确认**未留下任何改动**。

为避免再次发生，本阶段新增只读校验器：

```
python 07_科研代码/scripts/phase19_verify_manifests.py \
  --manifest 00_项目管理/Phase15_输入与输出SHA256.csv \
  --manifest 00_项目管理/Phase16_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase17_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase18_新增文件SHA256.csv \
  --json 00_项目管理/Phase19_历史清单校验.json
```

结果：

| 清单 | 行数 | missing | changed（非 doc） | changed（doc 历史快照） | 判定 |
|---|---:|---:|---:|---:|---|
| Phase15_输入与输出SHA256.csv | 214 | 0 | 0 | 0 | OK |
| Phase16_新增文件SHA256.csv | 157 | 0 | 0 | 3 | OK（预期） |
| Phase17_新增文件SHA256.csv | 167 | 0 | 0 | 3 | OK（预期） |
| Phase18_新增文件SHA256.csv | 145 | 0 | 0 | 0 → **3**（Phase 19 收尾改 README/AGENTS/导航后） | OK（预期） |

3 条 doc 快照 = `README.md`、`AGENTS.md`、`00_项目管理/研究资料导航_2026-10-27.md`。它们在 Phase 16/17/18 之后被后续阶段合法更新，因此这些清单里保留的是**当时的哈希**，这正是历史快照的定义。AGENTS.md §0.2 明确禁止因后续编辑而重写这些行。

**Phase 18 的 doc 快照变化说明：** 本文件 §3 的记录是在 Phase 19 开始时执行的，当时 Phase 18 清单 3 条 doc 行仍然匹配（=0）；Phase 19 收尾更新 README/AGENTS/导航之后变为 3。这是同一个机制，不是损坏。

---

## 4. 测试基线

```
py -3.12 -m unittest discover -s 07_科研代码/tests -p "test_*.py"
Ran 152 tests in 14.603s
OK (skipped=1)
```

与 Phase 18 报告的「152 项（151 通过、1 跳过）」一致。

### 4.1 运行环境异常（本阶段新增发现）

`python` 在 PATH 上解析到 **Python 3.8.10**（`D:\Python3.8.10\python.exe`），而项目固定包是 **3.12**：

- `07_科研代码/scripts/set_workspace_env.ps1` 会检查 `python --version` 是否为 3.12，**在 3.8 上会直接抛错**；
- 本阶段实际用的是显式 `py -3.12` + 手工设置 `PYTHONPATH`：

```powershell
$env:PYTHONPATH="<root>\07_科研代码\environments\python-3.12.10-site-packages;<root>\07_科研代码\src;<root>\07_科研代码\scripts"
py -3.12 -c "import numpy, rdkit"   # 3.12.10 / numpy 2.5.4 / rdkit 2026.09.1
```

这不影响结论，但**换机复现时要注意 PATH 顺序**。本阶段未修改 `set_workspace_env.ps1`，只在 `00_项目管理/Phase19_QM运行时与资源报告.md` 记录。

---

## 5. Phase 18 真实运行证据复核

复核对象：`04_MOF_MCOF/Phase18_DFT/`、`03_UPA分子研究/Phase18_UPA_QM/`、`.tmp/runs/2026-12-08/phase18/`。

| 复核项 | 结果 |
|---|---|
| Phase 18 UPA `.inp` 总数 | 38 |
| 其中有 `.out` | **11**（全部 exit_code 0） |
| 其中 GEO_OPT 输入 | **19**，`.out` 数 **0** |
| 片段目录（complex/host/guest） | 6 个 `.inp`，`.out` 数 **0** |
| 方法验证（水分子的 D3/BSSE、ZrO₂） | 5 个 `.inp`，5 个 `.out`（含 1 个失败：`zro2_d3bj` exit 1） |
| 失败运行是否保留 | 是，在 `.tmp/runs/2026-12-08/phase18/` |

11 个已执行输出（逐条）：

```
03_UPA分子研究/Phase18_UPA_QM/inputs/upa_neutral_c1_energy.out
03_UPA分子研究/Phase18_UPA_QM/inputs/upa_n9_plus_c1_energy.out
03_UPA分子研究/Phase18_UPA_QM/convergence/{cutoff_200,cutoff_300,rel_60,rel_100,box_35,box_40,basis_tzvp}/upa_neutral_c1_energy.out
03_UPA分子研究/Phase18_UPA_QM/supplementary/upa_neutral_c1_energy_mo.out
03_UPA分子研究/Phase18_UPA_QM/supplementary/upa_n9_plus_c1_energy_mo.out
```

**结论：** Phase 18 的「没有几何优化」是**真实**的，不是漏记；「没有 HOMO/LUMO」是**错的**（见 §9）。

---

## 6. 运行时复核（2026-12-09 实测）

| 项 | 实测值 | 与 Phase 18 对比 |
|---|---|---|
| Windows 物理内存 | 15.8 GB（Windows 报告 16,571,704 kB 可见） | 相同机型 |
| 当前可用物理内存 | ≈ 6.3 GB（`FreePhysicalMemory` 6,598,168 kB） | Phase 18 为 5.01 GB |
| 提交内存可用 | ≈ 16.0 GB（`FreeVirtualMemory` 16,765,220 kB） | Phase 18 为 17.37 GB |
| CPU | 8 逻辑核（`nproc` 8） | 相同 |
| D: 剩余空间 | 60.2 GB | Phase 18 为 66.98 GB |
| WSL1 `phase13-ubuntu` | `4.4.0-22621-Microsoft`，`free -m` 显示 16,183 MB 总、6,416 MB available | 相同 distro |
| WSL2 `Ubuntu-24.04` | **可启动**：`6.18.58.1-microsoft-standard-WSL2`，8 核，15 GB 总 / 14 GB 可用，4 GB swap | Phase 18 为 `ERROR_COMMITMENT_LIMIT` |
| WSL2 内 CP2K | **无**（`/opt` 下无 cp2k，`which cp2k.psmp` 为空） | — |
| WSL1 内 CP2K | `/opt/micromamba/envs/cp2k/bin/cp2k.psmp`，`CP2K version 2026.2`，`Source code revision 7bdc449` | 相同 |
| CP2K binary SHA-256 | `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4` | **未变** |
| `BASIS_MOLOPT` | `686dd72e7601ee41d4a173e4c7c3946f1e750f03095090f44d3821c180a81a61` | 未变 |
| `BASIS_MOLOPT_UCL` | `71789c403362b4072f47e7ebb8cbc89e215a3eda5d54059ead597cebf965e413` | 未变 |
| `GTH_POTENTIALS` | `5a9bfbc3b37a55917ade4fb704b80546d210d843759b94e3915e74acfc3fafb2` | 未变 |
| `dftd3.dat` | `4aa1e246a1661bb875590a67229cbc0747e9ad5e11ec1b8e47bce30db866dd1d` | 未变 |

**边界：** WSL2 现在能启动，但里面**没有** CP2K。安装 CP2K 属于「安装软件」，本阶段被明确禁止，因此所有 QM 仍然只在 WSL1 上跑。不得因为「WSL2 能起来」就宣称算力提升。

---

## 7. 资源约束（对本阶段计算计划的影响）

| 观测 | 数值 | 影响 |
|---|---|---|
| ZrO₂ 三原子单点（250 Ry / 20 Å） | **8.4 s / SCF 步**，100 步 ≈ 14 min | SCF 策略筛选必须串行收敛优先，不能一次开 7 个 |
| UPA Neutral c1 单点（250 Ry / 30 Å，OMP=4） | Phase 18 实测 8 min 03 s（21 步 SCF） | 几何优化必须靠 `SCF_GUESS` 热启动压步数 |
| UPA Neutral c1 单点（250 Ry / 40 Å） | Phase 18 实测 41 min 49 s | 40 Å + ANALYTIC 是 O(N²) 泊松求解，不能作为批量默认 |
| UPA 单作业峰值 RSS | ≈ 5.6 GB（本阶段 m5 实测） | **不能并行两个 UPA 作业**（6.3 GB 物理可用） |

---

## 8. T1 审核状态

`04_MOF_MCOF/Phase17_T1_review_packet/T1_review_packet_summary.json`：

```
status                    STRUCTURE_CHEMISTRY_REVIEW_PENDING
approval                  NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST
n_review_items            10
n_pending                 10
model_choice              PENDING
reviewer_fields_present   false
```

Phase 17 与 Phase 18 均未获得真实签字。**本阶段不代签**，门控 A 继续 `BLOCKED`（除非用户在 Phase 19 期间提供真实人工审核结果）。

---

## 9. Phase 18 HOMO/LUMO 勘误（不改写旧报告）

Phase 18 执行报告存在一处**内部矛盾**：

- `99_执行报告/Phase18_执行报告.md` §1「P3 部分完成」：
  > UPA Neutral/N9⁺ c1 单点已执行；**没有**几何优化、频率、HOMO/LUMO 或 improper QM 曲线。
- 同报告 §5.4：给出了 Neutral/N9⁺ 的 HOMO、LUMO 与 gap 数值；
- `03_UPA分子研究/Phase18_UPA独立QM与improper验证报告.md` 同样记载了 HOMO/LUMO 表并标注「是」。

**实际证据（本阶段复核原始输出）：**

| 文件 | 最终 SCF 块 | HOMO(72) | LUMO(73) | gap | 与 §5.4 是否一致 |
|---|---|---|---|---|---|
| `supplementary/upa_neutral_c1_energy_mo.out` | `AFTER SCF STEP 20`（21 步收敛） | −0.196163 Ha / −5.337874 eV | −0.083979 Ha / −2.285180 eV | 0.112184 Ha / 3.052694 eV | **一致** |
| `supplementary/upa_n9_plus_c1_energy_mo.out` | `AFTER SCF STEP 19`（20 步收敛） | −0.304196 Ha / −8.277592 eV | −0.245361 Ha / −6.676605 eV | 0.058835 Ha / 1.600987 eV | **一致** |

**勘误结论：**

1. HOMO/LUMO **确实执行并已获得**；错的是 §1 的摘要句，不是 §5.4 的数值。
2. §5.4 的数值取自**最终收敛 SCF 步**的本征值，不是中间步；本阶段逐位复核通过。
3. 仍然成立的边界：Kohn–Sham 轨道能隙**不是**光学带隙、**不是**激发能、**没有**构象平均、**不能**用于质子化稳定性判断。
4. Phase 18 报告**不重写**；本勘误只在 Phase 19 记录。`AGENTS.md` §7 的「Phase 18 … 无 HOMO/LUMO」表述同步在 Phase 19 更正（见 §12）。

---

## 10. 对 Phase 19 的任务映射

| Phase 19 工作包 | 前置状态 | 本阶段可否执行 |
|---|---|---|
| P1 CP2K 采集器 / BSSE 解析 | Phase 18 采集器无 BSSE 支持，`[ABORT]` 一律记 `FAILED` | **可执行**（纯解析，已用真实水二聚体输出验证） |
| P2 ZrO₂ SCF 收敛 | Phase 18 100 步不收敛，能量两态振荡 0.114 Ha | **可执行**（WSL1 CP2K 可用） |
| P3 UPA 几何优化 / 频率 | 19 个 GEO_OPT 输入一个没跑 | **可执行**（受 6.3 GB 内存限制，串行） |
| P4 improper QM 扫描 | 无任何 QM 曲线 | **可执行**（依赖 P3 的优化几何 + 约束语法验证） |
| P5 T1 审核资料包 | 10/10 PENDING | **只能生成资料包，不能签字** |
| P6 UPA–Zr₆ E_int | T1 未签字 + Zr SCF 未收敛 | **禁止执行**（双重阻断） |

---

## 11. 不能声称的事（本审计边界）

- 不能因为 WSL2 能启动就说「算力已恢复」——WSL2 内没有 CP2K。
- 不能因为 Phase 15–18 清单校验通过就说「历史结果已被重新计算验证」——那只证明**字节未变**。
- 不能因为 Phase 18 的 11 个 `.out` 存在就说「UPA 已做几何优化」——那 11 个全是 ENERGY。
- 不能因为本阶段修订了 §1 的措辞就说 Phase 18 报告「已更正」——旧报告保持原字节，勘误只存在于 Phase 19 文档。

---

## 12. 需要同步的更正文档（收尾状态）

| 文档 | 现表述 | Phase 19 处理 |
|---|---|---|
| `99_执行报告/Phase18_执行报告.md` | §1 称无 HOMO/LUMO | **未改**（历史文件），以本文件 §9 为准 |
| `AGENTS.md` §7 | 已替换为 Phase 19 状态；§6 基线 152 → **206** | **已更新** |
| `README.md` | 新增 Phase 19 条目 + 质量警告第 11 条 | **已更新** |
| `00_项目管理/研究资料导航_2026-10-27.md` | 新增 §12 Phase 19 入口 | **已更新** |

**副作用（已记录，不改旧清单）：** 因为 README / AGENTS / 导航被本阶段修改，Phase 16 与 Phase 17 的 SHA 清单里那 3 条 doc 行再次"不匹配"——这是**历史快照的正常表现**，不是数据损坏；`phase19_verify_manifests.py` 把它们单独归类为 `changed_doc_snapshot`。

---

**本文件不包含任何新的计算结果；所有数值均来自 Phase 15–18 的既有文件或 2026-12-09 的只读探测。**
