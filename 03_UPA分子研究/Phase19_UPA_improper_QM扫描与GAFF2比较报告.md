# Phase 19｜UPA improper QM 扫描与 GAFF2 比较报告

**日期：** 2026-12-09
**模型：** 乙酰胺（acetamide，9 原子）代表酰胺通用 improper `X–X–c–o`
**QM：** CP2K 2026.2，PBEsol-D3(BJ)，TZV2P-MOLOPT-GTH，250 Ry / REL 80 / 20 Å，SMEAR OFF
**MM：** Amber 26 `sander`，GAFF2（Phase 15 `mol.prmtop`），气相零步单点
**状态：** **`QM_CURVE_OBTAINED_FOR_MODEL_MOLECULE`**；UPA 本体扫描 **`NOT_COMPLETED`**

---

## 1. 结论

| 问题 | 结论 |
|---|---|
| 是否获得真正的 QM improper 势能曲线？ | **是**（乙酰胺模型，7 个点，0–30°，每点 QM SCF 收敛） |
| QM 与 MM 是否在同一几何上比较？ | **是**。每个扫描点先由旋转生成 XYZ，QM 与 `sander` 用**同一坐标、同一原子顺序**（prmtop `ATOMIC_NUMBER` 逐原子校验） |
| GAFF2 improper 是否需要修改？ | **需要关注，但本阶段不改参数**。GAFF2 把酰胺 out-of-plane 刚度低估约 **22%**（QM 40.8 vs MM 32.0 kcal·mol⁻¹·rad⁻²）；但平衡角两者都在平面，且单一刚性扫描不足以支撑生产参数替换 |
| 是否出现结构破坏？ | **否**。0–30° 内 QM 与 MM 都是近谐振、单极小（平面），无二级极小 |
| C16/C17 是否解决？ | **否**，仍 `ATOMTYPE_UNVERIFIED` |
| AM1-BCC 精度问题是否解决？ | **否**，仍 `PARTIAL` |

---

## 2. 为什么用乙酰胺代表 UPA 的酰胺 improper

UPA 的酰胺 improper 在 frcmod 里是：

```
n -ns-c -o   10.5   180.0   2.0   Using general improper torsional angle X- X- c- o
```

即中心原子是羰基碳 `c`，三个取代基类型是 `n`、`ns`、`o`。这是**通用回退参数**（`X-X-c-o`），不是 UPA 专属参数。

乙酰胺的 frcmod 里是：

```
c3-nt-c -o   10.5   180.0   2.0   Using general improper torsional angle X- X- c- o
```

**同一个通用参数 `X-X-c-o`，同样的 PK=10.5、PHASE=180、PN=2**。因此乙酰胺是该参数的合法代表模型：它把"酰胺羰基 sp² 中心被拉出平面要付多少能量"这个问题隔离出来，而不受 UPA 稠合环/三氟甲基的干扰。

**为什么不在 UPA 本体上完成：** 见 §9 —— 46 原子在 300 Ry/30 Å 下单个单点峰值 RSS 达 **10.1 GB**、墙钟 **25 min**；5 个点需要 2 小时以上，且在内存压力下 SCF 单步从 33 s 退化到 6 min。UPA 本体的 dev00 因被人工停止而**没有能量**，dev05 虽完成但缺少参考点，**不能构成曲线**（两个文件都保留为 `INCOMPLETE` / `OK_ENERGY` 证据）。

---

## 3. 扫描的几何定义（可复核）

- 被扫描坐标：frcmod 顺序的四原子二面角 **C1–N1–C2–O1**（1-based，乙酰胺 mol2 顺序）；中心原子 C2 在第 3 位，符合 Amber improper 约定。
- 生成方式：只旋转 **O1**，绕 **N1→C2 轴**旋转。该轴正是二面角被测的轴，因此 `|C2–O1|`、`∠N1–C2–O1`、O1 到该轴的距离**全部保持不变**，只有扭转角改变。
- 每个点的目标角与实测角逐一核对（差 <10⁻⁶°）；表中 `achieved_torsion_deg` 是实测值。
- **`RIGID_SCAN_NO_RELAXATION`**：其余自由度**没有**优化。这是一个真实的 QM 能量曲线，但**不是**弛豫势能面。

---

## 4. QM 设置

| 项 | 值 |
|---|---|
| 程序 | CP2K 2026.2（WSL1，`OMP_NUM_THREADS=4`） |
| 泛函/色散 | PBEsol + DFTD3(BJ) |
| 基组/赝势 | TZV2P-MOLOPT-GTH / GTH-PBE（C/N/O/H） |
| 网格 | CUTOFF 250 Ry，REL_CUTOFF 80 Ry，NGRIDS 4 |
| 盒子/边界 | 20 Å，`PERIODIC NONE`，`PSOLVER ANALYTIC` |
| SCF | `EPS_SCF 1e-6`，`MAX_SCF 100`，`OUTER_SCF 1e-6/10` |
| smear | OFF |
| 每点 SCF | 14–15 步，全部收敛（`OK_ENERGY`） |
| 每点墙钟 | 190–212 s，峰值 RSS 2.35–2.41 GB |

---

## 5. GAFF2 / MM 对照方法

- **优先用真实力场程序**：Amber 26 `sander`（`/opt/phase15_ambertools/bin/sander`），不是自制公式。
- 单点设置：`imin=0, nstlim=0, ntb=0, igb=0, cut=-`, 即**零步、无周期、几何完全不动**，只计算能量。
- 拓扑：Phase 15 `small_molecule_validation/acetamide/mol.prmtop`（GAFF2），原子顺序由 `ATOMIC_NUMBER` 与 XYZ 元素序列逐原子比对通过。
- **单 improper 项诊断**：从 `mol.frcmod` 读出 `PK=10.5, PHASE=180, PN=2`，按 Amber 公式 `E = PK·(1 + cos(PN·φ − PHASE))` 计算。这是**诊断项**，不是"MM 能量"：`sander` 的 `DIHED` 分量还包含普通二面角与其它 improper。

---

## 6. 结果

`03_UPA分子研究/Phase19_improper_QM/acetamide_model/improper_scan_neutral_acetamide.csv`

| 偏离平面 / ° | 实测扭转 / ° | QM E / Ha | QM ΔE / kcal·mol⁻¹ | MM ΔE / kcal·mol⁻¹ | 单 improper 项 / kcal·mol⁻¹ |
|---:|---:|---:|---:|---:|---:|
| 0 | −180.000 | −40.191856 | 0.000 | 0.000 | 0.000 |
| 5 | 175.000 | −40.191370 | 0.305 | 0.235 | 0.160 |
| 10 | 170.000 | −40.189882 | 1.239 | 0.944 | 0.633 |
| 15 | 165.000 | −40.187480 | 2.746 | 2.139 | 1.407 |
| 20 | 160.000 | −40.183978 | 4.944 | 3.838 | 2.457 |
| 25 | 155.000 | −40.179603 | 7.689 | 6.062 | 3.751 |
| 30 | 150.000 | −40.173884 | 11.278 | 8.832 | 5.250 |

### 6.1 谐波拟合（ΔE = k·θ²，0–30°）

| 曲线 | k / kcal·mol⁻¹·deg⁻² | k / kcal·mol⁻¹·rad⁻² | 拟合最大残差 |
|---|---:|---:|---:|
| **QM（PBEsol-D3(BJ)）** | **0.012436** | **40.83** | 0.085 kcal/mol |
| MM（GAFF2 全能量，`sander`） | 0.009743 | **31.99** | 0.063 kcal/mol |
| 单 improper 项（仅 `X-X-c-o`） | 0.005933 | 19.48 | — |

- **QM / MM = 1.276** → GAFF2 全能量把该坐标的刚度低估 **21.7%**。
- **QM / 单 improper 项 = 2.10** → 在 GAFF2 里，`X-X-c-o` 这一项只贡献了总刚度的 **61%**；其余来自 angle bending、1–4 非键与其它二面角。**这就是为什么"只调 improper 的 K"不一定能修正整体曲率。**
- 两条曲线在 0–30° 内都是**近谐振、单极小（平面）**，没有二级极小或符号异常；残差 <0.1 kcal/mol 说明四次项可以忽略。

### 6.2 曲率与平衡角

| 量 | QM | MM |
|---|---|---|
| 极小位置 | 平面（|φ| = 180°） | 平面（|φ| = 180°） |
| 曲率 | 40.8 kcal·mol⁻¹·rad⁻² | 32.0 kcal·mol⁻¹·rad⁻² |
| 30° 处能量 | 11.28 kcal/mol | 8.83 kcal/mol |
| 曲线形状 | 上凸、对称 | 上凸、对称 |

---

## 7. 判读（可以说什么、不可以说什么）

**可以：**

- 在**乙酰胺 + 刚性扫描 + PBEsol-D3(BJ)/TZV2P** 这一明确条件下，GAFF2 的酰胺 `X-X-c-o` 通用 improper 参数使整体 out-of-plane 刚度偏低约 22%。
- 平衡构型（平面）**没有**被破坏；问题在**刚度**，不在**极小位置**。
- 单看 improper 项会**低估**问题规模：sander 全能量比单 improper 项硬 1.64 倍。

**不可以：**

- 不能说"UPA 的 improper 已被 QM 验证"——这是乙酰胺模型，不是 UPA 本体。
- 不能说"GAFF2 必须把 K 改成 13.4"——22% 的差距分布于多项，直接按比例放大 K 会过度修正；正确做法是弛豫扫描 + 重拟合。
- 不能用这条曲线推出任何吸附、载药、释放结论。

---

## 8. 参数修正结论

**本阶段不生成新的 frcmod。** 理由：

1. 只有一个模型分子、一条刚性扫描、一个坐标；
2. 差异是"整体刚度偏低 22%"，不是"无法重现平面性"——后者才是必须换参数的硬理由；
3. 任务明确要求"不得为了让结构更平面而任意提高 K"，而这里本来就已经是平面；
4. Phase 15 的原始 frcmod **字节未变**（有测试对照 Phase 15 清单）。

**若下阶段要改，最小可辩护路径：**

1. 对 UPA 本体做**弛豫**约束扫描（不是刚性）；
2. 同时拟合 `K` 与（若需要）angle/1–4 项；
3. 新参数写入**新文件** `03_UPA分子研究/Phase19_UPA_ForceField/candidate_*/...frcmod`，保留修改前后 SHA；
4. 用独立小分子（乙酰胺、N-甲基乙酰胺）做验证集，不与拟合集混用。

---

## 9. UPA 本体扫描：为什么没有完成

| 项 | 实测 |
|---|---|
| 单点墙钟（300 Ry / 30 Å / 46 原子） | **1500 s（25 min）** |
| 单点峰值 RSS | **10109 MB（10.1 GB）** |
| SCF 步数 | 21 |
| 内存压力下的退化 | 并行/换页时单步从 33 s 退化到约 6 min |
| 5 点预计 | ≥2 h，且随时可能 OOM |

实际产出（全部保留）：

| 文件 | 状态 | 说明 |
|---|---|---|
| `scan/scan_neutral_dev00.out` | **`INCOMPLETE`** | 人工停止，无 exit code，SCF 未收敛 |
| `scan/scan_neutral_dev05.out` | **`OK_ENERGY`** | E=−255.63173704613183 Ha，SCF 21 步 |
| `scan/scan_neutral_dev10.out` | **`INCOMPLETE`** | 人工停止，无 exit code |
| `scan/scan_neutral_dev20.inp` / `dev30.inp` | `NOT_RUN` | 只生成了输入 |

**缺 dev00 参考点 → 不能构成曲线**，因此不报告任何 UPA 本体的 improper 结论。

运行汇总：`03_UPA分子研究/Phase19_UPA_QM/run_summary_phase19.csv`（由采集器生成，不是手填）。

---

## 10. C16/C17 与 AM1-BCC 审计（未解决，保持原状态）

### 10.1 C16/C17

| 检查 | 结果 |
|---|---|
| mol2 GAFF2 类型 | C16 = `cd`，C17 = `cc`（稠合 5/6 氮杂芳环） |
| 键级/芳香性 | RDKit 芳香化后两者都在芳环上；`cd`/`cc` 的差别是取代模式，不是键级差别 |
| GAFF2 类型定义 | `cd` = 环内 sp² 碳且与另一个环碳成双键；`cc` = 环内 sp² 碳 |
| antechamber 原始输出 | 保留（`ATOMTYPE.INF` / `ANTECHAMBER_*.AC`） |
| 是否有足够化学证据改类型 | **没有** |

**结论：仍 `ATOMTYPE_UNVERIFIED`。** 本阶段没有用新证据推翻或确认它，也没有为了"看起来更整齐"而改。

### 10.2 AM1-BCC

| 项 | 状态 |
|---|---|
| 原始电荷和 | 0.996（N9⁺）/ 0.997（N17⁺） |
| 根因 | `sqm.out` 逐原子 3 位小数（Phase 16 已定） |
| 归一化版本 | 保留两套（原始 + 归一化） |
| 是否解决 | **否**，`PARTIAL` |

---

## 11. 自动化测试

`07_科研代码/tests/test_phase19_improper.py`（13 项，1 跳过）：

| 覆盖 | 断言 |
|---|---|
| frcmod 解析 | 13 条 improper 全部解析；`n-ns-c-o` 的 PK/PHASE/PN 正确；通用环 improper ≥7 条 |
| improper 公式 | φ=180 与 φ=0 均为极小（PN=2）；φ=90 为极大（21.0）；5/10/20/30° 数值精确到 10⁻³ |
| 对称性 | 180±12° 能量相等 |
| 扫描几何 | 目标角精确达到（10⁻⁶）；`|k–l|` 保持；**只有第 4 个原子移动** |
| 原子映射 | Neutral/N9⁺ 的 `n-ns-c-o` 都解析为 5,8,6,7（N1,N2,C5,O1），中心在位置 3；排列匹配被拒绝 |
| 原子顺序门 | 与 prmtop 一致则通过；交换两个原子立刻抛错；prmtop 有 46 个原子、元素计数正确 |

---

## 12. 未完成项（下阶段）

1. UPA 本体的**弛豫** improper 扫描（需要更省资源的方法或更强的机器）；
2. N9⁺ 的咪唑 N–H 平面性（`c-cd-na-hn`，K=1.1）；
3. 稠合芳环 `X-X-cc-X` / `X-X-cd-X` 的代表性位置（不能因为名字相同就认为等价）；
4. 曲率差的来源分解（angle / 1–4 / 静电各占多少）；
5. 参数候选与独立验证集。
