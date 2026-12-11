# Phase 25 基线与 Phase 24 缺陷审计

**日期：** 2026-12-11
**唯一基线：** `e0f497fa2a3ac97232fa52809c2c0cc6e19f56f6`（短 SHA `e0f497f`）
**阶段性质：** 路径 B —— 无目标 HPC 登录节点、无 allocation、无远程执行授权。最终状态 `READY_FOR_USER_HPC`。

---

## 1. 基线核对

| 项目 | 结果 |
|---|---|
| `git rev-parse HEAD` | `e0f497fa2a3ac97232fa52809c2c0cc6e19f56f6` |
| `git rev-parse origin/main` | `e0f497fa2a3ac97232fa52809c2c0cc6e19f56f6` |
| 工作区 | 仅既有未跟踪 Zeo++ 源码树（历史遗留，未移动） |
| Phase 14–18 清单 | missing 0 / changed 0（doc 快照除外） |
| Phase 19 清单 | 193 行，missing 0，**恰 1 条已登记 changed**：`07_科研代码/tests/test_phase19_collector.py` |
| Phase 20/21/22/23/24 清单 | 184/268/124/54/73 行，missing 0 / changed 0 |
| Phase 22 bundle 独立验证 | `ok=true`，30 文件 |
| Phase 23 bundle 独立验证 | `ok=true`，13 文件 |
| Phase 24 bundle 独立验证 | `ok=true`，13 文件 |
| Phase 24 全量测试 | 642 项（640 PASS、2 SKIP） |
| 本机 CP2K | PATH 上不存在；历史 2026.2 仅 WSL1 有，本阶段未调用 |
| 可用内存 | 本机不足以运行 46 原子 300 Ry（历史需求约 11.9 GB） |
| HPC 连接/调度器 | 无登录节点、无 Slurm/PBS、无 allocation、无授权 |

Phase 25 没有改写任何 Phase 14–24 清单或历史结果。

---

## 2. 审计产物

- 机器可读清单：`00_项目管理/Phase25_code_defect_audit.json`
  - SHA-256：`1e577f2aaad129121754e6231f9a3cf0dd4c1bc3fc61efec77d25a6b0f4ccdbe`
  - **22 项缺陷：P0 19 项、P1 3 项**
- 每项包含：Phase 24 源文件、该文件 SHA-256、原始代码片段、触发条件、复现测试、Phase 25 修复、修复文件与 SHA、回归测试、状态。
- 状态统一为 `FIXED_AND_TESTED_STATIC`：静态修复 + 单元测试通过；**不等于远程 HPC 已执行**。

## 3. 缺陷总表

| ID | 等级 | 缺陷 | Phase 25 修复 | 回归测试 |
|---|---|---|---|---|
| D01 | P0 | 提交器 import 了 bundle 内不存在的验证器 | bundle 内自带 `phase25_verify_bundle.py` | `test_phase25_hpc_bundle` |
| D02 | P0 | Slurm runner/input 相对路径 | 全部绝对路径 | `test_phase25_hpc_submit` |
| D03 | P0 | `--chdir` 目录未创建 | 提交前创建 run_dir | `test_phase25_hpc_submit` |
| D04 | P0 | PBS 依赖 `PBS_O_WORKDIR` 与相对 runner | 绝对 `cd`、`-d`、绝对 runner | `test_phase25_hpc_submit` |
| D05 | P0 | 输出目录创建时机错误 | 先建目录再渲染 | `test_phase25_hpc_submit` |
| D06 | P0 | 登录节点 hostname 与计算节点比较 | 作业绑定 preflight + build fingerprint | `test_phase25_hpc_gate` |
| D07 | P0 | 不同 build 永远不能晋级 | 目标 build 只与自身 fingerprint 比较 | `test_phase25_hpc_gate` |
| D08 | P0 | 没有 250 Ry reference 作业 | 新增 `force250_reference` | `test_phase25_hpc_bundle` |
| D09 | P0 | reference rerun 校验不足 | cutoff/exit/SCF/46 原子/力表全套 | `test_phase25_force_compare` |
| D10 | P0 | CSV 使用历史 reference | CSV 强制使用 rerun 并交叉校验 | `test_phase25_force_compare` |
| D11 | P0 | WFN 输入/输出 SHA 混淆 | 分离 `input_wfn_*` / `output_wfn_*` | `test_phase25_wfn_restart` |
| D12 | P0 | `--atoms` 被当作结构证据 | 删除该参数，读真实输入与 screen QC | `test_phase25_wfn_restart` |
| D13 | P0 | WFN 来源未绑定 screen | 绑定 selected job/WFN/trajectory/last frame | `test_phase25_wfn_restart` |
| D14 | P1 | 旧产物检查用输入 basename | 用真实 PROJECT 前缀 | `test_phase25_hpc_submit` |
| D15 | P0 | `final_xyz_sha256` 是 trajectory SHA | 独立单帧提取后记录 | `test_phase25_upa_geometry` |
| D16 | P0 | PBS `C` 被当作 active | 完成态不计 active | `test_phase25_hpc_submit` |
| D17 | P0 | shell 参数未 quote | `shlex.quote` 全量引用 | `test_phase25_hpc_submit` |
| D18 | P1 | 进程树 VmHWM 之和冒充作业峰值 | 标记为 `..._UPPER_BOUND` | `test_phase25_hpc_submit` |
| D19 | P0 | preflight 无作业身份 | `job_bound` + `scheduler_job_id` | `test_phase25_preflight` |
| D20 | P0 | `approved_by` 自由文本等价性 | 冻结 fingerprint，无自由文本 | `test_phase25_hpc_gate` |
| D21 | P0 | 历史 reference + rerun 指针可通过 QC | 强制两侧路径一致且拒绝历史文件 | `test_phase25_force_compare` |
| D22 | P1 | 单一候选也能宣布胜出 | 少于两个有效候选即 `selected=null` | `test_phase25_upa_screen` |

## 4. 本阶段新增测试

`test_phase25_preflight.py`、`test_phase25_hpc_gate.py`、`test_phase25_hpc_bundle.py`、`test_phase25_hpc_submit.py`、`test_phase25_force_compare.py`、`test_phase25_upa_geometry.py`、`test_phase25_wfn_restart.py`、`test_phase25_upa_screen.py`、`test_phase25_c16_inputs.py`，以及夹具 `phase25_fixtures.py`。

全量结果：**737 项（735 PASS、2 SKIP）**。Phase 24 基线 642 项，新增 95 项；历史 2 个 SKIP 未改变含义。

## 5. 不能得出的结论

- 修复通过单元测试不等于目标集群可执行；真实 Slurm/PBS 仍为本阶段未执行项。
- 22 项缺陷的修复不产生任何 QM 能量、力、收敛几何或 WFN 证据。
- Phase 19 的 1 条 changed 是 Phase 20 已登记的编码修复，不是本阶段改写。
