# Phase 21｜300 Ry 精度与 HPC 资源可行性报告

**日期：** 2026-12-09
**对象：** UPA Neutral c1 的 300 Ry 受力复核、300 Ry improper 锚点、资源闸门与 HPC 作业包
**结论：** 本机 **不能** 在安全资源条件下执行 46 原子 300 Ry 作业；**未运行**，已生成独立 HPC 包。**没有** 250/300 Ry 逐原子力对照。

---

## 1. 输入审计：`upa_neutral_c1_force300.inp`

| 项 | 值 |
|---|---|
| Phase 20 原输入 | `03_UPA分子研究/Phase20_UPA_QM/forces/upa_neutral_c1_force300.inp` |
| Phase 21 新输入 | `03_UPA分子研究/Phase21_UPA_QM/forces/upa_neutral_c1_force300.inp` |
| Phase 21 输入 SHA-256 | `f4eeb763ad5ed967ca89338b8589e5d68d496c4c8a0e3c4aef93724b1260a952` |
| 几何来源 | `03_UPA分子研究/Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-pos-1.xyz` |
| 与 Phase 20 `force250.inp` 几何差 | **0.0 Å**（46 原子逐坐标，元素顺序一致） |
| `RUN_TYPE` | `ENERGY_FORCE` |
| `CUTOFF` / `REL_CUTOFF` | 300 Ry / 80 Ry |
| `PSOLVER` | ANALYTIC |
| 基组 / 泛函 | TZV2P-MOLOPT-GTH / PBEsol-D3(BJ) |
| 输出 `.out` | **不存在** |
| Phase 21 状态 | **`NOT_RUN`** |

审计 JSON：`03_UPA分子研究/Phase21_UPA_QM/forces/force250_300_status.json`。

---

## 2. 为什么没有运行

### 2.1 历史实测峰值

| 任务 | cutoff | OMP | 峰值 RSS | 证据 |
|---|---:|---:|---:|---|
| Phase 20 UPA 250 Ry ENERGY_FORCE | 250 | 4 | **8 701 MB** | `forces/upa_neutral_c1_force250.resources` |
| Phase 20 UPA 250 Ry 预优化 | 250 | 4 | **8 701 MB** | `preopt/upa_neutral_c1_preopt250.resources` |
| Phase 20 UPA 250 Ry improper 单点 | 250 | 4 | 8 695–8 699 MB | `scan250/*.resources` |
| Phase 19 UPA 300 Ry improper 单点 | 300 | — | **10 109 MB** | `Phase19_improper_QM/scan/scan_neutral_dev05.resources` |
| CP2K 自报估计（250 Ry） | 250 | 4 | 7 791 MiB | `OPT| Estimated peak process memory` |
| CP2K 自报估计（300 Ry） | 300 | 4 | 9 687 MiB | Phase 20 记录 |

### 2.2 当前可用内存

| 项 | 值 |
|---|---|
| 物理内存 | 15.8 GB |
| 进入时 MemFree（WSL1） | ≈ 8.6 GB |
| WSL1 `MemAvailable` | **不存在** |
| Phase 20 使用的派生值 | `MemFree + Buffers + Cached`，可能高估 |
| Phase 21 口径 | **只用 `MemFree`**（保守） |

### 2.3 资源闸门判定

| 任务 | 历史峰值 | 估计 RSS | 安全余量 | 需要 | 当前 MemFree | 判定 |
|---|---:|---:|---:|---:|---:|---|
| UPA 250 Ry | 8 701 MB | ≥8 701 MB | 1 800 MB | **10 501 MB** | ≈8 590 MB | **拒绝** |
| UPA 300 Ry | 10 109 MB | ≥10 109 MB | 1 800 MB | **11 909 MB** | ≈8 590 MB | **拒绝** |

闸门实现：`07_科研代码/scripts/phase21_resource_gate.py`；运行器：
`07_科研代码/scripts/phase21_run_cp2k.sh`（`EST_RSS_MB` 必填、无 6000 MB 全局默认、WSL1 用 MemFree、拒绝并发）。

**因此：**

- 300 Ry ENERGY_FORCE **未运行**；
- 300 Ry 四个 improper 锚点 **未运行**；
- 46 原子 300 Ry 几何优化 **未运行**；
- 没有任何“300 Ry 精度验证完成”的结论。

---

## 3. 300 Ry improper 锚点（输入已生成，状态 `NOT_RUN`）

| 请求 signed deviation | 目标 torsion | 实际 torsion | 与 Phase 20 同几何点 |
|---:|---:|---:|---|
| −30° | 150° | 150.000° | Phase 20 request +30°（逐坐标 <1×10⁻⁶ Å） |
| −5° | 175° | 175.000° | Phase 20 request +5°（逐坐标 0.0 Å） |
| 0° | 180° | 180.000° | Phase 20 request 0°（逐坐标 0.0 Å） |
| +30° | −150° | −150.000° | Phase 20 request −30°（逐坐标 <1×10⁻⁶ Å） |

输入目录：`03_UPA分子研究/Phase21_UPA_QM/improper_anchors/`。
清单：`anchor_manifest.csv`。四个输入均为 300 Ry、`ENERGY`、PBEsol-D3(BJ)、TZV2P、30 Å、ANALYTIC、SMEAR OFF。

**已有的 300 Ry 锚点：** Phase 19 `scan_neutral_dev05`（signed +5° 几何），
能量 `−255.631737046131832 Ha`，输出 `03_UPA分子研究/Phase19_improper_QM/scan/scan_neutral_dev05.out`。
Phase 21 不重复该点。

**未完成：** 四个新锚点的 300 Ry 能量；因此不能声称 250 Ry 曲线已外推到 300 Ry。

---

## 4. 250/300 Ry 逐原子力对照：未完成

`phase21_force_compare.py` 已实现**逐原子**对照：

- 每个原子的三维力 `f250` / `f300`；
- 最大单分量误差；
- RMS 分量误差；
- 每个原子力矢量模差；
- 力分量相关系数；
- 原子索引/元素一致性；
- 同几何判定；
- 两个 cutoff 的能量、总力、计算时间与峰值 RSS（从 `.resources` 读取）。

由于 300 Ry 输出不存在，当前 JSON 明确写 `status=NOT_RUN`，**没有**任何对照数字。
不会用两个总梯度或能量差替代逐原子力表。

---

## 5. HPC 作业包

目录：`00_项目管理/Phase21_HPC_submission_bundle/`

内容：

| 子目录/文件 | 内容 |
|---|---|
| `inputs/upa_optimizers/` | 5 个单因素优化器候选 + 1 个 200 步生产候选（300 Ry） |
| `inputs/force300/` | 300 Ry ENERGY_FORCE（与 force250 同几何） |
| `inputs/improper_anchors/` | signed −30/−5/0/+30°，300 Ry |
| `inputs/fused_ring_scan/` | 13 点稠合芳环 improper 刚性扫描，300 Ry，仅输入 |
| `scripts/setup_env.sh` | CP2K/数据目录/OMP 模板 |
| `scripts/run_one.sh` | 单作业运行，拒绝覆盖，记录 exit code/SHA |
| `scripts/submit_one_slurm.sh` / `submit_all_slurm.sh` | SLURM，8 CPU、64 GB、48 h |
| `scripts/submit_one_pbs.sh` / `submit_all_pbs.sh` | PBS 等价脚本 |
| `job_manifest.csv` | 每个输入的 `mem_request=64G`、`cpus=8`、`status=NOT_RUN` |
| `SHA256SUMS.csv` | 逐文件 SHA-256 |

**没有提交任何远程作业；没有获得远程计算权限。**

---

## 6. 验收方法（HPC 返回后）

1. 用 `phase21_collect_cp2k.py` 重新采集；`OK_GEO_OPT` 必须四项全部通过。
2. 对 `force300` 用 `phase21_force_compare.py` 生成逐原子对照；必须报告最大分量、RMS、矢量模差、相关系数。
3. 四个 improper 锚点必须 `OK_ENERGY`、SCF 收敛、几何未变；与 250 Ry 同 signed deviation 点比较曲率与两侧差。
4. 任何作业失败必须保留 `.out`、`.exit_code`、`.resources`，不得删除失败日志。
5. 不得把 `NOT_RUN` 或 `submitted` 写成 `completed`。

---

## 7. 边界

- 本报告不声称 250 Ry 是生产精度。
- 本报告不声称 300 Ry 精度已验证。
- 本报告不声称 HPC 作业已运行或已获得结果。
- 本报告不把 CP2K 的 `Estimated peak process memory` 当作实测 RSS。
- 本报告不把 250 Ry 与 300 Ry 的总能量差写成受力收敛。
