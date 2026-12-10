# Phase 21｜计算推进与门控矩阵

**日期：** 2026-12-09
**总体：** **`CONDITIONAL_GO`**（仅允许方法学与独立分子 QM 继续推进；不允许局部主客体 QM、生产 MD 或任何载药结论）
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 门控总表

| 门控 | 状态 | 判决依据 | 证据 |
|---|---|---|---|
| **A：T1 结构化学** | **`BLOCKED`** | 审核表 11 行仍全部 `PENDING`，reviewer/date/signature 全空；Phase 21 只准备决策摘要，未代签 | `04_MOF_MCOF/Phase21_T1专家审核决策摘要.md`；`Phase20_T1审核复核_只读.json` |
| **B：UPA QM** | **`PARTIAL`** | Phase 20 250 Ry 8 步预优化 `GEO_OPT_NOT_CONVERGED`（四项全部超限）；Phase 21 完成优化器稳定性诊断与小体系验证，但**没有**任何达到完整四项标准的高精度 UPA 结构；300 Ry 未运行 | `03_UPA分子研究/Phase21_UPA_QM优化器稳定性与几何优化报告.md`；`Phase21_UPA_QM/preopt_audit_phase21.json` |
| **C：UPA 力场** | **`PARTIAL`** | 酰胺 improper 双向曲线完成并纠正符号/拟合；稠合芳环 13 点扫描输入已生成但 **`NOT_RUN`**；C16/C17 仍只有类型/环归属审计，无独立 QM 验证 | `03_UPA分子研究/Phase21_UPA_improper数据定义与拟合审计.md` |
| **D：DFT 方法** | **`PARTIAL`** | 250/300 Ry 逐原子力对照**未完成**（300 Ry 输出不存在）；300 Ry improper 锚点 4 个 `NOT_RUN`；无 E_int、无 BSSE | `00_项目管理/Phase21_300Ry精度与HPC资源可行性报告.md` |
| **E：计算基础设施** | **`PASS`** | 新登记表覆盖判定真实（required/optional roots、重复/遗漏/范围外检查）；四项 GEO_OPT 解析器；运行器资源闸门；Phase 21 测试通过；`coverage_complete=true` 且 errors 0 | `04_MOF_MCOF/Phase21_QM_master_run_summary.json`；`07_科研代码/tests/test_phase21_*.py` |
| **F：局部 QM（E_int）** | **`BLOCKED`** | T1 未签字；无获批模型；12 个 fragment 输入 0 个 `.out`；无 host/guest/complex E_int | `Phase20_T1审核复核_只读.json` |
| **G：交叉力场** | **`NO_GO`** | 无多姿态 QM 能量/力参考；无 UPA–MOF 交叉项 | 未开展 |
| **H：生产 MD** | **`NO_GO`** | 依赖 A/C/D/F；无生产级参数 | 未开展 |
| **总体** | **`CONDITIONAL_GO`** | 仅方法学与独立分子 QM | — |

---

## 2. P0–P8 执行状态

| 工作包 | 状态 | 结果 |
|---|---|---|
| P0 基线与 Phase 20 审计 | **完成** | HEAD `9fc8b17` = `origin/main`；Phase 14–20 清单 missing 0；Phase 19 changed 1（测试路径）；Phase 20 51/41；勘误 47 vs 51、changed 0 vs 1、曲率数字 |
| P1 GEO_OPT 四项解析 | **完成** | `phase21_collect_cp2k.py` 解析 MAX_DR/RMS_DR/MAX_FORCE/RMS_FORCE；新增 `GEO_OPT_COMPLETION_UNVERIFIED`、`GEO_OPT_OUTPUT_INCONSISTENT`；真实 Phase 20 输出回归 |
| P2 improper 定义与拟合 | **完成** | 只允许 `RIGID_SCAN_NO_RELAXATION`；`signed = wrap(achieved − planar)`；失败能量排除；`E=c+bθ+aθ²`；C16/C17 三层区分 |
| P3 UPA 优化器稳定性 | **部分完成** | Phase 20 8 步振荡诊断；5 个优化器候选 + 1 个生产候选输入；小体系验证；**UPA 300 Ry 未运行**（资源闸门拒绝）；无收敛 UPA 几何 |
| P4 300 Ry 精度 | **未完成** | 300 Ry force 与 4 个 improper 锚点输入已生成，全部 `NOT_RUN`；无逐原子 250/300 对照；HPC 包已生成 |
| P5 torsion restraint | **部分完成** | 小体系正确 COLVAR/TORSION + RESTRAINT 实际运行；K 响应验证；**未用于 UPA 生产扫描** |
| P6 T1 审核推进 | **只读** | 新增专家决策摘要；11 项仍 `PENDING`；未代签；A/F `BLOCKED` |
| P7 力场边界 | **完成（文档）** | 原始电荷/拓扑/frcmod 保留；`CANDIDATE_PARAMETER_PENDING`；无交叉项 |
| P8 测试与交付 | **完成** | 全量测试、portability、navigation、Phase 21 SHA 清单 |

---

## 3. 关键结果摘要

| 项 | 值 |
|---|---|
| Phase 20 250 Ry 预优化 | 8 步，`MAX_ITER`，`GEO_OPT_NOT_CONVERGED` |
| 四项指标（step 8） | MAX_DR 0.04083 / RMS_DR 0.01095 / MAX_FORCE 0.00840 / RMS_FORCE 0.00157（全部超限） |
| 能量振荡 | 4 次上升；step 6 最低；step 8 比 step 6 高 0.484 kcal/mol |
| Trust radius | 0.472 Å（默认 0.25 Å） |
| 250 Ry force 峰值 RSS | 8 701 MB |
| 300 Ry 历史峰值 RSS | 10 109 MB |
| 300 Ry 资源闸门 | **拒绝**（需 11 909 MB，当前 MemFree ≈8 590 MB） |
| improper 最低点 | signed **+5°**（Phase 20 request −5°） |
| `E(+30)−E(−30)` | **−3.9889 kcal/mol**（绝对值未变） |
| QM/MM 曲率比 | 0.8490（`a` 或 `k=2a` 同比值） |
| T1 | 11/11 `PENDING`；A/F `BLOCKED` |
| E_int | **无** |

---

## 4. 下一阶段放行条件

| 门控 | 放行所需 |
|---|---|
| A | 真实人工审核：11 行逐项 ACCEPT/REJECT/NEEDS_CHANGE + 姓名 + 日期 + 签字 |
| B | 至少一个 300 Ry 优化结构四项全部通过（MAX_DR/RMS_DR/MAX_FORCE/RMS_FORCE）+ 结构验证；频率可选 |
| C | 酰胺 + 至少一个稠合环 improper 的双向 QM/MM 曲线；C16/C17 独立 QM 证据 |
| D | 300 Ry 逐原子力对照；300 Ry 锚点；84/130 原子 SCF/内存；BSSE |
| F | A 通过 + 模型选择 + 真实三件套 E_int（含 BSSE） |
| G | 多姿态 QM 能量与力参考 |
| H | 以上全部 + 水/离子/交叉参数 |

---

## 5. 禁止事项（Phase 21 仍然有效）

- 把 250 Ry 写成生产精度；
- 把 Phase 20 八步预优化写成收敛；
- 仅凭最低能量挑选优化结构；
- 忽略 RMS force 或 displacement 收敛标准；
- 把错误的扫描 mode 写成弛豫扫描；
- 把请求角度冒充实际有符号偏转；
- 将单一 improper 曲率差全部归因于 K；
- 修改 Phase 15 原始 frcmod；
- 把乙酰胺结果冒充 UPA 本体结果；
- 把未优化 MMFF 起始结构上的扫描写成平衡 QM 势能面；
- 伪造 T1 签字；
- 在 T1 未批准时执行 UPA–Zr₆ QM；
- 生成没有真实三件套和 BSSE 证据的 E_int；
- 启动生产级 MD、PMF 或 GCMC；
- 把 `NOT_RUN` / HPC 包写成已执行或已获得结果。
