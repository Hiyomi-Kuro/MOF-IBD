# Phase 14｜MB-pol / MBX 复现报告

**日期：** 2026-12-08  
**对象：** MBX v1.4.0（MB-pol）+ LAMMPS 接口；MOF-808 1040 水作者示例  
**状态：** MBX 编译 **`PASS`**；单元测试 **34/34 PASS**；水三聚体能量/力 **`PASS`**；NVE 能量守恒 **`PASS`（小体系）**；1040 水 MOF-808 **`SMOKE_PASS`**；NPT **`NOT_STARTED`**  
**证据标签：** `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 13 的 MBX 分支在本阶段**真正跑通**：MBX v1.4.0 从源码编译成功，**34/34 个官方单元测试通过**；水三聚体的 MB-pol 能量与官方期望值相差 **2×10⁻⁹ kcal/mol**，梯度逐分量相差约 **10⁻⁸**；3 水 NVE 100 fs 的总能最大偏差 **0.041 kcal/mol**。LAMMPS + MBX 接口也对 1040 水 MOF-808 完成了 **20 步（10 fs）smoke**，能量有限、进程正常退出；但串行速度只有 **0.53 steps/s**，且初始压力约 1.8×10⁴ atm，说明作者示例结构在 MB-pol 下**远未平衡**。因此：

- **不能**声称完成了 Pan 2025 的 MB-pol 生产复现；
- **没有**运行 NPT；
- **没有**得到可比较的水结构/RDF；
- 作者示例的 0.5 fs、柔性 MB-pol 与论文 SI 的 1 fs、固定水几何是**两条不同协议**，本报告不混用。

---

## 2. 来源与版本锁定

| 项 | 值 |
|---|---|
| MBX 源码 | `github.com/paesanilab/MBX` `master`（2026-12-01 push） |
| 源码 tarball SHA-256 | `FC1B722A8D96A8E901FD52A907AAAD5914554C9CB1125D9BA369AC61D7ED3E2A` |
| 版本 | **v1.4.0** |
| 许可证 | University of California academic/non-profit license（已读 `LICENSE`） |
| LAMMPS | **13 Nov 2026**（develop 分支源码构建） |
| LAMMPS 构建 | `PKG_MBX=yes`，`BUILD_MPI=no`（串行），`BUILD_OMP=yes` |
| LAMMPS 可执行 | `/opt/src/lammps-develop/build-mbx/lmp`，SHA-256 `11a89279…9b39` |
| MBX 库 | `/opt/mbx/lib/libmbx.a`，SHA-256 `32671bb2…914c` |
| 编译器 | g++ 13.3.0，OpenMPI 4.1.6（系统 MPI 仅用于依赖，LAMMPS 为串行） |
| 数据文件 | 作者仓库 commit `43f9413…`（与 Phase 13 账本一致） |

**没有覆盖 Phase 13 的 stock LAMMPS**：新构建位于独立目录。

---

## 3. 编译过程与已解决的构建阻断

### 3.1 gcc 13 / WSL1 的 cc1plus mmap 失败

MBX 的 `potential/2b`、`potential/3b`、`potential/4b` 中若干**生成的多项式源文件**（最大 1.7 MB）在 `-O1/-O2` 下触发：

```
g++: internal compiler error: Segmentation fault
mmap: Cannot allocate memory
```

`-O0` 可正常编译。处理方式：**仅对这些超大 TU 使用 `-O0`**，其余保持 `-O2`；共 7 个文件回退：

1. `poly_2b_A1B3_A1B3_deg4_grad_v1.cpp`
2. `poly_2b_A1B4_C1D2_deg4_grad_v1.cpp`
3. `poly_3b_A1_B1C2X2_B1C2X2_deg4_grad_v1.cpp`
4. `poly_3b_A1B2_A1B2_A1B2_deg4_grad_v1.cpp`
5. `poly_3b_A1B4_C1D2_C1D2_deg3_grad_v1.cpp`
6. `poly_3b_A1B2_A1B2_A1B2_deg4_grad_vmbpbe.cpp`
7. `poly_4b_A1B2_A1B2_A1B2_A1B2_deg4_grad_v1.cpp`

**影响：** 这些项在 `-O0` 下数值相同但较慢；因此本报告的 1040 水速度**不代表**优化后的 MBX 性能。

### 3.2 LAMMPS 构建依赖

- WSL 初始没有 `python3`、`libopenmpi-dev`、`pkg-config`、`libtool`、`gdb`；已通过 `apt` 安装到隔离的 `phase13-ubuntu`（**未改 Windows 功能，未动 `.wslconfig`**）。
- LAMMPS CMake 通过 `pkg-config` 找到 `/opt/mbx/lib/pkgconfig/mbx.pc`，配置日志确认 `Found mbx, version 1.4.0` 与 `Enabled packages: ... MBX ...`。
- 构建用时 **1555 s**（`-j2`），退出码 0。

---

## 4. 分级验证

### A. MBX 官方单元测试

`make check`：

```
# TOTAL: 34
# PASS:  34
# FAIL:  0
```

覆盖 LJ、LJTools、PME（含/不含极化、findif）、1b/2b/3b 多项式、PS、system、systools、tools、topology。**这是本阶段最硬的工具链证据。**

### B. 小体系能量与力

输入：MBX 官方 `examples/PEFs/001_mbpol`（3 水，非周期，`mbx.json` 截断 100 Å）。

| 量 | 本项目 | 官方期望 | 差值 |
|---|---:|---:|---:|
| 能量 / kcal·mol⁻¹ | **6.4733223852** | 6.4733223872 | **−2×10⁻⁹** |
| O 梯度 x | 1.80179684e+01 | 1.80179684e+01 | <1e-8 |
| 代表性 H 梯度 z | −1.65831560e-01 | −1.65831559e-01 | ~1e-8 |

**判定：`PASS`。** 能量和力都在打印精度内复现。

### C. 小体系 NVE 能量守恒

| 项 | 值 |
|---|---|
| 体系 | 3 H2O（9 原子），MB-pol，非周期，cutoff 100 Å |
| 步长 | 0.5 fs |
| 步数 | 200（100 fs） |
| E_total 初/末 | 13.627271 / 13.633527 kcal·mol⁻¹ |
| 最大绝对偏差 | **0.0412 kcal·mol⁻¹** |
| 线性漂移 | 0.0231 kcal·mol⁻¹·ps⁻¹ |
| 每原子漂移 | **0.00257 kcal·mol⁻¹·atom⁻¹·ps⁻¹** |
| 温度范围 | 212–664 K（9 原子小体系，涨落大） |

**判定：`PASS`（仅小体系）。** 不能用它推断 1040 水体系的长期守恒。

### D. MOF-808 + 1040 水 smoke

输入：作者 `updated_parameters_2025/inputs/in.mof_water`，仅把 `run 2000 → 20`、`thermo 5 → 1`；其余（0.5 fs、MBX 9 Å、`hybrid/overlay mbx + lj/cut + coul/exclude`、`dp1`/`h2o` 映射）保持。

| 项 | 值 |
|---|---|
| 原子数 | **4368**（1248 MOF + 3120 水） |
| 步数 | **20（10 fs）** |
| 退出 | 正常，0 dangerous builds |
| 势能 | −61,358.8 → −61,530.1 kcal·mol⁻¹ |
| 总能 | −58,468.3 → −58,471.1 kcal·mol⁻¹ |
| 温度 | 226.5 → 239.7 K |
| 压力 | **18,285 → −3,287 atm** |
| 速度 | **0.534 steps/s**（1 MPI × 4 OMP） |
| 1 ps 外推 | ≈ 1.04 h；1 ns ≈ 43 天 |

**判定：`SMOKE_PASS`。** 能读入、能计算、能量有限、能退出；但：

- 初始压力 1.8×10⁴ atm，说明该结构**没有在 MB-pol 下平衡**；
- 作者 README 明确写“示例不是生产级协议”；
- 10 fs 不足以讨论水结构或 RDF。

**协议差异（必须分开）：**

| 项 | 论文 SI（MB-pol/MB-nrg） | 作者仓库示例 |
|---|---|---|
| 水几何 | 固定（PIMD 平均） | 柔性 MB-pol |
| 时间步长 | 1 fs | **0.5 fs** |
| 截断 | 9 Å LJ/Coulomb | 9 Å |
| 时长 | 1–2 ns | 示例 |

### E. NPT

**`NOT_STARTED`。** 理由：

1. 串行 0.53 steps/s，10 ps NPT 需约 5.2 h；不构成有意义的统计；
2. D 的初始压力远离 1 atm，先要做 MB-pol 下的退火/平衡，而不是直接 NPT；
3. 本机同时运行 3×200 ps TIP4P-Ew 生产（Phase 14 P1），不得再启动大型计算。

---

## 5. 与 TIP4P-Ew 的可比性

| 项 | TIP4P-Ew（Phase 13/14） | MB-pol（本阶段） |
|---|---|---|
| 水模型 | 刚性四点，SHAKE | 柔性多体 |
| 步长 | 1 fs | 0.5 fs（示例） |
| 1040 水速度 | **21 steps/s**（8 ranks） | **0.53 steps/s**（串行） |
| 20 ps 可行性 | 是 | 否（本地） |
| 初始势能（同结构） | −62,497 kcal/mol（20 ps 平均） | −61,359 kcal/mol（第 0 步） |
| 水结构 RDF | 已有 20 ps | **无**（太短） |

**不能**用这两个势能绝对值判断哪个模型“更准”；它们对应不同的能量零点与物理模型。**不能**声称 MBX 复现了 Pan 2025 的生产结果。

---

## 6. 判定

| 问题 | 判定 |
|---|---|
| MBX 是否能编译？ | **是**（v1.4.0，LAMMPS 13 Nov 2026） |
| 官方单元测试？ | **34/34 PASS** |
| 小体系能量/力？ | **PASS**（2e−9 / 1e−8） |
| NVE 能量守恒？ | **PASS（3 水，100 fs）** |
| 1040 水 smoke？ | **SMOKE_PASS**（10 fs，未平衡） |
| 1040 水 NPT/生产？ | **NOT_STARTED / 本地不可行** |
| 能否替代 TIP4P-Ew 生产？ | **不能** |
| 是否声称复现 Pan 2025 MB-pol？ | **不能** |

**总体：`CONDITIONAL_PASS`（工具链打通，生产未完成）。**
