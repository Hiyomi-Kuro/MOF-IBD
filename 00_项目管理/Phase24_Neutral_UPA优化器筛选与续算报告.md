# Phase 24 Neutral UPA 优化器筛选与续算报告

**日期：** 2026-12-11
**状态：** `WAIT_SCREEN_INPUT`（**没有筛选运行，没有续算，没有收敛几何**）
**一句话：** 筛选/续算/分析的代码与门控已完成；因为没有通过 QC 的 cutoff，正式输入一个也没有生成。

---

## 1. 当前停点

```
cutoff_force_qc  = NOT_RUN / 未生成
      ↓（未满足）
optimizer_screen = WAIT_FORCE_QC（输入未生成）
      ↓
screen_qc        = 未生成
      ↓
continuation s1..s4 = 未生成
      ↓
geometry_evidence = 不存在
```

`03_UPA分子研究/Phase24_UPA_QM/optimizer_screen_analysis.json`：

* `kind = phase24_screen_analysis`
* `status = WAIT_SCREEN_INPUT`
* `selected = null`
* `selection_rule_sha256 = 869bd05368c539cbe69d30ba8e0d0fa5bc92d59c73e4012bef9cb0e4432c6f9c`

---

## 2. 筛选设计（已预先声明，未看到任何结果）

| 方案 | 优化器 | Trust radius |
|---|---|---|
| A | BFGS | default |
| B | BFGS | 0.10 Å |
| C | BFGS | 0.05 Å |
| D | LBFGS | default |

共同参数：通过 QC 的 cutoff、PBEsol-D3(BJ)、TZV2P-MOLOPT-GTH、REL_CUTOFF 80 Ry、30 Å box、ANALYTIC、charge 0、multiplicity 1、SMEAR OFF、MAX_ITER 20。

生成器会校验四个输入在去掉 `PROJECT`/注释/优化器相关行后**逐字符相同**；不一致直接拒绝。

### 2.1 选择规则（冻结）

`phase24_upa_screen_analyze.SELECTION_RULE`（`version = phase24-screen-rule-v1`）：

* 权重：MAX_FORCE 下降 0.35、RMS_FORCE 下降 0.20、MAX_DR 下降 0.15、能量稳定性 0.10、SCF 稳定性 0.10、几何健全 0.05、资源效率 0.05；
* `max_force` 相对下降必须 ≥ **5%**；
* 最优与第二名分差 ≥ **0.02**；
* **总能量不是选择标准**；
* 规则字典的 SHA-256 写入分析文件，任何改动都会让 `validate_analysis` 报 `SELECTION_RULE_SHA_CHANGED`。

规则在任何真实结果产生之前写入代码；本阶段没有看到结果，因此不存在「看结果后调规则」。

---

## 3. Phase 24 的强化（相对 Phase 23）

| 项目 | Phase 24 行为 |
|---|---|
| 正向 SCF 证据 | 必须至少 1 条 `SCF run converged`，且 0 条失败；仅有「没找到失败」不算通过 |
| 最后一帧分离 | 每个候选把轨迹最后一帧写成独立单帧 `*_final_last_frame.xyz`，记录 SHA 与坐标摘要 |
| WFN/restart/轨迹 SHA | 必须与运行记录（`.resources`）中的 `wfn_sha256` / `restart_sha256` / `trajectory_sha256` 一致 |
| 目标指纹 | 传入 `--target-qc` 时，binary SHA 与四个数据 SHA 必须与目标一致 |
| 独立运行目录 | 每个作业 `optimizers/screen/<label>/`，各自 `PROJECT`；目录里有旧产物即拒绝构建 |
| 续算几何 | 只用上一阶段真实最后一帧（单帧文件），并校验元素顺序与 46 原子 |
| 已收敛即停止 | 上一阶段四项全部通过时，拒绝生成下一阶段，输出 `STOPPED_ALREADY_CONVERGED` |
| Hessian | 不跨阶段、不跨优化器复用 |
| WFN 复制 | 默认不复制；`--copy-wfn` 会先校验源 SHA，复制后再校验目标 SHA |

---

## 4. 续算阶段

| 阶段 | 默认步数 | 目录 | PROJECT |
|---|---:|---|---|
| s1 | 50 | `optimizers/production/<label>_s1/` | `phase24_upa_neutral_c1_prod_<label>_s1` |
| s2 | 50 | `optimizers/production/<label>_s2/` | `…_s2` |
| s3 | 50 | `…` | `…_s3` |
| s4 | 50 | `…` | `…_s4` |

不要求机械跑完 200 步；s1 已四项收敛就停。

每阶段都必须重新做 WFN restart 验证（见 §5）与四项收敛检查（见 `Phase24_UPA_Neutral_DFT优化报告.md`）。

---

## 5. WFN restart 验证（本阶段唯一新增的**真实实验**）

### 5.1 实验设计

6 原子水二聚体，CP2K 2026.2，300 Ry，本地 WSL1。六次真实运行：

| 运行 | exit | SCF 步数 | 结果 |
|---|---:|---:|---|
| write（ATOMIC 猜测，写 WFN） | 0 | 11 | 产出 5636 字节 WFN |
| ok（匹配 WFN 名） | 0 | **1** | 真实读取 |
| missing（无 WFN 文件） | 0 | 11 | 回退 ATOMIC |
| wrongname（文件名不匹配 PROJECT） | 0 | 11 | 回退 ATOMIC |
| corrupt（截断 WFN，未捕获 stderr） | 2 | — | 停在 SCF 前 |
| corruptb（同损坏 WFN + 捕获 stderr） | 2 | — | `Unformatted file structure has been corrupted` |

### 5.2 得到的判据（不是猜的）

成功读取需要**同时**满足：

1. 输入含 `SCF_GUESS RESTART`；
2. 输出含 `Density guess: RESTART`；
3. 输出**不含** `User requested to restart the`（文件不存在警告）；
4. 输出**不含** `Calculation continues using ATOMIC GUESS`；
5. `SCF run converged` 出现；
6. `PROGRAM ENDED` 且 exit 0。

SCF 步数（1 vs 11）作为旁证记录，但不作为判据（依赖体系）。

失败分类：`RESTART_FELL_BACK_TO_ATOMIC`、`RESTART_FILE_CORRUPTED`（需 stderr）、`RESTART_READ_FAILED_INCOMPLETE`、`RESTART_NOT_REQUESTED`。

### 5.3 证据位置

* 原始输入/输出/exit code/stderr：`03_UPA分子研究/Phase24_UPA_QM/wfn_restart_probe/`
* 环境与逐文件 SHA：`…/probe_manifest.json`
* 分类自测：`03_UPA分子研究/Phase24_UPA_QM/wfn_parser_selftest.json`（`status=PASS`，6/6）

### 5.4 边界

* 这**只**证明解析器正确（`WFN_PARSER_VERIFIED_LOCAL`）；
* `WFN_UPA_VERIFIED` 仍为 **false**：需要 46 原子 UPA 阶段的真实成功读取 + 复制到新 PROJECT 名；
* 6 原子成功**不能**替代 UPA 验证。

---

## 6. 当前状态表

| 项目 | 状态 |
|---|---|
| 筛选输入 | **未生成**（无 cutoff QC） |
| 筛选运行 | `NOT_RUN` |
| 选择结果 | `null` |
| 续算输入 | 未生成 |
| UPA WFN 读取验证 | **未验证**（解析器已验证） |
| 四项收敛几何 | **不存在** |
| 门控 B | `PARTIAL` |

---

## 7. 不能得出的结论

* 哪个优化器最好：**无数据**；
* 20 步筛选能否收敛：**未知**；
* UPA 的 WFN 能否被读取：**未知**（仅水二聚体验证了判据）；
* 任何「筛选完成」「续算完成」「几何收敛」的表述都不成立。
