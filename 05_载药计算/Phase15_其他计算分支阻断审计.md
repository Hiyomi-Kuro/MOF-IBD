# Phase 15｜其他计算分支阻断审计

**日期：** 2026-12-08  
**范围：** MB-pol/MBX、Ohshima CMC–GCMC、离子/PMF 三个非核心分支  
**状态：** 全部**不投入生产**；只做版本/输入冻结、来源审计与资源评估  
**证据标签：** `LITERATURE_ONLY` / `MODEL_ONLY`；无湿实验

---

## 1. 一句话结论

Phase 15 的核心资源集中在 UPA 力场、T1 化学审查和 UPA–Zr6 门控。MB-pol/MBX、Ohshima CMC–GCMC、离子/PMF 三个分支**没有启动新的生产计算**：

- **MBX**：不重复编译、不重复 34 项单测；只冻结版本/输入，记录本机 0.53 steps/s 与 10 fs smoke 的边界；
- **Ohshima CMC–GCMC**：结构来源进一步定位到 Fairen-Jimenez 2011（DOI `10.1021/ja202154j`），但 SI 仍缺 ZIF-8 精确 CIF/Mulliken 电荷、5-FU 坐标/键合项、EtOH/MeOH 键合项、RASPA 分子定义和数值逸度表；标记 **`NOT_REPRODUCIBLE_FROM_PUBLIC_INPUTS`**；
- **离子/PMF**：只审计 Pan 2025 的离子相关 SI；**未向 MOF-808 添加任何离子**，**未启动 UPA PMF**。

---

## 2. MB-pol / MBX

### 2.1 已冻结的事实

| 项 | 值 |
|---|---|
| MBX 版本 | **v1.4.0**（`master`，2026-12-01 tarball） |
| tarball SHA-256 | `FC1B722A8D96A8E901FD52A907AAAD5914554C9CB1125D9BA369AC61D7ED3E2A` |
| `libmbx.a` SHA-256 | `32671bb2e07291c82e25c00698cb5a2000ffe412b261b2f1f4c8440947c2914c` |
| 官方单测 | **34/34 PASS**（Phase 14） |
| 水三聚体能量 | 6.4733223852 vs 官方 6.4733223872 kcal/mol（Δ 2×10⁻⁹） |
| 3 水 NVE 100 fs | 最大偏差 0.0412 kcal/mol；漂移 0.0231 kcal/mol/ps |
| 1040 水 MOF-808 smoke | 20 步（10 fs），4368 原子，exit 0；**0.534 steps/s**；初始 P 1.8×10⁴ atm；未 NPT |
| 生产 NPT/RDF | **未做** |

### 2.2 本阶段决定

- **不重复编译 MBX**；
- **不重复 34 项单测**；
- **不在本机启动长时间 MB-pol 生产**；
- 只保留版本/输入冻结与 HPC 方案评估。

### 2.3 HPC 方案（建议，未申请）

| 项 | 建议 |
|---|---|
| 节点 | ≥32 核，≥64 GB RAM；优先 64 核 |
| 任务 | 1040 水 MOF-808：退火 → NPT 平衡 → 生产；RDF/结构分析 |
| 软件 | MBX v1.4.0 + LAMMPS（PKG_MBX）或 MBX 独立驱动 |
| 预计 | 本机 0.53 steps/s 串行；32 核并行需实际 benchmark；不能把本机 10 fs 当生产 |
| 边界 | MB-pol 是水模型，不是 UPA–MOF 力场；不能替代 P2/P4 |

**判定：`CONDITIONAL_PASS`（工具链已打通；生产未做，本阶段不投入）。**

---

## 3. Ohshima 2026 CMC–GCMC

### 3.1 来源与 SHA

| 项 | 值 |
|---|---|
| 主文 DOI | **10.1021/acsomega.5c12120** |
| 主文 PDF | `01_科研文献/Phase12_补充资料/MonteCarlo/papers/pdf/Ohshima_2026_Liquid_phase_MC_drug_MOF_10.1021-acsomega.5c12120.pdf` |
| 主文 SHA-256 | `41351ea6d0069daf86c74c2f56767bb2c38f7d6be3053e540640636fffce7daf` |
| SI PDF | `01_科研文献/Phase13_公开资料/Ohshima2026/Ohshima2026_SI_ao5c12120_si_001.pdf` |
| SI SHA-256 | `d23adff0e82e027d377517ccc33006bb222edf7f3486c7454d0fc56afe84f33c` |
| 期刊/年 | *ACS Omega* 2026, 11, 21857–21869 |

### 3.2 本阶段新增定位：ZIF-8 结构来源

Phase 14 记录 SI 的 ZIF-8 结构“fixed to the reported structure (ref 74)”，但 SI 只列 refs 1–6，无法定位。Phase 15 在主文参考文献中定位到：

| 项 | 值 |
|---|---|
| ref 74 | Fairen-Jimenez, D.; Moggach, S. A.; Wharmby, M. T.; Wright, P. A.; Parsons, S.; Düren, T. “Opening the Gate: Framework Flexibility in ZIF-8 Explored by Experiments and Simulations.” *J. Am. Chem. Soc.* **2011**, 133, 8900–8902. |
| DOI | **10.1021/ja202154j**（CrossRef 核验） |
| 意义 | ZIF-8 结构的**文献来源**已定位；但 Ohshima 实际使用的 CIF/电荷/截断仍不在 SI 中 |

### 3.3 本地可用的 ZIF-8 结构（候选，不是 Ohshima 输入）

| 文件 | SHA-256 | 状态 |
|---|---|---|
| `04_MOF_MCOF/结构文件/新获原始文献结构/ZIF-8_COD-7111973_original.cif` | `963e123558ec70c5d0a0cf9959df46139d19ba15c5a4023231e0d558087a8793` | COD 7111973；早前审计存在部分占位/无序，Phase 14 已拒绝用于定量 |
| `04_MOF_MCOF/结构文件/新获原始文献结构/ZIF-8_COD-7111973_audit.json` | `58fd996bc8f441cf8354f91e09ae5440e7d86b521b19daaa6935a07c9552940e` | 审计记录 |
| RASPA2 源码 `structures/mofs/cif/ZIF-8.cif` | 未纳入正式证据（位于 `.tmp` 构建缓存） | 通用 RASPA 结构，不等于 Ohshima 输入 |

### 3.4 仍缺失的输入

| 输入 | 状态 | 说明 |
|---|---|---|
| ZIF-8 **精确** CIF | **缺失** | ref 74 已定位，但 SI 未附文件；COD 7111973 不能直接替代 |
| ZIF-8 Mulliken 电荷 | **缺失** | SI 未给 |
| 5-FU 坐标 | **缺失** | SI 只给 UFF 类型/LJ/电荷，无坐标/连接顺序 |
| 5-FU 键/角/二面角 | **缺失** | 只给 UFF 原子类型 |
| EtOH 键合项 | **缺失** | 引 ref 5（Guevara-Carrion 2021），SI 未列 |
| MeOH 键合项 | **缺失** | 引 ref 6，SI 未列 |
| RASPA 分子定义 `.def` | **缺失** | 未提供 |
| 数值逸度–浓度表 | **缺失** | 只有 Figure S5，无数值表 |
| 作者公开仓库 | **未发现** | 主文/SI 未给 GitHub/Zenodo/数据可用性链接 |

### 3.5 判定

**`NOT_REPRODUCIBLE_FROM_PUBLIC_INPUTS`。**  
可以复现的是“SI 参数值”（Phase 14 已逐值核验 25 行），**不是可执行体系**。本阶段没有用猜测补齐，也没有运行任何 CMC/GCMC。

**边界：** 不得把自己构建的 ZIF-8/5-FU/EtOH 体系称为“Ohshima 复现”；只能称为“基于公开参数的独立模型”。

---

## 4. 离子体系与 PMF

### 4.1 Pan 2025 离子相关 SI 审计

| 项 | 值 |
|---|---|
| 主文 DOI | **10.1039/d5sc01596k** |
| 主文 PDF SHA-256 | `59b9915d1e69fa27b2bbf1952b872e4679b5127b69d56bde6f06fea3e6074943` |
| SI PDF SHA-256 | `2a4a12b4f7c9a3c1fe8a3a1bc955836646a8912a82b075c05a16213fbdb1d4fc` |
| SI 离子内容 | Li⁺/Na⁺/K⁺ 水合自由能、RDF、配位数定义（r₀ = 2.70/3.18/3.53 Å）、 residence time；不是完整力场参数表 |
| Phase 13 已核验 | 106/106 参数行与作者仓库逐行匹配（框架/水/离子相关） |
| 仍缺 | 反离子/电荷补偿、物理浓度、离子–框架交叉项、与 UPA 的竞争吸附 |

### 4.2 本阶段决定

- **不向 MOF-808 任意添加 Li⁺/Na⁺/K⁺**；
- **不启动 UPA PMF**（缺少可信 UPA–MOF 交叉力场）；
- 只做参数来源审计；没有新的离子 MD/GCMC。

**理由：**
1. 离子参数、反离子、电荷补偿和物理浓度未完成审核；
2. UPA 力场本身仍是 `PARTIAL`；
3. T1 节点未获结构化学批准；
4. 没有交叉项，PMF 的自由能曲线不可信。

**判定：`NOT_STARTED`（审计完成；生产未做）。**

---

## 5. 分支状态汇总

| 分支 | 状态 | 本阶段动作 | 是否产生新数值 |
|---|---|---|---|
| MB-pol / MBX | `CONDITIONAL_PASS` | 版本/输入冻结；不重编译、不重单测、不生产 | 否 |
| Ohshima CMC–GCMC | `NOT_REPRODUCIBLE_FROM_PUBLIC_INPUTS` | 结构来源定位（ref 74 / DOI）；缺口复核 | 否 |
| 离子 / PMF | `NOT_STARTED` | Pan 2025 SI 审计；不加离子、不启动 PMF | 否 |

**边界：** 三个分支都没有产生载药量、吸附自由能、扩散系数或水结构结论；不得把文献值写成本项目实测。

---

## 6. 判定

| 问题 | 判定 |
|---|---|
| 是否重复 MBX 编译/单测？ | **否**（按任务要求） |
| 是否启动 MB-pol 生产？ | **否** |
| Ohshima 结构来源是否进一步定位？ | **是**（ref 74 = Fairen-Jimenez 2011，DOI 10.1021/ja202154j） |
| Ohshima 是否可复现？ | **否**（精确 CIF/电荷/键合项/分子定义/逸度表仍缺） |
| 是否向 MOF-808 添加离子？ | **否** |
| 是否启动 UPA PMF？ | **否** |

**总体：`PARTIAL`（来源审计有进展；三个分支均未生产）。**
