# T1 结构化学审核表（Phase 17）

**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`

> 审核者填写；空白表示尚未审核。不得由脚本或代理代签。

| # | 审核项 | 问题 | 可选项 | 决定 | 意见 | 审核者 | 日期 | 签字 | 范围/条件 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | `methyl_h_geometry` | Are the 18 acetate methyl H geometries (109.47 deg, C-H 1.09 A) acceptable? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 2 | `joint_scan_final_structure` | Is the Phase 17 joint-audited candidate (identical to v3) acceptable as the static T1 geometry? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 3 | `zr_coordination_and_composition` | Are 6 x 8-coordinate Zr(IV), 4 mu3-O, 4 mu3-OH, 6 formate and 6 acetate caps acceptable? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 4 | `carboxylate_connectivity` | Are the 12 bridging carboxylates (mu-eta1:eta1) and the explicit bond graph acceptable? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 5 | `zr4_oxidation_state` | Is the Zr(IV) formal oxidation-state assignment acceptable? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 6 | `closed_shell_singlet` | Is the closed-shell singlet (charge 0, multiplicity 1) assumption acceptable? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 7 | `acetate_cap_reasonableness` | Is the acetate cap a reasonable local stand-in for the truncated BTC arm? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 8 | `btc_edge_cap_assumption` | Are the two COOH caps of the BTC-edge model acceptable for the intended local question? | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 9 | `applicable_questions` | For which questions may this model be used (local node only / aromatic contacts / neither)? | LOCAL_NODE_ONLY / LOCAL_NODE_AND_BTC_CONTACT / NEITHER | **PENDING** |  |  |  |  |  |
| 10 | `permission_for_local_qm` | Is local QM host-guest interaction calculation on this model authorised, and within what scope? | AUTHORISE / AUTHORISE_WITH_CONDITIONS / DO_NOT_AUTHORISE | **PENDING** |  |  |  |  |  |

## 模型选择

| 问题 | 决定 | 意见 | 审核者 | 日期 | 签字 | 范围/条件 |
|---|---|---|---|---|---|---|
| Which model(s) does the reviewer approve? T1_acetate only / T1_BTC_edge only / both with different scope / neither / need another model | **PENDING** |  |  |  |  |  |

## 审核范围声明（必填）

审核者需写明：本批准仅适用于局部节点模型 / 仅适用于特定问题 / 是否要求 DFT 优化或频率后再批准。
