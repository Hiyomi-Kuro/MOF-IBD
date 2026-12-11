# Phase 23 基线与 Phase 22 审计

**日期：** 2026-12-10
**唯一基线：** `4a8504b6d2beeb9f82e953bb402a766d8bb89918`（短 SHA `4a8504b`）= `origin/main`
**Phase 22 执行基线（历史）：** `15de070430d2efb5c05b072cd036834d7910630f`

本文件是 Phase 23 的 P0 记录：只读复核 HEAD、历史 SHA 清单、Phase 22 作业包、测试基线、本机资源与 HPC 可用性，并列出本阶段必须修复的 Phase 22 缺陷。历史 Phase 22 文件未被修改；本文件不重写任何历史结论。

---

## 1. 仓库状态

| 项目 | 实际值 |
|---|---|
| `git rev-parse HEAD` | `4a8504b6d2beeb9f82e953bb402a766d8bb89918` |
| `git rev-parse origin/main` | `4a8504b6d2beeb9f82e953bb402a766d8bb89918` |
| HEAD 与 origin/main | 一致 |
| 工作区 | 除历史遗留未跟踪目录 `02_GitHub工具/third_party/zeopp-lsmo/source/` 外干净 |
| Git 操作 | 未 commit / 未 push / 未 reset |

`02_GitHub工具/third_party/zeopp-lsmo/source/` 是 Phase 13 以来的未跟踪 Zeo++ 源码树（项目文档已登记），不属于 Phase 23 产物，未移动。Phase 23 的新增/修改文件按执行边界**不 commit**，因此任务结束时它们在 `git status` 中显示为未跟踪/已修改；这不是基线漂移，也不能作为提交动作。

### 1.1 一次操作事件的如实记录

按惯例逐个检查历史清单时，误对 `phase15_build_sha_manifest.py`、`phase16_build_sha_manifest.py`、`phase17_build_sha_manifest.py` 传入了 `--verify`。这三个脚本**没有只读模式**，参数被忽略并重写了清单，同时牵动 `99_执行报告/交付物清单.csv`。发现后立即用 `git checkout --` 从 HEAD 逐字节恢复这三个文件：

| 文件 | 处置 | 复核 |
|---|---|---|
| `00_项目管理/Phase16_新增文件SHA256.csv` | 从 HEAD 恢复 | `git diff` 为空 |
| `00_项目管理/Phase17_新增文件SHA256.csv` | 从 HEAD 恢复 | `git diff` 为空 |
| `99_执行报告/交付物清单.csv` | 从 HEAD 恢复 | `git diff` 为空 |

恢复后 `git diff --stat` 无输出，Phase 15/16/17 清单经 `phase19_verify_manifests.py` 只读复核为 **missing 0 / changed 0 / unlisted 0**（§2）。未使用 `git reset`，未改写历史内容。

---

## 2. Phase 14–22 历史 SHA 清单（只读复核）

| 阶段 | 清单行数 | missing | changed（证据行） | doc 快照 | unlisted |
|---|---:|---:|---:|---:|---:|
| Phase 14 | 66 | 0 | 0 | 2 | 0 |
| Phase 15 | 214 | 0 | 0 | 0 | 0 |
| Phase 16 | 157 | 0 | 0 | 3 | 0 |
| Phase 17 | 167 | 0 | 0 | 3 | 0 |
| Phase 18 | 145 | 0 | 0 | 3 | 0 |
| Phase 19 | 193 | 0 | **1** | 3 | 0 |
| Phase 20 | 184 | 0 | 0 | 0 | 0 |
| Phase 21 | 268 | 0 | 0 | 0 | 0 |
| Phase 22 | **124** | 0 | 0 | 0 | 0 |

* `changed（证据行）` 使用 `phase19_verify_manifests.py` 的只读校验（Phase 20–22 用各自脚本的 `--verify`）。
* `doc 快照` 是 `README.md`、`AGENTS.md`、`研究资料导航_2026-10-27.md`。本阶段更新这三份文档会改变它们的哈希，因此 Phase 14/16/17/18/19 清单中的文档快照行按设计不一致；**证据文件本身 missing/changed 均为 0**。这不是文件损坏，也不得通过重写历史清单来“修复”。
* Phase 19 的 1 条 changed 是已登记的 `test_phase19_collector.py` 乱码路径修复，清单文件本身未被改写。

说明：

* `phase18_build_sha_manifest.py` 的清单包含 `README.md`、`AGENTS.md`、研究导航的**当时快照**；这三份文档在 Phase 19–23 继续更新，因此其自带 `--verify` 会报 3 条 changed。这是历史快照的正常结果，不是文件损坏。
* 同理，Phase 14/16/17/19 的文档快照随本轮文档更新而改变；只读校验器把这类行单列为 `changed_doc_snapshot`。
* Phase 15/16/17 的脚本没有只读模式，**今后不得再传 `--verify`**；需要复核时使用 `phase19_verify_manifests.py --manifest <绝对路径>`。

---

## 3. Phase 22 作业包（只读）

`phase22_verify_bundle.py` 复核：

```
ok = true, problems = [], warnings = []
n_inputs = 19, n_files = 30
groups = smoke_test 1, force_convergence 1, optimizer_screen 4,
         optimizer_continuation 0, improper_C16 13, improper_C17 0
```

19 个输入与 `job_manifest.csv` 一一对应，无 orphan。Phase 23 未修改该目录。

---

## 4. 测试基线

```
python -m unittest discover -s 07_科研代码/tests -p 'test_*.py' -v
Ran 406 tests in 15.6 s
OK (skipped=1)
```

即 Phase 22 报告的 **406 项（405 通过、1 跳过）** 在本机复现。跳过项仍是 `test_workbook_reexport`（需 `WORKBOOK_EXPORT_OUTPUT_DIR`）。

---

## 5. 本机资源与 CP2K 残留

| 项目 | 2026-12-10 实测 |
|---|---|
| Windows 可用物理内存 | 6.63 GB（总 15.8 GB） |
| WSL1 `phase13-ubuntu` MemFree / available | 6 771 MB / 6 771 MB（总 16 183 MB） |
| WSL1 SwapFree | 34 027 MB |
| D: 盘可用 | 65 GB（276 GB 中） |
| CP2K 残留进程 | `pgrep cp2k` → `NO_CP2K` |
| 本地 CP2K | 2026.2，source revision `7bdc449`，binary SHA-256 `a0be1089…d8e4`（`/opt/micromamba/envs/cp2k/bin/cp2k.psmp`） |

300 Ry、46 原子作业的历史峰值约 10.1 GB，加 1.8 GB 安全余量需 **11.9 GB**，本机 6.6 GB 可用，**仍不可运行**。因此 Phase 23 不在本机启动任何 46 原子 300 Ry 作业。

---

## 6. 目标 HPC 环境与授权

| 项目 | 状态 |
|---|---|
| 目标集群 | **未提供**（无主机名、无调度器端点） |
| allocation / 账号 | **无** |
| 用户明确 HPC 执行授权 | **无** |
| 本阶段远程操作 | 未执行 SSH / sbatch / qsub / 远程传输 |

结论：Phase 23 的 HPC 部分只能做到 **preflight 脚本 + dry-run + `READY_FOR_USER_HPC`**。任何 `force_convergence` 结果都必须来自用户执行后的真实输出，本阶段不生成。

---

## 7. Phase 22 缺陷审计（本阶段必须修复）

### 7.1 force compare 把 cutoff 当方法差异（必然 INVALID）

`phase22_force_compare.same_method()` 的比较键包含 `cutoff_Ry`；250 vs 300 Ry 的**唯一合法差异**正是 cutoff，因此即使两次计算都完美也会得到 `METHOD_DIFFERS: ["cutoff_Ry"]` → `INVALID`。`test_phase22_force_compare.test_method_difference_detected` 还把这一错误行为写成了断言。

**Phase 23 处置：** 新建 `phase23_force_compare.py`，用“规范化全文相等 + 仅 MGRID CUTOFF 占位”判定方法一致；Phase 22 代码与测试保持只读。见 `Phase23_DFT_cutoff受力比较报告.md`。

### 7.2 FORCE 打印块被误删（更严重）

Phase 20 的 `force250.inp` 末尾有：

```
  &PRINT
    &FORCES ON
    &END FORCES
  &END PRINT
```

Phase 21/22 认为 CP2K 2026.2 不接受该节并将其**整体删除**。Phase 23 用真实的 6 原子水二聚体在本地验证：

| 输入 | 结果 |
|---|---|
| 无 `&FORCES` 打印块 | exit 0、SCF 收敛、`PROGRAM ENDED`，但**输出中没有任何 `FORCES\| Atomic forces` 表** |
| 有 `&FORCE_EVAL/&PRINT/&FORCES ON` | exit 0、SCF 收敛、46 行式力表 + `FORCES\| Total atomic force` 正常输出 |

即 Phase 21/22 的 force300/smoke 输入**即使运行成功也无法产生逐原子力比较**。Phase 23 的 force/smoke 输入全部保留该节，并在 `phase23_force_compare` 中把“缺少 FORCES 打印块”列为 INVALID 原因。

### 7.3 promotion 只需自由文本

`phase22_hpc_bundle.promote()` 只要求 `--reason`，任意组可被改成 `READY`。Phase 23 废除该路径：promotion 必须有 evidence JSON，其 SHA-256 写入 `promotion_log.jsonl`，并逐类校验。见 `Phase23_HPC门控与目标集群预检报告.md`。

### 7.4 continuation 的门槛过低

`phase22_build_upa_inputs.continuation()` 只检查 `.out`、轨迹、WFN、restart **是否存在**，并把 screen 的 `max_iter`（20）继续用于 production。Phase 23 新生成器检查输入/输出/资源 SHA、exit code、正常结束、SCF、轨迹帧数、WFN/restart 非空、原子数/元素顺序/坐标有限性、restart 与最后帧一致、键长异常，并显式支持 `s1..s4` 每阶段独立 `--max-iter`。见 `Phase23_Neutral_UPA优化器筛选与续算报告.md`。

---

## 8. 本阶段不改变的历史结论

* Phase 22 的 406 项测试、19/19 输入、判据 SHA `cff6a3b0…b64ac` 仍然有效。
* 250 Ry 参考运行仍然合法（46 原子、SCF 21 步、exit 0），但**不是**生产精度。
* Phase 22 的 C16 13 个输入仍建立在未收敛几何上，仍为 `WAIT_GEOMETRY`。
* T1 仍 11 项 `PENDING`，无签字；UPA–Zr₆ 仍无 E_int/BSSE。

---

## 9. 可复现命令

```powershell
$env:PYTHONPATH="$PWD\07_科研代码\environments\python-3.12.10-site-packages;$PWD\07_科研代码\src;$PWD\07_科研代码\scripts"
py -3.12 .\07_科研代码\scripts\phase22_build_sha_manifest.py --verify
py -3.12 .\07_科研代码\scripts\phase20_build_sha_manifest.py --verify
py -3.12 .\07_科研代码\scripts\phase21_build_sha_manifest.py --verify
py -3.12 .\07_科研代码\scripts\phase22_verify_bundle.py
py -3.12 -c "import phase19_verify_manifests as v; from pathlib import Path; root=Path('00_项目管理'); [print(p.name, v.verify(p.resolve())['rows'], len(v.verify(p.resolve())['changed'])) for p in root.glob('Phase1[5678]_*SHA256.csv') if 'RASPA' not in p.name]"
py -3.12 -m unittest discover -s .\07_科研代码\tests -p 'test_*.py' -v
```

> 不要对 Phase 15/16/17 的 `build_sha_manifest.py` 传 `--verify`。
