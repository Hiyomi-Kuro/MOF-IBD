# Phase 17｜T1 结构确证与 UPA 局部 QM 相互作用执行报告

**日期：** 2026-12-08  
**上游：** Phase 16 `CONDITIONAL_GO`  
**本阶段总体：** **`CONDITIONAL_GO`**（仅方法学/证据链推进；**不是**局部 QM 放行，**不是**生产 MD 放行）  
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 执行摘要

Phase 17 的核心目标是把 Phase 16 的结构候选、分子参数和 DFT 模板推进到可验证的计算模型，并在门控通过后首次获得可信的 UPA–Zr6 局部 QM 相互作用能。

**实际结果：**

- **P0 完成**：修复 Phase 16 联合甲基氢扫描的评估对象错误；T1_v3 通过联合几何审计（5/5 起点收敛到同一角度）；从 CIF 重建显式化学连接图，Zr–Zr 不再被当作共价键；完成 4 套 vdW 半径方案的阈值敏感性。
- **P1 完成到候选**：10 项人工审核表全部 `PENDING`，无姓名/日期/签字；T1 仍 `STRUCTURE_CHEMISTRY_REVIEW_PENDING`。
- **P2 完成到作业包**：UPA 身份、N9/N17 映射、10 个构象的 CP2K 输入（每构象 sp+opt）、improper 协议；但**无 QM 运行时**，未执行任何 QM。
- **P3 完成到静态审计**：9 个 CP2K 模板除盒子（30/40/45 Å）外一致；D3(BJ) 仅请求未核实；250 Ry 未收敛；smearing/BSSE 未做；WSL 无法启动。
- **P4 完成到初步几何**：3600 次化学靶向放置，53 个 `PRELIMINARY_GEOMETRY_ONLY` 姿态。
- **P5 未执行**：**没有 E_int**。
- **P6 完成到敏感性表**：53 姿态 MM 对和；排序稳定但绝对值不可信；仍 `NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD`。
- **P7/P8 完成**：统一门控、报告、SHA、测试。

**一句话：** 本阶段把 Phase 16 的几何/连接图缺陷修正到可审计状态，并建立了可执行的 QM 作业包与化学靶向姿态集；但由于**没有人工结构化学签字、没有可用的 QM 运行时、DFT 未收敛**，仍未获得任何 UPA–Zr6 相互作用能。

---

## 2. 基线

| 项 | 值 |
|---|---|
| Git HEAD | `43e438935f94846e6056804b84556d08a03e026d` = `origin/main` |
| 工作区（已跟踪） | Phase 17 开始时无修改；交付时 README/AGENTS/导航已更新（未提交） |
| Phase 15 SHA | **214/214** 匹配 |
| Phase 16 SHA | **154/154 Phase 16 证据文件匹配**（清单 157 条；3 条 doc 因 Phase 17 更新 README/AGENTS/导航而按历史快照不匹配，预期） |
| 测试基线 | **131 项（130 通过、1 跳过、0 失败）** |
| portability | PASS 10 / FAIL 1（`__pycache__` 827 项，已知，不重写旧哈希） |
| navigation | 本轮更新后重跑（见验收日志） |
| 湿实验 | **无** |

关键原始 CIF、T1 v1/v2/v3、BTC-edge、UPA mol2/prmtop/frcmod、Phase 16 D3(0) 证据均未改变。

---

## 3. P0：联合几何与连接图

### 3.1 联合甲基氢扫描

Phase 16 脚本 `phase16_t1_geometry_audit.py:277` 在六个甲基的扫描中始终使用 `atoms_v1`，已修正的氢没有进入后续评分。Phase 17 独立脚本改为**当前完整候选**评估，采用 5 个确定性起点的坐标下降。

| 起点 | 轮数 | 最终角度 /° | 最小归一化间隙 |
|---|---:|---|---:|
| v3 | 1 | 30/30/30/90/90/90 | 1.5218 |
| 全 0° | 5 | 30/30/30/90/90/90 | 1.5218 |
| 全 60° | 4 | 30/30/30/90/90/90 | 1.5218 |
| 全 115° | 5 | 30/30/30/90/90/90 | 1.5218 |
| v2 | 2 | 30/30/30/90/90/90 | 1.5218 |

- **5/5 起点收敛到 v3 角度**；Phase 17 候选与 v3 最大差异 **2.4×10⁻⁵ Å**（重原子 0）。
- **结论：v3 通过联合几何审计；几何上不需要 v4。**
- **边界：** 这是 `GEOMETRIC_CLEARANCE_OPTIMUM`，不是 `ENERGY_MINIMUM`。

### 3.2 显式连接图

从 Model I CIF 重新推导 84 原子，与 `T1_cluster.xyz` 最大偏差 **1×10⁻⁶ Å**。

| 项 | 结果 |
|---|---|
| Zr–O 配位 | 48 条，6×8 |
| C–O / C–C / C–H / O–H | 24 / 6 / 24 / 4 |
| Zr–Zr | 12 对，3.5069–3.5200 Å，**空间邻近、非共价键** |
| Zr–C / Zr–H | 不作键；窗口内对列入排除表 |
| Phase 16 图重新分类 | **123 对**；120 对 1–3→1–4；3 对真正非键（4.96–4.97 Å） |
| Phase 16 结论是否成立 | **是**：修正图下仍 0 个 <0.75、0 个 <0.85 |

**重要：** Phase 16 的 `T1_nonbonded_contacts_phase16.csv` **只有表头**；其“0 严重冲突”结论缺可审计接触清单。Phase 17 已补齐。

### 3.3 阈值敏感性

4 套半径方案（Zr 1.75/2.00/2.10/无 Zr vdW）：56 个 ≤4.2 Å 接触，**0 严重、0 中度、0 分类变化**；最差 `H306···C152` ratio 0.8779。Zr–O 配位用化学判据，不用 vdW 排斥判据。

---

## 4. P1：人工结构化学审核

`04_MOF_MCOF/Phase17_T1_review_packet/`：

- 10 项审核表全部 `PENDING`；
- `reviewer_name` / `date` / `signature` / `scope` 全空；
- 模型选择（T1_acetate / BTC-edge / 两者 / 均否 / 其他）`PENDING`；
- **没有伪造任何审核者、日期或批准**。

T1_acetate 适用于局部节点配位/μ3-O/OH/羧酸根；BTC-edge 适用于局部芳环/空间位阻，但两个 COOH 帽是显式假设，不是完整孔壁。

---

## 5. P2：UPA QM

### 5.1 身份与映射

| 位点 | mol2 | 索引 | Neutral | N9⁺ |
|---|---|---:|---|---|
| N9 | N3 | 18 | `nd`，受体 | `na`，N–H，供体 |
| N17 | N4 | 21 | `nd`，受体 | `nd`，受体 |

分子式：Neutral C17H19F3N6O；N9⁺ C17H20F3N6O⁺；元素顺序 1:1。

### 5.2 作业包

- Neutral 5 + N9⁺ 5 个 MMFF94s 代表构象；
- 每个构象 `_sp` / `_opt` CP2K 输入；
- `improper_qm_priority.csv` 27 行（3 态 ×9）；
- `improper_qm_scan_protocol.md`；
- Slurm 数组模板，**未提交**。

### 5.3 运行时

Windows 无 CP2K/xtb/ORCA/Psi4/sqm；WSL `Ubuntu-24.04` 启动失败（`VM_E_INVALID_STATE`）。**没有执行任何 QM**，状态 `QM_REFERENCE_PENDING`。

### 5.4 电荷

- 原始 AM1-BCC：Neutral +1×10⁻⁶；N9⁺ 0.996000；N17⁺ 0.997002；
- 归一化：N9⁺/N17⁺ 1.000000；
- 每原子残差：N9⁺ 8.511×10⁻⁵ e；N17⁺ 6.379×10⁻⁵ e；
- 路线 A（修补 sqm 精度）与 B（RESP）均 `BLOCKED_BY_MISSING_SOFTWARE`；路线 C 完成（原始+归一化两套保留）。

---

## 6. P3：DFT 方法

### 6.1 模板审计

9 个模板：PBEsol、`DFTD3(BJ)` 请求、TZV2P-MOLOPT-GTH、GTH-PBE、250 Ry、REL_CUTOFF 80、EPS_SCF 1e-6、MAX_SCF 100、`PERIODIC NONE`、`PSOLVER ANALYTIC`、smearing ON。

| 检查 | 结果 |
|---|---|
| 交互组 XC/D3/基组/SCF/smearing | 一致 |
| 交互组盒子 | **不一致：UPA 30 Å、T1 40 Å、complex 45 Å** |
| 电荷记账 | 一致（0=0+0；+1=0+1） |
| `dftd3.dat` PBEsol 参数 | **未核实** |
| smearing 是否适合 | **未验证** |
| cutoff/基组/盒子/E_int 收敛 | **未做** |
| BSSE | **未做** |

### 6.2 关键修正

Phase 16 的 host/guest/complex 盒子不一致，不能直接用于 E_int。Phase 17 已提供片段生成器，并为 1 个 Neutral、1 个 N9⁺ 初步姿态生成 45 Å 的 complex/host/guest 输入；**未执行**。

### 6.3 运行时

本机 WSL 无法启动；无 CP2K；`BLOCKED_BY_MISSING_SOFTWARE`。250 Ry 仍只是模板起点。

---

## 7. P4：化学靶向 UPA–Zr6 姿态

| 项 | 结果 |
|---|---:|
| 总尝试 | 3600 |
| 接受 | 53 |
| 拒绝 | 3547 |
| Neutral A/B/C/D | 3 / 6 / 1 / 6 |
| N9⁺ A/B/C/D | 3 / 14 / 20 / 0 |

- 宿主：4 μ3-OH、4 μ3-O、12 个羧酸根 O（每个羧酸根取较暴露者）；6 个 Zr 全部 8 配位，**无开放金属位点**。
- 接受标准：H···A=2.00 Å、D–H···A=180°、最短重原子 ≥2.30 Å、无 `d/(r_i+r_j)<0.80` 重叠。
- 实际最短重原子 ≥2.57 Å；全部 `PRELIMINARY_GEOMETRY_ONLY`。
- 拒绝原因全部记录（H···A 过长、角度过弯、重原子重叠）。
- **没有能量、没有 docking 分数、没有最小化。**

---

## 8. P5：局部 QM 相互作用能

**未执行。**

| 项 | 状态 |
|---|---|
| Complex 单点 | 未执行 |
| Host / Guest 冻结片段 | 未执行 |
| E_int | **无** |
| ΔE_def | **无** |
| BSSE | **无** |
| 多构型 QM | **无** |

阻断：`BLOCKED_BY_T1_CHEMISTRY_REVIEW` + `BLOCKED_BY_DFT_CONVERGENCE` + `BLOCKED_BY_MISSING_SOFTWARE`。

---

## 9. P6：交叉项

- 53 姿态、4378 个 ≤4 Å 对；
- LB vs 替代混合、原始 vs 归一化电荷、raw vs 中和 MOF 电荷；
- 排序相关性：`E_total` ρ=0.9956、`E_Coul` ρ=0.9995、`E_LJ` ρ=0.9931；
- 绝对能量含未弛豫立体排斥（LJ 平均 +42/+330 kcal/mol），**不是结合能**；
- MOF per-type 电荷净 +0.088（T1）/+0.793（BTC-edge），不是逐原子 CM5；
- 仍 **`NO_GO_FOR_PRODUCTION_CROSS_FORCEFIELD`**。

---

## 10. P7：统一门控

| 门控 | 状态 |
|---|---|
| A T1 结构 | **`BLOCKED`**（人工审核） |
| B UPA QM | **`BLOCKED` / `PARTIAL`** |
| C UPA 力场 | **`PARTIAL`** |
| D DFT 方法 | **`BLOCKED` / `METHOD_DIAGNOSTIC_ONLY`** |
| E 局部 QM | **`BLOCKED`** |
| F 交叉力场 | **`NO_GO`** |
| G 生产 MD | **`NO_GO`** |
| **总体** | **`CONDITIONAL_GO`（仅方法学推进）** |

详见 `00_项目管理/Phase17_计算推进与门控矩阵.md`。

---

## 11. P8：交付物

| # | 交付物 | 路径 |
|---:|---|---|
| 1 | 基线与差异审计 | `00_项目管理/Phase17_基线与差异审计.md` |
| 2 | 计算推进与门控矩阵 | `00_项目管理/Phase17_计算推进与门控矩阵.md` |
| 3 | HPC 执行与资源规划 | `00_项目管理/Phase17_HPC执行与资源规划.md` |
| 4 | T1 联合几何复核报告 | `04_MOF_MCOF/Phase17_T1联合几何复核报告.md` |
| 5 | T1 review packet | `04_MOF_MCOF/Phase17_T1_review_packet/` |
| 6 | DFT 方法学与收敛性报告 | `04_MOF_MCOF/Phase17_DFT方法学与收敛性报告.md` |
| 7 | DFT 审计/计划 | `04_MOF_MCOF/Phase17_DFT/` |
| 8 | UPA QM 构象与 improper 报告 | `03_UPA分子研究/Phase17_UPA_QM构象与improper验证报告.md` |
| 9 | UPA 电荷精度报告 | `03_UPA分子研究/Phase17_UPA电荷精度与替代电荷方案报告.md` |
| 10 | UPA–Zr6 姿态集 | `05_载药计算/Phase17_UPA_Zr6_chemical_pose_set/` |
| 11 | UPA–Zr6 局部 QM 报告（阻断） | `05_载药计算/Phase17_UPA_Zr6局部QM相互作用报告.md` |
| 12 | 交叉项参考验证报告 | `05_载药计算/Phase17_UPA_MOF交叉项参考验证报告.md` |
| 13 | 本执行报告 | `99_执行报告/Phase17_T1结构确证与UPA局部QM相互作用执行报告.md` |
| 14 | 新增文件 SHA-256 | `00_项目管理/Phase17_新增文件SHA256.csv` |

代码：`07_科研代码/scripts/phase17_*.py`；测试：`07_科研代码/tests/test_phase17_evidence.py`。

---

## 12. 质量验收

| 项 | 结果 |
|---|---|
| 全量 unittest | **131 项：130 通过、1 跳过、0 失败** |
| `check_portability.py` | PASS 10 / FAIL 1（`__pycache__`，已知） |
| `validate_workspace_navigation.py` | 333 链接 / 0 issues / 6 个 `.tmp` archive warnings |
| Phase 15 SHA | **214/214** |
| Phase 16 SHA | 154/154 证据文件；3 条 doc 为历史快照不匹配（预期） |
| Phase 17 SHA | 见 `Phase17_新增文件SHA256.csv` |
| T1 原始 CIF / v1/v2/v3 | 未改变 |
| UPA SDF/mol2/prmtop/frcmod | 未改变 |
| CP2K 输入/输出对应 | 输入审计完成；无输出（未执行） |
| 失败计算归档 | WSL 探测、旧姿态/旧命名候选在 `.tmp/runs/2026-12-08/phase17/` |
| 临时文件 | 日志、失败尝试、旧命名候选已入 `.tmp/runs/...` |
| 相对路径 | portability `absolute-paths` PASS |
| 文档链接 | navigation 重跑 |

---

## 13. 本阶段不能声称的事

- T1 已获结构化学批准；
- T1 已 DFT 优化/频率验证；
- UPA 已 QM 优化或 QM 验证；
- AM1-BCC 精度已解决；
- C16/C17 已修正；
- improper 已 QM 验证；
- PBEsol-D3(BJ) 已验证；
- 250 Ry 已收敛；
- smearing 已验证；
- BSSE 已做；
- 已获得 UPA–Zr6 的 E_int、吸附能、结合能或自由能；
- UPA 已与 Zr6 结合；
- 交叉力场已验证；
- 可以开展生产级 UPA@MOF-808 MD/PMF/GCMC；
- 任何载药、释放、稳定性、细胞或动物结论。

---

## 14. 下一步（最小路径）

1. **T1 人工签字**（`Phase17_T1_review_packet/`）；
2. **恢复 QM 运行时**（修复 WSL 或获批 HPC）；
3. **DFT 收敛**：200/250/300 Ry、REL_CUTOFF、45 Å 统一盒子、TZVP/TZV2P、smearing OFF→ON 决策、BSSE；
4. **P5**：先 1 个 Neutral 构型 complex/host/guest；通过后扩展 N9⁺/BTC-edge；
5. **P6**：有 QM 趋势后再讨论交叉项；
6. **G**：最后再谈生产 MD。

---

## 15. 最终判定

**Phase 17 总体：`CONDITIONAL_GO`（仅方法学推进）。**

核心成功标准完成情况：

| 标准 | 状态 |
|---|---|
| 修正 Phase 16 联合评分问题 | **完成** |
| 建立可靠 T1 审核依据 | **完成到证据包；待人工签字** |
| 完成 UPA 主要微观态独立 QM 验证 | **未完成**（无 QM 运行时） |
| 建立收敛 DFT 方法 | **未完成**（静态审计 + 计划） |
| 首次获得可信 UPA–Zr6 E_int | **未完成** |
| 为交叉力场建立 QM 参考 | **未完成** |

**没有伪造结构化学签字，没有把 MM 对和写成 E_int，没有把模板写成已执行结果，没有提交任何 HPC 作业，没有执行 Git commit/push。仍无湿实验。**
