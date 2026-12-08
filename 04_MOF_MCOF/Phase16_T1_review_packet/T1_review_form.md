# Phase 16｜T1 结构化学人工审查表

**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`
**批准：** `NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST`

本表只提供审查问题与证据入口；不伪造审核者姓名、签字或批准状态。

| # | 审查问题 | 决定（PENDING / ACCEPT / REJECT / CONDITIONAL） | 审核者 | 日期 | 意见 |
|---:|---|---|---|---|---|
| 1 | T1 是否代表合理的 MOF-808 Zr6 节点？ | **PENDING** | | | |
| 2 | 乙酸帽（acetate cap）作为 BTC 连接子的截断是否可以接受？ | **PENDING** | | | |
| 3 | 是否需要 BTC 扩展片段（T1_BTC_edge）作为补充模型？ | **PENDING** | | | |
| 4 | T1_v3 的甲基氢修正（109.47°/1.09 A，修正后的扭转选择）是否合理？ | **PENDING** | | | |
| 5 | Zr(IV)/闭壳层单线态（charge 0, multiplicity 1）假设是否合理？ | **PENDING** | | | |
| 6 | 是否允许 T1 用于局部 UPA 相互作用计算（不是周期吸附/载药）？ | **PENDING** | | | |
| 7 | 是否需要完整 DFT 几何优化/频率后才能批准？ | **PENDING** | | | |

## 证据入口

- `T1_geometry_audit_phase16.json`、`T1_methyl_scan_phase16.csv`
- `T1_methyl_geometry.csv`、`T1_atom_table.csv`、`T1_coordination_table.csv`
- `T1_charge_accounting.csv`、`T1_bond_lengths.csv`、`T1_carboxylate_modes.csv`
- `T1_v2_v3_methyl_comparison.csv`、`T1_atom_displacements_phase16.csv`
- `BTC_edge/T1_BTC_edge_build.json`、`BTC_edge/T1_BTC_edge_geometry_check.json`
- `DFT_inputs_and_diagnostics.md`

## 审核边界

- 审核者必须独立判断；本阶段不因为 v3 几何更合理就自动批准。
- 未签字前，T1 不得用于正式 UPA 吸附能、载药量或周期 MD。
