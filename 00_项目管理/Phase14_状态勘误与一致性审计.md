# Phase 14｜状态勘误与一致性审计

**日期：** 2026-12-08  
**性质：** 只读审计 + 勘误记录；**未重写**任何 Phase 14 历史 CSV、报告或哈希清单  
**审计对象：** `99_执行报告/Phase14_计算推进与UPA参数化执行报告.md`、`00_项目管理/Phase14_计算推进与门控矩阵.md`、`00_项目管理/Phase14_软件与资源状态.csv`、`00_项目管理/Phase14_软件版本与环境锁定.csv`、`00_项目管理/Phase14_硬件资源与软件环境审计.md`、根 `README.md`  
**证据标签：** `AUDIT_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 为什么要做勘误

Phase 14 的正式执行报告与两份机器可读状态表在收尾时没有同步更新：报告确认了三种子完成、RASPA2 官方示例通过、MBX 编译成功、GDB 已用于回溯，但 CSV 仍保留“seeds 2–3 running”“RASPA2 PARTIAL_SEGFAULT”“MBX not_installed”“GDB MISSING”等旧值。根 README 首句也仍写“截至 V10”。

本文件**只记录差异和当前核验结果**，不修改原始 CSV 的字节，也不把旧记录“改成正确”。后续引用应以本勘误、Phase 15 基线 CSV 或 Phase 14 报告正文为准；原始 CSV 继续作为“当时写入值”的历史快照保留。

---

## 2. 勘误 A：Phase 14 P1 种子状态

| 项 | 旧记录（`Phase14_软件与资源状态.csv`，第 26 行） | 当前核验结果 | 证据 |
|---|---|---|---|
| P1 TIP4P-Ew 多种子 | `CONDITIONAL_PASS`，`seed 1 done; seeds 2-3 running` | **三个种子全部完成**；seed 1/2/3 墙钟 3.87/2.63/2.59 h，退出码均 0；跨种子 a = 35.1962 Å，95% CI [35.1930, 35.1994] Å | `99_执行报告/Phase14_计算推进与UPA参数化执行报告.md` §3；`05_载药计算/Phase14_TIP4PEw多种子基准复现.md`；`05_载药计算/Phase14_TIP4PEw_MD/` |

**结论：** 旧 `notes` 字段已过时；P1 的正式状态是 **`PASS`（3 × 200 ps）**，不是“seeds 2–3 running”。

---

## 3. 勘误 B：RASPA2 / MBX / GDB 状态

| 软件 | 旧记录（`Phase14_软件版本与环境锁定.csv`） | 当前核验结果 | 证据 |
|---|---|---|---|
| RASPA2 | `run_status = PARTIAL_SEGFAULT`；notes “official methane-in-box example segfaults; water-box example under test” | **两个完整官方示例 exit 0**：methane box（104 s）与 methane/MFI（1,255 s，0.5013 ± 0.0101 mol/kg）；段错误根因是 WSL1 `/mnt/d` 的 `fopen` 失败，不是 RASPA 代码 | `05_载药计算/Phase14_Ohshima_CMC_GCMC输入解阻报告.md` §2；`05_载药计算/Phase14_Ohshima_CMC_GCMC/run00_raspa_official_tests/` |
| MBX | `version = v1.4.0`，`executable = not_installed`，`run_status = UNDER_TEST` | **v1.4.0 编译成功**；`libmbx.a` 存在（SHA `32671bb2…2914c`）；**34/34 官方单元测试通过**；水三聚体能量差 2×10⁻⁹ kcal/mol | `05_载药计算/Phase14_Mbpol_MBX复现报告.md`；`/opt/mbx/lib/libmbx.a` |
| GDB | `version = missing`，`run_status = MISSING` | **已安装于 `/usr/bin/gdb`**，2026-12-08 用于 RASPA `PrintRestartFile` 回溯 | `Phase14_软件与资源状态.csv` 第 24 行（该文件内部已不一致）；Phase 14 报告 §7.1 |

**结论：** 旧锁定表是“安装前快照”；RASPA2/MBX/GDB 的当前状态应以 Phase 14 报告与 Phase 15 基线为准。原始锁定表保留，不覆盖。

---

## 4. 勘误 C：根 README 的项目状态

| 项 | 旧记录 | 当前核验结果 | 证据 |
|---|---|---|---|
| 根 README 首段 | “**截至 V10（2026-10-25）**，已有计算材料模型分析……” | 项目已推进到 **Phase 14（2026-12-08）**；根 README 已有 Phase 14 条目，但首段未同步 | 根 `README.md` 第 3 行 vs 第 29 行 Phase 14 条目 |

**处理：** Phase 15 已更新根 README 的首段状态与“从这里开始阅读”入口；旧 V10 表述保留在历史段落中，不删除。

---

## 5. 附加发现：Phase 14 报告的 Git 基线已过时

| 项 | Phase 14 报告写入值 | 当前核验结果 | 证据 |
|---|---|---|---|
| 本地 HEAD | `7cfa7c010068d2e461ec1382e4774d7167f2b702`；“未 commit、未 push” | **HEAD = `1d8af5215f9b21f5db48cf1ba01353bb585401e4`**；`origin/main` 同值；工作区除 1 个未跟踪目录外干净 | `git rev-parse HEAD`、`git rev-parse origin/main`、`git status --porcelain`（2026-12-08 11:00） |
| Phase 14 交付物 | 报告称“全部变更保留本地供人工审核” | 最新提交 `1d8af52`（2026-12-08 10:39）已包含 Phase 14 报告、门控矩阵、状态表、UPA/Zr6 运行产物及 7 个 Phase 13 RASPA 输出 | `git show --stat 1d8af52` |

**解释：** Phase 14 报告是“提交前快照”；随后的人工提交把 Phase 14 结果纳入 `main`。两者不矛盾，但引用 Git 基线时必须用当前 HEAD，不能用报告中的旧 SHA。

---

## 6. 勘误后的推荐引用

| 问题 | 推荐引用 |
|---|---|
| Phase 14 P1 是否完成 | Phase 14 报告 §3 + 本勘误 §2 |
| RASPA2 是否通过官方示例 | Phase 14 报告 §7.2 + 本勘误 §3 |
| MBX 是否安装/通过单测 | Phase 14 报告 §4 + 本勘误 §3 |
| GDB 是否可用 | 本勘误 §3 |
| 当前 Git 基线 | 本勘误 §5 + `Phase15_证据冻结与状态勘误.md` §1 |
| 当前软件/硬件基线 | `Phase15_软件环境基线.csv` |

---

## 7. 未做的事

- 未修改 `Phase14_软件与资源状态.csv`、`Phase14_软件版本与环境锁定.csv` 的任何字节；
- 未重写 Phase 14 报告、门控矩阵或历史 SHA-256 清单；
- 未把旧记录删除或“覆盖成正确”；
- 未根据勘误改变任何科学结论；勘误只修正**状态/版本/进程**描述。

**判定：`PASS`（勘误完成；历史字节保留）。**
