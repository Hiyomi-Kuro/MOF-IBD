# Phase 32 基线与 Phase 31 交付审计

- 阶段：Phase 32（2026-12-12）
- 阶段代号：`BLOCK_DESIGN_AND_SAMPLE_SIZE_MODEL_VALIDATION`
- 审计性质：只读 Git/文件核验 + 活动文档状态核对；不修改 Phase 31 历史报告与历史 SHA 清单
- 结论先行：**Phase 31 发布提交已存在，12/12 新增与 11/11 修改文件 SHA 完全一致；工作区仅有一个受保护的未跟踪 Zeo++ 源码树；Phase 32 的真实执行基线是 `7a63176`，不是 `d42c2ff`。**
- 本阶段实验数据：**0 条**；远程作业：**0**；真实 QM 数据：**0**

## 1. Git 基线

### 1.1 实际状态（2026-12-12）

| 项目 | 值 |
|---|---|
| `git rev-parse HEAD` | `7a63176308c0775e765c8177d5855926b33fb4c5` |
| `git rev-parse origin/main` | `7a63176308c0775e765c8177d5855926b33fb4c5` |
| 分支 | `main`，跟踪 `origin/main`，无 ahead/behind |
| 工作区 | `?? 02_GitHub工具/third_party/zeopp-lsmo/source/`（受保护，未移动） |
| 最近提交 | `7a63176` → `d42c2ff` → `0996f35` → `a897056` → `4148272` |
| 未提交用户修改 | 无（除受保护未跟踪源码树） |
| Phase 31 发布后新增用户输入 | 无 |

### 1.2 三个 SHA 的身份必须区分

| 身份 | SHA | 含义 |
|---|---|---|
| Phase 31 执行基线 | `d42c2ffb14e65160a0c8ad01c0332401c73547d4` | Phase 31 开始时 `origin/main`（Phase 30 发布提交） |
| Phase 31 发布提交 | `7a63176308c0775e765c8177d5855926b33fb4c5` | Phase 31 全部交付物提交后的提交，当前 HEAD |
| Phase 32 实际执行基线 | `7a63176308c0775e765c8177d5855926b33fb4c5` | 本阶段只读核验与修改的起点 |

**禁止混用**：`d42c2ff` 不能写成 Phase 32 的起点；`7a63176` 不能写成 Phase 31 的执行基线。Phase 31 执行报告中的基线陈述是历史事实，保持不改。

## 2. Phase 31 SHA 核验

### 2.1 计数

| 台账 | 数据行 | 说明 |
|---|---:|---|
| `00_项目管理/Phase31_新增文件SHA256.csv` | 12 | 新增交付物；台账本身不计入 |
| `00_项目管理/Phase31_修改文件SHA256.csv` | 11 | 修改交付物；含 `old_sha256_phase30`、`bytes`、`reason` |

### 2.2 逐文件重算结果

**核验时点：Phase 32 修改前**（Phase 32 修改后的预期差异见 §2.4）。对两份台账的每一行重新读取文件字节并计算 SHA-256：

```text
Phase31_新增文件SHA256.csv   rows=12  ok=12  bad=0
Phase31_修改文件SHA256.csv   rows=11  ok=11  bad=0
```

- 无缺失文件；
- 无哈希不一致；
- 未覆盖、未重写任何历史哈希；
- 两份台账文件本身未计入 12+11 的载荷计数，符合 Phase 31 的记账口径。

### 2.3 判定

**Phase 31 历史交付完整。** 本阶段不需要、也不允许修改 Phase 31 执行报告、Phase 31 SHA 清单或 Phase 31 交付文件。

### 2.4 核验时点与 Phase 32 预期差异

上述 12/12 + 11/11 核验发生在 **Phase 32 修改前**。Phase 32 有意修改了 6 个 Phase 31 交付文件：

- 新增台账中的 `07_科研代码/src/mof_ibd/sample_size.py`、`07_科研代码/scripts/upa_sample_size.py`；
- 修改台账中的 `AGENTS.md`、`README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`08_实验研究设计/README.md`。

因此，在当前工作区用 Phase 31 台账重算，会看到这 6 条差异。**这是 Phase 32 的预期变更，不是 Phase 31 交付损坏。** 复核 Phase 31 发布态应使用：

```text
git show 7a63176:<relative_path> | SHA-256
```

历史台账继续保留 Phase 31 发布时的字节与哈希，不因 Phase 32 修改而改写。

## 3. Phase 31 交付审计（只读）

| 项目 | 核验结果 |
|---|---|
| 测试基线 | 956 项（954 通过、2 跳过）；Phase 31 新增 41 项 |
| 真实实验数据 | 0 条 |
| Bundle 1.2 | 仅合成夹具验证；真实数据未验证 |
| D30-01…D30-04 | 全部 `PENDING_DESIGN_APPROVAL`，无代签 |
| M10 三层 | 第一层 `PENDING_METHOD_OWNER_APPROVAL`；第二/三层 `NOT_RUN` |
| Stage 1 | `STAGE1_NOT_RELEASED`（8 项放行条件 0 项满足） |
| HPC | `BLOCKED_EXTERNAL_PREREQUISITE`；本阶段不触碰 |
| 历史 HPC bundle | 未重建、未修改 |

Phase 31 已明确承认两项与本阶段直接相关的局限：

1. `Phase31_数据契约与统计单位审计.md` §6.4：“**未改为随机效应模型**；统计输出是分层描述统计，不是混合效应推断；样本量框架使用两水平方差模型并在文档中声明假设。”
2. `Phase31_D30设计决策与签核记录.md` D30-04：两水平模型“**仅用于设计敏感性，不是最终推断模型**”。

Phase 32 的任务正是独立检验这两条声明是否足以覆盖 V8/V9r1 的随机化区组结构。

## 4. 活动文档状态核对

检查发现以下活动文档仍停留在 Phase 31 执行时的描述：

| 文件 | 过时描述 | 处置 |
|---|---|---|
| `AGENTS.md` | §7 写 Phase 31 交付“在工作区，未 commit/push”，HEAD 仍写 `d42c2ff` | Phase 32 更新：区分执行基线/发布提交/当前基线 |
| `README.md` | Phase 31 状态段未反映发布提交 | Phase 32 更新状态与入口 |
| `00_项目管理/研究资料导航_2026-10-27.md` | 最新增量停在 Phase 31 | 追加 Phase 32 增量，不改历史章节 |
| `08_实验研究设计/README.md` | Phase 31 为最新设计入口 | 追加 Phase 32 审计与先导方案入口 |

**不修改**：`99_执行报告/Phase31_执行报告.md`、`00_项目管理/Phase31_*.csv`、`08_实验研究设计/Phase31_*.md`、V8、V9、V9r1。历史原文保留其执行时点的基线含义。

## 5. 新增真实输入审计

重新检查 Phase 31 发布后是否新增：

- UPA API/CoA/批号/含量基准；
- 三材料实际批次、PXRD/BET/含水/残溶/元素/配体原始文件；
- HPLC/LC-MS/ICP 方法、LOD/LOQ、回收与稳定性原始文件；
- 方法/材料/统计/项目负责人签字；
- 湿实验授权、试剂采购、供应商联系；
- 目标 HPC 调度器、allocation、CP2K 或远程授权。

**结论：没有新增真实输入。** 因此 Phase 32 不改变 A–E 的阻断状态；G 保持 `STAGE1_NOT_RELEASED`；H/I 保持 `NOT_RUN`；J 保持 `BLOCKED_EXTERNAL_PREREQUISITE`；总体保持 `PREPARATION_ONLY`。

## 6. 本阶段允许与禁止的操作

允许：

- 读取全部设计、代码、测试与历史报告；
- 修改活动文档 `AGENTS.md`、`README.md`、导航、`08_实验研究设计/README.md`；
- 修改 `sample_size.py`、`upa_sample_size.py`，新增 Phase 32 测试；
- 在 `.tmp/runs/2026-12-12/phase32/` 写模拟与日志。

禁止（本阶段已遵守）：

- `git reset`、`git clean`、force push、commit、push；
- 覆盖用户未提交文件；
- 移动或删除受保护 Zeo++ 源码树；
- 修改 Phase 31 历史报告与历史 SHA 清单；
- 重建或修改任何 HPC submission bundle；
- 提交远程 HPC 作业或运行本机替代 DFT/QM；
- 启动湿实验、购买试剂、联系供应商、代签设计。
