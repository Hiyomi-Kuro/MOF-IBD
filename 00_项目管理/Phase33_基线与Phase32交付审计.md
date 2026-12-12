# Phase 33 基线与 Phase 32 交付审计

- 阶段：Phase 33（2026-12-12 启动，2026-12-13 完成）
- 阶段代号：`RCBD_STATISTICAL_VALIDATION_AND_STAGE1_READINESS`
- 审计性质：只读 Git/文件核验 + 活动文档状态核对 + 独立重跑测试；不修改 Phase 32 历史报告、不修改任何历史 SHA 台账
- 结论先行：**Phase 31 发布提交仍是 `7a63176`；Phase 32 的 12 个交付文件在 Phase 33 修改前 6/6 新增 + 6/6 修改全部一致；Phase 32 的 978 项基线（976 通过、2 跳过）已被独立重跑复现；Phase 33 没有新增任何真实实验输入。**
- 本阶段实验数据：**0 条**；远程作业：**0**；真实 QM 数据：**0**；购买试剂/供应商联系：**0**

## 1. Git 基线

### 1.1 实际状态

| 项目 | 值 |
|---|---|
| `git rev-parse HEAD` | `7a63176308c0775e765c8177d5855926b33fb4c5` |
| `git rev-parse origin/main` | 同 HEAD |
| `git ls-remote origin refs/heads/main` | 同 HEAD |
| 分支 | `main`，跟踪 `origin/main`，无 ahead/behind |
| 最近提交 | `7a63176` → `d42c2ff` → `0996f35` → `a897056` → `4148272` |
| Phase 32 工作区状态 | Phase 32 交付仍在工作区，**未 commit/push**；Phase 33 在其上继续，不覆盖、不 reset、不 clean、不 rebase |
| 受保护未跟踪树 | `02_GitHub工具/third_party/zeopp-lsmo/source/`，未移动、未删除、未修改 |
| 远程 SHA 是否变化 | 否；仍为 `7a63176`，与 Phase 32 记录一致 |

### 1.2 三个基线身份

| 身份 | SHA | 含义 |
|---|---|---|
| Phase 31 执行基线 | `d42c2ffb14e65160a0c8ad01c0332401c73547d4` | Phase 31 开始时的 `origin/main`（Phase 30 发布提交） |
| Phase 31 发布提交 / Phase 32/33 实际基线 | `7a63176308c0775e765c8177d5855926b33fb4c5` | 当前 HEAD；Phase 32 交付尚未提交 |
| Phase 33 发布提交 | 无 | 本阶段不 commit、不 push |

`d42c2ff` 不能写成 Phase 32/33 的起点；`7a63176` 也不能写成 Phase 31 的执行基线。Phase 31 执行报告中的历史表述保持不改。

## 2. Phase 32 交付核验

### 2.1 文件与 SHA

在 Phase 33 做任何修改前，对 Phase 32 两份台账逐文件重算 SHA-256：

```text
Phase32_新增文件SHA256.csv   rows=6  ok=6  bad=0
Phase32_修改文件SHA256.csv   rows=6  ok=6  bad=0
```

| 台账 | 文件 | Phase 32 记录 |
|---|---|---|
| 新增 | `99_执行报告/Phase32_执行报告.md` | 15937 B |
| 新增 | `00_项目管理/Phase32_基线与Phase31交付审计.md` | 6974 B |
| 新增 | `08_实验研究设计/Phase32_区组设计与样本量方法学审计.md` | 33372 B |
| 新增 | `08_实验研究设计/Phase32_先导实验与正式Stage1统计衔接方案.md` | 11218 B |
| 新增 | `08_实验研究设计/V9r2_Stage1统计设计修订草案_DRAFT_PENDING_APPROVAL.md` | 12380 B |
| 新增 | `07_科研代码/tests/test_phase32_sample_size.py` | 12560 B |
| 修改 | `AGENTS.md`、`README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`08_实验研究设计/README.md` | 4 个活动文档 |
| 修改 | `07_科研代码/src/mof_ibd/sample_size.py`、`07_科研代码/scripts/upa_sample_size.py` | 2 个样本量实现 |

Phase 32 的 6 个新增文件在 Phase 33 中全部保持原字节；Phase 32 的两份台账本身不计入 12 个载荷。

### 2.2 Phase 31 历史快照复核

Phase 33 修改了 Phase 31 台账中的若干活动文件，因此**不能**用工作区重算 Phase 31。使用发布提交快照复核：

```text
git show 7a63176:<relative_path> | SHA-256
Phase31_新增文件SHA256.csv   rows=12  ok=12  bad=0
Phase31_修改文件SHA256.csv   rows=11  ok=11  bad=0
```

结论：Phase 31 发布态完整；Phase 33 没有改写 Phase 31 历史台账、执行报告或历史证据。

### 2.3 测试基线复现

| 检查 | 结果 |
|---|---|
| Phase 32 样本量测试 | **22/22 通过**（独立重跑） |
| Phase 31 样本量兼容测试 | **6/6 通过**（独立重跑） |
| Phase 31 数据契约测试 | 通过（独立重跑） |
| Phase 32 全量基线 | **978 项（976 通过、2 跳过、0 失败）**；用“排除 Phase 33 新测试模块”的独立 runner 重跑复现 |
| Phase 33 全量 | **993 项（991 通过、2 跳过、0 失败）**；= 978 + 15 项 Phase 33 新测试 |
| 跳过项 | 2 项历史环境跳过（workbook 导出比较、其他历史环境项），不是失败 |

### 2.4 Phase 32 交付的边界

Phase 32 的核心结论仍然成立：

1. V8 在“每区组每组 1 瓶”的解释下是 RCBD（B=3、U=1）。
2. Phase 31 `units_for_effect` 不适用于共享区组；B=3 时 t 校正是主导误差。
3. 区组×处理交互会限制分辨力；增加区组通常比增加批内单位更有效。
4. 真实 CV/Δ/交互 SD/最终 n 仍为空；Stage 1 仍 `STAGE1_NOT_RELEASED`。

Phase 33 对 Phase 32 的**增量修正**（不重写 Phase 32 报告）：

| 项目 | Phase 32 | Phase 33 审计结果 |
|---|---|---|
| 功效标签 | `POWER_TARGET_MET` 直接来自 `(t_α+t_β)·SE` 近似 | 该标签只是近似筛选；新增 `exact_power_at_target`、`power_target_certified`、`status_exact`。B=3、U=5、df=2 时精确功效 0.7799 < 0.80，**不得据此冻结 n** |
| 单组均值方差 | `Var(mean)=σ_block²/B+σ_unit²/(BU)` | 完整 RCBD 单组均值还应包含 `σ_int²/B`；`variance_of_blocked_mean` 已新增可选 `cv_interaction`，默认 0 保持旧结果 |
| 合并批内误差 + 交互 | 允许计算并用于演示 Type I 膨胀 | 该组合内部矛盾（合并误差假设无交互）；新增 `assumption_violation`，强制 `power_target_certified=False`，`status_exact=ASSUMPTION_VIOLATION_...` |
| 整数输入 | `int(2.9)=2` 静默截断 | 非整数输入失败关闭 |
| U=1 语义 | 文档写“同时给两个分量会 double-count” | 更正：两个分量之和才是可识别残差；只有把同一个联合估计重复填两次才是 double-count |

这些修正均保留旧接口与旧数值路径；Phase 32 的历史报告和 SHA 台账不改写。

## 3. 真实输入审计

重新检查 Phase 32 发布后是否新增：

- UPA API/CoA/批号/含量基准/游离碱当量；
- 三材料实际批次、PXRD/BET/含水/残溶/元素/配体原始文件；
- HPLC/LC-MS/ICP 方法、LOD/LOQ、回收与稳定性原始文件；
- 方法/材料/统计/项目负责人签字；
- 湿实验授权、试剂采购、供应商联系；
- 目标 HPC 调度器、allocation、CP2K 或远程授权。

**结论：没有新增真实输入。** 因此：

```text
A UPA 原料身份与 CoA        PENDING_USER_INPUT
B 分析方法验证              PENDING_METHOD_VALIDATION
C 共同溶剂及母体稳定性       DESIGN_ONLY
D 三材料实际批次放行         PENDING_MATERIAL_BATCH
E 滤膜/器皿/提取回收         PENDING_METHOD_VALIDATION
F 软件与真实数据契约状态     PARTIAL
G Stage 1 放行              STAGE1_NOT_RELEASED
H/I Stage 2/3               NOT_RUN
J HPC 计算路线              BLOCKED_EXTERNAL_PREREQUISITE
总体                        PREPARATION_ONLY
实验数据                    0 条
```

## 4. Phase 33 允许与禁止

允许：

- 读取全部设计、代码、测试、历史报告与 Git 快照；
- 修改活动文档 `AGENTS.md`、`README.md`、导航、`08_实验研究设计/README.md`；
- 对 `sample_size.py`、`upa_sample_size.py` 做最小统计修正并新增 Phase 33 测试；
- 在 `.tmp/runs/2026-12-12/phase33/` 写模拟、日志与临时脚本。

禁止（本阶段已遵守）：

- `git reset`、`git clean`、`git checkout` 覆盖、`git rebase`、force push、commit/push；
- 覆盖 Phase 32 未提交工作；
- 移动/删除/修改受保护 Zeo++ 源码树；
- 修改 Phase 31/32 历史报告与历史 SHA 台账；
- 重建或修改任何 HPC submission bundle；
- 提交远程 HPC 作业或运行本机替代 DFT/QM；
- 启动湿实验、购买试剂、联系供应商、代替任何负责人签字；
- 把模拟 CV/Δ/n 写成真实预试结果或最终样本量。
