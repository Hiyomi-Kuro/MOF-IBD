# Phase 23 执行报告

**日期：** 2026-12-10
**基线：** `4a8504b6d2beeb9f82e953bb402a766d8bb89918`（= `origin/main`）
**总体：** `CONDITIONAL_GO`
**一句话结论：** 计算链的代码、判据与证据门控已经修复并可执行；本阶段**没有**获得 300 Ry 受力、收敛 UPA 几何、C16 QM 能量或 T1 签字。目标 HPC 不存在/未授权，状态 `READY_FOR_USER_HPC`。

---

## 1. 本阶段完成的工作

| 工作包 | 结果 |
|---|---|
| P0 基线审计 | HEAD 一致；Phase 14–22 清单复核；Phase 22 bundle 19/19；406 项测试复现 |
| P1 修复 force compare | 新 `phase23_force_compare.py`：仅 cutoff 可变，其余全文规范化相等；29 项测试 |
| P2 HPC 依赖闸门 | 新 `phase23_hpc_gate.py` / `phase23_hpc_bundle.py` / `phase23_verify_bundle.py` / `phase23_submit.py` |
| P3 300 Ry 受力 | **未运行**；输入、判据审计、决策树与测试完成 |
| P4 UPA 优化器 | 筛选/续算/分析器完成；因 cutoff QC 未通过，正式输入**未生成** |
| P5 C16 | 生成器完成；因无收敛几何，输入**未生成** |
| P6 C17 | 方法状态量化为 `QM_REFERENCE_PENDING_METHOD` |
| P7 T1 | 未代签；A/F 仍 `BLOCKED` |
| P8 测试/验收 | **509 项（508 通过、1 跳过）**；portability PASS=11；navigation 462 链接 0 问题 |

---

## 2. 关键修复与发现

1. **cutoff 被判为方法差异**：Phase 22 的 `same_method` 把 `cutoff_Ry` 纳入比较，250 vs 300 必然 `INVALID`。Phase 23 改为“规范化全文相等 + 仅 MGRID CUTOFF 占位”。
2. **FORCES 打印块被误删**：本地 6 原子实测证明，没有 `&FORCE_EVAL/&PRINT/&FORCES ON` 时 CP2K 2026.2 正常结束但**不打印力表**。Phase 21/22 的 force300 即使运行也无法比较。Phase 23 全部保留该节并把缺失列为 INVALID。
3. **promotion 自由文本**：Phase 23 改为 evidence JSON + SHA + 上游 READY + 独立验证。
4. **续算门槛过低**：Phase 23 校验输入/输出/资源 SHA、SCF、轨迹、WFN、restart、键长，并支持 `s1..s4` 显式步数。
5. **C16 人工声明收敛**：删除 `--geometry-status`，强制 `geometry_evidence`。
6. **本地 smoke 只能标记 `LOCAL_REFERENCE_BUILD`**，不能提升 46 原子组。

---

## 3. 22 个必答问题

> 每条的“证据”均可直接打开；SHA 为文件 SHA-256；“独立验收”指不依赖构建器的第二套检查。

### Q1 最新 HEAD 是否为 `4a8504b` 的后续版本？

* 证据：`git rev-parse HEAD`、`git rev-parse origin/main`。
* 值：均为 `4a8504b6d2beeb9f82e953bb402a766d8bb89918`，**没有后续提交**。
* 状态：一致；工作区仅历史未跟踪 Zeo++ 源码树。
* 不能得出：本阶段改变了远端历史（未 commit/push/reset）。

### Q2 Phase 14–22 SHA 是否完整？

* 证据：各阶段清单 + `phase19_verify_manifests.py` / `phase20|21|22_build_sha_manifest.py --verify`。
* 值：Phase 15/16/17 = 214/157/167，missing 0 / 证据行 changed 0；Phase 18 = 145；Phase 19 = 193，证据行 changed 1（已登记）；Phase 20 = 184、Phase 21 = 268、Phase 22 = **124**，均 missing/changed/unlisted 0。Phase 14/16/17/18/19 各有 2–3 条 `README.md`/`AGENTS.md`/研究导航的**文档快照**随本轮文档更新而变化，按设计单列，不计为证据损坏。
* 独立验收：是（只读校验器；未重写清单）。
* 不能得出：Phase 15/16/17 脚本支持 `--verify`（不支持，会重写）。

### Q3 Phase 22 force compare 的 cutoff 逻辑是否修复？

* 证据：`07_科研代码/scripts/phase23_force_compare.py`；`same_method_except_cutoff()`。
* 行为：250/300、250/350 通过；REL_CUTOFF、XC、D3、基组、box、PSOLVER、NGRIDS、SCF 等任一变化失败。
* 独立验收：29 项测试。
* 不能得出：Phase 22 的代码已被修改（保持只读）。

### Q4 250/300 Ry 正向合成测试是否 PASS？

* 证据：`test_phase23_force_compare.py::test_250_vs_300_synthetic_passes`。
* 值：`status=PASS`；相对 RMS 误差 0.2%，最大分量误差 4×10⁻⁵ Ha/bohr，相关系数 1.0；逐原子 CSV 写出。
* 数据性质：`SYNTHETIC_TEST_ONLY`，**不是**真实 QM 结果。
* 不能得出：300 Ry 已收敛。

### Q5 其他方法参数变化是否能被正确拒绝？

* 证据：同文件方法一致性测试。
* 覆盖：REL_CUTOFF、XC、D3、basis、box、PSOLVER、缺 FORCES 块、非允许 cutoff。
* 结果：全部 `same=False` 或 `INVALID`。

### Q6 HPC smoke QC 是否成为 force300 的强制前置？

* 证据：`phase23_hpc_gate.validate_smoke_qc`、`promote_rows`；`phase23_hpc_bundle.py --promote`。
* 实测：用本地 `LOCAL_REFERENCE_BUILD` QC 提升 `force_convergence` → 拒绝，原因 `SMOKE_QC_NOT_TARGET_CLUSTER`；manifest 保持 `WAIT_SMOKE_QC`。
* 独立验收：gate 测试 + bundle 测试。

### Q7 Promotion 是否改为证据和 SHA 驱动？

* 证据：`promotion_log.jsonl` 字段；`promote_rows` 实现。
* 字段：utc、group、jobs、evidence_kind、evidence_path、evidence_sha256、expected_state、previous_state、prerequisite、job_id、input/output SHA。
* 附加：上游组必须 READY；无 `--evidence` 直接报错；`reason` 不再是参数。

### Q8 manifest 资源参数是否真正传递到 scheduler？

* 证据：`phase23_submit.render_command`；dry-run 输出。
* 值：`--cpus-per-task=8 --mem=64G --time=48:00:00` 全部来自 manifest；修改 manifest 会改变命令；非法值（`eight`、`0`、`64GB`、`48h`）被拒绝。
* dry-run 实测：未调用调度器（mock 断言）。

### Q9 目标 HPC preflight 是否完成？

* 状态：**没有**。无主机、无 allocation、无授权。
* 证据：`00_项目管理/Phase23_HPC门控与目标集群预检报告.md` §5、§6。
* 不能得出：目标机 CP2K/数据可用。

### Q10 Smoke test 是否真实通过？

* 本机：**是**（6 原子，300 Ry，exit 0，SCF 11 步，6 原子力表，wall 116 s）。
* 目标集群：**否**（未运行）。
* 证据：`03_UPA分子研究/Phase23_UPA_QM/smoke_local/smoke_qc_local.json`，输出 SHA `968cbb90409b38fbee5e8b1701a41c2787277bdb33840063c3c749b5627febf3`。
* 不能得出：目标集群 smoke 通过。

### Q11 是否获得 300 Ry 逐原子受力数据？

* 状态：**没有**。
* 证据：`03_UPA分子研究/Phase23_UPA_QM/forces/force_cutoff_comparison.json` → `status=NOT_RUN`，`force_candidate.failures=["OUTPUT_MISSING"]`。
* 输入 SHA：`c75e77b0d48276aebf573ff5ae73051af53c148230d69b3160c6a83e56711b4a`。
* 不能得出：任何 300 Ry 力值。

### Q12 300 Ry 是否通过冻结标准？

* 状态：**不适用**（未运行）。
* 判据 SHA：`cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac`，审计 `problems=[]`。
* 不能得出：通过或不通过。

### Q13 如果失败，350/400 Ry 是否有明确后续方案？

* 有代码路径：`phase23_force_compare.py --build-candidate 350 --out ...`；`phase23_hpc_bundle.py --add-force-candidate 350 --prior-comparison <FAIL json>`。
* 约束：只有先前 `status=FAIL` 且新 cutoff 更高才允许；bundle 重新验证。
* 状态：未生成（300 尚未失败）。

### Q14 是否完成 Neutral UPA 四种优化器筛选？

* 状态：**没有**。`optimizer_screen = WAIT_FORCE_QC`；没有 `screening_plan.csv`。
* 证据：`03_UPA分子研究/Phase23_UPA_QM/optimizer_screen_analysis.json` → `WAIT_SCREEN_INPUT`。
* 不能得出：任何优化器优劣。

### Q15 哪个优化器表现最好？

* 状态：**无数据，未指定**。分析器在无 5% 力下降或分差 <0.02 时返回 `selected=null`。

### Q16 是否在真实 UPA 上成功保存和读取 WFN？

* 状态：**没有**。`WFN_UPA_VERIFIED=false`。
* 现有证据仅 Phase 21 水二聚体。

### Q17 是否获得四项全部通过的 Neutral UPA 几何？

* 状态：**没有**。Phase 20 的 8 步结构四项全部超限。
* 证据：`03_UPA分子研究/Phase23_UPA_Neutral_DFT优化报告.md`。

### Q18 未完成频率分析是否明确标注？

* 是，机制已实现：`geometry_evidence` 固定 `frequency_verified=false`，`note` 含 `GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`；测试断言。
* 当前没有几何可标注。

### Q19 C16 是否在收敛结构上获得 QM 能量参考？

* 状态：**没有**。`WAIT_GEOMETRY`；`Phase23_improper_QM/C16_scan/` 不存在。
* 代码：`phase23_build_c16_inputs.py`，11 项测试覆盖拒绝与几何约束。

### Q20 C17 是否仍处于正确的方法学门控状态？

* 是。`03_UPA分子研究/Phase23_improper_QM/C17_method_status.json` → `QM_REFERENCE_PENDING_METHOD`，`ring_structure_ok=false`，`c17_can_submit=false`。
* 数值：K=10/20/50 偏离 7.965/6.274/3.774°，1° 容差下 0 个通过。

### Q21 T1 是否取得真实人工签字？

* **没有**。11 项仍 `PENDING`，未代签；A/F `BLOCKED`。

### Q22 是否获得真实 UPA–Zr₆ E_int/BSSE？

* **没有**。未运行任何 host/guest/complex QM；F `BLOCKED`。

---

## 4. 测试与验收

| 项目 | 结果 |
|---|---|
| 全量 unittest | **509 项（508 通过、1 跳过）**，`OK (skipped=1)` |
| 基线差异 | Phase 22 为 406（405/1）；新增 103 项 |
| 新增测试分布 | force 29、gate 22、bundle 15、screen 10、continuation 10、C16 11、C17 6 |
| portability | `PASS=11 WARN=0 FAIL=0` |
| navigation | 462 链接，issues 0，archive warnings 6（历史 .tmp 引用） |
| Phase 22 清单 | 124 行，missing/changed/unlisted 0 |
| Phase 23 bundle | 2 输入 / 13 静态文件，独立验证 PASS |
| CP2K 残留进程 | 无 |

说明：首次全量运行出现 11 个 `PermissionError`，均来自百度网盘同步进程瞬时锁定 `.tmp/runs/2026-12-09` 的测试夹具；同一命令立即重跑为 `OK (skipped=1)`。不是测试逻辑失败，也未修改任何测试。

原有 SKIP 含义未改变（`test_workbook_reexport` 需要 `WORKBOOK_EXPORT_OUTPUT_DIR`）。

---

## 5. 交付物

| # | 文件 | 状态 |
|---|---|---|
| 1 | `00_项目管理/Phase23_基线与Phase22审计.md` | 完成 |
| 2 | `00_项目管理/Phase23_HPC门控与目标集群预检报告.md` | 完成（目标机未执行） |
| 3 | `00_项目管理/Phase23_DFT_cutoff受力比较报告.md` | 完成（`NOT_RUN`） |
| 4 | `00_项目管理/Phase23_Neutral_UPA优化器筛选与续算报告.md` | 完成（未运行） |
| 5 | `00_项目管理/Phase23_计算推进与门控矩阵.md` | 完成 |
| 6 | `00_项目管理/Phase23_HPC_submission_bundle/` | 完成（`READY_FOR_USER_HPC`） |
| 7 | `00_项目管理/Phase23_force_comparison_criteria_audit.json` | 完成 |
| 8 | `03_UPA分子研究/Phase23_UPA_Neutral_DFT优化报告.md` | 完成（无收敛几何） |
| 9 | `03_UPA分子研究/Phase23_UPA_C16_improper_QM参考报告.md` | 完成（无 QM 能量） |
| 10 | `03_UPA分子研究/Phase23_UPA_C17方法学状态报告.md` | 完成（PENDING） |
| 11 | `04_MOF_MCOF/Phase23_QM_master_run_summary.csv` | 完成（5 行） |
| 12 | `04_MOF_MCOF/Phase23_QM_master_run_summary.json` | 完成 |
| 13 | `99_执行报告/Phase23_执行报告.md` | 本文件 |
| 14 | `00_项目管理/Phase23_新增文件SHA256.csv` | 完成 |

新增程序：`phase23_force_compare.py`、`phase23_hpc_gate.py`、`phase23_hpc_bundle.py`、`phase23_verify_bundle.py`、`phase23_submit.py`、`phase23_upa_screen_analyze.py`、`phase23_build_upa_inputs.py`、`phase23_build_c16_inputs.py`、`phase23_c17_method.py`、`phase23_build_master_summary.py`、`phase23_build_sha_manifest.py`；7 个测试文件。

---

## 6. 资源与去向

* 本地 smoke 运行副本：`03_UPA分子研究/Phase23_UPA_QM/smoke_local/`（正式证据，含输出、exit code、resources、jobmeta、QC）。
* 中间产物：`.tmp/runs/2026-12-10/phase23/`（`local_smoke/` 为首次无力表的诊断运行；`bundle_v1…v5` 为五次构建/重建的中间副本，合计约 0.3 MB；未删除，仅归档）。
* 未覆盖 Phase 15–22 的输入、输出、报告或 SHA 清单。

---

## 7. 下一步（按顺序）

1. 用户提供目标集群与 allocation；
2. `preflight_phase23.sh` → smoke → `TARGET_CLUSTER` smoke QC；
3. 提升 `force_convergence`，提交 300 Ry；
4. `phase23_force_compare.py` → `cutoff_force_qc.json`；
5. PASS 后生成筛选输入、提交、分析、分阶段续算；
6. 四项收敛后生成 `geometry_evidence`，再构建 C16；
7. C17 另行验证环耦合方法；
8. T1 真实签字后才进入 F/G/H。

---

## 8. 最终边界

* 没有 300 Ry 受力数据；
* 没有收敛 Neutral UPA 几何；
* 没有 UPA WFN 验证；
* 没有 C16/C17 QM 能量；
* 没有 T1 签字；
* 没有 UPA–Zr₆ E_int/BSSE；
* 没有湿实验；
* 未执行任何远程 HPC 作业。
