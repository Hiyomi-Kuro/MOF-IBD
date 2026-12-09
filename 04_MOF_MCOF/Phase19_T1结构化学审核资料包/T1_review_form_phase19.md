# T1 结构化学审核表（Phase 19）

**状态：** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`
**批准：** 无

> 审核者填写。空白 = 尚未审核。
> **不得由脚本、代理或任何自动化流程代填姓名、日期、意见或签字。**
> Phase 17、Phase 18 两次表单均为 10/10 `PENDING`；本表是第三次，结构相同。

机器可读版本：`T1_review_form_phase19.csv`（列值为空字符串，`decision` 列为 `PENDING`）。

| # | 审核项 | 问题 | 可选项 | 决定 | 意见 | 审核者 | 日期 | 签字 | 范围/条件 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | `methyl_h_geometry` | 18 个乙酸甲基 H 的几何（H–C–C 109.47°、C–H 1.09 Å）是否可接受？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 2 | `joint_scan_final_structure` | Phase 17 联合审计结构（与 v3 相同，最大位移 2.4e-5 Å）能否作为静态 T1 几何？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 3 | `zr_coordination_and_composition` | 6×8 配位 Zr(IV)、4 μ3-O、4 μ3-OH、6 甲酸根、6 乙酸根帽是否成立？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 4 | `carboxylate_connectivity` | 12 个桥连羧酸根（μ-η¹:η¹）与显式键图是否成立？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 5 | `zr4_oxidation_state` | Zr(IV) 形式氧化态赋值是否成立？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 6 | `closed_shell_singlet` | 闭壳层单重态（charge 0, multiplicity 1）假设是否成立？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 7 | `acetate_cap_reasonableness` | 乙酸帽能否作为截断 BTC 臂的局部替身？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 8 | `btc_edge_cap_assumption` | BTC-edge 的两个远端 COOH 帽对该局部问题是否可接受？ | ACCEPT / REJECT / NEEDS_CHANGE | **PENDING** |  |  |  |  |  |
| 9 | `applicable_questions` | 该模型可用于哪些问题？ | LOCAL_NODE_ONLY / LOCAL_NODE_AND_BTC_CONTACT / NEITHER | **PENDING** |  |  |  |  |  |
| 10 | `permission_for_local_qm` | 是否授权局部 QM 主客体相互作用计算，范围如何？ | AUTHORISE / AUTHORISE_WITH_CONDITIONS / DO_NOT_AUTHORISE | **PENDING** |  |  |  |  |  |

## 模型选择（必填）

| 问题 | 决定 | 意见 | 审核者 | 日期 | 签字 | 范围/条件 |
|---|---|---|---|---|---|---|
| 批准哪个模型？`T1_acetate` only / `T1_BTC_edge` only / 两者范围不同都批 / 都不批 / 需要新模型 | **PENDING** |  |  |  |  |  |

## 审核范围声明（必填）

审核者需用自然语言写明：

1. 本次批准是否**仅**适用于局部 Zr₆ 节点；
2. 是否**仅**适用于特定研究问题（例如 UPA 羰基与 μ3-OH 的局部相互作用）；
3. 是否要求**先做 DFT 几何优化或频率**之后才可用于 QM 主客体计算；
4. 是否要求特定电荷/多重度、特定封端方式或特定自旋态；
5. 明确**不**授权的事项（例如：不得外推到周期孔道、不得外推到吸附量/扩散/释放）。

```
（审核者填写区——保持空白直到真实人工审核）
```

## 判定

| 条件 | 结果 |
|---|---|
| 10 项全部 ACCEPT + 模型选择明确 + 署名/日期 | 门控 A → `PASS` |
| 任一 REJECT / NEEDS_CHANGE | 门控 A 保持 `BLOCKED` |
| 第 10 项 `DO_NOT_AUTHORISE` | 门控 F 保持 `BLOCKED` |
| 第 9 项 `NEITHER` | 两个模型均不得进入 P6 |
| 要求先做 DFT 优化/频率 | P6 本阶段不得执行 |
