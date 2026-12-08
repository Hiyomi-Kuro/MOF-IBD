# Phase 15｜计算推进与门控矩阵

**日期：** 2026-12-08  
**上游：** Phase 14 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**  
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 工作包状态

| 工作包 | 目标 | 状态 | 门控 | 关键证据 | 仍存在的阻断 |
|---|---|---|---|---|---|
| **P0** 证据冻结/环境 | Git、RASPA 遗留、勘误、环境、测试 | **完成** | **`PASS`** | HEAD=`1d8af52` = `origin/main`；RASPA 遗留进程已于 10:40:11 自行完成（0 warnings），7/7 文件匹配 HEAD；109 测试（108 过/1 跳）；AmberTools 26.0 安装 | `vendor-hashes` 仍 FAIL（`__pycache__` 827 项）；不重写旧哈希 |
| **P1** UPA 身份/构象 | 三微观态、pKa、重采样 | **完成** | **`PASS`** | EMA pKa1 4.7 = 咪唑 N；N9=五元咪唑 N，N17=六元吡嗪 N；ETKDGv3 3×100，**49/34/39 个不同几何**，0 失败 | 无生产构象/水相加权 |
| **P2** UPA 力场 | GAFF2 + AM1-BCC | **完成到拓扑/验证** | **`PARTIAL`** | 三态 tleap 0 errors；16 类型/态；键/角/二面角/LJ 完整；5 个小分子同路线验证；sander 无 NaN | 阳离子原始电荷和 0.996/0.997（偏差 3–4×10⁻³）；13 个通用 improper/态；无 QM 参考 |
| **P3** T1/DFT | 化学审查 + cutoff | **部分完成** | **`STRUCTURE_CHEMISTRY_REVIEW_PENDING` + `METHOD_DIAGNOSTIC_ONLY`** | T1 84 原子、6×8 配位、电荷 0；**发现 6/6 甲基 H 缺陷**并建 v2 候选；50/60 Ry 收敛 | 无人工签字；50 vs 60 Ry 差 5.9 Ha；70 Ry/40 Å 盒内存失败；周期 `BLOCKED_BY_MEMORY` |
| **P4** UPA–Zr6 | 局部相互作用 | **仅初始几何** | **`BLOCKED_BY_T1_CHEMISTRY_REVIEW`** | 24 个 `INITIAL_GEOMETRY_ONLY`；最短 4.91 Å；0 个 <2.5 Å 冲突 | 无能量；P2/P3 未过；无交叉项 |
| **P5** 其他分支 | MBX/Ohshima/离子 | **审计完成，不生产** | **`PARTIAL`** | MBX 冻结；Ohshima ref 74 = Fairen-Jimenez 2011；Pan SI 审计 | Ohshima `NOT_REPRODUCIBLE_FROM_PUBLIC_INPUTS`；离子/PMF 未启动 |
| **P6** 整合 | 统一门控 | **完成** | **`PASS`** | 本文件 | 无新数值 |

---

## 2. 九个必答问题

| # | 问题 | 状态 | 依据 |
|---:|---|---|---|
| 1 | UPA 三种微观态是否已获得可靠分子参数？ | **`PARTIAL`** | 三态 GAFF2/AM1-BCC 拓扑完整、可运行；中性电荷和 1×10⁻⁶；阳离子 0.996/0.997，需归一化；13 个通用 improper/态；无 QM 参考 |
| 2 | N9⁺ 和 N17⁺ 的化学合理性是否进一步确认？ | **N9⁺ `PASS`；N17⁺ `EXPLORATORY_ONLY`** | EMA EPAR：pKa1 4.7 = 咪唑 N；N9 是咪唑吡啶型 N；N17 是吡嗪 N，EMA 未支持其为 pKa1 位点 |
| 3 | UPA 构象集合是否真正具有独立构象？ | **是（49/34/39 个不同几何）** | ETKDGv3 3×100，MMFF94s，0 失败；去重 0.05 Å；聚类 0.5 Å；逐种子也收敛到同一组极小点 |
| 4 | GAFF2 是否能够完整描述 UPA？ | **拓扑上 `PASS`；生产级 `PARTIAL`** | tleap 0 errors、16 类型、键/角/二面角/LJ 完整、sander 无 NaN；但电荷和/通用 improper/QM 验证不足 |
| 5 | T1 簇是否获得结构化学批准？ | **`STRUCTURE_CHEMISTRY_REVIEW_PENDING`** | 重原子/配位/电荷复核通过；但 6/6 甲基 H 缺陷（v1）；v2 候选待人工签字 |
| 6 | CP2K 是否具备完成生产级 T1 DFT 的条件？ | **否** | 50/60 Ry 完成但差 5.9 Ha；70 Ry/40 Å 盒 segfault；无优化/频率/BSSE；需 ≥64 GB HPC |
| 7 | 是否首次获得可重复的 UPA–Zr6 局部相互作用计算结果？ | **否** | P4 `BLOCKED_BY_T1_CHEMISTRY_REVIEW`；只有 24 个初始几何，无能量 |
| 8 | 是否具备开展 UPA–MOF-808 生产级 MD 的必要条件？ | **否** | 无完整验证 UPA 力场、无签字 T1、无交叉项、无 DFT 基准 |
| 9 | 目前最重要的科研瓶颈是什么？ | **T1 结构化学签字 + 生产级 DFT/交叉项验证** | T1 是 P4 的硬门控；UPA 阳离子电荷/通用 improper 是第二瓶颈；HPC 内存是第三瓶颈 |

---

## 3. 本阶段可以/不可以声称的事

| 可以 | 不可以 |
|---|---|
| UPA 三微观态身份、分子式、电荷、立体化学、显式氢已复核 | “UPA 三态已在溶液中确认” |
| EMA 给出 pKa1 4.7 = 咪唑氮；N9⁺ 有文献依据 | “N17⁺ 是生理相关物种”或“N9⁺/N17⁺ 按 pKa 4.7 分配比例” |
| ETKDGv3 重采样得到 49/34/39 个不同几何，0 失败 | “已穷尽 UPA 的全部构象”或“这些是水相自由能加权构象” |
| 三态 GAFF2/AM1-BCC 拓扑可生成、可最小化、无 NaN | “UPA 力场已生产级验证” |
| 5 个代表分子（含咪唑鎓）同路线验证通过 | “UPA 的 QM 验证已完成” |
| T1 重原子/配位/电荷/羧酸根模式复核通过 | “T1 已获结构化学批准”或“T1 可直接用于吸附” |
| 发现并修正 Phase 14 甲基 H 模板缺陷（v2 候选） | “v2 已经 DFT 优化/频率验证” |
| 50/60 Ry 诊断单点完成 | “T1 DFT 已收敛”或“50/60 Ry 能量可算结合能” |
| 已建立 24 个无碰撞初始几何 | “UPA 已与 Zr6 节点结合”或“有吸附能” |
| RASPA 遗留进程已自行完成、输出已冻结 | “Phase 13 TIP5P 水盒是 Phase 15 证据” |

---

## 4. 永久边界

- **没有湿实验**：载药、释放、稳定性、细胞、动物、临床全部 `NOT_MEASURED` / `NO_WET_LAB`。
- 几何可达性 ≠ 载药；真空 DFT 结合能 ≠ 水相吸附自由能；1 bar GCMC ≠ 液相载量。
- 未经验证的 UPA–MOF 交叉项不得用于 MD/PMF/GCMC。
- 文献 pKa、Pan/Ohshima 参数、Yang 结构均为文献/外部来源，不是本项目实测。
- T1 是理论模型截取，不是实验晶体；乙酸帽不是 BTC 连接子。
- 不同 cutoff 的总能量不能直接比较；50/60 Ry 不能用于吸附能。

---

## 5. 总体门控

**`CONDITIONAL_GO`。**

理由：

1. **前进的部分**：UPA 身份/酸碱化学/构象重采样完成；GAFF2/AM1-BCC 三态拓扑生成并可运行；T1 甲基 H 缺陷定位并给出 v2 候选；CP2K 50/60 Ry 诊断完成；RASPA 遗留进程/输出冻结；AmberTools 环境建立。
2. **未过的硬门控**：T1 无人工结构化学签字；UPA 阳离子原始电荷和/通用 improper 未达生产级；T1 cutoff 未收敛；无交叉项。
3. **因此**：**不允许**进入 UPA@MOF-808 生产级 MD、PMF、GCMC 或“吸附自由能”计算；**允许**在人工签字和参数验证后，按最小路径继续。

**不是 `GO_FOR_HOST_GUEST_INTERACTION`：** P2/P3 未同时满足。
**不是 `BLOCKED`：** 已有可复现的力场拓扑、构象集合、T1 审查包和 HPC 方案，阻断是“待人工/待资源”，不是“无路可走”。
**不是 `NO_GO`：** 没有发现不可修复的科学错误；甲基 H 缺陷已定位并可修正。

---

## 6. 下一阶段最小放行路径

1. **T1 人工结构化学签字**：审查 `T1_chemistry_review_packet/`，决定 v2 是否可接受；如不接受，重建乙酸帽/更大片段。
2. **UPA 阳离子电荷/参数验证**：决定是否接受“原始 AM1-BCC + 文档化归一化”；对 13 个通用 improper 做 QM/参考分子验证，或至少在 MD 中监测芳香平面性。
3. **HPC T1 DFT**：≥64 GB、≥200 Ry、TZV2P、smearing、几何优化 + 频率；先做 cutoff 收敛，再做 BSSE/溶剂敏感性。
4. **交叉项**：只有 1–3 通过后，才做 UPA–MOF 交叉 LJ/电荷审计与 DFT 小模型趋势比较。
5. **最后**才讨论 UPA@MOF-808 局部 MD/PMF；仍不得把真空/单一构型结果写成水相载药量。

---

## 7. 判定

| 项 | 判定 |
|---|---|
| P0 | `PASS` |
| P1 | `PASS` |
| P2 | `PARTIAL` |
| P3 | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` + `METHOD_DIAGNOSTIC_ONLY` |
| P4 | `BLOCKED_BY_T1_CHEMISTRY_REVIEW` |
| P5 | `PARTIAL` |
| P6 | `PASS` |
| **总体** | **`CONDITIONAL_GO`** |
