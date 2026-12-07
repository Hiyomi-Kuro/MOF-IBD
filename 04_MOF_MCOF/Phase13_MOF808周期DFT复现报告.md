# Phase 13｜MOF-808 周期 DFT 复现报告

**日期：** 2026-12-07
**对象：** MOF-808 Model I（Yang et al. 2021 SI，P1 原胞）PBEsol-D3 周期 DFT 基准
**状态：** 软件与输入 **`READY`**；小体系 **`PASS`**；MOF-808 周期 SCF **`BLOCKED_BY_MEMORY`**
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 结果摘要

1. 安装并验证 **CP2K 2026.2**（conda-forge，GTH/MOLOPT，libxc，D3）。
2. 从 Yang 2021 SI 的 `I.cif` 生成 **312 原子 P1 原胞**（Zr24 O128 C96 H64，V=10,979.9 Å³）的 CP2K 输入，PBEsol-D3、GTH 赝势、Zr DZVP-MOLOPT-SR-GTH、C/H/O TZVP-MOLOPT-GTH、200 Ry、1×1×1 k 点。
3. **小体系验证通过**：H₂O 周期盒 SCF 10 步收敛，E = **−16.9930497949754 Ha**。
4. **MOF-808 周期 SCF 未完成**：在 312 原子、100 Ry smoke 设置下，SCF 初始化后因内存映射失败中止（`mmap errno 12`，ENOMEM）。本机空闲内存约 6.2 GB，不足以支撑该基组/截断的周期 SCF。
5. **没有**晶格优化、没有能带/PA、没有 T1 簇 DFT、没有 UPA 相互作用计算。

---

## 2. 软件

| 项 | 值 |
|---|---|
| CP2K | **2026.2**（conda-forge；source revision 7bdc449） |
| 特性 | OpenMP、libint、FFTW3、libxc、ELPA、ScaLAPACK、MPI、PLUMED2、spglib、libtorch |
| MPI | MPICH（conda 环境自带） |
| 运行方式 | WSL1 Ubuntu 24.04（`phase13-ubuntu`） |
| 数据文件 | `BASIS_MOLOPT`、`GTH_POTENTIALS`、`dftd3.dat` |
| 已知运行问题 | conda 包中的 `libint2.so.3`（391 MB）在 WSL1 下从硬链接 mmap 失败；复制到普通文件并设 `LD_LIBRARY_PATH=/opt/cp2k-libs` 后解决 |
| 许可证 | GPL-2.0（CP2K）；conda 包按 conda-forge 条款 |

---

## 3. Model I 结构审计

| 项 | 值 |
|---|---|
| CIF | `04_MOF_MCOF/结构文件/V9_来源派生结构/Yang2021_SI原始CIF/SI-structures/01 periodic MOF-808 models/I.cif` |
| 空间群 | P1（`_symmetry_space_group_name_H-M 'P 1'`） |
| 晶胞 | a=25.001, b=25.000, c=24.997 Å；α=59.70, β=59.72, γ=59.77°；V=10,979.9 Å³ |
| 原子 | 312：Zr 24、O 128、C 96、H 64 |
| 电荷和 | −1.7×10⁻⁵ e（CIF 自带 `_atom_site_charge`） |
| 组成解释 | 每个 Zr6 为 Zr6O4(OH)4(BTC)2(HCOO)6；×4 = Zr24C96H64O128 |
| 端基 | 6 个 formate/SBU + 4 个 μ3-OH + 4 个 μ3-O；无未配位 Zr 开放位点 |
| 化学完整性 | 元素、端基、电荷记账与 Phase 12B 的 T1 方案一致；**未经结构化学负责人签字** |

**注意：** 这是 Yang 2021 的**理论模型**，不是本项目 MOF-808 批次的实验结构；CIF 由 RASPA-1.0 生成，不带实验反射数据。

---

## 4. 输入与协议

| 参数 | 值 | 依据 |
|---|---|---|
| 泛函 | PBEsol | Yang 2021 |
| 色散 | D3（zero damping，s6=1.0，sr6=1.345，s8=0.612） | Yang 2021 |
| 赝势 | GTH-PBE（Zr q12、O q6、C q4、H q1） | Yang 2021 / CP2K 标准 |
| 基组 | Zr DZVP-MOLOPT-SR-GTH；C/H/O TZVP-MOLOPT-GTH | Yang 2021 |
| 截断 | 200 Ry（生产）；100 Ry（smoke） | Yang 2021：200 Ry |
| k 点 | 1×1×1（Γ） | 原胞 25 Å，Γ 足够 |
| 自洽 | EPS_SCF 1e-6；MAX_SCF 50 | 生产 |
| 几何 | 先做单点/SCF；晶格优化需 GEO_OPT | 本阶段未执行 |

输入文件：

- `04_MOF_MCOF/Phase13_DFT/00_inputs/mof808_modelI_pbesol_d3_prod.inp`（SHA `78027322…ba64`）
- `04_MOF_MCOF/Phase13_DFT/00_inputs/mof808_modelI_pbesol_d3_smoke.inp`（SHA `577927ab…db54`）
- 生成脚本：`07_科研代码/scripts/phase13_prepare_cp2k_inputs.py`

---

## 5. 实际运行

### 5.1 小体系验证（PASS）

输入：`run02_water_smoke/cp2k_water_smoke.inp`（3 原子，10 Å 盒，100 Ry）

```
*** SCF run converged in    10 steps ***
Total energy:  -16.99304979497541
ENERGY| Total FORCE_EVAL ( QS ) energy [hartree]  -16.993049794975406
```

**判定：** CP2K 二进制、基组/赝势、D3 数据、MPI/线程与输入语法均可用。

### 5.2 MOF-808 周期 SCF（BLOCKED）

命令：

```bash
mpiexec.hydra -np 8 cp2k.popt -i mof808_modelI_pbesol_d3_smoke.inp -o cp2k_smoke.out
```

结果：

- 输入解析通过；CELL/DFT/D3/SCF 参数均被正确识别；
- 在 SCF 初始化后进程段错误；
- CP2K 回溯自身报 `Could not print backtrace: mmap, errno: 12`（ENOMEM）；
- 串行与 8 ranks 均复现；
- 当时主机空闲内存约 **6.2 GB**。

**判定：** 不是输入语法错误，也不是“没装好”；是**内存不足**。以 312 原子、TZVP-MOLOPT、100 Ry 的周期 SCF，6 GB 级空闲内存不够。

### 5.3 资源估算

| 项 | 估算 |
|---|---|
| 生产设置 | 200 Ry、TZVP-MOLOPT、312 原子 |
| 内存 | 至少数十 GB；本机 15.8 GB（空闲 6.2 GB）不足 |
| 单点 SCF | 即使内存足够，预计数十至数百 CPU-core·h |
| 晶格优化 | 每步多次 SCF × 数十步；本机不可行 |
| 建议 | 32–64 核、≥128 GB 内存节点；或先用 SZV/DZVP + 低截断做收敛性筛查，再上生产 |

---

## 6. T1 簇模型审核（未批准，未运行）

Phase 12B 的 T1 方案：`Zr6O4(OH)4(HCOO)6(OAc)6`，电荷 0，单线态。

| 审核项 | 状态 |
|---|---|
| 总电荷 | 0（Zr6⁴⁺=+24；O²⁻×4=−8；OH⁻×4=−4；HCOO⁻×6=−6；OAc⁻×6=−6 → 0） |
| 配位数 | 每个 Zr 8 配位（4 个 μ3-O/OH + 4 个羧酸 O）；与 6-连接 SBU 一致 |
| 氧化态 | Zr(IV)；无混合价 |
| 自旋 | 单线态（d⁰） |
| 端基 | 6 formate + 6 acetate；乙酸是否与真实端基一致**未经结构化学负责人确认** |
| 坐标来源 | 尚未从 Model I CIF 截取并加氢/封端；**没有批准坐标** |
| ORCA | 未安装；无合法学术许可，**不运行** |

**结论：** T1/T2 簇吸附计算**未启动**。没有簇 DFT 结果，也没有 BSSE/隐式溶剂数值。

---

## 7. 与 Yang 2021 的比较

**没有可比较的数值。** 本阶段没有完成任何 MOF-808 周期 DFT 能量、晶格或 PA 计算，因此不能声称“复现 Yang 2021”。小体系水分子验证只证明软件可用，不是 MOF-808 基准。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| CP2K 是否安装并验证？ | **是**（2026.2；水分子 SCF 收敛） |
| MOF-808 周期输入是否生成？ | **是**（312 原子 P1 原胞，PBEsol-D3） |
| 是否完成周期 DFT 基准？ | **否**（`BLOCKED_BY_MEMORY`） |
| 是否完成 T1 簇审核/DFT？ | **否**（未批准；无 ORCA 许可） |
| 是否具备 UPA 局部相互作用 DFT 条件？ | **否** |

**边界：** 本文件不提供任何结合能、吸附自由能、晶格常数或电子结构结论；只有软件验证、输入与阻断证据。
