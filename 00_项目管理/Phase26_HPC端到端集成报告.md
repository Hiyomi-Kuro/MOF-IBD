# Phase 26 HPC 端到端集成报告

- 阶段：Phase 26（2026-12-11）
- 基线：`d9756c8e2fdb99eef1c9be9b6e179a2d949787a9`
- 状态：`READY_FOR_USER_HPC`
- 远程作业：**0 个**；allocation：**无**；路径：**B**

## 1. 目标

Phase 25 已建立独立 bundle，但静态审计发现三个作业无法真正串成一条不可绕过的流水线：runner 资源字段
损坏、PROJECT 与 basename 混用、WFN 输入被旧产物规则拒绝、screen QC 与 WFN QC 的数据结构不兼容、
promotion 只信任 `PASS` 字符串、缺少 250 Ry 单次运行 QC、fingerprint 可省略、没有动态作业注册。

Phase 26 不把“新增 Python 文件数量”或“测试数量”当作交付指标。交付指标是：

1. bundle 自包含并可在任意符合要求的目录独立验证；
2. smoke → 250 → 300 → cutoff QC 的晋级链不需要手工改 JSON；
3. screen QC、WFN QC、s1–s4 构建器使用同一证据 schema；
4. `PROJECT != input basename` 时所有产物仍能定位；
5. 合法输入 WFN 可进入 s1，未登记 WFN 被拒绝；
6. 动态 manifest 支持四种优化器与后续阶段；
7. 任何证据篡改、缺失或跨 job 混用都无法获得 PASS；
8. 无 HPC 时明确保持 `READY_FOR_USER_HPC`。

## 2. 模块结构

| 层 | 模块 | 职责 |
|---|---|---|
| 命名 | `phase26_project_artifacts.py` | 从真实输入解析唯一 PROJECT；runner 文件按 basename、CP2K 文件按 PROJECT |
| 资源 | `phase26_resources.py` | 严格 `key=value`；SHA/数字/accounting 校验；原子写 |
| 预检 | `phase26_build_preflight.py` | 作业内生成、绑定 scheduler job、缺失即 FAIL |
| 指纹 | `phase26_fingerprint.py` | 只从 PASS smoke QC 冻结；hostname 不参与 |
| 筛选 | `phase26_upa_screen_analyze.py` | 独立分析四个候选；冻结 `phase24-screen-rule-v1` |
| 契约 | `phase26_screen_qc.py` | 唯一 `phase26_screen_qc` schema；`load_validated()` |
| WFN | `phase26_wfn_restart_qc.py` | 46 原子、输入/输出 WFN 分离、强制 fingerprint |
| 续算 | `phase26_build_upa_inputs.py` | s1–s4；allowlist；上一阶段收敛即停止 |
| 力 | `phase26_force_run_qc.py` / `phase26_force_compare.py` | 单次运行 QC + 冻结判据比较 |
| 晋级 | `phase26_promote.py` | 按证据类型调用独立验证器；原子 manifest + log |
| 注册 | `phase26_register_jobs.py` / `phase26_job_manifest.py` | 动态作业；去重；前置证据 |
| 调度 | `phase26_scheduler.py` / `phase26_hpc_submit.py` | argv-only；状态分类；quick completion |
| 几何 | `phase26_upa_geometry.py` | 轨迹最后一帧 → 独立单帧证据 |
| C16 | `phase26_build_c16_inputs.py` | 收敛几何 + cutoff QC 后才生成七点 |
| bundle | `phase26_hpc_bundle.py` / `phase26_verify_bundle.py` | 构建与独立验证 |

### 2.1 命名规则（D26-04）

```text
run_dir/<input basename>.inp        runner
run_dir/<input basename>.out        runner
run_dir/<input basename>.resources  runner
run_dir/<input basename>.exit_code  runner
run_dir/<PROJECT>-pos-1.xyz         CP2K
run_dir/<PROJECT>-1.restart         CP2K
run_dir/<PROJECT>-RESTART.wfn       CP2K output
run_dir/<PROJECT>-RESTART.input.wfn runner archive of the declared input WFN
run_dir/<PROJECT>-final.xyz         independent single final frame
```

解析器拒绝：PROJECT 缺失、重复、非法名称；同一 run 目录多个 `.inp`；manifest 与真实 PROJECT 不一致。
bundle 中三个输入全部故意使用 `PROJECT != basename`。

### 2.2 输入 WFN allowlist（D26-05）

- 只有 manifest 行声明了 `input_wfn` 且 SHA 匹配时 runner 才放行；
- 必须命名为 `<PROJECT>-RESTART.wfn`；
- CP2K 启动前复制为 `<PROJECT>-RESTART.input.wfn` 并记录 SHA；
- 输入请求 `SCF_GUESS RESTART` 但没有声明 WFN → 退出 13；
- 未登记的历史 WFN/restart/trajectory 仍按旧产物拒绝。

### 2.3 证据契约（D26-06）

`phase26_screen_qc` 的 `selected_candidate` 是完整对象，至少包含 job、label、status、optimizer、
trust radius、n_atoms、input/output/resources/trajectory/final_xyz/restart/wfn 与各自 SHA。
候选状态只有 `VALID` / `INVALID`。没有赢家时 `selection_status=NO_WINNER`，`selected_candidate=null`。

### 2.4 晋级（D26-07）

| 目标 | 证据类型 | 独立验证器 |
|---|---|---|
| `force250_reference` | `smoke_qc` | `phase26_hpc_gate.validate` |
| `force300` | `force_run_qc` | `phase26_force_run_qc.validate` |
| `optimizer_screen`（组） | `cutoff_force_qc` | `phase26_force_compare.validate_qc` |
| `production_s1` | `screen_qc` | `phase26_screen_qc.validate` |
| `production_s2..s4` | 上一阶段 `geometry_evidence`（未收敛） | `phase26_upa_geometry.validate` |
| `improper_C16`（组） | `geometry_evidence`（已收敛） | `phase26_upa_geometry.validate` |

晋级前要求前置作业已经 `READY` 或 `COMPLETED`；失败不写 manifest。成功后同一事务写入
`job_manifest.csv`、`SHA256SUMS.csv` 与 `promotion_log.jsonl`，日志含 previous_status、证据 kind/SHA、
验证器名称与版本、UTC。

## 3. Bundle

| 项目 | 值 |
|---|---|
| 路径 | `00_项目管理/Phase26_HPC_submission_bundle/` |
| 输入 | 3 个（smoke、force250 reference、force300） |
| 静态文件 | 19 个（含 `SHA256SUMS.csv`） |
| manifest SHA-256 | `7cc0cb35dc29befa48da85aa904f5e1e0aed99f7115b30fe3521edb6abd20891` |
| 独立验证 | `ok=true`（`Phase26_bundle_verification.json`） |
| fingerprint | bundle 内 `target_build_fingerprint.json`，当前 `PENDING_TARGET_BUILD` |
| 顶层指针 | `Phase26_target_build_fingerprint.json` 只指向 bundle 内权威文件，不参与验证 |

bundle 自带：runner、setup、preflight、单帧提取、命名解析、资源解析、manifest 工具、调度器渲染器、
提交器、独立验证器。复制到任意无仓库的目录后可直接运行验证器。

## 4. 集成测试

Phase 25 基线 737 项（735 通过、2 跳过）→ **Phase 26 共 862 项（860 通过、2 跳过）**，新增 125 项。
跳过项为 Phase 14/15 既有测试，原因与 Phase 25 相同（历史环境依赖）。

| 测试文件 | 覆盖 |
|---|---|
| `test_phase26_runner_resources.py` | 字段拼接、重复键、SHA、数字、accounting、原子写 |
| `test_phase26_runner_preflight.py` | fail closed、job bound、缺失字段、无 `|| true` |
| `test_phase26_project_artifacts.py` | PROJECT=basename、不同、下划线、重复、缺失、manifest 不一致、stale |
| `test_phase26_wfn_input_allowlist.py` | 声明/缺失/错误 SHA/错误名称、未登记 WFN、`bash -n` |
| `test_phase26_screen_qc_contract.py` | schema、对象完整性、NO_WINNER、篡改检测 |
| `test_phase26_screen_to_wfn_pipeline.py` | analysis → validate → QC → selected → WFN → s1 |
| `test_phase26_force250_run_qc.py` | 有效 250、无输出、错误 job、无 accounting、错误 fingerprint |
| `test_phase26_force300_comparison.py` | 有效 250/300、250/250 无效、篡改指标、篡改 CSV、异 build |
| `test_phase26_promotion.py` | 正确链、手写 PASS、错误 kind/job/fingerprint、原始文件篡改、幂等 |
| `test_phase26_fingerprint.py` | 只从 smoke 冻结、非 PASS、篡改、模板、hostname、binary/data |
| `test_phase26_dynamic_registry.py` | 注册、重复 PROJECT/run_dir、未知前置、错误 kind、原子性 |
| `test_phase26_hpc_bundle.py` | 真 bundle、无仓库运行、缺失验证器、篡改、未列文件、路径穿越 |
| `test_phase26_hpc_submit.py` | Slurm/PBS 状态、quick completion、查询失败、队列满、并发 |
| `test_phase26_upa_geometry.py` | 收敛/未收敛、非最后一帧、restart、频率未验证 |
| `test_phase26_end_to_end.py` | screen→QC→WFN→s1、250/300→cutoff QC |

所有合成数据均以 `SYNTHETIC_TEST_ONLY` 标记，不进入主登记表。

## 5. 验证结果

| 检查 | 结果 |
|---|---|
| 全量 unittest | 862 项，860 通过，2 跳过 |
| `check_portability.py` | PASS=11 WARN=0 FAIL=0 |
| `validate_workspace_navigation.py` | 507 链接，0 问题（`.tmp` 6 条历史 warning） |
| Phase 14–25 SHA 清单 | missing=0；仅 Phase 19 已知 1 条 changed |
| Phase 22/23/24/25/26 bundle | 全部 `ok=true` |
| Slurm fake scheduler | PASS |
| PBS fake scheduler / 状态分类 | PASS |
| shell `bash -n` | 3/3 PASS（Windows 下复制到 ASCII 临时路径后执行） |
| manifest/SHA 一致性 | PASS |
| CP2K 残留进程 | 无（本阶段未启动 CP2K） |

## 6. 仍然缺失

- 目标 HPC 的 smoke、250 Ry、300 Ry 实际运行；
- 目标 build fingerprint（当前 `PENDING_TARGET_BUILD`）；
- 四个优化器筛选、screen QC、WFN 读取验证、s1–s4、收敛几何；
- C16 七点 QM 能量与 C17 方法学；
- T1 人工签字、E_int、BSSE、生产 MD/PMF/GCMC；
- 任何湿实验数据。

Phase 26 的工程发布完成，不等于科学计算完成。
