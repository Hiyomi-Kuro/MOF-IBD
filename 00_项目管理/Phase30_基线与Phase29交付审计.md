# Phase 30 基线与 Phase 29 交付审计

- 日期：2026-12-12
- 阶段：Phase 30
- 唯一基线：`a897056ce5aea6a4ad568dc45edde9e57e89be51`（短 SHA `a897056`，Phase 28 发布提交）
- 审计对象：Phase 29 交付的 5 份新报告、2 份 SHA 台账、4 份被修改的活动文档
- 本阶段 Git 操作：**仅只读**（`rev-parse`、`status`、`diff`、`log`、`ls-tree`）；未 commit / push / reset / clean / checkout

## 1. Git 基线实测

| 命令 | 结果 |
|---|---|
| `git rev-parse HEAD` | `a897056ce5aea6a4ad568dc45edde9e57e89be51` |
| `git rev-parse origin/main` | `a897056ce5aea6a4ad568dc45edde9e57e89be51` |
| `git branch -vv` | `* main a897056 [origin/main] 2026-12-12 20:00:00` |
| `git log -5 --oneline` | `a897056` → `4148272` → `782d4b7` → `d9756c8` → `e0f497f` |
| `git diff --stat` | 4 files changed, 56 insertions(+), 10 deletions(-) |
| `git ls-tree -r HEAD --name-only` 中 `Phase29`/`Phase30` 条目 | **0**（HEAD 树内无任何 Phase 29 文件） |

`git diff --numstat` 明细：

| 文档 | 增 | 删 |
|---|---:|---:|
| `00_项目管理/Phase28_HPC用户输入清单.md` | 17 | 0 |
| `00_项目管理/研究资料导航_2026-10-27.md` | 19 | 3 |
| `AGENTS.md` | 15 | 6 |
| `README.md` | 5 | 1 |

**结论 1：** HEAD 与 `origin/main` 一致，均为 `a897056`。**Phase 29 交付尚未提交**：其 5 份报告与 2 份 SHA 台账只存在于工作区（未跟踪），HEAD 树中为 0 条。因此「GitHub main 是否已包含 Phase 29 交付」的答案是**否**。

## 2. 工作区状态

```
 M 00_项目管理/Phase28_HPC用户输入清单.md
 M 00_项目管理/研究资料导航_2026-10-27.md
 M AGENTS.md
 M README.md
?? 00_项目管理/Phase29_修改文件SHA256.csv
?? 00_项目管理/Phase29_基线与Phase28交付审计.md
?? 00_项目管理/Phase29_新增文件SHA256.csv
?? 00_项目管理/Phase29_目标HPC环境审计与阻断报告.md
?? 00_项目管理/Phase29_计算推进与门控矩阵.md
?? 02_GitHub工具/third_party/zeopp-lsmo/source/     ← 受保护历史目录
?? 03_UPA分子研究/Phase29_UPA_Neutral_DFT优化报告.md
?? 99_执行报告/Phase29_执行报告.md
```

即：7 条 Phase 29 交付路径 + 1 条受保护的历史未跟踪 Zeo++ 源码树。除 Phase 29 记录项和该 Zeo++ 目录外，**没有未知修改**。

## 3. Phase 29 新增/修改文件 SHA-256 核验

按 `Phase29_新增文件SHA256.csv` 与 `Phase29_修改文件SHA256.csv` 逐文件重算（原始字节、UTF-8 BOM 安全读取），结果 **9/9 全部一致**，无改写、无缺失。

| 文件 | 期望 SHA-256 | 实测 | 结果 |
|---|---|---|---|
| `99_执行报告/Phase29_执行报告.md` | `1fe56f73…e0fb5` | 同 | OK |
| `00_项目管理/Phase29_基线与Phase28交付审计.md` | `5f6797a1…489a4` | 同 | OK |
| `00_项目管理/Phase29_目标HPC环境审计与阻断报告.md` | `dee5e386…a70e8` | 同 | OK |
| `00_项目管理/Phase29_计算推进与门控矩阵.md` | `4c04a182…0894a` | 同 | OK |
| `03_UPA分子研究/Phase29_UPA_Neutral_DFT优化报告.md` | `8fc864f2…c577dc` | 同 | OK |
| `README.md` | `2f15db78…f55586e` | 同 | OK |
| `AGENTS.md` | `9f0b5935…f290f32` | 同 | OK |
| `00_项目管理/研究资料导航_2026-10-27.md` | `055d8319…a777b` | 同 | OK |
| `00_项目管理/Phase28_HPC用户输入清单.md` | `4495a07b…2ee0667` | 同 | OK |

完整哈希见 `.tmp/runs/2026-12-12/phase30/p29_sha_recheck.txt`。核验脚本：`.tmp/runs/2026-12-12/phase30/verify_p29.py`。

**结论 2：** Phase 29 交付完整保留，字节未被改动。本阶段未覆盖、删除或重新生成任何 Phase 29 报告。

## 4. 与 Phase 29 报告口径的交叉核对

| Phase 29 声称 | Phase 30 实测 | 判定 |
|---|---|---|
| HEAD=`origin/main`=`a897056` | 一致 | 通过 |
| 5 份新报告 + 2 份 SHA 台账 | 工作区 7 条路径齐全 | 通过 |
| 修改 README/AGENTS/导航/Phase 28 输入清单 | 4 个 `M` 文件一一对应 | 通过 |
| 未执行 commit/push/reset/clean | HEAD 仍为 `a897056`，无新提交 | 通过 |
| HPC 仍阻断、0 作业、0 QM 数据 | 本阶段未做任何计算，状态未被触碰 | 一致 |

## 5. 永久保护与边界

- 受保护目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` 保持未跟踪、未移动、未清理。
- 未修改 Phase 14–29 历史 SHA 清单，未重写任何历史阶段报告。
- 未修改 Phase 28 HPC bundle 内任何静态文件，未重写 submitter/runner/fingerprint/WFN QC。
- 本阶段中间产物只进入 `.tmp/runs/2026-12-12/phase30/`。

## 6. 基线判定

```text
Phase 29 交付：完整（9/9 SHA 一致）
Phase 29 是否已提交：否（HEAD 树内 0 条 Phase 29 条目）
未知工作区改动：无（仅受保护 Zeo++ 源码树）
本阶段允许的动作：实验准备文档、方法学与批次审计、门控矩阵
本阶段禁止的动作：commit/push/reset/clean、改历史清单、改 HPC bundle、湿实验
```
