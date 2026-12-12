# Phase 27 执行报告

- 阶段：Phase 27（2026-12-12）
- 唯一基线：`782d4b7880f46bc2e6237e75037957d788758a08`（短 SHA `782d4b7`）
- 上一阶段：Phase 26（发布提交即本阶段基线）
- 执行路径：**B（目标 HPC 不可用）**
- 最终状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 总体门控：`CONDITIONAL_GO`
- 远程作业：**0**；真实 QM 数据：**0 条**

## 1. 结论速览（对应任务书第十三节）

| # | 项目 | 结果 |
|---|---|---|
| 1 | Phase 27 唯一基线 | `782d4b7880f46bc2e6237e75037957d788758a08`，与 `origin/main` 一致，工作区干净（仅历史未跟踪 Zeo++ 源码树） |
| 2 | 执行路径 | **B** |
| 3 | HPC 是否真实可用 | **否**：无调度器客户端、无 allocation/partition、SSH 别名不可解析、无 CP2K 可执行文件、可用内存 7.2 GB < 约 11.9 GB、无远程授权 |
| 4 | 是否得到真实 smoke | **否**（`NOT_RUN`） |
| 5 | 是否冻结 fingerprint | **否**，仍 `PENDING_TARGET_BUILD` |
| 6 | 250 Ry 状态 | `NOT_RUN`（manifest 仍 `WAIT_SMOKE_QC`） |
| 7 | 300 Ry 状态 | `NOT_RUN`（manifest 仍 `WAIT_FORCE_QC`，前置未满足） |
| 8 | cutoff QC 状态 | `NOT_RUN` |
| 9 | Phase 28 是否获得准入 | **否**；未产生 `PHASE28_UPA_OPTIMIZER_SCREEN_READY` |
| 10 | 全量测试 | 见 §6（本阶段未修改计算代码） |
| 11 | 新增/更新文件 | 见 §7 |
| 12 | `.tmp` 清理 | 见 §8 |
| 13 | 未完成科研任务 | 见 §9 |
| 14 | 下一阶段建议 | 见 §10 |

**一句话结论：** Phase 27 完成了目标环境审计、bundle 部署演练与门控不可绕过性验证，但因外部前置条件（目标 HPC、allocation、远程授权）缺失，按任务书停在 `BLOCKED_EXTERNAL_PREREQUISITE`，没有制造任何虚假科研进展。

## 2. 基线核验

| 项目 | 结果 |
|---|---|
| HEAD | `782d4b7880f46bc2e6237e75037957d788758a08` |
| `origin/main` | 同 HEAD；远程未前进，无需审计新提交 |
| 工作区 | 仅 `02_GitHub工具/third_party/zeopp-lsmo/source/` 为历史未跟踪目录 |
| Phase 14–26 SHA 清单 | 14 份、1794 行，missing=0；唯一 changed 为 Phase 19 已登记项 |
| Phase 26 bundle | 独立验证 `ok=true`，19 静态文件，manifest SHA `7cc0cb35…20891` |
| 判据文件 | SHA `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`，与 Phase 22 冻结值一致 |
| Phase 25 测试基线 → Phase 26 | 737 → 862（860 通过、2 跳过） |
| 本阶段代码改动 | **无**（仅文档、审计记录与登记表） |

基线关系已在 `AGENTS.md` 中修正为三个明确概念：Phase 26 执行基线 `d9756c8`、Phase 26 发布提交 `782d4b7`、Phase 27 实际基线 = 执行时核验的 HEAD。

详细核验见 `00_项目管理/Phase27_基线与Phase26交付审计.md`。

## 3. 目标 HPC 与授权审计（P0）

| 检查项 | 结果 |
|---|---|
| Slurm/PBS 客户端 | `sbatch`、`squeue`、`scancel`、`sinfo`、`sacct`、`qsub`、`qstat` 全部缺失 |
| `PHASE26_*` / `SLURM*` / `PBS*` 环境变量 | 全部未设置 |
| SSH 目标 | 仅 `Hiyomi-Kuro-Ubuntu2404`（本机虚拟机名），`Could not resolve hostname` |
| SSH 密钥/agent | 无 `id_rsa`/`id_ed25519`；`ssh-agent` 为 Stopped/Disabled |
| CP2K binary | Windows 无；WSL1 `/opt` 仅有 `cp2k-libs` 等目录，无 `cp2k` |
| Python | 默认 3.8.10；`py -3.12` = 3.12.10（项目验证版本） |
| 本机资源 | Windows 11 22631，8 逻辑核，15.8 GB RAM，可用 7.2 GB |
| 46 原子 300 Ry 需求 | ≈11.9 GB（Phase 22/24 历史峰值 + 安全余量） |
| allocation / account / partition | 无 |
| 远程计算授权 | 无 |

未读取或记录任何密码、私钥、token；只读取 SSH 配置的非秘密字段用于判断是否存在登录节点。

详细环境表见 `00_项目管理/Phase27_目标HPC部署与真实DFT验证报告.md`。

## 4. 工程核验与部署演练（路径 B 允许范围）

### 4.1 bundle 独立验证

`phase26_verify_bundle.py --bundle .` → `ok=true`、`problems=[]`、19 文件、3 作业、6/6 生成脚本 SHA 一致、判据 SHA 匹配 Phase 22。
本阶段生成新记录 `00_项目管理/Phase27_bundle_verification.json`（实时调用，非快照复制）。

### 4.2 无提交 dry-run

smoke 组 dry-run 输出 `sbatch --parsable <abs script>`，argv-only、绝对路径、路径无空格、PROJECT 与 basename 不同、资源 8 threads / 4G / 1 h；**未调用调度器**。

### 4.3 门控不可绕过演练

| 演练 | 结果 |
|---|---|
| 无证据晋级 `force250_reference` | 拒绝（`evidence missing`），manifest 不变 |
| 手写 `PASS` + `TARGET_CLUSTER` | 拒绝（`WRONG_SCHEMA:None; PATHS_MISSING`） |
| 伪造 QC 冻结 fingerprint | 拒绝（`smoke QC field missing: input`），仍 `PENDING_TARGET_BUILD` |
| 未列文件 / 篡改输入 | 拒绝（`UNLISTED_FILE` / `SHA_MISMATCH`） |

### 4.4 代码实现抽查

`phase26_hpc_gate.py` 的 scope 只在无问题时为 `TARGET_CLUSTER`；`run_phase26_one.sh` preflight 失败 `exit 20` 且不启动 CP2K；`phase26_force_run_qc.py` 强制 46 原子、accounting 与 FROZEN fingerprint；`phase26_force_compare.py` 固定 Phase 22 判据 SHA；`phase26_promote.py` 按 kind 调用独立验证器。未发现阻断性缺陷。

### 4.5 审计发现（非阻断）

- **F27-01**：dry-run 会在发布目录生成 `jobs/`、`runs/`；验证器将其视为运行前缀属设计行为。分发必须从 Git 重新导出，不应打包演练后的目录。本阶段产物已移入 `.tmp`。
- **F27-02**：证据 JSON 读取不接受 UTF-8 BOM，Windows 编辑器生成的 BOM 文件会以回溯失败（仍不会通过）。因 bundle 受 SHA 冻结，未打补丁，记录为已知限制。
- **F27-03/F27-04**：`AGENTS.md` 与导航的过时状态已修正，未改动 Phase 26 历史报告。

## 5. 科学状态

| 作业 | manifest 状态 | 真实运行 | scheduler job ID | 科学结果 |
|---|---|---|---|---|
| `smoke_water_dimer` | `READY` | 否 | 无 | `NOT_RUN` |
| `force250_reference` | `WAIT_SMOKE_QC` | 否 | 无 | `NOT_RUN` |
| `force300` | `WAIT_FORCE_QC` | 否 | 无 | `NOT_RUN` |

主登记表 `04_MOF_MCOF/Phase27_QM_master_run_summary.csv/json` 3 行，`n_executed=0`、`n_with_qm_energy=0`，输入 SHA 从 bundle 重新计算。

门控：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。

## 6. 测试与验收

| 检查 | 结果 |
|---|---|
| 全量 unittest | **862 项：860 通过、2 跳过**（`Ran 862 tests in 116.179s`，`OK (skipped=2)`） |
| `test_phase26_*` | **125 项全部通过**（34.4 s） |
| `check_portability.py` | `PASS=11 WARN=0 FAIL=0`（含 341 个受维护代码/活动文档的绝对路径检查） |
| `validate_workspace_navigation.py` | 532 条链接、0 问题；`.tmp` 6 条历史 warning（允许） |
| Phase 14–26 清单只读校验 | missing=0；Phase 19 仅 1 条已登记 changed |
| bundle 验证 | `ok=true` |
| `bash -n` | 未改动 shell 脚本，沿用 Phase 26 结果 |
| CP2K 残留进程 | 无（本阶段未启动 CP2K） |

### 6.1 结论

全量测试与 Phase 26 基线一致（862 / 860 / 2），本阶段未修改 `src/`、`scripts/`、`tests/` 或 bundle 内任何代码。
跳过的 2 项与 Phase 25/26 相同（Phase 14/15 的历史环境依赖测试）。

## 7. 交付物

| 交付物 | 路径 |
|---|---|
| 本报告 | `99_执行报告/Phase27_执行报告.md` |
| 基线与 Phase 26 交付审计 | `00_项目管理/Phase27_基线与Phase26交付审计.md` |
| 目标 HPC 部署与真实 DFT 验证报告 | `00_项目管理/Phase27_目标HPC部署与真实DFT验证报告.md` |
| HPC 用户输入清单 | `00_项目管理/Phase27_HPC用户输入清单.md` |
| bundle 独立验证记录（Phase 27） | `00_项目管理/Phase27_bundle_verification.json` |
| 主登记表 CSV | `04_MOF_MCOF/Phase27_QM_master_run_summary.csv` |
| 主登记表 JSON | `04_MOF_MCOF/Phase27_QM_master_run_summary.json` |
| 新增文件 SHA-256 | `00_项目管理/Phase27_新增文件SHA256.csv` |

同步更新（未重写历史报告）：

- `AGENTS.md`：修正“截至 Phase 25”“当前 Phase 16 基线”“最新报告 Phase 21”“`d9756c8`=`origin/main`”等过时描述；新增 Phase 27 当前状态与禁止项；Phase 26 改为历史阶段。
- `README.md`：顶部状态改为 Phase 27 路径 B；新增 Phase 27 段落与阅读入口。
- `00_项目管理/研究资料导航_2026-10-27.md`：页首状态、一次读三份、HPC 行、新增第 19 节。

## 8. 中间产物与 `.tmp` 清理

| 内容 | 去向 |
|---|---|
| dry-run 生成的 `jobs/`、`runs/`、`scripts/__pycache__/` | `.tmp/runs/2026-12-12/phase27/bundle_dryrun_artifacts/` |
| bundle 副本演练（含门控演练、伪造证据） | `.tmp/runs/2026-12-12/phase27/rehearsal_bundle/` |
| 验证/构建脚本与全量测试日志 | `.tmp/runs/2026-12-12/phase27/` |
| 运行产生的 `__pycache__`（`07_科研代码/scripts`、`tests`、bundle 内 `scripts`） | `.tmp/runs/2026-12-12/phase27/pycache*/` |
| 历史清单校验 JSON | `.tmp/runs/2026-12-12/phase27/manifest_verify.json` |

发布目录已恢复为 Git 干净状态；未删除任何文件，未覆盖已有 `.tmp` 档案，未清理 Phase 14–26 证据。

## 9. 未完成（科学）

- 目标 HPC 的 job-bound preflight 与 6 原子 smoke；
- FROZEN `target_build_fingerprint`；
- 46 原子 250 Ry reference 与独立 run QC；
- 46 原子 300 Ry candidate 与独立 run QC；
- 250/300 Ry 逐原子受力比较与 `cutoff_force_qc`；
- 四优化器筛选、screen QC、46 原子 WFN 读取验证、s1–s4、收敛几何；
- C16 七点 QM 能量、C17 集体坐标与 QM 参考；
- T1 人工签字、E_int/BSSE、生产 MD/PMF/GCMC；
- 湿实验。

## 10. 下一阶段建议

1. 用户按 `Phase27_HPC用户输入清单.md` 提供登录别名、调度器、account/partition、allocation、CPU/内存/walltime、CP2K binary 与 data 目录，并按作业级别授权；
2. 授权后先重跑 `phase26_verify_bundle.py`，再按 `Phase27_目标HPC部署与真实DFT验证报告.md` §8 的强制顺序执行；
3. 只有 smoke QC（`TARGET_CLUSTER`）→ fingerprint `FROZEN` → 250 QC → 300 QC → cutoff QC 全部通过，才登记 Phase 28 四优化器筛选；
4. 若 300 Ry 有效 `FAIL`，再按 350 → 400 Ry 逐级评估；400 Ry 仍失败则停止并提交方法学重新评估；
5. 建议在 Phase 28 重建 bundle 时顺带修复 F27-02（`utf-8-sig`）并加回归测试，同时把“发布目录不得含演练产物”写入分发检查。
