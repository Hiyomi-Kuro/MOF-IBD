# Phase 26 Neutral UPA 优化器筛选与续算报告

- 阶段：Phase 26（2026-12-11）
- 状态：**WAIT_FORCE_QC**（cutoff QC 未通过，因为尚未运行；筛选输入未生成）
- 选择规则：`phase24-screen-rule-v1`，SHA `869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c`
- 证据等级：工程实现 + 合成集成测试；**无真实筛选或续算结果**

## 1. 四种方案（冻结）

| 方案 | 优化器 | Trust radius |
|---|---|---|
| A | BFGS | default |
| B | BFGS | 0.10 Å |
| C | BFGS | 0.05 Å |
| D | LBFGS | default |

均为 20 步筛选，`CUTOFF` 必须是已通过 Phase 26 cutoff QC 的候选值（300/350/400 Ry）。

## 2. 筛选分析（独立实现）

`phase26_upa_screen_analyze.py` 不再调用 Phase 24 分析器，而是：

1. 从真实 CP2K 输入解析 PROJECT；
2. 由 PROJECT 定位 `-pos-1.xyz`、`-1.restart`、`-RESTART.wfn`；
3. 由 input basename 定位 `.out/.resources/.exit_code`；
4. 校验资源记录、job id、cluster identity、preflight SHA、accounting SHA；
5. 要求 exit 0、`PROGRAM ENDED`、正向 SCF、GEO_OPT 完成、轨迹 ≥2 帧；
6. 提取独立单帧 final XYZ 并重新计算 SHA；
7. 核对 WFN/restart/trajectory 与资源记录；
8. 核对 FROZEN fingerprint。

候选对象统一输出：`job_id,label,status,optimizer,trust_radius_A,n_atoms,input,output,resources,
trajectory,final_xyz,restart,wfn` 及各自 SHA。状态只有 `VALID`/`INVALID`。

## 3. Screen QC 契约

`phase26_screen_qc` 至少包含：

```text
kind, phase, schema_version, status, selection_status,
selected, selected_job_id, selected_candidate, candidates,
selection_rule_sha256, analysis_sha256, fingerprint, reasons
```

- `status=PASS` 只在完整重新验证后出现；
- `selection_status=SELECTED` 时 `selected_candidate` 是完整对象；
- 没有赢家 → `NO_WINNER`、`selected_candidate=null`、`status=FAIL`，不强制选择；
- 少于两个有效候选不得产生赢家；
- 分数差必须 ≥0.02，MAX_FORCE 相对下降必须 ≥5%。

WFN QC 与 s1 构建器都调用 `phase26_screen_qc.load_validated()`，不存在第二种 selected_candidate JSON。

## 4. WFN 与续算

- s1 使用 selected screen candidate 的 WFN 与 final XYZ；
- 输入 WFN 复制为 `<PROJECT>-RESTART.wfn`，写入 `wfn_input_allowlist.json` 与动态 manifest；
- runner 启动前归档为 `<PROJECT>-RESTART.input.wfn` 并记录 SHA；
- WFN QC 必须同时满足：screen/previous QC 有效、46 原子与元素顺序、几何一致、输入/输出 WFN 分离、
  `Density guess: RESTART`、无 ATOMIC fallback、SCF 收敛、`PROGRAM ENDED`、exit 0、
  scheduler job id、accounting、FROZEN fingerprint；
- s2–s4 的几何只来自上一阶段 trajectory 最后一帧；
- 上一阶段已收敛 → `STOPPED_ALREADY_CONVERGED`，不再机械执行 200 步。

## 5. 收敛判据（未修改）

| 指标 | 阈值 |
|---|---:|
| MAX_DR | ≤3.0×10⁻³ bohr |
| RMS_DR | ≤1.5×10⁻³ bohr |
| MAX_FORCE | ≤4.5×10⁻⁴ Ha/bohr |
| RMS_FORCE | ≤3.0×10⁻⁴ Ha/bohr |

四项数值与各自 `YES` 标志都通过才算收敛。没有频率分析时状态为
`GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`，不能声称已证明局部极小值。

## 6. 本阶段实际结果

- 筛选输入：**未生成**（cutoff QC 未通过）。
- 优化器运行：0。
- screen QC：无真实分析对象。
- WFN 46 原子读取验证：**未完成**（六原子探针只用于解析器标定）。
- s1–s4：未构建、未运行；无收敛几何。
- 合成测试：`test_phase26_screen_to_wfn_pipeline.py` 与 `test_phase26_end_to_end.py` 覆盖
  analysis → validate → QC → selected → WFN → s1，以及 allowlist 与坐标一致性。

## 7. 用户 HPC 顺序

```bash
# cutoff QC PASS 后
python3 <repo>/07_科研代码/scripts/phase26_register_jobs.py --bundle . --spec screen_A.json
# 四个 screen job 全部 READY 后提交
python3 scripts/submit_phase26.py --bundle . --group optimizer_screen --submit

# 取回四个 run 目录后
python3 <repo>/07_科研代码/scripts/phase26_upa_screen_analyze.py analyze \
  --plan screening_plan.csv --fingerprint target_build_fingerprint.json \
  --out optimizer_screen_analysis.json --csv optimizer_screen_analysis.csv --write-final
python3 <repo>/07_科研代码/scripts/phase26_screen_qc.py build \
  --analysis optimizer_screen_analysis.json \
  --fingerprint target_build_fingerprint.json --out qc/screen_qc.json
```

## 8. 禁止

- 不得选择最低总能量作为赢家；
- 不得用 20 步筛选结果冒充收敛结构；
- 不得只凭文件存在就续算；
- 不得用六原子 WFN 实验替代 46 原子 UPA 验证；
- 不得把 `WAIT_FORCE_QC` 写成已筛选。
