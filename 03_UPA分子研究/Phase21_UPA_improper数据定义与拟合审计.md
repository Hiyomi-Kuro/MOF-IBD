# Phase 21｜UPA improper 数据定义与拟合审计

**日期：** 2026-12-09
**对象：** UPA Neutral c1 酰胺 improper `n-ns-c-o`（N1–N2–C5–O1）的 Phase 20 双向曲线
**原则：** Phase 20 原始 CSV 不修改；Phase 21 只建立新的、符号明确的再分析。
**证据：**
- 原始：`03_UPA分子研究/Phase20_improper_QM/scan250/improper_scan_neutral_amide250.csv`
  （SHA-256 `65b3db2a6b6c4939f4c1ba996732eebc6bea5ee4932b79d3c50c71f253ed85ca`）
- 新分析：`03_UPA分子研究/Phase21_improper_QM/amide_reanalysis/improper_scan_neutral_amide250_signed.csv`
- 拟合：`03_UPA分子研究/Phase21_improper_QM/amide_reanalysis/improper_analysis_neutral_amide250_signed.json`

---

## 1. Phase 20 的两个程序性缺陷

### 1.1 扫描模式误标

Phase 20 `phase20_improper_scan.py` 的 `cmd_build()` 固定：

```python
method = "ENERGY"
```

即使用户传入 `--mode CONSTRAINED_RELAXED_SCAN`，生成的输入仍然是 `RUN_TYPE ENERGY` 单点；CSV 里的 `mode` 字段却可能写成弛豫扫描。这是**模式标签与输入不一致**。

**Phase 21 修复：**

- 只允许 `RIGID_SCAN_NO_RELAXATION`；
- `validate_mode()` 对任何其他模式直接 `SystemExit`；
- 不允许只改 CSV 的 `mode` 字段；
- 不允许把固定几何 ENERGY 输入标成 `GEO_OPT` 或弛豫扫描；
- 弛豫/约束模式只有在真实 CP2K 2026.2 验证后才可启用（见 `Phase21_CP2K_torsion_restraint验证报告.md`）。

### 1.2 正负角度定义反转

Phase 20：

```python
target = planar - requested_deviation
```

但报告把 `requested_deviation` 当作“实际偏转”。结果：

- 请求 `−30°` → 目标 `210°` ≡ `−150°` → 实际 signed deviation **+30°**；
- 请求 `+30°` → 目标 `150°` → 实际 signed deviation **−30°**。

即**请求角与实际有符号偏转方向相反**。

**Phase 21 统一定义：**

```text
signed_deviation = wrap(achieved_torsion - planar_torsion)
wrap: 映射到 (-180, 180]
target_torsion = wrap(planar_torsion + requested_signed_deviation)
```

对酰胺，`planar_torsion = 180°`。

---

## 2. 符号对照表（Phase 20 → Phase 21）

| Phase 20 requested | Phase 20 achieved | Phase 21 signed | Phase 21 target | Phase 20 等价 request |
|---:|---:|---:|---:|---:|
| −30° | −150° | **+30°** | 150° | +30° |
| −25° | −155° | **+25°** | 155° | +25° |
| −20° | −160° | **+20°** | 160° | +20° |
| −15° | −165° | **+15°** | 165° | +15° |
| −10° | −170° | **+10°** | 170° | +10° |
| −5° | −175° | **+5°** | 175° | +5° |
| 0° | 180° | **0°** | 180° | 0° |
| +5° | 175° | **−5°** | 185° ≡ −175° | −5° |
| +10° | 170° | **−10°** | 190° ≡ −170° | −10° |
| +15° | 165° | **−15°** | 195° ≡ −165° | −15° |
| +20° | 160° | **−20°** | 200° ≡ −160° | −20° |
| +25° | 155° | **−25°** | 205° ≡ −155° | −25° |
| +30° | 150° | **−30°** | 210° ≡ −150° | −30° |

**最低点：**

- Phase 20 报告写“requested −5°”；
- 标准 signed deviation 下是 **signed +5°**（Phase 20 request −5° 的几何）；
- 这不是能量结果变化，只是标签/符号纠正。

**±30° 能量差：**

| 量 | 值 |
|---|---:|
| `E(signed +30°)` | 11.8218 kcal/mol（相对最低点） |
| `E(signed −30°)` | 15.8106 kcal/mol |
| `E(signed +30°) − E(signed −30°)` | **−3.9889 kcal/mol** |
| Phase 20 报告写的 `E(+30)−E(−30)`（request 坐标） | +3.9889 kcal/mol |

绝对值 **3.9889 kcal/mol** 未变；符号随坐标定义翻转。

---

## 3. 只允许有效能量参与相对能量

### 3.1 QM

一条 QM 记录只有同时满足以下条件才进入 `qmin` 和拟合：

- `status == OK_ENERGY`；
- `exit_code == 0`；
- `scf_converged == True`；
- `output_sha256` 存在；
- `geometry_unchanged == True`（XYZ 当前 SHA 与 manifest SHA 一致）。

失败记录保留在 CSV 中，`qm_valid=False`，`qm_validity_reason` 写明原因，`qm_relative_kcal=None`。

### 3.2 MM

一条 MM 记录只有同时满足以下条件才进入 `mmin` 和拟合：

- sander 正常完成（`mm_completed=True`）；
- `sander_rc == 0`；
- 输出能量存在；
- 原子顺序与 prmtop 一致（`check_order`）；
- XYZ SHA 与 manifest 一致。

失败记录保留，`mm_valid=False`，`mm_relative_kcal=None`。

### 3.3 Phase 20 数据的结果

13/13 QM 有效、13/13 MM 有效；`geometry_unchanged_all=True`。失败过滤逻辑由 `test_phase21_improper.py` 主动构造失败点验证，而不是只靠这批全成功的数据。

---

## 4. 曲率拟合：明确的物理定义

Phase 20 使用：

```text
E = a θ²
```

在极小点不为零、曲线不对称时，把它直接称为“完整 harmonic force constant”是不严谨的。

Phase 21 使用局部二次拟合：

```text
E(θ) = c + b θ + a θ²          θ 为 signed deviation，单位 rad
```

并报告：

- 拟合角度范围；
- 参与点数；
- `c`、`b`、`a`；
- 顶点 `θ0 = −b/(2a)`；
- 顶点能量；
- `R²`；
- `RMSE`；
- 每个点的残差；
- QM 与 MM 使用**相同**拟合窗口。

如果采用传统形式：

```text
E = E0 + 1/2 k (θ − θ0)²
```

则：

```text
k = 2a
```

### 4.1 拟合结果（|θ| ≤ 10°，5 点）

| 量 | QM | MM |
|---|---:|---:|
| `c` (kcal/mol) | 0.012062 | 0.013446 |
| `b` (kcal·mol⁻¹·rad⁻¹) | −3.538171 | −3.876747 |
| `a` (kcal·mol⁻¹·rad⁻²) | **50.374112** | **42.769339** |
| `k = 2a` (kcal·mol⁻¹·rad⁻²) | **100.748223** | **85.538678** |
| 顶点 `θ0` (deg) | 2.0122 | 2.5967 |
| 顶点能量 (kcal/mol) | −0.050066 | −0.074404 |
| `R²` | 0.994324 | 0.999999 |
| `RMSE` (kcal/mol) | 0.058657 | 0.000671 |

> 注：MM 顶点能量由 `c − b²/(4a)` 计算；JSON 中有完整值。`k=2a` 是传统 `1/2 k (θ−θ0)²` 形式的系数；若只写 `E=aθ²`，则 Phase 20 的 “k” 对应这里的 `a`，不是 `2a`。

**QM/MM 曲率比：**

- 用 `a`：`42.769339 / 50.374112 = 0.8490`；
- 用 `k=2a`：同样是 **0.8490**（比值不变）。

### 4.2 对称-only 拟合（`E = c + aθ²`）

| 量 | QM | MM |
|---|---:|---:|
| `a` | 50.374112 | 42.769339 |
| `k=2a` | 100.748223 | 85.538678 |
| `R²` | 0.679776 | 0.564770 |
| `RMSE` | 0.440580 | 0.478443 |

**解释：** 在对称采样网格上，加入线性项 `bθ` 不会改变 `θ²` 的系数 `a`（设计矩阵正交），但会显著提高 `R²` 并降低 RMSE。因此：

- `a` 是局部曲率；
- `b` 是曲线不对称/极小点偏移；
- 不能把 `a` 单独当作“完整 harmonic force constant”，也不能忽略 `b`。

Phase 20 报告的 `qm_harmonic_k=50.84`、`mm_harmonic_k=43.29` 是**无截距、无一次项**的 `E=aθ²` 拟合；与本文的 `a=50.37/42.77` 接近但不完全相同。两者不能混用。

### 4.3 与 GAFF2 周期函数的关系

GAFF2 improper 的原始形式是：

```text
E = PK * (1 + cos(PN*φ − PHASE))
```

它是一个周期函数，不是局部二次函数。本文的 `a`、`b`、`k` 只是**局部二次近似**，用于比较 QM 与 MM 在极小附近的曲率；**不得**用一个局部拟合系数直接修改原始 frcmod 的 `PK`。

---

## 5. QM/MM 差异

| 量 | 值 |
|---|---:|
| 13 点 QM−MM 相对能量 RMS | **1.0569 kcal/mol** |
| ±5° QM 差 | −0.6732 kcal/mol |
| ±10° QM 差 | −1.2072 kcal/mol |
| ±15° QM 差 | −2.1596 kcal/mol |
| ±20° QM 差 | −2.5545 kcal/mol |
| ±25° QM 差 | −3.3197 kcal/mol |
| ±30° QM 差 | **−3.9889 kcal/mol** |

MM 在 ±30° 的差为 −3.7461 kcal/mol。QM 与 MM 都显示方向性不对称，但幅度不同；这不能简单归因于一个 `K` 值。

---

## 6. C16 / C17：三种“已验证”必须分开

参考：`03_UPA分子研究/Phase16_UPA_ForceField/UPA_parameter_audit_phase16.json`

| 层次 | C16 | C17 | 证据 |
|---|---|---|---|
| 原子类型已分配 | `cd`（芳香碳） | `cc`（芳香碳） | Phase 16 mol2/prmtop 审计 |
| 化学归属已检查 | 五元环，degree 3，SP2，1 个稠合环 | 五元/六元稠合环，degree 3，SP2，2 个稠合环 | Phase 16 RDKit 环感知 |
| 对应参数获得独立 QM 验证 | **否** | **否** | 只有酰胺 `n-ns-c-o` 的 QM 曲线；C16/C17 的 `X-X-cd-X` / `X-X-cc-X` 未扫描 |

**结论：**

- `ATOMTYPE_UNVERIFIED` 不应被读成“原子类型没有分配”。类型已经分配并检查；
- 它应被读成“**该类型对应的 improper 参数没有独立 QM 验证**”；
- C16/C17 仍不能升级为 `VERIFIED`；
- Phase 21 已生成稠合芳环 13 点刚性扫描输入（`03_UPA分子研究/Phase21_improper_QM/fused_ring_scan/`），但**全部 `NOT_RUN`**；因此 **C 门控仍 `PARTIAL`**。

**稠合环扫描对象：** quartet `19-18-20-27`（C12–N3–C13–N6），中心 C13 类型 `cc`，5/6 稠合环；planar = 0°；300 Ry；13 点 −30…+30°。输入已生成，未执行。

---

## 7. Phase 21 力场边界（P7）

保留：

- Phase 15 Neutral AM1-BCC 原始电荷（Mulliken 显示和 ≈0）；
- N9⁺ 原始电荷和 0.996；N17⁺ 原始电荷和 0.997002；
- 阳离子归一化拓扑（均匀残差修正）；
- 13 个 improper 的原始来源分类（多数 `GENERIC_X_X_TYPE_X` / `GENERIC_DEFAULT`）。

不改变：

- 不把归一化电荷称为“原始 AM1-BCC”；
- 不因 0.003–0.004 e 偏差直接宣布力场失败；
- 不随意修改通用 improper；
- 不在没有充分 QM 证据时更改 GAFF2 `K`；
- 不生成 UPA–MOF 交叉项；
- 不覆盖 Phase 15 原始 frcmod。

**当前状态：** `CANDIDATE_PARAMETER_PENDING`。

若未来提出 RESP 或其他电荷方案，必须建立独立候选目录、独立 SHA、独立验证；不能覆盖 Phase 15 原始文件。

---

## 8. 复现

```powershell
$env:PYTHONPATH="$PWD\07_科研代码\environments\python-3.12.10-site-packages;$PWD\07_科研代码\src;$PWD\07_科研代码\scripts"
py -3.12 07_科研代码/scripts/phase21_improper_scan.py reanalyze-phase20
py -3.12 07_科研代码/scripts/phase21_improper_analysis.py `
  --csv "03_UPA分子研究/Phase21_improper_QM/amide_reanalysis/improper_scan_neutral_amide250_signed.csv" `
  --json "03_UPA分子研究/Phase21_improper_QM/amide_reanalysis/improper_analysis_neutral_amide250_signed.json"
py -3.12 -m unittest 07_科研代码.tests.test_phase21_improper -v
```

---

## 9. 边界

- 本报告不修改 Phase 20 原始 CSV。
- 本报告不声称符号纠正改变了任何 QM/MM 能量。
- 本报告不把刚性扫描写成弛豫势能面。
- 本报告不把酰胺一个 improper 写成 UPA 全部 improper 已验证。
- 本报告不把局部二次拟合系数直接写回 frcmod。
- 本报告不声称 C16/C17 已获得 QM 验证。
