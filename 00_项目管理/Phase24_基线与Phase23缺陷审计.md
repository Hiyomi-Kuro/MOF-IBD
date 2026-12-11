# Phase 24 基线与 Phase 23 缺陷审计

**日期：** 2026-12-11
**唯一基线：** `622c550088ae2b38b3297a7a9a390c3899cb6753`（短 SHA `622c550`）
**上一阶段：** Phase 23（历史基线 `4a8504b`）
**总体：** `CONDITIONAL_GO`
**一句话：** Phase 24 把「证据链不可绕过」做实：几何证据与 trajectory 分离、HPC 身份由预检证据推导、cutoff/screen 证据从原始文件重算、promotion 改为按作业、提交器改为 argv 且真实轮询并发；但目标 HPC 仍未授权，300 Ry 未运行，UPA 几何未收敛。

---

## 1. 基线核对

| 项目 | 结果 | 证据 |
|---|---|---|
| `git rev-parse HEAD` | `622c550088ae2b38b3297a7a9a390c3899cb6753` | 本地命令输出 |
| `git rev-parse origin/main` | 同上，**无后续提交** | 本地命令输出 |
| Git 工作区 | 仅一个历史未跟踪 Zeo++ 源码树（`02_GitHub工具/third_party/zeopp-lsmo/source/`） | `git status --porcelain` |
| Phase 23 测试基线 | **509 项（508 通过、1 跳过）** | `python -m unittest discover` |
| CP2K 运行时 | WSL1 `phase13-ubuntu`：`/opt/micromamba/envs/cp2k/bin/cp2k.psmp` | `sha256sum` |
| CP2K 版本 / 修订 | 2026.2 / `7bdc449` | 二进制 `--version`（Phase 23 记录与本次一致） |
| 二进制 SHA-256 | `a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4` | 本次 WSL1 实测 |
| 数据指纹 | BASIS_MOLOPT `686dd72e…81a61`、BASIS_MOLOPT_UCL `71789c40…e413`、GTH_POTENTIALS `5a9bfbc3…3fafb2`、dftd3.dat `4aa1e246…6dd1d` | 本次 WSL1 实测，与 Phase 23 smoke `.resources` 一致 |
| 内存 | Windows 总 16.17 GB / 空闲 5.8 GB；WSL 可用 2.63 GB | `Win32_OperatingSystem`、`free -m` |

**结论：** 基线未漂移，可以继续。Phase 23 的「未完成」状态（300 Ry、UPA 筛选、WFN 续算、收敛几何、C16/C17 QM）在本阶段**没有被改变**，除非出现新的真实证据。

---

## 2. 历史 SHA 清单只读复核

用 `phase19_verify_manifests.py`（只读）复核，未重写任何清单：

| 清单 | 行数 | missing | changed | 说明 |
|---|---:|---:|---:|---|
| Phase 14 | 66 | 0 | 0 | 2 条文档快照（README、导航） |
| Phase 15 | 7 + 214 | 0 | 0 | — |
| Phase 16 | 157 | 0 | 0 | 3 条文档快照 |
| Phase 17 | 167 | 0 | 0 | 3 条文档快照 |
| Phase 18 | 145 | 0 | 0 | 3 条文档快照 |
| Phase 19 | 193 | 0 | **1** | `test_phase19_collector.py`（Phase 20 已登记的历史修复） |
| Phase 20 | 184 | 0 | 0 | — |
| Phase 21 | 268 | 0 | 0 | — |
| Phase 22 | 124 | 0 | 0 | — |
| Phase 23 | 54 | 0 | 0 | 本阶段未触碰 |

Phase 22/23 bundle 另用各自验证器复核：

* Phase 22 bundle：历史 19/19，本阶段未修改；
* Phase 23 bundle：`ok=true`，`n_inputs=2`，`n_files=13`，`problems=[]`；
* Phase 23 新增文件清单：`rows=54 missing=0 changed=0 unlisted=0`。

**结论：** Phase 15–23 原始输入/输出、报告与清单保持只读；本阶段没有 commit/push/reset。

---

## 3. Phase 23 缺陷审计（15 项）

完整机器可读记录：`00_项目管理/Phase24_code_defect_audit.json`（每项含 Phase 23 文件、函数、原始行为、复现方法、严重程度、修复、回归测试、双方 SHA）。

| # | 缺陷 | 严重度 | Phase 23 位置 | Phase 24 修复 |
|---|---|---|---|---|
| D01 | `TARGET_CLUSTER` 可由 `--scope` 自由声明 | critical | `phase23_hpc_gate.build_smoke_qc` | `phase24_hpc_gate.resolve_scope`（无 scope 参数） |
| D02 | `version_matches_local` 未成为强制门控 | critical | `phase23_hpc_gate.build_smoke_qc` | `build_matches_local` + promotion_grade + 重建协议 |
| D03 | `TARGET_BUILD_UNVERIFIED` 可用于 46 原子 | critical | `phase23_submit.main` | `phase24_hpc_submit` 只接受 `status=PASS` |
| D04 | cutoff QC 不复核原始 comparison | critical | `phase23_hpc_gate.build_cutoff_force_qc` | `phase24_force_compare.validate_cutoff_qc` 重算 |
| D05 | screen QC 不复核原始筛选分析 | high | `phase23_hpc_gate.build_screen_qc` | `phase24_upa_screen_analyze.validate_analysis` |
| D06 | 几何证据不重开、不重算被引用文件 | critical | `phase23_upa_screen_analyze.validate_geo_evidence` | `phase24_upa_geometry.validate_evidence` |
| D07 | final XYZ 就是 trajectory | critical | `phase23_upa_screen_analyze.analyze_geo_opt` | `extract_final_xyz`（单帧 + ≤1e-8 Å） |
| D08 | C16 构建器读第一帧 | critical | `phase23_build_c16_inputs.read_xyz_full` | `read_single_frame` |
| D09 | C16 允许 cutoff 缺失 | high | `phase23_build_c16_inputs.verify_artifacts` | `GEOMETRY_CUTOFF_MISSING` |
| D10 | `--max-concurrent` 只打印不等待 | critical | `phase23_submit.main` | `submit_plan` 真实轮询 + 超时 |
| D11 | `subprocess.run(..., shell=True)` 注入风险 | critical | `phase23_submit.run_command` | argv 数组 + `shell=False` + 路径白名单 |
| D12 | MPI launcher RSS 冒充整作业 RSS | high | `phase23_hpc_bundle.RUN_ONE` | 四级内存口径（sacct > cgroup > 进程树 > launcher） |
| D13 | 组级 promotion 阻断新 cutoff | high | `phase23_hpc_gate.promote_rows` | 按作业 `promote_job` + 原子写 |
| D14 | WFN restart 从未被证明读取 | critical | `phase23_build_upa_inputs.continuation` | `phase24_wfn_restart_qc`（6 次真实 CP2K 标定） |
| D15 | 无 SCF 失败即当成功 | high | `phase23_upa_screen_analyze.output_flags` | 强制正向 `SCF run converged` 证据 |

严重度分布：**critical 10、high 5、medium 0**。

### 3.1 关键复现（摘要）

* **D07**：`geo_evidence(analyze_geo_opt(inp))["final_xyz"]` 返回 `<project>-pos-1.xyz`（3 帧）；下游 `read_xyz_full()` 取第 0 帧。
* **D09**：把 `evidence.method.cutoff_Ry` 置 `null`，Phase 23 C16 仍生成输入。
* **D10**：`--max-concurrent 1` 且两个 READY 作业 → 两条命令都立即执行。
* **D13**：force300 READY 后追加 force350 → `GateError('force300 is already READY')`。
* **D14**：删除 WFN → CP2K 回退 ATOMIC GUESS，exit 0，Phase 23 记录无法区分。
* **D15**：截断输出到 SCF 之前 → `output_valid=true`。

这些复现都已在 Phase 24 的回归测试中固化为失败用例（见 §4）。

---

## 4. Phase 24 回归测试

| 测试文件 | 项数 | 关键覆盖 |
|---|---:|---|
| `test_phase24_upa_geometry.py` | 22 | 多帧解析、最后一帧≠第一帧、截断、元素顺序、NaN、restart、SHA 篡改、cutoff 缺失/不一致 |
| `test_phase24_hpc_gate.py` | 27 | 无 preflight、本地 smoke、binary/version 不一致、伪造 QC、缺 scheduler job id、350 Ry 晋级、按作业 promotion |
| `test_phase24_hpc_submit.py` | 18 | shell 注入、路径穿越、绝对路径、符号链接、旧产物、max_concurrent=1/2、调度器查询失败 |
| `test_phase24_force_compare.py` | 13 | 250/300 同环境 PASS、REL_CUTOFF/几何变化拒绝、篡改指标拒绝、历史参考需重跑 |
| `test_phase24_wfn_restart.py` | 14 | 6 次真实 probe 分类、原子回退、损坏 WFN、复制名、UPA 级验证门槛 |
| `test_phase24_upa_screen.py` | 14 | 正向 SCF、SCF 失败、WFN SHA、选择规则冻结、选择/有效性篡改 |
| `test_phase24_c16_inputs.py` | 12 | 单帧强制、SHA、最后一帧坐标、原子数、元素顺序、cutoff、仅 H19、键长保持、7/13 点 |
| `test_phase24_verify_bundle.py` | 13 | 独立验证、篡改、孤儿输入、无 promotion 的 READY、run dir/project 唯一、路径穿越 |
| **合计** | **133** | **+ 基线 509 = 642 项（640 通过、2 跳过）** |

---

## 5. 不能得出的结论

* 本阶段没有改变「无 300 Ry 受力、无收敛 UPA 几何、无 C16/C17 QM、无 T1 签字」的事实；
* Phase 23 代码没有被修改（只读），Phase 24 的修复全部在新模块；
* 15 项缺陷的「已修复」指代码与回归测试层，**不等于**目标集群已验证；
* Phase 19 的 1 条 changed 是历史登记项，不是本阶段造成。
