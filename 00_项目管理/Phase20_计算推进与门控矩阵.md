# Phase 20｜计算推进与门控矩阵

**日期：** 2026-12-09
**总体：** **`CONDITIONAL_GO`**（只允许方法学与独立分子 QM 继续推进；不允许局部主客体 QM、生产 MD 或任何载药结论）
**证据标签：** `MODEL_ONLY`；**无湿实验**

---

## 1. 门控总表

| 门控 | 状态 | 判决依据 | 证据 |
|---|---|---|---|
| **A：T1 结构化学** | **`BLOCKED`** | 审核表 11 行仍全部 `PENDING`，reviewer/date/signature 全空 | `04_MOF_MCOF/Phase20_T1审核复核_只读.json` |
| **B：UPA QM** | **`PARTIAL`** | 有界 250 Ry 优化 8 步后 `MAX_ITER` 停止，最大力 8.40×10⁻³ Ha/bohr（阈值 18.7 倍）；无频率；N9⁺ 未执行；无构象扩展 | `03_UPA分子研究/Phase20_UPA_QM几何优化与电子结构报告.md` |
| **C：UPA 力场** | **`PARTIAL`** | UPA 本体酰胺 improper 双向曲线（见 §3）；稠合芳环/N9⁺ 咪唑未扫描；C16/C17 仍未定；AM1-BCC 仍 `PARTIAL` | `03_UPA分子研究/Phase20_UPA局部improper_QM_MM验证报告.md` |
| **D：DFT 方法** | **`PARTIAL`** | 250 Ry 与 300 Ry 同几何能量差 1.718 kcal/mol、受力差 6.3%（max）/11.6%（RMS）；84/130 原子未验证；无 E_int | P4 报告 §4–5 |
| **E：计算基础设施** | **`PASS`** | 采集器 GEO_OPT 误分类修复（31 项测试）；运行器工作目录/覆盖/串行/RSS 全部实测；主登记表 47 个输入 | P1 审计、P2 报告、`Phase20_QM_master_run_summary.*` |
| **F：局部 QM（E_int）** | **`BLOCKED`** | T1 未签字；无获批模型；12 个 fragment 输入 0 个 `.out` | `Phase20_T1审核复核_只读.json` |
| **G：交叉力场** | **`NO_GO`** | 无多姿态 QM 能量/力参考 | 未开展 |
| **H：生产 MD** | **`NO_GO`** | 依赖 A/C/D/F | 未开展 |
| **总体** | **`CONDITIONAL_GO`** | 仅方法学与独立分子 QM | — |

---

## 2. P0–P7 执行状态

| 工作包 | 状态 | 结果 |
|---|---|---|
| P0 基线与历史证据审计 | **完成** | HEAD `812ed5a` = `origin/main`；Phase 14–19 清单 missing 0 / changed 0；206 测试基线 |
| P1 采集器状态分类 | **完成** | `phase20_collect_cp2k.py`；新增 `GEO_OPT_NOT_CONVERGED`、`VIBRATIONAL_INCOMPLETE`；31 项测试 |
| P2 运行器与资源 | **完成** | `phase20_run_cp2k.sh`；真实 smoke 与 46 原子 GEO_OPT 实测；RSS 不再写 0 |
| P3 运行登记 | **完成** | `Phase20_QM_master_run_summary.csv/json`，覆盖 Phase 18 对照 + Phase 19 全部 27 个输入 + Phase 20 新输入 |
| P4 Neutral c1 | **部分完成** | 250 Ry 成本测试 + 8 步有界预优化；`GEO_OPT_NOT_CONVERGED`；结构未破坏但未收敛 |
| P5 improper | **部分完成** | UPA 本体酰胺 `n-ns-c-o` 双向 ±30° 刚性扫描 + 同几何 GAFF2（见 §3） |
| P6 T1 | **只读复核** | 仍 `STRUCTURE_CHEMISTRY_REVIEW_PENDING`；未代签；未执行任何 host/guest/complex QM |
| P7 测试与交付 | **完成** | 全量测试、portability、navigation、SHA 清单 |

---

## 3. P5 关键结果（摘要）

| 项 | 值 |
|---|---|
| 对象 | UPA Neutral，酰胺 C5 improper `n-ns-c-o`（N1–N2–C5–O1） |
| 几何 | Phase 19 同一 MMFF 起点，刚体旋转 out-of-plane 原子 |
| QM | PBEsol-D3(BJ) / TZV2P / 250 Ry / 30 Å / ANALYTIC |
| 扫描 | −30、−25、−20、−15、−10、−5、0、+5、+10、+15、+20、+25、+30（13 点） |
| MM | Amber 26 `sander` 零步单点，同一 XYZ（SHA 校验） |
| 与 Phase 19 的一致性 | dev+5° 坐标与 Phase 19 dev05 逐坐标相同（最大差 0.0 Å）；MM 能量在 0/5/10/20/30° 与 Phase 19 完全一致 |
| 300 Ry 锚点 | Phase 19 dev05 = −255.6317370461 Ha（同几何）；250 Ry 低 **1.226 kcal/mol** |
| 完成度 | **13/13 `OK_ENERGY`**，SCF 全收敛，几何未变 |
| 极小 | −5°（QM 0° 高 0.101 kcal/mol） |
| 曲率 | QM **49.99** vs MM **42.61** kcal·mol⁻¹·rad⁻²（MM/QM **0.852**；带一次项 50.14/42.49 = 0.847） |
| 双向对称性 | ±30° 的 QM 差 **3.99 kcal/mol**（真实化学不对称） |
| 单项 improper 占比 | +30° 时 5.250/13.535 = **38.8%** |

**C 门控为什么仍是 `PARTIAL`：** 只完成了酰胺一个 improper；稠合芳环的 `X-X-cc-X` / `X-X-cd-X` 与 N9⁺ 咪唑 N–H 平面性未扫描；没有弛豫扫描；C16/C17 没有新化学证据。**不得**把它称为生产级参数验证。

---

## 4. 下一阶段放行条件

| 门控 | 放行所需 |
|---|---|
| A | 真实人工审核：11 行逐项 ACCEPT/REJECT/NEEDS_CHANGE + 姓名 + 日期 + 签字 |
| B | 至少一个真正达到 `MAX_FORCE 4.5×10⁻⁴` 的 300 Ry 优化构象 + 结构验证；频率作为可选加强项 |
| C | 酰胺 + 至少一个稠合环 improper 的双向曲线；C16/C17 的原子类型证据；必要时独立验证集 |
| D | 84/130 原子模型的 SCF 收敛与内存验证；300 Ry 下的受力收敛；BSSE |
| F | A 通过 + 模型选择 + E_int（含 BSSE） |
| G | 多姿态 QM 能量与力参考 |
| H | 以上全部 + 水/离子/交叉参数 |

---

## 5. 禁止事项（本阶段仍然有效）

- 把 `PREOPT_ONLY` 写成“已优化结构”；
- 把 250 Ry 写成生产精度；
- 由总能量接近推断受力收敛；
- 把乙酰胺模型写成 UPA 本体（Phase 20 已改为 UPA 本体，但只覆盖一个 improper）；
- 把刚性扫描写成弛豫势能面；
- 把 Neutral 与 N9⁺ 的总能量差写成质子化稳定性；
- 伪造 T1 签字或绕过 T1 执行主客体 QM；
- 把真空 E_int 写成水相吸附自由能；
- 在没有多姿态 QM 参考时启动生产 MD。
