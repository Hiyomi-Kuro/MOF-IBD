# Phase 26 UPA C17 方法学状态报告

- 阶段：Phase 26（2026-12-11）
- 状态：`QM_REFERENCE_PENDING_METHOD`
- collective coordinate：`NOT_ESTABLISHED`
- 真实 QM 参考：**无**

## 1. 为什么 C17 不能直接复制 C16

C17 improper 位于环闭合位置（Phase 22 由真实 prmtop 解析为 `22/25/26/27`）。与 C16（`24/26/25/46`，
可单原子刚性旋转）不同，C17 的四个原子属于稠合环骨架，单原子旋转会破坏键长与环几何。Phase 21/22
已证明 Phase 21 的 13 个 fused-ring 输入中有 12 个非零点键长变化（最大 0.458 Å），全部
`INVALID_GEOMETRY_PENDING_REBUILD`。

## 2. 当前方法学缺口

| 问题 | 状态 |
|---|---|
| 可定义的集体坐标 | 未建立 |
| 环闭合约束下的扫描方式 | 未验证 |
| 与 GAFF2 参数的对应关系 | 未建立 |
| QM 参考点 | 无 |
| 1° 容差下的 K 依赖 | Phase 23 已知 K=10/20/50 偏离 7.965/6.274/3.774°，不能拟合力常数 |
| 收敛几何 | 无（依赖 Neutral UPA s1–s4） |

## 3. Phase 26 的处理

- 不生成 C17 QM 输入；
- 不把 C16 或 C12 的结果当作 C17；
- 不用乙酰胺 K=10/20 结果外推 C17；
- 在 `phase26_code_defect_audit.json` 与门控矩阵中保持 `QM_REFERENCE_PENDING_METHOD`。

## 4. 解除条件

1. 有收敛的 46 原子 Neutral UPA 几何；
2. 定义并验证一个不破坏环几何的 C17 集体坐标；
3. 在该坐标上完成 QM 扫描；
4. 同几何 GAFF2 单点；
5. 拟合结果与原始 prmtop 参数对比，且不修改 Phase 15 原始 frcmod。

在此之前，C17 的任何“参考值”都不得写入数据库或论文。

## 5. 禁止

- 不得用单原子旋转生成 C17 扫描；
- 不得用 C16 冒充 C17；
- 不得为拟合随意修改 GAFF2 K；
- 不得把 `QM_REFERENCE_PENDING_METHOD` 写成已解决。
