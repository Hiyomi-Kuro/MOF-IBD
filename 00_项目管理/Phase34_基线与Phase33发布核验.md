# Phase 34｜基线与 Phase 33 发布核验

- 阶段：Phase 34（2026-12-13）
- 阶段代号：`REAL_INPUT_EVIDENCE_INTAKE_AND_STAGE1_RELEASE_READINESS`
- 审计性质：只读 Git/文件核验 + 全工作区真实输入盘点 + 一项最小失败关闭修复；不重写任何历史报告或历史 SHA 台账
- 结论先行：
  1. 远程 `main`、`origin/main`、本地 `HEAD` 三者一致，均为 **`cde9360e9b304522758d01c49c15e85343701d10`**；父提交为 `7a63176`。
  2. `cde9360` 恰好 **25 个文件（19 新增 / 6 修改 / 0 删除）**，与 Phase 32/33 交付清单一致。
  3. Phase 31 发布快照 **23/23**、Phase 32 台账 **6/6 + 6/6**、Phase 33 台账 **9/9 + 6/6** 全部核验通过；工作区 38 个涉及路径在 Phase 34 修改前与 `cde9360` 逐字节一致。
  4. Phase 34 只改 1 个受维护代码文件（`experiment_bundle.py`，修复回收校正 ID 被静默忽略），并新增 1 个回归测试模块；未改历史科研证据。
  5. 真实实验输入仍为 **0 条**；Stage 1 仍 `STAGE1_NOT_RELEASED`。

## 1. Git 基线

### 1.1 实际状态

| 检查 | 结果 |
|---|---|
| `git rev-parse HEAD` | `cde9360e9b304522758d01c49c15e85343701d10` |
| `git rev-parse origin/main` | 同 HEAD |
| `git ls-remote origin refs/heads/main` | `cde9360e9b304522758d01c49c15e85343701d10` |
| 分支 | `main`，跟踪 `origin/main`，无 ahead/behind |
| 最近提交 | `cde9360` → `7a63176` → `d42c2ff` → `0996f35` → `a897056` |
| `cde9360` 提交时间 | 2026-12-13 00:33:44 +0800 |
| 工作区未提交修改 | 无（Phase 34 开始前） |
| 受保护未跟踪树 | `02_GitHub工具/third_party/zeopp-lsmo/source/`，未移动、未删除、未修改 |

读取远程前后均未执行 `pull`、`reset`、`clean`、`checkout`、`rebase` 或 `push`。

### 1.2 发布提交 `cde9360`

| 项目 | 值 |
|---|---|
| 父提交 | `7a63176308c0775e765c8177d5855926b33fb4c5`（Phase 31 发布提交） |
| 变更文件数 | 25 |
| 新增 | 19 |
| 修改 | 6 |
| 删除 | 0 |
| 行变更 | +5019 / −49 |
| 内容 | Phase 32 执行报告、Phase 32 基线与区组审计、Phase 32 先导衔接、V9r2；Phase 33 执行报告、基线审计、RCBD 审计、决策登记、先导矩阵、SAP 草案、V9r3、52 字段清单；两个新增测试模块（新增）；两份样本量实现（修改）；活动 README/AGENTS/导航（修改） |

19 个新增文件与 6 个修改文件均为 Phase 32/33 计划内交付，无计划外删除。Phase 32/33 的交付已由 `cde9360` 正式发布；Phase 33 报告中“交付在工作区、未 commit/push”是**该阶段执行时点**的历史记录，保持原文不改。

`cde9360` 的 6 个修改文件为：`AGENTS.md`、`README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`08_实验研究设计/README.md`、`07_科研代码/src/mof_ibd/sample_size.py`、`07_科研代码/scripts/upa_sample_size.py`。

## 2. 历史 SHA 台账核验

### 2.1 方法

- Phase 31 台账：用 `git show 7a63176:<path>` 取发布快照字节重算 SHA-256。
- Phase 32 台账：新增文件在 `cde9360` 重算；修改文件的 `old_sha256_phase31` 与 `7a63176` 快照比对；`sha256` 与 Phase 33 台账的 `old_sha256_phase32` 做链式比对。
- Phase 33 台账：在 `cde9360` 重算新增与修改文件。
- 工作区：对全部 38 个台账涉及路径重算，并与 `cde9360` 快照比对（Phase 34 修改前）。
- 台账只读；脚本与原始输出在 `.tmp/runs/2026-12-13/phase34/`。

### 2.2 结果

```text
Phase31_新增文件SHA256.csv   rev=7a63176   rows=12  ok=12  bad=0
Phase31_修改文件SHA256.csv   rev=7a63176   rows=11  ok=11  bad=0
Phase32_新增文件SHA256.csv   rev=cde9360   rows=6   ok=6   bad=0
Phase32_修改文件SHA256.csv   old->7a63176   rows=6   ok=6   bad=0
Phase32 新 SHA -> Phase33 old_sha256_phase32  rows=6  ok=6  bad=0
Phase33_新增文件SHA256.csv   rev=cde9360   rows=9   ok=9   bad=0
Phase33_修改文件SHA256.csv   rev=cde9360   rows=6   ok=6   bad=0
工作区 vs cde9360          unique_paths=38  differs=0
```

Phase 32 的 6 个修改文件全部又被 Phase 33 修改，因此它们在 `cde9360` 的当前字节不等于 Phase 32 当时记录的新 SHA；正确核验方式是 Phase 32 新 SHA 与 Phase 33 `old_sha256_phase32` 链式相等（6/6 通过）。这不是台账冲突，也不是历史被改写。

### 2.3 Phase 34 对历史文件的唯一改动

`07_科研代码/src/mof_ibd/experiment_bundle.py` 在 `cde9360` 的 SHA-256 为：

```text
旧: d681ee4b10803eca46e2a291852466f51af5666dea70527d4b3ac83286ea9813  57603 B
新: 57eeeb63f87bd1afc9943f69ebeaee6cab32ea46e8da40682d6934fe0349bdac  58367 B
```

该文件属于 Phase 31 台账的“修改文件”。历史台账不重写；Phase 34 在 `Phase34_修改文件SHA256.csv` 中登记旧/新 SHA 与原因。Phase 31/32/33 的报告、CSV 与 SHA 台账均未修改。

## 3. 活动规范与入口修正

`AGENTS.md` 的过时项及处理：

| 过时内容 | 修正 |
|---|---|
| 当前阶段仍写 Phase 32/33 | 当前阶段改为 Phase 34，Phase 33 降为历史并保留全部约束 |
| 当前基线仍写 `7a63176` | 当前基线改为 `cde9360`；`7a63176` 明确为 Phase 31 发布提交/Phase 34 执行基线 |
| 仍称 Phase 32/33 未提交 | 明确二者已由 `cde9360` 发布；Phase 33 报告中的“未提交”标注为历史时点记录 |
| 测试基线 993 | 更新为 996（994 通过、2 跳过），Phase 34 新增 3 项 |
| 更新日期 2026-12-12 | 改为 2026-12-13 |

同步更新：`README.md`、`00_项目管理/研究资料导航_2026-10-27.md`、`08_实验研究设计/README.md`。只改活动入口与状态，不改写 Phase 31/32/33 历史报告内容。

## 4. 受保护与未跟踪状态

| 项目 | 状态 |
|---|---|
| `02_GitHub工具/third_party/zeopp-lsmo/source/` | 未跟踪、未移动、未修改；Phase 34 未进入该树 |
| 历史 CIF/CCDC/RSC 原件 | 未修改 |
| Phase 31/32/33 历史 SHA 台账 | 未改写 |
| 历史 DFT/QM 输入与运行输出 | 未修改 |
| 远程 HPC 作业 | 0 |
| 试剂购买/供应商联系/湿实验 | 0 |

## 5. Phase 34 验收命令与结果

| 检查 | 结果 |
|---|---|
| SHA 台账核验脚本 | `TOTAL_BAD=0` |
| 全量 `unittest` | **996 项（994 通过、2 跳过、0 失败）** |
| `check_portability.py` | `PASS=11 WARN=0 FAIL=0`，退出码 0 |
| `validate_workspace_navigation.py` | 648 链接、0 issue、6 个 `.tmp` 历史归档 WARN，退出码 0 |
| 受保护 Zeo++ 树 | 未改动 |

Phase 33 基线 993 项已由本阶段全量运行复现；新增 3 项均为 Phase 34 回收校正来源回归测试。测试通过不等于方法验证、统计批准或 Stage 1 放行。
