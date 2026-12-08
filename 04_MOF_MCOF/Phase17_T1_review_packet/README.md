# Phase 17｜T1 结构化学人工审核包

**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`
**审核者：** 待指定（本文件不代表任何批准）

本包把 Phase 16 的审核材料更新到 Phase 17 联合几何审计结果。它**不是**批准书。

## 1. 本轮新增/更新

| 文件 | 内容 |
|---|---|
| `T1_phase17_geometry_audit.json` | 6×24 联合扫描、5 个起点、收敛记录、最终几何指标 |
| `T1_phase17_methyl_scan.csv` | 每个起点/轮次/甲基/角度的候选评分（当前完整候选评估） |
| `T1_phase17_joint_sweeps.csv` | 每轮接受的角度与全局分数 |
| `T1_phase17_methyl_comparison.csv` | v1/v2/v3/Phase17 的扭转与接触对比 |
| `T1_phase17_joint_candidate.xyz` | Phase 17 联合审计候选（与 v3 数值等价） |
| `T1_explicit_bond_table.csv` | 从 CIF 重建的显式键表（仅共价/配位） |
| `T1_bond_assignment_exclusions.csv` | 明确排除的原子对与原因（Zr–Zr 等） |
| `T1_coordination_recheck.csv` / `T1_zr_zr_proximity.csv` | Zr 配位与 Zr–Zr 空间邻近 |
| `T1_nonbonded_contacts_phase17.csv` | 修正连接图后的全簇非键接触 |
| `T1_contact_threshold_sensitivity.csv` | 4 套 vdW 半径方案的敏感性 |
| `T1_candidate_manifest.csv` | v1/v2/v3/Phase17/BTC-edge 的 SHA 与状态 |
| `T1_review_form_phase17.csv` / `.md` | 10 项人工审核表（全部 PENDING） |
| `T1_model_choice_form.csv` | T1_acetate / BTC-edge 适用范围选择 |

## 2. 审核者必须明确回答

1. 18 个甲基 H 几何是否可接受；
2. Phase 17 联合审计候选是否可作为静态 T1 几何；
3. 6×8 配位 Zr(IV)、4 μ3-O、4 μ3-OH、6 甲酸根、6 乙酸帽是否可接受；
4. 12 个桥连羧酸根与显式键表是否可接受；
5. Zr(IV) 价态是否可接受；
6. 闭壳层单线态（charge 0, mult 1）是否可接受；
7. 乙酸帽作为截断 BTC 臂的局部替代是否合理；
8. BTC-edge 的两个 COOH 帽假设是否可接受；
9. 模型适用于哪些问题；
10. 是否允许进行局部 QM 主客体相互作用计算，范围是什么。

## 3. 模型选择

审核者必须在以下之一中明确选择：

- 仅批准 `T1_acetate`；
- 仅批准 `T1_BTC_edge`；
- 两者均可，但适用问题不同；
- 两者均不批准；
- 需要其他模型。

**本阶段不自行决定哪个模型“就是”正确的 MOF-808 节点。**

## 4. 边界

- 本包不含 DFT 几何优化、频率或 BSSE；
- 联合审计的最大化间隙是**几何间隙最优**，不是能量最低构象；
- BTC-edge 的两个 COOH 帽是显式几何假设；
- 没有审核者姓名、日期、意见和签字，状态不能变为 `PASS`。
