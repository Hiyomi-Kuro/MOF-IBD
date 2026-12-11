# Phase 26 force250 reference run QC 报告

- 阶段：Phase 26（2026-12-11）
- 状态：**NOT_RUN**（无目标 HPC / allocation / 远程授权）
- 证据等级：工程实现 + `SYNTHETIC_TEST_ONLY` 单元测试；**没有任何真实 250 Ry 运行**

## 1. 为什么需要独立的 250 Ry run QC

Phase 25 只有组级 `cutoff_force_qc`。如果 250 Ry 参考本身是残缺的（缺 FORCES 表、SCF 未收敛、
作业身份不成立、accounting 被替换），比较器仍可能把差异归因于 cutoff。Phase 26 因此把
“单次运行是否有效”和“两侧是否可比”拆成两个独立关口。

## 2. `phase26_force_run_qc.py` 检查项

单次运行必须同时满足：

| 类别 | 检查 |
|---|---|
| 身份 | manifest input SHA、PROJECT、scheduler job id、cluster identity |
| 方法 | `CUTOFF`（250/300/350/400 之一）、`REL_CUTOFF` 唯一、`ENERGY_FORCE`、`&FORCES ON` |
| 体系 | 46 原子、charge 0、multiplicity 1 |
| 完成 | exit 0、`PROGRAM ENDED`、无 `[ABORT]/SIGSEGV/SEGFAULT/MPI_ABORT` |
| SCF | 至少一个正向 `SCF run converged`，且不存在 `SCF run NOT converged` |
| 力 | 完整逐原子 force table（46 行，无截断） |
| 资源 | Phase 26 resource record 全部必需键、SHA 格式、数字可解析 |
| 作业 | scheduler 为 slurm/pbs，job id 与 manifest 一致 |
| accounting | 文件存在且 SHA 与记录一致；否则 `SCHEDULER_ACCOUNTING_NOT_VERIFIED` |
| build | FROZEN fingerprint 的 binary/version/revision/四个 data SHA 全部匹配 |

任何一项失败 → `status=FAIL`；只有 `PASS` 才允许 promotion 到 force300。

## 3. 与 Phase 25 的差异

| Phase 25 | Phase 26 |
|---|---|
| 比较器直接读取 output | 先由 `phase26_force_run_qc` 验证每一侧 |
| 只记录一个 `job_id` | 分开记录 manifest job id 与 scheduler job id |
| accounting 缺失只警告 | `SCHEDULER_ACCOUNTING_NOT_VERIFIED` 直接失败 |
| fingerprint 可省略 | 强制 FROZEN fingerprint |
| 组合 QC 才能发现单侧问题 | 单侧 QC 独立失败 |

## 4. 本阶段实际结果

- 目标 250 Ry：**未运行**。
- 本地：没有运行 46 原子 CP2K；内存与授权条件均不满足。
- 合成测试：`test_phase26_force250_run_qc.py` 覆盖有效运行、无输出、错误 job id、缺 accounting、
  错误 fingerprint、cutoff 不符、force table 不完整、非零退出、篡改状态，全部按预期通过/拒绝。

## 5. 用户 HPC 操作顺序

```bash
# 1. 在 bundle 内验证
python3 scripts/phase26_verify_bundle.py --bundle .

# 2. smoke -> smoke QC -> freeze fingerprint
# 3. promote force250_reference（证据 = smoke_qc）
python3 <repo>/07_科研代码/scripts/phase26_promote.py \
  --bundle . --job-id force250_reference \
  --evidence qc/smoke_qc.json --fingerprint target_build_fingerprint.json

# 4. 提交 force250_reference 并取回 run 目录
python3 <repo>/07_科研代码/scripts/phase26_force_run_qc.py qc \
  --input runs/force250_reference/upa_neutral_c1_force250.inp \
  --job-id force250_reference --scheduler-job-id <real_job_id> \
  --fingerprint target_build_fingerprint.json \
  --expected-cutoff 250 --out qc/force250_run_qc.json
```

`phase26_force_run_qc.py` 退出码非 0 时不得继续。

## 6. 禁止

- 不得把 Phase 20 历史 250 Ry 输出当作本阶段 reference；
- 不得在缺少 accounting 的情况下把运行标为 PASS；
- 不得用 250/250 比较替代 250/300 比较；
- 不得把本报告的 `NOT_RUN` 写成已获得 250 Ry 证据。
