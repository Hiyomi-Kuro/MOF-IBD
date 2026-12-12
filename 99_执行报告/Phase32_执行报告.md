# Phase 32 执行报告

- 阶段：Phase 32（2026-12-12）
- 阶段代号：`BLOCK_DESIGN_AND_SAMPLE_SIZE_MODEL_VALIDATION`
- 唯一基线：`7a63176308c0775e765c8177d5855926b33fb4c5`（Phase 31 发布提交，`origin/main`）
- Phase 31 执行基线（历史）：`d42c2ffb14e65160a0c8ad01c0332401c73547d4`（Phase 30 发布提交）
- 实验侧：`PREPARATION_ONLY`
- 计算侧：`BLOCKED_EXTERNAL_PREREQUISITE`（本阶段未触碰 HPC 路线）
- **实验数据：0 条；远程作业：0；真实 QM 数据：0；购买试剂：0；供应商联系：0**

## 1. 一句话结论

Phase 32 独立审计了 V8/V9r1 的统计层级与 Phase 31 样本量模型：**V8 Stage 1 是随机化完整区组设计（RCBD，B=3、U=1），而 Phase 31 的 `units_for_effect` 把两组当独立、忽略共享区组主效应抵消、忽略小样本 t 与交互，不能直接用于冻结 n。** 本阶段新增了显式的 RCBD 样本量接口、t 分位数、三个误差项、Bonferroni 与材料批次失败关闭，并建立独立先导与 Stage 1 的统计衔接方案和 V9r2 统计设计草案。**真实预试 CV、Δ、交互 SD 与最终 n 仍为空；Stage 1 仍 `STAGE1_NOT_RELEASED`。**

## 2. P0｜Git 基线与 Phase 31 交付核验

| 项目 | 结果 |
|---|---|
| `git rev-parse HEAD` | `7a63176308c0775e765c8177d5855926b33fb4c5` |
| `git rev-parse origin/main` | 同 HEAD |
| 分支 | `main`，跟踪 `origin/main`，无 ahead/behind |
| 工作区 | 仅 `?? 02_GitHub工具/third_party/zeopp-lsmo/source/`（受保护） |
| 最近提交 | `7a63176` → `d42c2ff` → `0996f35` → `a897056` → `4148272` |
| Phase 31 新增 SHA | 12/12 一致（Phase 32 修改前） |
| Phase 31 修改 SHA | 11/11 一致（Phase 32 修改前） |
| Phase 31 台账计数 | 12 新增 + 11 修改；两份台账本身不计入载荷 |
| 未提交用户修改 | 无（除受保护 Zeo++） |
| Phase 31 发布后新增真实输入 | 无 |

详见 `00_项目管理/Phase32_基线与Phase31交付审计.md`。

**基线身份**：`7a63176` 是 Phase 31 发布提交，也是 Phase 32 实际执行基线；`d42c2ff` 是 Phase 31 执行基线/Phase 30 发布提交。二者不可混用。

## 3. P1｜统计层级与区组设计

### 3.1 五层以上单位

| 层级 | 字段 | 统计意义 | 是否 n |
|---|---|---|---|
| 材料 | `material` | 固定处理因素 | 否 |
| 材料独立批次 | `material_batch_id` | 供应商/独立合成批次 | 仅 B 方案随机效应 |
| 工艺区组 | `batch_id` | 一次工艺运行/统计区组 | 否 |
| 独立制备单位 | `independent_unit_id` | 一次独立称量 + 独立载药 | **是** |
| 物理样品 | `sample_id` | 取样容器 | 否 |
| 分相 | `fraction_id` | 上清/洗液/固相/冲洗 | 否 |
| 技术进样 | `technical_replicate_id` | 同一分相重复进样 | 否 |
| 时间点 | `timepoint_id` | 单位上的重复测量 | 否 |

### 3.2 V8/V9r1 的设计判定

- V8：“3 个随机化工艺区组；每组共 3 瓶独立制备工艺重复，每区组各 1 瓶”；每种材料最多 1 个批次；区组内随机化种子 `20261024`。
- 在“每个区组含全部组、每组每区组 1 瓶”的解释下：**RCBD，B=3，k=10（V9r1 加载量匹配后 k=13），U=1**。
- 3 瓶是 3 个区组中的独立制备单位，**不是 3 个材料批次**。

### 3.3 未冻结的设计冲突

| 编号 | 冲突 | 状态 |
|---|---|---|
| C-01 | V8 明确 U=1（每区组 1 瓶）；V9r1 写“每材料/组至少 2–3 个 independent_unit_id”，可读成 U≥2 | `PENDING_DESIGN_APPROVAL` |
| C-02 | 三材料是否在同一区组内一起处理（共享区组）未逐字冻结 | `PENDING_DESIGN_APPROVAL` |
| C-03 | `batch_id`（工艺区组）与 `material_batch_id`（材料批次）语义不得混用 | 已在文档/CLI 标注 |
| C-04 | 名义比物理混合 vs 载量匹配物理混合 | `PENDING_DESIGN_APPROVAL` |
| C-05 | 同一单位跨时间点重复取样 | Stage 1 主要终点固定单一时间点；跨时间点需混合模型 |
| C-06 | B=3、U=1 时交互与残差不可分 | 预试需至少一个 U≥2 的区组 |

## 4. P2｜Phase 31 样本量模型审计

### 4.1 公式与层级

Phase 31：

```text
Var(mean) = CV_between² / n_batches + CV_within² / (n_batches × n_units)
```

- 对**单组均值**在平衡两水平模型下代数正确；
- `n_batches` 同时被当“材料批次”和“工艺区组”，语义不清；
- `units_for_effect` 使用 `2 × Var(mean)`，即两个**独立**组；RCBD 中共享区组主效应应在差值中抵消；
- 未包含区组×组交互、多重比较、材料批次方差；
- 使用正态近似，未处理小样本 t。

### 4.2 关键数值（SYNTHETIC_TEST_ONLY）

统一 `CV_unit=0.10`、`Δ=0.20`、`α=0.05`、`power=0.80`、`k=7`：

| 设计 | 结果 |
|---|---|
| B=3, U=1, 配对 t | 可检出 0.4379；需 U=5（15 单位/组） |
| B=6, U=1, 配对 t | 可检出 0.2015；模拟把握度 0.798 |
| B=6, U=1, 正态近似 | 可检出 0.1617；会返回 U=1（低估） |
| B=3, U=1, 独立组（σ_block=0.10） | 可检出 0.3235；配对 t 为 0.4379 |
| B=3, U=5, 配对 t | 可检出 0.1958；模拟 0.778 |
| B=3, 交互 CV=0.05 | 不可达；下限 0.2190 |
| B=6, U=2, 交互 CV=0.05 | 可检出 0.1745；模拟 0.884 |
| B=8, U=1, 交互 CV=0.05 | 可检出 0.1823 |
| B=3, 5 个对比 Bonferroni | U=21（63 单位/组） |
| B=6, 差值 95% CI 半宽 0.10 | U=3；实际 0.0857 |

**结论**：Phase 31 的 `units_for_effect` 不能直接用于 V9r1 的 RCBD；B=3 时小样本 t 校正是主导误差，正态近似会严重低估 n。

### 4.3 误差项

| 误差项 | df | 适用 | 风险 |
|---|---:|---|---|
| 配对区组差值 | B−1 | 共享区组、单一预声明对比 | B=3 时几乎无分辨力 |
| 合并批内 | k·B·(U−1) | U≥2 且无交互 | 有交互时 Type I 膨胀 |
| 区组×组交互作误差 | (B−1)(k−1) | U=1、完整组×区组表 | 交互大时把握度下降 |

模拟 Type I（名义 0.05）：配对 0.0518；忽略区组 Welch 0.0123（保守）；合并批内 + 交互 0.1175（膨胀）；交互作误差 0.0540。

## 5. P3｜独立数学与模拟验证

| 检查 | 结果 |
|---|---|
| `Var(group mean)` 公式 vs 模拟（B=5, U=3） | 0.0026575 vs 0.0026667，相对误差 0.34% |
| `Var(paired difference)` 公式 vs 模拟 | 0.0013304 vs 0.0013333，相对误差 0.22% |
| t 分位数 vs 公开表 | t₀.₉₇₅,₂=4.30265、t₀.₉₇₅,₁₂=2.17881、t₀.₈₀,₂=1.06066 等，误差 <1e-4 |
| 配对 t 阈值模拟 | B=6, U=1：0.798（目标 0.80） |
| B=3, U=5 模拟 | 0.778（近似略低，提示小 df 误差） |
| 合并误差 + 交互 Type I | 0.109–0.1175（名义 0.05） |

模拟为 `SYNTHETIC_TEST_ONLY`，固定种子，输出在 `.tmp/runs/2026-12-12/phase32/`。**不是预试 CV，不是正式把握度证明。**

## 6. P4｜D30-01 至 D30-04

| 决策 | Phase 32 结论 | 状态 |
|---|---|---|
| D30-01 | A 只能支持该材料批次内工艺重复性，不能推断批间；B 才能研究材料批次间方差，需嵌套/裂区模型 | `PENDING_DESIGN_APPROVAL` |
| D30-02 | 载量匹配臂必须匹配实测固相 UPA，目标来自独立先导并在主实验前冻结；否则限缩结论 | `PENDING_DESIGN_APPROVAL` |
| D30-03 | 统一洗涤/分离是区组可比性前提；任何材料特异改动使该材料退出跨材料主要 family | `PENDING_DESIGN_APPROVAL` |
| D30-04 | 冻结 n 需 9 项前提：终点、Δ、真实 CV、C-01、C-02、误差项、family、批次范围、签字；当前 0 项满足 | `PENDING_DESIGN_APPROVAL` |

## 7. P5｜先导与 Stage 1 衔接

- 先导是独立研究，默认不并入正式主分析；
- 最小结构：P0 FREE-UPA、P1 滤膜/器皿、P2 空白材料、P3 方差分量（至少一个 U≥2 区组）、P4 载量目标（若采用）、P5 分析测量 CV；
- 方差分量用预先声明的 ANOVA/混合模型；`CV_unit` 是聚合后单位水平，不是进样 CV；
- 先导必须使用真实材料/方法/记录；合成数据不得替代；
- 复用 Phase 30 R1–R6，不重复造表；
- 当前启动前置 8 项全部未满足，未启动湿实验。

## 8. P6｜软件修改

### 8.1 修改文件

| 文件 | 变更 |
|---|---|
| `07_科研代码/src/mof_ibd/sample_size.py` | 新增 `units_for_blocked_effect`、`units_for_blocked_precision`、`blocked_difference_se`、`blocked_degrees_of_freedom`、t 分位数；三个误差项；Bonferroni；材料批次失败关闭；旧 API 标注 `INDEPENDENT_GROUPS` |
| `07_科研代码/scripts/upa_sample_size.py` | 新增 `--design`、`--n-blocks`、`--n-groups`、`--units-per-block`、`--cv-interaction`、`--n-comparisons`、`--n-material-batches`、`--error-term`；alpha/power 来源标注 |
| `07_科研代码/tests/test_phase32_sample_size.py` | 新增 22 项测试 |

### 8.2 未修改

- `quality_balance.py` 的数据契约与独立单位定义未改；
- Bundle 1.2、`experiment_bundle.py`、质量平衡模板未改；
- Phase 31 历史报告与历史 SHA 清单未改；
- HPC submission bundle 未改、未重建。

### 8.3 适用边界

- 一个材料批次；
- 平衡共享区组；
- 连续近似正态指标；
- 无缺失、无时间重复推断；
- 主对比预声明；
- 超出边界失败关闭或另建模型。

## 9. P7｜交付物

| 交付物 | 路径 | 状态 |
|---|---|---|
| 本报告 | `99_执行报告/Phase32_执行报告.md` | 新增 |
| 基线与 Phase 31 交付审计 | `00_项目管理/Phase32_基线与Phase31交付审计.md` | 新增 |
| 区组设计与样本量方法学审计 | `08_实验研究设计/Phase32_区组设计与样本量方法学审计.md` | 新增 |
| 先导与 Stage 1 统计衔接 | `08_实验研究设计/Phase32_先导实验与正式Stage1统计衔接方案.md` | 新增 |
| V9r2 统计设计草案 | `08_实验研究设计/V9r2_Stage1统计设计修订草案_DRAFT_PENDING_APPROVAL.md` | 新增（未签核） |
| Phase 32 测试 | `07_科研代码/tests/test_phase32_sample_size.py` | 新增 22 项 |
| 新增/修改 SHA | `00_项目管理/Phase32_新增文件SHA256.csv`、`Phase32_修改文件SHA256.csv` | 新增 |

同步更新（不重写历史）：`AGENTS.md`、`README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`08_实验研究设计/README.md`。

## 10. P8｜质量验收

| 检查 | 结果 |
|---|---|
| Phase 32 样本量测试 | **22 项通过**，1.59 s |
| Phase 31 样本量测试（兼容） | 6 项通过 |
| 全量 unittest | **978 项（976 通过、2 跳过、0 失败）**，95.4 s |
| Phase 31 SHA 复核（修改前） | 12/12 + 11/11 一致；Phase 32 修改后 6 条预期差异，历史台账不改写 |
| Phase 32 SHA 复核 | 6/6 新增、6/6 修改一致 |
| portability | `PASS=11 WARN=0 FAIL=0`（358 个受维护代码/活动文档） |
| workspace navigation | **613 链接、0 issue**；6 条 `.tmp` 历史归档 warning（允许项） |
| 远程作业 | 0 |
| 湿实验 | 0 |
| 历史 SHA 清单 | 未改写 |

Phase 31 基线 956 项（954 通过、2 跳过）；Phase 32 新增 22 项，合计 978 项。2 项跳过为历史环境跳过，不是失败。

## 11. 门控（如实）

```text
A UPA 原料身份与 CoA        PENDING_USER_INPUT
B 分析方法验证              PENDING_METHOD_VALIDATION
C 共同溶剂及母体稳定性       DESIGN_ONLY
D 三材料实际批次放行         PENDING_MATERIAL_BATCH
E 滤膜/器皿/提取回收         PENDING_METHOD_VALIDATION
F 软件与真实数据契约状态     PARTIAL（RCBD 模型已加固；真实数据未验证）
G Stage 1 放行              STAGE1_NOT_RELEASED
H Stage 2 放行              NOT_RUN
I Stage 3 放行              NOT_RUN
J HPC 计算路线解锁          BLOCKED_EXTERNAL_PREREQUISITE
总体：PREPARATION_ONLY（准备 GO；湿实验 NO-GO）
实验数据：0 条
```

## 12. 五个问题的回答

### 12.1 Phase 31 的样本量工具是否适用于 V9r1 的随机化区组设计？

**不直接适用。** `variance_of_mean` 对单组均值代数正确，但 `units_for_effect` 把两组当独立，忽略共享区组主效应抵消；使用正态近似，在 B=3 时严重低估 n；没有交互、多重比较、材料批次失败关闭；`n_batches` 语义容易被误用为材料批次。Phase 32 已新增 `RANDOMIZED_BLOCK` 模式，旧模式明确标注为独立组专用。

### 12.2 本项目应该采用什么统计模型？

若三材料共享区组：**RCBD + 区组内对比**，主分析用配对区组差值或混合模型（区组随机效应），误差项在 SAP 中预声明；若三材料不共享区组：独立组模型，区组/批次方差保留；若多材料批次：嵌套/裂区模型，本工具不支持。多组比较预先声明 3 个材料主要对比 + Holm；DL 与质量平衡为共同主要，采用分层 gate/合取。

### 12.3 是否需要修改现有样本量工具？

**需要，且已实施最小必要修改。** 新增 RCBD 效应/精度接口、t 分位数、三个误差项、Bonferroni、材料批次失败关闭；旧 API 保留并标注。适用边界：一个材料批次、平衡共享区组、连续近似正态、无缺失/无时间重复推断、主对比预声明。

### 12.4 正式 Stage 1 之前还需要哪些真实先导数据和负责人决策？

真实先导：无材料全流程回收、滤膜/器皿吸附、统一工艺可行性、区组内单位 SD、配对差值 SD、交互 SD、分析测量 CV、载量匹配目标（若采用）。负责人决策：C-01（U=1/U≥2）、C-02（是否共享区组）、主要终点与共同主要规则、Δ、主要 family 与多重比较、误差项、A/B 材料批次、D30-02/D30-03、统计/设计签字。

### 12.5 当前距离 Stage 1 正式放行还差哪些不可替代的条件？

1. UPA API 身份/CoA/批号/含量基准；
2. 分析方法第一层 M01–M09 全部 PASS + 方法负责人签字；
3. 共同溶剂与母体稳定性门；
4. 三材料实际批次及放行表征；
5. 滤膜/器皿/提取回收验证；
6. 真实数据契约验证；
7. 样本量与设计批准（D30-04 + SAP + 签字）；
8. 湿实验授权与实验室安全/伦理批准。

当前 0/8 满足 → `STAGE1_NOT_RELEASED`。

## 13. 中间产物与 `.tmp`

| 内容 | 去向 |
|---|---|
| 全量 unittest 日志 | `.tmp/runs/2026-12-12/phase32/unittest_full.log`（首跑）、`unittest_full_final.log`（最终） |
| 方差公式/把握度模拟 | `.tmp/runs/2026-12-12/phase32/verify_models.py`、`verify_design_power.py` |
| 模拟输出 | `.tmp/runs/2026-12-12/phase32/verification.json`、`design_power.json`、`power_grid.csv` |
| 临时调试脚本 | `.tmp/runs/2026-12-12/phase32/scratch1.py`、`scratch2.py`、`check_sha_phase31.py`、`verify_sha.py` |
| 测试产生的 `__pycache__` | `.tmp/runs/2026-12-12/phase32/pycache*/07_科研代码/...`（多批测试缓存，保留原相对层级） |
| portability/导航日志 | `.tmp/runs/2026-12-12/phase32/portability_final.log`、`navigation_final.log` |

未删除任何正式证据，未覆盖既有 `.tmp` 档案，未移动受保护 Zeo++ 源码树。

## 14. 明确禁止（Phase 32 追加）

1. 把本报告或审计文档的示例 CV/Δ/n 写成项目预试结果或最终样本量。
2. 把 B=3 的正态近似写成正式把握度证明。
3. 把 3 个工艺区组写成 3 个材料批次。
4. 把 1 个材料批次的重复制备写成批间重现性。
5. 把 `sd_between_batches` 当纯区组方差分量。
6. 把技术进样写成独立 n。
7. 在主要 family、Δ、误差项未冻结时冻结 n。
8. 在有交互时默认合并批内误差。
9. 用主实验结果事后调整载量匹配臂。
10. 把 D30-01…04 草案当已签核。
11. 把 22 项或 978 项测试通过写成统计模型科学批准或 Stage 1 放行。
12. 把 `.tmp` 模拟数据放进正式实验数据目录。
13. 修改 Phase 31 历史报告/历史 SHA 清单、重建 HPC bundle、提交远程作业。
