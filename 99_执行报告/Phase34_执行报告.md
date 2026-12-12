# Phase 34 执行报告

- 阶段：Phase 34（2026-12-13）
- 阶段代号：`REAL_INPUT_EVIDENCE_INTAKE_AND_STAGE1_RELEASE_READINESS`
- 主报告入口：本文件
- 配套文件：
  - `00_项目管理/Phase34_基线与Phase33发布核验.md`
  - `08_实验研究设计/Phase34_真实输入盘点与Stage1解阻报告.md`
  - `08_实验研究设计/Phase34_A1-A8证据接收登记表.csv`
  - `00_项目管理/Phase34_新增文件SHA256.csv`
  - `00_项目管理/Phase34_修改文件SHA256.csv`

## 1. 结论摘要

1. **Git 基线正确**：`HEAD = origin/main = 远程 main = cde9360e9b304522758d01c49c15e85343701d10`，父提交 `7a63176`；Phase 32/33 交付已正式发布，25 个文件（19 新增、6 修改、0 删除）。
2. **历史 SHA 全部一致**：Phase 31 发布快照 23/23；Phase 32 新增 6/6、修改旧值→Phase 31 快照 6/6、新值→Phase 33 `old_sha256_phase32` 6/6；Phase 33 新增 9/9、修改 6/6；工作区 38 个台账路径与 `cde9360` 逐字节一致（Phase 34 改代码前）。
3. **真实实验输入仍为 0**：全工作区无 CoA、无方法原始数据、无材料批次表征、无回收记录、无真实 Bundle、无签字授权。仅 4 个结构来源原件（3 CCDC CIF + 1 RSC ZIP）和 53 篇文献。
4. **A1–A8 为 0/8**；Stage 1 保持 `STAGE1_NOT_RELEASED`；总体 `PREPARATION_ONLY`。
5. **软件只做最小修复**：修复 1 个可复现的失败关闭缺陷（回收校正 ID 被静默忽略），新增 3 项回归测试；记录 1 个枚举契约缺口但不擅自改语义。
6. **测试 996 项（994 通过、2 跳过）**；portability 11 PASS / 0 FAIL；导航 648 链接 0 issue。

## 2. Git 与交付核验

### 2.1 基线

| 检查 | 结果 |
|---|---|
| `git rev-parse HEAD` | `cde9360e9b304522758d01c49c15e85343701d10` |
| `git rev-parse origin/main` | 同 HEAD |
| `git ls-remote origin refs/heads/main` | 同 HEAD |
| 分支状态 | `main...origin/main`，无 ahead/behind |
| 起始工作区 | 除受保护 Zeo++ 源码树外无未提交改动 |
| Phase 34 修改前工作区 | 38 个历史台账路径全部与 `cde9360` 一致 |

Phase 34 未执行 `pull`、`reset`、`clean`、破坏性 checkout、rebase、commit 或 push。

### 2.2 发布提交

- `cde9360` 变更 25 个文件：19 新增 / 6 修改 / 0 删除，+5019 / −49。
- 19 个新增文件覆盖 Phase 32/33 两份执行报告、基线审计、统计审计、决策登记、先导方案、SAP/V9r2/V9r3、字段清单、两份样本量实现、两个测试模块。
- 6 个修改文件为 `AGENTS.md`、`README.md`、导航、`08_实验研究设计/README.md`、`sample_size.py`、`upa_sample_size.py`。
- Phase 32/33 报告中的“交付在工作区、未 commit/push”是执行时点历史记录，保持不改；其交付已由 `cde9360` 发布。

### 2.3 历史 SHA

```text
Phase31 新增 12/12 + 修改 11/11 @7a63176
Phase32 新增 6/6 @cde9360；修改 old_sha256_phase31 6/6；new->Phase33 old 6/6
Phase33 新增 9/9 + 修改 6/6 @cde9360
工作区 38 个路径 vs cde9360：0 差异（Phase 34 改代码前）
```

历史台账未重写。Phase 34 对 `experiment_bundle.py` 的修改以旧/新 SHA 单独登记。

## 3. A1–A8 实际状态

| 编号 | 要求 | 实际找到的证据 | 状态 |
|---|---|---|---|
| A1 | UPA API 身份与 CoA | 无 CoA、无批号、无形态/含量基准 | `PENDING_USER_INPUT` |
| A2 | 方法 M01–M09 | 仅文献起点与验证计划；无原始序列/验证数据/签字 | `PENDING_METHOD_VALIDATION`；方法 `METHOD_DEVELOPMENT_PENDING` |
| A3 | 共同溶剂与母体稳定性 | 仅七类损失判别设计；无实测 | `DESIGN_ONLY` |
| A4 | 三材料真实批次 | 无实际批次；有 3 个 CCDC CIF 与 1 个 RSC ZIP（结构来源，非批次） | `PENDING_MATERIAL_BATCH` |
| A5 | 全过程回收 | 仅空白模板与合成夹具；无实测/批准 | `PENDING_METHOD_VALIDATION` |
| A6 | Bundle 1.2 真实契约 | 软件契约可用；无真实 Bundle；合成夹具通过 | `PARTIAL` |
| A7 | 统计设计与 SAP | C-01/C-02/D30/S-01–S-07 全部待批；真实 CV/Δ 为空；SAP 为草案 | `PENDING_DESIGN_APPROVAL` |
| A8 | 授权与安全 | 无四人签字、无湿实验授权、无安全/培训/伦理记录 | `PENDING_USER_INPUT` |

**满足 0/8。** 逐项证据、SHA 与补件要求见 `Phase34_A1-A8证据接收登记表.csv` 与真实输入盘点报告。

## 4. 真实输入数量

| 类别 | 数量 | 说明 |
|---|---:|---|
| 真实实验数据行 | **0** | 无任何仪器原始记录或测量值 |
| 真实 Bundle 1.2 | **0** | 只有空白模板、旧空模板与合成夹具 |
| 已放行材料批次 | **0** | 三种材料均无 `material_batch_id` |
| 已验证分析方法 | **0** | 14 项色谱要素未定义 |
| 回收校正记录 | **0** | 无 `VALIDATED` 原始记录 |
| 负责人签字/授权 | **0** | 全部签字栏空白 |
| 真实结构来源原件 | 4 | 3 CCDC CIF + 1 RSC ZIP，已计算 SHA |
| 文献 PDF | 53 | `01_科研文献/`，非本项目实验输入 |
| 仪器原生格式文件 | 0 | 无 `.raw/.wiff/.cdf/.spc/.xy` |

四个 XLSX 中，3 个是 `08_实验研究设计/` 的空白/计划模板（数值单元格 0），1 个是文献数据库。不存在“已填但未登记”的实验工作簿。

## 5. 先导实验准备

| 臂 | 可执行性 | 缺失前置 |
|---|---|---|
| P0 FREE-UPA | 否 | A1 CoA、A2 方法、实验室授权 |
| P1 滤膜/器皿回收 | 否 | A2 方法、A5 方案、授权 |
| P2 空白材料 | 否 | A4 批次、A2 方法、授权 |
| P3 方差分量 | 否 | 无先导数据；需 B≥4 或 U≥2 |
| P4 载量目标 | 否 | 已验证固相提取、A4 批次 |
| P5 测量 CV | 否 | 已验证方法、重复进样 |

真实先导数据 0 条，因此不能估计 `CV_unit`、配对差值 SD、`CV_interaction`、`CV_meas`；也不讨论正式 n。B=3 时配对 df=2，即使有数据也极不稳定；U=1 时单位误差与交互不可分离。

## 6. 软件变更

### 6.1 已修复：F34-SW-01

- **缺陷**：测量行只声明 `recovery_correction_id`、未提供结构化 `recovery_correction` 时，Bundle 仍被接受；输出保留校正 ID，但数值未校正（`recovery_correction_count=0`、`raw_measured_value` 为空）。
- **影响**：真实数据若按 Phase 33 字段清单只填 ID，会得到“声称已校正”的未校正结果，属于失败开放。
- **修复**：`_apply_recovery_correction` 增加两条失败关闭：
  1. 有 ID 无对象 → 拒绝；
  2. ID 与对象 `correction_id` 不一致 → 拒绝。
- **文件**：`07_科研代码/src/mof_ibd/experiment_bundle.py`
- **SHA**：旧 `d681ee4b…ea9813`（57603 B）→ 新 `57eeeb63…349bdac`（58367 B）
- **测试**：`07_科研代码/tests/test_phase34_recovery_contract.py`（3 项）全部通过；既有数据契约 73 项与全量 996 项通过。

### 6.2 已记录未改：F34-SW-02

- `correction_type` 代码仅接受 `EXTRACTION_RECOVERY`，字段清单允许 `FILTER_RECOVERY`/`VESSEL_RECOVERY`。
- 复现：注册 `FILTER_RECOVERY` 被拒绝。
- 未改原因：是否允许滤膜/器皿回收作为行级校正及其范围，属于方法/统计负责人科学决定，不在本阶段擅自扩展。
- 状态：`OPEN_CONTRACT_GAP`，列入 Phase 35 决策。

### 6.3 文档差异

52 字段清单与 Bundle 1.2 有 12 处名称/位置差异、4 个缺失字段、2 个规则差异（详见真实输入盘点报告 §3）。真实导入以 `Bundle1.2_空白字段模板_不可直接导入.json` 与验证器为准；Phase 33 历史文件不改。

## 7. 测试与验收

| 检查 | 结果 |
|---|---|
| 全量 `unittest` | **996 项（994 通过、2 跳过、0 失败）** |
| Phase 33 基线 | 993 项已复现；Phase 34 新增 3 项 |
| `check_portability.py` | `PASS=11 WARN=0 FAIL=0`，退出码 0 |
| `validate_workspace_navigation.py` | 648 链接、0 issue、6 个 `.tmp` 历史 WARN，退出码 0 |
| SHA 核验脚本 | `TOTAL_BAD=0` |
| 受保护 Zeo++ 树 | 未移动、未删除、未修改 |
| 远程 HPC 作业 | 0 |
| 试剂/供应商/湿实验 | 0 |

测试通过不等于方法验证、统计批准或 Stage 1 放行。

## 8. Stage 1 放行结论

```text
A1 = PENDING_USER_INPUT
A2 = PENDING_METHOD_VALIDATION
A3 = DESIGN_ONLY
A4 = PENDING_MATERIAL_BATCH
A5 = PENDING_METHOD_VALIDATION
A6 = PARTIAL
A7 = PENDING_DESIGN_APPROVAL
A8 = PENDING_USER_INPUT
满足 = 0/8
STAGE1_RELEASE = STAGE1_NOT_RELEASED
HPC = BLOCKED_EXTERNAL_PREREQUISITE
OVERALL = PREPARATION_ONLY
REAL_EXPERIMENT_DATA = 0
```

本阶段没有把任何准备活动写成实验开始，也没有把测试通过写成方法或统计批准。

## 9. Phase 35 建议

**建议方向：`REAL_INPUT_INTAKE_AND_METHOD_BATCH_UNBLOCK`（以用户补件为主，不新增统计功能）。**

1. **第一优先：A1 + A4 实物/文件补件**。收到 UPA CoA 与至少一个材料批次表征后，建立 `Phase35_真实输入接收账本`，逐文件登记 SHA、来源、批号、负责人；不做任何数据解释。
2. **第二优先：A2 方法开发启动**。由方法负责人冻结 14 项色谱要素与接受标准，跑标准品/空白/基质/回收预试；Phase 35 只记录方案与原始文件，不把开发数据当验证通过。
3. **A6 契约收口**。由方法/统计负责人决定 F34-SW-02：扩 `correction_type` 枚举，或把设计文档收窄为仅提取回收；同时决定 `randomization_seed`、`feed_lod`、`blank_result`、`spike_recovery` 的旁车记录规范。决定后再写代码与测试。
4. **A5 回收预试**。在 A1/A2/A4 就绪后执行 P0/P1；只有 `VALIDATED` 且带原始 SHA 的校正才能进 Bundle。
5. **A7 仍等待真实先导方差**。Phase 35 不计算“最终 n”；若先导数据到位，只做方差分量点估计+df/区间与保守上限，并明确 U=1 不可识别交互。
6. **A8 授权包**。准备四人签字页、安全/废弃物/培训/伦理清单，但不代签。
7. **不推进**：HPC 解阻、远程作业、湿实验启动、历史证据改写、为增加测试而重构。

Phase 35 的完成标准应是“真实文件进入账本并可追溯”，而不是新增文档数量或测试数量。
