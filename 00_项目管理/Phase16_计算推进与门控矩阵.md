# Phase 16｜计算推进与门控矩阵

**日期：** 2026-12-08  
**上游：** Phase 15 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**（仅限方法学/证据链推进；**不是**生产 MD 放行）  
**三个研究门控：** A 局部 QM = `BLOCKED`；B 生产交叉力场 = `NO_GO`；C 生产 MD = `NO_GO`  
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 工作包状态

| 工作包 | 目标 | 状态 | 门控 | 关键证据 | 仍存在的阻断 |
|---|---|---|---|---|---|
| **P0** 基线/证据 | Git、Phase 15 完整性、文档同步、测试 | **完成** | **`PASS`** | HEAD=`94e0d2b`=`origin/main`；Phase 15 **214/214** SHA 匹配；最终 **116 测试（115 过/1 跳/0 失败）**；navigation 305/0 | portability `vendor-hashes` FAIL 1（827 项 `__pycache__`；不重写旧哈希） |
| **P1** T1 模型 | 甲基 H 重审、v3、BTC-edge、审查包 | **完成到候选** | **`STRUCTURE_CHEMISTRY_REVIEW_PENDING`** | v2 排序目标写反已复现；v3 用正确目标函数；6×24 扫描；0 严重非键冲突；BTC-edge 97 原子候选；审查表空白 | **无人工签字**；无 DFT 优化/频率；BTC-edge 有 COOH 封端假设 |
| **P2** UPA 参数 | 电荷根因、C16/C17、improper、QM | **完成到审计** | **`PARTIAL`** | 电荷偏差根因=sqm 3 位小数；BCC 增量总和≈0；映射 1:1；C16/C17 `ATOMTYPE_UNVERIFIED`；12 通用+1 specific improper；稠合芳环对照 | 无 QM 参考；C16/C17 未独立验证；严格 1e-4 阈值不可达 |
| **P3** DFT 方法 | 输入审计、D3/XC 真值、收敛、模板 | **完成到诊断/模板** | **`METHOD_DIAGNOSTIC_ONLY` + `BLOCKED_BY_MEMORY`（本机）** | XC=PBEsol（逐位复现）；D3=**D3(0)**（`.dftd` 证据）；50/60 Ry 差 5.909 Ha；250 Ry/TZV2P/D3(BJ) 模板 + Slurm | cutoff/基组/SCF 未收敛；本机 50 Ry 变体 `mmap errno 12`；无优化/频率/BSSE |
| **P4** UPA–Zr6 | 局部 QM 相互作用 | **仅初始几何** | **`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE`** | 24 个 `INITIAL_GEOMETRY_ONLY`（T1 v3）+ 12 代表；最短 4.925 Å；0 个 <2.5 Å 冲突；complex/host/guest 模板 | 无 E_int；非化学靶向；P1/P2/P3 未过 |
| **P5** 交叉参数 | UPA–MOF 兼容性/风险 | **完成到风险表** | **`NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` / `PARTIAL`** | 三套参数来源核对；LB 候选表；Zr–water LB 与 Phase 13 一致；H 键交叉 ε 对混合规则 2.4× 敏感 | 无 DFT 参考；CM5 vs AM1-BCC；N9⁺ 净 +1 无反离子方案 |
| **P6** HPC | 资源方案/模板 | **完成到规划** | **`CONDITIONAL_PASS`** | 资源表、内存边界、benchmark 计划、6 个 Slurm 模板（含批量） | 未申请/未提交/未 benchmark；资源数字是起点 |
| **P7** 其他分支 | MBX/Ohshima/离子/PMF | **审计完成，不生产** | **`PASS`（审计）/ `BLOCKED_BY_MISSING_INPUT`（Ohshima）** | Phase 13/15 证据保留；未重复编译/示例 | Ohshima 完整输入仍缺；离子/PMF 未启动 |
| **P8** 整合 | 统一门控 | **完成** | **`PASS`** | 本文件 | 无新数值 |

---

## 2. Phase 16 必答的 14 个问题

| # | 问题 | 回答 | 依据 |
|---:|---|---|---|
| 1 | T1_v2 是否真正通过了几何和非键接触审查？ | **重原子/配位/电荷通过；v2 甲基 H 几何通过；但 v2 扭转选择目标函数错误。v3 才是正确目标函数，且无非键冲突。** | `T1_geometry_audit_phase16.json`、`T1_v2_v3_methyl_comparison.csv` |
| 2 | Phase 15 的甲基氢扭转选择算法是否影响了最终结构？ | **是，但影响有限**：v2 在 6/6 甲基上选了较小 H···O 间距；v3 改善 0.05–0.28 Å；没有严重冲突。 | 6×24 扫描 |
| 3 | 是否需要 T1_v3 或 BTC 扩展节点模型？ | **v3：是**（修正算法）；**BTC-edge：可选**（已建 97 原子候选，带封端假设）。 | `BTC_edge/T1_BTC_edge_build.json` |
| 4 | T1 是否获得人工结构化学批准？ | **否**。`STRUCTURE_CHEMISTRY_REVIEW_PENDING`。 | 审查表全 `PENDING` |
| 5 | UPA N9⁺/N17⁺ 的 AM1-BCC 电荷和偏差是否找到根因？ | **是**：sqm.out 逐原子 3 位小数舍入；BCC 增量总和≈0；映射 1:1。 | `UPA_parameter_audit_phase16.json` |
| 6 | C16/C17 原子类型 warning 是否得到解决？ | **否，但已定性**：稠合 5/6 氮杂芳环通用歧义；**`ATOMTYPE_UNVERIFIED`**；不手工改。 | `fused_ring_reference/` |
| 7 | 13 个 improper 中哪些真正需要 QM 重新验证？ | **酰胺 C5 的 X–X–c–o；稠合芳环的 X–X–cc–X / X–X–cd–X（C12/C14/C17/C10/C11）**；其余 K=1.1 default/specific 优先级低。 | `UPA_improper_map_phase16.csv` |
| 8 | CP2K 是否已正确执行 PBEsol-D3？ | **XC=PBEsol 是；D3 是零阻尼（D3(0)），不是 BJ。** | `.dftd` + 水分子显式 PBEsol |
| 9 | T1 的 cutoff、基组和 SCF 是否达到可接受的数值收敛？ | **否**。50/60 Ry 差 5.909 Ha；基组是 DZVP-SR/TZVP；SCF 1e-4；无优化/频率。 | Phase 15 输出 |
| 10 | 是否首次得到可信、可重复的 UPA–Zr6 局部相互作用能？ | **否**。P4 阻断；只有初始几何。 | 本报告 |
| 11 | 结果对 UPA 质子化状态和 T1 封端模型是否敏感？ | **未计算 E_int，无法回答**；但已建立 N9⁺/中性初始几何与 T1_acetate/BTC-edge 模型，供未来敏感性研究。 | P4/P5 |
| 12 | 是否可以开展生产级 UPA–MOF 交叉力场开发？ | **否**。`NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD`。 | P5 |
| 13 | 是否可以开展 UPA@MOF-808 生产级 MD？ | **否**。`NO_GO_FOR_PRODUCTION_MD`。 | P1/P2/P5/P6 |
| 14 | 当前最重要的科学瓶颈是什么？ | **T1 人工结构化学签字 + 生产级 DFT 收敛**（并列）；其次是 UPA 电荷/原子类型和交叉项验证。 | 本矩阵 |

---

## 3. 三个研究门控（必须分开判断）

### A. 是否可以进行局部 QM 相互作用研究？

**`BLOCKED`。**

需要：

- T1 获得适用范围明确的人工批准 → **未满足**；
- UPA 分子身份可靠 → 身份 **PASS**，但参数 `PARTIAL`；
- DFT 方法达到合理收敛 → **未满足**（`METHOD_DIAGNOSTIC_ONLY`）。

允许做的事：保留初始几何、建立输入、做方法学审计。  
不允许做的事：输出正式 E_int、把 E_int 写成吸附自由能。

### B. 是否可以建立生产级交叉力场？

**`NO_GO`。**

需要：

- UPA 电荷/参数通过验证 → `PARTIAL`；
- T1 通过验证 → `PENDING`；
- 关键 UPA–MOF 相互作用有 DFT 参考 → **无**；
- 交叉项有明确来源或拟合依据 → 只有 LB 候选，无验证。

### C. 是否可以开展 UPA@MOF-808 生产级 MD？

**`NO_GO`。**

需要：

- 完整验证的 UPA 力场 → `PARTIAL`；
- 验证的 MOF 力场 → 来源链 VERIFIED，但生产 MB-pol 未复现；TIP4P-Ew 分支已跑；
- 验证的交叉项 → **无**；
- 可靠周期框架 → Phase 13 周期 DFT `BLOCKED_BY_MEMORY`；
- 水模型/离子参数 → TIP4P-Ew 有；N9⁺ 反离子无；
- 验证的初始载药构型 → **无**；
- 足够模拟长度/重复 → **无**。

**A 不通过不代表 B 通过；B 不通过不代表 C 通过。本阶段 A/B/C 分别是 `BLOCKED` / `NO_GO` / `NO_GO`。**

---

## 4. 本阶段可以/不可以声称的事

| 可以 | 不可以 |
|---|---|
| T1 重原子、6×8 配位、12 桥连羧酸根、电荷 0 已独立复核 | “T1 已获结构化学批准” |
| Phase 15 v2 甲基 H 扭转目标函数写反；v3 已按正确目标函数重建 | “v3 已 DFT 优化/频率验证” |
| v3 无非键严重冲突 | “T1 已通过完整结构化学审查” |
| BTC-edge 候选已建立，环平面、C–C、C152–C153 已检查 | “BTC-edge 是完整 MOF-808 孔壁” |
| UPA 电荷和偏差根因是 sqm 3 位小数；BCC/映射正常 | “UPA 力场已生产级验证” |
| C16/C17 是稠合 5/6 氮杂芳环通用歧义；已标记 UNVERIFIED | “C16/C17 已修正” |
| XC 是 PBEsol；D3 是零阻尼 | “Phase 15 用了 D3(BJ)” |
| 50/60 Ry 诊断点存在但差 5.909 Ha | “T1 DFT 已收敛” |
| 生产 CP2K/Slurm 模板已建立 | “HPC 资源已验证/作业已提交” |
| 24 个无碰撞初始几何已建立 | “UPA 已与 Zr6 节点结合” |
| LB 交叉项已算并做敏感性 | “UPA–MOF 交叉力场已验证” |
| 没有任何湿实验 | 任何载药/释放/细胞/动物结论 |

---

## 5. 最小放行路径

1. **T1 人工签字**：审查 `04_MOF_MCOF/Phase16_T1_review_packet/`；决定 v3 是否可接受；明确“仅局部节点”适用范围。
2. **UPA 参数决策**：接受“原始 AM1-BCC + 文档化 0.996/0.997”，或改用更高精度电荷源；对 C16/C17 做敏感性/参考验证；对 priority impropers 做 QM 或监测。
3. **HPC DFT 收敛**：200/250/300 Ry、TZV2P、D3(BJ)、EPS_SCF 1e-6、smearing、几何优化 + 频率；先 benchmark 再生产。
4. **P4 局部 QM**：在 1–3 通过后，用化学靶向构型（不是当前长轴放置）计算 complex/host/guest；做 BSSE/形变能/封端敏感性。
5. **P5 交叉项**：只有 P4 有 DFT 趋势后，才讨论 LB 或拟合；先解决 CM5/AM1-BCC 电荷一致性和 N9⁺ 反离子。
6. **P6 生产 MD**：最后才讨论；仍不得把真空/单一构型结果写成水相载药量。

---

## 6. 判定

| 项 | 判定 |
|---|---|
| P0 | `PASS`（portability 已知 FAIL 1） |
| P1 | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` |
| P2 | `PARTIAL` |
| P3 | `METHOD_DIAGNOSTIC_ONLY` + `BLOCKED_BY_MEMORY`（本机） |
| P4 | `BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE` |
| P5 | `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD` / `PARTIAL` |
| P6 | `CONDITIONAL_PASS` |
| P7 | `PASS`（审计）/ `BLOCKED_BY_MISSING_INPUT`（Ohshima） |
| P8 | `PASS` |
| **A 局部 QM** | **`BLOCKED`** |
| **B 交叉力场** | **`NO_GO`** |
| **C 生产 MD** | **`NO_GO`** |
| **总体** | **`CONDITIONAL_GO`（仅方法学推进）** |

**不是 `GO_FOR_LOCAL_QM_INTERACTION`：** T1 未签字、DFT 未收敛。  
**不是 `BLOCKED`（总体）：** 已修复 T1 v3、定位 UPA 电荷根因、建立 DFT 模板/HPC 方案；阻断是“待人工/待资源/待收敛”，不是“无路可走”。  
**不是 `NO_GO`（总体）：** 没有发现不可修复的科学错误；P1/P2/P3 都有明确的下一步。
