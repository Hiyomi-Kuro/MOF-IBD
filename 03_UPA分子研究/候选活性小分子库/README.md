# 候选活性小分子库（Phase 11）

本目录保存 13 个 IBD 候选活性小分子的化学身份、描述符、建模微观态与构象。它是 [多候选载荷筛选](../../05_载药计算/多候选载荷筛选/README.md) 的分子数据来源。

## 内容

| 文件/目录 | 内容 |
|---|---|
| [化学身份.csv](化学身份.csv) | 英文名、中文名、PubChem CID、CAS、分子式、异构 SMILES、InChIKey、来源 |
| [分子描述符.csv](分子描述符.csv) | PubChem XLogP3/TPSA/HBD/HBA 与 RDKit Lipinski/QED 等，两套定义并列 |
| [SDF/](SDF/) | 每个候选的 2D 母体 SDF；每个建模微观态 5 个 MMFF94s 低能构象 SDF |
| [构象与微观态/候选分子构象与方向尺寸.csv](构象与微观态/候选分子构象与方向尺寸.csv) | 逐构象能量、方向性 vdW 尺寸、最小截面 |
| [构象与微观态/候选分子库生成参数.json](构象与微观态/候选分子库生成参数.json) | RDKit 版本、ETKDGv3/MMFF94s 参数、种子、半径表、限制 |

## 建模微观态

| 候选 | 微观态 | 形式电荷 | 说明 |
|---|---|---|---|
| Mesalamine | `neutral_acid`, `carboxylate_anion` | 0, -1 | 羧酸/羧酸根；不是实测溶液物种比例 |
| Budesonide | `neutral` | 0 | 生理 pH 无可电离基团 |
| Curcumin | `neutral` | 0 | β-二酮/烯醇；未建阴离子 |
| Berberine | `quaternary_cation` | +1 | 永久季铵阳离子 |
| Quercetin | `neutral`, `7_phenolate_anion` | 0, -1 | 7-OH 酚氧负离子 |
| Resveratrol | `neutral` | 0 | 酚酸；生理 pH 以中性为主的结构假设 |
| UPA | 复用 V8/V10 的 `neutral_free_base`, `protonated_N9`, `protonated_N17` | 0, +1, +1 | **未在本目录重新生成**；见 `03_UPA分子研究/高级构象分析/` |
| 其他 6 个长名单分子 | `neutral` | 0 | 仅描述符/构象，不进入本轮 MOF-808 几何筛选 |

**关键限制：**

- 这些微观态是**结构假设**，不是 pKa 计算或溶液物种分数。除 UPA 的 pKa 4.7（FDA 审评）外，本阶段没有核验其他分子的实验 pKa。
- 方向性尺寸是 vdW 包络宽度（2,000 个球面方向），**不是动力学直径**，也不是孔道进入判据。
- 构象为真空 MMFF94s 局部极小；不同微观态的绝对能量不可比较。
- UPA 的 SDF/SHA 沿用原有记录，避免生成不兼容的重复结构。

## 复现

```powershell
$env:PYTHONPATH = (Resolve-Path '.\07_科研代码\environments\python-3.12.10-site-packages').Path
python '.\07_科研代码\scripts\build_phase11_payload_dataset.py' `
  --rawdir '.\.tmp\runs\2026-11-24\phase11_candidate_payload_screening\raw' `
  --n-conformers 60 --keep-per-state 5 --seed 20261124
```

输出会覆盖本目录下同名 SDF/CSV；种子与参数固定，结果应可复现。若要保留旧运行，请先复制到独立目录，不要覆盖正式结果。
