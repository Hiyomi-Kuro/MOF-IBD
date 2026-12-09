# Phase 20｜CP2K 运行器与资源基准报告

**日期：** 2026-12-09
**运行环境：** WSL1 `phase13-ubuntu`，CP2K 2026.2（`/opt/micromamba/envs/cp2k/bin/cp2k.psmp`）
**原则：** 一个 CP2K 作业同一时刻只允许一个；任何输出都不覆盖；测不到就写 `RSS_UNAVAILABLE`

---

## 1. 结论摘要

| 项 | 结果 |
|---|---|
| 工作目录缺陷 | **已修复并实测**：CP2K 在输入目录中启动，`.out/.resources/.exit_code/-RESTART.wfn` 全部落在输入目录，项目根无散落文件 |
| 覆盖保护 | 实测拒绝覆盖：对已有 `.out` 的输入返回 exit 4 |
| 串行保护 | 运行器在任何 CP2K 进程存在时拒绝启动（exit 5）；批处理脚本再检查一次 |
| 资源闸门 | 启动前检查可用内存、swap、磁盘；不满足则 exit 5 |
| RSS 记录 | `VmHWM`（不可读时）+ `ps` 2 s 采样取最大；不可测写 `RSS_UNAVAILABLE` |
| 基准测量 1（6 原子水二聚体） | 74 s / 78 s，峰值 RSS **2 678 MB**，exit 0 |
| 基准测量 2（UPA 46 原子，250 Ry / 30 Å，ENERGY_FORCE） | **555 s**，峰值 RSS **8 674 MB**，exit 0 |
| 5.6 GB vs 10.1 GB 之谜 | **已查清**（§5）：一个是 CP2K 自报估计值/不同作业，一个是 `ps` 采样值；`0 MB` 是采样失败，不是零内存 |

---

## 2. 修复内容

### 2.1 工作目录

Phase 19 的运行器直接把 CP2K 的输出路径传给 CP2K，但没有切换当前目录；CP2K 把几何优化辅助文件写到了**调用者的目录**（项目根）：`*-pos-1.xyz`、`*-1.restart`、`*-BFGS.Hessian`。

`phase20_run_cp2k.sh` 的处理顺序：

1. `inp_dir="$(cd "$(dirname "$inp")" && pwd)"`，`inp_abs="$inp_dir/$(basename "$inp")"`；
2. 在 `inp_dir` 中检查并拒绝覆盖：`<base>.out`、`${PROJECT}-1.restart`、`${PROJECT}-pos-1.xyz`、`${PROJECT}-BFGS.Hessian`、`${PROJECT}-1.wfn`、`${PROJECT}-RESTART.wfn`；
3. `cd "$inp_dir"` 之后才执行 `cp2k -i <name> -o <base>.out`；
4. 结束时列出实际落在目录中的 CP2K 辅助文件。

### 2.2 唯一 PROJECT 名

运行器从输入读取 `PROJECT`，写入 `run.txt`，并用它做覆盖检查。Phase 20 的所有新输入都使用 `phase20_` 前缀，与 Phase 19 的 `phase19_` 项目名不冲突。

### 2.3 资源记录字段

`<base>.resources`（与 `<base>.run.txt` 内容相同）固定包含：

| 字段 | 含义 |
|---|---|
| `cp2k_version` | `2026.2` |
| `binary_sha256` | CP2K 二进制 SHA-256 |
| `input_sha256` | 输入 SHA-256 |
| `OMP_NUM_THREADS` | 实际线程数 |
| `started_utc` / `finished_utc` | UTC 起止 |
| `wall_seconds` | 墙钟 |
| `peak_rss_kb` / `peak_rss_mb` / `peak_rss_source` | 峰值 RSS 与来源（`proc_vmhwm` / `ps_sampling` / `RSS_UNAVAILABLE`） |
| `mem_available_start_mb` / `mem_available_end_mb` / `mem_available_source` | 可用内存与派生方式 |
| `mem_free_start_mb` / `swap_free_start_mb` / `swap_free_end_mb` | 直接读数 |
| `est_rss_mb` | 启动前的预估 |
| `exit_code` | 进程退出码 |

**WSL1 的特殊处理：** 内核 `4.4.0-22621-Microsoft` 的 `/proc/meminfo` **没有 `MemAvailable`**。运行器不会把 `MemFree` 冒充成 `MemAvailable`，而是写
`mem_available_source=DERIVED_MemFree+Buffers+Cached`。

**RSS 的特殊处理：** WSL1 也常常读不到目标进程的 `VmHWM`。当 `VmHWM` 与 `ps` 都取不到数时，记录为 `RSS_UNAVAILABLE`；采集器把历史记录中的 `0` 也重标为 `RSS_UNAVAILABLE`，因为 CP2K 进程不可能用 0 MB 内存。

### 2.4 串行与资源闸门

```
pgrep -af 'cp2k\.psmp'   → 有其它进程则 exit 5
MemAvailable(或派生值) < est_rss_mb + 500 → exit 5
磁盘可用 < 2048 MB → exit 5
```

`phase20_run_batch.sh` 在每一点开始前再次检查 `pgrep`，任何非零退出即停止批处理（除显式 `CONTINUE_ON_ERROR=1`）。

---

## 3. Smoke test（真实执行，不是字符串检查）

输入：把 Phase 18 水二聚体输入复制到 `.tmp/runs/2026-12-09/phase20/smoke/`，只改 `PROJECT`。
**调用时工作在项目根**，这正是 Phase 19 出问题的场景。

| 测试 | 命令要点 | 结果 |
|---|---|---|
| smoke 1 | 从项目根调用，输入在 `.tmp/.../smoke/` | exit 0，74 s，RSS 2 678 MB |
| 覆盖保护 | 对同一输入再运行一次 | **exit 4**，输出 `refusing to overwrite existing output` |
| smoke 2 | 新 `PROJECT`，同样从项目根调用 | exit 0，78 s，RSS 2 678 MB |

smoke 1 目录内容（`Get-ChildItem`）：

```
phase20_smoke_water_dimer-RESTART.wfn
smoke_water_dimer.exit_code
smoke_water_dimer.inp
smoke_water_dimer.out
smoke_water_dimer.resources
smoke_water_dimer.run.txt
```

`smoke_water_dimer.resources` 关键行：

```
cp2k_version=2026.2
binary_sha256=a0be1089244617f24325ebd152444aca6e82d87d90ad9240da4f2e2f4307d8e4
OMP_NUM_THREADS=2
mem_available_start_mb=9026
mem_available_source=DERIVED_MemFree+Buffers+Cached
mem_free_start_mb=8809
swap_free_start_mb=33386
exit_code=0
wall_seconds=78
peak_rss_kb=2742552
peak_rss_mb=2678
peak_rss_source=ps_sampling
```

同时检查项目根：**没有** `*-pos-1.xyz`、`*-1.restart`、`*-BFGS.Hessian`、`*-RESTART.wfn`。

> 证据：`.tmp/runs/2026-12-09/phase20/smoke/`（中间产物，不进入正式交付目录）。

### 3.1 真实 46 原子 GEO_OPT 的落盘验证

Phase 20 的 Neutral c1 有界预优化（`preopt/`）是一次真实几何优化，运行结束后目录内容为：

```
phase20_upa_neutral_c1_preopt250-pos-1.xyz     24 312 B
phase20_upa_neutral_c1_preopt250-1.restart      8 755 B
phase20_upa_neutral_c1_preopt250-BFGS.Hessian 153 456 B
upa_neutral_c1_preopt250.out                  260 278 B
upa_neutral_c1_preopt250.exit_code
upa_neutral_c1_preopt250.resources
```

**项目根目录没有**任何 `*-pos-1.xyz` / `*-1.restart` / `*-BFGS.Hessian`。这正是 Phase 19 出问题的那三类文件；Phase 20 用真实作业证明修复有效，而不是靠字符串检查。

运行器结束行同时报告 `artefacts= phase20_...-1.restart ...-pos-1.xyz ...-BFGS.Hessian`，可以直接核对。

---

## 4. 基准测量：UPA 46 原子 @ 250 Ry / 30 Å

| 项 | 值 |
|---|---|
| 输入 | `03_UPA分子研究/Phase20_UPA_QM/feasibility/upa_neutral_c1_ef250.inp` |
| 输入 SHA-256 | `5c20e7492970745f58f09aa8813334f933685fc876c77390bcf3f8993884af5d` |
| 几何 | Phase 19 轨迹最后一帧（第 1 步后，未平移） |
| 设置 | PBEsol-D3(BJ)，TZV2P-MOPT-GTH，250 Ry / REL 80 / 30 Å，ANALYTIC，SMEAR OFF，`ENERGY_FORCE` |
| 退出码 | **0** |
| 墙钟 | **555 s** |
| 峰值 RSS | **8 674 MB**（`ps_sampling`） |
| SCF | 21 步收敛 |
| 能量 | **−255.642176178070 Ha** |
| 色散能 | −0.0274254932 Ha |

**与 300 Ry 的同几何对比**（同一坐标 = Phase 19 轨迹最后一帧 = Phase 19 第 1 个几何步之后）：

| 项 | 250 Ry（Phase 20） | 300 Ry（Phase 19） | 差 |
|---|---:|---:|---:|
| 总能量 / Ha | −255.6421761781 | −255.6394388496 | **−2.737×10⁻³ Ha = −1.718 kcal/mol** |

> **重要更正（Phase 20 内部自查）：** 初稿曾把 250 Ry 在几何 x₁ 的能量与 300 Ry 在几何 x₂ 的能量（−255.6422310901 Ha）相比，得到 0.034 kcal/mol。两者是**不同几何**，该比较无效。正确做法是只比较同一几何 x₁：250 Ry 比 300 Ry **低 1.718 kcal/mol**。这与 Phase 18 在另一结构上的 1.09 kcal/mol 同量级，说明 **250 Ry 的总能量远未达到 300 Ry 精度**，不能作为生产精度使用。受力比较见 P4 报告 §5。

---

## 5. 5.6 GB 与 10.1 GB 的差异：查清

Phase 19 留下了三个互相矛盾的数字。Phase 20 逐文件核对：

| 来源 | 数值 | 测量方式 | 作业 |
|---|---:|---|---|
| `Phase19_improper_QM/scan/scan_neutral_dev05.resources` | **10 109 MB**（`peak_rss_kb=10351924`） | `ps` 采样 | UPA 46 原子，300 Ry / 30 Å，单点，墙钟 1500 s |
| Phase 19 运行报告 §1/§6 | “≈ 5.6 GB / ≈ 5.4 GB” | **无对应 `.resources` 文件** | 同一时期的人工观察（m5 WAVELET 作业） |
| `upa_neutral_m5_300_30_wavelet.resources` | **0** | `VmHWM`（WSL1 不可读） | WAVELET 单点，人工停止，墙钟 649 s |
| CP2K 自报 `OPT| Estimated peak process memory` | **9 687 MiB** | CP2K 内部估计，不是 RSS | Phase 19 geo_opt，300 Ry |

**结论：**

1. **0 MB 是采样失败**，不是真实内存占用；Phase 19 报告没有把 0 当作测量值使用是正确的，但文件本身会误导，Phase 20 起改记 `RSS_UNAVAILABLE`。
2. **10.1 GB 有文件级证据**，是 `ps` 采样的峰值 RSS，对应 300 Ry 的 UPA 单点。
3. **5.6 GB 没有文件级证据**，是当时的临时观察；它与 10.1 GB 不能直接比较，因为作业不同（WAVELET vs ANALYTIC）、测量方式不同（人工观察 vs 文件记录）。
4. CP2K 自报的 9 687 MiB 是**估计值**，不是 RSS；Phase 20 把它单独保存为 `geo_opt_cp2k_peak_memory_MiB`，不与实测 RSS 混用。
5. Phase 20 的独立实测：250 Ry 的 UPA 作业峰值 RSS **8 674 MB**，与 300 Ry 的 10.1 GB 同量级，符合“cutoff 越高内存越大”的预期。

**因此，回答“5.6 GB 与 10.1 GB 差异是否查清”：是。** 差异来自作业与测量口径不同，不是内存测量本身失效。

---

## 6. 串行策略的实际效果

| 观测 | 数值 |
|---|---|
| 单作业峰值 RSS（250 Ry，46 原子） | 8 674 MB |
| 本机物理内存 | 15.8 GB |
| 进入时可用内存 | ≈ 8.7–9.0 GB |
| 两作业并行所需（估计） | > 15 GB → 进入 swap |
| Phase 19 并行实测 | 可用内存 744 MB，swap 用掉 3.4 GB，单步时间 15–20 s（串行 8 s），一个作业被 OOM 杀死 |

**Phase 20 执行纪律：** 每个作业启动前运行器检查 `pgrep`、内存与磁盘；批处理逐点串行；任何时刻只有 1 个 `cp2k.psmp`。

---

## 7. 未解决问题

1. `peak_rss` 仍只能靠 `ps` 2 s 采样；WSL1 不提供可靠的 `VmHWM`。若某步在 2 s 内冲高又回落，采样会低估。该限制已在字段 `peak_rss_source=ps_sampling` 中显式暴露。
2. 没有 `cgroup` 级别的内存上限；只能靠启动前闸门，不能硬限制。
3. `MemAvailable` 在 WSL1 不存在，派生值的误差来自 page cache 的可回收性；在内存紧张时应以 `mem_free` 为准。
4. 84/130 原子 T1 片段的内存仍未测量（T1 未获批准，Phase 20 不运行）。
