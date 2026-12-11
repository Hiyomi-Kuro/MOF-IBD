# Phase 25 执行报告

**日期：** 2026-12-11
**唯一基线：** `e0f497fa2a3ac97232fa52809c2c0cc6e19f56f6`
**执行路径：** B（无目标 HPC、无 allocation、无远程执行授权）
**最终状态：** `READY_FOR_USER_HPC`
**总体门控：** `CONDITIONAL_GO`

---

## 1. 本阶段做了什么

1. 对 Phase 24 的 HPC bundle 与科学证据门控做完整缺陷审计，形成 **22 项**（P0 19、P1 3）机器可读清单。
2. 新建独立的 `00_项目管理/Phase25_HPC_submission_bundle/`，自包含、可独立验证、可 dry-run、可在 fake Slurm/PBS 下完成提交流程。
3. 建立 job-bound preflight 与 `target_build_fingerprint` 机制，删除 hostname 相等与自由文本 `approved_by` 的弱验证。
4. 新增真实 `force250_reference` 作业，并把 250/300 输入配对审计做成 bundle 验证的一部分。
5. 重写 cutoff 比较器：rerun reference、逐原子 CSV 使用 rerun、QC 重开原始文件、拒绝历史 reference。
6. 重写 WFN 验证器：删除 `--atoms`，分离输入/输出 WFN SHA，绑定 selected screen QC。
7. 实现分阶段 UPA 输入、独立 final XYZ、C16 七点生成器、主登记表与 SHA 清单。
8. 新增 95 项 Phase 25 测试；全量 **737 项（735 PASS、2 SKIP）**。

**没有**提交远程作业，**没有**新的 QM 能量、力、收敛几何、WFN 读取验证或 C16/C17 参考。

---

## 2. 交付物

| 交付物 | 路径 |
|---|---|
| 基线与缺陷审计 | `00_项目管理/Phase25_基线与Phase24缺陷审计.md` |
| 缺陷 JSON | `00_项目管理/Phase25_code_defect_audit.json` |
| HPC 可执行性报告 | `00_项目管理/Phase25_HPC工作流可执行性报告.md` |
| HPC bundle | `00_项目管理/Phase25_HPC_submission_bundle/` |
| bundle 独立验证结果 | `00_项目管理/Phase25_bundle_verification.json` |
| target build fingerprint | `00_项目管理/Phase25_target_build_fingerprint.json`（`PENDING_TARGET_BUILD`） |
| cutoff 受力报告 | `00_项目管理/Phase25_DFT_cutoff受力比较报告.md` |
| 筛选与续算报告 | `00_项目管理/Phase25_Neutral_UPA优化器筛选与续算报告.md` |
| 门控矩阵 | `00_项目管理/Phase25_计算推进与门控矩阵.md` |
| UPA 优化报告 | `03_UPA分子研究/Phase25_UPA_Neutral_DFT优化报告.md` |
| C16 报告 | `03_UPA分子研究/Phase25_UPA_C16_improper_QM参考报告.md` |
| C17 报告 | `03_UPA分子研究/Phase25_UPA_C17方法学状态报告.md` |
| 主登记表 | `04_MOF_MCOF/Phase25_QM_master_run_summary.csv/json` |
| 新增文件 SHA | `00_项目管理/Phase25_新增文件SHA256.csv` |

---

## 3. 关键数值与 SHA

| 证据 | SHA-256 / 数值 |
|---|---|
| 基线 commit | `e0f497fa2a3ac97232fa52809c2c0cc6e19f56f6` |
| 缺陷清单 | `1e577f2aaad129121754e6231f9a3cf0dd4c1bc3fc61efec77d25a6b0f4ccdbe` |
| bundle manifest | `b8a306efa8cad65290441426d5ad9c459df64e165aa43f4833ddc55a706681a2` |
| bundle 验证 | `ok=true`，16 文件，3 作业 |
| 250 Ry Phase 25 输入 | `c82fb2fa0fdb7239dba37c3f1a836dda74e924104e8781b0ad161d5760c5bc00` |
| 300 Ry Phase 25 输入 | `cfedf069fca019cd7b414981f6c6530ae2e41f0f4146a4c270c46b3d53460204` |
| Phase 22 判据 | `cff6a3b0a1de4350fda7e7dbef8ff2d93d83abea19e45b6bbcde2b35971b64ac` |
| 筛选规则 | `869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c` |
| 全量测试 | 737 项，735 PASS，2 SKIP |

---

## 4. 最终验收问题（逐项回答）

### 1. HEAD 是否为本阶段唯一基线？
**是。** HEAD = origin/main = `e0f497f`。工作区仅有既有未跟踪 Zeo++ 源码树。证据：`Phase25_基线与Phase24缺陷审计.md` §1。

### 2. Phase 14–24 历史文件是否保持不变？
**是。** 只读验证：Phase 14/15/16/17/18/20/21/22/23/24 missing 0、changed 0；Phase 19 missing 0、**恰 1 条已登记 changed**（`test_phase19_collector.py`，Phase 20 编码修复）。证据：`phase19_verify_manifests.py` 输出；各清单 SHA 未改写。

### 3. bundle 是否真正自包含？
**是（静态与 fake scheduler 层）。** verifier 在 bundle 内；在 `PYTHONPATH=""`、`PATH=""` 下运行 bundle 内验证器返回 `ok=true`。提交器只 import 标准库 + `phase25_scheduler` + `phase25_verify_bundle`。证据：`Phase25_bundle_verification.json`、`test_phase25_hpc_bundle.test_bundled_verifier_runs_without_the_repo`。**限制：** 未在真实集群复制后执行。

### 4. 正式 `--submit` 是否成功通过实际执行测试？
**部分：** 通过 fake Slurm/PBS 与 mock 调度器的完整分支测试（验证 bundle → 创建 run_dir → 渲染绝对路径脚本 → 提交 → 轮询 → 记录 job id）。**未调用真实 `sbatch`/`qsub`。** 证据：`test_phase25_hpc_submit.py` 18 项。

### 5. Slurm 路径是否全部正确？
**静态与测试层：是。** `--chdir`、`--output`、`--error`、runner、input 全绝对；run_dir 先创建；参数 `shlex.quote`；无 `--wrap`；提交后校验真实 job id 与队列可见性。

### 6. PBS 路径是否全部正确？
**静态与测试层：是。** 绝对 `cd`、`-d`、`-o`、runner/input 绝对；`-v` 只传无逗号/空白的标量；`PBS_O_WORKDIR` 只校验不依赖；`C` 不计 active。

### 7. run_dir 是否在提交前创建？
**是。** `prepare_plan()` 创建并解析绝对路径后才渲染脚本；测试 `test_dry_run_calls_no_scheduler_and_creates_run_dir`。

### 8. preflight 是否来自真实 scheduler 计算环境？
**机制已实现，真实记录不存在。** runner 在作业内调用 `phase25_build_preflight.py`，写入 `scheduler_job_id`、`job_bound`、cluster identity、binary/data SHA；登录节点记录为 `UNBOUND/LOGIN_NODE`。本阶段无目标作业，因此没有真实 `preflight.json`。证据：`test_phase25_preflight.py`、`test_phase25_hpc_gate.py`。

### 9. 是否建立 target build fingerprint？
**机制已建立，状态为 `PENDING_TARGET_BUILD`。** 文件存在但不含目标值；必须由 PASS smoke 后 `freeze-fingerprint` 生成。证据：`Phase25_target_build_fingerprint.json`。

### 10. 不同 hostname 但相同 build 是否能正确验证？
**是（测试层）。** `resolve_scope()` 只比较 job id、binary、version、revision、data SHA、cluster identity；hostname 差异记录为 `DIFFERENT_NODES_ALLOWED`。测试 `test_different_hostname_same_build_is_allowed`。

### 11. 是否生成独立 250 Ry reference job？
**是。** `force250_reference` 在 manifest 中独立登记：独立 PROJECT、run_dir、input、resources、exit_code、jobmeta、SHA。状态 `WAIT_SMOKE_QC`。

### 12. 是否获得目标 build 上的 250 Ry 真实力数据？
**否。** 无 run_dir 输出；主登记表 0 个结果。

### 13. 是否获得 300 Ry 真实力数据？
**否。** 同 12。

### 14. 两侧是否真正只改变 cutoff？
**输入层：是。** 规范化全文相等，仅 MGRID CUTOFF 不同；几何逐分量相等；46 原子、charge 0、multiplicity 1、`ENERGY_FORCE`、`FORCES ON`。独立 bundle 验证 `identical_except_cutoff=true`。**运行层：未发生。**

### 15. 是否生成与 JSON 完全一致的逐原子 CSV？
**机制已实现并在合成夹具上验证；真实 CSV 不存在。** `write_detail()` 强制使用 rerun，写 `reference_input_sha256`；QC 逐行重算比对。测试 `test_csv_uses_the_rerun_reference`、`test_qc_rejects_tampered_csv`。

### 16. 300 Ry 是否通过 Phase 22 冻结判据？
**未知，未运行。** 不得推断 PASS 或 FAIL。

### 17. 是否完成四种优化器真实筛选？
**否。** 无 cutoff QC，输入未生成；`selected=null`。

### 18. 是否证明真实 UPA WFN 被读取？
**否。** `WFN_UPA_VERIFIED=false`。6 原子 probe 仅解析器标定。

### 19. 是否获得四项收敛的 Neutral UPA 几何？
**否。** 无收敛几何，无 final XYZ。

### 20. final XYZ 是否真正对应 trajectory 最后一帧？
**机制已实现并测试；无真实 final XYZ。** 提取器拒绝单帧 trajectory，要求 ≥2 帧，重读比对 ≤1×10⁻⁸ Å，`final_xyz_sha256` 与 trajectory SHA 分离。

### 21. C16 是否获得真实 QM/MM 参考？
**否。** 只有几何生成器与测试；无收敛几何、无输入、无能量。

### 22. C17、T1、E_int/BSSE 是否遵守原有门控？
**是。**
- C17 仍 `QM_REFERENCE_PENDING_METHOD`，未生成输入/曲线。
- T1 11 项仍 `PENDING`，未代签。
- 未运行 host/guest/complex QM，无 E_int，无 BSSE。
- 未进入交叉力场拟合，未启动生产 MD/PMF/GCMC。

---

## 5. 资源与环境

| 项目 | 结果 |
|---|---|
| 本机 CP2K | PATH 上不存在；未调用 |
| 本机内存 | 不足以安全运行 46 原子 300 Ry |
| 远程 HPC | 无登录节点、无 Slurm/PBS、无 allocation、无授权 |
| CP2K 残留进程 | 无（本阶段未启动 CP2K） |
| 内存恢复 | 无长期占用 |
| `.tmp` | 中间产物已归档到 `.tmp/runs/2026-12-11/...` |

## 6. 用户下一步所需输入

- HPC 登录节点与访问方式；
- 调度器类型（Slurm/PBS）；
- account、partition/queue、allocation；
- 可用 CPU/内存与单作业上限；
- CP2K binary 路径、data 目录；
- 明确的远程计算授权。

不要在 bundle 中保存密码、私钥或令牌。

## 7. 最终结论

Phase 25 把 Phase 24 的“静态安全代码”推进到了“可复制、可验证、可在 fake scheduler 下完整提交”的作业包，并把 250 Ry reference、build fingerprint、WFN 来源绑定、逐原子 CSV 语义等关键证据缺陷全部修复。

但本阶段**没有产生任何新的科学数值**：没有 250/300 Ry 真实力、没有优化器筛选、没有 UPA 收敛几何、没有 WFN 读取验证、没有 C16/C17 QM 参考。任何把这些写成“已完成”的表述都违反本阶段约束。
