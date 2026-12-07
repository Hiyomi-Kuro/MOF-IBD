# Phase 12A 勘误：Budesonide 官能团描述与建模微观态（2026-12-07）

**勘误对象：** `05_载药计算/多候选载荷筛选/candidate_payload_screening_report.md` 第 8.3 节“化学相互作用与配位竞争风险”表中 Budesonide 行的“关键官能团”列。  
**原文：** “缩醛、羟基、酯”。  
**问题：** Budesonide 不含酯基；“酯”为错误官能团标注。  
**处置：** 本文件为勘误记录；Phase 11 报告原文暂不静默改写，Phase 12B 应在原文中加注并引用本勘误。

## 1. 从结构重新判定（RDKit 2026.09.1）

对 `03_UPA分子研究/候选活性小分子库/SDF/budesonide_neutral_conformers.sdf` 的分子图做 SMARTS 子结构计数：

| 官能团/子结构 | SMARTS | 命中数 |
|---|---|---:|
| 酯 ester | `[CX3](=O)[OX2][#6]` | **0** |
| 内酯 lactone | `[CX3](=O)[OX2][CX4]` | 0 |
| 缩醛碳 acetal carbon | `[CX4]([OX2][#6])[OX2][#6]` | **1** |
| 酮 ketone | `[#6][CX3](=O)[#6]` | **2** |
| 脂肪族羟基 | `[CX4][OX2H1]` | **2** |
| 酚羟基 | `c[OX2H1]` | 0 |
| 羧酸 | `[CX3](=O)[OX2H1]` | 0 |

**正确描述：** Budesonide 是 16α,17α-环状缩醛（与 butyraldehyde 形成）、含 11β-OH、21-OH、3-酮-Δ4 与 21-羟基乙酰基（ketol）的糖皮质激素；**没有酯基**，也没有 catechol、羧酸或酚羟基。

## 2. 与监管标签的一致性

本地 DailyMed SPL（`01_科研文献/候选载荷证据库/监管标签/dailymed_spl_budesonide_dr_capsule.xml`）描述：

> “(RS)-11β, 16α, 17,21-tetrahydroxypregna-1,4-diene-3,20-dione cyclic 16,17-acetal with butyraldehyde. Budesonide is provided as a mixture of two epimers (22R and 22S).”

因此：

1. “环状缩醛”是正确核心；不是酯。
2. 原料药是 **22R/22S 两种差向异构体的混合物**，不是单一立体异构体。

## 3. 建模微观态的边界

- `化学身份.csv` 的 isomeric SMILES 在缩醛碳上未指定构型；PubChem CID 5281004 记录为 (22R) 构型（InChIKey `VOVIALXJUBGFJZ-KWVAZRHASA-N`）。
- 实际用于 Phase 11 几何筛选的 SDF 在缩醛碳上带有明确构型，RDKit 重算 InChIKey 为 `VOVIALXJUBGFJZ-VXKMTNQYSA-N`，与 PubChem 记录的立体层不同。
- 结论：**Phase 11 的 budesonide 几何只代表一个缩醛差向异构体，不是 22R/22S 1:1 混合物**。这会影响精确构象/堆积，但不改变“无强金属螯合位点、以 H-bond/疏水为主”的定性判断。

## 4. 对 Phase 11 结论的影响

- **INCLUDE（先导）决策不变**：依据是已批准 UC/CD 适应证、9 mg/日低剂量、局部作用机制与载体递送逻辑，不依赖“酯”这一官能团。
- **金属配位风险等级不变**：仍为低–中；无 catechol/羧酸，羟基只能弱配位。
- **几何结果不变**：VIII、XVI 的路径结论仍按原硬球模型记录；但引用时应注明“单一缩醛差向异构体”。
- **必须修改的文字**：Phase 11 报告第 8.3 节 Budesonide 行“缩醛、羟基、酯” → “环状缩醛、羟基、酮（无酯）”；并在方法/局限中注明单一 22R/22S 差向异构体建模。

## 5. 复现

```powershell
. .\07_科研代码\scripts\set_workspace_env.ps1
python .\.tmp\runs\2026-12-07\phase12a_audit\rdkit_audit.py
```

审计输出：`.tmp/runs/2026-12-07/phase12a_audit/rdkit_identity_audit.json`（含 `budesonide` 节点的逐项计数与 verdict）。
