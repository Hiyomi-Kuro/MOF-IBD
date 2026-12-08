# Phase 14｜UPA 三种微观态分子力场参数化报告

**日期：** 2026-12-08  
**对象：** Upadacitinib（UPA，PubChem CID 58557659，C17H19F3N6O）中性、N9⁺、N17⁺ 三种建模微观态  
**状态：** 结构/构象/电荷审计 **`PARTIAL_PASS`**；GAFF2/AM1-BCC 与 OpenFF Sage **`BLOCKED_BY_MISSING_SOFTWARE`**；UPA–MOF 交叉项 **未生成**  
**证据标签：** `MODEL_ONLY`；全部为计算模型，无本项目实测；全项目 `NO_WET_LAB`

---

## 1. 一句话结论

三个微观态的**身份、分子式、净电荷、显式氢、立体化学和 5 个存档构象**已逐项复核：中性为 C17H19F3N6O（电荷 0），两个阳离子为 C17H20F3N6O⁺（电荷 +1），两个手性中心均为 **(3S,4R)**，与项目既有描述一致；N9⁺ 的质子化位点是 SDF 原子序号 **9**（五元环芳香 N），N17⁺ 是序号 **17**（六元环 N）。但是：

1. 本地**没有 AmberTools（antechamber/sqm/parmchk2）**，也没有 **OpenFF Toolkit/OpenMM/Interchange**，因此 **GAFF2 + AM1-BCC 与 OpenFF Sage 两条参数化路线都无法执行**；
2. 存档的“5 个低能构象/微观态”**大量重复**：N9⁺ 的 5 个记录 RMSD 全为 0（同一几何），中性只有 2 个不同几何，N17⁺ 有 4 个不同几何；
3. 本报告**没有产生任何力场参数文件**，也没有用 Gasteiger/MMFF 电荷冒充 AM1-BCC，更没有生成 UPA–MOF-808 交叉项。

---

## 2. 输入与身份核验

| 项 | 值 | 来源 |
|---|---|---|
| 构象 SDF | `03_UPA分子研究/高级构象分析/UPA_3_modeled_protomers_low_energy_MMFF94s.sdf` | 项目既有 |
| SDF SHA-256 | `875653de774dd4197a71ce0bec7a83b3daade53775285814ead097b60637eb6d` | 本阶段计算 |
| 中性参考 SDF | `03_UPA分子研究/UPA_neutral_free_base_lowest_MMFF94s.sdf` | 项目既有 |
| 记录数 | **15**（3 微观态 × 5 构象） | RDKit 2026.09.1 |
| 中性分子式 | **C17H19F3N6O**，电荷 **0** | 计算 |
| 阳离子分子式 | **C17H20F3N6O⁺**，电荷 **+1** | 计算 |
| 中性参考一致性 | canonical isomeric SMILES **完全一致** | 计算 |
| 立体中心 | 原子 2 = **S**，原子 6 = **R** → (3S,4R) | RDKit CIP |
| 总电荷（形式） | 中性 0；N9⁺ +1；N17⁺ +1 | 计算 |

**微观态标签依据：** 唯一带形式正电荷且带 1 个显式 H 的 N，其 SDF 原子序号分别为 **9**（芳香、五元环）与 **17**（六元环）。序号与项目沿用的 “N9/N17” 标签一致；本报告同时记录环成员关系，不把标签当作已确认的溶液主物种。

**边界：** pKa ≈ 4.7 来自 FDA 临床药理资料，是**文献值**，不是本项目测量；不能据此断言某一微观态在肠道或制剂中是主物种。

---

## 3. 构象审计

| 微观态 | 记录数 | MMFF94s 能量范围 / kcal·mol⁻¹ | 最大两两 best-RMS / Å | 不同几何数（RMS>0.05 Å） |
|---|---:|---:|---:|---:|
| 中性 | 5 | 9.0505 – 9.1818（0.131） | 0.970 | **2** |
| N9⁺ | 5 | 64.3581（全相同） | **0.000** | **1** |
| N17⁺ | 5 | 18.2639 – 19.1626（0.899） | 1.346 | **4** |

**解释与限制：**

- 同一微观态内的相对 MMFF94s 能量差很小（≤0.9 kcal/mol），但**不同质子化态的绝对 MMFF94s 能量不可直接比较**，不能据此判断质子化优势。
- N9⁺ 的 5 条记录几何完全相同，说明该微观态的构象采样实际上只有 1 个构象；这不满足“构象集合”的参数化验证要求。
- 现有构象主要覆盖哌啶/酰胺侧的局部旋转；没有做系统性旋转键扫描，也没有在显式溶剂下重优化。
- 本阶段**没有**新增构象，也没有把 MMFF94s 构象当作生产构象。

---

## 4. 电荷与参数完整性检查

| 检查项 | 中性 | N9⁺ | N17⁺ | 说明 |
|---|---|---|---|---|
| 显式氢完整 | 是 | 是 | 是 | 15 条记录均为全显式 H |
| 形式电荷 = 分子式电荷 | 是 | 是 | 是 | RDKit 形式电荷求和 |
| Gasteiger 电荷和 | 0.000000 | 1.000000 | 1.000000 | **仅诊断**；RDKit 归一化，不代表 AM1-BCC |
| MMFF94 部分电荷 | 已导出 | 已导出 | 已导出 | **仅诊断**；MMFF94 ≠ GAFF2 |
| 键/角/二面角参数完整性 | **未评估** | **未评估** | **未评估** | 无 GAFF2/OpenFF 参数文件 |
| LJ 参数完整性 | **未评估** | **未评估** | **未评估** | 同上 |
| 力场能量计算 | MMFF94s 单点 | MMFF94s 单点 | MMFF94s 单点 | 只用于构象相对能 |

**明确禁止的替代：** 没有把 Gasteiger 电荷、MMFF94 电荷、UFF 或 DREIDING 参数写成 GAFF2/AM1-BCC/OpenFF 参数；没有手工填写缺失的键合项。

---

## 5. 两条参数化路线的可用性

### 路线 A：GAFF2 + AM1-BCC

| 组件 | 本地状态 |
|---|---|
| AmberTools / `antechamber` | **MISSING** |
| `sqm`（AM1-BCC） | **MISSING** |
| `parmchk2` | **MISSING** |
| `tleap` | **MISSING** |
| 结论 | **`BLOCKED_BY_MISSING_SOFTWARE`** |

### 路线 B：OpenFF Sage

| 组件 | 本地状态 |
|---|---|
| `openff-toolkit` | **MISSING** |
| `openff-interchange` | **MISSING** |
| `openmm` | **MISSING** |
| 结论 | **`BLOCKED_BY_MISSING_SOFTWARE`** |

两条路线独立记录，**没有混合**不同力场家族的参数。

---

## 6. CP2K 单分子参考（未执行）

任务允许“如可行，用 CP2K 对小分子做独立量子化学参考”。本阶段**没有执行**：

- 当前 CP2K 在 WSL1 上对 84 原子 T1 簇已出现内存/mmap 不稳定（见 P4 报告）；
- UPA 三种微观态的 DFT 需要先确定电荷、自旋、构象与泛函/基组，且 46 原子体系在 8–9 GB 可用内存下仍有风险；
- 单分子 DFT 只能检查几何/电荷趋势，**不能**写成 UPA–MOF 结合能。

因此本项保持 `NOT_STARTED`，不用低精度结果替代。

---

## 7. 已交付文件

目录：`03_UPA分子研究/Phase14_UPA_ForceField/`

| 文件 | 内容 |
|---|---|
| `microstate_identity.json` | 身份、分子式、电荷、质子化位点、立体中心、构象 RMSD、Gasteiger 和 |
| `microstate_identity.csv` | 15 条记录逐条身份/能量 |
| `conformer_energies.csv` | 每个微观态内的相对 MMFF94s 能量 |
| `gasteiger_charges_diagnostic.csv` | 逐原子 Gasteiger 与 MMFF94 电荷（**诊断，不是力场参数**） |
| `atom_mapping.csv` | 逐原子元素、形式电荷、邻居、环成员（保留 SDF 序号） |
| `UPA_neutral_explicitH.sdf` | 中性 5 构象，显式 H，原始坐标 |
| `UPA_cation_1_explicitH.sdf` | N9⁺ 5 构象 |
| `UPA_cation_2_explicitH.sdf` | N17⁺ 5 构象 |
| `parameterization_gap_audit.json` | 路线 A/B 缺失软件与“做了什么/没做什么” |

生成脚本：`07_科研代码/scripts/phase14_upa_microstate_audit.py`（只读原始 SDF，不修改）。

---

## 8. 判定

| 问题 | 判定 |
|---|---|
| 三个微观态身份是否核验？ | **是**（分子式、电荷、H、立体化学、参考 SDF 一致） |
| N9/N17 标签是否有原子序号依据？ | **是**（SDF 原子 9 = 五元环 N；17 = 六元环 N） |
| 构象集合是否充分？ | **否**（N9⁺ 只有 1 个不同几何；中性 2 个） |
| GAFF2 + AM1-BCC 是否完成？ | **否**（缺 AmberTools） |
| OpenFF Sage 是否完成？ | **否**（缺 OpenFF/OpenMM） |
| 是否生成 UPA–MOF 交叉项？ | **否**（本阶段禁止） |
| 当前可用参数等级 | **仅 MMFF94s 诊断；无生产级 UPA 力场** |

**总体：`PARTIAL_PASS`（身份与构象审计通过，参数化阻断于软件缺失）。**
