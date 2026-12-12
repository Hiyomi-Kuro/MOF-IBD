# Phase 28 基线与 Phase 27 交付审计

- 阶段：Phase 28（2026-12-12）
- 唯一基线：`4148272ea2cfb1c6da30024dc271896d9dd94c74`（短 SHA `4148272`，Phase 27 发布提交）
- 上一阶段：Phase 27（执行基线 `782d4b7`）
- 审计性质：只读核验 + 本阶段获授权的工程修改；未改动 Phase 27 历史报告、Phase 14–27 历史 SHA 清单或 Phase 26 bundle
- 审计结论：基线一致；Phase 27 交付可复现；确认并修复 Phase 27 记录的 F27-01、F27-02；另发现 3 项本阶段自行引入/需要加固的问题（F28-03…F28-05），均已修复并回归

## 1. 基线与版本关系

| 项目 | 值 | 说明 |
|---|---|---|
| Phase 28 实际基线 HEAD | `4148272ea2cfb1c6da30024dc271896d9dd94c74` | 执行时 `git rev-parse HEAD` |
| `origin/main` | `4148272ea2cfb1c6da30024dc271896d9dd94c74` | 与 HEAD 相同；远程未前进 |
| 提交时间 | 2026-12-12 18:42:42 +0800 | Phase 27 交付提交 |
| 工作区（开始时） | 仅 1 项历史未跟踪目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` | 与 Phase 26/27 记录一致，未移动、未清理 |
| Phase 26 执行基线 | `d9756c8` | 历史执行起点，不是当前仓库状态 |
| Phase 26 发布提交 | `782d4b7` | Phase 27 执行基线 |
| Phase 27 发布提交 | `4148272` | Phase 28 执行基线 |
| 本阶段 Git 操作 | 无 commit / push / reset | 任务书默认禁止，未执行 |

`git log --oneline` 前 3 位：`4148272` → `782d4b7` → `d9756c8`。

## 2. Phase 27 交付独立核验

| 项目 | 结果 |
|---|---|
| Phase 27 执行报告 | 存在，23 节结构完整；结论为路径 B、`BLOCKED_EXTERNAL_PREREQUISITE` |
| Phase 27 bundle 验证记录 | `00_项目管理/Phase27_bundle_verification.json` 存在；本阶段重新调用 Phase 26 验证器，`ok=true` |
| Phase 27 主登记表 | `04_MOF_MCOF/Phase27_QM_master_run_summary.csv/json` 3 行、`n_executed=0` |
| Phase 27 发布目录状态 | Phase 26 bundle 未被本阶段修改，SHA 保持不变（见 §5） |
| Phase 27 遗留缺陷 | F27-01（dry-run 污染发布目录）、F27-02（BOM 回溯）已在本阶段修复 |

说明：`Phase27_bundle_verification.json` 仍是 Phase 27 当时的实时快照，本阶段**没有**用它代替当前状态；当前状态由 `Phase28_bundle_verification.json` 表达。

## 3. 历史证据只读校验（Phase 14–27）

使用只读校验器 `07_科研代码/scripts/phase19_verify_manifests.py`（不重写清单）：

| 清单 | 行数 | missing | changed | 允许的 doc 快照 |
|---|---:|---:|---:|---:|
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
| Phase 26 | 78 | 0 | **15** | 0 |
| Phase 27 | 7 | 0 | 0 | 0 |
| Phase 28（新增文件） | 49 | 0 | 0 | 0 |
| Phase 28（修改文件台账） | 15 | 0 | 0 | 0 |
| **合计** | **1865** | **0** | **16** | 17 |

两类 `changed` 都有明确、已登记的原因：

1. **Phase 19 的 1 条**：`07_科研代码/tests/test_phase19_collector.py`，Phase 19 任务书要求修复路径乱码，Phase 20–27 一贯登记，不是本阶段引入。
2. **Phase 26 的 15 条**：本阶段 F28-02 修复，把证据 JSON 读取统一改为 BOM 容忍、按原始字节计算 SHA。逐文件旧/新 SHA 见 `00_项目管理/Phase28_修改文件SHA256.csv`。这是**受控修改**，不是清单被重写：
   - 历史清单文件字节未改动；
   - Phase 26 bundle 内的同名脚本字节未改动；
   - 修改只发生在仓库活动代码 `07_科研代码/scripts/phase26_*.py`，目的是让 Phase 26/27 的 QC 在 Windows BOM 证据上给出明确拒绝而不是回溯。

Phase 14–25 的 `missing=0` 与 Phase 27 记录完全一致。Phase 14–27 合计 1801 行；加上 Phase 28 的 49 + 15 行台账，当前 1865 行 missing=0、changed=16。

## 4. Phase 26 bundle 只读核验

| 检查 | 结果 |
|---|---|
| 静态验证（Phase 26 自带验证器） | `ok=true`、`problems=[]`、19 文件 |
| manifest SHA | `7cc0cb35dc29befa48da85aa904f5e1e0aed99f7115b30fe3521edb6abd20891`（与 Phase 26/27 记录一致） |
| 判据指针 SHA | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac` |
| 本阶段对 Phase 26 bundle 的写入 | **0** |

Phase 28 新 bundle 的输入直接复制自该冻结 bundle，逐字节一致，因此 `input_sha256` 与 Phase 26 manifest 相同。

## 5. 环境再核验（只读）

| 检查项 | 本阶段实测 | 与 Phase 27 差异 |
|---|---|---|
| 调度器客户端 | `sbatch/squeue/scancel/sinfo/sacct/qsub/qstat/qdel/srun` 全部缺失 | 无变化 |
| `PHASE26_*` / `PHASE28_*` 环境变量 | 全部未设置 | 无变化 |
| `SLURM*` / `PBS*` 环境变量 | 全部未设置 | 无变化 |
| SSH 配置 Host | 仅 `Hiyomi-Kuro-Ubuntu2404` | 无变化 |
| 该 Host 解析 | `getaddrinfo failed`（不可解析） | 无变化 |
| SSH 私钥文件 | `~/.ssh` 下无 `id_*` | 无变化 |
| CP2K 可执行文件 | Windows PATH 上 5 个候选名全部缺失 | 无变化 |
| WSL | 仅 `Ubuntu-24.04`（WSL2）、`phase13-alpine`、`phase13-ubuntu`；Phase 19 使用的 WSL1 `Ubuntu` 已不在列表 | **新变化：WSL1 CP2K 运行时不可用** |
| WSL2 CP2K | `/opt` 下无 CP2K；`cp2k`/`cp2k.psmp` 不在 PATH | 无变化（Phase 27 亦无） |
| 本机 CPU / 内存 | 8 逻辑核 / 15.8 GB，当前可用 **6.02 GB** | 可用内存比 Phase 27 的 7.2 GB 更低 |
| 46 原子 300 Ry 需求 | ≈11.9 GB（Phase 22/24 历史峰值 + 安全余量） | 不满足 |
| 目标端 Python 3.12 | 无目标端；本机 `py -3.12` = 3.12.10 | 无变化 |
| allocation / account / partition | 无 | 无变化 |
| 远程计算授权 | 无（用户未提供任何作业级授权） | 无变化 |

未读取、复制或记录任何密码、私钥、token 或 2FA 备份码。

## 6. 本阶段审计发现

### F28-01（P0，已修复）——Phase 27 F27-01：dry-run 污染发布目录

- **原问题**：`submit_phase26.py::prepare_plan()` 无条件 `mkdir jobs/`、`mkdir runs/<job>/`、写 `.script.sha256`，dry-run 也会留下运行前缀。
- **触发条件**：任何不带 `--submit` 的 dry-run。
- **修复**：Phase 28 `submit_phase28.py`
  - dry-run 默认只在内存渲染脚本，返回脚本 SHA 与 argv；
  - 只有显式 `--emit-plan DIR` 才写脚本，且 `DIR` 必须在 bundle 之外；
  - `jobs/`、`runs/` 只在 `--submit` 时创建；
  - 真实提交后重新计算落盘脚本 SHA，与计划不一致即拒绝。
- **回归**：`tests/test_phase28_dry_run.py` 9 项，逐文件快照证明 dry-run 前后 bundle 字节不变，并证明调度器路径未被调用。

### F28-02（P0，已修复）——Phase 27 F27-02：证据 JSON 的 UTF-8 BOM

- **原问题**：所有证据读取使用 `read_text(encoding="utf-8")`，BOM 文件抛未捕获 `JSONDecodeError` 回溯。
- **修复**：新增 `07_科研代码/scripts/phase28_evidence.py`
  - `utf-8-sig` 解码，兼容普通 UTF-8 与 BOM；
  - SHA-256 始终对原始字节计算（加 BOM 会改变 SHA，绝不在计算前剥离）；
  - 空文件、截断、非对象、非 UTF-8 均抛 `EvidenceError`（`ValueError` 子类），带稳定 reason；
  - 15 个仓库级 `phase26_*.py` 证据读取点改为调用该模块，并把 `EvidenceError` 转换为各自的拒绝结果，不产生回溯。
- **回归**：`tests/test_phase28_bom_json.py` 14 项；覆盖普通 UTF-8、BOM、空、截断、非对象、UTF-16、SHA 语义、BOM 指纹、BOM cutoff 比较、BOM screen QC、篡改与错误引用。

### F28-03（P1，已修复）——Phase 28 验证器运行自身会产生 `__pycache__`

- **触发**：在 bundle 内直接运行自带验证器/提交器，Python 会在 `scripts/__pycache__/` 写字节码，严格发布态检查随即失败。
- **修复**：Phase 28 随包脚本在导入前设置 `sys.dont_write_bytecode = True`；`setup_env.sh` 导出 `PYTHONDONTWRITEBYTECODE=1`；验证器把空目录也纳入运行产物检查。
- **回归**：`test_bundled_verifier_runs_without_the_repo` 断言运行后无 `scripts/__pycache__`；`test_pycache_is_a_runtime_artifact` 断言存在时被拒绝。

### F28-04（P1，已修复）——screen 分析器未强制 scheduler accounting

- **原问题**：Phase 26 `phase26_upa_screen_analyze.py` 检查资源记录结构，但没有像 `phase26_force_run_qc.py` 那样要求 `scheduler_accounting.verified`；缺少 accounting 的候选仍可被判 `VALID`。
- **修复**：账本未验证时追加 `SCHEDULER_ACCOUNTING_NOT_VERIFIED`，候选为 `INVALID`。这是**加严**，不改变任何历史结果。
- **回归**：`test_candidate_without_scheduler_accounting_is_invalid`。

### F28-05（P1，已修复）——两处验证器/清单不一致（本阶段自建过程）

- 验证器曾要求 bundle 内 `scripts/phase28_job_manifest.py`，但该文件是继承的 `phase26_job_manifest.py`；已统一为继承名并在 README 说明。
- 验证器首次把 `target_build_fingerprint.json` 要求列入 `SHA256SUMS.csv`，但该文件在冻结前是 `PENDING_TARGET_BUILD` 模板、冻结后必须变化；已按 Phase 26 语义把它列为“允许的运行期文件名，不进入 SUMS”。

## 7. 审计结论

1. 基线 `4148272` 与 `origin/main` 一致，开始时工作区仅有已知历史未跟踪 Zeo++ 源码树。
2. Phase 27 交付可复现，Phase 26 bundle 未被触碰。
3. Phase 14–27 历史清单 missing=0；唯一新增的 15 条 changed 是本阶段 F28-02 的受控修改，已逐文件登记旧/新 SHA。
4. F27-01、F27-02 已修复并有回归测试；另外 3 项本阶段发现的问题也已修复。
5. 真实科研计算仍被外部条件阻断，详见 `Phase28_HPC接入与DFT验证报告.md`。
