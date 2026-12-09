# Phase 20｜UPA QM 几何优化与电子结构报告

**日期：** 2026-12-09
**体系：** UPA Neutral c1（46 原子，C17H19F3N6O），charge 0，multiplicity 1
**方法：** PBEsol-D3(BJ) / TZV2P-MOLOPT-GTH / GTH-PBE 赝势 / ANALYTIC Poisson / SMEAR OFF
**状态：** 见 §6（`PREOPT_ONLY` 或 `OK_GEO_OPT`）
**边界：** 本报告不包含频率、构象扩展、N9⁺、溶剂化或任何 UPA–Zr₆ 相互作用能。

---

## 1. 结论摘要

| 问题 | 结论 |
|---|---|
| Phase 19 的 restart 能否直接续算？ | **否**。缺波函数/密度，只有坐标与电荷；几何与轨迹最后一帧一致 |
| Phase 19 的 BFGS.Hessian 是否 0 字节？ | **否，153 456 B**（任务书假设有误，见 §2） |
| Phase 20 从哪开始？ | 轨迹中**唯一一帧**（第 1 步后，E = −255.6394388496 Ha），新 PROJECT 名，不覆盖旧文件 |
| 是否先做成本测试？ | **是**。250 Ry / 30 Å `ENERGY_FORCE`：555 s，峰值 RSS 8 674 MB |
| 250 Ry 与 300 Ry 同几何能量差 | **1.718 kcal/mol**（同一几何 x₁：−255.6421761781 vs −255.6394388496 Ha） |
| 真实原子受力是否比较？ | 见 §5（同几何 250 Ry 力表 vs 300 Ry 优化器梯度） |
| Neutral c1 是否真正收敛？ | **否**。8 步后有界停止，最大力 8.40×10⁻³ Ha/bohr，是阈值 4.5×10⁻⁴ 的 **18.7 倍** |
| 是否执行频率？ | **否**，`FREQUENCY_PENDING` |
| 是否执行 N9⁺？ | **否**，前置条件未满足（见 §7） |

---

## 2. 重启文件审计

命令：

```
python 07_科研代码/scripts/phase20_build_upa_inputs.py restart-audit \
  --restart 03_UPA分子研究/Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-1.restart \
  --hessian 03_UPA分子研究/Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-BFGS.Hessian \
  --json 03_UPA分子研究/Phase20_UPA_QM/restart_audit_phase20.json
```

结果（`restart_audit_phase20.json`）：

| 项 | 值 |
|---|---|
| restart 大小 / SHA-256 | 8 714 B / `f473d1f0d6d7cfa1952cda00291cd228f05e309ecba0d540a6c5b7636d5e6c4c` |
| 原子数 | 46 |
| CHARGE / MULTIPLICITY | 0 / 1 |
| RUN_TYPE / STEP_START_VAL | GEO_OPT / 1 |
| 含波函数 | **否**（输入 `&PRINT &RESTART OFF`；目录无 `-RESTART.wfn`） |
| 含电子密度 | **否** |
| 坐标与轨迹最后一帧一致 | **是**（<1e-6 Å） |
| `usable_for_restart` | **false** |
| Hessian 大小 | **153 456 B**（SHA-256 `863718303bc283bda792482793e16e2458c84de69a9eeb9c40c54770252821ad`） |

**判定：** 不使用该 restart。理由不是“文件损坏”，而是它不含波函数/密度，且 Phase 19 的第 3 步几何从未写出。用 SCF 能量反推一个未保存的坐标是禁止的。

**Task-brief correction:** 任务书说 Hessian 为 0 字节；实际为 153 456 B。这不改变结论：没有波函数和最后一帧坐标，单靠 Hessian 不能安全续算，而且沿用旧 PROJECT 名会写入 Phase 19 目录，违反“不覆盖”。

---

## 3. 起点几何与输入

| 项 | 值 |
|---|---|
| 几何来源 | `03_UPA分子研究/Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-pos-1.xyz` |
| 轨迹 SHA-256 | `5c621612bd54e228f46153fa76f6b9c1de51145db5a0ceb60877e343094fd0f8` |
| 帧注释 | `i = 1, E = -255.6394388496` |
| 坐标处理 | **不平移**（保持与 Phase 19 第 3 次 SCF 完全相同的坐标，便于受力/能量对比） |
| 原子顺序 | 与 `UPA_neutral.prmtop` 的 `ATOMIC_NUMBER` 逐原子一致（未通过则脚本拒绝写输入） |

输入文件：

| 用途 | 路径 | SHA-256 |
|---|---|---|
| 250 Ry 单点+受力 | `03_UPA分子研究/Phase20_UPA_QM/feasibility/upa_neutral_c1_ef250.inp` | `5c20e7492970745f58f09aa8813334f933685fc876c77390bcf3f8993884af5d` |
| 250 Ry 有界优化 | `03_UPA分子研究/Phase20_UPA_QM/preopt/upa_neutral_c1_preopt250.inp` | `c8f294bd859cd440a6963a4dc61d5a5d20f2d0d2bf6f1c9a9f078ffa6591f5cc` |

两份输入都使用 `phase20_` PROJECT 前缀，不写入 Phase 19 目录。

---

## 4. 成本测试（P4 6.2 要求先做）

### 4.1 实测

| 项 | 值 |
|---|---|
| 输入 | `upa_neutral_c1_ef250.inp`（ENERGY_FORCE，250 Ry / REL 80 / 30 Å / TZV2P / ANALYTIC） |
| 退出码 | 0 |
| 墙钟 | **555 s** |
| 峰值 RSS | **8 674 MB**（`ps_sampling`） |
| SCF | 21 步收敛 |
| 能量 | **−255.642176178070 Ha** |
| 色散能 | −0.0274254932 Ha |
| CP2K 自报内存估计（同级别 geo_opt 第 0 步） | 7 791 MiB（250 Ry）；Phase 19 的 300 Ry 为 9 687 MiB |

### 4.2 同几何 cutoff 对比

几何 x₁ = Phase 19 轨迹最后一帧 = Phase 19 第 1 个几何步之后的坐标。两种 cutoff 都在这一坐标上计算：

| cutoff | 能量 / Ha | 与 250 Ry 差 |
|---|---:|---:|
| 250 Ry（Phase 20，`ENERGY_FORCE`） | −255.642176178070 | — |
| 300 Ry（Phase 19，`OPT| Step number 1`） | −255.639438849637 | **−2.7373×10⁻³ Ha = −1.718 kcal/mol** |

**解读与自我更正：**

- 初稿曾把 250 Ry 在 x₁ 的能量与 300 Ry 在 x₂ 的能量（−255.6422310901 Ha）相比，得到 0.034 kcal/mol。**那是不同几何，比较无效**；已更正。
- 同一几何下 250→300 Ry 差 **1.718 kcal/mol**，与 Phase 18 在另一结构上的 1.09 kcal/mol 同量级。**250 Ry 不是生产精度。**
- 这同时说明：**不能用“总能量看起来接近”推断受力接近**。受力对比见 §5。

### 4.3 与 Phase 19 的资源差异

| 作业 | cutoff | 墙钟 | 峰值 RSS | 来源 |
|---|---:|---:|---:|---|
| Phase 19 单点（UPA 本体 improper dev05） | 300 Ry | 1 500 s | 10 109 MB | `.resources` 文件 |
| Phase 20 单点+受力 | 250 Ry | 555 s | 8 674 MB | `.resources` 文件 |
| Phase 19 geo_opt 第 1 步 | 300 Ry | 596 s | — | `OPT| Used time` |

250 Ry 比 300 Ry 快约 2.7 倍、省约 1.4 GB；这与“先在 250 Ry 做预优化”的策略一致。**但 250 Ry 不是生产精度**，本报告不据此宣称最终收敛。

---

## 5. 真实原子受力比较（同几何 x₁）

### 5.1 让 CP2K 真正打印逐原子力

Phase 18/19 的输出里没有 `ATOMIC FORCES in [a.u.]`，因为默认 `PRINT_LEVEL MEDIUM` 不打印力表。Phase 20 在不修改 Phase 19 冻结的渲染器（其 SHA 清单不可重写）的前提下，向 `&FORCE_EVAL` 注入：

```
  &PRINT
    &FORCES ON
    &END FORCES
  &END PRINT
```

真实输出格式为 `FORCES| Atomic forces [hartree/bohr]`，每行带 `|f|`。语法与水二聚体真实运行见 `.tmp/runs/2026-12-09/phase20/forcetest/`。

### 5.2 定义验证（水二聚体，同几何同时有两种输出）

| 量 | 由力表计算 | `OPT|` 块 | 一致？ |
|---|---:|---:|---|
| max \|component\| | 0.0041723350 | 0.0041723349 | **是**（1×10⁻¹⁰） |
| RMS component | 0.0018875591 | 0.0018875591 | **是** |

因此 `OPT| Maximum/RMS gradient` 与力表的 max|component| / RMS component **是同一量**，可以跨输出块比较。

### 5.3 结果

几何 x₁（Phase 19 轨迹最后一帧）上：

| 量 | 250 Ry（Phase 20 力表） | 300 Ry（Phase 19 `OPT|` 梯度） | 差 |
|---|---:|---:|---:|
| max \|F_component\| / Ha·bohr⁻¹ | **0.0166272196** | **0.0177484882** | −0.0011213（**−6.3%**） |
| RMS F_component / Ha·bohr⁻¹ | **0.0050220206** | **0.0045006452** | +0.0005214（**+11.6%**） |
| max \|F\|（矢量模）/ Ha·bohr⁻¹ | 0.0224773851 | —（未打印） | — |
| RMS \|F\| / Ha·bohr⁻¹ | 0.0086983948 | —（未打印） | — |

### 5.4 解读

1. 同一几何下，250 Ry 与 300 Ry 的**受力差 6–12%**，而**总能量差 1.718 kcal/mol**。两者都不是“可以忽略”的量级。
2. max 分量下降 6.3%、RMS 上升 11.6%——方向不一致，说明**不能用单一标量（无论是总能量还是最大力）宣称收敛**。
3. 因此 **250 Ry 的预优化轨迹不能假定与 300 Ry 一致**；本报告的 8 步结果只能标 `PREOPT_ONLY`。
4. `MAX_FORCE 4.5×10⁻⁴` 与实测 8.4×10⁻³ 相差 18.7 倍，**不是“接近收敛”**。

> 300 Ry 一侧没有单独重跑力表：它直接使用 Phase 19 在同一几何、同一原子顺序下由优化器打印的梯度，且定义已在 §5.2 用真实输出验证。这样可以避免再花 25 分钟重复一个已有等价输出的计算。

---

## 6. 有界预优化（250 Ry）

### 6.1 设置

| 项 | 值 |
|---|---|
| RUN_TYPE | GEO_OPT |
| OPTIMIZER | BFGS |
| MAX_ITER | **8**（有界，非 200） |
| MAX_FORCE | 4.5×10⁻⁴ Ha/bohr（**未放宽**） |
| CUTOFF / REL_CUTOFF | 250 / 80 Ry |
| 盒子 | 30 Å，PERIODIC NONE，ANALYTIC |
| SCF | EPS_SCF 1×10⁻⁶，MAX_SCF 100，OUTER_SCF 10 |
| SMEAR | OFF |
| 轨迹 | 每步写 `-pos-1.xyz`，写入输入所在目录 |

### 6.2 结果

**运行记录：** 退出码 **0**，墙钟 **3 896 s（64.9 min）**，峰值 RSS **8 701 MB**，CP2K 内存估计 7 791 MiB。
`-pos-1.xyz`、`-1.restart`、`-BFGS.Hessian` 全部写在 `preopt/` 目录内（未落到项目根），这是 P2 运行器修复在真实 46 原子 GEO_OPT 上的直接验证。

**终止原因：** `*** MAXIMUM NUMBER OF OPTIMIZATION STEPS REACHED ***`（8 步），状态 **`GEO_OPT_NOT_CONVERGED`**。

| 步 | 能量 / Ha | 最大梯度 | RMS 梯度 |
|---:|---:|---:|---:|
| 0 | −255.6421761781 | —（初始块不打印） | — |
| 1 | −255.6411521513 | 0.0228363249 | 0.0050106197 |
| 2 | −255.6452669818 | 0.0197859967 | 0.0029591254 |
| 3 | −255.6427916170 | 0.0228154704 | 0.0043388735 |
| 4 | −255.6463769083 | 0.0126234041 | 0.0021172772 |
| 5 | −255.6435480416 | 0.0253997865 | 0.0038083539 |
| 6 | −255.6468374111 | 0.0164130868 | 0.0021825200 |
| 7 | −255.6442505276 | 0.0181412420 | 0.0030764674 |
| 8 | −255.6460657889 | **0.0084017381** | **0.0015668328** |

**能量呈锯齿形振荡**（奇/偶步交替约 ±2 kcal/mol），最大梯度从未低于 8.4×10⁻³。这不是“慢慢收敛”，而是 BFGS 在 250 Ry 势能面上**没有稳定下降**。

| 判据 | 要求 | 实际 | 结论 |
|---|---:|---:|---|
| MAX_FORCE | 4.5×10⁻⁴ | 8.40×10⁻³ | **18.7 倍，未达到** |
| RMS force | 3.0×10⁻⁴ | 1.57×10⁻³ | **5.2 倍，未达到** |
| 几何步 | — | 8 | 有界停止 |

**最低能量 −255.6468374111 Ha 出现在第 6 步，但它不是收敛结构，不能报告为优化结果。**

### 6.2.1 结构验证（最后一帧 = 第 8 步）

`geometry_analysis_preopt250.json`：

| 项 | 值 |
|---|---|
| 最大原子位移（相对起点） | **0.1218 Å** |
| RMS 位移 | 0.0344 Å |
| 平均位移 | 0.0291 Å |
| 酰胺 improper（N1–N2–C5–O1） | −177.8035° → **−179.8148°**（偏离 2.20° → 0.19°） |
| 咪唑型 5 元环平面性（含 N9） | 平均偏离 **0.0015 Å** |
| 稠合 6 元环平面性（含 N17） | 平均偏离 **0.0019 Å** |
| 吡咯烷 5 元环平面性 | 平均偏离 **0.1552 Å**（饱和环，褶皱合理） |
| N9（原子 18）局部 | C–N–C **105.08°**，环平面外 **−0.0023 Å**，相邻 C–N 1.356 / 1.339 Å |
| N17（原子 21）局部 | C–N–C **114.00°**，环平面外 **−0.0004 Å**，相邻 C–N 1.325 / 1.349 Å |
| 键长变化 >0.02 Å | **2 条**（C19–C20 −0.0201 Å；N27–C19 +0.0201 Å，芳香键交替变化） |
| 异常键长 / 断键 | **0**（49 条 GAFF2 键全部在共价范围内） |

**解读：** 8 步之后没有出现结构破坏，酰胺与稠合芳环仍保持平面，N9/N17 未被金字塔化。但**这不能弥补未收敛**：位移仍有 0.12 Å，力仍在 10⁻³ 量级。

### 6.3 结论

**Neutral c1 在 Phase 20 仍是 `PREOPT_ONLY`，不是完成的结构优化。**

- 使用了什么基组/cutoff/box/SCF：TZV2P-MOLOPT-GTH / 250 Ry / REL 80 / 30 Å / ANALYTIC / EPS_SCF 1e-6 / SMEAR OFF；
- 是否达到 MAX_FORCE：**否**；
- 最后一步：第 8 步（MAX_ITER），能量 −255.6460657889 Ha；
- 是否可称 250 Ry 为生产精度：**否**（同一几何与 300 Ry 差 1.718 kcal/mol）；
- 是否可称该几何为极小：**否**（无频率、未收敛）。

### 6.3 结构验证指标（方法）

由 `phase20_analyze_geometry.py` 计算：

- 最大/RMS 原子位移；
- 全部 49 条 GAFF2 键的键长变化，以及超出共价范围的键；
- 酰胺 improper（N1–N2–C5–O1）start/final；
- 三个环的平面性：咪唑型 5 元环（含 N9=18）、稠合 6 元环（含 N17=21）、吡咯烷 5 元环；
- N9/N17 的 C–N–C 角、环平面外位移、相邻键长。

---

## 7. N9⁺

**未执行。**

依据（P4 6.5）：只有 Neutral c1 的输入、运行、收敛和资源管理流程稳定后，才考虑 N9⁺。Phase 20 的 Neutral 结果是**有界预优化**（见 §6），未达到 `MAX_FORCE 4.5×10⁻⁴`，因此不满足“收敛”这一前置条件。N9⁺ 输入（`upa_N9_plus_c1_geo_opt.inp`，charge +1 / multiplicity 1）保持原样，未运行。

**禁止：** 用 Neutral 与 N9⁺ 的总能量差讨论质子化稳定性。

---

## 8. 频率

**未执行，`FREQUENCY_PENDING`。**

成本核算（46 原子）：

| 项 | 数值 |
|---|---|
| 3N Cartesian 自由度 | 138 |
| 数值 Hessian 的单点次数 | 2 × 138 = **276**（正/负位移；对称性可略减但 CP2K 默认不假设） |
| 单点成本（250 Ry，同体系） | ≈ 555 s |
| 纯单点墙钟下界 | ≈ 276 × 555 s ≈ **42.5 h**（且未计 Hessian 组装与内存） |
| 内存 | 每个单点 8–9 GB，必须串行 |

**结论：** 本机（16 GB，单作业 8.7 GB，必须串行）无法在合理时间内完成 46 原子完整频率分析。Phase 20 不执行，也不把任何部分 Hessian 标成 `OK_VIBRATIONAL`。

---

## 9. 证据文件与 SHA-256

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `feasibility/upa_neutral_c1_ef250.inp` | 4 602 | `5c20e7492970745f58f09aa8813334f933685fc876c77390bcf3f8993884af5d` |
| `feasibility/upa_neutral_c1_ef250.out` | 136 254 | `2174209784c4a019a955efe290a0d7bfe0d07032090435886f19c7341c3c454c` |
| `feasibility/upa_neutral_c1_ef250.resources` | 867 | `84b8d5b5d74c839495e7f9ea25f0da2f832e2ec172766cb0f4fe285ef0c216cf` |
| `preopt/upa_neutral_c1_preopt250.inp` | 4 847 | `c8f294bd859cd440a6963a4dc61d5a5d20f2d0d2bf6f1c9a9f078ffa6591f5cc` |
| `preopt/upa_neutral_c1_preopt250.out` | 260 278 | `a26a3a36a12cdd61bb9cc6c3350a121527eaac0ee92a9ec08bc1a589a02cd07a` |
| `preopt/upa_neutral_c1_preopt250.resources` | 871 | `f9a17b5871a876e65d4525640d2e8258accd57304ea9ee208e7750c67ad3691f` |
| `preopt/phase20_upa_neutral_c1_preopt250-pos-1.xyz` | 24 312 | `4ef809fc7b0467700278e114f0e936a1f80af4e47bceccd0916a1544b95a17ce` |
| `preopt/phase20_upa_neutral_c1_preopt250-1.restart` | 8 755 | `110ce3d4fc37e8f0ca4896ec3187ee3d1542132cfd77c2128e18120990d5e5a3` |
| `preopt/phase20_upa_neutral_c1_preopt250-BFGS.Hessian` | 153 456 | `4df0fcce2e8f15c2453cf023a74ff1880bffd5744fe523120af874c8b53b7d18` |
| `preopt/geometry_analysis_preopt250.json` | 3 052 | `392f25cdb64d4b6682c7e2dcf300c1a663b99092bfac350722d313722691c335` |
| `restart_audit_phase20.json` | 677 | `6df1427cb957c63454d0a48cad4e20564f8b5f3055415f6cfa43e0bed5a4c612` |
| `forces/upa_neutral_c1_force250.inp` | 4 471 | `61832f9148328e881f46ca302245deca8e6e7a318381b83861b1e47a27209e0a` |
| `forces/upa_neutral_c1_force250.out` | 140 712 | `ab932fc87954dd5d7d32a699453b8ed6289e1b51ff3b902c86c1f09ec6201548` |
| `forces/upa_neutral_c1_force250.resources` | 868 | `5b5b5f805548fa72177e8542f8782601c74568519c3cfc6c4598a7b61f519f0b` |
| `forces/manifest_force_compare.csv` | 788 | `ca7eb9f2036ffe63034fc2eccb2f7ac9e328b47fd06e4d52c983159d9fe7c449` |

来源轨迹：`03_UPA分子研究/Phase19_UPA_QM/geo_opt/phase19_upa_neutral_c1_geo_opt-pos-1.xyz`，3 039 B，`5c621612bd54e228f46153fa76f6b9c1de51145db5a0ceb60877e343094fd0f8`。

---

## 10. 不能声称的事

- Neutral c1 已完成几何优化 / 已达到 MAX_FORCE（除非 §6 明确达到）；
- 250 Ry 是生产精度；
- 总能量收敛等于受力收敛；
- 该几何是全局或局部极小（无频率、无构象搜索）；
- N9⁺ 已执行或已收敛；
- 任何质子化稳定性、溶剂化自由能、UPA–Zr₆ 相互作用能结论。
