# Phase 12B｜鞣花酸身份及微观态资料

**日期：** 2026-12-07
**数据目录：** `03_UPA分子研究/Phase12B_分子身份与微观态核验/`
**架构评价：** `03_UPA分子研究/Phase12B_EllagicAcid_Evidence_and_MOF_Architecture.md`
**边界：** 身份/微观态为 `MODEL_ONLY` 化学图记录；无本项目溶解度、pKa 或稳定性实测。

---

## 1. 身份（PubChem CID 5281855 + RDKit 复核）

| 字段 | 值 |
|---|---|
| 名称 | Ellagic acid（鞣花酸） |
| 分子式 | C14H6O8 |
| 分子量 | 302.19 |
| Canonical isomeric SMILES | `C1=C2C3=C(C(=C1O)O)OC(=O)C4=CC(=C(C(=C43)OC2=O)O)O` |
| InChIKey | `AFSDNFLWKVMVRB-UHFFFAOYSA-N` |
| XLogP3 | 1.1（PubChem，计算值） |
| TPSA | 134（PubChem/Cactvs） / 141.34（RDKit） |
| HBD / HBA | 4 / 8（PubChem）；4 / 8（RDKit Lipinski） |
| 可旋转键 | 0 |
| 结构 | 双内酯 + 两个邻苯二酚；平面、刚性 |

**RDKit 复核：** 上述 SMILES 解析后 InChIKey、分子式与 PubChem 完全一致（见 `phase12b_molecular_identity.json`）。

**不是：** ellagitannin、punicalagin、urolithin A、石榴提取物。

---

## 2. 微观态

文件：`ellagic_acid_microstates.sdf`（3D，ETKDGv3 + MMFF94s 单构象）
表：`ellagic_acid_microstates.csv`

| 标签 | 电荷 | 分子式 | InChIKey 后缀 | 说明 |
|---|---:|---|---|---|
| neutral | 0 | C14H6O8 | `-N` | 中性双内酯 |
| monoanion_1 / _2 | −1 | C14H5O8⁻ | `-M` | 两个对称唯一酚氧位点（候选） |
| dianion_1–4 | −2 | C14H4O8²⁻ | `-L` | 四个对称唯一双去质子化组合（候选） |

**必须同时读的三条限制：**

1. **位点归属是候选枚举**，不是实验测定的 pKa 顺序；不能声称“生理 pH 下主要生成 monoanion_1”。
2. **内酯开环（pH >9.6）是降解/稳定性问题，不是质子化微观态**；已排除，不得混入微观态集合。
3. **不同电荷态的 MMFF94s 能量不可比较**；CSV 中 `energy_comparison_across_charge_states=NOT_PERFORMED`。

---

## 3. 溶解度/稳定性（文献，非本项目）

| 项目 | 值 | 来源 | 状态 |
|---|---|---|---|
| 水 | 9.7 µg/mL | Bala 2006 | 全文未本地（`PAYWALL_USER_ACCESS_REQUIRED`） |
| pH 7.4 磷酸盐 | 33.1 µg/mL | Bala 2006 | 同上 |
| 甲醇 | 671 µg/mL | Bala 2006 | 同上 |
| pKa1 | ≈5.6（37 °C） | Bala 2006 | 文献值，不是本项目测定 |
| 内酯开环 | pH >9.6 | Bala 2006 | 稳定性问题 |
| BCS | IV | Bala 2006 | 低溶解度 + 低渗透 |

**含义：** 游离 EA 口服暴露很可能受溶解度限制；载体可能改善溶出/稳定性，而不是提供“孔内高载量”。

---

## 4. 材料学角色（摘要）

| 角色 | 结论 |
|---|---|
| 独立活性分子 | 无直接人体 RCT；动物/细胞证据；**低优先级背景线** |
| MOF 配体（Bi/Zr-ellagate） | 已有 SU-101、SU-102–112（预印本）；**可作独立材料线** |
| MOF-808 客体 | **不支持**；catechol 与 Zr6 竞争配位风险高；不得默认加入载荷列表 |

详见架构评价文件。

---

## 5. 文件清单

| 文件 | 内容 |
|---|---|
| `Phase12B_分子身份核验表.csv` | 13 个 Phase 11 候选的 InChIKey/分子式/电荷复核 |
| `Phase12B_建模微观态核验表.csv` | 17 个保留微观态 SDF（含 UPA 3 态）的复核 |
| `ellagic_acid_microstates.csv` | EA 中性/单/双阴离子记录 |
| `ellagic_acid_microstates.sdf` | EA 微观态 3D SDF |
| `phase12b_molecular_identity.json` | 方法、版本、限制、SHA |

**复现：**

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python .\07_科研代码\scripts\phase12b_molecular_identity.py
```
