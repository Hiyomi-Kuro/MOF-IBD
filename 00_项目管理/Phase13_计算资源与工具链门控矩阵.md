# Phase 13｜计算资源与工具链门控矩阵

**日期：** 2026-12-07
**上游门控：** Phase 12B `CONDITIONAL_GO_FOR_METHOD_AND_ACQUISITION`
**本阶段总体：** `CONDITIONAL_GO`（TIP4P-Ew MD 晶格基准通过；MC/周期 DFT 仍阻断）
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`

---

## 1. 工作包状态

| 工作包 | 目标 | 状态 | 门控 | 关键证据 | 阻断/缺口 |
|---|---|---|---|---|---|
| **P0** 公开资料 | Frank 2024、Paesani 仓库、Pan SI、Ohshima SI | **完成** | `PASS` | 22 行来源账本；18 个仓库文件 Git blob + SHA-256；Frank 接受稿；Ohshima 16 页 SI | ChemRxiv 预印本 403；Frank 最终出版社版付费 |
| **P0b** 历史勘误 | 2040→1040 水；协议分支 | **完成** | `PASS` | `Phase13_Pan2025水分子数与协议勘误.md` | 无 |
| **P1** 软件环境 | LAMMPS、CP2K、RASPA2 最小工具链 | **完成（部分验收）** | `PASS_WITH_GAPS` | LAMMPS 2024/2026；CP2K 2026.2；RASPA2 2.0.47；H2O SCF 通过 | MBX、PLUMED、ORCA 缺失；RASPA2 未通过完整示例 |
| **P2** Pan MD 基准 | 空框架 + 1040 水，TIP4P-Ew | **部分完成** | `CONDITIONAL_PASS` | 100.15 K a=35.0820±0.0227 vs 35.0803 Å（0.005%）；水合 20 ps 稳定 | 生产长度/多种子/95% CI/离子/PMF 未做；MB-pol 未做 |
| **P3** Ohshima MC | CMC+Widom+GCMC | **受阻** | `BLOCKED` | SI 恢复；RASPA2 构建；体系配对纠正 | ZIF-8 结构/电荷、5FU/EtOH 键合项与坐标、RASPA 分子定义缺失 |
| **P4** 周期 DFT | Model I PBEsol-D3 | **受阻** | `BLOCKED_BY_MEMORY` | 312 原子输入；H2O SCF 通过 | 312 原子 SCF ENOMEM；无晶格/PA |
| **P5** UPA 局部相互作用 | 条件性 DFT | **未启动** | `BLOCKED` | — | P4 未通过；T1 未批准；无 ORCA |
| **P6** 跨尺度整合 | 证据整合 | **完成（定性）** | `PASS_WITH_GAPS` | 执行报告 §7 | 缺 MC/DFT 数值；不能给载药机制结论 |

---

## 2. 放行条件（Phase 12B §4）逐项

| # | 条件 | Phase 13 状态 |
|---:|---|---|
| 1 | MOF-808 端基/电荷模型经专家签字 | **未完成**（T1 未批准） |
| 2 | DFT 簇模型优化+频率+BSSE | **未完成** |
| 3 | MD 力场来源核验；水/离子基准复现 | **部分**：来源 106/106 核验；空框架晶格通过；水合 20 ps；离子未做 |
| 4 | 药物参数与交叉项经 DFT/实验校验 | **未开始** |
| 5 | MC 基准复现 | **未完成**（输入缺失） |
| 6 | 至少一个药物–MOF 实验载药/释放数据 | **无**（`NO_WET_LAB`） |
| 7 | 所有输入/输出 SHA、命令、退出码、误差齐全 | **部分**：MD/DFT/MC 运行均有日志与 SHA；误差仅块标准差 |

**结论：** 7 项中 0 项完全满足；第 3 项部分满足。生产级 UPA@MOF-808 仍 **`BLOCKED`**。

---

## 3. 本阶段可以/不可以声称的事

| 可以 | 不可以 |
|---|---|
| Frank 2024 方法来源已核验 | “Frank 2024 全文已按出版社最终版核对” |
| Pan 2025 的 106 个参数与作者仓库逐行一致 | “MB-pol 生产模拟已复现” |
| TIP4P-Ew 空框架 100.15 K 晶格通过 | “水合 MOF-808 的 298 K 晶格已复现” |
| 1040 水模型已正确建立 | “载药量/扩散系数/吸附自由能已算出” |
| CP2K 可运行小体系 | “MOF-808 周期 DFT 已完成” |
| RASPA2 已构建 | “CMC-GCMC 已复现” |
| 20 ps 水合轨迹稳定 | “MOF-808 在水相长期稳定” |

---

## 4. 下一阶段最小放行路径

1. **P2 生产化**：水合 1 ns × 3 种子；或先做 200 ps × 3，报告 95% CI；补 Li⁺/Na⁺/K⁺ 单离子体系与 RDF/配位数。
2. **MBX 构建**：LAMMPS + MBX，跑通 `in.mof_water` 的 MB-pol 分支；与 TIP4P-Ew 分支对比。
3. **P3 输入**：取得/重建 ZIF-8 结构 + Mulliken 电荷 + 5FU/EtOH 完整分子定义；先做 CMC+Widom 逸度，再做二元 GCMC。
4. **P4 资源**：在 ≥128 GB 内存节点上跑 312 原子 PBEsol-D3 单点，再做晶格优化；同时完成 T1 簇签字。
5. **P5**：只有在 P4 与 T1 都通过后才启动 UPA 局部相互作用。

---

## 5. 永久边界

- 没有湿实验：载药、释放、稳定性、细胞、动物、临床全部 `NOT_MEASURED` / `NO_WET_LAB`。
- 几何可达性 ≠ 载药；真空 DFT 结合能 ≠ 水相吸附自由能；1 bar GCMC ≠ 液相载量。
- 未验证的 UFF/DREIDING 混合力场不得用于 UPA 生产 MD；未验证的药物–MOF 交叉项不得用于 PMF。
