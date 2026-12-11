# Phase 23 Neutral UPA 优化器筛选与续算报告

**目标：** 在通过 QC 的 cutoff 上比较四种优化器，选出可续算方案，最终得到四项收敛的 Neutral UPA 几何。
**本阶段结果：** **未生成正式筛选输入、未运行任何 UPA 作业。** cutoff force QC 不存在，按门控要求 `optimizer_screen` 保持 `WAIT_FORCE_QC`。代码、判据、分析器和续算生成器已完成，并用合成测试验证了拒绝路径与“只改优化器”约束。

---

## 1. 起始几何（未收敛，只作起点）

| 项目 | 值 |
|---|---|
| 路径 | `03_UPA分子研究/Phase20_UPA_QM/preopt/phase20_upa_neutral_c1_preopt250-FINAL-1_8.xyz` |
| SHA-256 | `8d2865671f7e042e5491964c1a25c2e2e72f681ec1910942906b51841fb1c492` |
| 原子数 / 元素顺序 | 46，与 `Phase15_UPA_ForceField/neutral/UPA_neutral_gaff2.mol2` 一致 |
| 状态 | Phase 20 8 步 pre-optimisation，**四项全部超限**，不是结果 |
| 电荷 / 多重度 | 0 / 1 |

生成器启动时重新计算 SHA，若与 `UPA_GEOM_SHA_EXPECTED` 不同立即拒绝。

---

## 2. 正式筛选输入为何尚未生成

任务要求“只有 P3 通过后，才生成正式筛选输入”。Phase 23 的实现把这句话变成代码：

```python
def load_force_qc(path, cutoff):
    if not path.exists():
        raise SystemExit("cutoff force QC missing; status WAIT_FORCE_QC")
    verdict = gate.validate_cutoff_force_qc(path, expected_cutoff=cutoff)
    if not verdict["ok"]:
        raise SystemExit(...)
```

* 没有 `bundle/qc/cutoff_force_qc.json` → 退出码非 0，不写任何输入；
* QC `status != PASS` → 拒绝；
* QC 的 `candidate_cutoff_Ry != --cutoff` → 拒绝；
* cutoff 不在 {300, 350, 400} → 拒绝。

因此 `03_UPA分子研究/Phase23_UPA_QM/optimizers/` 目前**没有** `.inp` 或 `screening_plan.csv`；分析器状态为 `WAIT_SCREEN_INPUT`。

---

## 3. 四方案设计（代码已实现）

| 方案 | 优化器 | Trust radius |
|---|---|---|
| A | BFGS | default |
| B | BFGS | 0.10 Å |
| C | BFGS | 0.05 Å |
| D | LBFGS | default |

共同设置：同一 XYZ 与 SHA、同一 cutoff（来自 QC）、PBEsol-D3(BJ)、TZV2P-MOLOPT-GTH、REL_CUTOFF 80 Ry、30 Å 盒、ANALYTIC、SMEAR OFF、EPS_SCF 1e-6、MAX_SCF 100、OUTER_SCF 10、四项阈值、`MAX_ITER 20`。

FIRE/FIRE2 不纳入（CP2K 2026.2 拒绝）；CG 不作为优先候选（Phase 21 仅 2 步后 `OPERATOR_STOP`）。

生成后再次做“去掉注释、PROJECT、OPTIMIZER、TRUST_RADIUS、&BFGS 块”的规范化比较，要求四个输入逐字节相同，否则 `identical_except_optimizer=false` 并记录差异项。

测试用合成 force QC 实际生成了 4 个输入，断言：

* `CUTOFF` 全部一致；
* `SCF_GUESS ATOMIC`；
* `MAX_ITER 20`；
* 规范化文本只有一份。

---

## 4. 筛选结果分析器（`phase23_upa_screen_analyze.py`）

每个候选解析：

* 每步能量、MAX_FORCE、RMS_FORCE、MAX_DR、RMS_DR、trust radius、step size；
* SCF 收敛块与失败块；
* 运行时间、峰值 RSS 与来源；
* 轨迹帧数、最后一帧原子数与 SHA；
* WFN 路径、SHA、字节数；
* restart 路径、SHA、字节数、与最后帧坐标最大差；
* 所有 mol2 键的键长变化最大值与最差键。

候选有效（`output_valid`）要求：

1. `.out` 存在；
2. exit code = 0；
3. `PROGRAM ENDED`；
4. 无 ABORT/SEGV/MPI_ABORT；
5. 无 SCF 失败；
6. 轨迹帧数 ≥ 完成步数，最后一帧 46 原子；
7. WFN 非空；
8. restart 非空；
9. 元素顺序与参考一致；
10. 键长变化 < 0.35 Å；
11. `.resources` 的 input/output SHA 与实物一致。

### 4.1 排序规则（不按最低能量）

```
score = 0.35·(MAX_FORCE 相对下降)
      + 0.20·(RMS_FORCE 相对下降)
      + 0.15·(MAX_DR 相对下降)
      + 0.10·(1 − 能量上升步占比)
      + 0.10·(SCF 稳定性)
      + 0.05·(几何合理)
      + 0.05·(资源效率)
```

选中条件同时满足：

* 最优候选 `MAX_FORCE` 相对下降 ≥ 5%；
* 与第二名 score 差 ≥ 0.02。

否则 `selected = null` 并写明 `no_winner_reason`，**不强行指定胜出者**。

测试覆盖：明显改进 → 选中 B；两候选都无改进 → 不选；空 WFN / SCF 失败 / 输出 SHA 不符 / 键长破坏 → invalid。

---

## 5. 续算生成器（`phase23_build_upa_inputs.py --continuation-from`）

### 5.1 真实产物校验（不是“文件存在”）

续算前逐项检查：

| 检查 | 失败即拒绝 |
|---|---|
| screen 输入 SHA | `SCREEN_INPUT_SHA_CHANGED` |
| `.resources` 的 input SHA | `RESOURCE_INPUT_SHA_MISMATCH` |
| 输出 SHA 与资源一致 | `OUTPUT_SHA_MISMATCH` |
| exit code 0 | `EXIT_CODE=…` |
| `PROGRAM ENDED` | `PROGRAM_DID_NOT_END` |
| 无 abort | `ABORTED` |
| 无 SCF 失败 | `SCF_NOT_CONVERGED` |
| 无 CP2K 输入错误 | `CP2K_INPUT_ERROR` |
| GEO_OPT 完成或 MAX_ITER | `GEO_OPT_NOT_FINISHED` |
| 轨迹帧数 ≥ 步数 | `TRAJECTORY_FRAMES=…` |
| 最后一帧 46 原子、元素顺序一致 | `LAST_FRAME_ATOMS` / `ELEMENT_ORDER_DIFFERS` |
| 坐标有限 | `NON_FINITE_COORDINATE` |
| WFN 非空 | `WFN_EMPTY` |
| restart 非空 | `RESTART_EMPTY` |
| restart 坐标 = 最后帧（≤1e-3 Å） | `RESTART_COORD_DELTA` |
| 键长合理 | `BOND_LENGTH_CHANGED` |

`MAX_ITER` 的 20 步筛选是**有效筛选结果**，但在 JSON 中明确标注不是收敛结构。

### 5.2 分阶段续算

```
--continuation-from B --stage s1 --max-iter 50
--continuation-from B --stage s2 --max-iter 50
--continuation-from B --stage s3 --max-iter 50
--continuation-from B --stage s4 --max-iter 50
```

* 每阶段独立目录 `production/<label>_<stage>/`、独立 `PROJECT`、独立输出与 SHA；
* `s1` 使用筛选作业自己的最后一帧；
* `s2..s4` 使用上一阶段 `continuation_plan.json` 记录的输入与轨迹；
* 每个阶段重新执行 §5.1 全套校验；
* 不复制 WFN：plan 记录 `wfn_copy_to = <新项目>-RESTART.wfn`，由操作员复制；
* `hessian_reused = false`：不跨优化器/阶段复用 Hessian；
* SCF 失败时停止，不自动进入下一阶段。

Phase 22 用 `max_iter=int(row["max_iter"])`（=20）导致“续算仍是 20 步”；Phase 23 的 `--max-iter` 显式控制每阶段步数。

---

## 6. WFN 策略与真实验证状态

* 筛选与续算输入使用 `&RESTART ON`（末次写出）与 MOTION 每步 restart；
* 不使用 `&EACH QS_SCF 1`（Phase 21 实测在 CP2K 2026.2 触发 `write_mo_set_to_restart` 崩溃）；
* 续算使用 `SCF_GUESS RESTART`。

**但 `WFN_UPA_VERIFIED = false`。** 条件尚未满足：

1. 没有 UPA 筛选输出；
2. 没有 UPA WFN 文件；
3. 没有第二次 UPA 计算成功读取 WFN 的日志；
4. 没有确认 CP2K 未 fallback 到原子初猜。

Phase 21 只在水二聚体上验证过 WFN 读写，**不能替代 UPA**。

---

## 7. 最终收敛判据（未达成）

| 指标 | 阈值 |
|---|---:|
| MAX_DR | ≤ 3.0×10⁻³ bohr |
| RMS_DR | ≤ 1.5×10⁻³ bohr |
| MAX_FORCE | ≤ 4.5×10⁻⁴ Ha/bohr |
| RMS_FORCE | ≤ 3.0×10⁻⁴ Ha/bohr |

同时要求：`GEOMETRY OPTIMIZATION COMPLETED`、四个 CP2K flag 全 YES、exit 0、SCF 全收敛、最终 XYZ = 最后轨迹帧、原子顺序一致、键长/键角合理。

四项通过但无 Hessian → 只能标 `GEO_OPT_CONVERGED_FREQUENCY_UNVERIFIED`。

`phase23_upa_screen_analyze.py --geo-opt` 会写 `geometry_evidence` JSON，其中 `frequency_verified=false` 且 `note` 含 `FREQUENCY_UNVERIFIED`；C16 生成器与 HPC gate 都消费该文件。

---

## 8. 当前状态

| 项目 | 状态 |
|---|---|
| cutoff force QC | 不存在 → `WAIT_FORCE_QC` |
| 4 个筛选输入 | **未生成** |
| 筛选运行 | `NOT_RUN` |
| 候选排序 | `WAIT_SCREEN_INPUT` |
| 续算 | 未生成 |
| 收敛 Neutral 几何 | **不存在** |
| UPA WFN 验证 | **未验证** |
| 门控 B | `PARTIAL` |

分析器输出：`03_UPA分子研究/Phase23_UPA_QM/optimizer_screen_analysis.json`

```json
{"status": "WAIT_SCREEN_INPUT", "selected": null,
 "no_winner_reason": "no screening plan exists; the cutoff force QC must pass before screen inputs are built",
 "candidates": []}
```

---

## 9. 复现命令（QC 通过后）

```powershell
# 1. 生成筛选输入（必须有 PASS 的 cutoff QC）
py -3.12 .\07_科研代码\scripts\phase23_build_upa_inputs.py --cutoff 300 `
  --force-qc .\00_项目管理\Phase23_HPC_submission_bundle\qc\cutoff_force_qc.json

# 2. 提交筛选（bundle 重建/扩展后）
py -3.12 .\07_科研代码\scripts\phase23_submit.py --group optimizer_screen

# 3. 回收输出后分析
py -3.12 .\07_科研代码\scripts\phase23_upa_screen_analyze.py

# 4. 选定方案后分阶段续算
py -3.12 .\07_科研代码\scripts\phase23_build_upa_inputs.py `
  --continuation-from B --stage s1 --max-iter 50
```

---

## 10. 不可声称

* 300 Ry 是生产 cutoff；
* 筛选已完成或某优化器胜出；
* 20 步 `MAX_ITER` 是收敛结构；
* WFN 已在 UPA 上验证；
* Phase 20 的 8 步结构可用于正式 C16 参考；
* 任何 Phase 23 UPA 总能量或力是结果。
