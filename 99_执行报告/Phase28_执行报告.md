# Phase 28 执行报告

- 阶段：Phase 28（2026-12-12）
- 唯一基线：`4148272ea2cfb1c6da30024dc271896d9dd94c74`（短 SHA `4148272`，Phase 27 发布提交）
- 上一阶段：Phase 27（执行基线 `782d4b7`，发布提交 `4148272`）
- 执行路径：**B（目标 HPC 不可用）**
- 最终状态：`BLOCKED_EXTERNAL_PREREQUISITE`
- 总体门控：`CONDITIONAL_GO`
- 远程作业：**0**；真实 QM 数据：**0 条**；fingerprint：**PENDING_TARGET_BUILD**

## 1. 任务书 15 问

| # | 问题 | 回答 |
|---:|---|---|
| 1 | Phase 28 实际基线 | HEAD = `origin/main` = `4148272ea2cfb1c6da30024dc271896d9dd94c74`；工作区开始时仅有历史未跟踪 Zeo++ 源码树 |
| 2 | 是否真实接入 HPC | **否**。无调度器客户端、无 SSH 可解析节点、无 allocation/partition、无 CP2K binary/data、无授权 |
| 3 | 是否得到用户授权 | **否**。本阶段未收到任何作业级授权 |
| 4 | 是否提交真实作业 | **否**，0 个 |
| 5 | smoke 是否 PASS | **否**，`NOT_RUN` |
| 6 | fingerprint 是否 FROZEN | **否**，`PENDING_TARGET_BUILD` |
| 7 | 250 Ry 是否完成 | **否**，`NOT_RUN`，manifest 仍 `WAIT_SMOKE_QC` |
| 8 | 300 Ry 是否完成 | **否**，`NOT_RUN`，manifest 仍 `WAIT_FORCE_QC` |
| 9 | cutoff QC | **`NOT_RUN`**（不是 PASS / FAIL / INVALID） |
| 10 | 是否获得 optimizer screen 准入 | **否**，未产生 `PHASE28_UPA_OPTIMIZER_SCREEN_READY` |
| 11 | 四优化器是否真实运行 | **否**，未生成、未注册、未运行 |
| 12 | screen QC 是否通过 | **否**，`NOT_RUN` |
| 13 | 是否选出候选 | **否**，无 `selected_candidate` |
| 14 | 下一阶段允许执行什么 | 仅允许在用户补齐 HPC 条件并按作业级授权后，从真实 smoke 重新开始；Phase 29 的 s1–s4 仍被阻断 |
| 15 | 哪些科研任务仍被阻断 | 见 §6 |

**一句话结论：** Phase 28 完成了 F27-01/F27-02 修复、独立 Phase 28 bundle 重建、严格发布态验证与全量回归；真实 HPC 与 DFT 验证因外部前置条件缺失停在 `BLOCKED_EXTERNAL_PREREQUISITE`，没有制造任何虚假科研数据。

## 2. 基线核验

| 项目 | 结果 |
|---|---|
| HEAD | `4148272ea2cfb1c6da30024dc271896d9dd94c74` |
| `origin/main` | 同 HEAD |
| 工作区（开始） | 仅 `02_GitHub工具/third_party/zeopp-lsmo/source/` 未跟踪 |
| Phase 14–27 清单 | Phase 14–27 共 1801 行，加 Phase 28 两份台账 64 行，合计 1865 行，missing=0；changed：Phase 19 已登记 1 条 + 本阶段 F28-02 受控修改 15 条 |
| Phase 26 bundle | 未修改，独立验证仍 `ok=true`，manifest SHA `7cc0cb35…20891` |
| 本阶段 Git 提交 | 无（未 commit / push / reset） |

详细核验见 `00_项目管理/Phase28_基线与Phase27审计.md`。

## 3. P0 工程修复

| 缺陷 | 修复 | 测试 | 状态 |
|---|---|---|---|
| F28-01 dry-run 污染发布目录 | 内存渲染；`--emit-plan` 只能写 bundle 外；`jobs/`/`runs/` 仅 `--submit` 创建 | `test_phase28_dry_run.py` 9 项 | 已修复 |
| F28-02 BOM 导致回溯 | 新增 `phase28_evidence.py`；15 个读取点改造；SHA 按原始字节 | `test_phase28_bom_json.py` 14 项 | 已修复 |
| F28-03 验证器产生 `__pycache__` | `sys.dont_write_bytecode`、`PYTHONDONTWRITEBYTECODE=1`、空目录也检查 | bundle 测试 2 项 | 已修复 |
| F28-04 screen 未强制 accounting | 账本未验证即 `INVALID` | screen 契约测试 | 已修复 |
| F28-05 bundle 清单不一致 | 统一继承模块名与 fingerprint 排除规则 | bundle 测试 | 已修复 |

逐项原代码、触发条件、修改文件、SHA 与测试见 `00_项目管理/Phase28_code_defect_audit.json`。

## 4. Phase 28 bundle

| 项目 | 结果 |
|---|---|
| 路径 | `00_项目管理/Phase28_HPC_submission_bundle/` |
| 静态文件 | 20（含 `SHA256SUMS.csv`） |
| 作业 | 3：`smoke_water_dimer`、`force250_reference`、`force300` |
| 独立验证 | `ok=true`、`problems=[]`、`runtime_artifacts_tolerated=[]` |
| manifest SHA | `c2a3385cd4ef3b1aff3337e1491394198fe73de96f77d0091a6c923844606ab6` |
| 判据指针 | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`，与 Phase 22 一致 |
| 输入 | 与 Phase 26 冻结输入逐字节相同（三个 SHA 一致） |
| 生成脚本 | 6 个（3 作业 × Slurm/PBS），各渲染两次逐字节一致 |
| 严格发布态 | 默认拒绝 `runs/`、`jobs/`、`qc/`、`__pycache__/`；`--allow-runtime` 仅供运行后取证 |
| dry-run | 发布目录零变化；未调用调度器；可选 `--emit-plan` 输出到 `.tmp` |

## 5. 科学状态

| 作业 | manifest | 真实运行 | scheduler job ID | 科研结果 |
|---|---|---|---|---|
| `smoke_water_dimer` | `READY` | 否 | 无 | `NOT_RUN` |
| `force250_reference` | `WAIT_SMOKE_QC` | 否 | 无 | `NOT_RUN` |
| `force300` | `WAIT_FORCE_QC` | 否 | 无 | `NOT_RUN` |

主登记表 `04_MOF_MCOF/Phase28_QM_master_run_summary.csv/json`：3 行，`n_executed=0`、`n_with_qm_energy=0`、`n_with_geometry_evidence=0`。
所有真实运行字段为 `NOT_RUN`，`target_build_fingerprint_status=PENDING_TARGET_BUILD`。

门控：A=`BLOCKED`、B/C/D=`PARTIAL`、E1=`PASS`、E2=`NOT_VERIFIED`、F=`BLOCKED`、G/H=`NO_GO`；总体 `CONDITIONAL_GO`。

## 6. 仍被阻断的科研任务

- 目标集群 job-bound preflight 与 6 原子 smoke；
- FROZEN `target_build_fingerprint`；
- 46 原子 250 Ry reference 与独立 run QC；
- 46 原子 300 Ry candidate 与独立 run QC；
- 250/300（必要时 350/400）Ry 逐原子受力比较与 cutoff QC；
- `PHASE28_UPA_OPTIMIZER_SCREEN_READY`；
- 四优化器真实筛选、screen QC、候选选择；
- 46 原子 WFN 读取验证、s1–s4 生产续算、收敛 UPA 几何；
- C16/C17 QM 参考、T1 人工签字、E_int/BSSE、生产 MD/PMF/GCMC；
- 湿实验。

## 7. 测试与验收

| 检查 | 结果 |
|---|---|
| 全量 unittest | **915 项：913 通过、2 跳过**（最终 `Ran 915 tests in 86.187s`，`OK (skipped=2)`，退出码 0） |
| Phase 28 新测试 | 53 项全部通过 |
| `test_phase26_*` | 125 项全部通过（本轮在改动后重跑） |
| `check_portability.py` | 见 §9 |
| `validate_workspace_navigation.py` | 见 §9 |
| Phase 14–27 清单只读校验 | missing=0；Phase 19 已登记 1 条 changed；Phase 26 本阶段受控修改 15 条 |
| Phase 28 bundle 独立验证 | `ok=true` |
| `bash -n` | 3 个 Phase 28 shell 脚本通过（`phase28_run_one.sh`、`phase28_setup_env.sh`、`phase28_preflight.sh`） |
| 本地 CP2K 进程 | 无（本阶段未启动任何 CP2K） |

Phase 27 测试基线为 862 项；本阶段新增 53 项，无删除、无跳过新增。

## 8. 交付物

| 交付物 | 路径 |
|---|---|
| 本报告 | `99_执行报告/Phase28_执行报告.md` |
| 基线与 Phase 27 审计 | `00_项目管理/Phase28_基线与Phase27审计.md` |
| HPC 接入与 DFT 验证报告 | `00_项目管理/Phase28_HPC接入与DFT验证报告.md` |
| 计算推进与门控矩阵 | `00_项目管理/Phase28_计算推进与门控矩阵.md` |
| 代码缺陷审计 | `00_项目管理/Phase28_code_defect_audit.json` |
| bundle 独立验证记录 | `00_项目管理/Phase28_bundle_verification.json` |
| fingerprint 指针 | `00_项目管理/Phase28_target_build_fingerprint.json` |
| Phase 28 bundle | `00_项目管理/Phase28_HPC_submission_bundle/` |
| HPC 用户输入清单 | `00_项目管理/Phase28_HPC用户输入清单.md` |
| 新增文件 SHA-256 | `00_项目管理/Phase28_新增文件SHA256.csv` |
| 修改文件旧/新 SHA-256 | `00_项目管理/Phase28_修改文件SHA256.csv` |
| UPA 研究 | `03_UPA分子研究/Phase28_UPA_Neutral_DFT优化报告.md` |
| 主登记表 CSV | `04_MOF_MCOF/Phase28_QM_master_run_summary.csv` |
| 主登记表 JSON | `04_MOF_MCOF/Phase28_QM_master_run_summary.json` |

同步更新（未重写历史报告）：

- `README.md`：当前状态改为 Phase 28 路径 B，新增 Phase 28 入口；
- `AGENTS.md`：新增 Phase 28 当前状态/禁止项，把 Phase 27 标为历史阶段，修正基线表述；
- `00_项目管理/研究资料导航_2026-10-27.md`：页首状态、HPC 行与 Phase 28 分节。

## 9. 可移植性与导航

| 检查 | 结果 |
|---|---|
| `python 07_科研代码/scripts/check_portability.py` | `PASS=11 WARN=0 FAIL=0`；扫描 353 个受维护代码/活动文档，未发现盘符绝对路径 |
| `python 07_科研代码/scripts/validate_workspace_navigation.py` | 553 条链接、0 issue；`.tmp` 6 条历史 warning（允许） |
| 新增绝对路径 | 无（`Phase28_*.md` 中的 `<deploy_root>` 等均为占位符，不是本机路径） |
| `bash -n` | 3 个仓库脚本 + 3 个 bundle 脚本全部通过 |

Phase 28 文档与 bundle 均通过上述两项检查；未改动历史报告中的旧盘符路径记录。

## 10. 中间产物与 `.tmp`

| 内容 | 去向 |
|---|---|
| dry-run 演练脚本 | `.tmp/runs/2026-12-12/phase28/dry_run/` |
| BOM/构建/环境探测脚本 | `.tmp/runs/2026-12-12/phase28/` |
| 全量测试日志 | `.tmp/runs/2026-12-12/phase28/full_tests.log` |
| 历史清单校验与 bundle 重命名归档 | `.tmp/清理归档_2026-12-12/` |
| 运行产生的 `__pycache__` | 归档到 `.tmp/runs/2026-12-12/phase28/pycache/`（含 Phase 26 bundle 内由验证器运行产生的缓存、`src/`、`tests/`；均非静态文件、不在任何 SHA 清单内） |

未删除任何正式证据，未覆盖已有 `.tmp` 档案。

## 11. 下一阶段建议

1. 用户按 `Phase28_HPC用户输入清单.md` 提供登录、调度器、account/partition、资源上限、CP2K 与 data、Python 版本与逐项授权；
2. 授权后先部署 bundle 并运行 `phase28_verify_bundle.py`；
3. 依次执行 smoke → fingerprint → 250 → 300 → cutoff → screen；每级独立 QC；
4. 只有在真实 screen QC 完成后，Phase 29 才允许进入 46 原子 WFN 验证与 s1–s4 生产续算；
5. 若 300 Ry FAIL，按 350 → 400 Ry 逐级评估；400 Ry 仍 FAIL 则停止并做 DFT 方法学重新评估。
