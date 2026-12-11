# Phase 24 执行报告

**日期：** 2026-12-11
**基线：** `622c550088ae2b38b3297a7a9a390c3899cb6753`（= `origin/main`）
**上一阶段：** Phase 23
**总体：** `CONDITIONAL_GO`
**一句话：** 证据链与 HPC 安全已按「不可绕过」重写并用 6 次真实 CP2K 运行校准了 WFN 读取判据；但目标 HPC 未授权，**没有** 300 Ry 受力、UPA 收敛几何、C16/C17 QM 或 T1 签字。

---

## 1. 本阶段完成的工作

| 工作包 | 结果 |
|---|---|
| P0 基线 | HEAD = `622c550` = `origin/main`；Phase 14–23 清单复核；Phase 23 bundle 2/13 与 54 行清单 0 变化；509 项基线复现 |
| P0 缺陷审计 | 15 项（critical 10 / high 5），`Phase24_code_defect_audit.json` |
| P0 几何证据 | 新 `phase24_upa_geometry.py`：严格轨迹解析、单帧提取、独立 SHA、重开校验 |
| P0 HPC 门控 | 新 `phase24_hpc_gate/bundle/verify_bundle/submit`：无 `--scope`、按作业 promotion、argv、真实并发 |
| P1 cutoff | 新 `phase24_force_compare.py`：从原始文件重算 + 环境同构 + 历史缺口显式化；300 Ry `NOT_RUN` |
| P1 筛选/续算 | 新 `phase24_upa_screen_analyze.py` / `phase24_build_upa_inputs.py`；无 cutoff QC → 输入未生成 |
| P1 WFN | 新 `phase24_wfn_restart_qc.py`；**6 次真实 CP2K 2026.2 运行**标定判据，自测 6/6 PASS |
| P2 C16 | 新 `phase24_build_c16_inputs.py`：单帧强制、cutoff 强制、只动 H19；无收敛几何 → 未生成 |
| 交付 | 14 项交付物；README/AGENTS/导航同步 |
| 验收 | **642 项（640 通过、2 跳过）** |

---

## 2. 关键修复

1. **final XYZ 不再是 trajectory**：`extract_final_xyz()` 写单帧文件并证明与最后一帧 ≤1e-8 Å；C16 只读单帧。
2. **scope 不能自我声明**：删掉 `--scope`，由 `preflight.json` + 调度器运行记录推导；本地只能 `LOCAL_REFERENCE_BUILD`。
3. **promotion 按作业**：300 Ry READY 不再阻断 350 Ry；manifest 原子写、日志只追加。
4. **cutoff/screen 证据从原始文件重算**：存储的 `evaluation.pass` 不再被信任。
5. **提交器无 shell、真并发**：argv + `shell=False` + `squeue/qstat` 轮询 + fail closed；46 原子默认并发 1。
6. **内存口径分层**：sacct > cgroup > 进程树 > launcher（launcher 单独字段，不冒充作业峰值）。
7. **WFN 读取判据来自实验**：`Density guess: RESTART` + 无回退警告 + SCF 收敛 + exit 0；6 原子成功只能证明解析器。
8. **正向 SCF 证据**：没有 `SCF run converged` 即 `INVALID`。

---

## 3. 20 个必答问题

> 每条给出状态、路径、SHA/数值、证据等级、独立验收与「尚不能得出」。

### Q1 当前 HEAD 是否基于 `622c550`？

* **状态：** 是。
* **证据：** `git rev-parse HEAD` = `git rev-parse origin/main` = `622c550088ae2b38b3297a7a9a390c3899cb6753`，无后续提交。
* **等级：** 直接测量。
* **不能得出：** 本阶段改变了远端历史（未 commit/push/reset）。

### Q2 Phase 14–23 历史 SHA 是否完整？

* **状态：** 完整（Phase 19 的 1 条为历史登记变更）。
* **数值：** Phase 14 66、Phase 15 7+214、Phase 16 157、Phase 17 167、Phase 18 145、Phase 19 193（changed 1）、Phase 20 184、Phase 21 268、Phase 22 124、Phase 23 54；**missing 0**。
* **独立验收：** `phase19_verify_manifests.py` 只读复核；未重写任何清单。
* **不能得出：** 文档快照（README/AGENTS/导航）未变——它们按设计随本轮更新。

### Q3 Phase 23 是否保持只读？

* **状态：** 是。
* **证据：** Phase 23 bundle 验证 `ok=true`、2 输入 / 13 文件；Phase 23 清单 `rows=54 changed=0 unlisted=0`；所有修复都在新的 `phase24_*` 模块。
* **不能得出：** Phase 23 代码已修复——它仍是历史版本。

### Q4 final XYZ 是否真正独立于 trajectory？

* **状态：** 是。
* **路径：** `07_科研代码/scripts/phase24_upa_geometry.py`；`extract_final_xyz()`。
* **数值：** 写入后读回，`max_coord_delta ≤ 1e-8 Å`；证据同时记录两个坐标摘要与帧数。
* **独立验收：** `test_phase24_upa_geometry.py` 22 项，含「第一帧 ≠ 最后一帧」与「第一帧不能当最终结构」。
* **不能得出：** 已有真实 UPA 单帧文件——目前没有收敛几何。

### Q5 C16 是否确实使用最后一帧？

* **状态：** 代码层是；真实输入未生成。
* **路径：** `phase24_build_c16_inputs.py` → `read_single_frame()`。
* **数值：** 多帧输入直接 `FINAL_XYZ_HAS_N_FRAMES`；坐标必须等于 trajectory 最后一帧（≤1e-8 Å）。
* **独立验收：** `test_phase24_c16_inputs.py` 12 项。
* **不能得出：** C16 扫描已执行。

### Q6 几何 evidence 是否重新验证了所有原始文件？

* **状态：** 是。
* **路径：** `phase24_upa_geometry.validate_evidence()`。
* **内容：** input / output / resources / exit_code / trajectory / final XYZ / restart / WFN 逐个重开重算 SHA；重解析四项判据与四个 flag；重读 cutoff/REL_CUTOFF/basis/XC/D3/box/PSOLVER；比对 restart 与最后一帧。
* **独立验收：** 删除任一文件、篡改任一 SHA、截断轨迹均被拒绝。
* **不能得出：** 集群上的 `.resources` 格式完全符合——runner 已实现，但未在目标机跑过。

### Q7 TARGET_CLUSTER 是否不能通过自由参数伪造？

* **状态：** 是。
* **路径：** `phase24_hpc_gate.resolve_scope()`；CLI 无 `--scope`。
* **数值：** 需要 `scope_evidence_basis = PREFLIGHT_PLUS_RUN_RECORD` + 非空 scheduler job id + host/binary/四个数据 SHA 全一致。
* **独立验收：** 27 项 gate 测试，含「本地 smoke 不能提升」「preflight 不能覆盖无调度器的运行记录」。
* **不能得出：** 目标机一定通过——尚无 preflight。

### Q8 是否严格验证了目标 CP2K build？

* **状态：** 机制是；目标机未验证。
* **路径：** `build_matches_local()` + `ALLOW_46_ATOM_WITH_UNVERIFIED_BUILD = False`。
* **数值：** 本地参考 2026.2 / `7bdc449` / `a0be1089…307d8e4` + 4 个数据 SHA。
* **不能得出：** 目标机是同一 build。

### Q9 250/300 Ry 是否具有足够的环境同构证据？

* **状态：** **否**。
* **证据：** Phase 20 的 250 Ry `.resources` 只有 `input_sha256`，无 binary/data 指纹；Phase 24 记录 `reference_is_historical_phase20 = true`。
* **处置：** 比较器要求 `--reference-rerun`；否则 `HISTORICAL_REFERENCE_NEEDS_RERUN`。
* **不能得出：** 250 与 300 的差异只来自 cutoff。

### Q10 HPC promotion 是否真正验证原始证据？

* **状态：** 是。
* **路径：** `promote_job()` + `validate_evidence()`。
* **内容：** 证据 kind → 对应 validator；smoke 重开文件；cutoff 重算 comparison；screen 重跑分析；几何逐文件重算；绑定作业 + 上游 READY。
* **独立验收：** 伪造/篡改/缺件的测试全部拒绝。
* **不能得出：** 真实集群作业会通过——没有真实作业。

### Q11 350 Ry 是否可以在 300 Ry FAIL 后晋级？

* **状态：** 可以（代码 + 测试）。
* **路径：** `phase24_hpc_bundle.add_force_candidate` + `promote_job`。
* **数值：** 只有先前 `status=FAIL` 且新 cutoff 更高才加入；测试中 300 READY 后 350 可独立提升。
* **不能得出：** 350 Ry 已生成——300 尚未 FAIL。

### Q12 提交器是否消除 shell 注入和路径穿越？

* **状态：** 是。
* **路径：** `phase24_hpc_submit.py`。
* **内容：** argv + `shell=False`；job id 白名单；拒绝 `..`/绝对路径；逐级 `islink`；realpath 必须仍在 bundle；Slurm 用脚本而非 `--wrap`。
* **独立验收：** 18 项测试（含 `x; rm -rf /` 被拒）。
* **不能得出：** 目标机 `sbatch` 语法完全相同——脚本为标准 `#SBATCH` 指令。

### Q13 max_concurrent 是否真正有效？

* **状态：** 是。
* **路径：** `submit_plan()`。
* **数值：** 轮询 `squeue`/`qstat`，`active_count >= maxc` 时 `sleep`；超时报错；查询失败 fail closed；46 原子强制 1。
* **独立验收：** 队列非空时等待 2 次后才提交；超时测试。
* **不能得出：** 目标集群 `squeue` 输出格式差异——解析器按标准 `%i|%j|%T` 与 `qstat` 短格式。

### Q14 MPI peak RSS 是否采用正确采集口径？

* **状态：** 代码层是。
* **路径：** `run_phase24_one.sh`。
* **数值：** 优先级 sacct MaxRSS > cgroup `memory.peak` > 进程组 VmHWM 之和 > launcher（单独字段）；都不可用则 `RSS_UNAVAILABLE`。
* **不能得出：** 实际集群数值——未运行。

### Q15 是否取得 300 Ry 真实逐原子受力数据？

* **状态：** **没有**。
* **路径：** `03_UPA分子研究/Phase24_UPA_QM/forces/force_cutoff_comparison.json` → `status=NOT_RUN`。
* **数值：** `reference_cutoff_Ry=250`、`candidate_cutoff_Ry=300`、候选输出不存在。
* **不能得出：** 任何 300 Ry 力值。

### Q16 是否完成四种 UPA 优化器真实筛选？

* **状态：** **没有**。
* **路径：** `optimizer_screen_analysis.json` → `WAIT_SCREEN_INPUT`，`selected=null`。
* **数值：** 选择规则 SHA `869bd053…c6f9c`。
* **不能得出：** 任何优化器优劣。

### Q17 是否证明真实 UPA WFN 被成功读取？

* **状态：** **没有**（`WFN_UPA_VERIFIED = false`）。
* **已有：** 6 原子水二聚体 6 次真实运行；`ok` 运行 1 步 SCF vs `write/missing/wrongname` 11 步；损坏 WFN exit 2。
* **路径：** `03_UPA分子研究/Phase24_UPA_QM/wfn_restart_probe/` + `wfn_parser_selftest.json`（PASS 6/6）。
* **不能得出：** UPA 的 WFN 可读——需要 46 原子真实阶段。

### Q18 是否获得四项收敛的 Neutral UPA 几何？

* **状态：** **没有**。
* **证据：** 起始几何仍是 Phase 20 的 8 步未收敛结构（SHA `8d286567…`）。
* **不能得出：** 任何收敛结论。

### Q19 C16 是否获得真实 QM/MM 参考？

* **状态：** **没有**。
* **证据：** `WAIT_GEOMETRY`；`Phase24_improper_QM/C16_scan/` 不存在。
* **不能得出：** `k = 2a`、R²、残差。

### Q20 C17 / T1 / E_int-BSSE 是否仍遵守正确门控？

* **状态：** 是。
* **证据：** C17 `QM_REFERENCE_PENDING_METHOD`、`ring_structure_ok=false`、`collective_coordinate=NOT_ESTABLISHED`、`c17_can_submit=false`；T1 11 项仍 `PENDING`，未代签；F `BLOCKED`，未运行任何 host/guest/complex QM。
* **不能得出：** 任何 E_int/BSSE 数值。

---

## 4. 测试与验收

| 项目 | 结果 |
|---|---|
| 全量 unittest | **642 项（640 通过、2 跳过）**，`OK (skipped=2)` |
| 基线差异 | Phase 23 为 509（508/1）；新增 133 |
| 新增分布 | geometry 22、gate 27、submit 18、force 13、wfn 14、screen 14、C16 12、bundle 13 |
| 跳过原因 | 1 项为历史 `test_workbook_reexport`（需环境变量）；1 项为本机不允许创建符号链接 |
| portability | 见 §6 |
| navigation | 见 §6 |
| Phase 14–23 清单 | missing 0；仅 Phase 19 1 条历史登记 changed |
| Phase 22 bundle | `ok=true`、19 输入 / 30 文件 |
| Phase 23 bundle | `ok=true`、2 输入 / 13 文件 |
| Phase 24 bundle | `ok=true`、2 输入 / 13 文件 |
| CP2K 残留进程 | 无 |

---

## 5. 交付物

| # | 文件 | 状态 |
|---|---|---|
| 1 | `00_项目管理/Phase24_基线与Phase23缺陷审计.md` | 完成 |
| 2 | `00_项目管理/Phase24_HPC运行安全与证据门控报告.md` | 完成 |
| 3 | `00_项目管理/Phase24_DFT_cutoff受力比较报告.md` | 完成（`NOT_RUN`） |
| 4 | `00_项目管理/Phase24_Neutral_UPA优化器筛选与续算报告.md` | 完成（未运行） |
| 5 | `00_项目管理/Phase24_计算推进与门控矩阵.md` | 完成 |
| 6 | `00_项目管理/Phase24_HPC_submission_bundle/` | 完成（`READY_FOR_USER_HPC`） |
| 7 | `00_项目管理/Phase24_code_defect_audit.json` | 完成（15 项） |
| 8 | `03_UPA分子研究/Phase24_UPA_Neutral_DFT优化报告.md` | 完成（无收敛几何） |
| 9 | `03_UPA分子研究/Phase24_UPA_C16_improper_QM参考报告.md` | 完成（无 QM） |
| 10 | `03_UPA分子研究/Phase24_UPA_C17方法学状态报告.md` | 完成（PENDING） |
| 11 | `04_MOF_MCOF/Phase24_QM_master_run_summary.csv` | 完成（10 行） |
| 12 | `04_MOF_MCOF/Phase24_QM_master_run_summary.json` | 完成 |
| 13 | `99_执行报告/Phase24_执行报告.md` | 本文件 |
| 14 | `00_项目管理/Phase24_新增文件SHA256.csv` | 完成 |

新增程序：`phase24_upa_geometry.py`、`phase24_hpc_gate.py`、`phase24_hpc_bundle.py`、`phase24_verify_bundle.py`、`phase24_hpc_submit.py`、`phase24_force_compare.py`、`phase24_wfn_restart_qc.py`、`phase24_upa_screen_analyze.py`、`phase24_build_upa_inputs.py`、`phase24_build_c16_inputs.py`、`phase24_build_master_summary.py`、`phase24_build_sha_manifest.py`；8 个测试文件 + 1 个测试夹具模块。

---

## 6. 资源与去向

* 正式证据：`03_UPA分子研究/Phase24_UPA_QM/wfn_restart_probe/`（输入/输出/exit code/stderr/两个 WFN + manifest）。
* 正式证据：`03_UPA分子研究/Phase24_UPA_QM/wfn_parser_selftest.json`、`forces/force_cutoff_comparison.json`、`optimizer_screen_analysis.json`。
* 中间产物：`.tmp/runs/2026-12-11/phase24/`（基线测试输出、WFN probe 首次运行、bundle 试运行 `jobs/`、缺陷审计生成脚本、`__pycache__/` 归档）。
* 未覆盖 Phase 15–23 的输入、输出、报告或 SHA 清单。

---

## 7. 下一步（按顺序）

1. 用户提供目标集群与 allocation；
2. `preflight_phase24.sh` → smoke → `TARGET_CLUSTER` smoke QC；
3. 按作业提升 `force_convergence`，提交 300 Ry；
4. 目标 build 上重跑 250 Ry 作为 `--reference-rerun`；
5. `phase24_force_compare.py compare` → `phase24_hpc_gate.py force-qc`；
6. PASS 后生成筛选输入、提交、分析、按作业提升续算；
7. 四项收敛后生成单帧 `geometry_evidence`，再构建 C16；
8. C17 另行验证环耦合方法；
9. T1 真实签字后才进入 F/G/H。

---

## 8. 最终边界

* 没有 300 Ry 受力数据；
* 没有收敛 Neutral UPA 几何；
* 没有 UPA WFN 读取验证（仅水二聚体解析器标定）；
* 没有 C16/C17 QM 能量；
* 没有 T1 签字；
* 没有 UPA–Zr₆ E_int/BSSE；
* 没有湿实验；
* 未执行任何远程 HPC 作业。
