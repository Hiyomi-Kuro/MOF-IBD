# Phase 12B｜计算协议与门控矩阵

**日期：** 2026-12-07
**门控来源：** `00_项目管理/Phase12A_Phase12B执行门控.md`（`CONDITIONAL_GO_FOR_METHOD_AND_ACQUISITION`）
**状态：** `PROTOCOL_FROZEN_FOR_METHOD_BENCHMARK`；生产级 UPA@MOF-808 仍 `BLOCKED`

---

## 1. 统一证据标签（强制）

| 标签 | 含义 | 使用规则 |
|---|---|---|
| `MODEL_ONLY` | 理论模型/几何/力场/文献参数 | 所有新计算默认 |
| `MODEL_ONLY_GEOMETRY` | 硬球几何/路径 | 不得写成载药/扩散 |
| `NOT_MEASURED` | 本项目未测 | 参数/性能缺省 |
| `NO_WET_LAB` | 无本项目湿实验 | 全项目当前状态 |
| `BLOCKED` | 关键输入/软件缺失 | 不得用猜测值绕过 |
| `UNVERIFIED` | 来源/参数未独立核实 | 不得当已验证 |
| `LITERATURE_ONLY` | 仅文献值 | 不写成本项目结果 |
| `SYNTHETIC_TEST_ONLY` | 测试夹具 | 永不作为科研数据 |

**任何报告出现“本项目实测/载药率/释放率/疗效”而无可追溯湿实验，即为 `SCIENTIFIC_BOUNDARY_FAIL`。**

---

## 2. 冻结的计算协议

### 2.1 几何/路径（V9/V10 回归）

| 项 | 冻结值 |
|---|---|
| 宿主 | Yang 2021 pristine 模型 I、V、VIII、XVI（本轮）；V10 全 7 模型基线 |
| 客体 | `UPA_3_modeled_protomers_low_energy_MMFF94s.sdf`（SHA `875653de…eb6d`） |
| 半径 | 宿主 H 1.09/C 1.70/O 1.52/Zr 2.00；客体 H 1.09/C 1.70/N 1.55/O 1.52/F 1.47 Å |
| V9 判据 | 固定取向、可及分量跨度 >2 Å → 改名 `ACCESSIBLE_COMPONENT_SPAN_GT_2A` |
| V10 判据 | 12 取向、target=start+0.5a、8×8×8、0.50 Å/15° → `PATH_FOUND_GRID_APPROXIMATION` |
| 敏感性 | grid 6/8/10；取向 12/24；半径 0.95/1.00/1.05 |
| 种子 | V9 2026102501；V10 2026102501+10000×模型序号 |

### 2.2 Zeo++（孔道）

| 项 | 冻结值 |
|---|---|
| 软件 | Zeo++-LSMO，commit `e4bb4db…`，binary SHA `1d07f47…` |
| 探针 | 1.2 Å 主；1.0/1.5 Å 敏感性 |
| 半径 | H 1.09/C 1.70/O 1.52/Zr 2.00 Å（CCDC 表） |
| 采样 | 主：100k 面积/原子、200k 体积/胞；敏感性：10k/20k；本轮收敛：10k/50k/100k 与 20k/100k/200k |
| 定义 | Di=最大内含球；Df=最大自由球（项目 PLD 别名）；Dif=自由路径上最大内含球 |

### 2.3 DFT（方法学，未执行）

| 项 | 基线 | 敏感性 |
|---|---|---|
| 周期 | CP2K PBEsol-D3；DZVP-MOLOPT(Zr)/TZVP-MOLOPT(其他)；200 Ry | PBE0-D4 |
| 簇 | M06-L；SDD(Zr)/def2-TZVP；乙酸封端 | PBE0-D4、ωB97X-D |
| 溶剂 | CPCM(water)/SMD | 真空对照 |
| BSSE | counterpoise | — |
| 簇尺寸 | T1 单节点 | T3 双节点 |
| 电荷/自旋 | 0 / 单线态 | 还原态需专门论证 |

### 2.4 MD（方法学，未执行）

| 项 | 冻结值（来自 Pan 2025） |
|---|---|
| 力场 | SI Table S1–S5（138 行清单） |
| 水 | TIP4P-Ew |
| 离子 | Joung & Cheatham 2008 |
| 混合 | Lorentz–Berthelot |
| 软件 | LAMMPS（+MBX 分支） |
| 系综 | NPT 298 K/1 atm |
| 时间步 | 1 fs |
| 截断 | LJ 12 Å / Coulomb 10 Å（TIP4P-Ew） |
| 长程 | PPPM |
| 误差 | 95% CI；至少 3 个独立重复 |

### 2.5 MC（方法学，未执行）

| 项 | 冻结值（来自 Ohshima 2026） |
|---|---|
| 软件 | RASPA 2 |
| 采样 | CBMC |
| 温度 | 298 K |
| 截断 | 12 Å |
| 静电 | Ewald |
| 逸度 | CMC + Widom → μ_ex → f |
| 误差 | block averaging，95% CI |
| 禁止 | 1 bar 单组分 GCMC 当液相载量 |

### 2.6 PBPK / 组学 / 水凝胶

| 领域 | 协议 |
|---|---|
| PBPK | 只提取已发表参数；不据摘要补参数；不把 ER 参数用于 MOF |
| 组学 | 只用 processed matrix + metadata；不下载 FASTQ |
| 水凝胶 | 先参数需求清单；假设范围只做敏感性；不写真实制剂预测 |

---

## 3. 门控矩阵

| 工作包 | 目标 | 本轮状态 | 门控 |
|---|---|---|---|
| B0 资料/软件 | P0 完整、软件盘点 | 完成 | `PASS_WITH_GAPS`（DFT/MD/MC 软件缺失） |
| B1 证据边界 | V9 勘误、V9/V10 回归 | 完成 | `PASS`（标签已纠正） |
| B2 结构/孔道 | Zeo++ 收敛性 | 完成 | `PASS`（Di/Df/Dif 逐位一致；ASA/AV 采样差 ≤0.67%） |
| B3 分子身份 | 13 候选 + EA | 完成 | `PASS`（13/13 身份匹配） |
| B4 DFT | 节点基准 | 仅协议 | `BLOCKED`（无软件/簇批准） |
| B5 MD | Pan 2025 复现 | 仅清单 | `BLOCKED`（无软件/来源缺口） |
| B6 MC | Ohshima 复现 | 仅分析 | `BLOCKED`（无 RASPA2/SI） |
| B7 EA 架构 | 配体 vs 客体 | 完成 | `PASS`（客体路线 NO-GO） |
| B8 组学 | 获取方案 | 方案 | `PLANNED` |
| B9 水凝胶 | 参数清单 | 完成 | `PASS`（不做无参数模拟） |

---

## 4. 生产级模拟的放行条件（全部满足才 GO）

1. MOF-808 端基/电荷模型经专家签字。
2. DFT 簇模型（T1）优化+频率+BSSE 完成并通过基准。
3. MD 力场来源（Frank 2024）核验；水/离子基准复现通过。
4. 药物参数（电荷/LJ）与交叉项经 DFT/实验校验。
5. MC 基准（5FU/溶剂/ZIF-8）复现通过。
6. 至少一个药物–MOF 体系的实验载药/释放数据用于外部验证。
7. 所有输入/输出 SHA、命令、退出码、误差齐全。

**未满足任一项 → 仍 `BLOCKED`，不得输出“预测载药量/扩散系数/吸附自由能”。**

---

## 5. 本轮不做的事

- 不安装/升级任何软件。
- 不跑 UPA/budesonide/EA 的生产级 MD/PMF/MC。
- 不给 UPA@MOF-808 的最终吸附自由能或载药量。
- 不做湿实验、细胞、动物、PK。
- 不 Git commit/push。
