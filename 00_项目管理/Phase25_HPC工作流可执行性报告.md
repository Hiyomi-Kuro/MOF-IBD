# Phase 25 HPC 工作流可执行性报告

**日期：** 2026-12-11
**状态：** `READY_FOR_USER_HPC`
**结论一句话：** Phase 24 bundle 的 22 项阻断缺陷已在独立的 Phase 25 bundle 中修复；bundle 自包含、可独立验证、可在 fake Slurm/PBS 下完成提交流程；**未提交任何远程作业**。

---

## 1. 交付物

目录：`00_项目管理/Phase25_HPC_submission_bundle/`

| 文件 | 作用 | SHA-256 |
|---|---|---|
| `job_manifest.csv` | 唯一作业登记（3 个作业） | `b8a306ef…a706681a2` |
| `groups.csv` | 组状态/前置/证据 | `c2b11835…cdcd0c5` |
| `SHA256SUMS.csv` | 全部静态文件 | 由自身列出 |
| `force_criteria_pointer.json` | Phase 22 冻结判据指针 | `bb2b5cb4…06af983e` |
| `inputs/smoke_test/…inp` | 6 原子 smoke | `1dbcdbe0…5788d9b` |
| `inputs/force_reference/…force250.inp` | 真实 250 Ry reference | `c82fb2fa…0c5bc00` |
| `inputs/force_convergence/…force300.inp` | 300 Ry candidate | `cfedf069…3460204` |
| `scripts/run_phase25_one.sh` | 运行器 | `6fe11676…67923a` |
| `scripts/phase25_scheduler.py` | 绝对路径 Slurm/PBS 渲染 | `bb13bd1c…f38ba75` |
| `scripts/phase25_final_frame.py` | 严格单帧提取 | `e7118b23…f319e13` |
| `scripts/submit_phase25.py` | argv-only 提交器 | `2f185bba…ab29280` |
| `scripts/phase25_verify_bundle.py` | 独立验证器（bundle 内） | `be1be72d…a2575f` |

独立验证结果：`00_项目管理/Phase25_bundle_verification.json`
- `ok = true`，`n_files = 16`，`n_jobs = 3`
- 输入对 `identical_except_cutoff = true`
- 每个作业都有独立生成的 scheduler script SHA

## 2. 已修复的可执行性问题

1. **自包含**：提交器只 import 标准库与 bundle 内 `phase25_scheduler` / `phase25_verify_bundle`。在 `PYTHONPATH=""`、`PATH=""` 下直接运行 bundle 内验证器，返回 `ok=true`（测试 `test_bundled_verifier_runs_without_the_repo`）。
2. **绝对路径**：runner、input、run_dir、`--chdir`、`--output`、`--error` 全部为绝对路径；run_dir 在渲染脚本前创建。
3. **引用**：所有路径经 `shlex.quote`；含空格路径测试通过；不使用 `--wrap`。
4. **PBS**：`-d` 绝对目录、脚本内绝对 `cd`、`PBS_O_WORKDIR` 只校验不依赖；`-v` 只传无逗号/空白的标量。
5. **作业身份**：提交后解析真实 `sbatch`/`qsub` 返回值，轮询 `squeue`/`qstat` 确认作业可见；查询失败 `FAIL_CLOSED`。
6. **并发**：默认 `max_concurrent=1`；46 原子作业没有内存证明时强制 1；PBS `C` 不计 active。
7. **旧产物**：按真实 PROJECT 前缀检查 `.out/.exit_code/.resources/.jobmeta.json/-pos-1.xyz/-1.restart/-RESTART.wfn/.stderr/.rss_samples/.sacct.txt` 等，存在即拒绝。
8. **内存口径**：scheduler accounting > cgroup > 进程组 VmHWM 上界；进程组值明确写入 `peak_rss_upper_bound_mb` 并标记 `PROCESS_GROUP_VMHWM_SUM_UPPER_BOUND`。
9. **final XYZ**：runner 调用 `phase25_final_frame.py` 提取最后一帧，记录 `final_xyz_n_frames=1`、`final_xyz_sha256`；失败写 `NONE_EXTRACTION_FAILED`，绝不再用 trajectory SHA 冒充。

## 3. scheduler 模拟测试

测试文件：`test_phase25_hpc_submit.py`、`test_phase25_hpc_bundle.py`。

已覆盖：

- bundle 缺少 verifier；
- runner/input 路径错误；
- run_dir 不存在；
- 路径含空格；
- shell 特殊字符（`shlex.quote`）；
- manifest 路径穿越；
- 已有旧输出；
- PBS `C` 状态；
- `max_concurrent` 与 46 原子内存证明；
- 提交超时；
- 提交被调度器拒绝；
- 提交后未进入队列；
- 正式 `--submit` 分支（mock 调度器，确实验证 bundle 后才提交）；
- submitter 自包含 import 审计。

**限制：** 这些是 fake scheduler 测试，不是真实 Slurm/PBS 执行。`READY_FOR_USER_HPC` 不等于已提交或已获得结果。

## 4. 用户执行顺序

```bash
# 0. 复制整个 bundle 到集群；编辑 scripts/setup_env.sh 的 CP2K_BIN/CP2K_DATA_DIR
python3 scripts/phase25_verify_bundle.py --bundle .        # 必须 ok: true
python3 scripts/submit_phase25.py --group smoke_test       # dry-run
python3 scripts/submit_phase25.py --group smoke_test --submit
# 1. smoke 完成 -> 本地 gate smoke-qc + freeze-fingerprint
# 2. promote force250_reference -> 提交 -> 250 QC
# 3. promote force300 -> 提交 -> phase25_force_compare.py compare/qc
# 4. 只有 cutoff QC PASS 才 phase25_upa_screen.py build
```

## 5. 仍缺少的外部条件

- HPC 登录节点与 SSH 访问；
- 调度器类型（Slurm 或 PBS）；
- account、partition/queue、allocation；
- 可用内存/CPU 与单作业上限；
- 目标集群 CP2K binary 路径与 data 目录；
- 用户明确的远程计算授权。

本阶段没有保存任何密码、私钥或访问令牌，也没有使用本机保存的凭据。

## 6. 不能得出的结论

- 不能声称任何远程作业已提交、排队、运行或完成。
- 不能声称目标集群 binary/data fingerprint 已冻结；`Phase25_target_build_fingerprint.json` 仍为 `PENDING_TARGET_BUILD`。
- 不能把 fake scheduler 测试写成真实调度器验证。
