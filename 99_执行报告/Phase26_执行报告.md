# Phase 26 执行报告

- 阶段：Phase 26（2026-12-11）
- 唯一基线：`d9756c8e2fdb99eef1c9be9b6e179a2d949787a9`（= `origin/main`）
- 上一阶段：Phase 25
- 执行路径：**B**（无目标 HPC / allocation / 远程授权）
- 最终状态：`READY_FOR_USER_HPC`
- 总体门控：`CONDITIONAL_GO`

## 1. 结论摘要

Phase 26 完成了对 Phase 25 的 **15 项跨模块缺陷**（P0 9 / P1 6）的修复，并把 smoke → 250 Ry → 300 Ry
→ cutoff QC、optimizer screen → screen QC → WFN restart → s1–s4 → geometry evidence 两条链改成
**不可绕过、同一证据契约、可动态注册**的工程流水线。

**没有提交任何远程作业；没有产生任何真实 QM 数据。** 本阶段交付的是可部署到目标 HPC 的正式发布包，
不是科学结果。

## 2. 基线核验

| 项目 | 结果 |
|---|---|
| HEAD | `d9756c8` |
| origin/main | `d9756c8` |
| 工作区 | 仅历史未跟踪 Zeo++ 源码树 |
| Phase 14–25 SHA 清单 | missing 0；Phase 19 仅 1 条历史登记 changed |
| Phase 22/23/24/25 bundle | 独立验证全部 PASS |
| Phase 25 测试 | 737（735 通过、2 跳过） |
| 目标 HPC | 无 |
| CP2K 46 原子生产 | 不可用（内存/授权） |

## 3. 修复内容

逐项记录见 `00_项目管理/Phase26_code_defect_audit.json`。要点：

1. **runner 资源记录**：每键一行、严格解析、原子安装；accounting SHA 与 `OMP_NUM_THREADS` 不再互相污染。
2. **preflight fail closed**：作业内生成、绑定 scheduler job；失败写 operational failure 并退出 20，不启动 CP2K。
3. **launcher RSS**：文件采样；scheduler MaxRSS、cgroup、launcher、进程组上界四种口径分离。
4. **PROJECT/basename**：唯一解析器；bundle 三个输入全部 `PROJECT != basename`。
5. **WFN allowlist**：声明、名称、SHA、输入归档；未登记历史 WFN 拒绝；无声明但请求 RESTART 拒绝。
6. **screen QC 契约**：单一 schema、完整 `selected_candidate`、`NO_WINNER` 不强制选择。
7. **promotion**：按证据类型独立验证，重开原始文件，绑定 job/前置/fingerprint，原子写 manifest + sums + log。
8. **250 Ry run QC**：单次运行独立验证；两侧都有效才允许比较。
9. **fingerprint**：bundle 内唯一权威路径；只从 PASS smoke QC 冻结；所有 46 原子 QC 强制。
10. **动态注册**：screen A–D、s1–s4、C16；去重、前置、SHA、append-only 日志。
11. **调度器**：Slurm/PBS 状态显式映射；未知状态 fail closed；quick completion 通过 accounting/history。
12. **路径安全**：含空格的指令路径拒绝；submitter 保持 argv + `shell=False`。

## 4. Phase 26 bundle

| 项目 | 值 |
|---|---|
| 路径 | `00_项目管理/Phase26_HPC_submission_bundle/` |
| 输入 | 3（smoke / force250 reference / force300） |
| 静态文件 | 19（含 `SHA256SUMS.csv`） |
| manifest SHA-256 | `7cc0cb35dc29befa48da85aa904f5e1e0aed99f7115b30fe3521edb6abd20891` |
| 独立验证 | `ok=true` |
| fingerprint | `PENDING_TARGET_BUILD`（bundle 内权威文件） |
| 已声明动态组 | `optimizer_screen`、`optimizer_continuation`、`improper_C16`（0 作业） |
| 远程作业 | 0 |

## 5. 测试与验收

| 检查 | 结果 |
|---|---|
| 全量 unittest | **862 项，860 通过，2 跳过** |
| 新增测试 | 123 项（15 个文件，见集成报告） |
| `check_portability.py` | PASS=11 / WARN=0 / FAIL=0 |
| `validate_workspace_navigation.py` | 507 链接，0 问题；`.tmp` 6 条历史 warning |
| Phase 14–25 清单只读校验 | missing=0；仅 Phase 19 1 条 changed |
| Phase 22/23/24/25/26 bundle | 全部 `ok=true` |
| `bash -n` | 3/3 通过 |
| fake Slurm / fake PBS | 通过（含快速结束、查询失败、队列满、未知状态） |
| manifest / SHA 一致性 | 通过 |
| CP2K 残留进程 | 无（本阶段未启动 CP2K） |

跳过项：Phase 14/15 的 2 项历史环境依赖测试，原因与 Phase 25 相同。

## 6. 交付物

| 交付物 | 路径 |
|---|---|
| 基线审计 | `00_项目管理/Phase26_基线与Phase25缺陷审计.md` |
| 缺陷清单 | `00_项目管理/Phase26_code_defect_audit.json` |
| 集成报告 | `00_项目管理/Phase26_HPC端到端集成报告.md` |
| HPC bundle | `00_项目管理/Phase26_HPC_submission_bundle/` |
| bundle 验证 | `00_项目管理/Phase26_bundle_verification.json` |
| fingerprint 指针 | `00_项目管理/Phase26_target_build_fingerprint.json` |
| 250 Ry QC | `00_项目管理/Phase26_force250_run_QC报告.md` |
| cutoff | `00_项目管理/Phase26_DFT_cutoff受力比较报告.md` |
| 筛选续算 | `00_项目管理/Phase26_Neutral_UPA优化器筛选与续算报告.md` |
| 门控矩阵 | `00_项目管理/Phase26_计算推进与门控矩阵.md` |
| UPA | `03_UPA分子研究/Phase26_UPA_Neutral_DFT优化报告.md` |
| C16 | `03_UPA分子研究/Phase26_UPA_C16_improper_QM参考报告.md` |
| C17 | `03_UPA分子研究/Phase26_UPA_C17方法学状态报告.md` |
| 主登记表 | `04_MOF_MCOF/Phase26_QM_master_run_summary.csv/json` |
| 新文件 SHA | `00_项目管理/Phase26_新增文件SHA256.csv` |
| 本报告 | `99_执行报告/Phase26_执行报告.md` |

同步更新：根 `README.md`、`AGENTS.md`、`00_项目管理/研究资料导航_2026-10-27.md`。

## 7. 中间产物与归档

- 调试脚本、测试输出、历史校验输出：`.tmp/runs/2026-12-11/phase26/`。
- 两次失败的 bundle 静态重建与一个被替换的 PENDING fingerprint：`.tmp/清理归档_2026-12-11/00_项目管理/`；逐项目录、字节数与恢复方法见 `00_项目管理/Phase26_bundle_rebuild账本_2026-12-11.csv`。
- `07_科研代码/scripts/__pycache__`（本次 py_compile 产生的 Phase 26 字节码）：移入 `.tmp/runs/2026-12-11/phase26/__pycache__`。
- 未覆盖、未删除任何 Phase 14–25 历史文件；未重写历史 SHA 清单。

## 8. 未完成（科学）

- 目标 HPC smoke、250 Ry、300 Ry 实际运行；
- FROZEN target build fingerprint；
- 四个优化器筛选、screen QC、46 原子 WFN 读取验证、s1–s4、收敛几何；
- C16 七点 QM 能量；C17 集体坐标与 QM 参考；
- T1 人工签字、E_int、BSSE、生产 MD/PMF/GCMC；
- 湿实验。

## 9. 下一步（用户）

1. 提供目标 HPC 登录、调度器、account/partition、allocation、CP2K binary 与 data 目录；
2. 明确授权远程计算；
3. 按 `Phase26_HPC_submission_bundle/README.md` 的顺序执行；
4. 每一步 QC 通过后再晋级，不得批量跨级提交。

**Phase 26 的工程发布完成，但科学计算尚未开始。**
