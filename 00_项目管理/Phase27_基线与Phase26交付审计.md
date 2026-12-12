# Phase 27 基线与 Phase 26 交付审计

- 阶段：Phase 27（2026-12-12）
- 唯一基线：`782d4b7880f46bc2e6237e75037957d788758a08`（短 SHA `782d4b7`）
- 上一阶段：Phase 26
- 审计性质：只读核验 + 可复现演练；未修改 Phase 14–26 任何证据、报告、清单或输入
- 结论：基线一致；Phase 26 工程交付可独立验证；未发现阻断性代码缺陷；发现 2 项操作/健壮性注意事项与 2 项文档一致性问题

## 1. 基线与版本关系

| 项目 | 值 | 说明 |
|---|---|---|
| Phase 27 实际基线 HEAD | `782d4b7880f46bc2e6237e75037957d788758a08` | 执行时核验 |
| `origin/main` | `782d4b7880f46bc2e6237e75037957d788758a08` | 与 HEAD 相同，远程未前进，无需审计新提交 |
| 工作区 | 仅 1 项历史未跟踪目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` | 与 Phase 26 记录一致，未移动、未清理 |
| Phase 26 执行基线 | `d9756c8` | 历史执行起点，**不是**当前仓库状态 |
| Phase 26 发布提交 | `782d4b7` | Phase 27 的唯一基线 |
| 本阶段提交 | 无 | 未执行 `git commit` / `git push` / `git reset` |

`git log --oneline` 前 5 位：`782d4b7` → `d9756c8` → `e0f497f` → `622c550` → `4a8504b`。
`782d4b7` 的提交信息为 Phase 26 交付物提交，与 Phase 26 执行报告一致。

## 2. Phase 26 交付物独立核验

### 2.1 bundle 静态验证

执行（Python 3.12.10，`PYTHONUTF8=0`，符合 Phase 26 记录的可复现环境）：

```text
py -3.12 00_项目管理/Phase26_HPC_submission_bundle/scripts/phase26_verify_bundle.py --bundle .
```

| 项目 | 结果 |
|---|---|
| `ok` | `true` |
| `problems` | `[]` |
| 静态文件数 | 19 |
| manifest SHA-256 | `7cc0cb35dc29befa48da85aa904f5e1e0aed99f7115b30fe3521edb6abd20891` |
| 作业数 | 3（`smoke_water_dimer`、`force250_reference`、`force300`） |
| 已声明动态组 | `smoke_test`、`force_reference`、`force_convergence`、`optimizer_screen`、`optimizer_continuation`、`improper_C16` |
| 判据 SHA | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`，`matches_phase22=true` |
| 生成的 Slurm/PBS 脚本 SHA | 6/6 与 bundle 内登记一致（例如 smoke slurm `f952d0de…eedb5`） |

Phase 27 重新生成了验证记录：`00_项目管理/Phase27_bundle_verification.json`。
该文件来自本阶段真实调用，**不是**复制 `Phase26_bundle_verification.json` 的快照；
唯一被规范化的字段是绝对路径 → 仓库相对路径（可移植性要求），并已在文件内注明。

### 2.2 输入文件物理审计

| 检查 | 结果 |
|---|---|
| 250 Ry 输入原子数 | 46 |
| 300 Ry 输入原子数 | 46 |
| 元素顺序 | 完全一致 |
| 逐坐标最大差 | `0.0 Å`（逐字节相同） |
| 250/300 文本差异 | 仅 `PROJECT`、`CUTOFF 250→300` 与两行说明性注释 |
| 其他方法项 | `REL_CUTOFF 80`、PBEsol、D3(BJ)、TZV2P-MOLOPT-GTH、30 Å 盒、ANALYTIC、SMEAR OFF 均相同 |
| `&FORCE_EVAL/&PRINT/&FORCES ON` | 三个输入均存在（Phase 22 冻结要求） |
| PROJECT ≠ 输入 basename | 三个作业均满足 |

### 2.3 主登记表与指纹

| 项目 | 状态 |
|---|---|
| `Phase26_QM_master_run_summary.csv/json` | 3 行，`execution_status=PREPARED_NOT_RUN`，与真实情况一致 |
| bundle 内 `target_build_fingerprint.json` | `status=PENDING_TARGET_BUILD`，`problems=[NO_TARGET_CLUSTER_HPC_AVAILABLE]` |
| 顶层指针 `Phase26_target_build_fingerprint.json` | 仍指向 bundle 内权威文件，未改写 |

## 3. 历史证据只读校验

使用只读校验器 `07_科研代码/scripts/phase19_verify_manifests.py`（不重写清单）：

| 清单 | 行数 | missing | changed | 允许的 doc 快照 |
|---|---:|---:|---:|---|
| Phase 14 | 66 | 0 | 0 | 2 |
| Phase 15（RASPA 冻结） | 7 | 0 | 0 | 0 |
| Phase 15 | 214 | 0 | 0 | 0 |
| Phase 16 | 157 | 0 | 0 | 3 |
| Phase 17 | 167 | 0 | 0 | 3 |
| Phase 18 | 145 | 0 | 0 | 3 |
| Phase 19 | 193 | 0 | **1** | 3 |
| Phase 20 | 184 | 0 | 0 | 0 |
| Phase 21 | 268 | 0 | 0 | 0 |
| Phase 22 | 124 | 0 | 0 | 0 |
| Phase 23 | 54 | 0 | 0 | 0 |
| Phase 24 | 73 | 0 | 0 | 0 |
| Phase 25 | 64 | 0 | 0 | 3 |
| Phase 26 | 78 | 0 | 0 | 0 |
| **合计** | **1794** | **0** | **1** | — |

唯一 `changed` 为 Phase 19 已登记的 `07_科研代码/tests/test_phase19_collector.py`（Phase 19 任务书要求修复路径乱码所致），与 Phase 20–26 的记录一致，不是本阶段引入。
`doc 快照`为历史清单记录当时的 README/AGENTS/导航字节；这些是活动文档，其变化属预期，校验器单独归类，不计入证据损坏。

**结论：Phase 14–26 历史证据未被本阶段修改。**

## 4. 代码实现抽查（不依据报告措辞）

| 文件 | 核验点 | 实际实现 | 结果 |
|---|---|---|---|
| `phase26_hpc_gate.py` | preflight 契约 | `kind=phase26_preflight`、`status=PASS`、`job_bound`、scheduler∈{slurm,pbs}、必须含 `scheduler_job_id/cluster_identity/cp2k_version/revision/binary_sha256/4×data_sha256` | 符合 |
| `phase26_hpc_gate.py` | scope 推导 | `scope="TARGET_CLUSTER"` 仅当 `problems` 为空；登录节点记录无法通过 | 符合 |
| `phase26_hpc_gate.py` | 绑定校验 | preflight 的 `scheduler_job_id`、cluster identity、binary SHA、version、revision、data SHA、preflight SHA 逐项与运行记录比对 | 符合 |
| `scripts/run_phase26_one.sh` | fail closed | preflight 失败写 `PREFLIGHT_FAILED` 并 `exit 20`，CP2K 不启动；已存在 `preflight.json` 时拒绝复用 | 符合 |
| `phase26_fingerprint.py` | 冻结来源 | 只从 smoke QC 冻结；手工 FROZEN 被拒 | 符合（演练验证） |
| `phase26_force_run_qc.py` | 单次 QC | 46 原子、cutoff∈{250,300,350,400}、REL_CUTOFF 唯一、`SCHEDULER_ACCOUNTING_NOT_VERIFIED` 必拒、强制 FROZEN fingerprint | 符合 |
| `phase26_force_compare.py` | 判据冻结 | `EXPECTED_CRITERIA_SHA` 固定；非 Phase 22 判据直接 `CRITERIA_SHA_NOT_PHASE22_FROZEN` | 符合 |
| `phase26_promote.py` | 晋级验证 | `KIND_VALIDATORS` 按证据类型调用独立验证器；`FINGERPRINT_REQUIRED_KINDS` 含 force_run_qc/cutoff_force_qc/screen_qc/wfn_restart_qc/geometry_evidence | 符合 |
| `phase26_verify_bundle.py` | 静态完整性 | `inputs/`、`scripts/` 下未列文件报 `UNLISTED_FILE`；被篡改输入报 `SHA_MISMATCH` + `INPUT_SHA_MISMATCH`；`runs/ jobs/ qc/ __pycache__/` 为声明的运行前缀 | 符合 |

### 4.1 门控不可绕过的现场演练

在 `.tmp` 内的 bundle 副本上执行（不触碰发布目录）：

| 演练 | 输入 | 实际输出 | 结论 |
|---|---|---|---|
| 无证据晋级 | `promote --job-id force250_reference --evidence qc/smoke_qc.json`（文件不存在） | `{"ok": false, "error": "evidence missing: …"}`，退出码 1；manifest 仍 `WAIT_SMOKE_QC` | 拒绝 |
| 伪造 `PASS` 字符串 | 手写 `kind=phase26_smoke_qc,status=PASS,scope=TARGET_CLUSTER`，无原始运行文件 | `{"ok": false, "error": "…evidence rejected: WRONG_SCHEMA:None; PATHS_MISSING"}` | 拒绝 |
| 伪造指纹 | 用同一伪造 QC 冻结 fingerprint | `{"status": "FAIL", "error": "smoke QC field missing: input"}`；目标文件仍 `PENDING_TARGET_BUILD` | 拒绝 |
| 未列文件 | 向 `scripts/`、`inputs/` 各放一个未登记文件 | `UNLISTED_FILE:scripts/junk_extra.py`、`UNLISTED_FILE:inputs/junk.inp`，`ok=false` | 拒绝 |
| 篡改输入 | 向 smoke 输入追加一行 | `SHA_MISMATCH` + `BYTES_MISMATCH` + `INPUT_SHA_MISMATCH` | 拒绝 |

### 4.2 测试

```text
py -3.12 -m unittest discover -s 07_科研代码/tests -p "test_phase26_*.py" -v
Ran 125 tests in 34.425s
OK
```

覆盖 runner 资源、preflight fail closed、PROJECT 解析、WFN allowlist、screen QC 契约、screen→WFN 管道、250 run QC、300 比较、promotion、fingerprint、动态注册、bundle、submitter、几何、端到端。
全量测试基线见 `99_执行报告/Phase27_执行报告.md`。

## 5. 审计发现

### F27-01（操作风险，低）——dry-run 会在发布目录内生成运行前缀

`submit_phase26.py` 即使在 dry-run 也会渲染 `jobs/<job>.slurm` 与 `.script.sha256`，并创建 `runs/<job>/`；
验证器按设计把 `runs/ jobs/ qc/ __pycache__/` 视为运行前缀，因此仍报 `ok=true`。

- **性质**：不是缺陷，是“发布目录即工作区”的设计后果；
- **风险**：把执行过 dry-run 的目录直接打包分发，会携带未登记的旧脚本，读者可能误认为权威提交脚本；
- **处置**：本阶段已把 dry-run 产物移入 `.tmp/runs/2026-12-12/phase27/bundle_dryrun_artifacts/`；分发应始终从 Git 重新导出，不要在演练后打包；
- **未改代码**：修改 bundle 脚本会使 `SHA256SUMS.csv` 失效，违反“不得重建/覆盖原始 bundle”。

### F27-02（健壮性，低）——证据 JSON 不接受 UTF-8 BOM

`phase26_fingerprint.py`、`phase26_promote.py` 以 `encoding="utf-8"` 读取证据；Windows 编辑器生成的 BOM 文件会以 `JSONDecodeError` 回溯终止，而不是给出清晰的拒绝原因。

- **性质**：输入健壮性缺口，**不构成证据绕过**（BOM 文件同样无法通过）；
- **处置**：本阶段记录为限制；未打补丁，原因同上（bundle 受 SHA 冻结）。所有工具自产证据均为无 BOM UTF-8，正常链路不受影响；
- **建议**：Phase 28 若重建 bundle，统一改为 `utf-8-sig` 并加一条回归测试。

### F27-03（文档一致性，中）——AGENTS.md 状态描述过时

已确认并修正：

1. 永久约束第 1 条仍写“截至 Phase 25”；
2. §1 盘点流程仍写“当前 Phase 16 基线”；
3. §2 目录表仍写“最新单阶段报告为 Phase 21”；
4. §7 把 Phase 26 执行基线 `d9756c8` 当作“=`origin/main`”当前状态。

修正原则：区分 Phase 26 执行基线 `d9756c8`、Phase 26 发布提交 `782d4b7`、Phase 27 实际基线；**未修改 Phase 26 历史执行报告**。

### F27-04（导航，低）——导航缺 Phase 26 分节

导航第 6 行已指向 Phase 26 报告，但没有 Phase 26 独立分节；Phase 27 新增第 19 节（Phase 27）并在页首状态与 Phase 26 行同步。

### F27-05（证据快照，中）——旧 bundle 验证 JSON 不能当当前状态

`Phase26_bundle_verification.json` 是 2026-12-11 的快照。Phase 27 已用真实调用生成 `Phase27_bundle_verification.json`，两者并存，互不覆盖；后续若 manifest 动态更新，必须再次生成新记录。

## 6. 结论

1. 基线 `782d4b7` 与 `origin/main` 一致，工作区干净（除已知未跟踪 Zeo++ 源码树）；
2. Phase 26 bundle 独立验证 `ok=true`，判据 SHA 与 Phase 22 冻结值一致；
3. Phase 26 的关键门控在代码层与 CLI 层均不可绕过；
4. Phase 14–26 历史清单 missing=0，唯一 changed 为 Phase 19 已登记项；
5. 未发现需要修改计算代码的阻断性缺陷；
6. Phase 27 的真实计算仍受外部条件阻断（见 `Phase27_目标HPC部署与真实DFT验证报告.md`）。
