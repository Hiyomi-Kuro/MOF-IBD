# Phase 12B｜DFT / MD / MC 方法学状态（汇总）

**日期：** 2026-12-07
**状态：** `PROTOCOL_AND_MANIFEST_COMPLETE` / `EXECUTION_BLOCKED`
**边界：** 没有任何 DFT/MD/MC 数值结果；没有 UPA@MOF-808 的吸附自由能或载药量。

| 方法 | 详细文档 | 参数/输入 | 执行状态 | 阻断原因 |
|---|---|---|---|---|
| **DFT（Zr6 节点）** | [Zr6 节点 DFT 模型方案](../04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_Zr6节点DFT模型方案.md) | T1–T4 截断方案；CP2K/ORCA 模板 | `BLOCKED` | 无 ORCA/CP2K/Gaussian；簇坐标未批准；Conic 2020 缺失 |
| **MD（Pan 2025）** | [力场清单与 MD 复现评估](../04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_力场清单与MD复现评估.md) | [138 行力场清单](../04_MOF_MCOF/Phase12B_力场与DFT方法/Phase12B_MOF808_forcefield_manifest.csv) | `BLOCKED` | 无 LAMMPS/PLUMED；Frank 2024 缺失；电荷/DFT 级别/Zr LJ 归属未证实 |
| **MC（Ohshima 2026）** | [CMC-GCMC 方法学验证](Phase12B_CMC_GCMC_method_validation.md) | CMC+Widom→逸度→二元 GCMC | `BLOCKED` | 无 RASPA2；SI 缺失；ZIF-8 结构门控 |

## 共同结论

1. 方法骨架已能审计：参数、单位、来源、缺失项都分开记录。
2. 三项都缺“可执行的最小条件”：软件 + 已批准的模型/输入 + 关键来源全文。
3. 在任一基准复现通过之前，**不得**：
   - 给 UPA@MOF-808 的“最终吸附自由能”；
   - 用未验证的 UFF/DREIDING 混合跑生产级 MD/PMF；
   - 把 1 bar 单组分 GCMC 写成液相载药量。

## 复现路径（按顺序）

1. DFT：T1 优化 → 频率 → BSSE → 隐式水 → 杂化单点 → T3 收敛 → 周期对照。
2. MD：水/离子基准 → RDF/配位 → PMF 收敛 → 才讨论药物。
3. MC：5FU/溶剂/ZIF-8 基准 → 载量/溶剂竞争/误差 → 才评估 MOF-808。

**边界：** `MODEL_ONLY` / `BLOCKED`；`NOT_MEASURED`；`NO_WET_LAB`。
