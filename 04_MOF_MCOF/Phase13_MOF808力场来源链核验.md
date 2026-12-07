# Phase 13｜MOF-808 力场来源链核验

**日期：** 2026-12-07
**对象：** MOF-808 水的柔性力场（Frank & Paesani 2024；Pan et al. 2025；Paesani Lab 数据仓库 2025 更新）
**状态：** 参数来源链 **`VERIFIED`**；生产级 MB-pol 复现 **`BLOCKED`**（无 MBX）；TIP4P-Ew 分支 **`RUN`**
**证据标签：** `MODEL_ONLY` / `LITERATURE_ONLY`；无湿实验。

---

## 1. 一句话结论

Pan 2025 SI 的 **106 个参数行**（电荷/LJ/键/角/二面角/improper）在本阶段与作者仓库的 LAMMPS 系数文件**逐行匹配（106/106）**；来源可追溯到 Frank & Paesani 2024 的方法（VASP PBE-D3 优化、Gaussian 16 ωB97X-D/def2-TZVP CM5 电荷、300 个畸变簇的遗传算法拟合、Zr LJ 取自 UFF、配体取自 GAFF）。**但**：作者仓库的 MB-pol 示例依赖 MBX 的 `coul/exclude` 语义；stock LAMMPS 必须显式 `special_bonds amber` 才能得到物理压力。因此“参数来源已验证”不等于“MB-pol 生产模拟已复现”。

---

## 2. 三个来源的角色

| 来源 | 版本/证据 | 用途 | 限制 |
|---|---|---|---|
| Frank & Paesani 2024, *J. Chem. Phys.* 160, 094703 | NSF-PAR 接受稿 `10529164`（**不是**出版社最终版） | 力场**开发方法**的原始描述 | 预印本/接受稿不能等同最终发表版；需在引用时注明 |
| Pan et al. 2025, *Chem. Sci.* 16, 12129 | 出版社 PDF + 36 页 SI | 参数值（Table S1–S5）、TIP4P-Ew/MB-pol 两条协议 | SI 不含簇坐标、不含 MBX 的 `coul/exclude` 实现 |
| Paesani Lab `Data_Repository` commit `43f9413…` | CC-BY-4.0；2025 示例 | LAMMPS 数据文件、键合系数、LJ 系数、混合项 | README 明示“compact examples, not production-ready protocols” |

---

## 3. Frank 2024 的方法核验

| 项目 | 原文表述 | 本阶段判定 |
|---|---|---|
| 周期结构优化 | VASP，PBE + D3，PAW，400 eV，1×1×1 k 点，力收敛 0.04 eV/Å | `VERIFIED_FROM_PRIMARY_SOURCE` |
| 电荷 | CM5，Gaussian 16，ωB97X-D/def2-TZVP，MOF-808 簇模型 | `VERIFIED_FROM_PRIMARY_SOURCE` |
| Zr 键合项 | 遗传算法拟合 ωB97X-D/def2-TZVP 单点，**300 个畸变构型** | `VERIFIED_FROM_PRIMARY_SOURCE` |
| Zr LJ | 取自 **UFF** | `VERIFIED_FROM_PRIMARY_SOURCE` |
| 配体键合/LJ | 取自 **GAFF** | `VERIFIED_FROM_PRIMARY_SOURCE` |
| 水 | MB-pol（柔性、可极化） | `VERIFIED_FROM_PRIMARY_SOURCE` |
| 框架–水 LJ | 水用 **TIP4P/2005** LJ 参数做 Lorentz–Berthelot 混合 | `VERIFIED_FROM_PRIMARY_SOURCE` |
| 动力学 | 0.2 fs；9 Å；298.15 K；NVT/NPT/NVE；Nosé–Hoover 链 4 | `VERIFIED_FROM_PRIMARY_SOURCE` |
| 退火 | 1000 K 10 ps → 500 K 20 ps → 300 K 20 ps | `VERIFIED_FROM_PRIMARY_SOURCE` |
| 生产 | 1 ns NPT；动力学 10×50 ps NVE；2PT 熵 | `VERIFIED_FROM_PRIMARY_SOURCE` |

**结论：** Phase 12B 列出的三个“来源缺口”（电荷方法、DFT 级别、Zr LJ 归属）在 Frank 2024 中均有明确说明，现全部关闭。**仍未取得**：簇模型坐标、300 个畸变构型、GA 拟合目标值、CM5 原始输出。这些属于“可复现开发过程”的缺口，不影响使用已发表参数，但意味着**不能独立重做拟合**。

---

## 4. Pan 2025 SI → 作者仓库：逐参数一致性

脚本：`07_科研代码/scripts/phase13_check_forcefield_consistency.py`
输出：`Phase13_MOF808_力场清单_v2.csv`、`Phase13_MOF808_力场一致性检查.json`

| 参数类 | 行数 | 匹配 | 说明 |
|---|---:|---:|---|
| 电荷 / ε / σ/2 | 36 | 36 | 11 个 MOF 类型 + ca1/ca2 两套电荷 |
| 键 | 11 | 11 | LAMMPS `K = SI K / 2` |
| 角 | 27 | 27 | 同一 K/2 约定；含按角度区间拆分的 O–Zr–O |
| 二面角 | 29 | 29 | K 直接传递 |
| improper | 3 | 3 | 按原子集合匹配（cvff 顺序不敏感） |
| **合计** | **106** | **106** | 0 冲突 |

### 4.1 两个必须写明的换算

1. **σ 与 σ/2：** SI Table S1 列头写的是 `sigma/2`（LJ 半径）。LAMMPS `pair_coeff ... epsilon sigma` 需要**全 σ**。作者仓库的 Zr 值为 2.783 Å = 2 × 1.3915 Å，证明换算为 `σ_LAMMPS = 2 × σ_SI`。本阶段检查脚本对每个类型都验证了 `2×σ/2 == 仓库 σ`。
2. **K 与 K/2：** SI 用 `E = ½ k (x−x₀)²` 约定，LAMMPS harmonic 用 `E = K (x−x₀)²`。作者仓库的 Zr–o1 为 75.5145315 = 151.029/2。键与角全部按 `K_LAMMPS = K_SI / 2` 核对通过。

### 4.2 电荷：水合文件与 SI 一致，空框架文件有缺陷

| 类型 | SI Table S1 | `mof808_1040wat.data` | `mof808_empty.data` |
|---|---:|---:|---:|
| c2 | 0.262510 | 0.262510 | **0.272509** |
| h | 0.247635 | 0.247635 | **0.247968** |
| ho | 0.335613 | 0.335613 | 0.335614 |
| 总电荷 | 0 | **0.000000** | **+0.991936** |

**结论：** 空框架文件是旧版本（或笔误），不能直接用于 PPPM；本阶段从水合文件派生空框架（保留 SI 电荷与 image flags），并在输入中不再使用原始空框架文件。原始文件按字节保留，未覆盖。

---

## 5. `special_bonds`：一个会改变物理结论的隐藏项

作者仓库的 MBX 输入使用：

```
pair_style hybrid/overlay mbx 9.0 lj/cut 9.0 coul/exclude 9.0
pair_coeff 1*11 1*11 coul/exclude
#special_bonds amber      ← 被注释
```

`coul/exclude` 是 MBX 提供的 pair style，内部按 AMBER 规则处理 1-4 缩放。Stock LAMMPS 没有这个 style；若沿用默认 `special_bonds 0 0 0`，本阶段在空框架上得到：

| `special_bonds` | 压力 / atm | E_coul(real) | E_long | E_pot |
|---|---:|---:|---:|---:|
| 默认 `0 0 0` | **+52,641** | +69,785 | −19,412 | +58,664 |
| `amber` | **−333** | −38,569 | −19,412 | −49,346 |

（单位 kcal/mol；1248 原子，0 步，35.15 Å 盒子。）

**判定：** 对 stock LAMMPS 的 TIP4P-Ew 分支，`special_bonds amber` 是**必需**项；它不是“调参”，而是补齐作者 `coul/exclude` 的 1-4 语义。此结论来自 0 步能量分解，不是根据轨迹结果反推。**仍未验证**的是 MBX `coul/exclude` 与 LAMMPS AMBER 缩放在所有 1-4 对上的逐项等价性；需要 MBX 源码或作者确认。

---

## 6. 每条参数现在的证据标签

| 参数 | 标签 | 依据 |
|---|---|---|
| 11 类 MOF 电荷 | `VERIFIED_FROM_SUPPORTING_INFORMATION` + `VERIFIED_FROM_AUTHOR_REPOSITORY` | SI Table S1；水合数据文件逐类型一致 |
| 11 类 MOF ε、σ | 同上 | SI Table S1；仓库 like-pair 系数；σ=2×σ/2 |
| 11 个键 | 同上 | SI Table S2；仓库 `coefficients`；K/2 |
| 27 个角 | 同上 | SI Table S3；仓库 `coefficients`；K/2；O–Zr–O 按区间拆分 |
| 29 个二面角 | 同上 | SI Table S4；仓库 `coefficients` |
| 3 个 improper | 同上 | SI Table S5；仓库 `coefficients` |
| 电荷**推导方法** | `VERIFIED_FROM_PRIMARY_SOURCE` | Frank 2024：CM5/ωB97X-D/def2-TZVP |
| Zr LJ 的 UFF 归属 | `VERIFIED_FROM_PRIMARY_SOURCE` | Frank 2024 Methods |
| 配体 GAFF | `VERIFIED_FROM_PRIMARY_SOURCE` | Frank 2024 Methods |
| GA 的 300 构型 | `VERIFIED_FROM_PRIMARY_SOURCE` | Frank 2024 Methods |
| 簇坐标/拟合目标值 | `NOT_VERIFIED` | 未公开在仓库/SI |
| `coul/exclude` 与 AMBER 的逐项等价 | `NOT_VERIFIED` | 无 MBX 源码/作者确认 |
| MB-pol 生产输入 | `NOT_VERIFIED` | 仓库示例非生产协议；无 MBX |

---

## 7. 与水模型的分支边界

- **TIP4P-Ew 分支**：本阶段实际运行；框架–水交叉项按 Lorentz–Berthelot 用 TIP4P-Ew O（σ=3.16435 Å, ε=0.16275 kcal/mol）重算，**没有**复用仓库中 MB-pol 的混合项（σ_O=3.26393, ε_O=0.26948）。
- **MB-pol/MB-nrg 分支**：未运行。需要 MBX + LAMMPS 联合构建；本机 stock LAMMPS 不含 MBX。
- 两条分支的截断、时间步长、水几何均不同，禁止混用。

---

## 8. 结论与边界

| 问题 | 回答 |
|---|---|
| Frank 2024 的力场开发方法是否核验？ | **是**（接受稿；方法逐项核对） |
| Pan 2025 的 138 行清单是否与作者仓库一致？ | **106/106 参数行匹配**；32 行是协议设置，不做数值比对 |
| 能否称“已验证力场”？ | **参数来源链已验证**；**生产级 MB-pol 未验证**；TIP4P-Ew 分支已实际运行并通过晶格基准 |
| 能否重做 GA 拟合？ | **不能**（缺簇坐标/训练集） |
| 能否用于 UPA 生产 MD？ | **不能**（无药物参数、无交叉项验证、无 MBX） |

**边界：** 本文件不产生任何载药、扩散、稳定性或自由能数值。
