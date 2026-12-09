# Phase 20｜基线与历史证据审计

**日期：** 2026-12-09
**审计对象：** 本地工作区 HEAD、GitHub main、Phase 14–19 历史 SHA 清单、Phase 19 全部正式 QM 输入/输出、`.tmp/runs/2026-12-09/phase19/`、测试基线、CP2K/WSL/内存状态、Phase 19 GEO_OPT 重启文件与轨迹
**审计原则：** 只读。未执行 `git commit` / `push` / `reset`，未覆盖任何历史输入输出，未删除失败日志，未改写历史报告。

---

## 1. 结论摘要

| 项 | 结果 |
|---|---|
| 本地 HEAD | **`812ed5a1a2b0de164072cb97c346789b43dcc5eb`** |
| GitHub `origin/main` | **`812ed5a1a2b0de164072cb97c346789b43dcc5eb`**（与本地一致） |
| Phase 19 报告记录的 HEAD | `8fd7b66` —— 为执行时 HEAD，`812ed5a` 是其后的交付物提交，**不是基线冲突** |
| Phase 14 历史清单 | 66 行，missing 0 / changed 0（2 条 doc 快照为预期变更） |
| Phase 15 历史清单 | **214 行**，missing 0 / changed 0 |
| Phase 16 历史清单 | 157 行，missing 0 / changed 0（3 条 doc 快照为预期变更） |
| Phase 17 历史清单 | 167 行，missing 0 / changed 0（3 条 doc 快照为预期变更） |
| Phase 18 历史清单 | 145 行，missing 0 / changed 0（3 条 doc 快照为预期变更） |
| Phase 19 历史清单 | **193 行**，missing 0 / changed 0 |
| 进入时全量测试 | **206 项：205 通过、1 跳过、0 失败**（与 Phase 19 报告一致） |
| CP2K 2026.2 | WSL1 `phase13-ubuntu` 可用；WSL2 `Ubuntu-24.04` 可启动但**无 CP2K** |
| 进入时内存 | 物理 15.8 GB，MemFree 约 8.7 GB（WSL1 内核 4.4 无 `MemAvailable`，Phase 20 改用派生值并标注来源） |
| 进入时 CP2K 进程 | 无残留（`pgrep` 计数 0）；Phase 20 作业在审计之后才启动 |

**历史清单未被重写。** 本次只使用只读校验器 `phase19_verify_manifests.py`，没有调用 Phase 15/16/17 的清单构建脚本（它们没有 `--verify` 模式，传入会重写历史清单）。

---

## 2. Git 基线

```
$ git rev-parse HEAD
812ed5a1a2b0de164072cb97c346789b43dcc5eb

$ git rev-parse origin/main
812ed5a1a2b0de164072cb97c346789b43dcc5eb

$ git ls-remote origin main
812ed5a1a2b0de164072cb97c346789b43dcc5eb  refs/heads/main
```

最近提交：

| 提交 | 时间 | 说明 |
|---|---|---|
| `812ed5a` | 2026-12-09 15:48 | Phase 19 交付物提交（本次任务给定 HEAD） |
| `8fd7b66` | 2026-12-09 13:08 | Phase 19 执行时的 HEAD（Phase 19 报告记录值） |
| `7200682` | 2026-12-08 20:27 | Phase 18 |

**解释：** Phase 19 执行报告写 `8fd7b66` 是因为报告在交付物提交前生成；`812ed5a` 只增加 Phase 19 交付文件。两者不构成基线冲突，**不得**因此重写 Phase 19 报告。

进入任务时工作区状态（只跟踪文件）：

```
 M 07_科研代码/tests/test_phase19_collector.py   ← Phase 20 修正乱码脚本路径（见 §7）
?? 02_GitHub工具/third_party/zeopp-lsmo/source/  ← Phase 19 起就存在的未跟踪目录
```

`02_GitHub工具/third_party/zeopp-lsmo/source/` 在 Phase 19 审计中已记录为未跟踪第三方源码目录，Phase 20 未触碰、未移动、未删除。

---

## 3. 历史 SHA 清单只读校验

命令（`py -3.12`，`PYTHONPATH` 手工设置）：

```
python 07_科研代码/scripts/phase19_verify_manifests.py \
  --manifest 00_项目管理/Phase14_输入来源与SHA256.csv \
  --manifest 00_项目管理/Phase15_输入与输出SHA256.csv \
  --manifest 00_项目管理/Phase16_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase17_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase18_新增文件SHA256.csv \
  --manifest 00_项目管理/Phase19_新增文件SHA256.csv
```

| 清单 | 行数 | missing | changed | doc 快照 | 判定 |
|---|---:|---:|---:|---:|---|
| Phase14_输入来源与SHA256.csv | 66 | 0 | 0 | 2 | OK |
| Phase15_输入与输出SHA256.csv | 214 | 0 | 0 | 0 | OK |
| Phase16_新增文件SHA256.csv | 157 | 0 | 0 | 3 | OK |
| Phase17_新增文件SHA256.csv | 167 | 0 | 0 | 3 | OK |
| Phase18_新增文件SHA256.csv | 145 | 0 | 0 | 3 | OK |
| Phase19_新增文件SHA256.csv | 193 | 0 | 0 | 0 | OK |

> `doc 快照` 指 `README.md`、`AGENTS.md`、`00_项目管理/研究资料导航_2026-10-27.md` 在后续阶段被合法更新。它们被单独计数，不与科研数据混同。Phase 19 清单在其收尾后生成，因此本轮 0 条快照。

**未使用** `phase15_build_sha_manifest.py` / `phase16_*` / `phase17_*`，避免误触发重写。

### 3.1 任务要求的一处测试修复及其对 Phase 19 清单的影响（提前记录）

任务书 P1/3.4 要求修复 `07_科研代码/tests/test_phase19_collector.py` 中乱码的脚本目录路径。该文件**在 Phase 19 的 SHA 清单内**，因此修复后 Phase 19 清单会有 **1 条 changed**：

| 项 | 值 |
|---|---|
| 文件 | `07_科研代码/tests/test_phase19_collector.py` |
| 原字节 / SHA-256 | 9 091 / `06f0dce1e8408a8808c5a1ff4bd302550e7e5dcfe7d1638681d40fdac4260dc9` |
| 新字节 / SHA-256 | 9 285 / `48ca1b2b7d88eb4b93bfe979f68d2be5e1e7e684b2ee8b4c10edf59be397b59b` |
| 改动内容 | 仅把 `ROOT / "07_绉戠爺浠ｇ爜" / "scripts"` 改为 `ROOT / "07_科研代码" / "scripts"` |
| 清单文件本身 | **未改写**（字节不变） |
| 其余 192 条 | 未变 |

**结论：** §3 的 `changed 0` 是**进入任务时**的状态。修复后 Phase 19 清单的校验结果是 `missing 0 / changed 1`，且这 1 条是任务书明确要求的基础设施修复，不涉及任何科研数据。**不得**为了让校验回到 0 而重写历史清单。

---

## 4. Phase 19 正式 QM 输入/输出复核

完整逐文件登记见 `04_MOF_MCOF/Phase20_QM_master_run_summary.csv`（Phase 20 P3）。审计时点概览：

| 目录 | 输入 | 已执行 | 实际状态（Phase 20 重新分类后） |
|---|---:|---:|---|
| `03_UPA分子研究/Phase19_UPA_QM/method/` | 6 | 3 | m1 `INCOMPLETE`；m2 `INCOMPLETE`；m5 `OPERATOR_STOP`（exit 143）；m3/m4/m6 `NOT_RUN` |
| `03_UPA分子研究/Phase19_UPA_QM/geo_opt/` | 2 | 1 | neutral c1 **`INCOMPLETE`**（Phase 19 误标 `OK_ENERGY`）；N9⁺ `NOT_RUN` |
| `03_UPA分子研究/Phase19_improper_QM/scan/`（UPA 本体） | 5 | 2 | dev00 `INCOMPLETE`；dev05 `OK_ENERGY`；dev10 `INCOMPLETE`；dev20/dev30 `NOT_RUN` |
| `03_UPA分子研究/Phase19_improper_QM/acetamide_model/` | 7 | 7 | 全部 `OK_ENERGY` |
| `04_MOF_MCOF/Phase19_DFT/zro2_scf/` | 7 | 4 | A `SCF_NOT_CONVERGED`；B/C `OK_ENERGY`；D `INCOMPLETE`（OOM）；E/F/G `NOT_RUN` |
| `04_MOF_MCOF/Phase18_DFT/method_validation/`（对照） | 5 | 5 | 4 × `OK_ENERGY` + 1 × `OK_BSSE` |

**关键复核：**

1. `upa_neutral_c1_geo_opt.out`（149 877 B，SHA-256 `e8bda6e697ccac52e9125ff0cbd0d1a3afd2ae6d4671feb46fac0175058b6bd7`）
   - `RUN_TYPE GEO_OPT`，SCF 三个块全部收敛；
   - 有 `OPT| Step number 0` 与 `OPT| Step number 1`；
   - 有 `OPTIMIZATION STEP: 2` 但没有第三个 OPT 报告；
   - **没有** `GEOMETRY OPTIMIZATION COMPLETED`，**没有** `MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED`，**没有** `.exit_code`；
   - 因此它是 **`INCOMPLETE`**，Phase 19 的 `OK_ENERGY` 是错误分类。
2. `run_summary_phase19.json`（16 768 B，SHA-256 `fb2367b69968ab1784be1a50fc4ebac16d9d5e9071d31b6bda225c3ba07b2e01`）中该条目的 `status` 确为 `OK_ENERGY`，`geo_opt_completed=false`，`n_scf_blocks=3` —— 错误可复现，不是转述错误。
3. `method/` 六个输入只有 m1/m2/m5 产生 `.out`，m3/m4/m6 从未运行。**不得**把这六个输入写成“已完成的方法收敛测试”。
4. UPA 本体 improper 扫描只有 dev05 完整；dev00/dev10 缺 exit code。

---

## 5. Phase 19 GEO_OPT 重启与轨迹审计

`phase20_build_upa_inputs.py restart-audit` 的结果见
`03_UPA分子研究/Phase20_UPA_QM/restart_audit_phase20.json`：

| 项 | 实际值 |
|---|---|
| restart 文件 | `phase19_upa_neutral_c1_geo_opt-1.restart`，8 714 B，SHA-256 `f473d1f0d6d7cfa1952cda00291cd228f05e309ecba0d540a6c5b7636d5e6c4c` |
| 原子数 | 46 |
| CHARGE / MULTIPLICITY | 0 / 1 |
| RUN_TYPE | GEO_OPT |
| STEP_START_VAL | 1 |
| COORD | 与轨迹最后一帧**逐原子一致**（<1e-6 Å） |
| 波函数 | **不含**（输入里 `&PRINT &RESTART OFF`，目录中也没有 `-RESTART.wfn`） |
| 电子密度 | **不含** |
| 可否直接用于重启 | **否**（`usable_for_restart=false`） |

| 轨迹 | `phase19_upa_neutral_c1_geo_opt-pos-1.xyz` |
|---|---|
| 大小 / SHA-256 | 3 039 B / `5c621612bd54e228f46153fa76f6b9c1de51145db5a0ceb60877e343094fd0f8` |
| 帧数 | **1**（`i = 1, E = -255.6394388496`） |
| 含义 | 只保存了第 1 个几何步之后的坐标；第 2 步只有 SCF 能量，没有保存坐标 |

| BFGS Hessian | `phase19_upa_neutral_c1_geo_opt-BFGS.Hessian` |
|---|---|
| 大小 / SHA-256 | **153 456 B** / `863718303bc283bda792482793e16e2458c84de69a9eeb9c40c54770252821ad` |

> **与任务书假设的差异（必须如实记录）：** 任务书称 Phase 19 的 `BFGS.Hessian` 在仓库中为 0 字节。实际文件为 **153 456 B**，非空。即便如此，它也不足以单独恢复优化：restart 缺波函数/密度，且 Phase 19 的 `.out` 中没有第 3 步坐标。Phase 20 因此**不使用**该 restart，改从已验证的最后一帧 XYZ 重新开始，并使用新的 PROJECT 名称（`phase20_...`），以免覆盖 Phase 19 任何文件。

**结论：** Phase 19 的最后可信几何 = 轨迹中唯一一帧（第 1 步后，E = −255.6394388496 Ha）。Phase 20 P4 的起点就是这一帧，未凭 SCF 能量推测未保存坐标。

---

## 6. `.tmp` 中间产物审计

| 项 | 值 |
|---|---|
| 路径 | `.tmp/runs/2026-12-09/phase19/` |
| 文件数 | **48** |
| 总字节 | **189 838 B** |
| 内容 | `collector_unit`、`forbidden_print_keyword`（真实输入错误夹具）、`mm_pipeline`、`ot_test`（未运行的 OT 输入）、`pycache_scripts`、`sander_test`、`scan_pipeline_test`、`unit_fixtures` |
| 处理 | **未移动、未删除**。Phase 19 的测试仍引用其中部分夹具（`forbidden_print_keyword`、`unit_fixtures`），移动会破坏回归测试 |

Phase 20 新增的中间产物统一放在 `.tmp/runs/2026-12-09/phase20/`，与 Phase 19 目录并列，不覆盖。

---

## 7. 测试基线

进入 Phase 20 时（未修改任何测试代码前）：

```
Ran 206 tests in 12.751s
OK (skipped=1)
```

与 Phase 19 报告的 **206 项（205 通过、1 跳过）** 一致。唯一跳过项是既有的 `test_workbook_reexport`。

**真实缺陷（本次修正）：** `07_科研代码/tests/test_phase19_collector.py` 第 15 行的脚本目录被写成乱码 `07_绉戠爺浠ｇ爜`（`07_科研代码` 的 GBK→UTF-8 误解码），导致该测试只有在人工把 `scripts/` 放进 `PYTHONPATH` 时才能导入采集器。Phase 20 改为真实路径 `07_科研代码/scripts`，因此该文件在 `git status` 中显示为 `M`。这属于测试基础设施修复，不改变任何科研结论。

---

## 8. 运行时与资源状态

| 项 | 值 | 证据 |
|---|---|---|
| WSL1 `phase13-ubuntu` | 可用，内核 `4.4.0-22621-Microsoft`，8 逻辑核 | `wsl -d phase13-ubuntu -- uname -a` |
| CP2K | 2026.2，`/opt/micromamba/envs/cp2k/bin/cp2k.psmp`，binary SHA-256 `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4`（与 Phase 18/19 相同） | `--version` + `sha256sum` |
| WSL2 `Ubuntu-24.04` | 可启动（`free` 显示 15.8 GB / 8 核），**无 CP2K**（`/opt/micromamba/envs/cp2k/bin/cp2k.psmp` 不存在） | 只读探测 |
| 物理内存 | 16 571 704 kB ≈ 15.8 GiB；进入时空闲约 8.7 GB | `Win32_OperatingSystem` + `/proc/meminfo` |
| `MemAvailable` | **WSL1 内核不提供该字段**（`grep -c MemAvailable /proc/meminfo` = 0） | 见 §10 |
| swap | `SwapTotal` 36 135 548 kB ≈ 34.5 GiB（WSL1 swap 文件） | `/proc/meminfo` |
| D: 剩余 | ≈ 67 GB | `df -Pm` |
| CP2K 残留进程 | 进入时 0；审计后按计划启动 Phase 20 作业，串行执行 | `pgrep -a cp2k` |

---

## 9. 本阶段发现并记录的 Phase 19 问题

| # | 问题 | 实际证据 | Phase 20 处理 |
|---:|---|---|---|
| 1 | 中断的 `GEO_OPT` 被标成 `OK_ENERGY` | `run_summary_phase19.json` + 真实 `.out` 无完成标记 | P1 修复分类器（`INCOMPLETE`），并加回归测试 |
| 2 | 几何步数用不存在的字符串解析 | CP2K 2026.2 打印 `OPTIMIZATION STEP:` / `OPT| Step number`；`Information: Optimization step` 一次也没出现 | P1 重写解析，并用真实输出验证 |
| 3 | 运行器没有切换工作目录 | 根目录曾出现 `-pos-1.xyz` / `-1.restart` / `-BFGS.Hessian` | P2 新运行器 `cd` 到输入目录并实测 |
| 4 | 峰值 RSS 出现 `0 MB` | `upa_neutral_m5_300_30_wavelet.resources` 写着 `peak_rss_mb=0`（VmHWM 在 WSL1 不可读） | P2 承认 `RSS_UNAVAILABLE`，不再写 0 |
| 5 | 5.6 GB 与 10.1 GB 两个数字并存 | 10.1 GB 来自 `scan_neutral_dev05.resources`（`peak_rss_kb=10351924`）；5.6 GB 没有对应 `.resources` | P2 统一测量口径并给出解释 |
| 6 | 方法敏感性 6 个输入未纳入汇总 | `run_summary_phase19.json` 只有 14 条，`method/` 6 个输入缺失 | P3 建立主登记表（33 个输入全量） |
| 7 | 测试文件脚本路径乱码 | `test_phase19_collector.py:15` | 已修正 |
| 8 | `T1` 十项仍 `PENDING` | `T1_review_form_phase19.csv`，SHA-256 `2dc5ff53…` | P6 只读复核，未代签 |

---

## 10. 资源字段口径（本轮统一）

| 指标 | Phase 19 做法 | Phase 20 做法 |
|---|---|---|
| 峰值 RSS | `ps` 5 s 采样；WAVELET 那次改用不可读的 `VmHWM`，结果写成 0 | `/proc/<pid>/status VmHWM` + `ps` 2 s 采样取最大值；两者都失败时写 `RSS_UNAVAILABLE`，**永不写 0** |
| MemAvailable | 未记录 | 优先 `MemAvailable`；WSL1 无该字段时写 `MemFree+Buffers+Cached` 派生值，并在 `mem_available_source` 标注 |
| SwapFree | 未记录 | 起止各记录一次 |
| CP2K 版本 / binary SHA / input SHA | 部分记录 | 每次运行全部记录 |
| 时间 | 墙钟或 UTC 起止，二者不齐 | 墙钟 + UTC 起止 + exit code 全部记录 |

**因此：** 0 MB 不解释为“零内存”；5.6 GB 与 10.1 GB 不解释为互相矛盾的测量，而是**不同作业/不同测量方法**的结果（详见 P2 报告 §5）。

---

## 11. 边界

- 本审计**不**声称 Phase 19 的报告需要重写。Phase 19 执行报告保持原字节；勘误与重新分类只出现在 Phase 20 文档和新生成的主登记表中。
- 本审计**不**声称 Phase 19 的任何计算无效。它的能量、SCF 步数、BSSE 数值仍可复核；被纠正的是**状态标签**与**汇总覆盖范围**。
- 本审计**不**涉及任何湿实验、吸附自由能、结合能或质子化稳定性结论。
