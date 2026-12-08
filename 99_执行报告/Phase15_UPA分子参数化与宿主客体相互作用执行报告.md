# Phase 15｜UPA 分子参数化与宿主–客体相互作用执行报告

**日期：** 2026-12-08  
**上游：** Phase 14 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**  
**证据标签：** `MODEL_ONLY`；全项目 `NO_WET_LAB`  
**Git：** HEAD = `origin/main` = `1d8af5215f9b21f5db48cf1ba01353bb585401e4`；未 commit、未 push

---

## 1. 执行摘要

Phase 15 按 P0 → P6 实际执行。核心进展不是“做出一个漂亮吸附能”，而是**把 UPA 的分子参数化从阻断推进到可运行拓扑**，并**发现 Phase 14 T1 簇的一个真实几何缺陷**：

1. **P0 证据冻结**：本地 HEAD = `origin/main` = `1d8af52`，工作区干净（1 个未跟踪目录）；Phase 13 遗留 RASPA2 进程已于 2026-12-08 10:40:11 **自行完成**（0 warnings），7 个输出文件与 HEAD 逐字节匹配，目录冻结为 `FROZEN_COMPLETED_LEGACY_OUTPUT`；109 项测试（108 过/1 跳/0 失败）。
2. **P1 UPA**：EMA EPAR 给出 **pKa1 4.7 = 咪唑氮**、pKa2 12.8 = 酰胺氮；N9 = 五元咪唑 N，N17 = 六元吡嗪 N。**N9⁺ 有文献依据，N17⁺ 仅探索性**。ETKDGv3 3×100 重采样得到 **49/34/39 个不同几何**、26/18/23 个 0.5 Å 聚类、0 失败；Phase 14 的“N9⁺ 只有 1 个几何”问题解决。
3. **P2 UPA 力场**：AmberTools 26.0 独立环境；三态 GAFF2 + AM1-BCC 拓扑全部生成（46/47/47 原子；tleap 0 errors；16 类型/态；无未定义）。中性原始电荷和 1×10⁻⁶；N9⁺ **0.996000**、N17⁺ **0.997002**（偏差 3–4×10⁻³），另建归一化拓扑使和为 1.00000000；每态 13 个 parmchk2 通用 improper。5 个代表分子（含咪唑鎓）同路线验证通过。**总体 `PARTIAL`。**
4. **P3 T1/DFT**：T1 84 原子、6×8 配位、12 个桥连羧酸根、电荷 0；**发现 6/6 乙酸甲基 H 的 H–C–C=54.7°、H–C–H=90°、H···羧基 C=1.26 Å 的模板缺陷**，建立重原子不变的 v2 候选（109.47°/1.09 Å，无冲突）。CP2K 50 Ry E=−918.99377978 Ha（16 步），60 Ry E=−913.08452643 Ha（15 步），差 **5.909 Ha**；70 Ry 与 40 Å 盒启动 segfault。**T1 仍 `STRUCTURE_CHEMISTRY_REVIEW_PENDING`；DFT `METHOD_DIAGNOSTIC_ONLY`。**
5. **P4 UPA–Zr6**：门控未过，只建 **24 个 `INITIAL_GEOMETRY_ONLY`**（最短 4.91 Å，0 个 <2.5 Å 冲突），**无能量、无 MD/PMF/GCMC**。状态 **`BLOCKED_BY_T1_CHEMISTRY_REVIEW`**。
6. **P5 其他分支**：MBX 只冻结不重编译/不生产；Ohshima 结构来源进一步定位到 **Fairen-Jimenez 2011（DOI 10.1021/ja202154j）**，但精确 CIF/电荷/键合项/分子定义/逸度表仍缺，标记 **`NOT_REPRODUCIBLE_FROM_PUBLIC_INPUTS`**；不添加离子、不启动 PMF。
7. **P6**：总体 **`CONDITIONAL_GO`**；未达到 `GO_FOR_HOST_GUEST_INTERACTION`，因为 P2/P3 未同时通过。

---

## 2. P0｜证据冻结与状态勘误

| 项 | 结果 |
|---|---|
| 分支/HEAD | `main` / `1d8af52`；`origin/main` 同值；`rev-list --left-right --count` = `0 0` |
| 工作区 | 干净；1 个未跟踪 `02_GitHub工具/third_party/zeopp-lsmo/source/` |
| Phase 14 报告 Git 差异 | 报告写 `7cfa7c0`/“未 commit”；当前已提交 `1d8af52`，已在勘误中记录 |
| RASPA 遗留进程 | **无**；2026-12-07 23:35:38 → 2026-12-08 10:40:11 完成，0 warnings；不是被终止 |
| 7 个 RASPA 文件 | SHA-256 全部记录；与 HEAD blob 7/7 匹配；目录冻结 |
| Phase 14 状态勘误 | P1 三种子完成；RASPA2 2/2 示例；MBX 编译+34/34；GDB 可用；原始 CSV 未改写 |
| 环境 | AmberTools 26.0 新装；Python 3.12.10/RDKit 2026.09.1 未改；CP2K/RASPA/LAMMPS/MBX SHA 已记录 |
| 测试 | **109（108 过/1 跳/0 失败）**，24.2 s |
| 可移植性 | PASS=10 / FAIL=1（`vendor-hashes` 827 项 `__pycache__` 漂移；未重写旧哈希） |
| 导航 | 279 链接，0 issues，6 个历史 `.tmp` warning |

输出：[证据冻结](00_项目管理/Phase15_证据冻结与状态勘误.md)、[Phase 14 勘误](00_项目管理/Phase14_状态勘误与一致性审计.md)、[软件环境基线](00_项目管理/Phase15_软件环境基线.csv)、[RASPA 冻结 SHA](00_项目管理/Phase15_RASPA遗留输出冻结SHA256.csv)。

**判定：`PASS`。**

---

## 3. P1｜UPA 三微观态与构象

### 3.1 酸碱化学（关键新证据）

| 来源 | 内容 |
|---|---|
| FDA ClinPharm（NDA 211675） | `pKa = 4.7`（宏观，未定位点） |
| **EMA EPAR（EMA/608624/2019）** | **pKa1 = 4.7（咪唑氮）；pKa2 = 12.8（酰胺氮）** |

RDKit SSSR 环系：

- 五元咪唑环：原子 7,8,**9**,10,**11**；N9 为吡啶型 N，N11 为桥头 N；
- 五元吡咯环：12,13,**14(H)**,15,16；
- 六元吡嗪环：10,**11**,12,13,**17**,18；
- 五元吡咯烷环：2,3,**4**,5,6（**不是哌啶**）。

**结论：N9⁺ 是有文献依据的候选质子化态；N17⁺ 仅探索性。** 宏观 pKa 4.7 不能拆成 N9⁺/N17⁺ 比例。Henderson–Hasselbalch 只用于咪唑单质子化：pH 7.4 时质子化 0.20%，pH 6.5 时 1.56%，pH 4.7 时 50%，pH 1.2 时 99.97%。

### 3.2 构象重采样

| 微观态 | 尝试 | 成功 | 失败 | 不同几何 | 0.5 Å 聚类 | E_min / kcal·mol⁻¹ | E 范围 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 中性 | 300 | 300 | 0 | **49** | **26** | 9.050488 | 9.050–17.037 |
| N9⁺ | 300 | 300 | 0 | **34** | **18** | 64.358054 | 64.358–72.058 |
| N17⁺ | 300 | 300 | 0 | **39** | **23** | 18.263823 | 18.264–22.722 |

- 3 个固定种子；ETKDGv3；MMFF94s 5000 步；去重 0.05 Å；Butina 0.5 Å；
- 逐种子也得到 49/34/39 个几何 → 收敛到同一组离散极小点，不是“三种子各一批”；
- 代表构象描述符：吡咯烷环平面偏离 0.10–0.28 Å（全部褶皱）；二级酰胺 67/67 **trans**；三级酰胺 **cis/trans 混合**（中性 12/14；N9⁺ 8/10；N17⁺ 14/9）；长轴 9.9–13.6 Å、短轴 2.4–5.5 Å。

输出：[P1 报告](03_UPA分子研究/Phase15_UPA微观态与构象采样报告.md)、`03_UPA分子研究/Phase15_UPA_Conformers/`。

**判定：`PASS`。**

---

## 4. P2｜UPA GAFF2 + AM1-BCC

| 项 | 中性 | N9⁺ | N17⁺ |
|---|---|---|---|
| 原子 | 46 | 47 | 47 |
| 原始电荷和 | **+0.000001** | **+0.996000** | **+0.997002** |
| 偏差 | +1×10⁻⁶ | **−4×10⁻³** | **−2.998×10⁻³** |
| 归一化和 | 0.00000000 | 1.00000000 | 1.00000000 |
| 原子类型 | 16 种 | 16 种 | 16 种 |
| 未定义类型 | 0 | 0 | 0 |
| frcmod 补充 | 13 impropers | 13 impropers | 13 impropers |
| tleap | 0 errors/0 warnings | 0 errors/2 warnings | 0 errors/2 warnings |
| prmtop | 46/49/89/158/13 | 47/50/91/163/14 | 47/50/91/163/14 |
| sander 2000 步 E | +7.728 | +76.935 | +51.211 |
| 最小化后键长 | 1.0065–1.5701 Å | 1.0082–1.5691 Å | 1.0078–1.5731 Å |
| 最小化后键角 | 100.37–131.98° | 102.00–135.18° | 99.96–134.16° |

- **13 个 improper/态** 中多数是 `X-X-cc-X` / `X-X-cd-X` 通用回退（penalty 9.0），不是分子特异参数；
- 5 个小分子（吡啶、乙酰胺、三氟乙烷、吡咯烷、**咪唑鎓**）同路线全部通过；咪唑鎓原始电荷和也有 +0.001 偏差，说明 AM1-BCC 路线本身不是“精确整数”；
- 没有生成任何 UPA–MOF 交叉项。

输出：[P2 报告](03_UPA分子研究/Phase15_UPA力场参数化报告.md)、`03_UPA分子研究/Phase15_UPA_ForceField/`。

**判定：`PARTIAL`。**

---

## 5. P3｜T1 化学审查与 DFT

### 5.1 T1 化学审查

| 项 | 结果 |
|---|---|
| 原子/组成 | 84；C18H28O32Zr6 |
| Zr 配位 | 6/6 = 8 |
| Zr–O | 48 条；2.054–2.259 Å；均值 2.186 Å |
| μ3-O / μ3-OH | 4 / 4 |
| 羧酸根 | 12 个，全部桥连 μ-η¹:η¹（每个 O 连 1 Zr，每个羧酸根连 2 Zr） |
| 甲酸根 | 6；O–C–H 115.9–116.1°；O–C–O 128.0° |
| 乙酸帽 | 6；C–C 1.520 Å；**甲基 H 缺陷 6/6** |
| 形式电荷 | 0 |
| 自旋 | 1（未 DFT 验证） |
| 表面 | 6 个人工甲基帽；24 个羧酸 O 只连 1 Zr（正常桥连）；0 孤立 O |

**甲基 H 缺陷：** H–C–C = 54.7°，H–C–H = 90°，H···羧基 C = 1.26 Å。修正候选 **T1_v2**：重原子不变，H–C–C/H–C–H = 109.47°，C–H = 1.09 Å，H···羧基 C = 2.145 Å，H 最大位移 2.155 Å，非键冲突 0。

**T1 状态：`STRUCTURE_CHEMISTRY_REVIEW_PENDING`；Codex 不签字。**

### 5.2 CP2K cutoff

| 运行 | Cutoff/盒 | 状态 | E / Ha | SCF | 峰值 RSS |
|---|---|---:|---|---:|---:|---:|
| cut50 | 50 Ry/32 Å | 收敛 | **−918.99377978** | 16 | 未采样 |
| cut60 | 60 Ry/32 Å | 收敛 | **−913.08452643** | 15 | **1.66 GB** |
| cut70 | 70 Ry/32 Å | 启动 segfault | — | — | — |
| cut50_box40 | 50 Ry/40 Å | 启动 segfault | — | — | — |
| cut80/100 | 80/100 Ry | 未运行 | — | — | — |

**50 vs 60 Ry 差 5.90925335 Ha（≈160.8 eV）** → cutoff 未收敛，不能用于能量学。Phase 14 v1 50 Ry E=−917.8773276（缺陷几何、EPS 1e-3）不可比。

输出：[T1 化学审查](04_MOF_MCOF/Phase15_T1_Zr6节点化学审查报告.md)、[T1 DFT 收敛性](04_MOF_MCOF/Phase15_T1_DFT收敛性与资源报告.md)、`04_MOF_MCOF/T1_chemistry_review_packet/`、`04_MOF_MCOF/Phase15_T1_DFT/`。

**判定：`STRUCTURE_CHEMISTRY_REVIEW_PENDING` + `METHOD_DIAGNOSTIC_ONLY`；周期 `BLOCKED_BY_MEMORY`。**

---

## 6. P4｜UPA–Zr6 局部相互作用

| 项 | 结果 |
|---|---|
| 门控 | **未通过**（P2 PARTIAL；P3 PENDING） |
| 状态 | **`BLOCKED_BY_T1_CHEMISTRY_REVIEW`** |
| 已完成 | 24 个 `INITIAL_GEOMETRY_ONLY`（中性 12 + N9⁺ 12；6 方向 × 2 旋转） |
| 最短 guest–host 重原子距离 | **4.91 Å** |
| <2.5 Å 冲突 | **0** |
| 能量/结合能/吸附自由能 | **无** |
| MD/PMF/GCMC | **未运行** |
| 交叉项 | **未生成** |

输出：[P4 预研究](05_载药计算/Phase15_UPA_Zr6局部相互作用预研究报告.md)、`05_载药计算/Phase15_UPA_Zr6_initial_geometry/`。

**判定：`BLOCKED_BY_T1_CHEMISTRY_REVIEW`。**

---

## 7. P5｜其他分支

| 分支 | 状态 | 关键结果 |
|---|---|---|
| MB-pol/MBX | `CONDITIONAL_PASS` | 不重编译/不重单测/不生产；冻结 v1.4.0、libmbx.a SHA、0.53 steps/s、10 fs smoke |
| Ohshima CMC–GCMC | `NOT_REPRODUCIBLE_FROM_PUBLIC_INPUTS` | ref 74 = Fairen-Jimenez 2011，DOI `10.1021/ja202154j`；精确 CIF/电荷/键合项/分子定义/逸度表仍缺 |
| 离子/PMF | `NOT_STARTED` | Pan 2025 SI 审计；不加离子、不启动 PMF |

输出：[P5 阻断审计](05_载药计算/Phase15_其他计算分支阻断审计.md)。

**判定：`PARTIAL`。**

---

## 8. P6｜最终门控

| 工作包 | 判定 |
|---|---|
| P0 | `PASS` |
| P1 | `PASS` |
| P2 | `PARTIAL` |
| P3 | `STRUCTURE_CHEMISTRY_REVIEW_PENDING` + `METHOD_DIAGNOSTIC_ONLY` |
| P4 | `BLOCKED_BY_T1_CHEMISTRY_REVIEW` |
| P5 | `PARTIAL` |
| P6 | `PASS` |
| **总体** | **`CONDITIONAL_GO`** |

详见 [Phase 15 门控矩阵](00_项目管理/Phase15_计算推进与门控矩阵.md)。

---

## 9. 最终回答

### Phase 15 是否真正把研究从 MOF-808 水合环境的模拟推进到了 UPA 与 MOF-808 的分子相互作用研究？

**没有推进到“相互作用能”层面，但把前置条件从“完全阻断”推进到了“可运行的分子参数 + 明确的节点缺陷 + 可复现的初始几何”。**

1. **UPA 参数化完成了什么？**
   - 三态 GAFF2/AM1-BCC 拓扑全部生成（mol2/frcmod/prmtop/inpcrd），tleap 0 errors，16 类型/态，键/角/二面角/LJ 完整；
   - 5 个代表分子同路线验证；
   - 但阳离子原始电荷和 0.996/0.997，13 个通用 improper/态；**不是生产级完全验证**。

2. **哪些微观态真正具有化学合理性？**
   - **中性**：生理 pH 主要态；
   - **N9⁺**：EMA 位点特异性 pKa1 4.7 = 咪唑氮，有文献依据的候选；
   - **N17⁺**：仅探索性，不能给出生理物种比例。

3. **T1 簇是否能够作为正式计算模型？**
   - **不能**。仍是 `STRUCTURE_CHEMISTRY_REVIEW_PENDING`；v1 有 6/6 甲基 H 缺陷，v2 候选待人工签字。

4. **是否已经有可信的 UPA–Zr6 相互作用数值？**
   - **没有**。只有 24 个初始几何，最短 4.91 Å，0 冲突；无能量。

5. **哪些参数仍然依赖假设？**
   - 乙酸帽代表 BTC 连接子；
   - Zr(IV)/单线态；
   - AM1-BCC 阳离子电荷归一化；
   - 13 个通用 improper；
   - T1 截断/无 QM 优化；
   - 任何未来的 UPA–MOF 交叉项（尚未生成）。

6. **是否可以开始 UPA@MOF-808 生产级 MD？**
   - **不可以**。缺 T1 签字、UPA 阳离子参数验证、交叉项、DFT 基准。

7. **下一阶段最值得投入的计算任务是什么？**
   - **第一优先：T1 人工结构化学签字 + HPC 上的 T1 v2 200 Ry 优化/频率**；
   - **第二优先：UPA 阳离子电荷/通用 improper 的 QM/参考验证**；
   - **第三优先：只有在 1–2 通过后，才做 UPA–MOF 交叉项审计与 DFT 小模型趋势**。

### 总体门控

**`CONDITIONAL_GO`。**

不是 `GO_FOR_HOST_GUEST_INTERACTION`（P2/P3 未同时通过）；不是 `BLOCKED`（已有可复现的力场拓扑、构象集合、T1 审查包和 HPC 方案）；不是 `NO_GO`（没有不可修复的错误）。

---

## 10. 质量验收

| 项 | 结果 |
|---|---|
| 全量 Python 测试 | **109（108 通过、1 跳过、0 失败）**，24.2 s |
| `check_portability.py` | **PASS=10 / WARN=0 / FAIL=1**；`vendor-hashes` 827 项 `__pycache__` 漂移；未重写旧哈希 |
| `validate_workspace_navigation.py` | **279 链接，0 issues，6 个历史 `.tmp` warning**（允许） |
| 新增数据 SHA-256 | 见 `00_项目管理/Phase15_输入与输出SHA256.csv` |
| 旧输入哈希一致性 | RASPA 7/7 与 HEAD 匹配；原始 SDF/CIF/PDF 未改 |
| 相对路径 | `check_portability.py` 扫描 1,150 个受维护文件，0 个盘符绝对路径 |
| 计算命令/版本/退出码 | 见各运行目录 `run_*.sh`、`*.log`、`sander_min.out`、`cp2k .out` |
| 失败运行归档 | CP2K 70 Ry/40 Å segfault、sander 气相阳离子高能、RASPA 段错误根因均在报告中记录 |
| 临时文件 | 本阶段脚本/日志/废弃描述符表在 `.tmp/runs/2026-12-08/phase15/` |
| 科学结论对应原始数据 | 每个数值链接到 JSON/CSV/SDF/日志 |
| 文献 vs 本项目 | pKa/Pan/Ohshima/Yang 均为文献/外部来源，未写成本项目实测 |

---

## 11. 正式交付物

| # | 文件 |
|---:|---|
| 1 | `00_项目管理/Phase14_状态勘误与一致性审计.md` |
| 2 | `00_项目管理/Phase15_证据冻结与状态勘误.md` |
| 3 | `00_项目管理/Phase15_软件环境基线.csv` |
| 3b | `00_项目管理/Phase15_软件版本与环境锁定.csv` |
| 4 | `00_项目管理/Phase15_计算推进与门控矩阵.md` |
| 5 | `03_UPA分子研究/Phase15_UPA微观态与构象采样报告.md` |
| 6 | `03_UPA分子研究/Phase15_UPA力场参数化报告.md` |
| 7 | `04_MOF_MCOF/Phase15_T1_Zr6节点化学审查报告.md` |
| 8 | `04_MOF_MCOF/Phase15_T1_DFT收敛性与资源报告.md` |
| 9 | `05_载药计算/Phase15_UPA_Zr6局部相互作用预研究报告.md`（阻断报告 + 初始几何） |
| 10 | `05_载药计算/Phase15_其他计算分支阻断审计.md` |
| 11 | `99_执行报告/Phase15_UPA分子参数化与宿主客体相互作用执行报告.md`（本文件） |

附：`00_项目管理/Phase15_RASPA遗留输出冻结SHA256.csv`、`00_项目管理/Phase15_输入与输出SHA256.csv`。

---

## 12. 边界

- **没有湿实验**：载药、释放、稳定性、细胞、动物、临床全部 `NOT_MEASURED` / `NO_WET_LAB`。
- 没有吸附能、结合能、吸附自由能、扩散系数、载药量。
- 没有运行 UPA@MOF-808 生产级 MD、PMF 或 GCMC。
- 没有生成 UPA–MOF 交叉项。
- 没有把 50/60 Ry 诊断写成生产 DFT。
- 没有把 T1 写成已批准节点。
- 没有把文献 pKa/Pan/Ohshima 写成本项目实测。
