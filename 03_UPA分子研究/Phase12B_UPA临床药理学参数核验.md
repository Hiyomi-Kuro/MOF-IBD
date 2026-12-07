# Phase 12B｜UPA 临床药理学参数核验

**日期：** 2026-12-07
**一级来源：** FDA NDA 211675 Clinical Pharmacology and Biopharmaceutics Review（2019），本地 PDF：`01_科研文献/Phase12_补充资料/PBPK_UPA/web_pages/FDA_2019_211675_ClinPharmR.pdf`（SHA-256 `9511058a…e24`，138 页）。
**二级来源：** Riad et al. 2026（本地，CC BY-NC-ND）。
**边界：** 全部为文献/监管参数；`NOT_MEASURED`（非本项目实测）；`NO_WET_LAB`。

---

## 1. 物理化学参数（FDA p.8 Table 1）

| 参数 | 值 | 备注 |
|---|---|---|
| 分子式（半水合物） | C17H19F3N6O·½H2O | 商业原料形态 |
| 分子量 | 389.38 g/mol（半水合物）；**380.38 g/mol（无水游离碱）** | **不得混用** |
| pKa | **4.7** | 弱碱 |
| 37 °C 水中溶解度 | **0.2 mg/mL** | 纯水 |
| 37 °C 乙醇溶解度 | 433 mg/L | 绝对乙醇 |
| 37 °C THF 溶解度 | 95 mg/mL | 工艺溶剂 |
| 渗透率 | **Papp = 11.5×10⁻⁶ cm/s（pH 6.5）** | 体外 |
| 分配系数 | **2.5（n-octanol/buffer，pH 7.4）** | 不是 XLogP3 |

---

## 2. 临床 PK（FDA §2.1 / §3.2）

| 参数 | 值 |
|---|---|
| Tmax（中位） | 2–3 h |
| 食物效应（高脂高热量） | AUC GMR 1.29（1.23–1.36）；Cmax GMR 1.39（1.28–1.51）；文字另述 +30% AUC、+40% Cmax |
| 蛋白结合 | ~52%（fup = 0.48） |
| 血/浆比 | 1.0 |
| Vss | 224 L（74 kg RA，ER） |
| 终末 t½ | 8–14 h（ER） |
| 典型 CL | 40.9 L/h（RA popPK） |
| 代谢 | CYP3A4（次要 CYP2D6） |
| 血浆原形 | 79% 总放射性 |
| 排泄 | 粪 53%，尿 43% |
| 活性代谢物 | 无已知 |
| 转运体 | P-gp、BCRP 底物 |

**DDI：**

- 酮康唑（强 CYP3A4 抑制）：AUC↑75%，Cmax↑70%。
- 利福平（强 CYP3A4 诱导）：AUC↓61%，Cmax↓51%。

---

## 3. 申请人 PBPK（FDA PBPK 节）

| 项目 | 内容 |
|---|---|
| 软件 | Simcyp V17 |
| 结构 | ADAM 吸收 + minimal PBPK |
| Peff | 10.2×10⁻⁴ cm/s（Mech Peff 预测） |
| fup / B:P | 0.48 / 1 |
| 分布 | Vss、Vsac、Kin、Kout 由临床数据估计 |
| 酶动力学 | CYP3A4/CYP2D6 CLint 来自体外，用酮康唑 DDI + CYP2D6 表型 popPK 优化 |
| 目的 | IR→ER 的 DDI 桥接 |
| 结论 | 强 CYP3A4 调制对 IR/ER 差异预计 <25% |

**注意：** 这是“系统暴露/DDI”模型，不是“结肠局部递送”模型。

---

## 4. Riad 2026（本地）

| 项目 | 内容 |
|---|---|
| 软件 | Simcyp V22.0 |
| 结构 | ADAM + minimal PBPK + single adjusting compartment（2.67 L/kg） |
| Peff | 4.484×10⁻⁴ cm/s（MechPeff；MDCK Papp 8.1×10⁻⁶ cm/s） |
| 溶解度 | SIVA 4.0 |
| 制剂 | 15/30/45 mg ER |
| 验证 | 内部 + 外部；绝对 %PE ≤20% |
| IVIVC | Level A mechanistic |

**两个模型的 Peff 不同且均为预测值**；不能混用。

---

## 5. 微观态与 pH 计算（模型层）

以 pKa 4.7 的单碱 Henderson–Hasselbalch 估算（**不是实测物种分布**）：

| pH | 质子化比例（估算） |
|---:|---:|
| 1.2 | ~99.997% |
| 3.0 | ~98.0% |
| 4.7 | 50% |
| 6.8 | ~0.79% |
| 7.4 | ~0.20% |

建模微观态：`neutral_free_base`、`protonated_N9`、`protonated_N17`（候选位点，非实验优势态）。三态 MMFF 真空能量不可跨态比较。

---

## 6. 不能做的事

1. 不能把 `0.2 mg/mL` 当作 SGF/SIF/结肠液溶解度。
2. 不能把 `2.5` 与 XLogP3 `2.7` 混为同一参数。
3. 不能把 ER 片剂 PBPK 参数直接用于 MOF/藻酸盐制剂。
4. 不能写“MOF 载 UPA 降低系统暴露/盒装警告风险”（无 PK/安全证据）。
5. 不能把仿真 pKa/溶解度写成实验值。

---

## 7. 相关文件

- `00_项目管理/Phase12B_UPA_PBPK_parameter_audit.csv`（33 行）
- `00_项目管理/Phase12B_UPA_PBPK_可识别性报告.md`
- `03_UPA分子研究/UPA分子研究_阶段归并版.md`（历史）
