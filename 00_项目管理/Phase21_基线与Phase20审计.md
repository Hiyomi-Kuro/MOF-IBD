# Phase 21｜基线与 Phase 20 内部一致性审计

**日期：** 2026-12-09
**唯一执行基线：** `9fc8b1735ffa40b037d40c1722d83d64764bfcfc`
**Phase 20 执行基线：** `812ed5a1a2b0de164072cb97c346789b43dcc5eb`（Phase 20 报告生成时）
**审计原则：** 只读。未执行 `git commit` / `push` / `reset`，未覆盖 Phase 20 输入/输出/报告，未重建历史 SHA 清单，未代签 T1。

---

## 1. 结论摘要

| 项 | 结果 |
|---|---|
| 本地 HEAD | **`9fc8b1735ffa40b037d40c1722d83d64764bfcfc`** |
| GitHub `origin/main` | **`9fc8b1735ffa40b037d40c1722d83d64764bfcfc`**（与本地一致） |
| Phase 20 执行基线 | `812ed5a`；`9fc8b17` 只是其后的交付物提交，**不是基线冲突** |
| 工作区 | 除既有未跟踪第三方目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` 外干净 |
| Phase 14–20 历史 SHA | 全部 missing 0；Phase 19 有 **1 条 changed**（测试基础设施修复），Phase 20 changed 0 |
| Phase 20 主登记表 | **51 个输入，41 个已执行**（JSON/CSV 一致） |
| Phase 20 门控矩阵写的 47 | **历史快照，少登记 4 个 Phase 20 UPA 输入**（见 §3） |
| Phase 20 `coverage_complete` | 原实现是永不失败的 `all(True for _ in rows)`；Phase 21 已重写 |
| Phase 20 测试基线 | **265 项：264 通过、1 跳过**（本阶段未删除跳过项） |
| CP2K 进程 | 审计开始时 0 个残留；本阶段小体系作业严格串行 |
| 内存 | 物理 15.8 GB；进入时 MemFree 约 8.6 GB；300 Ry UPA 历史峰值 10.1 GB |
| T1 | 11 行全部 `PENDING`，reviewer/date/signature 全空；A/F 仍 `BLOCKED` |

---

## 2. Git 与工作区

```
$ git rev-parse HEAD
9fc8b1735ffa40b037d40c1722d83d64764bfcfc
$ git rev-parse origin/main
9fc8b1735ffa40b037d40c1722d83d64764bfcfc
$ git status --porcelain
?? 02_GitHub工具/third_party/zeopp-lsmo/source/
```

最近提交：

| 提交 | 说明 |
|---|---|
| `9fc8b17` | Phase 20 交付物提交（本次任务给定的唯一基线） |
| `812ed5a` | Phase 20 执行报告生成时的 HEAD |
| `8fd7b66` | Phase 19 报告记录的执行 HEAD |

**解释：** Phase 20 报告在 `812ed5a` 上生成，随后用 `9fc8b17` 提交交付文件；这是正常的“执行 → 归档”顺序，不是基线冲突。Phase 21 以 `9fc8b17` 为唯一基线。

未跟踪的 `02_GitHub工具/third_party/zeopp-lsmo/source/` 在 Phase 19/20 审计中已记录，Phase 21 未触碰、未移动、未删除。

---

## 3. Phase 20 的两处历史报告不一致（正式勘误）

Phase 20 历史报告**不重写**；以下勘误由 Phase 21 正式记录。

### 3.1 51 vs 47 个输入

| 来源 | 数字 | 解释 |
|---|---:|---|
| `04_MOF_MCOF/Phase20_QM_master_run_summary.json` | **51** | 实际登记表：Phase 18 对照 5 + Phase 19 全部 27 + Phase 20 improper 15 + Phase 20 UPA 4 |
| `00_项目管理/Phase20_计算推进与门控矩阵.md` E 行 | 47 | 只覆盖 Phase 18 + Phase 19 + Phase 20 improper（5+27+15=47），**漏掉 4 个 Phase 20 UPA 输入**：`feasibility/upa_neutral_c1_ef250`、`forces/upa_neutral_c1_force250`、`forces/upa_neutral_c1_force300`、`preopt/upa_neutral_c1_preopt250` |

**勘误：** 正确的 Phase 20 登记表数字是 **51 个输入 / 41 个已执行**。47 是生成门控矩阵时的早期快照，不是另一套有效登记表。

### 3.2 Phase 19 SHA changed 1 vs changed 0

| 来源 | 写法 | 实际 |
|---|---|---|
| `Phase20_基线与历史证据审计.md` §3 | 进入任务时 changed 0 | 进入时正确 |
| 同一文件 §3.1 | 修复测试路径后 changed 1 | 正确 |
| `Phase20_计算推进与门控矩阵.md` P0 行 | 写成 changed 0 | **未反映 §3.1 的 1 条 changed** |

**勘误：** Phase 19 清单 **193 行，missing 0 / changed 1**。唯一 changed 是任务书明确要求的测试基础设施修复：

| 文件 | 原 SHA-256 | 新 SHA-256 |
|---|---|---|
| `07_科研代码/tests/test_phase19_collector.py` | `06f0dce1e8408a8808c5a1ff4bd302550e7e5dcfe7d1638681d40fdac4260dc9` | `48ca1b2b7d88eb4b93bfe979f68d2be5e1e7e684b2ee8b4c10edf59be397b59b` |

该修复只把乱码目录 `07_绉戠爺浠ｇ爜` 改为 `07_科研代码`，不涉及任何科研数据。**不得**为让校验回到 0 而重写历史清单。

### 3.3 附带的第三处数字不一致（improper 曲率）

Phase 20 的 `improper_analysis_neutral_amide250.json` 写：

- `qm_harmonic_k_kcal_mol_rad2 = 50.84`
- `mm_harmonic_k_kcal_mol_rad2 = 43.29`
- `mm_over_qm_k = 0.851`

但 `Phase20_计算推进与门控矩阵.md` §3 写：

- “曲率 QM **49.99** vs MM **42.61**（MM/QM **0.852**；带一次项 50.14/42.49 = 0.847）”

这两组数字不能同时是同一个拟合。Phase 21 用统一的 `E=c+bθ+aθ²`（|θ|≤10°）重新拟合得到：

- QM `a = 50.374`，MM `a = 42.769`，比值 **0.8490**；
- 若写成传统 `1/2 k(θ−θ0)²`，则 `k=2a`：QM 100.748、MM 85.539（比值仍 0.8490）。

**勘误：** Phase 20 门控矩阵的 49.99/42.61 是未注明拟合定义的旧数字；Phase 20 分析 JSON 的 50.84/43.29 是无截距 `E=aθ²` 的结果；Phase 21 的 50.374/42.769 是带截距与一次项的局部二次拟合。三者定义不同，不能混用。详见 `03_UPA分子研究/Phase21_UPA_improper数据定义与拟合审计.md`。

---

## 4. Phase 14–20 历史 SHA 只读校验

命令使用只读的 `phase19_verify_manifests.py`；未调用 Phase 15/16/17 的清单构建脚本（它们没有 `--verify` 模式，传入会重写历史清单）。

| 清单 | 行数 | missing | changed | doc 快照 | 判定 |
|---|---:|---:|---:|---:|---|
| Phase14_输入来源与SHA256.csv | 66 | 0 | 0 | 2 | OK |
| Phase15_输入与输出SHA256.csv | 214 | 0 | 0 | 0 | OK |
| Phase16_新增文件SHA256.csv | 157 | 0 | 0 | 3 | OK |
| Phase17_新增文件SHA256.csv | 167 | 0 | 0 | 3 | OK |
| Phase18_新增文件SHA256.csv | 145 | 0 | 0 | 3 | OK |
| Phase19_新增文件SHA256.csv | 193 | 0 | **1** | 2 | 预期（测试路径修复） |
| Phase20_新增文件SHA256.csv | 184 | 0 | 0 | 0 | OK |

原始 JSON 证据：`.tmp/runs/2026-12-09/phase21/p0_sha_verify.json`。

`doc 快照` 指 `README.md`、`AGENTS.md`、`研究资料导航_2026-10-27.md` 被后续阶段合法更新；它们单独计数，不与科研数据混同。

---

## 5. Phase 20 主登记表与状态复核

Phase 20 主登记表：

- CSV：`04_MOF_MCOF/Phase20_QM_master_run_summary.csv`（51 行）
- JSON：`04_MOF_MCOF/Phase20_QM_master_run_summary.json`（`n_inputs=51`，`n_executed=41`）

状态分布（Phase 20 原采集器）：

| 状态 | 数量 |
|---|---:|
| `OK_ENERGY` | 28 |
| `OK_BSSE` | 1 |
| `GEO_OPT_NOT_CONVERGED` | 1 |
| `INCOMPLETE` | 6 |
| `OPERATOR_STOP` | 1 |
| `SCF_NOT_CONVERGED` | 2 |
| `INPUT_ERROR` | 2 |
| `NOT_RUN` | 10 |
| **合计** | **51** |

Phase 21 用新采集器重新登记为 **96 个输入**（Phase 18/19/20 全部 + Phase 21 新增输入），覆盖判定见
`04_MOF_MCOF/Phase21_QM_master_run_summary.json` 的 `coverage_complete` / `coverage_errors`。

---

## 6. Phase 20 正式输入/输出/资源/exit_code 复核

| 作业 | 输入 SHA-256 | 输出 | exit | 峰值 RSS | 状态 |
|---|---|---|---|---|---:|---|
| `preopt/upa_neutral_c1_preopt250` | `c8f294bd…` | 260 278 B | 0 | **8 701 MB** | `GEO_OPT_NOT_CONVERGED`（8 步，MAX_ITER） |
| `feasibility/upa_neutral_c1_ef250` | `5c20e749…` | 136 254 B | 0 | **8 674 MB** | `OK_ENERGY` |
| `forces/upa_neutral_c1_force250` | `61832f91…` | 140 712 B | 0 | **8 701 MB** | `OK_ENERGY` |
| `forces/upa_neutral_c1_force300` | — | **无 `.out`** | — | — | `NOT_RUN` |
| `scan250` 13 点 | 见 manifest | 13 × `.out` | 0 | 8 695–8 699 MB | 13/13 `OK_ENERGY` |
| Phase 19 300 Ry `scan_neutral_dev05` | — | 135 849 B | 有 `.exit_code` | **10 109 MB** | `OK_ENERGY`（Phase 19 历史） |

资源字段口径：Phase 20 的 `MemAvailable` 是 `MemFree+Buffers+Cached` 派生值，可能高估安全内存；Phase 21 在 WSL1 上改用保守的 `MemFree`。

---

## 7. Phase 20 原始 improper 扫描文件

- 原始 CSV：`03_UPA分子研究/Phase20_improper_QM/scan250/improper_scan_neutral_amide250.csv`
  - SHA-256 `65b3db2a6b6c4939f4c1ba996732eebc6bea5ee4932b79d3c50c71f253ed85ca`
  - 13 点，13 个 `OK_ENERGY`，`geometry_unchanged=True`（逐点 SHA 一致）
  - **Phase 21 未修改该文件**
- Phase 21 纠正符号后的新分析：
  - `03_UPA分子研究/Phase21_improper_QM/amide_reanalysis/improper_scan_neutral_amide250_signed.csv`
  - 定义：`signed_deviation = wrap(achieved_torsion - 180)`
  - 最低点：**signed +5°**（不是 Phase 20 写的 requested −5°）
  - `E(signed +30) − E(signed −30) = −3.9889 kcal/mol`；能量数值本身未改变，只纠正符号/标签

---

## 8. Phase 20 测试结果复核

Phase 20 报告基线：**265 项，264 通过、1 跳过**。本阶段开始时复核仍为该基线；Phase 21 新增测试后见
`99_执行报告/Phase21_执行报告.md`。

唯一跳过项是既有的 `test_workbook_reexport`，Phase 21 **未删除、未改成 PASS**。

---

## 9. CP2K 进程、内存与运行时

| 项 | 值 |
|---|---|
| CP2K | WSL1 `phase13-ubuntu`，`/opt/micromamba/envs/cp2k/bin/cp2k.psmp` |
| 版本 | CP2K 2026.2，revision `7bdc449` |
| binary SHA-256 | `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4` |
| 物理内存 | 15.8 GB（16 571 704 kB） |
| 进入时 MemFree | ≈ 8.6 GB（WSL1 无 `MemAvailable`） |
| 进入时 CP2K 残留 | 0 |
| D: 剩余 | ≈ 67 GB |

本阶段的小体系验证作业严格串行；UPA 46 原子 300 Ry 作业被资源闸门拒绝（见
`00_项目管理/Phase21_300Ry精度与HPC资源可行性报告.md`）。

---

## 10. T1 当前人工审核状态

- 审核表：`04_MOF_MCOF/Phase19_T1结构化学审核资料包/T1_review_form_phase19.csv`
- SHA-256：`2dc5ff533c9fc204ec55ecc5e73d683354b4b26ff373e4a9768ae9fac019692d`
- 11 行全部 `PENDING`；`reviewer` / `date` / `signature` 全空。
- Phase 21 只新增 `04_MOF_MCOF/Phase21_T1专家审核决策摘要.md`，**未代签**。
- 因此 A 门控 `BLOCKED`，F 门控 `BLOCKED`；**未运行任何 host/guest/complex QM**。

---

## 11. Phase 20 内部一致性审计结论

| # | 发现 | Phase 21 处理 |
|---:|---|---|
| 1 | `coverage_complete = all(True for _ in rows)` 永真 | 新建 `phase21_build_master_summary.py`，required/optional roots + 重复/遗漏/范围外检查 |
| 2 | `DEFAULT_ROOTS` 含不存在的 `Phase20_DFT` 被静默跳过 | 改为 optional root，记录 `SKIPPED`，不参与 PASS |
| 3 | 门控矩阵 47 vs 登记表 51 | 正式勘误：47=5+27+15，漏 4 个 Phase 20 UPA 输入 |
| 4 | Phase 19 changed 1 被门控矩阵写成 0 | 正式勘误：唯一 changed 是测试路径修复 |
| 5 | Phase 20 采集器只解析两个 force 指标 | 新采集器解析四项 criteria（MAX_DR/RMS_DR/MAX_FORCE/RMS_FORCE） |
| 6 | Phase 20 improper 扫描 `target = planar − request` 导致符号反转 | Phase 21 用 `signed = wrap(achieved − planar)`，原 CSV 不改 |
| 7 | Phase 20 `CONSTRAINED_RELAXED_SCAN` 可能被静默写成 ENERGY | Phase 21 只允许 `RIGID_SCAN_NO_RELAXATION`，其他模式直接报错 |
| 8 | Phase 20 收集器让失败能量进入 qmin | Phase 21 仅 `OK_ENERGY` + exit 0 + SCF + SHA + geometry_unchanged 才参与 |

---

## 12. 边界

- 本审计**不**声称 Phase 20 报告需要重写；Phase 20 历史文件保持原字节。
- 本审计**不**声称 Phase 19/20 的计算无效；被纠正的是状态标签、覆盖范围和符号定义。
- 本审计**不**涉及任何湿实验、吸附自由能、结合能或质子化稳定性结论。
- 本审计**不**把 `NOT_RUN` 写成已执行，也不把 HPC 作业包写成已提交。
